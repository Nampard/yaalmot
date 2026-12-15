"""Original pixel-art ballpark. All coordinates in this file use a 640 × 360 grid."""

from itertools import pairwise
from math import cos, sin
from random import Random

import pygame as pg

INK = "#101634"
CREAM = "#fff5d8"
GOLD = "#ffda57"
RED = "#ff5256"
MINT = "#60ffdb"
MOUND = (320, 192)
# The hand and the ball share a release point in the 640 × 360 field.
RELEASE = (MOUND[0] - 12, MOUND[1] - 62)


def mix(c, d, f):
    return pg.Color(c).lerp(pg.Color(d), min(1.0, max(0.0, f)))


def park():
    s = pg.Surface((640, 360))
    rng = Random(79)
    rect = lambda c, *a: pg.draw.rect(s, c, a)
    line = lambda c, a, b, w=1: pg.draw.line(s, c, a, b, w)
    oval = lambda c, *a: pg.draw.ellipse(s, c, a)
    poly = lambda c, *a: pg.draw.polygon(s, c, a)
    stops = [
        (0, "#1c2154"),
        (27, "#3b397d"),
        (61, "#9661ac"),
        (88, "#fa818d"),
        (112, "#ffbe72"),
        (133, "#ffe498"),
    ]
    for (a, c), (b, d) in pairwise(stops):
        for y in range(a, b):
            rect(mix(c, d, (y - a) / (b - a)), 0, y, 640, 1)
    for i in range(75):
        rect(
            rng.choice(["#e8bcdd", "#827abb", "#fff4db"]),
            rng.randrange(640),
            rng.randint(0, 60),
            1,
            1,
        )
    for i in range(24):
        x, y = rng.randint(-40, 630), rng.randint(31, 96)
        color = mix("#594083", "#fa8096", (y - 31) / 65)
        for j in range(7):
            u, v = x + rng.randint(-32, 32), y - rng.randint(0, 7)
            rect(color, u, v, rng.randint(11, 55), y - v + 1)
        rect(mix("#ad649c", "#ffb584", (y - 31) / 65), x - 17, y + 1, 67, 1)
        rect(color, x + 21, y + 4, 24, 1)
    for y in range(-23, 24):
        if y in [6, 12, 17, 18, 22]:
            continue
        half = int((23**2 - y * y) ** 0.5)
        rect(mix("#fffbd0", "#ffb858", (y + 23) / 46), 414 - half, 91 + y, 2 * half + 1, 1)
    # Distant hills, a backlit skyline and a communications tower.
    for z in range(2):
        for x in range(0, 640, 2):
            y = int(106 + 7 * sin(x / 34) + 3 * sin(x / 9) + z * 9) + rng.randrange(2)
            rect(["#ab608a", "#764e86"][z], x, y, 2, 140 - y)
    for layer in range(2):
        x = 0
        while x < 640:
            w = rng.randint(5, 19)
            y = rng.randint(77, 115) + layer * 9 + int(10 * sin(x * 0.021))
            c = ["#60427b", "#383366"][layer]
            rect(c, x, y, w, 135 - y)
            if rng.random() < 0.5:
                rect(c, x + 2, y - 3, w - 4, 4)
                rect(c, x + 3, y - 8, 1, 6)
            rect("#a25c8a", x + w - 1, y, 1, 135 - y)
            for j in range(x + 1, x + w - 1, 3):
                for k in range(y + 2, 128, 4):
                    if rng.random() < 0.36:
                        rect(rng.choice(["#ffb275", "#f98383", "#936194"]), j, k, 2, 1)
            x += w + 1
    rect("#302754", 207, 50, 1, 68)
    rect("#ff697a", 207, 49, 1, 2)
    rect("#443164", 206, 59, 3, 48)
    rect("#382c61", 202, 68, 11, 6)
    rect("#ff927e", 202, 70, 11, 1)
    # Bleachers curve around the outfield.
    for x in range(640):
        k = ((x - 320) / 320) ** 2
        y0 = int(116 - 30 * k)
        y1 = int(145 + 9 * k)
        rect("#222045", x, y0, 1, y1 - y0)
        for y in range(y0 + 4, y1, 3):
            if (x + 2) % 47 < 4:
                continue
            rect(
                rng.choice(["#745181", "#463871", "#3d4174", "#99628d", "#d97c89", "#272549"]),
                x,
                y,
                1,
                2,
            )
            if rng.random() < 0.12:
                rect(rng.choice([CREAM, "#81c9eb", "#fba26e"]), x, y, 1, 1)
        for dy, c in [
            (0, "#ffd493"),
            (1, "#994970"),
            (2, "#222045"),
            (13, "#181735"),
            (14, "#242348"),
            (15, "#67528e"),
        ]:
            rect(c, x, y0 + dy, 1, 1)
        rect("#111d42", x, y1 - 6, 1, 15)
        rect("#ffe58d", x, y1 - 6, 1, 1)
        rect("#30446d", x, y1 - 4, 1, 2)
        if x % 22 == 0:
            rect("#33456d", x, y1 - 3, 1, 10)
    for x in [30, 157, 482, 609]:
        y = 34 if x in (30, 609) else 66
        for k in range(2):
            rect("#292349", x - 4 + k * 7, y, 2, 103 - y)
        for j in range(y, 96, 6):
            line("#30274e", (x - 3, j), (x + 3, j + 5))
            line("#30274e", (x + 3, j), (x - 3, j + 5))
        rect("#201e46", x - 18, y - 9, 37, 19)
        for u in range(-15, 16, 5):
            for v in range(-6, 7, 5):
                rect("#ffbc87", x + u - 2, y + v - 1, 5, 4)
                rect("#fffde6", x + u - 2, y + v - 1, 4, 3)
        for k in range(22, 6, -3):
            halo = pg.Surface((k * 3, k * 2), pg.SRCALPHA)
            pg.draw.ellipse(halo, (255, 202, 125, 15), halo.get_rect())
            s.blit(halo, (x - k * 1.5, y - k))
    for x in [78, 562]:
        rect("#ffcf64", x, 69, 2, 90)
        rect("#fff6ac", x, 69, 1, 89)
    for x in range(0, 640, 2):
        y = 151 + int(9 * ((x - 320) / 320) ** 2)
        rect("#176256", x, y, 2, 360 - y)
    # Grass and the diamond, with perspective mowing lines.
    for y in range(161, 360):
        f = (y - 161) / 199
        rect(mix("#298765", "#114e52", f), 0, y, 640, 1)
        step = 26 + (y - 161) * 0.62
        for i in range(-16, 16, 2):
            rect(mix("#2e9b69", "#185958", f), round(320 + i * step), y, round(step), 1)
    for i in range(2400):
        x, y = rng.randrange(640), rng.randrange(163, 360)
        rect(mix(s.get_at((x, y)), rng.choice(["#7bcc69", "#063547"]), 0.25), x, y, 2, 1)
    clay, edge = "#c16b55", "#904953"
    poly(edge, (0, 227), (270, 162), (370, 162), (639, 227), (639, 262), (320, 186), (0, 262))
    poly(clay, (0, 225), (270, 163), (370, 163), (639, 225), (639, 258), (320, 183), (0, 258))
    oval(edge, 247, 183, 146, 21)
    oval("#e89663", 250, 181, 140, 19)
    oval(clay, 257, 183, 126, 15)
    rect(CREAM, 307, 190, 26, 2)
    for k in [-1, 1]:
        line("#fff2c9", (320, 309), (320 + k * 333, 207), 3)
        x = 320 + k * 246
        poly(CREAM, (x - 13, 232), (x, 228), (x + 13, 232), (x, 236))
    oval(edge, 94, 268, 452, 145)
    oval("#d47b55", 97, 270, 446, 142)
    oval("#b55d4c", 113, 277, 414, 130)
    for _ in range(900):
        x, y = rng.randrange(115, 525), rng.randrange(280, 360)
        if ((x - 320) / 201) ** 2 + ((y - 342) / 62) ** 2 < 1:
            rect(rng.choice([clay, edge, "#dc845a"]), x, y, rng.randint(1, 5), 1)
    for k in [-1, 1]:
        pts = [(320 + k * x, y) for x, y in [(64, 287), (130, 287), (197, 358), (88, 358)]]
        pg.draw.lines(s, "#ffcf97", True, pts, 3)
    poly(edge, (279, 305), (361, 305), (361, 319), (320, 335), (279, 319))
    poly(CREAM, (280, 302), (360, 302), (360, 316), (320, 331), (280, 316))
    return s


def player(s, x, y, scale, phase=-1):
    # Articulated pitcher. Phase 0 is ball release.
    body = pg.Surface((80, 80), pg.SRCALPHA)
    navy, blue, light, skin, glove = "#181736", "#2346a5", "#d3ecff", "#ffad77", "#b85133"
    q = max(0, min(1, (phase + 0.8) / 0.5))
    w = max(0, min(1, (phase + 0.32) / 0.32))
    f = max(0, min(1, phase / 0.23))
    settle = 1 - max(0, min(1, (phase - 0.26) / 0.45))
    lift = q * (1 - w)
    stride = w * settle
    cx, cy = 40 + int(5 * stride), 48 + int(3 * stride)
    neck = cx + int(f * settle * 6), cy - 16

    def limb(a, b, c, color, width):
        pg.draw.lines(body, navy, False, [a, b, c], width + 2)
        pg.draw.lines(body, color, False, [a, b, c], width)
        pg.draw.circle(body, color, b, width // 2)

    def box(c, x, y, w, h):
        pg.draw.rect(body, c, (x, y, w, h))

    def shoe(u, v):
        box(navy, u - 4, v - 2, 11, 5)
        box(RED, u + 1, v, 5, 1)

    foot = 34 - int(9 * stride), 69 - int(14 * f * settle)
    limb((cx - 3, cy), (34, 59), foot, light, 6)
    shoe(*foot)
    foot = 47 + int(9 * stride), 69 - int(16 * lift)
    limb((cx + 3, cy), (49, 58 - int(15 * lift)), foot, CREAM, 6)
    shoe(*foot)
    limb((cx, cy), (cx, cy - 7), neck, CREAM, 13)
    box(blue, cx - 6, cy - 4, 13, 3)
    box("#769cc6", cx - 6, cy - 13, 3, 9)
    box(RED, cx + 1, cy - 11, 4, 5)
    hx, hy = neck
    glove_x, glove_y = hx + 3 + int(12 * lift), hy + 6 + int(6 * stride)
    limb((hx + 4, hy + 2), (hx + 9, hy + 8), (glove_x, glove_y), blue, 4)
    box(navy, glove_x - 5, glove_y - 5, 11, 10)
    box(glove, glove_x - 4, glove_y - 4, 9, 8)
    box("#f5954c", glove_x - 3, glove_y - 4, 6, 2)
    pull = (q - w) * settle
    overhand = stride * (1 - f)
    reach_x = 40 + RELEASE[0] - MOUND[0]
    reach_y = 72 + RELEASE[1] - MOUND[1]
    arm = (
        round((hx - 3) * (1 - overhand) + reach_x * overhand - 18 * pull + 7 * f * settle),
        round((hy + 6) * (1 - overhand) + reach_y * overhand - 11 * pull + 7 * f * settle),
    )
    elbow = hx - 10 - int(6 * pull), hy + 7 - int(10 * stride + 9 * overhand)
    limb((hx - 5, hy + 2), elbow, arm, blue, 4)
    box(skin, arm[0] - 2, arm[1] - 2, 5, 4)
    if phase < 0:
        pg.draw.circle(body, CREAM, arm, 2)
    box(navy, hx - 7, hy - 13, 15, 14)
    box(skin, hx - 6, hy - 10, 13, 9)
    box("#dc6a4c", hx - 6, hy - 9, 3, 8)
    for a in [-1, 4]:
        box(navy, hx + a, hy - 6, 2, 3)
    box(navy, hx - 8, hy - 15, 16, 8)
    box(blue, hx - 7, hy - 16, 14, 7)
    box("#408cec", hx - 5, hy - 16, 8, 2)
    box(CREAM, hx, hy - 14, 3, 3)
    box(RED, hx - 4, hy - 10, 15, 2)
    dim = round(80 * scale)
    pg.draw.ellipse(s, "#56304a", (x - 18 * scale, y - 2 * scale, 36 * scale, 4 * scale))
    s.blit(pg.transform.scale(body, (dim, dim)), (x - dim // 2, y - round(72 * scale)))


def ball(s, x, y, r, spin):
    x, y, r = int(x), int(y), max(2, int(r))
    pg.draw.circle(s, INK, (x, y), r + 1)
    pg.draw.circle(s, "#f3bdaf", (x, y), r)
    pg.draw.circle(s, "#fff9e6", (x, y - r // 6), int(r * 0.9))
    if r < 5:
        return
    for side in [-1, 1]:
        for i in range(-6, 7):
            t = i * 0.14
            a, b = side * (0.35 + t * t * 0.35) * r, t * r
            u, v = int(x + a * cos(spin) - b * sin(spin)), int(y + a * sin(spin) + b * cos(spin))
            pg.draw.circle(s, "#e5444e", (u, v), max(1, int(r * (0.09 if i % 2 else 0.05))))
