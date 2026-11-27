#include <pybind11/pybind11.h>
#include <cstdint>
#include <cstring>
#include <stdexcept>
#include <string>
#include "aes192.h"
#include "ctr.h"

namespace py = pybind11;

namespace {

    class ByteView {
    public:
        ByteView(const py::object& obj, const char* name) {
            if (PyObject_GetBuffer(obj.ptr(), &view_, PyBUF_SIMPLE) != 0) {
                PyErr_Clear();
                throw py::type_error(std::string(name) + " must be a contiguous bytes-like object");
            }
        }
        ~ByteView() { PyBuffer_Release(&view_); }
        ByteView(const ByteView&) = delete;
        ByteView& operator=(const ByteView&) = delete;

        const uint8_t* data() const { return static_cast<const uint8_t*>(view_.buf); }
        size_t size() const { return static_cast<size_t>(view_.len); }

    private:
        Py_buffer view_{};
    };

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
        if (counter > UINT32_MAX) {
            throw py::value_error("counter must be in range 0..2^32-1");
        }

        const size_t length = input.size();
        PyObject* raw = PyBytes_FromStringAndSize(nullptr, static_cast<Py_ssize_t>(length));
        if (raw == nullptr) {
            throw py::error_already_set();
        }
        py::bytes result = py::reinterpret_steal<py::bytes>(raw);
        if (length == 0) {
            return result;
        }

        uint8_t keyCopy[AES192::KEY_SIZE];
        uint8_t nonceCopy[CTR::NONCE_SIZE];
        std::memcpy(keyCopy, keyView.data(), sizeof(keyCopy));
        std::memcpy(nonceCopy, nonceView.data(), sizeof(nonceCopy));
        uint8_t* output = reinterpret_cast<uint8_t*>(PyBytes_AS_STRING(raw));

        bool overflow = false;
        {

            py::gil_scoped_release release;
            try {
                CTR::Process(input.data(), output, length, keyCopy, nonceCopy,
                             static_cast<uint32_t>(counter));
            }
            catch (const std::invalid_argument&) {
                overflow = true;
            }
            std::memset(keyCopy, 0, sizeof(keyCopy));
        }
        if (overflow) {
            throw py::value_error("CTR counter overflow");
        }
        return result;
    }

}

PYBIND11_MODULE(aes_core, m) {
    m.doc() = "AES-192 CTR (C++ core of FileEncryptor)";
    m.attr("KEY_SIZE") = AES192::KEY_SIZE;
    m.attr("NONCE_SIZE") = CTR::NONCE_SIZE;
    m.attr("BLOCK_SIZE") = AES192::BLOCK_SIZE;
    m.def("transform", &Transform, py::arg("data"), py::arg("key"), py::arg("nonce"),
          py::arg("counter"),
          "Encrypt or decrypt data with AES-192 CTR (same operation). Returns bytes.");
}
