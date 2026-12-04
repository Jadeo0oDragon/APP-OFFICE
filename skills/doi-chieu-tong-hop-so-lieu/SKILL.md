---
name: doi-chieu-tong-hop-so-lieu
description: Quy trình kiểm thử đối chiếu số liệu tổng hợp của công cụ quản lý (theo danh mục, đơn vị, thời gian) với bộ số giả lập tính tay, gồm các bất biến cần kiểm và đo hiệu năng.
---

# Đối chiếu số liệu tổng hợp

## Khi dùng
Sau mỗi thay đổi ở bộ tổng hợp, nhập liệu hoặc mẫu xuất.

## Các bước
1. Dùng bộ dữ liệu giả lập nhỏ kèm kết quả tính tay (chỉ dữ liệu giả).
2. Chạy bộ tổng hợp, so từng ô với kết quả tính tay; viết thành test `pytest`.
3. Kiểm các bất biến:
   - Cộng dồn theo thời gian đúng, không tính lặp.
   - Chênh lệch = số kiểm kê - số quản lý, tính trên số đã cộng dồn.
   - Hàng cha = tổng hàng con trong cây danh mục.
   - Tổng toàn bộ = tổng các nhóm đơn vị; xuất riêng từng nhóm rồi cộng lại bằng tổng.
   - Các thành phần của một tổng cộng lại đúng bằng tổng; không có số âm.
4. Thử lọc: một đơn vị, nhiều đơn vị, theo nhóm, toàn bộ, theo khoảng thời gian.
5. Thử tải: bộ dữ liệu giả lớn (ví dụ 10.000 đến 50.000 dòng), đo RAM, thời gian nhập và xuất; so với mục tiêu đã đặt.
6. Báo kết quả dạng bảng: mục kiểm, kỳ vọng, thực tế, đạt hay không. Số liệu chưa kiểm chứng ghi rõ "CHƯA KIỂM CHỨNG - cần đối chiếu".

## Lưu ý
Kiểm tra đầu ra có hợp lý trước khi báo hiệu năng: kết quả 0 dòng hoặc thời gian bất thường thường do dữ liệu giả thiếu trường.
