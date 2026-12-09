# -*- coding: utf-8 -*-
"""Trang: Checksheet Type (PAGE_CHECKSHEET_TYPE_DATABASE = "Checksheet Type Interface").

TODO khi có bảng thật:
    - Điền LIST_QUERY (vd. "SELECT * FROM dbo.ChecksheetType;") và FILTER_SOURCE.
    - Sửa danh sách Discipline / Category nếu dự án dùng mã khác.
"""

from huc.ui.pages.base_form_page import DatabaseFormPanel


class ChecksheetTypePanel(DatabaseFormPanel):
    TITLE = "Checksheet Type"

    INPUT_BOX_LABEL = "Input of Checksheet Type"
    FIELDS = [
        {"label": "Checksheet Type:", "attr": "txt_cs_type", "type": "text"},
        {"label": "Description:", "attr": "txt_cs_description", "type": "text"},
        {"label": "Discipline:", "attr": "cmb_discipline", "type": "choice",
         "choices": ["Mechanical", "Piping", "Electrical", "Instrument", "Telecom", "HVAC", "Structural"]},
        {"label": "Category:", "attr": "cmb_category", "type": "choice",
         "choices": ["ITR-A", "ITR-B"]},
        {"label": "Path:", "attr": "fpk_path", "type": "file",
         "message": "Chọn file checksheet",
         "wildcard": "Excel -2003 (*.xls)|*.xls|Excel (*.xlsx)|*.xlsx|PDF (*.pdf)|*.pdf|Tất cả (*.*)|*.*"},
    ]

    DISPLAY_BOX_LABEL = "Display of Checksheet Types"
    LIST_QUERY = "SELECT * FROM dbo.CS_Type;"   # TODO: "SELECT * FROM dbo.ChecksheetType;"
    FILTER_SOURCE = "CS_Type"                   # TODO: "ChecksheetType"

    RIGHT_BOX_LABEL = "Attributes of Checksheet Type"
    INTERFACE = "State 1"
    RIGHT_COLUMNS = ("Checksheet Type", "Tag Number")
    RIGHT_BUTTONS = ("Add Item", "Save Changes")
