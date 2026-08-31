"""
order_list.py — 주문서 목록 + 상태 필터
"""

import os
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QComboBox,
    QLineEdit, QMessageBox, QFileDialog,
)

import database as db
from config import ORDER_STATUS
from core.excel_exporter import export_published_urls
from ui.widgets import SectionTitle, StatusBadge


class OrderList(QWidget):
    """주문서 목록. 항목 선택 시 open_order / generate_order 시그널 발생."""

    open_order     = pyqtSignal(int)   # 주문서 편집
    generate_order = pyqtSignal(int)   # 글 생성 화면으로

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
        self.refresh()

    def _init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(14)

        # 헤더
        hdr = QHBoxLayout()
        title = QLabel("주문서 목록")
        title.setStyleSheet("font-size:22px; font-weight:bold;")
        hdr.addWidget(title)
        hdr.addStretch()

        btn_excel = QPushButton("📊 엑셀 내보내기")
        btn_excel.setFixedHeight(32)
        btn_excel.setStyleSheet(
            "QPushButton { background:#1A1F2E; color:white; border:none;"
            " border-radius:6px; font-size:12px; padding:0 14px; }"
            "QPushButton:hover { background:#2D3446; }"
        )
        btn_excel.clicked.connect(self._export_excel)
        hdr.addWidget(btn_excel)

        self.btn_new = QPushButton("+ 새 주문서")
        self.btn_new.clicked.connect(lambda: self.open_order.emit(0))
        hdr.addWidget(self.btn_new)
        root.addLayout(hdr)

        # 필터 행
        filter_row = QHBoxLayout()
        filter_row.setSpacing(10)

        self.search = QLineEdit()
        self.search.setPlaceholderText("캠페인명, 학원명 검색...")
        self.search.textChanged.connect(self._apply_filter)
        filter_row.addWidget(self.search, stretch=2)

        self.status_filter = QComboBox()
        self.status_filter.addItem("전체 상태", "")
        for key, (label, _) in ORDER_STATUS.items():
            self.status_filter.addItem(label, key)
        self.status_filter.currentIndexChanged.connect(self._apply_filter)
        filter_row.addWidget(self.status_filter, stretch=1)

        root.addLayout(filter_row)

        # 테이블
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels(
            ["캠페인명", "학원명", "배포 종류", "메인 키워드", "마감일", "상태", "글 생성", "삭제"]
        )
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for i in [1, 2, 3, 4]:
            self.table.horizontalHeader().setSectionResizeMode(
                i, QHeaderView.ResizeMode.ResizeToContents
            )
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(6, 90)
        self.table.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(7, 60)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.cellDoubleClicked.connect(self._on_double_click)
        root.addWidget(self.table)

        self._all_orders: list[dict] = []

    def refresh(self):
        self._all_orders = db.get_all_orders()
        self._apply_filter()

    def _apply_filter(self):
        query  = self.search.text().strip().lower()
        status = self.status_filter.currentData()

        filtered = [
            o for o in self._all_orders
            if (not status or o.get("status") == status)
            and (not query or
                 query in (o.get("campaign_name") or "").lower() or
                 query in (o.get("academy_name") or "").lower())
        ]
        self._render(filtered)

    def _render(self, orders: list[dict]):
        self.table.setRowCount(len(orders))
        for row, o in enumerate(orders):
            self.table.setItem(row, 0, QTableWidgetItem(o.get("campaign_name", "")))
            self.table.setItem(row, 1, QTableWidgetItem(o.get("academy_name", "")))
            self.table.setItem(row, 2, QTableWidgetItem(o.get("post_type", "")))
            self.table.setItem(row, 3, QTableWidgetItem(o.get("primary_keyword", "")))
            deadline = (o.get("deadline") or "")[:10]
            self.table.setItem(row, 4, QTableWidgetItem(deadline))

            badge = StatusBadge(o.get("status", "pending"))
            self.table.setCellWidget(row, 5, badge)

            # 글 생성 버튼
            btn_gen = QPushButton("✍️ 글 생성")
            btn_gen.setFixedHeight(28)
            btn_gen.setStyleSheet(
                "font-size:12px; background:#03C75A; color:#fff;"
                "border:none; border-radius:4px; padding:0 8px;"
            )
            btn_gen.clicked.connect(
                lambda _, oid=o["id"]: self.generate_order.emit(oid)
            )
            self.table.setCellWidget(row, 6, btn_gen)

            # 삭제 버튼
            btn_del = QPushButton("삭제")
            btn_del.setFixedHeight(28)
            btn_del.setObjectName("btnDanger")
            btn_del.setStyleSheet(
                "font-size:12px; background:#fff; color:#D0021B;"
                "border:1px solid #D0021B; border-radius:4px; padding:0 6px;"
            )
            btn_del.clicked.connect(lambda _, oid=o["id"]: self._delete(oid))
            self.table.setCellWidget(row, 7, btn_del)

            self.table.setRowHeight(row, 40)

    def _on_double_click(self, row, col):
        if col < 6:
            orders = self._get_visible_orders()
            if 0 <= row < len(orders):
                self.open_order.emit(orders[row]["id"])

    def _get_visible_orders(self) -> list[dict]:
        query  = self.search.text().strip().lower()
        status = self.status_filter.currentData()
        return [
            o for o in self._all_orders
            if (not status or o.get("status") == status)
            and (not query or
                 query in (o.get("campaign_name") or "").lower() or
                 query in (o.get("academy_name") or "").lower())
        ]

    def _export_excel(self):
        from config import BASE_DIR
        default_name = f"발행URL목록_{datetime.now().strftime('%Y%m%d')}.xlsx"
        output_path, _ = QFileDialog.getSaveFileName(
            self, "엑셀 파일 저장", str(BASE_DIR / "data" / default_name),
            "Excel 파일 (*.xlsx)"
        )
        if not output_path:
            return

        orders = db.get_all_orders()
        if not orders:
            QMessageBox.information(self, "내보내기", "주문서가 없습니다.")
            return

        try:
            export_published_urls(orders, output_path)
            reply = QMessageBox.information(
                self, "내보내기 완료",
                f"엑셀 파일이 저장됐습니다:\n{output_path}\n\n파일을 열까요?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                os.startfile(output_path)
        except Exception as e:
            QMessageBox.warning(self, "오류", f"내보내기 실패:\n{e}")

    def _delete(self, order_id: int):
        reply = QMessageBox.question(
            self, "삭제 확인", "이 주문서를 삭제할까요?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            db.delete_order(order_id)
            self.refresh()
