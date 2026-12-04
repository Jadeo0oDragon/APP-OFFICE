# -*- coding: utf-8 -*-
"""Tab Tổng hợp: cây danh mục x đơn vị (phân trang cột). Ma trận đầy đủ chỉ xuất ra Excel."""
import tkinter as tk
from tkinter import ttk

from ..tong_hop import tong_hop
from ..xuat_excel import CHI_SO_TEN, _cay_theo_thu_tu
from .chung import BangCuon, BoLoc, chay_nen, fmt_so, hien_loi

TRANG_CHON = [("20 đơn vị/trang", 20), ("32 đơn vị/trang", 32), ("64 đơn vị/trang", 64), ("Tất cả", 0)]


class TabTongHop(ttk.Frame):
    def __init__(self, app, parent):
        super().__init__(parent, padding=8)
        self.app = app
        self.kq = None
        self.cot_dv = []
        self.trang = 0
        self.rowconfigure(2, weight=1)
        self.columnconfigure(0, weight=1)
        f = ttk.Frame(self)
        f.grid(row=0, column=0, sticky="ew")
        self.loc = BoLoc(f)
        self.loc.pack(side="left", fill="y")
        o = ttk.LabelFrame(f, text="Hiển thị", padding=6)
        o.pack(side="left", fill="y", padx=8)
        self.chi_so = ttk.Combobox(o, values=list(CHI_SO_TEN.values()), state="readonly", width=24)
        self.chi_so.current(0)
        self.chi_so.grid(row=0, column=0, columnspan=2, sticky="w")
        self.cb_trang = ttk.Combobox(o, values=[t for t, _ in TRANG_CHON], state="readonly", width=16)
        self.cb_trang.current(0)
        self.cb_trang.grid(row=1, column=0, pady=(6, 0), sticky="w")
        self.an0 = tk.BooleanVar(value=True)
        ttk.Checkbutton(o, text="Ẩn số 0", variable=self.an0, command=self.ve).grid(row=1, column=1, padx=8, pady=(6, 0))
        self.btn = ttk.Button(f, text="Tính / Làm mới", command=self.tinh)
        self.btn.pack(side="left", padx=8, anchor="s")
        self.lb = ttk.Label(self, text="Bấm “Tính / Làm mới”.")
        self.lb.grid(row=1, column=0, sticky="w", pady=6)
        self.bang = BangCuon(self, ["Danh mục", "ĐVT", "Tổng"], [320, 60, 90], canh_phai=(2,), show="tree headings", chieu_cao=20, chon_cot="tong_hop")
        self.bang.tv.column("#0", width=0, minwidth=0, stretch=False)
        self.bang.grid(row=2, column=0, sticky="nsew")
        d = ttk.Frame(self)
        d.grid(row=3, column=0, sticky="ew", pady=(6, 0))
        ttk.Label(d, text="Ma trận đầy đủ (tất cả đơn vị) và bản in: dùng tab “Xuất báo cáo”.", foreground="#666").pack(side="left")
        ttk.Button(d, text="▶", width=3, command=lambda: self.sang(1)).pack(side="right")
        self.lb_t = ttk.Label(d, text="")
        self.lb_t.pack(side="right", padx=8)
        ttk.Button(d, text="◀", width=3, command=lambda: self.sang(-1)).pack(side="right")
        self.cb_trang.bind("<<ComboboxSelected>>", lambda e: (setattr(self, "trang", 0), self.ve()))
        self.chi_so.bind("<<ComboboxSelected>>", lambda e: self.ve())

    def lam_moi(self):
        if self.kq is not None:
            self.lb.config(text="⚠ Dữ liệu đã thay đổi từ lần tính trước – bấm “Tính / Làm mới”.", foreground="#b45f06")

    def tinh(self):
        try:
            pv, loc = self.loc.lay()
        except ValueError as e:
            hien_loi(self, e)
            return
        self.btn.config(state="disabled")
        self.lb.config(text="Đang tính…", foreground="")

        def viec(con, td):
            kq = tong_hop(con, pham_vi=pv, **loc)
            dv = [(m, t) for m, t in con.execute(
                "SELECT ma_don_vi, ten FROM don_vi WHERE ngung_dung=0 AND (?='ca_hai' OR cap=?) ORDER BY (cap='phong'), thu_tu, ma_don_vi", (pv, pv))]
            return kq, dv, _cay_theo_thu_tu(con)

        def xong(r):
            self.kq, self.cot_dv, self.cay = r
            self.trang = 0
            self.btn.config(state="normal")
            self.ve()

        def loi(e):
            self.btn.config(state="normal")
            hien_loi(self, e)
        chay_nen(self, self.app.db_path, viec, xong, loi)

    def _khoa_chi_so(self):
        ten = self.chi_so.get()
        return next(k for k, v in CHI_SO_TEN.items() if v == ten)

    def _so(self, key, u, cs):
        v = self.kq.get((key, u))
        if not v:
            return 0
        return v["kiem_ke"] - v["quan_ly"] if cs == "chenh_lech" else v[cs]

    def sang(self, d):
        n = dict(TRANG_CHON)[self.cb_trang.get()] or len(self.cot_dv) or 1
        t = self.trang + d
        if 0 <= t * n < max(len(self.cot_dv), 1):
            self.trang = t
            self.ve()

    def ve(self):
        if self.kq is None:
            return
        cs = self._khoa_chi_so()
        n = dict(TRANG_CHON)[self.cb_trang.get()] or max(len(self.cot_dv), 1)
        ds = self.cot_dv[self.trang * n:(self.trang + 1) * n]
        self.bang.dat_cot(["Danh mục", "ĐVT", "Tổng"] + [m for m, _ in ds], [320, 60, 90] + [78] * len(ds),
                          canh_phai=tuple(range(2, 3 + len(ds))))
        self.bang.xoa()
        tong_all = [m for m, _ in self.cot_dv]
        an0 = self.an0.get()
        stack = {}
        for key, ma, ten, cap_do, la, dvt in self.cay:
            tong = sum(self._so(key, u, cs) for u in tong_all)
            hang = [fmt_so(tong) if not (an0 and tong == 0) else ""]
            for m, _ in ds:
                v = self._so(key, m, cs)
                hang.append("" if (an0 and v == 0) else fmt_so(v))
            cha = stack.get(cap_do - 1, "") if cap_do else ""
            iid = self.bang.them([f"{ma}  {ten}".strip(), dvt] + hang, iid=key, cha=cha, tags=("" if la else "cha",))
            stack[cap_do] = iid
        t = max(1, -(-len(self.cot_dv) // n))
        self.lb_t.config(text=f"Cột đơn vị: trang {self.trang + 1}/{t}")
        self.lb.config(text=f"{len(self.cot_dv)} đơn vị · chỉ số: {self.chi_so.get()} · cột “Tổng” là tổng TẤT CẢ đơn vị trong phạm vi", foreground="")
