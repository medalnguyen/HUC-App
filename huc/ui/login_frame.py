# -*- coding: utf-8 -*-
"""Cửa sổ Đăng nhập."""

import os

import wx

from huc.config import APP_TITLE, ICON_TITLE, COLOR_HEADER, DEMO_USERS
from huc.version import __version__
from huc.logger import log
from huc.utils import load_bitmap


class LoginFrame(wx.Frame):                                      # wx.Frame = một cửa sổ độc lập
    def __init__(self):
        log("LoginFrame", "Tạo cửa sổ đăng nhập")
        super().__init__(None, title=f"{APP_TITLE} v{__version__} - Đăng nhập", size=(420, 340),  # None = không có cửa sổ cha
                         style=wx.DEFAULT_FRAME_STYLE & ~(wx.RESIZE_BORDER | wx.MAXIMIZE_BOX))  # Bỏ kéo giãn + nút phóng to
        if os.path.exists(ICON_TITLE):                           # Có icon thì gắn lên thanh tiêu đề
            self.SetIcon(wx.Icon(ICON_TITLE, wx.BITMAP_TYPE_ICO))

        panel = wx.Panel(self)                                   # Tấm nền chứa các control
        panel.SetBackgroundColour(COLOR_HEADER)

        logo = wx.StaticBitmap(panel, bitmap=load_bitmap(ICON_TITLE, 64))  # Logo 64x64
        title = wx.StaticText(panel, label=APP_TITLE)            # Tên app
        title.SetFont(wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))

        self.txt_user = wx.TextCtrl(panel, style=wx.TE_PROCESS_ENTER)   # Ô tài khoản; bắt được phím Enter
        self.txt_pass = wx.TextCtrl(panel, style=wx.TE_PASSWORD | wx.TE_PROCESS_ENTER)  # Ô mật khẩu, hiện dấu ●
        btn_login = wx.Button(panel, label="Đăng nhập", size=(-1, 34))  # -1 = rộng tự động, cao 34px

        form = wx.FlexGridSizer(rows=2, cols=2, vgap=10, hgap=10)  # Lưới 2x2: nhãn | ô nhập
        form.AddGrowableCol(1)                                   # Cột ô nhập được giãn
        form.Add(wx.StaticText(panel, label="Tài khoản:"), 0, wx.ALIGN_CENTER_VERTICAL)
        form.Add(self.txt_user, 1, wx.EXPAND)
        form.Add(wx.StaticText(panel, label="Mật khẩu:"), 0, wx.ALIGN_CENTER_VERTICAL)
        form.Add(self.txt_pass, 1, wx.EXPAND)

        sizer = wx.BoxSizer(wx.VERTICAL)                         # Xếp dọc từ trên xuống
        sizer.Add(logo, 0, wx.ALIGN_CENTER | wx.TOP, 20)
        sizer.Add(title, 0, wx.ALIGN_CENTER | wx.ALL, 10)
        sizer.Add(form, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 40)
        sizer.Add(btn_login, 0, wx.EXPAND | wx.ALL, 40)
        panel.SetSizer(sizer)

        btn_login.Bind(wx.EVT_BUTTON, self.on_login)             # Bấm nút -> on_login
        self.txt_user.Bind(wx.EVT_TEXT_ENTER, self.on_login)     # Enter ở ô tài khoản -> on_login
        self.txt_pass.Bind(wx.EVT_TEXT_ENTER, self.on_login)     # Enter ở ô mật khẩu -> on_login

        self.txt_user.SetFocus()                                 # Con trỏ nằm sẵn ở ô tài khoản
        self.Centre()                                            # Giữa màn hình

    def check_login(self, username, password):
        """Kiểm tra tài khoản. Bản draft dùng DEMO_USERS, sau này nối database (đưa sang huc/db.py)."""
        return DEMO_USERS.get(username) == password              # .get() trả None nếu không có user

    def on_login(self, event):
        """Sự kiện 1: đăng nhập thành công -> mở Dashboard; thất bại -> báo đăng nhập lại."""
        username = self.txt_user.GetValue().strip()              # Bỏ khoảng trắng 2 đầu
        password = self.txt_pass.GetValue()                      # Không strip mật khẩu
        log("LoginFrame.on_login", f"Thử đăng nhập với tài khoản '{username}'")  # Cố ý KHÔNG in mật khẩu

        if self.check_login(username, password):
            log("LoginFrame.on_login", "Đăng nhập THÀNH CÔNG -> mở MainFrame")
            # Import TẠI ĐÂY (không đặt ở đầu file) để tránh vòng lặp import:
            #   main_frame.py cũng import LoginFrame (để Đăng xuất). Nếu cả hai cùng import
            #   ở đầu file, Python sẽ báo ImportError "partially initialized module".
            from huc.ui.main_frame import MainFrame
            MainFrame(username).Show()                           # Mở cửa sổ làm việc
            self.Destroy()                                       # Hủy cửa sổ đăng nhập
        else:
            log("LoginFrame.on_login", "Đăng nhập THẤT BẠI")
            wx.MessageBox("Tài khoản hoặc mật khẩu không đúng.\nVui lòng đăng nhập lại.",
                          "Đăng nhập thất bại", wx.OK | wx.ICON_WARNING, self)
            self.txt_pass.SetValue("")                           # Xóa ô mật khẩu
            self.txt_pass.SetFocus()
