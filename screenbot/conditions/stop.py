"""Stop condition evaluators for the automation loop."""

from __future__ import annotations

import time
from dataclasses import dataclass
from enum import Enum

from screenbot.config import StopConditionConfig
from screenbot.detection.detector import Detection
from screenbot.utils.hotkey import GlobalHotkeyListener


class StopVerdict(Enum):
    CONTINUE = "continue"
    PAUSE = "pause"
    STOP = "stop"


@dataclass
class EvalContext:
    """Context passed to each condition evaluator each frame."""
    detections: list[Detection]
    elapsed_seconds: float
    total_actions_executed: int
    current_time: float


class Condition:
    """Base class for stop conditions."""

    def evaluate(self, ctx: EvalContext) -> StopVerdict:
        return StopVerdict.CONTINUE


class TimeoutCondition(Condition):
    """Stop after N seconds elapsed."""

    def __init__(self, timeout: float):
        self.timeout = timeout

    def evaluate(self, ctx: EvalContext) -> StopVerdict:
        if self.timeout > 0 and ctx.elapsed_seconds >= self.timeout:
            print(f"\n[ScreenBot] Timeout reached ({self.timeout}s). Stopping.")
            return StopVerdict.STOP
        return StopVerdict.CONTINUE


class HotkeyCondition(Condition):
    """Stop when a global hotkey is pressed."""

    def __init__(self, listener: GlobalHotkeyListener):
        self.listener = listener

    def evaluate(self, ctx: EvalContext) -> StopVerdict:
        if self.listener.is_triggered():
            print(f"\n[ScreenBot] Hotkey pressed. Stopping.")
            return StopVerdict.STOP
        return StopVerdict.CONTINUE


class DetectionCondition(Condition):
    """Stop when a specific class is detected."""

    def __init__(self, class_name: str, min_confidence: float, action: str = "stop"):
        self.class_name = class_name
        self.min_confidence = min_confidence
        self.action = action

    def evaluate(self, ctx: EvalContext) -> StopVerdict:
        for det in ctx.detections:
            if det.class_name == self.class_name and det.confidence >= self.min_confidence:
                print(f"\n[ScreenBot] Detected '{self.class_name}' "
                      f"(conf={det.confidence:.2f}). {self.action.capitalize()}.")
                if self.action == "pause":
                    return StopVerdict.PAUSE
                return StopVerdict.STOP
        return StopVerdict.CONTINUE


class DisappearanceCondition(Condition):
    """Stop when a class disappears for N seconds."""

    def __init__(self, class_name: str, absent_for: float, action: str = "stop"):
        self.class_name = class_name
        self.absent_for = absent_for
        self.action = action
        self._last_seen: float | None = None
        self._ever_seen = False

    def evaluate(self, ctx: EvalContext) -> StopVerdict:
        is_present = any(
            d.class_name == self.class_name for d in ctx.detections
        )

        if is_present:
            self._last_seen = ctx.current_time
            self._ever_seen = True
            return StopVerdict.CONTINUE

        # Only trigger if the object was seen at least once before
        if not self._ever_seen or self._last_seen is None:
            return StopVerdict.CONTINUE

        absent_duration = ctx.current_time - self._last_seen
        if absent_duration >= self.absent_for:
            print(f"\n[ScreenBot] '{self.class_name}' absent for "
                  f"{absent_duration:.1f}s. {self.action.capitalize()}.")
            if self.action == "pause":
                return StopVerdict.PAUSE
            return StopVerdict.STOP

        return StopVerdict.CONTINUE


class MaxActionsCondition(Condition):
    """Stop after N total actions executed."""

    def __init__(self, max_actions: int):
        self.max_actions = max_actions

    def evaluate(self, ctx: EvalContext) -> StopVerdict:
        if self.max_actions > 0 and ctx.total_actions_executed >= self.max_actions:
            print(f"\n[ScreenBot] Max actions ({self.max_actions}) reached. Stopping.")
            return StopVerdict.STOP
        return StopVerdict.CONTINUE


class StopConditionEvaluator:
    """Composite evaluator that checks all configured stop conditions."""

    def __init__(self, config: StopConditionConfig):
        self.conditions: list[Condition] = []
        self._hotkey_listener: GlobalHotkeyListener | None = None

        # Timeout
        if config.timeout > 0:
            self.conditions.append(TimeoutCondition(config.timeout))

        # Hotkey
        if config.hotkey:
            self._hotkey_listener = GlobalHotkeyListener(config.hotkey)
            self.conditions.append(HotkeyCondition(self._hotkey_listener))

        # Detection-based stop
        if config.on_detect and config.on_detect.class_name:
            self.conditions.append(DetectionCondition(
                class_name=config.on_detect.class_name,
                min_confidence=config.on_detect.min_confidence,
                action=config.on_detect.action,
            ))

        # Disappearance-based stop
        if config.on_disappear and config.on_disappear.class_name:
            self.conditions.append(DisappearanceCondition(
                class_name=config.on_disappear.class_name,
                absent_for=config.on_disappear.absent_for,
                action=config.on_disappear.action,
            ))

        # Max actions
        if config.max_actions > 0:
            self.conditions.append(MaxActionsCondition(config.max_actions))

    def start(self):
        """Start any background listeners (e.g., hotkey)."""
        if self._hotkey_listener:
            self._hotkey_listener.start()
            print(f"[ScreenBot] Hotkey listener active. Press configured key to stop.")

    def stop(self):
        """Stop any background listeners."""
        if self._hotkey_listener:
            self._hotkey_listener.stop()

    def check(self, detections: list[Detection], elapsed: float,
              action_count: int) -> StopVerdict:
        """Evaluate all conditions. Returns the most severe verdict."""
        ctx = EvalContext(
            detections=detections,
            elapsed_seconds=elapsed,
            total_actions_executed=action_count,
            current_time=time.time(),
        )

        for condition in self.conditions:
            verdict = condition.evaluate(ctx)
            if verdict == StopVerdict.STOP:
                return StopVerdict.STOP
            if verdict == StopVerdict.PAUSE:
                return StopVerdict.PAUSE

        return StopVerdict.CONTINUE
