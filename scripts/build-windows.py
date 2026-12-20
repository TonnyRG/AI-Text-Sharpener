"""Build the standalone x64 Windows ZIP on Windows or Linux (Python >=3.12 + uv)."""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
NAME = "AI-Text-Sharpener-Windows-x64"
PYTHON = ("https://www.python.org/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip",
          "9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38")
NODE = ("https://nodejs.org/dist/v22.24.0/node-v22.24.0-win-x64.zip",
        "4263b6f719b291ceec663d4416100e745429f3981e76eb97d362409e635e3366")
MATHJAX = ("https://registry.npmjs.org/mathjax-full/-/mathjax-full-3.2.2.tgz",
           "d8f080d2e4bdfb75284aac34d5eff155002eca47798b1d4e4bde31453e653f87")


def digest(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fetch(url, checksum):
    cache = DIST / "downloads"
    cache.mkdir(parents=True, exist_ok=True)
    file = cache / url.split("/")[-1]
    if not file.is_file() or digest(file) != checksum:
        with urllib.request.urlopen(url, timeout=120) as response, file.open("wb") as target:
            shutil.copyfileobj(response, target)
        if digest(file) != checksum:
            raise ValueError(f"Checksum mismatch for {file.name}")
    return file


def build(app):
    runtime = app / "runtime"
    with zipfile.ZipFile(fetch(*PYTHON)) as python:
        python.extractall(runtime)
    (runtime / "python313._pth").write_text(
        "python313.zip\n.\nLib/site-packages\nimport site\n", encoding="ascii")
    packages = runtime / "Lib/site-packages"
    subprocess.run(["uv", "pip", "install", "--python-platform", "windows",
                    "--python-version", "3.13", "--only-binary", ":all:", "--no-deps",
                    "--target", str(packages), "-r", str(ROOT / "requirements-windows.lock.txt")],
                   check=True)
    # No build-machine entry points or editable links in the portable app.
    for name in ("bin", "Scripts"):
        if (packages / name).is_dir():
            shutil.rmtree(packages / name)
    shutil.copytree(ROOT / "src/ai_text_sharpener", packages / "ai_text_sharpener",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    formula = runtime / "formula"
    formula.mkdir()
    with zipfile.ZipFile(fetch(*NODE)) as node:
        for name in ("node.exe", "LICENSE"):
            (formula / name).write_bytes(node.read("node-v22.24.0-win-x64/" + name))
    with tarfile.open(fetch(*MATHJAX)) as mathjax:
        files = [m for m in mathjax if m.isfile() and (
            m.name.startswith("package/js/") or m.name in {"package/LICENSE", "package/package.json"})]
        mathjax.extractall(formula / "mathjax", members=files, filter="data")
    (app / "Start Studio.cmd").write_text(
        '@echo off\nsetlocal\nchcp 65001 >nul\ntitle AI Text Sharpener Studio\n'
        '"%~dp0runtime\\python.exe" -X utf8 -m ai_text_sharpener.studio --reuse\n'
        'if errorlevel 1 pause\n', encoding="ascii", newline="\r\n")
    shutil.copyfile(ROOT / "LICENSE", app / "LICENSE.txt")
    (app / "README.txt").write_text((ROOT / "docs/windows.md").read_text(encoding="utf-8"),
                                    encoding="utf-8-sig", newline="\r\n")


def main():
    DIST.mkdir(exist_ok=True)
    archive = DIST / (NAME + ".zip")
    with tempfile.TemporaryDirectory() as temp:
        app = Path(temp) / NAME
        build(app)
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as output:
            for path in sorted(app.rglob("*")):
                if path.is_file():
                    output.write(path, path.relative_to(app.parent))
    checksum = digest(archive) + "  " + archive.name
    archive.with_suffix(".zip.sha256").write_text(checksum + "\n", encoding="ascii")
    print(checksum)


if __name__ == "__main__":
    main()
