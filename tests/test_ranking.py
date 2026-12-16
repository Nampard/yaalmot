from types import SimpleNamespace

import pygame as pg
import pytest

from batting import Result
from game import App
from ranking import MODES, NameInput, compose, read_scores, register
from screen import (
    CANCEL,
    ERASE,
    KEEP,
    RANK,
    REGISTER,
    RESET,
    RETURN,
    SAVE,
    Screen,
    keypad,
)


def send(app, kind, **fields):
    app.event(pg.event.Event(kind, **fields), 10)


def press(app, key):
    send(app, pg.KEYDOWN, key=key)


def tap(app, rect):
    x, y = rect.center
    send(app, pg.FINGERDOWN, x=x / 1280, y=y / 720)
    send(app, pg.MOUSEBUTTONDOWN, button=1, pos=(x, y), touch=True)


def click(app, rect):
    send(app, pg.MOUSEBUTTONDOWN, button=1, pos=rect.center)


def finished(tmp_path, mode):
    app = App()
    app.score_file = tmp_path / "랭킹" / "scores.json"
    if mode != "마우스":
        app.cam = SimpleNamespace(close=lambda: None, results=[])
        app.marker = mode == "폼 배트"
    app.start(0)
    app.game.result = Result("안타", "", 100)
    app.game.history = [app.game.result] * 10
    app.game.finished = 1
    app.update(5)
    assert app.stage == "end" and app.cam is None
    return app


def test_top_ten_shared_and_stable_ties(tmp_path):
    path = tmp_path / "scores.json"
    for i in range(11):
        register(path, MODES[i % 3], str(i), i * 100)
    rows = read_scores(path)
    assert [row["score"] for row in rows] == list(range(1000, 0, -100))
    assert {row["mode"] for row in rows} == set(MODES)
    assert register(path, "손목", "late", 100)[1] == 10
    assert read_scores(path) == rows
    assert register(path, "폼 배트", "same", 1000)[1] == 1
    assert read_scores(path)[0] == rows[0]


@pytest.mark.parametrize("mode", MODES)
def test_keyboard_ime_and_single_registration(tmp_path, mode):
    app = finished(tmp_path, mode)
    press(app, pg.K_r)
    press(app, pg.K_RETURN)
    assert not app.score_file.exists()
    send(app, pg.TEXTINPUT, text="AB")
    send(app, pg.TEXTEDITING, text="한")
    press(app, pg.K_RETURN)
    assert app.stage == "entry"
    send(app, pg.TEXTINPUT, text="한글")
    press(app, pg.K_BACKSPACE)
    press(app, pg.K_RETURN)
    assert app.stage == "board" and app.saved_rank == 0
    press(app, pg.K_ESCAPE)
    press(app, pg.K_r)
    assert app.stage == "board"
    fresh = App()
    fresh.score_file = app.score_file
    press(fresh, pg.K_3)
    assert fresh.scores == [{"name": "AB한", "mode": mode, "score": 1000}]


def test_finger_and_mouse_keypad(tmp_path):
    app = finished(tmp_path, "마우스")
    tap(app, REGISTER)
    for label in [*"ㅎㅗㅁㄹㅓㄴㅇㅗㅏㅇ", "한/영", "A", "B", "지우기", "3"]:
        tap(app, dict(keypad(app.entry))[label])
    assert app.entry.name == "홈런왕A3"
    click(app, dict(keypad(app.entry))["Z"])
    click(app, SAVE)
    assert app.scores[0]["name"] == "홈런왕A3Z"
    tap(app, RETURN)
    press(app, pg.K_ESCAPE)
    tap(app, RANK)
    assert app.stage == "board" and app.saved_rank is None


def test_cancel_and_broken_file(tmp_path):
    app = finished(tmp_path, "손목")
    click(app, REGISTER)
    click(app, CANCEL)
    assert app.stage == "end" and not app.score_file.exists()
    app.score_file.parent.mkdir()
    app.score_file.write_bytes(b"{broken")
    click(app, REGISTER)
    send(app, pg.TEXTINPUT, text="ACE")
    click(app, SAVE)
    assert app.stage == "entry" and app.rank_error
    assert app.score_file.read_bytes() == b"{broken"


def test_hangul_and_length():
    assert compose("ㅇㅑㅇㅏㄹㅁㅗㅅ") == "야알못"
    assert compose("ㄷㅏㄺㅇㅣ") == "닭이"
    assert compose("ㅇㅣㄹㄱㅓ") == "일거"
    entry = NameInput()
    entry.press("0123456789ABC")
    assert entry.name == "0123456789"


def test_rank_screens(tmp_path):
    pg.font.init()
    view = Screen()
    app = finished(tmp_path, "손목")
    click(app, REGISTER)
    send(app, pg.TEXTINPUT, text="안타")
    assert view.render(app, 10).get_size() == (1280, 720)
    click(app, SAVE)
    assert view.render(app, 10).get_size() == (1280, 720)


def test_clear_board_requires_confirmation_and_persists(tmp_path):
    app = finished(tmp_path, "손목")
    for mode in MODES:
        register(app.score_file, mode, "A", 100)
    app.show_board()
    tap(app, RESET)
    assert app.confirm_reset
    press(app, pg.K_RETURN)
    assert app.confirm_reset
    tap(app, KEEP)
    assert not app.confirm_reset and len(read_scores(app.score_file)) == 3
    press(app, pg.K_DELETE)
    press(app, pg.K_ESCAPE)
    assert app.stage == "board" and not app.confirm_reset
    click(app, RESET)
    tap(app, ERASE)
    assert not app.confirm_reset and not app.scores
    app.show_board()
    tap(app, RESET)
    assert not app.confirm_reset and not app.scores and not app.score_file.exists()


def test_failed_reset_keeps_visible_scores(tmp_path, monkeypatch):
    app = finished(tmp_path, "손목")
    register(app.score_file, "손목", "A", 100)
    app.show_board()

    def deny(path, **kwargs):
        raise PermissionError

    monkeypatch.setattr(type(app.score_file), "unlink", deny)
    press(app, pg.K_DELETE)
    press(app, pg.K_y)
    assert app.rank_error and app.scores == read_scores(app.score_file)
