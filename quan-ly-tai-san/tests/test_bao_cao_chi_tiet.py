# -*- coding: utf-8 -*-
"""Báo cáo chi tiết nhóm: cột theo thứ tự ưu tiên, số liệu khớp tính tay."""
import sys
from pathlib import Path

import pytest
from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from taisan.db import ket_noi  # noqa: E402
from taisan.danh_muc import nap_danh_muc, nap_don_vi  # noqa: E402
from taisan.nhap_lieu import them_ban_ghi, huy_ban_ghi  # noqa: E402
from taisan.tong_hop import tong_hop  # noqa: E402
from taisan.bao_cao_chi_tiet import bao_cao_chi_tiet, xuat_chi_tiet, MAC_DINH  # noqa: E402


@pytest.fixture
def db():
    con = ket_noi()
    nap_danh_muc(con, [
        {"key": "G", "parent_key": "", "ma_hien_thi": "A", "ten": "Nhóm", "thu_tu": 1},
        {"key": "S", "parent_key": "G", "ma_hien_thi": "1", "ten": "Súng", "thu_tu": 2, "don_vi_tinh": "Khẩu"},
        {"key": "X", "parent_key": "G", "ma_hien_thi": "2", "ten": "Xe", "thu_tu": 3, "don_vi_tinh": "Chiếc"}])
    nap_don_vi(con, [{"ma_don_vi": "U1", "ten": "Một", "cap": "xa", "thu_tu": 1},
                     {"ma_don_vi": "U2", "ten": "Hai", "cap": "phong", "thu_tu": 2}])
    def b(u, k, ql, kk, gia, tt, nsd, ng, ngay="2026-02-01"):
        return {"ma_don_vi": u, "key_danh_muc": k, "sl_quan_ly": ql, "sl_kiem_ke": kk,
                "nguyen_gia_don_vi": gia, "tinh_trang": tt, "nam_su_dung": nsd,
                "nguon_goc": ng, "ngay_nhap": ngay}
    them_ban_ghi(con, [
        b("U1", "S", 5, 4, 100, "Tốt", 2020, "Mua sắm"),
        b("U1", "S", 2, 2, 100, "Tốt", 2020, "Mua sắm"),          # cộng dồn với dòng trên
        b("U1", "S", 0, 1, 100, "Hư hỏng", 2020, "Mua sắm"),
        b("U2", "S", 3, 3, 200, None, None, None, "2026-08-01"),
        b("U1", "X", 1, 1, 1000, "Trung bình", 2018, "Viện trợ")])
    return con


def test_thu_tu_cot_va_nhom_dung_so(db):
    cot, dong = bao_cao_chi_tiet(db)
    assert cot == MAC_DINH
    # cột: danh_muc, nam_su_dung, nguon_goc, don_vi, don_vi_tinh, SLQL, SLKK, NG_QL, tinh_trang
    assert dong == [
        ("1 Súng", 2020, "Mua sắm", "U1 – Một", "Khẩu", 7, 6, 700, "Tốt"),
        ("1 Súng", 2020, "Mua sắm", "U1 – Một", "Khẩu", 0, 1, 0, "Hư hỏng"),
        ("1 Súng", "(chưa nhập)", "(chưa nhập)", "U2 – Hai", "Khẩu", 3, 3, 600, "(chưa nhập)"),
        ("2 Xe", 2018, "Viện trợ", "U1 – Một", "Chiếc", 1, 1, 1000, "Trung bình")]


def test_doi_thu_tu_uu_tien_doi_cach_nhom(db):
    cot, dong = bao_cao_chi_tiet(db, ["don_vi", "danh_muc", "sl_kiem_ke", "chenh_lech"])
    assert dong == [("U1 – Một", "1 Súng", 7, 0), ("U1 – Một", "2 Xe", 1, 0),
                    ("U2 – Hai", "1 Súng", 3, 0)]


def test_tong_so_do_khop_bo_tong_hop(db):
    _, dong = bao_cao_chi_tiet(db, ["danh_muc", "sl_quan_ly", "sl_kiem_ke", "nguyen_gia_kk"])
    th = tong_hop(db)
    for i, k in enumerate(("S", "X")):
        tg = [d for d in dong if d[0].endswith(("Súng", "Xe")) and d[0].split()[1] == db.execute(
            "SELECT ten FROM danh_muc WHERE key=?", (k,)).fetchone()[0]]
        assert sum(d[1] for d in tg) == sum(v["quan_ly"] for (kk, _), v in th.items() if kk == k)
        assert sum(d[2] for d in tg) == sum(v["kiem_ke"] for (kk, _), v in th.items() if kk == k)
        assert sum(d[3] for d in tg) == sum(v["nguyen_gia"] for (kk, _), v in th.items() if kk == k)


def test_loc_pham_vi_ngay_nam_danh_muc_va_huy(db):
    assert [d[3] for d in bao_cao_chi_tiet(db, pham_vi="phong")[1]] == ["U2 – Hai"]
    assert len(bao_cao_chi_tiet(db, den_ngay="2026-03-01")[1]) == 3        # bỏ dòng ngày 2026-08
    assert len(bao_cao_chi_tiet(db, nam_su_dung=(2019, 2021))[1]) == 2
    assert {d[0] for d in bao_cao_chi_tiet(db, loc_danh_muc=["G"])[1]} == {"1 Súng", "2 Xe"}
    assert {d[0] for d in bao_cao_chi_tiet(db, loc_danh_muc=["X"])[1]} == {"2 Xe"}
    huy_ban_ghi(db, 5, "nhập nhầm")
    assert {d[0] for d in bao_cao_chi_tiet(db)[1]} == {"1 Súng"}


def test_cot_sai_bi_tu_choi(db):
    for sai in (["sl_kiem_ke"], ["danh_muc", "danh_muc"], ["abc", "danh_muc"]):
        with pytest.raises(ValueError):
            bao_cao_chi_tiet(db, sai)


def test_xuat_excel_co_tong_phu_va_tong_cong(db, tmp_path):
    p = tmp_path / "ct.xlsx"
    st = xuat_chi_tiet(db, p)
    assert st["so_dong"] == 4 and st["tong"] == {"sl_quan_ly": 11, "sl_kiem_ke": 11, "nguyen_gia_ql": 2300}
    rows = list(load_workbook(p, read_only=True)["Chi tiet"].iter_rows(min_row=3, values_only=True))
    assert [c for c in rows[0]] == ["Danh mục", "Năm sử dụng", "Nguồn gốc", "Đơn vị", "Đơn vị tính",
                                    "SL quản lý", "SL kiểm kê", "Nguyên giá quản lý", "Tình trạng"]
    nhan = [r[0] for r in rows[1:]]
    assert nhan == ["1 Súng"] * 3 + ["Cộng 1 Súng", "2 Xe", "Cộng 2 Xe", "TỔNG CỘNG"]
    assert rows[4][5:8] == (10, 10, 1300) and rows[-1][5:8] == (11, 11, 2300)


def test_xuat_tu_tach_sheet_khi_qua_gioi_han(db, tmp_path):
    st = xuat_chi_tiet(db, tmp_path / "t.xlsx", tong_phu=False)
    assert st["so_sheet"] == 1 and st["so_dong"] == 4
    st = xuat_chi_tiet(db, tmp_path / "t2.xlsx", toi_da_dong_sheet=8, tong_phu=False)
    assert st["so_sheet"] == 2 and st["so_dong"] == 4
