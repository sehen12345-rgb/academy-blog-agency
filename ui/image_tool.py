"""
ui/image_tool.py — 키워드 기반 이미지 자동 수집 페이지
"""

import os
from pathlib import Path

from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize
from PyQt6.QtGui import QPixmap, QFont
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QScrollArea, QGridLayout, QFrame, QFileDialog,
    QProgressBar, QMessageBox, QSizePolicy,
)

from core.image_collector import (
    ImageResult, search_images, download_thumbnail, download_full, clear_cache
)
from ui.widgets import SectionTitle


# ── 검색 스레드 ───────────────────────────────────────────────────

class SearchThread(QThread):
    result_ready = pyqtSignal(list)
    error        = pyqtSignal(str)

    def __init__(self, keyword: str, unsplash_key: str, pixabay_key: str):
        super().__init__()
        self._keyword      = keyword
        self._unsplash_key = unsplash_key
        self._pixabay_key  = pixabay_key

    def run(self):
        try:
            results = search_images(self._keyword, self._unsplash_key, self._pixabay_key)
            # 썸네일 다운로드
            for img in results:
                download_thumbnail(img)
            self.result_ready.emit(results)
        except Exception as e:
            self.error.emit(str(e))


# ── 이미지 카드 위젯 ──────────────────────────────────────────────

class ImageCard(QFrame):
    download_requested = pyqtSignal(object)  # ImageResult

    def __init__(self, img: ImageResult):
        super().__init__()
        self._img = img
        self.setFixedSize(160, 185)
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet(
            "QFrame { background:white; border:1px solid #E0E4EC; border-radius:8px; }"
            "QFrame:hover { border-color:#03C75A; }"
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)

        # 썸네일
        self._thumb = QLabel()
        self._thumb.setFixedSize(148, 100)
        self._thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._thumb.setStyleSheet("background:#F0F0F0; border-radius:4px;")
        if img.local_path and Path(img.local_path).exists():
            pix = QPixmap(img.local_path).scaled(
                148, 100,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._thumb.setPixmap(pix)
        else:
            self._thumb.setText("미리보기 없음")
            self._thumb.setStyleSheet("background:#E0E4EC; border-radius:4px; font-size:10px; color:#999;")
        layout.addWidget(self._thumb)

        # 설명
        desc = img.description[:30] + "…" if len(img.description) > 30 else img.description
        desc_lbl = QLabel(desc)
        desc_lbl.setWordWrap(True)
        desc_lbl.setStyleSheet("font-size:10px; color:#333; border:none;")
        desc_lbl.setFixedHeight(30)
        layout.addWidget(desc_lbl)

        # 출처
        source_lbl = QLabel(f"{img.source.capitalize()} · {img.author[:12]}")
        source_lbl.setStyleSheet("font-size:9px; color:#999; border:none;")
        layout.addWidget(source_lbl)

        # 다운로드 버튼
        btn = QPushButton("원본 저장")
        btn.setFixedHeight(24)
        btn.setStyleSheet(
            "QPushButton { background:#03C75A; color:white; border:none;"
            " border-radius:4px; font-size:11px; }"
            "QPushButton:hover { background:#029A45; }"
        )
        btn.clicked.connect(lambda: self.download_requested.emit(self._img))
        layout.addWidget(btn)


# ── 이미지 수집 페이지 ────────────────────────────────────────────

class ImageTool(QWidget):
    def __init__(self):
        super().__init__()
        self._results: list[ImageResult] = []
        self._thread: SearchThread | None = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        layout.addWidget(SectionTitle("🖼️ 이미지 자동 수집"))

        # API 키 안내
        api_info = QLabel(
            "Unsplash 또는 Pixabay API 키가 필요합니다.  "
            "<a href='https://unsplash.com/developers'>Unsplash 발급</a>  |  "
            "<a href='https://pixabay.com/api/docs/'>Pixabay 발급</a>"
        )
        api_info.setOpenExternalLinks(True)
        api_info.setStyleSheet("font-size:11px; color:#666;")
        layout.addWidget(api_info)

        # 검색 바
        search_row = QHBoxLayout()

        self._keyword_input = QLineEdit()
        self._keyword_input.setPlaceholderText("이미지 검색 키워드 (예: 영어학원, 수업, 학부모)")
        self._keyword_input.setFixedHeight(36)
        self._keyword_input.returnPressed.connect(self._search)
        search_row.addWidget(self._keyword_input, stretch=1)

        self._unsplash_key_input = QLineEdit()
        self._unsplash_key_input.setPlaceholderText("Unsplash API Key")
        self._unsplash_key_input.setFixedWidth(180)
        self._unsplash_key_input.setFixedHeight(36)
        self._unsplash_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._load_saved_keys()
        search_row.addWidget(self._unsplash_key_input)

        self._pixabay_key_input = QLineEdit()
        self._pixabay_key_input.setPlaceholderText("Pixabay API Key")
        self._pixabay_key_input.setFixedWidth(180)
        self._pixabay_key_input.setFixedHeight(36)
        self._pixabay_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        search_row.addWidget(self._pixabay_key_input)

        search_btn = QPushButton("이미지 검색")
        search_btn.setFixedHeight(36)
        search_btn.setStyleSheet(
            "QPushButton { background:#03C75A; color:white; border:none;"
            " border-radius:6px; font-size:13px; font-weight:bold; padding:0 16px; }"
            "QPushButton:hover { background:#029A45; }"
            "QPushButton:disabled { background:#B0B8C8; }"
        )
        search_btn.clicked.connect(self._search)
        self._search_btn = search_btn
        search_row.addWidget(search_btn)

        clear_btn = QPushButton("캐시 삭제")
        clear_btn.setFixedHeight(36)
        clear_btn.setStyleSheet(
            "QPushButton { background:#1A1F2E; color:white; border:none;"
            " border-radius:6px; font-size:12px; padding:0 12px; }"
            "QPushButton:hover { background:#2D3446; }"
        )
        clear_btn.clicked.connect(self._clear_cache)
        search_row.addWidget(clear_btn)

        layout.addLayout(search_row)

        # 진행 바
        self._progress = QProgressBar()
        self._progress.setRange(0, 0)
        self._progress.setFixedHeight(4)
        self._progress.setVisible(False)
        self._progress.setStyleSheet(
            "QProgressBar { border:none; background:#E0E4EC; border-radius:2px; }"
            "QProgressBar::chunk { background:#03C75A; border-radius:2px; }"
        )
        layout.addWidget(self._progress)

        # 결과 영역
        self._status_lbl = QLabel("키워드를 입력하고 검색하세요.")
        self._status_lbl.setStyleSheet("font-size:12px; color:#999;")
        layout.addWidget(self._status_lbl)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border:none; background:#F5F7FA; }")

        self._grid_widget = QWidget()
        self._grid_widget.setStyleSheet("background:#F5F7FA;")
        self._grid = QGridLayout(self._grid_widget)
        self._grid.setSpacing(10)
        self._grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        scroll.setWidget(self._grid_widget)
        layout.addWidget(scroll, stretch=1)

    # ── 슬롯 ─────────────────────────────────────────────────────

    def _load_saved_keys(self):
        """설정 .env에서 저장된 키 불러오기."""
        from config import BASE_DIR
        env_path = BASE_DIR / ".env"
        if env_path.exists():
            env = {}
            for line in env_path.read_text(encoding="utf-8").splitlines():
                if "=" in line:
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip()
            self._unsplash_key_input.setText(env.get("UNSPLASH_API_KEY", ""))
            self._pixabay_key_input.setText(env.get("PIXABAY_API_KEY", ""))

    def _search(self):
        keyword = self._keyword_input.text().strip()
        if not keyword:
            return

        unsplash_key = self._unsplash_key_input.text().strip()
        pixabay_key  = self._pixabay_key_input.text().strip()

        if not unsplash_key and not pixabay_key:
            QMessageBox.warning(self, "API 키 없음",
                "Unsplash 또는 Pixabay API 키를 입력하세요.\n"
                "키는 해당 사이트에서 무료로 발급받을 수 있습니다.")
            return

        # 키 자동 저장
        self._save_keys(unsplash_key, pixabay_key)

        self._clear_grid()
        self._search_btn.setEnabled(False)
        self._progress.setVisible(True)
        self._status_lbl.setText(f"'{keyword}' 이미지 검색 중...")

        self._thread = SearchThread(keyword, unsplash_key, pixabay_key)
        self._thread.result_ready.connect(self._on_results)
        self._thread.error.connect(self._on_error)
        self._thread.start()

    def _on_results(self, results: list[ImageResult]):
        self._progress.setVisible(False)
        self._search_btn.setEnabled(True)
        self._results = results

        if not results:
            self._status_lbl.setText("검색 결과가 없습니다. API 키를 확인하거나 다른 키워드를 시도해보세요.")
            return

        self._status_lbl.setText(f"{len(results)}개 이미지 검색됨")
        cols = 5
        for i, img in enumerate(results):
            card = ImageCard(img)
            card.download_requested.connect(self._download_full)
            self._grid.addWidget(card, i // cols, i % cols)

    def _on_error(self, msg: str):
        self._progress.setVisible(False)
        self._search_btn.setEnabled(True)
        self._status_lbl.setText(f"오류: {msg}")

    def _download_full(self, img: ImageResult):
        dest = QFileDialog.getExistingDirectory(self, "저장 폴더 선택")
        if not dest:
            return

        from PyQt6.QtCore import QCoreApplication
        self._status_lbl.setText("다운로드 중...")
        QCoreApplication.processEvents()

        path = download_full(img, dest)
        if path:
            self._status_lbl.setText(f"저장 완료: {path}")
            QMessageBox.information(self, "저장 완료", f"이미지가 저장됐습니다:\n{path}")
        else:
            self._status_lbl.setText("다운로드 실패")
            QMessageBox.warning(self, "오류", "이미지 다운로드에 실패했습니다.")

    def _clear_cache(self):
        clear_cache()
        self._status_lbl.setText("캐시 삭제 완료")

    def _clear_grid(self):
        while self._grid.count():
            item = self._grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _save_keys(self, unsplash_key: str, pixabay_key: str):
        from config import BASE_DIR
        env_path = BASE_DIR / ".env"
        env: dict = {}
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                if "=" in line:
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip()
        if unsplash_key:
            env["UNSPLASH_API_KEY"] = unsplash_key
        if pixabay_key:
            env["PIXABAY_API_KEY"] = pixabay_key
        lines = [f"{k}={v}" for k, v in env.items()]
        env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
