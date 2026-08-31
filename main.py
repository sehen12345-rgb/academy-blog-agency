"""
main.py — 학원 블로그 대행 관리 시스템 엔트리포인트
"""

import sys
from pathlib import Path

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt

from ui.main_window import MainWindow


def load_stylesheet(app: QApplication):
    from config import BUNDLE_DIR
    qss_path = BUNDLE_DIR / "assets" / "style.qss"
    if qss_path.exists():
        app.setStyleSheet(qss_path.read_text(encoding="utf-8"))


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("학원 블로그 대행 관리 시스템")
    app.setOrganizationName("AcademyBlogAgency")

    load_stylesheet(app)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
