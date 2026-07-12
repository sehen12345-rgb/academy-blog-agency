"""
order_form.py — 주문서 작성/편집 (핵심 폼)
"""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QComboBox, QTextEdit, QPushButton, QScrollArea, QFrame,
    QMessageBox, QButtonGroup, QGridLayout, QDateEdit,
)
from PyQt6.QtCore import QDate

import database as db
from config import POST_TYPES, TARGET_AUDIENCES
from ui.widgets import SectionTitle, FieldLabel, HLine


class OrderForm(QWidget):
    """주문서 작성/편집 폼. 저장 완료 시 order_saved 시그널 발생."""

    order_saved = pyqtSignal(int)   # order_id

    def __init__(self, order_id: int = None, parent=None):
        super().__init__(parent)
        self._order_id = order_id
        self._clients  = []
        self._accounts = []
        self._init_ui()
        self._load_selects()
        if order_id:
            self._fill(db.get_order(order_id))

    # ── UI 구성 ──────────────────────────────────────────────────

    def _init_ui(self):
        # 스크롤 가능하게
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(scroll)

        inner = QWidget()
        scroll.setWidget(inner)

        root = QVBoxLayout(inner)
        root.setContentsMargins(28, 24, 28, 32)
        root.setSpacing(20)

        # 제목
        hdr = QHBoxLayout()
        title_text = "주문서 수정" if self._order_id else "주문서 작성"
        title = QLabel(title_text)
        title.setStyleSheet("font-size:22px; font-weight:bold;")
        hdr.addWidget(title)
        hdr.addStretch()
        self.btn_save = QPushButton("💾  저장")
        self.btn_save.setFixedHeight(38)
        self.btn_save.clicked.connect(self._save)
        hdr.addWidget(self.btn_save)
        root.addLayout(hdr)
        root.addWidget(HLine())

        # ── 섹션 1: 기본 정보 ────────────────────────────────────
        root.addWidget(SectionTitle("기본 정보"))

        g1 = QGridLayout()
        g1.setSpacing(10)

        g1.addWidget(FieldLabel("캠페인명", required=True), 0, 0)
        self.f_campaign = QLineEdit()
        self.f_campaign.setPlaceholderText("예) 강남영재수학 12월 체험단")
        g1.addWidget(self.f_campaign, 0, 1)

        g1.addWidget(FieldLabel("클라이언트 (학원)", required=True), 1, 0)
        self.f_client = QComboBox()
        g1.addWidget(self.f_client, 1, 1)

        g1.addWidget(FieldLabel("발행 계정"), 2, 0)
        self.f_account = QComboBox()
        g1.addWidget(self.f_account, 2, 1)

        g1.addWidget(FieldLabel("마감일"), 3, 0)
        self.f_deadline = QDateEdit()
        self.f_deadline.setCalendarPopup(True)
        self.f_deadline.setDate(QDate.currentDate().addDays(7))
        self.f_deadline.setDisplayFormat("yyyy-MM-dd")
        g1.addWidget(self.f_deadline, 3, 1)

        g1.setColumnStretch(1, 1)
        root.addLayout(g1)
        root.addWidget(HLine())

        # ── 섹션 2: 배포 종류 선택 ───────────────────────────────
        root.addWidget(SectionTitle("배포 종류 선택"))

        type_grid = QGridLayout()
        type_grid.setSpacing(10)
        self._type_buttons: dict[str, QPushButton] = {}

        type_descs = {
            "체험단 포스팅":    "학원 방문/체험 후기\n진정성 있는 학부모 시점",
            "일상 포스팅":      "자연스러운 일상 속 학원 언급\n광고 티 없음",
            "정보성 포스팅":    "교육 정보 + 학원 소개\nSEO 검색 유입 최적화",
            "수업 소개 포스팅": "커리큘럼/수업 상세 소개\n전환율 (상담 유도) 최적화",
            "이벤트 포스팅":    "프로모션/이벤트 안내\n시급성 강조 + CTA",
            "플레이스 포스팅":  "네이버 플레이스 상위 노출\n위치/리뷰 최적화",
        }

        for i, ptype in enumerate(POST_TYPES):
            btn = QPushButton(f"  {ptype}\n  {type_descs[ptype]}")
            btn.setCheckable(True)
            btn.setFixedHeight(70)
            btn.setStyleSheet(self._type_btn_style(False))
            btn.clicked.connect(lambda checked, t=ptype: self._select_type(t))
            self._type_buttons[ptype] = btn
            type_grid.addWidget(btn, i // 3, i % 3)

        root.addLayout(type_grid)
        root.addWidget(HLine())

        # ── 섹션 3: 키워드 & 태그 ────────────────────────────────
        root.addWidget(SectionTitle("키워드 & 해시태그"))

        g3 = QGridLayout()
        g3.setSpacing(10)

        g3.addWidget(FieldLabel("메인 키워드", required=True), 0, 0)
        self.f_keyword = QLineEdit()
        self.f_keyword.setPlaceholderText("예) 강남 수학학원 추천 (네이버 검색 상위 노출 목표 키워드)")
        g3.addWidget(self.f_keyword, 0, 1)

        g3.addWidget(FieldLabel("서브 키워드"), 1, 0)
        self.f_sub_keywords = QLineEdit()
        self.f_sub_keywords.setPlaceholderText("예) 대치동 수학학원, 초등수학, 중등수학 (쉼표 구분)")
        g3.addWidget(self.f_sub_keywords, 1, 1)

        g3.addWidget(FieldLabel("해시태그"), 2, 0)
        self.f_hashtags = QLineEdit()
        self.f_hashtags.setPlaceholderText("예) #강남수학학원 #대치동학원 #초등수학 (스페이스 또는 쉼표 구분)")
        g3.addWidget(self.f_hashtags, 2, 1)

        g3.addWidget(FieldLabel("삽입 URL"), 3, 0)
        self.f_url = QLineEdit()
        self.f_url.setPlaceholderText("네이버 플레이스 or 학원 홈페이지 URL")
        g3.addWidget(self.f_url, 3, 1)

        g3.setColumnStretch(1, 1)
        root.addLayout(g3)
        root.addWidget(HLine())

        # ── 섹션 4: 타겟 & 요청사항 ──────────────────────────────
        root.addWidget(SectionTitle("타겟 독자 & 요청사항"))

        g4 = QGridLayout()
        g4.setSpacing(10)

        g4.addWidget(FieldLabel("타겟 독자"), 0, 0)
        self.f_target = QComboBox()
        self.f_target.addItems(TARGET_AUDIENCES)
        self.f_target.currentTextChanged.connect(self._on_target_change)
        g4.addWidget(self.f_target, 0, 1)

        self.f_target_custom = QLineEdit()
        self.f_target_custom.setPlaceholderText("타겟 직접 입력")
        self.f_target_custom.setVisible(False)
        g4.addWidget(self.f_target_custom, 1, 1)

        g4.setColumnStretch(1, 1)
        root.addLayout(g4)

        g4_area = QVBoxLayout()
        g4_area.setSpacing(6)
        g4_area.addWidget(FieldLabel("요청사항 / AI 지시문"))
        self.f_instructions = QTextEdit()
        self.f_instructions.setPlaceholderText(
            "예시:\n"
            "- 30대 워킹맘이 쓴 것처럼 자연스럽게\n"
            "- 아이가 수학을 싫어했는데 좋아하게 된 스토리로\n"
            "- 선생님이 친절하다는 점 강조\n"
            "- 주차 편리하다고 언급\n"
            "- 3000자 이상으로 작성"
        )
        self.f_instructions.setMinimumHeight(140)
        g4_area.addWidget(self.f_instructions)
        root.addLayout(g4_area)

        # 저장 버튼 (하단)
        root.addSpacing(10)
        bottom_row = QHBoxLayout()
        bottom_row.addStretch()
        self.btn_save2 = QPushButton("💾  주문서 저장")
        self.btn_save2.setFixedHeight(42)
        self.btn_save2.setMinimumWidth(160)
        self.btn_save2.clicked.connect(self._save)
        bottom_row.addWidget(self.btn_save2)
        root.addLayout(bottom_row)

        self._selected_type: str = ""

    # ── 셀렉트 박스 로딩 ─────────────────────────────────────────

    def _load_selects(self):
        self._clients = db.get_all_clients()
        self.f_client.clear()
        self.f_client.addItem("-- 선택 --", None)
        for c in self._clients:
            self.f_client.addItem(
                f"{c['academy_name']} ({c['location']})", c["id"]
            )

        self._accounts = db.get_all_accounts()
        self.f_account.clear()
        self.f_account.addItem("-- 선택 안 함 --", None)
        for a in self._accounts:
            self.f_account.addItem(f"{a['label']} ({a['naver_id']})", a["id"])

    # ── 이벤트 핸들러 ────────────────────────────────────────────

    def _select_type(self, ptype: str):
        self._selected_type = ptype
        for t, btn in self._type_buttons.items():
            btn.setChecked(t == ptype)
            btn.setStyleSheet(self._type_btn_style(t == ptype))

    def _on_target_change(self, text: str):
        self.f_target_custom.setVisible(text == "직접 입력")

    def _type_btn_style(self, selected: bool) -> str:
        if selected:
            return (
                "QPushButton {"
                "background:#03C75A; color:#FFF;"
                "border:2px solid #029A45; border-radius:6px;"
                "text-align:left; padding:8px 12px; font-size:12px;"
                "}"
            )
        return (
            "QPushButton {"
            "background:#FFFFFF; color:#1A1A1A;"
            "border:1px solid #E1E4E8; border-radius:6px;"
            "text-align:left; padding:8px 12px; font-size:12px;"
            "}"
            "QPushButton:hover {"
            "background:#EEFAF3; border-color:#03C75A; color:#03C75A;"
            "}"
        )

    # ── 채우기 / 저장 ─────────────────────────────────────────────

    def _fill(self, data: dict):
        if not data:
            return
        self.f_campaign.setText(data.get("campaign_name", ""))

        # client
        for i in range(self.f_client.count()):
            if self.f_client.itemData(i) == data.get("client_id"):
                self.f_client.setCurrentIndex(i)
                break

        # account
        for i in range(self.f_account.count()):
            if self.f_account.itemData(i) == data.get("account_id"):
                self.f_account.setCurrentIndex(i)
                break

        if data.get("deadline"):
            self.f_deadline.setDate(QDate.fromString(data["deadline"][:10], "yyyy-MM-dd"))

        if data.get("post_type"):
            self._select_type(data["post_type"])

        self.f_keyword.setText(data.get("primary_keyword", ""))
        self.f_sub_keywords.setText(data.get("secondary_keywords", ""))
        self.f_hashtags.setText(data.get("hashtags", ""))
        self.f_url.setText(data.get("insert_url", ""))
        self.f_instructions.setText(data.get("special_instructions", ""))

        target = data.get("target_audience", "")
        idx = self.f_target.findText(target)
        if idx >= 0:
            self.f_target.setCurrentIndex(idx)
        else:
            self.f_target.setCurrentText("직접 입력")
            self.f_target_custom.setText(target)
            self.f_target_custom.setVisible(True)

    def _save(self):
        campaign = self.f_campaign.text().strip()
        if not campaign:
            QMessageBox.warning(self, "입력 오류", "캠페인명을 입력해주세요.")
            return
        if self.f_client.currentData() is None:
            QMessageBox.warning(self, "입력 오류", "클라이언트를 선택해주세요.")
            return
        if not self._selected_type:
            QMessageBox.warning(self, "입력 오류", "배포 종류를 선택해주세요.")
            return
        if not self.f_keyword.text().strip():
            QMessageBox.warning(self, "입력 오류", "메인 키워드를 입력해주세요.")
            return

        target = (
            self.f_target_custom.text().strip()
            if self.f_target.currentText() == "직접 입력"
            else self.f_target.currentText()
        )

        data = {
            "id": self._order_id,
            "client_id": self.f_client.currentData(),
            "account_id": self.f_account.currentData(),
            "campaign_name": campaign,
            "post_type": self._selected_type,
            "primary_keyword": self.f_keyword.text().strip(),
            "secondary_keywords": self.f_sub_keywords.text().strip(),
            "hashtags": self.f_hashtags.text().strip(),
            "insert_url": self.f_url.text().strip(),
            "target_audience": target,
            "special_instructions": self.f_instructions.toPlainText().strip(),
            "deadline": self.f_deadline.date().toString("yyyy-MM-dd"),
            "status": "pending",
        }

        order_id = db.save_order(data)
        self._order_id = order_id
        self.order_saved.emit(order_id)
        QMessageBox.information(self, "저장 완료", "주문서가 저장됐습니다.")
