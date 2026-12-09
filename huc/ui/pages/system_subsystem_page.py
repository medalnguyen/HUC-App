# -*- coding: utf-8 -*-
"""Trang: System and Subsystem List (PAGE_SYSTEM_SUBSYSTEM_LIST_DATABASE).

Đọc bảng dbo.SubsystemList - bảng mà trang Tag Number đang dùng cho dropdown Subsystem.
TODO: kiểm tra tên các cột trong FIELDS khớp với bảng thật; ghi đè on_add/on_modify để ghi DB.
"""

from huc.ui.pages.base_form_page import DatabaseFormPanel


class SystemSubsystemPanel(DatabaseFormPanel):
    TITLE = "System and Subsystem List"

    INPUT_BOX_LABEL = "Input of System / Subsystem"
    FIELDS = [
        {"label": "System Number:", "attr": "txt_system_number", "type": "text"},
        {"label": "System Description:", "attr": "txt_system_description", "type": "text"},
        {"label": "Sub-System Number:", "attr": "txt_subsystem_number", "type": "text"},
        {"label": "Sub-System Description:", "attr": "txt_subsystem_description", "type": "text"},
    ]

    DISPLAY_BOX_LABEL = "Display of System and Subsystem List"
    LIST_QUERY = "SELECT * FROM dbo.SubsystemList;"
    FILTER_SOURCE = "SubsystemList"

    RIGHT_BOX_LABEL = "Tag Numbers in Subsystem"
    INTERFACE = "State 1"
    RIGHT_COLUMNS = ("Subsystem Number", "Tag Number")
    RIGHT_BUTTONS = ("Add Tag", "Save Changes")
