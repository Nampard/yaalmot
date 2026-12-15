"""Local, single-batter adaptation of sharon-game's camera and pose pipeline."""

import sys
import threading
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from batting import CENTER, DEFAULT_REACH_CM, SWEET_INSET_CM, TRACKING_SIZE, Point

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


class Tracker:
    def __init__(self):
        self.anchor = None
        self.axis = None
        self.previous = None

    def virtual_tip(self, joints, grip, length, stamp):
        # An arm is only a weak proxy for a bat pointing towards the camera.
        # Bound its screen projection so that the hands still control aiming.
        elbows = joints[7:9]
        axis = np.zeros(2)
        if min(elbows[:, 2]) >= 0.4:
            direction = (grip - elbows[:, :2].mean(axis=0)) / length
            axis = np.clip(direction * (0.75, 0.40), (-0.32, -0.20), (0.32, 0.20))
        if self.axis is not None and stamp - self.previous < 0.145:
            axis = 0.65 * self.axis + 0.35 * axis
        self.axis, self.previous = axis, stamp
        return grip + length * axis

    def read(self, frame, joints, stamp, marker, reach_cm=DEFAULT_REACH_CM):
        r = Reading(stamp, frame)
        if joints is None:
            self.anchor = None
            self.axis = None
            return r
        if min(joints[[5, 6, 11, 12], 2]) < 0.33:
            r.status = "어깨와 골반이 모두 보이게 서세요"
            return r
        shoulders = joints[5:7, :2].mean(axis=0)
        hips = joints[11:13, :2].mean(axis=0)
        torso = float(hips[1] - shoulders[1])
        if torso < frame.shape[0] * 0.155:
            r.status = "카메라에 조금 더 가까이 오세요"
            return r
        anchor = np.array([*(shoulders * 0.55 + hips * 0.45), torso])
        if self.anchor is None or np.linalg.norm(anchor - self.anchor) > 0.45 * torso:
            self.anchor = anchor
            self.axis = None
        else:
            self.anchor += 0.16 * (anchor - self.anchor)
        cx, cy, length = self.anchor
        width, height = length * (1.65 if marker else 1.16), length * 0.96
        r.zone = (cx - width / 2, cy - height / 2, width, height)
        wrists = joints[9:11]
        hands = wrists[wrists[:, 2] >= 0.32, :2]
        if not len(hands) or (
            len(hands) == 2 and np.linalg.norm(hands[0] - hands[1]) > torso * 0.64
        ):
            r.status = "두 손을 모아 손목을 보여 주세요"
            return r
        grip = hands.mean(axis=0)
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
    def __init__(self, index, marker=False, reach_cm=DEFAULT_REACH_CM):
        self.index, self.marker = index, marker
        self.reach_cm = reach_cm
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
                r = tracker.read(frame, model.detect(frame), stamp, self.marker, self.reach_cm)
                if last is not None:
                    inst = 1 / max(0.001, stamp - last)
                    fps = 0.8 * fps + 0.2 * inst if fps else inst
                last, r.fps = stamp, fps
                self.results.append(r)
        except (cv2.error, OSError, ValueError, TypeError):
            self.error = "모델 파일과 OpenCV 설치를 확인하세요"
