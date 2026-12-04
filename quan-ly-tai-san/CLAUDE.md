# CLAUDE.md – Công cụ quản lý, theo dõi tài sản (chạy offline)

## Mục tiêu
App desktop Windows 10 64-bit, một máy, chạy offline. Nhập số liệu tài sản, cộng dồn theo cây danh mục × đơn vị, đối chiếu kiểm kê – quản lý, xuất báo cáo Excel. Bản 1.1.0 là bản phổ thông, không kèm biểu mẫu riêng của một ngành nào.

## Công nghệ cố định
Python 3.10–3.13 64-bit, tkinter/ttk, SQLite (WAL), openpyxl (đọc, điền mẫu), xlsxwriter (bảng lớn), pytest, PyInstaller. Không pandas, không thư viện mạng, không telemetry.

## Quy tắc an toàn thông tin
1. Không đưa dữ liệu thật (tên đơn vị, số người, thực lực tài sản, thông tin cá nhân) vào mã nguồn, test, tài liệu, log, commit.
2. Chỉ dùng dữ liệu giả từ `tools/gen_dummy.py`. Cần ví dụ khác thì hỏi người dùng trước.
3. Nội dung nghi nhạy cảm: dừng và cảnh báo để người dùng tự xác định.
4. App không mở kết nối mạng; log không ghi nội dung số liệu; `*.db` và file báo cáo thật nằm ngoài kho (`.gitignore`).

## Quy tắc nghiệp vụ
- Bản ghi chỉ thêm (append-only); sửa = hủy bản cũ + ghi bản mới; số lượng không âm.
- SL quản lý, SL kiểm kê, nguyên giá mỗi lần nhập là phát sinh tăng; báo cáo cộng dồn.
- Chỉ nhập ở danh mục lá; dòng cha = tổng con trực tiếp (SQL đệ quy theo `parent_key`).
- Chênh lệch = kiểm kê − quản lý cho mọi cột (số lượng, nguyên giá, giá trị còn lại).
- Chất lượng tính từ `tinh_trang`; phần dư hiện "Chưa phân loại", không ra số âm.
- Định mức cấu hình được, có phiên bản và ngày hiệu lực; app không kèm số liệu định mức thật.
- Hao mòn lũy kế = nguyên giá − giá trị còn lại (đơn giá); thiếu dữ liệu thì để trống và cảnh báo, không đoán.
- Thứ tự cây danh mục (`thu_tu`) phải là thứ tự duyệt cây (cha trước con); `db.ket_noi` tự sửa khi mở CSDL.

## Quy ước mã
- Tên bảng/cột: tiếng Việt không dấu, snake_case. Chú thích và thông báo giao diện: tiếng Việt.
- UI không viết SQL; nghiệp vụ không import tkinter; hàm tính toán thuần để kiểm thử.

## Kiểm thử
- `PYTHONPATH=src python -m pytest -q` phải xanh (93 test ở bản 1.1.0).
- Giao diện: `xvfb-run -a -s "-screen 0 1500x900x24" python tools/ui_smoke.py <thư_mục_ảnh>` (ảnh trong môi trường không màn hình có thể mất dấu tiếng Việt).
- Hiệu năng (đo trên máy thật): `tools/do_hieu_nang.py`.

## Đóng gói và lỗi
- `dong_goi.bat` → `taisan.spec` (`--onedir`, không kèm tài nguyên ngoài) → `tools/kiem_tra_goi.py` → `QuanLyTaiSan.exe --kiem-tra`. Hướng dẫn ở `docs/HUONG_DAN_CAI_DAT.md`.
- Sao lưu/khôi phục: `src/taisan/sao_luu.py`. Nhật ký lỗi kỹ thuật: `src/taisan/nhat_ky_loi.py` (chỉ ghi loại lỗi và vị trí).
- Phiên bản ở `src/taisan/__init__.py`.

## Lịch sử phiên bản
- 1.1.0 (04/12/2026): bản phổ thông; gỡ biểu mẫu và thiết lập riêng của một ngành; nhóm tài sản mặc định trung lập; bỏ ảnh mã QR liên hệ trong gói.
- 1.0.1 (01/12/2026): sửa lỗi không mở được app khi thứ tự cây danh mục lệch; thêm nhật ký lỗi.
- 1.0.0 (29/11/2026): bản đóng gói đầu tiên.
