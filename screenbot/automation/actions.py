"""Action type definitions for automation."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ClickAction:
    target: str = "center"  # center, top_left, random_within
    button: str = "left"
    delay_before: float = 0.0
    delay_after: float = 0.5


@dataclass
class HotkeyAction:
    keys: list[str] = field(default_factory=list)
    delay_after: float = 0.2


@dataclass
class TypeAction:
    text: str = ""
    delay_after: float = 0.2


@dataclass
class DragAction:
    target: str = "center"
    duration: float = 0.5
    delay_after: float = 0.5


@dataclass
class WaitAction:
    duration: float = 1.0


# Union type for all actions
from typing import Union
Action = Union[ClickAction, HotkeyAction, TypeAction, DragAction, WaitAction]


def build_action(action_dict: dict) -> Action:
    """Build an Action object from a config dictionary."""
    action_type = action_dict.get("type", "click")

    if action_type == "click":
        return ClickAction(
            target=action_dict.get("target", "center"),
            button=action_dict.get("button", "left"),
            delay_before=action_dict.get("delay_before", 0.0),
            delay_after=action_dict.get("delay_after", 0.5),
        )
    elif action_type == "hotkey":
        return HotkeyAction(
            keys=action_dict.get("keys", []),
            delay_after=action_dict.get("delay_after", 0.2),
        )
    elif action_type == "type":
        return TypeAction(
            text=action_dict.get("text", ""),
            delay_after=action_dict.get("delay_after", 0.2),
        )
    elif action_type == "drag":
        return DragAction(
            target=action_dict.get("target", "center"),
            duration=action_dict.get("duration", 0.5),
            delay_after=action_dict.get("delay_after", 0.5),
        )
    elif action_type == "wait":
        return WaitAction(
            duration=action_dict.get("duration", 1.0),
        )
    else:
        raise ValueError(f"Unknown action type: {action_type}")
