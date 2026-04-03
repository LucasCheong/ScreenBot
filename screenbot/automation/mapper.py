"""Action mapper: maps detections to actions with state tracking, cooldowns, and priorities."""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from screenbot.automation.actions import Action, build_action
from screenbot.config import ActionMapping
from screenbot.detection.detector import Detection
from screenbot.utils.screen import compute_iou


@dataclass
class TrackedObject:
    """Tracks a previously-seen object instance."""
    class_name: str
    bbox: tuple[int, int, int, int]
    last_seen: float
    last_action_at: float = 0.0


@dataclass
class ActionResult:
    """An action to execute, paired with its triggering detection."""
    actions: list[Action]
    detection: Detection
    mapping: ActionMapping


class ActionMapper:
    """Decision engine that maps detections to actions based on config rules."""

    IOU_MATCH_THRESHOLD = 0.5

    def __init__(self, action_configs: list[ActionMapping]):
        self.configs = sorted(action_configs, key=lambda c: c.priority)
        self._previous_objects: list[TrackedObject] = []

    def _match_to_previous(self, detection: Detection) -> TrackedObject | None:
        """Find a matching previously-seen object using IoU."""
        best_match: TrackedObject | None = None
        best_iou = 0.0

        for tracked in self._previous_objects:
            if tracked.class_name != detection.class_name:
                continue
            iou = compute_iou(tracked.bbox, detection.bbox)
            if iou > self.IOU_MATCH_THRESHOLD and iou > best_iou:
                best_iou = iou
                best_match = tracked

        return best_match

    def _update_tracked_objects(self, detections: list[Detection], now: float):
        """Update the tracked objects state with current detections."""
        new_tracked: list[TrackedObject] = []
        matched_prev_indices: set[int] = set()

        for det in detections:
            matched = False
            for i, tracked in enumerate(self._previous_objects):
                if i in matched_prev_indices:
                    continue
                if tracked.class_name != det.class_name:
                    continue
                iou = compute_iou(tracked.bbox, det.bbox)
                if iou > self.IOU_MATCH_THRESHOLD:
                    # Update existing tracked object
                    tracked.bbox = det.bbox
                    tracked.last_seen = now
                    new_tracked.append(tracked)
                    matched_prev_indices.add(i)
                    matched = True
                    break

            if not matched:
                # New object
                new_tracked.append(TrackedObject(
                    class_name=det.class_name,
                    bbox=det.bbox,
                    last_seen=now,
                    last_action_at=0.0,
                ))

        self._previous_objects = new_tracked

    def resolve(self, detections: list[Detection]) -> list[ActionResult]:
        """Given current detections, decide which actions to fire.

        Returns a list of ActionResult sorted by priority.
        """
        now = time.time()
        results: list[ActionResult] = []

        # Determine which detections are "new" (appears) vs "existing" (present)
        detection_states: dict[int, str] = {}  # det index -> "appears" or "present"
        for i, det in enumerate(detections):
            match = self._match_to_previous(det)
            if match is None:
                detection_states[i] = "appears"
            else:
                detection_states[i] = "present"

        # Check for "disappears": previous objects not matched in current frame
        disappeared_classes: set[str] = set()
        for tracked in self._previous_objects:
            still_present = False
            for det in detections:
                if det.class_name != tracked.class_name:
                    continue
                iou = compute_iou(tracked.bbox, det.bbox)
                if iou > self.IOU_MATCH_THRESHOLD:
                    still_present = True
                    break
            if not still_present:
                disappeared_classes.add(tracked.class_name)

        # Match detections to action configs
        for config in self.configs:
            trigger = config.trigger

            if trigger.condition == "disappears":
                # Handle disappearance-based triggers
                if trigger.class_name in disappeared_classes:
                    # Create a synthetic detection for the disappeared object
                    for tracked in self._previous_objects:
                        if tracked.class_name == trigger.class_name:
                            # Check cooldown
                            if now - tracked.last_action_at < config.cooldown:
                                continue
                            synthetic_det = Detection(
                                class_name=tracked.class_name,
                                confidence=1.0,
                                bbox=tracked.bbox,
                                center=((tracked.bbox[0] + tracked.bbox[2]) // 2,
                                        (tracked.bbox[1] + tracked.bbox[3]) // 2),
                                timestamp=now,
                            )
                            actions = [build_action({
                                "type": step.type,
                                "target": step.target,
                                "button": step.button,
                                "keys": step.keys,
                                "text": step.text,
                                "delay_before": step.delay_before,
                                "delay_after": step.delay_after,
                                "duration": step.duration,
                            }) for step in config.do]
                            results.append(ActionResult(
                                actions=actions,
                                detection=synthetic_det,
                                mapping=config,
                            ))
                            tracked.last_action_at = now
                            break
                continue

            # Handle "appears" and "present" triggers
            for i, det in enumerate(detections):
                if det.class_name != trigger.class_name:
                    continue
                if det.confidence < trigger.min_confidence:
                    continue

                det_state = detection_states.get(i, "present")
                if trigger.condition != det_state:
                    continue

                # Check cooldown via tracked objects
                match = self._match_to_previous(det)
                if match and now - match.last_action_at < config.cooldown:
                    continue

                # Build actions
                actions = [build_action({
                    "type": step.type,
                    "target": step.target,
                    "button": step.button,
                    "keys": step.keys,
                    "text": step.text,
                    "delay_before": step.delay_before,
                    "delay_after": step.delay_after,
                    "duration": step.duration,
                }) for step in config.do]

                results.append(ActionResult(
                    actions=actions,
                    detection=det,
                    mapping=config,
                ))

                # Mark cooldown on the tracked object
                if match:
                    match.last_action_at = now

        # Update tracked objects state for next frame
        self._update_tracked_objects(detections, now)

        return results

    def get_disappeared_classes(self, detections: list[Detection]) -> set[str]:
        """Get classes that were previously seen but are no longer detected."""
        current_classes = {d.class_name for d in detections}
        previous_classes = {t.class_name for t in self._previous_objects}
        return previous_classes - current_classes
