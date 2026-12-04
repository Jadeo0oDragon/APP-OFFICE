# -*- coding: utf-8 -*-
"""Tên tài sản, giá trị còn lại, SL kiểm kê mặc định = số lượng, và SỬA = hủy bản cũ + ghi bản mới."""
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from taisan.danh_muc import LoiDuLieu, nap_danh_muc, nap_don_vi  # noqa: E402
from taisan.db import ket_noi  # noqa: E402
from taisan.nhap_lieu import sua_ban_ghi, them_ban_ghi  # noqa: E402
from taisan.tong_hop import tong_hop  # noqa: E402
from taisan.bao_cao_chi_tiet import bao_cao_chi_tiet  # noqa: E402


@pytest.fixture
def db():
    con = ket_noi()
    nap_danh_muc(con, [dict(key="A", parent_key=None, ma_hien_thi="A", ten="Nhóm A", la_la=0, thu_tu=1),
                       dict(key="MT", parent_key="A", ma_hien_thi="1", ten="Máy vi tính", la_la=1, thu_tu=2, don_vi_tinh="Bộ")])
    nap_don_vi(con, [dict(ma_don_vi="U1", ten="Đơn vị 1", cap="xa", thu_tu=1)])
    return con


def bg(**k):
    return {"ma_don_vi": "U1", "key_danh_muc": "MT", "sl_quan_ly": 10, **k}


def test_kiem_ke_mac_dinh_bang_so_luong_va_ten_tai_san(db):
    them_ban_ghi(db, [bg(ten_tai_san="Máy vi tính Dell", nguyen_gia_don_vi=1000, gia_tri_kk_con_lai_don_vi=400),
                      bg(ten_tai_san="Máy vi tính HP", sl_quan_ly=5)])
    r = db.execute("SELECT ten_tai_san, sl_quan_ly, sl_kiem_ke, tinh_trang FROM ban_ghi ORDER BY id").fetchall()
    assert [tuple(x) for x in r] == [("Máy vi tính Dell", 10, 10, None), ("Máy vi tính HP", 5, 5, None)]
    cot, d = bao_cao_chi_tiet(db, ["ten_tai_san", "sl_quan_ly", "gia_tri_cl_kk", "nguyen_gia_chenh"])
    assert d[0] == ("Máy vi tính Dell", 10, 4000, 0)


def test_sua_tach_chat_luong_giu_tong_va_vet(db):
    them_ban_ghi(db, [bg(ten_tai_san="Dell", nguyen_gia_don_vi=1000)])
    moi = sua_ban_ghi(db, 1, {}, "Phân loại sau kiểm kê", chia_chat_luong={"Tốt": 6, "Hư hỏng": 3})
    assert len(moi) == 2
    t = tong_hop(db)[("MT", "U1")]
    assert (t["quan_ly"], t["kiem_ke"], t["TOT"], t["QN_HH"], t["CHUA_PL"]) == (10, 9, 6, 3, 0)
    cu = db.execute("SELECT huy, ly_do_huy FROM ban_ghi WHERE id=1").fetchone()
    assert cu["huy"] == 1 and "Phân loại" in cu["ly_do_huy"]
    assert [r[0] for r in db.execute("SELECT thay_the_cho FROM ban_ghi WHERE id>1")] == [1, 1]


def test_sua_thong_tin_va_bat_loi(db):
    them_ban_ghi(db, [bg(ten_tai_san="Dell", so_serial_bks="SN1")])
    sua_ban_ghi(db, 1, {"ten_tai_san": "Dell Latitude", "sl_kiem_ke": 8}, "Sửa tên, kiểm kê thiếu 2")
    t = tong_hop(db)[("MT", "U1")]
    assert (t["quan_ly"], t["kiem_ke"]) == (10, 8)
    with pytest.raises(LoiDuLieu):
        sua_ban_ghi(db, 1, {}, "bản cũ đã hủy")                  # không sửa lại bản đã bị thay
    with pytest.raises(LoiDuLieu):
        sua_ban_ghi(db, 2, {"sl_kiem_ke": -1}, "sai số")
    with pytest.raises(LoiDuLieu):
        sua_ban_ghi(db, 2, {}, "  ")
    assert db.execute("SELECT COUNT(*) FROM ban_ghi WHERE huy=0").fetchone()[0] == 1   # lỗi không ghi gì


def test_bay_chan_sua_truc_tiep_ten_va_serial(db):
    them_ban_ghi(db, [bg(ten_tai_san="Dell")])
    with pytest.raises(sqlite3.DatabaseError):
        db.execute("UPDATE ban_ghi SET ten_tai_san='X' WHERE id=1")
    with pytest.raises(sqlite3.DatabaseError):
        db.execute("DELETE FROM ban_ghi WHERE id=1")


def test_nang_cap_csdl_cu_them_cot(tmp_path):
    p = tmp_path / "cu.db"
    c = sqlite3.connect(p)
    c.executescript("""CREATE TABLE ban_ghi(id INTEGER PRIMARY KEY AUTOINCREMENT, ma_don_vi TEXT, key_danh_muc TEXT,
        ma_tai_san TEXT, so_serial_bks TEXT, loai_tai_san TEXT, loai_tai_san2 TEXT, nguon_goc TEXT, nam_san_xuat INT,
        nam_su_dung INT, sl_quan_ly INT, sl_kiem_ke INT, nguyen_gia_don_vi INT, tinh_trang TEXT, ghi_chu TEXT,
        ngay_nhap TEXT, nguoi_nhap TEXT DEFAULT '', huy INT DEFAULT 0, ly_do_huy TEXT, ngay_huy TEXT);""")
    c.close()
    con = ket_noi(str(p))
    cot = {r[1] for r in con.execute("PRAGMA table_info(ban_ghi)")}
    assert {"ten_tai_san", "gia_tri_kk_con_lai_don_vi", "thay_the_cho", "nhan_hieu", "hao_mon_luy_ke_don_vi"} <= cot
    assert {"hinh_thuc", "tinh_theo"} <= {r[1] for r in con.execute("PRAGMA table_info(danh_muc)")}


def test_nang_cap_tu_ban_4c_giu_du_lieu_va_them_cot_hinh_thuc(tmp_path):
    """CSDL ở bản 4c (chưa có nhãn hiệu, hao mòn lũy kế, hình thức/tính theo): nâng cấp không mất số liệu."""
    from taisan.db import SCHEMA_MAU, TG_SUA
    p = tmp_path / "b4c.db"
    c = sqlite3.connect(p)
    ban4c = SCHEMA_MAU.replace("{TG_SUA}", TG_SUA) \
        .replace("  hinh_thuc TEXT,                    -- NULL=thường | nha | dat | o_to | mo_to_xe_may (kế thừa từ nút cha)\n", "") \
        .replace("  tinh_theo TEXT                     -- NULL/so_luong | khoi_luong (kế thừa từ nút cha)\n", "") \
        .replace("don_vi_tinh TEXT,                  --", "don_vi_tinh TEXT                   --")
    ban4c = ban4c.replace("  nhan_hieu TEXT,                       -- mẫu 6A/7B/7C\n", "") \
        .replace("  hao_mon_luy_ke_don_vi INTEGER CHECK(hao_mon_luy_ke_don_vi IS NULL OR hao_mon_luy_ke_don_vi >= 0),\n", "") \
        .replace("thay_the_cho INTEGER,     --", "thay_the_cho INTEGER      --")
    ban4c = "\n".join(l for l in ban4c.splitlines()
                      if "NEW.nhan_hieu" not in l and "NEW.hao_mon_luy_ke_don_vi" not in l
                          and not any(c in l for c in ("bien_kiem_soat", "so_cho_ngoi", "dung_tich_xi_lanh", "cap_cong_trinh",
                                                       "so_tang", "dien_tich_san", "dia_chi", "dien_tich", "dien_tich_tru_so")))
    c.executescript(ban4c)
    assert "nhan_hieu" not in {r[1] for r in c.execute("PRAGMA table_info(ban_ghi)")}
    c.execute("INSERT INTO don_vi(ma_don_vi,ten,cap,thu_tu) VALUES('U1','a','xa',1)")
    c.execute("INSERT INTO danh_muc(key,parent_key,ma_hien_thi,ten,la_la,thu_tu) VALUES('A',NULL,'1','a',1,1)")
    c.execute("INSERT INTO ban_ghi(ma_don_vi,key_danh_muc,sl_quan_ly,sl_kiem_ke,gia_tri_kk_con_lai_don_vi,ngay_nhap) VALUES('U1','A',3,3,700,'2026-01-01')")
    c.commit(); c.close()
    con = ket_noi(str(p))
    r = con.execute("SELECT sl_quan_ly, gia_tri_kk_con_lai_don_vi, nhan_hieu, hao_mon_luy_ke_don_vi FROM ban_ghi").fetchone()
    assert tuple(r) == (3, 700, None, None)
    with pytest.raises(sqlite3.DatabaseError):                      # bẫy chỉ-thêm đã nâng lên bản có 2 cột mới
        con.execute("UPDATE ban_ghi SET hao_mon_luy_ke_don_vi=5")
    assert con.execute("SELECT COUNT(*) FROM cau_hinh").fetchone()[0] == 0


def test_nang_cap_tu_ban_4b_doi_ten_cot_gia_tri_con_lai(tmp_path):
    from taisan.db import SCHEMA_MAU, TG_SUA
    p = tmp_path / "b4b.db"
    c = sqlite3.connect(p)
    ban4b = SCHEMA_MAU.replace("{TG_SUA}", TG_SUA.replace("gia_tri_kk_con_lai_don_vi", "gia_tri_con_lai_don_vi")) \
        .replace("gia_tri_kk_con_lai_don_vi", "gia_tri_con_lai_don_vi")
    c.executescript(ban4b)
    c.execute("INSERT INTO don_vi(ma_don_vi,ten,cap,thu_tu) VALUES('U1','a','xa',1)")
    c.execute("INSERT INTO danh_muc(key,parent_key,ma_hien_thi,ten,la_la,thu_tu) VALUES('A',NULL,'1','a',1,1)")
    c.execute("INSERT INTO ban_ghi(ma_don_vi,key_danh_muc,sl_quan_ly,sl_kiem_ke,gia_tri_con_lai_don_vi,ngay_nhap) VALUES('U1','A',1,1,700,'2026-01-01')")
    c.commit(); c.close()
    con = ket_noi(str(p))
    assert con.execute("SELECT gia_tri_kk_con_lai_don_vi FROM ban_ghi").fetchone()[0] == 700
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("UPDATE ban_ghi SET gia_tri_kk_con_lai_don_vi=1")
