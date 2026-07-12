"""
naver_publisher.py
Selenium 기반 네이버 블로그 자동 발행.
"""

import json
import time
import random
from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal

from config import COOKIES_DIR


class PublishThread(QThread):
    """네이버 블로그 자동 발행 스레드."""

    log_message    = pyqtSignal(str)   # 진행 로그
    finished_ok    = pyqtSignal(str)   # 발행 완료 URL
    error_occurred = pyqtSignal(str)

    def __init__(self, naver_id: str, cookie_path: str,
                 title: str, content: str,
                 hashtags: str = "", parent=None):
        super().__init__(parent)
        self.naver_id   = naver_id
        self.cookie_path = cookie_path
        self.title      = title
        self.content    = content
        self.hashtags   = hashtags
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            from selenium import webdriver
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            from selenium.webdriver.chrome.options import Options
            from selenium.webdriver.common.keys import Keys
            from webdriver_manager.chrome import ChromeDriverManager
            from selenium.webdriver.chrome.service import Service

        except ImportError:
            self.error_occurred.emit(
                "selenium / webdriver-manager 패키지가 없습니다.\n"
                "pip install selenium webdriver-manager 를 실행해주세요."
            )
            return

        options = Options()
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        options.add_argument("--window-size=1280,900")
        # 헤드리스 비활성화 (네이버 봇 감지 우회)

        try:
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=options)
            wait = WebDriverWait(driver, 20)

            # ── 1. 쿠키 로그인 ─────────────────────────────────────
            self.log_message.emit("네이버 로그인 중...")
            driver.get("https://www.naver.com")
            time.sleep(2)

            cookie_file = Path(self.cookie_path) if self.cookie_path else None
            if cookie_file and cookie_file.exists():
                cookies = json.loads(cookie_file.read_text(encoding="utf-8"))
                for cookie in cookies:
                    try:
                        driver.add_cookie(cookie)
                    except Exception:
                        pass
                driver.refresh()
                time.sleep(2)
                self.log_message.emit("쿠키 로그인 완료.")
            else:
                self.error_occurred.emit(
                    "쿠키 파일이 없습니다.\n"
                    "계정 관리 탭에서 '쿠키 저장'을 먼저 실행해주세요."
                )
                driver.quit()
                return

            if self._cancelled:
                driver.quit()
                return

            # ── 2. 블로그 글쓰기 페이지 이동 ──────────────────────
            self.log_message.emit("블로그 에디터 열기...")
            blog_write_url = (
                f"https://blog.naver.com/{self.naver_id}/postwrite"
            )
            driver.get(blog_write_url)
            time.sleep(3)

            # iframe 전환 (스마트에디터)
            try:
                iframe = wait.until(
                    EC.presence_of_element_located((By.ID, "mainFrame"))
                )
                driver.switch_to.frame(iframe)
                time.sleep(1)
            except Exception:
                pass  # 최신 에디터는 iframe 없을 수 있음

            # ── 3. 제목 입력 ──────────────────────────────────────
            self.log_message.emit("제목 입력 중...")
            try:
                title_el = wait.until(
                    EC.presence_of_element_located(
                        (By.CSS_SELECTOR, ".se-title-input, [placeholder*='제목']")
                    )
                )
                title_el.click()
                time.sleep(0.5)
                title_el.send_keys(self.title)
                time.sleep(0.5)
            except Exception as e:
                self.log_message.emit(f"제목 입력 실패 (수동 확인 필요): {e}")

            # ── 4. 본문 입력 ──────────────────────────────────────
            self.log_message.emit("본문 입력 중...")
            try:
                body_el = wait.until(
                    EC.presence_of_element_located(
                        (By.CSS_SELECTOR,
                         ".se-component-content p, .se-text-paragraph")
                    )
                )
                body_el.click()
                time.sleep(0.5)

                # 내용을 줄 단위로 입력 (대량 텍스트 붙여넣기)
                from selenium.webdriver.common.action_chains import ActionChains
                actions = ActionChains(driver)
                actions.key_down(Keys.CONTROL).send_keys('a').key_up(Keys.CONTROL).perform()

                # 클립보드 방식으로 붙여넣기 (빠르고 안정적)
                import pyperclip
                pyperclip.copy(self.content)
                actions.key_down(Keys.CONTROL).send_keys('v').key_up(Keys.CONTROL).perform()
                time.sleep(2)
            except Exception as e:
                self.log_message.emit(f"본문 입력 실패 (수동 확인 필요): {e}")

            if self._cancelled:
                driver.quit()
                return

            # ── 5. 해시태그 입력 ──────────────────────────────────
            if self.hashtags:
                self.log_message.emit("해시태그 입력 중...")
                try:
                    tag_input = driver.find_element(
                        By.CSS_SELECTOR, ".tag-input, [placeholder*='태그']"
                    )
                    tags = [t.strip().lstrip("#") for t in self.hashtags.split()]
                    for tag in tags[:20]:  # 네이버 최대 30개
                        tag_input.send_keys(tag)
                        tag_input.send_keys(Keys.RETURN)
                        time.sleep(0.3)
                except Exception:
                    self.log_message.emit("해시태그 자동 입력 실패 (수동 입력 필요)")

            # ── 6. 발행 버튼 클릭 ─────────────────────────────────
            self.log_message.emit("발행 중...")
            _human_delay(1, 2)

            try:
                publish_btn = wait.until(
                    EC.element_to_be_clickable(
                        (By.CSS_SELECTOR,
                         ".btn_publish, [class*='publish'], button[data-v-*]")
                    )
                )
                publish_btn.click()
                time.sleep(3)

                # 발행 확인 팝업
                try:
                    confirm_btn = wait.until(
                        EC.element_to_be_clickable(
                            (By.CSS_SELECTOR, ".btn_ok, .btn_confirm")
                        )
                    )
                    confirm_btn.click()
                    time.sleep(3)
                except Exception:
                    pass

            except Exception as e:
                self.log_message.emit(f"발행 버튼 클릭 실패: {e}")
                driver.quit()
                self.error_occurred.emit("발행 버튼을 찾을 수 없습니다. 네이버 에디터 업데이트 확인 필요.")
                return

            # ── 7. 발행 URL 캡처 ──────────────────────────────────
            time.sleep(2)
            published_url = driver.current_url
            self.log_message.emit(f"발행 완료: {published_url}")
            driver.quit()
            self.finished_ok.emit(published_url)

        except Exception as e:
            self.error_occurred.emit(f"발행 오류: {str(e)}")


class CookieSaveThread(QThread):
    """최초 1회 수동 로그인 후 쿠키를 저장하는 스레드."""

    log_message    = pyqtSignal(str)
    finished_ok    = pyqtSignal(str)   # 저장된 쿠키 파일 경로
    error_occurred = pyqtSignal(str)

    def __init__(self, naver_id: str, parent=None):
        super().__init__(parent)
        self.naver_id = naver_id

    def run(self):
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
            from selenium.webdriver.chrome.service import Service
            from webdriver_manager.chrome import ChromeDriverManager

            options = Options()
            options.add_argument("--window-size=1000,700")

            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=options)

            self.log_message.emit(
                "네이버 로그인 창이 열렸습니다.\n"
                "직접 로그인 후 블로그 메인이 보이면 아래 [쿠키 저장 완료] 버튼을 누르세요."
            )
            driver.get("https://nid.naver.com/nidlogin.login")

            # 로그인 완료까지 최대 3분 대기
            for _ in range(180):
                time.sleep(1)
                if "naver.com/blog" in driver.current_url or \
                   driver.current_url == "https://www.naver.com/":
                    break

            cookies = driver.get_cookies()
            cookie_file = COOKIES_DIR / f"{self.naver_id}.json"
            cookie_file.write_text(
                json.dumps(cookies, ensure_ascii=False, indent=2),
                encoding="utf-8"
            )
            driver.quit()
            self.finished_ok.emit(str(cookie_file))

        except Exception as e:
            self.error_occurred.emit(f"쿠키 저장 오류: {str(e)}")


def _human_delay(min_sec: float = 0.5, max_sec: float = 1.5):
    """봇 감지 우회용 랜덤 딜레이."""
    time.sleep(random.uniform(min_sec, max_sec))
