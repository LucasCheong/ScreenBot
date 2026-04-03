"""Real-time screen detection using YOLOv8."""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import mss
import numpy as np

from screenbot.config import DetectionConfig


@dataclass
class Detection:
    """A single detected object."""
    class_name: str
    confidence: float
    bbox: tuple[int, int, int, int]  # x1, y1, x2, y2 in capture-relative coords
    center: tuple[int, int]          # cx, cy in capture-relative coords
    timestamp: float = 0.0


class RealtimeDetector:
    """Real-time screen capture and YOLOv8 inference loop."""

    def __init__(self, config: DetectionConfig, model_path: Path):
        from ultralytics import YOLO

        self.config = config
        self.model = YOLO(str(model_path))
        self._running = False
        self._region_offset = (0, 0)

    def _get_monitor(self, sct: mss.mss) -> dict:
        """Get the monitor region dict for mss."""
        monitors = sct.monitors
        if self.config.region:
            x, y, w, h = self.config.region
            self._region_offset = (x, y)
            return {"left": x, "top": y, "width": w, "height": h}
        monitor_idx = self.config.monitor + 1
        if monitor_idx >= len(monitors):
            monitor_idx = 1
        mon = monitors[monitor_idx]
        self._region_offset = (mon["left"], mon["top"])
        return mon

    def capture_frame(self, sct: mss.mss, monitor: dict) -> np.ndarray:
        """Capture a single frame."""
        screenshot = sct.grab(monitor)
        frame = np.array(screenshot)
        return cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)

    def detect(self, frame: np.ndarray) -> list[Detection]:
        """Run YOLOv8 inference on a frame and return detections."""
        results = self.model.predict(
            source=frame,
            conf=self.config.confidence,
            iou=self.config.iou_threshold,
            verbose=False,
        )

        detections: list[Detection] = []
        now = time.time()

        for result in results:
            if result.boxes is None:
                continue
            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
                conf = float(box.conf[0].cpu().numpy())
                cls_id = int(box.cls[0].cpu().numpy())
                cls_name = result.names.get(cls_id, str(cls_id))

                cx = (x1 + x2) // 2
                cy = (y1 + y2) // 2

                detections.append(Detection(
                    class_name=cls_name,
                    confidence=conf,
                    bbox=(int(x1), int(y1), int(x2), int(y2)),
                    center=(int(cx), int(cy)),
                    timestamp=now,
                ))

        return detections

    @property
    def region_offset(self) -> tuple[int, int]:
        """Get the region offset for coordinate conversion."""
        return self._region_offset

    def stop(self):
        """Signal the detection loop to halt."""
        self._running = False

    def is_running(self) -> bool:
        return self._running

    def set_running(self, value: bool):
        self._running = value
