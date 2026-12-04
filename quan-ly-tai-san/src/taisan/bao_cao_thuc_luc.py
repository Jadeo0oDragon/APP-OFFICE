# -*- coding: utf-8 -*-
"""Báo cáo thực lực – định mức – chất lượng (bản cơ bản, chưa theo mẫu riêng của ngành).
Mỗi dòng = 1 danh mục có quy tắc định mức hiệu lực: đã cấp, định mức, thừa(+)/thiếu(-),
Tốt, Trung bình, Quá niên hạn/Hư hỏng, Chưa phân loại. Mẫu chính thức làm ở giai đoạn 5."""
import datetime as dt

import xlsxwriter

from .dinh_muc import thua_thieu
from .tong_hop import tong_hop

TIEU_DE = ["STT", "Danh mục", "ĐVT", "Tổng số đã cấp", "Định mức", "Thừa (+) / Thiếu (−)",
           "Tốt", "Trung bình", "Quá niên hạn / Hư hỏng", "Chưa phân loại"]


def bao_cao_thuc_luc(con, ngay=None, pham_vi="ca_hai", **loc):
    ngay = ngay or dt.date.today().isoformat()
    tt = thua_thieu(con, ngay, pham_vi, **loc)
    th = tong_hop(con, pham_vi=pham_vi, **loc)
    thong_tin = {k: (m, t, d or "") for k, m, t, d in con.execute(
        "SELECT key, ma_hien_thi, ten, don_vi_tinh FROM danh_muc")}
    thu_tu = dict(con.execute("SELECT key, thu_tu FROM danh_muc"))
    dong = []
    for key in sorted(tt, key=lambda k: thu_tu.get(k, 0)):
        v = tt[key]
        q = {c: sum(x[c] for (k, _), x in th.items() if k == key) for c in ("TOT", "TB", "QN_HH", "CHUA_PL")}
        m, t, d = thong_tin[key]
        dong.append((m, t, d, v["da_cap"], int(v["dinh_muc"]) if v["dinh_muc"] == int(v["dinh_muc"]) else float(v["dinh_muc"]),
                     v["da_cap"] - (int(v["dinh_muc"]) if v["dinh_muc"] == int(v["dinh_muc"]) else float(v["dinh_muc"])),
                     q["TOT"], q["TB"], q["QN_HH"], q["CHUA_PL"]))
    return dong


def xuat_thuc_luc(con, duong_dan, ngay=None, pham_vi="ca_hai", tieu_de_bao_cao=None, **loc):
    dong = bao_cao_thuc_luc(con, ngay, pham_vi, **loc)
    wb = xlsxwriter.Workbook(str(duong_dan))
    ws = wb.add_worksheet("Thuc luc")
    f_tt = wb.add_format({"bold": True, "font_size": 13})
    f_td = wb.add_format({"bold": True, "text_wrap": True, "align": "center", "valign": "vcenter",
                          "bg_color": "#D9E1F2", "border": 1})
    f_t = wb.add_format({"border": 1}); f_c = wb.add_format({"border": 1, "align": "center"})
    f_s = wb.add_format({"border": 1, "num_format": "#,##0.##"})
    f_thieu = wb.add_format({"border": 1, "num_format": "+#,##0.##;[Red]-#,##0.##;0"})
    ws.write(0, 0, tieu_de_bao_cao or "BÁO CÁO THỰC LỰC, ĐỊNH MỨC, CHẤT LƯỢNG", f_tt)
    ws.set_row(2, 34)
    for j, t in enumerate(TIEU_DE):
        ws.write(2, j, t, f_td)
    for i, (m, t, d, dc, dm, tth, a, b, c, e) in enumerate(dong):
        r = 3 + i
        ws.write(r, 0, m, f_c); ws.write(r, 1, t, f_t); ws.write(r, 2, d, f_c)
        ws.write_number(r, 3, dc, f_s); ws.write_number(r, 4, dm, f_s)
        ws.write_number(r, 5, tth, f_thieu)
        for j, v in enumerate((a, b, c, e)):
            ws.write_number(r, 6 + j, v, f_s)
    ws.set_column(0, 0, 8); ws.set_column(1, 1, 44); ws.set_column(2, 2, 8); ws.set_column(3, 9, 14)
    ws.freeze_panes(3, 2); ws.set_landscape(); ws.set_paper(9); ws.fit_to_pages(1, 0); ws.repeat_rows(2)
    wb.close()
    return {"so_dong": len(dong)}
