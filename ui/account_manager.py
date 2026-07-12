"""
account_manager.py — 네이버 계정 관리 + 쿠키 로그인
"""

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QDialog, QFormLayout, QDialogButtonBox, QTextEdit,
    QPlainTextEdit,
)

import database as db
from config import COOKIES_DIR
from ui.widgets import SectionTitle, FieldLabel


class AccountManager(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
        self.refresh()

    def _init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)

        hdr = QHBoxLayout()
        title = QLabel("네이버 계정 관리")
        title.setStyleSheet("font-size:22px; font-weight:bold;")
        hdr.addWidget(title)
        hdr.addStretch()
        self.btn_add = QPushButton("+ 계정 추가")
        self.btn_add.clicked.connect(self._add)
        hdr.addWidget(self.btn_add)
        root.addLayout(hdr)

        # 안내 박스
        notice = QLabel(
            "💡  최초 1회: 계정 추가 후 [쿠키 저장] 버튼을 눌러 Chrome에서 직접 로그인하세요.\n"
            "이후 자동 발행 시 저장된 쿠키로 로그인합니다."
        )
        notice.setStyleSheet(
            "background:#EEF8FF; border:1px solid #B0D4F1; border-radius:6px;"
            "padding:10px; color:#1A4E6E; font-size:12px;"
        )
        notice.setWordWrap(True)
        root.addWidget(notice)

        # 테이블
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(
            ["라벨", "네이버 아이디", "쿠키 상태", "메모", ""]
        )
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(4, 200)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        root.addWidget(self.table)

        # 로그 영역
        root.addWidget(QLabel("로그:", styleSheet="font-size:12px; color:#666;"))
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setFixedHeight(100)
        self.log_view.setStyleSheet(
            "font-family:Consolas; font-size:12px; background:#1A1F2E; color:#B0F0C0;"
        )
        root.addWidget(self.log_view)

    def refresh(self):
        accounts = db.get_all_accounts()
        self.table.setRowCount(len(accounts))
        for row, a in enumerate(accounts):
            self.table.setItem(row, 0, QTableWidgetItem(a.get("label", "")))
            self.table.setItem(row, 1, QTableWidgetItem(a.get("naver_id", "")))

            # 쿠키 상태
            cookie_path = a.get("cookie_path", "")
            has_cookie = bool(cookie_path and Path(cookie_path).exists())
            status_lbl = QLabel("✅ 저장됨" if has_cookie else "❌ 없음")
            status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            status_lbl.setStyleSheet(
                "color:#029A45; font-weight:bold;" if has_cookie
                else "color:#D0021B; font-weight:bold;"
            )
            self.table.setCellWidget(row, 2, status_lbl)
            self.table.setItem(row, 3, QTableWidgetItem(a.get("notes", "")))

            # 버튼
            btn_w = QWidget()
            bl = QHBoxLayout(btn_w)
            bl.setContentsMargins(4, 2, 4, 2)
            bl.setSpacing(4)

            btn_cookie = QPushButton("🔑 쿠키 저장")
            btn_cookie.setFixedHeight(26)
            btn_cookie.clicked.connect(
                lambda _, aid=a["id"], nid=a["naver_id"]: self._save_cookie(aid, nid)
            )

            btn_del = QPushButton("삭제")
            btn_del.setObjectName("btnDanger")
            btn_del.setFixedHeight(26)
            btn_del.clicked.connect(lambda _, aid=a["id"]: self._delete(aid))

            bl.addWidget(btn_cookie)
            bl.addWidget(btn_del)
            self.table.setCellWidget(row, 4, btn_w)
            self.table.setRowHeight(row, 40)

    def _add(self):
        dlg = AccountDialog(parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            db.save_account(dlg.get_data())
            self.refresh()

    def _delete(self, account_id: int):
        reply = QMessageBox.question(
            self, "삭제", "이 계정을 삭제할까요?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            db.delete_account(account_id)
            self.refresh()

    def _save_cookie(self, account_id: int, naver_id: str):
        from core.naver_publisher import CookieSaveThread
        self.log_view.appendPlainText(f"[{naver_id}] 쿠키 저장 시작...")
        self._cookie_thread = CookieSaveThread(naver_id=naver_id, parent=self)
        self._cookie_thread.log_message.connect(self.log_view.appendPlainText)
        self._cookie_thread.finished_ok.connect(
            lambda path: self._on_cookie_saved(account_id, path)
        )
        self._cookie_thread.error_occurred.connect(
            lambda msg: self.log_view.appendPlainText(f"오류: {msg}")
        )
        self._cookie_thread.start()

    def _on_cookie_saved(self, account_id: int, cookie_path: str):
        data = db.get_all_accounts()
        for a in data:
            if a["id"] == account_id:
                a["cookie_path"] = cookie_path
                db.save_account(a)
                break
        self.log_view.appendPlainText(f"쿠키 저장 완료: {cookie_path}")
        self.refresh()


class AccountDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("계정 추가")
        self.setMinimumWidth(420)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        form = QFormLayout()
        self.f_label = QLineEdit()
        self.f_label.setPlaceholderText("예) 메인계정, 부계정1")
        form.addRow(FieldLabel("계정 라벨", required=True), self.f_label)

        self.f_id = QLineEdit()
        self.f_id.setPlaceholderText("네이버 아이디 (영문)")
        form.addRow(FieldLabel("네이버 아이디", required=True), self.f_id)

        self.f_notes = QLineEdit()
        self.f_notes.setPlaceholderText("메모 (선택)")
        form.addRow(FieldLabel("메모"), self.f_notes)
        layout.addLayout(form)

        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        btns.accepted.connect(self._validate)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

    def _validate(self):
        if not self.f_label.text().strip() or not self.f_id.text().strip():
            QMessageBox.warning(self, "입력 오류", "라벨과 아이디를 입력해주세요.")
            return
        self.accept()

    def get_data(self) -> dict:
        return {
            "label": self.f_label.text().strip(),
            "naver_id": self.f_id.text().strip(),
            "cookie_path": "",
            "notes": self.f_notes.text().strip(),
        }
