---
name: quy-trinh-phat-trien-app-van-phong-offline
description: Quy trình phát triển ứng dụng văn phòng offline bằng Python (tkinter, SQLite, Excel) cùng Claude, theo từng giai đoạn nhỏ, dùng dữ liệu giả, có nhật ký lỗi không ghi nội dung dữ liệu. Dùng khi bắt đầu hoặc tổ chức lại một dự án app nội bộ.
---

# Quy trình phát triển app văn phòng offline

## Khi dùng
Bắt đầu dự án mới hoặc đưa dự án đang làm về nhịp làm việc ổn định.

## Nguyên tắc
1. Chốt ràng buộc ngay từ đầu và ghi vào `CLAUDE.md` của dự án: chạy offline, máy cá nhân Windows, chỉ dùng thư viện cần thiết, chỉ dùng dữ liệu giả trong mã nguồn và tài liệu.
2. Chia giai đoạn nhỏ. Mỗi giai đoạn giao một bản chạy được, có test, và có bước người dùng chạy thử trên máy thật.
3. Người dùng gửi ảnh chụp màn hình hoặc file kết quả; môi trường của Claude chỉ để kiểm thử logic, không thay được lần chạy thật trên Windows (hệ điều hành, font, Tk khác nhau).
4. Quy ước nghiệp vụ nêu bằng ví dụ rồi ghi thành quy tắc; lập sổ quy ước và đối chiếu trước khi viết mã.
5. Văn bản hiển thị trong ứng dụng (giới thiệu, bản quyền, phạm vi) do người dùng chốt từng câu; hỏi trước khi viết điều khoản.

## Các giai đoạn gợi ý
| Giai đoạn | Nội dung | Kết quả |
| --- | --- | --- |
| 1. Lõi dữ liệu | SQLite một file; bảng bản ghi chỉ thêm, không sửa (sửa = hủy bản cũ + ghi bản mới); danh mục dạng cây | Nền dữ liệu truy vết được |
| 2. Nhập liệu | Nhập tay và nhập từ Excel, có xem trước và báo lỗi từng dòng; file lỗi thì không ghi gì | Nhập an toàn |
| 3. Tổng hợp | Cộng dồn theo thời gian, đối chiếu hai nguồn số liệu, hàng cha bằng tổng hàng con | Bảng tổng hợp đúng |
| 4. Xuất báo cáo | Xuất Excel theo mẫu có ô điền tự động | Báo cáo dùng ngay |
| 5. Giao diện | Làm 2-3 bản demo chạy thật trên máy người dùng rồi chọn; thống nhất kiểu cho mọi tab | Giao diện nhất quán |
| 6. Kiểm chứng | Bộ dữ liệu giả cỡ lớn, đo hiệu năng, đối chiếu số liệu tính tay | Mốc hiệu năng đạt |
| 7. Đóng gói | Xem skill `dong-goi-app-python-tkinter-windows` | Bản chạy trên máy chưa cài Python |
| 8. Vá lỗi | Nhật ký lỗi kỹ thuật, tự sửa bất biến dữ liệu khi mở CSDL | Phiên bản vá |

## Nhật ký lỗi
- Ghi tại thư mục người dùng, chỉ ghi loại lỗi, tên file, số dòng, tên hàm.
- Tuyệt đối không ghi nội dung dữ liệu người dùng nhập.
- Bắt lỗi toàn cục, hiện hộp thoại thân thiện thay vì tự thoát.

## Bài học
- Bất biến dữ liệu (thứ tự cây, tổng cha = tổng con) kiểm tra khi mở CSDL, không chỉ khi ghi.
- Số đo vô nghĩa (0,05 giây, 0 MB) là dấu hiệu dữ liệu hoặc script sai; kiểm tra đầu ra trước khi báo cáo hiệu năng.
- Hàm tự kiểm tra phải phân biệt "không có" với "lỗi" (bắt `ImportError` riêng).
- Dọn kho mã trước khi nén (file tải về, dữ liệu thử).
- Lỗi không tái hiện được: cài nhật ký ngay từ phiên bản đầu.
