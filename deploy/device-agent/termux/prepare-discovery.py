"""Offline build of reviewed upstream pure Python DNS-SD wheel on Master.

Inputs are operator-downloaded, verified archives. Run in disposable build venv
with poetry-core==2.2.1, Python >=3.12. No source build on Android.
"""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

SOURCE = "2fca3578ef75cbb4d623b35679849b7dfbb2ed956910153039354d297e1910b9"
WHEEL = "1379c453768a14987db74e541c4468019d961534cb5edbf0f1599da3c8220b93"
NAME = "zeroconf-0.154.1-py3-none-any.whl"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(source, output):
    from importlib.metadata import version
    if version("poetry-core") != "2.2.1" or digest(source) != SOURCE:
        raise ValueError("Unreviewed build backend or source")
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        with tarfile.open(source, "r:gz") as archive:
            archive.extractall(root, filter="data")
        package = root / "zeroconf-0.154.1"
        toml = package / "pyproject.toml"
        old = '[tool.poetry.build]\ngenerate-setup-file = true\nscript = "build_ext.py"\n'
        text = toml.read_text()
        if text.count(old) != 1:
            raise ValueError("Unexpected build metadata")
        # Upstream supports pure Python. Omit only the optional Cython build
        # hook; unchanged Python sources and license are packaged.
        toml.write_text(text.replace(old, ""))
        subprocess.run([sys.executable, "-m", "pip", "wheel", "--no-index",
                        "--no-build-isolation", "--no-deps", "--wheel-dir", directory, str(package)],
                       env={**os.environ, "SOURCE_DATE_EPOCH": "1704067200"}, check=True)
        wheel = root / NAME
        if digest(wheel) != WHEEL:
            raise ValueError("Non-reproducible wheel; do not install")
        output.mkdir(parents=True, exist_ok=True)
        (output / NAME).write_bytes(wheel.read_bytes())


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: prepare-discovery.py verified-zeroconf.tar.gz output-directory")
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
