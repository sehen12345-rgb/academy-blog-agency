"""
ui/calendar_page.py — 포스팅 캘린더 & 발행 일정 뷰
"""

from datetime import datetime, date, timedelta
import calendar

from PyQt6.QtCore import Qt, QDate, pyqtSignal
from PyQt6.QtGui import QFont, QColor
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QFrame, QGridLayout, QSizePolicy, QListWidget,
    QListWidgetItem, QSplitter,
)

import database as db
from ui.widgets import SectionTitle


# ── 날짜 셀 위젯 ──────────────────────────────────────────────────

class DayCell(QFrame):
    clicked = pyqtSignal(date)

    def __init__(self, d: date, posts: list[dict], is_today: bool, is_current_month: bool):
        super().__init__()
        self._date = d
        self.setFixedHeight(90)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        bg = "#FFFFFF"
        if is_today:
            bg = "#E8FFF2"
        elif not is_current_month:
            bg = "#F9FAFB"

        border = "2px solid #03C75A" if is_today else "1px solid #E0E4EC"
        self.setStyleSheet(
            f"QFrame {{ background:{bg}; border:{border}; border-radius:4px; }}"
            "QFrame:hover { border-color:#03C75A; background:#F0FFF7; }"
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(2)

        # 날짜 숫자
        day_lbl = QLabel(str(d.day))
        day_lbl.setStyleSheet(
            f"font-size:13px; font-weight:{'bold' if is_today else 'normal'};"
            f"color:{'#03C75A' if is_today else ('#AAAAAA' if not is_current_month else '#1A1F2E')};"
            "border:none; background:transparent;"
        )
        layout.addWidget(day_lbl)

        # 발행 건수 배지
        if posts:
            badge = QLabel(f"📝 {len(posts)}건")
            badge.setStyleSheet(
                "background:#03C75A; color:white; border-radius:3px;"
                "padding:1px 5px; font-size:10px; border:none;"
            )
            badge.setFixedHeight(18)
            layout.addWidget(badge)

            # 최대 2개 캠페인명 미리보기
            for p in posts[:2]:
                name = (p.get("campaign_name") or "")[:12]
                lbl = QLabel(name)
                lbl.setStyleSheet(
                    "font-size:9px; color:#555; border:none; background:transparent;"
                )
                layout.addWidget(lbl)

        layout.addStretch()

    def mousePressEvent(self, _):
        self.clicked.emit(self._date)


# ── 캘린더 페이지 ─────────────────────────────────────────────────

class CalendarPage(QWidget):
    open_order = pyqtSignal(int)   # 주문서 ID 전달 (외부에서 폼 오픈)

    def __init__(self):
        super().__init__()
        self._current = datetime.now().replace(day=1)
        self._orders_cache: dict[str, list[dict]] = {}
        self._init_ui()
        self.refresh()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        layout.addWidget(SectionTitle("📅 포스팅 캘린더"))

        # 월 네비게이션
        nav = QHBoxLayout()
        self._prev_btn = QPushButton("◀ 이전 달")
        self._prev_btn.setFixedHeight(32)
        self._prev_btn.setStyleSheet(self._nav_btn_style())
        self._prev_btn.clicked.connect(self._prev_month)
        nav.addWidget(self._prev_btn)

        self._month_lbl = QLabel()
        self._month_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._month_lbl.setStyleSheet("font-size:16px; font-weight:bold; color:#1A1F2E;")
        nav.addWidget(self._month_lbl, stretch=1)

        self._next_btn = QPushButton("다음 달 ▶")
        self._next_btn.setFixedHeight(32)
        self._next_btn.setStyleSheet(self._nav_btn_style())
        self._next_btn.clicked.connect(self._next_month)
        nav.addWidget(self._next_btn)

        today_btn = QPushButton("오늘")
        today_btn.setFixedHeight(32)
        today_btn.setFixedWidth(60)
        today_btn.setStyleSheet(
            "QPushButton { background:#03C75A; color:white; border:none;"
            " border-radius:6px; font-size:12px; }"
            "QPushButton:hover { background:#029A45; }"
        )
        today_btn.clicked.connect(self._go_today)
        nav.addWidget(today_btn)

        layout.addLayout(nav)

        # 스플리터 (캘린더 | 선택일 상세)
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # 캘린더 영역
        cal_widget = QWidget()
        cal_layout = QVBoxLayout(cal_widget)
        cal_layout.setContentsMargins(0, 0, 0, 0)
        cal_layout.setSpacing(4)

        # 요일 헤더
        days_header = QGridLayout()
        days_header.setSpacing(2)
        for i, day_name in enumerate(["월", "화", "수", "목", "금", "토", "일"]):
            lbl = QLabel(day_name)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            color = "#D0021B" if day_name == "일" else ("#4A90D9" if day_name == "토" else "#666")
            lbl.setStyleSheet(f"font-size:12px; font-weight:bold; color:{color};")
            days_header.addWidget(lbl, 0, i)
        cal_layout.addLayout(days_header)

        # 날짜 그리드 (스크롤 없이 고정)
        self._grid = QGridLayout()
        self._grid.setSpacing(3)
        cal_layout.addLayout(self._grid)
        cal_layout.addStretch()

        splitter.addWidget(cal_widget)

        # 상세 패널
        detail_widget = QWidget()
        detail_widget.setFixedWidth(260)
        detail_widget.setStyleSheet("background:#F5F7FA; border-radius:8px;")
        detail_layout = QVBoxLayout(detail_widget)
        detail_layout.setContentsMargins(12, 12, 12, 12)
        detail_layout.setSpacing(8)

        self._detail_date_lbl = QLabel("날짜를 선택하세요")
        self._detail_date_lbl.setStyleSheet(
            "font-size:14px; font-weight:bold; color:#1A1F2E;"
        )
        detail_layout.addWidget(self._detail_date_lbl)

        self._detail_list = QListWidget()
        self._detail_list.setStyleSheet(
            "QListWidget { background:white; border:1px solid #E0E4EC; border-radius:6px; }"
            "QListWidget::item { padding:8px; border-bottom:1px solid #F0F0F0; }"
            "QListWidget::item:hover { background:#F0FFF7; }"
        )
        self._detail_list.itemDoubleClicked.connect(self._on_item_double_clicked)
        detail_layout.addWidget(self._detail_list, stretch=1)

        hint = QLabel("더블클릭: 주문서 열기")
        hint.setStyleSheet("font-size:10px; color:#999;")
        detail_layout.addWidget(hint)

        splitter.addWidget(detail_widget)
        splitter.setStretchFactor(0, 1)
        layout.addWidget(splitter, stretch=1)

        # 하단 통계
        self._stats_lbl = QLabel()
        self._stats_lbl.setStyleSheet("font-size:11px; color:#888;")
        layout.addWidget(self._stats_lbl)

    # ── 데이터 ────────────────────────────────────────────────────

    def refresh(self):
        self._load_orders()
        self._render_calendar()

    def _load_orders(self):
        """현재 월 주문서 로드 및 날짜별 분류."""
        self._orders_cache = {}
        orders = db.get_all_orders()
        for o in orders:
            created = (o.get("created_at") or "")[:10]  # YYYY-MM-DD
            if created:
                self._orders_cache.setdefault(created, []).append(o)

    def _render_calendar(self):
        # 이전 그리드 제거
        while self._grid.count():
            item = self._grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        year  = self._current.year
        month = self._current.month
        self._month_lbl.setText(f"{year}년 {month}월")

        today = date.today()

        # 이번 달 1일이 무슨 요일인지 (0=월, 6=일)
        first_weekday = date(year, month, 1).weekday()
        _, days_in_month = calendar.monthrange(year, month)

        # 이전 달 날짜 채우기
        prev_month_last = date(year, month, 1) - timedelta(days=1)
        prev_days = [
            prev_month_last - timedelta(days=i)
            for i in range(first_weekday - 1, -1, -1)
        ] if first_weekday > 0 else []

        all_days = prev_days + [date(year, month, d) for d in range(1, days_in_month + 1)]

        # 6주 채우기
        while len(all_days) % 7 != 0:
            all_days.append(all_days[-1] + timedelta(days=1))

        total_published = 0
        for row_idx, week_start in enumerate(range(0, len(all_days), 7)):
            for col_idx in range(7):
                d = all_days[week_start + col_idx]
                date_str = d.strftime("%Y-%m-%d")
                posts = self._orders_cache.get(date_str, [])
                total_published += len([p for p in posts if p.get("status") == "published"])

                cell = DayCell(
                    d, posts,
                    is_today=(d == today),
                    is_current_month=(d.month == month),
                )
                cell.clicked.connect(self._on_day_clicked)
                self._grid.addWidget(cell, row_idx, col_idx)

        self._stats_lbl.setText(
            f"{year}년 {month}월 총 주문: {sum(len(v) for v in self._orders_cache.values() if v[0]['created_at'][:7] == f'{year:04d}-{month:02d}')}건"
        )

    # ── 슬롯 ─────────────────────────────────────────────────────

    def _on_day_clicked(self, d: date):
        date_str = d.strftime("%Y-%m-%d")
        posts = self._orders_cache.get(date_str, [])

        self._detail_date_lbl.setText(f"{d.month}월 {d.day}일 ({len(posts)}건)")
        self._detail_list.clear()

        for p in posts:
            status_map = {
                "pending": "대기", "generating": "생성중",
                "generated": "생성완료", "published": "발행완료", "failed": "실패",
            }
            status = status_map.get(p.get("status", ""), "대기")
            academy = p.get("academy_name") or "미지정"
            name    = p.get("campaign_name") or "(이름없음)"
            item = QListWidgetItem(f"[{status}] {academy}\n{name}")
            item.setData(Qt.ItemDataRole.UserRole, p["id"])
            self._detail_list.addItem(item)

    def _on_item_double_clicked(self, item: QListWidgetItem):
        order_id = item.data(Qt.ItemDataRole.UserRole)
        if order_id:
            self.open_order.emit(order_id)

    def _prev_month(self):
        y, m = self._current.year, self._current.month
        m -= 1
        if m == 0:
            m, y = 12, y - 1
        self._current = datetime(y, m, 1)
        self.refresh()

    def _next_month(self):
        y, m = self._current.year, self._current.month
        m += 1
        if m == 13:
            m, y = 1, y + 1
        self._current = datetime(y, m, 1)
        self.refresh()

    def _go_today(self):
        self._current = datetime.now().replace(day=1)
        self.refresh()

    def _nav_btn_style(self) -> str:
        return (
            "QPushButton { background:#1A1F2E; color:white; border:none;"
            " border-radius:6px; font-size:12px; padding:0 14px; }"
            "QPushButton:hover { background:#2D3446; }"
        )
