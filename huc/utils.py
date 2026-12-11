# -*- coding: utf-8 -*-
"""Hàm tiện ích dùng chung: đọc icon, đọc lịch sử phiên bản."""

import json                                 # Đọc changelog.json
import os

import wx

from huc.config import COLOR_NAV, CHANGELOG_FILE
from huc.logger import log


def load_bitmap(path, size):
    """Đọc icon thành bitmap; nếu thiếu file thì vẽ logo giữ chỗ."""
    if os.path.exists(path):                                     # File icon tồn tại
        img = wx.Image(path, wx.BITMAP_TYPE_ANY)                 # Đọc .ico/.png/.jpg/.bmp thành ảnh
        if img.IsOk():                                           # Ảnh không bị hỏng
            log("utils.load_bitmap", f"Đã đọc ảnh: {os.path.basename(path)} ({size}x{size})")
            return wx.Bitmap(img.Scale(size, size, wx.IMAGE_QUALITY_HIGH))  # Co ảnh rồi trả về Bitmap
    log("utils.load_bitmap", f"KHÔNG tìm thấy icon {path} -> vẽ chữ LOGO thay thế")
    bmp = wx.Bitmap(size, size)                                  # Bitmap trống
    dc = wx.MemoryDC(bmp)                                        # "Bút vẽ" lên bitmap trong bộ nhớ
    dc.SetBackground(wx.Brush(COLOR_NAV))                        # Màu nền xanh đậm
    dc.Clear()                                                   # Tô nền
    dc.SetTextForeground(wx.WHITE)                               # Chữ trắng
    dc.DrawLabel("LOGO", wx.Rect(0, 0, size, size), wx.ALIGN_CENTER)  # Viết LOGO vào giữa
    dc.SelectObject(wx.NullBitmap)                               # Nhả bitmap (bắt buộc trước khi dùng)
    return bmp


def load_icon(path):
    """Đọc icon cho thanh tiêu đề cửa sổ (chấp nhận cả .png/.jpg). Không có file -> None."""
    if not os.path.exists(path):
        return None
    if path.lower().endswith(".ico"):
        icon = wx.Icon(path, wx.BITMAP_TYPE_ICO)
    else:
        icon = wx.Icon(load_bitmap(path, 32))                    # Ảnh thường -> co về 32x32 rồi đổi thành Icon
    return icon if icon.IsOk() else None


def load_changelog():
    """Đọc lịch sử phiên bản (do version_manager.py ghi). Không có file -> list rỗng."""
    if not os.path.exists(CHANGELOG_FILE):
        return []
    try:
        with open(CHANGELOG_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as e:                           # File hỏng / không đọc được
        log("utils.load_changelog", f"Lỗi đọc changelog: {e}")
        return []
