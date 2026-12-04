# -*- coding: utf-8 -*-
"""Kiểm tra thư mục đã đóng gói: không được lẫn dữ liệu/công cụ dùng khi phát triển.
Chạy: python tools\\kiem_tra_goi.py dist\\QuanLyTaiSan   (thoát mã 1 nếu phát hiện vi phạm)"""
import fnmatch
import os
import sys

CAM_TEN_FILE = ["*.db", "*.db-wal", "*.db-shm", "*.sqlite*", "*.csv", "*.yaml", "*.yml", "*.md", "*.bak", "test_*.py", "tests", "*dummy*",
                "cau_hinh.json", "ket_qua_*", "*.zip", "gen_*.py", "demo_*.py", "ui_smoke*", "do_hieu_nang*", "data_dummy", "templates", "docs", "tools"]
BAT_BUOC = ["QuanLyTaiSan.exe"]


def main(goc):
    if not os.path.isdir(goc):
        print("Không thấy thư mục:", goc); return 1
    vi_pham, tong, n = [], 0, 0
    for d, ds, fs in os.walk(goc):
        for ten in ds + fs:
            if ten.lower() == "base_library.zip" or ".dist-info" in d.lower() or ten.lower().endswith(".dist-info"):
                continue                                    # thành phần của PyInstaller / siêu dữ liệu thư viện, không phải dữ liệu dự án
            if any(fnmatch.fnmatch(ten.lower(), m.lower()) for m in CAM_TEN_FILE):
                # thư mục "test*"/"docs" nằm trong thư viện bên thứ ba không tính; chỉ chặn đúng tên file/thư mục dữ liệu của dự án
                if ten.lower() in ("tests", "docs", "tools", "templates") and "taisan" not in d.lower() and d.rstrip("\\/") != goc.rstrip("\\/"):
                    continue
                vi_pham.append(os.path.relpath(os.path.join(d, ten), goc))
        for f in fs:
            n += 1; tong += os.path.getsize(os.path.join(d, f))
    thieu = [b for b in BAT_BUOC if not os.path.exists(os.path.join(goc, b))]
    print(f"Gói: {n} file, {tong / 1048576:.1f} MB")
    for v in vi_pham:
        print("[VI PHẠM] có file/thư mục không được đóng gói:", v)
    for t in thieu:
        print("[THIẾU] cần có:", t)
    print("KẾT QUẢ: " + ("ĐẠT" if not vi_pham and not thieu else "KHÔNG ĐẠT"))
    return 0 if not vi_pham and not thieu else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join("dist", "QuanLyTaiSan")))
