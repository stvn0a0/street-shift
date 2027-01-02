"""An installed copy must be able to build the matcher, so the wheel needs the C++ files too."""

import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from core import build


def test_the_wheel_holds_the_cpp_files(tmp_path, monkeypatch):
    for name in ("core", "streetshift", "eval"):
        shutil.copytree(name, tmp_path / name, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy("pyproject.toml", tmp_path)
    done = subprocess.run([sys.executable, "-c", "from setuptools.build_meta import build_wheel; build_wheel('out')"],
                          cwd=tmp_path, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    inside = zipfile.ZipFile(next((tmp_path / "out").glob("*.whl"))).namelist()
    assert {f"core/{p.name}" for p in Path("core").glob("*.[ch]pp")} == {n for n in inside if n.endswith((".cpp", ".hpp"))}
    monkeypatch.setattr(build.importlib.util, "find_spec", lambda name: None)  # a plain install has no compiler, and says how to get it
    with pytest.raises(RuntimeError, match=r"compiler is missing.*\.\[dev\]"):
        build.compile_to(tmp_path / "street.so", [])
