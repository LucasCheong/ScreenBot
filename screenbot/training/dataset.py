"""Dataset preparation: validation, splitting, and YOLO data.yaml generation."""

from __future__ import annotations

import os
import random
import shutil
from pathlib import Path

import yaml

from screenbot.config import DatasetConfig


def generate_classes_file(project_dir: Path, classes: list[str]) -> Path:
    """Write classes.txt to captures/ for LabelImg to use."""
    captures_dir = project_dir / "captures"
    captures_dir.mkdir(parents=True, exist_ok=True)
    classes_path = captures_dir / "classes.txt"
    classes_path.write_text("\n".join(classes) + "\n", encoding="utf-8")
    print(f"[ScreenBot] classes.txt written to {classes_path}")
    return classes_path


def validate_annotations(captures_dir: Path, classes: list[str]) -> dict:
    """Validate YOLO-format annotations in captures/ directory.

    Returns a dict with 'errors', 'warnings', 'stats'.
    """
    errors: list[str] = []
    warnings: list[str] = []
    image_exts = {".png", ".jpg", ".jpeg", ".bmp"}
    num_classes = len(classes)

    images = sorted(
        f for f in captures_dir.iterdir()
        if f.suffix.lower() in image_exts
    )

    labeled = 0
    unlabeled = 0
    total_annotations = 0
    class_counts: dict[int, int] = {}

    for img_path in images:
        label_path = img_path.with_suffix(".txt")
        if not label_path.exists():
            unlabeled += 1
            continue

        labeled += 1
        lines = label_path.read_text(encoding="utf-8").strip().split("\n")
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            if not line:
                continue
            parts = line.split()
            if len(parts) != 5:
                errors.append(
                    f"{label_path.name}:{line_num}: expected 5 values "
                    f"(class x y w h), got {len(parts)}"
                )
                continue

            try:
                class_id = int(parts[0])
                coords = [float(p) for p in parts[1:]]
            except ValueError:
                errors.append(f"{label_path.name}:{line_num}: invalid number format")
                continue

            if class_id < 0 or class_id >= num_classes:
                errors.append(
                    f"{label_path.name}:{line_num}: class_id {class_id} "
                    f"out of range [0, {num_classes - 1}]"
                )
                continue

            if any(c < 0.0 or c > 1.0 for c in coords):
                errors.append(
                    f"{label_path.name}:{line_num}: coordinates must be in [0, 1]"
                )
                continue

            total_annotations += 1
            class_counts[class_id] = class_counts.get(class_id, 0) + 1

    if unlabeled > 0:
        warnings.append(f"{unlabeled} images have no label file (will be skipped)")

    if labeled == 0:
        errors.append("No labeled images found. Please annotate images with LabelImg first.")

    stats = {
        "total_images": len(images),
        "labeled": labeled,
        "unlabeled": unlabeled,
        "total_annotations": total_annotations,
        "class_counts": {classes[k]: v for k, v in class_counts.items() if k < len(classes)},
    }

    return {"errors": errors, "warnings": warnings, "stats": stats}


def prepare_dataset(project_dir: Path, config: DatasetConfig) -> Path:
    """Split labeled images into train/val and generate data.yaml.

    Returns path to generated data.yaml.
    """
    captures_dir = project_dir / "captures"
    dataset_dir = project_dir / "dataset"
    image_exts = {".png", ".jpg", ".jpeg", ".bmp"}

    # Find all labeled images
    labeled_images = sorted(
        f for f in captures_dir.iterdir()
        if f.suffix.lower() in image_exts and f.with_suffix(".txt").exists()
    )

    if not labeled_images:
        raise ValueError("No labeled images found in captures/. Please label images first.")

    # Create dataset directory structure
    for split in ("train", "val"):
        (dataset_dir / "images" / split).mkdir(parents=True, exist_ok=True)
        (dataset_dir / "labels" / split).mkdir(parents=True, exist_ok=True)

    # Shuffle and split
    random.shuffle(labeled_images)
    split_idx = int(len(labeled_images) * config.train_split)
    train_images = labeled_images[:split_idx]
    val_images = labeled_images[split_idx:]

    # Copy files
    for split_name, split_images in [("train", train_images), ("val", val_images)]:
        for img_path in split_images:
            label_path = img_path.with_suffix(".txt")
            # Copy image
            shutil.copy2(str(img_path), str(dataset_dir / "images" / split_name / img_path.name))
            # Copy label
            shutil.copy2(str(label_path), str(dataset_dir / "labels" / split_name / label_path.name))

    # Generate data.yaml
    data_yaml = {
        "path": str(dataset_dir.resolve()),
        "train": "images/train",
        "val": "images/val",
        "names": {i: name for i, name in enumerate(config.classes)},
    }

    data_yaml_path = dataset_dir / "data.yaml"
    with open(data_yaml_path, "w", encoding="utf-8") as f:
        yaml.dump(data_yaml, f, default_flow_style=False, allow_unicode=True)

    print(f"[ScreenBot] Dataset prepared:")
    print(f"  Train: {len(train_images)} images")
    print(f"  Val:   {len(val_images)} images")
    print(f"  data.yaml: {data_yaml_path}")

    return data_yaml_path


def get_dataset_stats(dataset_dir: Path) -> dict:
    """Get statistics about a prepared dataset."""
    stats = {}
    for split in ("train", "val"):
        img_dir = dataset_dir / "images" / split
        if img_dir.exists():
            stats[split] = len(list(img_dir.iterdir()))
        else:
            stats[split] = 0
    return stats
