# 4T Office App Toolkit

Bộ skill và agent cho Claude, đúc kết từ quá trình tự phát triển một ứng dụng văn phòng chạy offline bằng Python (tkinter, SQLite, Excel) trên Windows. Dùng được cho nhiều loại công cụ quản lý nội bộ, không gắn với một nghiệp vụ cụ thể nào.

Tác giả: 4T. Liên kết: https://www.facebook.com/share/18sAoTLhrL/?mibextid=wwXIfr

## Nội dung

| Loại | Tên | Công dụng |
| --- | --- | --- |
| Skill | `quy-trinh-phat-trien-app-van-phong-offline` | Quy trình chia giai đoạn, dữ liệu giả, nhật ký lỗi |
| Skill | `dong-goi-app-python-tkinter-windows` | PyInstaller onedir, quét gói, tự kiểm tra, chặn mạng bằng Firewall |
| Skill | `kiem-thu-giao-dien-tkinter-khong-man-hinh` | Chạy và chụp giao diện bằng xvfb |
| Skill | `kiem-tra-bao-mat-ung-dung-noi-bo` | Danh mục kiểm tra an toàn thông tin cho app offline |
| Skill | `doi-chieu-tong-hop-so-lieu` | Đối chiếu số liệu tổng hợp với số tính tay |
| Agent | `kiem-thu-doi-chieu` | Chạy test và đối chiếu số liệu |
| Agent | `ra-soat-ban-giao` | Rà soát trước khi đóng gói |
| Agent | `chuan-bi-phat-hanh-github` | Quét kho trước khi đăng công khai |

## Cài đặt

Sao chép kho này vào thư mục plugin của Claude Code, hoặc chép riêng từng thư mục trong `skills/` và file trong `agents/` vào thư mục cấu hình Claude của bạn.

## Ứng dụng mẫu: Quản lý theo dõi tài sản (V1.1.0)

Thư mục `quan-ly-tai-san/`: ứng dụng desktop Windows chạy offline (Python, tkinter, SQLite, Excel) để nhập số liệu tài sản, tổng hợp theo cây danh mục × đơn vị, đối chiếu kiểm kê – quản lý và xuất báo cáo Excel. Bản phổ thông, chỉ dùng dữ liệu giả lập kèm theo.

- Chạy thử từ mã nguồn: `pip install -r requirements.txt` rồi `python chay_ung_dung.py` (trong thư mục `quan-ly-tai-san`).
- Đóng gói `.exe`: chạy `dong_goi.bat` trên Windows có Python. Xem `docs/HUONG_DAN_CAI_DAT.md`.
- Kiểm thử: `PYTHONPATH=src python -m pytest -q`.

## Phạm vi và giới hạn

- Kho gồm tài liệu hướng dẫn (skill, agent) và một ứng dụng mẫu; không chứa dữ liệu thật của bất kỳ đơn vị nào.
- Người dùng tự chịu trách nhiệm về dữ liệu mình nhập và cách sử dụng công cụ do mình xây dựng, cũng như tuân thủ quy định của nơi mình công tác.
- Chưa kiểm chứng trên mọi máy: phản ứng của phần mềm diệt virus và SmartScreen với file `.exe` đóng gói; hãy tự thử.

## Thư viện bên thứ ba được nhắc tới

openpyxl, xlsxwriter, PyInstaller, pytest: mỗi thư viện theo giấy phép riêng của nó.

## Giấy phép

MIT, xem file `LICENSE`.
