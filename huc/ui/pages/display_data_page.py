# -*- coding: utf-8 -*-
"""Trang 3: Display Data - hiển thị một bảng SQL Server lên Grid có cột checkbox chọn dòng.

Cách hoạt động (giống cs_checkbox_grid.py):
- Cột đầu tiên là checkbox.
- Nếu kết quả SQL có cột "RowLevel" (vd. vw_CS_status, vw_CertificationReport):
    * Cột RowLevel được ẩn, dùng để biết dòng nào là System / SubSystem / chi tiết.
    * Tích dòng System/SubSystem -> chọn/bỏ chọn tất cả dòng con bên dưới.
    * Tích dòng chi tiết -> dòng cha tự cập nhật (cha được tích khi TẤT CẢ con được tích).
    * Dòng nhóm được tô màu + chữ đậm (cấp 1 vàng, cấp 2 xanh nhạt).
  Nếu không có RowLevel (vd. Punch List, FTP) -> danh sách phẳng, tích từng dòng.
- Bấm ô tiêu đề cột checkbox: chọn tất cả / bỏ chọn tất cả
  (☐ chưa chọn, ☑ chọn hết, ▣ chọn một phần).
- Nút "Xuất CSV dòng đã chọn": chỉ xuất dòng chi tiết đã tích (bỏ dòng nhóm).
- Dùng GridTableBase (bảng ảo): chỉ vẽ các dòng đang nhìn thấy -> hàng chục nghìn dòng vẫn mượt.
"""

import csv

import wx
import wx.grid as gridlib                                        # Bảng dạng Excel

from huc.config import APP_TITLE, COLOR_BODY, DATA_SOURCES
from huc.logger import log
from huc import db

LEVEL_COLUMN = "RowLevel"                                        # Tên cột dùng để phân cấp (không hiển thị)
CHK_OFF, CHK_ON, CHK_PART = "☐", "☑", "▣"                       # Ký hiệu ở tiêu đề cột checkbox
LEVEL_COLOURS = [wx.Colour(250, 248, 205),                       # Cấp nhóm 1 (System): vàng nhạt
                 wx.Colour(224, 255, 255)]                       # Cấp nhóm 2 (SubSystem): xanh nhạt


class CheckTable(gridlib.GridTableBase):
    """Bảng ảo: cột 0 là checkbox, các cột sau là dữ liệu SQL."""

    def __init__(self, columns=(), data=(), levels=None):
        super().__init__()
        self.columns = list(columns)
        self.data = list(data)                                   # list các list chuỗi đã định dạng
        n = len(self.data)
        self.levels = list(levels) if levels else [0] * n        # Không có RowLevel -> tất cả cùng cấp
        self.checked = [False] * n

        # parent[i]: dòng cha gần nhất (-1 = không có)
        # end[i]   : chỉ số (không bao gồm) kết thúc nhóm con của dòng i
        # Dựa vào thứ tự ORDER BY: dòng con nằm ngay sau dòng cha và có RowLevel lớn hơn.
        self.parent = [-1] * n
        self.end = [0] * n
        stack = []
        for i, lv in enumerate(self.levels):
            while stack and self.levels[stack[-1]] >= lv:        # Gặp dòng cùng cấp/cấp cao hơn -> đóng nhóm
                self.end[stack.pop()] = i
            self.parent[i] = stack[-1] if stack else -1
            stack.append(i)
        for s in stack:
            self.end[s] = n

        self.leaves = [i for i in range(n) if self.end[i] == i + 1]  # Dòng chi tiết = không có dòng con

        # Thuộc tính màu cho các dòng nhóm (tạo 1 lần, dùng lại cho mọi ô)
        group_levels = sorted({self.levels[i] for i in range(n) if self.end[i] > i + 1})
        bold = wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT).Bold()
        self.level_attr = {}
        for k, lv in enumerate(group_levels):
            attr = gridlib.GridCellAttr()
            attr.SetBackgroundColour(LEVEL_COLOURS[k % len(LEVEL_COLOURS)])
            attr.SetFont(bold)
            self.level_attr[lv] = attr

    # ---- Các hàm bắt buộc của GridTableBase ----
    def GetNumberRows(self):
        return len(self.data)

    def GetNumberCols(self):
        return len(self.columns) + 1 if self.columns else 0      # +1 cho cột checkbox

    def IsEmptyCell(self, row, col):
        return False

    def GetValue(self, row, col):
        if col == 0:
            return "1" if self.checked[row] else ""              # Bool renderer: "" = bỏ trống, "1" = tích
        return self.data[row][col - 1]

    def SetValue(self, row, col, value):
        pass                                                     # Chỉ xem, không sửa

    def GetTypeName(self, row, col):
        return gridlib.GRID_VALUE_BOOL if col == 0 else gridlib.GRID_VALUE_STRING

    def GetColLabelValue(self, col):
        return self.header_symbol() if col == 0 else str(self.columns[col - 1])

    def GetAttr(self, row, col, kind):
        attr = self.level_attr.get(self.levels[row])
        if attr is not None:
            attr.IncRef()                                        # Grid sẽ DecRef sau khi dùng
        return attr

    # ---- Logic chọn dòng ----
    def toggle(self, row):
        """Đảo trạng thái dòng row + tất cả dòng con, rồi cập nhật các dòng cha."""
        new_state = not self.checked[row]
        for i in range(row, self.end[row]):
            self.checked[i] = new_state
        p = self.parent[row]
        while p != -1:
            self.checked[p] = all(self.checked[p + 1:self.end[p]])
            p = self.parent[p]

    def set_all(self, state):
        self.checked = [state] * len(self.data)

    def count_checked_leaves(self):
        return sum(1 for i in self.leaves if self.checked[i])

    def checked_leaf_rows(self):
        """Danh sách dữ liệu các dòng chi tiết đang được tích."""
        return [self.data[i] for i in self.leaves if self.checked[i]]

    def header_symbol(self):
        c = self.count_checked_leaves()
        if c == 0:
            return CHK_OFF
        return CHK_ON if c == len(self.leaves) else CHK_PART


class DisplayDataPanel(wx.Panel):
    def __init__(self, parent):
        log("DisplayDataPanel", "Tạo trang Display Data (grid rỗng, chờ chọn nguồn dữ liệu)")
        super().__init__(parent)
        self.SetBackgroundColour(COLOR_BODY)
        self.source_name = None                                  # Nguồn đang hiển thị

        self.title = wx.StaticText(self, label="Display Data - Dữ liệu mẫu")  # Lưu vào self để đổi chữ sau
        self.title.SetFont(wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))

        self.btn_export = wx.Button(self, label="Xuất CSV dòng đã chọn")
        self.sel_label = wx.StaticText(self, label="")          # "Đã chọn x / y dòng"

        self.grid = gridlib.Grid(self)
        self.table = CheckTable()                                # Bảng rỗng ban đầu
        self.grid.SetTable(self.table, takeOwnership=True)
        self.grid.EnableEditing(False)                           # Chỉ xem, không sửa
        self.grid.SetRowLabelSize(0)                             # Ẩn cột số thứ tự bên trái
        self.grid.SetSelectionMode(gridlib.Grid.GridSelectRows)  # Click 1 ô -> tô cả dòng

        toolbar = wx.BoxSizer(wx.HORIZONTAL)
        toolbar.Add(self.btn_export, 0, wx.RIGHT, 12)
        toolbar.Add(self.sel_label, 0, wx.ALIGN_CENTER_VERTICAL)

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(self.title, 0, wx.ALL, 12)
        sizer.Add(toolbar, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        sizer.Add(self.grid, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        self.SetSizer(sizer)

        self.btn_export.Bind(wx.EVT_BUTTON, self.on_export)
        self.grid.Bind(gridlib.EVT_GRID_CELL_LEFT_CLICK, self.on_cell_click)
        self.grid.Bind(gridlib.EVT_GRID_LABEL_LEFT_CLICK, self.on_label_click)
        self.update_selection_info()

    # ------------------------------------------------------------------
    # Đổ dữ liệu
    # ------------------------------------------------------------------
    def fill_grid(self, columns, rows):
        """Đổ dữ liệu (tên cột + các dòng) lên grid. Có cột RowLevel -> dùng để phân cấp và ẩn đi."""
        columns = [str(c) for c in columns]
        levels = None
        if LEVEL_COLUMN in columns:
            k = columns.index(LEVEL_COLUMN)
            levels = [row[k] if row[k] is not None else 99 for row in rows]  # NULL -> coi là dòng chi tiết
            columns = columns[:k] + columns[k + 1:]
            rows = [list(row[:k]) + list(row[k + 1:]) for row in rows]
        data = [["" if v is None else str(v) for v in row] for row in rows]  # NULL -> ô trống
        log("DisplayDataPanel.fill_grid",
            f"Đổ {len(data)} dòng x {len(columns)} cột lên grid "
            f"({'phân cấp theo ' + LEVEL_COLUMN if levels else 'danh sách phẳng'})")

        grid = self.grid
        grid.BeginBatch()                                        # Tạm dừng vẽ lại -> nhanh hơn
        self.table = CheckTable(columns, data, levels)
        grid.SetTable(self.table, takeOwnership=True)            # Thay bảng cũ (bảng cũ tự được giải phóng)
        grid.SetColSize(0, 32)                                   # Cột checkbox hẹp
        grid.EndBatch()
        if len(data) <= 1000:                                    # Nhiều dòng thì bỏ qua co cột (rất chậm)
            grid.AutoSizeColumns()
            grid.SetColSize(0, 32)
        else:
            for c in range(1, self.table.GetNumberCols()):
                grid.SetColSize(c, 140)
        grid.ForceRefresh()
        grid.Scroll(0, 0)                                        # Về đầu bảng
        self.update_selection_info()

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
        self.source_name = name
        self.title.SetLabel(f"Display Data - {name}")
        frame.SetStatusText(f"Đã tải {len(rows):,} dòng từ SQL Server: {name}")  # {:,} = ngăn cách hàng nghìn

    # ------------------------------------------------------------------
    # Checkbox
    # ------------------------------------------------------------------
    def refresh_checks(self):
        """Vẽ lại ô checkbox + ký hiệu ở tiêu đề cột."""
        self.grid.ForceRefresh()
        self.grid.GetGridColLabelWindow().Refresh()
        self.update_selection_info()

    def update_selection_info(self):
        t = self.table
        self.sel_label.SetLabel(f"Đã chọn {t.count_checked_leaves():,} / {len(t.leaves):,} dòng")
        self.btn_export.Enable(t.count_checked_leaves() > 0)
        self.Layout()

    def on_cell_click(self, event):
        if event.GetCol() == 0 and self.table.GetNumberRows():
            self.table.toggle(event.GetRow())
            self.refresh_checks()
        else:
            event.Skip()                                         # Giữ hành vi chọn ô/dòng bình thường

    def on_label_click(self, event):
        if event.GetCol() == 0 and event.GetRow() == -1 and self.table.GetNumberRows():
            select_all = self.table.header_symbol() != CHK_ON    # Đang chọn hết -> bỏ hết; còn lại -> chọn hết
            self.table.set_all(select_all)
            log("DisplayDataPanel.on_label_click", f"{'Chọn' if select_all else 'Bỏ chọn'} tất cả")
            self.refresh_checks()
        else:
            event.Skip()

    def get_checked_rows(self):
        """Trả về (columns, rows) của các dòng chi tiết đang được tích - dùng cho chức năng khác sau này."""
        return self.table.columns, self.table.checked_leaf_rows()

    def on_export(self, event):
        columns, rows = self.get_checked_rows()
        if not rows:
            wx.MessageBox("Chưa chọn dòng nào.", APP_TITLE, wx.OK | wx.ICON_INFORMATION, self)
            return
        default_name = f"{(self.source_name or 'data').replace(' ', '_')}_selected.csv"
        with wx.FileDialog(self, "Lưu CSV", wildcard="CSV (*.csv)|*.csv", defaultFile=default_name,
                           style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            path = dlg.GetPath()
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig: Excel đọc đúng tiếng Việt
                writer = csv.writer(f)
                writer.writerow(columns)
                writer.writerows(rows)
        except OSError as e:                                     # File đang mở trong Excel, không có quyền ghi...
            log("DisplayDataPanel.on_export", f"LỖI: {e}")
            wx.MessageBox(f"Không ghi được file:\n{e}", "Lỗi", wx.OK | wx.ICON_ERROR, self)
            return
        log("DisplayDataPanel.on_export", f"Đã xuất {len(rows)} dòng -> {path}")
        wx.MessageBox(f"Đã xuất {len(rows):,} dòng ra:\n{path}", APP_TITLE, wx.OK | wx.ICON_INFORMATION, self)
