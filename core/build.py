"""Build the C++ matcher twice from the same code: a library for Python, and WebAssembly for the page."""

import ctypes
import functools
import hashlib
import importlib.util
import os
import subprocess
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "build"
P, I = ctypes.c_void_p, ctypes.c_int
FLAGS = ["-std=c++20", "-O3", "-Wall", "-Wextra", "-Werror", "-s"]
EXPORTS = ("street_room_a", "street_room_b", "street_match_room")


def build() -> tuple[Path, Path]:
    """The library and the .wasm file. Rebuilt only when the code or the flags change."""
    sources = sorted([*HERE.glob("*.cpp"), *HERE.glob("*.hpp"), HERE / "build.py"])
    mark = hashlib.sha256(b"".join(p.read_bytes() for p in sources)).hexdigest()[:12]
    ending = {"win32": "dll", "darwin": "dylib"}.get(sys.platform, "so")
    native, wasm = OUT / f"street-{mark}.{ending}", OUT / f"street-{mark}.wasm"
    code = [str(p) for p in sources if p.suffix == ".cpp"]
    if not native.exists():
        compile_to(native, ["-shared", *code])
    if not wasm.exists():
        compile_to(wasm, ["-msimd128", "-target", "wasm32-wasi", "-mexec-model=reactor", "-Wl,-z,stack-size=2097152",
                          *(f"-Wl,--export={name}" for name in EXPORTS), *code])
    return native, wasm


def compile_to(out: Path, extra: list[str]) -> None:
    if importlib.util.find_spec("ziglang") is None:
        raise RuntimeError('the C++ compiler is missing. It comes with the dev install: python -m pip install -e ".[dev]"')
    OUT.mkdir(exist_ok=True)
    half_done = out.with_stem(f"{out.stem}-{uuid.uuid4().hex[:8]}")
    cache = {f"ZIG_{k}_CACHE_DIR": str(OUT / "cache") for k in ("GLOBAL", "LOCAL")}
    done = subprocess.run([sys.executable, "-m", "ziglang", "c++", *FLAGS, "-o", str(half_done), *extra],
                          env={**os.environ, **cache}, capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(f"the C++ code did not build:\n{done.stderr}")
    half_done.replace(out)


@functools.cache
def library() -> ctypes.CDLL:
    lib = ctypes.CDLL(str(build()[0]))
    lib.street_fft2.argtypes, lib.street_fft2.restype = [P, I], None
    lib.street_match.argtypes, lib.street_match.restype = [P, P, I, P, P, I, P], None
    return lib
