"""One round of batting. Times are monotonic seconds, distances are game pixels."""

import random
from dataclasses import dataclass

CENTER = 640, 486
# Keep camera calibration fixed when moving the inside and bottom edges.
TRACKING_SIZE = 252, 210
INSIDE_TRIM = 18
LOW_TRIM = 16
INSIDE_EDGE = TRACKING_SIZE[0] // 2 - INSIDE_TRIM
MAX_SAMPLE_GAP = 0.145
COUNT = 10
LEAD = 1.25
LATE = 0.17
# Sizes at the plate in game pixels. The barrel uses a 63.5 mm reference
# diameter and the ball a 73 mm diameter. They share the same display scale.
BALL_RADIUS = 22
BARREL_RADIUS = round(BALL_RADIUS * 63.5 / 73)
CONTACT_LIMIT = BALL_RADIUS + BARREL_RADIUS
SWEET_INSET_CM = 15.24
DEFAULT_REACH_CM = 76


@dataclass(frozen=True)
class Point:
    t: float
    x: float
    y: float


@dataclass(frozen=True)
class Result:
    name: str
    advice: str
    points: int = 0
    contact: Point | None = None
    offset: float | None = None
    slope: float = 0.0


def judge(contact, target, arrival, speed, slope):
    dt = contact.t - arrival
    dy = contact.y - target[1]
    if abs(dt) > LATE:
        return Result("헛스윙", "조금 더 늦게" if dt < 0 else "조금 더 빠르게", 0, contact, dt)
    if abs(dy) > CONTACT_LIMIT:
        return Result("헛스윙", "조금 더 낮게" if dy < 0 else "조금 더 높게", 0, contact, dt)
    if abs(dt) > 0.132 or abs(dy) > CONTACT_LIMIT - 5:
        return Result("파울", "공의 중심을 노려요", 0, contact, dt)
    # A hard, level or slightly rising swing at the middle of the ball.
    if abs(dt) <= 0.065 and abs(dy) <= BARREL_RADIUS and speed >= 580 and -0.55 <= slope <= 0.32:
        return Result("홈런", "완벽한 스윙!", 500, contact, dt, slope)
    if abs(dt) < 0.095 and abs(dy) <= 27 and speed >= 420:
        return Result("2루타", "장타 성공!", 200, contact, dt, slope)
    return Result("안타", "좋은 타격!", 100, contact, dt, slope)


class Round:
    def __init__(self, rng=None, *, left_handed=False):
        self.rng = rng or random.Random()
        self.left_handed = left_handed
        self.history = []
        self.target = CENTER
        self.result = None
        self.started = None
        self.trail = []

    @property
    def zone(self):
        w, h = TRACKING_SIZE
        left = CENTER[0] - (w // 2 if self.left_handed else INSIDE_EDGE)
        return left, CENTER[1] - h // 2, w - INSIDE_TRIM, h - LOW_TRIM

    @property
    def score(self):
        return sum(r.points for r in self.history)

    @property
    def hits(self):
        return sum(r.points > 0 for r in self.history)

    @property
    def homers(self):
        return sum(r.name == "홈런" for r in self.history)

    def pitch(self, now, retry=False):
        if not retry:
            x, y, w, h = self.zone
            self.target = (
                CENTER
                if not self.history
                else (self.rng.randint(x + 28, x + w - 28), self.rng.randint(y + 25, y + h - 25))
            )
            self.flight = 1.12 if len(self.history) < 2 else self.rng.uniform(0.78, 1.04)
        self.started = now
        self.release = now + LEAD
        self.arrival = self.release + self.flight
        self.result = None
        self.trail.clear()

    def finish(self, result, now):
        self.result = result
        self.history.append(result)
        self.finished = now

    def sample(self, p, now):
        if self.result:
            # Keep the follow-through visible, but never score twice.
            if (
                self.result.contact
                and p.t <= self.result.contact.t + 0.16
                and self.trail
                and 0 <= p.t - self.trail[-1].t < MAX_SAMPLE_GAP
            ):
                self.trail.append(p)
            return
        if self.started is None or p.t < self.release:
            return
        if self.trail and p.t - self.trail[-1].t > MAX_SAMPLE_GAP:
            self.trail.clear()
        self.trail = [a for a in self.trail if p.t - a.t <= 0.27]
        self.trail.append(p)
        if len(self.trail) < 2:
            return
        a = self.trail[-2]
        tx = self.target[0]
        dx = p.x - a.x
        if dx == 0 or (a.x - tx) * (p.x - tx) > 0:
            return
        # Require a continuous horizontal sweep, in either direction. A single
        # fast frame may span the entire plate. Interpolate its crossing time.
        before = [
            b for b in self.trail[:-1] if p.t - b.t <= MAX_SAMPLE_GAP and (p.x - b.x) * dx > 0
        ]
        b = max(before, key=lambda q: abs(p.x - q.x))
        travel = abs(p.x - b.x)
        speed = travel / max(0.001, p.t - b.t)
        if travel < 30 or speed < 255 or abs(dx) < 110 * (p.t - a.t):
            return
        f = (tx - a.x) / dx
        hit = Point(a.t + f * (p.t - a.t), tx, a.y + f * (p.y - a.y))
        if hit.t < self.release + 0.1:
            return
        self.finish(judge(hit, self.target, self.arrival, speed, (p.y - b.y) / travel), now)

    def tick(self, now, lag=0):
        if self.result is None and now > self.arrival + LATE + lag:
            self.finish(Result("스트라이크", "공이 지나갔어요"), now)
