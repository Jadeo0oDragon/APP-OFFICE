# -*- coding: utf-8 -*-
"""Thứ tự hiển thị cây danh mục luôn là 'cha trước con' (lỗi thực tế: 'Item G4.6 not found' khi mở tab Danh mục)."""
from taisan.db import ket_noi
from taisan.danh_muc import (chuyen_danh_muc, doi_thu_tu_danh_muc, nap_danh_muc, them_danh_muc, nhap_danh_muc_tu_excel)


def cha_truoc_con(con):
    tt = {k: t for k, t in con.execute("SELECT key,thu_tu FROM danh_muc")}
    return all(tt[p] < tt[k] for k, p in con.execute("SELECT key,parent_key FROM danh_muc WHERE parent_key IS NOT NULL"))


def _cay(con):
    nap_danh_muc(con, [dict(key="A", parent_key=None, ten="Nhóm A", thu_tu=1), dict(key="A.1", parent_key="A", ten="A một", thu_tu=2),
                       dict(key="A.2", parent_key="A", ten="A hai", thu_tu=3), dict(key="B", parent_key=None, ten="Nhóm B", thu_tu=4),
                       dict(key="B.1", parent_key="B", ten="B một", thu_tu=5), dict(key="B.2", parent_key="B", ten="B hai", thu_tu=6)])


def test_doi_thu_tu_giu_cha_truoc_con(tmp_path):
    con = ket_noi(str(tmp_path / "a.db")); _cay(con)
    assert doi_thu_tu_danh_muc(con, "B", -1)            # đưa B lên trước A
    assert doi_thu_tu_danh_muc(con, "B.2", -1)
    assert cha_truoc_con(con)
    thu_tu = [k for k, in con.execute("SELECT key FROM danh_muc ORDER BY thu_tu")]
    assert thu_tu == ["B", "B.2", "B.1", "A", "A.1", "A.2"]       # cả cụm con đi theo cha


def test_chuyen_va_them_giu_cha_truoc_con(tmp_path):
    con = ket_noi(str(tmp_path / "a.db")); _cay(con)
    chuyen_danh_muc(con, "B.1", "A")
    them_danh_muc(con, "", "A", "", "A ba")
    assert cha_truoc_con(con)
    ds = [k for k, in con.execute("SELECT key FROM danh_muc ORDER BY thu_tu")]
    assert ds.index("B.1") < ds.index("B") + 5 and ds[:1] == ["A"] and ds.index("B") > ds.index("A.2")   # con của A nằm trong cụm A


def test_sua_csdl_cu_khi_mo(tmp_path):
    """CSDL đã bị lệch thứ tự (con trước cha) được tự sửa khi mở."""
    p = str(tmp_path / "a.db")
    con = ket_noi(p); _cay(con)
    con.execute("UPDATE danh_muc SET thu_tu=1 WHERE key='B.1'"); con.execute("UPDATE danh_muc SET thu_tu=99 WHERE key='A'"); con.commit()
    assert not cha_truoc_con(con); con.close()
    con = ket_noi(p)
    assert cha_truoc_con(con)
