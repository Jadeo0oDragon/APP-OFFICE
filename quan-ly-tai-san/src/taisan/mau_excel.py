# -*- coding: utf-8 -*-
"""App tự sinh file MẪU Excel theo đúng các trường thông tin cần nhập:
 - mẫu nhập bản ghi (có danh sách chọn, kiểm tra số/ngày, hướng dẫn)
 - mẫu danh mục (có thể kèm danh mục hiện có để xuất-sửa-nhập lại)
 - mẫu đơn vị
Danh sách chọn nằm ở sheet ẩn 'DS' và gắn Data Validation cho ~20.000 dòng đầu."""
import datetime as dt

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

SO_DONG_MAU = 20000
VANG = PatternFill("solid", fgColor="FFF2CC")      # cột bắt buộc
XAM = PatternFill("solid", fgColor="E7E6E6")
DAM = Font(bold=True)


def _tieu_de(ws, cot, rong):
    for i, (ten, bb) in enumerate(cot, 1):
        c = ws.cell(row=1, column=i, value=ten + (" *" if bb else ""))
        c.font = DAM
        c.fill = VANG if bb else XAM
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[c.column_letter].width = rong[i - 1]
    ws.row_dimensions[1].height = 32
    ws.freeze_panes = "A2"


def _huong_dan(wb, dong):
    ws = wb.create_sheet("Huong dan", 0)
    for i, d in enumerate(dong, 1):
        ws.cell(row=i, column=1, value=d)
    ws["A1"].font = Font(bold=True, size=13)
    ws.column_dimensions["A"].width = 120
    return ws


def _danh_sach(wb, ten_cot):
    """Tạo sheet ẩn DS: mỗi danh sách 1 cột. Trả {tên: công thức vùng}."""
    ws = wb.create_sheet("DS")
    vung = {}
    for j, (ten, gt) in enumerate(ten_cot.items(), 1):
        ws.cell(row=1, column=j, value=ten)
        for i, v in enumerate(gt, 2):
            ws.cell(row=i, column=j, value=v)
        col = ws.cell(row=1, column=j).column_letter
        vung[ten] = f"=DS!${col}$2:${col}${max(len(gt), 1) + 1}"
    ws.sheet_state = "hidden"
    return vung


def _dv_list(ws, vung, cot_chu, tu=2, den=SO_DONG_MAU, canh_bao="Giá trị không có trong danh sách",
             cho_go_tay=False):
    """cho_go_tay=True: cho gõ chữ ngoài danh sách (chỉ cảnh báo); app sẽ tự khớp theo gợi ý khi nhập file."""
    dv = DataValidation(type="list", formula1=vung, allow_blank=True,
                        showErrorMessage=True, errorTitle="Sai giá trị", error=canh_bao,
                        errorStyle="warning" if cho_go_tay else "stop")
    ws.add_data_validation(dv)
    dv.add(f"{cot_chu}{tu}:{cot_chu}{den}")


def tao_mau_nhap_lieu(con, duong_dan, so_dong=SO_DONG_MAU):
    """File mẫu nhập bản ghi. Cột khớp 1-1 với trường trong từ điển dữ liệu."""
    dv = [f"{m} – {t}" for m, t in con.execute(
        "SELECT ma_don_vi, ten FROM don_vi WHERE ngung_dung=0 ORDER BY (cap='phong'), thu_tu, ma_don_vi")]
    # danh mục lá: chỉ hiện TÊN (không kèm khóa nội bộ); tên lá luôn duy nhất nên app tự quy ra khóa khi nhập
    nut = con.execute("SELECT key, parent_key, ma_hien_thi, ten, don_vi_tinh, la_la FROM danh_muc "
                      "WHERE ngung_dung=0 ORDER BY thu_tu, key").fetchall()
    ten_cua = {k: t for k, _, _, t, _, _ in nut}
    cha_cua = {k: p for k, p, *_ in nut}
    la = [t for k, _, _, t, _, l in nut if l]
    tt = [r[0] for r in con.execute("SELECT tinh_trang FROM tinh_trang_map ORDER BY rowid")]
    chon = {}
    for ds, v in con.execute("SELECT danh_sach, gia_tri FROM danh_sach_chon ORDER BY danh_sach, gia_tri"):
        chon.setdefault(ds, []).append(v)
    from .cau_hinh import HT_BAN_GHI
    wb = Workbook()
    ws = wb.active
    ws.title = "Nhap du lieu"
    cot = [("Mã tài sản", 0), ("Tên tài sản", 0), ("Danh mục tài sản", 1), ("Loại tài sản", 0),
           ("Nhóm tài sản", 0), ("Mã số/Số Serial/BKS…", 0), ("Năm sản xuất", 0), ("Năm sử dụng", 0),
           ("Đơn vị", 1), ("Nguồn gốc", 0), ("Số lượng quản lý", 1), ("Nguyên giá (đơn giá)", 0),
           ("Giá trị quản lý còn lại (đơn giá)", 0), ("Số lượng kiểm kê", 0), ("Tình trạng", 0),
           ("Ghi chú (Bộ phận quản lý…)", 0), ("Ngày nhập", 0),
           ("Nhãn hiệu", 0),
           ("Biển kiểm soát", 0), ("Số chỗ ngồi", 0), ("Dung tích xi lanh (cm³)", 0), ("Cấp công trình", 0),
           ("Số tầng", 0), ("Diện tích sàn xây dựng (m²)", 0), ("Địa chỉ", 0), ("Diện tích khuôn viên đất (m²)", 0),
           ("Hình thức", 0)]
    _tieu_de(ws, cot, [14, 30, 36, 18, 18, 20, 11, 11, 30, 16, 12, 16, 16, 12, 16, 28, 12, 16, 16, 10, 16, 16, 10, 16, 40, 14, 14, 22])
    vung = _danh_sach(wb, {"DonVi": dv, "DanhMuc": la, "TinhTrang": tt,
                           "LoaiTaiSan": chon.get("loai_tai_san", []),
                           "LoaiTaiSan2": chon.get("loai_tai_san2", []),
                           "NguonGoc": chon.get("nguon_goc", []),
                           "HinhThuc": list(HT_BAN_GHI.values())})
    _dv_list(ws, vung["DonVi"], "I", den=so_dong, canh_bao="Đơn vị chưa khớp danh sách. Vẫn giữ? App sẽ tự khớp theo chữ bạn gõ khi nhập file.", cho_go_tay=True)
    _dv_list(ws, vung["DanhMuc"], "C", den=so_dong, canh_bao="Tên chưa khớp danh sách. Vẫn giữ? App sẽ tự khớp theo chữ bạn gõ (1 phần tên, không dấu) khi nhập file; mở sheet 'Tra cuu danh muc' để tìm.", cho_go_tay=True)
    _dv_list(ws, vung["TinhTrang"], "O", den=so_dong)
    _dv_list(ws, vung["HinhThuc"], "AA", den=so_dong, canh_bao="Hình thức: Ô tô; Mô tô, xe máy; Nhà; Công trình kiến trúc; Đất; Không có thông tin riêng. Để trống = tự nhận.")
    for cl, k, n in (("D", "LoaiTaiSan", "loai_tai_san"), ("E", "LoaiTaiSan2", "loai_tai_san2"),
                     ("J", "NguonGoc", "nguon_goc")):
        if chon.get(n):
            _dv_list(ws, vung[k], cl, den=so_dong)
    tc = wb.create_sheet("Tra cuu danh muc")
    tc.append(["Nhóm gốc", "Đường dẫn nhóm", "Tên danh mục tài sản – copy vào cột Danh mục tài sản", "ĐVT"])
    for c in tc[1]:
        c.font, c.fill = DAM, XAM
    for k, p, ma, t, dvt, l in nut:
        if not l:
            continue
        duong, x = [], p
        while x:
            duong.append(ten_cua.get(x, "")); x = cha_cua.get(x)
        duong.reverse()
        tc.append([duong[0] if duong else "", " › ".join(duong), t, dvt or ""])
    for cl, w in zip("ABCD", (30, 60, 70, 10)):
        tc.column_dimensions[cl].width = w
    tc.freeze_panes = "A2"
    tc.auto_filter.ref = f"A1:D{max(tc.max_row, 2)}"        # bấm mũi tên ở đầu cột > ô tìm kiếm để lọc theo chữ
    so = DataValidation(type="whole", operator="greaterThanOrEqual", formula1="0", allow_blank=True,
                        showErrorMessage=True, errorTitle="Sai số", error="Nhập số nguyên không âm")
    ws.add_data_validation(so)
    for cl in "KLMN":
        so.add(f"{cl}2:{cl}{so_dong}")
    nam = DataValidation(type="whole", operator="between", formula1="1900", formula2="2100",
                         allow_blank=True, showErrorMessage=True, error="Năm 1900–2100")
    ws.add_data_validation(nam)
    for cl in "GH":
        nam.add(f"{cl}2:{cl}{so_dong}")
    ngay = DataValidation(type="date", operator="greaterThan", formula1="36526", allow_blank=True,
                          showErrorMessage=True, error="Nhập ngày hợp lệ (vd 2026-11-26)")
    ws.add_data_validation(ngay)
    ngay.add(f"Q2:Q{so_dong}")
    for r in range(2, min(so_dong, 2000) + 1):          # định dạng ngày cho 2000 dòng đầu
        ws.cell(row=r, column=17).number_format = "yyyy-mm-dd"
    _huong_dan(wb, [
        "HƯỚNG DẪN NHẬP LIỆU (file mẫu do app tạo ngày %s)" % dt.date.today().isoformat(),
        "1. Cột có dấu * là bắt buộc. Đơn vị, Danh mục, Tình trạng: chọn từ danh sách thả xuống.",
        "2. Cột Danh mục TS: chọn từ danh sách (chỉ hiện TÊN, không có mã) hoặc GÕ TAY 1 phần tên, không cần dấu, nhiều từ thứ tự bất kỳ (vd 'k59', 'sung ngan glock'). App tự khớp khi nhập file; nếu khớp nhiều mục sẽ báo kèm gợi ý.",
        "   Danh sách thả xuống của Excel 2016 không lọc theo chữ gõ: dùng sheet 'Tra cuu danh muc' (bấm mũi tên đầu cột > ô tìm kiếm) rồi copy tên, hoặc gõ tay như trên.",
        "   Dòng cha do app tự cộng.",
        "3. Số lượng quản lý và Số lượng kiểm kê là số PHÁT SINH TĂNG của lần nhập này (app cộng dồn). Không nhập số tổng.",
        "4. Mỗi dòng = 1 tài sản/lô tài sản (cùng danh mục có thể nhiều tên: Máy vi tính Dell, HP…) × 1 tình trạng.",
        "   Số lượng kiểm kê để TRỐNG = bằng Số lượng quản lý; sau đó phân loại chất lượng bằng chức năng Sửa trong app.",
        "5. Tình trạng để trống: tính vào cột 'Chưa phân loại'.",
        "6. Ngày nhập để trống: app lấy ngày nhập file. Định dạng AAAA-TT-NN.",
        "7. KHÔNG nhập cùng một file hai lần (số liệu cộng dồn). App sẽ chặn file đã nhập.",
        "8. Không đổi tên cột, không chèn cột, không xóa sheet 'DS' (sheet ẩn chứa danh sách chọn).",
        "9. Nhãn hiệu để trống được. Giá trị quản lý còn lại (đơn giá): app nhân với Số lượng quản lý và Số lượng kiểm kê; Hao mòn lũy kế = Nguyên giá − Giá trị còn lại, app tự tính.",
        "9b. Cột Biển kiểm soát, Số chỗ ngồi (ô tô), Dung tích xi lanh (mô tô, xe máy), Cấp công trình, Số tầng, Diện tích sàn (nhà, công trình kiến trúc), Địa chỉ, Diện tích (đất): chỉ điền cho danh mục có Hình thức tương ứng; mỗi xe/lô đất/căn nhà nên 1 dòng riêng.",
        "10. Loại tài sản và Nhóm tài sản chọn từ danh sách (sửa danh sách ở Thiết lập > Danh sách chọn).",
        "11. Dữ liệu tối đa khuyến nghị 50.000 dòng/file; file lớn hơn nên chia nhiều file."])
    wb.save(duong_dan)
    return {"don_vi": len(dv), "danh_muc_la": len(la)}


def tao_mau_danh_muc(con, duong_dan, kem_du_lieu=False):
    """Mẫu danh mục.
    - Mẫu trống: chỉ 4 cột STT hiển thị, Tên, Đơn vị tính, Cấp (tùy chọn). KHÔNG cần khóa/mã cha:
      app tự dựng cây và tự sinh khóa nội bộ.
    - kem_du_lieu=True: điền sẵn danh mục hiện có kèm khóa/mã cha (xuất - sửa - nhập lại, cập nhật đúng nút)."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Danh muc"
    n = 0
    if kem_du_lieu:
        cot = [("Mã danh mục (khóa)", 1), ("Mã cha", 0), ("STT hiển thị", 0),
               ("Tên danh mục", 1), ("Đơn vị tính", 0), ("Thứ tự", 0)]
        _tieu_de(ws, cot, [24, 24, 14, 60, 14, 10])
        for r in con.execute("""SELECT key, parent_key, ma_hien_thi, ten, don_vi_tinh, thu_tu FROM danh_muc
                                WHERE ngung_dung=0 ORDER BY thu_tu, key"""):
            ws.append(list(r))
            n += 1
        _huong_dan(wb, [
            "HƯỚNG DẪN SỬA DANH MỤC ĐÃ XUẤT (có khóa)",
            "1. Mã danh mục (khóa) và Mã cha do app sinh: GIỮ NGUYÊN để app cập nhật đúng nút. Mã cha trống = nhóm gốc.",
            "2. Sửa tên, STT hiển thị, Đơn vị tính tùy ý. Đổi Mã cha = chuyển nút sang nhóm khác.",
            "3. Dòng mới: tự đặt khóa không trùng khóa nào (vd M1, M2) và ghi Mã cha. Hoặc dùng mẫu trống (không cần khóa).",
            "4. Dòng nào có con là dòng tổng (không nhập số liệu); dòng không có con là danh mục lá.",
            "5. Danh mục không có trong file KHÔNG bị xóa. Không biến được danh mục đã có bản ghi thành dòng tổng.",
            "6. Tên lá không được trùng nhau. Có lỗi thì không nhập dòng nào."])
    else:
        cot = [("STT hiển thị", 0), ("Tên danh mục", 1), ("Đơn vị tính", 0), ("Cấp (tùy chọn)", 0), ("Hình thức (tùy chọn)", 0)]
        _tieu_de(ws, cot, [14, 70, 14, 14, 22])
        _huong_dan(wb, [
            "HƯỚNG DẪN NHẬP DANH MỤC TÀI SẢN (không cần mã/khóa)",
            "1. Chỉ cần Tên danh mục và Đơn vị tính. App tự dựng cây và tự sinh khóa nội bộ.",
            "2. Cách chia cấp (chọn 1 trong 2):",
            "   a) Để trống cột Cấp: app suy từ STT. Chữ cái A, B… = nhóm gốc; I, II, III… = cấp 2; 1, 2, 3 = cấp tiếp theo; 1.1, 1.1.1 thêm 1 cấp mỗi dấu chấm.",
            "   b) Điền cột Cấp = 1 (nhóm gốc), 2, 3… theo thứ tự dòng: dòng cấp n là con của dòng cấp n-1 gần nhất phía trên. Cách này dùng được cho mọi kiểu STT.",
            "3. Thứ tự dòng trong file = thứ tự hiển thị. Không cần cột Thứ tự.",
            "4. Dòng nào có dòng con ngay bên dưới là dòng tổng (không nhập số liệu); còn lại là danh mục lá.",
            "5. Tên lá trùng nhau: app tự thêm tên nhóm cha trong ngoặc để phân biệt và báo cho bạn biết.",
            "6. Nhập lại file: nút cùng cha và cùng tên được CẬP NHẬT (đơn vị tính, STT), không tạo trùng. Danh mục không có trong file không bị xóa.",
            "7. Hình thức (tùy chọn, ghi ở dòng nhóm là các nút con kế thừa): Nhà, Đất, Công trình kiến trúc, Ô tô, Mô tô xe máy. Quyết định trường nhập riêng (biển kiểm soát, số chỗ ngồi, dung tích…) và việc loại khỏi các mẫu báo cáo. Để trống = thường.",
            "8. Sau khi nhập có thể thêm, sửa, chuyển, đổi thứ tự, xóa nút ngay trên tab Danh mục."])
    wb.save(duong_dan)
    return n


def tao_mau_don_vi(con, duong_dan, kem_du_lieu=False):
    wb = Workbook()
    ws = wb.active
    ws.title = "Don vi"
    cot = [("Mã đơn vị", 1), ("Tên đơn vị", 1), ("Cấp (xa/phong)", 1), ("Thứ tự", 0), ("Nhóm địa bàn", 0)]
    _tieu_de(ws, cot, [16, 44, 16, 10, 22])
    vung = _danh_sach(wb, {"Cap": ["xa", "phong"]})
    _dv_list(ws, vung["Cap"], "C", den=1000, canh_bao="Chỉ nhập xa hoặc phong")
    n = 0
    if kem_du_lieu:
        for r in con.execute("""SELECT ma_don_vi, ten, cap, thu_tu, nhom_dia_ban FROM don_vi
                                WHERE ngung_dung=0 ORDER BY (cap='phong'), thu_tu, ma_don_vi"""):
            ws.append(list(r))
            n += 1
    _huong_dan(wb, [
        "HƯỚNG DẪN NHẬP DANH SÁCH ĐƠN VỊ",
        "1. Mã đơn vị duy nhất, không đổi sau khi đã có số liệu.",
        "2. Cấp: xa hoặc phong (cấp phòng dùng chung danh mục và mẫu với cấp xã).",
        "3. Thứ tự: thứ tự cột trong báo cáo. Nhóm địa bàn: để app chèn cột tổng theo nhóm.",
        "4. Nhập lại: mã trùng = cập nhật; đơn vị không có trong file không bị xóa."])
    wb.save(duong_dan)
    return n
