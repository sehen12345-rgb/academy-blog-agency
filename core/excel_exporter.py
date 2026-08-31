"""
core/excel_exporter.py
클라이언트별 발행 URL 목록 엑셀 내보내기 (openpyxl).
"""

from datetime import datetime
from pathlib import Path

import openpyxl
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side, GradientFill
)
from openpyxl.utils import get_column_letter


# 색상 상수
COLOR_NAVY       = "1A1F2E"
COLOR_GREEN      = "03C75A"
COLOR_DARK_GREEN = "029A45"
COLOR_LIGHT_BG   = "F5F7FA"
COLOR_HEADER_TXT = "FFFFFF"
COLOR_BORDER     = "E0E4EC"
COLOR_ALT_ROW    = "F0FFF7"


def _thin_border():
    thin = Side(style="thin", color=COLOR_BORDER)
    return Border(left=thin, right=thin, top=thin, bottom=thin)


def export_published_urls(orders: list[dict], output_path: str) -> str:
    """
    발행 완료 주문서 목록을 클라이언트별 시트로 엑셀 내보내기.

    orders: get_all_orders() 반환값 (published 필터 가능)
    output_path: 저장 경로 (.xlsx)
    """
    wb = openpyxl.Workbook()
    wb.remove(wb.active)  # 기본 시트 제거

    # ── 전체 요약 시트 ─────────────────────────────────────────────
    ws_all = wb.create_sheet("전체 목록")
    _write_all_sheet(ws_all, orders)

    # ── 클라이언트별 시트 ─────────────────────────────────────────
    client_map: dict[str, list[dict]] = {}
    for o in orders:
        name = (o.get("academy_name") or "미지정")[:28]  # 시트명 최대 31자
        client_map.setdefault(name, []).append(o)

    for academy_name, client_orders in sorted(client_map.items()):
        safe_name = academy_name[:28]
        ws = wb.create_sheet(safe_name)
        _write_client_sheet(ws, academy_name, client_orders)

    wb.save(output_path)
    return output_path


def _header_style(ws, row: int, cols: list[str], titles: list[str]):
    """헤더 행 스타일 적용."""
    for col_letter, title in zip(cols, titles):
        cell = ws[f"{col_letter}{row}"]
        cell.value = title
        cell.font      = Font(bold=True, color=COLOR_HEADER_TXT, size=10)
        cell.fill      = PatternFill("solid", fgColor=COLOR_NAVY)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border    = _thin_border()


def _write_all_sheet(ws, orders: list[dict]):
    ws.title = "전체 목록"

    # 제목
    ws.merge_cells("A1:H1")
    title_cell = ws["A1"]
    title_cell.value = f"학원 블로그 대행 — 발행 URL 목록  ({datetime.now().strftime('%Y.%m.%d')})"
    title_cell.font      = Font(bold=True, size=14, color=COLOR_NAVY)
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    title_cell.fill      = PatternFill("solid", fgColor="E8FFF2")
    ws.row_dimensions[1].height = 30

    # 헤더
    cols   = list("ABCDEFGH")
    titles = ["학원명", "캠페인명", "배포 종류", "메인 키워드", "마감일", "상태", "발행 URL", "생성일"]
    _header_style(ws, 2, cols, titles)
    ws.row_dimensions[2].height = 22

    # 데이터
    status_map = {
        "pending": "대기", "generating": "생성중",
        "generated": "생성완료", "published": "발행완료", "failed": "실패",
    }
    for i, o in enumerate(orders):
        row = i + 3
        data = [
            o.get("academy_name") or "",
            o.get("campaign_name") or "",
            o.get("post_type") or "",
            o.get("primary_keyword") or "",
            (o.get("deadline") or "")[:10],
            status_map.get(o.get("status", ""), ""),
            o.get("published_url") or "",
            (o.get("created_at") or "")[:10],
        ]
        for col_idx, value in enumerate(data):
            cell = ws[f"{cols[col_idx]}{row}"]
            cell.value     = value
            cell.font      = Font(size=9)
            cell.alignment = Alignment(vertical="center", wrap_text=(col_idx == 6))
            cell.border    = _thin_border()
            if i % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=COLOR_LIGHT_BG)
        ws.row_dimensions[row].height = 18

    # 열 너비
    widths = [20, 25, 16, 18, 12, 10, 50, 12]
    for col_letter, width in zip(cols, widths):
        ws.column_dimensions[col_letter].width = width


def _write_client_sheet(ws, academy_name: str, orders: list[dict]):
    """클라이언트별 상세 시트."""

    # 타이틀
    ws.merge_cells("A1:F1")
    title_cell = ws["A1"]
    title_cell.value = f"{academy_name} — 발행 현황"
    title_cell.font      = Font(bold=True, size=13, color=COLOR_HEADER_TXT)
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    title_cell.fill      = PatternFill("solid", fgColor=COLOR_NAVY)
    ws.row_dimensions[1].height = 28

    # 통계 요약
    total    = len(orders)
    published = sum(1 for o in orders if o.get("status") == "published")

    ws.merge_cells("A2:C2")
    ws["A2"].value = f"전체: {total}건  /  발행완료: {published}건  /  기간: {datetime.now().strftime('%Y.%m')}"
    ws["A2"].font      = Font(size=10, color=COLOR_NAVY)
    ws["A2"].alignment = Alignment(horizontal="left", vertical="center")
    ws["A2"].fill      = PatternFill("solid", fgColor="E8FFF2")
    ws.row_dimensions[2].height = 20

    # 헤더
    cols   = list("ABCDEF")
    titles = ["캠페인명", "배포 종류", "메인 키워드", "상태", "발행 URL", "발행일"]
    _header_style(ws, 3, cols, titles)
    ws.row_dimensions[3].height = 22

    # 데이터
    status_map = {
        "pending": "대기", "generating": "생성중",
        "generated": "생성완료", "published": "발행완료", "failed": "실패",
    }
    for i, o in enumerate(orders):
        row = i + 4
        data = [
            o.get("campaign_name") or "",
            o.get("post_type") or "",
            o.get("primary_keyword") or "",
            status_map.get(o.get("status", ""), ""),
            o.get("published_url") or "",
            (o.get("created_at") or "")[:10],
        ]
        for col_idx, value in enumerate(data):
            cell = ws[f"{cols[col_idx]}{row}"]
            cell.value     = value
            cell.font      = Font(size=9, color=(COLOR_DARK_GREEN if col_idx == 3 and value == "발행완료" else "000000"))
            cell.alignment = Alignment(vertical="center", wrap_text=(col_idx == 4))
            cell.border    = _thin_border()
            if i % 2 == 1:
                cell.fill = PatternFill("solid", fgColor=COLOR_ALT_ROW)
        ws.row_dimensions[row].height = 18

    # 열 너비
    widths = [28, 16, 20, 10, 50, 12]
    for col_letter, width in zip(cols, widths):
        ws.column_dimensions[col_letter].width = width
