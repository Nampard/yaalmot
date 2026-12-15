"""Right-handed delivery as viewed from home plate, in stadium pixels."""

from bisect import bisect_right
from typing import NamedTuple

import pygame as pg

from stadium import CREAM, MOUND, RED, RELEASE

XY = tuple[int, int]
# Local sprite origin. Anchor the last instant of ball ownership to the
# existing flight, even if the pose on the previous frame was several pixels away.
FEET = (40, 72)
HAND_OFF = (FEET[0] + RELEASE[0] - MOUND[0], FEET[1] + RELEASE[1] - MOUND[1])


class Pose(NamedTuple):
    belt: XY
    back_knee: XY
    pivot: XY
    front_knee: XY
    plant: XY
    shoulder: XY
    elbow: XY
    hand: XY
    front_shoulder: XY
    glove_elbow: XY
    glove: XY
    chin: XY


# Projected joints in the 80x80 sprite. The nearer knee crosses the belt
# during the coil. The lead shoulder stays closed as the hips start to open.
# fmt: off
_SET = Pose((40,47),(34,58),(33,69),(46,58),(48,69),
            (34,32),(29,41),(41,36), (46,32),(52,41),(43,36),(40,31))
_KEYS = (
    (-1.25, _SET),
    (-1.00, _SET),
    # Gather over the pivot foot and bring the glove and ball up together.
    (-.84, Pose((37,46),(33,57),(33,69),(43,54),(47,65),
               (32,31),(28,39),(39,33), (42,31),(48,39),(41,33),(37,30))),
    (-.67, Pose((34,45),(33,57),(33,69),(38,41),(42,54),
               (30,30),(27,37),(36,30), (37,30),(44,38),(38,30),(34,29))),
    (-.54, Pose((34,45),(33,57),(33,69),(31,36),(37,49),
               (31,30),(27,38),(37,31), (37,30),(45,38),(39,31),(34,29))),
    # Break hands down, reach the glove forward, drive off the rubber.
    (-.43, Pose((35,46),(34,57),(33,69),(34,38),(39,51),
               (31,31),(25,39),(33,39), (38,30),(46,37),(45,33),(35,30))),
    (-.32, Pose((37,48),(35,58),(33,69),(43,43),(44,55),
               (31,33),(22,39),(24,49), (40,31),(49,35),(56,30),(36,31))),
    (-.23, Pose((39,50),(36,59),(33,69),(49,51),(49,63),
               (31,34),(20,34),(12,41), (42,31),(53,32),(62,29),(38,31))),
    # Front foot lands. The throwing elbow leads the hand.
    (-.16, Pose((41,51),(37,60),(33,69),(51,58),(50,69),
               (32,33),(21,30),(13,25), (44,33),(54,34),(61,32),(40,31))),
    (-.09, Pose((42,51),(38,60),(33,69),(51,58),(50,69),
               (33,32),(22,29),(16,18), (46,35),(55,39),(55,34),(41,31))),
    (-.04, Pose((43,50),(38,60),(33,69),(50,58),(50,69),
               (34,31),(25,25),(21,13), (47,37),(54,43),(50,38),(43,32))),
    (0.0, Pose((44,49),(38,59),(34,68),(49,58),(50,69),
               (35,31),(30,21),HAND_OFF,(48,38),(54,46),(49,41),(45,33))),
    # The forearm turns towards the camera, then crosses the planted leg.
    (.035,Pose((45,49),(37,58),(33,64),(49,58),(50,69),
               (37,33),(32,25),(34,19), (49,39),(54,47),(49,43),(47,35))),
    (.075,Pose((46,49),(36,56),(29,57),(49,58),(50,69),
               (40,36),(33,36),(37,43), (50,42),(55,49),(50,46),(49,38))),
    (.14, Pose((47,50),(36,53),(28,45),(50,59),(50,69),
               (44,40),(39,49),(50,55), (52,44),(58,50),(55,47),(52,42))),
    (.23, Pose((47,50),(36,52),(27,43),(50,59),(50,69),
               (46,41),(46,52),(57,56), (52,45),(59,49),(56,46),(53,44))),
    # Trail leg swings through. Land it before settling over both feet.
    (.35, Pose((46,50),(35,54),(26,51),(50,59),(50,69),
               (45,40),(45,51),(55,57), (51,43),(58,49),(56,46),(52,42))),
    (.49, Pose((43,49),(34,56),(29,64),(49,59),(50,69),
               (40,36),(37,46),(44,54), (49,39),(56,47),(53,46),(47,37))),
    (.57, Pose((41,49),(34,58),(33,69),(48,59),(50,69),
               (36,35),(32,45),(37,53), (47,37),(55,45),(52,45),(43,35))),
    (.72, Pose((40,47),(34,58),(33,69),(46,57),(48,67),
               (34,32),(29,42),(35,45), (46,33),(53,42),(47,42),(40,32))),
    (.90, _SET),
)
# fmt: on
_TIMES = tuple(t for t, _ in _KEYS)


def _tangent(a, b, c, before, after):
    """Monotone tangents prevent a planted cleat drifting between equal keys."""
    left, right = (b - a) / before, (c - b) / after
    return 0 if left * right <= 0 else 2 * left * right / (left + right)


def pose_at(phase: float) -> Pose:
    if phase <= _TIMES[0] or phase >= _TIMES[-1]:
        return _SET
    i = bisect_right(_TIMES, phase) - 1
    t0, a = _KEYS[max(0, i - 1)]
    t1, b = _KEYS[i]
    t2, c = _KEYS[i + 1]
    t3, d = _KEYS[min(i + 2, len(_KEYS) - 1)]
    span = t2 - t1
    u = (phase - t1) / span
    weight = u * u * (3 - 2 * u)

    def axis(p, q, r, s):
        if q == r:
            return q
        m = _tangent(p, q, r, t1 - t0, span) if t1 > t0 else 0
        n = _tangent(q, r, s, span, t3 - t2) if t3 > t2 else 0
        return round(q + (r - q) * weight + span * u * (1 - u) * ((1 - u) * m - u * n))

    return Pose(
        *[
            (axis(v[0], w[0], x[0], y[0]), axis(v[1], w[1], x[1], y[1]))
            for v, w, x, y in zip(a, b, c, d, strict=True)
        ]
    )


def draw_pitcher(field, phase):
    p = pose_at(phase)
    s = pg.Surface((80, 80), pg.SRCALPHA)
    outline, blue, dark, sky = "#131535", "#2451bc", "#19377c", "#518dee"
    shade, white, skin, tan = "#89a8ce", "#fff7dd", "#ffb178", "#d36844"

    def rect(c, x, y, w, h):
        pg.draw.rect(s, c, (x, y, w, h))

    def stroke(c, a, b, w):
        pg.draw.line(s, c, a, b, w)
        for pt in (a, b):
            pg.draw.circle(s, c, pt, w // 2)

    def leg(hip, knee, ankle, front):
        pants = white if front else "#c4dbed"
        stroke(outline, hip, knee, 9)
        stroke(outline, knee, ankle, 7)
        stroke(shade, hip, knee, 7)
        stroke(shade, knee, ankle, 5)
        stroke(pants, hip, knee, 5)
        stroke(pants, knee, ankle, 3)
        x, y = ankle
        # Raise the heel as the drive foot leaves the rubber.
        off = 69 - y
        toe = 3 if front else max(-3, 3 - off // 2)
        rect(dark, x - 2, y - 4, 5, 4)
        rect(outline, x - 3, y - 2, 7, 5)
        rect(outline, x + toe - 2, y - 1, 5, 4)
        rect(RED, x + round(toe * 0.67) - 2, y, 5, 1)
        rect(white, x - 1, y - 1, 2, 1)

    def sleeve(a, b):
        stroke(outline, a, b, 7)
        stroke(blue, a, b, 5)
        stroke(white, a, ((a[0] + b[0]) // 2, (a[1] + b[1]) // 2), 6)

    def forearm(b, c):
        stroke(outline, b, c, 6)
        stroke(blue, b, c, 4)
        rect(tan, c[0] - 2, c[1] - 2, 5, 5)
        rect(skin, c[0] - 1, c[1] - 2, 4, 4)

    def mitt():
        x, y = p.glove
        rect(outline, x - 5, y - 4, 11, 9)
        rect(outline, x - 4, y - 5, 8, 11)
        rect("#8c382a", x - 4, y - 3, 9, 7)
        rect("#d76932", x - 4, y - 4, 7, 6)
        for i in (-3, -1, 1):
            rect("#ffad55", x + i, y - 4, 1, 4)
        rect("#f08c40", x + 3, y - 2, 2, 4)
        rect("#592036", x - 1, y + 2, 4, 1)

    # The head stays aimed at home while the shoulders turn beneath it.
    def head():
        x, y = p.chin
        bow = max(0, min(3, (y - 33) // 3))
        rect(outline, x - 7, y - 13, 15, 13)
        rect(outline, x - 5, y - 2, 11, 3)
        rect(tan, x - 6, y - 10, 13, 8)
        rect(skin, x - 4, y - 9, 11, 7)
        rect(skin, x - 3, y - 2, 9, 2)
        for dx in (-2, 4):
            rect(outline, x + dx, y - 6 + bow, 2, 3 - bow // 2)
        rect(tan, x + 1, y - 2, 2, 1)
        rect(outline, x - 8, y - 15, 16, 8 + bow)
        rect(outline, x - 6, y - 17, 12, 4)
        rect(blue, x - 7, y - 14, 14, 6 + bow)
        rect(blue, x - 5, y - 16, 10, 4)
        rect(dark, x - 7, y - 14, 3, 6 + bow)
        rect(sky, x - 4, y - 16, 7, 2)
        rect(CREAM, x, y - 13 + bow, 3, 3)
        rect(outline, x - 6, y - 9 + bow, 16, 3)
        rect(RED, x - 6, y - 9 + bow, 16, 2)

    x, y = p.belt
    pg.draw.ellipse(s, "#803d45", (x - 17, 69, 34, 4))
    for foot_x, foot_y in (p.pivot, p.plant):
        if foot_y >= 66:
            pg.draw.ellipse(s, "#542e45", (foot_x - 7, 70, 15, 3))
    leg((x - 3, y), p.back_knee, p.pivot, False)
    lifted = p.front_knee[1] < y + 3
    if not lifted:
        leg((x + 3, y), p.front_knee, p.plant, True)
    # Draw far limbs before the jersey. During follow-through the right
    # sleeve and hand sweep across the front of the body.
    sleeve(p.front_shoulder, p.glove_elbow)
    sleeve(p.shoulder, p.elbow)

    left, right = p.shoulder, p.front_shoulder
    chest = ((left[0] + right[0]) // 2, (left[1] + right[1]) // 2)
    stroke(outline, chest, (x, y - 2), 15)
    stroke(shade, chest, (x, y - 2), 13)
    stroke(white, (chest[0] + 1, chest[1]), (x + 1, y - 2), 10)
    stroke(white, left, right, 6)
    rect(blue, x - 6, y - 2, 13, 3)
    rect(outline, x - 1, y - 2, 3, 2)
    if y - chest[1] > 10:
        rect(RED, chest[0] + 1, chest[1] + 4, 4, 2)
        rect(RED, chest[0] + 3, chest[1] + 5, 2, 4)
    if lifted:
        leg((x + 3, y), p.front_knee, p.plant, True)
    forearm(p.glove_elbow, p.glove)
    if phase >= 0:
        mitt()
    forearm(p.elbow, p.hand)
    if phase < 0:
        pg.draw.circle(s, outline, p.hand, 3)
        pg.draw.circle(s, CREAM, p.hand, 2)
        mitt()
    head()
    field.blit(s, (MOUND[0] - FEET[0], MOUND[1] - FEET[1]))
