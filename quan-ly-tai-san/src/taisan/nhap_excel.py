# -*- coding: utf-8 -*-
"""Nhập bản ghi từ Excel: đọc streaming (openpyxl read_only) nên nhẹ RAM với file lớn.
Quy trình 3 bước, giống màn hình "Nhập từ Excel":
  1) xem_truoc(): kiểm tra TOÀN BỘ file, KHÔNG ghi gì, trả danh sách lỗi theo số dòng Excel
  2) ghi_file_loi(): xuất lỗi ra file Excel để sửa
  3) nhap_tu_excel(): ghi vào CSDL (mặc định tất cả hoặc không)
Chống nhập trùng: số liệu cộng dồn nên cùng 1 file nhập 2 lần sẽ nhân đôi -> chặn theo mã băm."""
import hashlib

from openpyxl import Workbook, load_workbook

from .danh_muc import LoiDuLieu, chuan_hoa_ten, tim_theo_goi_y
from .nhap_lieu import (CAC_TRUONG, _tap_hop_hop_le, kiem_tra_ban_ghi, tap_ds_chon)

# Tiêu đề cột Excel (chữ thường) -> tên trường. Cũng chấp nhận chính tên trường.
TIEU_DE = {
    "đơn vị": "ma_don_vi", "danh mục (lá)": "key_danh_muc", "danh mục": "key_danh_muc",
    "mã tài sản": "ma_tai_san", "số serial/bks": "so_serial_bks", "mã số/serial/bks": "so_serial_bks",
    "loại tài sản": "loai_tai_san", "loại tài sản 2": "loai_tai_san2", "loại tài sản2": "loai_tai_san2",
    "nguồn gốc": "nguon_goc", "năm sản xuất": "nam_san_xuat", "năm sử dụng": "nam_su_dung",
    "sl quản lý": "sl_quan_ly", "sl kiểm kê": "sl_kiem_ke",
    "nguyên giá (đơn giá)": "nguyen_gia_don_vi", "tình trạng": "tinh_trang",
    "tên tài sản": "ten_tai_san", "danh mục ts": "key_danh_muc", "danh mục ts (lá)": "key_danh_muc", "danh mục tài sản": "key_danh_muc", "giá trị quản lý còn lại (đơn giá)": "gia_tri_kk_con_lai_don_vi", "giá trị quản lý còn lại": "gia_tri_kk_con_lai_don_vi", "nhóm tài sản": "loai_tai_san2",
    "mã số/số serial/bks…": "so_serial_bks", "mã số/số serial/bks": "so_serial_bks", "mã số/số serrial/bks…": "so_serial_bks",
    "mã số/serial/bks…": "so_serial_bks", "số lượng quản lý": "sl_quan_ly", "số lượng kiểm kê": "sl_kiem_ke",
    "số lượng": "sl_quan_ly", "giá trị còn lại (đơn giá)": "gia_tri_kk_con_lai_don_vi", "giá trị kiểm kê còn lại (đơn giá)": "gia_tri_kk_con_lai_don_vi",
    "gia_tri_con_lai_don_vi": "gia_tri_kk_con_lai_don_vi",
    "biển kiểm soát": "bien_kiem_soat", "số chỗ ngồi": "so_cho_ngoi", "dung tích xi lanh (cm³)": "dung_tich_xi_lanh",
    "dung tích xi lanh": "dung_tich_xi_lanh", "cấp công trình": "cap_cong_trinh", "số tầng": "so_tang",
    "diện tích sàn xây dựng (m²)": "dien_tich_san", "diện tích sàn xây dựng": "dien_tich_san", "địa chỉ": "dia_chi",
    "diện tích (m²)": "dien_tich", "diện tích": "dien_tich", "diện tích khuôn viên đất (m²)": "dien_tich",
    "hình thức": "hinh_thuc", "hình thức đặc thù": "hinh_thuc",
    "nhãn hiệu": "nhan_hieu", "hao mòn lũy kế (đơn giá)": "hao_mon_luy_ke_don_vi",
    "hao mòn lũy kế": "hao_mon_luy_ke_don_vi",
    "ghi chú (bộ phận quản lý…)": "ghi_chu", "ghi chú": "ghi_chu", "ngày nhập": "ngay_nhap", "ngày nhập liệu": "ngay_nhap",
}
for _t in CAC_TRUONG:
    TIEU_DE.setdefault(_t, _t)
BAT_BUOC = ("ma_don_vi", "key_danh_muc")


def ma_bam(duong_dan):
    h = hashlib.sha256()
    with open(duong_dan, "rb") as f:
        for kh in iter(lambda: f.read(1 << 20), b""):
            h.update(kh)
    return h.hexdigest()


def tach_nhan(v):
    """'X001 – Tên' (ô chọn từ danh sách) -> 'X001'. Không có gạch thì giữ nguyên."""
    s = str(v or "").strip()
    for g in (" – ", " - "):
        if g in s:
            return s.split(g, 1)[0].strip()
    return s


def _bang_tra(con):
    """Từ điển tra cứu theo mã hoặc tên (không phân biệt hoa thường)."""
    dv, la = {}, {}
    for ma, ten in con.execute("SELECT ma_don_vi, ten FROM don_vi WHERE ngung_dung=0"):
        dv[ma.casefold()] = ma
        dv.setdefault(chuan_hoa_ten(ten).casefold(), ma)
    for k, ten in con.execute("SELECT key, ten FROM danh_muc WHERE la_la=1 AND ngung_dung=0"):
        la[k.casefold()] = k
        la.setdefault(chuan_hoa_ten(ten).casefold(), k)
    return dv, la


def phan_giai(text, tra, ung_vien, ten_loai):
    """Ô chọn/gõ tay -> mã/khóa. Thứ tự: khớp nguyên ô (mã hoặc tên) -> nhãn cũ 'MÃ – Tên'
    -> gõ 1 phần/không dấu/nhiều từ (duy nhất mới nhận, nhiều kết quả thì báo gợi ý)."""
    s = chuan_hoa_ten(text)
    if not s:
        return s
    if s.casefold() in tra:
        return tra[s.casefold()]
    cu = chuan_hoa_ten(tach_nhan(s))
    if cu.casefold() in tra:
        return tra[cu.casefold()]
    k = tim_theo_goi_y(s, ung_vien, ten_loai)
    return k if k is not None else cu


def doc_excel(duong_dan, ten_sheet=None):
    """Sinh (số dòng Excel, dict) từng dòng dữ liệu. Bỏ dòng trống hoàn toàn."""
    wb = load_workbook(duong_dan, read_only=True, data_only=True)
    try:
        if ten_sheet:
            ws = wb[ten_sheet]
        else:       # file mẫu của app: sheet đầu là "Huong dan", dữ liệu ở "Nhap du lieu"
            ws = next((w for w in wb.worksheets if w.title == "Nhap du lieu"),
                      next((w for w in wb.worksheets if w.title not in ("Huong dan", "DS") and w.sheet_state == "visible"),
                           wb.worksheets[0]))
        it = ws.iter_rows(values_only=True)
        try:
            tieu_de = next(it)
        except StopIteration:
            raise LoiDuLieu(["File Excel rỗng"])
        cot = [TIEU_DE.get(str(h or "").strip().casefold().replace("*", "").strip()) for h in tieu_de]
        thieu = [t for t in BAT_BUOC if t not in cot]
        if "sl_quan_ly" not in cot and "sl_kiem_ke" not in cot:
            thieu.append("sl_quan_ly (Số lượng quản lý)")
        if thieu:
            raise LoiDuLieu([f"Thiếu cột bắt buộc: {', '.join(thieu)}. Hãy dùng file mẫu của app."])
        for n, row in enumerate(it, 2):
            if all(v in (None, "") for v in row):
                continue
            yield n, {c: v for c, v in zip(cot, row) if c}
    finally:
        wb.close()


def xem_truoc(con, duong_dan, ten_sheet=None, toi_da_loi=1000):
    """Kiểm tra toàn bộ file, không ghi. Trả dict: tong, hop_le, loi=[(dong, mô tả)],
    da_nhap_truoc (None hoặc mô tả lần nhập trước của đúng file này)."""
    dv_ok, la_ok, tt_ok = _tap_hop_hop_le(con)
    chon = tap_ds_chon(con)
    tra_dv, tra_la = _bang_tra(con)
    ung_dv = [(m, f"{m} {t}") for m, t in con.execute("SELECT ma_don_vi, ten FROM don_vi WHERE ngung_dung=0")]
    ung_la = list(con.execute("SELECT key, ten FROM danh_muc WHERE la_la=1 AND ngung_dung=0"))
    tong, hop_le, loi, ok = 0, 0, [], []
    for n, r in doc_excel(duong_dan, ten_sheet):
        tong += 1
        r = dict(r)
        if r.get("sl_quan_ly") is None or str(r.get("sl_quan_ly")).strip() == "":
            r["sl_quan_ly"] = 0
        try:
            r["ma_don_vi"] = phan_giai(r.get("ma_don_vi"), tra_dv, ung_dv, "đơn vị")
            r["key_danh_muc"] = phan_giai(r.get("key_danh_muc"), tra_la, ung_la, "danh mục")
            ok.append(kiem_tra_ban_ghi(con, r, dv_ok, la_ok, tt_ok, chon))
            hop_le += 1
        except ValueError as e:
            if len(loi) < toi_da_loi:
                loi.append((n, str(e)))
    h = ma_bam(duong_dan)
    c = con.execute("SELECT thoi_diem, so_dong FROM nhap_file WHERE sha256=?", (h,)).fetchone()
    return {"tong": tong, "hop_le": hop_le, "so_loi": tong - hop_le, "loi": loi,
            "da_nhap_truoc": (f"File này đã nhập lúc {c[0]} ({c[1]} dòng)" if c else None),
            "_ban_ghi": ok, "_ma_bam": h}


def ghi_file_loi(loi, duong_dan):
    """Xuất danh sách lỗi ra Excel: Dòng | Lỗi."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Loi"
    ws.append(["Dòng trong file", "Mô tả lỗi"])
    for n, m in loi:
        ws.append([n, m])
    ws.column_dimensions["B"].width = 90
    wb.save(duong_dan)


def nhap_tu_excel(con, duong_dan, ten_sheet=None, nguoi_nhap="",
                  bo_qua_dong_loi=False, cho_phep_nhap_lai=False):
    """Mặc định TẤT CẢ HOẶC KHÔNG. bo_qua_dong_loi=True: nhập các dòng hợp lệ.
    Trả dict(da_nhap, bo_qua). File đã nhập trước đó bị chặn trừ khi cho_phep_nhap_lai."""
    kq = xem_truoc(con, duong_dan, ten_sheet)
    if kq["da_nhap_truoc"] and not cho_phep_nhap_lai:
        raise LoiDuLieu([kq["da_nhap_truoc"] + ". Nhập lại sẽ NHÂN ĐÔI số liệu cộng dồn."])
    if kq["so_loi"] and not bo_qua_dong_loi:
        raise LoiDuLieu([f"Dòng {n}: {m}" for n, m in kq["loi"]])
    ok = kq["_ban_ghi"]
    cot = ",".join(CAC_TRUONG)
    ph = ",".join("?" * len(CAC_TRUONG))
    with con:
        for i in range(0, len(ok), 5000):               # ghi theo lô, nhẹ RAM
            con.executemany(f"INSERT INTO ban_ghi({cot}) VALUES({ph})",
                            [tuple((o[k] if k != "nguoi_nhap" else (o[k] or nguoi_nhap))
                                   for k in CAC_TRUONG) for o in ok[i:i + 5000]])
        con.execute("INSERT OR REPLACE INTO nhap_file(sha256,ten_file,so_dong) VALUES(?,?,?)",
                    (kq["_ma_bam"], str(duong_dan).replace("\\", "/").split("/")[-1], len(ok)))
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES('nhap_excel',?)",
                    (f"{len(ok)} bản ghi, bỏ qua {kq['so_loi']}",))
    return {"da_nhap": len(ok), "bo_qua": kq["so_loi"]}
