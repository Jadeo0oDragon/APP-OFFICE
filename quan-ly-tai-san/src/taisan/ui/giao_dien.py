# -*- coding: utf-8 -*-
"""Giao diện chung (phong cách A1 – xanh đậm chuyên nghiệp): bảng màu, kiểu ttk, thanh tiêu đề và tab Tổng quan.
Chỉ dùng tkinter/ttk có sẵn của Python, không thêm thư viện."""
import os
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from .chung import fmt_so

# ---------- bảng màu A1 ----------
M = dict(nen="#EEF2F7", dau="#12355B", dau_chu="#FFFFFF", nhan="#2E86DE", nhan2="#1B5FA8", the="#FFFFFF", vien="#CFD8E3",
         chu="#1F2937", chu_phu="#64748B", le="#EAF1FA", chon="#CFE3F8", tab_nen="#DDE5EF", ok="#2E9E5B",
         canh_bao="#E08A00", loi="#C0392B", thanh_nho="#0E2A47")


def ten_font(root):
    co = set(tkfont.families(root))
    return next((f for f in ("Segoe UI", "Calibri", "Arial", "DejaVu Sans", "Liberation Sans") if f in co), "TkDefaultFont")


def dung_kieu(root):
    """Áp kiểu A1 cho toàn bộ widget ttk. Trả về tên font đang dùng."""
    f = ten_font(root)
    for n in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont", "TkCaptionFont", "TkTooltipFont"):
        try:
            tkfont.nametofont(n).configure(family=f, size=10)
        except tk.TclError:
            pass
    tkfont.nametofont("TkHeadingFont").configure(weight="bold")
    s = ttk.Style(root)
    s.theme_use("clam")
    root.configure(background=M["nen"])
    s.configure(".", background=M["nen"], foreground=M["chu"], font=(f, 10), bordercolor=M["vien"], lightcolor=M["the"], darkcolor=M["the"],
                troughcolor=M["nen"], focuscolor=M["nhan"])
    s.configure("TFrame", background=M["nen"])
    s.configure("The.TFrame", background=M["the"])
    s.configure("TLabel", background=M["nen"], foreground=M["chu"])
    s.configure("The.TLabel", background=M["the"])
    s.configure("Phu.TLabel", foreground=M["chu_phu"])
    s.configure("Tieu.TLabel", font=(f, 15, "bold"), foreground=M["dau"])
    s.configure("TLabelframe", background=M["nen"], bordercolor=M["vien"], relief="solid", borderwidth=1)
    s.configure("TLabelframe.Label", background=M["nen"], foreground=M["nhan2"], font=(f, 10, "bold"))
    s.configure("TNotebook", background=M["tab_nen"], borderwidth=0, tabmargins=(10, 8, 0, 0))
    s.configure("TNotebook.Tab", background=M["tab_nen"], foreground=M["chu_phu"], padding=(14, 7), font=(f, 10, "bold"), borderwidth=0)
    s.map("TNotebook.Tab", background=[("selected", M["nen"])], foreground=[("selected", M["nhan2"])])
    s.configure("TEntry", fieldbackground=M["the"], padding=4, bordercolor=M["vien"])
    s.configure("TCombobox", fieldbackground=M["the"], padding=4, arrowsize=14, bordercolor=M["vien"])
    s.map("TCombobox", fieldbackground=[("readonly", M["the"])])
    s.configure("TSpinbox", fieldbackground=M["the"], padding=4)
    s.configure("TButton", background=M["the"], foreground=M["chu"], padding=(12, 5), bordercolor=M["vien"], relief="flat")
    s.map("TButton", background=[("active", M["chon"]), ("disabled", M["nen"])], foreground=[("disabled", M["chu_phu"])])
    s.configure("Chinh.TButton", background=M["nhan"], foreground="#FFFFFF", bordercolor=M["nhan"], font=(f, 10, "bold"))
    s.map("Chinh.TButton", background=[("active", M["nhan2"]), ("disabled", M["vien"])])
    s.configure("TCheckbutton", background=M["nen"])
    s.configure("TRadiobutton", background=M["nen"])
    s.configure("Treeview", background=M["the"], fieldbackground=M["the"], rowheight=26, bordercolor=M["vien"], borderwidth=1)
    s.configure("Treeview.Heading", background=M["dau"], foreground=M["dau_chu"], font=(f, 10, "bold"), padding=(8, 6), relief="flat")
    s.map("Treeview.Heading", background=[("active", M["nhan2"])])
    s.map("Treeview", background=[("selected", M["chon"])], foreground=[("selected", M["chu"])])
    s.configure("TMenubutton", background=M["the"], padding=(10, 5), bordercolor=M["vien"])
    for h in ("Vertical", "Horizontal"):
        s.configure(f"{h}.TScrollbar", background=M["vien"], troughcolor=M["nen"], bordercolor=M["nen"], arrowcolor=M["chu_phu"])
    s.configure("Horizontal.TProgressbar", background=M["nhan"], troughcolor=M["vien"])
    return f


def thanh_tieu_de(app, f):
    """Thanh tiêu đề xanh đậm: tên ứng dụng, tên CSDL, các nút nhanh."""
    dau = tk.Frame(app, bg=M["dau"], height=54)
    dau.pack(fill="x", side="top")
    dau.pack_propagate(False)
    tk.Label(dau, text="▣", bg=M["dau"], fg=M["dau_chu"], font=(f, 20)).pack(side="left", padx=(16, 6))
    tk.Label(dau, text="QUẢN LÝ THEO DÕI TÀI SẢN", bg=M["dau"], fg=M["dau_chu"], font=(f, 13, "bold")).pack(side="left")
    app.var_ten_csdl = tk.StringVar()
    tk.Label(dau, textvariable=app.var_ten_csdl, bg=M["dau"], fg="#B9CCE3", font=(f, 10)).pack(side="left", padx=14)
    for nhan, lenh in (("? Trợ giúp", lambda: app.di_toi("Trợ giúp")), ("⚙ Thiết lập ▾", None), ("⟳ Sao lưu", app.sao_luu)):
        b = tk.Button(dau, text=nhan, command=lenh, bg=M["thanh_nho"], fg="#FFFFFF", activebackground=M["nhan"], activeforeground="#FFFFFF",
                      relief="flat", bd=0, font=(f, 10), padx=12, pady=5, cursor="hand2")
        if lenh is None:
            b.config(command=lambda b=b: app.hien_thiet_lap(b))
        b.pack(side="right", padx=(0, 8))
    return dau


def thanh_trang_thai(app, f):
    tk.Label(app, textvariable=app.var_tt, bg=M["thanh_nho"], fg="#FFFFFF", anchor="w", font=(f, 9), padx=10, pady=4).pack(fill="x", side="bottom")


class TabTongQuan(ttk.Frame):
    """Màn hình đầu: 4 thẻ số liệu, cảnh báo cần xử lý, thao tác nhanh. Chỉ đọc CSDL, không ghi gì."""

    def __init__(self, app, parent):
        super().__init__(parent, padding=16)
        self.app = app
        f = ten_font(self)
        self.f = f
        ttk.Label(self, text="Tổng quan dữ liệu", style="Tieu.TLabel").pack(anchor="w")
        self.lb_gio = ttk.Label(self, style="Phu.TLabel")
        self.lb_gio.pack(anchor="w", pady=(0, 12))
        self.hang = ttk.Frame(self)
        self.hang.pack(fill="x")
        self.the = []
        for i in range(4):
            self.hang.columnconfigure(i, weight=1, uniform="the")
            fr = tk.Frame(self.hang, bg=M["the"], highlightthickness=1, highlightbackground=M["vien"])
            fr.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 10, 0))
            vach = tk.Frame(fr, width=6)
            vach.pack(side="left", fill="y")
            nd = tk.Frame(fr, bg=M["the"])
            nd.pack(side="left", padx=14, pady=12)
            so = tk.Label(nd, bg=M["the"], font=(f, 24, "bold"))
            so.pack(anchor="w")
            nhan = tk.Label(nd, bg=M["the"], fg=M["chu_phu"], font=(f, 10))
            nhan.pack(anchor="w")
            self.the.append((vach, so, nhan))
        duoi = ttk.Frame(self)
        duoi.pack(fill="both", expand=True, pady=(14, 0))
        duoi.columnconfigure(0, weight=3, uniform="c")
        duoi.columnconfigure(1, weight=2, uniform="c")
        duoi.rowconfigure(0, weight=1)
        self.kh_canh_bao = ttk.LabelFrame(duoi, text=" Cảnh báo cần xử lý ", padding=10)
        self.kh_canh_bao.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        nhanh = ttk.LabelFrame(duoi, text=" Thao tác nhanh ", padding=10)
        nhanh.grid(row=0, column=1, sticky="nsew")
        for nhan, tab, chinh in (("＋  Nhập tài sản mới", "Nhập liệu", True), ("⬇  Nhập hàng loạt từ file Excel", "Nhập liệu", False),
                                 ("☰  Xem / sửa bản ghi", "Bản ghi", False), ("Σ  Tổng hợp số liệu", "Tổng hợp", False),
                                 ("▤  Xuất báo cáo", "Xuất báo cáo", False)):
            ttk.Button(nhanh, text=nhan, style="Chinh.TButton" if chinh else "TButton",
                       command=lambda t=tab: app.di_toi(t)).pack(fill="x", pady=3)
        self.lam_moi()

    def _dem(self, sql, *a):
        return self.app.con.execute(sql, a).fetchone()[0] or 0

    def lam_moi(self):
        import datetime as dt
        c = self._dem
        n_bg = c("SELECT COUNT(*) FROM ban_ghi WHERE huy=0")
        n_xa = c("SELECT COUNT(*) FROM don_vi WHERE ngung_dung=0 AND cap='xa'")
        n_ph = c("SELECT COUNT(*) FROM don_vi WHERE ngung_dung=0 AND cap='phong'")
        n_dm = c("SELECT COUNT(*) FROM danh_muc WHERE la_la=1 AND ngung_dung=0")
        thieu_loai = c("SELECT COUNT(*) FROM ban_ghi WHERE huy=0 AND IFNULL(loai_tai_san,'')=''")
        thieu_nhom = c("SELECT COUNT(*) FROM ban_ghi WHERE huy=0 AND IFNULL(loai_tai_san2,'')=''")
        lech = c("SELECT COUNT(*) FROM ban_ghi WHERE huy=0 AND sl_kiem_ke<>sl_quan_ly")
        cb = []                                           # (mức, nội dung, tab cần đến)
        if thieu_loai:
            cb.append(("canh_bao", f"{fmt_so(thieu_loai)} bản ghi chưa chọn Loại tài sản", "Bản ghi"))
        if thieu_nhom:
            cb.append(("canh_bao", f"{fmt_so(thieu_nhom)} bản ghi chưa gán Nhóm tài sản – không có dòng nhóm trong báo cáo tổng hợp", "Bản ghi"))
        if lech:
            cb.append(("thong_tin", f"{fmt_so(lech)} bản ghi có SL kiểm kê khác SL quản lý (đang có chênh lệch)", "Tổng hợp"))
        if n_bg == 0:
            cb.append(("thong_tin", "Chưa có bản ghi nào. Bắt đầu từ tab Nhập liệu (nhập tay hoặc nhập từ Excel).", "Nhập liệu"))
        sl = self.app.lan_sao_luu()
        cb.append(("ok", f"Sao lưu gần nhất: {sl}", None) if sl else ("canh_bao", "Chưa sao lưu CSDL này lần nào – nên sao lưu định kỳ", None))
        so_cb = sum(1 for m, _, _ in cb if m == "canh_bao")
        for (vach, so, nhan), (v, t, mau) in zip(self.the, [
                (fmt_so(n_bg), "Bản ghi hiệu lực", M["nhan"]), (fmt_so(n_xa + n_ph), f"Đơn vị ({fmt_so(n_xa)} xã, {fmt_so(n_ph)} phòng)", M["ok"]),
                (fmt_so(n_dm), "Danh mục tài sản (cấp lá)", M["nhan2"]), (fmt_so(so_cb), "Cảnh báo cần xử lý", M["canh_bao"] if so_cb else M["ok"])]):
            vach.config(bg=mau)
            so.config(text=v, fg=mau)
            nhan.config(text=t)
        for w in self.kh_canh_bao.winfo_children():
            w.destroy()
        mau_ky = {"canh_bao": (M["canh_bao"], "●"), "thong_tin": (M["nhan"], "●"), "ok": (M["ok"], "✔")}
        for muc, nd, tab in cb:
            r = ttk.Frame(self.kh_canh_bao)
            r.pack(fill="x", pady=3)
            tk.Label(r, text=mau_ky[muc][1], fg=mau_ky[muc][0], bg=M["nen"], font=(self.f, 12)).pack(side="left")
            ttk.Label(r, text=nd).pack(side="left", padx=8)
            if tab:
                ttk.Button(r, text="Xem", width=6, command=lambda t=tab: self.app.di_toi(t)).pack(side="right")
        self.lb_gio.config(text=f"Cập nhật lúc {dt.datetime.now():%H:%M %d/%m/%Y} · CSDL: {os.path.basename(self.app.db_path)}")
