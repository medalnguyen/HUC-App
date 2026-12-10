# -*- coding: utf-8 -*-
"""Cấu hình và hằng số dùng chung cho toàn ứng dụng.

Muốn đổi màu, đổi máy chủ SQL, thêm nguồn dữ liệu, thêm mục trên cây...
-> chỉ cần sửa file này, không cần đụng vào code giao diện.
"""

import os                                   # Xử lý đường dẫn file/thư mục

# ---------------------------------------------------------------------------
# ĐƯỜNG DẪN
# ---------------------------------------------------------------------------
PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))   # Thư mục huc/ (chứa file config.py này)
BASE_DIR = os.path.dirname(PACKAGE_DIR)                     # Thư mục dự án (chứa huc_app.py) = cha của huc/
ICON_TITLE = os.path.join(BASE_DIR, "icon", "icon_tilte.ico")      # Icon tiêu đề (lưu ý: "tilte" - kiểm tra tên file thật)
ICON_TOOLBAR = os.path.join(BASE_DIR, "icon", "icon_toolbar.ico")  # Logo bên phải header
CHANGELOG_FILE = os.path.join(BASE_DIR, "versions", "changelog.json")  # Lịch sử phiên bản do version_manager.py tạo

# ---------------------------------------------------------------------------
# GIAO DIỆN
# ---------------------------------------------------------------------------
APP_TITLE = "Completed HUC Progress"        # Tên ứng dụng

COLOR_HEADER = "#B1D4E0"                    # Nền thanh tiêu đề (xanh nhạt)
COLOR_NAV = "#145DA0"                       # Nền thanh điều hướng (xanh đậm)
COLOR_BODY = "#F4F6F8"                      # Nền vùng nội dung (xám rất nhạt)

DEBUG = True                                # True = in log ra console; False = tắt toàn bộ log

# ---------------------------------------------------------------------------
# ĐĂNG NHẬP
# ---------------------------------------------------------------------------
# Tài khoản mẫu cho bản draft - sau này thay bằng truy vấn database (SQL Server).
DEMO_USERS = {"sa": "admin"}                # {tên đăng nhập: mật khẩu}

# ---------------------------------------------------------------------------
# TÊN TRANG (dùng làm "khóa" để tìm trang trong MainFrame)
# ---------------------------------------------------------------------------
PAGE_DASHBOARD = "Dashboard"
PAGE_DISPLAY_DATA = "Display Data"
PAGE_TAG_DATABASE = "Tag Number Database"
PAGE_PROJECT_DATABASE = "Project Interface"
PAGE_SYSTEM_SUBSYSTEM_LIST_DATABASE = "System and Subsystem List Interface"
PAGE_CHECKSHEET_TYPE_DATABASE = "Checksheet Type Interface"

# Nhánh con của "Create Database" trên cây -> trang sẽ mở (None = chưa có giao diện)
CREATE_DB_CHILDREN = {
    "Project Database": PAGE_PROJECT_DATABASE,                          # mở ProjectPanel
    "System and Subsystem List": PAGE_SYSTEM_SUBSYSTEM_LIST_DATABASE,   # mở SystemSubsystemPanel
    "Checksheet Type": PAGE_CHECKSHEET_TYPE_DATABASE,                   # mở ChecksheetTypePanel
    "Tag Number Database": PAGE_TAG_DATABASE,                           # mở TagNumberPanel
}

# ---------------------------------------------------------------------------
# DỮ LIỆU MẪU (Dashboard đang dùng, chưa đọc DB)
# ---------------------------------------------------------------------------
SAMPLE_COLUMNS = ["System", "System Description", "Sub-System", "Sub-System Description",
                  "Tag Number", "Status", "Remark"]
SAMPLE_ROWS = [                             # Cột index 5 là Status
    ["SYS001", "System 1", "SUB001", "Sub-System 1", "TAG001", "Completed", ""],
    ["SYS001", "System 1", "SUB002", "Sub-System 2", "TAG002", "In Progress", ""],
    ["SYS002", "System 2", "SUB003", "Sub-System 3", "TAG003", "Not Started", ""],
    ["SYS002", "System 2", "SUB004", "Sub-System 4", "TAG004", "Completed", ""],
    ["SYS003", "System 3", "SUB005", "Sub-System 5", "TAG005", "In Progress", ""],
]

# ---------------------------------------------------------------------------
# DASHBOARD - màu và số liệu minh họa (sau này thay bằng dữ liệu SQL)
# ---------------------------------------------------------------------------
# Mỗi thẻ KPI có 1 màu riêng để dễ phân biệt; các màu đều đủ tương phản trên nền trắng.
DASH_COLORS = {
    "Overall ITR": "#145DA0",               # Xanh dương đậm (cùng màu thanh điều hướng)
    "CSSC": "#2E7D32",                      # Xanh lá - đã bàn giao
    "RFC": "#0E7C86",                       # Xanh ngọc - đã bàn giao
    "FTP": "#B35C00",                       # Cam đậm - đang xử lý
    "SHC": "#6A4C93",                       # Tím - chưa bắt đầu / bước cuối
}
DASH_CC_COLOR = "#145DA0"                   # Thanh CC-ITR
DASH_PC_COLOR = "#0E7C86"                   # Thanh PC-ITR
DASH_PUNCH_COLOR = "#D9822B"                # Phần punch còn Open
DASH_PLAN_COLOR = "#8A96A3"                 # Đường kế hoạch S-curve (nét đứt)
DASH_ACTUAL_COLOR = "#145DA0"               # Đường thực tế S-curve
DASH_TODAY_COLOR = "#B35C00"                # Vạch "Hôm nay"
DASH_TRACK_COLOR = "#E4E9EE"                # Nền xám của thanh
DASH_TEXT_COLOR = "#1B2733"                 # Chữ chính
DASH_SUBTEXT_COLOR = "#55636F"              # Chữ phụ

# Số liệu minh họa: (tên, đã xong, tổng)
DASHBOARD_SAMPLE = {
    "kpi": [("Overall ITR", 205, 400), ("CSSC", 3, 5), ("RFC", 2, 5), ("FTP", 2, 5), ("SHC", 1, 5)],
    "cc_itr": [("Electrical", 48, 60), ("Instrument", 30, 60), ("Mechanical", 12, 40),
               ("Piping", 50, 50), ("Telecom", 5, 35)],
    "pc_itr": [("Electrical", 20, 40), ("Instrument", 10, 40), ("Mechanical", 0, 25),
               ("Piping", 30, 30), ("Telecom", 0, 20)],
    # S-curve: % lũy kế theo tuần; actual ngắn hơn plan = các tuần chưa tới
    "scurve_labels": [f"W{i}" for i in range(1, 13)],
    "scurve_plan": [2, 5, 10, 18, 28, 40, 53, 65, 76, 85, 93, 100],
    "scurve_actual": [1, 4, 8, 15, 24, 33, 43, 51],
    # Punch list: (tên, số Open, Total)
    "punch_category": [("Cat A", 6, 18), ("Cat B", 14, 40), ("Cat C", 9, 22)],
    "punch_discipline": [("Electrical", 9, 24), ("Instrument", 7, 15), ("Mechanical", 5, 18),
                         ("Piping", 6, 14), ("Telecom", 2, 9)],
}

# ---------------------------------------------------------------------------
# SQL SERVER - Windows Authentication (giống application_final.py)
# ---------------------------------------------------------------------------
SQL_SERVER   = r"ChuongNH-XLHH\SQLEXPRESS"  # Tên máy\instance; r"" để dấu \ không bị hiểu là ký tự đặc biệt
SQL_DATABASE = "LDV"         # Database mặc định
SQL_DRIVER   = "ODBC Driver 18 for SQL Server"

# Chuỗi kết nối DUY NHẤT cho cả app
CONN_STR = (
    f"DRIVER={{{SQL_DRIVER}}};"             # {{ }} trong f-string = ký tự { } thật
    f"SERVER={SQL_SERVER};"
    f"DATABASE={SQL_DATABASE};"
    "Trusted_Connection=yes;"               # Dùng tài khoản Windows đang đăng nhập
    "Encrypt=yes;"                          # Mặc định của Driver 18, ghi rõ cho dễ đọc
    "TrustServerCertificate=yes;"           # SQL Express dùng chứng chỉ tự ký (tương đương sqlcmd -C)
)

# Nhánh con của "Display Data" trên cây -> câu truy vấn. None = chưa có bảng dữ liệu.
DATA_SOURCES = {
    "Checksheet Status": "SELECT RowLevel, SystemNo, SysDescription, SubSystemNo, SubSystemDescription, ChecksheetID, Discipline, CheckSheetType, CheckSheetDesc, Phase, TagNo, TagDescription, TotalMhr, AchieveMhr, RemainMhr FROM dbo.vw_CS_status ORDER BY SortSystemNo, SortSubSystemNo, RowLevel, ChecksheetID;",
    "Punch List": "SELECT [PLNo], [SubSysNo], [Category], [PLStatus], [PLDescription], [CorrectionAction], [Discipline], [Module], [Location], [TagNo], [TagDescription], [Phase], [PackageName], [ActionBy], [TargetDate], [ForecastDate], [ObserveBy], [ObserveDate], [CreateDate], [CompDate], [EngineeringRequire], [MaterialRequire], [MaterialName], [MaterialDate], [VendorRequire], [VendorName], [VendorDate], [ExpectedMhr], [DrawingNo], [OSDUniqueID], [FATPunchNo], [RaiseFormLink] FROM [LDV].[dbo].[PLDetails];",            # [DB].[schema].[bảng] -> đọc DB khác
    "Certificate": "SELECT RowLevel, SystemNo, [System Description], SubSystemNo, [SubSystem Description], Discipline, [PLTotal A], [PLTotal B], [PLTotal C], [PLClosed A], [PLClosed B], [PLClosed C], [Total CC-ITR], [Completed CC-ITR], [CC-DAC Status], [CC-DAC Date], [CC-CSSC Status], [CC-CSSC Date], [Total PC-ITR], [Completed PC-ITR], [PC-DAC Status], [PC-DAC Date], [RFC Status], [RFC Date], FTPNo, [FTP Description], [FTP Status], [FTP Date], [SHC Status], [SHC Date] FROM dbo.vw_CertificationReport ORDER BY SortSystemNo, SortSubSystemNo, RowLevel, SortDiscipline;",
    "FTP": "SELECT * FROM [LDV].[dbo].[FTP_status];",
}
