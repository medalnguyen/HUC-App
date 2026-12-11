# -*- coding: utf-8 -*-
"""Cửa sổ Làm việc: Menu bar + Header + Navigation + Simplebook chứa các trang."""

import wx

from huc import config
from huc.config import (APP_TITLE, PAGE_DASHBOARD, PAGE_DISPLAY_DATA,
                        PAGE_TAG_DATABASE, PAGE_PROJECT_DATABASE,
                        PAGE_SYSTEM_SUBSYSTEM_LIST_DATABASE, PAGE_CHECKSHEET_TYPE_DATABASE)
from huc.version import __version__
from huc.logger import log
from huc.utils import load_changelog, load_icon
from huc.ui.header_panel import HeaderPanel
from huc.ui.settings_dialog import SettingsDialog
from huc.ui.navigation_panel import NavigationPanel
from huc.ui.pages import (ProjectPanel, SystemSubsystemPanel, ChecksheetTypePanel,
                          TagNumberPanel, DashboardPanel, DisplayDataPanel)


class MainFrame(wx.Frame):
    def __init__(self, username):
        log("MainFrame", f"Tạo cửa sổ làm việc cho '{username}'")
        super().__init__(None, title=f"{APP_TITLE} v{__version__} - {username}", size=(1200, 750))
        self._apply_window_icon()

        self._create_menu_bar()                                  # Menu File / View / Help
        self.CreateStatusBar(2)                                  # 2 ô: thông báo | phiên bản
        self.SetStatusWidths([-1, 120])                          # Ô 0 giãn, ô 1 rộng 120px
        self.SetStatusText(f"Người dùng: {username}")
        self.SetStatusText(f"Phiên bản {__version__}", 1)

        root = wx.Panel(self)                                    # Panel gốc chứa mọi thứ
        self.header = HeaderPanel(root)
        self.nav = NavigationPanel(root, on_select=self.show_page, on_select_source=self.show_source)  # Truyền 2 callback

        # Simplebook giữ các trang, chỉ hiện 1 trang tại một thời điểm
        self.book = wx.Simplebook(root)
        log("MainFrame", "Tạo các trang trong Simplebook")
        self.pages = {                                           # Thứ tự khai báo = index trang (0, 1, 2, ...)
            PAGE_PROJECT_DATABASE: ProjectPanel(self.book),
            PAGE_SYSTEM_SUBSYSTEM_LIST_DATABASE: SystemSubsystemPanel(self.book),
            PAGE_CHECKSHEET_TYPE_DATABASE: ChecksheetTypePanel(self.book),
            PAGE_TAG_DATABASE: TagNumberPanel(self.book),
            PAGE_DASHBOARD: DashboardPanel(self.book),
            PAGE_DISPLAY_DATA: DisplayDataPanel(self.book),
        }
        for name, page in self.pages.items():
            self.book.AddPage(page, name)

        body = wx.BoxSizer(wx.HORIZONTAL)                        # Cây trái | trang phải
        body.Add(self.nav, 0, wx.EXPAND)
        body.Add(self.book, 1, wx.EXPAND)

        sizer = wx.BoxSizer(wx.VERTICAL)                         # Header trên, thân dưới
        sizer.Add(self.header, 0, wx.EXPAND)
        sizer.Add(body, 1, wx.EXPAND)
        root.SetSizer(sizer)

        # Sau khi đăng nhập luôn mở giao diện Dashboard
        self.nav.select(PAGE_DASHBOARD)                          # Tô sáng nút (cũng kích hoạt show_page)
        self.show_page(PAGE_DASHBOARD)
        self.Centre()
        log("MainFrame", "Cửa sổ làm việc đã sẵn sàng")

    def _create_menu_bar(self):
        log("MainFrame._create_menu_bar", "Tạo thanh menu")
        menubar = wx.MenuBar()

        file_menu = wx.Menu()
        item_import = file_menu.Append(wx.ID_ANY, "&Import...\tCtrl+I")   # & = phím Alt; \t = phím tắt
        item_export = file_menu.Append(wx.ID_ANY, "&Export...\tCtrl+E")
        file_menu.AppendSeparator()
        item_logout = file_menu.Append(wx.ID_ANY, "Đăng &xuất")
        item_exit = file_menu.Append(wx.ID_EXIT, "T&hoát\tAlt+F4")

        view_menu = wx.Menu()
        item_create = view_menu.Append(wx.ID_ANY, f"{PAGE_TAG_DATABASE}\tCtrl+1")
        item_dash = view_menu.Append(wx.ID_ANY, f"{PAGE_DASHBOARD}\tCtrl+2")
        item_data = view_menu.Append(wx.ID_ANY, f"{PAGE_DISPLAY_DATA}\tCtrl+3")
        view_menu.AppendSeparator()

        settings_menu = wx.Menu()
        item_settings = settings_menu.Append(wx.ID_ANY, "&Configuration...\tCtrl+Alt+S")  # Ctrl+4 đã dùng cho Project Interface
        self.Bind(wx.EVT_MENU, self.on_settings, item_settings)
        # 3 trang mới: Ctrl+4, Ctrl+5, Ctrl+6
        new_pages = (PAGE_PROJECT_DATABASE, PAGE_SYSTEM_SUBSYSTEM_LIST_DATABASE, PAGE_CHECKSHEET_TYPE_DATABASE)
        for key, page in enumerate(new_pages, start=4):
            item = view_menu.Append(wx.ID_ANY, f"{page}\tCtrl+{key}")
            self.Bind(wx.EVT_MENU, lambda e, p=page: self.nav.select(p), item)   # p=page: "chụp" giá trị page hiện tại cho từng lambda

        help_menu = wx.Menu()
        item_history = help_menu.Append(wx.ID_ANY, "&Lịch sử phiên bản")
        item_about = help_menu.Append(wx.ID_ABOUT, "&Giới thiệu")

        menubar.Append(file_menu, "&File")
        menubar.Append(view_menu, "&View")
        menubar.Append(settings_menu, "&Settings")
        menubar.Append(help_menu, "&Help")
        self.SetMenuBar(menubar)

        not_ready = lambda e: wx.MessageBox("Chức năng đang phát triển.", APP_TITLE)
        self.Bind(wx.EVT_MENU, not_ready, item_import)
        self.Bind(wx.EVT_MENU, not_ready, item_export)
        self.Bind(wx.EVT_MENU, self.on_logout, item_logout)
        self.Bind(wx.EVT_MENU, lambda e: self.Close(), item_exit)
        self.Bind(wx.EVT_MENU, lambda e: self.nav.select(PAGE_TAG_DATABASE), item_create)
        self.Bind(wx.EVT_MENU, lambda e: self.nav.select(PAGE_DASHBOARD), item_dash)
        # ⚠ LƯU Ý: nút "Display Data" không có ItemData -> Ctrl+3 chỉ tô sáng, KHÔNG chuyển trang.
        self.Bind(wx.EVT_MENU, lambda e: self.nav.select(PAGE_DISPLAY_DATA), item_data)
        self.Bind(wx.EVT_MENU, self.on_version_history, item_history)
        self.Bind(wx.EVT_MENU, lambda e: wx.MessageBox(
            "Quản lý hồ sơ bàn giao từ đội Thi công sang đội Chạy thử.\n\n"
            f"Phiên bản: {__version__}", APP_TITLE), item_about)

    def show_page(self, page_name):
        """Sự kiện 2: chuyển giao diện theo mục được chọn trên Tree View."""
        index = list(self.pages).index(page_name)                # Vị trí của trang trong dict
        log("MainFrame.show_page", f"Chuyển sang trang '{page_name}' (index {index})")
        self.book.SetSelection(index)

    def show_source(self, source_name):
        """Chọn nhánh con của Display Data: mở trang Display Data và tải dữ liệu."""
        log("MainFrame.show_source", f"Mở Display Data và tải '{source_name}'")
        self.show_page(PAGE_DISPLAY_DATA)
        self.pages[PAGE_DISPLAY_DATA].load_source(source_name)

    def _apply_window_icon(self):
        icon = load_icon(config.ICON_TITLE)
        if icon:
            self.SetIcon(icon)

    def on_settings(self, event):
        """Mở cửa sổ Configuration; bấm Lưu -> cập nhật logo/icon ngay, SQL dùng từ lần truy vấn sau."""
        with SettingsDialog(self) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
        self.header.refresh_logos()
        self._apply_window_icon()
        self.header.GetParent().Layout()                         # Logo mới có thể khác kích thước -> xếp lại
        self.SetStatusText(f"Đã lưu cấu hình - SQL: {config.SQL_SERVER} / {config.SQL_DATABASE}")

    def on_version_history(self, event):
        """Hiện lịch sử phiên bản đọc từ versions/changelog.json."""
        entries = load_changelog()
        log("MainFrame.on_version_history", f"Có {len(entries)} phiên bản trong changelog")
        if not entries:
            text = "Chưa có lịch sử phiên bản.\nChạy version_manager.py để tạo."
        else:
            text = "\n".join(f"v{e['version']}  ({e['date']})  - {e['note']}" for e in reversed(entries))  # Mới nhất lên đầu
        wx.MessageBox(text, f"{APP_TITLE} - Lịch sử phiên bản", wx.OK | wx.ICON_INFORMATION, self)

    def on_logout(self, event):
        log("MainFrame.on_logout", "Đăng xuất -> quay lại màn hình đăng nhập")
        from huc.ui.login_frame import LoginFrame                # Import trong hàm: tránh vòng lặp import (xem login_frame.py)
        LoginFrame().Show()
        self.Destroy()
