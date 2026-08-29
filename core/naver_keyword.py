"""
naver_keyword.py
네이버 검색광고 API — 키워드 월간 검색량 및 경쟁도 조회.

필요 자격증명 (.env):
    NAVER_AD_API_KEY      — 네이버 검색광고 API 액세스 라이선스 키
    NAVER_AD_SECRET_KEY   — 시크릿 키
    NAVER_AD_CUSTOMER_ID  — 고객 ID (숫자)
"""

import hashlib
import hmac
import base64
import time
import urllib.request
import urllib.parse
import json
from dataclasses import dataclass, field
from PyQt6.QtCore import QThread, pyqtSignal

from config import NAVER_AD_API_KEY, NAVER_AD_SECRET_KEY, NAVER_AD_CUSTOMER_ID


BASE_URL = "https://api.naver.com"


# ── 결과 데이터 클래스 ──────────────────────────────────────────────

@dataclass
class KeywordStat:
    keyword: str
    pc_monthly: int = 0
    mobile_monthly: int = 0
    competition: str = "-"    # LOW / MEDIUM / HIGH / -
    is_adult: bool = False

    @property
    def total_monthly(self) -> int:
        return self.pc_monthly + self.mobile_monthly

    @property
    def competition_label(self) -> str:
        mapping = {"LOW": "낮음", "MEDIUM": "중간", "HIGH": "높음"}
        return mapping.get(self.competition, "-")

    @property
    def recommendation(self) -> str:
        """상위노출 추천 여부 — 검색량 충분 + 경쟁 낮거나 중간."""
        total = self.total_monthly
        if total < 100:
            return "검색량 부족"
        if self.competition == "LOW":
            return "⭐ 추천"
        if self.competition == "MEDIUM" and total >= 500:
            return "✓ 적합"
        if self.competition == "HIGH":
            return "경쟁 높음"
        return "-"


# ── API 서명 생성 ────────────────────────────────────────────────────

def _make_signature(timestamp: int, method: str, uri: str, secret_key: str) -> str:
    message = f"{timestamp}.{method}.{uri}"
    raw = hmac.new(
        secret_key.encode("utf-8"),
        message.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    return base64.b64encode(raw).decode("utf-8")


def _headers(method: str, uri: str) -> dict:
    ts = int(time.time() * 1000)
    return {
        "Content-Type": "application/json; charset=UTF-8",
        "X-Timestamp": str(ts),
        "X-API-KEY": NAVER_AD_API_KEY,
        "X-Customer": str(NAVER_AD_CUSTOMER_ID),
        "X-Signature": _make_signature(ts, method, uri, NAVER_AD_SECRET_KEY),
    }


# ── API 호출 ─────────────────────────────────────────────────────────

def fetch_keyword_stats(keywords: list[str]) -> list[KeywordStat]:
    """
    네이버 검색광고 키워드 도구 API 호출.
    최대 5개씩 묶어서 요청 (API 제한).
    """
    if not all([NAVER_AD_API_KEY, NAVER_AD_SECRET_KEY, NAVER_AD_CUSTOMER_ID]):
        raise ValueError("네이버 검색광고 API 키가 설정되지 않았습니다.\n설정 탭에서 API 키를 입력해주세요.")

    results: list[KeywordStat] = []

    # 5개씩 청크 처리
    chunk_size = 5
    for i in range(0, len(keywords), chunk_size):
        chunk = keywords[i:i + chunk_size]
        stats = _call_api(chunk)
        results.extend(stats)

    return results


def _call_api(keywords: list[str]) -> list[KeywordStat]:
    uri = "/keywordstool"
    params = urllib.parse.urlencode({
        "hintKeywords": ",".join(k.strip() for k in keywords),
        "showDetail": "1",
    })
    url = f"{BASE_URL}{uri}?{params}"

    req = urllib.request.Request(url, headers=_headers("GET", uri))
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"API 오류 {e.code}: {body}")

    keyword_list = data.get("keywordList", [])
    stats: list[KeywordStat] = []

    for item in keyword_list:
        rel_keywords = item.get("relKeywords", [])
        # hintKeywords 그대로 반환되는 경우도 있고 relKeywords로 묶이는 경우도 있음
        for kw in ([item] if "monthlyPcQcCnt" in item else rel_keywords):
            pc  = _parse_count(kw.get("monthlyPcQcCnt", 0))
            mob = _parse_count(kw.get("monthlyMobileQcCnt", 0))
            comp_raw = kw.get("compIdx", "-")
            comp = _normalize_competition(comp_raw)
            stats.append(KeywordStat(
                keyword=kw.get("relKeyword", kw.get("keyword", "")),
                pc_monthly=pc,
                mobile_monthly=mob,
                competition=comp,
                is_adult=kw.get("isAdult", "0") == "1",
            ))

    return stats


def _parse_count(val) -> int:
    """'< 10' 같은 문자열도 처리."""
    if isinstance(val, int):
        return val
    s = str(val).strip().replace(",", "").replace(" ", "")
    if s.startswith("<"):
        return 10
    try:
        return int(float(s))
    except ValueError:
        return 0


def _normalize_competition(val) -> str:
    mapping = {
        "낮음": "LOW", "중간": "MEDIUM", "높음": "HIGH",
        "low": "LOW", "medium": "MEDIUM", "high": "HIGH",
        "LOW": "LOW", "MEDIUM": "MEDIUM", "HIGH": "HIGH",
    }
    return mapping.get(str(val), "-")


# ── QThread 래퍼 ──────────────────────────────────────────────────────

class KeywordThread(QThread):
    """API 호출을 백그라운드에서 실행."""

    finished_ok    = pyqtSignal(list)   # list[KeywordStat]
    error_occurred = pyqtSignal(str)

    def __init__(self, keywords: list[str], parent=None):
        super().__init__(parent)
        self.keywords = keywords

    def run(self):
        try:
            results = fetch_keyword_stats(self.keywords)
            self.finished_ok.emit(results)
        except Exception as e:
            self.error_occurred.emit(str(e))
