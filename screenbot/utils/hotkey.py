"""Global hotkey listener using pynput."""

from __future__ import annotations

import threading
from pynput import keyboard


class GlobalHotkeyListener:
    """Listens for a global hotkey press in a background daemon thread."""

    # Map common key names to pynput Key objects
    SPECIAL_KEYS = {
        "F1": keyboard.Key.f1, "F2": keyboard.Key.f2, "F3": keyboard.Key.f3,
        "F4": keyboard.Key.f4, "F5": keyboard.Key.f5, "F6": keyboard.Key.f6,
        "F7": keyboard.Key.f7, "F8": keyboard.Key.f8, "F9": keyboard.Key.f9,
        "F10": keyboard.Key.f10, "F11": keyboard.Key.f11, "F12": keyboard.Key.f12,
        "esc": keyboard.Key.esc, "escape": keyboard.Key.esc,
        "space": keyboard.Key.space,
        "pause": keyboard.Key.pause,
    }

    def __init__(self, hotkey: str):
        self.triggered = threading.Event()
        self._hotkey = hotkey
        self._target_key = self._resolve_key(hotkey)
        self._listener: keyboard.Listener | None = None

    def _resolve_key(self, key_name: str):
        """Resolve a key name string to a pynput key object."""
        upper = key_name.upper() if key_name.startswith("F") and key_name[1:].isdigit() else key_name.lower()
        if upper in self.SPECIAL_KEYS:
            return self.SPECIAL_KEYS[upper]
        if key_name.lower() in self.SPECIAL_KEYS:
            return self.SPECIAL_KEYS[key_name.lower()]
        # Single character key
        if len(key_name) == 1:
            return keyboard.KeyCode.from_char(key_name.lower())
        return keyboard.Key.f9  # fallback

    def _on_press(self, key):
        """Callback when a key is pressed."""
        try:
            if key == self._target_key:
                self.triggered.set()
        except AttributeError:
            pass

    def start(self):
        """Start listening in a daemon thread."""
        self._listener = keyboard.Listener(on_press=self._on_press)
        self._listener.daemon = True
        self._listener.start()

    def stop(self):
        """Stop the listener."""
        if self._listener:
            self._listener.stop()
            self._listener = None

    def is_triggered(self) -> bool:
        """Check if the hotkey has been pressed (non-blocking)."""
        return self.triggered.is_set()

    def reset(self):
        """Reset the triggered state."""
        self.triggered.clear()
