# -*- coding: utf-8 -*-
"""Cấu hình và hằng số dùng chung cho toàn ứng dụng.

Muốn đổi màu, đổi máy chủ SQL, thêm nguồn dữ liệu, thêm mục trên cây...
-> chỉ cần sửa file này, không cần đụng vào code giao diện.
"""

import json                                 # Đọc/ghi settings.json
import os                                   # Xử lý đường dẫn file/thư mục

# ---------------------------------------------------------------------------
# ĐƯỜNG DẪN
# ---------------------------------------------------------------------------
PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))   # Thư mục huc/ (chứa file config.py này)
BASE_DIR = os.path.dirname(PACKAGE_DIR)                     # Thư mục dự án (chứa huc_app.py) = cha của huc/
# ICON_TITLE (logo trái + icon cửa sổ) và ICON_TOOLBAR (logo phải) được đặt ở phần CẤU HÌNH NGƯỜI DÙNG bên dưới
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
PAGE_SETTINGS = "Settings"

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
# SQL SERVER + LOGO - CẤU HÌNH NGƯỜI DÙNG (sửa trong menu Settings > Configuration...)
# ---------------------------------------------------------------------------
# Giá trị mặc định nằm ở DEFAULT_SETTINGS. Cửa sổ Settings lưu thay đổi vào settings.json
# (cạnh huc_app.py, đã có trong .gitignore) -> mở app lần sau sẽ đọc lại file đó.
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")

DEFAULT_SETTINGS = {
    "sql_server": r"localhost\SQLEXPRESS",                      # Tên máy\instance
    "sql_database": "LDV",                                      # Database mặc định
    "sql_driver": "ODBC Driver 18 for SQL Server",
    "sql_auth": "sql",                                          # "sql" = SQL Server Authentication, "windows" = Windows Authentication
    "sql_user": os.environ.get("HUC_SQL_USER", "sa"),           # Tên đăng nhập SQL
    "sql_password": os.environ.get("HUC_SQL_PASSWORD", "admin@123"),  # Mật khẩu - nên nhập trong Settings, KHÔNG ghi vào code/git
    "sql_encrypt": "yes",                                       # yes = Mandatory, no = Optional, strict = Strict (giống SSMS)
    "sql_trust_cert": True,                                     # Trust Server Certificate (SQL Express dùng chứng chỉ tự ký)
    "logo_left": os.path.join("icon", "icon_tilte.ico"),        # Logo trái header + icon cửa sổ (đường dẫn tương đối = tính từ BASE_DIR)
    "logo_right": os.path.join("icon", "icon_toolbar.ico"),     # Logo phải header
}


def resolve_path(path):
    """Đường dẫn tương đối -> tính từ thư mục dự án; tuyệt đối -> giữ nguyên."""
    return path if os.path.isabs(path) else os.path.join(BASE_DIR, path)


def _odbc_value(value):
    """Bọc giá trị trong { } để mật khẩu chứa ; = { } vẫn hợp lệ (dấu } bên trong phải nhân đôi)."""
    return "{" + value.replace("}", "}}") + "}"


def build_conn_str(s):
    """Tạo chuỗi kết nối ODBC từ một dict cấu hình (cùng khóa với DEFAULT_SETTINGS)."""
    parts = [
        f"DRIVER={{{s['sql_driver']}}};",                       # {{ }} trong f-string = ký tự { } thật
        f"SERVER={s['sql_server']};",
        f"DATABASE={s['sql_database']};",
    ]
    if s["sql_auth"] == "windows":
        parts.append("Trusted_Connection=yes;")                 # Dùng tài khoản Windows đang đăng nhập
    else:
        parts.append(f"UID={_odbc_value(s['sql_user'])};")      # SQL Server Authentication: user
        parts.append(f"PWD={_odbc_value(s['sql_password'])};")  # SQL Server Authentication: mật khẩu
    parts.append(f"Encrypt={s['sql_encrypt']};")
    parts.append(f"TrustServerCertificate={'yes' if s['sql_trust_cert'] else 'no'};")
    return "".join(parts)


def load_settings():
    """Đọc settings.json, trộn với DEFAULT_SETTINGS (khóa thiếu/lạ -> dùng mặc định)."""
    settings = dict(DEFAULT_SETTINGS)
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, encoding="utf-8") as f:
                saved = json.load(f)
            settings.update({k: v for k, v in saved.items() if k in DEFAULT_SETTINGS})
        except (OSError, ValueError) as e:                      # File hỏng -> dùng mặc định, không làm sập app
            print(f"[config] Lỗi đọc {SETTINGS_FILE}: {e} -> dùng cấu hình mặc định")
    return settings


def save_settings(settings):
    """Ghi cấu hình ra settings.json rồi áp dụng ngay cho app đang chạy."""
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)
    apply_settings(settings)


def apply_settings(settings):
    """Cập nhật các biến SQL_* / ICON_* / CONN_STR của module này.

    ⚠ Module khác phải đọc qua `config.CONN_STR` (không phải `from huc.config import CONN_STR`)
      thì mới thấy giá trị mới sau khi lưu Settings.
    """
    global SETTINGS, SQL_SERVER, SQL_DATABASE, SQL_DRIVER, SQL_USER, SQL_PASSWORD
    global CONN_STR, ICON_TITLE, ICON_TOOLBAR
    SETTINGS = dict(settings)
    SQL_SERVER = settings["sql_server"]
    SQL_DATABASE = settings["sql_database"]
    SQL_DRIVER = settings["sql_driver"]
    SQL_USER = settings["sql_user"]
    SQL_PASSWORD = settings["sql_password"]
    CONN_STR = build_conn_str(settings)                         # Chuỗi kết nối DUY NHẤT cho cả app
    ICON_TITLE = resolve_path(settings["logo_left"])
    ICON_TOOLBAR = resolve_path(settings["logo_right"])


apply_settings(load_settings())                                 # Chạy 1 lần khi import config

# Nhánh con của "Display Data" trên cây -> câu truy vấn. None = chưa có bảng dữ liệu.
DATA_SOURCES = {
    # Cùng thứ tự cột với file Excel xuất ra (export_cs_status.py); RowLevel dùng để phân cấp, không hiển thị/xuất
    "Checksheet Status": ("SELECT RowLevel, SystemNo, SysDescription, SubSystemNo, SubSystemDescription, "
                          "ChecksheetID, Discipline, CheckSheetType, CheckSheetDesc, Phase, "
                          "TagNo, TagDescription, TagStatus, AcceptedDate, TotalMhr, AchieveMhr, RemainMhr "
                          "FROM dbo.vw_CS_status "
                          "ORDER BY SortSystemNo, SortSubSystemNo, RowLevel, ChecksheetID;"),
    "Punch List": ("SELECT [PLNo], [SubSysNo], [Category], [PLStatus], [PLDescription], [CorrectionAction], "
                    "[Discipline], [Module], [Location], [TagNo], [TagDescription], [Phase], [PackageName], "
                    "[ActionBy], [TargetDate], [ForecastDate], [ObserveBy], [ObserveDate], [CreateDate], "
                    "[CompDate], [EngineeringRequire], [MaterialRequire], [MaterialName], [MaterialDate], "
                    "[VendorRequire], [VendorName], [VendorDate], [ExpectedMhr], [DrawingNo], [OSDUniqueID], [FATPunchNo], [RaiseFormLink] "
                    "FROM [LDV].[dbo].[PLDetails];"),            # [DB].[schema].[bảng] -> đọc DB khác
    # RowLevel: 1 = System, 2 = SubSystem, 3 = Discipline -> dùng để tô màu + phân cấp checkbox (không hiển thị)
    "Certificate": ("SELECT RowLevel, SystemNo, [System Description], SubSystemNo, [SubSystem Description], Discipline, "
                    "[PLTotal A], [PLTotal B], [PLTotal C], [PLClosed A], [PLClosed B], [PLClosed C], [Total CC-ITR], [Completed CC-ITR], "
                    "[CC-DAC Status], [CC-DAC Date], [CC-CSSC Status], [CC-CSSC Date], [Total PC-ITR], [Completed PC-ITR], [PC-DAC Status], [PC-DAC Date], "
                    "[RFC Status], [RFC Date], FTPNo, [FTP Description], [FTP Status], [FTP Date], [SHC Status], [SHC Date] "
                    "FROM dbo.vw_CertificationReport ORDER BY SortSystemNo, SortSubSystemNo, RowLevel, SortDiscipline;"),
    "FTP": "SELECT * FROM [LDV].[dbo].[FTP_status];",
}

# Header file PDF khi xuất ở trang Display Data (nút "Export Table Data" + chọn "PDF")
PDF_HEADER_TITLE = "LDV-A Offshore"                             # Dòng 1 ở giữa header
PDF_SUBTITLES = {                                               # Dòng 2: theo nguồn dữ liệu (không có -> dùng tên nguồn)
    "Checksheet Status": "Detailed Check Sheet",
    "Certificate": "Certification Report",
    "Punch List": "Punch List",
    "FTP": "FTP Status",
}
