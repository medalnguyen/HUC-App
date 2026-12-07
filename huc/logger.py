# -*- coding: utf-8 -*-
"""Hàm log() dùng chung: in ra console để theo dõi chương trình chạy tới đâu."""

import sys                                  # Cấu hình cách in ra console
from datetime import datetime               # Lấy giờ hiện tại

from huc.config import DEBUG                # Cờ bật/tắt log (sửa trong config.py)

if sys.stdout is not None and hasattr(sys.stdout, "reconfigure"):  # Chạy bằng pythonw sẽ không có console (stdout = None)
    sys.stdout.reconfigure(errors="replace")  # Console không in được tiếng Việt -> thay bằng '?' thay vì báo lỗi


def log(where, message):
    """In một dòng log dạng: [15:53:02] [Nơi gọi] Nội dung."""
    if DEBUG:                                                    # Chỉ in khi đang bật DEBUG
        now = datetime.now().strftime("%H:%M:%S")                # Giờ:phút:giây
        print(f"[{now}] [{where}] {message}", flush=True)       # flush=True: in ra ngay
