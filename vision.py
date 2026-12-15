"""Local, single-batter adaptation of sharon-game's camera and pose pipeline."""

import sys
import threading
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from batting import (
    CENTER,
    DEFAULT_REACH_CM,
    INSIDE_EDGE,
    MAX_SAMPLE_GAP,
    SWEET_INSET_CM,
    TRACKING_SIZE,
    Point,
)

MODEL = Path(__file__).parent / "assets/pose.onnx"
SIZE = 416


class Pose:
    def __init__(self):
        self.net = cv2.dnn.readNetFromONNX(np.fromfile(MODEL, dtype=np.uint8))

    def detect(self, frame):
        h, w = frame.shape[:2]
        scale = SIZE / max(w, h)
        dw, dh = round(w * scale), round(h * scale)
        x, y = (SIZE - dw) // 2, (SIZE - dh) // 2
        canvas = np.full((SIZE, SIZE, 3), 114, dtype=np.uint8)
        canvas[y : y + dh, x : x + dw] = cv2.resize(frame, (dw, dh))
        self.net.setInput(cv2.dnn.blobFromImage(canvas, 1 / 255, swapRB=True))
        candidates = self.net.forward()[0].T
        candidates = candidates[candidates[:, 4] > 0.40]
        if not len(candidates):
            return None
        # Prefer a large central player over spectators near the edge.
        cx, _cy, bw, bh, prob = candidates[:, :5].T
        score = bw * bh * prob / (1 + 12 * (cx / SIZE - 0.5) ** 2)
        joints = candidates[score.argmax(), 5:].reshape(17, 3).copy()
        joints[:, :2] = (joints[:, :2] - (x, y)) / scale
        return joints


def pink_tip(frame, grip, torso):
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, (140, 95, 105), (174, 255, 255))
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    best, tip = 0, None
    for contour in contours:
        m = cv2.moments(contour)
        area = m["m00"]
        if not max(9, 0.00055 * torso**2) < area < 0.09 * torso**2:
            continue
        center = np.array([m["m10"], m["m01"]]) / area
        distance = np.linalg.norm(center - grip) / torso
        if 0.18 < distance < 1.95 and area > best:
            best, tip = area, center
    return tip


@dataclass
class Reading:
    t: float
    frame: np.ndarray
    status: str = "한 명만 화면 중앙에 서세요"
    zone: tuple | None = None
    dot: tuple | None = None
    point: Point | None = None
    fps: float = 0
    grip: tuple | None = None
    tip: tuple | None = None


def follow_hand(previous, frame, grip, length, dt):
    """Match a textured patch near the last grip, without extrapolating a hit."""
    radius = max(8, round(length * 0.10))
    reach = round(length * min(0.55, 0.08 + 7 * dt))
    x, y = np.rint(grip).astype(int)
    h, w = frame.shape[:2]
    if not (radius <= x < w - radius and radius <= y < h - radius):
        return None
    patch = previous[y - radius : y + radius + 1, x - radius : x + radius + 1]
    patch = cv2.cvtColor(patch, cv2.COLOR_BGR2GRAY)
    if patch.std() < 10:
        return None
    box = radius + reach
    x0, y0 = max(0, x - box), max(0, y - box)
    search = cv2.cvtColor(frame[y0 : y + box + 1, x0 : x + box + 1], cv2.COLOR_BGR2GRAY)
    scores = cv2.matchTemplate(search, patch, cv2.TM_CCOEFF_NORMED)
    _, score, _, (u, v) = cv2.minMaxLoc(scores)
    if score < 0.78:
        return None
    # Reject repeating patterns and stationary background features.
    cv2.circle(scores, (u, v), radius, -1, -1)
    if cv2.minMaxLoc(scores)[1] > score - 0.08:
        return None
    shift = np.array([x0 + u + radius - x, y0 + v + radius - y])
    if 2 <= np.linalg.norm(shift) <= reach:
        return grip + shift
    return None


class Tracker:
    def __init__(self):
        self.mode = None
        self.reset()

    def reset(self):
        self.anchor = None
        self.body_time = -np.inf
        self.axis = None
        self.elbow_time = -np.inf
        self.previous = -np.inf
        self.hand_time = -np.inf
        self.pair_time = -np.inf
        self.offsets = None
        self.frame = None
        self.grip = None

    def update_body(self, joints, reading, left_handed, width_scale):
        stamp = reading.t
        if joints is None or min(joints[[5, 6, 11, 12], 2]) < 0.33:
            if joints is not None:
                reading.status = "어깨와 골반이 모두 보이게 서세요"
            return stamp - self.body_time <= MAX_SAMPLE_GAP
        shoulders, hips = joints[5:7, :2], joints[11:13, :2]
        center = shoulders.mean(axis=0) * 0.55 + hips.mean(axis=0) * 0.45
        torso = float(hips[:, 1].mean() - shoulders[:, 1].mean())
        if torso < reading.frame.shape[0] * 0.155:
            reading.status = "카메라에 조금 더 가까이 오세요"
            return False
        # Align the visible inside edge after the game's body-side trim.
        edge = max if left_handed else min
        back = 0.55 * edge(shoulders[:, 0]) + 0.45 * edge(hips[:, 0])
        offset = torso * width_scale * INSIDE_EDGE / TRACKING_SIZE[0]
        anchor = np.array([back + (-offset if left_handed else offset), center[1], torso])
        if self.anchor is None or np.linalg.norm(anchor - self.anchor) > 0.45 * torso:
            self.reset()
            self.anchor = anchor
        else:
            self.anchor += 0.16 * (anchor - self.anchor)
        self.body_time = stamp
        return True

    def find_grip(self, frame, joints, length, stamp):
        if joints is not None:
            wrists = joints[9:11]
            visible = np.flatnonzero(wrists[:, 2] >= 0.32)
            if len(visible) == 2 and np.linalg.norm(wrists[0, :2] - wrists[1, :2]) <= length * 0.64:
                grip = wrists[:, :2].mean(axis=0)
                self.offsets = grip - wrists[:, :2]
                self.pair_time = self.hand_time = stamp
                return grip
            if len(visible) == 1:
                index = visible[0]
                self.hand_time = stamp
                grip = wrists[index, :2]
                if stamp - self.pair_time <= MAX_SAMPLE_GAP:
                    grip = grip + self.offsets[index]
                return grip
        if (
            self.frame is not None
            and stamp - self.hand_time <= MAX_SAMPLE_GAP
            and self.grip[1] >= self.anchor[1] - 0.12 * length
        ):
            return follow_hand(self.frame, frame, self.grip, length, stamp - self.previous)
        return None

    def virtual_tip(self, joints, grip, length, stamp):
        # Keep a recent direction through brief elbow occlusions.
        if joints is not None and min(joints[7:9, 2]) >= 0.4:
            direction = (grip - joints[7:9, :2].mean(axis=0)) / length
            axis = np.clip(direction * (0.75, 0.40), (-0.32, -0.20), (0.32, 0.20))
            self.elbow_time = stamp
        elif stamp - self.elbow_time <= MAX_SAMPLE_GAP:
            axis = self.axis
        else:
            axis = np.zeros(2)
        if self.axis is not None:
            axis = 0.65 * self.axis + 0.35 * axis
        self.axis = axis
        return grip + length * axis

    def read(self, frame, joints, stamp, marker, reach_cm=DEFAULT_REACH_CM, left_handed=False):
        r = Reading(stamp, frame)
        mode = (marker, left_handed, frame.shape)
        if self.mode != mode or not 0 < stamp - self.previous <= MAX_SAMPLE_GAP:
            self.reset()
            self.mode = mode
        width_scale = 1.65 if marker else 1.16
        if not self.update_body(joints, r, left_handed, width_scale):
            return r
        cx, cy, length = self.anchor
        width, height = length * width_scale, length * 0.96
        r.zone = (cx - width / 2, cy - height / 2, width, height)
        grip = self.find_grip(frame, joints, length, stamp)
        if grip is None:
            r.status = "두 손을 모아 손목을 보여 주세요"
            return r
        self.frame, self.grip, self.previous = frame, grip, stamp
        if marker:
            self.axis = None
            tip = pink_tip(frame, grip, length)
            if tip is None:
                r.status = "배트 끝의 분홍 테이프를 보여 주세요"
                return r
        else:
            tip = self.virtual_tip(joints, grip, length, stamp)
            reach_cm = DEFAULT_REACH_CM
        dot = grip + (tip - grip) * (1 - SWEET_INSET_CM / reach_cm)
        r.grip, r.tip = tuple(grip), tuple(tip)
        r.dot = tuple(dot)
        r.point = Point(
            stamp,
            float(CENTER[0] + (dot[0] - cx) * TRACKING_SIZE[0] / width),
            float(CENTER[1] + (dot[1] - cy) * TRACKING_SIZE[1] / height),
        )
        r.status = "테이프로 스위트 스팟 계산" if marker else "팔 동작으로 스위트 스팟 추정"
        return r


class Camera:
    def __init__(self, index, marker=False, reach_cm=DEFAULT_REACH_CM, left_handed=False):
        self.index, self.marker = index, marker
        self.reach_cm = reach_cm
        self.left_handed = left_handed
        self.error = ""
        self.stop = threading.Event()
        self.frames = deque(maxlen=1)
        self.results = deque(maxlen=8)
        self.threads = [
            threading.Thread(target=fn, daemon=True) for fn in (self.capture, self.detect)
        ]
        for thread in self.threads:
            thread.start()

    def close(self):
        self.stop.set()
        for thread in self.threads:
            thread.join(timeout=0.35)

    def capture(self):
        cap = None
        try:
            backend = cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_ANY
            cap = cv2.VideoCapture(self.index, backend)
            if not cap.isOpened() and sys.platform == "win32":
                cap.release()
                cap = cv2.VideoCapture(self.index)
            if not cap.isOpened():
                self.error = "캠 연결과 카메라 권한을 확인하세요"
                return
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv2.CAP_PROP_FPS, 30)
            last = time.monotonic()
            while not self.stop.is_set():
                ok, frame = cap.read()
                t = time.monotonic()
                if ok:
                    last = t
                    self.frames.append((t, cv2.flip(frame, 1)))
                elif t - last > 2:
                    self.error = "카메라 영상이 끊겼습니다"
                    return
                else:
                    self.stop.wait(0.02)
        except (cv2.error, OSError, ValueError, TypeError):
            self.error = "카메라를 열 수 없습니다"
        finally:
            if cap is not None:
                cap.release()

    def detect(self):
        try:
            model, tracker = Pose(), Tracker()
            last, fps = None, 0
            while not self.stop.is_set():
                if not self.frames:
                    self.stop.wait(0.003)
                    continue
                stamp, frame = self.frames.popleft()
                r = tracker.read(
                    frame, model.detect(frame), stamp, self.marker, self.reach_cm, self.left_handed
                )
                if last is not None:
                    inst = 1 / max(0.001, stamp - last)
                    fps = 0.8 * fps + 0.2 * inst if fps else inst
                last, r.fps = stamp, fps
                self.results.append(r)
        except (cv2.error, OSError, ValueError, TypeError):
            self.error = "모델 파일과 OpenCV 설치를 확인하세요"
