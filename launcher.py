"""Stable entry point for the portable Windows ZIP. Never replace a running runtime."""

import re
import subprocess
from pathlib import Path
from uuid import uuid4


def version(tag):
    if not re.fullmatch(r"v[0-9]{1,8}\.[0-9]{1,8}\.[0-9]{1,8}", tag):
        raise ValueError("Invalid release tag")
    return tuple(map(int, tag[1:].split(".")))


def read_tag(folder):
    return (folder / "VERSION").read_text(encoding="ascii").strip()


def active_folder(root):
    best = root
    try:
        highest = version(read_tag(root))
        for folder in (root / ".updates").glob("v*"):
            try:
                number = version(folder.name)
                if number <= highest or read_tag(folder) != folder.name:
                    continue
                if all(
                    (folder / f).is_file() for f in ("runtime/python.exe", "updater.py", "game.py")
                ):
                    best, highest = folder, number
            except (OSError, ValueError):
                continue
    except (OSError, ValueError):
        pass
    return best


def run(folder, script, cwd):
    return subprocess.run(
        [folder / "runtime/python.exe", "-B", folder / script], cwd=cwd, check=False
    ).returncode


def main(root):
    current = active_folder(root)
    try:
        # Each release runs its own updater with its own Python, from the original ZIP root.
        run(current, "updater.py", root)
    except OSError:
        pass
    selected = active_folder(root)
    print("야알못 실행 중…", flush=True)
    try:
        result = run(selected, "game.py", selected)
    except OSError:
        result = 1
    if result and selected != root:
        # Leave files intact for diagnosis. Ignore the failed build on subsequent launches.
        try:
            selected.rename(selected.with_name(selected.name + ".failed-" + uuid4().hex[:8]))
        except OSError:
            pass
        fallback = active_folder(root)
        if fallback == selected:
            fallback = root
        print("새 버전을 열 수 없어 이전 버전을 실행합니다.", flush=True)
        return run(fallback, "game.py", fallback)
    return result


if __name__ == "__main__":
    raise SystemExit(main(Path(__file__).resolve().parent))
