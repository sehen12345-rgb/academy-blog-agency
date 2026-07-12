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

        root.addWidget(SectionTitle("API 설정"))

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
            for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
                if line.startswith("ANTHROPIC_API_KEY="):
                    self.f_api_key.setText(line.split("=", 1)[1].strip())

    def _save(self):
        key = self.f_api_key.text().strip()
        env_content = f"ANTHROPIC_API_KEY={key}\n"
        ENV_FILE.write_text(env_content, encoding="utf-8")
        os.environ["ANTHROPIC_API_KEY"] = key
        QMessageBox.information(self, "저장 완료", "API 키가 저장됐습니다.\n앱을 재시작하면 적용됩니다.")

    def _toggle_key(self):
        if self.f_api_key.echoMode() == QLineEdit.EchoMode.Password:
            self.f_api_key.setEchoMode(QLineEdit.EchoMode.Normal)
        else:
            self.f_api_key.setEchoMode(QLineEdit.EchoMode.Password)
