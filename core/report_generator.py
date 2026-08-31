"""
core/report_generator.py
ReportLab 기반 월별 클라이언트 리포트 PDF 생성.
"""

import os
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether,
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# ── 한글 폰트 등록 ────────────────────────────────────────────────

_FONT_REGISTERED = False

def _register_korean_font():
    global _FONT_REGISTERED
    if _FONT_REGISTERED:
        return

    # Windows 시스템 폰트 경로 우선순위
    candidates = [
        r"C:\Windows\Fonts\malgun.ttf",          # Malgun Gothic 일반
        r"C:\Windows\Fonts\malgunbd.ttf",         # Malgun Gothic Bold
        r"C:\Windows\Fonts\NanumGothic.ttf",
        r"C:\Windows\Fonts\gulim.ttc",
    ]

    font_path = None
    for c in candidates:
        if Path(c).exists():
            font_path = c
            break

    if font_path:
        try:
            pdfmetrics.registerFont(TTFont("Korean", font_path))
            # Bold 폰트 등록 시도
            bold_candidates = [
                r"C:\Windows\Fonts\malgunbd.ttf",
                font_path,
            ]
            for bp in bold_candidates:
                if Path(bp).exists():
                    pdfmetrics.registerFont(TTFont("Korean-Bold", bp))
                    break
        except Exception:
            pass
        _FONT_REGISTERED = True
    else:
        # 폰트 없으면 기본 폰트 사용 (한글 깨질 수 있음)
        _FONT_REGISTERED = True


def _font(bold: bool = False) -> str:
    _register_korean_font()
    if _FONT_REGISTERED:
        return "Korean-Bold" if bold else "Korean"
    return "Helvetica-Bold" if bold else "Helvetica"


# ── 색상 상수 ─────────────────────────────────────────────────────

GREEN      = colors.HexColor("#03C75A")
DARK_GREEN = colors.HexColor("#029A45")
NAVY       = colors.HexColor("#1A1F2E")
GRAY_BG    = colors.HexColor("#F5F7FA")
GRAY_LINE  = colors.HexColor("#E0E4EC")
GRAY_TEXT  = colors.HexColor("#666666")
WHITE      = colors.white
BLACK      = colors.HexColor("#1A1A1A")


# ── 스타일 ────────────────────────────────────────────────────────

def _styles():
    _register_korean_font()
    fn  = _font(False)
    fnb = _font(True)

    return {
        "title": ParagraphStyle(
            "title", fontName=fnb, fontSize=20, textColor=NAVY,
            spaceAfter=2*mm, leading=24,
        ),
        "subtitle": ParagraphStyle(
            "subtitle", fontName=fn, fontSize=11, textColor=GRAY_TEXT,
            spaceAfter=6*mm,
        ),
        "section": ParagraphStyle(
            "section", fontName=fnb, fontSize=13, textColor=NAVY,
            spaceBefore=5*mm, spaceAfter=3*mm, leading=18,
        ),
        "client_title": ParagraphStyle(
            "client_title", fontName=fnb, fontSize=12, textColor=WHITE,
            leading=16,
        ),
        "body": ParagraphStyle(
            "body", fontName=fn, fontSize=9, textColor=BLACK,
            leading=14, spaceAfter=1*mm,
        ),
        "small": ParagraphStyle(
            "small", fontName=fn, fontSize=8, textColor=GRAY_TEXT,
            leading=12,
        ),
        "url": ParagraphStyle(
            "url", fontName=fn, fontSize=8, textColor=colors.HexColor("#0066CC"),
            leading=12,
        ),
        "summary_val": ParagraphStyle(
            "summary_val", fontName=fnb, fontSize=22, textColor=GREEN,
            alignment=1, leading=26,
        ),
        "summary_lbl": ParagraphStyle(
            "summary_lbl", fontName=fn, fontSize=9, textColor=GRAY_TEXT,
            alignment=1, leading=12,
        ),
    }


# ── 공통 테이블 스타일 ────────────────────────────────────────────

def _table_header_style():
    return TableStyle([
        ("BACKGROUND",  (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR",   (0, 0), (-1, 0), WHITE),
        ("FONTNAME",    (0, 0), (-1, 0), _font(True)),
        ("FONTSIZE",    (0, 0), (-1, 0), 9),
        ("FONTNAME",    (0, 1), (-1, -1), _font(False)),
        ("FONTSIZE",    (0, 1), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, GRAY_BG]),
        ("GRID",        (0, 0), (-1, -1), 0.3, GRAY_LINE),
        ("VALIGN",      (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",  (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING",  (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ])


# ── 메인 생성 함수 ────────────────────────────────────────────────

def generate_monthly_report(
    report_data: dict,
    output_path: str,
    year: int,
    month: int,
) -> str:
    """
    report_data 구조:
      {
        "summary": {"total_published": int, "total_clients": int, "total_orders": int},
        "clients": [
          {
            "academy_name": str, "academy_type": str, "location": str,
            "contact": str,
            "published_count": int,
            "post_type_stats": {"체험단 포스팅": 2, ...},
            "posts": [
              {"campaign_name": str, "post_type": str, "primary_keyword": str,
               "published_url": str, "published_at": str}
            ]
          }
        ]
      }
    """
    _register_korean_font()
    st = _styles()
    fn  = _font(False)
    fnb = _font(True)

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=15*mm, rightMargin=15*mm,
        topMargin=15*mm, bottomMargin=15*mm,
    )

    story = []
    W = A4[0] - 30*mm  # 사용 가능한 너비

    # ── 헤더 ─────────────────────────────────────────────────────
    story.append(Paragraph("학원 블로그 대행 관리 시스템", st["title"]))
    story.append(Paragraph(
        f"월별 발행 리포트  |  {year}년 {month}월  |  생성일: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        st["subtitle"]
    ))
    story.append(HRFlowable(width="100%", thickness=1.5, color=GREEN, spaceAfter=5*mm))

    # ── 요약 통계 카드 ────────────────────────────────────────────
    summary = report_data.get("summary", {})
    card_data = [
        [
            Paragraph(str(summary.get("total_published", 0)), st["summary_val"]),
            Paragraph(str(summary.get("total_clients",   0)), st["summary_val"]),
            Paragraph(str(summary.get("total_orders",    0)), st["summary_val"]),
        ],
        [
            Paragraph("발행 완료", st["summary_lbl"]),
            Paragraph("클라이언트",  st["summary_lbl"]),
            Paragraph("전체 주문",   st["summary_lbl"]),
        ],
    ]
    card_table = Table(card_data, colWidths=[W/3]*3, rowHeights=[14*mm, 8*mm])
    card_table.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, -1), GRAY_BG),
        ("BOX",          (0, 0), (-1, -1), 0.5, GRAY_LINE),
        ("LINEAFTER",    (0, 0), (1, -1),  0.5, GRAY_LINE),
        ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",   (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 4),
    ]))
    story.append(card_table)
    story.append(Spacer(1, 8*mm))

    # ── 클라이언트별 섹션 ─────────────────────────────────────────
    clients = report_data.get("clients", [])
    if not clients:
        story.append(Paragraph(f"{year}년 {month}월에 발행된 포스팅이 없습니다.", st["body"]))
    else:
        story.append(Paragraph("클라이언트별 발행 현황", st["section"]))
        story.append(HRFlowable(width="100%", thickness=0.5, color=GRAY_LINE, spaceAfter=3*mm))

        for cl in clients:
            block = []

            # 클라이언트 헤더 바
            header_text = (
                f"{cl['academy_name']}  "
                f"<font size='9' color='#AAFFCC'>{cl.get('academy_type','')}</font>"
            )
            header_table = Table(
                [[Paragraph(header_text, st["client_title"])]],
                colWidths=[W],
            )
            header_table.setStyle(TableStyle([
                ("BACKGROUND",   (0, 0), (-1, -1), NAVY),
                ("TOPPADDING",   (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING",(0, 0), (-1, -1), 6),
                ("LEFTPADDING",  (0, 0), (-1, -1), 8),
            ]))
            block.append(header_table)
            block.append(Spacer(1, 1*mm))

            # 기본 정보
            info_parts = []
            if cl.get("location"):
                info_parts.append(f"지역: {cl['location']}")
            if cl.get("contact"):
                info_parts.append(f"연락처: {cl['contact']}")
            info_parts.append(f"발행 건수: {cl.get('published_count', 0)}건")
            block.append(Paragraph("  |  ".join(info_parts), st["small"]))
            block.append(Spacer(1, 2*mm))

            # 배포 종류별 통계 테이블
            type_stats = cl.get("post_type_stats", {})
            if type_stats:
                type_rows = [["배포 종류", "건수"]]
                for pt, cnt in sorted(type_stats.items(), key=lambda x: -x[1]):
                    type_rows.append([pt, str(cnt)])
                type_table = Table(
                    type_rows,
                    colWidths=[W * 0.7, W * 0.3],
                )
                type_table.setStyle(_table_header_style())
                block.append(type_table)
                block.append(Spacer(1, 3*mm))

            # 발행 URL 목록
            posts = cl.get("posts", [])
            if posts:
                url_rows = [["캠페인명", "배포 종류", "메인 키워드", "발행 URL", "발행일"]]
                for p in posts:
                    url_rows.append([
                        p.get("campaign_name", "")[:20],
                        p.get("post_type", ""),
                        p.get("primary_keyword", ""),
                        Paragraph(p.get("published_url", "-"), st["url"]),
                        p.get("published_at", "")[:10] if p.get("published_at") else "-",
                    ])
                url_table = Table(
                    url_rows,
                    colWidths=[W*0.18, W*0.16, W*0.15, W*0.36, W*0.15],
                )
                url_table.setStyle(_table_header_style())
                block.append(url_table)

            block.append(Spacer(1, 6*mm))
            story.append(KeepTogether(block))

    # ── 푸터 ─────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=0.5, color=GRAY_LINE, spaceBefore=5*mm))
    story.append(Paragraph(
        f"본 리포트는 학원 블로그 대행 관리 시스템에서 자동 생성되었습니다.  "
        f"생성일시: {datetime.now().strftime('%Y년 %m월 %d일 %H:%M')}",
        st["small"]
    ))

    doc.build(story)
    return output_path
