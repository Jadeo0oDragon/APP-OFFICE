# -*- coding: utf-8 -*-
"""Báo cáo tùy biến + chọn nhiều đơn vị + điền mẫu Excel (dữ liệu GIẢ, dùng fixture trong conftest.py)."""
import sys
from pathlib import Path

import pytest
from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from taisan import bao_cao_tuy_bien as bt  # noqa: E402
from taisan.xuat_excel import xuat_ma_tran  # noqa: E402
from conftest import TR  # noqa: E402


def test_tinh_chi_so_va_loai_nha(db):
    kq = bt.tinh(db, ["MAY", "NHA"], ["quan_ly", "kiem_ke", "chenh_lech", "nguyen_gia", "gtcl"])
    v = kq[("MAY", "U1")]
    assert (v["quan_ly"], v["kiem_ke"], v["chenh_lech"]) == (2, 2, 0)
    assert v["nguyen_gia"] == 300 * TR and v["gtcl"] == 240 * TR       # 2 x 150tr ; 2 x 120tr
    assert any(k == "NHA" for k, _ in kq)                              # nhà vẫn có trong báo cáo
    # chọn riêng 1 đơn vị
    assert set(u for _, u in bt.tinh(db, ["MT"], ["kiem_ke"], ["U2"])) == {"U2"}


def test_thieu_gtcl_canh_bao(db):
    assert bt.canh_bao_thieu_gtcl(db)          # bản ghi U2 chưa có giá trị còn lại


def test_xuat_tuy_bien_va_mau_luu(db, tmp_path):
    cfg = {"danh_muc": ["MT", "MAY"], "don_vi": ["U1", "U2"], "chi_so": ["quan_ly", "kiem_ke"], "tieu_de": "BC giả"}
    bt.luu_mau(db, "Mẫu thử", cfg)
    assert bt.ds_mau(db) == ["Mẫu thử"] and bt.doc_mau(db, "Mẫu thử")["chi_so"] == ["quan_ly", "kiem_ke"]
    p = tmp_path / "tb.xlsx"
    kq = bt.xuat_tuy_bien(db, p, bt.doc_mau(db, "Mẫu thử"))
    assert kq["so_dong"] == 2
    ws = load_workbook(p).active
    dong = {r[0]: r for r in ws.iter_rows(min_row=5, values_only=True)}
    # cột: U1(QL,KK) U2(QL,KK) TỔNG(QL,KK); máy chủ U1 = 2/2, tổng = 2/2
    assert dong["Máy chủ giả"][1:3] == (2, 2) and dong["Máy chủ giả"][5:7] == (2, 2)
    # đổi bố cục: đơn vị theo hàng
    cfg["bo_cuc"] = "dv_hang"
    bt.xuat_tuy_bien(db, p, cfg)
    ws = load_workbook(p).active
    assert {r[0] for r in ws.iter_rows(min_row=5, values_only=True)} == {"Đơn vị giả 1", "Đơn vị giả 2"}
    bt.xoa_mau(db, "Mẫu thử")
    assert bt.ds_mau(db) == []


def test_xuat_tuy_bien_thieu_dau_vao(db, tmp_path):
    with pytest.raises(ValueError):
        bt.xuat_tuy_bien(db, tmp_path / "x.xlsx", {"danh_muc": [], "chi_so": ["kiem_ke"]})


def test_dien_mau_excel(db, tmp_path):
    mau = tmp_path / "mau.xlsx"
    bt.tao_mau_excel_gia_lap(mau, [("Máy chủ giả", "SL quản lý", "Đơn vị giả 1"), ("máy chu gia", "nguyên giá", "")])
    ws = load_workbook(mau).active
    ws["A12"] = "Tổng gộp: {{Máy chủ giả|SL kiểm kê|*}} máy"       # ô lẫn chữ
    ws["A13"] = "{{Không có danh mục này|SL kiểm kê}}"               # lỗi -> ghi vào báo cáo lỗi
    ws["A14"] = "{{Máy chủ giả|Giá trị còn lại|U1}}"
    ws.parent.save(mau)
    out = tmp_path / "ra.xlsx"
    kq = bt.dien_mau_excel(db, mau, out)
    ws = load_workbook(out).active
    assert ws["D4"].value == 2 and ws["D5"].value == 300 * TR
    assert ws["A12"].value == "Tổng gộp: 2 máy" and ws["A14"].value == 240 * TR
    assert ws["A13"].value is None and len(kq["loi"]) == 1 and "A13" in kq["loi"][0]
    assert "{{" in load_workbook(mau).active["D4"].value             # mẫu gốc giữ nguyên


def test_ma_tran_chon_don_vi(db, tmp_path):
    p = tmp_path / "mt.xlsx"
    xuat_ma_tran(db, p, "ca_hai", ("kiem_ke",), ds_don_vi=["U2"])
    ws = load_workbook(p).worksheets[0]
    tieu_de = " ".join(str(c.value) for r in ws.iter_rows(min_row=1, max_row=8) for c in r if c.value)
    assert "Đơn vị giả 2" in tieu_de and "Đơn vị giả 1" not in tieu_de
