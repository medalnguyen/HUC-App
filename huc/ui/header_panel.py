# -*- coding: utf-8 -*-
"""Thanh tiêu đề trên cùng của cửa sổ làm việc: logo trái | tiêu đề | logo phải."""

import wx

from huc import config
from huc.config import APP_TITLE, COLOR_HEADER
from huc.logger import log
from huc.utils import load_bitmap


class HeaderPanel(wx.Panel):
    def __init__(self, parent):
        log("HeaderPanel", "Tạo thanh tiêu đề")
        super().__init__(parent)                                 # Panel nằm trong parent
        self.SetBackgroundColour(COLOR_HEADER)

        self.logo_left = wx.StaticBitmap(self, bitmap=load_bitmap(config.ICON_TITLE, 50))     # Logo trái 50x50
        self.logo_right = wx.StaticBitmap(self, bitmap=load_bitmap(config.ICON_TOOLBAR, 50))  # Logo phải 50x50
        title = wx.StaticText(self, label=f"{APP_TITLE} Report")
        title.SetFont(wx.Font(20, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))

        sizer = wx.BoxSizer(wx.HORIZONTAL)                       # Xếp từ trái sang phải
        sizer.Add(self.logo_left, 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 8)
        sizer.AddStretchSpacer()                                 # Khoảng trống co giãn -> đẩy tiêu đề ra giữa
        sizer.Add(title, 0, wx.ALIGN_CENTER_VERTICAL)
        sizer.AddStretchSpacer()
        sizer.Add(self.logo_right, 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 8)
        self.SetSizer(sizer)

    def refresh_logos(self):
        """Đọc lại 2 logo (gọi sau khi lưu Settings)."""
        log("HeaderPanel.refresh_logos", "Cập nhật logo theo cấu hình mới")
        self.logo_left.SetBitmap(load_bitmap(config.ICON_TITLE, 50))
        self.logo_right.SetBitmap(load_bitmap(config.ICON_TOOLBAR, 50))
        self.Layout()
