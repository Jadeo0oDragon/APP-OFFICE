# -*- coding: utf-8 -*-
"""Đo hiệu năng ứng dụng trên MÁY CỦA BẠN. Không sửa CSDL của bạn: CSDL được sao chép sang thư mục tạm.
Cách chạy (PowerShell, trong thư mục dự án):
    python tools\\do_hieu_nang.py "D:\\...\\thu_nghiem.db" "D:\\...\\dl10k"
  - đối số 1: file CSDL THỬ đã nhập dữ liệu giả (đo tổng hợp, xuất báo cáo)
  - đối số 2 (tuỳ chọn): thư mục chứa 1_danh_muc_gia.xlsx, 2_don_vi_gia.xlsx, 3_nhap_lieu_gia_10000.xlsx (đo nhập 10.000 dòng vào CSDL tạm)
Kết quả in ra màn hình và lưu vào ket_qua_hieu_nang.txt (trong thư mục bạn đang đứng khi chạy lệnh; đường dẫn đầy đủ được in ở dòng cuối) (chỉ có thời gian, số dòng, cấu hình máy; KHÔNG có dữ liệu tài sản).
Không cần cài thêm thư viện."""
import ctypes
import os
import platform
import shutil
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))
KQ = []


def ram_dinh_mb():
    """RAM đỉnh của tiến trình (MB). Windows: PeakWorkingSetSize; Linux: ru_maxrss."""
    try:
        if os.name == "nt":
            class PMC(ctypes.Structure):
                _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong), ("PeakWorkingSetSize", ctypes.c_size_t),
                            ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                            ("PeakPagefileUsage", ctypes.c_size_t)]
            p = PMC(); p.cb = ctypes.sizeof(PMC)
            from ctypes import wintypes
            k32, ps = ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("psapi", use_last_error=True)
            k32.GetCurrentProcess.restype = wintypes.HANDLE                      # Python 64-bit: phải khai báo kiểu, nếu không đọc ra 0
            ps.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
            ps.GetProcessMemoryInfo.restype = wintypes.BOOL
            if not ps.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(p), p.cb):
                return float("nan")
            return p.PeakWorkingSetSize / 1048576
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    except Exception:                                       # noqa: BLE001
        return float("nan")


def do(ten, muc_tieu, ham):
    t = time.perf_counter()
    try:
        chi_tiet = ham() or ""
        ok = "Lỗi" if False else None
    except Exception as e:                                  # noqa: BLE001
        chi_tiet, ok = f"LỖI: {type(e).__name__}: {e}", False
    giay = time.perf_counter() - t
    dat = (ok is not False) and (muc_tieu is None or giay <= muc_tieu)
    KQ.append((ten, f"≤ {muc_tieu}s" if muc_tieu else "-", f"{giay:.2f}s", "ĐẠT" if dat else "KHÔNG ĐẠT", chi_tiet, ram_dinh_mb()))
    print(f"{ten:<42} {giay:7.2f}s  {'ĐẠT' if dat else 'KHÔNG ĐẠT'}  {chi_tiet}")


def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    try:
        sys.stdout.reconfigure(encoding="utf-8")            # PowerShell hiện đủ dấu tiếng Việt
    except Exception:                                       # noqa: BLE001
        pass
    db_goc = Path(sys.argv[1]); thu_muc_dl = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    if not db_goc.is_file():
        print(f"KHÔNG TÌM THẤY file CSDL: {db_goc}\n"
              "→ Kiểm tra lại đường dẫn. Tìm file .db bằng lệnh:\n"
              "  Get-ChildItem D:\\ -Recurse -Filter *.db -ErrorAction SilentlyContinue | Select-Object FullName, Length")
        return
    if thu_muc_dl and not (thu_muc_dl / "3_nhap_lieu_gia_10000.xlsx").is_file():
        print(f"CẢNH BÁO: thư mục {thu_muc_dl} không có 3_nhap_lieu_gia_10000.xlsx, sẽ bỏ qua phép đo nhập 10.000 dòng.")
    tmp = Path(tempfile.mkdtemp(prefix="hn_"))
    print(f"Python {platform.python_version()} | {platform.platform()} | CPU: {platform.processor() or '?'} | {os.cpu_count()} luồng")
    t0 = time.perf_counter()
    from taisan.db import ket_noi
    from taisan.tong_hop import tong_hop
    from taisan import xuat_excel, bao_cao_thuc_luc
    print(f"Nạp thư viện: {time.perf_counter() - t0:.2f}s (RAM đỉnh {ram_dinh_mb():.0f} MB)")

    # 1) Khởi động giao diện (tạo cửa sổ chính + 9 tab, đến khi vẽ xong), mục tiêu < 5s
    db = tmp / "thu.db"
    shutil.copy2(db_goc, db)
    for ext in ("-wal", "-shm"):
        if Path(str(db_goc) + ext).exists():
            shutil.copy2(str(db_goc) + ext, str(db) + ext)

    def khoi_dong():
        from taisan.ui import app as A
        A.CAU_HINH = str(tmp / "cau_hinh.json"); A.THU_MUC = str(tmp)
        a = A.App(str(db)); a.update(); a.destroy()
    try:
        do("Khởi động giao diện", 5, khoi_dong)
    except Exception as e:                                  # noqa: BLE001
        print("Không đo được giao diện:", e)

    con = ket_noi(str(db))
    n = con.execute("SELECT COUNT(*) FROM ban_ghi WHERE huy=0").fetchone()[0]
    print(f"CSDL thử: {n:,} bản ghi hiệu lực")
    do("Tổng hợp toàn bộ (ca_hai)", 10, lambda: f"{len(tong_hop(con, pham_vi='ca_hai')):,} ô")
    do("Xuất ma trận Excel (cấp xã, SL kiểm kê)", 10, lambda: xuat_excel.xuat_ma_tran(con, tmp / "mt.xlsx", pham_vi="xa", chi_so=("kiem_ke",)) and "")
    do("Xuất thực lực – định mức", 10, lambda: bao_cao_thuc_luc.xuat_thuc_luc(con, tmp / "tl.xlsx") and "")
    do("Truy vấn tab Bản ghi (500 dòng đầu)", 2, lambda: f"{len(con.execute('SELECT * FROM ban_ghi ORDER BY id DESC LIMIT 500').fetchall())} dòng")
    con.close()

    # 2) Nhập 10.000 dòng vào CSDL tạm mới
    if thu_muc_dl and (thu_muc_dl / "3_nhap_lieu_gia_10000.xlsx").exists():
        from taisan.danh_muc import nhap_danh_muc_tu_excel, nhap_don_vi_tu_excel
        from taisan.nhap_excel import nhap_tu_excel
        c2 = ket_noi(str(tmp / "nhap.db"))
        nhap_danh_muc_tu_excel(c2, str(thu_muc_dl / "1_danh_muc_gia.xlsx")); nhap_don_vi_tu_excel(c2, str(thu_muc_dl / "2_don_vi_gia.xlsx"))
        do("Nhập 10.000 dòng từ Excel", 10, lambda: str(nhap_tu_excel(c2, str(thu_muc_dl / "3_nhap_lieu_gia_10000.xlsx"))))
        c2.close()
    else:
        print("(Bỏ qua đo nhập 10.000 dòng: chưa có đối số 2)")

    ram = ram_dinh_mb()
    print(f"\nRAM đỉnh toàn bộ phiên đo: {ram:.0f} MB (mục tiêu < 300 MB)  {'ĐẠT' if ram < 300 else 'KHÔNG ĐẠT'}")
    out = Path.cwd() / "ket_qua_hieu_nang.txt"          # lưu ở thư mục đang đứng khi chạy lệnh
    with open(out, "w", encoding="utf-8") as f:
        f.write(f"Python {platform.python_version()} | {platform.platform()} | {os.cpu_count()} luồng | RAM đỉnh {ram:.0f} MB\n")
        f.write(f"CSDL thử: {n:,} bản ghi\n\n| Hạng mục | Mục tiêu | Thực tế | Kết quả | Ghi chú |\n|---|---|---|---|---|\n")
        for ten, mt, tg, kq, ct, _ in KQ:
            f.write(f"| {ten} | {mt} | {tg} | {kq} | {ct} |\n")
    print("\n>>> ĐÃ LƯU KẾT QUẢ TẠI:", out.resolve())
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
