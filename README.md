# 학원 블로그 대행 관리 시스템

학원 브랜드 블로그 대행업 전용 자동화 도구.  
주문서 작성 → AI 글 생성 → 네이버 블로그 자동 발행까지 원스톱 처리.

---

## 개발 환경 (Development Environment)

| 항목 | 버전/내용 |
|------|----------|
| Python | 3.11+ |
| GUI | PyQt6 |
| AI API | Anthropic Claude API (`claude-sonnet-4-6`) |
| 자동 발행 | Selenium 4 + ChromeDriver |
| DB | SQLite3 (내장) |
| OS | Windows 11 |
| 패키지 관리 | pip + requirements.txt |

### 로컬 셋업

```bash
# 1. 클론
git clone https://github.com/sehen12345-rgb/academy-blog-agency.git
cd academy-blog-agency

# 2. 가상환경
python -m venv venv
venv\Scripts\activate

# 3. 의존성 설치
pip install -r requirements.txt

# 4. API 키 설정
copy .env.example .env
# .env 파일에 ANTHROPIC_API_KEY 입력

# 5. 실행
python main.py
```

---

## 아키텍처 (Architecture)

```
academy-blog-agency/
├── main.py                      # 앱 엔트리포인트
├── config.py                    # 설정/상수/경로 (Claude + 네이버 AD API)
├── database.py                  # SQLite DB 관리 (클라이언트/주문/계정/포스트/키워드)
│
├── core/
│   ├── claude_client.py         # Claude API 스트리밍 (QThread)
│   ├── prompt_templates.py      # 배포종류별 학원 특화 프롬프트
│   ├── naver_publisher.py       # Selenium 네이버 블로그 자동 발행
│   └── naver_keyword.py         # 네이버 검색광고 API 키워드 분석 (QThread)
│
├── ui/
│   ├── main_window.py           # 메인 윈도우 (사이드바 + 스택 위젯)
│   ├── dashboard.py             # 대시보드 (통계/현황)
│   ├── order_list.py            # 주문서 목록
│   ├── order_form.py            # 주문서 작성/편집 (핵심 폼)
│   ├── post_preview.py          # AI 글 생성 미리보기 + 발행
│   ├── client_manager.py        # 클라이언트(학원) 관리
│   ├── account_manager.py       # 네이버 계정 관리
│   ├── keyword_tool.py          # 키워드 분석 (검색량/경쟁도 조회)
│   ├── settings_page.py         # 설정 (Claude + 네이버 AD API 키)
│   └── widgets.py               # 공용 커스텀 위젯
│
├── assets/
│   └── style.qss                # 전역 스타일시트
│
├── data/
│   └── agency.db                # SQLite DB 파일 (자동 생성)
│
├── .env.example
└── requirements.txt
```

### 데이터 흐름

```
[클라이언트 등록] ─────────────────────────────────┐
                                                  ↓
[주문서 작성]                              [DB: clients]
  캠페인명 / 학원정보 / 배포종류                    │
  키워드 / 해시태그 / URL / 요청사항    [DB: orders]←┘
         │
         ↓
[AI 글 생성 (Claude API)]
  배포종류별 학원 특화 프롬프트
  few-shot + prompt caching
         │
         ↓
[미리보기 / 수정]           [DB: posts]
         │
         ↓
[네이버 블로그 자동 발행 (Selenium)]
  계정 선택 → 로그인 → 글쓰기 → 발행
         │
         ↓
[발행 URL 저장 + 상태 업데이트]
```

### DB 스키마

```sql
clients  — 학원 클라이언트 (학원명, 종류, 지역, 연락처, 플레이스 URL)
naver_accounts — 발행용 네이버 계정 (아이디, 쿠키 경로)
orders   — 주문서 (캠페인명, 배포종류, 키워드, 해시태그, 요청사항, 상태)
posts    — 생성된 글 (본문, 발행 URL, 발행 상태)
```

---

## 배포 환경 (Deployment)

로컬 전용 데스크탑 앱 (단독 실행).

| 항목 | 내용 |
|------|------|
| 실행 | `python main.py` |
| 빌드 | PyInstaller `.exe` (Phase 5) |
| DB | 로컬 SQLite (`data/agency.db`) |
| 브라우저 | Chrome + ChromeDriver (Selenium 자동 발행) |

---

## 디자인 가이드 (Design Guide)

### 테마 — 프리미엄 다크 그린

| 요소 | 값 |
|------|-----|
| 사이드바 배경 | `#1A1F2E` (딥 네이비) |
| 메인 배경 | `#F5F7FA` (연회색) |
| 카드 배경 | `#FFFFFF` |
| Primary (강조) | `#03C75A` (네이버 그린) |
| Primary Dark | `#029A45` |
| 텍스트 (기본) | `#1A1A1A` |
| 텍스트 (보조) | `#666666` |
| 보더 | `#E1E4E8` |
| 에러 | `#D0021B` |
| 경고 | `#F5A623` |
| 사이드바 텍스트 | `#B0B8C8` |
| 사이드바 선택 | `#FFFFFF` |

### 레이아웃

- 메인 윈도우: `1280 × 800px` (최소 `1100 × 700`)
- 좌측 사이드바: 200px 고정
- 우측 콘텐츠 영역: 나머지 전체

### 배포 종류 (포스팅 타입) — 학원 특화 6종

| 타입 | 용도 | 특징 |
|------|------|------|
| 체험단 포스팅 | 학원 방문/체험 후기 | 진정성 있는 학부모/학생 시점 |
| 일상 포스팅 | 자연스러운 일상 속 언급 | 광고 냄새 없음, 블로그 다양성 유지 |
| 정보성 포스팅 | 교육 정보 + 학원 소개 | SEO 최적화, 검색 유입 타겟 |
| 수업 소개 포스팅 | 커리큘럼/수업 상세 소개 | 전환율 최적화 (상담 유도) |
| 이벤트 포스팅 | 프로모션/이벤트 안내 | 시급성 강조, CTA 포함 |
| 플레이스 포스팅 | 네이버 플레이스 상위 노출 | 위치/리뷰 최적화 |

---

## TODO 리스트

### Phase 1 — 기반 구축
- [x] 프로젝트 구조, requirements.txt, config.py
- [x] SQLite DB 설계 및 초기화 (database.py)
- [x] PyQt6 메인 윈도우 + 사이드바 네비게이션
- [x] 전역 스타일시트 (style.qss)

### Phase 2 — 핵심 기능
- [x] 클라이언트(학원) 관리 CRUD
- [x] 주문서 작성 폼 (6종 배포타입, 학원 정보, 키워드 등)
- [x] 주문서 목록 + 상태 필터
- [x] 배포종류별 학원 특화 프롬프트 (prompt_templates.py)
- [x] Claude API 스트리밍 글 생성 (claude_client.py)
- [x] 미리보기 + HTML 복사

### Phase 3 — 자동 발행
- [x] 네이버 계정 관리 (쿠키 세션)
- [x] Selenium 자동 발행 (naver_publisher.py)
- [x] 발행 결과 URL 저장

### Phase 4 — 대시보드 & 완성도
- [x] 대시보드 (월별 발행 수, 클라이언트별 통계)
- [x] 설정 페이지 (API 키)
- [x] 에러 처리 (API 인증/한도 오류)

### Phase 5 — 배포
- [ ] PyInstaller .exe 빌드
- [ ] README 최종 정리

### Phase 6 — 고도화 (진행 중)
- [x] 네이버 키워드 검색량 조회 (월간 검색량 기반 키워드 추천)
- [ ] 월별 클라이언트 리포트 자동 생성 (PDF/HTML)
- [ ] 이미지 자동 수집 (Unsplash/Pixabay API 연동)
- [ ] 포스팅 일정 캘린더 뷰 (주 3회 자동 스케줄링)
- [ ] 클라이언트별 발행 URL 목록 내보내기 (Excel)
- [ ] 글 품질 자가 검사 (키워드 밀도, 글자 수, 가독성 점수)

---

## 완성 현황

### 완료 (Done)
- [x] 프로젝트 설계 및 문서화
- [x] `config.py` — 설정/상수 (배포종류 6종, 학원종류, 주문상태, 타겟독자)
- [x] `database.py` — SQLite CRUD (clients / naver_accounts / orders / posts)
- [x] `core/prompt_templates.py` — 학원 특화 배포종류별 고퀄리티 프롬프트 (6종)
- [x] `core/claude_client.py` — Claude API 스트리밍 (QThread, prompt caching)
- [x] `core/naver_publisher.py` — Selenium 자동 발행 + 쿠키 저장 스레드
- [x] `ui/widgets.py` — 공용 위젯 (SectionTitle, StatusBadge, StatCard, FieldLabel)
- [x] `ui/dashboard.py` — 대시보드 (통계 카드 6개 + 최근 주문 테이블)
- [x] `ui/client_manager.py` — 학원 클라이언트 CRUD + 다이얼로그
- [x] `ui/account_manager.py` — 네이버 계정 관리 + 쿠키 저장 UI
- [x] `ui/order_form.py` — 주문서 작성 폼 (배포종류 카드 선택, 키워드, 요청사항)
- [x] `ui/order_list.py` — 주문서 목록 + 검색/상태 필터 + 글 생성 버튼
- [x] `ui/post_preview.py` — AI 글 생성 미리보기 + 발행 + HTML 복사
- [x] `ui/settings_page.py` — API 키 설정 (Claude + 네이버 검색광고 API)
- [x] `ui/main_window.py` — 메인 윈도우 (다크 사이드바 + 스택 위젯 네비게이션)
- [x] `core/naver_keyword.py` — 네이버 검색광고 API 클라이언트 (HMAC 서명, KeywordThread)
- [x] `ui/keyword_tool.py` — 키워드 분석 페이지 (검색량/경쟁도 테이블, 추천 표시, DB 저장)
- [x] `assets/style.qss` — 전역 스타일시트 (프리미엄 그린/화이트 테마)
- [x] `main.py` — 앱 엔트리포인트

### 추가 예정 (Planned)
- PyInstaller `.exe` 단독 빌드 (Phase 5)
- 월별 리포트 생성, 이미지 관리, 캘린더 뷰 (Phase 6 나머지)

### 수정/변경 이력
| 날짜 | 내용 |
|------|------|
| 2026-07-12 | 프로젝트 신규 설계 및 Phase 1~4 구현 완료 (학원 대행 특화 전면 재설계) |
| 2026-08-29 | Phase 6 고도화 계획 추가, 문서 업데이트 |
| 2026-08-29 | **[Phase 6-1]** 키워드 분석 탭 구현 — 네이버 검색광고 API 연동, 월간 검색량/경쟁도 조회, DB 기록 저장 |
