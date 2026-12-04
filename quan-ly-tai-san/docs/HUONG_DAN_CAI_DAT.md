# Hướng dẫn đóng gói, cài đặt, nâng cấp – Quản lý theo dõi tài sản V1.0.0

## A. Đóng gói (người phát triển, 1 lần mỗi phiên bản)
1. Máy có Python (đã dùng 3.13.7) và Internet (chỉ để cài thư viện).
2. Mở thư mục `asset_tool`, bấm đúp `dong_goi.bat` (hoặc mở PowerShell tại thư mục đó rồi gõ `.\dong_goi.bat`).
3. Script tự làm 4 bước: cài thư viện → đóng gói → quét nội dung gói → chạy `--kiem-tra`.
4. Kết quả: thư mục `dist\QuanLyTaiSan\`. Cuối màn hình phải có `KẾT QUẢ: ĐẠT` ở **cả hai** phần (quét nội dung gói và tự kiểm tra).
5. Gói **không chứa**: dữ liệu giả lập, file mẫu, test, công cụ phát triển, tài liệu, file `.db`, `cau_hinh.json`. Chỉ chứa chương trình. `tools\kiem_tra_goi.py` kiểm tra điều này.
6. Gói ~30–40 MB, chạy được trên Windows không cài Python.

## B. Cài đặt trên máy dùng
1. Chép **nguyên thư mục** `QuanLyTaiSan` vào nơi cố định, ví dụ `C:\Apps\QuanLyTaiSan` (không chạy trực tiếp từ USB hoặc từ file nén).
2. Bấm đúp `QuanLyTaiSan.exe`. Lần đầu: Windows có thể hỏi "Windows protected your PC" (file chưa ký số) → *More info* → *Run anyway*. Phần mềm diệt virus có thể cảnh báo nhầm với file đóng gói bằng PyInstaller: **CHƯA KIỂM CHỨNG – cần thử trên máy dùng thật**; nếu bị chặn, báo bộ phận quản trị máy.
3. Dữ liệu mặc định ở `C:\Users\<tên>\TaiSan\taisan.db` (cấu hình `cau_hinh.json` cùng thư mục). Muốn dùng file khác: nút **Thiết lập ▾ > Mở / tạo cơ sở dữ liệu khác…**
4. Tạo lối tắt (Shortcut) ra Desktop nếu cần.
5. Kiểm tra gói đủ thành phần (tùy chọn): mở PowerShell tại thư mục cài, gõ `.\QuanLyTaiSan.exe --kiem-tra`, rồi mở `kiem_tra_goi.txt` cùng thư mục; phải là `KẾT QUẢ: ĐẠT`.

## C. Sao lưu và khôi phục
- **Sao lưu:** nút **⟳ Sao lưu** trên thanh tiêu đề → chọn nơi lưu. Nên sao lưu hằng ngày làm việc và trước mỗi lần nâng cấp, nhập hàng loạt lớn, đổi tên nhóm hàng loạt. Tab Tổng quan cảnh báo khi chưa sao lưu.
- **Khôi phục:** **Thiết lập ▾ > Khôi phục từ bản sao lưu…** → chọn file sao lưu. Ứng dụng kiểm tra file (nguyên vẹn, đúng loại), hỏi xác nhận, rồi **tự chép dữ liệu hiện tại** sang `truoc_khoi_phuc_<ngày_giờ>.db` cùng thư mục với CSDL để quay lại nếu khôi phục nhầm. Bản sao lưu của phiên bản cũ được tự nâng cấp khi mở.
- Cũng có thể sao lưu thủ công: đóng ứng dụng, chép file `.db` (nếu có file `.db-wal`, `.db-shm` cùng tên thì chép cả).

## C2. Khi ứng dụng gặp sự cố (tự thoát, báo lỗi)
- Ứng dụng ghi nhật ký kỹ thuật vào `C:\Users\<tên>\TaiSan\loi_ung_dung.log` (tự xoay vòng khi >512 KB). Chỉ ghi thời điểm, **tên loại lỗi** và vị trí trong mã; **không ghi nội dung dữ liệu** hay nội dung thông báo lỗi. Nếu tiến trình sập đột ngột, vết sập cũng được ghi vào file này.
- Lỗi thông thường (file Excel đang mở, file hỏng, sai cột…) hiện thông báo tiếng Việt, ứng dụng **vẫn chạy**. Lỗi bất ngờ khác cũng hiện hộp thoại "Có lỗi bất ngờ" và không làm ứng dụng thoát.
- Khi cần báo lỗi: gửi nội dung vài dòng cuối của `loi_ung_dung.log` (đã kiểm tra không có dữ liệu nhạy cảm) cùng mô tả thao tác đang làm.

## D. Nâng cấp phiên bản
1. Sao lưu CSDL (mục C).
2. Đóng ứng dụng. **Xóa thư mục `QuanLyTaiSan` cũ, chép thư mục bản mới vào** (không chép đè lên bản cũ để tránh sót file cũ).
3. Mở bản mới: ứng dụng tự nâng cấp cấu trúc CSDL (thêm cột/bảng nếu cần), dữ liệu giữ nguyên (dữ liệu nằm ngoài thư mục cài đặt).
4. Nếu bản mới lỗi: quay lại thư mục cũ và khôi phục bản sao lưu ở bước 1 (bản mới có thể đã nâng cấp cấu trúc CSDL).

## E. Chặn ứng dụng kết nối mạng bằng Windows Firewall (khuyến nghị)
Ứng dụng không có mã kết nối mạng (đã quét mã nguồn). Quy tắc này là lớp bảo vệ thứ hai, ngăn mọi kết nối ra ngoài của file `.exe`.

**Cách 1 – PowerShell (nhanh):** mở PowerShell bằng *Run as administrator*, sửa đường dẫn cho đúng nơi cài:
```powershell
New-NetFirewallRule -DisplayName "Chan QuanLyTaiSan ra ngoai" -Direction Outbound `
  -Program "C:\Apps\QuanLyTaiSan\QuanLyTaiSan.exe" -Action Block -Profile Any
```
Chặn cả chiều vào (thường đã chặn sẵn, thêm cho chắc):
```powershell
New-NetFirewallRule -DisplayName "Chan QuanLyTaiSan chieu vao" -Direction Inbound `
  -Program "C:\Apps\QuanLyTaiSan\QuanLyTaiSan.exe" -Action Block -Profile Any
```
**Cách 2 – giao diện:** *Windows Defender Firewall with Advanced Security* → *Outbound Rules* → *New Rule…* → *Program* → *This program path* (chọn `QuanLyTaiSan.exe`) → *Block the connection* → tích cả Domain, Private, Public → đặt tên → *Finish*. Lặp lại với *Inbound Rules*.

**Kiểm tra:** `Get-NetFirewallRule -DisplayName "Chan QuanLyTaiSan*" | Format-Table DisplayName,Enabled,Direction,Action`
**Gỡ quy tắc:** `Remove-NetFirewallRule -DisplayName "Chan QuanLyTaiSan*"`
**Lưu ý:** quy tắc gắn với **đường dẫn** file; di chuyển thư mục cài thì tạo lại quy tắc. Quy tắc trên chỉ chặn chính `.exe`; không ảnh hưởng Excel hay các phần mềm khác.

## F. Bảng kiểm trước khi bàn giao
| Mục | Cách kiểm | Kết quả |
|---|---|---|
| Gói không lẫn dữ liệu thử nghiệm | `dong_goi.bat` bước 3: ĐẠT | |
| Gói đủ thành phần, chạy được | `--kiem-tra`: ĐẠT | |
| Mã nguồn không dùng thư viện mạng | test tự động `test_ma_nguon_khong_nhap_thu_vien_mang` (93 test đạt ở bản 1.1.0) | |
| Mở được app, tạo CSDL mới trên máy sạch | Chạy thử trên 1 máy chưa cài Python | |
| Sao lưu → khôi phục đúng số bản ghi | Thử với dữ liệu giả | |
| Quy tắc Firewall đã tạo | Mục E | |
| Không bị phần mềm diệt virus chặn | **CHƯA KIỂM CHỨNG** – thử trên máy thật | |
| Quy định nội bộ về cài phần mềm tự phát triển và chuyển file giữa máy cá nhân – máy cơ quan | **CHƯA KIỂM CHỨNG – cần đối chiếu quy định của đơn vị** | |
