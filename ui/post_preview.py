"""
post_preview.py — AI 글 생성 미리보기 + 발행
"""

import re

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QPlainTextEdit, QSplitter, QProgressBar,
    QApplication, QMessageBox, QLineEdit,
)

import database as db
from core.claude_client import GenerateThread
from core.prompt_templates import OrderContext
from core.quality_checker import analyze as quality_analyze
from ui.widgets import SectionTitle, StatusBadge, HLine


class PostPreview(QWidget):
    """특정 주문서에 대한 AI 글 생성 및 발행 화면."""

    back_requested = pyqtSignal()   # 목록으로 돌아가기

    def __init__(self, order_id: int, parent=None):
        super().__init__(parent)
        self._order_id     = order_id
        self._order        = db.get_order(order_id)
        self._post_id: int | None = None
        self._generated    = ""
        self._thread: GenerateThread | None = None
        self._pub_thread   = None
        self._init_ui()
        self._load_existing_post()

    # ── UI ───────────────────────────────────────────────────────

    def _init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(14)

        # 상단: 캠페인 정보 + 버튼
        top = QHBoxLayout()
        o = self._order or {}

        info_col = QVBoxLayout()
        info_col.setSpacing(4)
        campaign_lbl = QLabel(o.get("campaign_name", ""))
        campaign_lbl.setStyleSheet("font-size:18px; font-weight:bold;")
        info_col.addWidget(campaign_lbl)

        meta = QHBoxLayout()
        meta.setSpacing(12)
        for txt in [
            o.get("academy_name", ""),
            o.get("post_type", ""),
            f"키워드: {o.get('primary_keyword', '')}",
        ]:
            lbl = QLabel(txt)
            lbl.setStyleSheet("font-size:12px; color:#666;")
            meta.addWidget(lbl)
        meta.addStretch()
        info_col.addLayout(meta)

        top.addLayout(info_col)
        top.addStretch()

        btn_back = QPushButton("← 목록")
        btn_back.setObjectName("btnSecondary")
        btn_back.setFixedHeight(34)
        btn_back.clicked.connect(self.back_requested.emit)
        top.addWidget(btn_back)

        root.addLayout(top)
        root.addWidget(HLine())

        # 메인: 좌(생성 컨트롤) + 우(미리보기)
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # 왼쪽
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 12, 0)
        ll.setSpacing(10)

        ll.addWidget(SectionTitle("글 생성"))

        # 주문서 요약
        summary_box = QTextEdit()
        summary_box.setReadOnly(True)
        summary_box.setFixedHeight(160)
        summary_box.setStyleSheet(
            "background:#F7F8FA; font-size:12px; border:1px solid #E1E4E8; border-radius:4px;"
        )
        summary_box.setText(self._build_summary())
        ll.addWidget(summary_box)

        # 생성 버튼
        self.btn_gen = QPushButton("✍️  AI 글 생성 시작")
        self.btn_gen.setFixedHeight(42)
        self.btn_gen.clicked.connect(self._start_generate)
        ll.addWidget(self.btn_gen)

        self.btn_cancel = QPushButton("취소")
        self.btn_cancel.setObjectName("btnCancel")
        self.btn_cancel.setFixedHeight(34)
        self.btn_cancel.clicked.connect(self._cancel)
        self.btn_cancel.setEnabled(False)
        ll.addWidget(self.btn_cancel)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setFixedHeight(4)
        self.progress.setTextVisible(False)
        self.progress.setVisible(False)
        self.progress.setStyleSheet(
            "QProgressBar{border:none;background:#E1E4E8;border-radius:2px;}"
            "QProgressBar::chunk{background:#03C75A;border-radius:2px;}"
        )
        ll.addWidget(self.progress)

        self.status_lbl = QLabel("")
        self.status_lbl.setStyleSheet("font-size:12px; color:#666;")
        self.status_lbl.setWordWrap(True)
        ll.addWidget(self.status_lbl)

        ll.addWidget(HLine())
        ll.addWidget(SectionTitle("발행"))

        # 발행 계정 확인
        account_lbl = QLabel(
            f"계정: {o.get('account_label', '미지정')} ({o.get('naver_id', '')})"
        )
        account_lbl.setStyleSheet("font-size:12px; color:#444;")
        ll.addWidget(account_lbl)

        self.btn_publish = QPushButton("🚀  네이버 블로그 자동 발행")
        self.btn_publish.setFixedHeight(42)
        self.btn_publish.clicked.connect(self._start_publish)
        self.btn_publish.setEnabled(False)
        ll.addWidget(self.btn_publish)

        self.btn_copy_html = QPushButton("📋  HTML 복사 (네이버)")
        self.btn_copy_html.setObjectName("btnSecondary")
        self.btn_copy_html.setFixedHeight(34)
        self.btn_copy_html.clicked.connect(self._copy_html)
        self.btn_copy_html.setEnabled(False)
        ll.addWidget(self.btn_copy_html)

        self.btn_copy_text = QPushButton("📄  텍스트 복사")
        self.btn_copy_text.setObjectName("btnSecondary")
        self.btn_copy_text.setFixedHeight(34)
        self.btn_copy_text.clicked.connect(self._copy_text)
        self.btn_copy_text.setEnabled(False)
        ll.addWidget(self.btn_copy_text)

        ll.addWidget(HLine())
        ll.addWidget(SectionTitle("품질 검사"))

        # 점수 + 등급 행
        quality_row = QHBoxLayout()
        self._quality_score_lbl = QLabel("—")
        self._quality_score_lbl.setStyleSheet(
            "font-size:28px; font-weight:bold; color:#B0B8C8;"
        )
        quality_row.addWidget(self._quality_score_lbl)

        self._quality_grade_lbl = QLabel("")
        self._quality_grade_lbl.setStyleSheet(
            "font-size:22px; font-weight:bold; color:#B0B8C8; margin-left:6px;"
        )
        quality_row.addWidget(self._quality_grade_lbl)
        quality_row.addStretch()

        self._quality_check_btn = QPushButton("🔍 품질 검사")
        self._quality_check_btn.setFixedHeight(28)
        self._quality_check_btn.setStyleSheet(
            "QPushButton { background:#4A90D9; color:white; border:none;"
            " border-radius:5px; font-size:12px; padding:0 10px; }"
            "QPushButton:hover { background:#357ABD; }"
            "QPushButton:disabled { background:#B0B8C8; }"
        )
        self._quality_check_btn.setEnabled(False)
        self._quality_check_btn.clicked.connect(self._run_quality_check)
        quality_row.addWidget(self._quality_check_btn)
        ll.addLayout(quality_row)

        # 품질 리포트 텍스트
        self._quality_report_lbl = QTextEdit()
        self._quality_report_lbl.setReadOnly(True)
        self._quality_report_lbl.setFixedHeight(110)
        self._quality_report_lbl.setStyleSheet(
            "QTextEdit { background:#F5F7FA; border:1px solid #E0E4EC;"
            " border-radius:5px; font-size:11px; padding:6px; }"
        )
        self._quality_report_lbl.setPlaceholderText(
            "글 생성 완료 후 [🔍 품질 검사] 버튼을 누르세요."
        )
        ll.addWidget(self._quality_report_lbl)

        # 발행 로그
        ll.addWidget(QLabel("발행 로그:", styleSheet="font-size:12px; color:#666; margin-top:6px;"))
        self.pub_log = QPlainTextEdit()
        self.pub_log.setReadOnly(True)
        self.pub_log.setStyleSheet(
            "font-family:Consolas; font-size:11px; background:#1A1F2E; color:#B0F0C0;"
        )
        ll.addWidget(self.pub_log)

        # 오른쪽: 미리보기
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(12, 0, 0, 0)
        rl.setSpacing(8)

        preview_hdr = QHBoxLayout()
        preview_hdr.addWidget(SectionTitle("글 미리보기 (편집 가능)"))
        preview_hdr.addStretch()
        self.char_count = QLabel("0자")
        self.char_count.setStyleSheet("font-size:12px; color:#666;")
        preview_hdr.addWidget(self.char_count)
        rl.addLayout(preview_hdr)

        self.preview = QTextEdit()
        self.preview.setPlaceholderText(
            "글 생성 버튼을 누르면 여기에 실시간으로 생성됩니다.\n\n"
            "생성 완료 후 직접 편집도 가능합니다."
        )
        self.preview.setStyleSheet(
            "font-family:'맑은 고딕','Noto Sans KR',sans-serif; font-size:14px; line-height:1.8;"
        )
        self.preview.textChanged.connect(self._update_char_count)
        rl.addWidget(self.preview)

        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setSizes([340, 760])
        root.addWidget(splitter)

    # ── 주문서 요약 텍스트 ────────────────────────────────────────

    def _build_summary(self) -> str:
        o = self._order or {}
        lines = [
            f"학원명: {o.get('academy_name', '')} ({o.get('academy_type', '')})",
            f"지역: {o.get('location', '')}",
            f"배포 종류: {o.get('post_type', '')}",
            f"메인 키워드: {o.get('primary_keyword', '')}",
            f"서브 키워드: {o.get('secondary_keywords', '')}",
            f"타겟: {o.get('target_audience', '')}",
            f"해시태그: {o.get('hashtags', '')}",
            f"URL: {o.get('insert_url', '')}",
            "",
            f"요청사항:\n{o.get('special_instructions', '')}",
        ]
        return "\n".join(lines)

    # ── 기존 글 로드 ──────────────────────────────────────────────

    def _load_existing_post(self):
        post = db.get_post_by_order(self._order_id)
        if post and post.get("generated_text"):
            self.preview.setText(post["generated_text"])
            self._generated = post["generated_text"]
            self._post_id = post["id"]
            self._enable_copy_buttons(True)
            status = self._order.get("status", "pending") if self._order else "pending"
            if status in ("generated", "published"):
                self.btn_publish.setEnabled(True)
            self.status_lbl.setText(
                "✅ 이전에 생성된 글이 불러와졌습니다. 재생성하거나 편집 후 발행하세요."
            )

    # ── 글 생성 ──────────────────────────────────────────────────

    def _start_generate(self):
        o = self._order
        if not o:
            return

        ctx = OrderContext(
            academy_name=o.get("academy_name", ""),
            academy_type=o.get("academy_type", ""),
            location=o.get("location", ""),
            post_type=o.get("post_type", ""),
            primary_keyword=o.get("primary_keyword", ""),
            secondary_keywords=o.get("secondary_keywords", ""),
            hashtags=o.get("hashtags", ""),
            insert_url=o.get("insert_url", ""),
            target_audience=o.get("target_audience", ""),
            special_instructions=o.get("special_instructions", ""),
            naver_place_url=o.get("naver_place_url", ""),
            website_url=o.get("website_url", ""),
            style_notes=o.get("style_notes", ""),
        )

        self.preview.clear()
        self._generated = ""
        self.btn_gen.setEnabled(False)
        self.btn_cancel.setEnabled(True)
        self.progress.setVisible(True)
        self.btn_publish.setEnabled(False)
        self._enable_copy_buttons(False)
        self.status_lbl.setText("✍️ 글 생성 중... (1,500자 이상 고퀄리티 포스팅)")
        db.update_order_status(self._order_id, "generating")

        self._thread = GenerateThread(ctx=ctx, parent=self)
        self._thread.chunk_received.connect(self._on_chunk)
        self._thread.finished_ok.connect(self._on_finished)
        self._thread.error_occurred.connect(self._on_error)
        self._thread.start()

    def _cancel(self):
        if self._thread and self._thread.isRunning():
            self._thread.cancel()
            self._thread.wait(3000)
        self._reset_gen_ui()
        self.status_lbl.setText("취소됐습니다.")
        db.update_order_status(self._order_id, "pending")

    def _on_chunk(self, text: str):
        self._generated += text
        cursor = self.preview.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        cursor.insertText(text)
        self.preview.setTextCursor(cursor)

    def _on_finished(self, full_text: str):
        self._generated = full_text
        self._post_id = db.save_post(self._order_id, full_text)
        db.update_order_status(self._order_id, "generated")
        self._reset_gen_ui()
        self.btn_publish.setEnabled(True)
        self._enable_copy_buttons(True)
        length = len(full_text)
        self.status_lbl.setText(f"✅ 생성 완료! ({length:,}자)")
        self._run_quality_check()

    def _on_error(self, msg: str):
        self._reset_gen_ui()
        self.status_lbl.setText(f"❌ {msg}")
        db.update_order_status(self._order_id, "pending")

    def _reset_gen_ui(self):
        self.btn_gen.setEnabled(True)
        self.btn_cancel.setEnabled(False)
        self.progress.setVisible(False)

    # ── 발행 ─────────────────────────────────────────────────────

    def _start_publish(self):
        o = self._order or {}
        naver_id   = o.get("naver_id", "")
        cookie_path = o.get("cookie_path", "")

        if not naver_id:
            QMessageBox.warning(
                self, "계정 없음",
                "발행할 네이버 계정이 설정되지 않았습니다.\n주문서에서 계정을 선택해주세요."
            )
            return

        # 현재 편집 상태 반영
        current_text = self.preview.toPlainText()
        if current_text != self._generated:
            self._generated = current_text
            if self._post_id:
                db.save_post(self._order_id, current_text)

        # 제목 = 캠페인명 or 메인 키워드 기반 자동 생성
        title = self._extract_title(current_text) or o.get("campaign_name", "")
        hashtags = o.get("hashtags", "")

        from core.naver_publisher import PublishThread
        self.pub_log.appendPlainText("발행 시작...")
        self.btn_publish.setEnabled(False)

        self._pub_thread = PublishThread(
            naver_id=naver_id,
            cookie_path=cookie_path,
            title=title,
            content=current_text,
            hashtags=hashtags,
            parent=self,
        )
        self._pub_thread.log_message.connect(self.pub_log.appendPlainText)
        self._pub_thread.finished_ok.connect(self._on_publish_ok)
        self._pub_thread.error_occurred.connect(self._on_publish_error)
        self._pub_thread.start()

    def _on_publish_ok(self, url: str):
        if self._post_id:
            db.mark_post_published(self._post_id, url)
        db.update_order_status(self._order_id, "published")
        self.pub_log.appendPlainText(f"✅ 발행 완료: {url}")
        self.btn_publish.setEnabled(True)
        self.status_lbl.setText(f"🎉 발행 완료!")
        QMessageBox.information(self, "발행 완료", f"블로그 포스팅이 발행됐습니다.\n{url}")

    def _on_publish_error(self, msg: str):
        self.pub_log.appendPlainText(f"❌ {msg}")
        self.btn_publish.setEnabled(True)
        db.update_order_status(self._order_id, "failed")

    # ── 복사 ─────────────────────────────────────────────────────

    def _copy_text(self):
        text = self.preview.toPlainText()
        if text:
            QApplication.clipboard().setText(text)
            self.status_lbl.setText("📋 텍스트 복사 완료!")

    def _copy_html(self):
        text = self.preview.toPlainText()
        if text:
            html = _to_naver_html(text)
            QApplication.clipboard().setText(html)
            self.status_lbl.setText("📋 HTML 복사 완료! 네이버 블로그 에디터에 붙여넣기 하세요.")

    def _enable_copy_buttons(self, enabled: bool):
        self.btn_copy_html.setEnabled(enabled)
        self.btn_copy_text.setEnabled(enabled)
        self._quality_check_btn.setEnabled(enabled)

    def _run_quality_check(self):
        text = self.preview.toPlainText()
        if not text.strip():
            return
        o = self._order or {}
        report = quality_analyze(
            text,
            primary_keyword=o.get("primary_keyword", ""),
            secondary_keywords=o.get("secondary_keywords", ""),
        )

        self._quality_score_lbl.setText(f"{report.score}점")
        self._quality_score_lbl.setStyleSheet(
            f"font-size:28px; font-weight:bold; color:{report.grade_color};"
        )
        self._quality_grade_lbl.setText(f"({report.grade}등급)")
        self._quality_grade_lbl.setStyleSheet(
            f"font-size:22px; font-weight:bold; color:{report.grade_color}; margin-left:6px;"
        )

        lines = [
            f"📝 글자 수: {report.char_count:,}자  |  "
            f"문단: {report.paragraph_count}개  |  "
            f"이모지: {report.emoji_count}개",
            f"🔑 키워드 '{o.get('primary_keyword','')}' {report.keyword_count}회 "
            f"(밀도 {report.keyword_density:.1f}%)",
        ]
        if report.issues:
            lines.append("")
            lines.append("⚠️ 개선 필요:")
            lines.extend(f"  · {i}" for i in report.issues)
        if report.tips:
            lines.append("")
            lines.append("💡 팁:")
            lines.extend(f"  · {t}" for t in report.tips[:3])

        self._quality_report_lbl.setPlainText("\n".join(lines))

    def _update_char_count(self):
        n = len(self.preview.toPlainText())
        color = "#03C75A" if n >= 1500 else ("#F5A623" if n >= 800 else "#D0021B")
        self.char_count.setStyleSheet(f"font-size:12px; color:{color};")
        self.char_count.setText(f"{n:,}자")

    @staticmethod
    def _extract_title(text: str) -> str:
        """첫 줄이 제목으로 쓸 만한지 확인, 아니면 빈 문자열 반환."""
        first_line = text.strip().split("\n")[0].strip()
        first_line = re.sub(r"^#+\s*", "", first_line).strip()
        if 10 <= len(first_line) <= 60:
            return first_line
        return ""


# ── HTML 변환 ─────────────────────────────────────────────────────

def _to_naver_html(text: str) -> str:
    lines = text.split("\n")
    parts = []
    for line in lines:
        if line.startswith("### "):
            parts.append(
                f'<p><strong><span style="font-size:18px">{line[4:]}</span></strong></p>'
            )
        elif line.startswith("## "):
            parts.append(
                f'<p><strong><span style="font-size:20px">{line[3:]}</span></strong></p>'
            )
        elif line.startswith("# "):
            parts.append(
                f'<p><strong><span style="font-size:22px">{line[2:]}</span></strong></p>'
            )
        elif line.strip():
            processed = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", line)
            parts.append(f"<p>{processed}</p>")
        else:
            parts.append("<p><br></p>")
    return "\n".join(parts)
