"""Rendering and hit areas for 야알못."""

import os
from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path

import pygame as pg

from batting import BALL_RADIUS, BARREL_RADIUS, CENTER, COUNT, TRACKING_SIZE
from pitcher import draw_pitcher
from ranking import LIMIT, MAX_NAME, MODES
from stadium import CREAM, GOLD, INK, MINT, RED, RELEASE, ball, fielder, park
from title_art import embellish, logo

WHITE = "#ffffff"
MUTED = "#b9c8ef"
PANEL = "#1b2550"
BLUE = "#405486"
CAM = pg.Rect(369, 453, 542, 73)
MOUSE = pg.Rect(369, 545, 310, 73)
START = pg.Rect(707, 504, 414, 64)
RESUME = pg.Rect(445, 412, 390, 63)
AGAIN = pg.Rect(445, 492, 390, 63)
BACK = pg.Rect(445, 577, 390, 54)


RANK = pg.Rect(697, 545, 214, 73)
REGISTER = pg.Rect(433, 417, 414, 57)
CANCEL = pg.Rect(164, 563, 264, 64)
SAVE = pg.Rect(852, 563, 264, 64)
RETURN = pg.Rect(226, 596, 380, 58)
RESET = pg.Rect(744, 596, 310, 58)
KEEP = pg.Rect(360, 385, 252, 58)
ERASE = pg.Rect(668, 385, 252, 58)
MODE_COLORS = dict(zip(MODES, (MINT, "#ffb2d3", "#accaff"), strict=True))


def keypad(entry):
    letters = ["QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"]
    if entry.korean:
        letters = [
            "ㅃㅉㄸㄲㅆㅛㅕㅑㅒㅖ" if entry.shift else "ㅂㅈㄷㄱㅅㅛㅕㅑㅐㅔ",
            "ㅁㄴㅇㄹㅎㅗㅓㅏㅣ",
            "ㅋㅌㅊㅍㅠㅜㅡ",
        ]
    elif entry.shift:
        letters = [row.lower() for row in letters]
    for i, row in enumerate(["1234567890", *letters]):
        for j, key in enumerate(row):
            yield key, pg.Rect(640 - len(row) * 48 + 96 * j + 4, 211 + i * 65, 88, 56)
    for key, x, w in [
        ("Shift", 164, 134),
        ("한/영", 308, 134),
        ("띄어쓰기", 452, 376),
        ("지우기", 838, 278),
    ]:
        yield key, pg.Rect(x, 471, w, 56)


def tile(s, rect, label, pointer, selected=False):
    hot = rect.collidepoint(pointer)
    pg.draw.rect(s, MINT if selected else "#43589a" if hot else "#293963", rect, border_radius=8)
    pg.draw.rect(s, CREAM if hot else MINT if selected else BLUE, rect, 2, border_radius=8)
    text(s, label, *rect.center, 26 if len(label) == 1 else 21, INK if selected else WHITE)


def draw_entry(s, app):
    dim(s, 185)
    panel(s, (112, 40, 1056, 638))
    entry = app.entry
    text(s, "랭킹 등록", 164, 87, 35, CREAM, "left")
    text(s, f"{app.mode}    {app.game.score:,} 점", 1116, 87, 29, GOLD, "right")
    panel(s, (164, 125, 952, 60), INK, BLUE, 2)
    name = entry.name + entry.pending
    text(
        s,
        name or "이니셜 또는 닉네임을 입력하세요",
        192,
        155,
        26,
        MINT if name else MUTED,
        "left",
        limit=720,
    )
    text(s, f"{len(entry.name)} / {MAX_NAME}", 1088, 155, 20, MUTED, "right")
    for label, rect in keypad(entry):
        tile(s, rect, label, app.pointer, label == "Shift" and entry.shift)
    button(s, CANCEL, "취소", app.pointer, False, "Esc")
    button(
        s, SAVE, "등록", app.pointer, True, "Enter", bool(entry.name.strip()) and not entry.pending
    )
    text(
        s,
        app.rank_error or "이 기기에만 저장됩니다",
        640,
        596,
        18,
        GOLD if app.rank_error else MUTED,
        limit=390,
    )


def draw_board(s, app):
    dim(s, 180)
    panel(s, (158, 22, 964, 672))
    text(s, "이 기기의 랭킹", 226, 72, 35, CREAM, "left")
    text(s, "TOP 10", 1054, 72, 31, GOLD, "right")
    text(s, "순위", 273, 127, 18, MUTED)
    text(s, "닉네임", 340, 127, 18, MUTED, "left")
    text(s, "점수", 1022, 127, 18, MUTED, "right")
    pg.draw.line(s, BLUE, (226, 147), (1054, 147), 2)
    rows = app.scores
    if not rows:
        text(s, app.rank_error or "아직 기록이 없어요. 첫 기록을 남겨 보세요!", 640, 353, 25, MUTED)
    for i, row in enumerate(rows):
        y = 174 + 39 * i
        mine = app.saved_rank == i
        pg.draw.rect(
            s,
            "#215567" if mine else "#253568" if i % 2 == 0 else PANEL,
            (226, y - 17, 828, 34),
            border_radius=5,
        )
        text(s, f"{i + 1:02}", 273, y, 22, GOLD if i < 3 else MUTED)
        label = text(s, row["name"], 340, y, 22, MINT if mine else CREAM, "left", limit=292)
        mode = row["mode"]
        tag = pg.Rect(label.right + 14, y - 12, font(16, True).size(mode)[0] + 22, 24)
        pg.draw.rect(s, MODE_COLORS[mode], tag, border_radius=6)
        text(s, mode, *tag.center, 16, INK)
        if mine:
            text(s, "이번 기록", 790, y, 17, MINT)
        text(s, f"{row['score']:,} 점", 1022, y, 22, GOLD, "right")
    if rows and app.rank_error:
        text(s, app.rank_error, 640, 562, 19, GOLD)
    elif rows and app.saved_rank == LIMIT:
        text(s, "이번 점수는 10위 안에 들지 못했어요.", 640, 562, 19, MUTED)
    button(s, RETURN, "결과로" if app.from_end else "처음으로", app.pointer, False, "Esc")
    button(s, RESET, "기록 초기화", app.pointer, False, "Del", bool(rows))
    if app.confirm_reset:
        dim(s, 195)
        panel(s, (303, 225, 674, 266))
        text(s, "랭킹을 초기화할까요?", 640, 280, 32, CREAM)
        text(s, "이 계정의 모든 모드 기록이 삭제되며 되돌릴 수 없습니다.", 640, 336, 20, MUTED)
        button(s, KEEP, "취소", app.pointer, True, "Esc")
        button(s, ERASE, "모두 삭제", app.pointer, False, "Y")


@lru_cache(None)
def font(size, bold):
    base = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    files = [
        base / ("malgunbd.ttf" if bold else "malgun.ttf"),
        Path("/System/Library/Fonts/AppleSDGothicNeo.ttc"),
        Path("/usr/share/fonts/truetype/nanum/NanumGothic.ttf"),
    ]
    path = next((p for p in files if p.is_file()), None)
    f = pg.font.Font(str(path) if path else None, size)
    if bold and path != files[0]:
        f.bold = True
    return f


def text(s, msg, x, y, size=24, color=CREAM, align="center", bold=True, shadow=0, limit=1200):
    label = font(size, bold).render(str(msg), True, color)
    if label.width > limit:
        label = pg.transform.smoothscale(label, (limit, int(label.height * limit / label.width)))
    r = label.get_rect()
    setattr(r, {"left": "midleft", "right": "midright", "center": "center"}[align], (x, y))
    if shadow:
        shade = label.copy()
        shade.fill((*pg.Color(INK)[:3], 255), special_flags=pg.BLEND_RGBA_MULT)
        s.blit(shade, r.move(shadow, shadow))
    s.blit(label, r)
    return r


def panel(s, box, fill=PANEL, edge=BLUE, depth=5):
    r = pg.Rect(box)

    def cut(c, r):
        x, y, w, h = r
        pg.draw.rect(s, c, (x + 7, y, w - 14, h))
        pg.draw.rect(s, c, (x, y + 7, w, h - 14))
        pg.draw.rect(s, c, (x + 3, y + 3, w - 6, h - 6))

    cut(INK, r.inflate(6, 6).move(0, depth))
    cut(INK, r.inflate(6, 6))
    cut(edge, r)
    cut(fill, r.inflate(-4, -4))


def button(s, box, title, pointer, primary=True, key=None, enabled=True):
    hot = box.collidepoint(pointer) and enabled
    fill = ("#fff19a" if hot else GOLD) if primary else ("#425494" if hot else "#263361")
    ink = INK if primary else WHITE
    if not enabled:
        fill, ink = "#35466b", MUTED
    panel(s, box, fill, CREAM if primary or hot else "#748aca", 7)
    if key:
        tag = pg.Rect(box.x + 19, box.centery - 17, max(38, len(key) * 13 + 12), 34)
        pg.draw.rect(s, INK, tag, border_radius=5)
        text(s, key, *tag.center, 18, GOLD if primary else MINT)
    text(s, title, box.centerx, box.centery, 27 if box.height > 60 else 22, ink, limit=box.w - 112)
    x, y = box.right - 33, box.centery
    pg.draw.lines(s, ink, False, [(x - 5, y - 8), (x + 4, y), (x - 5, y + 8)], 4)


def dim(s, opacity=160):
    layer = pg.Surface(s.get_size(), pg.SRCALPHA)
    layer.fill((8, 10, 39, opacity))
    s.blit(layer, (0, 0))


def preview(s, r, area, zone):
    pg.draw.rect(s, INK, area)
    if r is None:
        return
    h, w = r.frame.shape[:2]
    box = pg.Rect(0, 0, w, h).fit(area)
    frame = pg.image.frombuffer(r.frame, (w, h), "BGR")
    s.blit(pg.transform.scale(frame, box.size), box)
    clip = s.get_clip()
    s.set_clip(box.clip(clip))

    def pos(x, y):
        return round(box.x + x * box.w / w), round(box.y + y * box.h / h)

    if r.zone:
        x, y, a, b = r.zone
        left, top, zw, zh = zone
        sx, sy = a / TRACKING_SIZE[0], b / TRACKING_SIZE[1]
        origin = pos(x + a / 2 + (left - CENTER[0]) * sx, y + b / 2 + (top - CENTER[1]) * sy)
        pg.draw.rect(s, CREAM, (*origin, zw * sx * box.w / w, zh * sy * box.h / h), 2)
        if area.w > 300:
            center = pos(x + a / 2, y + b / 2)
            pg.draw.circle(s, GOLD, center, 15, 2)
    if r.dot and r.zone:
        spot = pos(*r.dot)
        if r.grip and r.tip:
            pg.draw.line(s, INK, pos(*r.grip), pos(*r.tip), 5)
            pg.draw.line(s, CREAM, pos(*r.grip), pos(*r.tip), 2)
            pg.draw.circle(s, WHITE, pos(*r.grip), 4)
            pg.draw.circle(s, RED, pos(*r.tip), 4)
        radius = max(5, round(BARREL_RADIUS * sy * box.h / h))
        pg.draw.circle(s, INK, spot, radius + 1, 3)
        pg.draw.circle(s, MINT, spot, radius, 2)
        pg.draw.circle(s, MINT, spot, 3)
    s.set_clip(clip)


def timing(s, dt):
    x, y = 640, 625
    panel(s, (451, 602, 378, 50), INK, BLUE, 2)
    text(s, "빠름", 493, y, 17, MUTED)
    text(s, "늦음", 787, y, 17, MUTED)
    pg.draw.rect(s, BLUE, (531, y - 6, 218, 12))
    pg.draw.rect(s, "#0ba9a7", (590, y - 6, 100, 12))
    pg.draw.rect(s, GOLD, (619, y - 6, 42, 12))
    at = x + int(319 * max(-0.34, min(0.34, dt)))
    pg.draw.rect(s, INK, (at - 4, y - 13, 9, 26))
    pg.draw.rect(s, WHITE, (at - 2, y - 12, 5, 24))


def draw_zone(s, target, dt, done, zone):
    r = pg.Rect(zone)
    z = pg.Surface(r.size, pg.SRCALPHA)
    z.fill((12, 21, 56, 68))
    for i in [1, 2]:
        pg.draw.line(z, (255, 255, 255, 110), (r.w * i // 3, 0), (r.w * i // 3, r.h), 2)
        pg.draw.line(z, (255, 255, 255, 110), (0, r.h * i // 3), (r.w, r.h * i // 3), 2)
    s.blit(z, r)
    pg.draw.rect(s, CREAM, r, 3)
    for x, dx in [(r.left, 1), (r.right, -1)]:
        for y, dy in [(r.top, 1), (r.bottom, -1)]:
            pg.draw.lines(s, GOLD, False, [(x + 17 * dx, y), (x, y), (x, y + 17 * dy)], 6)
    if not done:
        x, y = target
        # Leave the timing bar clear even for the lowest pitches.
        radius = round(30 + max(0, min(1, -dt / 0.85)) * min(60, 563 - y))
        col = GOLD if abs(dt) < 0.07 else MINT
        pg.draw.circle(s, INK, target, radius + 1, 5)
        pg.draw.circle(s, col, target, radius, 3)
        pg.draw.circle(s, INK, target, 25, 5)
        pg.draw.circle(s, WHITE, target, 25, 2)
        for i, j in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            pg.draw.line(s, WHITE, (x + i * 19, y + j * 19), (x + i * 31, y + j * 31), 3)


def path(s, trail):
    if not trail:
        return
    # Transparent swept barrel and a narrow centre line for timing feedback.
    layer = pg.Surface(s.get_size(), pg.SRCALPHA)
    points = [(round(p.x), round(p.y)) for p in trail]
    if len(points) > 1:
        pg.draw.lines(layer, (43, 253, 222, 66), False, points, 2 * BARREL_RADIUS)
        for xy in points:
            pg.draw.circle(layer, (43, 253, 222, 66), xy, BARREL_RADIUS)
        pg.draw.lines(layer, "#186c84", False, points, 6)
        pg.draw.lines(layer, MINT, False, points, 3)
    xy = points[-1]
    pg.draw.circle(layer, (32, 231, 197, 92), xy, BARREL_RADIUS)
    pg.draw.circle(layer, INK, xy, BARREL_RADIUS + 1, 4)
    pg.draw.circle(layer, MINT, xy, BARREL_RADIUS, 3)
    pg.draw.circle(layer, WHITE, xy, 4)
    s.blit(layer, (0, 0))


class Screen:
    def __init__(self):
        self.surface = pg.Surface((1280, 720))
        self.park = park()
        for x, y in [(96, 201), (539, 201), (224, 169), (421, 169)]:
            fielder(self.park, x, y, 0.42)
        self.title = logo()

    def render(self, app, now):
        s, g = self.surface, app.game
        field = self.park.copy()
        phase = now - g.release if app.stage == "play" and g.started is not None else -1
        draw_pitcher(field, phase)
        for x, y in [(120, 36), (254, 82), (498, 43), (556, 88), (67, 65), (365, 21)]:
            k = int(2 + 2 * sin(now * 3 + x))
            pg.draw.line(field, CREAM, (x - k, y), (x + k, y))
            pg.draw.line(field, CREAM, (x, y - k), (x, y + k))
        if app.stage == "play" and g.started is not None and g.result:
            self.flight(field, g, now)
        pg.transform.scale(field, s.get_size(), s)
        if app.stage == "menu":
            self.menu(s, app, now)
        elif app.stage == "entry":
            draw_entry(s, app)
        elif app.stage == "board":
            draw_board(s, app)
        elif app.stage == "setup":
            self.setup(s, app, now)
        elif app.stage == "play":
            self.play(s, app, now)
        elif app.stage == "pause":
            dim(s)
            panel(s, (360, 180, 560, 413))
            text(s, "일시 정지", 640, 245, 47)
            text(s, "현재 공부터 다시 시작합니다", 640, 322, 23, MUTED)
            button(s, RESUME, "계속하기", app.pointer, True, "P")
            button(s, AGAIN, "처음으로", app.pointer, False, "Esc")
        elif app.stage == "end":
            self.end(s, app)
        return s

    def menu(self, s, app, now):
        y = round(sin(now * 2) * 3)
        text(s, "10구    홈 런    챌 린 지", 640, 29, 20, CREAM, shadow=2)
        for x in (491, 789):
            pg.draw.line(s, GOLD, (x - 19, 29), (x + 19, 29), 3)
        s.blit(self.title, (80, 42 + y))
        embellish(s, now, y)
        button(s, CAM, "웹캠으로 타격", app.pointer, True, "1")
        button(s, MOUSE, "마우스로 연습", app.pointer, False, "2")
        button(s, RANK, "랭킹", app.pointer, False, "3")
        panel(s, (332, 656, 616, 42), INK, BLUE, 2)
        text(
            s,
            ("B   좌타자" if app.game.left_handed else "B   우타자")
            + "       F11   전체 화면       M   소리 "
            + ("켜짐" if app.sound else "꺼짐")
            + "        Esc   종료",
            640,
            677,
            18,
            MUTED,
        )

    def setup(self, s, app, now):
        dim(s, 145)
        panel(s, (82, 88, 1116, 540))
        text(s, "타격 준비", 141, 145, 36, CREAM, "left")
        text(s, "Esc   처음으로", 1140, 145, 20, MUTED, "right")
        area = pg.Rect(132, 193, 504, 378)
        preview(s, app.reading, area, app.game.zone)
        pg.draw.rect(s, BLUE, area, 3)
        ok = app.ready(now)
        if not app.reading:
            text(s, app.status(now), 384, 380, 22, MUTED)
        else:
            text(s, app.status(now), 384, 594, 19, MINT if ok else GOLD, limit=500)
        progress = app.hold_fraction(now)
        if progress:
            pg.draw.rect(s, GOLD, (132, 611, int(area.w * progress), 5))
        text(s, "분홍 테이프 모드" if app.marker else "손목 모드", 707, 219, 30, MINT, "left")
        tips = [
            "어깨부터 골반 아래까지 화면에 담으세요.",
            "부드러운 연습용 배트 끝에 분홍 테이프를 감으세요."
            if app.marker
            else "두 손을 모으면 가상 배트의 타점이 표시됩니다.",
            "민트색 스위트 스팟을 노란 원에 2초 맞추세요.",
        ]
        for i, line in enumerate(tips):
            text(s, line, 707, 272 + i * 34, 20, CREAM, "left", False, limit=444)
        text(
            s,
            "C   카메라 " + str(app.index) + "번 변경       T   추적 방식 변경",
            707,
            399,
            19,
            MUTED,
            "left",
        )
        if app.marker:
            text(
                s,
                f"- / +    두 손 중심부터 배트 끝까지   {app.reach_cm} cm",
                707,
                371,
                18,
                MINT,
                "left",
            )
        text(s, f"←  →   지연 보정   {app.delay} ms", 707, 440, 19, MUTED, "left")
        side = (
            "좌타자 · 오른쪽 경계가 등 쪽" if app.game.left_handed else "우타자 · 왼쪽 경계가 등 쪽"
        )
        text(s, f"B   {side}", 707, 475, 19, GOLD, "left")
        button(s, START, "타격 시작" if ok else "인식 대기 중", app.pointer, True, "Space", ok)
        text(
            s, "주변을 충분히 비우고 단단한 배트는 사용하지 마세요.", 640, 667, 21, CREAM, shadow=2
        )

    def flight(self, field, g, now):
        x, y = g.target
        if not g.result:
            u = (now - g.release) / g.flight
            if u < 0:
                return
            for j in range(4, 0, -1):
                v = max(0, u - j * 0.017)
                px, py = self.position(v, x, y)
                pg.draw.circle(field, "#ffb652", (int(px), int(py)), int(2 + 6 * v * v))
            px, py = self.position(u, x, y)
            ball(field, px, py, 3 + (BALL_RADIUS / 2 - 3) * u * u, u * 8)
        elif g.result.points:
            t = (now - g.finished) / 1.42
            if t > 1:
                return
            end = {100: 158, 200: 145, 500: 52}[g.result.points]
            arc = {100: 126, 200: 215, 500: 335}[g.result.points] - g.result.slope * 32
            dx = -g.result.offset * 1750 + (0.5 - x / 1280) * 380
            for i in range(8, 0, -1):
                v = max(0, t - 0.012 * i)
                bx = x / 2 + dx * v
                by = y / 2 * (1 - v) + end * v - arc * v * (1 - v)
                pg.draw.circle(field, GOLD, (int(bx), int(by)), max(1, int((1 - v) * (9 - i))))
            ball(
                field,
                x / 2 + dx * t,
                y / 2 * (1 - t) + end * t - arc * t * (1 - t),
                11 - 9 * t,
                t * 10,
            )

    @staticmethod
    def position(u, x, y):
        rx, ry = RELEASE
        v = 0.43 * u + 0.57 * u * u
        return rx + (x / 2 - rx) * v, ry + (y / 2 - ry) * v - 20 * u * (1 - u)

    def play(self, s, app, now):
        g = app.game
        panel(s, (24, 22, 250, 83))
        text(s, "투구", 47, 49, 20, MUTED, "left")
        text(
            s,
            f"{min(COUNT, len(g.history) + int(not g.result)):02}  /  {COUNT}",
            252,
            49,
            26,
            WHITE,
            "right",
        )
        for i in range(COUNT):
            c = BLUE
            if i < len(g.history):
                pts = g.history[i].points
                c = GOLD if pts == 500 else MINT if pts else RED
            elif i == len(g.history) and not g.result:
                c = WHITE
            pg.draw.rect(s, c, (47 + 21 * i, 79, 16, 9))
        panel(s, (980, 22, 276, 83))
        text(s, f"안타  {g.hits}     홈런  {g.homers}", 1118, 47, 19, MUTED)
        text(s, f"{g.score:,} 점", 1118, 80, 28, GOLD)
        if app.cam:
            panel(s, (25, 443, 242, 212), INK, BLUE)
            preview(s, app.reading, pg.Rect(31, 450, 230, 169), g.zone)
            fps = round(app.reading.fps) if app.reading else 0
            text(
                s,
                ("테이프" if app.marker else "손목") + f"   {fps} FPS    {app.delay} ms",
                146,
                637,
                16,
                MINT,
            )
        text(s, "Esc   일시 정지", 1247, 681, 18, CREAM, "right", shadow=2)
        if g.started is None:
            panel(s, (342, 269, 596, 150))
            text(s, app.status(now), 640, 320, 28, GOLD)
            text(s, "인식되면 같은 공을 다시 던집니다     C   캠 재연결", 640, 370, 20, MUTED)
            return
        dt = now - g.arrival
        r = g.result
        elapsed = now - g.finished if r else 0
        if not r or elapsed < 0.8 or not r.points:
            draw_zone(s, g.target, dt, bool(r), g.zone)
            if not r or not r.points:
                ball_s = pg.Surface((640, 360), pg.SRCALPHA)
                if not r:
                    self.flight(ball_s, g, now)
                else:
                    ball(ball_s, g.target[0] / 2, g.target[1] / 2, BALL_RADIUS / 2, 0.2)
                s.blit(pg.transform.scale(ball_s, (1280, 720)), (0, 0))
            if app.cam and not r and now < g.release and app.ready(now) and app.reading.point:
                path(s, [app.reading.point])
            else:
                path(s, g.trail)
            if r and r.contact:
                p = r.contact
                pg.draw.circle(s, GOLD, (int(p.x), int(p.y)), BARREL_RADIUS, 4)
        if not r:
            timing(s, dt)
            if now < g.release:
                text(s, "준비", 640, 126, 43, CREAM, shadow=4)
            elif abs(dt) < 0.1:
                text(s, "지금!", 640, 126, 45, GOLD, shadow=4)
            tip = (
                "민트색 스위트 스팟으로 목표점을 가로지르세요"
                if app.cam
                else "마우스 왼쪽 버튼을 누른 채 목표점을 가로지르세요"
            )
            text(s, tip, 640, 684, 21, CREAM, shadow=2)
        else:
            if r.offset is not None:
                timing(s, r.offset)
            color = GOLD if r.points == 500 else MINT if r.points else CREAM
            text(s, r.name, 640, 104, 78 + int(12 * max(0, 1 - elapsed * 4)), color, shadow=5)
            hint = r.advice
            if r.points:
                hint += f"   +{r.points}"
            if r.offset is not None:
                hint += f"     {r.offset * 1000:+.0f} ms"
            panel(s, (430, 155, 420, 48), INK, BLUE, 3)
            text(s, hint, 640, 179, 21, CREAM, limit=390)
            if r.points:
                for i in range(18):
                    a = i * pi / 9
                    rad = 45 + elapsed * 345
                    x, y = g.target
                    if elapsed < 0.52:
                        pg.draw.line(
                            s,
                            color,
                            (x + cos(a) * rad, y + sin(a) * rad),
                            (x + cos(a) * (rad + 23), y + sin(a) * (rad + 23)),
                            4,
                        )
            text(
                s,
                "결과 집계 중" if len(g.history) == COUNT else "다음 공 준비",
                640,
                686,
                20,
                WHITE,
                shadow=2,
            )

    def end(self, s, app):
        g = app.game
        dim(s)
        panel(s, (330, 61, 620, 608))
        text(s, "타격 결과", 640, 128, 42)
        text(s, f"{g.score:,} 점", 640, 215, 65, GOLD, shadow=4)
        for i, (label, n) in enumerate([("투구", COUNT), ("안타", g.hits), ("홈런", g.homers)]):
            text(s, label, 470 + 170 * i, 303, 21, MUTED)
            text(s, n, 470 + 170 * i, 348, 39, MINT)
        for i, r in enumerate(g.history):
            pg.draw.rect(
                s,
                GOLD if r.points == 500 else MINT if r.points else RED,
                (417 + 45 * i, 384, 40, 12),
            )
        button(
            s,
            REGISTER,
            "랭킹 등록" if app.saved_rank is None else "랭킹 보기",
            app.pointer,
            False,
            "R",
        )
        button(s, AGAIN, "한 판 더", app.pointer, True, "Enter")
        button(s, BACK, "처음으로", app.pointer, False, "Esc")
