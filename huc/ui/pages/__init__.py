# -*- coding: utf-8 -*-
"""Package các trang làm việc hiển thị trong Simplebook của MainFrame.

THÊM TRANG "Create Database" MỚI:
    1. Tạo file huc/ui/pages/<ten>_page.py, class kế thừa DatabaseFormPanel,
       chỉ khai báo TITLE, FIELDS, LIST_QUERY... (xem project_page.py làm mẫu).
    2. Thêm PAGE_<TEN> vào huc/config.py và gắn vào CREATE_DB_CHILDREN.
    3. Import ở dưới đây và đăng ký trong MainFrame.__init__ (self.pages).
"""

from huc.ui.pages.base_form_page import DatabaseFormPanel
from huc.ui.pages.project_page import ProjectPanel
from huc.ui.pages.system_subsystem_page import SystemSubsystemPanel
from huc.ui.pages.checksheet_type_page import ChecksheetTypePanel
from huc.ui.pages.tag_number_page import TagNumberPanel
from huc.ui.pages.dashboard_page import DashboardPanel
from huc.ui.pages.display_data_page import DisplayDataPanel

__all__ = ["DatabaseFormPanel", "ProjectPanel", "SystemSubsystemPanel", "ChecksheetTypePanel",
           "TagNumberPanel", "DashboardPanel", "DisplayDataPanel"]
