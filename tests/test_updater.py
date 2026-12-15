import hashlib
import io
import json
import subprocess
import threading
from pathlib import Path
from unittest.mock import Mock
from zipfile import ZipFile

import pytest

import launcher
import updater

CURRENT = "v0.2.0"
NEW = "v0.10.0"
FILES = ("game.py", "launcher.py", "updater.py", "assets/pose.onnx", "runtime/python.exe")


def bundle(tag=NEW, extra=None):
    output = io.BytesIO()
    with ZipFile(output, "w") as archive:
        archive.writestr("Yaalmot/VERSION", tag)
        for name in FILES:
            archive.writestr("Yaalmot/" + name, b"example")
        if extra:
            archive.writestr(extra, b"bad")
    return output.getvalue()


def metadata(content):
    return {
        "tag_name": NEW,
        "draft": False,
        "prerelease": False,
        "assets": [
            {
                "name": updater.ASSET,
                "browser_download_url": f"https://github.com/Nampard/yaalmot/releases/download/{NEW}/Yaalmot-Windows-x64.zip",
                "size": len(content),
                "digest": "sha256:" + hashlib.sha256(content).hexdigest(),
            }
        ],
    }


@pytest.fixture
def root(tmp_path):
    root = tmp_path / "야알못 테스트"
    root.mkdir()
    (root / "VERSION").write_text(CURRENT, encoding="ascii")
    return root


@pytest.fixture
def dialog(monkeypatch):
    windows = Mock()
    monkeypatch.setattr(updater.ctypes, "windll", windows, raising=False)
    return windows.user32.MessageBoxW


def fake_network(monkeypatch, content, payload=None):
    requests = []
    data = metadata(content)

    def respond(request, timeout):
        if isinstance(request, str):
            assert request == data["assets"][0]["browser_download_url"]
            requests.append(request)
            return io.BytesIO(content if payload is None else payload)
        assert request.full_url == updater.LATEST
        requests.append(request.full_url)
        return io.BytesIO(json.dumps(data).encode())

    monkeypatch.setattr(updater, "urlopen", respond)
    return requests


def test_only_newer_stable_official_assets():
    data = metadata(bundle())
    assert updater.newer_release(data, CURRENT).tag == NEW
    assert updater.newer_release(data, NEW) is None
    assert updater.newer_release(data, "v1.0.0") is None
    for flag in ("draft", "prerelease"):
        assert updater.newer_release({**data, flag: True}, CURRENT) is None
    for key, value in [
        ("size", 0),
        ("digest", None),
        ("name", "source.zip"),
        ("browser_download_url", "https://example.org/fake"),
    ]:
        asset = {**data["assets"][0], key: value}
        assert updater.newer_release({**data, "assets": [asset]}, CURRENT) is None


@pytest.mark.parametrize("response", [OSError(), b"not JSON", b'{"draft":false}', b"null"])
def test_unavailable_check_starts_silently(response, root, dialog, monkeypatch):
    network = (
        Mock(side_effect=response)
        if isinstance(response, OSError)
        else Mock(return_value=io.BytesIO(response))
    )
    monkeypatch.setattr(updater, "urlopen", network)
    updater.main(root, CURRENT)
    dialog.assert_not_called()
    assert launcher.active_folder(root) == root


def test_slow_network_does_not_block_startup(monkeypatch):
    release = threading.Event()
    monkeypatch.setattr(updater, "CHECK_SECONDS", 0.01)

    def slow_response(*args, **kwargs):
        release.wait(2)
        return io.BytesIO(json.dumps(metadata(bundle())).encode())

    monkeypatch.setattr(updater, "urlopen", slow_response)
    try:
        assert updater.check(CURRENT) is None
    finally:
        release.set()


def test_decline_rechecks_next_launch_without_downloading(root, dialog, monkeypatch):
    requests = fake_network(monkeypatch, bundle())
    dialog.return_value = 7
    updater.main(root, CURRENT)
    updater.main(root, CURRENT)
    assert requests == [updater.LATEST, updater.LATEST]
    assert dialog.call_count == 2
    assert CURRENT in dialog.call_args.args[1] and NEW in dialog.call_args.args[1]
    assert not (root / ".updates").exists()


def test_accept_install_then_launch_once_and_use_new_updater_next_time(root, dialog, monkeypatch):
    requests = fake_network(monkeypatch, bundle())
    dialog.return_value = 6
    smoke = Mock()
    monkeypatch.setattr(updater.subprocess, "run", smoke)
    runs = []

    def run(folder, script, cwd):
        runs.append((folder, script, cwd))
        if script == "updater.py":
            updater.main(cwd, launcher.read_tag(folder))
        return 0

    monkeypatch.setattr(launcher, "run", run)
    assert launcher.main(root) == 0
    active = root / ".updates" / NEW
    assert launcher.active_folder(root) == active
    assert launcher.read_tag(root) == CURRENT
    assert launcher.main(root) == 0
    assert runs == [
        (root, "updater.py", root),
        (active, "game.py", active),
        (active, "updater.py", root),
        (active, "game.py", active),
    ]
    assert requests == [
        updater.LATEST,
        metadata(bundle())["assets"][0]["browser_download_url"],
        updater.LATEST,
    ]
    dialog.assert_called_once()
    smoke.assert_called_once()
    assert smoke.call_args.kwargs["check"]


@pytest.mark.parametrize("failure", ["short", "long", "digest", "tag", "runtime", "invalid_zip"])
def test_failed_update_leaves_original_and_removes_staging(root, dialog, monkeypatch, failure):
    content = bundle("v0.3.0" if failure == "tag" else NEW)
    if failure == "invalid_zip":
        content = b"invalid"
    payload = {"short": content[:-1], "long": content + b"x", "digest": b"x" * len(content)}.get(
        failure
    )
    fake_network(monkeypatch, content, payload)
    dialog.return_value = 6
    smoke = Mock(side_effect=subprocess.CalledProcessError(1, "python.exe"))
    monkeypatch.setattr(updater.subprocess, "run", smoke)
    updater.main(root, CURRENT)
    assert smoke.call_count == int(failure == "runtime")
    assert dialog.call_count == 2
    assert launcher.active_folder(root) == root
    assert not list((root / ".updates").iterdir())


@pytest.mark.parametrize(
    "name",
    [
        "../a",
        "Yaalmot/../x",
        r"Yaalmot/..\x",
        "Yaalmot/C:/x",
        "Yaalmot/CON.txt",
        "Yaalmot/Game.py",
        "Yaalmot/abc. /x",
    ],
)
def test_reject_invalid_windows_entries_before_extraction(tmp_path, name):
    with pytest.raises(ValueError, match="Invalid archive entry"):
        updater.unpack(io.BytesIO(bundle(extra=name)), tmp_path, NEW)
    assert not list(tmp_path.iterdir())


def test_failed_game_rolls_back_to_last_working_version(root, monkeypatch):
    updates = root / ".updates"
    for tag in ("v0.3.0", NEW):
        folder = updater.unpack(io.BytesIO(bundle(tag)), updates, tag)
        folder.rename(updates / tag)
    old = updates / "v0.3.0"
    run = Mock(side_effect=[0, 1, 0])
    monkeypatch.setattr(launcher, "run", run)
    assert launcher.main(root) == 0
    assert launcher.active_folder(root) == old
    run.assert_called_with(old, "game.py", old)


def test_build_version_is_stable():
    assert launcher.version(launcher.read_tag(Path(__file__).resolve().parents[1]))
