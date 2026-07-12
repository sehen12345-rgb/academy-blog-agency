"""
client_manager.py — 클라이언트(학원) 관리 CRUD
"""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QComboBox, QTextEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QDialog, QFormLayout, QDialogButtonBox,
    QSplitter,
)

import database as db
from config import ACADEMY_TYPES
from ui.widgets import SectionTitle, FieldLabel


class ClientManager(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._selected_id = None
        self._init_ui()
        self.refresh()

    def _init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)

        # 헤더
        hdr = QHBoxLayout()
        title = QLabel("클라이언트 관리")
        title.setStyleSheet("font-size:22px; font-weight:bold;")
        hdr.addWidget(title)
        hdr.addStretch()
        self.btn_add = QPushButton("+ 학원 추가")
        self.btn_add.clicked.connect(self._add)
        hdr.addWidget(self.btn_add)
        root.addLayout(hdr)

        # 테이블
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(
            ["학원명", "종류", "지역", "담당자", "연락처", ""]
        )
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for i in range(1, 5):
            self.table.horizontalHeader().setSectionResizeMode(
                i, QHeaderView.ResizeMode.ResizeToContents
            )
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(5, 120)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        root.addWidget(self.table)

    def refresh(self):
        clients = db.get_all_clients()
        self.table.setRowCount(len(clients))
        for row, c in enumerate(clients):
            self.table.setItem(row, 0, QTableWidgetItem(c.get("academy_name", "")))
            self.table.setItem(row, 1, QTableWidgetItem(c.get("academy_type", "")))
            self.table.setItem(row, 2, QTableWidgetItem(c.get("location", "")))
            self.table.setItem(row, 3, QTableWidgetItem(c.get("name", "")))
            self.table.setItem(row, 4, QTableWidgetItem(c.get("contact", "")))

            # 수정/삭제 버튼 셀
            btn_widget = QWidget()
            btn_layout = QHBoxLayout(btn_widget)
            btn_layout.setContentsMargins(4, 2, 4, 2)
            btn_layout.setSpacing(4)

            btn_edit = QPushButton("수정")
            btn_edit.setObjectName("btnSecondary")
            btn_edit.setFixedHeight(26)
            btn_edit.clicked.connect(lambda _, cid=c["id"]: self._edit(cid))

            btn_del = QPushButton("삭제")
            btn_del.setObjectName("btnDanger")
            btn_del.setFixedHeight(26)
            btn_del.clicked.connect(lambda _, cid=c["id"]: self._delete(cid))

            btn_layout.addWidget(btn_edit)
            btn_layout.addWidget(btn_del)
            self.table.setCellWidget(row, 5, btn_widget)
            self.table.setRowHeight(row, 38)

    def _add(self):
        dlg = ClientDialog(parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            db.save_client(dlg.get_data())
            self.refresh()

    def _edit(self, client_id: int):
        data = db.get_client(client_id)
        if not data:
            return
        dlg = ClientDialog(data=data, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            db.save_client(dlg.get_data())
            self.refresh()

    def _delete(self, client_id: int):
        reply = QMessageBox.question(
            self, "삭제 확인", "이 클라이언트를 삭제할까요?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            db.delete_client(client_id)
            self.refresh()


class ClientDialog(QDialog):
    def __init__(self, data: dict = None, parent=None):
        super().__init__(parent)
        self._data = data or {}
        self.setWindowTitle("학원 추가" if not data else "학원 수정")
        self.setMinimumWidth(500)
        self._init_ui()
        if data:
            self._fill(data)

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        form = QFormLayout()
        form.setSpacing(10)

        self.f_academy = QLineEdit()
        self.f_academy.setPlaceholderText("예) 강남영재수학학원")
        form.addRow(FieldLabel("학원명", required=True), self.f_academy)

        self.f_type = QComboBox()
        self.f_type.addItems(ACADEMY_TYPES)
        form.addRow(FieldLabel("학원 종류"), self.f_type)

        self.f_location = QLineEdit()
        self.f_location.setPlaceholderText("예) 서울 강남구 대치동")
        form.addRow(FieldLabel("지역"), self.f_location)

        self.f_name = QLineEdit()
        self.f_name.setPlaceholderText("담당자 이름")
        form.addRow(FieldLabel("담당자명", required=True), self.f_name)

        self.f_contact = QLineEdit()
        self.f_contact.setPlaceholderText("010-0000-0000")
        form.addRow(FieldLabel("연락처"), self.f_contact)

        self.f_place = QLineEdit()
        self.f_place.setPlaceholderText("https://map.naver.com/...")
        form.addRow(FieldLabel("네이버 플레이스 URL"), self.f_place)

        self.f_website = QLineEdit()
        self.f_website.setPlaceholderText("https://...")
        form.addRow(FieldLabel("웹사이트 URL"), self.f_website)

        self.f_style = QTextEdit()
        self.f_style.setPlaceholderText(
            "글 스타일 특이사항\n예) 원장님 요청: 딱딱하지 않고 따뜻한 말투, 아이 중심 서술"
        )
        self.f_style.setFixedHeight(80)
        form.addRow(FieldLabel("스타일 메모"), self.f_style)

        layout.addLayout(form)

        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        btns.accepted.connect(self._validate)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

    def _fill(self, data: dict):
        self.f_academy.setText(data.get("academy_name", ""))
        idx = self.f_type.findText(data.get("academy_type", ""))
        if idx >= 0:
            self.f_type.setCurrentIndex(idx)
        self.f_location.setText(data.get("location", ""))
        self.f_name.setText(data.get("name", ""))
        self.f_contact.setText(data.get("contact", ""))
        self.f_place.setText(data.get("naver_place_url", ""))
        self.f_website.setText(data.get("website_url", ""))
        self.f_style.setText(data.get("style_notes", ""))

    def _validate(self):
        if not self.f_academy.text().strip():
            QMessageBox.warning(self, "입력 오류", "학원명을 입력해주세요.")
            return
        if not self.f_name.text().strip():
            QMessageBox.warning(self, "입력 오류", "담당자명을 입력해주세요.")
            return
        self.accept()

    def get_data(self) -> dict:
        return {
            "id": self._data.get("id"),
            "academy_name": self.f_academy.text().strip(),
            "academy_type": self.f_type.currentText(),
            "location": self.f_location.text().strip(),
            "name": self.f_name.text().strip(),
            "contact": self.f_contact.text().strip(),
            "naver_place_url": self.f_place.text().strip(),
            "website_url": self.f_website.text().strip(),
            "style_notes": self.f_style.toPlainText().strip(),
        }
