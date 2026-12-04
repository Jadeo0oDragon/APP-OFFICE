# -*- coding: utf-8 -*-
"""Thành phần dùng chung: ô chọn có lọc khi gõ, bảng cuộn, chạy nền, hộp thoại lỗi."""
import json
import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from ..danh_muc import LoiDuLieu, bo_dau


def fmt_so(n):
    """Số nguyên/thực kiểu Việt Nam: 1.234.567 (dấu , thập phân)."""
    if n is None or n == "":
        return ""
    try:
        f = float(n)
    except (TypeError, ValueError):
        return str(n)
    if f == int(f):
        return f"{int(f):,}".replace(",", ".")
    return f"{f:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def doc_so(s, mac_dinh=None):
    """Đọc số người dùng gõ (chấp nhận 2.500.000 và 1,5). Rỗng -> mac_dinh. Sai -> ValueError."""
    s = str(s or "").strip().replace(" ", "")
    if s == "":
        return mac_dinh
    s = s.replace(".", "")
    return float(s.replace(",", ".")) if "," in s else int(s)


def hien_loi(cha, e, tieu_de="Chưa thực hiện được"):
    """Hiện lỗi thân thiện. LoiDuLieu: liệt kê từng dòng; lỗi khác: thông báo ngắn (không lộ dữ liệu)."""
    if isinstance(e, LoiDuLieu):
        dong = list(e.loi)
        thieu = len(dong) - 15
        txt = "\n".join(dong[:15]) + (f"\n… và {thieu} lỗi nữa" if thieu > 0 else "")
        messagebox.showerror(tieu_de, txt, parent=cha)
    else:
        from .. import nhat_ky_loi
        nhat_ky_loi.ghi(e, nguon="đã báo người dùng")
        ten = type(e).__name__
        if isinstance(e, PermissionError):
            nd = "Không đọc/ghi được file. Nếu file đang mở trong Excel hoặc phần mềm khác, hãy đóng lại (hoặc lưu file xong) rồi thử lại."
        elif ten in ("BadZipFile", "InvalidFileException") or isinstance(e, (KeyError,)) and "xl/" in str(e):
            nd = "File không phải Excel (.xlsx) hợp lệ hoặc đang bị hỏng. Hãy mở bằng Excel, lưu lại dạng .xlsx rồi chọn lại."
        elif isinstance(e, FileNotFoundError):
            nd = "Không tìm thấy file. File có thể đã bị đổi tên, di chuyển hoặc xóa."
        else:
            nd = f"{ten}: {e}"
        messagebox.showerror(tieu_de, nd, parent=cha)


class LocCombobox(ttk.Combobox):
    """Combobox chọn từ danh sách (nhãn -> giá trị), gõ để lọc không phân biệt dấu."""

    def __init__(self, master, **kw):
        kw.setdefault("state", "normal")
        super().__init__(master, **kw)
        self._muc = []            # [(nhãn, giá trị)]
        self._khoa = []           # nhãn đã bỏ dấu
        self.bind("<KeyRelease>", self._loc)
        self.bind("<FocusOut>", self._chot)
        self.bind("<Return>", self._chot)

    def dat_muc(self, muc, giu_chon=True):
        cu = self.gia_tri() if giu_chon else None
        self._muc = list(muc)
        self._khoa = [bo_dau(m[0]) for m in self._muc]
        self["values"] = [m[0] for m in self._muc]
        if cu is not None:
            self.chon(cu)
        elif not giu_chon:
            self.set("")

    def chon(self, gia_tri):
        for n, g in self._muc:
            if g == gia_tri:
                self.set(n)
                return True
        self.set("")
        return False

    def gia_tri(self):
        t = self.get().strip()
        for n, g in self._muc:
            if n == t:
                return g
        return None

    def _loc(self, ev):
        if ev.keysym in ("Up", "Down", "Left", "Right", "Return", "Tab", "Escape", "Shift_L", "Shift_R"):
            return
        tu = bo_dau(self.get()).split()          # nhiều từ, thứ tự bất kỳ: 'k59 sung' tìm 'Súng ngắn K59'
        self["values"] = [m[0] for m, kh in zip(self._muc, self._khoa) if all(x in kh for x in tu)] if tu \
            else [m[0] for m in self._muc]

    def _chot(self, _ev=None):
        if self.gia_tri() is not None or not self.get().strip():
            return
        tu = bo_dau(self.get()).split()
        kq = [m for m, kh in zip(self._muc, self._khoa) if all(x in kh for x in tu)]
        if len(kq) == 1:                         # chỉ còn đúng 1 kết quả thì tự chọn
            self.set(kq[0][0])


class BangCuon(ttk.Frame):
    """Bảng (Treeview) dạng table: đường kẻ cột, màu dòng so le, thanh cuộn, và nút tick chọn cột hiển thị.
    chon_cot='ten_bang': hiện nút “Cột hiển thị” và nhớ lựa chọn trong CSDL (khóa cot_hien.<ten_bang>)."""
    MAU_LE, MAU_KE = "#dce7f4", "#8794a8"

    def __init__(self, master, cot=(), rong=(), canh_phai=(), chieu_cao=12, chon_cot=None, **kw):
        super().__init__(master)
        self._khoa_cot, self._an, self._ten_cot, self._dem = chon_cot, set(), [], 0
        self._vach, self._mb, self._bien_cot = [], None, {}
        self._rong_mac_dinh, self._rong_luu = {}, {}
        h0 = 1 if chon_cot else 0
        if chon_cot:
            thanh = ttk.Frame(self)
            thanh.grid(row=0, column=0, columnspan=2, sticky="e", pady=(0, 2))
            self._mb = ttk.Menubutton(thanh, text="☰ Cột hiển thị")
            self._mb.pack(side="right")
            ttk.Button(thanh, text="↔ Độ rộng cột…", command=self.hop_thoai_rong).pack(side="right", padx=6)
        self.tv = ttk.Treeview(self, show=kw.pop("show", "headings"), height=chieu_cao, selectmode="browse", **kw)
        vs = ttk.Scrollbar(self, orient="vertical", command=self.tv.yview)
        hs = ttk.Scrollbar(self, orient="horizontal", command=self.tv.xview)
        self.tv.configure(yscrollcommand=vs.set, xscrollcommand=lambda a, b: (hs.set(a, b), self._ve_vach()))
        self.tv.grid(row=h0, column=0, sticky="nsew")
        vs.grid(row=h0, column=1, sticky="ns")
        hs.grid(row=h0 + 1, column=0, sticky="ew")
        self.rowconfigure(h0, weight=1)
        self.columnconfigure(0, weight=1)
        self.tv.tag_configure("le", background=self.MAU_LE)
        self.tv.tag_configure("huy", foreground="#b00020")
        self.tv.tag_configure("cha", font="TkHeadingFont")
        self.tv.tag_configure("tong", background="#e2efda")
        for sk in ("<Configure>", "<ButtonRelease-1>", "<B1-Motion>", "<MouseWheel>"):
            self.tv.bind(sk, lambda e: self.after_idle(self._ve_vach), add="+")
        self.dat_cot(cot, rong, canh_phai)

    # ---------- cột ----------
    def dat_cot(self, cot, rong=(), canh_phai=(), tu_dong=False):
        self._ten_cot = list(cot)
        self._doc_rong_luu()
        self.tv["columns"] = list(range(len(cot)))
        for i, ten in enumerate(cot):
            self.tv.heading(i, text=ten)
            w = rong[i] if i < len(rong) else 100
            self._rong_mac_dinh[ten] = w
            w = self._rong_luu.get(ten, w) if self._rong_luu else w
            self.tv.column(i, width=w, minwidth=40, stretch=False,
                           anchor="e" if i in canh_phai else "w")
        self._doc_cot_an()
        self._dung_menu()
        self._ap_dung_cot()

    def _csdl(self):
        return getattr(self.winfo_toplevel(), "con", None)

    def _doc_cot_an(self):
        self._an = set()
        con = self._csdl()
        if not self._khoa_cot or con is None:
            return
        try:
            from ..cau_hinh import lay
            self._an = set(json.loads(lay(con, "cot_hien." + self._khoa_cot) or "[]"))
        except Exception:                       # cấu hình hỏng thì hiện tất cả
            self._an = set()

    def _luu_cot_an(self):
        con = self._csdl()
        if self._khoa_cot and con is not None:
            try:
                from ..cau_hinh import dat
                dat(con, "cot_hien." + self._khoa_cot, json.dumps(sorted(self._an), ensure_ascii=False))
            except Exception:
                pass

    # ---------- độ rộng cột: chỉnh nhiều cột một lúc, nhớ theo tên cột ----------
    def _doc_rong_luu(self):
        con = self._csdl()
        self._rong_luu = {}
        if self._khoa_cot and con is not None:
            try:
                from ..cau_hinh import lay
                self._rong_luu = {k: int(v) for k, v in json.loads(lay(con, "cot_rong." + self._khoa_cot) or "{}").items()}
            except Exception:
                self._rong_luu = {}

    def _luu_rong(self):
        con = self._csdl()
        if self._khoa_cot and con is not None:
            try:
                from ..cau_hinh import dat
                dat(con, "cot_rong." + self._khoa_cot, json.dumps(self._rong_luu, ensure_ascii=False))
            except Exception:
                pass

    def _dat_rong(self, chi_so, w):
        w = max(40, min(int(w), 900))
        self.tv.column(chi_so, width=w)
        self._rong_luu[self._ten_cot[chi_so]] = w

    def _vua_noi_dung(self, i):
        """Độ rộng vừa chữ dài nhất trong 300 dòng đầu + tiêu đề."""
        from tkinter import font as tkfont
        f = tkfont.nametofont("TkDefaultFont")
        w = f.measure(self._ten_cot[i]) + 24
        for n, iid in enumerate(self._tat_ca_dong()):
            if n >= 300:
                break
            v = self.tv.item(iid, "values")
            if i < len(v):
                w = max(w, f.measure(str(v[i])) + 18)
        return w

    def _tat_ca_dong(self):
        ra, st = [], list(reversed(self.tv.get_children()))
        while st:
            x = st.pop()
            ra.append(x)
            st.extend(reversed(self.tv.get_children(x)))
        return ra

    def hop_thoai_rong(self):
        """Chọn nhiều cột (Ctrl/Shift + bấm) rồi đặt chung một độ rộng, hoặc 'Vừa nội dung' cho từng cột."""
        h = tk.Toplevel(self)
        h.title("Độ rộng cột")
        h.transient(self.winfo_toplevel())
        h.geometry("+%d+%d" % (self.winfo_rootx() + 60, self.winfo_rooty() + 40))
        ttk.Label(h, text="Chọn các cột (Ctrl/Shift + bấm; hoặc “Chọn tất cả”):").grid(row=0, column=0, columnspan=3, sticky="w", padx=10, pady=(10, 2))
        lb = tk.Listbox(h, selectmode="extended", height=16, width=44, exportselection=False)
        sb = ttk.Scrollbar(h, command=lb.yview)
        lb.configure(yscrollcommand=sb.set)
        lb.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=(10, 0))
        sb.grid(row=1, column=2, sticky="ns")
        hien = [i for i, t in enumerate(self._ten_cot) if t not in self._an]
        for i in hien:
            lb.insert("end", f"{self._ten_cot[i]}    ({int(self.tv.column(i, 'width'))} px)")
        rong = tk.StringVar(value="100")
        r = ttk.Frame(h)
        r.grid(row=2, column=0, columnspan=3, sticky="w", padx=10, pady=8)
        ttk.Label(r, text="Độ rộng (px):").pack(side="left")
        ttk.Entry(r, textvariable=rong, width=7).pack(side="left", padx=6)

        def chon():
            return [hien[k] for k in lb.curselection()]

        def dung(ham):
            ds = chon()
            if not ds:
                messagebox.showinfo("Độ rộng cột", "Chọn ít nhất một cột.", parent=h)
                return
            try:
                for i in ds:
                    ham(i)
            except ValueError:
                messagebox.showinfo("Độ rộng cột", "Độ rộng phải là số (px).", parent=h)
                return
            self._luu_rong()
            self.after_idle(self._ve_vach)
            for k, i in enumerate(hien):
                lb.delete(k)
                lb.insert(k, f"{self._ten_cot[i]}    ({int(self.tv.column(i, 'width'))} px)")
                if i in ds:
                    lb.selection_set(k)

        b = ttk.Frame(h)
        b.grid(row=3, column=0, columnspan=3, sticky="ew", padx=10, pady=(0, 10))
        for nhan, lenh in (("Chọn tất cả", lambda: lb.selection_set(0, "end")),
                           ("Đặt độ rộng", lambda: dung(lambda i: self._dat_rong(i, int(rong.get())))),
                           ("Vừa nội dung", lambda: dung(lambda i: self._dat_rong(i, self._vua_noi_dung(i)))),
                           ("Mặc định", lambda: dung(lambda i: (self._rong_luu.pop(self._ten_cot[i], None),
                                                                self.tv.column(i, width=self._rong_mac_dinh.get(self._ten_cot[i], 100))))),
                           ("Đóng", h.destroy)):
            ttk.Button(b, text=nhan, command=lenh).pack(side="left", padx=3)

    def _dung_menu(self):
        if self._mb is None:
            return
        m = tk.Menu(self._mb, tearoff=0)
        self._bien_cot = {}
        for i, ten in enumerate(self._ten_cot):
            bien = tk.BooleanVar(value=ten not in self._an)
            self._bien_cot[ten] = bien
            m.add_checkbutton(label=ten, variable=bien, command=self._doi_cot)
        m.add_separator()
        m.add_command(label="Hiện tất cả cột", command=self._hien_het)
        self._mb["menu"] = m

    def _hien_het(self):
        for b in self._bien_cot.values():
            b.set(True)
        self._doi_cot()

    def _doi_cot(self):
        an = {t for t, b in self._bien_cot.items() if not b.get()}
        if len(an) >= len(self._ten_cot):                       # luôn giữ ít nhất 1 cột
            an.discard(self._ten_cot[0])
            self._bien_cot[self._ten_cot[0]].set(True)
        self._an = an
        self._luu_cot_an()
        self._ap_dung_cot()

    def _ap_dung_cot(self):
        hien = [i for i, t in enumerate(self._ten_cot) if t not in self._an]
        self.tv["displaycolumns"] = hien if len(hien) < len(self._ten_cot) else "#all"
        self.after_idle(self._ve_vach)

    # ---------- đường kẻ cột (Treeview không có sẵn, vẽ bằng các vạch mảnh đặt chồng lên) ----------
    def _ve_vach(self):
        try:
            tv = self.tv
            hien = [i for i, t in enumerate(self._ten_cot) if t not in self._an]
            x, vi_tri = 0, []
            if "tree" in str(tv["show"]):
                x += int(tv.column("#0", "width"))
                vi_tri.append(x)
            for i in hien:
                x += int(tv.column(i, "width"))
                vi_tri.append(x)
            tong = max(x, 1)
            lech = int(tv.xview()[0] * tong)
            ds_dong = tv.get_children()
            bb = tv.bbox(ds_dong[0]) if ds_dong else None
            y0 = bb[1] if bb else 26
            while len(self._vach) < len(vi_tri):
                self._vach.append(tk.Frame(tv, width=1, bg=self.MAU_KE, cursor="arrow"))
            for k, vach in enumerate(self._vach):
                if k < len(vi_tri) and 0 < vi_tri[k] - lech < tv.winfo_width() - 2:
                    vach.place(x=vi_tri[k] - lech - 1, y=y0, relheight=1.0, height=-y0)
                else:
                    vach.place_forget()
        except tk.TclError:
            pass

    def xoa(self):
        self.tv.delete(*self.tv.get_children())
        self._dem = 0

    def them(self, gia_tri, iid=None, tags=(), cha="", mo=True, **kw):
        tags = tuple(t for t in tags if t)
        self._dem += 1                                           # màu so le theo thứ tự hiển thị (kể cả dòng con của cây)
        if self._dem % 2 == 0 and "tong" not in tags:
            tags += ("le",)
        return self.tv.insert(cha, "end", iid=iid, values=gia_tri, tags=tags, open=mo, **kw)

    def dong_chon(self):
        s = self.tv.selection()
        return s[0] if s else None


def chay_nen(widget, db_path, viec, xong, loi=None, tien_do=None):
    """Chạy viec(con, tien_do) ở luồng nền với kết nối SQLite RIÊNG, không treo giao diện.
    xong(kq) / loi(e) / tien_do(a, b) được gọi lại ở luồng giao diện."""
    from ..db import ket_noi
    q = queue.Queue()

    def lam():
        try:
            con = ket_noi(db_path)
            try:
                kq = viec(con, lambda a, b: q.put(("td", a, b)))
            finally:
                con.close()
            q.put(("ok", kq))
        except Exception as e:                               # noqa: BLE001
            q.put(("loi", e))

    def hoi():
        try:
            while True:
                m = q.get_nowait()
                if m[0] == "td":
                    if tien_do:
                        tien_do(m[1], m[2])
                elif m[0] == "ok":
                    xong(m[1])
                    return
                else:
                    (loi or (lambda e: hien_loi(widget, e)))(m[1])
                    return
        except queue.Empty:
            pass
        widget.after(80, hoi)

    threading.Thread(target=lam, daemon=True).start()
    widget.after(80, hoi)


def nhan_don_vi(con, ngung=False):
    """[(nhãn, mã)] đơn vị đang dùng, xã trước phòng sau."""
    dk = "" if ngung else "WHERE ngung_dung=0"
    return [(f"{m} – {t}", m) for m, t in con.execute(
        f"SELECT ma_don_vi, ten FROM don_vi {dk} ORDER BY (cap='phong'), thu_tu, ma_don_vi")]


def nhan_danh_muc(con, chi_la=True, ca_ngung=False):
    """[(nhãn, key)] danh mục. Nhãn = TÊN (không kèm khóa nội bộ). Tên lá luôn duy nhất;
    nút tổng trùng tên thì thêm tên nhóm cha trong ngoặc để phân biệt."""
    dk = []
    if chi_la:
        dk.append("la_la=1")
    if not ca_ngung:
        dk.append("ngung_dung=0")
    w = ("WHERE " + " AND ".join(dk)) if dk else ""
    ten_cua = dict(con.execute("SELECT key, ten FROM danh_muc"))
    rows = con.execute(f"SELECT key, ten, parent_key FROM danh_muc {w} ORDER BY thu_tu, key").fetchall()
    dem = {}
    for _, t, _ in rows:
        dem[t.casefold()] = dem.get(t.casefold(), 0) + 1
    return [(t if dem[t.casefold()] == 1 or not p else f"{t} ({ten_cua.get(p, '')})", k) for k, t, p in rows]


def ds_chon(con, danh_sach, de_nhap=False):
    """Danh sách chọn theo THỨ TỰ người dùng đã lưu (de_nhap giữ lại để tương thích các nơi gọi)."""
    return [r[0] for r in con.execute("SELECT gia_tri FROM danh_sach_chon WHERE danh_sach=? ORDER BY rowid", (danh_sach,))]


def chon_file_mo(cha, loai="xlsx"):
    from tkinter import filedialog
    return filedialog.askopenfilename(parent=cha, filetypes=[("Excel", "*.xlsx"), ("Tất cả", "*.*")])


def chon_file_luu(cha, ten_goi_y):
    from tkinter import filedialog
    return filedialog.asksaveasfilename(parent=cha, defaultextension=".xlsx", initialfile=ten_goi_y,
                                        filetypes=[("Excel", "*.xlsx")])


def mo_thu_muc(duong_dan):
    import os
    import subprocess
    import sys
    d = os.path.dirname(os.path.abspath(duong_dan))
    try:
        if sys.platform.startswith("win"):
            os.startfile(d)                                   # noqa: S606
        elif sys.platform == "darwin":
            subprocess.Popen(["open", d])
        else:
            subprocess.Popen(["xdg-open", d])
    except Exception:                                         # noqa: BLE001
        pass


class BoLoc(ttk.LabelFrame):
    """Bộ lọc dùng chung cho Tổng hợp/Xuất: phạm vi, khoảng ngày nhập, khoảng năm sử dụng."""

    def __init__(self, master, text="Phạm vi dữ liệu"):
        super().__init__(master, text=text, padding=6)
        self.pv = tk.StringVar(value="ca_hai")
        self.tu, self.den = tk.StringVar(), tk.StringVar()
        self.n1, self.n2 = tk.StringVar(), tk.StringVar()
        self.ds_dv, self.app = [], getattr(master, "app", None)
        for i, (t, v) in enumerate([("Cả tỉnh (xã + phòng)", "ca_hai"), ("Chỉ cấp xã", "xa"), ("Chỉ cấp phòng", "phong")]):
            ttk.Radiobutton(self, text=t, value=v, variable=self.pv).grid(row=0, column=i, sticky="w", padx=(0, 10))
        r = ttk.Frame(self)
        r.grid(row=1, column=0, columnspan=3, sticky="w", pady=(6, 0))
        for t, v, w in [("Ngày nhập từ", self.tu, 11), ("đến", self.den, 11), ("Năm sử dụng từ", self.n1, 6), ("đến", self.n2, 6)]:
            ttk.Label(r, text=t).pack(side="left", padx=(6, 2))
            ttk.Entry(r, textvariable=v, width=w).pack(side="left")
        self.lb_dv = ttk.Label(r, text="Đơn vị: tất cả")
        ttk.Button(r, text="Chọn đơn vị…", command=self.chon_don_vi).pack(side="left", padx=(14, 4))
        self.lb_dv.pack(side="left")

    def chon_don_vi(self):
        """Hộp thoại chọn nhiều đơn vị (tìm không dấu, Ctrl/Shift để chọn nhiều); để trống = tất cả."""
        con = self._con()
        if con is None:
            return
        rows = con.execute("SELECT ma_don_vi, ten FROM don_vi WHERE ngung_dung=0 ORDER BY cap, thu_tu, ma_don_vi").fetchall()
        h = tk.Toplevel(self)
        h.title("Chọn đơn vị"); h.transient(self.winfo_toplevel()); h.grab_set()
        q = tk.StringVar()
        ttk.Entry(h, textvariable=q, width=40).pack(fill="x", padx=8, pady=(8, 2))
        lb = tk.Listbox(h, selectmode="extended", width=50, height=18, exportselection=False)
        lb.pack(fill="both", expand=True, padx=8)
        chon = set(self.ds_dv)
        hien = []

        def ve(*_):
            nho = {hien[i] for i in lb.curselection()}
            chon.difference_update({m for m, _ in rows if m in nho or m in hien}); chon.update(nho)
            k = bo_dau(q.get()).lower().strip()
            hien[:] = [m for m, t in rows if not k or all(w in bo_dau(f"{m} {t}").lower() for w in k.split())]
            lb.delete(0, "end")
            ten = dict(rows)
            for i, m in enumerate(hien):
                lb.insert("end", f"{m} – {ten[m]}")
                if m in chon:
                    lb.selection_set(i)
        q.trace_add("write", ve)
        ve()
        n = ttk.Frame(h); n.pack(fill="x", padx=8, pady=8)

        def xong(tat_ca=False):
            if not tat_ca:
                nho = {hien[i] for i in lb.curselection()}
                chon.difference_update(set(hien)); chon.update(nho)
            self.ds_dv = [] if tat_ca else [m for m, _ in rows if m in chon]
            self.lb_dv["text"] = "Đơn vị: tất cả" if not self.ds_dv else f"Đơn vị: đã chọn {len(self.ds_dv)}"
            h.destroy()
        ttk.Button(n, text="Áp dụng", command=xong).pack(side="left")
        ttk.Button(n, text="Chọn tất cả (bỏ lọc)", command=lambda: xong(True)).pack(side="left", padx=6)
        ttk.Button(n, text="Hủy", command=h.destroy).pack(side="right")

    def _con(self):
        return getattr(self.winfo_toplevel(), "con", None)

    def lay(self):
        """-> (pham_vi, loc dict). Ném ValueError nếu năm không phải số."""
        loc = {}
        if self.tu.get().strip():
            loc["tu_ngay"] = self.tu.get().strip()
        if self.den.get().strip():
            loc["den_ngay"] = self.den.get().strip()
        if self.ds_dv:
            loc["ds_don_vi"] = list(self.ds_dv)
        a, b = self.n1.get().strip(), self.n2.get().strip()
        if a or b:
            try:
                loc["nam_su_dung"] = (int(a or 0), int(b or 9999))
            except ValueError:
                raise ValueError("Năm sử dụng phải là số (VD 2015)")
        return self.pv.get(), loc
