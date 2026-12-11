# -*- coding: utf-8 -*-
"""Tính số liệu cho Dashboard từ 5 bảng/view SQL Server.

File này KHÔNG dùng wx -> chạy/kiểm tra được mà không cần mở giao diện.
Đầu vào là dữ liệu thô do db.get_dashboard_raw() trả về; đầu ra là dict cùng
cấu trúc với DASHBOARD_SAMPLE trong config.py -> DashboardPanel.set_data(data).

Vai trò của từng nguồn:
    dbo.[Plan]                 -> phạm vi subsystem/system (mẫu số KPI) + ngày kế hoạch cho S-curve
    dbo.vw_CS_status           -> ITR: tổng / đã xong theo Discipline (MC = CC-ITR, PC = PC-ITR),
                                  AcceptedDate làm đường thực tế S-curve
    dbo.PLDetails              -> Punch List: Open / Total theo Category và Discipline
    dbo.FTP_status             -> thẻ FTP: số CTP Approved / tổng
    dbo.vw_CertificationReport -> thẻ CSSC, RFC (dòng cấp Subsystem), SHC (dòng cấp System)

Quy ước so khớp trạng thái: bỏ khoảng trắng, không phân biệt hoa/thường.
"""

from datetime import date, datetime, timedelta

from huc.logger import log

ITR_DONE = "completed"                      # vw_CS_status.TagStatus
PUNCH_CLOSED = "closed"                     # PLDetails.PLStatus
APPROVED = "approved"                       # FTP_status.CTPStatus và các cột Status của vw_CertificationReport
NO_VALUE = "(Trống)"                        # Nhãn cho Discipline/Category bị NULL


# ---------------------------------------------------------------------------
# Hàm nhỏ
# ---------------------------------------------------------------------------
def _text(v):
    """Giá trị ô -> chuỗi đã bỏ khoảng trắng; NULL hoặc chữ 'NULL' -> ''."""
    if v is None:
        return ""
    s = str(v).strip()
    return "" if s.upper() == "NULL" else s


def _is(v, word):
    return _text(v).lower() == word


def to_date(v):
    """pyodbc có thể trả date, datetime hoặc chuỗi 'YYYY-MM-DD' -> date (lỗi/NULL -> None)."""
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    s = _text(v)
    if not s:
        return None
    try:
        return datetime.strptime(s[:10], "%Y-%m-%d").date()
    except ValueError:
        log("dashboard_data.to_date", f"Bỏ qua ngày không đọc được: {s!r}")
        return None


def _system_of(subsystem):
    """'01.09' -> '01' (SystemNo = phần trước dấu chấm)."""
    return subsystem.split(".")[0] if subsystem else ""


def _group(records, key, is_open_or_done):
    """[(tên, số đếm, tổng)] theo key, sắp xếp theo tên."""
    counts = {}
    for r in records:
        name = key(r) or NO_VALUE
        c = counts.setdefault(name, [0, 0])
        c[0] += 1 if is_open_or_done(r) else 0
        c[1] += 1
    return [(name, c[0], c[1]) for name, c in sorted(counts.items())]


# ---------------------------------------------------------------------------
# Từng khối của dashboard
# ---------------------------------------------------------------------------
def _itr_blocks(itrs):
    cc = [r for r in itrs if _text(r["Phase"]).upper() == "MC"]
    pc = [r for r in itrs if _text(r["Phase"]).upper() == "PC"]
    done = lambda r: _is(r["TagStatus"], ITR_DONE)
    discipline = lambda r: _text(r["Discipline"])
    return _group(cc, discipline, done), _group(pc, discipline, done)


def _punch_blocks(punches):
    open_ = lambda r: not _is(r["PLStatus"], PUNCH_CLOSED)
    category = lambda r: f"Cat {_text(r['Category'])}" if _text(r["Category"]) else ""
    discipline = lambda r: _text(r["Discipline"])
    return _group(punches, category, open_), _group(punches, discipline, open_)


def _certificate_kpis(plan, certs, ftps):
    """CSSC / RFC / SHC đếm trên vw_CertificationReport, mẫu số lấy từ Plan."""
    sub_rows = [r for r in certs if _text(r["SubSystemNo"]) and not _text(r["Discipline"])]   # Dòng cấp Subsystem
    sys_rows = [r for r in certs if not _text(r["SubSystemNo"])]                              # Dòng cấp System

    # Phạm vi = mọi subsystem trong Plan (+ subsystem chỉ có trong report, nếu có) để không bỏ sót
    subsystems = {_text(r["SubSystem"]) for r in plan if _text(r["SubSystem"])}
    subsystems |= {_text(r["SubSystemNo"]) for r in sub_rows}
    systems = {_system_of(s) for s in subsystems} | {_text(r["SystemNo"]) for r in sys_rows if _text(r["SystemNo"])}

    cssc = {_text(r["SubSystemNo"]) for r in sub_rows if _is(r["CC-CSSC Status"], APPROVED)}
    rfc = {_text(r["SubSystemNo"]) for r in sub_rows if _is(r["RFC Status"], APPROVED)}
    shc = {_text(r["SystemNo"]) for r in sys_rows if _is(r["SHC Status"], APPROVED)}
    ftp_done = sum(1 for r in ftps if _is(r["CTPStatus"], APPROVED))

    return [("CSSC", len(cssc), len(subsystems)),
            ("RFC", len(rfc), len(subsystems)),
            ("FTP", ftp_done, len(ftps)),
            ("SHC", len(shc), len(systems))]


def _scurve(plan, itrs, today):
    """% lũy kế theo tuần (bắt đầu Thứ Hai).

    Ngày kế hoạch của 1 ITR = ngày trong Plan của subsystem chứa nó:
        MC (CC-ITR) -> Plan.CSSC, PC (PC-ITR) -> Plan.RFC; thiếu thì lấy ngày còn lại.
    Thực tế = AcceptedDate của ITR đã Completed. Mẫu số = TỔNG số ITR
    (ITR chưa có ngày kế hoạch vẫn tính vào mẫu số -> đường kế hoạch có thể không chạm 100%).
    """
    plan_dates = {_text(r["SubSystem"]): (to_date(r["CSSC"]), to_date(r["RFC"])) for r in plan}
    planned, actual, unplanned = [], [], 0
    for r in itrs:
        cssc, rfc = plan_dates.get(_text(r["SubSystemNo"]), (None, None))
        d = (cssc or rfc) if _text(r["Phase"]).upper() == "MC" else (rfc or cssc)
        if d:
            planned.append(d)
        else:
            unplanned += 1
        if _is(r["TagStatus"], ITR_DONE):
            a = to_date(r["AcceptedDate"])
            if a:
                actual.append(a)

    total = len(itrs)
    all_dates = planned + actual
    if not total or not all_dates:
        return [], [], [], unplanned

    start = min(all_dates)
    start -= timedelta(days=start.weekday())                     # Lùi về Thứ Hai
    end = max(all_dates + [today])
    labels, plan_pct, actual_pct = [], [], []
    week = start
    while week <= end:
        week_end = week + timedelta(days=6)
        labels.append(week.strftime("%d/%m/%y"))
        plan_pct.append(round(100 * sum(d <= week_end for d in planned) / total, 1))
        if week <= today:                                        # Thực tế chỉ vẽ tới tuần hiện tại
            actual_pct.append(round(100 * sum(d <= week_end for d in actual) / total, 1))
        week += timedelta(days=7)
    return labels, plan_pct, actual_pct, unplanned


# ---------------------------------------------------------------------------
# Hàm chính
# ---------------------------------------------------------------------------
def build_dashboard(raw, today=None):
    """raw = {"plan": [...], "itr": [...], "punch": [...], "ftp": [...], "cert": [...]},
    mỗi phần là list dict {tên cột: giá trị}. Trả về dict cho DashboardPanel.set_data()."""
    today = today or date.today()
    plan, itrs, punches, ftps, certs = (raw[k] for k in ("plan", "itr", "punch", "ftp", "cert"))

    itr_done = sum(1 for r in itrs if _is(r["TagStatus"], ITR_DONE))
    cc_itr, pc_itr = _itr_blocks(itrs)
    punch_cat, punch_disc = _punch_blocks(punches)
    labels, plan_pct, actual_pct, unplanned = _scurve(plan, itrs, today)

    data = {
        "kpi": [("Overall ITR", itr_done, len(itrs))] + _certificate_kpis(plan, certs, ftps),
        "cc_itr": cc_itr,
        "pc_itr": pc_itr,
        "scurve_labels": labels,
        "scurve_plan": plan_pct,
        "scurve_actual": actual_pct,
        "scurve_unplanned": unplanned,
        "punch_category": punch_cat,
        "punch_discipline": punch_disc,
    }
    log("dashboard_data.build_dashboard",
        f"KPI={data['kpi']} | {len(labels)} tuần S-curve | {unplanned} ITR chưa có ngày kế hoạch")
    return data
