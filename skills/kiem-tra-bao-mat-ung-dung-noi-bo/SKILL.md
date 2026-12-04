---
name: kiem-tra-bao-mat-ung-dung-noi-bo
description: Danh mục kiểm tra an toàn thông tin cho ứng dụng Python chạy offline nội bộ - không kết nối mạng, không telemetry, dữ liệu và nhật ký an toàn - trước khi đóng gói hoặc bàn giao.
---

# Kiểm tra an toàn ứng dụng nội bộ (offline)

## Khi dùng
Trước khi đóng gói `.exe` hoặc bàn giao một phiên bản.

## Danh mục kiểm tra
1. Mã nguồn và phụ thuộc: không import thư viện mạng (`requests`, `urllib`, `socket`, `http`...) trừ khi đã được chấp thuận; liệt kê toàn bộ thư viện trong `requirements.txt`.
2. Không telemetry, không tự cập nhật, không gọi dịch vụ ngoài; PyInstaller không kéo theo gói thừa.
3. Dữ liệu: file `.db` và thư mục mẫu để trong thư mục có phân quyền phù hợp; có chức năng sao lưu và khôi phục.
4. Nhật ký: chỉ ghi thao tác và loại lỗi, không ghi nội dung dữ liệu.
5. Đầu vào: kiểm tra hợp lệ mọi dữ liệu nhập và file Excel nhập; công thức do người dùng khai báo dùng bộ phân tích an toàn, không `eval` mã tùy ý.
6. Triển khai: khuyến nghị chặn kết nối ra ngoài của file `.exe` bằng Windows Firewall.
7. Quy định của nơi sử dụng: đối chiếu quy định nội bộ về cài phần mềm tự phát triển và chuyển file giữa các máy (ghi rõ kết quả: đã đối chiếu hay chưa).

## Kết quả
Bảng: mục kiểm, đạt hay không, ghi chú; liệt kê rõ phần người dùng phải tự xác định.
