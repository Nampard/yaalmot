"""Hand-lettered Hangul for the 야알못 title at the stadium's pixel scale."""

from math import cos, pi, sin

import pygame as pg

from stadium import CREAM, GOLD, INK, RED, ball, mix


def lettering():
    face = pg.Surface((342, 88), pg.SRCALPHA)
    clear = (0, 0, 0, 0)

    def block(x, y, w, h, c=CREAM):
        pg.draw.rect(face, c, (x, y, w, h))

    def ring(x, y, w, h, thick):
        pg.draw.ellipse(face, CREAM, (x, y, w, h))
        pg.draw.ellipse(face, clear, (x + thick, y + thick, w - 2 * thick, h - 2 * thick))

    # 야
    ring(0, 6, 63, 74, 17)
    block(68, 0, 19, 87)
    for y in (14, 52):
        block(83, y, 22, 15)
    # 알
    ring(115, 0, 60, 43, 13)
    block(180, 0, 19, 43)
    block(198, 13, 18, 13)
    block(123, 48, 76, 10)
    block(181, 56, 18, 15)
    block(123, 63, 76, 8)
    block(123, 65, 18, 21)
    block(123, 77, 78, 10)
    # 못
    block(235, 1, 82, 29)
    block(252, 10, 48, 10, clear)
    block(267, 29, 18, 13)
    block(227, 39, 98, 11)
    pg.draw.polygon(
        face,
        CREAM,
        [
            (266, 54),
            (286, 54),
            (286, 60),
            (322, 77),
            (313, 87),
            (276, 70),
            (239, 87),
            (230, 77),
            (266, 60),
        ],
    )

    face.fill((255, 255, 255, 0), special_flags=pg.BLEND_RGBA_MAX)
    slanted = pg.Surface(face.get_size(), pg.SRCALPHA)
    for y in range(face.height):
        dx = (face.height - y) // 6
        slanted.blit(face, (dx, y), (0, y, face.width, 1))
    return slanted


def logo():
    glyphs = lettering()
    s = pg.Surface((560, 112), pg.SRCALPHA)
    # Three speed stripes framing the lettering.
    for i, (extent, c) in enumerate([(82, CREAM), (71, GOLD), (56, RED)]):
        y = 30 + i * 14
        for direction in [-1, 1]:
            x = 280 + direction * 148
            points = [
                (x, y),
                (x + direction * extent, y),
                (x + direction * (extent - 10), y + 10),
                (x, y + 10),
            ]
            pg.draw.polygon(s, INK, points, 0)
            pg.draw.lines(s, INK, True, points, 5)
            pg.draw.polygon(s, c, points)
    # Stacked extrusions and a narrow bevel, retaining the counters of the Hangul.
    for color, depth, stroke in [(INK, 10, 6), ("#aa2549", 8, 2), (RED, 5, 1), ("#bb632b", 2, 0)]:
        layer = glyphs.copy()
        layer.fill((*pg.Color(color)[:3], 255), special_flags=pg.BLEND_RGBA_MULT)
        for step in range(depth + 1):
            for k in range(12 if stroke else 1):
                angle = k * pi / 6
                s.blit(
                    layer,
                    (
                        110 - step // 4 + round(stroke * cos(angle)),
                        7 + step + round(stroke * sin(angle)),
                    ),
                )
    for y in range(glyphs.height):
        for start, end, bright, shade in [
            (0, 229, "#ffffff", "#ffdda2"),
            (229, 342, "#fff6a0", "#ffac1a"),
        ]:
            c = mix(bright, shade, (y / 87) ** 1.6)
            if y in (0, 1, 48, 49):
                c = pg.Color(CREAM)
            glyphs.fill((*c[:3], 255), (start, y, end - start, 1), special_flags=pg.BLEND_RGBA_MULT)
    s.blit(glyphs, (110, 7))
    return pg.transform.scale2x(s)


def embellish(s, now, offset):
    for x in (178, 1102):
        y = 145 + offset
        pg.draw.circle(s, INK, (x, y + 3), 45)
        pg.draw.circle(s, GOLD, (x, y), 41)
        ball(s, x, y, 36, now * 0.75)
    for i, (x, y) in enumerate(
        [(312, 83), (539, 196), (773, 63), (956, 141), (1172, 104), (110, 187)]
    ):
        y += offset
        radius = round(12 + 8 * sin(3 * now + i * 2))
        points = []
        for j in range(8):
            a = j * pi / 4
            r = radius if j % 2 == 0 else radius * 0.29
            points.append((x + round(r * cos(a)), y + round(r * sin(a))))
        pg.draw.polygon(s, CREAM, points)
