# -*- coding: utf-8 -*-
"""Cửa sổ Settings > Configuration: thiết lập kết nối SQL Server và 2 logo của header.

Bấm "Lưu" -> ghi settings.json (config.save_settings) và áp dụng ngay cho app đang chạy.
Bấm "Kiểm tra kết nối" -> thử kết nối bằng thông tin ĐANG NHẬP (chưa cần lưu).
"""

import os
from contextlib import closing

import pyodbc
import wx

from huc import config
from huc.config import APP_TITLE, BASE_DIR
from huc.logger import log
from huc.utils import load_bitmap

# Lựa chọn hiển thị -> giá trị lưu trong settings (thứ tự = thứ tự trong ô chọn)
AUTH_CHOICES = [("SQL Server Authentication", "sql"), ("Windows Authentication", "windows")]
ENCRYPT_CHOICES = [("Mandatory", "yes"), ("Optional", "no"), ("Strict", "strict")]   # Giống SSMS
IMAGE_WILDCARD = "Ảnh (*.ico;*.png;*.jpg;*.jpeg;*.bmp)|*.ico;*.png;*.jpg;*.jpeg;*.bmp|Tất cả (*.*)|*.*"
PREVIEW_SIZE = 50                                                # Logo trên header cũng là 50x50


def _index_of(choices, value):
    """Tìm vị trí của value trong danh sách (nhãn, giá trị); không thấy -> 0."""
    return next((i for i, (_, v) in enumerate(choices) if v == value), 0)


class SettingsDialog(wx.Dialog):
    def __init__(self, parent):
        log("SettingsDialog", "Mở cửa sổ cấu hình")
        super().__init__(parent, title=f"{APP_TITLE} - Configuration",
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        s = config.load_settings()                               # Đọc lại từ file (giá trị đang dùng)
        panel = self                                             # Dialog đặt control trực tiếp

        # ----- Nhóm SQL Server -----
        sql_box = wx.StaticBoxSizer(wx.VERTICAL, panel, "SQL Server")
        sb = sql_box.GetStaticBox()
        grid = wx.FlexGridSizer(cols=2, vgap=6, hgap=10)
        grid.AddGrowableCol(1)

        self.txt_server = wx.TextCtrl(sb, value=s["sql_server"])
        self.txt_database = wx.TextCtrl(sb, value=s["sql_database"])
        drivers = [d for d in pyodbc.drivers() if "SQL Server" in d] or [s["sql_driver"]]  # Driver đã cài trên máy
        if s["sql_driver"] not in drivers:
            drivers.insert(0, s["sql_driver"])
        self.cb_driver = wx.Choice(sb, choices=drivers)
        self.cb_driver.SetStringSelection(s["sql_driver"])
        self.cb_auth = wx.Choice(sb, choices=[label for label, _ in AUTH_CHOICES])
        self.cb_auth.SetSelection(_index_of(AUTH_CHOICES, s["sql_auth"]))
        self.txt_user = wx.TextCtrl(sb, value=s["sql_user"])
        self.txt_password = wx.TextCtrl(sb, value=s["sql_password"], style=wx.TE_PASSWORD)  # Hiện dấu ●
        self.chk_show_pw = wx.CheckBox(sb, label="Hiện mật khẩu")
        self.cb_encrypt = wx.Choice(sb, choices=[label for label, _ in ENCRYPT_CHOICES])
        self.cb_encrypt.SetSelection(_index_of(ENCRYPT_CHOICES, s["sql_encrypt"]))
        self.chk_trust = wx.CheckBox(sb, label="Trust Server Certificate")
        self.chk_trust.SetValue(bool(s["sql_trust_cert"]))

        for label, ctrl in (("Server Name", self.txt_server),
                            ("Database Name", self.txt_database),
                            ("Driver", self.cb_driver),
                            ("Authentication", self.cb_auth),
                            ("User Name", self.txt_user),
                            ("Password", self.txt_password),
                            ("", self.chk_show_pw),
                            ("Encrypt", self.cb_encrypt),
                            ("", self.chk_trust)):
            grid.Add(wx.StaticText(sb, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
            grid.Add(ctrl, 1, wx.EXPAND)
        sql_box.Add(grid, 1, wx.EXPAND | wx.ALL, 8)

        btn_test = wx.Button(sb, label="Kiểm tra kết nối")
        sql_box.Add(btn_test, 0, wx.ALIGN_RIGHT | wx.RIGHT | wx.BOTTOM, 8)

        # ----- Nhóm Logo -----
        logo_box = wx.StaticBoxSizer(wx.VERTICAL, panel, "Logo")
        lb = logo_box.GetStaticBox()
        self.logo_paths = {"logo_left": s["logo_left"], "logo_right": s["logo_right"]}
        self.logo_text, self.logo_preview = {}, {}
        logo_grid = wx.FlexGridSizer(cols=4, vgap=8, hgap=8)
        logo_grid.AddGrowableCol(2)
        for key, label in (("logo_left", "Logo trái\n(+ icon cửa sổ)"), ("logo_right", "Logo phải")):
            preview = wx.StaticBitmap(lb, bitmap=load_bitmap(config.resolve_path(s[key]), PREVIEW_SIZE))
            text = wx.TextCtrl(lb, value=s[key], style=wx.TE_READONLY)
            btn = wx.Button(lb, label="Chọn...")
            btn.Bind(wx.EVT_BUTTON, lambda e, k=key: self.on_browse_logo(k))   # k=key: chụp khóa cho từng nút
            logo_grid.Add(wx.StaticText(lb, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
            logo_grid.Add(preview, 0, wx.ALIGN_CENTER_VERTICAL)
            logo_grid.Add(text, 1, wx.EXPAND | wx.ALIGN_CENTER_VERTICAL)
            logo_grid.Add(btn, 0, wx.ALIGN_CENTER_VERTICAL)
            self.logo_text[key], self.logo_preview[key] = text, preview
        logo_box.Add(logo_grid, 1, wx.EXPAND | wx.ALL, 8)

        # ----- Nút dưới cùng -----
        btn_reset = wx.Button(panel, label="Mặc định")
        btn_save = wx.Button(panel, wx.ID_OK, label="Lưu")
        btn_cancel = wx.Button(panel, wx.ID_CANCEL, label="Hủy")
        btn_save.SetDefault()                                    # Enter = Lưu
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        buttons.Add(btn_reset, 0)
        buttons.AddStretchSpacer()
        buttons.Add(btn_save, 0, wx.RIGHT, 6)
        buttons.Add(btn_cancel, 0)

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(sql_box, 0, wx.EXPAND | wx.ALL, 10)
        sizer.Add(logo_box, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        sizer.Add(wx.StaticText(panel, label=f"Lưu tại: {config.SETTINGS_FILE}"), 0, wx.ALL, 10)
        sizer.Add(buttons, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        self.SetSizerAndFit(sizer)
        self.SetSize((560, -1))
        self.SetMinSize((480, self.GetSize().height))

        self.cb_auth.Bind(wx.EVT_CHOICE, lambda e: self._update_auth_fields())
        self.chk_show_pw.Bind(wx.EVT_CHECKBOX, self.on_show_password)
        btn_test.Bind(wx.EVT_BUTTON, self.on_test)
        btn_reset.Bind(wx.EVT_BUTTON, self.on_reset)
        btn_save.Bind(wx.EVT_BUTTON, self.on_save)
        self._update_auth_fields()
        self.CentreOnParent()

    # ------------------------------------------------------------------
    def get_values(self):
        """Gom giá trị đang nhập thành dict cùng khóa với config.DEFAULT_SETTINGS."""
        return {
            "sql_server": self.txt_server.GetValue().strip(),
            "sql_database": self.txt_database.GetValue().strip(),
            "sql_driver": self.cb_driver.GetStringSelection(),
            "sql_auth": AUTH_CHOICES[self.cb_auth.GetSelection()][1],
            "sql_user": self.txt_user.GetValue().strip(),
            "sql_password": self.txt_password.GetValue(),        # Không strip: mật khẩu có thể có dấu cách
            "sql_encrypt": ENCRYPT_CHOICES[self.cb_encrypt.GetSelection()][1],
            "sql_trust_cert": self.chk_trust.GetValue(),
            "logo_left": self.logo_paths["logo_left"],
            "logo_right": self.logo_paths["logo_right"],
        }

    def _validate(self, values):
        """Trả về câu báo lỗi, hoặc None nếu hợp lệ."""
        if not values["sql_server"]:
            return "Chưa nhập Server Name."
        if not values["sql_database"]:
            return "Chưa nhập Database Name."
        if values["sql_auth"] == "sql" and not values["sql_user"]:
            return "SQL Server Authentication cần User Name."
        return None

    def _update_auth_fields(self):
        """Windows Authentication không cần user/mật khẩu -> làm mờ 2 ô đó."""
        use_sql = AUTH_CHOICES[self.cb_auth.GetSelection()][1] == "sql"
        for ctrl in (self.txt_user, self.txt_password, self.chk_show_pw):
            ctrl.Enable(use_sql)

    def on_show_password(self, event):
        """wx không đổi được kiểu TE_PASSWORD sau khi tạo -> tạo lại ô mật khẩu."""
        old = self.txt_password
        style = 0 if self.chk_show_pw.GetValue() else wx.TE_PASSWORD
        new = wx.TextCtrl(old.GetParent(), value=old.GetValue(), style=style)
        old.GetContainingSizer().Replace(old, new)
        old.Destroy()
        self.txt_password = new
        self.Layout()

    def on_browse_logo(self, key):
        current = config.resolve_path(self.logo_paths[key])
        with wx.FileDialog(self, "Chọn logo", defaultDir=os.path.dirname(current),
                           wildcard=IMAGE_WILDCARD,
                           style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            path = dlg.GetPath()
        if not wx.Image(path, wx.BITMAP_TYPE_ANY).IsOk():
            wx.MessageBox("Không đọc được file ảnh này.", APP_TITLE, wx.OK | wx.ICON_ERROR, self)
            return
        # File nằm trong thư mục dự án -> lưu đường dẫn tương đối (chép cả thư mục sang máy khác vẫn chạy)
        rel = os.path.relpath(path, BASE_DIR)
        stored = path if rel.startswith("..") or os.path.isabs(rel) else rel
        log("SettingsDialog.on_browse_logo", f"{key} = {stored}")
        self.logo_paths[key] = stored
        self.logo_text[key].SetValue(stored)
        self.logo_preview[key].SetBitmap(load_bitmap(path, PREVIEW_SIZE))
        self.Layout()

    def on_test(self, event):
        values = self.get_values()
        error = self._validate(values)
        if error:
            wx.MessageBox(error, APP_TITLE, wx.OK | wx.ICON_WARNING, self)
            return
        log("SettingsDialog.on_test", f"Thử kết nối {values['sql_server']} / {values['sql_database']}")
        try:
            with wx.BusyCursor():                                # Con trỏ chờ trong lúc kết nối (tối đa 5 giây)
                with closing(pyodbc.connect(config.build_conn_str(values), timeout=5)) as conn:
                    version = conn.cursor().execute("SELECT @@VERSION").fetchone()[0]
        except pyodbc.Error as e:
            log("SettingsDialog.on_test", f"Lỗi: {e}")
            wx.MessageBox(f"Kết nối thất bại:\n\n{e}", APP_TITLE, wx.OK | wx.ICON_ERROR, self)
            return
        wx.MessageBox(f"Kết nối thành công!\n\n{version.splitlines()[0]}",
                      APP_TITLE, wx.OK | wx.ICON_INFORMATION, self)

    def on_reset(self, event):
        """Đưa các ô về giá trị mặc định (chưa lưu cho tới khi bấm Lưu)."""
        d = config.DEFAULT_SETTINGS
        self.txt_server.SetValue(d["sql_server"])
        self.txt_database.SetValue(d["sql_database"])
        if not self.cb_driver.SetStringSelection(d["sql_driver"]):
            self.cb_driver.SetSelection(0)
        self.cb_auth.SetSelection(_index_of(AUTH_CHOICES, d["sql_auth"]))
        self.txt_user.SetValue(d["sql_user"])
        self.txt_password.SetValue(d["sql_password"])
        self.cb_encrypt.SetSelection(_index_of(ENCRYPT_CHOICES, d["sql_encrypt"]))
        self.chk_trust.SetValue(d["sql_trust_cert"])
        for key in ("logo_left", "logo_right"):
            self.logo_paths[key] = d[key]
            self.logo_text[key].SetValue(d[key])
            self.logo_preview[key].SetBitmap(load_bitmap(config.resolve_path(d[key]), PREVIEW_SIZE))
        self._update_auth_fields()
        self.Layout()

    def on_save(self, event):
        values = self.get_values()
        error = self._validate(values)
        if error:
            wx.MessageBox(error, APP_TITLE, wx.OK | wx.ICON_WARNING, self)
            return
        try:
            config.save_settings(values)                         # Ghi file + áp dụng ngay
        except OSError as e:
            wx.MessageBox(f"Không lưu được cấu hình:\n{e}", APP_TITLE, wx.OK | wx.ICON_ERROR, self)
            return
        log("SettingsDialog.on_save", f"Đã lưu cấu hình vào {config.SETTINGS_FILE}")
        self.EndModal(wx.ID_OK)
