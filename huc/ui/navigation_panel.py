# -*- coding: utf-8 -*-
"""Thanh điều hướng bên trái: Tree View để chuyển giữa các trang.

Panel này KHÔNG biết gì về MainFrame. Nó chỉ nhận 2 hàm callback:
    on_select(page_name)          -> gọi khi chọn 1 TRANG
    on_select_source(source_name) -> gọi khi chọn 1 BẢNG DỮ LIỆU
Nhờ vậy có thể sửa cây mà không đụng tới MainFrame.
"""

import wx

from huc.config import (COLOR_NAV, PAGE_DASHBOARD, PAGE_DISPLAY_DATA,
                        CREATE_DB_CHILDREN, DATA_SOURCES)
from huc.logger import log


class NavigationPanel(wx.Panel):
    def __init__(self, parent, on_select, on_select_source):
        log("NavigationPanel", "Tạo cây điều hướng")
        super().__init__(parent, size=(200, -1))                 # Rộng 200px
        self.SetBackgroundColour(COLOR_NAV)
        self.on_select = on_select                               # Lưu callback chọn trang
        self.on_select_source = on_select_source                 # Lưu callback chọn nguồn dữ liệu

        label = wx.StaticText(self, label="NAVIGATION")
        label.SetForegroundColour(wx.WHITE)
        label.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))

        self.tree = wx.TreeCtrl(self, style=wx.TR_DEFAULT_STYLE | wx.TR_HIDE_ROOT | wx.TR_FULL_ROW_HIGHLIGHT)  # Ẩn nút gốc
        root = self.tree.AddRoot("Root")                         # Nút gốc (ẩn)
        project = self.tree.AppendItem(root, "Project")          # Nhánh hiển thị cao nhất

        # Trang chính
        self.items = {}                                          # {tên trang: nút} để select() tìm nút
        for page in ("Create Database", PAGE_DASHBOARD, PAGE_DISPLAY_DATA):
            item = self.tree.AppendItem(project, page)
            if page != "Create Database" and page != "Display Data":   # Nhánh cha, không mở trang
                self.tree.SetItemData(item, ("page", page))      # Dữ liệu ẩn -> chỉ Dashboard có
            self.items[page] = item
            log("NavigationPanel", f"  + Nhánh chính: {page}")

        # Nhánh con của Create Database
        self.create_db_items = {}
        for name, target in CREATE_DB_CHILDREN.items():
            child = self.tree.AppendItem(self.items["Create Database"], name)
            self.tree.SetItemData(child, ("CreateDatabase", target))   # target có thể None
            self.create_db_items[name] = child
            if target:                                           # Chỉ ghi nhớ mục có trang (tránh ghi đè khóa None)
                self.items[target] = child                       # để select() tìm được
            log("NavigationPanel", f"    - Create Database > {name} (mở trang: {target})")

        # Nhánh con của Display Data: mỗi nhánh là một bảng trong SQL Server
        self.source_items = {}
        for name in DATA_SOURCES:
            child = self.tree.AppendItem(self.items[PAGE_DISPLAY_DATA], name)
            self.tree.SetItemData(child, ("DisplayData", name))
            if name:                                             # (luôn đúng - điều kiện thừa)
                self.source_items[name] = child
            log("NavigationPanel", f"    - Display Data > {name}")

        self.tree.ExpandAll()                                    # Mở bung toàn bộ cây

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(label, 0, wx.ALL, 8)
        sizer.Add(self.tree, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 4)
        self.SetSizer(sizer)

        self.tree.Bind(wx.EVT_TREE_SEL_CHANGED, self.on_tree_changed)  # Đổi nút được chọn -> on_tree_changed

    def select(self, page_name):
        """Chọn nút theo tên trang. Việc chọn này sẽ kích hoạt on_tree_changed."""
        log("NavigationPanel.select", f"Chọn nút '{page_name}' bằng code")
        self.tree.SelectItem(self.items[page_name])

    def on_tree_changed(self, event):
        item = event.GetItem()                                   # Nút vừa được chọn
        if not item.IsOk():                                      # Nút không hợp lệ (vd. lúc đang hủy cây)
            return
        data = self.tree.GetItemData(item)                       # Dữ liệu ẩn đã gắn ở __init__
        if not data:                                             # Nhánh cha: không làm gì
            log("NavigationPanel.on_tree_changed",
                f"'{self.tree.GetItemText(item)}' là nhánh cha, không mở trang")
            return

        kind, value = data                                       # Tách: loại nút + giá trị
        log("NavigationPanel.on_tree_changed", f"kind={kind}, value={value}")
        if kind == "page":
            self.on_select(value)                                # -> MainFrame.show_page
        elif kind == "DisplayData":
            self.on_select_source(value)                         # -> MainFrame.show_source
        elif kind == "CreateDatabase" and value:                 # Chỉ Tag Number Database có trang
            self.on_select(value)
        else:
            log("NavigationPanel.on_tree_changed", "Mục này chưa có giao diện")
