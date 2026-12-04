# -*- coding: utf-8 -*-
"""Khôi phục từ bản sao lưu (dữ liệu giả lập)."""
import sqlite3
import pytest
from taisan.db import ket_noi
from taisan.sao_luu import LoiSaoLuu, khoi_phuc, kiem_tra_file_sao_luu


def _them(con, n):
    con.execute("INSERT OR IGNORE INTO don_vi(ma_don_vi,ten,cap) VALUES('X001','Đơn vị giả','xa')")
    con.execute("INSERT OR IGNORE INTO danh_muc(key,ten,la_la) VALUES('k1','Danh mục giả',1)")
    for _ in range(n):
        con.execute("INSERT INTO ban_ghi(ma_don_vi,key_danh_muc,sl_quan_ly,sl_kiem_ke,ngay_nhap) VALUES('X001','k1',1,1,'2026-01-01')")
    con.commit()


def test_khoi_phuc(tmp_path):
    db = str(tmp_path / "a.db")
    con = ket_noi(db)
    _them(con, 3)
    sao = str(tmp_path / "sao.db")
    d = sqlite3.connect(sao); con.backup(d); d.close()
    assert kiem_tra_file_sao_luu(sao) == 3
    _them(con, 2)                                         # dữ liệu phát sinh sau khi sao lưu
    an_toan = khoi_phuc(con, sao, str(tmp_path / "an_toan"))
    con.close()
    con = ket_noi(db)
    assert con.execute("SELECT COUNT(*) FROM ban_ghi").fetchone()[0] == 3
    cu = sqlite3.connect(an_toan)                         # bản chép an toàn giữ nguyên 5 bản ghi
    assert cu.execute("SELECT COUNT(*) FROM ban_ghi").fetchone()[0] == 5
    cu.close(); con.close()


def test_tu_choi_file_sai(tmp_path):
    rac = tmp_path / "rac.db"; rac.write_bytes(b"khong phai csdl" * 100)
    with pytest.raises(LoiSaoLuu):
        kiem_tra_file_sao_luu(str(rac))
    khac = str(tmp_path / "khac.db")
    c = sqlite3.connect(khac); c.execute("CREATE TABLE x(a)"); c.commit(); c.close()
    with pytest.raises(LoiSaoLuu):
        kiem_tra_file_sao_luu(khac)
    with pytest.raises(LoiSaoLuu):
        kiem_tra_file_sao_luu(str(tmp_path / "khong_co.db"))


def test_ma_nguon_khong_nhap_thu_vien_mang():
    """Quét mã nguồn ứng dụng: không import thư viện kết nối mạng (kiểm tra bảo mật trước đóng gói)."""
    import ast
    import pathlib
    cam = {"requests", "urllib", "urllib3", "socket", "ssl", "http", "ftplib", "smtplib", "xmlrpc", "webbrowser", "telnetlib", "asyncio", "aiohttp"}
    goc = pathlib.Path(__file__).resolve().parent.parent / "src" / "taisan"
    vi_pham = []
    for f in goc.rglob("*.py"):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            ten = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ""] if isinstance(n, ast.ImportFrom) and n.level == 0 else []
            vi_pham += [f"{f.name}: {t}" for t in ten if t.split(".")[0] in cam]
    assert not vi_pham, vi_pham


def test_nhat_ky_loi_khong_ghi_noi_dung(tmp_path):
    from taisan import nhat_ky_loi
    nhat_ky_loi.cai_dat(str(tmp_path))
    try:
        raise ValueError("DU_LIEU_NHAY_CAM_123")
    except ValueError as e:
        nhat_ky_loi.ghi(e, nguon="thử")
    nd = (tmp_path / "loi_ung_dung.log").read_text(encoding="utf-8")
    assert "ValueError" in nd and "DU_LIEU_NHAY_CAM_123" not in nd
