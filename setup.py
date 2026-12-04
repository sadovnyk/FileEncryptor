"""Builds the C++ core into the Python module crypto/aes_core*.pyd (pybind11 + MSVC).
"""
from pybind11.setup_helpers import Pybind11Extension
from setuptools import setup

ext_modules = [
    Pybind11Extension(
        "crypto.aes_core",
        sources=["cpp/bindings.cpp", "cpp/aes192.cpp", "cpp/ctr.cpp"],
        include_dirs=["cpp"],
        cxx_std=17,
        extra_compile_args=["/utf-8"],
    ),
]

setup(name="fileencryptor-core", version="1.0", ext_modules=ext_modules, py_modules=[])
