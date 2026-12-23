"""点表写出：Excel (.xlsx) 与 CSV。"""

from __future__ import annotations

import csv
from pathlib import Path

from .models import COLUMNS, Tag


def write_csv(tags: list[Tag], path: str | Path) -> Path:
    path = Path(path)
    # utf-8-sig 带 BOM，Excel/WPS 直接打开中文不乱码
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(COLUMNS)
        writer.writerows(tag.as_row() for tag in tags)
    return path


def write_xlsx(tags: list[Tag], path: str | Path) -> Path:
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font
        from openpyxl.utils import get_column_letter
    except ImportError as e:
        raise RuntimeError("导出 Excel 需要 openpyxl：pip install openpyxl"
                           "（或改导 .csv）") from e
    path = Path(path)
    wb = Workbook()
    ws = wb.active
    ws.title = "变量点表"
    ws.append(COLUMNS)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for tag in tags:
        ws.append(tag.as_row())
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    widths = [28, 12, 20, 18, 14, 36, 12, 36]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    wb.save(path)
    return path


def write_tags(tags: list[Tag], path: str | Path) -> Path:
    suffix = Path(path).suffix.lower()
    if suffix == ".csv":
        return write_csv(tags, path)
    if suffix in (".xlsx", ".xlsm"):
        return write_xlsx(tags, path)
    raise ValueError(f"不支持的输出格式: {suffix}（用 .xlsx 或 .csv）")
