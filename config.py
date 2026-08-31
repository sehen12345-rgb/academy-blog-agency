import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# PyInstaller로 빌드된 경우 실행파일 위치, 아니면 스크립트 위치
if getattr(sys, "frozen", False):
    # .exe 옆에 data/, .env 등 사용자 데이터 저장
    BASE_DIR = Path(sys.executable).parent
    # 번들 내부 리소스 경로 (assets 등)
    BUNDLE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).parent
    BUNDLE_DIR = BASE_DIR

load_dotenv(BASE_DIR / ".env")

DATA_DIR = BASE_DIR / "data"
COOKIES_DIR = DATA_DIR / "cookies"
DB_PATH = DATA_DIR / "agency.db"

DATA_DIR.mkdir(parents=True, exist_ok=True)
COOKIES_DIR.mkdir(parents=True, exist_ok=True)

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = "claude-sonnet-4-6"

# 네이버 검색광고 API (키워드 분석용)
NAVER_AD_API_KEY     = os.getenv("NAVER_AD_API_KEY", "")
NAVER_AD_SECRET_KEY  = os.getenv("NAVER_AD_SECRET_KEY", "")
NAVER_AD_CUSTOMER_ID = os.getenv("NAVER_AD_CUSTOMER_ID", "")

WINDOW_TITLE = "학원 블로그 대행 관리 시스템"
WINDOW_MIN_WIDTH = 1100
WINDOW_MIN_HEIGHT = 700
WINDOW_DEFAULT_WIDTH = 1280
WINDOW_DEFAULT_HEIGHT = 800
SIDEBAR_WIDTH = 210

# 배포 종류
POST_TYPES = [
    "체험단 포스팅",
    "일상 포스팅",
    "정보성 포스팅",
    "수업 소개 포스팅",
    "이벤트 포스팅",
    "플레이스 포스팅",
]

# 학원 종류
ACADEMY_TYPES = [
    "영어학원",
    "수학학원",
    "국어학원",
    "과학학원",
    "논술학원",
    "코딩/SW학원",
    "예체능학원",
    "음악학원",
    "미술학원",
    "태권도/무술",
    "피아노학원",
    "무용/발레",
    "종합학원",
    "입시학원",
    "기타",
]

# 주문 상태
ORDER_STATUS = {
    "pending":    ("대기",    "#F5A623"),
    "generating": ("생성 중", "#4A90D9"),
    "generated":  ("생성완료","#03C75A"),
    "published":  ("발행완료","#029A45"),
    "failed":     ("실패",   "#D0021B"),
}

# 타겟 독자 프리셋
TARGET_AUDIENCES = [
    "초등학생 학부모",
    "중학생 학부모",
    "고등학생 학부모",
    "수험생 본인",
    "유아/어린이 학부모",
    "성인 학습자",
    "30-40대 주부",
    "직접 입력",
]
