# -*- coding: utf-8 -*-
"""Tầng truy cập dữ liệu: MỌI câu lệnh SQL của ứng dụng nằm ở đây.

Giao diện (ui/) KHÔNG tự mở kết nối, chỉ gọi các hàm trong file này.
Lợi ích: muốn đổi database / sửa câu SQL -> chỉ sửa 1 chỗ, và có thể
test các hàm này mà không cần mở giao diện.
"""

from contextlib import closing              # closing(): tự gọi .close() khi ra khỏi khối with

import pyodbc                               # Kết nối SQL Server qua ODBC

from huc.config import CONN_STR, SQL_SERVER, SQL_DATABASE
from huc.logger import log

DBError = pyodbc.Error                      # Tên ngắn để module UI bắt lỗi mà không cần import pyodbc


def get_connection():
    """Mở kết nối tới SQL Server."""
    log("db.get_connection", f"Mở kết nối tới {SQL_SERVER} / {SQL_DATABASE}")
    return pyodbc.connect(CONN_STR, timeout=5)                   # Chờ tối đa 5 giây


def query_sql_server(query, params=None):
    """Chạy câu SELECT, trả về (columns, rows). Kết nối luôn được đóng."""
    log("db.query_sql_server", f"Chạy SQL: {query.strip()}  | params={params}")
    with closing(get_connection()) as conn:                      # Tự đóng kết nối kể cả khi lỗi
        cursor = conn.cursor()                                   # Con trỏ gửi lệnh và đọc kết quả
        cursor.execute(query, params or ())                      # params thay cho dấu ? trong SQL
        columns = [col[0] for col in cursor.description]         # col[0] là tên cột
        rows = cursor.fetchall()                                 # Lấy toàn bộ các dòng
    log("db.query_sql_server", f"Nhận {len(rows)} dòng, {len(columns)} cột: {columns}")
    return columns, rows


def get_view_columns(view_name="vw_CS_Overview"):
    """Lấy danh sách tên cột của một view/bảng thành list.

    (Trước đây là TagNumberPanel.get_view_columns.)
    """
    sql = "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = ?;"  # Dùng ? thay vì ghép chuỗi -> an toàn
    _, rows = query_sql_server(sql, (view_name,))
    result = [str(row[0]).strip() for row in rows]
    log("db.get_view_columns", f"Các cột của {view_name}: {result}")
    return result


def get_distinct_values(column, table="dbo.SubsystemList"):
    """Lấy danh sách giá trị không trùng, đã sắp xếp của một cột.

    (Trước đây là TagNumberPanel.getvalue_subsystem.)
    ⚠ Tên cột/bảng ghép thẳng vào SQL (SQL không cho dùng ? cho tên cột).
      Chỉ truyền tên do lập trình viên viết, KHÔNG lấy từ ô người dùng nhập.
    """
    sql = f"""
        SELECT DISTINCT [{column}]
        FROM {table}
        WHERE [{column}] IS NOT NULL
        ORDER BY [{column}];
    """
    _, rows = query_sql_server(sql)
    result = [str(row[0]).strip() for row in rows]
    log("db.get_distinct_values", f"{len(result)} giá trị của cột [{column}]")
    return result
