# -*- coding: utf-8 -*-
"""Package 'huc' - toàn bộ mã nguồn của ứng dụng Completed HUC Progress.

File __init__.py biến thư mục huc/ thành một "package" để có thể viết
    from huc.config import APP_TITLE
    from huc.ui.main_frame import MainFrame

Sơ đồ module (mũi tên = "import từ"):

    huc_app.py (khởi chạy)
        └── huc.ui.login_frame ──► huc.ui.main_frame
                                      ├── huc.ui.header_panel
                                      ├── huc.ui.navigation_panel
                                      └── huc.ui.pages.* (3 trang)
    Mọi module UI đều dùng:  huc.config, huc.logger, huc.db, huc.utils
    huc.db / huc.utils chỉ dùng: huc.config, huc.logger   (KHÔNG import UI)
"""

from huc.version import __version__   # Cho phép viết: import huc; huc.__version__
