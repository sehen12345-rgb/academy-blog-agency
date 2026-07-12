"""
widgets.py — 공용 커스텀 위젯
"""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QLabel, QFrame, QHBoxLayout, QWidget, QSizePolicy, QPushButton
)
from PyQt6.QtGui import QFont


class SectionTitle(QLabel):
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setStyleSheet(
            "font-size:15px; font-weight:bold; color:#1A1A1A;"
            "padding-left:10px; border-left:4px solid #03C75A; margin-bottom:6px;"
        )


class HLine(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.HLine)
        self.setStyleSheet("color:#E1E4E8; margin:4px 0;")


class StatusBadge(QLabel):
    """주문 상태 뱃지."""
    COLORS = {
        "pending":    ("#FFF3E0", "#F5A623"),
        "generating": ("#E3F2FD", "#4A90D9"),
        "generated":  ("#E8F5E9", "#03C75A"),
        "published":  ("#C8E6C9", "#029A45"),
        "failed":     ("#FFEBEE", "#D0021B"),
    }
    LABELS = {
        "pending": "대기", "generating": "생성 중",
        "generated": "생성완료", "published": "발행완료", "failed": "실패",
    }

    def __init__(self, status: str = "pending", parent=None):
        super().__init__(parent)
        self.set_status(status)
        self.setFixedHeight(24)

    def set_status(self, status: str):
        bg, fg = self.COLORS.get(status, ("#F5F5F5", "#666"))
        label  = self.LABELS.get(status, status)
        self.setText(label)
        self.setStyleSheet(
            f"background:{bg}; color:{fg}; font-size:11px; font-weight:bold;"
            f"padding:2px 8px; border-radius:10px; border:1px solid {fg};"
        )


class StatCard(QWidget):
    """대시보드 통계 카드."""
    def __init__(self, title: str, value: str, color: str = "#03C75A", parent=None):
        super().__init__(parent)
        self.setFixedHeight(90)
        self.setStyleSheet(
            f"background:#FFFFFF; border-radius:8px;"
            f"border-left:4px solid {color}; border:1px solid #E1E4E8;"
            f"border-left:4px solid {color};"
        )
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)

        left = QWidget()
        from PyQt6.QtWidgets import QVBoxLayout
        vl = QVBoxLayout(left)
        vl.setContentsMargins(0, 0, 0, 0)
        vl.setSpacing(2)

        self.value_lbl = QLabel(value)
        self.value_lbl.setStyleSheet(
            f"font-size:28px; font-weight:bold; color:{color};"
        )
        self.title_lbl = QLabel(title)
        self.title_lbl.setStyleSheet("font-size:12px; color:#666;")

        vl.addWidget(self.value_lbl)
        vl.addWidget(self.title_lbl)
        layout.addWidget(left)

    def update_value(self, value: str):
        self.value_lbl.setText(value)


class FieldLabel(QLabel):
    def __init__(self, text: str, required: bool = False, parent=None):
        super().__init__(parent)
        if required:
            self.setText(f"{text} <span style='color:#D0021B;'>*</span>")
            self.setTextFormat(Qt.TextFormat.RichText)
        else:
            self.setText(text)
        self.setStyleSheet("font-size:12px; color:#444; font-weight:bold; margin-top:6px;")
