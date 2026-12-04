# Từ điển dữ liệu – Công cụ theo dõi tài sản (bản 0.1, giai đoạn 1)

Mọi bảng nằm trong 1 file SQLite (WAL). Tên bảng/cột dùng tiếng Việt không dấu, snake_case.

## 1. don_vi (Đơn vị)
| Cột | Kiểu | Quy tắc |
|---|---|---|
| ma_don_vi | TEXT PK | Mã duy nhất, không đổi sau khi tạo |
| ten | TEXT | Tên hiển thị, sửa được |
| cap | TEXT | `xa` hoặc `phong` |
| thu_tu | INT | Thứ tự cột trong mẫu báo cáo |
| nhom_dia_ban | TEXT null | Nhóm địa bàn (tổng nhóm trong mẫu ma trận) |
| ngung_dung | INT 0/1 | Ngừng dùng thay cho xóa; xóa cứng chỉ khi chưa có bản ghi |

Số liệu khởi tạo: 102 đơn vị cấp xã, 27 đơn vị cấp phòng (danh sách do người dùng cung cấp, nhập vào app, không đưa vào mã nguồn/repo).

## 2. danh_muc (Danh mục tài sản – cây)
| Cột | Kiểu | Quy tắc |
|---|---|---|
| key | TEXT PK | Khóa nội bộ bất biến, không hiển thị |
| don_vi_tinh | TEXT | Đơn vị tính (Cái, Bộ, Chiếc…), chỉ có ý nghĩa ở danh mục lá; hiển thị ở cột ĐVT của mọi báo cáo |
| parent_key | TEXT null | Khóa cha. Null = gốc (nhóm A, B, C…) |
| ma_hien_thi | TEXT | Số thứ tự hiển thị (A, I, 1, 1.1…), sửa được |
| ten | TEXT | Tên đã chuẩn hóa (cắt khoảng trắng thừa). Tên lá không trùng; trùng thì thêm hậu tố phân biệt trong ngoặc |
| la_la | INT 0/1 | 1 = lá. Chỉ lá mới được nhập bản ghi |
| thu_tu | INT | Thứ tự dòng |
| ngung_dung | INT 0/1 | Ngừng dùng thay cho xóa |

Ràng buộc kiểm tra khi nhập mẫu danh mục: trùng key, thiếu cha, vòng lặp, lá có con.
Dòng cha = tổng các con trực tiếp, tính từ dưới lên theo từng lớp (A = I+II+III; I = 1+2+3; 1 = 1.1+1.2+1.3).

## 3. ban_ghi (Bản ghi nhập – chỉ thêm, không sửa)
| Cột | Kiểu | Quy tắc |
|---|---|---|
| id | INTEGER PK | Tự tăng |
| ma_don_vi | FK don_vi | |
| key_danh_muc | FK danh_muc | Phải là lá |
| ma_tai_san, so_serial_bks | TEXT null | |
| loai_tai_san, loai_tai_san2, nguon_goc | TEXT | Chọn từ danh sách cố định |
| nam_san_xuat, nam_su_dung | INT null | |
| sl_quan_ly | INT ≥ 0 | Số **phát sinh tăng** của lần nhập này |
| sl_kiem_ke | INT ≥ 0 | Số **phát sinh tăng** của lần nhập này |
| nguyen_gia_don_vi | INT null | Đơn giá theo bản ghi (VNĐ). Giá trị còn lại: để trống, làm ở bản nâng cấp |
| tinh_trang | TEXT | Chọn từ danh sách; ánh xạ sang nhóm chất lượng |
| ghi_chu | TEXT null | |
| ngay_nhap | DATE | Thời điểm nhập |
| nguoi_nhap | TEXT | |
| huy | INT 0/1 | 1 = đã hủy (sửa sai bằng hủy + nhập lại) |
| ly_do_huy, ngay_huy | TEXT null | Ghi nhật ký |

Tính toán (không lưu): chênh lệch = SL kiểm kê − SL quản lý (cộng dồn); nguyên giá = SL kiểm kê × nguyên giá đơn vị (CHƯA KIỂM CHỨNG: công thức nguyên giá chốt khi nhận mẫu báo cáo thật).

## 4. tinh_trang_map (Ánh xạ tình trạng → nhóm chất lượng)
| tinh_trang | nhom_chat_luong |
|---|---|
| Tốt | TOT |
| Trung bình | TB |
| Quá niên hạn | QN_HH |
| Hư hỏng | QN_HH |
Phần SL kiểm kê chưa phân loại = SL kiểm kê − (TOT+TB+QN_HH), hiển thị cột "Chưa phân loại" kèm cảnh báo; không để ra số âm.

## 5. Định mức (giữ như thiết kế ở tài liệu kế hoạch, mục 2)
- `can_cu` (tên căn cứ), `can_cu_gia_tri` (đơn vị × căn cứ × giá trị), `dinh_muc_quy_tac` (danh mục, kiểu tính, tham số, ngày hiệu lực, số văn bản căn cứ nhập tay).
- Kiểu tính: cố định; hệ số × căn cứ; bậc thang; kết hợp; tham chiếu định mức dòng khác; công thức tùy biến (bộ phân tích an toàn, không dùng eval).
- Thừa/thiếu = tổng đã cấp (SL kiểm kê cộng dồn) − định mức tính được.

## 6. Hệ phụ
- `danh_sach_chon(danh_sach, gia_tri)`: danh sách cố định cho loai_tai_san, loai_tai_san2, nguon_goc (danh sách rỗng = không ràng buộc). Tình trạng lấy từ `tinh_trang_map`.
- `nhap_file(sha256, ten_file, thoi_diem, so_dong)`: chặn nhập trùng cùng một file Excel (số liệu cộng dồn).
- `mau_bao_cao` (đường dẫn, phiên bản), `nhat_ky` (không chứa nội dung số liệu).

## 6b. File mẫu Excel do app tạo
- Mẫu nhập liệu: 15 cột khớp bảng ban_ghi; ô chọn Đơn vị/Danh mục lá/Tình trạng/Loại/Nguồn gốc lấy từ sheet ẩn `DS`; kiểm tra số ≥ 0, năm 1900–2100, ngày; sheet `Huong dan`.
- Mẫu danh mục (trống hoặc kèm danh mục hiện có để xuất–sửa–nhập lại), mẫu đơn vị.
- Nhập: xem trước toàn bộ file (lỗi theo số dòng Excel), xuất file lỗi, mặc định tất cả hoặc không, tùy chọn bỏ qua dòng lỗi.
- Tra cứu linh hoạt: ô đơn vị/danh mục nhận “MÃ – Tên”, chỉ mã, hoặc chỉ tên.

## 6c. Xuất Excel quy mô lớn
- xlsxwriter constant_memory, mỗi chỉ số 1 sheet, ghi giá trị (không công thức), tổng nhóm địa bàn / tổng cấp / tổng tỉnh, đóng băng cột mã–tên và dòng tiêu đề, nhóm dòng theo cấp cây, in A3 ngang lặp tiêu đề.
- Giao diện hiển thị theo trang cột (tối đa 20 cột/trang); bản đầy đủ 129 cột chỉ xuất ra Excel.

## 7. Phạm vi và mốc thời gian báo cáo
- Phạm vi: `xa`, `phong`, hoặc `ca_hai`. Tổng tỉnh = xã + phòng.
- Mặc định lấy mọi bản ghi `huy = 0` đến hiện tại; lọc thêm theo khoảng ngay_nhap, nam_su_dung, nam_san_xuat; lưu được bộ lọc.

## 8. Báo cáo chi tiết nhóm (cột theo thứ tự ưu tiên)
- Cột chiều: danh mục, năm sử dụng, năm sản xuất, nguồn gốc, loại tài sản, đơn vị, tình trạng. Cột số đo: SL quản lý, SL kiểm kê, chênh lệch, nguyên giá quản lý (= SL quản lý × đơn giá), nguyên giá kiểm kê (= SL kiểm kê × đơn giá).
- Thứ tự cột = thứ tự nhóm và sắp xếp. Mặc định: Danh mục | Năm sử dụng | Nguồn gốc | Đơn vị | SL quản lý | SL kiểm kê | Nguyên giá quản lý | Tình trạng.
- Có dòng Cộng theo cột chiều đầu tiên và dòng TỔNG CỘNG; tự tách sheet khi vượt 1.000.000 dòng.
- CHƯA KIỂM CHỨNG: cách tính nguyên giá, chốt khi nhận mẫu báo cáo thật.

## 9. In nhiều cột (vd 64 đơn vị)
- Độ rộng cột khớp số lớn nhất; tên đơn vị xoay dọc khi > 24 cột; tự chia trang ngang theo khổ A3/A4 và tỉ lệ in (mặc định A3, 80%); ưu tiên ngắt sau cột tổng nhóm; lặp cột mã–tên và dòng tiêu đề mỗi trang.


## 10. Bổ sung theo yêu cầu 26/11/2026 (bảng ban_ghi)
| Thay đổi | Quy tắc |
|---|---|
| ten_tai_san | Tên tài sản (cùng danh mục có nhiều tên: Máy vi tính Dell, HP, FPT…). Tìm kiếm được. |
| gia_tri_kk_con_lai_don_vi | Giá trị kiểm kê còn lại của 1 đơn vị tài sản: NHẬP TAY, điều chỉnh được (Sửa) sau khi đánh giá lại chất lượng. Giá trị KK còn lại = SL kiểm kê × trường này. |
| Giá trị quản lý còn lại | (cập nhật 26/11/2026) = SL quản lý × (đơn giá − hao mòn lũy kế đơn giá); hao mòn lũy kế NHẬP TAY (mục 11). Chưa nhập thì để trống, không đoán. Công thức khấu hao tự động (TT 141/2025/TT-BTC) làm sau. |
| Giá trị còn lại chênh lệch | (cập nhật 26/11/2026) = Giá trị KK còn lại − Giá trị QL còn lại: THỐNG NHẤT MỘT CHIỀU kiểm kê − quản lý cho cả số lượng, nguyên giá, giá trị còn lại (thay chiều ngược cũ). |
| thay_the_cho | id bản ghi cũ mà bản này thay thế (khi SỬA). |
| "Loại tài sản 2" → "Nhóm tài sản" | Chỉ đổi nhãn hiển thị/Excel; cột CSDL vẫn là loai_tai_san2; tiêu đề cũ "Loại tài sản 2" vẫn đọc được khi nhập Excel. |
| "SL quản lý (phát sinh)" → "Số lượng" | Số lượng nhập ở form = SL quản lý. SL kiểm kê để trống/mặc định = Số lượng, tình trạng "chưa phân loại"; điều chỉnh, phân loại chất lượng sau bằng Sửa. |
| Ghi chú (Bộ phận quản lý…) | Cột ghi_chu. |
| SỬA bản ghi | = hủy bản cũ (lý do "Sửa → #id mới: …") + ghi bản mới có thay_the_cho. Có thể tách 1 bản ghi thành nhiều bản ghi theo chất lượng. Bẫy CSDL chặn UPDATE trực tiếp mọi cột nội dung. Báo cáo chỉ tính bản ghi huy=0. |
| Số liệu tính (không lưu) | SL/Nguyên giá/Giá trị còn lại chênh lệch = kiểm kê − quản lý. |


## 11. Thuộc tính tài sản và cấu hình (bản 1.1.0)

| Mục | Quy tắc |
|---|---|
| Loại tài sản (bản ghi.loai_tai_san) | Danh sách chọn, sửa được ở Thiết lập > Danh sách chọn. Mặc định 3 giá trị: "Tài sản đặc biệt" / "Tài sản chuyên dùng" / "Tài sản phục vụ công tác quản lý". Chưa chọn loại thì được cảnh báo ở tab Tổng quan. |
| Nhóm tài sản (loai_tai_san2) | Danh sách chọn, sửa/bổ sung được. Mặc định 11 nhóm tên đầy đủ (Đất, Nhà, Công trình kiến trúc, Phương tiện đường bộ…). |
| nhan_hieu | Nhãn hiệu (tùy chọn). |
| hao_mon_luy_ke_don_vi | Hao mòn lũy kế theo đơn giá = nguyên giá − giá trị còn lại; NULL = chưa nhập → ô liên quan để trống. |
| danh_muc.hinh_thuc ("Dạng tài sản") | NULL=thường / nha / dat / cong_trinh / o_to / mo_to_xe_may; kế thừa từ nút cha. Quyết định các ô nhập riêng (biển kiểm soát, số chỗ, số tầng, diện tích…). |
| danh_muc.tinh_theo | NULL=số lượng / khoi_luong. |
| cau_hinh | co_quan_cap_tren, ten_don_vi_bao_cao (để trống, người dùng nhập) và các thiết lập giao diện (độ rộng cột, mẫu báo cáo đã lưu). |
| Chênh lệch | Mọi cột chênh lệch = kiểm kê − quản lý. |
| Thiếu số liệu | Không đoán: thiếu hao mòn/giá trị kiểm kê còn lại thì ô và tổng liên quan để trống kèm cảnh báo. |
