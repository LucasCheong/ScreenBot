"""ScreenBot GUI - tkinter-based graphical interface with i18n support."""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from pathlib import Path
from io import StringIO

from screenbot.i18n import I18n


class OutputRedirector:
    """Redirects stdout/stderr to a tkinter text widget."""

    def __init__(self, text_widget: scrolledtext.ScrolledText, original):
        self.text_widget = text_widget
        self.original = original

    def write(self, text):
        self.original.write(text)
        try:
            self.text_widget.after(0, self._append, text)
        except Exception:
            pass

    def _append(self, text):
        self.text_widget.configure(state="normal")
        self.text_widget.insert(tk.END, text)
        self.text_widget.see(tk.END)
        self.text_widget.configure(state="disabled")

    def flush(self):
        self.original.flush()


class ScreenBotGUI:
    """Main GUI application."""

    def __init__(self):
        self.i18n = I18n("zh_TW")
        self.project_dir = None
        self.running_thread = None
        self.is_running = False

        self._build_window()

    def t(self, key, **kwargs):
        return self.i18n.t(key, **kwargs)

    # ── Build UI ──────────────────────────────────────────────

    def _build_window(self):
        self.root = tk.Tk()
        self.root.title(self.t("app_title"))
        self.root.geometry("900x700")
        self.root.minsize(800, 600)

        # Style
        style = ttk.Style()
        style.configure("Title.TLabel", font=("Arial", 11, "bold"))
        style.configure("Status.TLabel", font=("Arial", 10))
        style.configure("Big.TButton", font=("Arial", 10), padding=6)

        # Top bar: language + project
        self._build_top_bar()

        # Main content area with notebook tabs
        self._build_notebook()

        # Bottom: log output
        self._build_log_area()

        # Status bar
        self._build_status_bar()

        # Redirect stdout
        self._stdout_redirector = OutputRedirector(self.log_text, sys.__stdout__)
        self._stderr_redirector = OutputRedirector(self.log_text, sys.__stderr__)
        sys.stdout = self._stdout_redirector
        sys.stderr = self._stderr_redirector

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_top_bar(self):
        top = ttk.Frame(self.root, padding=8)
        top.pack(fill=tk.X)

        # Language switcher
        lang_frame = ttk.Frame(top)
        lang_frame.pack(side=tk.RIGHT)
        ttk.Label(lang_frame, text=self.t("language") + ":").pack(side=tk.LEFT, padx=(0, 4))
        self.lang_var = tk.StringVar(value=self.i18n.lang)
        lang_combo = ttk.Combobox(lang_frame, textvariable=self.lang_var,
                                  values=list(I18n.available_languages().keys()),
                                  state="readonly", width=8)
        lang_combo.pack(side=tk.LEFT)
        lang_combo.bind("<<ComboboxSelected>>", self._on_language_change)

        # Project section
        proj_frame = ttk.Frame(top)
        proj_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)

        ttk.Label(proj_frame, text=self.t("current_project") + ":",
                  style="Title.TLabel").pack(side=tk.LEFT, padx=(0, 6))
        self.project_label = ttk.Label(proj_frame, text=self.t("no_project"),
                                       style="Status.TLabel")
        self.project_label.pack(side=tk.LEFT, padx=(0, 12))

        self.btn_new = ttk.Button(proj_frame, text=self.t("new_project"),
                                  command=self._on_new_project)
        self.btn_new.pack(side=tk.LEFT, padx=2)
        self.btn_open = ttk.Button(proj_frame, text=self.t("open_project"),
                                   command=self._on_open_project)
        self.btn_open.pack(side=tk.LEFT, padx=2)

    def _build_notebook(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=(4, 0))

        self._build_capture_tab()
        self._build_label_tab()
        self._build_prepare_tab()
        self._build_train_tab()
        self._build_test_tab()
        self._build_run_tab()

    def _build_capture_tab(self):
        frame = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(frame, text=self.t("step_capture"))

        # Settings grid
        row = 0
        ttk.Label(frame, text=self.t("fps") + ":").grid(row=row, column=0, sticky="w", pady=4)
        self.capture_fps = tk.StringVar(value="5")
        ttk.Entry(frame, textvariable=self.capture_fps, width=10).grid(row=row, column=1, sticky="w", padx=8)

        row += 1
        ttk.Label(frame, text=self.t("duration") + ":").grid(row=row, column=0, sticky="w", pady=4)
        self.capture_duration = tk.StringVar(value="60")
        ttk.Entry(frame, textvariable=self.capture_duration, width=10).grid(row=row, column=1, sticky="w", padx=8)

        row += 1
        ttk.Label(frame, text=self.t("max_frames") + ":").grid(row=row, column=0, sticky="w", pady=4)
        self.capture_max_frames = tk.StringVar(value="500")
        ttk.Entry(frame, textvariable=self.capture_max_frames, width=10).grid(row=row, column=1, sticky="w", padx=8)

        row += 1
        ttk.Label(frame, text=self.t("region_mode") + ":").grid(row=row, column=0, sticky="w", pady=4)
        self.capture_region_mode = tk.StringVar(value="full")
        region_frame = ttk.Frame(frame)
        region_frame.grid(row=row, column=1, sticky="w", padx=8)
        ttk.Radiobutton(region_frame, text=self.t("region_full"),
                        variable=self.capture_region_mode, value="full").pack(side=tk.LEFT, padx=(0, 8))
        ttk.Radiobutton(region_frame, text=self.t("region_select"),
                        variable=self.capture_region_mode, value="select").pack(side=tk.LEFT, padx=(0, 8))
        ttk.Radiobutton(region_frame, text=self.t("region_manual"),
                        variable=self.capture_region_mode, value="manual").pack(side=tk.LEFT)

        row += 1
        ttk.Label(frame, text=self.t("region_coords") + ":").grid(row=row, column=0, sticky="w", pady=4)
        self.capture_region_coords = tk.StringVar(value="")
        ttk.Entry(frame, textvariable=self.capture_region_coords, width=24).grid(row=row, column=1, sticky="w", padx=8)

        row += 1
        self.btn_capture = ttk.Button(frame, text=self.t("start_capture"),
                                      style="Big.TButton", command=self._on_capture)
        self.btn_capture.grid(row=row, column=0, columnspan=2, pady=16, sticky="w")

    def _build_label_tab(self):
        frame = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(frame, text=self.t("step_label"))

        ttk.Label(frame, text=self.t("label_tips"), wraplength=600).pack(anchor="w", pady=(0, 8))

        # Top button row: LabelImg + Refresh + Delete + Select/Deselect
        btn_row = ttk.Frame(frame)
        btn_row.pack(fill=tk.X, pady=(0, 8))

        self.btn_label = ttk.Button(btn_row, text=self.t("open_labelimg"),
                                    style="Big.TButton", command=self._on_label)
        self.btn_label.pack(side=tk.LEFT, padx=(0, 8))

        self.btn_refresh_images = ttk.Button(btn_row, text=self.t("refresh_images"),
                                             command=self._refresh_image_list)
        self.btn_refresh_images.pack(side=tk.LEFT, padx=(0, 8))

        self.btn_select_all = ttk.Button(btn_row, text=self.t("select_all"),
                                         command=self._on_select_all_images)
        self.btn_select_all.pack(side=tk.LEFT, padx=(0, 4))

        self.btn_deselect_all = ttk.Button(btn_row, text=self.t("deselect_all"),
                                           command=self._on_deselect_all_images)
        self.btn_deselect_all.pack(side=tk.LEFT, padx=(0, 8))

        self.btn_delete_images = ttk.Button(btn_row, text=self.t("delete_selected"),
                                            command=self._on_delete_images)
        self.btn_delete_images.pack(side=tk.LEFT)

        # Image count label
        self.label_image_count = ttk.Label(frame, text=self.t("image_count", count=0))
        self.label_image_count.pack(anchor="w", pady=(0, 4))

        # Image list with checkboxes (Treeview with checkmarks)
        list_frame = ttk.Frame(frame)
        list_frame.pack(fill=tk.BOTH, expand=True)

        columns = ("filename", "size", "labeled")
        self.image_tree = ttk.Treeview(list_frame, columns=columns,
                                       show="headings", selectmode="extended",
                                       height=12)
        self.image_tree.heading("filename", text="Filename")
        self.image_tree.heading("size", text="Size")
        self.image_tree.heading("labeled", text="Labeled")
        self.image_tree.column("filename", width=300, stretch=True)
        self.image_tree.column("size", width=100, anchor="center")
        self.image_tree.column("labeled", width=80, anchor="center")

        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL,
                                  command=self.image_tree.yview)
        self.image_tree.configure(yscrollcommand=scrollbar.set)
        self.image_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Store image paths for reference
        self._image_paths = {}

    def _build_prepare_tab(self):
        frame = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(frame, text=self.t("step_prepare"))

        self.prepare_validate_only = tk.BooleanVar(value=False)
        ttk.Checkbutton(frame, text=self.t("validate_only"),
                        variable=self.prepare_validate_only).pack(anchor="w", pady=4)

        self.btn_prepare = ttk.Button(frame, text=self.t("start_prepare"),
                                      style="Big.TButton", command=self._on_prepare)
        self.btn_prepare.pack(anchor="w", pady=12)

    def _build_train_tab(self):
        frame = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(frame, text=self.t("step_train"))

        row = 0
        ttk.Label(frame, text=self.t("epochs") + ":").grid(row=row, column=0, sticky="w", pady=4)
        self.train_epochs = tk.StringVar(value="100")
        ttk.Entry(frame, textvariable=self.train_epochs, width=10).grid(row=row, column=1, sticky="w", padx=8)

        row += 1
        ttk.Label(frame, text=self.t("model_base") + ":").grid(row=row, column=0, sticky="w", pady=4)
        self.train_model = tk.StringVar(value="yolov8n.pt")
        ttk.Combobox(frame, textvariable=self.train_model, width=15,
                     values=["yolov8n.pt", "yolov8s.pt", "yolov8m.pt", "yolov8l.pt", "yolov8x.pt"]
                     ).grid(row=row, column=1, sticky="w", padx=8)

        row += 1
        ttk.Label(frame, text=self.t("device") + ":").grid(row=row, column=0, sticky="w", pady=4)
        self.train_device = tk.StringVar(value="0")
        dev_frame = ttk.Frame(frame)
        dev_frame.grid(row=row, column=1, sticky="w", padx=8)
        ttk.Radiobutton(dev_frame, text=self.t("gpu") + " (0)",
                        variable=self.train_device, value="0").pack(side=tk.LEFT, padx=(0, 8))
        ttk.Radiobutton(dev_frame, text=self.t("cpu"),
                        variable=self.train_device, value="cpu").pack(side=tk.LEFT)

        row += 1
        self.train_resume = tk.BooleanVar(value=False)
        ttk.Checkbutton(frame, text=self.t("resume_training"),
                        variable=self.train_resume).grid(row=row, column=0, columnspan=2, sticky="w", pady=4)

        row += 1
        self.btn_train = ttk.Button(frame, text=self.t("start_training"),
                                    style="Big.TButton", command=self._on_train)
        self.btn_train.grid(row=row, column=0, columnspan=2, pady=16, sticky="w")

    def _build_test_tab(self):
        frame = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(frame, text=self.t("step_test"))

        self.test_show = tk.BooleanVar(value=True)
        ttk.Checkbutton(frame, text=self.t("show_detections"),
                        variable=self.test_show).pack(anchor="w", pady=4)

        self.test_save = tk.BooleanVar(value=False)
        ttk.Checkbutton(frame, text=self.t("save_results"),
                        variable=self.test_save).pack(anchor="w", pady=4)

        self.btn_test = ttk.Button(frame, text=self.t("start_test"),
                                   style="Big.TButton", command=self._on_test)
        self.btn_test.pack(anchor="w", pady=12)

    def _build_run_tab(self):
        frame = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(frame, text=self.t("step_run"))

        self.run_dry = tk.BooleanVar(value=False)
        ttk.Checkbutton(frame, text=self.t("dry_run"),
                        variable=self.run_dry).pack(anchor="w", pady=4)

        self.run_overlay = tk.BooleanVar(value=True)
        ttk.Checkbutton(frame, text=self.t("show_overlay"),
                        variable=self.run_overlay).pack(anchor="w", pady=4)

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(anchor="w", pady=12)
        self.btn_run = ttk.Button(btn_frame, text=self.t("start_run"),
                                  style="Big.TButton", command=self._on_run)
        self.btn_run.pack(side=tk.LEFT, padx=(0, 8))
        self.btn_stop = ttk.Button(btn_frame, text=self.t("stop_run"),
                                   style="Big.TButton", command=self._on_stop,
                                   state="disabled")
        self.btn_stop.pack(side=tk.LEFT)

    def _build_log_area(self):
        log_frame = ttk.LabelFrame(self.root, text=self.t("log"), padding=4)
        log_frame.pack(fill=tk.BOTH, padx=8, pady=4, expand=False)

        self.log_text = scrolledtext.ScrolledText(log_frame, height=10, state="disabled",
                                                   font=("Consolas", 9), bg="#1e1e1e", fg="#cccccc")
        self.log_text.pack(fill=tk.BOTH, expand=True)

        btn = ttk.Button(log_frame, text=self.t("clear_log"), command=self._clear_log)
        btn.pack(anchor="e", pady=(4, 0))

    def _build_status_bar(self):
        status_frame = ttk.Frame(self.root, padding=(8, 4))
        status_frame.pack(fill=tk.X, side=tk.BOTTOM)

        self.status_label = ttk.Label(status_frame,
                                      text=self.t("status") + ": " + self.t("ready"),
                                      style="Status.TLabel")
        self.status_label.pack(side=tk.LEFT)

    # ── Language Switch ───────────────────────────────────────

    def _on_language_change(self, event=None):
        lang = self.lang_var.get()
        self.i18n.set_language(lang)
        # Rebuild the entire UI
        # Save state
        project = self.project_dir
        # Destroy and rebuild
        for widget in self.root.winfo_children():
            widget.destroy()
        self._build_top_bar()
        self._build_notebook()
        self._build_log_area()
        self._build_status_bar()
        # Restore redirectors
        self._stdout_redirector = OutputRedirector(self.log_text, sys.__stdout__)
        self._stderr_redirector = OutputRedirector(self.log_text, sys.__stderr__)
        sys.stdout = self._stdout_redirector
        sys.stderr = self._stderr_redirector
        # Restore state
        self.project_dir = project
        self.lang_var.set(lang)
        self._update_project_label()
        self.root.title(self.t("app_title"))

    # ── Project Management ────────────────────────────────────

    def _on_new_project(self):
        folder = filedialog.askdirectory(title=self.t("msg_select_folder"))
        if not folder:
            return

        # Ask for project details
        dialog = tk.Toplevel(self.root)
        dialog.title(self.t("new_project"))
        dialog.geometry("420x200")
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(dialog, text=self.t("project_path") + ":").grid(row=0, column=0, sticky="w", padx=12, pady=6)
        ttk.Label(dialog, text=folder).grid(row=0, column=1, sticky="w", padx=8)

        ttk.Label(dialog, text=self.t("project_name") + ":").grid(row=1, column=0, sticky="w", padx=12, pady=6)
        name_var = tk.StringVar(value=Path(folder).name)
        ttk.Entry(dialog, textvariable=name_var, width=30).grid(row=1, column=1, sticky="w", padx=8)

        ttk.Label(dialog, text=self.t("class_names") + ":").grid(row=2, column=0, sticky="w", padx=12, pady=6)
        classes_var = tk.StringVar(value="object_a, object_b")
        ttk.Entry(dialog, textvariable=classes_var, width=30).grid(row=2, column=1, sticky="w", padx=8)

        def do_init():
            name = name_var.get().strip() or Path(folder).name
            classes = classes_var.get().strip() or None
            dialog.destroy()
            self._run_in_thread(self._do_init_project, folder, name, classes)

        ttk.Button(dialog, text="OK", command=do_init, style="Big.TButton").grid(
            row=3, column=0, columnspan=2, pady=16)

    def _do_init_project(self, folder, name, classes):
        from screenbot.config import generate_default_config, load_config
        from screenbot.training.dataset import generate_classes_file

        project_dir = Path(folder).resolve()
        for subdir in ["captures", "dataset", "models", "logs"]:
            (project_dir / subdir).mkdir(parents=True, exist_ok=True)

        classes_list = [c.strip() for c in classes.split(",") if c.strip()] if classes else None
        config_path = generate_default_config(project_dir, name=name, classes=classes_list)
        config = load_config(config_path)
        generate_classes_file(project_dir, config.dataset.classes)

        self.project_dir = str(project_dir)
        self.root.after(0, self._update_project_label)
        self.root.after(0, self._refresh_image_list)
        print(self.t("msg_init_success"))
        self._set_status(self.t("completed"))

    def _on_open_project(self):
        folder = filedialog.askdirectory(title=self.t("msg_select_folder"))
        if not folder:
            return
        p = Path(folder).resolve()
        if (p / "config.yaml").exists():
            self.project_dir = str(p)
            self._update_project_label()
            self._refresh_image_list()
            self._set_status(self.t("ready"))
        else:
            messagebox.showwarning(self.t("error"),
                                   self.t("msg_no_project"))

    def _update_project_label(self):
        if self.project_dir:
            self.project_label.config(text=self.project_dir)
        else:
            self.project_label.config(text=self.t("no_project"))

    def _check_project(self) -> bool:
        if not self.project_dir:
            messagebox.showwarning(self.t("error"), self.t("msg_no_project"))
            return False
        return True

    # ── Actions ───────────────────────────────────────────────

    def _on_capture(self):
        if not self._check_project():
            return
        region_mode = self.capture_region_mode.get()
        region = None
        if region_mode == "select":
            from screenbot.utils.region_selector import select_screen_region
            self.root.withdraw()
            region = select_screen_region()
            self.root.deiconify()
        elif region_mode == "manual":
            coords = self.capture_region_coords.get().strip()
            if coords:
                try:
                    parts = [int(x.strip()) for x in coords.split(",")]
                    if len(parts) == 4:
                        region = parts
                except ValueError:
                    pass

        fps = int(self.capture_fps.get() or 5)
        duration = int(self.capture_duration.get() or 60)
        max_frames = int(self.capture_max_frames.get() or 500)

        self._run_in_thread(self._do_capture, region, fps, duration, max_frames)

    def _do_capture(self, region, fps, duration, max_frames):
        from screenbot.config import load_config, get_config_path
        from screenbot.capture.recorder import ScreenRecorder

        project_dir = Path(self.project_dir)
        config = load_config(get_config_path(project_dir))
        config.capture.fps = fps
        config.capture.duration = duration
        config.capture.max_frames = max_frames
        if region:
            config.capture.region = list(region)

        captures_dir = project_dir / "captures"
        recorder = ScreenRecorder(config.capture, captures_dir)
        count = recorder.start()
        self.root.after(0, self._refresh_image_list)
        self._set_status(self.t("msg_capture_done", count=count))

    def _on_label(self):
        if not self._check_project():
            return
        project_dir = Path(self.project_dir)
        captures_dir = project_dir / "captures"
        classes_file = captures_dir / "classes.txt"

        if not captures_dir.exists() or not list(captures_dir.glob("*.png")) + list(captures_dir.glob("*.jpg")):
            messagebox.showwarning(self.t("error"), self.t("msg_no_captures"))
            return

        if not classes_file.exists():
            from screenbot.config import load_config, get_config_path
            from screenbot.training.dataset import generate_classes_file
            config = load_config(get_config_path(project_dir))
            generate_classes_file(project_dir, config.dataset.classes)

        launched = False
        try:
            subprocess.Popen(["labelImg", str(captures_dir),
                              str(classes_file), str(captures_dir)])
            launched = True
        except FileNotFoundError:
            pass

        if not launched and not getattr(sys, 'frozen', False):
            try:
                subprocess.Popen([sys.executable, "-m", "labelImg",
                                  str(captures_dir), str(classes_file),
                                  str(captures_dir)])
                launched = True
            except FileNotFoundError:
                pass

        if launched:
            print(f"[ScreenBot] LabelImg opened: {captures_dir}")
        else:
            messagebox.showwarning(self.t("error"), self.t("msg_labelimg_not_found"))

    def _refresh_image_list(self):
        """Scan captures directory and populate the image treeview."""
        for item in self.image_tree.get_children():
            self.image_tree.delete(item)
        self._image_paths.clear()

        if not self.project_dir:
            self.label_image_count.config(text=self.t("image_count", count=0))
            return

        captures_dir = Path(self.project_dir) / "captures"
        if not captures_dir.exists():
            self.label_image_count.config(text=self.t("image_count", count=0))
            return

        image_exts = {".png", ".jpg", ".jpeg", ".bmp"}
        images = sorted(f for f in captures_dir.iterdir()
                        if f.suffix.lower() in image_exts)

        for img_path in images:
            size_kb = img_path.stat().st_size / 1024
            size_str = f"{size_kb:.1f} KB"
            label_path = img_path.with_suffix(".txt")
            has_label = "Yes" if label_path.exists() else "No"
            item_id = self.image_tree.insert("", tk.END,
                                             values=(img_path.name, size_str, has_label))
            self._image_paths[item_id] = img_path

        count = len(images)
        self.label_image_count.config(text=self.t("image_count", count=count))

    def _on_select_all_images(self):
        """Select all items in the image treeview."""
        all_items = self.image_tree.get_children()
        self.image_tree.selection_set(all_items)

    def _on_deselect_all_images(self):
        """Deselect all items in the image treeview."""
        all_items = self.image_tree.get_children()
        if all_items:
            self.image_tree.selection_remove(*all_items)

    def _on_delete_images(self):
        """Delete selected images and their label files."""
        selected = self.image_tree.selection()
        if not selected:
            messagebox.showinfo(self.t("label_title"), self.t("msg_no_selection"))
            return

        count = len(selected)
        if not messagebox.askyesno(self.t("label_title"),
                                   self.t("msg_delete_confirm", count=count)):
            return

        deleted = 0
        for item_id in selected:
            img_path = self._image_paths.get(item_id)
            if img_path and img_path.exists():
                img_path.unlink()
                label_path = img_path.with_suffix(".txt")
                if label_path.exists():
                    label_path.unlink()
                deleted += 1

        print(self.t("msg_deleted", count=deleted))
        self._refresh_image_list()

    def _on_prepare(self):
        if not self._check_project():
            return
        self._run_in_thread(self._do_prepare)

    def _do_prepare(self):
        from screenbot.config import load_config, get_config_path
        from screenbot.training.dataset import validate_annotations, prepare_dataset

        project_dir = Path(self.project_dir)
        config = load_config(get_config_path(project_dir))
        captures_dir = project_dir / "captures"

        print("[ScreenBot] Validating annotations...")
        report = validate_annotations(captures_dir, config.dataset.classes)
        stats = report["stats"]
        print(f"  Total: {stats['total_images']}, Labeled: {stats['labeled']}")

        for w in report["warnings"]:
            print(f"  [WARN] {w}")
        for e in report["errors"]:
            print(f"  [ERROR] {e}")

        if report["errors"]:
            self._set_status(self.t("error"))
            return

        if self.prepare_validate_only.get():
            self._set_status(self.t("completed"))
            return

        data_yaml = prepare_dataset(project_dir, config.dataset)
        from screenbot.training.dataset import get_dataset_stats
        ds_stats = get_dataset_stats(project_dir / "dataset")
        self._set_status(self.t("msg_prepare_done",
                                train=ds_stats.get("train", 0),
                                val=ds_stats.get("val", 0)))

    def _on_train(self):
        if not self._check_project():
            return
        self._run_in_thread(self._do_train)

    def _do_train(self):
        from screenbot.config import load_config, get_config_path
        from screenbot.training.trainer import ModelTrainer

        project_dir = Path(self.project_dir)
        config = load_config(get_config_path(project_dir))
        config.training.epochs = int(self.train_epochs.get() or 100)
        config.training.model_base = self.train_model.get() or "yolov8n.pt"
        config.training.device = self.train_device.get() or "0"

        data_yaml = project_dir / "dataset" / "data.yaml"
        if not data_yaml.exists():
            print("[ScreenBot] Error: dataset/data.yaml not found.")
            self._set_status(self.t("error"))
            return

        trainer = ModelTrainer(config.training, data_yaml, project_dir)
        trainer.train(resume=self.train_resume.get())
        self._set_status(self.t("msg_train_done"))

    def _on_test(self):
        if not self._check_project():
            return
        self._run_in_thread(self._do_test)

    def _do_test(self):
        from screenbot.config import load_config, get_config_path
        from screenbot.detection.detector import RealtimeDetector
        import cv2

        project_dir = Path(self.project_dir)
        config = load_config(get_config_path(project_dir))
        model_path = project_dir / config.detection.model_path

        if not model_path.exists():
            print(f"[ScreenBot] Model not found: {model_path}")
            self._set_status(self.t("msg_no_model"))
            return

        detector = RealtimeDetector(config.detection, model_path)
        captures_dir = project_dir / "captures"
        image_exts = {".png", ".jpg", ".jpeg", ".bmp"}
        images = sorted(f for f in captures_dir.iterdir() if f.suffix.lower() in image_exts)

        save_dir = project_dir / "test_results"
        if self.test_save.get():
            save_dir.mkdir(parents=True, exist_ok=True)

        for img_path in images:
            frame = cv2.imread(str(img_path))
            if frame is None:
                continue
            detections = detector.detect(frame)
            for det in detections:
                x1, y1, x2, y2 = det.bbox
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                label = f"{det.class_name} {det.confidence:.2f}"
                cv2.putText(frame, label, (x1, y1 - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
            print(f"  {img_path.name}: {len(detections)} detections")
            if self.test_save.get():
                cv2.imwrite(str(save_dir / img_path.name), frame)
            if self.test_show.get():
                h, w = frame.shape[:2]
                if max(h, w) > 960:
                    scale = 960 / max(h, w)
                    frame = cv2.resize(frame, (int(w * scale), int(h * scale)))
                cv2.imshow("ScreenBot Test", frame)
                key = cv2.waitKey(0) & 0xFF
                if key == ord('q'):
                    break
        cv2.destroyAllWindows()
        self._set_status(self.t("completed"))

    def _on_run(self):
        if not self._check_project():
            return
        self.btn_run.config(state="disabled")
        self.btn_stop.config(state="normal")
        self.is_running = True
        self._run_in_thread(self._do_run)

    def _do_run(self):
        import time as _time
        from screenbot.config import load_config, get_config_path, validate_config
        from screenbot.detection.detector import RealtimeDetector
        from screenbot.detection.overlay import DebugOverlay
        from screenbot.automation.mapper import ActionMapper
        from screenbot.automation.executor import ActionExecutor
        from screenbot.conditions.stop import StopConditionEvaluator, StopVerdict
        import mss

        project_dir = Path(self.project_dir)
        config = load_config(get_config_path(project_dir))
        model_path = project_dir / config.detection.model_path

        if not model_path.exists():
            print(f"[ScreenBot] Model not found: {model_path}")
            self._set_status(self.t("msg_no_model"))
            self._reset_run_buttons()
            return

        errors = validate_config(config)
        if errors:
            for e in errors:
                print(f"  [ERROR] {e}")
            self._set_status(self.t("error"))
            self._reset_run_buttons()
            return

        dry_run = self.run_dry.get()
        show_overlay = self.run_overlay.get()

        detector = RealtimeDetector(config.detection, model_path)
        mapper = ActionMapper(config.actions)
        executor = ActionExecutor()
        stop_eval = StopConditionEvaluator(config.stop_conditions)
        overlay = DebugOverlay() if show_overlay else None

        stop_eval.start()
        detector.set_running(True)
        start_time = _time.time()
        frame_count = 0

        print(f"[ScreenBot] Running! Press {config.stop_conditions.hotkey} to stop.")
        self._set_status(self.t("running"))

        try:
            with mss.mss() as sct:
                monitor = detector._get_monitor(sct)
                executor.update_region_offset(detector.region_offset)

                while detector.is_running() and self.is_running:
                    loop_start = _time.time()
                    elapsed = loop_start - start_time

                    frame = detector.capture_frame(sct, monitor)
                    frame_count += 1
                    detections = detector.detect(frame)
                    action_results = mapper.resolve(detections)

                    if not dry_run:
                        for ar in action_results:
                            for action in ar.actions:
                                executor.execute(action, ar.detection)
                                print(f"  [ACTION] {action.__class__.__name__} on "
                                      f"'{ar.detection.class_name}'")

                    verdict = stop_eval.check(detections, elapsed, executor.total_actions)
                    if verdict == StopVerdict.STOP:
                        break

                    fps = frame_count / max(elapsed, 0.001)
                    if overlay:
                        overlay.draw(frame, detections, fps=fps,
                                     action_count=executor.total_actions)

        except Exception as e:
            print(f"[ScreenBot] Error: {e}")
        finally:
            detector.stop()
            stop_eval.stop()
            if overlay:
                overlay.close()

        print(f"[ScreenBot] Done. Frames: {frame_count}, Actions: {executor.total_actions}")
        self._set_status(self.t("completed"))
        self._reset_run_buttons()

    def _on_stop(self):
        self.is_running = False
        print("[ScreenBot] Stopping...")

    def _reset_run_buttons(self):
        self.root.after(0, lambda: self.btn_run.config(state="normal"))
        self.root.after(0, lambda: self.btn_stop.config(state="disabled"))

    # ── Helpers ───────────────────────────────────────────────

    def _run_in_thread(self, target, *args):
        """Run a function in a background thread."""
        self._set_status(self.t("running"))

        def wrapper():
            try:
                target(*args)
            except Exception as e:
                print(f"[ScreenBot] Error: {e}")
                import traceback
                traceback.print_exc()
                self._set_status(self.t("error"))

        thread = threading.Thread(target=wrapper, daemon=True)
        thread.start()

    def _set_status(self, text):
        self.root.after(0, lambda: self.status_label.config(
            text=self.t("status") + ": " + text))

    def _clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete(1.0, tk.END)
        self.log_text.configure(state="disabled")

    def _on_close(self):
        self.is_running = False
        sys.stdout = sys.__stdout__
        sys.stderr = sys.__stderr__
        self.root.destroy()

    def run(self):
        """Start the GUI main loop."""
        self.root.mainloop()


def launch_gui():
    """Entry point for launching the GUI."""
    from screenbot.utils.screen import set_dpi_awareness
    set_dpi_awareness()
    app = ScreenBotGUI()
    app.run()
