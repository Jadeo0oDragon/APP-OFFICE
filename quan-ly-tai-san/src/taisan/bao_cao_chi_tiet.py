# -*- coding: utf-8 -*-
"""Báo cáo chi tiết nhóm: người dùng chọn các CỘT theo thứ tự ưu tiên từ trước ra sau.
Cột "chiều" (danh mục, năm sử dụng, nguồn gốc, đơn vị, tình trạng...) quyết định cách nhóm và
sắp xếp theo đúng thứ tự xuất hiện; cột "số đo" (SL quản lý, SL kiểm kê, nguyên giá...) được cộng dồn.
Mặc định đúng thứ tự do người dùng yêu cầu:
  Danh mục | Năm sử dụng | Nguồn gốc | Đơn vị | Đơn vị tính | SL quản lý | SL kiểm kê | Nguyên giá quản lý | Tình trạng
("Đơn vị tính" = cái, bộ, chiếc... khai báo ở danh mục; đổi vị trí được như mọi cột khác)
Nguyên giá quản lý = SL quản lý x đơn giá; nguyên giá kiểm kê = SL kiểm kê x đơn giá
(CHƯA KIỂM CHỨNG: công thức nguyên giá, chốt khi nhận mẫu báo cáo thật)."""
import xlsxwriter

from .tong_hop import _dieu_kien

MAC_DINH = ["danh_muc", "nam_su_dung", "nguon_goc", "don_vi", "don_vi_tinh",
            "sl_quan_ly", "sl_kiem_ke", "nguyen_gia_ql", "tinh_trang"]
TRONG = "(chưa nhập)"

# chiều: (nhãn, biểu thức lấy giá trị, biểu thức sắp xếp)
CHIEU = {
    "danh_muc": ("Danh mục", "TRIM(dm.ma_hien_thi || ' ' || dm.ten)", "dm.thu_tu, dm.key"),
    "don_vi_tinh": ("Đơn vị tính", "dm.don_vi_tinh", "dm.don_vi_tinh IS NULL, dm.don_vi_tinh"),
    "nam_su_dung": ("Năm sử dụng", "b.nam_su_dung", "b.nam_su_dung IS NULL, b.nam_su_dung"),
    "nam_san_xuat": ("Năm sản xuất", "b.nam_san_xuat", "b.nam_san_xuat IS NULL, b.nam_san_xuat"),
    "nguon_goc": ("Nguồn gốc", "b.nguon_goc", "b.nguon_goc IS NULL, b.nguon_goc"),
    "ten_tai_san": ("Tên tài sản", "b.ten_tai_san", "b.ten_tai_san IS NULL, b.ten_tai_san"),
    "ma_tai_san": ("Mã tài sản", "b.ma_tai_san", "b.ma_tai_san IS NULL, b.ma_tai_san"),
    "so_serial_bks": ("Mã số/Số Serial/BKS", "b.so_serial_bks", "b.so_serial_bks IS NULL, b.so_serial_bks"),
    "nhom_tai_san": ("Nhóm tài sản", "b.loai_tai_san2", "b.loai_tai_san2 IS NULL, b.loai_tai_san2"),
    "ghi_chu": ("Ghi chú", "b.ghi_chu", "b.ghi_chu IS NULL, b.ghi_chu"),
    "loai_tai_san": ("Loại tài sản", "b.loai_tai_san", "b.loai_tai_san IS NULL, b.loai_tai_san"),
    "don_vi": ("Đơn vị", "d.ma_don_vi || ' – ' || d.ten", "d.cap='phong', d.thu_tu, d.ma_don_vi"),
    "tinh_trang": ("Tình trạng", "b.tinh_trang",
                   "m.rowid IS NULL, m.rowid"),
}
SO_DO = {
    "sl_quan_ly": ("SL quản lý", "SUM(b.sl_quan_ly)"),
    "sl_kiem_ke": ("SL kiểm kê", "SUM(b.sl_kiem_ke)"),
    "chenh_lech": ("Chênh lệch (KK - QL)", "SUM(b.sl_kiem_ke) - SUM(b.sl_quan_ly)"),
    "nguyen_gia_ql": ("Nguyên giá quản lý", "SUM(b.sl_quan_ly * IFNULL(b.nguyen_gia_don_vi,0))"),
    "gia_tri_cl_kk": ("Giá trị còn lại (kiểm kê)", "SUM(b.sl_kiem_ke * IFNULL(COALESCE(b.gia_tri_kk_con_lai_don_vi, b.nguyen_gia_don_vi - b.hao_mon_luy_ke_don_vi),0))"),
    "nguyen_gia_chenh": ("Nguyên giá chênh lệch", "SUM((b.sl_kiem_ke - b.sl_quan_ly) * IFNULL(b.nguyen_gia_don_vi,0))"),
    "nguyen_gia_kk": ("Nguyên giá kiểm kê", "SUM(b.sl_kiem_ke * IFNULL(b.nguyen_gia_don_vi,0))"),
}
NHAN = {k: v[0] for k, v in {**CHIEU, **SO_DO}.items()}


def bao_cao_chi_tiet(con, cot=None, loc_danh_muc=None, **loc):
    """Trả (cột, danh sách dòng). Mỗi dòng là tuple theo đúng thứ tự cột.
    Chiều trống hiện '(chưa nhập)'. loc_danh_muc: list key danh mục (gồm cả con cháu).
    **loc: pham_vi, tu_ngay, den_ngay, nam_su_dung=(từ,đến), nam_san_xuat=(từ,đến), ds_don_vi."""
    cot = list(cot or MAC_DINH)
    for c in cot:
        if c not in CHIEU and c not in SO_DO:
            raise ValueError(f"Cột không hỗ trợ: {c}")
    chieu = [c for c in cot if c in CHIEU]
    if not chieu or all(c in SO_DO for c in cot):
        raise ValueError("Cần ít nhất 1 cột chiều (danh mục, đơn vị, năm...) để nhóm")
    if len(set(cot)) != len(cot):
        raise ValueError("Mỗi cột chỉ chọn một lần")
    where, p = _dieu_kien(**loc)
    cte = ""
    if loc_danh_muc:
        cte = """WITH RECURSIVE t(anc,node) AS (SELECT key,key FROM danh_muc
                 UNION ALL SELECT t.anc,c.key FROM t JOIN danh_muc c ON c.parent_key=t.node) """
        where += " AND b.key_danh_muc IN (SELECT node FROM t WHERE anc IN (%s))" % ",".join("?" * len(loc_danh_muc))
        p = p + list(loc_danh_muc)
    gia_tri = [CHIEU[c][1] for c in chieu]
    sql = (f"{cte}SELECT {', '.join(f'{e} AS c{i}' for i, e in enumerate(gia_tri))}, "
           + ", ".join(f"{SO_DO[c][1]} AS s{i}" for i, c in enumerate(x for x in cot if x in SO_DO))
           + " FROM ban_ghi b JOIN danh_muc dm ON dm.key=b.key_danh_muc JOIN don_vi d ON d.ma_don_vi=b.ma_don_vi"
           " LEFT JOIN tinh_trang_map m ON m.tinh_trang=b.tinh_trang"
           f" WHERE {where} GROUP BY {', '.join(f'c{i}' for i in range(len(chieu)))}"
           f" ORDER BY {', '.join(CHIEU[c][2] for c in chieu)}")
    if not any(c in SO_DO for c in cot):                 # chỉ có chiều: bỏ phần số đo trống
        sql = sql.replace(", " + " FROM", " FROM")
    dong = []
    n_ch = len(chieu)
    for r in con.execute(sql, p):
        ch, so = list(r[:n_ch]), list(r[n_ch:])
        ich, iso, out = 0, 0, []
        for c in cot:
            if c in CHIEU:
                v = ch[ich]; ich += 1
                out.append(TRONG if v is None else v)
            else:
                out.append(so[iso]); iso += 1
        dong.append(tuple(out))
    return cot, dong


def xuat_chi_tiet(con, duong_dan, cot=None, tieu_de_bao_cao=None, tong_phu=True,
                  toi_da_dong_sheet=1_000_000, tien_do=None, loc_danh_muc=None, **loc):
    """Xuất báo cáo chi tiết ra Excel. tong_phu: chèn dòng 'Cộng' sau mỗi giá trị của cột chiều
    ĐẦU TIÊN (dòng chi tiết được nhóm lại, thu gọn được) và dòng TỔNG CỘNG cuối bảng.
    Quá 1.000.000 dòng thì tự tách sheet (giới hạn của Excel)."""
    cot, dong = bao_cao_chi_tiet(con, cot, loc_danh_muc, **loc)
    ch_dau = next(i for i, c in enumerate(cot) if c in CHIEU)
    so_idx = [i for i, c in enumerate(cot) if c in SO_DO]
    wb = xlsxwriter.Workbook(str(duong_dan), {"constant_memory": True, "in_memory": False})
    f_td = wb.add_format({"bold": True, "text_wrap": True, "align": "center", "valign": "vcenter",
                          "bg_color": "#D9E1F2", "border": 1})
    f_tt = wb.add_format({"bold": True, "font_size": 13})
    f_t = wb.add_format({"border": 1})
    f_so = wb.add_format({"border": 1, "num_format": "#,##0"})
    f_pc = wb.add_format({"border": 1, "bold": True, "bg_color": "#F2F2F2"})
    f_ps = wb.add_format({"border": 1, "bold": True, "bg_color": "#F2F2F2", "num_format": "#,##0"})
    f_tc = wb.add_format({"border": 1, "bold": True, "bg_color": "#E2EFDA"})
    f_ts = wb.add_format({"border": 1, "bold": True, "bg_color": "#E2EFDA", "num_format": "#,##0"})
    rong = [max(len(NHAN[c]) + 2, 12) for c in cot]
    for r in dong[:5000]:
        for j, c in enumerate(cot):
            if c in CHIEU:
                rong[j] = max(rong[j], min(len(str(r[j])) + 2, 60))
    for j in so_idx:
        rong[j] = max(rong[j], 16)
    tong_tat_ca = [0] * len(cot)
    sheets, ws, r_ws, so_sheet, tong_nhom, nhom_hien = [], None, 0, 0, None, None
    n = len(dong)

    def mo_sheet():
        nonlocal ws, r_ws, so_sheet
        so_sheet += 1
        ws = wb.add_worksheet("Chi tiet" if so_sheet == 1 else f"Chi tiet {so_sheet}")
        ws.write(0, 0, (tieu_de_bao_cao or "BÁO CÁO CHI TIẾT TÀI SẢN"), f_tt)
        ws.set_row(2, 32)
        for j, c in enumerate(cot):
            ws.write(2, j, NHAN[c], f_td)
            ws.set_column(j, j, rong[j])
        ws.freeze_panes(3, ch_dau + 1)
        ws.set_landscape(); ws.set_paper(9)
        ws.set_margins(left=0.4, right=0.4, top=0.6, bottom=0.6)
        ws.fit_to_pages(1, 0); ws.repeat_rows(2)
        ws.set_footer("&CTrang &P/&N")
        r_ws = 3

    def ghi_phu(nhan):
        nonlocal r_ws
        if ws is None:
            return
        for j, c in enumerate(cot):
            if j == ch_dau:
                ws.write(r_ws, j, f"Cộng {nhan}", f_pc)
            elif c in SO_DO:
                ws.write_number(r_ws, j, tong_nhom[j], f_ps)
            else:
                ws.write_blank(r_ws, j, None, f_pc)
        r_ws += 1

    mo_sheet()
    for i, row in enumerate(dong):
        if r_ws >= max(toi_da_dong_sheet - 3, 4):
            mo_sheet()
        if tong_phu and row[ch_dau] != nhom_hien:
            if nhom_hien is not None:
                ghi_phu(nhom_hien)
            nhom_hien, tong_nhom = row[ch_dau], [0] * len(cot)
        for j, c in enumerate(cot):
            v = row[j]
            if c in SO_DO:
                ws.write_number(r_ws, j, v, f_so)
                tong_tat_ca[j] += v
                if tong_phu:
                    tong_nhom[j] += v
            else:
                ws.write(r_ws, j, v, f_t)
        if tong_phu:
            ws.set_row(r_ws, None, None, {"level": 1})
        r_ws += 1
        if tien_do and i % 2000 == 0:
            tien_do(i, n)
    if tong_phu and nhom_hien is not None:
        ghi_phu(nhom_hien)
    if dong:
        for j, c in enumerate(cot):
            if j == ch_dau:
                ws.write(r_ws, j, "TỔNG CỘNG", f_tc)
            elif c in SO_DO:
                ws.write_number(r_ws, j, tong_tat_ca[j], f_ts)
            else:
                ws.write_blank(r_ws, j, None, f_tc)
    wb.close()
    if tien_do:
        tien_do(n, n)
    return {"so_dong": n, "so_sheet": so_sheet, "tong": {cot[j]: tong_tat_ca[j] for j in so_idx}}
