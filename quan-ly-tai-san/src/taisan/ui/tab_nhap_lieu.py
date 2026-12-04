# -*- coding: utf-8 -*-
"""Tab Nhập liệu: form 1 tài sản (có tên) + nhập hàng loạt từ Excel. Kiểm kê mặc định = số lượng."""
import datetime as dt
import tkinter as tk
from tkinter import messagebox, ttk

from ..cau_hinh import (HINH_THUC, TRUONG_RIENG, TRUONG_THEO_HINH_THUC, dac_tinh_hieu_luc, dat_dac_tinh_danh_muc,
                        suy_hinh_thuc_phuong_tien)
from ..danh_muc import LoiDuLieu
from ..mau_excel import tao_mau_nhap_lieu
from ..nhap_excel import ghi_file_loi, nhap_tu_excel, xem_truoc
from ..nhap_lieu import them_ban_ghi, them_ban_ghi_theo_chat_luong
from .chung import (BangCuon, LocCombobox, chay_nen, chon_file_luu, chon_file_mo, ds_chon, doc_so,
                    fmt_so, hien_loi, nhan_danh_muc, nhan_don_vi)

TU_DONG = "Tự nhận theo danh mục / tên tài sản"
LUA_CHON_HT = [TU_DONG] + [HINH_THUC[k] for k in ("o_to", "mo_to_xe_may", "nha", "cong_trinh", "dat")] + ["Không có thông tin riêng"]
HT_THEO_NHAN = {HINH_THUC[k]: k for k in ("o_to", "mo_to_xe_may", "nha", "cong_trinh", "dat")}

CHAT_LUONG = [("Tốt", "Tốt"), ("Trung bình", "Trung bình"), ("Quá niên hạn", "Quá niên hạn"),
              ("Hư hỏng", "Hư hỏng"), ("Chưa phân loại", None)]


class TabNhapLieu(ttk.Frame):
    def __init__(self, app, parent):
        super().__init__(parent, padding=8)
        self.app = app
        self.id_dau = app.con.execute("SELECT IFNULL(MAX(id),0) FROM ban_ghi").fetchone()[0]
        self.file = ""
        self.kq_xem = None
        self.columnconfigure(0, weight=1, uniform="a")
        self.columnconfigure(1, weight=1, uniform="a")
        self.rowconfigure(0, weight=1)
        self._dung_form()
        self._dung_phai()
        self._dung_excel()
        self.lam_moi()
        self.bind_all("<Control-s>", self._ctrl_s)

    # ---------- dựng giao diện ----------
    def _dung_form(self):
        t = ttk.Frame(self)
        t.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        f = ttk.LabelFrame(t, text="Thông tin tài sản", padding=8)
        f.pack(fill="x")
        f.columnconfigure(1, weight=1)
        self.v = {k: tk.StringVar() for k in ("ma_ts", "ten", "serial", "nsx", "nsd", "ql", "gia", "gtcl", "ngay", "dvt", "ghi_chu", "nhan_hieu")}
        self.v["ngay"].set(dt.date.today().isoformat())
        self.cb_dv = LocCombobox(f)
        self.cb_dm = LocCombobox(f)
        self.cb_dm.bind("<<ComboboxSelected>>", self._chon_dm)
        self.cb_dm.bind("<FocusOut>", self._chon_dm, add="+")
        self.cb_ht = ttk.Combobox(f, values=LUA_CHON_HT, state="readonly")
        self.cb_ht.set(TU_DONG)
        self.cb_ht.bind("<<ComboboxSelected>>", lambda _e: self._dung_truong_rieng(self.cb_dm.gia_tri()))
        self.cb_loai = ttk.Combobox(f)
        self.cb_loai2 = ttk.Combobox(f)
        self.cb_ng = ttk.Combobox(f)
        E = lambda k, w=None: ttk.Entry(f, textvariable=self.v[k], **({"width": w} if w else {}))   # noqa: E731
        dong = [("Đơn vị *", self.cb_dv, 1), ("Danh mục tài sản *", self.cb_dm, 1),
                ("Hình thức đặc thù", self.cb_ht, 1),
                ("Đơn vị tính", ttk.Label(f, textvariable=self.v["dvt"], foreground="#555"), 0),
                ("Mã tài sản", E("ma_ts", 18), 0), ("Tên tài sản", E("ten"), 1),
                ("Loại tài sản", self.cb_loai, 1), ("Nhóm tài sản", self.cb_loai2, 1),
                ("Mã số / Số serial / BKS…", E("serial", 24), 0),
                ("Năm sản xuất", E("nsx", 10), 0), ("Năm sử dụng", E("nsd", 10), 0),
                ("Nguồn gốc", self.cb_ng, 1),
                ("Số lượng *", E("ql", 12), 0),
                ("Nguyên giá (đơn giá, đ)", E("gia", 16), 0),
                ("Giá trị quản lý còn lại (đơn giá, đ)", E("gtcl", 16), 0),
                ("Nhãn hiệu", E("nhan_hieu", 24), 0),
                ("Ghi chú (Bộ phận quản lý…)", E("ghi_chu"), 1),
                ("Ngày nhập (AAAA-TT-NN)", E("ngay", 12), 0)]
        for i, (nhan, w, gian) in enumerate(dong):
            ttk.Label(f, text=nhan).grid(row=i, column=0, sticky="w", pady=1)
            w.grid(row=i, column=1, sticky="ew" if gian else "w", pady=1, padx=(8, 0))
        self.v["ql"].trace_add("write", lambda *a: self._cap_nhat_tong())
        self.v["ten"].trace_add("write", lambda *a: self._dung_truong_rieng(self.cb_dm.gia_tri(), chi_khi_doi=True))
        # Khung thông tin riêng: hiện khi danh mục có hình thức Ô tô / Mô tô, xe máy / Nhà / Công trình kiến trúc / Đất
        self.vr = {k: tk.StringVar() for k in TRUONG_RIENG}
        self.fr_rieng = ttk.LabelFrame(f, text="Thông tin riêng theo loại tài sản", padding=6)
        self.fr_rieng.grid(row=len(dong), column=0, columnspan=2, sticky="ew", pady=(6, 0))
        self.fr_rieng.grid_remove()

    def _dung_phai(self):
        p = ttk.Frame(self)
        p.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        p.columnconfigure(0, weight=1)
        p.rowconfigure(2, weight=1)
        cl = ttk.LabelFrame(p, text="Số lượng kiểm kê & chất lượng", padding=8)
        cl.grid(row=0, column=0, sticky="ew")
        self.mac_dinh = tk.BooleanVar(value=True)
        ttk.Checkbutton(cl, text="Kiểm kê = Số lượng, chưa phân loại chất lượng (mặc định).\n"
                        "Phân loại / điều chỉnh sau ở tab “Bản ghi” → Sửa.", variable=self.mac_dinh,
                        command=self._doi_che_do).grid(row=0, column=0, columnspan=3, sticky="w")
        self.cl, self.cl_entry = {}, []
        for i, (nhan, _) in enumerate(CHAT_LUONG):
            ttk.Label(cl, text="   " + nhan).grid(row=i + 1, column=0, sticky="w", pady=1)
            sv = tk.StringVar()
            sv.trace_add("write", lambda *a: self._cap_nhat_tong())
            e = ttk.Entry(cl, textvariable=sv, width=12, state="disabled")
            e.grid(row=i + 1, column=1, sticky="w", padx=8, pady=1)
            self.cl[nhan] = sv
            self.cl_entry.append(e)
        self.lb_tong = ttk.Label(cl, text="", font="TkHeadingFont")
        self.lb_tong.grid(row=len(CHAT_LUONG) + 1, column=0, columnspan=3, sticky="w", pady=(6, 0))
        self._cap_nhat_tong()
        nut = ttk.Frame(p)
        nut.grid(row=1, column=0, sticky="w", pady=8)
        ttk.Button(nut, text="Lưu (Ctrl+S)", command=lambda: self.luu(False)).pack(side="left", padx=(0, 6))
        ttk.Button(nut, text="Lưu và nhập tiếp", command=lambda: self.luu(True)).pack(side="left", padx=6)
        ttk.Button(nut, text="Làm mới", command=self.lam_moi_form).pack(side="left", padx=6)
        g = ttk.LabelFrame(p, text="Vừa nhập trong phiên này", padding=6)
        g.grid(row=2, column=0, sticky="nsew")
        g.rowconfigure(0, weight=1)
        g.columnconfigure(0, weight=1)
        self.bang = BangCuon(g, ["Ngày", "Đơn vị", "Tên tài sản", "Tình trạng", "SL QL", "SL KK"],
                             [80, 70, 200, 100, 60, 60], canh_phai=(4, 5), chieu_cao=7)
        self.bang.grid(row=0, column=0, sticky="nsew")
        ttk.Label(g, foreground="#666", text="Nhập sai hoặc cần điều chỉnh: vào tab “Bản ghi” → Sửa (lưu vết bản cũ) hoặc Hủy.",
                  wraplength=420).grid(row=1, column=0, sticky="w", pady=(4, 0))

    def _dung_excel(self):
        x = ttk.LabelFrame(self, text="Nhập hàng loạt từ Excel", padding=8)
        x.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        x.columnconfigure(5, weight=1)
        ttk.Button(x, text="⬇ Tải file mẫu nhập liệu", command=self.tai_mau).grid(row=0, column=0, padx=(0, 6))
        ttk.Button(x, text="Chọn file…", command=self.chon_file).grid(row=0, column=1, padx=6)
        ttk.Button(x, text="Kiểm tra", command=self.kiem_tra).grid(row=0, column=2, padx=6)
        self.btn_nhap = ttk.Button(x, text="Nhập", command=self.nhap, state="disabled")
        self.btn_nhap.grid(row=0, column=3, padx=6)
        self.btn_loi = ttk.Button(x, text="Xuất file lỗi", command=self.xuat_loi, state="disabled")
        self.btn_loi.grid(row=0, column=4, padx=6)
        self.bo_qua = tk.BooleanVar()
        self.nhap_lai = tk.BooleanVar()
        ttk.Checkbutton(x, text="Bỏ qua dòng lỗi, nhập dòng hợp lệ", variable=self.bo_qua).grid(row=1, column=0, columnspan=3, sticky="w", pady=(6, 0))
        ttk.Checkbutton(x, text="Cho phép nhập lại file đã nhập", variable=self.nhap_lai).grid(row=1, column=3, columnspan=3, sticky="w", pady=(6, 0))
        self.lb_kq = ttk.Label(x, text="Chưa chọn file.", wraplength=1100, justify="left")
        self.lb_kq.grid(row=2, column=0, columnspan=6, sticky="w", pady=(6, 0))

    # ---------- dữ liệu ----------
    def lam_moi(self):
        c = self.app.con
        self.cb_dv.dat_muc(nhan_don_vi(c))
        self.cb_dm.dat_muc(nhan_danh_muc(c))
        for cb, ds in ((self.cb_loai, "loai_tai_san"), (self.cb_loai2, "loai_tai_san2"), (self.cb_ng, "nguon_goc")):
            v = ds_chon(c, ds, de_nhap=True)
            cb["values"] = v
            cb["state"] = "readonly" if v else "normal"      # có danh sách cố định thì chỉ cho chọn

    def lam_moi_form(self):
        for sv in self.vr.values():
            sv.set("")
        for k in ("ma_ts", "ten", "serial", "nsx", "nsd", "ql", "gia", "gtcl", "ghi_chu", "dvt", "nhan_hieu"):
            self.v[k].set("")
        for sv in self.cl.values():
            sv.set("")
        for cb in (self.cb_loai, self.cb_loai2, self.cb_ng):
            cb.set("")
        self.cb_dm.set("")
        self.cb_ht.set(TU_DONG)
        self._dung_truong_rieng(None)
        self._cap_nhat_tong()
        self.cb_dm.focus_set()

    def _doi_che_do(self):
        for e in self.cl_entry:
            e.config(state="disabled" if self.mac_dinh.get() else "normal")
        self._cap_nhat_tong()

    def _chon_dm(self, _e=None):
        k = self.cb_dm.gia_tri()
        r = self.app.con.execute("SELECT don_vi_tinh FROM danh_muc WHERE key=?", (k,)).fetchone() if k else None
        self.v["dvt"].set((r[0] or "") if r else "")
        self._dung_truong_rieng(k)

    def _hinh_thuc_hien_tai(self, key):
        """(hình thức đang dùng, hình thức tự nhận theo danh mục/tên). Người dùng chọn tay thì ưu tiên lựa chọn đó."""
        tu_nhan = dac_tinh_hieu_luc(self.app.con).get(key, (None, None))[0] if key else None
        tu_nhan = tu_nhan or suy_hinh_thuc_phuong_tien(self.v["ten"].get())
        chon = self.cb_ht.get()
        if chon == TU_DONG or not chon:
            return tu_nhan, tu_nhan
        return HT_THEO_NHAN.get(chon), tu_nhan

    def _dung_truong_rieng(self, key, chi_khi_doi=False):
        """Dựng các ô nhập riêng: ô tô (BKS, số chỗ), mô tô-xe máy (BKS, dung tích), nhà/công trình (cấp, số tầng, diện tích sàn), đất."""
        ht, _ = self._hinh_thuc_hien_tai(key)
        if chi_khi_doi and ht == getattr(self, "_ht_dang_dung", "?"):
            return
        self._ht_dang_dung = ht
        giu = {c: sv.get() for c, sv in self.vr.items()}
        for w in self.fr_rieng.winfo_children():
            w.destroy()
        ds = TRUONG_THEO_HINH_THUC.get(ht, [])
        for i, (cot, nhan, _kieu) in enumerate(ds):
            ttk.Label(self.fr_rieng, text=nhan).grid(row=i, column=0, sticky="w", pady=1)
            ttk.Entry(self.fr_rieng, textvariable=self.vr[cot], width=24).grid(row=i, column=1, sticky="w", padx=8, pady=1)
        self._rieng_dang_hien = [c for c, _, _ in ds]
        if ds:
            self.fr_rieng.config(text="Thông tin riêng: " + HINH_THUC[ht])
            self.fr_rieng.grid()
        else:
            self.fr_rieng.grid_remove()
        for c in TRUONG_RIENG:
            self.vr[c].set(giu[c] if c in self._rieng_dang_hien else "")

    def _tong_kk(self):
        t = 0
        for sv in self.cl.values():
            try:
                t += int(doc_so(sv.get(), 0))
            except (ValueError, TypeError):
                pass
        return t

    def _cap_nhat_tong(self):
        try:
            ql = int(doc_so(self.v["ql"].get(), 0))
        except (ValueError, TypeError):
            ql = 0
        if self.mac_dinh.get():
            self.lb_tong.config(text=f"Số lượng quản lý = kiểm kê = {fmt_so(ql)}   (chênh lệch 0)", foreground="#0a7d2c")
            return
        t = self._tong_kk()
        cl = t - ql
        self.lb_tong.config(text=f"Tổng kiểm kê: {fmt_so(t)}    Chênh lệch so với Số lượng: {cl:+,}".replace(",", "."),
                            foreground="#0a7d2c" if cl == 0 else "#b45f06")

    def _ctrl_s(self, _e):
        if self.winfo_ismapped():
            self.luu(False)

    def luu(self, nhap_tiep):
        try:
            dv, dm = self.cb_dv.gia_tri(), self.cb_dm.gia_tri()
            if not dv or not dm:
                raise LoiDuLieu(["Chọn đơn vị và danh mục tài sản trong danh sách"])
            ql = doc_so(self.v["ql"].get(), 0)
            chung = {"ma_don_vi": dv, "key_danh_muc": dm, "ma_tai_san": self.v["ma_ts"].get(),
                     "ten_tai_san": self.v["ten"].get(), "so_serial_bks": self.v["serial"].get(),
                     "loai_tai_san": self.cb_loai.get(), "loai_tai_san2": self.cb_loai2.get(),
                     "nguon_goc": self.cb_ng.get(), "nam_san_xuat": self.v["nsx"].get(),
                     "nam_su_dung": self.v["nsd"].get(), "sl_quan_ly": ql,
                     "nguyen_gia_don_vi": doc_so(self.v["gia"].get()),
                     "gia_tri_kk_con_lai_don_vi": doc_so(self.v["gtcl"].get()),
                     "nhan_hieu": self.v["nhan_hieu"].get(),
                     "hinh_thuc": self.cb_ht.get(),          # lưu trên bản ghi (trống/tự nhận = None)
                     **{c: self.vr[c].get() for c in getattr(self, "_rieng_dang_hien", [])},
                     "ghi_chu": self.v["ghi_chu"].get(), "ngay_nhap": self.v["ngay"].get().strip()}
            if self.mac_dinh.get():
                if not ql:
                    raise LoiDuLieu(["Nhập Số lượng (lớn hơn 0)"])
                n = them_ban_ghi(self.app.con, [dict(chung, sl_kiem_ke=ql, tinh_trang=None)], self.app.nguoi_dung)
            else:
                sl = {}
                for nhan, tt in CHAT_LUONG:
                    k = doc_so(self.cl[nhan].get(), 0)
                    if k:
                        sl[tt] = k
                n = them_ban_ghi_theo_chat_luong(self.app.con, chung, sl, self.app.nguoi_dung)
        except (LoiDuLieu, ValueError) as e:
            hien_loi(self, e if isinstance(e, LoiDuLieu) else LoiDuLieu([f"Giá trị số không hợp lệ: {e}"]))
            return
        self.app.trang_thai(f"Đã lưu {n} bản ghi lúc {dt.datetime.now():%H:%M:%S}")
        self._de_nghi_gan_hinh_thuc(dm)
        self._tai_vua_nhap()
        if nhap_tiep:                                        # giữ đơn vị, danh mục, loại... chỉ xóa phần riêng từng tài sản
            for k in ("ma_ts", "ten", "serial", "ql", "ghi_chu"):
                self.v[k].set("")
            for sv in self.vr.values():                   # biển kiểm soát, địa chỉ... riêng từng tài sản
                sv.set("")
            for sv in self.cl.values():
                sv.set("")
            self._cap_nhat_tong()
        else:
            self.lam_moi_form()
        self.app.sau_thay_doi_so_lieu(tru=self)

    def _de_nghi_gan_hinh_thuc(self, key):
        """Chọn tay hình thức khác với tự nhận: hỏi có gán cho cả danh mục để báo cáo nhận đúng không."""
        ht, tu_nhan = self._hinh_thuc_hien_tai(key)
        if self.cb_ht.get() in (TU_DONG, "") or ht is None or ht == tu_nhan:
            return
        ten_dm, tinh_theo = self.app.con.execute("SELECT ten, tinh_theo FROM danh_muc WHERE key=?", (key,)).fetchone()
        if messagebox.askyesno("Gán hình thức cho danh mục",
                               f"Gán hình thức “{HINH_THUC[ht]}” cho danh mục “{ten_dm}” (và các danh mục con)?\n"
                               "Dạng này quyết định các ô nhập riêng (biển kiểm soát, số tầng, diện tích…)."):
            dat_dac_tinh_danh_muc(self.app.con, key, ht, tinh_theo)
            self.app.sau_thay_doi_so_lieu(tru=self)

    def _tai_vua_nhap(self):
        self.bang.xoa()
        for r in self.app.con.execute(
                """SELECT substr(b.ngay_nhap,1,10), b.ma_don_vi, IFNULL(b.ten_tai_san, d.ten), IFNULL(b.tinh_trang,'(chưa phân loại)'),
                          b.sl_quan_ly, b.sl_kiem_ke, b.huy FROM ban_ghi b JOIN danh_muc d ON d.key=b.key_danh_muc
                   WHERE b.id>? ORDER BY b.id DESC LIMIT 200""", (self.id_dau,)):
            self.bang.them((r[0], r[1], r[2], r[3], fmt_so(r[4]), fmt_so(r[5])), tags=("huy",) if r[6] else ())

    # ---------- Excel ----------
    def tai_mau(self):
        p = chon_file_luu(self, "Mau_nhap_lieu.xlsx")
        if not p:
            return
        try:
            n = tao_mau_nhap_lieu(self.app.con, p)
        except Exception as e:                               # noqa: BLE001
            hien_loi(self, e)
            return
        self.lb_kq.config(text=f"Đã tạo file mẫu: {p}  ({n['don_vi']} đơn vị, {n['danh_muc_la']} danh mục lá trong danh sách chọn).")

    def chon_file(self):
        p = chon_file_mo(self)
        if p:
            self.file = p
            self.kq_xem = None
            self.btn_nhap.config(state="disabled")
            self.btn_loi.config(state="disabled")
            self.lb_kq.config(text=f"Đã chọn: {p}\nBấm “Kiểm tra” để xem trước (chưa ghi gì vào dữ liệu).")

    def kiem_tra(self):
        if not self.file:
            self.chon_file()
            if not self.file:
                return
        self.lb_kq.config(text="Đang kiểm tra file…")
        chay_nen(self, self.app.db_path, lambda con, td: xem_truoc(con, self.file), self._xong_kiem_tra)

    def _xong_kiem_tra(self, kq):
        self.kq_xem = kq
        dong = [f"File: {self.file}",
                f"Đọc {fmt_so(kq['tong'])} dòng · hợp lệ {fmt_so(kq['hop_le'])} · lỗi {fmt_so(kq['so_loi'])}"]
        dong += [f"  ✖ Dòng {n}: {m}" for n, m in kq["loi"][:6]]
        if kq["so_loi"] > 6:
            dong.append(f"  … và {kq['so_loi'] - 6} dòng lỗi nữa (bấm “Xuất file lỗi” để xem đủ)")
        if kq["da_nhap_truoc"]:
            dong.append(f"  ⚠ {kq['da_nhap_truoc']}. Nhập lại sẽ NHÂN ĐÔI số liệu cộng dồn.")
        self.lb_kq.config(text="\n".join(dong))
        self.btn_loi.config(state="normal" if kq["so_loi"] else "disabled")
        self.btn_nhap.config(state="normal" if kq["hop_le"] else "disabled")

    def xuat_loi(self):
        if not self.kq_xem or not self.kq_xem["loi"]:
            return
        p = chon_file_luu(self, "Loi_nhap_lieu.xlsx")
        if p:
            ghi_file_loi(self.kq_xem["loi"], p)
            self.app.trang_thai(f"Đã xuất file lỗi: {p}")

    def nhap(self):
        kq = self.kq_xem
        if not kq:
            return
        if kq["so_loi"] and not self.bo_qua.get():
            messagebox.showwarning("Còn dòng lỗi", "File còn dòng lỗi. Hãy sửa file và kiểm tra lại, hoặc tích “Bỏ qua dòng lỗi”.", parent=self)
            return
        if kq["da_nhap_truoc"] and not self.nhap_lai.get():
            messagebox.showwarning("File đã nhập", kq["da_nhap_truoc"] + ".\nTích “Cho phép nhập lại” nếu chắc chắn muốn nhập lần nữa.", parent=self)
            return
        n = kq["hop_le"]
        if not messagebox.askyesno("Xác nhận nhập", f"Nhập {fmt_so(n)} bản ghi vào dữ liệu?\nSố liệu sẽ cộng dồn vào báo cáo.", parent=self):
            return
        self.lb_kq.config(text="Đang nhập…")
        chay_nen(self, self.app.db_path,
                 lambda con, td: nhap_tu_excel(con, self.file, nguoi_nhap=self.app.nguoi_dung,
                                               bo_qua_dong_loi=self.bo_qua.get(), cho_phep_nhap_lai=self.nhap_lai.get()),
                 self._xong_nhap)

    def _xong_nhap(self, kq):
        self.lb_kq.config(text=f"Đã nhập {fmt_so(kq['da_nhap'])} bản ghi, bỏ qua {fmt_so(kq['bo_qua'])} dòng lỗi.")
        self.btn_nhap.config(state="disabled")
        self.app.trang_thai(f"Đã nhập {fmt_so(kq['da_nhap'])} bản ghi từ Excel")
        self.app.sau_thay_doi_so_lieu(tru=self)
