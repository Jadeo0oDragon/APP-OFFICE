# -*- coding: utf-8 -*-
"""Kiểm thử lõi: lược đồ, nạp danh mục/đơn vị, nhập Excel, tổng hợp, hủy."""
import csv
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "tools"))
import gen_dummy as g  # noqa: E402
from taisan.db import ket_noi  # noqa: E402
from taisan.danh_muc import nap_danh_muc, nap_don_vi, LoiDuLieu  # noqa: E402
from taisan.nhap_lieu import (them_ban_ghi, huy_ban_ghi,  # noqa: E402
                              them_ban_ghi_theo_chat_luong)
from taisan.nhap_excel import nhap_tu_excel  # noqa: E402
from taisan.tong_hop import tong_hop, tong_nhom_danh_muc  # noqa: E402


@pytest.fixture(scope="module")
def csdl_day_du(tmp_path_factory):
    """DB đã nạp danh mục, đơn vị và toàn bộ file Excel giả lập."""
    g.main()
    con = ket_noi()
    dm = [dict(zip(["key", "parent_key", "ma_hien_thi", "ten", "la_la", "thu_tu", "don_vi_tinh"], r))
          for r in g.tao_danh_muc()]
    nap_danh_muc(con, dm)
    dv = [dict(zip(["ma_don_vi", "ten", "cap", "thu_tu"], r)) for r in g.tao_don_vi()]
    nap_don_vi(con, dv)
    n = nhap_tu_excel(con, RAIZ / "data_dummy" / "dummy_input.xlsx")["da_nhap"]
    return con, n


def doc_dap_an():
    kq = {}
    with open(RAIZ / "data_dummy" / "expected_rollup.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            kq[(r["key_danh_muc"], r["ma_don_vi"])] = {
                "kiem_ke": int(r["kiem_ke"]), "quan_ly": int(r["quan_ly"]),
                "nguyen_gia": int(r["nguyen_gia"]), "nguyen_gia_ql": int(r["nguyen_gia_ql"]), "TOT": int(r["TOT"]),
                "TB": int(r["TB"]), "QN_HH": int(r["QN_HH"]), "CHUA_PL": 0}
    return kq


def test_nhap_excel_du_so_dong(csdl_day_du):
    con, n = csdl_day_du
    assert n == con.execute("SELECT COUNT(*) FROM ban_ghi").fetchone()[0] > 5000


def test_tong_hop_khop_dap_an_tinh_tay(csdl_day_du):
    con, _ = csdl_day_du
    kq, ex = tong_hop(con), doc_dap_an()
    assert kq.keys() == ex.keys()
    for k in ex:
        assert kq[k] == ex[k], k


def test_pham_vi_xa_cong_phong_bang_ca_hai(csdl_day_du):
    con, _ = csdl_day_du
    ca, xa, ph = tong_hop(con), tong_hop(con, pham_vi="xa"), tong_hop(con, pham_vi="phong")
    for k in ("NA", "NB", "NC"):
        assert (tong_nhom_danh_muc(ca, [k]) ==
                tong_nhom_danh_muc(xa, [k]) + tong_nhom_danh_muc(ph, [k]))


def test_cha_bang_tong_con_truc_tiep(csdl_day_du):
    con, _ = csdl_day_du
    kq = tong_hop(con)
    for cha, con_ in {"NA": ["NA-I", "NA-II"], "NA-I": ["NA-I-1", "NA-I-2"],
                      "NA-I-1": ["NA-I-1-1", "NA-I-1-2", "NA-I-1-3"]}.items():
        assert tong_nhom_danh_muc(kq, [cha]) == tong_nhom_danh_muc(kq, con_)


def test_loc_theo_ngay_nhap(csdl_day_du):
    con, _ = csdl_day_du
    tat_ca = tong_nhom_danh_muc(tong_hop(con), ["NA", "NB", "NC"])
    nua = tong_nhom_danh_muc(tong_hop(con, den_ngay="2026-05-31"), ["NA", "NB", "NC"])
    phan_con_lai = tong_nhom_danh_muc(tong_hop(con, tu_ngay="2026-06-01"), ["NA", "NB", "NC"])
    assert 0 < nua < tat_ca and nua + phan_con_lai == tat_ca


@pytest.fixture
def nho():
    con = ket_noi()
    nap_danh_muc(con, [
        {"key": "A", "parent_key": "", "ten": "Nhóm A"},
        {"key": "A1", "parent_key": "A", "ten": "Tài sản  1 "},
        {"key": "A2", "parent_key": "A", "ten": "Tài sản 2"}])
    nap_don_vi(con, [{"ma_don_vi": "U1", "ten": "Đv 1", "cap": "xa"},
                     {"ma_don_vi": "U2", "ten": "Đv 2", "cap": "phong"}])
    return con


def br(**kw):
    d = {"ma_don_vi": "U1", "key_danh_muc": "A1", "sl_quan_ly": 5, "sl_kiem_ke": 4,
         "nguyen_gia_don_vi": 1000, "tinh_trang": "Tốt", "ngay_nhap": "2026-01-10"}
    d.update(kw)
    return d


def test_cong_don_nhieu_lan_nhap(nho):
    them_ban_ghi(nho, [br(), br(sl_kiem_ke=6, sl_quan_ly=2, tinh_trang="Hư hỏng")])
    kq = tong_hop(nho)
    assert kq[("A1", "U1")]["kiem_ke"] == 10 and kq[("A1", "U1")]["quan_ly"] == 7
    assert kq[("A", "U1")]["TOT"] == 4 and kq[("A", "U1")]["QN_HH"] == 6


def test_tinh_trang_trong_vao_chua_phan_loai_khong_am(nho):
    them_ban_ghi(nho, [br(tinh_trang=None)])
    v = tong_hop(nho)[("A1", "U1")]
    assert v["CHUA_PL"] == 4 and min(v["TOT"], v["TB"], v["QN_HH"]) == 0


def test_tu_choi_so_am_danh_muc_cha_don_vi_la(nho):
    for sai in (br(sl_kiem_ke=-1), br(key_danh_muc="A"), br(ma_don_vi="ZZ"),
                br(tinh_trang="Xấu"), br(ngay_nhap="31/12/2026")):
        with pytest.raises(LoiDuLieu):
            them_ban_ghi(nho, [sai])
    assert nho.execute("SELECT COUNT(*) FROM ban_ghi").fetchone()[0] == 0


def test_tat_ca_hoac_khong(nho):
    with pytest.raises(LoiDuLieu) as e:
        them_ban_ghi(nho, [br(), br(sl_kiem_ke=-3)])
    assert "Dòng 2" in str(e.value)
    assert nho.execute("SELECT COUNT(*) FROM ban_ghi").fetchone()[0] == 0


def test_chi_them_khong_sua_khong_xoa(nho):
    them_ban_ghi(nho, [br()])
    with pytest.raises(Exception):
        nho.execute("DELETE FROM ban_ghi")
    with pytest.raises(Exception):
        nho.execute("UPDATE ban_ghi SET sl_kiem_ke=99")


def test_huy_ban_ghi_loai_khoi_tong_hop(nho):
    them_ban_ghi(nho, [br(), br(sl_kiem_ke=6)])
    with pytest.raises(LoiDuLieu):
        huy_ban_ghi(nho, 1, "  ")
    huy_ban_ghi(nho, 1, "Nhập nhầm")
    assert tong_hop(nho)[("A1", "U1")]["kiem_ke"] == 6
    with pytest.raises(LoiDuLieu):
        huy_ban_ghi(nho, 1, "Hủy lần 2")


def test_form_3_o_chat_luong_tach_ban_ghi(nho):
    them_ban_ghi_theo_chat_luong(
        nho, br(sl_quan_ly=10), {"Tốt": 6, "Trung bình": 3, "Hư hỏng": 1})
    v = tong_hop(nho)[("A", "U1")]
    assert (v["kiem_ke"], v["quan_ly"], v["TOT"], v["TB"], v["QN_HH"]) == (10, 10, 6, 3, 1)


def test_danh_muc_loi_cau_truc():
    con = ket_noi()
    for rows in (
        [{"key": "A", "parent_key": "", "ten": "a"}, {"key": "A", "parent_key": "", "ten": "b"}],
        [{"key": "B", "parent_key": "KHONG", "ten": "b"}],
        [{"key": "C", "parent_key": "D", "ten": "c"}, {"key": "D", "parent_key": "C", "ten": "d"}],
        [{"key": "E", "parent_key": "", "ten": "Giống nhau"},
         {"key": "F", "parent_key": "", "ten": "giống  nhau "}],
    ):
        with pytest.raises(LoiDuLieu):
            nap_danh_muc(con, rows)
    assert con.execute("SELECT COUNT(*) FROM danh_muc").fetchone()[0] == 0


def test_chuan_hoa_ten_khoang_trang(nho):
    assert nho.execute("SELECT ten FROM danh_muc WHERE key='A1'").fetchone()[0] == "Tài sản 1"


def test_tong_nhom_nhieu_danh_muc(nho):
    them_ban_ghi(nho, [br(), br(key_danh_muc="A2", sl_kiem_ke=7)])
    assert tong_nhom_danh_muc(tong_hop(nho), ["A1", "A2"]) == 11
