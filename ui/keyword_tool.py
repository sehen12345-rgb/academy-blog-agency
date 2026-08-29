"""
keyword_tool.py — 키워드 분석 페이지

네이버 검색광고 API로 월간 검색량 + 경쟁도 조회.
포함 필터로 노이즈 제거 후 실무에 쓸 수 있는 키워드만 표시.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QApplication, QProgressBar, QFrame,
    QAbstractItemView, QComboBox,
)
from PyQt6.QtGui import QColor

import database as db
from config import NAVER_AD_API_KEY
from core.naver_keyword import KeywordThread, KeywordStat
from ui.widgets import SectionTitle, HLine


class KeywordTool(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._thread: KeywordThread | None = None
        self._results: list[KeywordStat] = []        # 전체 결과
        self._filtered: list[KeywordStat] = []       # 필터 적용 결과
        self._init_ui()

    # ── UI ───────────────────────────────────────────────────────────

    def _init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(14)

        # 제목
        title = QLabel("🔍  키워드 분석")
        title.setStyleSheet("font-size:22px; font-weight:bold; color:#1A1A1A;")
        root.addWidget(title)

        desc = QLabel(
            "키워드를 입력하면 네이버 월간 검색량과 경쟁도를 분석합니다. "
            "필터로 노이즈를 걸러내고 ⭐ 추천 키워드를 글 작성 시 활용하세요."
        )
        desc.setStyleSheet("font-size:13px; color:#666;")
        desc.setWordWrap(True)
        root.addWidget(desc)
        root.addWidget(HLine())

        # ── 검색 입력 ────────────────────────────────────────────────
        root.addWidget(SectionTitle("키워드 입력"))

        input_row = QHBoxLayout()
        input_row.setSpacing(8)

        self.f_keywords = QLineEdit()
        self.f_keywords.setPlaceholderText(
            "예) 강남영어학원  (쉼표로 구분, 최대 10개)"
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

        # ── 필터 영역 ────────────────────────────────────────────────
        filter_frame = QFrame()
        filter_frame.setStyleSheet(
            "QFrame { background:#F0F7FF; border:1px solid #C8DEFF;"
            " border-radius:8px; }"
        )
        filter_layout = QHBoxLayout(filter_frame)
        filter_layout.setContentsMargins(14, 10, 14, 10)
        filter_layout.setSpacing(12)

        filter_icon = QLabel("🔎  필터")
        filter_icon.setStyleSheet("font-size:13px; font-weight:bold; color:#2C5FC3;")
        filter_layout.addWidget(filter_icon)

        filter_layout.addWidget(QLabel("키워드 포함:"))

        self.f_filter1 = QLineEdit()
        self.f_filter1.setPlaceholderText("예) 학원")
        self.f_filter1.setFixedWidth(110)
        self.f_filter1.setFixedHeight(32)
        self.f_filter1.textChanged.connect(self._apply_filter)
        filter_layout.addWidget(self.f_filter1)

        self.f_filter2 = QLineEdit()
        self.f_filter2.setPlaceholderText("예) 강남")
        self.f_filter2.setFixedWidth(110)
        self.f_filter2.setFixedHeight(32)
        self.f_filter2.textChanged.connect(self._apply_filter)
        filter_layout.addWidget(self.f_filter2)

        filter_layout.addWidget(QLabel("  경쟁도:"))

        self.f_comp = QComboBox()
        self.f_comp.addItems(["전체", "낮음만", "낮음+중간"])
        self.f_comp.setFixedWidth(100)
        self.f_comp.setFixedHeight(32)
        self.f_comp.currentIndexChanged.connect(self._apply_filter)
        filter_layout.addWidget(self.f_comp)

        filter_layout.addWidget(QLabel("  최소 검색량:"))

        self.f_min_vol = QComboBox()
        self.f_min_vol.addItems(["제한 없음", "100+", "300+", "500+", "1,000+", "3,000+"])
        self.f_min_vol.setFixedWidth(100)
        self.f_min_vol.setFixedHeight(32)
        self.f_min_vol.currentIndexChanged.connect(self._apply_filter)
        filter_layout.addWidget(self.f_min_vol)

        self.btn_filter_reset = QPushButton("필터 초기화")
        self.btn_filter_reset.setObjectName("btnSecondary")
        self.btn_filter_reset.setFixedHeight(32)
        self.btn_filter_reset.clicked.connect(self._reset_filter)
        filter_layout.addWidget(self.btn_filter_reset)

        filter_layout.addStretch()
        root.addWidget(filter_frame)

        # API 키 안내 배너
        self._api_banner = self._make_api_banner()
        root.addWidget(self._api_banner)
        self._api_banner.setVisible(not bool(NAVER_AD_API_KEY))

        # 진행 바
        self._progress = QProgressBar()
        self._progress.setRange(0, 0)
        self._progress.setFixedHeight(4)
        self._progress.setVisible(False)
        root.addWidget(self._progress)

        # ── 결과 헤더 ────────────────────────────────────────────────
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

        # ── 결과 테이블 ──────────────────────────────────────────────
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
        for col in range(1, 6):
            hh.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)

        root.addWidget(self.table, stretch=1)

        guide = QLabel(
            "💡 검색량 기준: 월 3,000+ 높음 / 300~3,000 적합 / 300 미만 낮음  |  "
            "경쟁도 낮음 + 검색량 충분 = ⭐ 추천"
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
        layout.addWidget(QLabel("⚠️"))
        msg = QLabel(
            "<b>네이버 검색광고 API 키가 없습니다.</b>  "
            "설정 탭에서 API 키를 입력해야 키워드 검색량을 조회할 수 있습니다."
        )
        msg.setStyleSheet("font-size:12px; color:#5D4037;")
        msg.setWordWrap(True)
        layout.addWidget(msg, stretch=1)
        return frame

    # ── 검색 ─────────────────────────────────────────────────────────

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
            QMessageBox.warning(self, "API 키 없음",
                                "설정 탭에서 네이버 검색광고 API 키를 먼저 입력해주세요.")
            return

        self._set_loading(True)
        self.table.setRowCount(0)
        self._results = []
        self._filtered = []
        self.lbl_count.setText("")
        self.btn_copy.setVisible(False)
        self.btn_save_history.setVisible(False)

        self._thread = KeywordThread(keywords)
        self._thread.finished_ok.connect(self._on_results)
        self._thread.error_occurred.connect(self._on_error)
        self._thread.start()

    def _on_results(self, stats: list):
        self._set_loading(False)
        self._results = sorted(stats, key=lambda s: s.total_monthly, reverse=True)

        if not stats:
            QMessageBox.information(self, "결과 없음", "조회된 키워드 데이터가 없습니다.")
            return

        self._apply_filter()
        self.btn_copy.setVisible(True)
        self.btn_save_history.setVisible(True)

    def _on_error(self, msg: str):
        self._set_loading(False)
        QMessageBox.critical(self, "오류", msg)

    # ── 필터 ─────────────────────────────────────────────────────────

    def _apply_filter(self):
        if not self._results:
            return

        f1 = self.f_filter1.text().strip().lower()
        f2 = self.f_filter2.text().strip().lower()
        comp_idx = self.f_comp.currentIndex()   # 0=전체 1=낮음 2=낮음+중간
        vol_idx  = self.f_min_vol.currentIndex()
        min_vol  = [0, 100, 300, 500, 1000, 3000][vol_idx]

        filtered = []
        for s in self._results:
            kw = s.keyword.lower()
            if f1 and f1 not in kw:
                continue
            if f2 and f2 not in kw:
                continue
            if comp_idx == 1 and s.competition != "LOW":
                continue
            if comp_idx == 2 and s.competition not in ("LOW", "MEDIUM"):
                continue
            if s.total_monthly < min_vol:
                continue
            filtered.append(s)

        self._filtered = filtered
        self._populate_table(filtered)

        total = len(self._results)
        shown = len(filtered)
        if f1 or f2 or comp_idx or vol_idx:
            self.lbl_count.setText(f"필터 결과 {shown}개 / 전체 {total}개")
        else:
            self.lbl_count.setText(f"총 {total}개 키워드")

    def _reset_filter(self):
        self.f_filter1.blockSignals(True)
        self.f_filter2.blockSignals(True)
        self.f_comp.blockSignals(True)
        self.f_min_vol.blockSignals(True)

        self.f_filter1.clear()
        self.f_filter2.clear()
        self.f_comp.setCurrentIndex(0)
        self.f_min_vol.setCurrentIndex(0)

        self.f_filter1.blockSignals(False)
        self.f_filter2.blockSignals(False)
        self.f_comp.blockSignals(False)
        self.f_min_vol.blockSignals(False)

        self._apply_filter()

    # ── 테이블 렌더링 ─────────────────────────────────────────────────

    def _populate_table(self, stats: list[KeywordStat]):
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(stats))

        for row, s in enumerate(stats):
            self.table.setItem(row, 0, QTableWidgetItem(s.keyword))

            for col, val in [(1, s.pc_monthly), (2, s.mobile_monthly), (3, s.total_monthly)]:
                item = _NumericItem(f"{val:,}")
                item.setData(Qt.ItemDataRole.UserRole, val)
                item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row, col, item)

            comp_item = QTableWidgetItem(s.competition_label)
            comp_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            color_map = {"LOW": "#03C75A", "MEDIUM": "#F5A623", "HIGH": "#D0021B"}
            comp_item.setForeground(QColor(color_map.get(s.competition, "#999")))
            self.table.setItem(row, 4, comp_item)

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

    # ── 액션 ─────────────────────────────────────────────────────────

    def _copy_selected(self):
        selected_rows = set(idx.row() for idx in self.table.selectedIndexes())
        if not selected_rows:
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
        target = self._filtered if self._filtered else self._results
        if not target:
            return
        try:
            db.save_keyword_stats(target)
            QMessageBox.information(self, "저장 완료",
                                    f"{len(target)}개 키워드가 기록에 저장됐습니다.")
        except Exception as e:
            QMessageBox.critical(self, "저장 오류", str(e))

    def _clear(self):
        self.f_keywords.clear()
        self.table.setRowCount(0)
        self._results = []
        self._filtered = []
        self.lbl_count.setText("")
        self.btn_copy.setVisible(False)
        self.btn_save_history.setVisible(False)
        self._reset_filter()

    def _set_loading(self, loading: bool):
        self._progress.setVisible(loading)
        self.btn_search.setEnabled(not loading)
        self.btn_search.setText("분석 중..." if loading else "분석하기")


# ── 숫자 정렬용 커스텀 아이템 ────────────────────────────────────────

class _NumericItem(QTableWidgetItem):
    def __lt__(self, other: QTableWidgetItem) -> bool:
        return (self.data(Qt.ItemDataRole.UserRole) or 0) < (other.data(Qt.ItemDataRole.UserRole) or 0)
