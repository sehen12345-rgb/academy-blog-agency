"""
main_window.py — 메인 윈도우 (사이드바 + 스택 위젯)
"""

from PyQt6.QtCore import Qt, QSize
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QPushButton, QLabel, QStackedWidget, QStatusBar, QFrame,
)
from PyQt6.QtGui import QFont

from config import (
    WINDOW_TITLE, WINDOW_DEFAULT_WIDTH, WINDOW_DEFAULT_HEIGHT,
    WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT, SIDEBAR_WIDTH, ANTHROPIC_API_KEY,
)
from ui.dashboard       import DashboardPage
from ui.order_list      import OrderList
from ui.order_form      import OrderForm
from ui.post_preview    import PostPreview
from ui.client_manager  import ClientManager
from ui.account_manager import AccountManager
from ui.keyword_tool    import KeywordTool
from ui.image_tool      import ImageTool
from ui.calendar_page   import CalendarPage
from ui.report_page     import ReportPage
from ui.settings_page   import SettingsPage

import database as db


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(WINDOW_TITLE)
        self.resize(WINDOW_DEFAULT_WIDTH, WINDOW_DEFAULT_HEIGHT)
        self.setMinimumSize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)

        db.init_db()
        self._init_ui()
        self._check_api_key()
        self._navigate("dashboard")

    # ── UI 구성 ──────────────────────────────────────────────────

    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 사이드바
        self._sidebar = self._build_sidebar()
        main_layout.addWidget(self._sidebar)

        # 콘텐츠 영역
        self._stack = QStackedWidget()
        self._stack.setStyleSheet("background:#F5F7FA;")
        main_layout.addWidget(self._stack, stretch=1)

        # 페이지 등록
        self._dashboard    = DashboardPage()
        self._order_list   = OrderList()
        self._client_mgr   = ClientManager()
        self._account_mgr  = AccountManager()
        self._keyword_tool = KeywordTool()
        self._image_tool   = ImageTool()
        self._calendar     = CalendarPage()
        self._report_page  = ReportPage()
        self._settings     = SettingsPage()

        self._stack.addWidget(self._dashboard)     # 0
        self._stack.addWidget(self._order_list)    # 1
        self._stack.addWidget(self._client_mgr)    # 2
        self._stack.addWidget(self._account_mgr)   # 3
        self._stack.addWidget(self._keyword_tool)  # 4
        self._stack.addWidget(self._image_tool)    # 5
        self._stack.addWidget(self._calendar)      # 6
        self._stack.addWidget(self._report_page)   # 7
        self._stack.addWidget(self._settings)      # 8
        # 9+ : order_form, post_preview (동적 생성)

        self._calendar.open_order.connect(self._open_order_form)

        # 시그널 연결
        self._order_list.open_order.connect(self._open_order_form)
        self._order_list.generate_order.connect(self._open_post_preview)

        # 상태바
        self._statusbar = QStatusBar()
        self.setStatusBar(self._statusbar)

    def _build_sidebar(self) -> QWidget:
        sidebar = QWidget()
        sidebar.setFixedWidth(SIDEBAR_WIDTH)
        sidebar.setStyleSheet(
            "QWidget { background:#1A1F2E; }"
        )
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 로고 영역
        logo_area = QWidget()
        logo_area.setFixedHeight(70)
        logo_area.setStyleSheet("background:#151922; border-bottom:1px solid #2D3446;")
        logo_layout = QVBoxLayout(logo_area)
        logo_layout.setContentsMargins(16, 12, 16, 12)
        logo_lbl = QLabel("📚 블로그 대행")
        logo_lbl.setStyleSheet(
            "color:#FFFFFF; font-size:15px; font-weight:bold;"
        )
        sub_lbl = QLabel("학원 마케팅 자동화")
        sub_lbl.setStyleSheet("color:#6B7A99; font-size:11px;")
        logo_layout.addWidget(logo_lbl)
        logo_layout.addWidget(sub_lbl)
        layout.addWidget(logo_area)

        # 메뉴 항목
        layout.addSpacing(12)
        self._nav_buttons: dict[str, QPushButton] = {}

        menus = [
            ("dashboard",  "📊",  "대시보드"),
            ("orders",     "📋",  "주문서"),
            ("clients",    "🏫",  "클라이언트"),
            ("accounts",   "👤",  "계정 관리"),
            ("keywords",   "🔍",  "키워드 분석"),
            ("images",     "🖼️",  "이미지 수집"),
            ("calendar",   "📅",  "캘린더"),
            ("report",     "📄",  "월별 리포트"),
            ("settings",   "⚙️",  "설정"),
        ]

        for key, icon, label in menus:
            btn = QPushButton(f"  {icon}  {label}")
            btn.setCheckable(True)
            btn.setFixedHeight(44)
            btn.setStyleSheet(self._nav_style(False))
            btn.clicked.connect(lambda _, k=key: self._navigate(k))
            self._nav_buttons[key] = btn
            layout.addWidget(btn)

        layout.addStretch()

        # 하단 버전 정보
        ver = QLabel("v1.0.0")
        ver.setStyleSheet("color:#3D4A63; font-size:11px; padding:8px 16px;")
        layout.addWidget(ver)

        return sidebar

    def _nav_style(self, selected: bool) -> str:
        if selected:
            return (
                "QPushButton {"
                "background:#03C75A; color:#FFFFFF;"
                "border:none; border-radius:0;"
                "text-align:left; padding-left:20px; font-size:13px; font-weight:bold;"
                "border-left:3px solid #01A04A;"
                "}"
            )
        return (
            "QPushButton {"
            "background:transparent; color:#B0B8C8;"
            "border:none; border-radius:0;"
            "text-align:left; padding-left:20px; font-size:13px;"
            "}"
            "QPushButton:hover {"
            "background:#1E2640; color:#FFFFFF;"
            "}"
        )

    # ── 네비게이션 ────────────────────────────────────────────────

    def _navigate(self, key: str):
        # 버튼 상태 업데이트
        for k, btn in self._nav_buttons.items():
            is_sel = (k == key)
            btn.setChecked(is_sel)
            btn.setStyleSheet(self._nav_style(is_sel))

        page_map = {
            "dashboard": 0,
            "orders":    1,
            "clients":   2,
            "accounts":  3,
            "keywords":  4,
            "images":    5,
            "calendar":  6,
            "report":    7,
            "settings":  8,
        }

        if key in page_map:
            self._stack.setCurrentIndex(page_map[key])
            # 페이지별 새로고침
            if key == "dashboard":
                self._dashboard.refresh()
            elif key == "orders":
                self._order_list.refresh()
            elif key == "clients":
                self._client_mgr.refresh()
            elif key == "calendar":
                self._calendar.refresh()

    # ── 동적 페이지 열기 ─────────────────────────────────────────

    def _open_order_form(self, order_id: int):
        """주문서 작성/편집 폼 열기."""
        # 기존 동적 폼 제거
        self._remove_dynamic_pages()

        form = OrderForm(order_id=order_id if order_id else None)
        form.order_saved.connect(self._on_order_saved)
        self._stack.addWidget(form)
        self._stack.setCurrentWidget(form)
        self._update_nav_none()

    def _open_post_preview(self, order_id: int):
        """글 생성/발행 미리보기 열기."""
        self._remove_dynamic_pages()

        preview = PostPreview(order_id=order_id)
        preview.back_requested.connect(lambda: self._navigate("orders"))
        self._stack.addWidget(preview)
        self._stack.setCurrentWidget(preview)
        self._update_nav_none()

    def _on_order_saved(self, order_id: int):
        """주문서 저장 완료 → 글 생성 화면으로 이동."""
        self._open_post_preview(order_id)

    def _remove_dynamic_pages(self):
        """9번 이후 동적으로 추가된 페이지 제거."""
        while self._stack.count() > 9:
            widget = self._stack.widget(5)
            self._stack.removeWidget(widget)
            widget.deleteLater()

    def _update_nav_none(self):
        for btn in self._nav_buttons.values():
            btn.setChecked(False)
            btn.setStyleSheet(self._nav_style(False))

    # ── 기타 ─────────────────────────────────────────────────────

    def _check_api_key(self):
        if not ANTHROPIC_API_KEY:
            self._statusbar.showMessage(
                "⚠️  ANTHROPIC_API_KEY 없음 — [설정] 탭에서 API 키를 입력해주세요.", 0
            )
        else:
            self._statusbar.showMessage("준비 완료", 3000)
