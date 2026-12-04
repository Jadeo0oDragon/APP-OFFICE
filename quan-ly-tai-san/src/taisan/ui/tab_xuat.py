# -*- coding: utf-8 -*-
"""Tab Xuất báo cáo: ma trận danh mục x đơn vị | chi tiết theo nhóm | thực lực - định mức."""
import datetime as dt
import tkinter as tk
from tkinter import ttk

from ..bao_cao_chi_tiet import CHIEU, MAC_DINH, NHAN, SO_DO, xuat_chi_tiet
from ..bao_cao_thuc_luc import xuat_thuc_luc
from .. import bao_cao_tuy_bien as bt
from ..danh_muc import bo_dau
from ..xuat_excel import CHI_SO_TEN, xuat_ma_tran
from .chung import BangCuon, BoLoc, LocCombobox, chay_nen, chon_file_luu, fmt_so, hien_loi, mo_thu_muc, nhan_danh_muc


class TabXuat(ttk.Frame):
    def __init__(self, app, parent):
        super().__init__(parent, padding=8)
        self.app = app
        self.columnconfigure(0, weight=1)
        self.loc = BoLoc(self)
        self.loc.grid(row=0, column=0, sticky="ew")
        self.tieu_de = tk.StringVar()
        t = ttk.Frame(self)
        t.grid(row=1, column=0, sticky="ew", pady=6)
        ttk.Label(t, text="Tiêu đề báo cáo (tuỳ chọn)").pack(side="left")
        ttk.Entry(t, textvariable=self.tieu_de, width=70).pack(side="left", padx=8)
        self.nb = ttk.Notebook(self)
        self.nb.grid(row=2, column=0, sticky="nsew")
        self.rowconfigure(2, weight=1)
        self._ma_tran()
        self._chi_tiet()
        self._thuc_luc()
        self._tuy_bien()
        s = ttk.Frame(self)
        s.grid(row=3, column=0, sticky="ew", pady=(8, 0))
        s.columnconfigure(0, weight=1)
        self.pb = ttk.Progressbar(s, mode="determinate")
        self.pb.grid(row=0, column=0, sticky="ew")
        self.lb = ttk.Label(s, text="", wraplength=1100, justify="left")
        self.lb.grid(row=1, column=0, sticky="w", pady=4)
        self.btn = ttk.Button(s, text="Xuất Excel…", command=self.xuat)
        self.btn.grid(row=0, column=1, padx=10)
        self.sau_xuat = None

    # ---------- 3 loại báo cáo ----------
    def _ma_tran(self):
        f = ttk.Frame(self.nb, padding=10)
        self.nb.add(f, text="1. Ma trận danh mục × đơn vị")
        ttk.Label(f, text="Mỗi chỉ số một sheet; hàng = cây danh mục (cha = tổng con); cột = đơn vị, có tổng nhóm/cấp/toàn tỉnh.").pack(anchor="w")
        c = ttk.LabelFrame(f, text="Chỉ số (mỗi chỉ số một sheet)", padding=6)
        c.pack(fill="x", pady=6)
        self.cs = {}
        for i, (k, n) in enumerate(CHI_SO_TEN.items()):
            v = tk.BooleanVar(value=k in ("kiem_ke", "quan_ly"))
            ttk.Checkbutton(c, text=n, variable=v).grid(row=i // 4, column=i % 4, sticky="w", padx=8, pady=2)
            self.cs[k] = v
        o = ttk.LabelFrame(f, text="In ấn", padding=6)
        o.pack(fill="x")
        self.kho, self.ti_le, self.toi_da = tk.StringVar(value="A3"), tk.StringVar(value="80"), tk.StringVar()
        self.an0 = tk.BooleanVar(value=True)
        ttk.Label(o, text="Khổ giấy").grid(row=0, column=0)
        ttk.Combobox(o, textvariable=self.kho, values=["A3", "A4"], state="readonly", width=5).grid(row=0, column=1, padx=6)
        ttk.Label(o, text="Tỉ lệ in %").grid(row=0, column=2)
        ttk.Entry(o, textvariable=self.ti_le, width=5).grid(row=0, column=3, padx=6)
        ttk.Label(o, text="Tối đa cột đơn vị / trang (trống = tự tính)").grid(row=0, column=4)
        ttk.Entry(o, textvariable=self.toi_da, width=5).grid(row=0, column=5, padx=6)
        ttk.Checkbutton(o, text="Ẩn số 0", variable=self.an0).grid(row=0, column=6, padx=10)
        ttk.Label(f, foreground="#666", wraplength=900,
                  text="Báo cáo 64 đơn vị / cả tỉnh 129 đơn vị: tự chia trang ngang, lặp cột Danh mục–ĐVT và dòng tiêu đề ở mỗi trang; "
                       "trên 24 cột đơn vị thì tiêu đề đơn vị được xoay dọc.").pack(anchor="w", pady=6)

    def _tuy_bien(self):
        f = ttk.Frame(self.nb, padding=10)
        self.nb.add(f, text="4. Báo cáo tùy biến")
        ttk.Label(f, foreground="#666", wraplength=950, justify="left",
                  text="Tự chọn danh mục (có thể chọn nhóm cha = tổng các mục con), đơn vị (nút “Chọn đơn vị…” ở khung Phạm vi phía trên; "
                       "để trống = tất cả) và chỉ số. Nhà, đất, công trình kiến trúc được tính như mọi tài sản khác.").pack(anchor="w")
        g = ttk.Frame(f)
        g.pack(fill="both", expand=True, pady=6)
        g.columnconfigure(0, weight=3); g.columnconfigure(1, weight=1)
        l = ttk.LabelFrame(g, text="Danh mục (Ctrl/Shift để chọn nhiều; gõ để tìm không dấu)", padding=4)
        l.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self.tb_q = tk.StringVar()
        ttk.Entry(l, textvariable=self.tb_q).pack(fill="x")
        self.tb_lb = tk.Listbox(l, selectmode="extended", height=9, exportselection=False)
        self.tb_lb.pack(fill="both", expand=True)
        self.tb_dm, self.tb_hien, self.tb_chon = [], [], set()
        self.tb_q.trace_add("write", lambda *_: self._tb_loc())
        r = ttk.LabelFrame(g, text="Chỉ số & bố cục", padding=6)
        r.grid(row=0, column=1, sticky="nsew")
        self.tb_cs = {}
        for k, (n, _) in bt.CHI_SO.items():
            v = tk.BooleanVar(value=k in ("quan_ly", "kiem_ke"))
            ttk.Checkbutton(r, text=n, variable=v).pack(anchor="w")
            self.tb_cs[k] = v
        self.tb_bc = tk.StringVar(value="dm_hang")
        ttk.Radiobutton(r, text="Hàng = danh mục, cột = đơn vị", value="dm_hang", variable=self.tb_bc).pack(anchor="w", pady=(8, 0))
        ttk.Radiobutton(r, text="Hàng = đơn vị, cột = danh mục", value="dv_hang", variable=self.tb_bc).pack(anchor="w")
        m = ttk.LabelFrame(f, text="Mẫu báo cáo đã lưu", padding=6)
        m.pack(fill="x")
        self.tb_ten = tk.StringVar()
        self.tb_cb = ttk.Combobox(m, textvariable=self.tb_ten, width=36)
        self.tb_cb.pack(side="left")
        self.tb_cb.bind("<<ComboboxSelected>>", lambda e: self._tb_nap())
        ttk.Button(m, text="Lưu mẫu", command=self._tb_luu).pack(side="left", padx=4)
        ttk.Button(m, text="Xóa mẫu", command=self._tb_xoa).pack(side="left")
        ttk.Separator(m, orient="vertical").pack(side="left", fill="y", padx=10)
        ttk.Button(m, text="Điền mẫu Excel có ô {{…}}…", command=self._tb_dien_mau).pack(side="left")
        ttk.Button(m, text="Tạo file mẫu giả định…", command=self._tb_mau_vi_du).pack(side="left", padx=4)
        ttk.Button(m, text="Bảng tra cứu để dựng mẫu mới…", command=self._tb_tra_cuu).pack(side="left")
        ttk.Label(f, foreground="#666", wraplength=950, justify="left",
                  text="Ô giữ chỗ trong file Excel mẫu: hai dấu ngoặc nhọn bao quanh  Danh mục | Chỉ số | Đơn vị  "
                       "(Chỉ số: SL quản lý, SL kiểm kê, Chênh lệch, Nguyên giá, Giá trị còn lại; bỏ Đơn vị hoặc gõ * = tổng tất cả). "
                       "Gõ tên không dấu/một phần được, miễn khớp duy nhất.").pack(anchor="w", pady=4)
        self.lam_moi_tuy_bien()

    def lam_moi_tuy_bien(self):
        con = self.app.con
        self.tb_dm = nhan_danh_muc(con, chi_la=False)
        self.tb_cb["values"] = bt.ds_mau(con)
        self._tb_loc()

    def _tb_loc(self):
        nho = {self.tb_hien[i] for i in self.tb_lb.curselection()}
        self.tb_chon.difference_update(set(self.tb_hien)); self.tb_chon.update(nho)
        k = bo_dau(self.tb_q.get()).lower().strip()
        self.tb_hien = [key for n, key in self.tb_dm if not k or all(w in bo_dau(n).lower() for w in k.split())]
        ten = {key: n for n, key in self.tb_dm}
        self.tb_lb.delete(0, "end")
        for i, key in enumerate(self.tb_hien):
            self.tb_lb.insert("end", ten[key])
            if key in self.tb_chon:
                self.tb_lb.selection_set(i)

    def _tb_cau_hinh(self):
        self._tb_loc()
        _, loc = self.loc.lay()
        thu_tu = [key for _, key in self.tb_dm if key in self.tb_chon]
        return {"danh_muc": thu_tu, "don_vi": list(loc.get("ds_don_vi", [])),
                "chi_so": [k for k, v in self.tb_cs.items() if v.get()], "bo_cuc": self.tb_bc.get(),
                "tieu_de": self.tieu_de.get().strip()}

    def _tb_nap(self):
        try:
            c = bt.doc_mau(self.app.con, self.tb_ten.get())
        except ValueError as e:
            hien_loi(self, e); return
        self.tb_chon = set(c.get("danh_muc", []))
        for k, v in self.tb_cs.items():
            v.set(k in c.get("chi_so", []))
        self.tb_bc.set(c.get("bo_cuc", "dm_hang"))
        self.loc.ds_dv = list(c.get("don_vi", []))
        self.loc.lb_dv["text"] = "Đơn vị: tất cả" if not self.loc.ds_dv else f"Đơn vị: đã chọn {len(self.loc.ds_dv)}"
        if c.get("tieu_de"):
            self.tieu_de.set(c["tieu_de"])
        self._tb_loc()

    def _tb_luu(self):
        try:
            bt.luu_mau(self.app.con, self.tb_ten.get(), self._tb_cau_hinh())
        except ValueError as e:
            hien_loi(self, e); return
        self.lam_moi_tuy_bien()
        self.app.trang_thai("Đã lưu mẫu báo cáo")

    def _tb_xoa(self):
        from tkinter import messagebox
        ten = self.tb_ten.get().strip()
        if ten in bt.ds_mau(self.app.con) and messagebox.askyesno("Xóa mẫu", f"Xóa mẫu “{ten}”?", parent=self):
            bt.xoa_mau(self.app.con, ten)
            self.tb_ten.set("")
            self.lam_moi_tuy_bien()

    def _tb_mau_vi_du(self):
        p = chon_file_luu(self, "Mau_bao_cao_gia_dinh.xlsx")
        if not p:
            return
        bt.tao_mau_excel_gia_lap(p, [("Máy vi tính để bàn", "SL quản lý", "Đơn vị A"),
                                      ("Máy vi tính để bàn", "SL kiểm kê", ""),
                                      ("Máy vi tính để bàn", "Nguyên giá", "Đơn vị A")])
        mo_thu_muc(p)

    def _tb_tra_cuu(self):
        p = chon_file_luu(self, "Bang_tra_cuu_dung_mau.xlsx")
        if not p:
            return
        try:
            bt.tao_bang_tra_cuu(self.app.con, p)
        except Exception as e:                         # noqa: BLE001
            hien_loi(self, e); return
        self.lb.config(text=f"✔ Đã tạo bảng tra cứu: {p}\nDựng mẫu bằng Excel, dán chuỗi {{{{…}}}} vào ô cần số liệu rồi dùng “Điền mẫu Excel có ô {{{{…}}}}…”.")
        mo_thu_muc(p)

    def _tb_dien_mau(self):
        from tkinter import filedialog, messagebox
        mau = filedialog.askopenfilename(parent=self, filetypes=[("Excel", "*.xlsx")], title="Chọn file Excel mẫu")
        if not mau:
            return
        try:
            _, loc = self.loc.lay()
        except ValueError as e:
            hien_loi(self, e); return
        p = chon_file_luu(self, "Bao_cao_tu_mau.xlsx")
        if not p:
            return
        try:
            kq = bt.dien_mau_excel(self.app.con, mau, p, **loc)
        except Exception as e:                         # file hỏng/đang mở
            hien_loi(self, e); return
        msg = f"Đã điền {kq['so_o']} ô."
        if kq["loi"]:
            msg += f"\n\n{len(kq['loi'])} ô LỖI (đã để trống):\n" + "\n".join(kq["loi"][:8])
        if kq["canh_bao"]:
            msg += "\n\n⚠ " + "\n".join(kq["canh_bao"])
        self.lb.config(text=f"✔ Đã xuất: {p}\n{msg}")
        messagebox.showinfo("Điền mẫu", msg, parent=self)
        mo_thu_muc(p)

    def _chi_tiet(self):
        f = ttk.Frame(self.nb, padding=10)
        self.nb.add(f, text="2. Chi tiết theo nhóm (tự chọn cột)")
        ttk.Label(f, text="Cột sắp từ TRÁI sang PHẢI theo thứ tự ưu tiên. Dòng “Cộng” tính sau cột chiều đầu tiên.").grid(row=0, column=0, columnspan=3, sticky="w")
        self.lst = tk.Listbox(f, height=10, width=34, exportselection=False)
        self.lst.grid(row=1, column=0, rowspan=4, sticky="ns", pady=6)
        self._cot = list(MAC_DINH)
        self._ve_cot()
        n = ttk.Frame(f)
        n.grid(row=1, column=1, sticky="n", padx=8, pady=6)
        for t, c in [("▲ Lên", lambda: self._doi(-1)), ("▼ Xuống", lambda: self._doi(1)), ("✖ Bỏ cột", self._bo)]:
            ttk.Button(n, text=t, command=c, width=10).pack(pady=2)
        self.cb_them = ttk.Combobox(n, state="readonly", width=22)
        self.cb_them.pack(pady=(12, 2))
        ttk.Button(n, text="＋ Thêm cột", command=self._them, width=10).pack()
        self.tong_phu = tk.BooleanVar(value=True)
        ttk.Checkbutton(f, text="Chèn dòng “Cộng” và TỔNG CỘNG", variable=self.tong_phu).grid(row=5, column=0, sticky="w")
        self._ve_them()

    def _thuc_luc(self):
        f = ttk.Frame(self.nb, padding=10)
        self.nb.add(f, text="3. Thực lực – định mức")
        ttk.Label(f, wraplength=900, justify="left",
                  text="Mỗi dòng một danh mục có quy tắc định mức: tổng số đã cấp, định mức, thừa (+)/thiếu (−), chất lượng.\n"
                       "Dùng được cho mọi danh mục đã khai báo quy tắc định mức ở tab Định mức.").pack(anchor="w")
        r = ttk.Frame(f)
        r.pack(anchor="w", pady=10)
        self.ngay = tk.StringVar(value=dt.date.today().isoformat())
        ttk.Label(r, text="Tính định mức tại ngày (AAAA-TT-NN)").pack(side="left")
        ttk.Entry(r, textvariable=self.ngay, width=12).pack(side="left", padx=8)

    def _ve_cot(self):
        self.lst.delete(0, "end")
        for i, c in enumerate(self._cot, 1):
            self.lst.insert("end", f"{i}. {NHAN[c]}")

    def _ve_them(self):
        con_lai = [c for c in list(CHIEU) + list(SO_DO) if c not in self._cot]
        self._con_lai = con_lai
        self.cb_them["values"] = [NHAN[c] for c in con_lai]
        if con_lai:
            self.cb_them.current(0)
        else:
            self.cb_them.set("")

    def _doi(self, d):
        s = self.lst.curselection()
        if not s:
            return
        i, j = s[0], s[0] + d
        if 0 <= j < len(self._cot):
            self._cot[i], self._cot[j] = self._cot[j], self._cot[i]
            self._ve_cot()
            self.lst.selection_set(j)

    def _bo(self):
        s = self.lst.curselection()
        if s and len(self._cot) > 1:
            del self._cot[s[0]]
            self._ve_cot()
            self._ve_them()

    def _them(self):
        i = self.cb_them.current()
        if i >= 0:
            self._cot.append(self._con_lai[i])
            self._ve_cot()
            self._ve_them()

    # ---------- xuất ----------
    def xuat(self):
        loai = self.nb.index(self.nb.select())
        try:
            pv, loc = self.loc.lay()
            td = self.tieu_de.get().strip() or None
            if loai == 0:
                chi_so = tuple(k for k, v in self.cs.items() if v.get())
                if not chi_so:
                    raise ValueError("Chọn ít nhất 1 chỉ số")
                ti_le = int(self.ti_le.get() or 80)
                toi_da = int(self.toi_da.get()) if self.toi_da.get().strip() else None
                ten = "Tong_hop_ma_tran.xlsx"
            elif loai == 1:
                if not any(c in CHIEU for c in self._cot) or not any(c in SO_DO for c in self._cot):
                    raise ValueError("Cần ít nhất 1 cột chiều (VD Danh mục) và 1 cột số đo (VD SL kiểm kê)")
                ten = "Bao_cao_chi_tiet.xlsx"
            elif loai == 3:
                tb_cfg = self._tb_cau_hinh()
                if not tb_cfg["danh_muc"] or not tb_cfg["chi_so"]:
                    raise ValueError("Chọn ít nhất 1 danh mục và 1 chỉ số")
                loc.pop("ds_don_vi", None)
                ten = "Bao_cao_tuy_bien.xlsx"
            else:
                dt.date.fromisoformat(self.ngay.get().strip())
                ten = "Bao_cao_thuc_luc.xlsx"
        except ValueError as e:
            hien_loi(self, e)
            return
        p = chon_file_luu(self, ten)
        if not p:
            return
        self.btn.config(state="disabled")
        self.pb.config(value=0)
        self.lb.config(text="Đang xuất… (có thể mất vài giây với báo cáo lớn)")
        cot, tong_phu, ngay = list(self._cot), self.tong_phu.get(), self.ngay.get().strip()
        kho, an0 = self.kho.get(), self.an0.get()

        def viec(con, td_cb):
            if loai == 3:
                return bt.xuat_tuy_bien(con, p, tb_cfg, **loc)
            if loai == 0:
                return xuat_ma_tran(con, p, pv, chi_so, td, an0, td_cb, kho, ti_le, toi_da, **loc)
            if loai == 1:
                return xuat_chi_tiet(con, p, cot, td, tong_phu, tien_do=td_cb, **loc)
            return xuat_thuc_luc(con, p, ngay, pv, td, **loc)

        def tien(a, b):
            if b:
                self.pb.config(maximum=b, value=a)

        def xong(kq):
            self.btn.config(state="normal")
            self.pb.config(value=self.pb["maximum"])
            tk_ = ""
            if isinstance(kq, dict) and "canh_bao" in kq:
                tk_ = (f"\nĐã tạo {kq['so_sheet']} sheet." if "so_sheet" in kq else f"\n{kq.get('so_dong', 0)} dòng.") + "".join(f"\n  ⚠ {c}" for c in kq["canh_bao"][:6])
            elif isinstance(kq, dict):
                tk_ = f"\nThống kê: {kq}"
            self.lb.config(text=f"✔ Đã xuất: {p}" + tk_)
            self.app.trang_thai("Đã xuất báo cáo Excel")
            mo_thu_muc(p)

        def loi(e):
            self.btn.config(state="normal")
            self.lb.config(text="Xuất lỗi.")
            hien_loi(self, e)
        chay_nen(self, self.app.db_path, viec, xong, loi, tien)
