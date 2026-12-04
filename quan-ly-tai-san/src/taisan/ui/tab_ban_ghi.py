# -*- coding: utf-8 -*-
"""Tab Bản ghi: tìm theo tên/mã/serial, xem đủ trường, SỬA (lưu vết) / phân loại lại chất lượng / hủy."""
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from ..cau_hinh import (HINH_THUC, HT_BAN_GHI, TRUONG_RIENG, TRUONG_THEO_HINH_THUC, TU_NHAN, dac_tinh_hieu_luc,
                        hinh_thuc_hieu_luc, ma_hinh_thuc_ban_ghi)
from ..danh_muc import LoiDuLieu
from ..nhap_lieu import huy_ban_ghi, sua_ban_ghi
from .chung import BangCuon, LocCombobox, doc_so, ds_chon, fmt_so, hien_loi, nhan_danh_muc, nhan_don_vi

TRANG = 500
# Thứ tự cột theo file nhập liệu của người dùng (+ Người nhập, Mã bản ghi, Trạng thái ở cuối)
COT = ["Số TT", "Mã tài sản", "Tên tài sản", "Danh mục TS", "Loại tài sản", "Nhóm tài sản", "Mã số/Số Serial/BKS…",
       "Năm SX", "Năm sử dụng", "Đơn vị", "Nguồn gốc", "Số lượng quản lý", "Nguyên giá quản lý", "Giá trị QL còn lại (NG − hao mòn lũy kế)",
       "Số lượng kiểm kê", "Nguyên giá kiểm kê", "Giá trị kiểm kê còn lại", "Số lượng chênh lệch", "Nguyên giá chênh lệch",
       "Giá trị còn lại chênh lệch (KK − QL)", "Tình trạng tài sản", "Ghi chú (Bộ phận quản lý…)", "Ngày nhập liệu", "Người nhập",
       "Nhãn hiệu", "Hao mòn lũy kế (NG − GTCL)", "Mã BG", "Trạng thái", "Dạng tài sản"]
RONG = [50, 90, 190, 200, 100, 100, 130, 60, 70, 150, 100, 80, 110, 110, 80, 110, 110, 80, 110, 110, 110, 180, 90, 90, 100, 120, 55, 190, 130]
SO_COT = set(range(11, 21)) | {25}
CHAT_LUONG = ["Tốt", "Trung bình", "Quá niên hạn", "Hư hỏng"]


class TabBanGhi(ttk.Frame):
    def __init__(self, app, parent):
        super().__init__(parent, padding=8)
        self.app = app
        self.trang = 0
        self.tong = 0
        self.rowconfigure(2, weight=1)
        self.columnconfigure(0, weight=1)
        t = ttk.Frame(self)
        t.grid(row=0, column=0, sticky="ew")
        self.tim = tk.StringVar()
        ttk.Label(t, text="🔍 Tìm theo tên tài sản / mã tài sản / số serial:").pack(side="left")
        e = ttk.Entry(t, textvariable=self.tim, width=40)
        e.pack(side="left", padx=6)
        e.bind("<Return>", lambda ev: self.loc())
        ttk.Button(t, text="Tìm", command=self.loc).pack(side="left")
        f = ttk.Frame(self)
        f.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        self.cb_dv = LocCombobox(f, width=26)
        self.cb_dm = LocCombobox(f, width=34)
        self.tu, self.den = tk.StringVar(), tk.StringVar()
        self.hien_huy = tk.BooleanVar(value=False)
        for i, (nhan, w) in enumerate([("Đơn vị", self.cb_dv), ("Danh mục", self.cb_dm),
                                       ("Từ ngày", ttk.Entry(f, textvariable=self.tu, width=11)),
                                       ("Đến ngày", ttk.Entry(f, textvariable=self.den, width=11))]):
            ttk.Label(f, text=nhan).grid(row=0, column=2 * i, padx=(8 if i else 0, 2))
            w.grid(row=0, column=2 * i + 1)
        self.cb_loai = ttk.Combobox(f, width=26, state="readonly")
        self.cb_nhom = ttk.Combobox(f, width=34, state="readonly")
        ttk.Label(f, text="Loại tài sản").grid(row=1, column=0, padx=(0, 2), pady=(6, 0))
        self.cb_loai.grid(row=1, column=1, pady=(6, 0))
        ttk.Label(f, text="Nhóm tài sản").grid(row=1, column=2, padx=(8, 2), pady=(6, 0))
        self.cb_nhom.grid(row=1, column=3, pady=(6, 0))
        ttk.Checkbutton(f, text="Hiện cả bản ghi đã hủy/đã thay", variable=self.hien_huy).grid(row=0, column=8, padx=10)
        ttk.Button(f, text="Lọc", command=self.loc).grid(row=0, column=9, padx=4)
        ttk.Button(f, text="Bỏ lọc", command=self.bo_loc).grid(row=0, column=10, padx=4)
        self.bang = BangCuon(self, COT, RONG, canh_phai=tuple(SO_COT), chieu_cao=18, chon_cot="ban_ghi")
        self.bang.grid(row=2, column=0, sticky="nsew", pady=8)
        self.bang.tv.bind("<Double-1>", lambda e: self.sua())
        d = ttk.Frame(self)
        d.grid(row=3, column=0, sticky="ew")
        ttk.Button(d, text="✎ Sửa / phân loại lại chất lượng…", command=self.sua).pack(side="left")
        ttk.Button(d, text="Hủy bản ghi…", command=self.huy).pack(side="left", padx=8)
        self.lb = ttk.Label(d, text="")
        self.lb.pack(side="left", padx=12)
        ttk.Button(d, text="▶", width=3, command=lambda: self.sang_trang(1)).pack(side="right")
        ttk.Button(d, text="◀", width=3, command=lambda: self.sang_trang(-1)).pack(side="right", padx=4)
        self.lam_moi()

    def lam_moi(self):
        c = self.app.con
        self.cb_dv.dat_muc([("Tất cả", None)] + nhan_don_vi(c, ngung=True))
        self.cb_dm.dat_muc([("Tất cả", None)] + nhan_danh_muc(c, ca_ngung=True))
        for cb, cot in ((self.cb_loai, "loai_tai_san"), (self.cb_nhom, "loai_tai_san2")):     # danh sách chọn + giá trị đã dùng
            gt = {r[0] for r in c.execute(f"SELECT DISTINCT {cot} FROM ban_ghi WHERE {cot} IS NOT NULL AND {cot}<>''")}
            gt |= {r[0] for r in c.execute("SELECT gia_tri FROM danh_sach_chon WHERE danh_sach=?", (cot,))}
            cb["values"] = ["Tất cả", "(Chưa chọn)"] + sorted(gt)
            if not cb.get():
                cb.set("Tất cả")
        self.tai()

    def _dk(self):
        w, p = [], []
        dv, dm = self.cb_dv.gia_tri(), self.cb_dm.gia_tri()
        if dv:
            w.append("b.ma_don_vi=?"); p.append(dv)
        if dm:
            w.append("b.key_danh_muc=?"); p.append(dm)
        for cb, cot in ((self.cb_loai, "loai_tai_san"), (self.cb_nhom, "loai_tai_san2")):
            v = cb.get()
            if v == "(Chưa chọn)":
                w.append(f"IFNULL(b.{cot},'')=''")
            elif v and v != "Tất cả":
                w.append(f"b.{cot}=?"); p.append(v)
        if self.tu.get().strip():
            w.append("b.ngay_nhap>=?"); p.append(self.tu.get().strip())
        if self.den.get().strip():
            w.append("b.ngay_nhap<=?"); p.append(self.den.get().strip())
        q = self.tim.get().strip()
        if q:
            k = "%" + q.replace("%", r"\%").replace("_", r"\_") + "%"
            w.append(r"(b.ten_tai_san LIKE ? ESCAPE '\' OR b.ma_tai_san LIKE ? ESCAPE '\' OR b.so_serial_bks LIKE ? ESCAPE '\')")
            p += [k, k, k]
        if not self.hien_huy.get():
            w.append("b.huy=0")
        return (" WHERE " + " AND ".join(w)) if w else "", p

    def loc(self):
        self.trang = 0
        self.tai()

    def bo_loc(self):
        self.cb_loai.set("Tất cả"); self.cb_nhom.set("Tất cả")
        self.cb_dv.set(""); self.cb_dm.set(""); self.tu.set(""); self.den.set(""); self.tim.set("")
        self.loc()

    def sang_trang(self, d):
        t = self.trang + d
        if 0 <= t * TRANG < max(self.tong, 1):
            self.trang = t
            self.tai()

    def tai(self):
        dk, p = self._dk()
        c = self.app.con
        self.tong = c.execute(f"SELECT COUNT(*) FROM ban_ghi b{dk}", p).fetchone()[0]
        self.bang.xoa()
        stt = self.trang * TRANG
        dac_tinh = dac_tinh_hieu_luc(c)
        for r in c.execute(
                f"""SELECT b.id, b.ma_tai_san, b.ten_tai_san, d.ten, b.loai_tai_san, b.loai_tai_san2, b.so_serial_bks,
                           b.nam_san_xuat, b.nam_su_dung, u.ten, b.nguon_goc,
                           b.sl_quan_ly, b.sl_quan_ly * IFNULL(b.nguyen_gia_don_vi,0),
                           b.sl_quan_ly * COALESCE(b.gia_tri_kk_con_lai_don_vi, b.nguyen_gia_don_vi - b.hao_mon_luy_ke_don_vi),
                           b.sl_kiem_ke, b.sl_kiem_ke * IFNULL(b.nguyen_gia_don_vi,0),
                           b.sl_kiem_ke * COALESCE(b.gia_tri_kk_con_lai_don_vi, b.nguyen_gia_don_vi - b.hao_mon_luy_ke_don_vi),
                           b.sl_kiem_ke - b.sl_quan_ly, (b.sl_kiem_ke - b.sl_quan_ly) * IFNULL(b.nguyen_gia_don_vi,0),
                           (b.sl_kiem_ke - b.sl_quan_ly) * COALESCE(b.gia_tri_kk_con_lai_don_vi, b.nguyen_gia_don_vi - b.hao_mon_luy_ke_don_vi),
                           b.tinh_trang, b.ghi_chu, substr(b.ngay_nhap,1,10), b.nguoi_nhap, b.huy, IFNULL(b.ly_do_huy,''),
                           b.nhan_hieu, b.sl_quan_ly * COALESCE(b.nguyen_gia_don_vi - b.gia_tri_kk_con_lai_don_vi, b.hao_mon_luy_ke_don_vi),
                           b.hinh_thuc, b.key_danh_muc, b.so_cho_ngoi, b.dung_tich_xi_lanh
                    FROM ban_ghi b JOIN danh_muc d ON d.key=b.key_danh_muc JOIN don_vi u ON u.ma_don_vi=b.ma_don_vi{dk}
                    ORDER BY b.id DESC LIMIT ? OFFSET ?""", p + [TRANG, self.trang * TRANG]):
            stt += 1
            gv = [("" if x is None else x) for x in r]
            hang = [stt, gv[1], gv[2], gv[3], gv[4], gv[5], gv[6], gv[7], gv[8], gv[9], gv[10]] + [fmt_so(x) for x in gv[11:20]] \
                + [gv[20] or "(chưa phân loại)", gv[21], gv[22], gv[23], gv[26], fmt_so(gv[27]), r[0], f"Đã hủy/thay: {gv[25]}" if gv[24] else "",
                  self._nhan_ht(gv, dac_tinh)]
            self.bang.them(hang, iid=str(r[0]), tags=("huy",) if gv[24] else ())
        tong_trang = max(1, -(-self.tong // TRANG))
        self.lb.config(text=f"{fmt_so(self.tong)} bản ghi · trang {self.trang + 1}/{tong_trang} ({TRANG} dòng/trang)")

    @staticmethod
    def _nhan_ht(gv, dac_tinh):
        """Hình thức đang áp dụng; thêm dấu * nếu ghi riêng trên bản ghi (không phải tự nhận)."""
        ht = hinh_thuc_hieu_luc(gv[28] or None, dac_tinh.get(gv[29], (None, None))[0], gv[5], gv[2], gv[30] or None, gv[31] or None)
        return (HINH_THUC.get(ht, "Thường") if ht else "Thường") + (" *" if gv[28] else "")

    # ---------- hủy ----------
    def _chon(self):
        iid = self.bang.dong_chon()
        if not iid:
            messagebox.showinfo("Chọn bản ghi", "Chọn 1 dòng trước.", parent=self)
            return None
        if "huy" in self.bang.tv.item(iid, "tags"):
            messagebox.showinfo("Bản ghi đã hủy/đã thay", "Bản ghi này không còn hiệu lực, không sửa được.", parent=self)
            return None
        return int(iid)

    def huy(self):
        id_ = self._chon()
        if id_ is None:
            return
        ly_do = simpledialog.askstring("Hủy bản ghi #%d" % id_,
                                       "Lý do hủy (bắt buộc).\nBản ghi bị loại khỏi mọi báo cáo, vẫn lưu vết:", parent=self)
        if ly_do is None:
            return
        try:
            huy_ban_ghi(self.app.con, id_, ly_do)
        except Exception as e:  # noqa: BLE001 (LoiDuLieu và mọi lỗi khác đều báo thân thiện)
            hien_loi(self, e)
            return
        self.app.trang_thai(f"Đã hủy bản ghi #{id_}")
        self.tai()
        self.app.sau_thay_doi_so_lieu(tru=self)

    # ---------- sửa ----------
    def sua(self):
        id_ = self._chon()
        if id_ is None:
            return
        c = self.app.con
        r = c.execute("SELECT * FROM ban_ghi WHERE id=?", (id_,)).fetchone()
        h = tk.Toplevel(self)
        h.title(f"Sửa bản ghi #{id_} (bản cũ được lưu vết, không mất)")
        h.transient(self.winfo_toplevel()); h.grab_set()
        v = {k: tk.StringVar(value="" if r[k] is None else str(r[k])) for k in
             ("ma_tai_san", "ten_tai_san", "so_serial_bks", "nam_san_xuat", "nam_su_dung", "sl_quan_ly", "sl_kiem_ke",
              "nguyen_gia_don_vi", "gia_tri_kk_con_lai_don_vi", "ghi_chu", "ngay_nhap", "nhan_hieu", "hao_mon_luy_ke_don_vi",
              *TRUONG_RIENG)}
        cb_dv, cb_dm = LocCombobox(h), LocCombobox(h)
        cb_dv.dat_muc(nhan_don_vi(c)); cb_dv.chon(r["ma_don_vi"])
        cb_dm.dat_muc(nhan_danh_muc(c)); cb_dm.chon(r["key_danh_muc"])
        cbs = {}
        for k, ds in (("loai_tai_san", "loai_tai_san"), ("loai_tai_san2", "loai_tai_san2"), ("nguon_goc", "nguon_goc")):
            cb = ttk.Combobox(h, values=ds_chon(c, ds, de_nhap=True))
            cb.set(r[k] or "")
            cbs[k] = cb
        tt = ttk.Combobox(h, values=[""] + [x[0] for x in c.execute("SELECT tinh_trang FROM tinh_trang_map ORDER BY rowid")], state="readonly")
        tt.set(r["tinh_trang"] or "")
        E = lambda k, w=22: ttk.Entry(h, textvariable=v[k], width=w)       # noqa: E731
        dong = [("Đơn vị", cb_dv), ("Danh mục tài sản", cb_dm), ("Mã tài sản", E("ma_tai_san")), ("Tên tài sản", E("ten_tai_san", 40)),
                ("Loại tài sản", cbs["loai_tai_san"]), ("Nhóm tài sản", cbs["loai_tai_san2"]),
                ("Mã số/Số Serial/BKS", E("so_serial_bks")), ("Năm sản xuất", E("nam_san_xuat", 8)), ("Năm sử dụng", E("nam_su_dung", 8)),
                ("Nguồn gốc", cbs["nguon_goc"]), ("Số lượng quản lý", E("sl_quan_ly", 10)),
                ("Nguyên giá (đơn giá)", E("nguyen_gia_don_vi", 14)), ("Giá trị quản lý còn lại (đơn giá)", E("gia_tri_kk_con_lai_don_vi", 14)),
                ("Nhãn hiệu", E("nhan_hieu", 24)),
                ("Số lượng kiểm kê", E("sl_kiem_ke", 10)), ("Tình trạng tài sản", tt),
                ("Ghi chú (Bộ phận quản lý…)", E("ghi_chu", 40)), ("Ngày nhập liệu", E("ngay_nhap", 12))]
        # Hình thức: ghi trên bản ghi; "Tự nhận" = theo danh mục/nhóm/tên tài sản. Đổi thì các ô riêng bên dưới đổi theo.
        cb_ht = ttk.Combobox(h, values=[TU_NHAN] + list(HT_BAN_GHI.values()), state="readonly", width=34)
        cb_ht.set(HT_BAN_GHI.get(r["hinh_thuc"], TU_NHAN))
        dong.append(("Dạng tài sản", cb_ht))
        for i, (n, w) in enumerate(dong):
            ttk.Label(h, text=n).grid(row=i, column=0, sticky="w", padx=10, pady=1)
            w.grid(row=i, column=1, sticky="w", padx=6, pady=1)
        fr_r = ttk.Frame(h)                                       # các ô riêng theo hình thức, dựng lại khi đổi hình thức
        fr_r.grid(row=len(dong), column=0, columnspan=2, sticky="w")
        dang_hien = []

        def dung_rieng(_e=None):
            nonlocal dang_hien
            try:
                chon = ma_hinh_thuc_ban_ghi(cb_ht.get())
            except ValueError:
                chon = None
            ht = hinh_thuc_hieu_luc(chon, dac_tinh_hieu_luc(c).get(r["key_danh_muc"], (None, None))[0],
                                    r["loai_tai_san2"], v["ten_tai_san"].get(), r["so_cho_ngoi"], r["dung_tich_xi_lanh"])
            for w in fr_r.winfo_children():
                w.destroy()
            ds = TRUONG_THEO_HINH_THUC.get(ht, [])
            for i, (cot, nhan, _k) in enumerate(ds):
                ttk.Label(fr_r, text=nhan).grid(row=i, column=0, sticky="w", padx=10, pady=1)
                ttk.Entry(fr_r, textvariable=v[cot], width=24).grid(row=i, column=1, sticky="w", padx=6, pady=1)
            dang_hien = [cot for cot, _n, _k in ds]
        cb_ht.bind("<<ComboboxSelected>>", dung_rieng)
        dung_rieng()
        cl = ttk.LabelFrame(h, text="Phân loại lại chất lượng (tuỳ chọn): điền số lượng từng loại → thay SL kiểm kê & Tình trạng", padding=6)
        cl.grid(row=0, column=2, rowspan=9, sticky="n", padx=10, pady=4)
        chia = {}
        for i, n in enumerate(CHAT_LUONG):
            ttk.Label(cl, text=n).grid(row=i, column=0, sticky="w", pady=1)
            sv = tk.StringVar()
            ttk.Entry(cl, textvariable=sv, width=10).grid(row=i, column=1, padx=6)
            chia[n] = sv
        ttk.Label(cl, text="Để trống = giữ nguyên Số lượng kiểm kê/Tình trạng\nở bên trái. Số phần còn lại tự là “chưa phân loại”\n"
                  "nếu tổng nhỏ hơn SL kiểm kê.", foreground="#666").grid(row=5, column=0, columnspan=2, sticky="w", pady=(6, 0))
        ly = tk.StringVar()
        ttk.Label(h, text="Lý do sửa *").grid(row=len(dong) + 1, column=0, sticky="w", padx=10, pady=(8, 2))
        ttk.Entry(h, textvariable=ly, width=60).grid(row=len(dong) + 1, column=1, columnspan=2, sticky="w", pady=(8, 2))

        def ok():
            try:
                td = {k: sv.get() for k, sv in v.items()}
                td.update(ma_don_vi=cb_dv.gia_tri(), key_danh_muc=cb_dm.gia_tri(), tinh_trang=tt.get() or None,
                          hinh_thuc=cb_ht.get(), **{k: cb.get() for k, cb in cbs.items()})
                for cot in TRUONG_RIENG:                      # ô riêng không thuộc hình thức đang chọn thì bỏ giá trị
                    if cot not in dang_hien:
                        td[cot] = ""
                if not td["ma_don_vi"] or not td["key_danh_muc"]:
                    raise LoiDuLieu(["Chọn đơn vị và danh mục trong danh sách"])
                chia_sl = {n: int(doc_so(sv.get(), 0)) for n, sv in chia.items() if doc_so(sv.get(), 0)}
                if chia_sl:
                    tong_kk = int(doc_so(v["sl_kiem_ke"].get(), 0))
                    con_lai = tong_kk - sum(chia_sl.values())
                    if con_lai > 0:
                        chia_sl[None] = con_lai
                    elif con_lai < 0:
                        raise LoiDuLieu([f"Tổng phân loại ({sum(chia_sl.values())}) lớn hơn Số lượng kiểm kê ({tong_kk}). "
                                         "Hãy sửa SL kiểm kê cho khớp."])
                moi = sua_ban_ghi(c, id_, td, ly.get(), chia_chat_luong=chia_sl or None, nguoi_sua=self.app.nguoi_dung)
            except (LoiDuLieu, ValueError) as e:
                hien_loi(h, e if isinstance(e, LoiDuLieu) else LoiDuLieu([f"Giá trị số không hợp lệ: {e}"]))
                return
            h.destroy()
            self.app.trang_thai(f"Đã sửa bản ghi #{id_} → {', '.join('#%d' % m for m in moi)}")
            self.tai()
            self.app.sau_thay_doi_so_lieu(tru=self)
        n = ttk.Frame(h)
        n.grid(row=len(dong) + 2, column=0, columnspan=3, sticky="e", padx=10, pady=10)
        ttk.Button(n, text="Lưu sửa", command=ok).pack(side="left", padx=4)
        ttk.Button(n, text="Đóng", command=h.destroy).pack(side="left", padx=4)
