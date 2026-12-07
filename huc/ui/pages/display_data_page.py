# -*- coding: utf-8 -*-
"""Trang 3: Display Data - hiển thị một bảng SQL Server lên Grid."""

import wx
import wx.grid as gridlib                                        # Bảng dạng Excel

from huc.config import APP_TITLE, COLOR_BODY, DATA_SOURCES
from huc.logger import log
from huc import db


class DisplayDataPanel(wx.Panel):
    def __init__(self, parent):
        log("DisplayDataPanel", "Tạo trang Display Data (grid rỗng, chờ chọn nguồn dữ liệu)")
        super().__init__(parent)
        self.SetBackgroundColour(COLOR_BODY)

        self.title = wx.StaticText(self, label="Display Data - Dữ liệu mẫu")  # Lưu vào self để đổi chữ sau
        self.title.SetFont(wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))

        self.grid = gridlib.Grid(self)
        self.grid.CreateGrid(0, 0)                               # Ban đầu 0 dòng, 0 cột
        self.grid.EnableEditing(False)                           # Chỉ xem, không sửa

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(self.title, 0, wx.ALL, 12)
        sizer.Add(self.grid, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        self.SetSizer(sizer)

    def fill_grid(self, columns, rows):
        """Đổ dữ liệu (tên cột + các dòng) lên grid."""
        log("DisplayDataPanel.fill_grid", f"Đổ {len(rows)} dòng x {len(columns)} cột lên grid")
        grid = self.grid
        grid.BeginBatch()                                        # Tạm dừng vẽ lại -> nhanh hơn nhiều
        if grid.GetNumberRows():
            grid.DeleteRows(0, grid.GetNumberRows())             # Xóa dòng cũ
        if grid.GetNumberCols():
            grid.DeleteCols(0, grid.GetNumberCols())             # Xóa cột cũ
        grid.AppendCols(len(columns))
        grid.AppendRows(len(rows))
        for c, name in enumerate(columns):
            grid.SetColLabelValue(c, str(name))                  # Tên cột
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                grid.SetCellValue(r, c, "" if value is None else str(value))  # NULL -> ô trống
        grid.EndBatch()                                          # Vẽ lại 1 lần
        if len(rows) <= 1000:                                    # Nhiều dòng thì bỏ qua co cột (rất chậm)
            grid.AutoSizeColumns()

    def load_source(self, name):
        """Sự kiện 3: tải dữ liệu của nhánh được chọn từ SQL Server lên grid."""
        log("DisplayDataPanel.load_source", f"Yêu cầu tải nguồn '{name}'")
        frame = wx.GetTopLevelParent(self)                       # MainFrame (để dùng status bar)
        query = DATA_SOURCES[name]
        if query is None:
            wx.MessageBox(f"Chưa cấu hình bảng dữ liệu cho {name}.", APP_TITLE,
                          wx.OK | wx.ICON_INFORMATION, frame)
            return

        frame.SetStatusText(f"Đang tải {name} từ SQL Server...")
        try:
            with wx.BusyCursor():                                # Con trỏ đồng hồ cát trong lúc chờ
                columns, rows = db.query_sql_server(query)
        except Exception as e:                                   # Mất kết nối, sai tên bảng, ...
            log("DisplayDataPanel.load_source", f"LỖI: {e}")
            wx.MessageBox(f"Lỗi khi đọc dữ liệu từ SQL Server:\n{e}\n\n"
                          "Kiểm tra lại: SQL Server đang chạy, instance đúng, "
                          "và tài khoản Windows có quyền truy cập.",
                          "Lỗi", wx.OK | wx.ICON_ERROR, frame)
            frame.SetStatusText("Lỗi tải dữ liệu từ SQL Server")
            return

        self.fill_grid(columns, rows)
        self.title.SetLabel(f"Display Data - {name}")
        frame.SetStatusText(f"Đã tải {len(rows):,} dòng từ SQL Server: {name}")  # {:,} = ngăn cách hàng nghìn
