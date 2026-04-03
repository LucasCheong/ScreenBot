"""Configuration system for ScreenBot - YAML loading, validation, and dataclasses."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class CaptureConfig:
    monitor: int = 0
    region: list[int] | None = None  # [x, y, w, h] or None for full screen
    fps: int = 5
    max_frames: int = 500
    duration: int = 60  # seconds, 0 = unlimited
    output_format: str = "png"
    deduplicate: bool = True
    dedup_threshold: float = 0.95


@dataclass
class DatasetConfig:
    train_split: float = 0.8
    classes: list[str] = field(default_factory=lambda: ["object_a"])


@dataclass
class TrainingConfig:
    model_base: str = "yolov8n.pt"
    epochs: int = 100
    image_size: int = 640
    batch_size: int = 16
    device: str = "0"
    patience: int = 20


@dataclass
class DetectionConfig:
    model_path: str = "models/best.pt"
    confidence: float = 0.5
    iou_threshold: float = 0.45
    monitor: int = 0
    region: list[int] | None = None
    show_overlay: bool = True


@dataclass
class ActionStep:
    type: str = "click"  # click, hotkey, type, drag, wait
    target: str = "center"  # center, top_left, random_within
    button: str = "left"
    keys: list[str] = field(default_factory=list)
    text: str = ""
    delay_before: float = 0.0
    delay_after: float = 0.5
    duration: float = 0.0


@dataclass
class ActionTrigger:
    class_name: str = ""
    min_confidence: float = 0.5
    condition: str = "appears"  # appears, present, disappears


@dataclass
class ActionMapping:
    trigger: ActionTrigger = field(default_factory=ActionTrigger)
    do: list[ActionStep] = field(default_factory=list)
    cooldown: float = 2.0
    priority: int = 1


@dataclass
class OnDetectStop:
    class_name: str = ""
    min_confidence: float = 0.8
    action: str = "stop"  # stop or pause


@dataclass
class OnDisappearStop:
    class_name: str = ""
    absent_for: float = 5.0
    action: str = "stop"


@dataclass
class StopConditionConfig:
    timeout: int = 3600  # seconds, 0 = no limit
    hotkey: str = "F9"
    max_actions: int = 1000
    on_detect: OnDetectStop | None = None
    on_disappear: OnDisappearStop | None = None


@dataclass
class ProjectConfig:
    name: str = "my_bot"
    description: str = ""
    capture: CaptureConfig = field(default_factory=CaptureConfig)
    dataset: DatasetConfig = field(default_factory=DatasetConfig)
    training: TrainingConfig = field(default_factory=TrainingConfig)
    detection: DetectionConfig = field(default_factory=DetectionConfig)
    actions: list[ActionMapping] = field(default_factory=list)
    stop_conditions: StopConditionConfig = field(default_factory=StopConditionConfig)


def _parse_action_step(data: dict) -> ActionStep:
    return ActionStep(
        type=data.get("type", "click"),
        target=data.get("target", "center"),
        button=data.get("button", "left"),
        keys=data.get("keys", []),
        text=data.get("text", ""),
        delay_before=data.get("delay_before", 0.0),
        delay_after=data.get("delay_after", 0.5),
        duration=data.get("duration", 0.0),
    )


def _parse_action_mapping(data: dict) -> ActionMapping:
    trigger_data = data.get("trigger", {})
    trigger = ActionTrigger(
        class_name=trigger_data.get("class", ""),
        min_confidence=trigger_data.get("min_confidence", 0.5),
        condition=trigger_data.get("condition", "appears"),
    )
    steps = [_parse_action_step(s) for s in data.get("do", [])]
    return ActionMapping(
        trigger=trigger,
        do=steps,
        cooldown=data.get("cooldown", 2.0),
        priority=data.get("priority", 1),
    )


def _parse_stop_conditions(data: dict) -> StopConditionConfig:
    on_detect = None
    if "on_detect" in data and data["on_detect"]:
        od = data["on_detect"]
        on_detect = OnDetectStop(
            class_name=od.get("class", ""),
            min_confidence=od.get("min_confidence", 0.8),
            action=od.get("action", "stop"),
        )

    on_disappear = None
    if "on_disappear" in data and data["on_disappear"]:
        od = data["on_disappear"]
        on_disappear = OnDisappearStop(
            class_name=od.get("class", ""),
            absent_for=od.get("absent_for", 5.0),
            action=od.get("action", "stop"),
        )

    return StopConditionConfig(
        timeout=data.get("timeout", 3600),
        hotkey=data.get("hotkey", "F9"),
        max_actions=data.get("max_actions", 1000),
        on_detect=on_detect,
        on_disappear=on_disappear,
    )


def load_config(path: Path) -> ProjectConfig:
    """Load and parse a project config.yaml file."""
    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    project = raw.get("project", {})
    cap = raw.get("capture", {})
    ds = raw.get("dataset", {})
    tr = raw.get("training", {})
    det = raw.get("detection", {})

    capture_cfg = CaptureConfig(
        monitor=cap.get("monitor", 0),
        region=cap.get("region"),
        fps=cap.get("fps", 5),
        max_frames=cap.get("max_frames", 500),
        duration=cap.get("duration", 60),
        output_format=cap.get("output_format", "png"),
        deduplicate=cap.get("deduplicate", True),
        dedup_threshold=cap.get("dedup_threshold", 0.95),
    )

    dataset_cfg = DatasetConfig(
        train_split=ds.get("train_split", 0.8),
        classes=ds.get("classes", ["object_a"]),
    )

    training_cfg = TrainingConfig(
        model_base=tr.get("model_base", "yolov8n.pt"),
        epochs=tr.get("epochs", 100),
        image_size=tr.get("image_size", 640),
        batch_size=tr.get("batch_size", 16),
        device=tr.get("device", "0"),
        patience=tr.get("patience", 20),
    )

    detection_cfg = DetectionConfig(
        model_path=det.get("model_path", "models/best.pt"),
        confidence=det.get("confidence", 0.5),
        iou_threshold=det.get("iou_threshold", 0.45),
        monitor=det.get("monitor", 0),
        region=det.get("region"),
        show_overlay=det.get("show_overlay", True),
    )

    actions = [_parse_action_mapping(a) for a in raw.get("actions", [])]

    stop_cfg = _parse_stop_conditions(raw.get("stop_conditions", {}))

    return ProjectConfig(
        name=project.get("name", "my_bot"),
        description=project.get("description", ""),
        capture=capture_cfg,
        dataset=dataset_cfg,
        training=training_cfg,
        detection=detection_cfg,
        actions=actions,
        stop_conditions=stop_cfg,
    )


def validate_config(config: ProjectConfig) -> list[str]:
    """Validate config and return list of error messages (empty = valid)."""
    errors: list[str] = []

    if config.capture.fps < 1 or config.capture.fps > 60:
        errors.append(f"capture.fps must be 1-60, got {config.capture.fps}")

    if config.capture.region is not None:
        if len(config.capture.region) != 4:
            errors.append("capture.region must be [x, y, w, h] (4 integers)")
        elif any(v < 0 for v in config.capture.region):
            errors.append("capture.region values must be non-negative")

    if not config.dataset.classes:
        errors.append("dataset.classes must have at least one class name")

    if not 0.1 <= config.dataset.train_split <= 0.99:
        errors.append(f"dataset.train_split must be 0.1-0.99, got {config.dataset.train_split}")

    if config.training.epochs < 1:
        errors.append(f"training.epochs must be >= 1, got {config.training.epochs}")

    if not 0.0 < config.detection.confidence < 1.0:
        errors.append(f"detection.confidence must be 0-1, got {config.detection.confidence}")

    for i, am in enumerate(config.actions):
        if not am.trigger.class_name:
            errors.append(f"actions[{i}].trigger.class must not be empty")
        if am.trigger.condition not in ("appears", "present", "disappears"):
            errors.append(f"actions[{i}].trigger.condition must be appears/present/disappears")
        if not am.do:
            errors.append(f"actions[{i}].do must have at least one action step")
        for j, step in enumerate(am.do):
            if step.type not in ("click", "hotkey", "type", "drag", "wait"):
                errors.append(f"actions[{i}].do[{j}].type must be click/hotkey/type/drag/wait")

    return errors


def generate_default_config(project_dir: Path, name: str = "my_bot",
                            classes: list[str] | None = None) -> Path:
    """Generate a default config.yaml in the project directory."""
    if classes is None:
        classes = ["object_a", "object_b"]

    classes_yaml = "\n".join(f'    - "{c}"' for c in classes)

    config_content = f"""# ScreenBot Project Configuration
project:
  name: "{name}"
  description: ""

# Screen capture settings
capture:
  monitor: 0              # 0 = primary monitor
  region: null             # null = full screen, or [x, y, w, h]
  fps: 5                   # Capture frames per second
  max_frames: 500          # Max frames to capture (0 = unlimited)
  duration: 60             # Max capture duration in seconds (0 = unlimited)
  output_format: "png"
  deduplicate: true        # Skip near-identical frames
  dedup_threshold: 0.95    # SSIM similarity threshold

# Dataset / labeling settings
dataset:
  train_split: 0.8         # Train/val split ratio
  classes:
{classes_yaml}

# Training settings
training:
  model_base: "yolov8n.pt" # Base model: yolov8n/s/m/l/x
  epochs: 100
  image_size: 640
  batch_size: 16
  device: "0"              # "0" for GPU, "cpu" for CPU only
  patience: 20             # Early stopping patience

# Detection settings
detection:
  model_path: "models/best.pt"
  confidence: 0.5
  iou_threshold: 0.45
  monitor: 0
  region: null
  show_overlay: true

# Action mappings: what to do when objects are detected
actions:
  - trigger:
      class: "{classes[0]}"
      min_confidence: 0.6
      condition: "appears"    # appears / present / disappears
    do:
      - type: "click"
        target: "center"      # center / top_left / random_within
        button: "left"
        delay_before: 0.1
        delay_after: 0.5
    cooldown: 2.0             # Seconds before re-triggering
    priority: 1               # Lower = higher priority

# Stop conditions
stop_conditions:
  timeout: 3600              # Stop after N seconds (0 = no limit)
  hotkey: "F9"               # Press to stop
  max_actions: 1000          # Safety limit
  # on_detect:               # Uncomment to stop on specific detection
  #   class: "end_screen"
  #   min_confidence: 0.8
  # on_disappear:            # Uncomment to stop when object disappears
  #   class: "health_bar"
  #   absent_for: 5.0
"""
    config_path = project_dir / "config.yaml"
    config_path.write_text(config_content, encoding="utf-8")
    return config_path


def get_project_dir(project_path: str) -> Path:
    """Resolve and validate a project directory path."""
    project_dir = Path(project_path).resolve()
    return project_dir


def get_config_path(project_dir: Path) -> Path:
    """Get the config.yaml path for a project directory."""
    return project_dir / "config.yaml"
