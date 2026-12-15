"""Check the public GitHub release before starting the portable Windows game."""

import ctypes
import hashlib
import json
import re
import stat
import subprocess
import tempfile
import threading
from dataclasses import dataclass
from http.client import HTTPException
from pathlib import Path, PureWindowsPath
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile

from launcher import read_tag, version

REPO = "Nampard/yaalmot"
LATEST = f"https://api.github.com/repos/{REPO}/releases/latest"
ASSET = "Yaalmot-Windows-x64.zip"
CHECK_SECONDS = 4
MB = 1024 * 1024


@dataclass(frozen=True)
class Release:
    tag: str
    size: int
    digest: str

    @property
    def url(self):
        return f"https://github.com/{REPO}/releases/download/{self.tag}/{ASSET}"


def newer_release(data, current):
    if data["draft"] or data["prerelease"]:
        return None
    tag = data["tag_name"]
    if version(tag) <= version(current):
        return None
    for asset in data["assets"]:
        if asset["name"] != ASSET:
            continue
        release = Release(tag, asset["size"], asset["digest"])
        if (
            asset["browser_download_url"] == release.url
            and 0 < release.size <= 512 * MB
            and isinstance(release.digest, str)
            and re.fullmatch("sha256:[0-9a-f]{64}", release.digest)
        ):
            return release
    return None


def check(current):
    # Socket timeouts alone don't bound DNS lookup time. Never wait for a late result.
    found = None

    def lookup():
        nonlocal found
        try:
            request = Request(LATEST, headers={"User-Agent": "Yaalmot-Windows"})
            with urlopen(request, timeout=CHECK_SECONDS) as response:
                found = newer_release(json.loads(response.read(MB)), current)
        except (OSError, HTTPException, ValueError, TypeError, KeyError):
            # Offline, rate limited or unexpected metadata: start the installed game.
            return

    worker = threading.Thread(target=lookup, daemon=True)
    worker.start()
    worker.join(CHECK_SECONDS)
    return found


def ask(current, release):
    message = (
        f"새 버전 {release.tag}을 사용할 수 있습니다.\n현재 버전은 {current}입니다.\n\n"
        f"GitHub에서 약 {release.size / 1_000_000:.0f} MB를 내려받아 업데이트할까요?\n"
        "‘예’를 누르면 설치 후 새 버전이 바로 실행됩니다.\n"
        "‘아니요’를 누르면 지금 버전으로 플레이합니다."
    )
    # MB_YESNO | MB_ICONQUESTION | MB_DEFBUTTON2 | MB_SETFOREGROUND, IDYES
    return ctypes.windll.user32.MessageBoxW(None, message, "야알못 업데이트", 0x10000 | 0x124) == 6


def download(release, destination):
    digest = hashlib.sha256()
    received = 0
    with urlopen(release.url, timeout=20) as response, destination.open("xb") as output:
        while chunk := response.read(MB):
            received += len(chunk)
            if received > release.size:
                raise ValueError("Oversized download")
            digest.update(chunk)
            output.write(chunk)
            print(
                f"\r야알못 {release.tag} 다운로드 중… {received * 100 // release.size}%",
                end="",
                flush=True,
            )
    if received != release.size or f"sha256:{digest.hexdigest()}" != release.digest:
        raise ValueError("Incomplete or corrupted download")


def unpack(archive, stage, tag):
    with ZipFile(archive) as bundle:
        entries = bundle.infolist()
        if len(entries) > 20000 or sum(item.file_size for item in entries) > 1024 * MB:
            raise ValueError("Unexpected archive size")
        seen = set()
        for item in entries:
            name = item.orig_filename
            parts = name.removesuffix("/").split("/")
            if (
                parts[0] != "Yaalmot"
                or name.casefold() in seen
                or stat.S_ISLNK(item.external_attr >> 16)
                or any(
                    not re.fullmatch(r"[a-zA-Z0-9_. -]+", part)
                    or part.endswith((".", " "))
                    or PureWindowsPath(part).is_reserved()
                    for part in parts
                )
            ):
                raise ValueError("Invalid archive entry")
            seen.add(name.casefold())
        bundle.extractall(stage)
    folder = stage / "Yaalmot"
    if read_tag(folder) != tag:
        raise ValueError("Version mismatch")
    for path in ("launcher.py", "updater.py", "game.py", "assets/pose.onnx", "runtime/python.exe"):
        if not (folder / path).is_file():
            raise ValueError(f"Missing {path}")
    return folder


def install(root, release):
    updates = root / ".updates"
    updates.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=updates) as work:
        stage = Path(work)
        archive = stage / ASSET
        download(release, archive)
        print("\n설치 파일과 게임 실행 환경을 확인하고 있습니다…", flush=True)
        folder = unpack(archive, stage, release.tag)
        subprocess.run(
            [
                folder / "runtime/python.exe",
                "-B",
                "-c",
                "import game, updater, vision; vision.Pose()",
            ],
            cwd=folder,
            timeout=30,
            check=True,
        )
        # Only a complete, tested directory is visible to the launcher.
        folder.rename(updates / release.tag)


def main(root, current):
    print(f"야알못 {current} 업데이트 확인 중…", flush=True)
    release = check(current)
    if release and ask(current, release):
        try:
            install(root, release)
            print(f"야알못 {release.tag} 업데이트 완료", flush=True)
        except (
            OSError,
            HTTPException,
            ValueError,
            BadZipFile,
            subprocess.SubprocessError,
            RuntimeError,
        ) as error:
            print(f"\n업데이트 실패 ({error})", flush=True)
            ctypes.windll.user32.MessageBoxW(
                None,
                "업데이트를 완료하지 못했습니다.\n인터넷 연결과 폴더 쓰기 권한, 남은 디스크 공간을 확인해 주세요.\n\n현재 버전으로 실행합니다.",
                "야알못 업데이트",
                0x30,
            )


if __name__ == "__main__":
    main(Path.cwd(), read_tag(Path(__file__).resolve().parent))
