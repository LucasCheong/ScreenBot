"""Internationalization (i18n) module - Traditional Chinese and English support."""

from __future__ import annotations

TRANSLATIONS = {
    "en": {
        # Window
        "app_title": "ScreenBot - YOLOv8 Object Detection & Automation",
        "language": "Language",

        # Menu / sections
        "project": "Project",
        "project_path": "Project Path",
        "project_name": "Project Name",
        "class_names": "Class Names (comma-separated)",
        "current_project": "Current Project",
        "no_project": "(No project selected)",
        "browse": "Browse...",
        "new_project": "New Project",
        "open_project": "Open Project",

        # Steps
        "step_capture": "1. Capture",
        "step_label": "2. Label",
        "step_prepare": "3. Prepare",
        "step_train": "4. Train",
        "step_test": "5. Test",
        "step_run": "6. Run",

        # Capture
        "capture_title": "Screen Capture",
        "fps": "FPS",
        "duration": "Duration (sec)",
        "max_frames": "Max Frames",
        "region_mode": "Capture Region",
        "region_full": "Full Screen",
        "region_select": "Drag to Select",
        "region_manual": "Manual Input",
        "region_coords": "Region (x, y, w, h)",
        "start_capture": "Start Capture",
        "stop_capture": "Stop (Ctrl+C)",

        # Label
        "label_title": "Label Images",
        "open_labelimg": "Open LabelImg",
        "label_tips": "Tips: Select YOLO format, draw boxes, save with Ctrl+S",
        "refresh_images": "Refresh",
        "delete_selected": "Delete Selected",
        "select_all": "Select All",
        "deselect_all": "Deselect All",
        "image_count": "{count} images",
        "msg_delete_confirm": "Delete {count} selected image(s) and their labels?",
        "msg_deleted": "Deleted {count} image(s).",
        "msg_no_selection": "No images selected.",

        # Prepare
        "prepare_title": "Prepare Dataset",
        "validate_only": "Validate Only",
        "start_prepare": "Prepare Dataset",
        "train_split": "Train/Val Split",

        # Train
        "train_title": "Train Model",
        "epochs": "Epochs",
        "model_base": "Base Model",
        "device": "Device",
        "gpu": "GPU",
        "cpu": "CPU",
        "resume_training": "Resume from Checkpoint",
        "start_training": "Start Training",

        # Test
        "test_title": "Test Model",
        "show_detections": "Show Detections",
        "save_results": "Save Annotated Images",
        "start_test": "Start Test",

        # Run
        "run_title": "Run Automation",
        "dry_run": "Dry Run (detect only)",
        "show_overlay": "Show Debug Overlay",
        "confidence": "Confidence Threshold",
        "stop_hotkey": "Stop Hotkey",
        "timeout": "Timeout (sec)",
        "start_run": "Start Automation",
        "stop_run": "Stop",

        # Status
        "status": "Status",
        "ready": "Ready",
        "running": "Running...",
        "completed": "Completed",
        "error": "Error",
        "log": "Log Output",
        "clear_log": "Clear Log",

        # Messages
        "msg_init_success": "Project initialized successfully!",
        "msg_no_project": "Please create or open a project first.",
        "msg_no_captures": "No captures found. Run capture first.",
        "msg_no_model": "No trained model found. Run training first.",
        "msg_capture_done": "Capture complete! {count} frames saved.",
        "msg_prepare_done": "Dataset prepared! Train: {train}, Val: {val}",
        "msg_train_done": "Training complete! Model saved.",
        "msg_select_folder": "Select Project Folder",
        "msg_confirm_init": "Initialize new project at this location?",
        "msg_labelimg_not_found": "LabelImg not found. Install with: pip install labelImg",
    },

    "zh_TW": {
        # Window
        "app_title": "ScreenBot - YOLOv8 物件偵測與自動化工具",
        "language": "語言",

        # Menu / sections
        "project": "專案",
        "project_path": "專案路徑",
        "project_name": "專案名稱",
        "class_names": "類別名稱（以逗號分隔）",
        "current_project": "目前專案",
        "no_project": "（未選擇專案）",
        "browse": "瀏覽...",
        "new_project": "新建專案",
        "open_project": "開啟專案",

        # Steps
        "step_capture": "1. 擷取畫面",
        "step_label": "2. 標記物件",
        "step_prepare": "3. 準備數據",
        "step_train": "4. 訓練模型",
        "step_test": "5. 測試模型",
        "step_run": "6. 執行自動化",

        # Capture
        "capture_title": "螢幕擷取",
        "fps": "每秒幀數",
        "duration": "持續時間（秒）",
        "max_frames": "最大幀數",
        "region_mode": "擷取區域",
        "region_full": "全螢幕",
        "region_select": "拖拉框選",
        "region_manual": "手動輸入",
        "region_coords": "區域 (x, y, w, h)",
        "start_capture": "開始擷取",
        "stop_capture": "停止（Ctrl+C）",

        # Label
        "label_title": "標記圖像",
        "open_labelimg": "開啟 LabelImg",
        "label_tips": "提示：選擇 YOLO 格式，畫框標記，Ctrl+S 儲存",
        "refresh_images": "重新整理",
        "delete_selected": "刪除選取",
        "select_all": "全選",
        "deselect_all": "取消全選",
        "image_count": "共 {count} 張圖片",
        "msg_delete_confirm": "確定刪除 {count} 張選取的圖片及其標記檔？",
        "msg_deleted": "已刪除 {count} 張圖片。",
        "msg_no_selection": "未選取任何圖片。",

        # Prepare
        "prepare_title": "準備數據集",
        "validate_only": "僅驗證",
        "start_prepare": "準備數據集",
        "train_split": "訓練/驗證比例",

        # Train
        "train_title": "訓練模型",
        "epochs": "訓練輪數",
        "model_base": "基礎模型",
        "device": "設備",
        "gpu": "顯示卡",
        "cpu": "處理器",
        "resume_training": "從上次中斷處繼續",
        "start_training": "開始訓練",

        # Test
        "test_title": "測試模型",
        "show_detections": "顯示偵測結果",
        "save_results": "儲存標記圖片",
        "start_test": "開始測試",

        # Run
        "run_title": "執行自動化",
        "dry_run": "試運行（僅偵測不操作）",
        "show_overlay": "顯示偵錯覆蓋",
        "confidence": "信心閾值",
        "stop_hotkey": "停止快捷鍵",
        "timeout": "超時時間（秒）",
        "start_run": "開始自動化",
        "stop_run": "停止",

        # Status
        "status": "狀態",
        "ready": "就緒",
        "running": "執行中...",
        "completed": "完成",
        "error": "錯誤",
        "log": "日誌輸出",
        "clear_log": "清除日誌",

        # Messages
        "msg_init_success": "專案初始化成功！",
        "msg_no_project": "請先新建或開啟一個專案。",
        "msg_no_captures": "找不到擷取的畫面，請先執行擷取。",
        "msg_no_model": "找不到已訓練的模型，請先執行訓練。",
        "msg_capture_done": "擷取完成！已儲存 {count} 幀畫面。",
        "msg_prepare_done": "數據集準備完成！訓練集：{train}，驗證集：{val}",
        "msg_train_done": "訓練完成！模型已儲存。",
        "msg_select_folder": "選擇專案資料夾",
        "msg_confirm_init": "要在此位置初始化新專案嗎？",
        "msg_labelimg_not_found": "找不到 LabelImg。請安裝：pip install labelImg",
    },
}


class I18n:
    """Simple internationalization helper."""

    def __init__(self, lang: str = "zh_TW"):
        self.lang = lang
        self._strings = TRANSLATIONS.get(lang, TRANSLATIONS["en"])

    def t(self, key: str, **kwargs) -> str:
        """Get translated string. Supports {placeholder} formatting."""
        text = self._strings.get(key, key)
        if kwargs:
            text = text.format(**kwargs)
        return text

    def set_language(self, lang: str):
        """Switch language."""
        self.lang = lang
        self._strings = TRANSLATIONS.get(lang, TRANSLATIONS["en"])

    @staticmethod
    def available_languages() -> dict:
        """Return available language names."""
        return {"en": "English", "zh_TW": "繁體中文"}
