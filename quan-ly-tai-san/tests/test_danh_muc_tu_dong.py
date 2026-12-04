# -*- coding: utf-8 -*-
"""Nhập danh mục KHÔNG cần khóa/mã cha + chuyển/xóa/đổi thứ tự nút (toàn dữ liệu giả)."""
import sys
from pathlib import Path

import pytest
from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from taisan.db import ket_noi  # noqa: E402
from taisan.danh_muc import (LoiDuLieu, cap_tu_stt, chuyen_danh_muc, doi_thu_tu_danh_muc,  # noqa: E402
                             nap_don_vi, nhap_danh_muc_tu_excel, them_danh_muc, xem_truoc_danh_muc,
                             xoa_danh_muc)
from taisan.nhap_lieu import them_ban_ghi  # noqa: E402

TIEU_DE = ["STT hiển thị", "Tên danh mục", "Đơn vị tính"]
# I, V, X xuất hiện cả như chữ cái lẫn số La Mã; STT trùng trong cùng cha; tên lá trùng; thiếu ĐVT
DONG = [("A", "Nhóm A", None), ("I", "Loại 1", None), (1, "Mục 1", None), ("1.1", "Món a", "Cái"),
        ("1.2", "Món b", None), ("II", "Loại 2", None), (1, "Mục 1b", None), ("1.1", "Món a", "Cái"),
        ("III", "Loại 3", None), ("IV", "Loại 4", None), ("V", "Loại 5", None), (1, "Món c", "Bộ"),
        ("B", "Nhóm B", None), ("1", "Món d", "Cái"), ("L", "Nhóm L", None), ("1", "Món e", "Cái")]


def _file(tmp_path, dong=DONG, tieu_de=TIEU_DE):
    wb = Workbook(); ws = wb.active; ws.title = "Danh muc"
    ws.append(tieu_de)
    for d in dong:
        ws.append(list(d))
    p = tmp_path / "dm.xlsx"; wb.save(p)
    return p


@pytest.fixture
def db():
    return ket_noi()


def test_cap_tu_stt_xu_ly_i_v_x():
    ds = [(i, {"ma_hien_thi": str(m)}) for i, (m, *_) in enumerate(DONG, 2)]
    cap, loi = cap_tu_stt(ds)
    assert not loi
    # A=1, I=2, 1=3, 1.1=4, 1.2=4, II=2, 1=3, 1.1=4, III=2, IV=2, V=2 (La Mã), 1=3, B=1, 1=2, L=1, 1=2
    assert cap == [1, 2, 3, 4, 4, 2, 3, 4, 2, 2, 2, 3, 1, 2, 1, 2]


def test_nhap_khong_khoa_dung_cay_va_canh_bao(db, tmp_path):
    kq = xem_truoc_danh_muc(db, _file(tmp_path))
    assert not kq["loi"] and kq["tong"] == 16
    txt = " | ".join(kq["canh_bao"])
    assert "đã đổi thành 'Món a (Mục 1b)'" in txt and "chưa có đơn vị tính" in txt
    nhap_danh_muc_tu_excel(db, _file(tmp_path))
    ten = dict(db.execute("SELECT ten, key FROM danh_muc"))
    assert db.execute("SELECT parent_key FROM danh_muc WHERE ten='Món a'").fetchone()[0] == ten["Mục 1"]
    assert db.execute("SELECT parent_key FROM danh_muc WHERE ten='Món c'").fetchone()[0] == ten["Loại 5"]
    assert db.execute("SELECT parent_key FROM danh_muc WHERE ten='Nhóm L'").fetchone()[0] is None
    assert db.execute("SELECT la_la FROM danh_muc WHERE ten='Loại 1'").fetchone()[0] == 0
    # thứ tự hiển thị theo dòng file
    assert [r[0] for r in db.execute("SELECT ten FROM danh_muc WHERE parent_key IS NULL ORDER BY thu_tu")] == \
        ["Nhóm A", "Nhóm B", "Nhóm L"]


def test_nhap_lai_khong_tao_trung_va_cap_nhat_dvt(db, tmp_path):
    nhap_danh_muc_tu_excel(db, _file(tmp_path))
    n0 = db.execute("SELECT COUNT(*) FROM danh_muc").fetchone()[0]
    sua = [(m, t, "Chiếc" if t == "Món b" else d) for m, t, d in DONG]
    kq = nhap_danh_muc_tu_excel(db, _file(tmp_path, sua))
    assert kq["moi"] == 0 and db.execute("SELECT COUNT(*) FROM danh_muc").fetchone()[0] == n0
    assert db.execute("SELECT don_vi_tinh FROM danh_muc WHERE ten='Món b'").fetchone()[0] == "Chiếc"


def test_cot_cap_thay_the_stt(db, tmp_path):
    dong = [("x", "Gốc", None, 1), ("y", "Con", None, 2), ("z", "Lá", "Cái", 3), ("w", "Lá 2", "Cái", 2)]
    p = _file(tmp_path, dong, TIEU_DE + ["Cấp"])
    nhap_danh_muc_tu_excel(db, p)
    assert db.execute("SELECT parent_key FROM danh_muc WHERE ten='Lá'").fetchone()[0] == \
        db.execute("SELECT key FROM danh_muc WHERE ten='Con'").fetchone()[0]
    assert db.execute("SELECT parent_key FROM danh_muc WHERE ten='Lá 2'").fetchone()[0] == \
        db.execute("SELECT key FROM danh_muc WHERE ten='Gốc'").fetchone()[0]
    with pytest.raises(LoiDuLieu):                     # nhảy cấp 1 -> 3
        nhap_danh_muc_tu_excel(ket_noi(), _file(tmp_path, [("a", "A", None, 1), ("b", "B", None, 3)], TIEU_DE + ["Cấp"]))


def test_loi_khong_ghi_gi(db, tmp_path):
    with pytest.raises(LoiDuLieu):                     # STT không suy được cấp
        nhap_danh_muc_tu_excel(db, _file(tmp_path, [("A", "Gốc", None), ("?!", "Lạ", None)]))
    with pytest.raises(LoiDuLieu):                     # trùng tên lá và không cho tự phân biệt
        nhap_danh_muc_tu_excel(db, _file(tmp_path), tu_phan_biet=False)
    assert db.execute("SELECT COUNT(*) FROM danh_muc").fetchone()[0] == 0


def test_them_khong_can_khoa_chuyen_xoa_doi_thu_tu(db):
    them_danh_muc(db, "", None, "A", "Gốc 1")
    them_danh_muc(db, "", None, "B", "Gốc 2")
    k1, k2 = [r[0] for r in db.execute("SELECT key FROM danh_muc ORDER BY thu_tu")]
    them_danh_muc(db, None, k1, "1", "Con 1")
    them_danh_muc(db, None, k1, "2", "Con 2")
    c1, c2 = [r[0] for r in db.execute("SELECT key FROM danh_muc WHERE parent_key=? ORDER BY thu_tu", (k1,))]
    assert len({k1, k2, c1, c2}) == 4
    assert doi_thu_tu_danh_muc(db, c2, -1) and not doi_thu_tu_danh_muc(db, c2, -1)
    assert [r[0] for r in db.execute("SELECT key FROM danh_muc WHERE parent_key=? ORDER BY thu_tu", (k1,))] == [c2, c1]
    chuyen_danh_muc(db, c1, k2)                                  # chuyển sang Gốc 2
    assert db.execute("SELECT parent_key FROM danh_muc WHERE key=?", (c1,)).fetchone()[0] == k2
    with pytest.raises(LoiDuLieu):
        chuyen_danh_muc(db, k1, c2)                              # vào con cháu của chính nó
    # nút đã có bản ghi: chuyển được (khóa giữ nguyên); cha mới có bản ghi thì không nhận con
    nap_don_vi(db, [{"ma_don_vi": "U1", "ten": "Một", "cap": "xa"}])
    them_ban_ghi(db, [{"ma_don_vi": "U1", "key_danh_muc": c2, "sl_quan_ly": 1, "sl_kiem_ke": 1}])
    with pytest.raises(LoiDuLieu):
        chuyen_danh_muc(db, c1, c2)
    with pytest.raises(LoiDuLieu):
        xoa_danh_muc(db, k1)                                     # có bản ghi ở con
    assert xoa_danh_muc(db, k2) == 2                             # Gốc 2 + c1 chưa dùng
    chuyen_danh_muc(db, c2, None)
    assert db.execute("SELECT la_la FROM danh_muc WHERE key=?", (k1,)).fetchone()[0] == 1
