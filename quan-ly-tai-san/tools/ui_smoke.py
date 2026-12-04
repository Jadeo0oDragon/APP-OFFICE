# -*- coding: utf-8 -*-
"""Kiểm thử giao diện thật (không cần người bấm): dựng CSDL giả lập, mở từng tab, chụp ảnh.
Chạy: xvfb-run -a -s "-screen 0 1400x850x24" python tools/ui_smoke.py <thu_muc_anh>"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src")); sys.path.insert(0, str(RAIZ / "tools"))
import gen_dummy as g  # noqa: E402
from taisan.danh_muc import nap_danh_muc, nap_don_vi  # noqa: E402
from taisan.db import ket_noi  # noqa: E402
from taisan.dinh_muc import nap_can_cu, dat_gia_tri_can_cu, them_quy_tac  # noqa: E402
from taisan.nhap_excel import nhap_tu_excel  # noqa: E402
from taisan.ui import app as A  # noqa: E402

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
tmp = Path(tempfile.mkdtemp())
A.CAU_HINH = str(tmp / "cau_hinh.json"); A.THU_MUC = str(tmp)
db = tmp / "t.db"
g.main()
con = ket_noi(str(db))
nap_danh_muc(con, [dict(zip(["key", "parent_key", "ma_hien_thi", "ten", "la_la", "thu_tu", "don_vi_tinh"], r)) for r in g.tao_danh_muc()])
nap_don_vi(con, [dict(zip(["ma_don_vi", "ten", "cap", "thu_tu"], r)) for r in g.tao_don_vi()])
nhap_tu_excel(con, RAIZ / "data_dummy" / "dummy_input.xlsx")
nap_can_cu(con, [{"ma": "QUAN_SO", "ten": "Số người", "don_vi_tinh": "người"}])
for i in range(1, 103):
    dat_gia_tri_can_cu(con, "QUAN_SO", f"X{i:03d}", 20 + i % 40)
for i in range(1, 28):
    dat_gia_tri_can_cu(con, "QUAN_SO", f"P{i:03d}", 15 + i % 20)
la = [r[0] for r in con.execute("SELECT key FROM danh_muc WHERE la_la=1 ORDER BY thu_tu LIMIT 2")]
them_ban = them_quy_tac(con, la[0], "he_so", {"he_so": "0.1", "can_cu": "QUAN_SO"}, "2026-01-01", "VB giả lập 01", "len")
con.close()

from tkinter import messagebox as _mb  # noqa: E402
def _bao(*a, **k):
    print("HỘP THOẠI:", a[:2]); raise SystemExit(1)
for _n in ("showerror", "showwarning", "showinfo"):
    setattr(_mb, _n, _bao)
app = A.App(str(db))
from tkinter import font as _tkf  # noqa: E402
for _n in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont", "TkCaptionFont", "TkTooltipFont"):
    try:
        _tkf.nametofont(_n).configure(family="DejaVu Sans", size=9)    # font có đủ dấu tiếng Việt khi chụp ảnh dưới xvfb
    except Exception:
        pass
app.geometry("1500x900+0+0")
app.update()


def chup(ten):
    app.update_idletasks(); app.update()
    f = out / f"{ten}.png"
    subprocess.run(["import", "-window", "root", str(f)], check=True)
    print("shot", f.name)


def tab(ten):
    for i, t in enumerate(app.nb.tabs()):
        if app.nb.tab(t, "text").strip() == ten:
            app.nb.select(i); app.update(); return app.tabs[ten]


T = tab("Tổng quan"); chup("0_tong_quan")
T = tab("Nhập liệu")
T.cb_dv.set("X001 – Đơn vị xã giả 001"); T.cb_dm.set(T.cb_dm["values"][0]); T._chon_dm()
T.v["ten"].set("Máy vi tính Dell"); T.v["ma_ts"].set("MT-0001"); T.v["serial"].set("SN12345"); T.v["ql"].set("10")
T.cb_loai.set("Tài sản phục vụ công tác quản lý"); T.cb_loai2.set("Thiết bị văn phòng"); T.cb_ng.set("NGUON_A")
T.v["nhan_hieu"].set("Hãng giả")
T.v["nsd"].set("2018"); T.v["gia"].set("2.500.000"); T.v["gtcl"].set("1.000.000"); T.v["ghi_chu"].set("Phòng Kế hoạch")
T.luu(True)
T.v["ten"].set("Máy vi tính HP"); T.v["ql"].set("4")
T.luu(True)
T.v["ten"].set("Máy vi tính FPT"); T.v["ql"].set("2")
chup("1_nhap_lieu")
T = tab("Bản ghi")
T.tim.set("dell"); T.loc(); assert T.tong == 1, T.tong
from taisan.nhap_lieu import sua_ban_ghi  # noqa: E402
iid = T.bang.tv.get_children()[0]; T.bang.tv.selection_set(iid)
sua_ban_ghi(app.con, int(iid), {}, "Phân loại sau kiểm kê", chia_chat_luong={"Tốt": 6, "Hư hỏng": 3})
T.tim.set("máy vi tính"); T.hien_huy.set(True); T.loc()
chup("2_ban_ghi")
T.hien_huy.set(False); T.loc()
T.bang.tv.selection_set(T.bang.tv.get_children()[0])
import tkinter as _tk  # mở hộp thoại Sửa để chụp
_goc = _tk.Toplevel.wait_window
T.sua(); app.update()
for w in T.winfo_children():
    if isinstance(w, _tk.Toplevel):
        chup("2b_sua_ban_ghi"); w.destroy()
T = tab("Danh mục"); T.cay.tv.selection_set(T.cay.tv.get_children()[0]); chup("3_danh_muc")
# thao tác mới: thêm không khóa, đổi thứ tự, chuyển, xóa (trên nút tạm)
from taisan.danh_muc import them_danh_muc, chuyen_danh_muc, xoa_danh_muc, doi_thu_tu_danh_muc  # noqa: E402
them_danh_muc(app.con, None, None, "Z", "Nhóm tạm")
_goc = app.con.execute("SELECT key FROM danh_muc WHERE ten='Nhóm tạm'").fetchone()[0]
them_danh_muc(app.con, None, _goc, "1", "Lá tạm")
T.lam_moi(); T.cay.tv.selection_set(_goc); T._chon(); doi_thu_tu_danh_muc(app.con, _goc, -1); T.lam_moi()
xoa_danh_muc(app.con, _goc); T.lam_moi()
T = tab("Đơn vị"); chup("4_don_vi")
T = tab("Định mức"); chup("5_dinh_muc")
T = tab("Tổng hợp"); T.tinh()
import time
for _ in range(100):
    app.update(); time.sleep(0.05)
    if T.kq is not None: break
assert T.kq is not None, "Tổng hợp không chạy xong"
app.update(); print("VACH", len(T.bang._vach), [v.winfo_ismapped() for v in T.bang._vach][:6], [(v.winfo_x(), v.winfo_height()) for v in T.bang._vach][:3])
chup("6_tong_hop")
T.bang.hop_thoai_rong(); app.update()                    # hộp thoại độ rộng nhiều cột
for i in range(3, 8):
    T.bang._dat_rong(i, 120)
T.bang._luu_rong(); T.bang._ve_vach(); chup("6b_rong_cot")
for w in app.winfo_children():
    if w.winfo_class() == "Toplevel": w.destroy()
T = tab("Xuất báo cáo")
T.cs["nguyen_gia"].set(True)
chup("7_xuat")
# xuất thật cả 3 loại bằng cách gọi lõi trong luồng nền như UI
from taisan.ui.chung import chay_nen  # noqa: E402
import taisan.ui.tab_xuat as X  # noqa: E402
for i in range(4):
    T.nb.select(i)
    if i == 3:
        T.lam_moi_tuy_bien(); T.tb_lb.selection_set(0, 2); chup("7f_tuy_bien")
    X.chon_file_luu = lambda cha, ten, _i=i: str(tmp / f"x{_i}.xlsx")
    X.mo_thu_muc = lambda p: None
    T.xuat()
    for _ in range(600):
        app.update(); time.sleep(0.05)
        if str(T.btn["state"]) == "normal" and T.lb.cget("text").startswith("✔"): break
    assert (tmp / f"x{i}.xlsx").exists(), f"không tạo được báo cáo loại {i}: {T.lb.cget('text')}"
    print("xuat", i, (tmp / f"x{i}.xlsx").stat().st_size, "byte")
    T.lb.config(text="")
T.nb.select(0); chup("7b_xuat_xong")
def _dong_hop_thoai(w):
    for c in list(w.winfo_children()):
        if isinstance(c, _tk.Toplevel): c.destroy()
        else: _dong_hop_thoai(c)
_dong_hop_thoai(app); app.update()
T = tab("Tổng quan"); chup("0b_tong_quan_sau_nhap")
T = tab("Nhật ký"); chup("8_nhat_ky")
T = tab("Trợ giúp"); chup("9_tro_giup")
print("UI SMOKE OK")
app.destroy()
