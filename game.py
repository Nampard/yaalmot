"""야알못 — 10구 웹캠 타격 게임."""

import os

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import time

import numpy as np
import pygame as pg

from batting import CENTER, COUNT, DEFAULT_REACH_CM, Point, Round
from ranking import MODES, NameInput, read_scores, register, score_path
from screen import (
    AGAIN,
    BACK,
    CAM,
    CANCEL,
    ERASE,
    KEEP,
    MOUSE,
    RANK,
    REGISTER,
    RESET,
    RESUME,
    RETURN,
    SAVE,
    START,
    Screen,
    keypad,
)


def make_sounds():
    if not pg.mixer.get_init():
        return {}

    def note(freq, duration=0.14, noise=0):
        t = np.arange(int(44100 * duration)) / 44100
        wave = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(4 * np.pi * freq * t)
        wave += noise * np.random.default_rng(7).uniform(-1, 1, len(t))
        return wave * np.exp(-3.5 * t / duration)

    def sound(*notes):
        a = np.clip(np.concatenate(notes) * 8000, -32000, 32000).astype(np.int16)
        if pg.mixer.get_init()[2] == 2:
            a = np.repeat(a[:, None], 2, axis=1)
        return pg.sndarray.make_sound(a)

    crack = note(250, 0.1, 2.5)
    return {
        "pitch": sound(note(160, 0.12, 0.6)),
        "out": sound(note(196), note(147, 0.26)),
        "hit": sound(crack, note(659), note(880, 0.25)),
        "hr": sound(crack, *(note(n) for n in [523, 659, 784, 1047, 1319, 1568]), note(2093, 0.4)),
    }


class App:
    def __init__(self):
        self.stage = "menu"
        self.game = Round()
        self.running = True
        self.score_file = score_path()
        self.confirm_reset = False
        self.mode = MODES[0]
        self.saved_rank = None

        self.pointer = (0, 0)
        self.drag = False
        self.cam = None
        self.cam_error = ""
        self.reading = None
        self.index = 0
        self.marker = False
        self.reach_cm = DEFAULT_REACH_CM
        self.delay = 50
        self.accept_after = 0
        self.last_valid = -100
        self.hold = None
        self.sounds = make_sounds()
        self.sound = bool(self.sounds)

    def play_sound(self, key):
        if self.sound and key in self.sounds:
            self.sounds[key].play()

    def close_cam(self):
        if self.cam:
            self.cam.close()
        self.cam = None
        self.cam_error = ""
        self.reset_tracking()

    def reset_tracking(self, now=0):
        self.accept_after = now
        self.reading = None
        self.last_valid = -100
        self.hold = None
        if self.cam:
            self.cam.results.clear()

    def setup(self):
        self.close_cam()
        self.stage = "setup"
        try:
            from vision import Camera
        except (ImportError, OSError):
            self.cam_error = "캠 모듈 로드 실패 · Esc 후 마우스 연습 가능"
            return
        self.cam = Camera(self.index, self.marker, self.reach_cm, self.game.left_handed)

    def ready(self, now):
        return bool(self.cam and not self.cam.error and now - self.last_valid < 0.75)

    def hold_fraction(self, now):
        if self.hold is None or now - self.last_valid > 0.18:
            return 0.0
        return min(1.0, (self.last_valid - self.hold) / 2)

    def status(self, now):
        if self.cam_error:
            return self.cam_error
        if self.cam.error:
            return self.cam.error
        if not self.reading:
            return "카메라를 준비하고 있습니다"
        if now - self.reading.t > 0.7:
            return "영상이 멈췄어요. C 키를 눌러 주세요."
        return self.reading.status

    def pitch(self, now, retry=False):
        self.game.pitch(now, retry)
        self.drag = False
        self.sounded = None

    def start(self, now):
        self.saved_rank = None
        self.mode = (MODES[1] if self.marker else MODES[0]) if self.cam else MODES[2]
        self.game = Round(left_handed=self.game.left_handed)
        self.stage = "play"
        self.pitch(now)

    def home(self):
        self.close_cam()
        self.saved_rank = None
        self.stage = "menu"

    def resume(self, now):
        self.stage = "play"
        if self.game.result:
            self.game.finished = now
        else:
            self.pitch(now, True)

    def show_board(self, from_end=False):
        self.from_end = from_end
        self.rank_error = ""
        try:
            self.scores = read_scores(self.score_file)
        except (OSError, ValueError):
            self.scores = []
            self.rank_error = "랭킹 파일을 읽을 수 없습니다."
        self.stage = "board"

    def board_event(self, key, click):
        if self.confirm_reset:
            if key == pg.K_ESCAPE or (click and KEEP.collidepoint(self.pointer)):
                self.confirm_reset = False
            elif key == pg.K_y or (click and ERASE.collidepoint(self.pointer)):
                self.confirm_reset = False
                try:
                    self.score_file.unlink(missing_ok=True)
                except OSError:
                    self.rank_error = "초기화 실패 · 파일 권한을 확인하세요"
                    return
                self.scores = []
                self.rank_error = ""
                if self.from_end:
                    self.saved_rank = -1  # Already submitted, even after clearing the board.
            return
        if self.scores and (key == pg.K_DELETE or (click and RESET.collidepoint(self.pointer))):
            self.confirm_reset = True
            return
        if key in (pg.K_ESCAPE, pg.K_RETURN) or (click and RETURN.collidepoint(self.pointer)):
            self.stage = "end" if self.from_end else "menu"

    def entry_event(self, e, click):
        key = e.key if e.type == pg.KEYDOWN else None
        entry = self.entry
        if e.type == pg.TEXTEDITING:
            entry.pending = e.text
        elif e.type == pg.TEXTINPUT:
            entry.pending = ""
            for char in e.text:
                entry.press(char)
        elif key == pg.K_ESCAPE or (click and CANCEL.collidepoint(self.pointer)):
            if pg.display.get_init():
                pg.key.stop_text_input()
            self.stage = "end"
        elif entry.pending:
            return
        elif key in (pg.K_RETURN, pg.K_KP_ENTER) or (click and SAVE.collidepoint(self.pointer)):
            name = entry.name.strip()
            if not name:
                return
            try:
                self.scores, self.saved_rank = register(
                    self.score_file, self.mode, name, self.game.score
                )
            except (OSError, ValueError):
                self.rank_error = "저장 실패 · 파일과 권한을 확인하세요"
                return
            if pg.display.get_init():
                pg.key.stop_text_input()
            self.from_end = True
            self.stage = "board"
        elif key == pg.K_BACKSPACE:
            entry.press("지우기")
        elif click:
            for label, rect in keypad(entry):
                if rect.collidepoint(self.pointer):
                    entry.press(" " if label == "띄어쓰기" else label)
                    break

    def event(self, e, now):
        if e.type == pg.QUIT:
            self.running = False
            return
        if e.type == pg.WINDOWFOCUSLOST:
            self.drag = False
            if self.stage == "play":
                self.stage = "pause"
        # SDL may also send a synthetic mouse press for the same finger.
        if e.type == pg.FINGERDOWN and self.stage != "play":
            e = pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=(int(e.x * 1280), int(e.y * 720)))
        elif e.type == pg.MOUSEBUTTONDOWN and getattr(e, "touch", False) and self.stage != "play":
            return
        if hasattr(e, "pos"):
            self.pointer = e.pos
        click = e.type == pg.MOUSEBUTTONDOWN and e.button == 1
        if self.stage == "entry":
            self.entry_event(e, click)
            return
        if e.type == pg.MOUSEBUTTONUP and e.button == 1:
            if self.drag and self.stage == "play":
                self.swipe(now)
            self.drag = False
        if e.type == pg.MOUSEMOTION and self.stage == "play" and self.drag:
            self.swipe(now)
        if not click and e.type != pg.KEYDOWN:
            return
        key = e.key if not click else None
        if key == pg.K_F11:
            pg.display.toggle_fullscreen()

        elif self.stage == "board":
            self.board_event(key, click)
        elif key == pg.K_m:
            self.sound = bool(self.sounds) and not self.sound
        elif key == pg.K_b and self.stage in ("menu", "setup"):
            self.game.left_handed = not self.game.left_handed
            if self.cam:
                self.cam.left_handed = self.game.left_handed
                self.reset_tracking(now)
        elif self.stage == "menu":
            if key == pg.K_ESCAPE:
                self.running = False
            elif key in [pg.K_1, pg.K_RETURN] or (click and CAM.collidepoint(e.pos)):
                self.setup()
            elif key == pg.K_2 or (click and MOUSE.collidepoint(e.pos)):
                self.start(now)
            elif key == pg.K_3 or (click and RANK.collidepoint(e.pos)):
                self.show_board()
        elif self.stage == "setup":
            if key == pg.K_ESCAPE:
                self.home()
            elif key == pg.K_c:
                self.index = (self.index + 1) % 4
                self.setup()
            elif self.cam and (
                key == pg.K_t or (self.marker and key in (pg.K_MINUS, pg.K_EQUALS, pg.K_PLUS))
            ):
                if key == pg.K_t:
                    self.marker = not self.marker
                    self.cam.marker = self.marker
                else:
                    self.reach_cm = min(
                        100, max(25, self.reach_cm + (-1 if key == pg.K_MINUS else 1))
                    )
                    self.cam.reach_cm = self.reach_cm
                self.reset_tracking(now)
            elif self.ready(now) and (
                key in (pg.K_SPACE, pg.K_RETURN) or (click and START.collidepoint(e.pos))
            ):
                self.start(now)
        elif self.stage == "play":
            if key in (pg.K_ESCAPE, pg.K_p):
                self.stage = "pause"
                self.drag = False
            elif key == pg.K_c and self.cam and self.game.started is None:
                self.setup()
                if self.cam:
                    self.stage = "play"
            elif click and not self.cam and not self.game.result:
                self.game.trail.clear()
                self.drag = True
                self.swipe(now)
        elif self.stage == "pause":
            if key in (pg.K_p, pg.K_RETURN, pg.K_SPACE) or (click and RESUME.collidepoint(e.pos)):
                self.resume(now)
            elif key == pg.K_ESCAPE or (click and AGAIN.collidepoint(e.pos)):
                self.home()
        elif self.stage == "end":
            if key == pg.K_r or (click and REGISTER.collidepoint(e.pos)):
                if self.saved_rank is not None:
                    self.show_board(True)
                else:
                    self.entry = NameInput()
                    self.rank_error = ""
                    self.stage = "entry"
                    if pg.display.get_init():
                        pg.key.start_text_input()
                        pg.key.set_text_input_rect(pg.Rect(192, 125, 720, 60))
            elif key == pg.K_ESCAPE or (click and BACK.collidepoint(e.pos)):
                self.home()
            elif key in (pg.K_RETURN, pg.K_SPACE) or (click and AGAIN.collidepoint(e.pos)):
                if self.web_round:
                    self.setup()
                else:
                    self.start(now)
        if self.cam and key in (pg.K_LEFT, pg.K_RIGHT):
            self.delay = max(0, min(200, self.delay + (10 if key == pg.K_RIGHT else -10)))
            self.game.trail.clear()

    def swipe(self, now):
        self.game.sample(Point(now, *self.pointer), now)

    def update(self, now):
        g = self.game
        if self.cam:
            while self.cam.results:
                r = self.cam.results.popleft()
                if r.t < self.accept_after:
                    continue
                self.reading = r
                if r.point is None or now - r.t > 0.45:
                    if now - self.last_valid > 0.18:
                        self.hold = None
                    continue
                if self.stage == "setup":
                    if abs(r.point.x - CENTER[0]) < 53 and abs(r.point.y - CENTER[1]) < 47:
                        if self.hold is None or r.t - self.last_valid > 0.18:
                            self.hold = r.t
                    else:
                        self.hold = None
                self.last_valid = r.t
                if self.stage == "play" and g.started is not None:
                    p = r.point
                    g.sample(Point(p.t - self.delay / 1000, p.x, p.y), now)
        if self.stage == "setup" and self.ready(now) and self.hold_fraction(now) >= 1:
            self.start(now)
            return
        if self.stage != "play":
            return
        if g.result:
            if self.sounded != "result":
                self.play_sound(
                    "hr" if g.result.points == 500 else "hit" if g.result.points else "out"
                )
                self.sounded = "result"
            if now - g.finished > 2.25:
                if len(g.history) >= COUNT:
                    self.web_round = bool(self.cam)
                    self.close_cam()
                    self.stage = "end"
                else:
                    self.pitch(now)
            return
        if self.cam:
            if self.cam.error or now - self.last_valid > 0.5:
                g.started = None
                return
            if g.started is None:
                self.pitch(now, True)
        if now >= g.release and self.sounded is None:
            self.play_sound("pitch")
            self.sounded = "pitch"
        g.tick(now, 0.2 + self.delay / 1000 if self.cam else 0)


def main():
    pg.mixer.pre_init(44100, -16, 2, 512)
    pg.init()
    pg.display.set_caption("야알못")
    display = pg.display.set_mode((1280, 720), pg.SCALED | pg.RESIZABLE, vsync=1)
    pg.display.set_allow_screensaver(False)
    pg.key.stop_text_input()
    view = Screen()
    app = App()
    clock = pg.time.Clock()
    try:
        while app.running:
            now = time.monotonic()
            for e in pg.event.get():
                app.event(e, now)
            app.update(now)
            display.blit(view.render(app, now), (0, 0))
            pg.display.flip()
            clock.tick(120)
    finally:
        app.close_cam()
        pg.quit()


if __name__ == "__main__":
    main()
