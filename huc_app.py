# -*- coding: utf-8 -*-
"""Completed HUC Progress - FILE KHỞI CHẠY.

Quản lý hồ sơ bàn giao từ đội Thi công (Construction) sang đội Chạy thử
(Commissioning). File này chỉ khởi động ứng dụng; toàn bộ code nằm trong
thư mục huc/:

    huc_app.py                      <- bạn đang ở đây: chạy file này
    version_manager.py              <- quản lý phiên bản
    icon/                           <- icon_tilte.ico, icon_toolbar.ico
    huc/
        version.py                  <- số phiên bản (__version__)
        config.py                   <- MỌI hằng số: màu, SQL Server, nguồn dữ liệu, cây điều hướng
        logger.py                   <- hàm log() + cờ DEBUG
        db.py                       <- MỌI câu SQL (kết nối, truy vấn)
        utils.py                    <- load_bitmap, load_changelog
        ui/
            login_frame.py          <- cửa sổ Đăng nhập
            main_frame.py           <- cửa sổ Làm việc (menu, ghép các phần lại)
            header_panel.py         <- thanh tiêu đề 2 logo
            navigation_panel.py     <- cây điều hướng bên trái
            excel_filter.py         <- bộ lọc kiểu Excel cho bảng (popup Sort/Filter)
            excel_export.py         <- xuất bảng ra file Excel có định dạng
            dashboard_data.py       <- tính số liệu Dashboard từ dữ liệu SQL
            pages/
                tag_number_page.py  <- trang Tag Number Database
                dashboard_page.py   <- trang Dashboard
                display_data_page.py<- trang Display Data

MUỐN SỬA GÌ THÌ MỞ FILE NÀO
    Đổi server/DB, thêm bảng vào Display Data   -> huc/config.py
    Sửa / thêm câu SQL                          -> huc/db.py
    Sửa giao diện một trang                     -> huc/ui/pages/<trang>.py
    Thêm mục menu, thêm trang vào app           -> huc/ui/main_frame.py
"""

import wx

from huc.version import __version__
from huc.config import APP_TITLE
from huc.logger import log
from huc.ui.login_frame import LoginFrame


def main():
    log("main", f"Khởi động {APP_TITLE} v{__version__}")
    app = wx.App(False)                                          # False = không chuyển print sang cửa sổ riêng
    LoginFrame().Show()                                          # Cửa sổ đầu tiên
    log("main", "Vào vòng lặp sự kiện (MainLoop) - chờ người dùng thao tác")
    app.MainLoop()                                               # Chạy tới khi đóng hết cửa sổ
    log("main", "Ứng dụng đã thoát")


if __name__ == "__main__":                                       # Chỉ chạy khi mở trực tiếp file này
    main()
