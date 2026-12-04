#include <pybind11/pybind11.h>
#include <cstdint>
#include <cstring>
#include <stdexcept>
#include <string>
#include "aes192.h"
#include "ctr.h"

namespace py = pybind11;

namespace {
    // This class gives access to a Python object's bytes through the buffer protocol and checks that the object supports the required memory layout.
    class ByteView {
    public:
        ByteView(const py::object& obj, const char* name) {
            // PyBUF_SIMPLE: request one contiguous block of memory without formats or strides (bytes, bytearray, memoryview).
            if (PyObject_GetBuffer(obj.ptr(), &view_, PyBUF_SIMPLE) != 0) {
                // Python has already set its own error; clear it to throw our own, clearer one.
                PyErr_Clear();
                throw py::type_error(std::string(name) + " must be a contiguous bytes-like object");
            }
        }
        // The buffer must be released, otherwise the Python object stays locked (e.g. a bytearray cannot be resized).
        ~ByteView() { PyBuffer_Release(&view_); }
        // Copying is forbidden: otherwise the buffer would be released twice.
        ByteView(const ByteView&) = delete;
        ByteView& operator=(const ByteView&) = delete;

        const uint8_t* data() const { return static_cast<const uint8_t*>(view_.buf); }
        size_t size() const { return static_cast<size_t>(view_.len); }

    private:
        Py_buffer view_{};
    };
    // It encrypts or decrypts a chunk of data with AES-192 in CTR mode
    py::bytes Transform(const py::object& data, const py::object& key, const py::object& nonce,
                        uint64_t counter) {
        ByteView input(data, "data");
        ByteView keyView(key, "key");
        ByteView nonceView(nonce, "nonce");

        if (keyView.size() != static_cast<size_t>(AES192::KEY_SIZE)) {
            throw py::value_error("key must be exactly 24 bytes");
        }
        if (nonceView.size() != static_cast<size_t>(CTR::NONCE_SIZE)) {
            throw py::value_error("nonce must be exactly 12 bytes");
        }
        // Python passes an arbitrary integer, but the CTR counter takes only 4 bytes of the block (12-byte nonce + 4-byte counter).
        if (counter > UINT32_MAX) {
            throw py::value_error("counter must be in range 0..2^32-1");
        }

        const size_t length = input.size();
        // nullptr instead of data: Python allocates an empty bytes object of the required length,
        // and the encryption result is written directly into it without extra copying.
        PyObject* raw = PyBytes_FromStringAndSize(nullptr, static_cast<Py_ssize_t>(length));
        if (raw == nullptr) {
            throw py::error_already_set();  // out of memory: pass the Python error through as is
        }
        // reinterpret_steal: py::bytes "takes over" the reference and releases the object itself if an exception occurs later.
        py::bytes result = py::reinterpret_steal<py::bytes>(raw);
        if (length == 0) {
            return result;
        }

        // Copy the key and nonce into local arrays: after the GIL is released, another Python thread
        // could in theory modify the source objects (e.g. a bytearray).
        uint8_t keyCopy[AES192::KEY_SIZE];
        uint8_t nonceCopy[CTR::NONCE_SIZE];
        std::memcpy(keyCopy, keyView.data(), sizeof(keyCopy));
        std::memcpy(nonceCopy, nonceView.data(), sizeof(nonceCopy));
        uint8_t* output = reinterpret_cast<uint8_t*>(PyBytes_AS_STRING(raw));

        bool overflow = false;
        {
            // Release the GIL during encryption so the GUI does not freeze while a chunk of the file is processed.
            // Python objects must not be touched inside this block.
            py::gil_scoped_release release;
            try {
                CTR::Process(input.data(), output, length, keyCopy, nonceCopy,
                             static_cast<uint32_t>(counter));
            }
            catch (const std::invalid_argument&) {
                // A Python exception cannot be created without the GIL, so we only remember the error.
                overflow = true;
            }
            // Wipe the key copy so it does not remain in stack memory.
            std::memset(keyCopy, 0, sizeof(keyCopy));
        }
        // The GIL is reacquired here, so a Python exception can be thrown.
        if (overflow) {
            throw py::value_error("CTR counter overflow");
        }
        return result;
    }

}

// Here the C++ function Transform becomes available to Python as transform.
PYBIND11_MODULE(aes_core, m) {
    m.doc() = "AES-192 CTR (C++ core of FileEncryptor)";
    m.attr("KEY_SIZE") = AES192::KEY_SIZE;
    m.attr("NONCE_SIZE") = CTR::NONCE_SIZE;
    m.attr("BLOCK_SIZE") = AES192::BLOCK_SIZE;
    m.def("transform", &Transform, py::arg("data"), py::arg("key"), py::arg("nonce"),
          py::arg("counter"),
          "Encrypt or decrypt data with AES-192 CTR (same operation). Returns bytes.");
}