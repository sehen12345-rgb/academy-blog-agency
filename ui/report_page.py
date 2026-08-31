"""
ui/report_page.py — 월별 클라이언트 리포트 생성 페이지
"""

import os
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QFileDialog, QTextEdit, QGroupBox, QFrame,
    QProgressBar,
)
from PyQt6.QtGui import QFont

import database as db
from core.report_generator import generate_monthly_report
from ui.widgets import SectionTitle


# ── 백그라운드 생성 스레드 ─────────────────────────────────────────

class ReportThread(QThread):
    finished = pyqtSignal(str)   # PDF 경로
    error    = pyqtSignal(str)

    def __init__(self, year: int, month: int, output_path: str):
        super().__init__()
        self._year   = year
        self._month  = month
        self._output = output_path

    def run(self):
        try:
            data = db.get_monthly_report_data(self._year, self._month)
            generate_monthly_report(data, self._output, self._year, self._month)
            self.finished.emit(self._output)
        except Exception as e:
            self.error.emit(str(e))


# ── 리포트 페이지 ─────────────────────────────────────────────────

class ReportPage(QWidget):
    def __init__(self):
        super().__init__()
        self._thread: ReportThread | None = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        layout.addWidget(SectionTitle("📄 월별 클라이언트 리포트"))

        # ── 설정 그룹 ───────────────────────────────────────────
        group = QGroupBox("리포트 설정")
        group.setStyleSheet(
            "QGroupBox { font-size:13px; font-weight:bold; color:#1A1F2E;"
            " border:1px solid #E0E4EC; border-radius:8px; margin-top:8px; padding-top:8px; }"
            "QGroupBox::title { subcontrol-origin:margin; left:12px; padding:0 4px; }"
        )
        g_layout = QHBoxLayout(group)
        g_layout.setContentsMargins(16, 16, 16, 16)
        g_layout.setSpacing(12)

        # 연도 선택
        g_layout.addWidget(QLabel("연도:"))
        self._year_cb = QComboBox()
        now = datetime.now()
        for y in range(now.year, now.year - 3, -1):
            self._year_cb.addItem(str(y), y)
        self._year_cb.setFixedWidth(90)
        g_layout.addWidget(self._year_cb)

        # 월 선택
        g_layout.addWidget(QLabel("월:"))
        self._month_cb = QComboBox()
        for m in range(1, 13):
            self._month_cb.addItem(f"{m}월", m)
        self._month_cb.setCurrentIndex(now.month - 1)
        self._month_cb.setFixedWidth(70)
        g_layout.addWidget(self._month_cb)

        g_layout.addStretch()

        # 생성 버튼
        self._gen_btn = QPushButton("PDF 리포트 생성")
        self._gen_btn.setFixedHeight(36)
        self._gen_btn.setStyleSheet(
            "QPushButton { background:#03C75A; color:white; border:none;"
            " border-radius:6px; font-size:13px; font-weight:bold; padding:0 20px; }"
            "QPushButton:hover { background:#029A45; }"
            "QPushButton:disabled { background:#B0B8C8; }"
        )
        self._gen_btn.clicked.connect(self._generate)
        g_layout.addWidget(self._gen_btn)

        layout.addWidget(group)

        # ── 진행 바 ─────────────────────────────────────────────
        self._progress = QProgressBar()
        self._progress.setRange(0, 0)
        self._progress.setFixedHeight(6)
        self._progress.setVisible(False)
        self._progress.setStyleSheet(
            "QProgressBar { border:none; background:#E0E4EC; border-radius:3px; }"
            "QProgressBar::chunk { background:#03C75A; border-radius:3px; }"
        )
        layout.addWidget(self._progress)

        # ── 로그 영역 ────────────────────────────────────────────
        log_label = QLabel("생성 결과")
        log_label.setStyleSheet("font-size:12px; font-weight:bold; color:#1A1F2E;")
        layout.addWidget(log_label)

        self._log = QTextEdit()
        self._log.setReadOnly(True)
        self._log.setFixedHeight(200)
        self._log.setStyleSheet(
            "QTextEdit { background:#F5F7FA; border:1px solid #E0E4EC;"
            " border-radius:6px; font-size:12px; padding:8px; }"
        )
        self._append_log("리포트를 생성할 연도/월을 선택하고 [PDF 리포트 생성] 버튼을 누르세요.")
        layout.addWidget(self._log)

        # ── 파일 열기 버튼 ───────────────────────────────────────
        btn_row = QHBoxLayout()
        self._open_btn = QPushButton("📂 생성된 폴더 열기")
        self._open_btn.setFixedHeight(32)
        self._open_btn.setEnabled(False)
        self._open_btn.setStyleSheet(
            "QPushButton { background:#1A1F2E; color:white; border:none;"
            " border-radius:6px; font-size:12px; padding:0 16px; }"
            "QPushButton:hover { background:#2D3446; }"
            "QPushButton:disabled { background:#B0B8C8; }"
        )
        self._open_btn.clicked.connect(self._open_folder)
        btn_row.addWidget(self._open_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        layout.addStretch()

        self._last_output_dir: str = ""

    # ── 슬롯 ─────────────────────────────────────────────────────

    def _generate(self):
        year  = self._year_cb.currentData()
        month = self._month_cb.currentData()

        # 저장 경로 선택
        default_name = f"리포트_{year}년_{month:02d}월.pdf"
        from config import BASE_DIR
        default_dir  = str(BASE_DIR / "data")

        output_path, _ = QFileDialog.getSaveFileName(
            self, "리포트 저장 위치 선택", str(Path(default_dir) / default_name),
            "PDF 파일 (*.pdf)"
        )
        if not output_path:
            return

        self._last_output_dir = str(Path(output_path).parent)
        self._gen_btn.setEnabled(False)
        self._open_btn.setEnabled(False)
        self._progress.setVisible(True)
        self._append_log(f"[{year}년 {month}월] 리포트 생성 시작...")

        self._thread = ReportThread(year, month, output_path)
        self._thread.finished.connect(self._on_finished)
        self._thread.error.connect(self._on_error)
        self._thread.start()

    def _on_finished(self, path: str):
        self._progress.setVisible(False)
        self._gen_btn.setEnabled(True)
        self._open_btn.setEnabled(True)
        self._append_log(f"✅ 생성 완료: {path}")

    def _on_error(self, msg: str):
        self._progress.setVisible(False)
        self._gen_btn.setEnabled(True)
        self._append_log(f"❌ 오류: {msg}")

    def _open_folder(self):
        if self._last_output_dir and Path(self._last_output_dir).exists():
            os.startfile(self._last_output_dir)

    def _append_log(self, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self._log.append(f"[{ts}] {msg}")
