# -*- coding: utf-8 -*-
"""Cổng chất lượng GĐ3: định mức và thừa/thiếu khớp số tính tay (dữ liệu giả)."""
import sys
from decimal import Decimal as D
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from taisan.db import ket_noi  # noqa: E402
from taisan.danh_muc import nap_danh_muc, nap_don_vi, LoiDuLieu  # noqa: E402
from taisan.nhap_lieu import them_ban_ghi  # noqa: E402
from taisan.dinh_muc import (nap_can_cu, dat_gia_tri_can_cu, them_quy_tac,  # noqa: E402
                             tinh_dinh_muc, thua_thieu, phan_tich, LoiCongThuc)

VB = "VB-GIA-LAP"
NGAY = "2026-06-30"


@pytest.fixture
def db():
    con = ket_noi()
    nap_danh_muc(con, [{"key": "G", "parent_key": "", "ten": "Nhóm"}] + [
        {"key": k, "parent_key": "G", "ten": k} for k in
        ("SUNG", "DAN", "XE", "VT", "NHO")])
    nap_don_vi(con, [{"ma_don_vi": "U1", "ten": "U1", "cap": "xa"},
                     {"ma_don_vi": "U2", "ten": "U2", "cap": "xa"},
                     {"ma_don_vi": "P1", "ten": "P1", "cap": "phong"}])
    nap_can_cu(con, [{"ma": "quan_so", "ten": "Số người"},
                     {"ma": "so_don_vi", "ten": "Số đơn vị"}])
    for u, q in (("U1", 100), ("U2", 50), ("P1", 30)):
        dat_gia_tri_can_cu(con, "QUAN_SO", u, q)
        dat_gia_tri_can_cu(con, "SO_DON_VI", u, 1)
    return con


def tong(dm, key, dvs):
    return sum(dm[(key, u)] for u in dvs)


def test_cac_kieu_quy_tac_khop_tinh_tay(db):
    them_quy_tac(db, "SUNG", "he_so", {"he_so": 0.1, "can_cu": "QUAN_SO"}, "2026-01-01", VB)
    them_quy_tac(db, "DAN", "cong_thuc", {"bieu_thuc": "DM('SUNG')*3"}, "2026-01-01", VB)
    them_quy_tac(db, "XE", "bac_thang",
                 {"can_cu": "QUAN_SO", "bac": [[0, 60, 2], [61, 200, 4]]}, "2026-01-01", VB)
    them_quy_tac(db, "VT", "cong_thuc",
                 {"bieu_thuc": "MIN(QUAN_SO/7, 10)+SO_DON_VI"}, "2026-01-01", VB)
    them_quy_tac(db, "NHO", "cong_thuc", {"bieu_thuc": "70%*QUAN_SO"}, "2026-01-01", VB)
    dm = tinh_dinh_muc(db, NGAY, ["U1", "U2", "P1"])
    assert [dm[("SUNG", u)] for u in ("U1", "U2", "P1")] == [10, 5, 3]
    assert [dm[("DAN", u)] for u in ("U1", "U2", "P1")] == [30, 15, 9]
    assert [dm[("XE", u)] for u in ("U1", "U2", "P1")] == [4, 2, 2]
    assert [dm[("VT", u)] for u in ("U1", "U2", "P1")] == [11, 8, 5]
    assert [dm[("NHO", u)] for u in ("U1", "U2", "P1")] == [70, 35, 21]


@pytest.mark.parametrize("cach,mong_doi", [("gan", 8), ("len", 8), ("xuong", 7), ("khong", D("7.5"))])
def test_lam_tron(db, cach, mong_doi):
    them_quy_tac(db, "SUNG", "he_so", {"he_so": 0.15, "can_cu": "QUAN_SO"},
                 "2026-01-01", VB, lam_tron=cach)
    assert tinh_dinh_muc(db, NGAY, ["U2"])[("SUNG", "U2")] == mong_doi


def test_thua_thieu_theo_pham_vi(db):
    them_quy_tac(db, "SUNG", "he_so", {"he_so": 0.1, "can_cu": "QUAN_SO"}, "2026-01-01", VB)
    def bg(u, kk):
        return {"ma_don_vi": u, "key_danh_muc": "SUNG", "sl_quan_ly": kk,
                "sl_kiem_ke": kk, "ngay_nhap": "2026-03-01", "tinh_trang": "Tốt"}
    them_ban_ghi(db, [bg("U1", 12), bg("U2", 3), bg("P1", 5)])
    ca = thua_thieu(db, NGAY)["SUNG"]
    xa = thua_thieu(db, NGAY, "xa")["SUNG"]
    ph = thua_thieu(db, NGAY, "phong")["SUNG"]
    assert (ca["da_cap"], ca["dinh_muc"], ca["thua_thieu"]) == (20, 18, 2)
    assert (xa["da_cap"], xa["dinh_muc"], xa["thua_thieu"]) == (15, 15, 0)
    assert (ph["da_cap"], ph["dinh_muc"], ph["thua_thieu"]) == (5, 3, 2)
    assert ca["thua_thieu"] == xa["thua_thieu"] + ph["thua_thieu"]


def test_phien_ban_theo_ngay_hieu_luc(db):
    them_quy_tac(db, "SUNG", "he_so", {"he_so": 0.1, "can_cu": "QUAN_SO"}, "2026-01-01", VB)
    them_quy_tac(db, "SUNG", "he_so", {"he_so": 0.2, "can_cu": "QUAN_SO"}, "2026-07-01", VB)
    ds = ["U1", "U2", "P1"]
    assert tong(tinh_dinh_muc(db, "2026-06-30", ds), "SUNG", ds) == 18
    assert tong(tinh_dinh_muc(db, "2026-07-01", ds), "SUNG", ds) == 36
    assert tinh_dinh_muc(db, "2025-12-31", ds) == {}       # chưa có quy tắc hiệu lực
    assert db.execute("SELECT COUNT(*) FROM dinh_muc_quy_tac").fetchone()[0] == 2


@pytest.mark.parametrize("bt", ["__import__('os').system('x')", "open('f')",
                                "QUAN_SO.__class__", "(lambda: 1)()", "[1,2]", "'abc'",
                                "QUAN_SO ** 2", "MIN(QUAN_SO, x=1)", "DM(QUAN_SO)"])
def test_cong_thuc_khong_an_toan_bi_tu_choi(bt):
    with pytest.raises(LoiCongThuc):
        phan_tich(bt)


def test_tu_choi_dau_vao_sai(db):
    with pytest.raises(LoiDuLieu):                      # thiếu số văn bản
        them_quy_tac(db, "SUNG", "co_dinh", {"gia_tri": 1}, "2026-01-01", " ")
    with pytest.raises(LoiDuLieu):                      # căn cứ chưa khai báo
        them_quy_tac(db, "SUNG", "he_so", {"he_so": 1, "can_cu": "KHONG_CO"}, "2026-01-01", VB)
    with pytest.raises(LoiDuLieu):                      # danh mục tham chiếu không tồn tại
        them_quy_tac(db, "SUNG", "cong_thuc", {"bieu_thuc": "DM('XYZ')"}, "2026-01-01", VB)
    with pytest.raises(LoiDuLieu):                      # bậc thang sai
        them_quy_tac(db, "XE", "bac_thang", {"can_cu": "QUAN_SO", "bac": [[9, 1, 2]]},
                     "2026-01-01", VB)
    assert db.execute("SELECT COUNT(*) FROM dinh_muc_quy_tac").fetchone()[0] == 0


def test_tham_chieu_vong_bi_chan(db):
    them_quy_tac(db, "SUNG", "co_dinh", {"gia_tri": 1}, "2026-01-01", VB)
    them_quy_tac(db, "DAN", "cong_thuc", {"bieu_thuc": "DM('SUNG')*3"}, "2026-01-01", VB)
    with pytest.raises(LoiDuLieu):                      # SUNG -> DAN -> SUNG
        them_quy_tac(db, "SUNG", "cong_thuc", {"bieu_thuc": "DM('DAN')"}, "2026-02-01", VB)


def test_chia_cho_0_va_thieu_can_cu_bao_loi_ro(db):
    them_quy_tac(db, "VT", "cong_thuc", {"bieu_thuc": "QUAN_SO/(SO_DON_VI-1)"}, "2026-01-01", VB)
    with pytest.raises(LoiCongThuc):
        tinh_dinh_muc(db, NGAY, ["U1"])
    nap_can_cu(db, [{"ma": "MOI", "ten": "Căn cứ mới"}])
    them_quy_tac(db, "NHO", "he_so", {"he_so": 2, "can_cu": "MOI"}, "2026-01-01", VB)
    with pytest.raises(LoiCongThuc):                    # đơn vị chưa có giá trị căn cứ
        tinh_dinh_muc(db, NGAY, ["U1"])


def test_kieu_theo_nhom_lam_tron_tong_va_so_don_vi(db):
    from taisan.dinh_muc import doc_tham_so
    db.execute("UPDATE don_vi SET nhom_dia_ban='Loại 1' WHERE ma_don_vi='U1'")
    db.execute("UPDATE don_vi SET nhom_dia_ban='Loại 2' WHERE ma_don_vi='U2'")
    ts = doc_tham_so("theo_nhom", "Loại 1:3; loại 2:2; *:1", thuoc_tinh="nhom_dia_ban")
    them_quy_tac(db, "SUNG", "theo_nhom", ts, "2026-01-01", VB)
    dm = tinh_dinh_muc(db, NGAY, ["U1", "U2", "P1"])
    assert [dm[("SUNG", u)] for u in ("U1", "U2", "P1")] == [3, 2, 1]          # không phân biệt hoa thường; P1 lấy mặc định
    # số đơn vị × 30%, giữ nguyên từng đơn vị rồi mới làm tròn tổng
    them_quy_tac(db, "DAN", "he_so", doc_tham_so("he_so", "30%", "SO_DON_VI") | {"lam_tron_tong": "len"}, "2026-01-01", VB, lam_tron="khong")
    dm = tinh_dinh_muc(db, NGAY, ["U1", "U2"])
    assert dm[("DAN", "U1")] == D("0.3")
    assert thua_thieu(db, NGAY, "xa")["DAN"]["dinh_muc"] == 1                    # 0.3 + 0.3 = 0.6 -> làm tròn lên 1


def test_nhap_xuat_excel_dinh_muc_va_thu_hoi(db, tmp_path):
    from taisan.dinh_muc import thu_hoi_quy_tac, ds_quy_tac
    from taisan.dinh_muc_excel import nhap_dinh_muc_excel, xuat_dinh_muc_excel
    from openpyxl import Workbook
    wb = Workbook(); ws = wb.active; ws.title = "Quy_tac"
    ws.append(["Danh mục", "Kiểu", "Giá trị", "Căn cứ", "Thuộc tính", "Làm tròn", "Tròn tổng", "Hiệu lực", "Số VB", "Ghi chú"])
    ws.append(["SUNG", "Hệ số × căn cứ", "10%", "QUAN_SO", "", "", "", "2026-01-01", VB, ""])
    ws.append(["DAN", "Cố định", "5", "", "", "Xuống", "", "2026-01-01", VB, ""])
    ws.append(["XE", "Kiểu lạ", "1", "", "", "", "", "2026-01-01", VB, ""])
    wb.create_sheet("Gia_tri_can_cu").append(["Mã đơn vị", "Tên đơn vị", "SO_TRU_SO"])
    p = tmp_path / "dm.xlsx"; wb.save(p)
    kq = nhap_dinh_muc_excel(db, p)
    assert kq["loi"] and kq["them"] == 0 and not ds_quy_tac(db, NGAY)            # có dòng lỗi: không nhập dòng nào
    ws.delete_rows(4); wb.save(p)
    kq = nhap_dinh_muc_excel(db, p, chi_kiem_tra=True)
    assert not kq["loi"] and kq["them"] == 2 and not ds_quy_tac(db, NGAY)       # chỉ kiểm tra: chưa ghi
    kq = nhap_dinh_muc_excel(db, p)
    assert kq["them"] == 2 and tinh_dinh_muc(db, NGAY, ["U1"])[("SUNG", "U1")] == 10
    assert nhap_dinh_muc_excel(db, p)["them"] == 0                               # nhập lại: không tạo phiên bản thừa
    x = tmp_path / "xuat.xlsx"; xuat_dinh_muc_excel(db, x, NGAY)
    assert nhap_dinh_muc_excel(db, x, ngay=NGAY)["them"] == 0                    # xuất ra rồi nhập lại khớp y nguyên
    assert thu_hoi_quy_tac(db, "SUNG") == 1 and "SUNG" not in {q["key"] for q in ds_quy_tac(db, NGAY)}


def test_bang_tra_cuu_dung_mau_moi(db, tmp_path):
    from openpyxl import load_workbook
    from taisan import bao_cao_tuy_bien as bt
    p = tmp_path / "tra.xlsx"
    bt.tao_bang_tra_cuu(db, p)
    wb = load_workbook(p)
    assert {"Cach dung", "Danh muc", "Don vi", "Chi so"} <= set(wb.sheetnames)
    assert any(str(c.value).startswith("{{") for r in wb["Danh muc"].iter_rows(min_row=2) for c in r)
