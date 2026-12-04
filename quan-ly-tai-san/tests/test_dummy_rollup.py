# -*- coding: utf-8 -*-
"""Đối chiếu độc lập: SQL đệ quy (SQLite) so với đáp án Python thuần.
Chạy: pytest -q   (cần: pip install pytest openpyxl)
"""
import csv
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import gen_dummy as g  # noqa: E402

NHOM = {"Tốt": "TOT", "Trung bình": "TB", "Quá niên hạn": "QN_HH", "Hư hỏng": "QN_HH"}


def dung_db():
    import random
    rnd = random.Random(g.SEED)
    dv, dm = g.tao_don_vi(), g.tao_danh_muc()
    recs = g.tao_ban_ghi(dv, dm, rnd)
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE dm(key TEXT PRIMARY KEY, parent TEXT)")
    con.execute("""CREATE TABLE br(unit TEXT, key TEXT, ql INT, kk INT,
                   gia INT, tt TEXT, huy INT)""")
    con.executemany("INSERT INTO dm VALUES(?,?)", [(d[0], d[1]) for d in dm])
    con.executemany("INSERT INTO br VALUES(?,?,?,?,?,?,?)",
                    [(r["ma_don_vi"], r["key_danh_muc"], r["sl_quan_ly"],
                      r["sl_kiem_ke"], r["nguyen_gia_don_vi"],
                      NHOM[r["tinh_trang"]], r["huy"]) for r in recs])
    return con, dm, recs, g.tinh_dap_an(dm, recs)


def test_rollup_sql_khop_dap_an():
    con, dm, recs, dap_an = dung_db()
    # bảng tổ tiên: mỗi nút lá/cha -> tất cả nút con cháu (đệ quy)
    con.execute("""CREATE TABLE anc AS
        WITH RECURSIVE t(anc, node) AS (
            SELECT key, key FROM dm
            UNION ALL
            SELECT t.anc, dm.key FROM t JOIN dm ON dm.parent = t.node)
        SELECT anc, node FROM t""")
    rows = con.execute("""
        SELECT a.anc, b.unit, SUM(b.kk), SUM(b.ql), SUM(b.kk*b.gia), SUM(b.ql*b.gia),
               SUM(CASE WHEN b.tt='TOT' THEN b.kk ELSE 0 END),
               SUM(CASE WHEN b.tt='TB' THEN b.kk ELSE 0 END),
               SUM(CASE WHEN b.tt='QN_HH' THEN b.kk ELSE 0 END)
        FROM br b JOIN anc a ON a.node = b.key
        WHERE b.huy = 0 GROUP BY a.anc, b.unit""").fetchall()
    assert len(rows) == len(dap_an)
    for k, u, kk, ql, ng, ngql, t, tb, qn in rows:
        e = dap_an[(k, u)]
        assert (kk, ql, ng, ngql, t, tb, qn) == (
            e["kiem_ke"], e["quan_ly"], e["nguyen_gia"], e["nguyen_gia_ql"],
            e["TOT"], e["TB"], e["QN_HH"]), (k, u)


def test_cha_bang_tong_con_truc_tiep():
    """A = I+II; I = 1+2; 1 = 1.1+1.2+1.3 trên toàn tỉnh."""
    con, dm, recs, dap_an = dung_db()
    tong = {}
    for (k, u), a in dap_an.items():
        tong[k] = tong.get(k, 0) + a["kiem_ke"]
    con_cua = {}
    for d in dm:
        con_cua.setdefault(d[1], []).append(d[0])
    for cha, cons in con_cua.items():
        if cha:
            assert tong.get(cha, 0) == sum(tong.get(c, 0) for c in cons), cha


def test_chat_luong_khong_am_va_du_tong():
    _, _, _, dap_an = dung_db()
    for e in dap_an.values():
        assert e["TOT"] + e["TB"] + e["QN_HH"] == e["kiem_ke"]
        assert min(e["TOT"], e["TB"], e["QN_HH"]) >= 0


def test_ten_trung_co_hau_to():
    dm = g.tao_danh_muc()
    ten = [d[3] for d in dm if d[4] == 1]
    assert len(ten) == len(set(ten)), "tên danh mục lá không được trùng"
