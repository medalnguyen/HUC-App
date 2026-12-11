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
- Nút "Export Table Data": xuất các dòng chi tiết đã tích + dòng System/SubSystem chứa chúng,
  định dạng file theo ô chọn bên cạnh (scroll_file):
    * "Excel" -> .xlsx (huc/ui/excel_export.py): số/ngày giữ đúng kiểu, dòng nhóm tô màu, có AutoFilter.
    * "PDF"   -> .pdf A3 ngang (huc/ui/pdf_export.py): header 2 logo + tiêu đề + Cut off Date,
                 lặp tiêu đề bảng mỗi trang, footer "Page x of y".
- Dùng GridTableBase (bảng ảo): chỉ vẽ các dòng đang nhìn thấy -> hàng chục nghìn dòng vẫn mượt.
- Lọc kiểu Excel (huc/ui/excel_filter.py): bấm tiêu đề cột dữ liệu -> popup Sort / Clear Filter /
  Search / danh sách giá trị. Cột đang lọc có biểu tượng phễu.
    * Lọc theo dòng chi tiết; dòng nhóm (System/SubSystem) hiện nếu còn ít nhất 1 dòng con khớp.
    * Sort: sắp xếp các dòng chi tiết bên trong từng nhóm (không phá cấu trúc phân cấp).
    * Chọn tất cả / tích dòng nhóm / đếm / xuất CSV chỉ áp dụng cho các dòng đang hiển thị.
"""

from datetime import datetime

import wx
import wx.grid as gridlib                                        # Bảng dạng Excel

from huc import config
from huc.config import APP_TITLE, COLOR_BODY, DATA_SOURCES, PDF_HEADER_TITLE, PDF_SUBTITLES
from huc.logger import log
from huc import db
from huc.ui.excel_export import safe_sheet_name, write_excel
from huc.ui.pdf_export import write_pdf
from huc.ui.excel_filter import BLANK, ExcelFilterDialog, paint_filter_header, sort_key

LEVEL_COLUMN = "RowLevel"                                        # Tên cột dùng để phân cấp (không hiển thị)
CHK_OFF, CHK_ON, CHK_PART = "☐", "☑", "▣"                       # Ký hiệu ở tiêu đề cột checkbox
LEVEL_COLOURS = [wx.Colour(250, 248, 205),                       # Cấp nhóm 1 (System): vàng nhạt
                 wx.Colour(224, 255, 255)]                       # Cấp nhóm 2 (SubSystem): xanh nhạt


class CheckTable(gridlib.GridTableBase):
    """Bảng ảo: cột 0 là checkbox, các cột sau là dữ liệu SQL."""

    def __init__(self, columns=(), data=(), levels=None, raw=None):
        super().__init__()
        self.columns = list(columns)
        self.data = list(data)                                   # list các list chuỗi đã định dạng (hiển thị/lọc)
        self.raw = list(raw) if raw is not None else list(self.data)  # Giá trị gốc từ SQL (số, ngày...) -> xuất Excel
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

        self.is_leaf = [self.end[i] == i + 1 for i in range(n)]  # Dòng chi tiết = không có dòng con
        self.leaves = [i for i in range(n) if self.is_leaf[i]]
        self.groups = [i for i in range(n) if not self.is_leaf[i]]
        self.children = {g: [] for g in self.groups}             # Con trực tiếp của từng dòng nhóm
        for i in range(n):
            if self.parent[i] != -1:
                self.children[self.parent[i]].append(i)

        # Bộ lọc: {chỉ số cột dữ liệu: set giá trị được giữ}. rows: dòng grid -> chỉ số trong self.data
        self.filters = {}
        self.shown = [True] * n
        self.rows = list(range(n))

        # Thuộc tính màu cho các dòng nhóm (tạo 1 lần, dùng lại cho mọi ô)
        group_levels = sorted({self.levels[i] for i in range(n) if self.end[i] > i + 1})
        bold = wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT).Bold()
        self.level_attr = {}
        for k, lv in enumerate(group_levels):
            attr = gridlib.GridCellAttr()
            attr.SetBackgroundColour(LEVEL_COLOURS[k % len(LEVEL_COLOURS)])
            attr.SetFont(bold)
            self.level_attr[lv] = attr
        self.group_rank = {lv: k for k, lv in enumerate(group_levels)}  # Cấp nhóm 0 = System, 1 = SubSystem...

    # ---- Các hàm bắt buộc của GridTableBase ----
    def GetNumberRows(self):
        return len(self.rows)                                    # Chỉ các dòng đang hiển thị (sau lọc)

    def GetNumberCols(self):
        return len(self.columns) + 1 if self.columns else 0      # +1 cho cột checkbox

    def IsEmptyCell(self, row, col):
        return False

    def GetValue(self, row, col):
        i = self.rows[row]
        if col == 0:
            return "1" if self.checked[i] else ""                # Bool renderer: "" = bỏ trống, "1" = tích
        return self.data[i][col - 1]

    def SetValue(self, row, col, value):
        pass                                                     # Chỉ xem, không sửa

    def GetTypeName(self, row, col):
        return gridlib.GRID_VALUE_BOOL if col == 0 else gridlib.GRID_VALUE_STRING

    def GetColLabelValue(self, col):
        return self.header_symbol() if col == 0 else str(self.columns[col - 1])

    def GetAttr(self, row, col, kind):
        attr = self.level_attr.get(self.levels[self.rows[row]])
        if attr is not None:
            attr.IncRef()                                        # Grid sẽ DecRef sau khi dùng
        return attr

    # ---- Logic chọn dòng (chỉ tác động lên dòng đang hiển thị) ----
    def _refresh_groups(self):
        """Dòng nhóm được tích khi TẤT CẢ dòng con đang hiển thị được tích (tính từ cấp sâu nhất lên)."""
        for g in reversed(self.groups):
            kids = [k for k in self.children[g] if self.shown[k]]
            self.checked[g] = bool(kids) and all(self.checked[k] for k in kids)

    def toggle(self, row):
        """Đảo trạng thái dòng thực row + các dòng con đang hiển thị, rồi cập nhật các dòng cha."""
        new_state = not self.checked[row]
        for i in range(row, self.end[row]):
            if self.shown[i]:
                self.checked[i] = new_state
        self._refresh_groups()

    def set_all(self, state):
        for i in self.rows:
            self.checked[i] = state
        self._refresh_groups()

    def visible_leaves(self):
        return [i for i in self.rows if self.is_leaf[i]]

    def count_checked_leaves(self):
        return sum(1 for i in self.rows if self.is_leaf[i] and self.checked[i])

    def checked_leaf_rows(self):
        """Dữ liệu các dòng chi tiết đang hiển thị và được tích (theo thứ tự trên grid)."""
        return [self.data[i] for i in self.rows if self.is_leaf[i] and self.checked[i]]

    def export_rows(self):
        """Dòng để xuất Excel (theo thứ tự trên grid): dòng chi tiết đang hiển thị + đã tích,
        kèm các dòng nhóm chứa chúng. Trả về (rows giá trị gốc, group_levels: None = dòng chi tiết)."""
        keep = set()
        for i in self.rows:
            if self.is_leaf[i] and self.checked[i]:
                keep.add(i)
                p = self.parent[i]
                while p != -1 and p not in keep:
                    keep.add(p)
                    p = self.parent[p]
        order = [i for i in self.rows if i in keep]
        levels = [None if self.is_leaf[i] else self.group_rank.get(self.levels[i], 0) for i in order]
        return [self.raw[i] for i in order], levels

    def header_symbol(self):
        c = self.count_checked_leaves()
        if c == 0:
            return CHK_OFF
        return CHK_ON if c == len(self.visible_leaves()) else CHK_PART

    # ---- Lọc / sắp xếp kiểu Excel (col = chỉ số cột dữ liệu, không tính cột checkbox) ----
    def cell(self, i, col):
        v = self.data[i][col]
        return v if v != "" else BLANK

    def passes(self, i, skip_col=None):
        return all(self.cell(i, c) in allowed for c, allowed in self.filters.items() if c != skip_col)

    def distinct_values(self, col):
        """Giá trị khác nhau của cột col trong các dòng chi tiết khớp các bộ lọc CỘT KHÁC (giống Excel)."""
        return sorted({self.cell(i, col) for i in self.leaves if self.passes(i, skip_col=col)}, key=sort_key)

    def apply_filters(self):
        """Tính lại danh sách dòng hiển thị: dòng chi tiết khớp lọc + toàn bộ dòng cha của nó."""
        n = len(self.data)
        shown = [False] * n
        for i in self.leaves:
            if self.passes(i):
                shown[i] = True
                p = self.parent[i]
                while p != -1 and not shown[p]:
                    shown[p] = True
                    p = self.parent[p]
        self.shown = shown
        self.rows = [i for i in range(n) if shown[i]]
        self._refresh_groups()

    def sort_by(self, col, desc):
        """Sắp xếp các dòng chi tiết liền nhau có cùng dòng cha (danh sách phẳng = sắp xếp toàn bộ)."""
        n = len(self.data)
        order = list(range(n))
        i = 0
        while i < n:
            if not self.is_leaf[i]:
                i += 1
                continue
            j = i
            while j < n and self.is_leaf[j] and self.parent[j] == self.parent[i]:
                j += 1
            run = range(i, j)
            blanks = [k for k in run if self.data[k][col] == ""]  # Ô trống luôn xếp cuối (giống Excel)
            vals = sorted((k for k in run if self.data[k][col] != ""),
                          key=lambda k: sort_key(self.data[k][col]), reverse=desc)
            order[i:j] = vals + blanks
            i = j
        # Dòng chi tiết đổi chỗ trong cùng nhóm -> parent/end/is_leaf giữ nguyên, chỉ hoán vị dữ liệu
        self.data = [self.data[k] for k in order]
        self.raw = [self.raw[k] for k in order]
        self.checked = [self.checked[k] for k in order]
        self.levels = [self.levels[k] for k in order]
        self.apply_filters()


class DisplayDataPanel(wx.Panel):
    def __init__(self, parent):
        log("DisplayDataPanel", "Tạo trang Display Data (grid rỗng, chờ chọn nguồn dữ liệu)")
        super().__init__(parent)
        self.SetBackgroundColour(COLOR_BODY)
        self.source_name = None                                  # Nguồn đang hiển thị

        self.title = wx.StaticText(self, label="Display Data - Dữ liệu mẫu")  # Lưu vào self để đổi chữ sau
        self.title.SetFont(wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))

        self.btn_export = wx.Button(self, label="Export Table Data")
        self.btn_clear_filters = wx.Button(self, label="Clean Filters")
        self.sel_label = wx.StaticText(self, label="")          # "Đã chọn x / y dòng"
        self.scroll_file = wx.Choice(self, choices=["Excel", "PDF"])   # Định dạng file khi bấm Export Table Data
        self.scroll_file.SetSelection(0)                        # Mặc định Excel

        self.grid = gridlib.Grid(self)
        self.table = CheckTable()                                # Bảng rỗng ban đầu
        self.grid.SetTable(self.table, takeOwnership=True)
        self.grid.EnableEditing(False)                           # Chỉ xem, không sửa
        self.grid.SetRowLabelSize(0)                             # Ẩn cột số thứ tự bên trái
        self.grid.SetSelectionMode(gridlib.Grid.GridSelectRows)  # Click 1 ô -> tô cả dòng
        self.grid.SetColLabelSize(26)                            # Đủ cao cho nút ▼ (16px)

        toolbar = wx.BoxSizer(wx.HORIZONTAL)
        toolbar.Add(self.btn_export, 0, wx.RIGHT, 4)
        toolbar.Add(self.scroll_file, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 12)
        toolbar.Add(self.btn_clear_filters, 0, wx.RIGHT, 12)
        toolbar.Add(self.sel_label, 0, wx.ALIGN_CENTER_VERTICAL)

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(self.title, 0, wx.ALL, 12)
        sizer.Add(toolbar, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        sizer.Add(self.grid, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        self.SetSizer(sizer)

        self.btn_export.Bind(wx.EVT_BUTTON, self.on_export)
        self.btn_clear_filters.Bind(wx.EVT_BUTTON, self.on_clear_filters)
        # Tự vẽ tiêu đề cột để thêm nút ▼ / phễu lọc
        self.grid.GetGridColLabelWindow().Bind(wx.EVT_PAINT, self.on_paint_col_labels)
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
        rows = [list(row) for row in rows]                       # Giữ giá trị gốc để xuất Excel đúng kiểu
        data = [["" if v is None else str(v) for v in row] for row in rows]  # NULL -> ô trống
        log("DisplayDataPanel.fill_grid",
            f"Đổ {len(data)} dòng x {len(columns)} cột lên grid "
            f"({'phân cấp theo ' + LEVEL_COLUMN if levels else 'danh sách phẳng'})")

        grid = self.grid
        grid.BeginBatch()                                        # Tạm dừng vẽ lại -> nhanh hơn
        self.table = CheckTable(columns, data, levels, raw=rows)
        grid.SetTable(self.table, takeOwnership=True)            # Thay bảng cũ (bảng cũ tự được giải phóng)
        grid.SetColSize(0, 32)                                   # Cột checkbox hẹp
        grid.EndBatch()
        if len(data) <= 1000:                                    # Nhiều dòng thì bỏ qua co cột (rất chậm)
            grid.AutoSizeColumns()
            grid.SetColSize(0, 32)
            for c in range(1, self.table.GetNumberCols()):       # Chừa chỗ cho nút ▼ ở tiêu đề
                grid.SetColSize(c, max(grid.GetColSize(c) + 22, 90))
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
        text = f"Select {t.count_checked_leaves():,} / {len(t.visible_leaves()):,} Rows"
        if t.filters:
            text += f"   (đang lọc: hiển thị {len(t.visible_leaves()):,} / {len(t.leaves):,} dòng)"
        self.sel_label.SetLabel(text)
        self.btn_export.Enable(t.count_checked_leaves() > 0)
        self.btn_clear_filters.Enable(bool(t.filters))
        self.Layout()

    def on_cell_click(self, event):
        if event.GetCol() == 0 and self.table.GetNumberRows():
            self.table.toggle(self.table.rows[event.GetRow()])   # Dòng grid -> dòng dữ liệu thật
            self.refresh_checks()
        else:
            event.Skip()                                         # Giữ hành vi chọn ô/dòng bình thường

    def on_label_click(self, event):
        col, row = event.GetCol(), event.GetRow()
        if col == 0 and row == -1 and self.table.GetNumberRows():
            select_all = self.table.header_symbol() != CHK_ON    # Đang chọn hết -> bỏ hết; còn lại -> chọn hết
            self.table.set_all(select_all)
            log("DisplayDataPanel.on_label_click", f"{'Chọn' if select_all else 'Bỏ chọn'} tất cả")
            self.refresh_checks()
        elif col > 0 and row == -1 and self.table.data:
            self.open_filter(col)
        else:
            event.Skip()

    # ------------------------------------------------------------------
    # Lọc kiểu Excel
    # ------------------------------------------------------------------
    def on_paint_col_labels(self, event):
        filters = self.table.filters
        paint_filter_header(self.grid,
                            has_button=lambda c: c > 0,           # Cột checkbox không có nút lọc
                            is_filtered=lambda c: (c - 1) in filters)

    def open_filter(self, grid_col):
        """Mở popup lọc cho cột grid_col (cột dữ liệu = grid_col - 1)."""
        t = self.table
        col = grid_col - 1
        values = t.distinct_values(col)
        checked = t.filters.get(col, set(values))

        x, _ = self.grid.CalcScrolledPosition(self.grid.GetColLeft(grid_col), 0)
        pos = self.grid.GetGridColLabelWindow().ClientToScreen((x, self.grid.GetColLabelSize()))

        dlg = ExcelFilterDialog(self, values, checked, pos, col in t.filters)
        try:
            if dlg.ShowModal() != wx.ID_OK:
                return
            old_rows = t.GetNumberRows()
            name = t.columns[col]
            with wx.BusyCursor():
                if dlg.sort_order:
                    t.sort_by(col, desc=(dlg.sort_order == "desc"))
                    log("DisplayDataPanel.open_filter", f"Sắp xếp cột '{name}' {dlg.sort_order}")
                else:
                    if dlg.checked >= set(values):               # Chọn hết -> bỏ lọc cột này
                        t.filters.pop(col, None)
                    else:
                        t.filters[col] = set(dlg.checked)
                    t.apply_filters()
                    log("DisplayDataPanel.open_filter",
                        f"Lọc cột '{name}': {len(t.filters.get(col, values))}/{len(values)} giá trị, "
                        f"hiển thị {t.GetNumberRows():,} dòng")
                self.refresh_rows(old_rows)
        finally:
            dlg.Destroy()

    def on_clear_filters(self, event):
        t = self.table
        if not t.filters:
            return
        old_rows = t.GetNumberRows()
        t.filters.clear()
        t.apply_filters()
        log("DisplayDataPanel.on_clear_filters", "Xóa tất cả bộ lọc")
        self.refresh_rows(old_rows)

    def refresh_rows(self, old_rows):
        """Báo cho grid biết số dòng của bảng ảo đã thay đổi (sau lọc/sắp xếp) rồi vẽ lại."""
        grid, t = self.grid, self.table
        new_rows = t.GetNumberRows()
        grid.BeginBatch()
        if new_rows < old_rows:
            grid.ProcessTableMessage(gridlib.GridTableMessage(
                t, gridlib.GRIDTABLE_NOTIFY_ROWS_DELETED, new_rows, old_rows - new_rows))
        elif new_rows > old_rows:
            grid.ProcessTableMessage(gridlib.GridTableMessage(
                t, gridlib.GRIDTABLE_NOTIFY_ROWS_APPENDED, new_rows - old_rows))
        grid.ClearSelection()
        grid.EndBatch()
        grid.Scroll(-1, 0)                                       # Về đầu bảng, giữ vị trí cuộn ngang
        self.refresh_checks()

    def get_checked_rows(self):
        """Trả về (columns, rows) của các dòng chi tiết đang được tích - dùng cho chức năng khác sau này."""
        return self.table.columns, self.table.checked_leaf_rows()

    # Định dạng file: (đuôi, chữ cho hộp thoại Lưu, thư viện cần, hàm ghi file)
    EXPORT_FORMATS = {
        "Excel": (".xlsx", "Excel (*.xlsx)|*.xlsx", "openpyxl", "_write_excel_file"),
        "PDF": (".pdf", "PDF (*.pdf)|*.pdf", "reportlab pillow", "_write_pdf_file"),
    }

    def on_export(self, event):
        """Nút "Export Table Data": xuất các dòng đã tích (kèm dòng System/SubSystem chứa chúng)
        ra Excel hoặc PDF tùy lựa chọn ở scroll_file."""
        kind = self.scroll_file.GetStringSelection() or "Excel"
        ext, wildcard, packages, writer = self.EXPORT_FORMATS[kind]
        t = self.table
        rows, group_levels = t.export_rows()
        n_detail = sum(1 for lv in group_levels if lv is None)
        if not n_detail:
            wx.MessageBox("Chưa chọn dòng nào.", APP_TITLE, wx.OK | wx.ICON_INFORMATION, self)
            return
        source = self.source_name or "Data"
        default_name = f"{source.replace(' ', '_')}_{datetime.now():%Y%m%d_%H%M}{ext}"
        with wx.FileDialog(self, f"Lưu file {kind}", wildcard=wildcard, defaultFile=default_name,
                           style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            path = dlg.GetPath()
        if not path.lower().endswith(ext):
            path += ext
        try:
            with wx.BusyCursor():
                getattr(self, writer)(path, t.columns, rows, group_levels, source)
        except ImportError as e:
            log("DisplayDataPanel.on_export", f"LỖI: {e}")
            wx.MessageBox(f"Thiếu thư viện để xuất {kind}.\nCài bằng lệnh:  pip install {packages}",
                          "Lỗi", wx.OK | wx.ICON_ERROR, self)
            return
        except OSError as e:                                     # File đang mở, không có quyền ghi...
            log("DisplayDataPanel.on_export", f"LỖI: {e}")
            wx.MessageBox(f"Không ghi được file (file có đang mở trong chương trình khác?):\n{e}",
                          "Lỗi", wx.OK | wx.ICON_ERROR, self)
            return
        log("DisplayDataPanel.on_export",
            f"Đã xuất {kind}: {n_detail} dòng chi tiết ({len(rows)} dòng) -> {path}")
        wx.MessageBox(f"Đã xuất {n_detail:,} dòng ra:\n{path}", APP_TITLE, wx.OK | wx.ICON_INFORMATION, self)

    def _write_excel_file(self, path, columns, rows, group_levels, source):
        write_excel(path, columns, rows, group_levels, sheet_name=safe_sheet_name(source))

    def _write_pdf_file(self, path, columns, rows, group_levels, source):
        write_pdf(path, columns, rows, group_levels,
                  title=PDF_HEADER_TITLE,
                  subtitle=PDF_SUBTITLES.get(source, source),
                  logo_left=config.ICON_TITLE,                   # Logo giống header app (đổi trong Settings)
                  logo_right=config.ICON_TOOLBAR)
