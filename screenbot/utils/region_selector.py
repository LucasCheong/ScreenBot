"""Screen region selector - transparent overlay for drag-selecting a capture area."""

from __future__ import annotations

import tkinter as tk


class RegionSelector:
    """Full-screen transparent overlay that lets the user drag-select a rectangle."""

    def __init__(self):
        self.start_x = 0
        self.start_y = 0
        self.end_x = 0
        self.end_y = 0
        self.region = None  # (x, y, w, h) result

    def select(self) -> tuple[int, int, int, int] | None:
        """Show the overlay and let the user select a region.

        Returns (x, y, w, h) or None if cancelled.
        """
        self.root = tk.Tk()
        self.root.title("ScreenBot - Select Capture Region")
        self.root.attributes("-fullscreen", True)
        self.root.attributes("-alpha", 0.3)
        self.root.attributes("-topmost", True)
        self.root.configure(bg="black")

        # Instructions label
        label = tk.Label(
            self.root,
            text="Drag to select capture region | Press ESC to cancel (full screen)",
            font=("Arial", 18),
            fg="white",
            bg="black",
        )
        label.pack(pady=20)

        self.canvas = tk.Canvas(
            self.root, cursor="cross", bg="black",
            highlightthickness=0,
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.rect_id = None

        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.root.bind("<Escape>", self._on_escape)

        self.root.mainloop()
        return self.region

    def _on_press(self, event):
        self.start_x = event.x_root
        self.start_y = event.y_root
        # Canvas-relative coords for drawing
        self._canvas_start_x = event.x
        self._canvas_start_y = event.y
        if self.rect_id:
            self.canvas.delete(self.rect_id)
        self.rect_id = self.canvas.create_rectangle(
            event.x, event.y, event.x, event.y,
            outline="red", width=3,
        )

    def _on_drag(self, event):
        if self.rect_id:
            self.canvas.coords(
                self.rect_id,
                self._canvas_start_x, self._canvas_start_y,
                event.x, event.y,
            )

    def _on_release(self, event):
        self.end_x = event.x_root
        self.end_y = event.y_root

        # Calculate region (ensure positive w/h)
        x1 = min(self.start_x, self.end_x)
        y1 = min(self.start_y, self.end_y)
        x2 = max(self.start_x, self.end_x)
        y2 = max(self.start_y, self.end_y)
        w = x2 - x1
        h = y2 - y1

        if w > 10 and h > 10:
            self.region = (x1, y1, w, h)
        else:
            self.region = None  # Too small, treat as cancelled

        self.root.destroy()

    def _on_escape(self, event):
        self.region = None
        self.root.destroy()


def select_screen_region() -> tuple[int, int, int, int] | None:
    """Convenience function to select a screen region.

    Returns (x, y, w, h) or None if cancelled/full screen.
    """
    print("[ScreenBot] Select capture region (drag to select, ESC for full screen)...")
    selector = RegionSelector()
    region = selector.select()
    if region:
        x, y, w, h = region
        print(f"[ScreenBot] Selected region: x={x}, y={y}, w={w}, h={h}")
    else:
        print("[ScreenBot] No region selected, using full screen.")
    return region
