"""Screen capture recorder using mss for fast frame grabbing."""

from __future__ import annotations

import time
from pathlib import Path

import cv2
import mss
import numpy as np

from screenbot.config import CaptureConfig
from screenbot.utils.screen import compute_ssim_fast


class ScreenRecorder:
    """Captures screen frames at a specified FPS and saves them as images."""

    def __init__(self, config: CaptureConfig, output_dir: Path):
        self.config = config
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self._last_frame: np.ndarray | None = None
        self._frame_count = 0
        self._saved_count = 0

    def _get_monitor(self, sct: mss.mss) -> dict:
        """Get the monitor region dict for mss."""
        monitors = sct.monitors
        if self.config.region:
            x, y, w, h = self.config.region
            return {"left": x, "top": y, "width": w, "height": h}
        # monitors[0] is the combined virtual screen; monitors[1] is primary
        monitor_idx = self.config.monitor + 1
        if monitor_idx >= len(monitors):
            monitor_idx = 1
        return monitors[monitor_idx]

    def _capture_frame(self, sct: mss.mss, monitor: dict) -> np.ndarray:
        """Capture a single frame and return as BGR numpy array."""
        screenshot = sct.grab(monitor)
        frame = np.array(screenshot)
        # mss returns BGRA, convert to BGR
        return cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)

    def _is_duplicate(self, frame: np.ndarray) -> bool:
        """Check if frame is too similar to the last saved frame."""
        if not self.config.deduplicate or self._last_frame is None:
            return False
        # Resize for faster SSIM computation
        small_size = (160, 90)
        f1 = cv2.resize(self._last_frame, small_size)
        f2 = cv2.resize(frame, small_size)
        ssim = compute_ssim_fast(f1, f2)
        return ssim >= self.config.dedup_threshold

    def _save_frame(self, frame: np.ndarray) -> Path:
        """Save frame to disk with zero-padded naming."""
        self._saved_count += 1
        filename = f"frame_{self._saved_count:06d}.{self.config.output_format}"
        filepath = self.output_dir / filename
        cv2.imwrite(str(filepath), frame)
        return filepath

    def start(self):
        """Start the capture loop. Blocks until complete or interrupted."""
        interval = 1.0 / self.config.fps
        start_time = time.time()

        print(f"[ScreenBot] Starting capture at {self.config.fps} FPS...")
        print(f"[ScreenBot] Saving to: {self.output_dir}")
        print(f"[ScreenBot] Press Ctrl+C to stop\n")

        with mss.mss() as sct:
            monitor = self._get_monitor(sct)
            print(f"[ScreenBot] Monitor region: {monitor}")

            try:
                while True:
                    loop_start = time.time()
                    elapsed = loop_start - start_time

                    # Check duration limit
                    if self.config.duration > 0 and elapsed >= self.config.duration:
                        print(f"\n[ScreenBot] Duration limit ({self.config.duration}s) reached.")
                        break

                    # Check frame count limit
                    if self.config.max_frames > 0 and self._saved_count >= self.config.max_frames:
                        print(f"\n[ScreenBot] Max frames ({self.config.max_frames}) reached.")
                        break

                    # Capture
                    frame = self._capture_frame(sct, monitor)
                    self._frame_count += 1

                    # Deduplication check
                    if self._is_duplicate(frame):
                        # Sleep remainder of interval
                        sleep_time = interval - (time.time() - loop_start)
                        if sleep_time > 0:
                            time.sleep(sleep_time)
                        continue

                    # Save frame
                    path = self._save_frame(frame)
                    self._last_frame = frame.copy()

                    # Progress display
                    print(f"\r[ScreenBot] Saved: {self._saved_count} frames "
                          f"(scanned: {self._frame_count}, elapsed: {elapsed:.1f}s)", end="")

                    # FPS throttling
                    sleep_time = interval - (time.time() - loop_start)
                    if sleep_time > 0:
                        time.sleep(sleep_time)

            except KeyboardInterrupt:
                print(f"\n[ScreenBot] Capture interrupted by user.")

        print(f"\n[ScreenBot] Capture complete! {self._saved_count} frames saved to {self.output_dir}")
        return self._saved_count
