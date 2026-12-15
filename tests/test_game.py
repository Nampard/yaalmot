from collections import deque
from itertools import pairwise
from types import SimpleNamespace

import numpy as np
import pygame as pg
import pytest

from batting import BALL_RADIUS, BARREL_RADIUS, CENTER, COUNT, Point, Round, judge
from game import App
from screen import Screen
from stadium import RELEASE
from vision import Pose, Tracker


@pytest.mark.parametrize(
    "dt,y,kind",
    [
        (0, 0, "홈런"),
        (0.08, 0, "2루타"),
        (-0.11, -11, "안타"),
        (0.15, 0, "파울"),
        (0.01, 41, "파울"),
        (0.18, 0, "헛스윙"),
        (-0.21, 0, "헛스윙"),
        (0, -70, "헛스윙"),
    ],
)
@pytest.mark.parametrize("direction", [-1, 1])
def test_sweep(dt, y, kind, direction):
    g = Round()
    g.pitch(42)
    for i in (-1, 1, 2, 3):
        t = g.arrival + dt + i * 0.05
        g.sample(Point(t, CENTER[0] + direction * i * 60, CENTER[1] + y), t + 0.065)
    assert g.result.name == kind
    assert len(g.history) == 1
    assert g.result.offset == pytest.approx(dt)


def test_tracking_gap_vertical_motion_and_jitter():
    g = Round()
    g.pitch(2)
    for dt, x, y in [
        (-0.4, 490, CENTER[1]),
        (-0.11, 641, CENTER[1]),
        (-0.09, 638, CENTER[1] - 1),
        (-0.07, 644, CENTER[1]),
        (-0.03, 644, CENTER[1] - 99),
        (0.02, 644, CENTER[1] + 66),
    ]:
        t = g.arrival + dt
        g.sample(Point(t, x, y), t)
    assert g.result is None
    g.tick(g.arrival + 0.30)
    assert g.result.name == "스트라이크"


def test_model_loads():
    assert Pose().detect(np.zeros((480, 640, 3), np.uint8)) is None


def pose():
    j = np.zeros((17, 3), np.float32)
    j[5:7] = [[244, 131, 1], [396, 131, 1]]
    j[11:13] = [[275, 351, 1], [365, 351, 1]]
    j[9:11] = [[312, 230, 1], [328, 230, 1]]
    return j


@pytest.mark.parametrize("marker", [False, True])
def test_camera_to_contact(marker):
    tracker = Tracker()
    a = App()
    a.cam = SimpleNamespace(results=deque(), error="")
    a.stage = "setup"
    j = pose()

    def send(t, x):
        im = np.zeros((480, 640, 3), np.uint8)
        j[9:11, 0] = [x - 8, x + 8]
        if marker:
            j[9:11, 0] -= 92
            im[221:240, x - 9 : x + 10] = (160, 12, 245)
        reading = tracker.read(im, j, t, marker)
        a.cam.results.append(reading)
        a.update(t + 0.06)

    for i in range(63):
        send(i / 30, 320)
    assert a.stage == "play"
    a.update(3)
    assert a.game.started is None
    assert not a.game.history
    send(3.23, 185)
    assert a.game.target == CENTER
    arrival = a.game.arrival
    for i in range(-20, 3):
        send(arrival + 0.05 + i / 30, max(198, 320 + 31 * i))
    assert a.game.result.name == "홈런"
    # Tape at the tip crosses first. A 92px grip-to-tip segment with a
    # 76cm reach puts the sweet spot ~18.45px behind at 930px/s.
    expected = 0.01984 if marker else 0
    assert a.game.result.offset == pytest.approx(expected, abs=0.002)


def test_low_visibility_and_marker_loss():
    j = pose()
    im = np.zeros((480, 640, 3), np.uint8)
    t = Tracker()
    assert not t.read(im, j, 1, True).point
    j[9:11, 2] = 0.03
    assert not t.read(im, j, 2, False).point
    assert not t.read(im, None, 3, False).point


def test_full_mouse_game():
    a = App()
    key = lambda k: pg.event.Event(pg.KEYDOWN, key=k)
    a.event(key(pg.K_2), 0)
    g = a.game
    a.event(key(pg.K_ESCAPE), 0.01)
    assert a.stage == "pause"
    a.event(key(pg.K_p), 0.4)
    assert g.started == 0.4
    for _ in range(COUNT):
        x, y = g.target
        t = g.arrival
        a.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=(x - 88, y)), t - 0.06)
        a.event(pg.event.Event(pg.MOUSEMOTION, pos=(x + 88, y)), t + 0.06)
        a.event(pg.event.Event(pg.MOUSEBUTTONUP, button=1, pos=(x + 123, y)), t + 0.09)
        a.update(t + 0.1)
        assert g.result.name == "홈런"
        a.update(t + 2.5)
    assert a.stage == "end"
    assert g.score == 5000 and g.hits == g.homers == COUNT
    a.event(key(pg.K_RETURN), 80)
    assert a.game.score == 0 and a.stage == "play"


@pytest.mark.parametrize("left_handed,limits", [(False, (560, 738)), (True, (542, 720))])
def test_inside_and_low_pitch_limits(left_handed, limits):
    a = App()
    if left_handed:
        a.event(pg.event.Event(pg.KEYDOWN, key=pg.K_b), 0)
    a.start(0)
    g = a.game
    assert g.target == CENTER
    assert g.zone == (limits[0] - 28, 381, 234, 194)
    g.tick(g.arrival + 1)
    for choose, x, y in [(min, limits[0], 406), (max, limits[1], 550)]:
        g.rng = SimpleNamespace(randint=choose)
        g.pitch(5)
        assert g.target == (x, y)
        g.pitch(6, retry=True)
        assert g.target == (x, y)


@pytest.mark.parametrize("target", [(542, 406), CENTER, (738, 550)])
def test_flight_from_raised_hand_to_lower_zone(target):
    points = [Screen.position(i / 60, *target) for i in range(61)]
    assert points[0] == RELEASE == (308, 130)
    assert all(a[1] < b[1] for a, b in pairwise(points))
    assert points[-1] == pytest.approx((target[0] / 2, target[1] / 2))


@pytest.mark.parametrize("reach", [38, 76, 90])
@pytest.mark.parametrize("dx,dy", [(100, 0), (-100, 0), (60, -80)])
def test_sweet_spot_measured_back_from_tape(reach, dx, dy):
    frame = np.zeros((480, 640, 3), np.uint8)
    x, y = 320 + dx, 230 + dy
    frame[y - 9 : y + 10, x - 9 : x + 10] = (160, 12, 245)
    reading = Tracker().read(frame, pose(), 1, True, reach)
    assert reading.grip == pytest.approx((320, 230))
    assert reading.tip == pytest.approx((x, y))
    assert reading.dot == pytest.approx((x - dx * 15.24 / reach, y - dy * 15.24 / reach))
    assert reading.point.x == pytest.approx(640 + (reading.dot[0] - 320) * 252 / (220 * 1.65))


def test_virtual_bat_projects_from_elbows_and_resets_on_loss():
    frame = np.zeros((480, 640, 3), np.uint8)
    j = pose()
    t = Tracker()
    j[7:9] = [[210, 270, 1], [270, 270, 1]]
    r = t.read(frame, j, 1, False)
    assert r.grip[0] < r.dot[0] < r.tip[0]
    assert r.grip[1] > r.dot[1] > r.tip[1]
    t.read(frame, None, 2, False)
    fallback = t.read(frame, pose(), 2.02, False)
    assert fallback.grip == fallback.dot


@pytest.mark.parametrize("sign", [-1, 1])
def test_barrel_collision_edges(sign):
    def swing(gap):
        return judge(Point(1, CENTER[0], CENTER[1] + sign * gap), CENTER, 1, 800, 0).name

    assert BARREL_RADIUS == 19
    assert swing(BARREL_RADIUS) == "홈런"
    assert swing(BARREL_RADIUS + 1) == "2루타"
    assert swing(BALL_RADIUS + BARREL_RADIUS) == "파울"
    assert swing(BALL_RADIUS + BARREL_RADIUS + 0.01) == "헛스윙"


def test_tape_settings_reset_hold_and_clamp():
    a = App()
    a.cam = SimpleNamespace(results=deque(), error="")
    a.stage = "setup"

    def press(k):
        a.event(pg.event.Event(pg.KEYDOWN, key=k), 1)

    press(pg.K_t)
    a.hold = 0.1
    press(pg.K_MINUS)
    assert a.hold is None and a.cam.reach_cm == 75
    for _ in range(80):
        press(pg.K_MINUS)
    assert a.reach_cm == 25
    for _ in range(90):
        press(pg.K_EQUALS)
    assert a.reach_cm == 100


def test_title_and_tape_preview_render():
    pg.font.init()
    a = App()
    view = Screen()
    assert view.render(a, 1).get_size() == (1280, 720)
    a.cam = SimpleNamespace(results=deque(), error="")
    a.stage = "setup"
    a.marker = True
    frame = np.zeros((480, 640, 3), np.uint8)
    frame[221:240, 411:430] = (160, 12, 245)
    a.reading = Tracker().read(frame, pose(), 1, True)
    assert view.render(a, 1).get_size() == (1280, 720)
