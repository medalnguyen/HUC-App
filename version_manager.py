# -*- coding: utf-8 -*-
"""version_manager.py - Quản lý phiên bản cho CẢ DỰ ÁN huc_app (không cần Git, không cần PowerShell).

Đặt file này ở thư mục dự án (cùng chỗ với huc_app.py và thư mục huc/).

CÁCH DÙNG
  1) Dễ nhất: mở file này trong IDE (VS Code, Thonny, IDLE...) rồi bấm Run (F5)
     -> menu hiện ra, chọn chức năng bằng số.
  2) Hoặc dòng lệnh (cmd):
       python version_manager.py status
       python version_manager.py bump patch "Sửa lỗi nút Add"
       python version_manager.py bump minor "Thêm trang Punch List"
       python version_manager.py list
       python version_manager.py diff 0.1.0 current
       python version_manager.py restore 0.1.0

NÓ LÀM GÌ
  - Số phiên bản nằm ở huc/version.py  (__version__ = "x.y.z").
  - Mỗi lần tăng phiên bản: nén TOÀN BỘ file .py của dự án (huc_app.py, version_manager.py,
    huc/**/*.py) thành 1 file versions/huc_app_vX.Y.Z_<ngày giờ>.zip
    và ghi 1 dòng vào versions/changelog.json (ngày, người làm, ghi chú, file nào đã đổi).
  - status: cho biết file nào đã thay đổi kể từ lần lưu gần nhất.
  - diff  : so sánh 2 phiên bản theo từng file (console + file HTML mở bằng trình duyệt).
  - restore: khôi phục cả dự án về phiên bản cũ (luôn nén bản hiện tại vào versions/_backup trước).

QUY TẮC TĂNG SỐ (Semantic Versioning)
  patch: 0.1.0 -> 0.1.1   sửa lỗi nhỏ
  minor: 0.1.1 -> 0.2.0   thêm chức năng mới
  major: 0.2.0 -> 1.0.0   thay đổi lớn (vd. đổi cấu trúc database)
"""

import argparse                       # Đọc tham số dòng lệnh
import difflib                        # So sánh văn bản
import getpass                        # Tên tài khoản Windows đang đăng nhập
import hashlib                        # "Dấu vân tay" file -> biết file có đổi không
import json                           # Đọc/ghi changelog.json
import re                             # Tìm dòng __version__
import sys
import zipfile                        # Nén / giải nén bản sao dự án
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):              # Console không in được tiếng Việt -> thay bằng '?'
    sys.stdout.reconfigure(errors="replace")

# ---------------------------------------------------------------------------
# CẤU HÌNH
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent         # Thư mục dự án
VERSION_FILE = BASE_DIR / "huc" / "version.py"     # Nơi ghi số phiên bản
VERSIONS_DIR = BASE_DIR / "versions"               # Chứa các bản sao .zip
BACKUP_DIR = VERSIONS_DIR / "_backup"              # Sao lưu tự động trước khi restore
CHANGELOG_FILE = VERSIONS_DIR / "changelog.json"   # Nhật ký (app cũng đọc file này cho menu Help)

# Những file được đưa vào phiên bản (đường dẫn tương đối so với BASE_DIR, dạng glob)
TRACKED_PATTERNS = ["huc_app.py", "version_manager.py", "huc/**/*.py"]
# Bỏ qua các thư mục này dù khớp pattern
IGNORED_DIRS = {"versions", "__pycache__", ".venv", "venv"}

VERSION_RE = re.compile(r'^__version__\s*=\s*["\'](\d+)\.(\d+)\.(\d+)["\']', re.MULTILINE)


# ---------------------------------------------------------------------------
# HÀM TIỆN ÍCH
# ---------------------------------------------------------------------------
def fmt(v):
    """(0, 1, 2) -> '0.1.2'"""
    return ".".join(str(x) for x in v)


def parse(text):
    """'0.1.2' hoặc 'v0.1.2' -> (0, 1, 2)."""
    parts = text.strip().lstrip("v").split(".")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        raise ValueError(f"Số phiên bản '{text}' không đúng dạng X.Y.Z")
    return tuple(int(p) for p in parts)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tracked_files():
    """Danh sách file dự án cần quản lý, dạng {'huc/db.py': Path(...)} (dấu / kể cả trên Windows)."""
    found = {}
    for pattern in TRACKED_PATTERNS:
        for p in BASE_DIR.glob(pattern):
            rel = p.relative_to(BASE_DIR)
            if p.is_file() and not (set(rel.parts) & IGNORED_DIRS):
                found[rel.as_posix()] = p
    return dict(sorted(found.items()))


def current_contents():
    """{tên file: nội dung bytes} của dự án hiện tại."""
    return {name: path.read_bytes() for name, path in tracked_files().items()}


def snapshot_contents(entry):
    """{tên file: nội dung bytes} của một phiên bản đã lưu.

    Hỗ trợ cả bản sao kiểu cũ (1 file huc_app_v...py, trước khi tách module).
    """
    path = VERSIONS_DIR / entry["file"]
    if not path.exists():
        raise FileNotFoundError(f"Không thấy {path}")
    if path.suffix == ".py":                       # Bản cũ: chỉ có 1 file huc_app.py
        return {"huc_app.py": path.read_bytes()}
    with zipfile.ZipFile(path) as z:
        return {name: z.read(name) for name in z.namelist()}


def file_hashes(contents):
    return {name: sha(data) for name, data in contents.items()}


def read_version():
    m = VERSION_RE.search(VERSION_FILE.read_text(encoding="utf-8"))
    if not m:
        raise RuntimeError(f'Không tìm thấy __version__ = "x.y.z" trong {VERSION_FILE}')
    return tuple(int(x) for x in m.groups())


def write_version(new_version):
    text = VERSION_FILE.read_text(encoding="utf-8")
    VERSION_FILE.write_text(VERSION_RE.sub(f'__version__ = "{fmt(new_version)}"', text, count=1),
                            encoding="utf-8")


def load_changelog():
    if CHANGELOG_FILE.exists():
        return json.loads(CHANGELOG_FILE.read_text(encoding="utf-8"))
    return []


def save_changelog(entries):
    VERSIONS_DIR.mkdir(exist_ok=True)
    CHANGELOG_FILE.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")


def find_entry(version_text, entries):
    target = fmt(parse(version_text))
    for e in entries:
        if e["version"] == target:
            return e
    raise ValueError(f"Không có phiên bản {target} trong changelog. Dùng lệnh 'list' để xem.")


def compare(old, new):
    """So sánh 2 bộ file -> (thêm mới, đã sửa, đã xóa)."""
    added = sorted(set(new) - set(old))
    removed = sorted(set(old) - set(new))
    changed = sorted(n for n in set(old) & set(new) if sha(old[n]) != sha(new[n]))
    return added, changed, removed


def write_zip(dest, contents):
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in contents.items():
            z.writestr(name, data)


def snapshot(version, note, kind, changed_files):
    """Nén toàn bộ dự án hiện tại vào versions/ và ghi changelog."""
    VERSIONS_DIR.mkdir(exist_ok=True)
    contents = current_contents()
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    dest = VERSIONS_DIR / f"huc_app_v{fmt(version)}_{stamp}.zip"
    write_zip(dest, contents)
    entries = load_changelog()
    entries.append({
        "version": fmt(version),
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "type": kind,
        "author": getpass.getuser(),
        "note": note,
        "file": dest.name,
        "changed": changed_files,                      # File nào thay đổi so với bản trước
        "hashes": file_hashes(contents),               # Dùng để phát hiện thay đổi lần sau
    })
    save_changelog(entries)
    print(f"✔ Đã lưu phiên bản {fmt(version)} ({len(contents)} file) -> versions/{dest.name}")


def changes_since_last(entries):
    """(thêm, sửa, xóa) của dự án hiện tại so với phiên bản lưu gần nhất."""
    last = entries[-1]
    now = file_hashes(current_contents())
    if "hashes" in last:
        old = last["hashes"]
    else:                                              # Bản ghi kiểu cũ: tính lại từ file snapshot
        old = file_hashes(snapshot_contents(last))
    added = sorted(set(now) - set(old))
    removed = sorted(set(old) - set(now))
    changed = sorted(n for n in set(now) & set(old) if now[n] != old[n])
    return added, changed, removed


def print_changes(added, changed, removed):
    for n in added:
        print(f"   + {n}  (file mới)")
    for n in changed:
        print(f"   ~ {n}  (đã sửa)")
    for n in removed:
        print(f"   - {n}  (đã xóa)")


# ---------------------------------------------------------------------------
# CÁC LỆNH
# ---------------------------------------------------------------------------
def cmd_status():
    print(f"Dự án     : {BASE_DIR}")
    print(f"Phiên bản : {fmt(read_version())}")
    print(f"Số file   : {len(tracked_files())} file .py được quản lý")
    entries = load_changelog()
    if not entries:
        print("Changelog : (trống) -> chạy 'init' để lưu phiên bản đầu tiên.")
        return
    last = entries[-1]
    print(f"Lưu gần nhất: v{last['version']} lúc {last['date']} - {last['note']}")
    added, changed, removed = changes_since_last(entries)
    if not (added or changed or removed):
        print("Trạng thái: KHÔNG có thay đổi kể từ lần lưu gần nhất.")
    else:
        print("Trạng thái: CÓ thay đổi chưa lưu -> dùng 'bump' để tạo phiên bản mới:")
        print_changes(added, changed, removed)


def cmd_init(note="Phiên bản đầu tiên"):
    if load_changelog():
        print("Changelog đã có dữ liệu, không cần init. Dùng 'bump' để tạo phiên bản mới.")
        return
    snapshot(read_version(), note, "init", sorted(tracked_files()))


def cmd_bump(part, note):
    if part not in ("major", "minor", "patch"):
        raise ValueError("Loại tăng phải là: major, minor hoặc patch")
    if not note.strip():
        raise ValueError("Hãy ghi chú ngắn bạn đã thay đổi gì.")
    entries = load_changelog()
    if not entries:
        print("Changelog trống -> lưu phiên bản hiện tại làm mốc trước.")
        cmd_init()
        entries = load_changelog()
    added, changed, removed = changes_since_last(entries)
    if not (added or changed or removed):
        print("⚠ Dự án chưa thay đổi gì so với lần lưu gần nhất -> không tạo phiên bản mới.")
        return
    base = max([read_version()] + [parse(e["version"]) for e in entries])  # Phòng trường hợp vừa restore bản cũ
    major, minor, patch = base
    new = {"major": (major + 1, 0, 0), "minor": (major, minor + 1, 0), "patch": (major, minor, patch + 1)}[part]
    write_version(new)                                 # Ghi số mới TRƯỚC để bản nén chứa đúng số
    print_changes(added, changed, removed)
    changed_list = added + changed + removed
    if "huc/version.py" not in changed_list:
        changed_list.append("huc/version.py")
    snapshot(new, note, part, sorted(changed_list))
    print(f"  {fmt(base)} -> {fmt(new)}")


def cmd_list():
    entries = load_changelog()
    if not entries:
        print("Chưa có phiên bản nào. Chạy 'init' trước.")
        return
    print(f"{'Phiên bản':<10} {'Ngày':<17} {'Loại':<6} {'Người':<12} Ghi chú")
    print("-" * 90)
    for e in entries:
        print(f"{e['version']:<10} {e['date']:<17} {e['type']:<6} {e['author']:<12} {e['note']}")
        if e.get("changed") and e["type"] != "init":
            print(f"{'':<10} file đổi: {', '.join(e['changed'])}")


def cmd_diff(old, new="current"):
    """So sánh 2 phiên bản theo từng file. 'current' = dự án đang có."""
    entries = load_changelog()

    def resolve(v):
        if v == "current":
            return current_contents(), "hiện tại"
        e = find_entry(v, entries)
        return snapshot_contents(e), f"v{e['version']}"

    files_a, label_a = resolve(old)
    files_b, label_b = resolve(new)
    added, changed, removed = compare(files_a, files_b)
    if not (added or changed or removed):
        print("Hai phiên bản giống hệt nhau.")
        return
    print(f"So sánh {label_a} -> {label_b}:")
    print_changes(added, changed, removed)

    html_parts = []
    hd = difflib.HtmlDiff(wrapcolumn=100)
    for name in added + changed + removed:
        a = files_a.get(name, b"").decode("utf-8", errors="replace").splitlines()
        b = files_b.get(name, b"").decode("utf-8", errors="replace").splitlines()
        diff = list(difflib.unified_diff(a, b, f"{label_a}/{name}", f"{label_b}/{name}", lineterm=""))
        print("\n" + "\n".join(diff))
        html_parts.append(f"<h2>{name}</h2>" + hd.make_table(a, b, label_a, label_b, context=True))

    VERSIONS_DIR.mkdir(exist_ok=True)
    out = VERSIONS_DIR / f"diff_{old}_vs_{new}.html"
    page = hd.make_file([], [], "", "")                 # Lấy khung HTML có sẵn CSS của difflib
    page = page.replace("<body>", "<body>" + "".join(html_parts), 1)
    out.write_text(page, encoding="utf-8")
    print(f"\nBản so sánh dạng bảng: {out}  (mở bằng trình duyệt)")


def cmd_restore(version):
    """Khôi phục cả dự án về phiên bản cũ. Bản hiện tại được nén vào _backup trước."""
    e = find_entry(version, load_changelog())
    target = snapshot_contents(e)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    backup = BACKUP_DIR / f"before_restore_{datetime.now():%Y-%m-%d_%H%M%S}.zip"
    write_zip(backup, current_contents())
    for name, data in target.items():
        dest = BASE_DIR / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    extra = sorted(set(tracked_files()) - set(target))
    print(f"✔ Đã khôi phục v{e['version']} ({len(target)} file)")
    print(f"  Bản trước khi khôi phục: {backup}")
    if extra:
        print("  ⚠ Các file sau KHÔNG có trong phiên bản cũ, tôi để nguyên (tự xóa nếu cần):")
        for n in extra:
            print(f"     {n}")


# ---------------------------------------------------------------------------
# MENU TƯƠNG TÁC (bấm Run trong IDE)
# ---------------------------------------------------------------------------
def interactive():
    actions = {
        "1": ("Xem trạng thái (file nào đã đổi)", lambda: cmd_status()),
        "2": ("Lưu phiên bản đầu tiên (init)", lambda: cmd_init()),
        "3": ("Tăng PATCH (sửa lỗi)", lambda: cmd_bump("patch", input("Ghi chú thay đổi: "))),
        "4": ("Tăng MINOR (thêm chức năng)", lambda: cmd_bump("minor", input("Ghi chú thay đổi: "))),
        "5": ("Tăng MAJOR (thay đổi lớn)", lambda: cmd_bump("major", input("Ghi chú thay đổi: "))),
        "6": ("Danh sách phiên bản", lambda: cmd_list()),
        "7": ("So sánh 2 phiên bản",
              lambda: cmd_diff(input("Phiên bản cũ (vd 0.1.0): "),
                               input("Phiên bản mới (Enter = hiện tại): ") or "current")),
        "8": ("Khôi phục phiên bản cũ", _restore_with_confirm),
    }
    while True:
        print("\n=== QUẢN LÝ PHIÊN BẢN huc_app ===")
        for key, (label, _) in actions.items():
            print(f"  {key}. {label}")
        print("  0. Thoát")
        choice = input("Chọn: ").strip()
        if choice == "0":
            break
        if choice not in actions:
            print("Lựa chọn không hợp lệ.")
            continue
        try:
            actions[choice][1]()
        except Exception as ex:
            print(f"✘ Lỗi: {ex}")


def _restore_with_confirm():
    v = input("Khôi phục về phiên bản: ").strip()
    if input(f"Ghi đè các file dự án bằng v{v}? (y/n): ").strip().lower() == "y":
        cmd_restore(v)
    else:
        print("Đã hủy.")


# ---------------------------------------------------------------------------
# DÒNG LỆNH
# ---------------------------------------------------------------------------
def main(argv=None):
    parser = argparse.ArgumentParser(description="Quản lý phiên bản dự án huc_app")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("status")
    p_init = sub.add_parser("init")
    p_init.add_argument("note", nargs="?", default="Phiên bản đầu tiên")
    p_bump = sub.add_parser("bump")
    p_bump.add_argument("part", choices=["major", "minor", "patch"])
    p_bump.add_argument("note")
    sub.add_parser("list")
    p_diff = sub.add_parser("diff")
    p_diff.add_argument("old")
    p_diff.add_argument("new", nargs="?", default="current")
    p_restore = sub.add_parser("restore")
    p_restore.add_argument("version")

    args = parser.parse_args(argv)
    if args.cmd is None:
        interactive()
        return 0
    try:
        {"status": lambda: cmd_status(),
         "init": lambda: cmd_init(args.note),
         "bump": lambda: cmd_bump(args.part, args.note),
         "list": lambda: cmd_list(),
         "diff": lambda: cmd_diff(args.old, args.new),
         "restore": lambda: cmd_restore(args.version)}[args.cmd]()
    except Exception as ex:
        print(f"✘ Lỗi: {ex}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
