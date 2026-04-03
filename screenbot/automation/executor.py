"""Action executor: performs mouse/keyboard actions via pyautogui."""

from __future__ import annotations

import random
import time

import pyautogui

from screenbot.automation.actions import (
    Action, ClickAction, DragAction, HotkeyAction, TypeAction, WaitAction,
)
from screenbot.detection.detector import Detection

# Enable failsafe: moving mouse to top-left corner aborts
pyautogui.FAILSAFE = True
# Reduce default pause between pyautogui calls
pyautogui.PAUSE = 0.05


class ActionExecutor:
    """Executes actions by translating detection coordinates and calling pyautogui."""

    def __init__(self, region_offset: tuple[int, int] = (0, 0)):
        self.region_offset = region_offset
        self.total_actions = 0

    def _to_screen_coords(self, x: int, y: int) -> tuple[int, int]:
        """Convert capture-relative coords to screen-absolute coords."""
        return (x + self.region_offset[0], y + self.region_offset[1])

    def _get_target_point(self, detection: Detection, target: str) -> tuple[int, int]:
        """Get the target screen point based on the target mode."""
        x1, y1, x2, y2 = detection.bbox

        if target == "center":
            px, py = detection.center
        elif target == "top_left":
            px, py = x1, y1
        elif target == "random_within":
            px = random.randint(x1, x2)
            py = random.randint(y1, y2)
        else:
            px, py = detection.center

        return self._to_screen_coords(px, py)

    def execute(self, action: Action, detection: Detection) -> bool:
        """Execute a single action. Returns True if executed successfully."""
        try:
            if isinstance(action, ClickAction):
                self._execute_click(action, detection)
            elif isinstance(action, HotkeyAction):
                self._execute_hotkey(action)
            elif isinstance(action, TypeAction):
                self._execute_type(action)
            elif isinstance(action, DragAction):
                self._execute_drag(action, detection)
            elif isinstance(action, WaitAction):
                self._execute_wait(action)
            else:
                return False

            self.total_actions += 1
            return True

        except pyautogui.FailSafeException:
            raise  # Let failsafe propagate
        except Exception as e:
            print(f"[ScreenBot] Action error: {e}")
            return False

    def _execute_click(self, action: ClickAction, detection: Detection):
        """Execute a mouse click action."""
        sx, sy = self._get_target_point(detection, action.target)

        if action.delay_before > 0:
            time.sleep(action.delay_before)

        pyautogui.click(sx, sy, button=action.button)

        if action.delay_after > 0:
            time.sleep(action.delay_after)

    def _execute_hotkey(self, action: HotkeyAction):
        """Execute a keyboard hotkey action."""
        if action.keys:
            pyautogui.hotkey(*action.keys)

        if action.delay_after > 0:
            time.sleep(action.delay_after)

    def _execute_type(self, action: TypeAction):
        """Execute a keyboard typing action."""
        if action.text:
            pyautogui.typewrite(action.text, interval=0.02)

        if action.delay_after > 0:
            time.sleep(action.delay_after)

    def _execute_drag(self, action: DragAction, detection: Detection):
        """Execute a mouse drag action."""
        sx, sy = self._get_target_point(detection, action.target)
        pyautogui.moveTo(sx, sy)
        # Drag a small distance (can be customized in future)
        pyautogui.drag(50, 0, duration=action.duration)

        if action.delay_after > 0:
            time.sleep(action.delay_after)

    def _execute_wait(self, action: WaitAction):
        """Execute a wait/pause action."""
        time.sleep(action.duration)

    def update_region_offset(self, offset: tuple[int, int]):
        """Update the region offset for coordinate conversion."""
        self.region_offset = offset
