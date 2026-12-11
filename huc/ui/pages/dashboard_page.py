# -*- coding: utf-8 -*-
"""Trang 2: Dashboard - tổng quan tiến độ bàn giao.

Bố cục (theo bản thiết kế trên canvas):

    ┌ Tiêu đề ─────────────────────────────────────── [Số liệu minh họa] ┐
    │ [Overall ITR] [CSSC] [RFC] [FTP] [SHC]      <- 5 thẻ KPI, mỗi thẻ 1 màu
    │ ┌ CC-ITR theo Discipline ┐ ┌ PC-ITR theo Discipline ┐  <- thanh ngang
    │ └────────────────────────┘ └────────────────────────┘
    │ ┌ S-curve Overall ITR ───┐ ┌ Punch List Open/Total ─┐
    │ │ (kế hoạch / thực tế)   │ │ ...                    │
    │ └────────────────────────┘ │ [Category][Discipline] │  <- 2 sheet ở dưới
    │                            └────────────────────────┘
    └─────────────────────────────────────────────────────────────────────┘

Các biểu đồ tự vẽ bằng wx.GraphicsContext -> KHÔNG cần cài thêm matplotlib.

Nguồn dữ liệu: 5 bảng/view SQL Server (xem huc/ui/dashboard_data.py):
    Plan, vw_CS_status, PLDetails, FTP_status, vw_CertificationReport.
Nút "Làm mới" đọc lại SQL. Không kết nối được -> hiện DASHBOARD_SAMPLE kèm nhãn cảnh báo.
"""

from datetime import datetime

import wx

from huc import db
from huc.config import (APP_TITLE, COLOR_BODY, DASH_COLORS, DASH_CC_COLOR, DASH_PC_COLOR,
                        DASH_PUNCH_COLOR, DASH_PLAN_COLOR, DASH_ACTUAL_COLOR, DASH_TODAY_COLOR,
                        DASH_TRACK_COLOR, DASH_TEXT_COLOR, DASH_SUBTEXT_COLOR, DASHBOARD_SAMPLE)
from huc.ui.dashboard_data import build_dashboard
from huc.logger import log

CARD_BG = wx.WHITE


def percent(done, total):
    """Phần trăm nguyên, tránh chia cho 0."""
    return round(100 * done / total) if total else 0


def make_font(size, bold=False):
    return wx.Font(size, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL,
                   wx.FONTWEIGHT_BOLD if bold else wx.FONTWEIGHT_NORMAL)


def draw_empty(gc, w, h, text="Chưa có dữ liệu"):
    """Chữ xám ở giữa khung khi biểu đồ không có dữ liệu."""
    gc.SetFont(make_font(9), wx.Colour(DASH_SUBTEXT_COLOR))
    tw, th = gc.GetTextExtent(text)
    gc.DrawText(text, (w - tw) / 2, (h - th) / 2)


# ---------------------------------------------------------------------------
# Các khối vẽ tay (custom-draw)
# ---------------------------------------------------------------------------
class _Canvas(wx.Panel):
    """Panel nền trắng, vẽ lại toàn bộ khi đổi kích thước, không nhấp nháy."""

    def __init__(self, parent, min_size=(-1, 120)):
        super().__init__(parent, style=wx.FULL_REPAINT_ON_RESIZE)
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)               # Tự vẽ nền -> dùng được AutoBufferedPaintDC
        self.SetBackgroundColour(CARD_BG)
        self.SetMinSize(min_size)
        self.Bind(wx.EVT_PAINT, self._on_paint)

    def _on_paint(self, event):
        dc = wx.AutoBufferedPaintDC(self)                        # Vẽ vào bộ đệm -> không nhấp nháy
        dc.SetBackground(wx.Brush(self.GetBackgroundColour()))
        dc.Clear()
        gc = wx.GraphicsContext.Create(dc)                       # Vẽ mịn (khử răng cưa), bo góc
        w, h = self.GetClientSize()
        if w > 20 and h > 20:
            self.draw(gc, w, h)

    def draw(self, gc, w, h):
        raise NotImplementedError


class ProgressLine(_Canvas):
    """Thanh tiến độ mỏng có màu (wx.Gauge trên Windows không đổi màu được)."""

    def __init__(self, parent, colour):
        super().__init__(parent, min_size=(-1, 8))
        self.colour = wx.Colour(colour)
        self.frac = 0.0

    def set_fraction(self, frac):
        self.frac = max(0.0, min(1.0, frac))
        self.Refresh()

    def draw(self, gc, w, h):
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(wx.Brush(DASH_TRACK_COLOR))
        gc.DrawRoundedRectangle(0, 0, w, h, h / 2)
        if self.frac > 0:
            gc.SetBrush(wx.Brush(self.colour))
            gc.DrawRoundedRectangle(0, 0, max(w * self.frac, h), h, h / 2)


class HBarChart(_Canvas):
    """Biểu đồ cột nằm ngang: Tên | thanh | "giá trị / tổng · %"."""

    def __init__(self, parent, colour, label_w=96, value_w=130, suffix="%"):
        super().__init__(parent, min_size=(-1, 140))
        self.colour = wx.Colour(colour)
        self.label_w, self.value_w = label_w, value_w
        self.suffix = suffix                                     # "%" = hiện phần trăm; chuỗi khác = ghi sau số
        self.rows = []                                           # [(tên, giá trị, tổng), ...]

    def set_rows(self, rows):
        self.rows = list(rows)
        self.Refresh()

    def draw(self, gc, w, h):
        if not self.rows:
            draw_empty(gc, w, h)
            return
        row_h = min(36, h / len(self.rows))
        bar_h = max(8, min(16, row_h * 0.45))
        x0 = self.label_w
        track_w = max(w - self.label_w - self.value_w - 10, 10)
        bold, normal = make_font(9, True), make_font(9)
        gc.SetPen(wx.TRANSPARENT_PEN)
        for i, (name, value, total) in enumerate(self.rows):
            cy = i * row_h + row_h / 2
            gc.SetFont(bold, wx.Colour(DASH_TEXT_COLOR))
            tw, th = gc.GetTextExtent(str(name))
            gc.DrawText(str(name), 0, cy - th / 2)

            gc.SetBrush(wx.Brush(DASH_TRACK_COLOR))
            gc.DrawRoundedRectangle(x0, cy - bar_h / 2, track_w, bar_h, bar_h / 2)
            frac = value / total if total else 0
            if frac > 0:
                gc.SetBrush(wx.Brush(self.colour))
                gc.DrawRoundedRectangle(x0, cy - bar_h / 2, max(track_w * frac, bar_h), bar_h, bar_h / 2)

            if self.suffix == "%":
                text = f"{value:,} / {total:,} · {percent(value, total)}%"
            else:
                text = f"{value:,} / {total:,} {self.suffix}"
            gc.SetFont(normal, wx.Colour(DASH_TEXT_COLOR))
            tw, th = gc.GetTextExtent(text)
            gc.DrawText(text, w - tw, cy - th / 2)               # Canh phải


class SCurveChart(_Canvas):
    """S-curve: đường kế hoạch (nét đứt) và thực tế (nét liền), trục Y 0-100%."""

    def __init__(self, parent):
        super().__init__(parent, min_size=(-1, 200))
        self.labels, self.plan, self.actual = [], [], []

    def set_series(self, labels, plan, actual):
        self.labels, self.plan, self.actual = list(labels), list(plan), list(actual)
        self.Refresh()

    def draw(self, gc, w, h):
        n = len(self.labels)
        if n < 2:
            draw_empty(gc, w, h)
            return
        left, right, top, bottom = 44, 12, 30, 24                # Lề cho nhãn trục + chú thích
        pw, ph = w - left - right, h - top - bottom
        if pw < 20 or ph < 20:
            return
        x_of = lambda i: left + pw * i / (n - 1)
        y_of = lambda v: top + ph * (1 - v / 100)
        small = make_font(8)

        # Lưới ngang + nhãn %
        for v in (0, 25, 50, 75, 100):
            y = y_of(v)
            gc.SetPen(wx.Pen(DASH_PLAN_COLOR if v == 0 else DASH_TRACK_COLOR, 1))
            gc.StrokeLine(left, y, left + pw, y)
            gc.SetFont(small, wx.Colour(DASH_SUBTEXT_COLOR))
            tw, th = gc.GetTextExtent(f"{v}%")
            gc.DrawText(f"{v}%", left - 6 - tw, y - th / 2)

        # Nhãn tuần (tối đa ~6 nhãn để không chồng chữ)
        step = max(1, round(n / 6))
        for i in list(range(0, n, step)) + ([n - 1] if (n - 1) % step else []):
            tw, th = gc.GetTextExtent(self.labels[i])
            gc.DrawText(self.labels[i], x_of(i) - tw / 2, top + ph + 6)

        def stroke(values, pen):
            if len(values) < 2:
                return
            path = gc.CreatePath()
            path.MoveToPoint(x_of(0), y_of(values[0]))
            for i, v in enumerate(values[1:], start=1):
                path.AddLineToPoint(x_of(i), y_of(v))
            gc.SetPen(pen)
            gc.StrokePath(path)

        stroke(self.plan, wx.Pen(DASH_PLAN_COLOR, 2, wx.PENSTYLE_SHORT_DASH))
        stroke(self.actual, wx.Pen(DASH_ACTUAL_COLOR, 3))

        # Vạch "Hôm nay" tại điểm thực tế cuối cùng
        if self.actual:
            xt = x_of(len(self.actual) - 1)
            gc.SetPen(wx.Pen(DASH_TODAY_COLOR, 1, wx.PENSTYLE_DOT))
            gc.StrokeLine(xt, top, xt, top + ph)
            gc.SetFont(small, wx.Colour(DASH_TODAY_COLOR))
            tw, th = gc.GetTextExtent("Hôm nay")
            gc.DrawText("Hôm nay", min(max(xt - tw / 2, left), left + pw - tw), top - th - 2)

        # Chú thích góc trên phải
        x = w - right
        for text, pen in (("Thực tế", wx.Pen(DASH_ACTUAL_COLOR, 3)),
                          ("Kế hoạch", wx.Pen(DASH_PLAN_COLOR, 2, wx.PENSTYLE_SHORT_DASH))):
            gc.SetFont(small, wx.Colour(DASH_SUBTEXT_COLOR))
            tw, th = gc.GetTextExtent(text)
            x -= tw
            gc.DrawText(text, x, 2)
            gc.SetPen(pen)
            gc.StrokeLine(x - 24, 2 + th / 2, x - 6, 2 + th / 2)
            x -= 40


# ---------------------------------------------------------------------------
# Thẻ và khung
# ---------------------------------------------------------------------------
class KpiCard(wx.Panel):
    """Thẻ KPI: dải màu trên cùng | tên | số % lớn | đã xong / tổng | thanh tiến độ."""

    def __init__(self, parent, name, colour):
        super().__init__(parent)
        self.SetBackgroundColour(CARD_BG)
        strip = wx.Panel(self, size=(-1, 4))
        strip.SetBackgroundColour(colour)                        # Dải màu nhận diện thẻ

        lbl_name = wx.StaticText(self, label=name)
        lbl_name.SetForegroundColour(DASH_SUBTEXT_COLOR)
        self.lbl_pct = wx.StaticText(self, label="0%")
        self.lbl_pct.SetFont(make_font(20, True))
        self.lbl_pct.SetForegroundColour(colour)
        self.lbl_count = wx.StaticText(self, label="0 / 0")
        self.lbl_count.SetForegroundColour(DASH_SUBTEXT_COLOR)
        self.bar = ProgressLine(self, colour)

        s = wx.BoxSizer(wx.VERTICAL)
        s.Add(strip, 0, wx.EXPAND)
        s.Add(lbl_name, 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)
        s.Add(self.lbl_pct, 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)
        s.Add(self.lbl_count, 0, wx.LEFT | wx.RIGHT, 12)
        s.Add(self.bar, 0, wx.EXPAND | wx.ALL, 12)
        self.SetSizer(s)

    def set_value(self, done, total):
        self.lbl_pct.SetLabel(f"{percent(done, total)}%")
        self.lbl_count.SetLabel(f"{done:,} / {total:,}")
        self.bar.set_fraction(done / total if total else 0)
        self.Layout()


class SectionCard(wx.Panel):
    """Khung trắng có tiêu đề (trái) và chữ phụ (phải); nội dung thêm vào self.body."""

    def __init__(self, parent, title, note=""):
        super().__init__(parent)
        self.SetBackgroundColour(CARD_BG)
        lbl_title = wx.StaticText(self, label=title)
        lbl_title.SetFont(make_font(11, True))
        lbl_title.SetForegroundColour(DASH_TEXT_COLOR)
        self.lbl_note = wx.StaticText(self, label=note)
        self.lbl_note.SetForegroundColour(DASH_SUBTEXT_COLOR)

        head = wx.BoxSizer(wx.HORIZONTAL)
        head.Add(lbl_title, 1, wx.ALIGN_CENTER_VERTICAL)
        head.Add(self.lbl_note, 0, wx.ALIGN_CENTER_VERTICAL)
        self.body = wx.BoxSizer(wx.VERTICAL)

        s = wx.BoxSizer(wx.VERTICAL)
        s.Add(head, 0, wx.EXPAND | wx.ALL, 14)
        s.Add(self.body, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 14)
        self.SetSizer(s)

    def set_note(self, text):
        self.lbl_note.SetLabel(text)
        self.Layout()


# ---------------------------------------------------------------------------
# Trang Dashboard
# ---------------------------------------------------------------------------
class DashboardPanel(wx.Panel):
    def __init__(self, parent):
        log("DashboardPanel", "Tạo trang Dashboard (dữ liệu SQL sẽ tải sau khi cửa sổ hiện)")
        super().__init__(parent)
        self.SetBackgroundColour(COLOR_BODY)

        # --- Tiêu đề | nhãn nguồn số liệu | giờ cập nhật | nút Làm mới ---
        title = wx.StaticText(self, label="Dashboard - Overview of Handover Progress")
        title.SetFont(make_font(14, True))
        title.SetForegroundColour(DASH_TEXT_COLOR)
        # self.lbl_source = wx.StaticText(self, label=" Số liệu minh họa ")
        # self.lbl_source.SetBackgroundColour("#FFF4E0")
        # self.lbl_source.SetForegroundColour("#7A4A00")
        self.lbl_updated = wx.StaticText(self, label="")
        self.lbl_updated.SetForegroundColour(DASH_SUBTEXT_COLOR)
        self.btn_refresh = wx.Button(self, label="Refresh")
        self.btn_refresh.Bind(wx.EVT_BUTTON, lambda e: self.reload(show_error=True))
        head = wx.BoxSizer(wx.HORIZONTAL)
        head.Add(title, 1, wx.ALIGN_CENTER_VERTICAL)
        # head.Add(self.lbl_source, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 12)
        head.Add(self.lbl_updated, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 12)
        head.Add(self.btn_refresh, 0, wx.ALIGN_CENTER_VERTICAL)

        # --- Hàng KPI: tạo theo thứ tự trong DASH_COLORS ---
        self.kpi_cards = {}
        kpi_row = wx.BoxSizer(wx.HORIZONTAL)
        for i, (name, colour) in enumerate(DASH_COLORS.items()):
            card = KpiCard(self, name, colour)
            self.kpi_cards[name] = card
            kpi_row.Add(card, 1, wx.EXPAND | (wx.LEFT if i else 0), 12)

        # --- Hàng giữa: CC-ITR | PC-ITR ---
        self.card_cc = SectionCard(self, "CC-ITR according to Discipline", "Completed / Total")
        self.chart_cc = HBarChart(self.card_cc, DASH_CC_COLOR)
        self.card_cc.body.Add(self.chart_cc, 1, wx.EXPAND)

        self.card_pc = SectionCard(self, "PC-ITR according to Discipline", "Completed / Total")
        self.chart_pc = HBarChart(self.card_pc, DASH_PC_COLOR)
        self.card_pc.body.Add(self.chart_pc, 1, wx.EXPAND)

        # --- Hàng dưới: S-curve | Punch List ---
        self.card_s = SectionCard(self, "S-curve Overall ITR (lũy kế %)")
        self.chart_s = SCurveChart(self.card_s)
        self.card_s.body.Add(self.chart_s, 1, wx.EXPAND)

        self.card_pl = SectionCard(self, "Punch List · Open / Total")
        # NB_BOTTOM: tab nằm ở dưới giống các sheet của Excel
        self.pl_book = wx.Notebook(self.card_pl, style=wx.NB_BOTTOM)
        self.chart_pl_cat = HBarChart(self.pl_book, DASH_PUNCH_COLOR, suffix="open")
        self.chart_pl_disc = HBarChart(self.pl_book, DASH_PUNCH_COLOR, suffix="open")
        self.pl_book.AddPage(self.chart_pl_cat, "Category")
        self.pl_book.AddPage(self.chart_pl_disc, "Discipline")
        self.pl_book.Bind(wx.EVT_NOTEBOOK_PAGE_CHANGED, self.on_punch_tab)
        self.card_pl.body.Add(self.pl_book, 1, wx.EXPAND)

        grid = wx.GridSizer(rows=2, cols=2, vgap=12, hgap=12)    # 4 khung chia đều
        for card in (self.card_cc, self.card_pc, self.card_s, self.card_pl):
            grid.Add(card, 1, wx.EXPAND)

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(head, 0, wx.EXPAND | wx.ALL, 12)
        sizer.Add(kpi_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 12)
        sizer.Add(grid, 1, wx.EXPAND | wx.ALL, 12)
        self.SetSizer(sizer)

        self.set_data(DASHBOARD_SAMPLE, is_sample=True)          # Tạm hiện số minh họa
        wx.CallAfter(self.reload)                                # Đọc SQL sau khi cửa sổ đã hiện -> không treo lúc đăng nhập

    # ------------------------------------------------------------------
    def reload(self, show_error=False):
        """Đọc 5 bảng từ SQL Server và vẽ lại. Lỗi -> giữ số minh họa + báo trên nhãn/status bar."""
        log("DashboardPanel.reload", "Tải dữ liệu Dashboard từ SQL Server")
        frame = wx.GetTopLevelParent(self)
        set_status = getattr(frame, "SetStatusText", lambda *a: None)
        set_status("Đang tải Dashboard từ SQL Server...")
        try:
            with wx.BusyCursor():
                data = build_dashboard(db.get_dashboard_raw())
        except Exception as e:                                   # Mất kết nối, sai tên bảng/cột, ...
            log("DashboardPanel.reload", f"LỖI: {e}")
            self.set_data(DASHBOARD_SAMPLE, is_sample=True, note=" Số liệu minh họa - lỗi đọc SQL ")
            set_status("Dashboard: lỗi đọc SQL Server - đang hiện số liệu minh họa")
            if show_error:
                wx.MessageBox(f"Lỗi khi đọc dữ liệu Dashboard từ SQL Server:\n{e}", APP_TITLE,
                              wx.OK | wx.ICON_ERROR, frame)
            return
        self.set_data(data)
        self.lbl_updated.SetLabel(f"Update {datetime.now():%H:%M %d/%m/%Y}")
        set_status("Đã tải Dashboard từ SQL Server")
        self.Layout()

    def set_data(self, data, is_sample=False, note=" Số liệu minh họa "):
        """Đổ dữ liệu vào toàn bộ dashboard. data có cùng khóa với DASHBOARD_SAMPLE."""
        log("DashboardPanel.set_data", f"Cập nhật dashboard ({'minh họa' if is_sample else 'SQL'})")
        for name, done, total in data["kpi"]:
            if name in self.kpi_cards:
                self.kpi_cards[name].set_value(done, total)
        self.chart_cc.set_rows(data["cc_itr"])
        self.chart_pc.set_rows(data["pc_itr"])
        self.chart_s.set_series(data["scurve_labels"], data["scurve_plan"], data["scurve_actual"])
        unplanned = data.get("scurve_unplanned", 0)
        self.card_s.set_note(f"{unplanned:,} ITR chưa có ngày kế hoạch" if unplanned else "")
        self.chart_pl_cat.set_rows(data["punch_category"])
        self.chart_pl_disc.set_rows(data["punch_discipline"])
        # self.lbl_source.SetLabel(note)
        # self.lbl_source.Show(is_sample)
        if is_sample:
            self.lbl_updated.SetLabel("")
        self._update_punch_note()
        self.Layout()

    def _update_punch_note(self):
        chart = self.pl_book.GetCurrentPage()
        rows = chart.rows if chart else []
        open_ = sum(r[1] for r in rows)
        total = sum(r[2] for r in rows)
        self.card_pl.set_note(f"Còn mở {open_:,} / {total:,}")

    def on_punch_tab(self, event):
        log("DashboardPanel.on_punch_tab", f"Chuyển sheet Punch List -> {self.pl_book.GetPageText(event.GetSelection())}")
        self._update_punch_note()
        event.Skip()
