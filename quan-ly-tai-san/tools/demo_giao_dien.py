# -*- coding: utf-8 -*-
"""Bản DEMO giao diện để duyệt (dữ liệu hoàn toàn giả, không đọc CSDL thật).
Chạy:  python tools\\demo_giao_dien.py a1      # Cách 1 – bản A1: xanh đậm chuyên nghiệp
       python tools\\demo_giao_dien.py a2      # Cách 1 – bản A2: sáng tối giản, nhấn xanh lá
       python tools\\demo_giao_dien.py b       # Cách 2 – ttkbootstrap (cần: pip install ttkbootstrap)
Bản a1/a2 chỉ dùng thư viện có sẵn của Python (tkinter/ttk)."""
import os
import sys
import tkinter as tk
import unicodedata
from tkinter import font as tkfont
from tkinter import ttk

KHONG_DAU = os.environ.get("DEMO_KHONG_DAU") == "1"     # chỉ dùng khi chụp ảnh ở máy thiếu font tiếng Việt


def T(s):
    if not KHONG_DAU:
        return s
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


# ---------- bảng màu ----------
PALETTE = {
    "a1": dict(ten="A1 – Xanh đậm chuyên nghiệp", nen="#EEF2F7", dau="#12355B", dau_chu="#FFFFFF", nhan="#2E86DE", nhan2="#1B5FA8",
               the="#FFFFFF", vien="#CFD8E3", chu="#1F2937", chu_phu="#64748B", le="#EAF1FA", chon="#CFE3F8",
               tab_nen="#DDE5EF", tab_chon="#FFFFFF", ok="#2E9E5B", canh_bao="#E08A00", loi="#C0392B", thanh_nho="#0E2A47"),
    "a2": dict(ten="A2 – Sáng tối giản, nhấn xanh lá", nen="#F6F7F4", dau="#FFFFFF", dau_chu="#24402F", nhan="#3A7D44", nhan2="#2C6135",
               the="#FFFFFF", vien="#DADFD6", chu="#22282A", chu_phu="#6B766E", le="#F0F4EC", chon="#D6E8D2",
               tab_nen="#F6F7F4", tab_chon="#FFFFFF", ok="#3A7D44", canh_bao="#D9822B", loi="#B3402F", thanh_nho="#24402F"),
}
DU_LIEU = [("GL00001", "Máy vi tính để bàn", "X001 – Đơn vị xã giả 001", 2018, 1, 1, 14_500_000, "Tốt"),
           ("GL00002", "Xe con giả 4–5 chỗ", "P003 – Đơn vị phòng giả 003", 2021, 1, 1, 900_000_000, "Tốt"),
           ("GL00003", "Máy in laser giả", "X002 – Đơn vị xã giả 002", 2016, 3, 3, 6_200_000, "Trung bình"),
           ("GL00004", "Bàn làm việc giả", "X001 – Đơn vị xã giả 001", 2019, 12, 11, 2_100_000, "Tốt"),
           ("GL00005", "Máy chiếu giả", "X014 – Đơn vị xã giả 014", 2012, 2, 2, 18_000_000, "Quá niên hạn"),
           ("GL00006", "Xe mô tô giả", "X021 – Đơn vị xã giả 021", 2020, 1, 1, 40_000_000, "Hư hỏng"),
           ("GL00007", "Điều hòa giả", "P001 – Đơn vị phòng giả 001", 2022, 4, 4, 17_500_000, "Tốt"),
           ("GL00008", "Nhà làm việc giả", "X005 – Đơn vị xã giả 005", 2010, 1, 1, 2_000_000_000, "Trung bình")]


def font_goc():
    ds = set(tkfont.families())
    return next((f for f in ("Segoe UI", "Calibri", "Arial", "DejaVu Sans") if f in ds), "TkDefaultFont")


def so(n):
    return f"{n:,}".replace(",", ".")


def tao_goc(kieu):
    """Trả (root, P, dung_bootstrap)."""
    if kieu == "b":
        import ttkbootstrap as tb
        root = tb.Window(themename="cosmo")
        P = dict(ten="B – ttkbootstrap (theme cosmo)", nen="#FFFFFF", dau="#2780E3", dau_chu="#FFFFFF", nhan="#2780E3", nhan2="#1F66B5",
                 the="#FFFFFF", vien="#DEE2E6", chu="#212529", chu_phu="#6C757D", le="#F2F6FC", chon="#CFE2FF",
                 tab_nen="#FFFFFF", tab_chon="#FFFFFF", ok="#3FB618", canh_bao="#FF7518", loi="#FF0039", thanh_nho="#1F66B5")
        return root, P, True
    P = PALETTE[kieu]
    root = tk.Tk()
    f = font_goc()
    for n in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont", "TkCaptionFont"):
        tkfont.nametofont(n).configure(family=f, size=10)
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(".", background=P["nen"], foreground=P["chu"], font=(f, 10), bordercolor=P["vien"], lightcolor=P["the"], darkcolor=P["the"])
    s.configure("TFrame", background=P["nen"])
    s.configure("The.TFrame", background=P["the"])
    s.configure("TLabel", background=P["nen"], foreground=P["chu"])
    s.configure("The.TLabel", background=P["the"])
    s.configure("Phu.TLabel", foreground=P["chu_phu"])
    s.configure("Phu.The.TLabel", background=P["the"], foreground=P["chu_phu"])
    s.configure("TLabelframe", background=P["the"], bordercolor=P["vien"], relief="solid", borderwidth=1)
    s.configure("TLabelframe.Label", background=P["the"], foreground=P["nhan2"], font=(f, 10, "bold"))
    s.configure("TNotebook", background=P["tab_nen"] if kieu == "a1" else P["nen"], borderwidth=0, tabmargins=(12, 8, 0, 0))
    s.configure("TNotebook.Tab", background=P["tab_nen"], foreground=P["chu_phu"], padding=(18, 8), font=(f, 10, "bold"), borderwidth=0)
    s.map("TNotebook.Tab", background=[("selected", P["tab_chon"])], foreground=[("selected", P["nhan2"])])
    s.configure("TEntry", fieldbackground=P["the"], padding=5, bordercolor=P["vien"])
    s.configure("TCombobox", fieldbackground=P["the"], padding=5, arrowsize=14, bordercolor=P["vien"])
    s.configure("TButton", background=P["the"], foreground=P["chu"], padding=(14, 7), bordercolor=P["vien"], relief="flat", font=(f, 10))
    s.map("TButton", background=[("active", P["chon"])])
    s.configure("Chinh.TButton", background=P["nhan"], foreground="#FFFFFF", bordercolor=P["nhan"], font=(f, 10, "bold"))
    s.map("Chinh.TButton", background=[("active", P["nhan2"])])
    s.configure("Treeview", background=P["the"], fieldbackground=P["the"], rowheight=30, bordercolor=P["vien"], borderwidth=1)
    s.configure("Treeview.Heading", background=P["dau"] if kieu == "a1" else P["le"], foreground=P["dau_chu"] if kieu == "a1" else P["chu"],
                font=(f, 10, "bold"), padding=(8, 8), relief="flat")
    s.map("Treeview", background=[("selected", P["chon"])], foreground=[("selected", P["chu"])])
    s.configure("Vertical.TScrollbar", background=P["vien"], troughcolor=P["nen"], bordercolor=P["nen"], arrowcolor=P["chu_phu"])
    s.configure("Horizontal.TScrollbar", background=P["vien"], troughcolor=P["nen"], bordercolor=P["nen"], arrowcolor=P["chu_phu"])
    return root, P, False


def main():
    global ttk
    kieu = (sys.argv[1] if len(sys.argv) > 1 else "a1").lower()
    root, P, bs = tao_goc(kieu)
    if bs:                                                   # ttkbootstrap: dùng bộ widget của thư viện (hỗ trợ bootstyle)
        import ttkbootstrap as ttk
    chinh = {"bootstyle": "primary"} if bs else {"style": "Chinh.TButton"}
    root.title(T("Quản lý theo dõi tài sản – DEMO giao diện " + P["ten"]))
    root.geometry("1280x780+20+20")
    f = font_goc()

    # ----- thanh tiêu đề -----
    dau = tk.Frame(root, bg=P["dau"], height=58)
    dau.pack(fill="x")
    dau.pack_propagate(False)
    tk.Label(dau, text="▣", bg=P["dau"], fg=P["nhan"] if kieu == "a2" else P["dau_chu"], font=(f, 22)).pack(side="left", padx=(16, 6))
    tk.Label(dau, text=T("QUẢN LÝ THEO DÕI TÀI SẢN"), bg=P["dau"], fg=P["dau_chu"], font=(f, 14, "bold")).pack(side="left")
    tk.Label(dau, text=T("  |  Cơ sở dữ liệu: thu_nghiem_v2.db"), bg=P["dau"], fg=P["dau_chu"] if kieu != "a2" else P["chu_phu"], font=(f, 10)).pack(side="left", padx=8)
    for nhan in ("⟳ Sao lưu", "⚙ Thiết lập", "? Trợ giúp"):
        tk.Button(dau, text=T(nhan), bg=P["thanh_nho"] if kieu == "a1" else P["le"], fg="#FFFFFF" if kieu == "a1" else P["chu"], relief="flat", bd=0,
                  activebackground=P["nhan"], font=(f, 10), padx=12, pady=4, cursor="hand2").pack(side="right", padx=(0, 8))
    if kieu == "a2":
        tk.Frame(root, bg=P["vien"], height=1).pack(fill="x")

    nb = ttk.Notebook(root)
    nb.pack(fill="both", expand=True)

    # ======== TAB 1: TỔNG QUAN ========
    t1 = ttk.Frame(nb, padding=18)
    nb.add(t1, text=T("  ◼ Tổng quan  "))
    ttk.Label(t1, text=T("Tổng quan dữ liệu"), font=(f, 16, "bold")).pack(anchor="w")
    ttk.Label(t1, text=T("Cập nhật lúc 21:30 – dữ liệu giả lập, không phải số liệu thật"), style="Phu.TLabel").pack(anchor="w", pady=(0, 14))
    hang = ttk.Frame(t1)
    hang.pack(fill="x")
    for i, (so_lieu, nhan, mau) in enumerate([("10.000", "Bản ghi hiệu lực", P["nhan"]), ("129", "Đơn vị (102 xã, 27 phòng)", P["ok"]),
                                              ("68", "Danh mục tài sản", P["nhan2"]), ("3", "Cảnh báo cần xử lý", P["canh_bao"])]):
        hang.columnconfigure(i, weight=1, uniform="the")
        the = tk.Frame(hang, bg=P["the"], highlightthickness=1, highlightbackground=P["vien"])
        the.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 12, 0))
        tk.Frame(the, bg=mau, width=6).pack(side="left", fill="y")
        nd = tk.Frame(the, bg=P["the"])
        nd.pack(side="left", padx=16, pady=14)
        tk.Label(nd, text=so_lieu, bg=P["the"], fg=mau, font=(f, 26, "bold")).pack(anchor="w")
        tk.Label(nd, text=T(nhan), bg=P["the"], fg=P["chu_phu"], font=(f, 10)).pack(anchor="w")
    duoi = ttk.Frame(t1)
    duoi.pack(fill="both", expand=True, pady=(16, 0))
    duoi.columnconfigure(0, weight=3, uniform="c"); duoi.columnconfigure(1, weight=2, uniform="c"); duoi.rowconfigure(0, weight=1)
    ca = ttk.LabelFrame(duoi, text=T(" Cảnh báo cần xử lý "), padding=12)
    ca.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
    for mau, ky, nd in ((P["canh_bao"], "●", "12 bản ghi chưa chọn Loại tài sản"),
                        (P["canh_bao"], "●", "5 danh mục chưa có quy tắc định mức"),
                        (P["loi"], "●", "Đơn vị X077: chưa có giá trị căn cứ Số người"),
                        (P["ok"], "✔", "Sao lưu gần nhất: hôm nay 20:15")):
        r = ttk.Frame(ca, style="The.TFrame"); r.pack(fill="x", pady=4)
        tk.Label(r, text=ky, fg=mau, bg=P["the"], font=(f, 12)).pack(side="left")
        ttk.Label(r, text=T(nd), style="The.TLabel").pack(side="left", padx=8)
        ttk.Button(r, text=T("Xem"), width=6).pack(side="right")
    ho = ttk.LabelFrame(duoi, text=T(" Thao tác nhanh "), padding=12)
    ho.grid(row=0, column=1, sticky="nsew")
    for nhan, st in (("＋  Nhập tài sản mới", chinh), ("⬇  Nhập từ file Excel", {}), ("▤  Xuất báo cáo", {})):
        ttk.Button(ho, text=T(nhan), **st).pack(fill="x", pady=4)

    # ======== TAB 2: NHẬP LIỆU ========
    t2 = ttk.Frame(nb, padding=18)
    nb.add(t2, text=T("  ✎ Nhập liệu  "))
    ttk.Label(t2, text=T("Nhập tài sản"), font=(f, 16, "bold")).pack(anchor="w", pady=(0, 10))
    kh = ttk.Frame(t2); kh.pack(fill="both", expand=True)
    kh.columnconfigure(0, weight=3, uniform="k"); kh.columnconfigure(1, weight=2, uniform="k")
    tt = ttk.LabelFrame(kh, text=T(" Thông tin tài sản "), padding=14)
    tt.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
    tt.columnconfigure(1, weight=1)
    for i, (n, v, cb) in enumerate([("Đơn vị *", "X001 – Đơn vị xã giả 001", 1), ("Danh mục tài sản *", "Xe con giả 4–5 chỗ", 1),
                                     ("Hình thức đặc thù", "Tự nhận theo danh mục / tên tài sản", 1), ("Tên tài sản", "Xe ô tô con giả", 0),
                                     ("Biển kiểm soát", "00A-000.01", 0), ("Số chỗ ngồi", "5", 0), ("Nguyên giá (đơn giá)", "900.000.000", 0),
                                     ("Năm sử dụng", "2021", 0)]):
        ttk.Label(tt, text=T(n), style="The.TLabel").grid(row=i, column=0, sticky="w", pady=6, padx=(0, 14))
        w = ttk.Combobox(tt, values=[T(v)], state="readonly") if cb else ttk.Entry(tt)
        w.grid(row=i, column=1, sticky="ew", pady=6)
        if cb: w.set(T(v))
        else: w.insert(0, T(v))
    cl = ttk.LabelFrame(kh, text=T(" Số lượng kiểm kê & chất lượng "), padding=14)
    cl.grid(row=0, column=1, sticky="nsew")
    cl.columnconfigure(1, weight=1)
    for i, (n, v) in enumerate([("Số lượng *", "1"), ("Tốt", "1"), ("Trung bình", ""), ("Quá niên hạn", ""), ("Hư hỏng", "")]):
        ttk.Label(cl, text=T(n), style="The.TLabel").grid(row=i, column=0, sticky="w", pady=6, padx=(0, 14))
        e = ttk.Entry(cl, width=12); e.grid(row=i, column=1, sticky="w", pady=6); e.insert(0, v)
    ttk.Label(cl, text=T("Số lượng quản lý = kiểm kê = 1 (chênh lệch 0)"), foreground=P["ok"], style="The.TLabel").grid(row=5, column=0, columnspan=2, sticky="w", pady=(8, 0))
    nut = ttk.Frame(t2); nut.pack(fill="x", pady=(14, 0))
    ttk.Button(nut, text=T("Lưu (Ctrl+S)"), **chinh).pack(side="left")
    ttk.Button(nut, text=T("Lưu và nhập tiếp")).pack(side="left", padx=8)
    ttk.Button(nut, text=T("Làm mới")).pack(side="left")

    # ======== TAB 3: BẢN GHI ========
    t3 = ttk.Frame(nb, padding=18)
    nb.add(t3, text=T("  ☰ Bản ghi  "))
    ttk.Label(t3, text=T("Bản ghi tài sản"), font=(f, 16, "bold")).pack(anchor="w", pady=(0, 10))
    lo = ttk.Frame(t3); lo.pack(fill="x", pady=(0, 10))
    e = ttk.Entry(lo, width=34); e.pack(side="left"); e.insert(0, T("🔍 Tìm theo tên / mã / số serial"))
    for n in ("Đơn vị: Tất cả", "Loại tài sản: Tất cả", "Nhóm tài sản: Tất cả"):
        c = ttk.Combobox(lo, values=[T(n)], width=22, state="readonly"); c.set(T(n)); c.pack(side="left", padx=(8, 0))
    ttk.Button(lo, text=T("Lọc"), **chinh).pack(side="left", padx=(10, 0))
    ttk.Button(lo, text=T("Bỏ lọc")).pack(side="left", padx=6)
    cot = ("ma", "ten", "dv", "nam", "ql", "kk", "gia", "tt")
    tv = ttk.Treeview(t3, columns=cot, show="headings", height=11)
    for c, n, w, a in (("ma", "Mã tài sản", 100, "w"), ("ten", "Tên tài sản", 230, "w"), ("dv", "Đơn vị", 230, "w"), ("nam", "Năm SD", 70, "center"),
                       ("ql", "SL QL", 70, "e"), ("kk", "SL KK", 70, "e"), ("gia", "Nguyên giá", 130, "e"), ("tt", "Tình trạng", 120, "center")):
        tv.heading(c, text=T(n)); tv.column(c, width=w, anchor=a)
    tv.tag_configure("le", background=P["le"])
    tv.tag_configure("xau", foreground=P["loi"])
    for i, r in enumerate(DU_LIEU * 2):
        tv.insert("", "end", values=(r[0], T(r[1]), T(r[2]), r[3], r[4], r[5], so(r[6]), T(r[7])), tags=(("le",) if i % 2 else ()) + (("xau",) if r[7] == "Hư hỏng" else ()))
    tv.pack(fill="both", expand=True)
    tv.selection_set(tv.get_children()[2])
    ch = ttk.Frame(t3); ch.pack(fill="x", pady=(10, 0))
    ttk.Button(ch, text=T("✎ Sửa / phân loại lại chất lượng…")).pack(side="left")
    ttk.Button(ch, text=T("✖ Hủy bản ghi…")).pack(side="left", padx=8)
    ttk.Label(ch, text=T("172 bản ghi · trang 1/1"), style="Phu.TLabel").pack(side="right")

    # ----- thanh trạng thái -----
    tk.Label(root, text=T("  Sẵn sàng · Cơ sở dữ liệu: thu_nghiem_v2.db · Dữ liệu giả lập"), bg=P["thanh_nho"] if kieu != "b" else "#E9ECEF",
             fg="#FFFFFF" if kieu != "b" else "#495057", anchor="w", font=(f, 9), pady=4).pack(fill="x", side="bottom")
    if len(sys.argv) > 2:                                    # chế độ chụp ảnh: demo a1 <thu_muc>
        import subprocess
        for i, ten in enumerate(("1_tong_quan", "2_nhap_lieu", "3_ban_ghi")):
            nb.select(i); root.update(); root.update_idletasks()
            subprocess.run(["import", "-window", "root", os.path.join(sys.argv[2], f"{kieu}_{ten}.png")], check=True)
        return
    root.mainloop()


if __name__ == "__main__":
    main()
