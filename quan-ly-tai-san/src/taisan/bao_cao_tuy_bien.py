"""Báo cáo tùy biến: (1) tự dựng báo cáo (chọn danh mục, đơn vị, chỉ số) và lưu thành mẫu;
(2) điền số liệu vào file Excel mẫu có ô giữ chỗ dạng {{Danh mục|Chỉ số|Đơn vị}}.

Chỉ số: SL quản lý, SL kiểm kê, Chênh lệch (= kiểm kê - quản lý), Nguyên giá, Giá trị còn lại.
Nhà/đất/công trình kiến trúc vẫn được tính như mọi tài sản khác; danh mục không có dữ liệu thì để trống.
Số liệu thiếu (chưa nhập giá trị còn lại) tính là 0 và được cảnh báo, không đoán."""
import json
import re

import xlsxwriter
from openpyxl import load_workbook

from .danh_muc import bo_dau, chuan_hoa_ten, tim_theo_goi_y
from .tong_hop import _dieu_kien

# khóa -> (nhãn, biểu thức SQL trên bảng b = ban_ghi)
_GT_KK = "IFNULL(COALESCE(b.gia_tri_kk_con_lai_don_vi, b.nguyen_gia_don_vi - b.hao_mon_luy_ke_don_vi),0)"
CHI_SO = {
    "quan_ly": ("SL quản lý", "SUM(b.sl_quan_ly)"),
    "kiem_ke": ("SL kiểm kê", "SUM(b.sl_kiem_ke)"),
    "chenh_lech": ("Chênh lệch (KK - QL)", "SUM(b.sl_kiem_ke) - SUM(b.sl_quan_ly)"),
    "nguyen_gia": ("Nguyên giá", "SUM(b.sl_kiem_ke * IFNULL(b.nguyen_gia_don_vi,0))"),
    "gtcl": ("Giá trị còn lại", f"SUM(b.sl_kiem_ke * {_GT_KK})"),
}
# cách người dùng gọi chỉ số trong ô giữ chỗ (đã bỏ dấu, chữ thường)
_BIEU_DANH = {
    "sl quan ly": "quan_ly", "so luong quan ly": "quan_ly", "quan ly": "quan_ly",
    "sl kiem ke": "kiem_ke", "so luong kiem ke": "kiem_ke", "kiem ke": "kiem_ke",
    "chenh lech": "chenh_lech", "nguyen gia": "nguyen_gia",
    "gia tri con lai": "gtcl", "gtcl": "gtcl", "con lai": "gtcl",
}
TIEN_TO_MAU = "mau_bc."


def tim_chi_so(text):
    t = bo_dau(chuan_hoa_ten(text)).lower()
    if t in _BIEU_DANH:
        return _BIEU_DANH[t]
    if t in CHI_SO:
        return t
    raise ValueError(f"Chỉ số '{text}' không hợp lệ. Dùng: " + ", ".join(v[0] for v in CHI_SO.values()))


def _ds_dm(con):
    return [(r[0], r[1]) for r in con.execute("SELECT key, ten FROM danh_muc WHERE ngung_dung=0")]


def _ds_dv(con):
    return [(r[0], r[1]) for r in con.execute("SELECT ma_don_vi, ten FROM don_vi WHERE ngung_dung=0")]


def tim_danh_muc(con, text):
    k = tim_theo_goi_y(text, _ds_dm(con), "danh mục")
    if k is None:
        raise ValueError(f"Không tìm thấy danh mục '{text}'")
    return k


def tim_don_vi(con, text):
    t = chuan_hoa_ten(text)
    if con.execute("SELECT 1 FROM don_vi WHERE ma_don_vi=?", (t,)).fetchone():
        return t
    k = tim_theo_goi_y(t, _ds_dv(con), "đơn vị")
    if k is None:
        raise ValueError(f"Không tìm thấy đơn vị '{text}'")
    return k


def tinh(con, keys_dm, chi_so, ds_don_vi=None, **loc):
    """-> {(key_danh_muc, ma_don_vi): {chi_so: giá trị}}; mỗi danh mục gồm cả các danh mục con."""
    chi_so = list(chi_so)
    for c in chi_so:
        if c not in CHI_SO:
            raise ValueError(f"Chỉ số không hợp lệ: {c}")
    if not keys_dm or not chi_so:
        return {}
    where, p = _dieu_kien(pham_vi="ca_hai", ds_don_vi=ds_don_vi, **loc)
    ph = ",".join("?" * len(keys_dm))
    cot = ", ".join(CHI_SO[c][1] for c in chi_so)
    sql = f"""
    WITH RECURSIVE t(anc, node) AS (
        SELECT key, key FROM danh_muc WHERE key IN ({ph})
        UNION ALL
        SELECT t.anc, c.key FROM t JOIN danh_muc c ON c.parent_key = t.node)
    SELECT t.anc, b.ma_don_vi, {cot}
    FROM ban_ghi b JOIN don_vi d ON d.ma_don_vi=b.ma_don_vi JOIN t ON t.node=b.key_danh_muc
    WHERE {where} GROUP BY t.anc, b.ma_don_vi"""
    return {(r[0], r[1]): dict(zip(chi_so, [x or 0 for x in r[2:]]))
            for r in con.execute(sql, list(keys_dm) + p)}


def canh_bao_thieu_gtcl(con, ds_don_vi=None, **loc):
    where, p = _dieu_kien(pham_vi="ca_hai", ds_don_vi=ds_don_vi, **loc)
    n = con.execute(f"""SELECT COUNT(*) FROM ban_ghi b JOIN don_vi d ON d.ma_don_vi=b.ma_don_vi
        WHERE {where} AND b.gia_tri_kk_con_lai_don_vi IS NULL AND b.hao_mon_luy_ke_don_vi IS NULL""", p).fetchone()[0]
    return [f"{n} bản ghi chưa có giá trị quản lý còn lại: cột 'Giá trị còn lại' tính là 0 cho các bản ghi này "
            "(cần bổ sung, app không tự đoán)."] if n else []


# ---------------------------------------------------------------- mẫu đã lưu
def luu_mau(con, ten, cau_hinh):
    """cau_hinh: {danh_muc:[key], don_vi:[ma] (rỗng=tất cả), chi_so:[...], bo_cuc:'dm_hang'|'dv_hang', tieu_de:str}"""
    ten = chuan_hoa_ten(ten)
    if not ten:
        raise ValueError("Cần đặt tên mẫu báo cáo")
    from .cau_hinh import dat
    dat(con, TIEN_TO_MAU + ten, json.dumps(cau_hinh, ensure_ascii=False))


def ds_mau(con):
    return sorted(r[0][len(TIEN_TO_MAU):] for r in
                  con.execute("SELECT khoa FROM cau_hinh WHERE khoa LIKE ?", (TIEN_TO_MAU + "%",)))


def doc_mau(con, ten):
    r = con.execute("SELECT gia_tri FROM cau_hinh WHERE khoa=?", (TIEN_TO_MAU + ten,)).fetchone()
    if not r:
        raise ValueError(f"Không có mẫu '{ten}'")
    return json.loads(r[0])


def xoa_mau(con, ten):
    with con:
        con.execute("DELETE FROM cau_hinh WHERE khoa=?", (TIEN_TO_MAU + ten,))
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES('xoa_mau_bao_cao',?)", (ten,))


# ---------------------------------------------------------------- xuất báo cáo tự dựng
def xuat_tuy_bien(con, duong_dan, cau_hinh, **loc):
    """Xuất Excel theo cau_hinh. Trả dict(so_dong, canh_bao)."""
    keys = list(cau_hinh.get("danh_muc") or [])
    chi_so = list(cau_hinh.get("chi_so") or [])
    if not keys:
        raise ValueError("Chưa chọn danh mục tài sản")
    if not chi_so:
        raise ValueError("Chưa chọn chỉ số")
    ds_dv = list(cau_hinh.get("don_vi") or [])
    ten_dm = dict(con.execute("SELECT key, ten FROM danh_muc"))
    ten_dv = dict(con.execute("SELECT ma_don_vi, ten FROM don_vi"))
    if not ds_dv:
        ds_dv = [r[0] for r in con.execute("SELECT ma_don_vi FROM don_vi WHERE ngung_dung=0 ORDER BY cap, thu_tu, ma_don_vi")]
    kq = tinh(con, keys, chi_so, ds_dv, **loc)
    canh_bao = canh_bao_thieu_gtcl(con, ds_dv, **loc) if "gtcl" in chi_so else []
    wb = xlsxwriter.Workbook(str(duong_dan))
    ws = wb.add_worksheet("Bao cao")
    f_tt = wb.add_format({"bold": True, "font_size": 14, "align": "center"})
    f_td = wb.add_format({"bold": True, "text_wrap": True, "align": "center", "valign": "vcenter",
                          "bg_color": "#D9E1F2", "border": 1})
    f_ch = wb.add_format({"border": 1})
    f_so = wb.add_format({"border": 1, "num_format": "#,##0;-#,##0;\"\""})
    f_tong = wb.add_format({"border": 1, "bold": True, "bg_color": "#E2EFDA", "num_format": "#,##0;-#,##0;\"\""})
    nhan = {c: CHI_SO[c][0] for c in chi_so}
    dv_hang = cau_hinh.get("bo_cuc") == "dv_hang"
    hang_ten = [(u, ten_dv.get(u, u)) for u in ds_dv] if dv_hang else [(k, ten_dm.get(k, k)) for k in keys]
    cot_ten = [(k, ten_dm.get(k, k)) for k in keys] if dv_hang else [(u, ten_dv.get(u, u)) for u in ds_dv]
    cot_ten = cot_ten + [(None, "TỔNG")]
    ws.merge_range(0, 0, 0, max(1, len(cot_ten) * len(chi_so)),
                   cau_hinh.get("tieu_de") or "BÁO CÁO TỔNG HỢP", f_tt)
    ws.merge_range(2, 0, 3, 0, "Đơn vị" if dv_hang else "Danh mục tài sản", f_td)
    c = 1
    for ma, ten in cot_ten:
        if len(chi_so) > 1:
            ws.merge_range(2, c, 2, c + len(chi_so) - 1, ten, f_td)
            for j, cs in enumerate(chi_so):
                ws.write(3, c + j, nhan[cs], f_td)
        else:
            ws.merge_range(2, c, 3, c, f"{ten} – {nhan[chi_so[0]]}", f_td)
        c += len(chi_so)
    ws.set_row(2, 42)
    ws.set_column(0, 0, 40)
    ws.set_column(1, c, 13)
    ws.freeze_panes(4, 1)

    def gt(h, cot, cs):
        if cot is None:                                   # cột/hàng TỔNG
            return sum(v.get(cs, 0) for (kk, uu), v in kq.items() if (uu == h if dv_hang else kk == h))
        k, u = (cot, h) if dv_hang else (h, cot)
        return kq.get((k, u), {}).get(cs, 0)

    r = 4
    for h, ten in hang_ten:
        ws.write(r, 0, ten, f_ch)
        c = 1
        for cot, _ in cot_ten:
            for cs in chi_so:
                ws.write_number(r, c, gt(h, cot, cs), f_tong if cot is None else f_so)
                c += 1
        r += 1
    ws.set_landscape(); ws.set_paper(8); ws.fit_to_pages(1, 0); ws.repeat_rows(2, 3)
    wb.close()
    return {"so_dong": len(hang_ten), "canh_bao": canh_bao}


# ---------------------------------------------------------------- điền mẫu Excel có ô giữ chỗ
_RE = re.compile(r"\{\{([^{}]*)\}\}")


def _gia_tri_o(con, cache, noi_dung, loc):
    phan = [x.strip() for x in noi_dung.split("|")]
    if len(phan) not in (2, 3):
        raise ValueError(f"Ô giữ chỗ '{{{{{noi_dung}}}}}' cần dạng {{{{Danh mục|Chỉ số|Đơn vị}}}} (Đơn vị có thể bỏ = tổng tất cả)")
    key = tim_danh_muc(con, phan[0])
    cs = tim_chi_so(phan[1])
    dv = None
    if len(phan) == 3 and phan[2] and bo_dau(phan[2]).lower() not in ("*", "tong", "tat ca"):
        dv = tim_don_vi(con, phan[2])
    ck = (key, cs, dv)
    if ck not in cache:
        kq = tinh(con, [key], [cs], [dv] if dv else None, **loc)
        cache[ck] = sum(v.get(cs, 0) for v in kq.values())
    return cache[ck], cs


def dien_mau_excel(con, mau, dau_ra, **loc):
    """Đọc file mẫu .xlsx, thay mọi ô {{...}} bằng số liệu, lưu ra dau_ra (mẫu gốc giữ nguyên).
    Ô chỉ chứa đúng 1 ô giữ chỗ -> ghi số; ô lẫn chữ -> thay vào chuỗi. Trả dict(so_o, loi, canh_bao)."""
    wb = load_workbook(mau)
    cache, loi, so_o, dung_gtcl = {}, [], 0, False
    for ws in wb.worksheets:
        for hang in ws.iter_rows():
            for o in hang:
                if not isinstance(o.value, str) or "{{" not in o.value:
                    continue
                ms = list(_RE.finditer(o.value))
                if not ms:
                    continue
                try:
                    if len(ms) == 1 and ms[0].group(0) == o.value.strip():
                        v, cs = _gia_tri_o(con, cache, ms[0].group(1), loc)
                        o.value = v
                        dung_gtcl |= cs == "gtcl"
                    else:
                        def thay(m):
                            v, cs = _gia_tri_o(con, cache, m.group(1), loc)
                            return f"{v:,.0f}".replace(",", ".")
                        o.value = _RE.sub(thay, o.value)
                    so_o += 1
                except ValueError as e:
                    loi.append(f"{ws.title}!{o.coordinate}: {e}")
                    o.value = None
    wb.save(dau_ra)
    canh = canh_bao_thieu_gtcl(con, None, **loc) if dung_gtcl else []
    return {"so_o": so_o, "loi": loi, "canh_bao": canh}


def tao_bang_tra_cuu(con, duong_dan):
    """Bảng tra cứu cho người tự dựng mẫu mới: danh mục / đơn vị / chỉ số hợp lệ kèm sẵn chuỗi {{…}} để sao chép vào ô mẫu.
    Chỉ chứa tên danh mục và đơn vị của CSDL hiện tại, không có số liệu."""
    wb = xlsxwriter.Workbook(str(duong_dan))
    b = wb.add_format({"bold": True, "bg_color": "#DDEBF7", "border": 1})
    w = wb.add_worksheet("Cach dung")
    w.set_column(0, 0, 110)
    for i, t in enumerate([
        "CÁCH TẠO MẪU BÁO CÁO MỚI",
        "1. Mở Excel, dựng biểu mẫu theo yêu cầu (tiêu đề, cột, dòng, định dạng, chữ ký…) và lưu thành file .xlsx.",
        "2. Ở ô cần số liệu, dán chuỗi {{Danh mục|Chỉ số|Đơn vị}} lấy từ các sheet bên cạnh (cột 'Chuỗi dán vào ô').",
        "3. Bỏ phần |Đơn vị hoặc gõ * để lấy tổng tất cả đơn vị; chọn nhóm cha để lấy tổng các mục con.",
        "4. Trong app: Xuất báo cáo > 5. Báo cáo tùy biến > 'Điền mẫu Excel có ô {{…}}…', chọn file mẫu rồi nơi lưu.",
        "5. Ô sai tên sẽ được để trống và liệt kê lỗi; file mẫu gốc không bị sửa. Công thức Excel trong mẫu được giữ nguyên.",
        "6. Chỉ số hợp lệ: " + "; ".join(n for n, _ in CHI_SO.values()) + "."]):
        w.write(i, 0, t, b if i == 0 else None)
    ws = wb.add_worksheet("Danh muc")
    ws.write_row(0, 0, ["Mã hiển thị", "Tên danh mục", "Là danh mục cấp cuối", "ĐVT", "Chuỗi dán vào ô (SL kiểm kê, tất cả đơn vị)"], b)
    for i, (ma, ten, la, dvt) in enumerate(con.execute(
            "SELECT IFNULL(ma_hien_thi,''), ten, la_la, IFNULL(don_vi_tinh,'') FROM danh_muc WHERE ngung_dung=0 ORDER BY thu_tu, key"), 1):
        ws.write_row(i, 0, [ma, ten, "Có" if la else "Không", dvt, "{{%s|SL kiểm kê}}" % ten])
    ws.set_column(0, 0, 14); ws.set_column(1, 1, 60); ws.set_column(2, 3, 18); ws.set_column(4, 4, 70)
    wd = wb.add_worksheet("Don vi")
    wd.write_row(0, 0, ["Mã đơn vị", "Tên đơn vị", "Cấp", "Chuỗi dán vào ô (ví dụ cho danh mục đầu tiên)"], b)
    dm1 = con.execute("SELECT ten FROM danh_muc WHERE ngung_dung=0 ORDER BY thu_tu, key LIMIT 1").fetchone()
    dm1 = dm1[0] if dm1 else "Tên danh mục"
    for i, (m, t, c) in enumerate(con.execute("SELECT ma_don_vi, ten, cap FROM don_vi WHERE ngung_dung=0 ORDER BY (cap='phong'), thu_tu, ma_don_vi"), 1):
        wd.write_row(i, 0, [m, t, "Cấp xã" if c == "xa" else "Cấp phòng", "{{%s|SL kiểm kê|%s}}" % (dm1, m)])
    wd.set_column(0, 0, 14); wd.set_column(1, 1, 50); wd.set_column(2, 2, 12); wd.set_column(3, 3, 70)
    wc = wb.add_worksheet("Chi so")
    wc.write_row(0, 0, ["Chỉ số", "Cách tính"], b)
    for i, (n, _) in enumerate(CHI_SO.values(), 1):
        wc.write_row(i, 0, [n, {"SL quản lý": "Tổng số lượng quản lý", "SL kiểm kê": "Tổng số lượng kiểm kê",
                                "Chênh lệch (KK - QL)": "Kiểm kê trừ quản lý", "Nguyên giá": "Số lượng kiểm kê × đơn giá",
                                "Giá trị còn lại": "Số lượng kiểm kê × giá trị còn lại"}.get(n, "")])
    wc.set_column(0, 1, 40)
    wb.close()


def tao_mau_excel_gia_lap(duong_dan, vi_du):
    """Sinh file mẫu có ô giữ chỗ để người dùng tham khảo. vi_du: [(danh mục, chỉ số, đơn vị)] (tên GIẢ ĐỊNH)."""
    wb = xlsxwriter.Workbook(str(duong_dan))
    ws = wb.add_worksheet("Mau")
    b = wb.add_format({"bold": True})
    ws.write(0, 0, "MẪU BÁO CÁO – ô viết trong hai dấu ngoặc nhọn kép theo dạng Danh mục | Chỉ số | Đơn vị (xem cột Giá trị) sẽ được thay bằng số liệu; bỏ Đơn vị = tổng tất cả", b)
    ws.write_row(2, 0, ["Danh mục", "Chỉ số", "Đơn vị", "Giá trị"], b)
    for i, (dm, cs, dv) in enumerate(vi_du, 3):
        ws.write_row(i, 0, [dm, cs, dv])
        ws.write(i, 3, "{{%s|%s|%s}}" % (dm, cs, dv))
    ws.set_column(0, 3, 30)
    wb.close()
