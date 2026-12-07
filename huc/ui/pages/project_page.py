# -*- coding: utf-8 -*-
"""Trang: Project Database (PAGE_PROJECT_DATABASE = "Project Interface").

TODO khi có bảng thật trong SQL Server:
    - Sửa FIELDS cho đúng các cột của bảng dự án.
    - Điền LIST_QUERY (vd. "SELECT * FROM dbo.ProjectList;") và FILTER_SOURCE (vd. "ProjectList").
    - Ghi đè on_add / on_delete / on_modify để INSERT / DELETE / UPDATE qua huc/db.py.
"""

from huc.ui.pages.base_form_page import DatabaseFormPanel


class ProjectPanel(DatabaseFormPanel):
    TITLE = "Project Database"

    INPUT_BOX_LABEL = "Input of Project Information"
    FIELDS = [
        {"label": "Project Code:", "attr": "txt_project_code", "type": "text"},
        {"label": "Project Name:", "attr": "txt_project_name", "type": "text"},
        {"label": "Client:", "attr": "txt_client", "type": "text"},
        {"label": "Contractor:", "attr": "txt_contractor", "type": "text"},
    ]

    DISPLAY_BOX_LABEL = "Display of Project List"
    LIST_QUERY = None                                  # TODO: "SELECT * FROM dbo.ProjectList;"
    FILTER_SOURCE = None                               # TODO: "ProjectList"

    RIGHT_BOX_LABEL = "Project Milestones"
    RIGHT_COLUMNS = ("Milestone", "Planned Date")
    RIGHT_BUTTONS = ("Add Milestone", "Save Changes")
