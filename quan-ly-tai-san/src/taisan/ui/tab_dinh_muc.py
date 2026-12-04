# -*- coding: utf-8 -*-
"""Tab Định mức: căn cứ (giá trị theo đơn vị) + quy tắc định mức có phiên bản, có tính thử."""
import datetime as dt
import tkinter as tk
from tkinter import messagebox, ttk

from ..danh_muc import LoiDuLieu
from ..dinh_muc import (dat_gia_tri_can_cu, doc_tham_so, ds_quy_tac, mo_ta_tham_so, nap_can_cu, them_quy_tac,
                        thu_hoi_quy_tac, thu_quy_tac)
from ..dinh_muc_excel import nhap_dinh_muc_excel, xuat_dinh_muc_excel
from .chung import BangCuon, LocCombobox, chon_file_luu, chon_file_mo, doc_so, fmt_so, hien_loi, nhan_danh_muc, nhan_don_vi

KIEU = [("Cố định (một số)", "co_dinh"), ("Hệ số × căn cứ (số người, số trụ sở, số đơn vị × tỷ lệ %)", "he_so"),
        ("Theo nhóm đơn vị (loại đơn vị × tham số)", "theo_nhom"),
        ("Công thức", "cong_thuc"), ("Bậc thang theo căn cứ", "bac_thang")]
TRON_TONG = [("Không làm tròn tổng", "khong"), ("Tổng làm tròn gần nhất", "gan"), ("Tổng làm tròn lên", "len"), ("Tổng làm tròn xuống", "xuong")]
TRON = [("Gần nhất", "gan"), ("Làm tròn lên", "len"), ("Làm tròn xuống", "xuong"), ("Giữ nguyên", "khong")]
GOI_Y = {"co_dinh": "Nhập số, VD: 2",
         "he_so": "Nhập tỷ lệ hoặc hệ số, VD: 30% hoặc 0.3; chọn căn cứ: QUAN_SO (số người), SO_TRU_SO (số trụ sở), SO_DON_VI (số đơn vị)",
         "theo_nhom": "Nhóm:giá trị cách nhau dấu ;  VD: Loại 1:3; Loại 2:2; *:1 (* = nhóm còn lại). Ô Căn cứ chọn nhom_dia_ban (mặc định) hoặc cap",
         "cong_thuc": "VD: MAX(1, ROUND(QUAN_SO/50)) hoặc 70% * DM('xe_a')",
         "bac_thang": "Các bậc 'từ-đến:giá trị', cách nhau dấu ;  VD: 0-50:1; 51-150:2; 151-9999:3"}


class TabDinhMuc(ttk.Frame):
    def __init__(self, app, parent):
        super().__init__(parent, padding=8)
        self.app = app
        self.columnconfigure(0, weight=2, uniform="a")
        self.columnconfigure(1, weight=3, uniform="a")
        self.rowconfigure(0, weight=1)
        self._dung_can_cu()
        self._dung_quy_tac()
        self.lam_moi()

    def _dung_can_cu(self):
        t = ttk.LabelFrame(self, text="Căn cứ (số liệu đầu vào của công thức)", padding=6)
        t.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        t.columnconfigure(0, weight=1); t.rowconfigure(0, weight=1)
        self.b_cc = BangCuon(t, ["Mã", "Tên", "ĐVT", "Số ĐV đã nhập"], [110, 190, 60, 90], canh_phai=(3,), chieu_cao=8)
        self.b_cc.grid(row=0, column=0, sticky="nsew")
        f = ttk.Frame(t)
        f.grid(row=1, column=0, sticky="ew", pady=6)
        self.cc = [tk.StringVar() for _ in range(3)]
        for i, (n, w, r, c) in enumerate([("Mã", 14, 0, 0), ("Tên", 22, 0, 2), ("ĐVT", 8, 1, 0)]):
            ttk.Label(f, text=n).grid(row=r, column=c, padx=(4 if c else 0, 2), pady=2)
            ttk.Entry(f, textvariable=self.cc[i], width=w).grid(row=r, column=c + 1, pady=2)
        ttk.Button(f, text="Lưu căn cứ", command=self.luu_cc).grid(row=1, column=3, pady=2, sticky="e")
        g = ttk.LabelFrame(t, text="Giá trị căn cứ theo đơn vị (căn cứ đang chọn ở bảng trên)", padding=6)
        g.grid(row=2, column=0, sticky="ew")
        g.columnconfigure(1, weight=1)
        self.cb_dv = LocCombobox(g, width=30)
        self.gt = tk.StringVar()
        ttk.Label(g, text="Đơn vị").grid(row=0, column=0, pady=2)
        self.cb_dv.grid(row=0, column=1, padx=4, sticky="ew")
        ttk.Label(g, text="Giá trị").grid(row=1, column=0, pady=2)
        ttk.Entry(g, textvariable=self.gt, width=10).grid(row=1, column=1, padx=4, sticky="w")
        ttk.Button(g, text="Lưu giá trị", command=self.luu_gt).grid(row=1, column=1, sticky="e")
        self.lb_cc = ttk.Label(t, text="Nhập nhiều đơn vị một lúc: nút “Xuất Excel” / “Nhập định mức từ Excel” ở khung bên phải (sheet Gia_tri_can_cu).", foreground="#666", wraplength=420)
        self.lb_cc.grid(row=3, column=0, sticky="w", pady=(6, 0))

    def _dung_quy_tac(self):
        p = ttk.Frame(self)
        p.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        p.columnconfigure(0, weight=1); p.rowconfigure(0, weight=1)
        g = ttk.LabelFrame(p, text="Quy tắc đang có hiệu lực (mỗi lần sửa = thêm phiên bản mới, không ghi đè)", padding=6)
        g.grid(row=0, column=0, sticky="nsew")
        g.columnconfigure(0, weight=1); g.rowconfigure(0, weight=1)
        self.b_qt = BangCuon(g, ["Danh mục", "Kiểu", "Tham số", "Làm tròn", "Hiệu lực từ", "Số văn bản"],
                             [200, 90, 200, 80, 90, 130], chieu_cao=8)
        self.b_qt.grid(row=0, column=0, sticky="nsew")
        f = ttk.LabelFrame(p, text="Thêm / thay quy tắc", padding=8)
        f.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        f.columnconfigure(1, weight=1)
        self.cb_dm = LocCombobox(f)
        self.kieu = ttk.Combobox(f, values=[k[0] for k in KIEU], state="readonly")
        self.kieu.current(0)
        self.kieu.bind("<<ComboboxSelected>>", self._doi_kieu)
        self.ts, self.can_cu, self.hl, self.vb = tk.StringVar(), tk.StringVar(), tk.StringVar(value=dt.date.today().isoformat()), tk.StringVar()
        self.tron = ttk.Combobox(f, values=[k[0] for k in TRON], state="readonly", width=16)
        self.tron.current(0)
        self.tron_tong = ttk.Combobox(f, values=[k[0] for k in TRON_TONG], state="readonly", width=22)
        self.tron_tong.current(0)
        self.cb_cc = ttk.Combobox(f, textvariable=self.can_cu, width=22)
        self.cb_thu = LocCombobox(f)
        hang = [("Danh mục *", self.cb_dm), ("Kiểu quy tắc *", self.kieu), ("Tham số *", ttk.Entry(f, textvariable=self.ts)),
                ("Căn cứ / thuộc tính nhóm", self.cb_cc),
                ("Làm tròn (theo từng đơn vị)", self.tron), ("Làm tròn sau khi cộng các đơn vị", self.tron_tong), ("Hiệu lực từ (AAAA-TT-NN) *", ttk.Entry(f, textvariable=self.hl, width=12)),
                ("Số văn bản căn cứ *", ttk.Entry(f, textvariable=self.vb)), ("Tính thử cho đơn vị", self.cb_thu)]
        for i, (n, w) in enumerate(hang):
            ttk.Label(f, text=n).grid(row=i, column=0, sticky="w", pady=2)
            w.grid(row=i, column=1, sticky="ew" if i in (0, 1, 2, 7, 8) else "w", padx=8, pady=2)
        self.lb_goi_y = ttk.Label(f, text=GOI_Y["co_dinh"], foreground="#666")
        self.lb_goi_y.grid(row=len(hang), column=0, columnspan=2, sticky="w")
        n = ttk.Frame(f)
        n.grid(row=len(hang) + 1, column=0, columnspan=2, sticky="w", pady=6)
        ttk.Button(n, text="Tính thử (không lưu)", command=self.thu).pack(side="left", padx=(0, 6))
        ttk.Button(n, text="Lưu quy tắc", command=self.luu_qt).pack(side="left", padx=6)
        ttk.Button(n, text="Bỏ quy tắc đang chọn ở bảng trên", command=self.bo_qt).pack(side="left", padx=6)
        x = ttk.Frame(f)
        x.grid(row=len(hang) + 4, column=0, columnspan=2, sticky="w", pady=(6, 0))
        ttk.Button(x, text="⬇ Xuất Excel (quy tắc, căn cứ, giá trị theo đơn vị)", command=self.xuat_excel).pack(side="left", padx=(0, 6))
        ttk.Button(x, text="⬆ Nhập định mức từ Excel…", command=self.nhap_excel).pack(side="left", padx=6)
        self.kq = ttk.Label(f, text="", wraplength=520, justify="left")
        self.kq.grid(row=len(hang) + 2, column=0, columnspan=2, sticky="w")
        ttk.Label(f, foreground="#a15c00", wraplength=520, text="CHƯA KIỂM CHỨNG – cần đối chiếu: cách làm tròn (từng đơn vị rồi cộng) "
                  "phải khớp quy định của ngành; luôn ghi số văn bản căn cứ.").grid(row=len(hang) + 3, column=0, columnspan=2, sticky="w")

    # ---------- dữ liệu ----------
    def lam_moi(self):
        c = self.app.con
        self.b_cc.xoa()
        for r in c.execute("""SELECT c.ma,c.ten,IFNULL(c.don_vi_tinh,''),(SELECT COUNT(*) FROM can_cu_gia_tri g WHERE g.ma_can_cu=c.ma)
                              FROM can_cu c ORDER BY c.ma"""):
            self.b_cc.them((r[0], r[1], r[2], r[3]), iid=r[0])
        self.cb_dv.dat_muc(nhan_don_vi(c))
        self.cb_thu.dat_muc(nhan_don_vi(c))
        self.cb_dm.dat_muc(nhan_danh_muc(c, chi_la=False))
        self.cb_cc["values"] = [r[0] for r in c.execute("SELECT ma FROM can_cu ORDER BY ma")] + ["nhom_dia_ban", "cap"]
        self.b_qt.xoa()
        ten_kieu = {v: n.split(" (")[0] for n, v in KIEU}
        for q in ds_quy_tac(c, dt.date.today().isoformat()):
            mo = mo_ta_tham_so(q["kieu"], q["tham_so"])
            if q["tham_so"].get("lam_tron_tong", "khong") != "khong":
                mo += f"  [tổng làm tròn: {q['tham_so']['lam_tron_tong']}]"
            self.b_qt.them((q["ten"], ten_kieu[q["kieu"]], mo, q["lam_tron"], q["hieu_luc_tu"], q["so_van_ban"]), iid=q["key"])

    def _kieu(self):
        return dict(KIEU)[self.kieu.get()]

    def _doi_kieu(self, _e=None):
        self.lb_goi_y.config(text=GOI_Y[self._kieu()])

    def luu_cc(self):
        ma, ten, dvt = (v.get().strip() for v in self.cc)
        if not ma or not ten:
            messagebox.showwarning("Thiếu thông tin", "Nhập mã và tên căn cứ.", parent=self)
            return
        nap_can_cu(self.app.con, [{"ma": ma, "ten": ten, "don_vi_tinh": dvt or None}])
        for v in self.cc:
            v.set("")
        self.lam_moi()

    def luu_gt(self):
        ma = self.b_cc.dong_chon()
        dv = self.cb_dv.gia_tri()
        try:
            if not ma or not dv:
                raise LoiDuLieu(["Chọn căn cứ ở bảng trên và đơn vị trong danh sách"])
            dat_gia_tri_can_cu(self.app.con, ma, dv, doc_so(self.gt.get()))
        except (LoiDuLieu, ValueError, TypeError) as e:
            hien_loi(self, e if isinstance(e, LoiDuLieu) else LoiDuLieu(["Giá trị phải là số ≥ 0"]))
            return
        self.app.trang_thai(f"Đã đặt {ma} cho {dv}")
        self.lam_moi()

    def _tham_so(self):
        k = self._kieu()
        ts = doc_tham_so(k, self.ts.get(), self.can_cu.get(), self.can_cu.get().strip() or "nhom_dia_ban")
        tron_tong = dict(TRON_TONG)[self.tron_tong.get()]
        if tron_tong != "khong":
            ts["lam_tron_tong"] = tron_tong
        return ts

    def _chung(self):
        dm = self.cb_dm.gia_tri()
        if not dm:
            raise LoiDuLieu(["Chọn danh mục trong danh sách"])
        try:
            return dm, self._kieu(), self._tham_so(), dict(TRON)[self.tron.get()]
        except (ValueError, TypeError):
            raise LoiDuLieu(["Tham số sai định dạng – xem gợi ý màu xám bên dưới"])

    def thu(self):
        try:
            dm, k, ts, tr = self._chung()
            dv = self.cb_thu.gia_tri()
            if not dv:
                raise LoiDuLieu(["Chọn đơn vị để tính thử"])
            kq = thu_quy_tac(self.app.con, dm, k, ts, tr, dv, self.hl.get().strip() or dt.date.today().isoformat())
        except Exception as e:  # noqa: BLE001 (LoiDuLieu và mọi lỗi khác đều báo thân thiện)
            hien_loi(self, e)
            return
        except Exception as e:                               # noqa: BLE001  (DinhMucLoi, v.v.)
            hien_loi(self, e)
            return
        self.kq.config(text=f"✔ Kết quả thử: định mức = {fmt_so(kq)} cho đơn vị {self.cb_thu.get()}", foreground="#0a7d2c")

    def luu_qt(self):
        try:
            dm, k, ts, tr = self._chung()
            them_quy_tac(self.app.con, dm, k, ts, self.hl.get().strip(), self.vb.get(), tr)
        except Exception as e:                               # noqa: BLE001
            hien_loi(self, e)
            return
        self.app.trang_thai("Đã lưu phiên bản quy tắc mới")
        self.kq.config(text="Đã lưu.", foreground="#0a7d2c")
        self.lam_moi()

    def bo_qt(self):
        key = self.b_qt.dong_chon()
        if not key:
            messagebox.showinfo("Chọn quy tắc", "Chọn một dòng ở bảng quy tắc phía trên.", parent=self)
            return
        if not messagebox.askyesno("Bỏ quy tắc", "Bỏ quy tắc định mức của danh mục này (các phiên bản được đánh dấu hủy, còn lưu vết)?", parent=self):
            return
        thu_hoi_quy_tac(self.app.con, key)
        self.app.trang_thai("Đã bỏ quy tắc định mức")
        self.lam_moi()

    def xuat_excel(self):
        p = chon_file_luu(self, "Dinh_muc.xlsx")
        if p:
            xuat_dinh_muc_excel(self.app.con, p)
            self.app.trang_thai(f"Đã xuất định mức: {p}")

    def nhap_excel(self):
        p = chon_file_mo(self)
        if not p:
            return
        try:
            kt = nhap_dinh_muc_excel(self.app.con, p, chi_kiem_tra=True)
        except Exception as e:                               # noqa: BLE001
            hien_loi(self, e)
            return
        if kt["loi"]:
            messagebox.showerror("File có lỗi – chưa nhập gì", "\n".join(kt["loi"][:25]) + ("\n…" if len(kt["loi"]) > 25 else ""), parent=self)
            return
        if not messagebox.askyesno("Nhập định mức", f"Kiểm tra đạt. Sẽ thêm {kt['them']} quy tắc mới (bỏ qua {kt['bo_qua']} dòng trùng bản đang hiệu lực), "
                                   f"{kt['can_cu']} căn cứ, {kt['gia_tri']} giá trị căn cứ. Nhập?", parent=self):
            return
        nhap_dinh_muc_excel(self.app.con, p)
        self.app.trang_thai("Đã nhập định mức từ Excel")
        self.lam_moi()
