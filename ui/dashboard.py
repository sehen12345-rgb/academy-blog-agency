"""
dashboard.py — 대시보드 (통계 현황)
"""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QGridLayout,
    QTableWidget, QTableWidgetItem, QHeaderView, QPushButton,
)

import database as db
from config import ORDER_STATUS
from ui.widgets import SectionTitle, StatCard, StatusBadge


class DashboardPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(20)

        # 제목
        title = QLabel("대시보드")
        title.setStyleSheet("font-size:22px; font-weight:bold; color:#1A1A1A;")
        root.addWidget(title)

        # 통계 카드 행
        card_row = QHBoxLayout()
        card_row.setSpacing(16)
        self.card_total    = StatCard("전체 주문", "0",  "#4A90D9")
        self.card_pending  = StatCard("대기 중",   "0",  "#F5A623")
        self.card_generated= StatCard("생성완료",  "0",  "#03C75A")
        self.card_published= StatCard("발행완료",  "0",  "#029A45")
        self.card_clients  = StatCard("클라이언트","0",  "#9B59B6")
        self.card_monthly  = StatCard("이번 달 발행","0","#E74C3C")

        for card in [self.card_total, self.card_pending, self.card_generated,
                     self.card_published, self.card_clients, self.card_monthly]:
            card_row.addWidget(card)

        root.addLayout(card_row)

        # 최근 주문 목록
        root.addWidget(SectionTitle("최근 주문"))

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(
            ["캠페인명", "학원명", "배포 종류", "메인 키워드", "마감일", "상태"]
        )
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        root.addWidget(self.table)

    def refresh(self):
        stats = db.get_stats()
        self.card_total.update_value(str(stats["total_orders"]))
        self.card_pending.update_value(str(stats["pending"]))
        self.card_generated.update_value(str(stats["generated"]))
        self.card_published.update_value(str(stats["published"]))
        self.card_clients.update_value(str(stats["total_clients"]))
        self.card_monthly.update_value(str(stats["monthly_published"]))

        orders = db.get_all_orders()[:15]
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
            self.table.setRowHeight(row, 36)
