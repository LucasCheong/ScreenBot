"""Standalone entry point for PyInstaller exe."""

import sys
import os

# Ensure the bundled directory is in path for PyInstaller onefile mode
if getattr(sys, 'frozen', False):
    os.environ['PATH'] = sys._MEIPASS + os.pathsep + os.environ.get('PATH', '')

if __name__ == "__main__":
    # If CLI arguments provided, use CLI mode; otherwise launch GUI
    if len(sys.argv) > 1:
        from screenbot.cli import main
        main()
    else:
        from screenbot.gui import launch_gui
        launch_gui()
