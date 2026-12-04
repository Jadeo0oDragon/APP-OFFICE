---
name: dong-goi-app-python-tkinter-windows
description: Đóng gói ứng dụng Python tkinter thành bản chạy trên Windows không cần cài Python bằng PyInstaller onedir; loại module mạng, quét nội dung gói, tự kiểm tra, sao lưu/khôi phục, hướng dẫn cài đặt và chặn mạng bằng Windows Firewall.
---

# Đóng gói app Python tkinter cho Windows

## Khi dùng
Giai đoạn đóng gói bản giao cho người dùng cuối, đặc biệt app offline chạy trên máy cá nhân.

## Các bước
1. **Chuẩn bị**: `requirements.txt` liệt kê đủ thư viện; xóa file thừa trong kho (file `.whl` tải về, file `.db` thử, thư mục `build/`, `dist/`).
2. **File spec** (`<ten_app>.spec`): chế độ `--onedir`, windowed (không hiện cửa sổ console), `datas` chỉ gồm thư mục tài nguyên giao diện (ảnh, biểu tượng), `excludes` loại `ssl`, `http`, `urllib3`, `requests`, `socket` nếu mã không dùng.
3. **Script build** (`dong_goi.bat`): cài thư viện và PyInstaller → chạy PyInstaller với file spec → chạy script quét gói → chạy exe với cờ `--kiem-tra`.
4. **Script quét gói** (`tools/kiem_tra_goi.py`): duyệt thư mục `dist/`, báo lỗi nếu có tên file thuộc danh sách cấm (module mạng, file `.db`, thư mục dữ liệu mẫu). Ngoại lệ hợp lệ: `base_library.zip`, thư mục `.dist-info`.
5. **Tự kiểm tra** (`--kiem-tra`): app tự chạy các kiểm tra (đọc tài nguyên, tạo CSDL tạm, kiểm tra không có module mạng khi chạy đóng gói) và ghi `kiem_tra_goi.txt`. Với kiểm tra "không có module": bắt `ImportError` riêng và coi là đạt, không nhầm với lỗi.
6. **Sao lưu/khôi phục**: nút Sao lưu; khôi phục phải tự chép dữ liệu hiện tại ra file dự phòng trước khi ghi đè.
7. **Hướng dẫn cài đặt** (`docs/HUONG_DAN_CAI_DAT.md`): A build, B cài đặt, C sao lưu/khôi phục, D xử lý sự cố và file nhật ký, E nâng cấp, F danh sách kiểm tra.

## Chặn mạng bằng Windows Firewall (khuyến nghị)
Chạy PowerShell với quyền Administrator, thay `<TenApp>` và `<DuongDanExe>`:

```powershell
New-NetFirewallRule -DisplayName "Chặn <TenApp>" -Direction Outbound -Program "<DuongDanExe>" -Action Block -Profile Any
New-NetFirewallRule -DisplayName "Chặn <TenApp>" -Direction Inbound  -Program "<DuongDanExe>" -Action Block -Profile Any
```

Kiểm tra trong `wf.msc`: mục Outbound Rules, Inbound Rules, và Monitoring > Firewall. Quy tắc gắn với đường dẫn file: đổi tên hoặc chuyển thư mục thì tạo lại quy tắc.

## Lưu ý
- Môi trường kiểm thử của Claude (Linux) không chạy được exe Windows: chỉ kiểm nội dung gói; người dùng chạy thật.
- Chưa kiểm chứng sẵn: phản ứng của phần mềm diệt virus và SmartScreen trên máy khác; báo kết quả thử thực tế vào tài liệu.
