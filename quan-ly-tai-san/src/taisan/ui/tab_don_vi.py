# -*- coding: utf-8 -*-
"""Tab Đơn vị: danh sách, thêm/sửa/ngừng dùng, nhập-xuất Excel."""
import tkinter as tk
from tkinter import messagebox, ttk

from ..danh_muc import LoiDuLieu, dat_ngung_dung_don_vi, nap_don_vi, nhap_don_vi_tu_excel, xem_truoc_don_vi
from ..mau_excel import tao_mau_don_vi
from .chung import BangCuon, chon_file_luu, chon_file_mo, hien_loi


class TabDonVi(ttk.Frame):
    def __init__(self, app, parent):
        super().__init__(parent, padding=8)
        self.app = app
        self.file = ""
        self.columnconfigure(0, weight=2, uniform="a")
        self.columnconfigure(1, weight=1, uniform="a")
        self.rowconfigure(0, weight=1)
        g = ttk.LabelFrame(self, text="Danh sách đơn vị", padding=6)
        g.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        g.rowconfigure(0, weight=1); g.columnconfigure(0, weight=1)
        self.bang = BangCuon(g, ["Mã", "Tên", "Cấp", "Thứ tự", "Nhóm địa bàn", "Trạng thái"], [90, 280, 70, 60, 160, 90], chieu_cao=22, chon_cot="don_vi")
        self.bang.grid(row=0, column=0, sticky="nsew")
        self.bang.tv.bind("<<TreeviewSelect>>", self._chon)
        self.lb_dem = ttk.Label(g, text="")
        self.lb_dem.grid(row=1, column=0, sticky="w", pady=(4, 0))
        p = ttk.Frame(self)
        p.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        f = ttk.LabelFrame(p, text="Chi tiết đơn vị", padding=8)
        f.pack(fill="x")
        f.columnconfigure(1, weight=1)
        self.v = {k: tk.StringVar() for k in ("ma", "ten", "cap", "thu_tu", "nhom")}
        self.v["cap"].set("xa")
        self.e_ma = ttk.Entry(f, textvariable=self.v["ma"])
        cb = ttk.Combobox(f, textvariable=self.v["cap"], values=["xa", "phong"], state="readonly", width=10)
        for i, (nhan, w) in enumerate([("Mã đơn vị *", self.e_ma), ("Tên đơn vị *", ttk.Entry(f, textvariable=self.v["ten"])),
                                        ("Cấp *", cb), ("Thứ tự (cột báo cáo)", ttk.Entry(f, textvariable=self.v["thu_tu"], width=8)),
                                        ("Nhóm địa bàn", ttk.Entry(f, textvariable=self.v["nhom"]))]):
            ttk.Label(f, text=nhan).grid(row=i, column=0, sticky="w", pady=2)
            w.grid(row=i, column=1, sticky="ew" if i != 2 and i != 3 else "w", padx=8, pady=2)
        n = ttk.Frame(f)
        n.grid(row=5, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Button(n, text="Lưu (thêm/sửa)", command=self.luu).pack(side="left", padx=(0, 6))
        ttk.Button(n, text="Làm mới form", command=self.moi).pack(side="left", padx=6)
        self.btn_ngung = ttk.Button(n, text="Ngừng dùng", command=self.ngung)
        self.btn_ngung.pack(side="left", padx=6)
        x = ttk.LabelFrame(p, text="Nhập danh sách đơn vị từ Excel", padding=8)
        x.pack(fill="both", expand=True, pady=(8, 0))
        b = ttk.Frame(x); b.pack(fill="x")
        ttk.Button(b, text="⬇ Mẫu (trống)", command=lambda: self.tai_mau(False)).pack(side="left", padx=(0, 6))
        ttk.Button(b, text="⬇ Xuất danh sách hiện có", command=lambda: self.tai_mau(True)).pack(side="left", padx=6)
        b2 = ttk.Frame(x); b2.pack(fill="x", pady=6)
        ttk.Button(b2, text="Chọn file…", command=self.chon_file).pack(side="left", padx=(0, 6))
        ttk.Button(b2, text="Kiểm tra", command=self.kiem_tra).pack(side="left", padx=6)
        self.btn_nhap = ttk.Button(b2, text="Nhập", command=self.nhap, state="disabled")
        self.btn_nhap.pack(side="left", padx=6)
        self.lb = ttk.Label(x, text="Chưa chọn file.", wraplength=330, justify="left")
        self.lb.pack(fill="x", anchor="w")
        self.lam_moi()

    def lam_moi(self):
        self.bang.xoa()
        rows = self.app.con.execute("""SELECT ma_don_vi,ten,cap,thu_tu,IFNULL(nhom_dia_ban,''),ngung_dung FROM don_vi
                                       ORDER BY (cap='phong'),thu_tu,ma_don_vi""").fetchall()
        for r in rows:
            self.bang.them((r[0], r[1], "Xã" if r[2] == "xa" else "Phòng", r[3], r[4], "Ngừng dùng" if r[5] else "Đang dùng"),
                           iid=r[0], tags=("huy",) if r[5] else ())
        xa = sum(1 for r in rows if r[2] == "xa" and not r[5])
        ph = sum(1 for r in rows if r[2] == "phong" and not r[5])
        self.lb_dem.config(text=f"Đang dùng: {xa} cấp xã + {ph} cấp phòng = {xa + ph} đơn vị")

    def _chon(self, _e=None):
        k = self.bang.dong_chon()
        if not k:
            return
        r = self.app.con.execute("SELECT ma_don_vi,ten,cap,thu_tu,IFNULL(nhom_dia_ban,''),ngung_dung FROM don_vi WHERE ma_don_vi=?", (k,)).fetchone()
        for key, val in zip(("ma", "ten", "cap", "thu_tu", "nhom"), r[:5]):
            self.v[key].set(val)
        self.e_ma.config(state="readonly")
        self.btn_ngung.config(text="Dùng lại" if r[5] else "Ngừng dùng")

    def moi(self):
        for sv in self.v.values():
            sv.set("")
        self.v["cap"].set("xa")
        self.e_ma.config(state="normal")
        self.btn_ngung.config(text="Ngừng dùng")

    def luu(self):
        try:
            nap_don_vi(self.app.con, [{"ma_don_vi": self.v["ma"].get().strip(), "ten": self.v["ten"].get(),
                                       "cap": self.v["cap"].get(), "thu_tu": int(self.v["thu_tu"].get() or 0),
                                       "nhom_dia_ban": self.v["nhom"].get().strip() or None}])
        except (LoiDuLieu, ValueError) as e:
            hien_loi(self, e if isinstance(e, LoiDuLieu) else LoiDuLieu(["Thứ tự phải là số nguyên"])); return
        self.app.trang_thai(f"Đã lưu đơn vị {self.v['ma'].get()}")
        self.app.sau_thay_doi_don_vi()

    def ngung(self):
        k = self.v["ma"].get()
        if not k:
            return
        dat_ngung_dung_don_vi(self.app.con, k, self.btn_ngung.cget("text") == "Ngừng dùng")
        self.app.sau_thay_doi_don_vi()

    def tai_mau(self, kem):
        p = chon_file_luu(self, "Don_vi_hien_co.xlsx" if kem else "Mau_don_vi.xlsx")
        if p:
            n = tao_mau_don_vi(self.app.con, p, kem_du_lieu=kem)
            self.lb.config(text=f"Đã tạo: {p}" + (f" ({n} đơn vị)" if kem else ""))

    def chon_file(self):
        p = chon_file_mo(self)
        if p:
            self.file = p
            self.btn_nhap.config(state="disabled")
            self.lb.config(text=f"Đã chọn: {p}\nBấm “Kiểm tra”.")

    def kiem_tra(self):
        if not self.file:
            self.chon_file()
            if not self.file:
                return
        try:
            kq = xem_truoc_don_vi(self.app.con, self.file)
        except Exception as e:  # noqa: BLE001 (LoiDuLieu và mọi lỗi khác đều báo thân thiện)
            hien_loi(self, e); return
        dong = [f"Đọc {kq['tong']} dòng: mới {kq['moi']} · cập nhật {kq['cap_nhat']}"] + [f"  ✖ {m}" for m in kq["loi"][:8]]
        dong.append("Có lỗi thì không nhập dòng nào." if kq["loi"] else "✔ Hợp lệ, có thể nhập.")
        self.lb.config(text="\n".join(dong))
        self.btn_nhap.config(state="disabled" if kq["loi"] else "normal")

    def nhap(self):
        try:
            kq = nhap_don_vi_tu_excel(self.app.con, self.file)
        except Exception as e:  # noqa: BLE001 (LoiDuLieu và mọi lỗi khác đều báo thân thiện)
            hien_loi(self, e); return
        self.lb.config(text=f"Đã nhập: mới {kq['moi']}, cập nhật {kq['cap_nhat']}.")
        self.btn_nhap.config(state="disabled")
        self.app.sau_thay_doi_don_vi()
