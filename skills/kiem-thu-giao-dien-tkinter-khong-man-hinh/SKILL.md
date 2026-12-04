---
name: kiem-thu-giao-dien-tkinter-khong-man-hinh
description: Kiểm thử giao diện tkinter trong môi trường không có màn hình (Linux, xvfb) - chạy app, chụp ảnh từng tab, đóng hộp thoại phụ đệ quy, và biết giới hạn font tiếng Việt khi chụp.
---

# Kiểm thử giao diện tkinter không màn hình

## Khi dùng
Sau mỗi thay đổi giao diện, trước khi giao bản cho người dùng chạy thử trên Windows.

## Cách làm
1. Viết `tools/ui_smoke.py`: tạo cửa sổ chính, chuyển lần lượt qua từng tab, chờ giao diện vẽ xong (`update_idletasks`, `update`), lưu ảnh chụp từng tab.
2. Chạy bằng màn hình ảo:

```bash
xvfb-run -a -s "-screen 0 1500x900x24" python tools/ui_smoke.py /tmp/ui
```

3. Đóng hộp thoại phụ sau mỗi tab bằng hàm đệ quy duyệt mọi `Toplevel` con, tránh ảnh chụp bị lẫn hộp thoại cũ.
4. Chạy test logic: `PYTHONPATH=src python -m pytest -q`.

## Giới hạn
- Tk trong môi trường Linux thường thiếu font hỗ trợ: ảnh chụp mất dấu tiếng Việt, chữ nhỏ hơn thực tế. Chỉ dùng ảnh để kiểm bố cục.
- Chọn kiểu giao diện bằng bản demo chạy thật trên máy người dùng, không bằng ảnh từ môi trường kiểm thử.
- Không dùng dữ liệu thật khi chụp; dùng bộ dữ liệu giả.
