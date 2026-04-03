"""Debug overlay window showing detection bounding boxes."""

from __future__ import annotations

import cv2
import numpy as np

from screenbot.detection.detector import Detection


# Color palette for different classes
COLORS = [
    (0, 255, 0), (255, 0, 0), (0, 0, 255), (255, 255, 0),
    (255, 0, 255), (0, 255, 255), (128, 255, 0), (255, 128, 0),
    (128, 0, 255), (0, 128, 255),
]


class DebugOverlay:
    """OpenCV window that displays detection results for debugging."""

    def __init__(self, window_name: str = "ScreenBot Detection"):
        self.window_name = window_name
        self._class_colors: dict[str, tuple[int, int, int]] = {}
        self._color_idx = 0
        self._fps_history: list[float] = []

    def _get_color(self, class_name: str) -> tuple[int, int, int]:
        if class_name not in self._class_colors:
            self._class_colors[class_name] = COLORS[self._color_idx % len(COLORS)]
            self._color_idx += 1
        return self._class_colors[class_name]

    def draw(self, frame: np.ndarray, detections: list[Detection],
             fps: float = 0.0, action_count: int = 0):
        """Draw bounding boxes and info on a copy of the frame and display it."""
        display = frame.copy()

        # Scale down for display if too large
        h, w = display.shape[:2]
        max_display = 960
        if w > max_display or h > max_display:
            scale = max_display / max(w, h)
            display = cv2.resize(display, (int(w * scale), int(h * scale)))
            scale_x, scale_y = scale, scale
        else:
            scale_x, scale_y = 1.0, 1.0

        # Draw detections
        for det in detections:
            color = self._get_color(det.class_name)
            x1 = int(det.bbox[0] * scale_x)
            y1 = int(det.bbox[1] * scale_y)
            x2 = int(det.bbox[2] * scale_x)
            y2 = int(det.bbox[3] * scale_y)

            # Bounding box
            cv2.rectangle(display, (x1, y1), (x2, y2), color, 2)

            # Label background
            label = f"{det.class_name} {det.confidence:.2f}"
            (lw, lh), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(display, (x1, y1 - lh - 8), (x1 + lw + 4, y1), color, -1)
            cv2.putText(display, label, (x1 + 2, y1 - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

        # FPS and stats overlay
        info_lines = [
            f"FPS: {fps:.1f}",
            f"Detections: {len(detections)}",
            f"Actions: {action_count}",
        ]
        for i, line in enumerate(info_lines):
            cv2.putText(display, line, (10, 25 + i * 22),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        cv2.imshow(self.window_name, display)
        cv2.waitKey(1)

    def close(self):
        """Destroy the overlay window."""
        cv2.destroyWindow(self.window_name)
