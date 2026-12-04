# -*- coding: utf-8 -*-
"""Tab Danh mục: cây danh mục, thêm/sửa/ngừng dùng, nhập-xuất Excel có xem trước."""
import tkinter as tk
from tkinter import messagebox, ttk

from ..danh_muc import (LoiDuLieu, chuyen_danh_muc, dat_ngung_dung_danh_muc, doi_thu_tu_danh_muc,
                        nhap_danh_muc_tu_excel, sua_danh_muc, them_danh_muc, xem_truoc_danh_muc,
                        xoa_danh_muc)
from ..cau_hinh import HINH_THUC, TINH_THEO, dat_dac_tinh_danh_muc
from ..mau_excel import tao_mau_danh_muc
from .chung import BangCuon, chon_file_luu, chon_file_mo, hien_loi


class TabDanhMuc(ttk.Frame):
    def __init__(self, app, parent):
        super().__init__(parent, padding=8)
        self.app = app
        self.file = ""
        self.columnconfigure(0, weight=1, uniform="a")
        self.columnconfigure(1, weight=1, uniform="a")
        self.rowconfigure(0, weight=1)
        g = ttk.LabelFrame(self, text="Cây danh mục", padding=6)
        g.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        g.rowconfigure(0, weight=1); g.columnconfigure(0, weight=1)
        self.cay = BangCuon(g, ["Tên", "ĐVT"], [420, 80], show="tree headings", chieu_cao=22)
        self.cay.tv.column("#0", width=60, minwidth=40, stretch=False)
        self.cay.grid(row=0, column=0, sticky="nsew")
        self.cay.tv.bind("<<TreeviewSelect>>", self._chon)
        self.cay.tv.tag_configure("ngung", foreground="#999")
        p = ttk.Frame(self)
        p.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        f = ttk.LabelFrame(p, text="Chi tiết nút đang chọn", padding=8)
        f.pack(fill="x")
        f.columnconfigure(1, weight=1)
        self.v = {k: tk.StringVar() for k in ("key", "cha", "ma", "ten", "dvt", "loai")}
        for i, (nhan, k, ro) in enumerate([("Khóa nội bộ (app tự sinh)", "key", True), ("Nút cha", "cha", True),
                                            ("Mã hiển thị (STT)", "ma", False), ("Tên", "ten", False),
                                            ("Đơn vị tính", "dvt", False), ("Loại nút", "loai", True)]):
            ttk.Label(f, text=nhan).grid(row=i, column=0, sticky="w", pady=2)
            ttk.Entry(f, textvariable=self.v[k], state="readonly" if ro else "normal").grid(row=i, column=1, sticky="ew", padx=8, pady=2)
        self.cb_ht = ttk.Combobox(f, state="readonly", values=[v for v in HINH_THUC.values()], width=22)
        self.cb_tt = ttk.Combobox(f, state="readonly", values=[v for v in TINH_THEO.values()], width=22)
        ttk.Label(f, text="Dạng tài sản (nhập thông tin riêng)").grid(row=6, column=0, sticky="w", pady=2)
        self.cb_ht.grid(row=6, column=1, sticky="w", padx=8, pady=2)
        ttk.Label(f, text="Tính theo (mẫu 2)").grid(row=7, column=0, sticky="w", pady=2)
        self.cb_tt.grid(row=7, column=1, sticky="w", padx=8, pady=2)
        ttk.Label(f, foreground="#666", wraplength=420, justify="left",
                  text="Để “Thường”/“Số lượng” nếu không đặc biệt; nút con kế thừa nút cha. Nhà, đất, ô tô, mô tô xe máy "
                       "bị loại khỏi mẫu chi tiết 6A/7B/7C (có mẫu riêng). “Khối lượng”: số lượng nhập được hiểu là khối lượng.").grid(
            row=8, column=0, columnspan=2, sticky="w")
        n = ttk.Frame(f)
        n.grid(row=9, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Button(n, text="Lưu thay đổi", command=self.luu).pack(side="left", padx=(0, 6))
        ttk.Button(n, text="Thêm con…", command=self.them_con).pack(side="left", padx=6)
        ttk.Button(n, text="Thêm nhóm gốc…", command=lambda: self.them(None)).pack(side="left", padx=6)
        self.btn_ngung = ttk.Button(n, text="Ngừng dùng", command=self.ngung)
        self.btn_ngung.pack(side="left", padx=6)
        n2 = ttk.Frame(f)
        n2.grid(row=10, column=0, columnspan=2, sticky="w", pady=(6, 0))
        ttk.Button(n2, text="▲ Lên", width=8, command=lambda: self.doi_thu_tu(-1)).pack(side="left", padx=(0, 6))
        ttk.Button(n2, text="▼ Xuống", width=8, command=lambda: self.doi_thu_tu(1)).pack(side="left", padx=6)
        ttk.Button(n2, text="Chuyển sang nhóm khác…", command=self.chuyen).pack(side="left", padx=6)
        ttk.Button(n2, text="Xóa nút…", command=self.xoa).pack(side="left", padx=6)
        x = ttk.LabelFrame(p, text="Nhập danh mục từ Excel – xem trước và kiểm tra", padding=8)
        x.pack(fill="both", expand=True, pady=(8, 0))
        b = ttk.Frame(x)
        b.pack(fill="x")
        ttk.Button(b, text="⬇ Tải mẫu danh mục (trống)", command=lambda: self.tai_mau(False)).pack(side="left", padx=(0, 6))
        ttk.Button(b, text="⬇ Xuất danh mục hiện có để sửa", command=lambda: self.tai_mau(True)).pack(side="left", padx=6)
        b2 = ttk.Frame(x)
        b2.pack(fill="x", pady=6)
        ttk.Button(b2, text="Chọn file…", command=self.chon_file).pack(side="left", padx=(0, 6))
        ttk.Button(b2, text="Kiểm tra", command=self.kiem_tra).pack(side="left", padx=6)
        self.btn_nhap = ttk.Button(b2, text="Nhập", command=self.nhap, state="disabled")
        self.btn_nhap.pack(side="left", padx=6)
        self.lb = ttk.Label(x, text="Chưa chọn file.", wraplength=520, justify="left")
        self.lb.pack(fill="x", anchor="w")
        self.lam_moi()

    # ---------- cây ----------
    def lam_moi(self):
        chon = self.cay.dong_chon()
        self.cay.xoa()
        rows = self.app.con.execute("""SELECT key,parent_key,ma_hien_thi,ten,IFNULL(don_vi_tinh,''),ngung_dung
                                       FROM danh_muc ORDER BY thu_tu,key""").fetchall()
        from ..danh_muc import thu_tu_cay
        theo_key = {r[0]: r for r in rows}
        co = set(theo_key)
        for k in thu_tu_cay([(r[0], r[1], i) for i, r in enumerate(rows)]):      # cha luôn được thêm trước con
            _, p, ma, ten, dvt, ng = theo_key[k]
            cha = p if p in co and self.cay.tv.exists(p) else ""
            self.cay.them((f"{ma}  {ten}".strip(), dvt), iid=k, cha=cha, tags=("ngung",) if ng else ())
        if chon and self.cay.tv.exists(chon):
            self.cay.tv.selection_set(chon)

    def _chon(self, _e=None):
        k = self.cay.dong_chon()
        if not k:
            return
        r = self.app.con.execute("SELECT parent_key,ma_hien_thi,ten,IFNULL(don_vi_tinh,''),la_la,ngung_dung,hinh_thuc,tinh_theo FROM danh_muc WHERE key=?", (k,)).fetchone()
        if not r:
            return
        self.v["key"].set(k); tc = self.app.con.execute("SELECT ten FROM danh_muc WHERE key=?", (r[0],)).fetchone() if r[0] else None
        self.v["cha"].set(tc[0] if tc else "(nhóm gốc)")
        self.v["ma"].set(r[1]); self.v["ten"].set(r[2]); self.v["dvt"].set(r[3])
        self.v["loai"].set("Danh mục cấp cuối (nhập số liệu)" if r[4] else "Dòng tổng (có con)")
        self.cb_ht.set(HINH_THUC.get(r[6], "Thường"))
        self.cb_tt.set(TINH_THEO.get(r[7], "Số lượng"))
        self.btn_ngung.config(text="Dùng lại" if r[5] else "Ngừng dùng")

    def luu(self):
        k = self.v["key"].get()
        if not k:
            return
        try:
            sua_danh_muc(self.app.con, k, self.v["ma"].get(), self.v["ten"].get(), self.v["dvt"].get())
            ht = next((a for a, b in HINH_THUC.items() if b == self.cb_ht.get()), None)
            tt = next((a for a, b in TINH_THEO.items() if b == self.cb_tt.get()), None)
            dat_dac_tinh_danh_muc(self.app.con, k, ht, tt)
        except Exception as e:  # noqa: BLE001 (LoiDuLieu và mọi lỗi khác đều báo thân thiện)
            hien_loi(self, e); return
        self.app.trang_thai(f"Đã lưu danh mục {k}")
        self.app.sau_thay_doi_danh_muc()

    def them_con(self):
        k = self.cay.dong_chon()
        if not k:
            messagebox.showinfo("Chọn nút cha", "Chọn nút cha trong cây trước.", parent=self)
            return
        self.them(k)

    def them(self, cha):
        h = tk.Toplevel(self)
        h.title("Thêm danh mục" + (f" con của {cha}" if cha else " (nhóm gốc)"))
        h.transient(self.winfo_toplevel()); h.grab_set()
        v = {k: tk.StringVar() for k in ("ma", "ten", "dvt")}
        for i, (nhan, k) in enumerate([("STT hiển thị", "ma"), ("Tên *", "ten"), ("Đơn vị tính", "dvt")]):
            ttk.Label(h, text=nhan).grid(row=i, column=0, sticky="w", padx=10, pady=4)
            ttk.Entry(h, textvariable=v[k], width=36).grid(row=i, column=1, padx=10, pady=4)

        def ok():
            try:
                them_danh_muc(self.app.con, None, cha, v["ma"].get(), v["ten"].get(), v["dvt"].get())
            except Exception as e:  # noqa: BLE001 (LoiDuLieu và mọi lỗi khác đều báo thân thiện)
                hien_loi(h, e); return
            h.destroy()
            self.app.trang_thai(f"Đã thêm danh mục {v['ten'].get()}")
            self.app.sau_thay_doi_danh_muc()
        ttk.Button(h, text="Thêm", command=ok).grid(row=3, column=1, sticky="e", padx=10, pady=10)

    def ngung(self):
        k = self.v["key"].get()
        if not k:
            return
        dang = self.btn_ngung.cget("text") == "Ngừng dùng"
        if dang and not messagebox.askyesno("Ngừng dùng", f"Ngừng dùng '{k}' và toàn bộ danh mục con?\nSố liệu cũ vẫn giữ.", parent=self):
            return
        dat_ngung_dung_danh_muc(self.app.con, k, dang)
        self.app.sau_thay_doi_danh_muc()

    def doi_thu_tu(self, huong):
        k = self.v["key"].get()
        if not k:
            return
        try:
            if doi_thu_tu_danh_muc(self.app.con, k, huong):
                self.app.sau_thay_doi_danh_muc()
                if self.cay.tv.exists(k):
                    self.cay.tv.selection_set(k)
        except Exception as e:  # noqa: BLE001 (LoiDuLieu và mọi lỗi khác đều báo thân thiện)
            hien_loi(self, e)

    def chuyen(self):
        k = self.v["key"].get()
        if not k:
            return
        h = tk.Toplevel(self)
        h.title("Chuyển nút sang nhóm khác")
        h.transient(self.winfo_toplevel()); h.grab_set()
        ttk.Label(h, text=f"Chuyển “{self.v['ten'].get()}” (kèm con cháu) vào:").grid(
            row=0, column=0, padx=10, pady=(10, 4), sticky="w")
        ds = [("(nhóm gốc)", "")]
        for kk, ma, ten, la in self.app.con.execute(
                "SELECT key,ma_hien_thi,ten,la_la FROM danh_muc ORDER BY thu_tu,key"):
            ds.append((f"{ma} {ten}".strip(), kk))
        cb = ttk.Combobox(h, values=[a for a, _ in ds], width=60, state="readonly")
        cb.set("(nhóm gốc)")
        cb.grid(row=1, column=0, padx=10, pady=4)

        def ok():
            moi = dict(ds).get(cb.get(), "")
            try:
                chuyen_danh_muc(self.app.con, k, moi or None)
            except Exception as e:  # noqa: BLE001 (LoiDuLieu và mọi lỗi khác đều báo thân thiện)
                hien_loi(h, e); return
            h.destroy()
            self.app.sau_thay_doi_danh_muc()
        ttk.Button(h, text="Chuyển", command=ok).grid(row=2, column=0, sticky="e", padx=10, pady=10)

    def xoa(self):
        k = self.v["key"].get()
        if not k:
            return
        if not messagebox.askyesno("Xóa nút", f"Xóa “{self.v['ten'].get()}” và toàn bộ nút con?\n"
                                   "Chỉ xóa được khi chưa có số liệu nào (nếu đã dùng, hãy chọn Ngừng dùng).",
                                   parent=self):
            return
        try:
            n = xoa_danh_muc(self.app.con, k)
        except Exception as e:  # noqa: BLE001 (LoiDuLieu và mọi lỗi khác đều báo thân thiện)
            hien_loi(self, e); return
        self.app.trang_thai(f"Đã xóa {n} nút danh mục")
        self.app.sau_thay_doi_danh_muc()

    # ---------- Excel ----------
    def tai_mau(self, kem):
        p = chon_file_luu(self, "Danh_muc_hien_co.xlsx" if kem else "Mau_danh_muc.xlsx")
        if p:
            n = tao_mau_danh_muc(self.app.con, p, kem_du_lieu=kem)
            self.lb.config(text=f"Đã tạo: {p}" + (f" ({n} danh mục)" if kem else ""))

    def chon_file(self):
        p = chon_file_mo(self)
        if p:
            self.file = p
            self.btn_nhap.config(state="disabled")
            self.lb.config(text=f"Đã chọn: {p}\nBấm “Kiểm tra” để xem trước (chưa ghi gì).")

    def kiem_tra(self):
        if not self.file:
            self.chon_file()
            if not self.file:
                return
        try:
            kq = xem_truoc_danh_muc(self.app.con, self.file)
        except Exception as e:  # noqa: BLE001 (LoiDuLieu và mọi lỗi khác đều báo thân thiện)
            hien_loi(self, e); return
        dong = [f"Đọc {kq['tong']} dòng: mới {kq['moi']} · cập nhật {kq['cap_nhat']}"]
        dong += [f"  ✖ {m}" for m in kq["loi"][:8]]
        if len(kq["loi"]) > 8:
            dong.append(f"  … và {len(kq['loi']) - 8} lỗi nữa")
        cb = kq.get("canh_bao", [])
        dong += [f"  ⚠ {m}" for m in cb[:6]]
        if len(cb) > 6:
            dong.append(f"  … và {len(cb) - 6} cảnh báo nữa (không chặn việc nhập)")
        dong.append("Có lỗi thì không nhập dòng nào." if kq["loi"] else "✔ Hợp lệ, có thể nhập. (Danh mục không có trong file không bị xóa.)")
        self.lb.config(text="\n".join(dong))
        self.btn_nhap.config(state="disabled" if kq["loi"] else "normal")

    def nhap(self):
        try:
            kq = nhap_danh_muc_tu_excel(self.app.con, self.file)
        except Exception as e:  # noqa: BLE001 (LoiDuLieu và mọi lỗi khác đều báo thân thiện)
            hien_loi(self, e); return
        self.lb.config(text=f"Đã nhập: mới {kq['moi']}, cập nhật {kq['cap_nhat']}.")
        self.btn_nhap.config(state="disabled")
        self.app.sau_thay_doi_danh_muc()
