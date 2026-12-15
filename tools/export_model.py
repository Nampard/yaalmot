"""Export the sharon-game pose model once, on a development machine."""

import os
import shutil
import sys
from pathlib import Path

os.environ["YOLO_OFFLINE"] = "1"
os.environ["YOLO_AUTOINSTALL"] = "false"
from ultralytics import YOLO

root = Path(__file__).resolve().parent.parent
weights = root / ".build/yolo11n-pose.pt"
weights.parent.mkdir(exist_ok=True)
if len(sys.argv) > 1:
    shutil.copyfile(sys.argv[1], weights)
output = YOLO(str(weights)).export(
    format="onnx", imgsz=416, dynamic=False, simplify=False, opset=12, device="cpu"
)
shutil.copyfile(output, root / "assets/pose.onnx")
