"""YOLOv8 training wrapper using Ultralytics API."""

from __future__ import annotations

from pathlib import Path

from screenbot.config import TrainingConfig


class ModelTrainer:
    """Thin wrapper around Ultralytics YOLO training."""

    def __init__(self, config: TrainingConfig, data_yaml: Path, project_dir: Path):
        self.config = config
        self.data_yaml = data_yaml
        self.project_dir = project_dir
        self.models_dir = project_dir / "models"
        self.models_dir.mkdir(parents=True, exist_ok=True)

    def train(self, resume: bool = False) -> Path:
        """Train the YOLOv8 model. Returns path to best.pt."""
        from ultralytics import YOLO

        if resume:
            last_pt = self.models_dir / "last.pt"
            if last_pt.exists():
                print(f"[ScreenBot] Resuming training from {last_pt}")
                model = YOLO(str(last_pt))
            else:
                print("[ScreenBot] No last.pt found, starting fresh training")
                model = YOLO(self.config.model_base)
        else:
            print(f"[ScreenBot] Loading base model: {self.config.model_base}")
            model = YOLO(self.config.model_base)

        print(f"[ScreenBot] Starting training...")
        print(f"  Dataset: {self.data_yaml}")
        print(f"  Epochs: {self.config.epochs}")
        print(f"  Image size: {self.config.image_size}")
        print(f"  Batch size: {self.config.batch_size}")
        print(f"  Device: {self.config.device}")

        results = model.train(
            data=str(self.data_yaml),
            epochs=self.config.epochs,
            imgsz=self.config.image_size,
            batch=self.config.batch_size,
            device=self.config.device,
            patience=self.config.patience,
            project=str(self.project_dir),
            name="train_run",
            exist_ok=True,
        )

        # Copy best.pt and last.pt to models/
        train_dir = self.project_dir / "train_run"
        weights_dir = train_dir / "weights"

        best_src = weights_dir / "best.pt"
        last_src = weights_dir / "last.pt"
        best_dst = self.models_dir / "best.pt"
        last_dst = self.models_dir / "last.pt"

        import shutil
        if best_src.exists():
            shutil.copy2(str(best_src), str(best_dst))
            print(f"[ScreenBot] Best model saved to: {best_dst}")
        if last_src.exists():
            shutil.copy2(str(last_src), str(last_dst))

        return best_dst

    def evaluate(self) -> dict:
        """Evaluate the trained model and return metrics."""
        from ultralytics import YOLO

        model_path = self.models_dir / "best.pt"
        if not model_path.exists():
            raise FileNotFoundError(f"No trained model found at {model_path}")

        model = YOLO(str(model_path))
        results = model.val(data=str(self.data_yaml))

        metrics = {
            "mAP50": float(results.box.map50) if hasattr(results.box, 'map50') else None,
            "mAP50-95": float(results.box.map) if hasattr(results.box, 'map') else None,
            "precision": float(results.box.mp) if hasattr(results.box, 'mp') else None,
            "recall": float(results.box.mr) if hasattr(results.box, 'mr') else None,
        }

        print(f"[ScreenBot] Evaluation results:")
        for k, v in metrics.items():
            if v is not None:
                print(f"  {k}: {v:.4f}")

        return metrics
