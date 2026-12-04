# -*- coding: utf-8 -*-
"""Xuất ma trận danh mục x đơn vị ra Excel cho SỐ LƯỢNG LỚN (vd 129 đơn vị, hàng nghìn dòng).
Dùng xlsxwriter chế độ constant_memory: ghi tuần tự từng dòng nên RAM gần như không đổi.
Ô là GIÁ TRỊ đã tính bằng SQL (nhanh, không sinh hàng trăm nghìn công thức); tổng nhóm/tổng cột
cũng là giá trị. Mỗi chỉ số 1 sheet (không xếp cạnh nhau) để bảng không phình quá rộng.
Hỗ trợ đọc: đóng băng cột mã/tên + dòng tiêu đề, nhóm dòng theo cấp cây (thu gọn được), ô 0 để trống.
Hỗ trợ IN nhiều cột (vd 64 đơn vị): độ rộng cột tự khớp độ dài số lớn nhất, tên đơn vị xoay dọc,
tự chia trang ngang theo khổ giấy (ưu tiên ngắt sau cột tổng nhóm), lặp cột tên + dòng tiêu đề mỗi trang."""
import math

import xlsxwriter

from .tong_hop import tong_hop

CHI_SO_TEN = {
    "kiem_ke": "SL kiểm kê", "quan_ly": "SL quản lý", "chenh_lech": "Chênh lệch (KK - QL)",
    "nguyen_gia": "Nguyên giá", "TOT": "Tốt", "TB": "Trung bình",
    "QN_HH": "Quá niên hạn - Hư hỏng", "CHUA_PL": "Chưa phân loại"}
TEN_SHEET = {"kiem_ke": "SL kiem ke", "quan_ly": "SL quan ly", "chenh_lech": "Chenh lech",
             "nguyen_gia": "Nguyen gia", "TOT": "Tot", "TB": "Trung binh",
             "QN_HH": "Qua nien han-Hu hong", "CHUA_PL": "Chua phan loai"}
TIEU_DE_PHAM_VI = {"xa": "CẤP XÃ", "phong": "CẤP PHÒNG", "ca_hai": "TOÀN TỈNH (XÃ + PHÒNG)"}


def _cay_theo_thu_tu(con):
    """DFS theo thu_tu: list (key, ma_hien_thi, ten, cap_do, la_la, don_vi_tinh), bỏ nút ngừng dùng."""
    rows = con.execute("""SELECT key,parent_key,ma_hien_thi,ten,la_la,thu_tu,IFNULL(don_vi_tinh,"")
                          FROM danh_muc WHERE ngung_dung=0 ORDER BY thu_tu, key""").fetchall()
    con_cua = {}
    for r in rows:
        con_cua.setdefault(r[1], []).append(r)
    out = []

    def di(p, d):
        for r in con_cua.get(p, []):
            out.append((r[0], r[2], r[3], d, r[4], r[6]))
            di(r[0], d + 1)
    di(None, 0)
    return out


def _cot_don_vi(con, pham_vi, ds_don_vi=None):
    """Danh sách cột: ('dv', ma, ten) | ('nhom', ten, [ma...]) | ('tong', nhan, [ma...])."""
    cap = ["xa", "phong"] if pham_vi == "ca_hai" else [pham_vi]
    cot, tat_ca = [], []
    for c in cap:
        dvs = con.execute("""SELECT ma_don_vi, ten, IFNULL(nhom_dia_ban,'') FROM don_vi
                             WHERE ngung_dung=0 AND cap=? ORDER BY thu_tu, ma_don_vi""", (c,)).fetchall()
        if ds_don_vi:                                     # chỉ giữ các đơn vị được chọn
            chon = set(ds_don_vi)
            dvs = [d for d in dvs if d[0] in chon]
        theo_nhom, thu_tu_nhom = {}, []
        for m, t, n in dvs:
            theo_nhom.setdefault(n, []).append(m)
            if n not in thu_tu_nhom:
                thu_tu_nhom.append(n)
        for n in thu_tu_nhom:
            for m, t, nn in dvs:
                if nn == n:
                    cot.append(("dv", m, t))
            if n:                                         # chỉ chèn tổng nhóm khi có nhóm
                cot.append(("nhom", f"Tổng {n}", theo_nhom[n]))
        if pham_vi == "ca_hai":
            cot.append(("tong", "Tổng cấp xã" if c == "xa" else "Tổng cấp phòng", [m for m, _, _ in dvs]))
        tat_ca += [m for m, _, _ in dvs]
    cot.append(("tong", "TỔNG TỈNH" if pham_vi == "ca_hai" else "TỔNG CỘNG", tat_ca))
    return cot


def _gia_tri(kq, key, u, chi_so):
    v = kq.get((key, u))
    if not v:
        return 0
    return v["kiem_ke"] - v["quan_ly"] if chi_so == "chenh_lech" else v[chi_so]


KHO_GIAY = {"A3": (8, 400.0), "A4": (9, 277.0)}   # (mã giấy xlsxwriter, bề ngang in được, mm, lề hẹp)


def _px(w):
    """Độ rộng cột (ký tự Excel) -> mm."""
    return (w * 7 + 5) / 96 * 25.4


def chia_trang_ngang(do_rong_cot, la_cuoi_nhom, mm_kha_dung, so_cot_co_dinh_mm, toi_da_cot=None):
    """Trả danh sách chỉ số cột (trong dãy cột dữ liệu) bắt đầu trang mới.
    Tham lam: nhồi cột vào trang tới khi hết chỗ; nếu trong 30% cuối trang có ranh giới nhóm
    thì ngắt ở đó. Mỗi trang đã trừ phần cột mã/tên lặp lại."""
    cho = mm_kha_dung - so_cot_co_dinh_mm
    ngat, i, n = [], 0, len(do_rong_cot)
    while i < n:
        tong, j, tot = 0.0, i, None
        while j < n and tong + _px(do_rong_cot[j]) <= cho and (not toi_da_cot or j - i < toi_da_cot):
            tong += _px(do_rong_cot[j])
            if la_cuoi_nhom[j] and tong >= 0.7 * cho:
                tot = j
            j += 1
        if j >= n:
            break
        j = (tot + 1) if tot is not None else max(j, i + 1)
        ngat.append(j)
        i = j
    return ngat


def xuat_ma_tran(con, duong_dan, pham_vi="xa", chi_so=("kiem_ke",), tieu_de_bao_cao=None,
                 an_so_0=True, tien_do=None, kho_giay="A3", ti_le_in=80,
                 toi_da_cot_moi_trang=None, **loc):
    """Xuất file Excel. chi_so: tuple trong CHI_SO_TEN. tien_do(da, tong): gọi lại để hiện thanh tiến độ.
    kho_giay: 'A3' | 'A4'; ti_le_in: tỉ lệ in mong muốn (%), dùng để chia trang ngang.
    **loc: tu_ngay, den_ngay, nam_su_dung, nam_san_xuat (như tong_hop). Trả thống kê."""
    kq = tong_hop(con, pham_vi=pham_vi, **loc)
    cay = _cay_theo_thu_tu(con)
    cot = _cot_don_vi(con, pham_vi, loc.get("ds_don_vi"))
    ma_giay, mm_ngang = KHO_GIAY[kho_giay]
    wb = xlsxwriter.Workbook(str(duong_dan), {"constant_memory": True, "in_memory": False})
    f_td = wb.add_format({"bold": True, "text_wrap": True, "align": "center", "valign": "vcenter",
                          "bg_color": "#D9E1F2", "border": 1})
    f_td_xoay = wb.add_format({"bold": True, "align": "center", "valign": "bottom", "rotation": 90,
                               "bg_color": "#D9E1F2", "border": 1, "font_size": 9})
    f_tt = wb.add_format({"bold": True, "font_size": 13})
    f_nhom = wb.add_format({"bold": True, "num_format": "#,##0", "bg_color": "#FFF2CC", "border": 1})
    f_tong = wb.add_format({"bold": True, "num_format": "#,##0", "bg_color": "#E2EFDA", "border": 1})
    f_so = wb.add_format({"num_format": "#,##0", "border": 1})
    f_cha = wb.add_format({"num_format": "#,##0", "border": 1, "bold": True, "bg_color": "#F2F2F2"})
    ten_f = [wb.add_format({"border": 1, "indent": d, "bold": d < 2}) for d in range(5)]
    ma_f = wb.add_format({"border": 1, "align": "center"})
    n_cot, n_dong, so_o, so_trang_ngang = len(cot), len(cay), 0, 1
    xoay = sum(1 for c in cot if c[0] == "dv") > 24          # nhiều cột -> xoay tên đơn vị
    nhan = [c[2] if c[0] == "dv" else c[1] for c in cot]
    for si, cs in enumerate(chi_so):
        # 1) tính toàn bộ ô của sheet trước để biết độ rộng cột cần thiết
        mat, lon_nhat = [], [len(nhan[j]) if not xoay else 3 for j in range(n_cot)]
        for key, ma, ten, d, la, dvt in cay:
            tong_dong, dong = {}, []
            for j, c in enumerate(cot):
                if c[0] == "dv":
                    v = _gia_tri(kq, key, c[1], cs)
                    tong_dong[c[1]] = v
                else:
                    v = sum(tong_dong.get(m, 0) for m in c[2])
                dong.append(v)
                if v and len(f"{int(v):,}") > lon_nhat[j]:
                    lon_nhat[j] = len(f"{int(v):,}")
            mat.append(dong)
        rong = [max(4.5, min(lon_nhat[j] + 1.5, 16)) for j in range(n_cot)]
        if not xoay:
            rong = [max(r, 11) for r in rong]
        ws = wb.add_worksheet(TEN_SHEET[cs][:31])
        ws.write(0, 0, (tieu_de_bao_cao or "BÁO CÁO TỔNG HỢP TÀI SẢN") + " – " + CHI_SO_TEN[cs]
                 + " – " + TIEU_DE_PHAM_VI[pham_vi], f_tt)
        cao_td = min(150, 14 + 5.2 * max(len(x) for x in nhan)) if xoay else 42
        ws.set_row(2, cao_td)
        ws.write(2, 0, "STT", f_td)
        ws.write(2, 1, "Danh mục tài sản", f_td)
        ws.set_column(0, 0, 7)
        ws.set_column(1, 1, 40)
        ws.set_column(2, 2, 8)
        ws.write(2, 2, "ĐVT", f_td)
        for j, c in enumerate(cot):
            ws.set_column(3 + j, 3 + j, rong[j])
            ws.write(2, 3 + j, nhan[j], f_td_xoay if xoay else f_td)
        ws.freeze_panes(3, 3)
        ws.set_landscape()
        ws.set_paper(ma_giay)
        ws.set_margins(left=0.4, right=0.4, top=0.6, bottom=0.6)
        ws.set_print_scale(ti_le_in)
        ws.repeat_rows(2)
        ws.repeat_columns(0, 2)
        ws.set_footer("&CTrang &P/&N")
        cuoi_nhom = [c[0] == "nhom" for c in cot]
        ngat = chia_trang_ngang(rong, cuoi_nhom, mm_ngang * 100 / ti_le_in,
                                _px(7) + _px(40) + _px(8), toi_da_cot_moi_trang)
        if ngat:
            ws.set_v_pagebreaks([3 + k for k in ngat])
        so_trang_ngang = len(ngat) + 1
        # 2) ghi từng dòng (constant_memory)
        for i, (key, ma, ten, d, la, dvt) in enumerate(cay):
            r = 3 + i
            ws.set_row(r, None, None, {"level": min(d, 7)})
            ws.write(r, 0, ma, ma_f)
            ws.write(r, 1, ten, ten_f[min(d, 4)])
            ws.write(r, 2, dvt, ma_f)
            for j, c in enumerate(cot):
                v = mat[i][j]
                fmt = (f_so if la else f_cha) if c[0] == "dv" else (f_nhom if c[0] == "nhom" else f_tong)
                if v == 0 and an_so_0 and c[0] == "dv":
                    ws.write_blank(r, 3 + j, None, fmt)
                else:
                    ws.write_number(r, 3 + j, v, fmt)
                so_o += 1
            if tien_do and i % 200 == 0:
                tien_do(si * n_dong + i, len(chi_so) * n_dong)
    wb.close()
    if tien_do:
        tien_do(len(chi_so) * n_dong, len(chi_so) * n_dong)
    return {"so_sheet": len(chi_so), "so_dong": n_dong, "so_cot": n_cot, "so_o": so_o,
            "so_trang_ngang": so_trang_ngang, "xoay_tieu_de": xoay}
