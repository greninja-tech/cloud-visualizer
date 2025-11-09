"""
main.py
Application entry point.
"""

import sys
from PyQt5.QtWidgets import QApplication
from gui.main_window import CloudVisualizer

if __name__ == "__main__":
    app = QApplication(sys.argv)

    # Optional: light styling; load assets/style.qss if you add a theme later
    # try:
    #     with open("assets/style.qss", "r", encoding="utf-8") as f:
    #         app.setStyleSheet(f.read())
    # except Exception:
    #     pass

    win = CloudVisualizer()
    win.show()
    sys.exit(app.exec_())
