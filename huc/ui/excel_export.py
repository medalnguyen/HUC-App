# -*- coding: utf-8 -*-
"""Xuất dữ liệu ra file Excel (.xlsx) có định dạng - dựa theo export_cs_status.py.

- Hàng tiêu đề: nền xanh đậm, chữ trắng đậm, căn giữa, xuống dòng.
- Dòng nhóm (System / SubSystem): tô màu + chữ đậm theo cấp.
- DECIMAL -> số thực (Excel tính toán được), ngày -> định dạng dd-mmm-yyyy.
- Độ rộng cột theo nội dung (tối đa 60), cố định hàng tiêu đề, bật AutoFilter.
Cần: pip install openpyxl
"""

import re
from datetime import date, datetime
from decimal import Decimal

HEADER_FILL = "1F4E78"
GROUP_FILLS = ["BDD7EE", "DDEBF7"]                               # Cấp nhóm 1 (System), cấp nhóm 2 (SubSystem)
DATE_FORMAT = "dd-mmm-yyyy"
MAX_COL_WIDTH = 60


def _excel_value(v):
    """Đổi giá trị từ SQL Server sang kiểu Excel hiểu được."""
    if isinstance(v, Decimal):
        return float(v)
    return v


def safe_sheet_name(name):
    """Tên sheet Excel: tối đa 31 ký tự, không chứa : \\ / ? * [ ]."""
    return re.sub(r"[:\\/?*\[\]]", "_", str(name or "Data"))[:31] or "Data"


def write_excel(path, columns, rows, group_levels=None, sheet_name="Data"):
    """Ghi bảng ra file .xlsx.

    columns     : danh sách tên cột.
    rows        : danh sách dòng (giá trị gốc từ SQL: số, ngày, chuỗi, None...).
    group_levels: (tùy chọn) list cùng độ dài rows: None = dòng chi tiết,
                  0 = nhóm cấp 1 (System), 1 = nhóm cấp 2 (SubSystem)...
    """
    from openpyxl import Workbook                                # Import ở đây: thiếu openpyxl thì chỉ chức năng này lỗi
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = safe_sheet_name(sheet_name)
    ncols = len(columns)

    ws.append([str(c) for c in columns])
    header_fill = PatternFill("solid", fgColor=HEADER_FILL)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    group_fills = [PatternFill("solid", fgColor=c) for c in GROUP_FILLS]
    bold = Font(bold=True)
    widths = [len(str(c)) for c in columns]

    for k, row in enumerate(rows):
        values = [_excel_value(v) for v in row]
        ws.append(values)
        r = ws.max_row
        level = group_levels[k] if group_levels else None
        for c, v in enumerate(values, start=1):
            cell = ws.cell(r, c)
            if isinstance(v, (datetime, date)):
                cell.number_format = DATE_FORMAT
                widths[c - 1] = max(widths[c - 1], 11)
            elif v is not None:
                widths[c - 1] = max(widths[c - 1], len(str(v)))
            if level is not None:
                cell.fill = group_fills[min(level, len(group_fills) - 1)]
                cell.font = bold

    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = min(w + 2, MAX_COL_WIDTH)
    ws.freeze_panes = "A2"
    if ncols:
        ws.auto_filter.ref = f"A1:{get_column_letter(ncols)}{max(ws.max_row, 1)}"
    wb.save(path)
