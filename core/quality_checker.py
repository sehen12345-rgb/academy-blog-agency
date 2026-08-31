"""
core/quality_checker.py
생성된 블로그 글의 품질 자가 검사.
"""

import re
from dataclasses import dataclass, field


@dataclass
class QualityReport:
    char_count:       int   = 0
    keyword_count:    int   = 0
    keyword_density:  float = 0.0   # 퍼센트
    sentence_count:   int   = 0
    avg_sentence_len: float = 0.0
    paragraph_count:  int   = 0
    emoji_count:      int   = 0
    score:            int   = 0     # 0~100
    issues:           list[str] = field(default_factory=list)
    tips:             list[str] = field(default_factory=list)

    @property
    def grade(self) -> str:
        if self.score >= 85:
            return "A"
        if self.score >= 70:
            return "B"
        if self.score >= 55:
            return "C"
        return "D"

    @property
    def grade_color(self) -> str:
        return {"A": "#03C75A", "B": "#4A90D9", "C": "#F5A623", "D": "#D0021B"}[self.grade]


def analyze(text: str, primary_keyword: str = "", secondary_keywords: str = "") -> QualityReport:
    r = QualityReport()

    # ── 기본 통계 ─────────────────────────────────────────────────
    r.char_count = len(text.replace(" ", "").replace("\n", ""))

    # 문단 수 (빈 줄 기준)
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    r.paragraph_count = len(paragraphs)

    # 문장 수 (한국어 종결어미 기준)
    sentences = re.split(r"[.!?。]\s*", text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 5]
    r.sentence_count = len(sentences)
    r.avg_sentence_len = (
        sum(len(s.replace(" ", "")) for s in sentences) / len(sentences)
        if sentences else 0
    )

    # 이모지 수
    emoji_pattern = re.compile(
        "[\U00010000-\U0010ffff"
        "\U0001F600-\U0001F64F"
        "\U0001F300-\U0001F5FF"
        "\U0001F680-\U0001F6FF"
        "\U0001F1E0-\U0001F1FF"
        "]+",
        flags=re.UNICODE,
    )
    r.emoji_count = len(emoji_pattern.findall(text))

    # 메인 키워드 밀도
    if primary_keyword and r.char_count > 0:
        kw_occurrences = len(re.findall(re.escape(primary_keyword), text))
        r.keyword_count   = kw_occurrences
        r.keyword_density = (len(primary_keyword) * kw_occurrences) / r.char_count * 100

    # ── 점수 계산 (100점 만점) ─────────────────────────────────────
    score = 100

    # 글자 수 (최소 1500자, 최적 2000~3000자)
    if r.char_count < 800:
        score -= 30
        r.issues.append(f"글자 수 부족 ({r.char_count:,}자 / 최소 1,500자)")
        r.tips.append("글자 수를 최소 1,500자 이상으로 늘리세요.")
    elif r.char_count < 1500:
        score -= 15
        r.issues.append(f"글자 수 약간 부족 ({r.char_count:,}자 / 권장 1,500자+)")
        r.tips.append(f"현재 {r.char_count:,}자입니다. 300자 정도 더 추가하세요.")
    elif r.char_count > 4000:
        score -= 5
        r.tips.append("글이 다소 깁니다. 핵심 내용만 남기면 가독성이 높아집니다.")

    # 키워드 밀도 (권장 1~3%)
    if primary_keyword:
        if r.keyword_density < 0.5:
            score -= 15
            r.issues.append(f"키워드 밀도 낮음 ({r.keyword_density:.1f}% / 권장 1~3%)")
            r.tips.append(f"메인 키워드 '{primary_keyword}'를 본문에 더 자연스럽게 넣으세요.")
        elif r.keyword_density > 5:
            score -= 10
            r.issues.append(f"키워드 과다 ({r.keyword_density:.1f}%) — 스팸 감지 위험")
            r.tips.append(f"키워드를 너무 반복하면 검색엔진에서 불이익을 받을 수 있습니다.")

    # 문단 수 (권장 5~12개)
    if r.paragraph_count < 3:
        score -= 10
        r.issues.append(f"문단 수 부족 ({r.paragraph_count}개 / 권장 5개+)")
        r.tips.append("문단을 더 세분화하면 가독성이 높아집니다.")
    elif r.paragraph_count > 15:
        score -= 3
        r.tips.append("문단이 많습니다. 비슷한 내용은 합쳐보세요.")

    # 평균 문장 길이 (권장 20~50자)
    if r.avg_sentence_len > 80:
        score -= 8
        r.issues.append(f"평균 문장이 너무 깁니다 ({r.avg_sentence_len:.0f}자)")
        r.tips.append("긴 문장을 2~3개로 나누면 읽기 편해집니다.")

    # 이모지 (0~3개 권장)
    if r.emoji_count > 5:
        score -= 5
        r.issues.append(f"이모지 과다 ({r.emoji_count}개 / 권장 3개 이하)")
        r.tips.append("이모지를 줄이면 더 신뢰감 있어 보입니다.")

    # AI 티 표현 체크
    ai_phrases = ["~해드립니다", "도움이 되셨나요", "궁금한 점이 있으시면", "마치며", "글을 마치겠습니다"]
    found_ai = [p for p in ai_phrases if p in text]
    if found_ai:
        score -= 8
        r.issues.append(f"AI 티 표현 감지: {', '.join(found_ai)}")
        r.tips.append("AI 특유의 표현을 자연스러운 문장으로 바꾸세요.")

    # 서브키워드 포함 여부
    if secondary_keywords:
        sub_kws = [k.strip() for k in secondary_keywords.split(",") if k.strip()]
        missing = [k for k in sub_kws if k not in text]
        if missing:
            score -= min(5, len(missing) * 2)
            r.tips.append(f"서브 키워드 미포함: {', '.join(missing[:3])}")

    r.score = max(0, min(100, score))

    if not r.issues:
        r.tips.append("전반적으로 잘 작성됐습니다! 발행 전 한 번 더 읽어보세요.")

    return r
