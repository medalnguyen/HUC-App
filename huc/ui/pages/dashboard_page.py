# -*- coding: utf-8 -*-
"""Trang 2: Dashboard - tổng quan tiến độ bàn giao (đang dùng SAMPLE_ROWS, chưa đọc DB)."""

import wx

from huc.config import COLOR_BODY, COLOR_NAV, SAMPLE_ROWS
from huc.logger import log


class DashboardPanel(wx.Panel):
    def __init__(self, parent):
        log("DashboardPanel", "Tạo trang Dashboard (đang dùng SAMPLE_ROWS, chưa đọc DB)")
        super().__init__(parent)
        self.SetBackgroundColour(COLOR_BODY)

        title = wx.StaticText(self, label="Dashboard - Tổng quan tiến độ bàn giao")
        title.SetFont(wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))

        total = len(SAMPLE_ROWS)                                 # Tổng số dòng
        completed = sum(1 for r in SAMPLE_ROWS if r[5] == "Completed")      # Đếm Completed
        in_progress = sum(1 for r in SAMPLE_ROWS if r[5] == "In Progress")  # Đếm In Progress
        log("DashboardPanel", f"Tổng={total}, Completed={completed}, In Progress={in_progress}")

        cards = wx.BoxSizer(wx.HORIZONTAL)                       # Hàng 4 thẻ số liệu
        for name, value in [("Tổng hồ sơ", total), ("Đã bàn giao", completed),
                            ("Đang xử lý", in_progress), ("Chưa bắt đầu", total - completed - in_progress)]:
            cards.Add(self._make_card(name, value), 1, wx.EXPAND | wx.ALL, 6)  # Mỗi thẻ rộng bằng nhau

        # Khung tiến độ theo System (placeholder cho biểu đồ sau này)
        box = wx.StaticBoxSizer(wx.VERTICAL, self, "Tiến độ theo System")
        progress = wx.FlexGridSizer(cols=3, vgap=8, hgap=10)     # System | thanh tiến độ | %
        progress.AddGrowableCol(1)
        for system in sorted({r[0] for r in SAMPLE_ROWS}):       # Các System không trùng, đã sắp xếp
            rows = [r for r in SAMPLE_ROWS if r[0] == system]
            percent = int(100 * sum(r[5] == "Completed" for r in rows) / len(rows))  # True tính là 1
            log("DashboardPanel", f"  {system}: {percent}% hoàn thành ({len(rows)} tag)")
            gauge = wx.Gauge(box.GetStaticBox(), range=100)      # Thanh 0-100
            gauge.SetValue(percent)
            progress.Add(wx.StaticText(box.GetStaticBox(), label=system), 0, wx.ALIGN_CENTER_VERTICAL)
            progress.Add(gauge, 1, wx.EXPAND)
            progress.Add(wx.StaticText(box.GetStaticBox(), label=f"{percent}%"), 0, wx.ALIGN_CENTER_VERTICAL)
        box.Add(progress, 1, wx.EXPAND | wx.ALL, 10)

        sizer = wx.BoxSizer(wx.VERTICAL)                         # Tiêu đề / thẻ / khung tiến độ
        sizer.Add(title, 0, wx.ALL, 12)
        sizer.Add(cards, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)
        sizer.Add(box, 1, wx.EXPAND | wx.ALL, 12)
        self.SetSizer(sizer)

    def _make_card(self, name, value):
        """Tạo 1 thẻ trắng: tên ở trên, số lớn ở dưới."""
        card = wx.Panel(self)
        card.SetBackgroundColour(wx.WHITE)
        lbl_value = wx.StaticText(card, label=str(value))
        lbl_value.SetFont(wx.Font(22, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        lbl_value.SetForegroundColour(COLOR_NAV)
        s = wx.BoxSizer(wx.VERTICAL)
        s.Add(wx.StaticText(card, label=name), 0, wx.ALL, 8)
        s.Add(lbl_value, 0, wx.LEFT | wx.BOTTOM, 8)
        card.SetSizer(s)
        return card
