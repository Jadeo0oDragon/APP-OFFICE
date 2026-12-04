# -*- coding: utf-8 -*-
"""Cửa sổ chính. Chạy: python -m taisan  (hoặc: python chay_ung_dung.py [duong_dan_csdl])"""
import getpass
import json
import os
import shutil
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from ..db import ket_noi
from .chung import hien_loi
from .giao_dien import TabTongQuan, dung_kieu, thanh_tieu_de, thanh_trang_thai
from .tab_ban_ghi import TabBanGhi
from .tab_danh_muc import TabDanhMuc
from .tab_dinh_muc import TabDinhMuc
from .tab_don_vi import TabDonVi
from .tab_nhap_lieu import TabNhapLieu
from .tab_nhat_ky import TabNhatKy
from .tab_tro_giup import TabTroGiup
from .tab_tong_hop import TabTongHop
from .tab_xuat import TabXuat

THU_MUC = os.path.join(os.path.expanduser("~"), "TaiSan")
CAU_HINH = os.path.join(THU_MUC, "cau_hinh.json")


def doc_cau_hinh():
    try:
        with open(CAU_HINH, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def ghi_cau_hinh(d):
    os.makedirs(THU_MUC, exist_ok=True)
    with open(CAU_HINH, "w", encoding="utf-8") as f:
        json.dump(d, f)


class App(tk.Tk):
    def report_callback_exception(self, exc, val, tb):
        """Lỗi chưa được bắt trong thao tác giao diện: ghi nhật ký kỹ thuật, báo người dùng, ứng dụng VẪN chạy tiếp."""
        from .. import nhat_ky_loi
        nhat_ky_loi.ghi(val, tb, "thao tác giao diện")
        try:
            messagebox.showerror("Có lỗi bất ngờ", f"Thao tác chưa hoàn thành ({exc.__name__}).\nỨng dụng vẫn đang chạy, dữ liệu đã lưu trước đó không bị ảnh hưởng.\n\n"
                                 f"Chi tiết kỹ thuật (không chứa dữ liệu) đã ghi vào:\n{nhat_ky_loi.duong_dan() or '(không ghi được)'}", parent=self)
        except Exception:                               # noqa: BLE001
            pass

    def __init__(self, db_path):
        super().__init__()
        self.title("Quản lý theo dõi tài sản – chạy cục bộ, không kết nối mạng")
        self.geometry("1280x760")
        self.minsize(1100, 640)
        self.nguoi_dung = getpass.getuser()
        f = dung_kieu(self)
        self.var_tt = tk.StringVar()
        thanh_tieu_de(self, f)
        thanh_trang_thai(self, f)
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True)
        self.mo_csdl(db_path)
        self.nb.bind("<<NotebookTabChanged>>", self._doi_tab)

    def hien_thiet_lap(self, nut):
        """Menu Thiết lập (gộp từ menu Tệp cũ): hiện ngay dưới nút trên thanh tiêu đề."""
        m = tk.Menu(self, tearoff=0)
        m.add_command(label="Mở / tạo cơ sở dữ liệu khác…", command=self.chon_csdl)
        m.add_command(label="Sao lưu cơ sở dữ liệu…", command=self.sao_luu)
        m.add_command(label="Khôi phục từ bản sao lưu…", command=self.khoi_phuc)
        m.add_separator()
        m.add_command(label="Danh sách chọn (loại tài sản, nhóm tài sản, nguồn gốc)…", command=self.ds_chon)
        m.add_command(label="Đổi tên nhóm tài sản hàng loạt…", command=self.doi_ten_nhom)
        m.add_separator()
        m.add_command(label="Thoát", command=self.destroy)
        m.tk_popup(nut.winfo_rootx(), nut.winfo_rooty() + nut.winfo_height())

    # ---------- CSDL ----------
    def mo_csdl(self, path):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        if getattr(self, "con", None):
            self.con.close()
        self.db_path = os.path.abspath(path)
        self.con = ket_noi(self.db_path)
        from ..cau_hinh import nap_mac_dinh
        nap_mac_dinh(self.con)                       # CSDL mới: nạp danh sách loại tài sản và nhóm tài sản mặc định
        ghi_cau_hinh({**doc_cau_hinh(), "csdl": self.db_path})
        for t in self.nb.tabs():
            self.nb.forget(t)
        self.tabs = {}
        for ten, lop in [("Tổng quan", TabTongQuan), ("Nhập liệu", TabNhapLieu), ("Bản ghi", TabBanGhi), ("Danh mục", TabDanhMuc), ("Đơn vị", TabDonVi),
                         ("Định mức", TabDinhMuc), ("Tổng hợp", TabTongHop), ("Xuất báo cáo", TabXuat), ("Nhật ký", TabNhatKy), ("Trợ giúp", TabTroGiup)]:
            f = lop(self, self.nb)
            self.nb.add(f, text=f"  {ten}  ")
            self.tabs[ten] = f
        self.var_ten_csdl.set("Cơ sở dữ liệu: " + os.path.basename(self.db_path))
        self.trang_thai(f"Cơ sở dữ liệu: {self.db_path}")
        self.nb.select(0)

    def chon_csdl(self):
        p = filedialog.asksaveasfilename(parent=self, title="Chọn file CSDL có sẵn hoặc gõ tên để tạo mới", defaultextension=".db",
                                         confirmoverwrite=False, filetypes=[("CSDL tài sản", "*.db")])
        if p:
            self.mo_csdl(p)

    def sao_luu(self):
        import datetime as dt
        p = filedialog.asksaveasfilename(parent=self, defaultextension=".db",
                                         initialfile=f"taisan_{dt.date.today():%Y%m%d}.db", filetypes=[("CSDL tài sản", "*.db")])
        if not p:
            return
        try:
            sao = __import__("sqlite3").connect(p)
            with sao:
                self.con.backup(sao)           # an toàn cả khi đang dùng (WAL)
            sao.close()
            import datetime as dt
            c = doc_cau_hinh()
            c.setdefault("sao_luu", {})[self.db_path] = f"{dt.datetime.now():%H:%M %d/%m/%Y}"
            ghi_cau_hinh(c)
            self.tabs["Tổng quan"].lam_moi()
            self.trang_thai(f"Đã sao lưu: {p}")
        except Exception as e:                  # noqa: BLE001
            hien_loi(self, e)

    def khoi_phuc(self):
        """Khôi phục: ghi đè CSDL đang mở bằng một bản sao lưu; tự chép CSDL hiện tại ra thư mục cạnh file trước khi ghi đè."""
        from ..sao_luu import LoiSaoLuu, kiem_tra_file_sao_luu, khoi_phuc
        p = filedialog.askopenfilename(parent=self, title="Chọn file sao lưu cần khôi phục", filetypes=[("CSDL tài sản", "*.db"), ("Tất cả", "*.*")])
        if not p:
            return
        try:
            n = kiem_tra_file_sao_luu(p)
        except LoiSaoLuu as e:
            messagebox.showerror("Không khôi phục được", str(e), parent=self)
            return
        if os.path.abspath(p) == self.db_path:
            messagebox.showerror("Không khôi phục được", "File sao lưu trùng với CSDL đang mở. Hãy chọn file sao lưu khác.", parent=self)
            return
        if not messagebox.askyesno("Xác nhận khôi phục",
                                   f"Toàn bộ dữ liệu hiện tại sẽ được thay bằng nội dung file sao lưu ({n:,} bản ghi hiệu lực).".replace(",", ".") +
                                   "\n\nỨng dụng tự chép dữ liệu hiện tại sang file “truoc_khoi_phuc_…db” cùng thư mục để có thể quay lại.\n\nTiếp tục?",
                                   icon="warning", parent=self):
            return
        try:
            an_toan = khoi_phuc(self.con, p, os.path.dirname(self.db_path))
            self.mo_csdl(self.db_path)                 # mở lại: nâng cấp lược đồ nếu bản sao lưu cũ
            self.con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES('khoi_phuc',?)", (os.path.basename(p),))
            self.con.commit()
            self.tabs["Nhật ký"].lam_moi()
            self.trang_thai(f"Đã khôi phục từ {os.path.basename(p)}. Bản dữ liệu trước đó: {an_toan}")
        except Exception as e:                          # noqa: BLE001
            hien_loi(self, e)

    def ds_chon(self):
        from ..danh_muc import LoiDuLieu, luu_danh_sach_chon
        from .chung import ds_chon
        h = tk.Toplevel(self)
        h.title("Danh sách chọn")
        h.transient(self); h.grab_set()
        ttk.Label(h, justify="left", text="Mỗi dòng một giá trị, giữ đúng thứ tự (thứ tự Nhóm tài sản = thứ tự dòng trong báo cáo tổng hợp). "
                  "Để trống = gõ tự do.\nNhóm tài sản: ghi đầy đủ tên, không viết tắt (VD Thiết bị văn phòng).").grid(row=0, column=0, columnspan=3, padx=10, pady=6, sticky="w")
        o = {}
        for i, (k, n) in enumerate([("loai_tai_san", "Loại tài sản"), ("loai_tai_san2", "Nhóm tài sản"), ("nguon_goc", "Nguồn gốc")]):
            ttk.Label(h, text=n).grid(row=1, column=i)
            t = tk.Text(h, width=28, height=14)
            t.grid(row=2, column=i, padx=8, pady=4)
            t.insert("1.0", "\n".join(ds_chon(self.con, k)))
            o[k] = t

        def ok():
            try:
                for k, t in o.items():
                    luu_danh_sach_chon(self.con, k, t.get("1.0", "end").splitlines())
            except Exception as e:  # noqa: BLE001 (LoiDuLieu và mọi lỗi khác đều báo thân thiện)
                hien_loi(h, e)
                return
            h.destroy()
            self.tabs["Nhập liệu"].lam_moi()
            self.trang_thai("Đã lưu danh sách chọn")
        ttk.Button(h, text="Lưu", command=ok).grid(row=3, column=2, sticky="e", padx=10, pady=8)

    def doi_ten_nhom(self):
        """Hộp thoại: mỗi nhóm đang dùng -> chọn/gõ tên nhóm mới; bấm Áp dụng để đổi cho mọi bản ghi."""
        from .. import cau_hinh as ch
        dang = ch.nhom_dang_dung(self.con)
        if not dang:
            messagebox.showinfo("Đổi tên nhóm", "Chưa có bản ghi nào gán Nhóm tài sản.", parent=self)
            return
        moi_ds = [r[0] for r in self.con.execute("SELECT gia_tri FROM danh_sach_chon WHERE danh_sach='loai_tai_san2' ORDER BY rowid")]
        moi_ds += [x for x in ch.NHOM_MAC_DINH if x not in moi_ds]
        h = tk.Toplevel(self); h.title("Đổi tên nhóm tài sản hàng loạt"); h.transient(self); h.grab_set()
        ttk.Label(h, wraplength=620, justify="left", foreground="#666",
                  text="Cột trái: nhóm đang có trong bản ghi (kèm số bản ghi). Cột phải: tên nhóm mới (chọn hoặc gõ). "
                       "Để trống = giữ nguyên. Áp dụng cho cả bản ghi đã hủy; có ghi nhật ký. Nên sao lưu trước.").grid(
            row=0, column=0, columnspan=2, padx=10, pady=8, sticky="w")
        bien = []
        for i, (ten, n) in enumerate(dang, 1):
            ttk.Label(h, text=f"{ten}  ({n})").grid(row=i, column=0, sticky="w", padx=(10, 6), pady=2)
            v = tk.StringVar(value=ch.goi_y_nhom_moi(self.con, ten))
            ttk.Combobox(h, textvariable=v, values=moi_ds, width=44).grid(row=i, column=1, padx=(0, 10), pady=2)
            bien.append((ten, v))

        def ap_dung():
            ax = {c: v.get().strip() for c, v in bien if v.get().strip() and v.get().strip() != c}
            if not ax:
                h.destroy(); return
            if not messagebox.askyesno("Xác nhận", f"Đổi {len(ax)} nhóm cho mọi bản ghi liên quan?", parent=h):
                return
            try:
                n = ch.doi_ten_nhom_hang_loat(self.con, ax, self.nguoi_dung)
            except Exception as e:
                hien_loi(h, e); return
            h.destroy()
            self.sau_thay_doi_so_lieu()
            self.var_tt.set(f"Đã đổi tên nhóm cho {n} bản ghi")
        n = ttk.Frame(h); n.grid(row=len(dang) + 1, column=0, columnspan=2, pady=10)
        ttk.Button(n, text="Áp dụng", command=ap_dung).pack(side="left", padx=6)
        ttk.Button(n, text="Đóng", command=h.destroy).pack(side="left")

    # ---------- đồng bộ giữa các tab ----------
    def trang_thai(self, s):
        self.var_tt.set(s)

    def di_toi(self, ten):
        """Chuyển sang tab theo tên (dùng cho nút nhanh)."""
        for i, t in enumerate(self.nb.tabs()):
            if self.nb.tab(t, "text").strip() == ten:
                self.nb.select(i)
                return

    def lan_sao_luu(self):
        """Thời điểm sao lưu gần nhất của CSDL đang mở (chuỗi) hoặc None."""
        return doc_cau_hinh().get("sao_luu", {}).get(self.db_path)

    def _doi_tab(self, _e=None):
        i = self.nb.index(self.nb.select())
        ten = self.nb.tab(i, "text").strip()
        if ten == "Tổng quan":
            self.tabs[ten].lam_moi()
        elif ten in ("Bản ghi", "Nhật ký"):
            self.tabs[ten].lam_moi()
        elif ten == "Xuất báo cáo":
            self.tabs[ten].lam_moi_tuy_bien()        # danh mục/mẫu có thể vừa thay đổi

    def sau_thay_doi_so_lieu(self, tru=None):
        self.tabs["Tổng hợp"].lam_moi()
        self.tabs["Tổng quan"].lam_moi()

    def sau_thay_doi_danh_muc(self):
        for ten in ("Nhập liệu", "Bản ghi", "Danh mục", "Định mức"):
            self.tabs[ten].lam_moi()
        self.tabs["Tổng hợp"].lam_moi()
        self.tabs["Tổng quan"].lam_moi()

    def sau_thay_doi_don_vi(self):
        for ten in ("Nhập liệu", "Bản ghi", "Đơn vị", "Định mức"):
            self.tabs[ten].lam_moi()
        self.tabs["Tổng hợp"].lam_moi()
        self.tabs["Tổng quan"].lam_moi()


def tu_kiem_tra_goi():
    """Chạy bằng:  QuanLyTaiSan.exe --kiem-tra   -> ghi kiem_tra_goi.txt cạnh file chạy. Kiểm tra gói cài đặt đủ thành phần, không đụng dữ liệu thật."""
    dong, ok = [], True
    def thu(ten, f):
        nonlocal ok
        try:
            dong.append(f"[ĐẠT] {ten}: {f()}")
        except Exception as e:                          # noqa: BLE001
            ok = False
            dong.append(f"[LỖI] {ten}: {type(e).__name__}: {e}")
    from .. import NGAY_PHAT_HANH, __version__
    thu("Phiên bản", lambda: f"V{__version__} ({NGAY_PHAT_HANH})")
    thu("CSDL SQLite (bộ nhớ)", lambda: ket_noi(":memory:").execute("SELECT COUNT(*) FROM ban_ghi").fetchone()[0])
    thu("openpyxl", lambda: __import__("openpyxl").__version__)
    thu("xlsxwriter", lambda: __import__("xlsxwriter").__version__)
    def mang():
        if not getattr(sys, "frozen", False):
            return "bỏ qua (đang chạy từ mã nguồn, chỉ kiểm tra trên bản đóng gói)"
        import importlib.util as iu
        def co_mat(m):
            try:
                return iu.find_spec(m) is not None
            except ImportError:                         # thiếu cả gói cha (vd 'http') = không có trong gói: đúng ý muốn
                return False
        co = [m for m in ("ssl", "http.client", "requests", "urllib3", "ftplib", "smtplib") if co_mat(m)]
        if co:
            raise RuntimeError("gói còn chứa: " + ", ".join(co))
        return "không có ssl/http/requests/ftplib/smtplib"
    thu("Thư viện kết nối mạng (SSL, HTTP, FTP, SMTP)", mang)
    d = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
    dong.append("KẾT QUẢ: " + ("ĐẠT" if ok else "KHÔNG ĐẠT"))
    with open(os.path.join(d, "kiem_tra_goi.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(dong) + "\n")
    print("\n".join(dong))
    return 0 if ok else 1


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "--kiem-tra":
        sys.exit(tu_kiem_tra_goi())
    try:                                           # Windows: chữ nét, không bị nhoè khi màn hình có scale
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:                              # noqa: BLE001
        pass
    path = argv[0] if argv else doc_cau_hinh().get("csdl") or os.path.join(THU_MUC, "taisan.db")
    from .. import nhat_ky_loi
    nhat_ky_loi.cai_dat(THU_MUC)
    try:
        App(path).mainloop()
    except Exception as e:                             # noqa: BLE001  (lỗi khi khởi động / vòng lặp chính)
        nhat_ky_loi.ghi(e, nguon="nghiêm trọng")
        try:
            r = tk.Tk(); r.withdraw()
            messagebox.showerror("Ứng dụng gặp lỗi và phải đóng", f"{type(e).__name__}\nChi tiết kỹ thuật (không chứa dữ liệu) đã ghi vào:\n{nhat_ky_loi.duong_dan()}\n\n"
                                 "Dữ liệu đã lưu trước đó không bị ảnh hưởng. Hãy mở lại ứng dụng.")
        except Exception:                              # noqa: BLE001
            pass
        raise
