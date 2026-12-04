# -*- coding: utf-8 -*-
"""Nhập / xuất định mức bằng Excel (cơ chế mở): xuất quy tắc đang có để sửa rồi nhập lại; sheet nhập mới.

3 sheet:
  Quy_tac        – mỗi dòng một quy tắc (phiên bản mới; trùng bản đang hiệu lực thì bỏ qua)
  Can_cu         – khai báo căn cứ (mã, tên, đơn vị tính)
  Gia_tri_can_cu – mỗi dòng một đơn vị, mỗi cột một căn cứ (ô trống = không đổi)
Không kèm số liệu định mức thật: file xuất ra chỉ chứa dữ liệu hiện có trong CSDL của người dùng.
"""
import datetime as dt

import xlsxwriter
from openpyxl import load_workbook

from .danh_muc import LoiDuLieu, bo_dau
from .dinh_muc import (KIEU_QUY_TAC, LAM_TRON, _chuan, dat_gia_tri_can_cu, doc_tham_so, ds_quy_tac, kiem_tra_quy_tac,
                       mo_ta_tham_so, nap_can_cu, them_quy_tac)

KIEU_NHAN = {"co_dinh": "Cố định", "he_so": "Hệ số × căn cứ", "cong_thuc": "Công thức",
             "bac_thang": "Bậc thang", "theo_nhom": "Theo nhóm đơn vị"}
TRON_NHAN = {"khong": "Giữ nguyên", "gan": "Gần nhất", "len": "Lên", "xuong": "Xuống"}
COT_QT = ["Danh mục (mã hiển thị hoặc tên)", "Kiểu quy tắc", "Giá trị / Hệ số / Công thức / Bậc thang / Bảng nhóm",
          "Căn cứ (kiểu Hệ số, Bậc thang)", "Thuộc tính nhóm (kiểu Theo nhóm)", "Làm tròn từng đơn vị",
          "Làm tròn sau khi cộng", "Hiệu lực từ (AAAA-TT-NN)", "Số văn bản căn cứ", "Ghi chú"]
HUONG_DAN = [
    "NHẬP ĐỊNH MỨC TỪ EXCEL (cơ chế mở – sửa, thay thế, bổ sung)",
    "• Sheet Quy_tac: mỗi dòng một quy tắc. Sửa/thay thế = nhập dòng mới (phiên bản mới, bản cũ vẫn được lưu vết).",
    "• Kiểu quy tắc: Cố định | Hệ số × căn cứ | Công thức | Bậc thang | Theo nhóm đơn vị.",
    "• Cố định: ghi một số, VD 2.   Hệ số × căn cứ: ghi hệ số hoặc tỷ lệ, VD 30% (cột Căn cứ: QUAN_SO = số người, SO_TRU_SO = số trụ sở, SO_DON_VI = số đơn vị).",
    "• Công thức: VD MAX(1, ROUND(QUAN_SO/50)) hoặc 70% * DM('mã khóa danh mục'). Bậc thang: 0-50:1; 51-150:2 (cột Căn cứ).",
    "• Theo nhóm đơn vị: ghi 'Nhóm:giá trị; Nhóm:giá trị; *:giá trị mặc định', VD Loại 1:3; Loại 2:2; *:1. Cột Thuộc tính nhóm: nhom_dia_ban (mặc định) hoặc cap.",
    "• Làm tròn từng đơn vị: Gần nhất | Lên | Xuống | Giữ nguyên (mặc định Gần nhất). Làm tròn sau khi cộng: để trống = không làm tròn tổng.",
    "• Hiệu lực từ và Số văn bản căn cứ là BẮT BUỘC (ghi số văn bản thật do bạn kiểm chứng).",
    "• Sheet Can_cu: khai báo căn cứ mới. Sheet Gia_tri_can_cu: giá trị căn cứ theo từng đơn vị (cột = mã căn cứ).",
    "• Nhập có kiểm tra toàn bộ trước: có dòng lỗi thì không nhập dòng nào.",
]


def _nhan_danh_muc(con):
    """Bản đồ tra danh mục: key, mã hiển thị, tên (chuẩn hóa) → key; tên trùng nhau bị loại (phải dùng mã/key)."""
    ban_do, trung = {}, set()
    for k, m, t in con.execute("SELECT key, ma_hien_thi, ten FROM danh_muc"):
        ban_do[_chuan(k)] = k
        for x in (m, t):
            n = _chuan(x or "")
            if not n:
                continue
            if n in ban_do and ban_do[n] != k:
                trung.add(n)
            ban_do.setdefault(n, k)
    for n in trung:
        ban_do.pop(n, None)
    return ban_do


def xuat_dinh_muc_excel(con, duong_dan, ngay=None):
    """Xuất quy tắc đang hiệu lực + căn cứ + giá trị căn cứ theo đơn vị (làm mẫu để sửa rồi nhập lại)."""
    ngay = ngay or dt.date.today().isoformat()
    wb = xlsxwriter.Workbook(str(duong_dan))
    f_td = wb.add_format({"bold": True, "text_wrap": True, "align": "center", "valign": "vcenter", "bg_color": "#D9E1F2", "border": 1})
    f_o = wb.add_format({"border": 1, "text_wrap": True, "valign": "top"})
    f_b = wb.add_format({"bold": True})
    ws = wb.add_worksheet("Huong dan")
    for i, d in enumerate(HUONG_DAN):
        ws.write(i, 0, d, f_b if i == 0 else None)
    ws.set_column(0, 0, 150)
    ten_dm = {k: (m, t) for k, m, t in con.execute("SELECT key, ma_hien_thi, ten FROM danh_muc")}
    ws = wb.add_worksheet("Quy_tac")
    ws.set_row(0, 45)
    for j, t in enumerate(COT_QT):
        ws.write(0, j, t, f_td)
    for i, q in enumerate(ds_quy_tac(con, ngay), 1):
        ts = q["tham_so"]
        thuoc = ts.get("thuoc_tinh", "")
        can_cu = ts.get("can_cu", "") if q["kieu"] in ("he_so", "bac_thang") else ""
        gia_tri = mo_ta_tham_so(q["kieu"], ts)
        if q["kieu"] == "he_so":
            gia_tri = str(ts.get("he_so"))
        elif q["kieu"] == "bac_thang":
            gia_tri = "; ".join(f"{a}-{b}:{c}" for a, b, c in ts.get("bac", []))
        for j, v in enumerate([ten_dm.get(q["key"], ("", q["key"]))[0] or q["key"], KIEU_NHAN[q["kieu"]], gia_tri, can_cu, thuoc,
                               TRON_NHAN[q["lam_tron"]], TRON_NHAN.get(ts.get("lam_tron_tong", "khong"), "") if ts.get("lam_tron_tong", "khong") != "khong" else "",
                               q["hieu_luc_tu"], q["so_van_ban"], ""]):
            ws.write(i, j, v, f_o)
    ws.set_column(0, 0, 36); ws.set_column(1, 1, 20); ws.set_column(2, 2, 44); ws.set_column(3, 6, 20); ws.set_column(7, 8, 22); ws.set_column(9, 9, 24)
    ws.freeze_panes(1, 1)
    ws = wb.add_worksheet("Can_cu")
    for j, t in enumerate(["Mã căn cứ", "Tên căn cứ", "Đơn vị tính"]):
        ws.write(0, j, t, f_td)
    cc = list(con.execute("SELECT ma, ten, IFNULL(don_vi_tinh,'') FROM can_cu ORDER BY ma"))
    for i, r in enumerate(cc, 1):
        for j, v in enumerate(r):
            ws.write(i, j, v, f_o)
    ws.set_column(0, 0, 18); ws.set_column(1, 1, 36); ws.set_column(2, 2, 14)
    ws = wb.add_worksheet("Gia_tri_can_cu")
    ma_cc = [r[0] for r in cc if r[0] != "SO_DON_VI"]
    for j, t in enumerate(["Mã đơn vị", "Tên đơn vị"] + ma_cc):
        ws.write(0, j, t, f_td)
    gt = {(m, u): v for m, u, v in con.execute("SELECT ma_can_cu, ma_don_vi, gia_tri FROM can_cu_gia_tri")}
    for i, (u, t) in enumerate(con.execute("SELECT ma_don_vi, ten FROM don_vi WHERE ngung_dung=0 ORDER BY cap, thu_tu, ma_don_vi"), 1):
        ws.write(i, 0, u, f_o); ws.write(i, 1, t, f_o)
        for j, m in enumerate(ma_cc):
            if (m, u) in gt:
                ws.write_number(i, 2 + j, gt[(m, u)], f_o)
            else:
                ws.write_blank(i, 2 + j, None, f_o)
    ws.set_column(0, 0, 14); ws.set_column(1, 1, 34); ws.set_column(2, 2 + len(ma_cc), 14)
    ws.freeze_panes(1, 2)
    wb.close()


def _bang(ws):
    """Đọc sheet thành (tiêu đề, danh sách dòng); bỏ dòng trống hoàn toàn."""
    rows = [[("" if c is None else str(c).strip()) for c in r] for r in ws.iter_rows(values_only=True)]
    rows = [r for r in rows if any(r)]
    return (rows[0], rows[1:]) if rows else ([], [])


def _nho_tron(x, mac_dinh):
    n = _chuan(x)
    if not n:
        return mac_dinh
    for ma, nhan in TRON_NHAN.items():
        if n in (ma, _chuan(nhan)):
            return ma
    raise LoiDuLieu([f"Cách làm tròn không hợp lệ: {x!r} (Gần nhất | Lên | Xuống | Giữ nguyên)"])


def nhap_dinh_muc_excel(con, duong_dan, chi_kiem_tra=False, ngay=None):
    """Đọc file, kiểm tra TOÀN BỘ rồi mới ghi. Trả dict(loi=[...], them=n, bo_qua=n, can_cu=n, gia_tri=n)."""
    ngay = ngay or dt.date.today().isoformat()
    wb = load_workbook(str(duong_dan), data_only=True)
    loi = []
    kq = {"loi": loi, "them": 0, "bo_qua": 0, "can_cu": 0, "gia_tri": 0}
    # 1) căn cứ
    cc_moi = []
    if "Can_cu" in wb.sheetnames:
        _, rows = _bang(wb["Can_cu"])
        for i, r in enumerate(rows, 2):
            r = (r + ["", "", ""])[:3]
            if not r[0] or not r[1]:
                loi.append(f"Can_cu dòng {i}: thiếu mã hoặc tên căn cứ")
                continue
            cc_moi.append({"ma": r[0].upper(), "ten": r[1], "don_vi_tinh": r[2] or None})
    ma_cc = {r[0] for r in con.execute("SELECT ma FROM can_cu")} | {c["ma"] for c in cc_moi}
    # 2) giá trị căn cứ
    gt_moi = []
    if "Gia_tri_can_cu" in wb.sheetnames:
        td, rows = _bang(wb["Gia_tri_can_cu"])
        dv = {_chuan(m): m for m, in con.execute("SELECT ma_don_vi FROM don_vi")}
        for m, t in con.execute("SELECT ma_don_vi, ten FROM don_vi"):
            dv.setdefault(_chuan(t), m)
        for j, ten_cot in enumerate(td[2:], 2):
            if ten_cot and ten_cot.upper() not in ma_cc:
                loi.append(f"Gia_tri_can_cu: cột '{ten_cot}' chưa khai báo căn cứ (thêm ở sheet Can_cu)")
        for i, r in enumerate(rows, 2):
            u = dv.get(_chuan(r[0])) or (dv.get(_chuan(r[1])) if len(r) > 1 else None)
            if not u:
                loi.append(f"Gia_tri_can_cu dòng {i}: không có đơn vị '{r[0]}' / '{r[1] if len(r) > 1 else ''}'")
                continue
            for j, ten_cot in enumerate(td[2:], 2):
                if j < len(r) and r[j] != "" and ten_cot.upper() in ma_cc:
                    try:
                        v = float(r[j].replace(",", "."))
                        if v < 0:
                            raise ValueError
                    except ValueError:
                        loi.append(f"Gia_tri_can_cu dòng {i} cột {ten_cot}: giá trị phải là số không âm")
                        continue
                    gt_moi.append((ten_cot.upper(), u, v))
    # 3) quy tắc (kiểm tra với căn cứ mới coi như đã khai báo: nạp tạm trong giao dịch rồi hoàn lại nếu chỉ kiểm tra)
    qt_moi = []
    if "Quy_tac" in wb.sheetnames:
        _, rows = _bang(wb["Quy_tac"])
        tra = _nhan_danh_muc(con)
        nhan_kieu = {_chuan(v): k for k, v in KIEU_NHAN.items()} | {k: k for k in KIEU_QUY_TAC}
        for i, r in enumerate(rows, 2):
            r = (r + [""] * 10)[:10]
            try:
                key = tra.get(_chuan(r[0]))
                if not key:
                    raise LoiDuLieu([f"không tìm thấy (hoặc trùng tên) danh mục '{r[0]}' – dùng mã hiển thị/key"])
                kieu = nhan_kieu.get(_chuan(r[1]))
                if not kieu:
                    raise LoiDuLieu([f"kiểu quy tắc '{r[1]}' không hợp lệ"])
                ts = doc_tham_so(kieu, r[2], r[3], r[4] or "nhom_dia_ban")
                tron_tong = _nho_tron(r[6], "khong")
                if tron_tong != "khong":
                    ts["lam_tron_tong"] = tron_tong
                tron = _nho_tron(r[5], "gan")
                hl = r[7]
                try:
                    dt.date.fromisoformat(hl)
                except ValueError:
                    raise LoiDuLieu([f"'Hiệu lực từ' phải là AAAA-TT-NN (đang là {hl!r})"])
                if not r[8]:
                    raise LoiDuLieu(["thiếu Số văn bản căn cứ"])
                kiem_tra_quy_tac(con, key, kieu, ts, can_cu_them=ma_cc)
                qt_moi.append((key, kieu, ts, tron, hl, r[8], r[9] or None, i))
            except LoiDuLieu as e:
                loi.append(f"Quy_tac dòng {i}: {'; '.join(e.args[0]) if e.args and isinstance(e.args[0], list) else e}")
    if loi:
        return kq
    # 4) ghi (đã kiểm tra toàn bộ ở trên nên lỗi ghi rất hiếm)
    hien_hanh = {q["key"]: q for q in ds_quy_tac(con, ngay)}
    kq["can_cu"], kq["gia_tri"] = len(cc_moi), len(gt_moi)
    if not chi_kiem_tra:
        if cc_moi:
            nap_can_cu(con, cc_moi)
        for ma, u, v in gt_moi:
            dat_gia_tri_can_cu(con, ma, u, v)
    for key, kieu, ts, tron, hl, vb, gc, dong in qt_moi:
        cu = hien_hanh.get(key)
        if cu and (cu["kieu"], cu["tham_so"], cu["lam_tron"], cu["hieu_luc_tu"]) == (kieu, ts, tron, hl):
            kq["bo_qua"] += 1                      # trùng bản đang hiệu lực: không tạo phiên bản thừa
            continue
        if not chi_kiem_tra:
            them_quy_tac(con, key, kieu, ts, hl, vb, tron, gc)
        kq["them"] += 1
    return kq
