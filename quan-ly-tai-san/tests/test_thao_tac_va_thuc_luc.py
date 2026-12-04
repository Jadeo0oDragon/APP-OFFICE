# -*- coding: utf-8 -*-
import sys
from pathlib import Path

import pytest
from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from taisan.db import ket_noi  # noqa: E402
from taisan.danh_muc import (nap_danh_muc, nap_don_vi, LoiDuLieu, them_danh_muc, sua_danh_muc,  # noqa: E402
                             dat_ngung_dung_danh_muc, dat_ngung_dung_don_vi, luu_danh_sach_chon)
from taisan.nhap_lieu import them_ban_ghi  # noqa: E402
from taisan.dinh_muc import nap_can_cu, dat_gia_tri_can_cu, them_quy_tac, thu_quy_tac, ds_quy_tac  # noqa: E402
from taisan.bao_cao_thuc_luc import bao_cao_thuc_luc, xuat_thuc_luc  # noqa: E402


@pytest.fixture
def db():
    con = ket_noi()
    nap_danh_muc(con, [{"key": "G", "parent_key": "", "ten": "Nhóm"},
                       {"key": "S", "parent_key": "G", "ma_hien_thi": "1", "ten": "Súng", "don_vi_tinh": "Khẩu"}])
    nap_don_vi(con, [{"ma_don_vi": "U1", "ten": "Một", "cap": "xa"}, {"ma_don_vi": "U2", "ten": "Hai", "cap": "phong"}])
    nap_can_cu(con, [{"ma": "QS", "ten": "Số người"}])
    dat_gia_tri_can_cu(con, "QS", "U1", 100); dat_gia_tri_can_cu(con, "QS", "U2", 40)
    return con


def test_them_sua_ngung_dung_danh_muc(db):
    them_danh_muc(db, "X", "G", "2", "Xe", "Chiếc")
    assert db.execute("SELECT la_la, don_vi_tinh, thu_tu FROM danh_muc WHERE key='X'").fetchone()[:2] == (1, "Chiếc")
    for sai in (("X", "G", "", "Khác"), ("Y", "KHONG", "", "Y"), ("Z", "G", "", "xe"), ("X9", "G", "", "  ")):
        with pytest.raises(LoiDuLieu):
            them_danh_muc(db, *sai)
    them_ban_ghi(db, [{"ma_don_vi": "U1", "key_danh_muc": "S", "sl_quan_ly": 1, "sl_kiem_ke": 1}])
    with pytest.raises(LoiDuLieu):                         # S đã có bản ghi -> không thêm con được
        them_danh_muc(db, "S1", "S", "", "Con súng")
    them_danh_muc(db, "G2", "G", "3", "Nhóm con")           # cha G chưa có bản ghi
    them_danh_muc(db, "G2a", "G2", "3.1", "Lá G2a")
    assert db.execute("SELECT la_la FROM danh_muc WHERE key='G2'").fetchone()[0] == 0
    sua_danh_muc(db, "X", "2.0", "Xe cơ giới", "Cỗ")
    assert db.execute("SELECT ma_hien_thi, ten, don_vi_tinh FROM danh_muc WHERE key='X'").fetchone()[:] == ("2.0", "Xe cơ giới", "Cỗ")
    with pytest.raises(LoiDuLieu):
        sua_danh_muc(db, "X", "", "Súng")                  # trùng tên lá
    dat_ngung_dung_danh_muc(db, "G2")
    assert [r[0] for r in db.execute("SELECT ngung_dung FROM danh_muc WHERE key IN ('G2','G2a')")] == [1, 1]
    dat_ngung_dung_danh_muc(db, "G2", False)
    assert db.execute("SELECT ngung_dung FROM danh_muc WHERE key='G2a'").fetchone()[0] == 0


def test_ngung_dung_don_vi_khong_nhap_duoc_nua(db):
    dat_ngung_dung_don_vi(db, "U1")
    with pytest.raises(LoiDuLieu):
        them_ban_ghi(db, [{"ma_don_vi": "U1", "key_danh_muc": "S", "sl_quan_ly": 1, "sl_kiem_ke": 1}])
    dat_ngung_dung_don_vi(db, "U1", False)
    them_ban_ghi(db, [{"ma_don_vi": "U1", "key_danh_muc": "S", "sl_quan_ly": 1, "sl_kiem_ke": 1}])


def test_danh_sach_chon_rang_buoc_nhap(db):
    luu_danh_sach_chon(db, "nguon_goc", ["Mua sắm", " Mua  sắm ", "Viện trợ", ""])
    assert [r[0] for r in db.execute("SELECT gia_tri FROM danh_sach_chon ORDER BY gia_tri")] == ["Mua sắm", "Viện trợ"]
    b = {"ma_don_vi": "U1", "key_danh_muc": "S", "sl_quan_ly": 1, "sl_kiem_ke": 1}
    them_ban_ghi(db, [dict(b, nguon_goc="Viện trợ")])
    with pytest.raises(LoiDuLieu):
        them_ban_ghi(db, [dict(b, nguon_goc="Tự chế")])
    with pytest.raises(LoiDuLieu):
        luu_danh_sach_chon(db, "khac", ["a"])


def test_thu_quy_tac_khong_luu_va_ds_quy_tac(db):
    d = thu_quy_tac(db, "S", "he_so", {"he_so": 0.1, "can_cu": "QS"}, "gan", "U1", "2026-06-30")
    assert d == 10
    assert db.execute("SELECT COUNT(*) FROM dinh_muc_quy_tac").fetchone()[0] == 0
    with pytest.raises(LoiDuLieu):
        thu_quy_tac(db, "S", "cong_thuc", {"bieu_thuc": "__import__('os')"}, "gan", "U1", "2026-06-30")
    them_quy_tac(db, "S", "he_so", {"he_so": 0.1, "can_cu": "QS"}, "2026-01-01", "VB giả")
    r = ds_quy_tac(db, "2026-06-30")
    assert len(r) == 1 and r[0]["ten"] == "Súng" and r[0]["kieu"] == "he_so"


def test_bao_cao_thuc_luc_va_xuat(db, tmp_path):
    them_quy_tac(db, "S", "he_so", {"he_so": 0.1, "can_cu": "QS"}, "2026-01-01", "VB giả")
    b = lambda u, kk, tt: {"ma_don_vi": u, "key_danh_muc": "S", "sl_quan_ly": kk, "sl_kiem_ke": kk, "tinh_trang": tt}
    them_ban_ghi(db, [b("U1", 8, "Tốt"), b("U1", 5, "Hư hỏng"), b("U2", 3, None)])
    d = bao_cao_thuc_luc(db, "2026-06-30")
    assert d == [("1", "Súng", "Khẩu", 16, 14, 2, 8, 0, 5, 3)]      # định mức 10 + 4; đã cấp 8+5+3
    d = bao_cao_thuc_luc(db, "2026-06-30", "xa")
    assert d == [("1", "Súng", "Khẩu", 13, 10, 3, 8, 0, 5, 0)]
    p = tmp_path / "tl.xlsx"
    assert xuat_thuc_luc(db, p, "2026-06-30") == {"so_dong": 1}
    ws = load_workbook(p)["Thuc luc"]
    assert [c.value for c in ws[4]][:6] == ["1", "Súng", "Khẩu", 16, 14, 2]
