# -*- coding: utf-8 -*-
"""Tầng truy cập dữ liệu: MỌI câu lệnh SQL của ứng dụng nằm ở đây.

Giao diện (ui/) KHÔNG tự mở kết nối, chỉ gọi các hàm trong file này.
Lợi ích: muốn đổi database / sửa câu SQL -> chỉ sửa 1 chỗ, và có thể
test các hàm này mà không cần mở giao diện.
"""

from contextlib import closing              # closing(): tự gọi .close() khi ra khỏi khối with

import pyodbc                               # Kết nối SQL Server qua ODBC

from huc import config                      # Đọc config.CONN_STR lúc gọi -> đổi Settings có hiệu lực ngay
from huc.logger import log

DBError = pyodbc.Error                      # Tên ngắn để module UI bắt lỗi mà không cần import pyodbc


def get_connection():
    """Mở kết nối tới SQL Server."""
    log("db.get_connection", f"Mở kết nối tới {config.SQL_SERVER} / {config.SQL_DATABASE}")
    return pyodbc.connect(config.CONN_STR, timeout=5)                   # Chờ tối đa 5 giây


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


# Câu SQL cho Dashboard: chỉ lấy đúng các cột cần, phần tính toán nằm ở huc/ui/dashboard_data.py
DASHBOARD_QUERIES = {
    "plan": "SELECT SubSystem, RFC, CSSC FROM dbo.[Plan];",
    "itr": ("SELECT SubSystemNo, Discipline, Phase, TagStatus, AcceptedDate "
            "FROM dbo.vw_CS_status WHERE ChecksheetID IS NOT NULL;"),              # Bỏ dòng tiêu đề System/SubSystem
    "punch": "SELECT Category, PLStatus, Discipline FROM dbo.PLDetails;",
    "ftp": "SELECT CTPStatus FROM dbo.FTP_status;",
    "cert": ("SELECT SystemNo, SubSystemNo, Discipline, [CC-CSSC Status], [RFC Status], [SHC Status] "
             "FROM dbo.vw_CertificationReport;"),
}


def get_dashboard_raw():
    """Chạy 5 câu SQL của Dashboard trên CÙNG 1 kết nối.

    Trả về {khóa: [ {tên cột: giá trị}, ... ]}. Lỗi ở bất kỳ câu nào -> ném DBError
    (dừng ngay, không phải chờ timeout 5 lần nếu server không chạy).
    """
    result = {}
    with closing(get_connection()) as conn:
        cursor = conn.cursor()
        for key, sql in DASHBOARD_QUERIES.items():
            log("db.get_dashboard_raw", f"[{key}] {sql}")
            cursor.execute(sql)
            columns = [col[0] for col in cursor.description]
            result[key] = [dict(zip(columns, row)) for row in cursor.fetchall()]
            log("db.get_dashboard_raw", f"[{key}] nhận {len(result[key])} dòng")
    return result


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
