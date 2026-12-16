import sys

from pybind11.setup_helpers import Pybind11Extension
from setuptools import setup

# Mantener la precisión doble y evitar la contracción de operaciones en el integrador.
flags = ["/O2", "/fp:strict", "/utf-8"] if sys.platform == "win32" else ["-O3", "-ffp-contract=off"]
setup(
    packages=[],
    ext_modules=[Pybind11Extension(
        "_dynamis_native", ["particles.cpp"], cxx_std=17, extra_compile_args=flags,
    )],
)
