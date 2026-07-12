"""
claude_client.py
Claude API 스트리밍 클라이언트 (QThread 기반).
"""

import anthropic
from PyQt6.QtCore import QThread, pyqtSignal

from config import ANTHROPIC_API_KEY, CLAUDE_MODEL
from core.prompt_templates import OrderContext, build_system_prompt, build_user_message


class GenerateThread(QThread):
    chunk_received  = pyqtSignal(str)
    finished_ok     = pyqtSignal(str)
    error_occurred  = pyqtSignal(str)

    def __init__(self, ctx: OrderContext, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

            system_prompt = build_system_prompt(self.ctx)
            user_message  = build_user_message(self.ctx)

            # 시스템 프롬프트에 prompt caching 적용
            system_content = [
                {
                    "type": "text",
                    "text": system_prompt,
                    "cache_control": {"type": "ephemeral"},
                }
            ]

            full_text = ""
            with client.messages.stream(
                model=CLAUDE_MODEL,
                max_tokens=4096,
                system=system_content,
                messages=[{"role": "user", "content": user_message}],
            ) as stream:
                for text in stream.text_stream:
                    if self._cancelled:
                        break
                    full_text += text
                    self.chunk_received.emit(text)

            if not self._cancelled:
                self.finished_ok.emit(full_text)

        except anthropic.AuthenticationError:
            self.error_occurred.emit(
                "API 키 오류: .env 파일의 ANTHROPIC_API_KEY를 확인해주세요."
            )
        except anthropic.RateLimitError:
            self.error_occurred.emit("API 요청 한도 초과. 잠시 후 다시 시도해주세요.")
        except Exception as e:
            self.error_occurred.emit(f"오류: {str(e)}")
