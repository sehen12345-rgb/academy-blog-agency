"""
settings_page.py — 설정 페이지
"""

import os
from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QFormLayout, QLabel, QLineEdit,
    QPushButton, QHBoxLayout, QMessageBox,
)

from ui.widgets import SectionTitle, HLine


ENV_FILE = Path(__file__).parent.parent / ".env"


class SettingsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
        self._load()

    def _init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(20)

        title = QLabel("설정")
        title.setStyleSheet("font-size:22px; font-weight:bold;")
        root.addWidget(title)
        root.addWidget(HLine())

        root.addWidget(SectionTitle("Claude API 설정"))

        form = QFormLayout()
        form.setSpacing(12)

        self.f_api_key = QLineEdit()
        self.f_api_key.setPlaceholderText("sk-ant-...")
        self.f_api_key.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow(QLabel("Anthropic API Key:"), self.f_api_key)

        root.addLayout(form)

        save_row = QHBoxLayout()
        self.btn_save = QPushButton("저장")
        self.btn_save.clicked.connect(self._save)
        self.btn_toggle = QPushButton("키 표시/숨기기")
        self.btn_toggle.setObjectName("btnSecondary")
        self.btn_toggle.clicked.connect(self._toggle_key)
        save_row.addWidget(self.btn_save)
        save_row.addWidget(self.btn_toggle)
        save_row.addStretch()
        root.addLayout(save_row)

        root.addWidget(HLine())
        root.addWidget(SectionTitle("네이버 검색광고 API 설정 (키워드 분석용)"))

        naver_desc = QLabel(
            "네이버 검색광고 API를 연동하면 키워드 월간 검색량과 경쟁도를 조회할 수 있습니다.\n"
            "https://searchad.naver.com → 도구 → API 관리에서 발급"
        )
        naver_desc.setStyleSheet("font-size:12px; color:#888; line-height:1.6;")
        root.addWidget(naver_desc)

        naver_form = QFormLayout()
        naver_form.setSpacing(12)

        self.f_naver_api_key = QLineEdit()
        self.f_naver_api_key.setPlaceholderText("액세스 라이선스 키")
        self.f_naver_api_key.setEchoMode(QLineEdit.EchoMode.Password)
        naver_form.addRow(QLabel("API Key:"), self.f_naver_api_key)

        self.f_naver_secret = QLineEdit()
        self.f_naver_secret.setPlaceholderText("시크릿 키")
        self.f_naver_secret.setEchoMode(QLineEdit.EchoMode.Password)
        naver_form.addRow(QLabel("Secret Key:"), self.f_naver_secret)

        self.f_naver_customer = QLineEdit()
        self.f_naver_customer.setPlaceholderText("고객 ID (숫자)")
        naver_form.addRow(QLabel("Customer ID:"), self.f_naver_customer)

        root.addLayout(naver_form)

        naver_save_row = QHBoxLayout()
        self.btn_naver_save = QPushButton("네이버 API 저장")
        self.btn_naver_save.clicked.connect(self._save_naver)
        self.btn_naver_toggle = QPushButton("키 표시/숨기기")
        self.btn_naver_toggle.setObjectName("btnSecondary")
        self.btn_naver_toggle.clicked.connect(self._toggle_naver_key)
        naver_save_row.addWidget(self.btn_naver_save)
        naver_save_row.addWidget(self.btn_naver_toggle)
        naver_save_row.addStretch()
        root.addLayout(naver_save_row)

        root.addWidget(HLine())
        root.addWidget(SectionTitle("이미지 수집 API 설정 (선택)"))

        img_desc = QLabel(
            "Unsplash 또는 Pixabay API 키가 있으면 키워드 기반 이미지 자동 수집이 가능합니다.\n"
            "Unsplash: https://unsplash.com/developers  |  Pixabay: https://pixabay.com/api/docs/"
        )
        img_desc.setStyleSheet("font-size:12px; color:#888; line-height:1.6;")
        root.addWidget(img_desc)

        img_form = QFormLayout()
        img_form.setSpacing(12)

        self.f_unsplash_key = QLineEdit()
        self.f_unsplash_key.setPlaceholderText("Unsplash Access Key")
        self.f_unsplash_key.setEchoMode(QLineEdit.EchoMode.Password)
        img_form.addRow(QLabel("Unsplash API Key:"), self.f_unsplash_key)

        self.f_pixabay_key = QLineEdit()
        self.f_pixabay_key.setPlaceholderText("Pixabay API Key")
        self.f_pixabay_key.setEchoMode(QLineEdit.EchoMode.Password)
        img_form.addRow(QLabel("Pixabay API Key:"), self.f_pixabay_key)

        root.addLayout(img_form)

        img_save_row = QHBoxLayout()
        self.btn_img_save = QPushButton("이미지 API 저장")
        self.btn_img_save.clicked.connect(self._save_image_keys)
        img_save_row.addWidget(self.btn_img_save)
        img_save_row.addStretch()
        root.addLayout(img_save_row)

        root.addWidget(HLine())
        root.addWidget(SectionTitle("정보"))

        info = QLabel(
            "버전: 1.0.0\n"
            "학원 블로그 대행 관리 시스템\n"
            "Claude API (claude-sonnet-4-6) 기반 고퀄리티 포스팅 자동 생성"
        )
        info.setStyleSheet("font-size:13px; color:#666; line-height:1.8;")
        root.addWidget(info)

        root.addStretch()

    def _load(self):
        if ENV_FILE.exists():
            env = {}
            for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
                if "=" in line:
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip()
            self.f_api_key.setText(env.get("ANTHROPIC_API_KEY", ""))
            self.f_naver_api_key.setText(env.get("NAVER_AD_API_KEY", ""))
            self.f_naver_secret.setText(env.get("NAVER_AD_SECRET_KEY", ""))
            self.f_naver_customer.setText(env.get("NAVER_AD_CUSTOMER_ID", ""))
            self.f_unsplash_key.setText(env.get("UNSPLASH_API_KEY", ""))
            self.f_pixabay_key.setText(env.get("PIXABAY_API_KEY", ""))

    def _save(self):
        self._write_env()
        os.environ["ANTHROPIC_API_KEY"] = self.f_api_key.text().strip()
        QMessageBox.information(self, "저장 완료", "API 키가 저장됐습니다.\n앱을 재시작하면 적용됩니다.")

    def _save_naver(self):
        self._write_env()
        os.environ["NAVER_AD_API_KEY"]     = self.f_naver_api_key.text().strip()
        os.environ["NAVER_AD_SECRET_KEY"]  = self.f_naver_secret.text().strip()
        os.environ["NAVER_AD_CUSTOMER_ID"] = self.f_naver_customer.text().strip()
        QMessageBox.information(self, "저장 완료", "네이버 API 키가 저장됐습니다.\n앱을 재시작하면 적용됩니다.")

    def _save_image_keys(self):
        self._write_env()
        QMessageBox.information(self, "저장 완료", "이미지 API 키가 저장됐습니다.")

    def _write_env(self):
        lines = [
            f"ANTHROPIC_API_KEY={self.f_api_key.text().strip()}",
            f"NAVER_AD_API_KEY={self.f_naver_api_key.text().strip()}",
            f"NAVER_AD_SECRET_KEY={self.f_naver_secret.text().strip()}",
            f"NAVER_AD_CUSTOMER_ID={self.f_naver_customer.text().strip()}",
            f"UNSPLASH_API_KEY={self.f_unsplash_key.text().strip()}",
            f"PIXABAY_API_KEY={self.f_pixabay_key.text().strip()}",
        ]
        ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _toggle_key(self):
        if self.f_api_key.echoMode() == QLineEdit.EchoMode.Password:
            self.f_api_key.setEchoMode(QLineEdit.EchoMode.Normal)
        else:
            self.f_api_key.setEchoMode(QLineEdit.EchoMode.Password)

    def _toggle_naver_key(self):
        mode = QLineEdit.EchoMode.Normal if self.f_naver_api_key.echoMode() == QLineEdit.EchoMode.Password else QLineEdit.EchoMode.Password
        self.f_naver_api_key.setEchoMode(mode)
        self.f_naver_secret.setEchoMode(mode)
