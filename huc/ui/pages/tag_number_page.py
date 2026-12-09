# -*- coding: utf-8 -*-
"""Trang: Tag Number Database - nhập Tag và xem Checksheet Overview.

Bố cục lấy từ DatabaseFormPanel (base_form_page.py); file này chỉ khai báo cấu hình
và các hàm xử lý nút riêng của trang.
"""

from huc.logger import log
from huc.ui.pages.base_form_page import DatabaseFormPanel


class TagNumberPanel(DatabaseFormPanel):
    TITLE = "Tag Number Database"

    INPUT_BOX_LABEL = "Input of Checksheet Overview"
    FIELDS = [
        {"label": "Tag Number:", "attr": "txt_tag_number", "type": "text"},
        {"label": "Tag Description:", "attr": "txt_tag_description", "type": "text"},
        {"label": "Subsystem:", "attr": "txt_subsystem", "type": "choice",
         "source": ("Sub-System Number", "dbo.SubsystemList")},       # Dropdown lấy từ bảng SubsystemList
    ]

    DISPLAY_BOX_LABEL = "Display of Checksheet Overview"
    LIST_QUERY = "SELECT * FROM dbo.vw_CS_Overview;"
    FILTER_SOURCE = "vw_CS_Overview"

    RIGHT_BOX_LABEL = "Additional Information"
    INTERFACE = "State 1"
    RIGHT_COLUMNS = ("Discipline", "Checksheet Type")
    RIGHT_BUTTONS = ("Add CS Type", "Save Changes")

    def __init__(self, parent):
        super().__init__(parent)                       # Dựng toàn bộ giao diện từ cấu hình ở trên
        self.cs_types = self.right_list                # Giữ tên cũ "cs_types" cho code đã viết trước đây

    # ---------- Xử lý nút (giữ nguyên logic cũ) ----------
    def _add_column(self, name, data_type):
        idx = self.list_cols.InsertItem(self.list_cols.GetItemCount(), name)
        self.list_cols.SetItem(idx, 1, data_type)

    def on_add_column(self, event):
        name = self.txt_col_name.GetValue().strip()
        log("TagNumberPanel.on_add_column", f"Bấm Add, giá trị nhập: '{name}'")
        if name:
            # ⚠ LƯU Ý: self.choice_type KHÔNG tồn tại -> AttributeError khi bấm Add mà ô có chữ.
            self._add_column(name, self.choice_type.GetStringSelection())
            self.txt_col_name.SetValue("")

    def on_remove_column(self, event):
        idx = self.list_cols.GetFirstSelected()        # -1 nếu chưa chọn dòng nào
        log("TagNumberPanel.on_remove_column", f"Bấm Delete, dòng đang chọn: {idx}")
        if idx != -1:
            self.list_cols.DeleteItem(idx)             # Chỉ xóa trên giao diện, KHÔNG xóa trong DB

    # Nối các nút của khung chung vào hàm cũ (như bản trước: Add, Delete, Add CS Type)
    on_add = on_add_column
    on_delete = on_remove_column
    on_right_add = on_add_column
