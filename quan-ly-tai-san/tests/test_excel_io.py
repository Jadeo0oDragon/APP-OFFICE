# -*- coding: utf-8 -*-
"""Mẫu Excel, nhập từ Excel (xem trước, lỗi, chống nhập trùng), xuất ma trận 129 đơn vị."""
import sys
import time
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from taisan.db import ket_noi  # noqa: E402
from taisan.danh_muc import (nap_danh_muc, nap_don_vi, LoiDuLieu, xem_truoc_danh_muc,  # noqa: E402
                             nhap_danh_muc_tu_excel, nhap_don_vi_tu_excel)
from taisan.mau_excel import tao_mau_nhap_lieu, tao_mau_danh_muc, tao_mau_don_vi  # noqa: E402
from taisan.nhap_excel import xem_truoc, nhap_tu_excel, ghi_file_loi  # noqa: E402
from taisan.nhap_lieu import them_ban_ghi  # noqa: E402
from taisan.tong_hop import tong_hop  # noqa: E402
from taisan.xuat_excel import xuat_ma_tran, CHI_SO_TEN  # noqa: E402


@pytest.fixture
def db():
    con = ket_noi()
    nap_danh_muc(con, [{"key": "A", "parent_key": "", "ma_hien_thi": "A", "ten": "Nhóm A"},
                       {"key": "A1", "parent_key": "A", "ma_hien_thi": "1", "ten": "Tài sản một"},
                       {"key": "A2", "parent_key": "A", "ma_hien_thi": "2", "ten": "Tài sản hai"}])
    nap_don_vi(con, [{"ma_don_vi": "U1", "ten": "Đơn vị một", "cap": "xa", "thu_tu": 1},
                     {"ma_don_vi": "U2", "ten": "Đơn vị hai", "cap": "phong", "thu_tu": 2}])
    return con


def file_nhap(duong_dan, dong):
    """Giả lập người dùng điền file mẫu: ghi lại tiêu đề đúng như mẫu."""
    wb = Workbook()
    ws = wb.active
    ws.append(["Đơn vị *", "Danh mục (lá) *", "SL quản lý *", "SL kiểm kê *", "Tình trạng", "Ngày nhập"])
    for r in dong:
        ws.append(r)
    wb.save(duong_dan)


def test_mau_nhap_lieu_co_danh_sach_chon_va_kiem_tra(db, tmp_path):
    p = tmp_path / "mau.xlsx"
    n = tao_mau_nhap_lieu(db, p)
    assert n == {"don_vi": 2, "danh_muc_la": 2}
    wb = load_workbook(p)
    assert wb.sheetnames[:2] == ["Huong dan", "Nhap du lieu"] and wb["DS"].sheet_state == "hidden"
    ws = wb["Nhap du lieu"]
    assert [c.value for c in ws[1]][:3] == ["Mã tài sản", "Tên tài sản", "Danh mục tài sản *"]
    assert [c.value for c in ws[1]][4] == "Nhóm tài sản" and [c.value for c in ws[1]][10] == "Số lượng quản lý *"
    loai = {dv.type for dv in ws.data_validations.dataValidation}
    assert {"list", "whole", "date"} <= loai
    assert wb["DS"]["A2"].value == "U1 – Đơn vị một"
    assert wb["DS"]["B2"].value == "Tài sản một"   # chỉ danh mục lá, chỉ hiện tên (không kèm khóa)
    assert wb["Tra cuu danh muc"]["C2"].value


def test_nhap_theo_nhan_chon_tu_danh_sach_hoac_theo_ten(db, tmp_path):
    p = tmp_path / "n.xlsx"
    file_nhap(p, [["U1 – Đơn vị một", "A1 – Tài sản một", 5, 4, "Tốt", "2026-03-01"],
                  ["đơn vị hai", "tài sản  hai", None, 3, "Hư hỏng", None],
                  ["U1", "A2", 0, 2, None, None]])
    kq = nhap_tu_excel(db, p)
    assert kq == {"da_nhap": 3, "bo_qua": 0}
    t = tong_hop(db)
    assert t[("A", "U1")]["kiem_ke"] == 6 and t[("A", "U2")]["QN_HH"] == 3
    assert t[("A", "U1")]["CHUA_PL"] == 2


def test_xem_truoc_bao_dung_so_dong_excel_va_khong_ghi(db, tmp_path):
    p = tmp_path / "l.xlsx"
    file_nhap(p, [["U1", "A1", 1, 1, "Tốt", None], ["ZZ", "A1", 1, 1, None, None],
                  ["U1", "A", 1, 1, None, None], ["U1", "A1", 1, -2, None, None]])
    kq = xem_truoc(db, p)
    assert (kq["tong"], kq["hop_le"], kq["so_loi"]) == (4, 1, 3)
    assert [n for n, _ in kq["loi"]] == [3, 4, 5]          # số dòng đúng như trong Excel
    assert db.execute("SELECT COUNT(*) FROM ban_ghi").fetchone()[0] == 0
    with pytest.raises(LoiDuLieu):                          # mặc định tất cả hoặc không
        nhap_tu_excel(db, p)
    assert db.execute("SELECT COUNT(*) FROM ban_ghi").fetchone()[0] == 0
    assert nhap_tu_excel(db, p, bo_qua_dong_loi=True) == {"da_nhap": 1, "bo_qua": 3}
    f = tmp_path / "loi.xlsx"
    ghi_file_loi(kq["loi"], f)
    assert load_workbook(f).active.max_row == 4


def test_chan_nhap_trung_file(db, tmp_path):
    p = tmp_path / "n.xlsx"
    file_nhap(p, [["U1", "A1", 1, 5, "Tốt", None]])
    nhap_tu_excel(db, p)
    with pytest.raises(LoiDuLieu) as e:
        nhap_tu_excel(db, p)
    assert "NHÂN ĐÔI" in str(e.value)
    nhap_tu_excel(db, p, cho_phep_nhap_lai=True)            # chủ động cho phép
    assert tong_hop(db)[("A", "U1")]["kiem_ke"] == 10


def test_thieu_cot_bat_buoc(db, tmp_path):
    wb = Workbook(); wb.active.append(["Cột lạ"]); wb.save(tmp_path / "x.xlsx")
    with pytest.raises(LoiDuLieu):
        xem_truoc(db, tmp_path / "x.xlsx")


def test_danh_muc_mau_xuat_sua_nhap_lai(db, tmp_path):
    p = tmp_path / "dm.xlsx"
    assert tao_mau_danh_muc(db, p, kem_du_lieu=True) == 3
    wb = load_workbook(p)
    ws = wb["Danh muc"]
    ws["D3"] = "Tài sản một (đổi tên)"                      # sửa tên A1
    ws.append(["A3", "A", "3", "Tài sản ba mới", None])     # thêm mới
    wb.save(p)
    kq = nhap_danh_muc_tu_excel(db, p)
    assert kq == {"moi": 1, "cap_nhat": 3}
    assert db.execute("SELECT ten FROM danh_muc WHERE key='A1'").fetchone()[0] == "Tài sản một (đổi tên)"
    assert db.execute("SELECT la_la FROM danh_muc WHERE key='A3'").fetchone()[0] == 1
    tt = {k: t for k, t in db.execute("SELECT key,thu_tu FROM danh_muc")}
    assert tt["A"] < tt["A1"] < tt["A2"] < tt["A3"]          # giữ thứ tự; cha trước con (số thứ tự được đánh lại theo cây)


def test_danh_muc_loi_xem_truoc_khong_ghi(db, tmp_path):
    them_ban_ghi(db, [{"ma_don_vi": "U1", "key_danh_muc": "A1", "sl_quan_ly": 1, "sl_kiem_ke": 1}])
    p = tmp_path / "dm.xlsx"
    tao_mau_danh_muc(db, p, kem_du_lieu=True)
    wb = load_workbook(p); ws = wb["Danh muc"]
    ws.append(["B", "", "B", "Nhóm B", None])
    ws.append(["B", "", "B", "Nhóm B lặp", None])           # trùng khóa
    ws.append(["B1", "KHONG_CO", "1", "Mồ côi", None])      # thiếu cha
    ws.append(["A1X", "A1", "1.1", "Con của A1", None])     # A1 đã có bản ghi -> không thành dòng tổng
    ws.append(["", "", "", "", None])
    wb.save(p)
    kq = xem_truoc_danh_muc(db, p)
    txt = " | ".join(kq["loi"])
    assert "Trùng key" in txt and "Thiếu danh mục cha" in txt and "đã có bản ghi" in txt
    with pytest.raises(LoiDuLieu):
        nhap_danh_muc_tu_excel(db, p)
    assert db.execute("SELECT COUNT(*) FROM danh_muc").fetchone()[0] == 3


def test_don_vi_mau_va_nhap(db, tmp_path):
    p = tmp_path / "dv.xlsx"
    assert tao_mau_don_vi(db, p, kem_du_lieu=True) == 2
    wb = load_workbook(p); ws = wb["Don vi"]
    ws.append(["U3", "Đơn vị ba", "xa", 3, "Nhóm 1"])
    wb.save(p)
    assert nhap_don_vi_tu_excel(db, p) == {"moi": 1, "cap_nhat": 2}
    ws.append(["U4", "Sai cấp", "huyen", 4, None]); wb.save(p)
    with pytest.raises(LoiDuLieu):
        nhap_don_vi_tu_excel(db, p)


# ---------- Xuất Excel quy mô lớn ----------
@pytest.fixture(scope="module")
def db_lon():
    """129 đơn vị (102 xã + 27 phòng), ~1.600 dòng danh mục, 30.000 bản ghi giả."""
    import random
    rnd = random.Random(11)
    con = ket_noi()
    rows = []
    for g in range(4):
        rows.append({"key": f"G{g}", "parent_key": "", "ma_hien_thi": "ABCD"[g], "ten": f"Nhóm {g}"})
        for m in range(5):
            rows.append({"key": f"G{g}M{m}", "parent_key": f"G{g}", "ma_hien_thi": str(m + 1), "ten": f"Mục {g}.{m}"})
            for l in range(6):
                rows.append({"key": f"G{g}M{m}L{l}", "parent_key": f"G{g}M{m}", "ma_hien_thi": str(l + 1), "ten": f"Loại {g}.{m}.{l}"})
                for t in range(12):
                    rows.append({"key": f"G{g}M{m}L{l}T{t}", "parent_key": f"G{g}M{m}L{l}",
                                 "ma_hien_thi": f"{l+1}.{t+1}", "ten": f"Tài sản giả {g}.{m}.{l}.{t}"})
    nap_danh_muc(con, rows)
    dv = [{"ma_don_vi": f"X{i:03d}", "ten": f"Xã giả {i}", "cap": "xa", "thu_tu": i,
           "nhom_dia_ban": f"Nhóm địa bàn {1 + i // 35}"} for i in range(1, 103)]
    dv += [{"ma_don_vi": f"P{i:03d}", "ten": f"Phòng giả {i}", "cap": "phong", "thu_tu": 200 + i,
            "nhom_dia_ban": "Khối phòng"} for i in range(1, 28)]
    nap_don_vi(con, dv)
    la = [r["key"] for r in rows if "T" in r["key"]]
    them_ban_ghi(con, [{"ma_don_vi": rnd.choice(dv)["ma_don_vi"], "key_danh_muc": rnd.choice(la),
                        "sl_quan_ly": 3, "sl_kiem_ke": rnd.randint(1, 9), "nguyen_gia_don_vi": 1000,
                        "tinh_trang": rnd.choice(["Tốt", "Trung bình", "Hư hỏng", None]),
                        "ngay_nhap": "2026-03-01"} for _ in range(30000)])
    return con


def test_xuat_129_don_vi_dung_so_va_du_nhanh(db_lon, tmp_path):
    p = tmp_path / "tinh.xlsx"
    t0 = time.time()
    st = xuat_ma_tran(db_lon, p, pham_vi="ca_hai", chi_so=("kiem_ke", "TOT"))
    assert time.time() - t0 < 30          # mục tiêu < 10 giây (CHƯA KIỂM CHỨNG trên máy văn phòng)
    assert st["so_dong"] == 1584 and st["so_sheet"] == 2
    kq = tong_hop(db_lon)
    wb = load_workbook(p, read_only=True)
    ws = wb["SL kiem ke"]
    rows = list(ws.iter_rows(min_row=3, values_only=True))
    td = rows[0]
    assert td[0] == "STT" and "TỔNG TỈNH" in td and "Tổng cấp xã" in td and "Tổng cấp phòng" in td
    cot_tinh = td.index("TỔNG TỈNH")
    # dòng đầu tiên sau tiêu đề = nhóm gốc G0: so khớp với bộ tổng hợp
    g0 = rows[1]
    ex = sum(v["kiem_ke"] for (k, u), v in kq.items() if k == "G0")
    assert g0[cot_tinh] == ex
    ix = td.index("Xã giả 5")
    assert (g0[ix] or 0) == kq.get(("G0", "X005"), {}).get("kiem_ke", 0)
    # tổng xã + tổng phòng = tổng tỉnh với mọi dòng
    ic_xa, ic_ph = td.index("Tổng cấp xã"), td.index("Tổng cấp phòng")
    for r in rows[1:200]:
        assert r[ic_xa] + r[ic_ph] == r[cot_tinh]
    ws2 = wb["Tot"]
    r2 = list(ws2.iter_rows(min_row=4, max_row=4, values_only=True))[0]
    assert r2[list(list(ws2.iter_rows(min_row=3, max_row=3, values_only=True))[0]).index("TỔNG TỈNH")] == \
        sum(v["TOT"] for (k, u), v in kq.items() if k == "G0")
    wb.close()


def test_xuat_pham_vi_xa_chi_co_cot_xa(db_lon, tmp_path):
    p = tmp_path / "xa.xlsx"
    xuat_ma_tran(db_lon, p, pham_vi="xa", chi_so=("kiem_ke",))
    td = list(load_workbook(p, read_only=True)["SL kiem ke"].iter_rows(min_row=3, max_row=3, values_only=True))[0]
    assert "Xã giả 102" in td and "Phòng giả 1" not in td and "TỔNG CỘNG" in td
    assert td.count("TỔNG TỈNH") == 0


def test_tien_do_va_dong_bang(db_lon, tmp_path):
    goi = []
    xuat_ma_tran(db_lon, tmp_path / "a.xlsx", pham_vi="xa", chi_so=("kiem_ke",),
                 tien_do=lambda a, b: goi.append((a, b)))
    assert goi[-1][0] == goi[-1][1] and len(goi) > 3
    ws = load_workbook(tmp_path / "a.xlsx")["SL kiem ke"]
    assert ws.freeze_panes == "D4"
    assert ws.page_setup.orientation == "landscape" and ws.page_setup.paperSize == 8


# ---------- Đơn vị tính ----------
def test_don_vi_tinh_nhap_xuat_va_hien_trong_ma_tran(db, tmp_path):
    p = tmp_path / "dm.xlsx"
    tao_mau_danh_muc(db, p, kem_du_lieu=True)
    wb = load_workbook(p); ws = wb["Danh muc"]
    assert [c.value for c in ws[1]][:5] == ["Mã danh mục (khóa) *", "Mã cha", "STT hiển thị",
                                            "Tên danh mục *", "Đơn vị tính"]
    for r in range(2, ws.max_row + 1):
        if ws.cell(r, 1).value == "A1":
            ws.cell(r, 5).value = "Khẩu"
    wb.save(p)
    nhap_danh_muc_tu_excel(db, p)
    assert db.execute("SELECT don_vi_tinh FROM danh_muc WHERE key='A1'").fetchone()[0] == "Khẩu"
    assert db.execute("SELECT don_vi_tinh FROM danh_muc WHERE key='A2'").fetchone()[0] is None
    x = tmp_path / "mt.xlsx"
    xuat_ma_tran(db, x, pham_vi="xa", chi_so=("kiem_ke",))
    rows = list(load_workbook(x, read_only=True)["SL kiem ke"].iter_rows(min_row=3, values_only=True))
    assert rows[0][2] == "ĐVT" and [r[2] or "" for r in rows[1:]] == ["", "Khẩu", ""]


def test_nang_cap_csdl_cu_them_cot_don_vi_tinh(tmp_path):
    import sqlite3
    f = tmp_path / "cu.db"
    c = sqlite3.connect(f)
    c.execute("CREATE TABLE danh_muc(key TEXT PRIMARY KEY, parent_key TEXT, ma_hien_thi TEXT NOT NULL DEFAULT '',"
              " ten TEXT NOT NULL, la_la INTEGER NOT NULL DEFAULT 0, thu_tu INTEGER NOT NULL DEFAULT 0,"
              " ngung_dung INTEGER NOT NULL DEFAULT 0)")
    c.execute("INSERT INTO danh_muc(key,ten,la_la) VALUES('X','Cũ',1)")
    c.commit(); c.close()
    con = ket_noi(str(f))
    assert con.execute("SELECT ten, don_vi_tinh FROM danh_muc").fetchone()[:] == ("Cũ", None)


def test_go_mot_phan_ten_khong_dau_tu_khop_va_bao_goi_y(db, tmp_path):
    p = tmp_path / "g.xlsx"
    file_nhap(p, [["don vi mot", "tai san mot", 1, 1, "Tốt", None],       # không dấu; gõ tên đơn vị một phần
                  ["U2", "hai tai", 1, 1, "Tốt", None],              # nhiều từ, thứ tự bất kỳ
                  ["U1", "tài sản", 1, 1, "Tốt", None],              # khớp 2 mục -> lỗi kèm gợi ý
                  ["U1", "khong co", 1, 1, "Tốt", None]])            # không khớp gì -> lỗi như cũ
    kq = xem_truoc(db, p)
    assert (kq["tong"], kq["hop_le"]) == (4, 2)
    dong3 = dict(kq["loi"])[4]
    assert "khớp 2 mục" in dong3 and "Tài sản một" in dong3 and "Tài sản hai" in dong3
    assert 5 in dict(kq["loi"])
