"""
keyword_tool.py — 키워드 분석 페이지

네이버 검색광고 API로 월간 검색량 + 경쟁도 조회.
분석 결과를 테이블로 표시하고, 선택한 키워드를 클립보드에 복사.
API 키 미설정 시 안내 메시지 표시.
"""

from PyQt6.QtCore import Qt, QSortFilterProxyModel
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QApplication, QProgressBar, QFrame,
    QAbstractItemView,
)
from PyQt6.QtGui import QColor, QFont

import database as db
from config import NAVER_AD_API_KEY
from core.naver_keyword import KeywordThread, KeywordStat
from ui.widgets import SectionTitle, HLine


class KeywordTool(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._thread: KeywordThread | None = None
        self._results: list[KeywordStat] = []
        self._init_ui()

    # ── UI ───────────────────────────────────────────────────────────

    def _init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)

        # 제목
        title = QLabel("🔍  키워드 분석")
        title.setStyleSheet("font-size:22px; font-weight:bold; color:#1A1A1A;")
        root.addWidget(title)

        desc = QLabel(
            "키워드를 입력하면 네이버 월간 검색량과 경쟁도를 분석합니다. "
            "⭐ 추천 키워드를 글 작성 시 메인 키워드로 활용하세요."
        )
        desc.setStyleSheet("font-size:13px; color:#666;")
        desc.setWordWrap(True)
        root.addWidget(desc)
        root.addWidget(HLine())

        # 입력 영역
        root.addWidget(SectionTitle("키워드 입력"))

        input_row = QHBoxLayout()
        input_row.setSpacing(8)

        self.f_keywords = QLineEdit()
        self.f_keywords.setPlaceholderText(
            "예) 강남영어학원, 강남 영어학원 추천, 초등영어학원  (쉼표로 구분, 최대 10개)"
        )
        self.f_keywords.setFixedHeight(38)
        self.f_keywords.returnPressed.connect(self._run_search)
        input_row.addWidget(self.f_keywords, stretch=1)

        self.btn_search = QPushButton("분석하기")
        self.btn_search.setFixedSize(100, 38)
        self.btn_search.clicked.connect(self._run_search)
        input_row.addWidget(self.btn_search)

        self.btn_clear = QPushButton("초기화")
        self.btn_clear.setObjectName("btnSecondary")
        self.btn_clear.setFixedSize(80, 38)
        self.btn_clear.clicked.connect(self._clear)
        input_row.addWidget(self.btn_clear)

        root.addLayout(input_row)

        # API 키 안내 배너 (키 없을 때만 보임)
        self._api_banner = self._make_api_banner()
        root.addWidget(self._api_banner)
        self._api_banner.setVisible(not bool(NAVER_AD_API_KEY))

        # 진행 바
        self._progress = QProgressBar()
        self._progress.setRange(0, 0)   # 인디케이터 모드
        self._progress.setFixedHeight(4)
        self._progress.setVisible(False)
        root.addWidget(self._progress)

        # 결과 섹션
        result_header = QHBoxLayout()
        result_header.addWidget(SectionTitle("분석 결과"))
        result_header.addStretch()

        self.lbl_count = QLabel("")
        self.lbl_count.setStyleSheet("font-size:12px; color:#888;")
        result_header.addWidget(self.lbl_count)

        self.btn_copy = QPushButton("선택 키워드 복사")
        self.btn_copy.setObjectName("btnSecondary")
        self.btn_copy.setFixedHeight(30)
        self.btn_copy.setVisible(False)
        self.btn_copy.clicked.connect(self._copy_selected)
        result_header.addWidget(self.btn_copy)

        self.btn_save_history = QPushButton("기록 저장")
        self.btn_save_history.setObjectName("btnSecondary")
        self.btn_save_history.setFixedHeight(30)
        self.btn_save_history.setVisible(False)
        self.btn_save_history.clicked.connect(self._save_to_db)
        result_header.addWidget(self.btn_save_history)

        root.addLayout(result_header)

        # 결과 테이블
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(
            ["키워드", "PC 검색량", "모바일 검색량", "합계", "경쟁도", "추천"]
        )
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setSortingEnabled(True)

        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)

        root.addWidget(self.table, stretch=1)

        # 검색량 기준 안내
        guide = QLabel(
            "💡 검색량 기준: 월 3,000+ 높음 / 300~3,000 적합 / 300 미만 낮음  |  "
            "경쟁도 낮음+검색량 충분 = ⭐ 추천"
        )
        guide.setStyleSheet("font-size:11px; color:#aaa;")
        root.addWidget(guide)

    def _make_api_banner(self) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(
            "QFrame { background:#FFF8E1; border:1px solid #FFD54F;"
            " border-radius:6px; padding:4px; }"
        )
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(12, 10, 12, 10)
        icon = QLabel("⚠️")
        icon.setStyleSheet("font-size:16px;")
        layout.addWidget(icon)
        msg = QLabel(
            "<b>네이버 검색광고 API 키가 없습니다.</b>  "
            "설정 탭에서 API 키를 입력해야 키워드 검색량을 조회할 수 있습니다. "
            "(searchad.naver.com → 도구 → API 관리)"
        )
        msg.setStyleSheet("font-size:12px; color:#5D4037;")
        msg.setWordWrap(True)
        layout.addWidget(msg, stretch=1)
        return frame

    # ── 이벤트 ───────────────────────────────────────────────────────

    def _run_search(self):
        if self._thread and self._thread.isRunning():
            return

        raw = self.f_keywords.text().strip()
        if not raw:
            QMessageBox.warning(self, "입력 오류", "키워드를 입력해주세요.")
            return

        keywords = [k.strip() for k in raw.replace("，", ",").split(",") if k.strip()]
        if len(keywords) > 10:
            QMessageBox.warning(self, "입력 오류", "한 번에 최대 10개까지 분석할 수 있습니다.")
            return

        if not NAVER_AD_API_KEY:
            QMessageBox.warning(
                self, "API 키 없음",
                "설정 탭에서 네이버 검색광고 API 키를 먼저 입력해주세요."
            )
            return

        self._set_loading(True)
        self.table.setRowCount(0)
        self.lbl_count.setText("")
        self.btn_copy.setVisible(False)
        self.btn_save_history.setVisible(False)

        self._thread = KeywordThread(keywords)
        self._thread.finished_ok.connect(self._on_results)
        self._thread.error_occurred.connect(self._on_error)
        self._thread.start()

    def _on_results(self, stats: list):
        self._set_loading(False)
        self._results = stats

        if not stats:
            QMessageBox.information(self, "결과 없음", "조회된 키워드 데이터가 없습니다.")
            return

        # 합계 기준 내림차순 정렬
        stats_sorted = sorted(stats, key=lambda s: s.total_monthly, reverse=True)
        self._populate_table(stats_sorted)

        self.lbl_count.setText(f"총 {len(stats)}개 키워드")
        self.btn_copy.setVisible(True)
        self.btn_save_history.setVisible(True)

    def _on_error(self, msg: str):
        self._set_loading(False)
        QMessageBox.critical(self, "오류", msg)

    def _populate_table(self, stats: list[KeywordStat]):
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(stats))

        for row, s in enumerate(stats):
            # 키워드
            self.table.setItem(row, 0, QTableWidgetItem(s.keyword))

            # 숫자 컬럼은 정렬을 위해 숫자 아이템 사용
            for col, val in [(1, s.pc_monthly), (2, s.mobile_monthly), (3, s.total_monthly)]:
                item = _NumericItem(f"{val:,}")
                item.setData(Qt.ItemDataRole.UserRole, val)
                item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row, col, item)

            # 경쟁도
            comp_item = QTableWidgetItem(s.competition_label)
            comp_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if s.competition == "LOW":
                comp_item.setForeground(QColor("#03C75A"))
            elif s.competition == "HIGH":
                comp_item.setForeground(QColor("#D0021B"))
            else:
                comp_item.setForeground(QColor("#F5A623"))
            self.table.setItem(row, 4, comp_item)

            # 추천
            rec = s.recommendation
            rec_item = QTableWidgetItem(rec)
            rec_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if "추천" in rec:
                rec_item.setForeground(QColor("#03C75A"))
                font = rec_item.font()
                font.setBold(True)
                rec_item.setFont(font)
            elif "경쟁" in rec or "부족" in rec:
                rec_item.setForeground(QColor("#999"))
            self.table.setItem(row, 5, rec_item)

        self.table.setSortingEnabled(True)

    def _copy_selected(self):
        selected_rows = set(idx.row() for idx in self.table.selectedIndexes())
        if not selected_rows:
            # 아무것도 선택 안 됐으면 전체 키워드 복사
            keywords = [self.table.item(r, 0).text() for r in range(self.table.rowCount())]
        else:
            keywords = [self.table.item(r, 0).text() for r in sorted(selected_rows)]

        text = ", ".join(keywords)
        QApplication.clipboard().setText(text)
        QMessageBox.information(
            self, "복사 완료",
            f"{len(keywords)}개 키워드가 클립보드에 복사됐습니다.\n\n{text}"
        )

    def _save_to_db(self):
        if not self._results:
            return
        try:
            db.save_keyword_stats(self._results)
            QMessageBox.information(self, "저장 완료", f"{len(self._results)}개 키워드가 기록에 저장됐습니다.")
        except Exception as e:
            QMessageBox.critical(self, "저장 오류", str(e))

    def _clear(self):
        self.f_keywords.clear()
        self.table.setRowCount(0)
        self._results = []
        self.lbl_count.setText("")
        self.btn_copy.setVisible(False)
        self.btn_save_history.setVisible(False)

    def _set_loading(self, loading: bool):
        self._progress.setVisible(loading)
        self.btn_search.setEnabled(not loading)
        self.btn_search.setText("분석 중..." if loading else "분석하기")


# ── 숫자 정렬용 커스텀 아이템 ──────────────────────────────────────

class _NumericItem(QTableWidgetItem):
    """숫자 기준으로 정렬되는 테이블 아이템."""

    def __lt__(self, other: QTableWidgetItem) -> bool:
        my_val    = self.data(Qt.ItemDataRole.UserRole) or 0
        other_val = other.data(Qt.ItemDataRole.UserRole) or 0
        return my_val < other_val
