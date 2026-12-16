"""Build a portable Windows x64 ZIP from official embedding files and wheels."""

import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from urllib.request import urlretrieve
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parents[1]
cache = root / ".build"
cache.mkdir(exist_ok=True)
out = root / "dist/Yaalmot-Windows-x64.zip"
out.parent.mkdir(exist_ok=True)
base = "Yaalmot/"
python_url = "https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip"
hashes = {
    "python.zip": "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3",
    "numpy-2.2.6-cp312-cp312-win_amd64.whl": "c1f9540be57940698ed329904db803cf7a402f3fc200bfe599334c9bd84a40b2",
    "opencv_python-4.12.0.88-cp37-abi3-win_amd64.whl": "d98edb20aa932fd8ebd276a72627dad9dc097695b3d435a4257557bbb49a79d2",
    "pygame_ce-2.5.6-cp312-cp312-win_amd64.whl": "2759a2e83234cb276edb16ea6fa858736bbe64977ba35e0f83844c255ba846e7",
}
if not (cache / "python.zip").exists():
    urlretrieve(python_url, cache / "python.zip")
if any(not (cache / k).exists() for k in hashes if k.endswith(".whl")):
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "download",
            "--only-binary=:all:",
            "--platform",
            "win_amd64",
            "--python-version",
            "3.12",
            "--implementation",
            "cp",
            "--abi",
            "cp312",
            "-d",
            str(cache),
            "-r",
            str(root / "requirements.txt"),
        ],
        check=True,
    )
for name, digest in hashes.items():
    if sha256((cache / name).read_bytes()).hexdigest() != digest:
        raise ValueError("Unexpected checksum: " + name)
with ZipFile(out, "w", ZIP_DEFLATED, compresslevel=5) as bundle:
    for pattern in [
        "*.py",
        "VERSION",
        "requirements.txt",
        "README.md",
        "AGENTS.md",
        "play.command",
        "docs/adr/*.md",
        "pytest.ini",
        "assets/*",
        "docs/*.png",
        "docs/*.gif",
        "tools/*.py",
        "tests/*.py",
    ]:
        for f in root.glob(pattern):
            if f.is_file():
                bundle.write(f, base + f.relative_to(root).as_posix())
    bundle.writestr(base + "play.bat", (root / "play.bat").read_text().replace("\n", "\r\n"))
    for archive in hashes:
        with ZipFile(cache / archive) as z:
            for name in z.namelist():
                if name == "python312._pth":
                    continue
                bundle.writestr(base + "runtime/" + name, z.read(name))
    bundle.writestr(base + "runtime/python312._pth", "python312.zip\r\n.\r\n..\r\n")
with ZipFile(out) as z:
    assert z.testzip() is None
    assert len(set(z.namelist())) == len(z.namelist())
    for path in [
        "play.bat",
        "VERSION",
        "launcher.py",
        "updater.py",
        "runtime/_ssl.pyd",
        "runtime/_ctypes.pyd",
        "game.py",
        "ranking.py",
        "title_art.py",
        "pitcher.py",
        "docs/adr/README.md",
        "assets/pose.onnx",
        "runtime/python.exe",
        "runtime/python312.zip",
        "runtime/cv2/cv2.pyd",
        "runtime/pygame/SDL2.dll",
        "runtime/numpy/__init__.py",
    ]:
        assert z.getinfo(base + path).file_size
print(out)
