"""Entry point for `python -m screenbot`."""

import sys

if __name__ == "__main__":
    if len(sys.argv) > 1:
        from screenbot.cli import main
        main()
    else:
        from screenbot.gui import launch_gui
        launch_gui()
