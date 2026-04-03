"""CLI entry point for ScreenBot - all subcommands integrated."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

from screenbot.utils.screen import set_dpi_awareness


def cmd_init(args):
    """Initialize a new ScreenBot project."""
    from screenbot.config import generate_default_config
    from screenbot.training.dataset import generate_classes_file

    project_dir = Path(args.project_dir).resolve()

    # Create directory structure
    for subdir in ["captures", "dataset", "models", "logs"]:
        (project_dir / subdir).mkdir(parents=True, exist_ok=True)

    # Parse classes
    classes = [c.strip() for c in args.classes.split(",") if c.strip()] if args.classes else None

    # Generate config
    name = args.name or project_dir.name
    config_path = generate_default_config(project_dir, name=name, classes=classes)
    print(f"[ScreenBot] Config created: {config_path}")

    # Generate classes.txt for LabelImg
    from screenbot.config import load_config
    config = load_config(config_path)
    generate_classes_file(project_dir, config.dataset.classes)

    print(f"\n[ScreenBot] Project initialized at: {project_dir}")
    print(f"  Next steps:")
    print(f"  1. Edit config.yaml to customize settings")
    print(f"  2. Run: screenbot capture {project_dir}")
    print(f"  3. Run: screenbot label {project_dir}")
    print(f"  4. Run: screenbot prepare {project_dir}")
    print(f"  5. Run: screenbot train {project_dir}")
    print(f"  6. Run: screenbot run {project_dir}")


def cmd_capture(args):
    """Start screen capture."""
    from screenbot.config import load_config, get_config_path
    from screenbot.capture.recorder import ScreenRecorder

    project_dir = Path(args.project_dir).resolve()
    config = load_config(get_config_path(project_dir))

    # CLI overrides
    if args.fps:
        config.capture.fps = args.fps
    if args.duration:
        config.capture.duration = args.duration
    if args.max_frames:
        config.capture.max_frames = args.max_frames
    if args.region:
        if args.region == "select":
            # Interactive region selection
            from screenbot.utils.region_selector import select_screen_region
            region = select_screen_region()
            if region:
                config.capture.region = list(region)
        else:
            parts = [int(x) for x in args.region.split(",")]
            if len(parts) == 4:
                config.capture.region = parts

    captures_dir = project_dir / "captures"
    recorder = ScreenRecorder(config.capture, captures_dir)
    recorder.start()


def cmd_label(args):
    """Launch LabelImg on the captures directory."""
    project_dir = Path(args.project_dir).resolve()
    captures_dir = project_dir / "captures"
    classes_file = captures_dir / "classes.txt"

    if not captures_dir.exists() or not any(captures_dir.iterdir()):
        print("[ScreenBot] Error: No captures found. Run 'screenbot capture' first.")
        sys.exit(1)

    if not classes_file.exists():
        # Generate classes.txt from config
        from screenbot.config import load_config, get_config_path
        from screenbot.training.dataset import generate_classes_file
        config = load_config(get_config_path(project_dir))
        generate_classes_file(project_dir, config.dataset.classes)

    print(f"[ScreenBot] Opening LabelImg...")
    print(f"  Images: {captures_dir}")
    print(f"  Classes: {classes_file}")
    print(f"\n  Tips:")
    print(f"  - Select 'YOLO' format in LabelImg (View > Change Save Format)")
    print(f"  - Draw bounding boxes around objects")
    print(f"  - Save labels (Ctrl+S) for each image")
    print(f"  - Labels will be saved as .txt files next to images\n")

    try:
        # Try to find and launch labelImg
        launched = False

        # Method 1: Try 'labelImg' as a standalone command (pip install creates this)
        try:
            subprocess.Popen(["labelImg", str(captures_dir),
                              str(classes_file), str(captures_dir)])
            launched = True
        except FileNotFoundError:
            pass

        # Method 2: Try python -m labelImg (only works when not frozen as exe)
        if not launched and not getattr(sys, 'frozen', False):
            try:
                subprocess.Popen([sys.executable, "-m", "labelImg",
                                  str(captures_dir), str(classes_file),
                                  str(captures_dir)])
                launched = True
            except FileNotFoundError:
                pass

        if launched:
            print("[ScreenBot] LabelImg launched. Close it when done labeling.")
        else:
            raise FileNotFoundError("labelImg not found")
    except FileNotFoundError:
        print("[ScreenBot] LabelImg not found. Install it with:")
        print("  pip install labelImg")
        print(f"\nThen open it manually and point it to: {captures_dir}")
    except Exception as e:
        print(f"[ScreenBot] Could not launch LabelImg: {e}")
        print(f"Open LabelImg manually and point it to: {captures_dir}")


def cmd_prepare(args):
    """Validate annotations and prepare the dataset for training."""
    from screenbot.config import load_config, get_config_path
    from screenbot.training.dataset import validate_annotations, prepare_dataset

    project_dir = Path(args.project_dir).resolve()
    config = load_config(get_config_path(project_dir))
    captures_dir = project_dir / "captures"

    # Validate
    print("[ScreenBot] Validating annotations...")
    report = validate_annotations(captures_dir, config.dataset.classes)

    # Print stats
    stats = report["stats"]
    print(f"\n  Total images: {stats['total_images']}")
    print(f"  Labeled: {stats['labeled']}")
    print(f"  Unlabeled: {stats['unlabeled']}")
    print(f"  Total annotations: {stats['total_annotations']}")
    if stats["class_counts"]:
        print(f"  Per class:")
        for cls, count in stats["class_counts"].items():
            print(f"    {cls}: {count}")

    # Print warnings
    for w in report["warnings"]:
        print(f"  [WARN] {w}")

    # Print errors
    if report["errors"]:
        print(f"\n  Errors found:")
        for e in report["errors"]:
            print(f"    [ERROR] {e}")
        if not args.force:
            print("\n[ScreenBot] Fix errors before preparing dataset. Use --force to skip validation.")
            sys.exit(1)

    if args.validate_only:
        print("\n[ScreenBot] Validation complete (--validate-only mode).")
        return

    # Prepare dataset
    print(f"\n[ScreenBot] Preparing dataset (split: {config.dataset.train_split})...")
    data_yaml = prepare_dataset(project_dir, config.dataset)
    print(f"\n[ScreenBot] Dataset ready! Next: screenbot train {project_dir}")


def cmd_train(args):
    """Train YOLOv8 model on the prepared dataset."""
    from screenbot.config import load_config, get_config_path
    from screenbot.training.trainer import ModelTrainer

    project_dir = Path(args.project_dir).resolve()
    config = load_config(get_config_path(project_dir))

    # CLI overrides
    if args.epochs:
        config.training.epochs = args.epochs
    if args.model:
        config.training.model_base = args.model
    if args.device:
        config.training.device = args.device

    data_yaml = project_dir / "dataset" / "data.yaml"
    if not data_yaml.exists():
        print("[ScreenBot] Error: dataset/data.yaml not found. Run 'screenbot prepare' first.")
        sys.exit(1)

    trainer = ModelTrainer(config.training, data_yaml, project_dir)
    best_pt = trainer.train(resume=args.resume)

    print(f"\n[ScreenBot] Training complete!")
    print(f"  Model saved: {best_pt}")
    print(f"  Next: screenbot run {project_dir}")


def cmd_test(args):
    """Test the model on captures (no actions, just display detections)."""
    from screenbot.config import load_config, get_config_path
    from screenbot.detection.detector import RealtimeDetector

    import cv2

    project_dir = Path(args.project_dir).resolve()
    config = load_config(get_config_path(project_dir))

    model_path = project_dir / config.detection.model_path
    if not model_path.exists():
        print(f"[ScreenBot] Error: Model not found at {model_path}")
        sys.exit(1)

    detector = RealtimeDetector(config.detection, model_path)

    # Test on captured images
    captures_dir = project_dir / "captures"
    image_exts = {".png", ".jpg", ".jpeg", ".bmp"}
    images = sorted(f for f in captures_dir.iterdir() if f.suffix.lower() in image_exts)

    if not images:
        print("[ScreenBot] No images found in captures/")
        sys.exit(1)

    print(f"[ScreenBot] Testing model on {len(images)} images...")
    print(f"  Press any key for next image, 'q' to quit\n")

    save_dir = project_dir / "test_results"
    if args.save:
        save_dir.mkdir(parents=True, exist_ok=True)

    for img_path in images:
        frame = cv2.imread(str(img_path))
        if frame is None:
            continue

        detections = detector.detect(frame)

        # Draw detections
        for det in detections:
            x1, y1, x2, y2 = det.bbox
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            label = f"{det.class_name} {det.confidence:.2f}"
            cv2.putText(frame, label, (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

        print(f"  {img_path.name}: {len(detections)} detections")
        for det in detections:
            print(f"    - {det.class_name} ({det.confidence:.2f}) at {det.bbox}")

        if args.save:
            cv2.imwrite(str(save_dir / img_path.name), frame)

        if args.show:
            # Scale down for display
            h, w = frame.shape[:2]
            if max(h, w) > 960:
                scale = 960 / max(h, w)
                frame = cv2.resize(frame, (int(w * scale), int(h * scale)))
            cv2.imshow("ScreenBot Test", frame)
            key = cv2.waitKey(0) & 0xFF
            if key == ord('q'):
                break

    cv2.destroyAllWindows()
    if args.save:
        print(f"\n[ScreenBot] Annotated images saved to: {save_dir}")
    print("[ScreenBot] Test complete.")


def cmd_run(args):
    """Start the real-time detection and automation loop."""
    from screenbot.config import load_config, get_config_path, validate_config
    from screenbot.detection.detector import RealtimeDetector
    from screenbot.detection.overlay import DebugOverlay
    from screenbot.automation.mapper import ActionMapper
    from screenbot.automation.executor import ActionExecutor
    from screenbot.conditions.stop import StopConditionEvaluator, StopVerdict

    import mss

    project_dir = Path(args.project_dir).resolve()
    config = load_config(get_config_path(project_dir))

    # Validate config
    errors = validate_config(config)
    if errors:
        print("[ScreenBot] Config validation errors:")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)

    model_path = project_dir / config.detection.model_path
    if not model_path.exists():
        print(f"[ScreenBot] Error: Model not found at {model_path}")
        print(f"  Run 'screenbot train {project_dir}' first.")
        sys.exit(1)

    dry_run = args.dry_run
    show_overlay = config.detection.show_overlay or args.overlay

    # Initialize components
    print("[ScreenBot] Initializing...")
    detector = RealtimeDetector(config.detection, model_path)
    mapper = ActionMapper(config.actions)
    executor = ActionExecutor()
    stop_eval = StopConditionEvaluator(config.stop_conditions)
    overlay = DebugOverlay() if show_overlay else None

    if dry_run:
        print("[ScreenBot] DRY RUN mode - no actions will be executed")

    print(f"[ScreenBot] Model: {model_path}")
    print(f"[ScreenBot] Confidence threshold: {config.detection.confidence}")
    print(f"[ScreenBot] Action mappings: {len(config.actions)}")
    print(f"[ScreenBot] Stop hotkey: {config.stop_conditions.hotkey}")
    print(f"[ScreenBot] Timeout: {config.stop_conditions.timeout}s")

    # Start hotkey listener
    stop_eval.start()
    detector.set_running(True)
    start_time = time.time()
    frame_count = 0

    print(f"\n[ScreenBot] Running! Press {config.stop_conditions.hotkey} to stop.\n")

    try:
        with mss.mss() as sct:
            monitor = detector._get_monitor(sct)
            executor.update_region_offset(detector.region_offset)

            while detector.is_running():
                loop_start = time.time()
                elapsed = loop_start - start_time

                # 1. Capture frame
                frame = detector.capture_frame(sct, monitor)
                frame_count += 1

                # 2. Detect objects
                detections = detector.detect(frame)

                # 3. Map detections to actions
                action_results = mapper.resolve(detections)

                # 4. Execute actions (unless dry run)
                if not dry_run:
                    for ar in action_results:
                        for action in ar.actions:
                            executor.execute(action, ar.detection)
                            print(f"  [ACTION] {action.__class__.__name__} on "
                                  f"'{ar.detection.class_name}' "
                                  f"({ar.detection.confidence:.2f})")

                elif action_results:
                    for ar in action_results:
                        print(f"  [DRY RUN] Would execute {len(ar.actions)} action(s) on "
                              f"'{ar.detection.class_name}' "
                              f"({ar.detection.confidence:.2f})")

                # 5. Check stop conditions
                verdict = stop_eval.check(
                    detections, elapsed, executor.total_actions
                )
                if verdict == StopVerdict.STOP:
                    break

                # 6. Draw overlay
                fps = frame_count / max(elapsed, 0.001)
                if overlay:
                    overlay.draw(frame, detections, fps=fps,
                                 action_count=executor.total_actions)

                # Progress
                det_summary = ", ".join(
                    f"{d.class_name}:{d.confidence:.2f}" for d in detections
                ) if detections else "none"
                print(f"\r[ScreenBot] Frame {frame_count} | "
                      f"FPS: {fps:.1f} | "
                      f"Detections: {det_summary} | "
                      f"Actions: {executor.total_actions}", end="")

    except KeyboardInterrupt:
        print(f"\n[ScreenBot] Interrupted by user (Ctrl+C).")
    except Exception as e:
        print(f"\n[ScreenBot] Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        detector.stop()
        stop_eval.stop()
        if overlay:
            overlay.close()

    print(f"\n[ScreenBot] Session complete:")
    print(f"  Frames processed: {frame_count}")
    print(f"  Total actions: {executor.total_actions}")
    print(f"  Duration: {time.time() - start_time:.1f}s")


def interactive_menu(parser, commands):
    """Interactive menu when no arguments are provided (e.g. double-click exe)."""
    # Persistent project path across menu iterations
    current_project = None

    while True:
        print()
        print("=" * 60)
        print("  ScreenBot - YOLOv8 Screen Object Detection & Automation")
        print("=" * 60)
        if current_project:
            print(f"  Current project: {current_project}")
        else:
            print("  Current project: (none)")
        print()
        print("  [1] init      - Initialize a new project")
        print("  [2] capture   - Capture screen frames")
        print("  [3] label     - Launch LabelImg for annotation")
        print("  [4] prepare   - Prepare dataset for training")
        print("  [5] train     - Train YOLOv8 model")
        print("  [6] test      - Test model on captured images")
        print("  [7] run       - Start detection & automation loop")
        print("  [8] switch    - Switch / select project")
        print("  [0] exit      - Exit")
        print()

        choice = input("Select command [0-8]: ").strip()

        if choice == "0":
            print("[ScreenBot] Bye!")
            break

        if choice == "8":
            new_path = input("  Project directory path: ").strip()
            if new_path:
                p = Path(new_path).resolve()
                if (p / "config.yaml").exists():
                    current_project = str(p)
                    print(f"  [ScreenBot] Switched to: {current_project}")
                else:
                    print(f"  [ScreenBot] No config.yaml found at {p}")
                    print(f"  Use [1] init to create a new project first.")
            continue

        cmd_map = {
            "1": "init", "2": "capture", "3": "label", "4": "prepare",
            "5": "train", "6": "test", "7": "run",
        }

        cmd_name = cmd_map.get(choice)
        if not cmd_name:
            print(f"[ScreenBot] Invalid choice: {choice}")
            continue

        # Get arguments interactively
        try:
            raw_args = _prompt_args_for(cmd_name, current_project)
            if raw_args is None:
                print("  [ScreenBot] Cancelled.")
                continue
            args = parser.parse_args([cmd_name] + raw_args)

            # Remember the project path after init or first use
            project_path = args.project_dir
            resolved = str(Path(project_path).resolve())
            if cmd_name == "init":
                current_project = resolved
                print(f"  [ScreenBot] Project set to: {current_project}")
            elif current_project is None:
                current_project = resolved

            handler = commands[cmd_name]
            handler(args)
        except SystemExit:
            pass  # argparse may call sys.exit on error
        except Exception as e:
            print(f"\n[ScreenBot] Error: {e}")
            import traceback
            traceback.print_exc()

        print()
        input("Press Enter to continue...")


def _prompt_args_for(cmd_name, current_project=None):
    """Prompt the user for arguments needed by a specific command.

    current_project: if set, auto-fills project_dir without asking.
    """
    if cmd_name == "init":
        # Always ask path for init since it creates a new project
        project_dir = input("  Project directory path: ").strip()
        if not project_dir:
            return None
        name = input("  Project name (Enter to skip): ").strip()
        classes = input("  Class names (comma-separated, Enter to skip): ").strip()
        args = [project_dir]
        if name:
            args += ["--name", name]
        if classes:
            args += ["--classes", classes]
        return args

    # For all other commands, use current_project if available
    project_dir = _get_project_dir(current_project)
    if not project_dir:
        return None

    if cmd_name == "capture":
        fps = input("  FPS (Enter for default): ").strip()
        duration = input("  Duration in seconds (Enter for default): ").strip()
        max_frames = input("  Max frames (Enter for default): ").strip()
        print("  Capture region options:")
        print("    [1] Full screen")
        print("    [2] Drag to select region")
        print("    [3] Enter coordinates manually")
        region_choice = input("  Choice [1-3] (Enter for full screen): ").strip()
        args = [project_dir]
        if fps:
            args += ["--fps", fps]
        if duration:
            args += ["--duration", duration]
        if max_frames:
            args += ["--max-frames", max_frames]
        if region_choice == "2":
            args += ["--region", "select"]
        elif region_choice == "3":
            coords = input("  Enter x,y,w,h: ").strip()
            if coords:
                args += ["--region", coords]
        return args

    elif cmd_name == "label":
        return [project_dir]

    elif cmd_name == "prepare":
        validate_only = input("  Validate only? (y/N): ").strip().lower()
        args = [project_dir]
        if validate_only == "y":
            args.append("--validate-only")
        return args

    elif cmd_name == "train":
        epochs = input("  Epochs (Enter for default): ").strip()
        device = input("  Device - 0=GPU, cpu=CPU (Enter for default): ").strip()
        resume = input("  Resume from last checkpoint? (y/N): ").strip().lower()
        args = [project_dir]
        if epochs:
            args += ["--epochs", epochs]
        if device:
            args += ["--device", device]
        if resume == "y":
            args.append("--resume")
        return args

    elif cmd_name == "test":
        show = input("  Show detections visually? (Y/n): ").strip().lower()
        save = input("  Save annotated images? (y/N): ").strip().lower()
        args = [project_dir]
        if show != "n":
            args.append("--show")
        if save == "y":
            args.append("--save")
        return args

    elif cmd_name == "run":
        dry_run = input("  Dry run (detect only, no actions)? (y/N): ").strip().lower()
        overlay = input("  Show debug overlay? (Y/n): ").strip().lower()
        args = [project_dir]
        if dry_run == "y":
            args.append("--dry-run")
        if overlay != "n":
            args.append("--overlay")
        return args

    return None


def _get_project_dir(current_project):
    """Get project directory, using current_project if available."""
    if current_project:
        print(f"  Using project: {current_project}")
        return current_project
    else:
        project_dir = input("  Project directory path: ").strip()
        return project_dir if project_dir else None


def main():
    """Main CLI entry point."""
    set_dpi_awareness()

    parser = argparse.ArgumentParser(
        prog="screenbot",
        description="ScreenBot - YOLOv8 screen object detection & automation tool",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # --- init ---
    p_init = subparsers.add_parser("init", help="Initialize a new project")
    p_init.add_argument("project_dir", help="Project directory path")
    p_init.add_argument("--name", help="Project name", default=None)
    p_init.add_argument("--classes", help="Comma-separated class names", default=None)

    # --- capture ---
    p_capture = subparsers.add_parser("capture", help="Capture screen frames")
    p_capture.add_argument("project_dir", help="Project directory path")
    p_capture.add_argument("--fps", type=int, help="Frames per second")
    p_capture.add_argument("--duration", type=int, help="Max duration in seconds")
    p_capture.add_argument("--max-frames", type=int, help="Max frames to capture")
    p_capture.add_argument("--region", help="Capture region: x,y,w,h")

    # --- label ---
    p_label = subparsers.add_parser("label", help="Launch LabelImg for annotation")
    p_label.add_argument("project_dir", help="Project directory path")

    # --- prepare ---
    p_prepare = subparsers.add_parser("prepare", help="Prepare dataset for training")
    p_prepare.add_argument("project_dir", help="Project directory path")
    p_prepare.add_argument("--validate-only", action="store_true",
                           help="Only validate, don't split")
    p_prepare.add_argument("--force", action="store_true",
                           help="Proceed despite validation errors")

    # --- train ---
    p_train = subparsers.add_parser("train", help="Train YOLOv8 model")
    p_train.add_argument("project_dir", help="Project directory path")
    p_train.add_argument("--epochs", type=int, help="Number of training epochs")
    p_train.add_argument("--model", help="Base model (e.g. yolov8n.pt)")
    p_train.add_argument("--device", help="Device: '0' for GPU, 'cpu' for CPU")
    p_train.add_argument("--resume", action="store_true", help="Resume from last.pt")

    # --- test ---
    p_test = subparsers.add_parser("test", help="Test model on captured images")
    p_test.add_argument("project_dir", help="Project directory path")
    p_test.add_argument("--show", action="store_true", help="Display detections")
    p_test.add_argument("--save", action="store_true", help="Save annotated images")

    # --- run ---
    p_run = subparsers.add_parser("run", help="Start detection & automation loop")
    p_run.add_argument("project_dir", help="Project directory path")
    p_run.add_argument("--dry-run", action="store_true",
                       help="Detect only, no actions")
    p_run.add_argument("--overlay", action="store_true",
                       help="Show debug overlay window")

    args = parser.parse_args()

    # Dispatch to command handler
    commands = {
        "init": cmd_init,
        "capture": cmd_capture,
        "label": cmd_label,
        "prepare": cmd_prepare,
        "train": cmd_train,
        "test": cmd_test,
        "run": cmd_run,
    }

    if args.command is None:
        # No arguments provided (e.g. double-clicked exe) - show interactive menu
        interactive_menu(parser, commands)
        return

    handler = commands.get(args.command)
    if handler:
        try:
            handler(args)
        except Exception as e:
            print(f"\n[ScreenBot] Error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            # Keep window open when running as exe
            if getattr(sys, 'frozen', False):
                print("\n")
                input("Press Enter to exit...")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
