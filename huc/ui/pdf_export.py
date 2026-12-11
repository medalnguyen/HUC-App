# -*- coding: utf-8 -*-
"""Xuất bảng ra file PDF có header/footer - dựa theo export_pdf.py.

Header mỗi trang:  [Logo trái]   Dòng 1 / Dòng 2 / Cut off Date   [Logo phải]
Footer: "Page x of y". Hàng tiêu đề bảng lặp lại ở mỗi trang.
Dòng nhóm (System / SubSystem) tô màu + chữ đậm; số căn phải, có dấu phẩy ngăn cách.
Cần: pip install reportlab pillow   (pillow để đọc logo .ico/.png/.jpg)
"""

import os
from datetime import date, datetime
from decimal import Decimal

HEADER_COLOR = "#1F4E78"
GRID_COLOR = "#8EA9C1"
GROUP_COLORS = ["#BDD7EE", "#DDEBF7"]                            # Cấp nhóm 1 (System), cấp nhóm 2 (SubSystem)
MAX_CHARS = 45                                                   # Ô dài hơn -> xuống dòng


_fonts = None


def _fonts_pair():
    """Dùng Arial của Windows nếu có (hiển thị được tiếng Việt), không thì Helvetica."""
    global _fonts
    if _fonts is None:
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        win = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
        reg, bold = os.path.join(win, "arial.ttf"), os.path.join(win, "arialbd.ttf")
        if os.path.exists(reg) and os.path.exists(bold):
            pdfmetrics.registerFont(TTFont("Arial", reg))
            pdfmetrics.registerFont(TTFont("Arial-Bold", bold))
            _fonts = ("Arial", "Arial-Bold")
        else:
            _fonts = ("Helvetica", "Helvetica-Bold")
    return _fonts


def _is_number(v):
    return isinstance(v, (int, float, Decimal)) and not isinstance(v, bool)


def _fmt(v):
    """Giá trị gốc từ SQL -> chữ hiển thị trong PDF."""
    if v is None:
        return ""
    if isinstance(v, (datetime, date)):
        return v.strftime("%d-%b-%Y")
    if isinstance(v, (float, Decimal)):
        return f"{float(v):,.2f}"
    if isinstance(v, int) and not isinstance(v, bool):
        return f"{v:,}"
    return str(v)


def _escape(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _column_widths(columns, texts, avail, fs, font_b, pdfmetrics, mm):
    """Chia độ rộng cột cho vừa khổ giấy (giống bảng HTML):
    - need: rộng mong muốn = dòng chữ dài nhất (tối đa MAX_CHARS ký tự).
    - least: rộng tối thiểu = TỪ dài nhất (để không bị cắt giữa từ), tối đa 30mm.
    Dư chỗ -> giãn theo need; thiếu chỗ -> mỗi cột giữ least rồi chia phần còn lại theo (need - least).
    Tổng least vẫn không vừa -> giảm cỡ chữ (tối thiểu 5pt), cuối cùng mới co đều tất cả.
    """
    pad = 5
    while True:
        width = lambda s: pdfmetrics.stringWidth(s, font_b, fs)  # noqa: E731
        need, least = [], []
        for c, name in enumerate(columns):
            cells = [r[c] for r in texts]
            words = [w for s in cells + [str(name)] for w in s.split()] or [""]
            w_word = min(max(width(w) for w in words), 30 * mm)
            w_line = max([width(s[:MAX_CHARS]) for s in cells] or [0])
            least.append(max(w_word, 6 * mm) + pad)
            need.append(max(w_line, w_word, 6 * mm) + pad)
        total_need, total_least = sum(need), sum(least)
        if total_need <= avail:                                  # Dư chỗ: giãn theo tỉ lệ
            return fs, [w * avail / total_need for w in need]
        if total_least <= avail:                                 # Thiếu chỗ: chia phần dư cho cột cần nhiều
            k = (avail - total_least) / ((total_need - total_least) or 1)
            return fs, [lo + (n - lo) * k for n, lo in zip(need, least)]
        if fs <= 5:                                              # Quá nhiều cột -> co đều
            return fs, [w * avail / total_least for w in least]
        fs -= 0.5


def write_pdf(path, columns, rows, group_levels=None, *, title="", subtitle="",
              logo_left=None, logo_right=None, cut_off=None, landscape_a3=True):
    """Ghi bảng ra file PDF.

    columns     : danh sách tên cột.
    rows        : danh sách dòng (giá trị gốc từ SQL: số, ngày, chuỗi, None...).
    group_levels: (tùy chọn) list cùng độ dài rows: None = dòng chi tiết, 0 = System, 1 = SubSystem...
    title, subtitle: 2 dòng chữ giữa header. cut_off: chuỗi ngày giờ (None = lúc xuất).
    logo_left / logo_right: đường dẫn ảnh (png/jpg/ico); không có file -> bỏ trống.
    """
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A3, A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle

    font, font_b = _fonts_pair()
    page_size = landscape(A3 if landscape_a3 else A4)
    page_w, page_h = page_size
    margin = 10 * mm
    logo_h = 16 * mm
    header_h = logo_h + 8 * mm
    cut_off = cut_off or datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    def draw_logo(c, img_path, x, y_top, align):
        if not img_path or not os.path.exists(img_path):
            return
        try:
            img = ImageReader(img_path)
            iw, ih = img.getSize()
        except Exception:                                        # Ảnh hỏng/định dạng lạ -> bỏ qua logo
            return
        w = logo_h * iw / ih
        left = x if align == "left" else x - w
        c.drawImage(img, left, y_top - logo_h, width=w, height=logo_h, mask="auto", preserveAspectRatio=True)

    def on_page(c, doc):
        c.saveState()
        top = page_h - margin
        draw_logo(c, logo_left, margin, top, "left")
        draw_logo(c, logo_right, page_w - margin, top, "right")
        cx = page_w / 2
        c.setFont(font_b, 14)
        c.drawCentredString(cx, top - 5 * mm, title)
        c.setFont(font_b, 12)
        c.drawCentredString(cx, top - 10.5 * mm, subtitle)
        c.setFont(font, 10)
        c.drawCentredString(cx, top - 15.5 * mm, f"Cut off Date: {cut_off}")
        c.setStrokeColor(colors.HexColor(HEADER_COLOR))
        c.setLineWidth(1)
        c.line(margin, top - header_h + 2 * mm, page_w - margin, top - header_h + 2 * mm)
        c.restoreState()

    class NumberedCanvas(rl_canvas.Canvas):
        """Canvas 2 lượt để in 'Page x of y' ở footer."""
        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            self._saved = []

        def showPage(self):
            self._saved.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            total = len(self._saved)
            for state in self._saved:
                self.__dict__.update(state)
                self.setFont(font, 8)
                self.drawRightString(self._pagesize[0] - margin, 7 * mm, f"Page {self._pageNumber} of {total}")
                super().showPage()
            super().save()

    doc = SimpleDocTemplate(path, pagesize=page_size,
                            leftMargin=margin, rightMargin=margin,
                            topMargin=margin + header_h, bottomMargin=margin + 3 * mm,
                            title=" - ".join(t for t in (title, subtitle) if t))

    ncols = len(columns)
    texts = [[_fmt(v) for v in row] for row in rows]
    avail = page_w - 2 * margin
    fs, col_w = _column_widths(columns, texts, avail, 7 if landscape_a3 else 6, font_b, pdfmetrics, mm)

    # --- Kiểu chữ trong ô ---
    st_head = ParagraphStyle("h", fontName=font_b, fontSize=fs, leading=fs + 2, textColor=colors.white, alignment=1)
    st_cell = ParagraphStyle("c", fontName=font, fontSize=fs, leading=fs + 2)
    st_bold = ParagraphStyle("b", parent=st_cell, fontName=font_b)
    st_num = ParagraphStyle("n", parent=st_cell, alignment=2)
    st_numb = ParagraphStyle("nb", parent=st_num, fontName=font_b)

    data = [[Paragraph(_escape(str(c)), st_head) for c in columns]]
    for row, txt_row in zip(rows, texts):
        k = len(data) - 1
        bold = bool(group_levels) and group_levels[k] is not None
        cells = []
        for v, txt in zip(row, txt_row):
            if _is_number(v):
                style = st_numb if bold else st_num
            else:
                style = st_bold if bold else st_cell
            cells.append(Paragraph(_escape(txt), style))
        data.append(cells)

    tbl = Table(data, colWidths=col_w, repeatRows=1)             # repeatRows: lặp hàng tiêu đề mỗi trang
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(HEADER_COLOR)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor(GRID_COLOR)),
        ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 2),
    ]
    for i, lv in enumerate(group_levels or [], start=1):
        if lv is not None:
            colour = GROUP_COLORS[min(lv, len(GROUP_COLORS) - 1)]
            style.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor(colour)))
    tbl.setStyle(TableStyle(style))

    doc.build([tbl], onFirstPage=on_page, onLaterPages=on_page, canvasmaker=NumberedCanvas)
