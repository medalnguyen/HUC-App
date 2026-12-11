# -*- coding: utf-8 -*-
"""Khung giao diện DÙNG CHUNG cho các trang nhập liệu "Create Database".

4 trang (Project, System/Subsystem, Checksheet Type, Tag Number) có cùng bố cục:

    ┌ Tiêu đề trang ─────────────────────────────────────────────────────────┐
    │ ⚠ (dòng báo lỗi database, chỉ hiện khi có lỗi)                         │
    │ ┌ Khung NHẬP (INPUT_BOX_LABEL) ──────────┐ ┌ Khung PHỤ (RIGHT_BOX) ──┐ │
    │ │ Nhãn 1: [ô nhập]                       │ │ No | Cột A | Cột B      │ │
    │ │ Nhãn 2: [dropdown]                     │ │                          │ │
    │ │                 [Add] [Delete] [Modify]│ │                          │ │
    │ └────────────────────────────────────────┘ │                          │ │
    │ ┌ Khung HIỂN THỊ (DISPLAY_BOX_LABEL) ────┐ │                          │ │
    │ │ Column:[▼] [giá trị lọc] [Filter][Load]│ │                          │ │
    │ │ (bảng dữ liệu từ LIST_QUERY)           │ │ [Nút 1] [Nút 2]          │ │
    │ └────────────────────────────────────────┘ └──────────────────────────┘ │
    └─────────────────────────────────────────────────────────────────────────┘
          cột trái : cột phải = 3 : 2

LỌC DỮ LIỆU Ở KHUNG HIỂN THỊ (giống AutoFilter của Excel, xem huc/ui/excel_filter.py):
    - Bấm tiêu đề cột -> popup Sort A→Z / Z→A, Clear Filter, Search, chọn giá trị -> OK.
      Cột đang lọc có biểu tượng phễu xanh ở tiêu đề.
    - Thanh lọc nhanh: chọn Column + gõ chữ + Filter -> giữ các dòng có chứa chữ đó
      (không phân biệt hoa/thường); ô trống + Filter -> bỏ lọc cột đó.
    - Load: tải lại dữ liệu từ SQL và xóa mọi bộ lọc.

CÁCH TẠO TRANG MỚI: kế thừa DatabaseFormPanel và chỉ khai báo các thuộc tính
viết HOA bên dưới (TITLE, FIELDS, LIST_QUERY...). Không cần viết lại bố cục.
Muốn nút làm việc thật -> ghi đè (override) hàm on_add / on_delete / ... trong trang con.
"""

import wx

from huc.config import APP_TITLE, COLOR_BODY
from huc.logger import log
from huc import db
from huc.ui.excel_filter import BLANK, ExcelFilterDialog, get_icon, sort_key

IMG_DROPDOWN, IMG_FILTERED = 0, 1                       # Vị trí icon trong image list của bảng hiển thị


class DatabaseFormPanel(wx.Panel):
    # ------------------------------------------------------------------
    # CẤU HÌNH - trang con ghi đè các giá trị này
    # ------------------------------------------------------------------
    TITLE = "Database"                                  # Tiêu đề trang

    INPUT_BOX_LABEL = "Input"                           # Tiêu đề khung nhập
    # Mỗi ô nhập là 1 dict:
    #   label  : chữ hiển thị bên trái
    #   attr   : tên biến sẽ tạo (vd. "txt_tag_number" -> self.txt_tag_number)
    #   type   : "text" (ô gõ chữ) hoặc "choice" (dropdown)
    #   choices: (chỉ với choice) danh sách cố định, vd. ["A", "B"]
    #   source : (chỉ với choice) lấy từ DB: (tên cột, tên bảng) -> db.get_distinct_values
    FIELDS = []
    INPUT_BUTTONS = ("Add", "Delete", "Modify")         # Nhãn 3 nút -> on_add, on_delete, on_modify

    DISPLAY_BOX_LABEL = "Display"                       # Tiêu đề khung hiển thị
    LIST_QUERY = None                                   # Câu SELECT đổ vào bảng; None = chưa có bảng
    FILTER_SOURCE = None                                # Tên bảng/view để lấy danh sách cột cho dropdown "Column"

    RIGHT_BOX_LABEL = "Additional Information"          # Tiêu đề khung phải
    # Kiểu khung phải:
    #   "State 1": bảng nhập tay  -> cột "No" + RIGHT_COLUMNS, kèm 2 nút RIGHT_BUTTONS
    #   "State 2": bảng chỉ xem   -> đổ kết quả câu SQL RIGHT_QUERY, không có nút
    INTERFACE = "State 1"                               # Mặc định -> trang nào không khai báo vẫn chạy (vd. Tag Number)
    RIGHT_COLUMNS = ("Item", "Status")                  # (State 1) TÊN các cột - phải là tuple/list, KHÔNG phải câu SQL
    RIGHT_BUTTONS = ("Add", "Save Changes")             # (State 1) Nhãn 2 nút -> on_right_add, on_right_save
    RIGHT_QUERY = None                                  # (State 2) Câu SELECT đổ vào bảng phải

    NO_COL_WIDTH = 40                                   # Độ rộng cố định cột "No" (px)

    # ------------------------------------------------------------------
    # DỰNG GIAO DIỆN (trang con KHÔNG cần sửa phần này)
    # ------------------------------------------------------------------
    def __init__(self, parent):
        name = type(self).__name__                      # Tên class con, vd. "ProjectPanel" -> dùng cho log
        log(name, f"Bắt đầu tạo trang {self.TITLE}")
        super().__init__(parent)
        self.SetBackgroundColour(COLOR_BODY)
        self._db_errors = []                            # Gom lỗi DB khi dựng trang, hiện 1 lần ở dòng cảnh báo

        title = wx.StaticText(self, label=self.TITLE)
        title.SetFont(wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))

        info = self._build_input_box()                  # Khung nhập
        cols = self._build_display_box()                # Khung hiển thị
        self._build_right_box()                         # Khung phải -> self.right_info

        left = wx.BoxSizer(wx.VERTICAL)                 # Cột trái: 2 khung xếp dọc
        left.Add(info, 0, wx.EXPAND)
        left.Add(cols, 1, wx.EXPAND | wx.TOP, 12)

        content = wx.BoxSizer(wx.HORIZONTAL)            # Cột trái : cột phải = 3 : 2
        content.Add(left, 3, wx.EXPAND | wx.RIGHT, 12)
        content.Add(self.right_info, 2, wx.EXPAND)

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(title, 0, wx.ALL, 12)
        if self._db_errors:                             # Có lỗi DB -> hiện 1 dòng đỏ thay vì bật nhiều hộp thoại
            warn = wx.StaticText(self, label="⚠ Không đọc được database, một số danh sách đang trống: "
                                             + self._db_errors[0].splitlines()[0][:150])
            warn.SetForegroundColour(wx.RED)
            sizer.Add(warn, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        sizer.Add(content, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 12)
        self.SetSizer(sizer)
        log(name, f"Đã tạo xong trang {self.TITLE}")

    def _build_input_box(self):
        """Khung nhập: các ô theo FIELDS + 3 nút."""
        info = wx.StaticBoxSizer(wx.VERTICAL, self, self.INPUT_BOX_LABEL)
        box = info.GetStaticBox()                       # Parent cho các control trong khung

        form = wx.FlexGridSizer(cols=2, vgap=8, hgap=10)  # nhãn | ô nhập
        form.AddGrowableCol(1)
        self.inputs = {}                                # {attr: control} -> lấy giá trị hàng loạt bằng get_form_values()
        for field in self.FIELDS:
            ctrl = self._make_field(box, field)
            setattr(self, field["attr"], ctrl)          # Tạo biến self.<attr> (vd. self.txt_tag_number)
            self.inputs[field["attr"]] = ctrl
            form.Add(wx.StaticText(box, label=field["label"]), 0, wx.ALIGN_CENTER_VERTICAL)
            form.Add(ctrl, 1, wx.EXPAND)

        btn_row = wx.BoxSizer(wx.HORIZONTAL)
        btn_row.AddStretchSpacer()                      # Đẩy nút sang phải
        handlers = (self.on_add, self.on_delete, self.on_modify)
        for i, (label, handler) in enumerate(zip(self.INPUT_BUTTONS, handlers)):
            btn = wx.Button(box, label=label)
            btn.Bind(wx.EVT_BUTTON, handler)
            btn_row.Add(btn, 0, wx.RIGHT if i < len(self.INPUT_BUTTONS) - 1 else 0, 6)

        info.Add(form, 0, wx.EXPAND | wx.ALL, 10)
        info.Add(btn_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        return info

    def _make_field(self, parent, field):
        """Tạo 1 control theo khai báo trong FIELDS."""
        kind = field.get("type", "text")                # Không khai báo type -> mặc định ô chữ
        if kind == "choice":
            if "source" in field:                       # Lấy danh sách từ DB
                column, table = field["source"]
                choices = self._safe_db(db.get_distinct_values, column, table, default=[])
            else:                                       # Danh sách cố định
                choices = list(field.get("choices", []))
            ctrl = wx.Choice(parent, choices=choices)
            ctrl.SetMinSize((80, -1))
            return ctrl
        if kind == "text":
            return wx.TextCtrl(parent)                  # Ô gõ chữ
        if kind == "file":
            ctrl = wx.FilePickerCtrl(
                parent,                                 # parent (tham số của hàm), KHÔNG phải panel
                message=field.get("message", "Chọn file"),
                wildcard=field.get("wildcard", "Tất cả (*.*)|*.*"),
                style=wx.FLP_OPEN | wx.FLP_FILE_MUST_EXIST | wx.FLP_USE_TEXTCTRL,
            )
            ctrl.Bind(wx.EVT_FILEPICKER_CHANGED, self.on_file_changed)   # Gắn sự kiện chọn file
            if ctrl.GetTextCtrl():
                ctrl.GetTextCtrl().SetEditable(False)   # Chỉ cho chọn bằng nút Browse
            return ctrl
        raise ValueError(f"FIELDS: type '{kind}' của ô '{field['label']}' không hợp lệ "
                         "(chỉ nhận: text / choice / file)")

    def on_file_changed(self, event):
        """Người dùng vừa chọn file (bằng nút Browse hoặc gõ đường dẫn hợp lệ)."""
        path = event.GetPath()                          # Đường dẫn đầy đủ, lấy từ chính sự kiện
        log(type(self).__name__, f"Đã chọn file: {path}")
        event.Skip()

    def _build_display_box(self):
        """Khung hiển thị: thanh lọc + bảng dữ liệu LIST_QUERY."""
        cols = wx.StaticBoxSizer(wx.VERTICAL, self, self.DISPLAY_BOX_LABEL)
        box = cols.GetStaticBox()

        self.list_cols = wx.ListCtrl(box, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self.list_cols.SetMinSize((150, 100))
        images = wx.ImageList(16, 16)                   # Icon ▼ / phễu ở tiêu đề cột
        images.Add(get_icon("dropdown"))
        images.Add(get_icon("dropdown_filtered"))
        self.list_cols.AssignImageList(images, wx.IMAGE_LIST_SMALL)
        self.list_cols.Bind(wx.EVT_LIST_COL_CLICK, self.on_display_col_click)
        self.display_columns = []                       # Tên cột của bảng hiển thị
        self.display_rows = []                          # TẤT CẢ dòng (list chuỗi), kể cả dòng đang bị lọc
        self.display_filters = {}                       # {chỉ số cột: set giá trị được giữ}
        if self.LIST_QUERY:
            self._load_list(self.list_cols, self.LIST_QUERY, show_dialog=False)
        else:
            log(type(self).__name__, "LIST_QUERY = None -> bảng hiển thị để trống")

        column_names = (self._safe_db(db.get_view_columns, self.FILTER_SOURCE, default=[])
                        if self.FILTER_SOURCE else [])
        self.sta_txt = wx.StaticText(box, label="Column:")
        self.cmb_col_name = wx.Choice(box, choices=column_names)   # Dropdown chọn cột cần lọc
        self.cmb_col_name.SetMinSize((80, -1))
        self.txt_col_name = wx.TextCtrl(box, style=wx.TE_PROCESS_ENTER)   # Giá trị cần lọc
        self.txt_col_name.SetHint("Giá trị cần lọc")
        self.txt_col_name.Bind(wx.EVT_TEXT_ENTER, self.on_filter)          # Enter = bấm Filter
        btn_filter = wx.Button(box, label="Filter")
        btn_load = wx.Button(box, label="Load")
        btn_filter.Bind(wx.EVT_BUTTON, self.on_filter)
        btn_load.Bind(wx.EVT_BUTTON, self.on_load)

        filter_row = wx.BoxSizer(wx.HORIZONTAL)
        filter_row.Add(self.sta_txt, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        filter_row.Add(self.cmb_col_name, 1, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        filter_row.Add(self.txt_col_name, 2, wx.ALIGN_CENTER_VERTICAL)
        filter_row.Add(btn_filter, 0, wx.LEFT, 6)
        filter_row.Add(btn_load, 0)

        cols.Add(filter_row, 0, wx.EXPAND | wx.ALL, 10)
        cols.Add(self.list_cols, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        return cols

    def _build_right_box(self):
        """Khung phải: bảng (No + RIGHT_COLUMNS) + 2 nút."""
        self.right_info = wx.StaticBoxSizer(wx.VERTICAL, self, self.RIGHT_BOX_LABEL)
        self.right_box = self.right_info.GetStaticBox()
        self.right_info.SetMinSize((250, -1))
        if self.INTERFACE == "State 1":
            if isinstance(self.RIGHT_COLUMNS, str):     # Lỗi hay gặp: đưa câu SQL vào RIGHT_COLUMNS
                raise ValueError(f"{type(self).__name__}: RIGHT_COLUMNS phải là tuple tên cột, vd. (\"A\", \"B\"). "
                                 "Muốn hiện kết quả SQL thì dùng INTERFACE = \"State 2\" và RIGHT_QUERY.")
            self.right_list = wx.ListCtrl(self.right_box, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
            self.right_list.InsertColumn(0, "No", wx.LIST_FORMAT_CENTER, width=self.NO_COL_WIDTH)
            for i, col in enumerate(self.RIGHT_COLUMNS, start=1):
                self.right_list.InsertColumn(i, col)

            btn_row = wx.BoxSizer(wx.HORIZONTAL)
            for i, (label, handler) in enumerate(zip(self.RIGHT_BUTTONS, (self.on_right_add, self.on_right_save))):
                btn = wx.Button(self.right_box, label=label)
                btn.Bind(wx.EVT_BUTTON, handler)
                btn_row.Add(btn, 0, wx.RIGHT if i == 0 else 0, 5)

            self.right_list.Bind(wx.EVT_SIZE, self._on_right_list_resize)
            self.right_list.Bind(wx.EVT_LIST_COL_BEGIN_DRAG, self._on_right_col_drag)

            self.right_info.Add(self.right_list, 1, wx.EXPAND | wx.ALL, 5)
            self.right_info.Add(btn_row, 0, wx.ALIGN_RIGHT | wx.ALL, 5)
        elif self.INTERFACE == "State 2":
            # Dùng self.right_list - KHÔNG dùng self.list_cols (tên đó là bảng bên trái, ghi đè sẽ mất bảng trái)
            self.right_list = wx.ListCtrl(self.right_box, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
            self.right_list.SetMinSize((150, 100))
            if self.RIGHT_QUERY:
                self._load_list(self.right_list, self.RIGHT_QUERY, show_dialog=False)
            else:
                log(type(self).__name__, "RIGHT_QUERY = None -> bảng phải để trống")
            self.right_info.Add(self.right_list, 1, wx.EXPAND | wx.ALL, 5)
        else:                                           # Gõ sai, vd. "state 2" / "State2"
            raise ValueError(f"{type(self).__name__}: INTERFACE = {self.INTERFACE!r} không hợp lệ "
                             "(chỉ nhận \"State 1\" hoặc \"State 2\")")

    # ------------------------------------------------------------------
    # ĐỘ RỘNG CỘT BẢNG PHẢI: "No" cố định, các cột còn lại chia đều
    # ------------------------------------------------------------------
    def _on_right_list_resize(self, event):
        event.Skip()
        wx.CallAfter(self._split_right_columns)         # Đợi resize xong mới chia

    def _split_right_columns(self):
        if not self.right_list:                         # Control đã bị hủy
            return
        n = len(self.RIGHT_COLUMNS)
        remaining = self.right_list.GetClientSize().width - self.NO_COL_WIDTH - 2
        if remaining <= 0 or n == 0:
            return
        each = remaining // n
        self.right_list.SetColumnWidth(0, self.NO_COL_WIDTH)
        for i in range(1, n + 1):
            width = each if i < n else remaining - each * (n - 1)   # Cột cuối lấy phần dư
            self.right_list.SetColumnWidth(i, width)

    def _on_right_col_drag(self, event):
        if event.GetColumn() == 0:
            event.Veto()                                # Chặn kéo cột "No"
        else:
            event.Skip()

    # ------------------------------------------------------------------
    # DỮ LIỆU
    # ------------------------------------------------------------------
    def _safe_db(self, func, *args, default):
        """Gọi hàm DB; lỗi thì ghi log + nhớ lỗi, trả về default (KHÔNG làm sập app)."""
        try:
            return func(*args)
        except db.DBError as e:
            log(type(self).__name__, f"LỖI DB khi gọi {func.__name__}{args}: {e}")
            self._db_errors.append(str(e))
            return default

    def _load_list(self, list_ctrl, query, show_dialog=True):
        """Chạy query rồi đổ kết quả (cả tên cột lẫn dữ liệu) vào ListCtrl."""
        list_ctrl.ClearAll()
        if list_ctrl is self.list_cols:                 # Bảng hiển thị: dữ liệu mới -> bỏ hết bộ lọc cũ
            self.display_columns, self.display_rows, self.display_filters = [], [], {}
        try:
            columns, rows = db.query_sql_server(query)
        except db.DBError as e:
            log(type(self).__name__, f"LỖI SQL: {e}")
            if show_dialog:                             # Người dùng bấm Load -> báo bằng hộp thoại
                wx.MessageBox(f"Không đọc được dữ liệu:\n{e}", "Lỗi SQL", wx.OK | wx.ICON_ERROR)
            else:                                       # Đang dựng trang -> chỉ ghi vào dòng cảnh báo
                self._db_errors.append(str(e))
            return

        columns = [str(c) for c in columns]
        rows = [["" if v is None else str(v) for v in row] for row in rows]
        for i, col in enumerate(columns):
            list_ctrl.InsertColumn(i, col, width=150)
        if list_ctrl is self.list_cols:
            self.display_columns, self.display_rows = columns, rows
            self._update_display_headers()
        self._fill_items(list_ctrl, rows)
        for i in range(len(columns)):
            list_ctrl.SetColumnWidth(i, wx.LIST_AUTOSIZE_USEHEADER)
        log(type(self).__name__, f"Đã đổ {len(rows)} dòng vào ListCtrl")

    @staticmethod
    def _fill_items(list_ctrl, rows):
        """Xóa các dòng cũ rồi thêm rows (list các list chuỗi) vào ListCtrl, giữ nguyên cột."""
        list_ctrl.Freeze()                              # Tạm dừng vẽ lại -> nhanh hơn
        list_ctrl.DeleteAllItems()
        for values in rows:
            idx = list_ctrl.InsertItem(list_ctrl.GetItemCount(), values[0] if values else "", -1)
            for c in range(1, len(values)):
                list_ctrl.SetItem(idx, c, values[c])
        list_ctrl.Thaw()

    # ------------------------------------------------------------------
    # LỌC BẢNG HIỂN THỊ (kiểu Excel)
    # ------------------------------------------------------------------
    def _cell(self, row, col):
        return row[col] if row[col] != "" else BLANK

    def _passes(self, row, skip_col=None):
        return all(self._cell(row, c) in allowed
                   for c, allowed in self.display_filters.items() if c != skip_col)

    def _distinct_values(self, col):
        """Giá trị của cột col trong các dòng khớp bộ lọc của CÁC CỘT KHÁC (giống Excel)."""
        return sorted({self._cell(r, col) for r in self.display_rows if self._passes(r, skip_col=col)},
                      key=sort_key)

    def _update_display_headers(self):
        """Icon tiêu đề: ▼ khi cột chưa lọc, phễu xanh khi cột đang lọc."""
        for c in range(len(self.display_columns)):
            self.list_cols.SetColumnImage(c, IMG_FILTERED if c in self.display_filters else IMG_DROPDOWN)

    def apply_display_filters(self):
        """Đổ lại bảng hiển thị theo bộ lọc hiện tại (độ rộng cột giữ nguyên)."""
        shown = [r for r in self.display_rows if self._passes(r)]
        self._fill_items(self.list_cols, shown)
        self._update_display_headers()
        frame = wx.GetTopLevelParent(self)
        if isinstance(frame, wx.Frame) and frame.GetStatusBar():
            text = (f"{self.TITLE}: hiển thị {len(shown):,} / {len(self.display_rows):,} dòng"
                    if self.display_filters else f"{self.TITLE}: {len(shown):,} dòng (không lọc)")
            frame.SetStatusText(text)
        return len(shown)

    def on_display_col_click(self, event):
        """Bấm tiêu đề cột của bảng hiển thị -> mở popup lọc kiểu Excel."""
        col = event.GetColumn()
        if col < 0 or col >= len(self.display_columns):
            event.Skip()
            return
        values = self._distinct_values(col)
        checked = self.display_filters.get(col, set(values))

        lc = self.list_cols                             # Popup mở ngay dưới mép trái của cột
        x = sum(lc.GetColumnWidth(c) for c in range(col)) - lc.GetScrollPos(wx.HORIZONTAL)
        _, mouse_y = wx.GetMousePosition()
        pos = (lc.ClientToScreen((max(x, 0), 0))[0], mouse_y + 12)

        dlg = ExcelFilterDialog(self, values, checked, pos, col in self.display_filters)
        try:
            if dlg.ShowModal() != wx.ID_OK:
                return
            name = self.display_columns[col]
            with wx.BusyCursor():
                if dlg.sort_order:
                    blanks = [r for r in self.display_rows if r[col] == ""]   # Ô trống luôn ở cuối
                    vals = sorted((r for r in self.display_rows if r[col] != ""),
                                  key=lambda r: sort_key(r[col]), reverse=(dlg.sort_order == "desc"))
                    self.display_rows = vals + blanks
                    log(type(self).__name__, f"Sắp xếp cột '{name}' {dlg.sort_order}")
                elif dlg.checked >= set(values):        # Chọn hết -> bỏ lọc cột này
                    self.display_filters.pop(col, None)
                    log(type(self).__name__, f"Bỏ lọc cột '{name}'")
                else:
                    self.display_filters[col] = set(dlg.checked)
                    log(type(self).__name__, f"Lọc cột '{name}': {len(dlg.checked)}/{len(values)} giá trị")
                self.apply_display_filters()
        finally:
            dlg.Destroy()

    def get_form_values(self):
        """Đọc toàn bộ ô nhập -> dict {attr: giá trị}. Dùng khi viết on_add / on_modify."""
        values = {}
        for attr, ctrl in self.inputs.items():
            if isinstance(ctrl, wx.Choice):
                values[attr] = ctrl.GetStringSelection()
            elif isinstance(ctrl, wx.FilePickerCtrl):     # FilePickerCtrl KHÔNG có GetValue()
                values[attr] = ctrl.GetPath()
            else:
                values[attr] = ctrl.GetValue().strip()
        return values

    # ------------------------------------------------------------------
    # SỰ KIỆN NÚT - mặc định chưa làm gì; trang con ghi đè hàm cần dùng
    # ------------------------------------------------------------------
    def _not_ready(self, button_name):
        log(type(self).__name__, f"Bấm '{button_name}' - chưa triển khai")
        wx.MessageBox(f"Chức năng '{button_name}' của trang {self.TITLE} đang phát triển.", APP_TITLE)

    def on_add(self, event):
        log(type(self).__name__, f"Giá trị form: {self.get_form_values()}")
        self._not_ready(self.INPUT_BUTTONS[0])

    def on_delete(self, event):
        self._not_ready(self.INPUT_BUTTONS[1])

    def on_modify(self, event):
        self._not_ready(self.INPUT_BUTTONS[2])

    def on_filter(self, event):
        """Lọc nhanh: giữ các dòng mà cột đã chọn CHỨA chữ đã gõ. Ô trống -> bỏ lọc cột đó."""
        name = self.cmb_col_name.GetStringSelection()
        text = self.txt_col_name.GetValue().strip()
        log(type(self).__name__, f"Bấm Filter: cột '{name}', giá trị '{text}'")
        if not self.display_columns:
            wx.MessageBox("Bảng hiển thị chưa có dữ liệu. Bấm Load trước.", APP_TITLE)
            return
        if not name:
            wx.MessageBox("Chọn cột cần lọc ở ô Column.", APP_TITLE)
            return
        lowered = [c.lower() for c in self.display_columns]
        if name.lower() not in lowered:
            wx.MessageBox(f"Bảng hiển thị không có cột '{name}'.", APP_TITLE)
            return
        col = lowered.index(name.lower())
        if text:
            needle = text.lower()
            self.display_filters[col] = {self._cell(r, col) for r in self.display_rows
                                         if needle in r[col].lower()}
        else:
            self.display_filters.pop(col, None)
        with wx.BusyCursor():
            shown = self.apply_display_filters()
        if text and shown == 0:
            wx.MessageBox(f"Không có dòng nào có '{name}' chứa '{text}'.", APP_TITLE)

    def on_load(self, event):
        """Tải lại bảng trái từ LIST_QUERY (xóa bộ lọc) và bảng phải từ RIGHT_QUERY nếu là State 2."""
        log(type(self).__name__, "Bấm Load")
        if not self.LIST_QUERY:
            wx.MessageBox(f"Trang {self.TITLE} chưa cấu hình LIST_QUERY.", APP_TITLE)
            return
        with wx.BusyCursor():
            self._load_list(self.list_cols, self.LIST_QUERY, show_dialog=True)
            if self.INTERFACE == "State 2" and self.RIGHT_QUERY:
                self._load_list(self.right_list, self.RIGHT_QUERY, show_dialog=True)

    def on_right_add(self, event):
        self._not_ready(self.RIGHT_BUTTONS[0])

    def on_right_save(self, event):
        self._not_ready(self.RIGHT_BUTTONS[1])
