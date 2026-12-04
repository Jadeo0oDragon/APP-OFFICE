# -*- coding: utf-8 -*-
"""Tab Trợ giúp: giới thiệu, quy trình dùng, quy ước, hỏi đáp. Nội dung tĩnh, không chứa dữ liệu thật."""
import tkinter as tk
from tkinter import ttk

LIEN_KET_FB = "https://www.facebook.com/share/18sAoTLhrL/?mibextid=wwXIfr"

NOI_DUNG = [
    ("Giới thiệu", """TỔNG QUAN CÔNG CỤ
Đây là giới thiệu tổng quan cho Công cụ quản lý, theo dõi, tổng hợp và xuất báo cáo tài sản do 4T phát triển (trang cá nhân: xem liên kết bên dưới), thiết kế theo hướng hoạt động độc lập trên máy cá nhân (offline, không kết nối mạng) để bảo đảm an toàn dữ liệu nội bộ. Quá trình sử dụng, nếu cần điều chỉnh, góp ý, vui lòng phản hồi qua trang cá nhân bên dưới để hoàn thiện ứng dụng.

CÁC CHỨC NĂNG CHÍNH

1. Nhập và lưu trữ dữ liệu tập trung
• Nhập linh hoạt: Hỗ trợ nhập từng tài sản thủ công hoặc nhập hàng loạt từ file Excel.
• Lưu trữ 1 file cơ sở dữ liệu: Toàn bộ dữ liệu được lưu tập trung trong một file cơ sở dữ liệu cục bộ trên máy, dễ sao lưu và di chuyển.
• An toàn thông tin: Ứng dụng không kết nối mạng, hạn chế rủi ro rò rỉ dữ liệu tài sản ra bên ngoài.

2. Tổng hợp và đối chiếu số liệu
• Tổng hợp đa chiều: Tổng hợp số lượng/giá trị theo Danh mục × Đơn vị.
• Đối chiếu kiểm kê – quản lý: Tính toán chênh lệch giữa số liệu kiểm kê thực tế và số liệu quản lý trên sổ sách.
• Theo dõi giá trị tài sản: Quản lý nguyên giá và giá trị còn lại phục vụ theo dõi và báo cáo.

3. Xuất báo cáo Excel đa dạng
• Báo cáo ma trận: Thống kê chéo giữa các nhóm danh mục và đơn vị.
• Báo cáo chi tiết: Liệt kê danh sách tài sản kèm thuộc tính, giá trị và trạng thái.
• Báo cáo thực lực – định mức: Đối chiếu số lượng/giá trị thực tế với định mức được giao.
• Báo cáo tùy biến: tự chọn danh mục, chỉ số, bố cục; hoặc điền số liệu vào file mẫu Excel của riêng bạn.

4. Truy vết thay đổi (Nhật ký & Bản ghi)
• Không ghi đè dữ liệu lịch sử: Mọi thao tác sửa đổi hoặc hủy đều lưu vết thay đổi thay vì ghi đè mất dấu.
• Tra cứu minh bạch: Xem lại lịch sử biến động và dữ liệu truy xuất tại tab Nhật ký và Bản ghi.

PHIÊN BẢN
• Phiên bản: V{PHIEN_BAN} – phát hành ngày {NGAY}.
• Ghi chú V1.1.0: bản phổ thông dùng chung cho mọi đơn vị; bỏ các biểu mẫu và thiết lập riêng của một ngành; nhóm tài sản mặc định trung lập; giữ nguyên nhập liệu, tổng hợp, định mức, báo cáo ma trận/chi tiết/thực lực – định mức/tùy biến, nhật ký, sao lưu.
• Ghi chú V1.0.1: sửa lỗi không mở được ứng dụng khi thứ tự cây danh mục bị lệch (tự sửa khi mở CSDL); thêm nhật ký lỗi kỹ thuật và thông báo lỗi file Excel dễ hiểu hơn.
• Ghi chú V1.0.0: bản phát hành đầu tiên, gồm nhập liệu (thủ công, Excel), tổng hợp, định mức, xuất báo cáo, nhật ký và sao lưu.
• Khi góp ý hoặc báo lỗi, vui lòng nêu số phiên bản ở trên để tiện xử lý.

PHẠM VI VÀ GIỚI HẠN SỬ DỤNG
• Số liệu do người nhập chịu trách nhiệm; ứng dụng không tự kiểm chứng nguồn và độ chính xác của dữ liệu đầu vào.
• Kết quả tổng hợp, báo cáo chỉ là công cụ hỗ trợ; trước khi gửi, ký hoặc sử dụng chính thức cần đối chiếu với sổ sách, văn bản hiện hành và biểu mẫu gốc.
• Thiếu dữ liệu thì ô liên quan để trống kèm cảnh báo, ứng dụng không tự suy đoán số liệu.
• Ứng dụng là công cụ hỗ trợ tổng hợp, chạy offline trên máy người dùng; dữ liệu và kết quả do người dùng nhập, kiểm tra và quản lý.

BẢN QUYỀN VÀ ĐIỀU KHOẢN SỬ DỤNG
• Công cụ do 4T phát triển để phục vụ công việc, chia sẻ sử dụng nội bộ.
• Không sử dụng vào mục đích thương mại.
• Công cụ được cung cấp trên tinh thần hỗ trợ công việc, người dùng tự chịu trách nhiệm về dữ liệu và kết quả sử dụng."""),
    ("Quy trình dùng", """1. Danh mục: nhập cây danh mục từ Excel (Tệp mẫu: cột STT, Tên, ĐVT; Cấp và Dạng tài sản là tùy chọn) hoặc thêm tay.
   Không cần mã/khóa: app tự sinh khóa nội bộ, người dùng chỉ thấy TÊN.
2. Đơn vị: nhập danh sách đơn vị (hai cấp), thứ tự, nhóm.
3. Nhập liệu: chọn Đơn vị, Danh mục tài sản bằng cách gõ vài chữ (không cần dấu); nhập SL quản lý, SL kiểm kê, nguyên giá,
   Giá trị quản lý còn lại (đơn giá). Hao mòn lũy kế tự tính = Nguyên giá − Giá trị còn lại.
   Hoặc dùng mẫu Excel nhập liệu (có sheet "Tra cuu danh muc") rồi nhập hàng loạt.
4. Bản ghi: tra cứu, sửa (tạo bản ghi mới thay thế bản cũ), hủy; nút "Cột hiển thị" để ẩn/hiện cột.
5. Tổng hợp: xem nhanh số liệu theo danh mục × đơn vị.
6. Xuất báo cáo: chọn phạm vi + (tùy chọn) "Chọn đơn vị…" nhiều đơn vị, rồi chọn loại báo cáo.
7. Định mức (tab Định mức): quy tắc có 5 kiểu – cố định; hệ số × căn cứ (số người, số trụ sở, số đơn vị × tỷ lệ %); theo nhóm đơn vị (loại đơn vị × tham số); công thức; bậc thang. Kết quả của các đơn vị được cộng dồn. Sửa/thay thế = thêm phiên bản mới. Nhập tay hoặc “Xuất Excel” → sửa → “Nhập định mức từ Excel”."""),
    ("Quy ước", """• Dạng tài sản: Nhà / Đất / Công trình kiến trúc / Ô tô / Mô tô, xe máy (cột Dạng tài sản trong file danh mục, hoặc gán ở tab Danh mục).
  - Nhà, đất, công trình kiến trúc: vào các báo cáo như tài sản thường (danh mục không có dữ liệu thì để trống). Nhập thêm cấp công trình, số tầng, diện tích sàn (nhà, công trình) hoặc địa chỉ, diện tích (đất).
  - Ô tô: nhập thêm biển kiểm soát, số chỗ ngồi. Mô tô, xe máy: biển kiểm soát, dung tích xi lanh. Danh mục có tên Nhà, Đất, Công trình, Ô tô, Mô tô, Xe máy được tự nhận dạng; tên khác thì gán ở tab Danh mục.
• Chênh lệch = SL kiểm kê − SL quản lý.
• Đổi tên nhóm tài sản cho bản ghi cũ: Thiết lập > Đổi tên nhóm tài sản hàng loạt…
• Giá trị còn lại dùng chung cho SL quản lý và SL kiểm kê (theo đơn giá). Thiếu giá trị này: ô liên quan để TRỐNG kèm cảnh báo, app không đoán.
• Nhóm tài sản mặc định có 11 nhóm đầy đủ tên (Đất, Nhà, Phương tiện đường bộ, Thiết bị văn phòng…); đổi ở Thiết lập > Danh sách chọn.
  Bản ghi cũ vẫn giữ tên nhóm cũ cho đến khi bạn sửa.
• Báo cáo chỉ dùng số liệu đã nhập; ô nào thiếu dữ liệu được để trống kèm cảnh báo."""),
    ("Báo cáo tùy biến", """• Tab Xuất báo cáo > "4. Báo cáo tùy biến": chọn danh mục (nhóm cha = tổng các mục con), chỉ số, bố cục; đơn vị chọn ở khung phạm vi.
• "Lưu mẫu" để dùng lại; chọn mẫu trong danh sách để nạp.
• Điền mẫu Excel có sẵn: đặt trong ô hai dấu ngoặc nhọn kép dạng  Danh mục | Chỉ số | Đơn vị  (bỏ Đơn vị hoặc gõ * = tổng tất cả).
  Dùng nút "Tạo file mẫu giả định…" để xem ví dụ. Ô lỗi sẽ được liệt kê và để trống.
• Chỉ số hợp lệ: SL quản lý, SL kiểm kê, Chênh lệch, Nguyên giá, Giá trị còn lại.
• TẠO MẪU MỚI khi có yêu cầu báo cáo mới (không cần sửa chương trình): (1) bấm "Bảng tra cứu để dựng mẫu mới…" lấy file tên danh mục/đơn vị/chỉ số kèm chuỗi dán sẵn;
  (2) dựng biểu mẫu trong Excel theo yêu cầu, dán chuỗi vào ô cần số liệu, lưu .xlsx; (3) "Điền mẫu Excel có ô {{…}}…" để xuất. Công thức và định dạng trong mẫu được giữ nguyên.
  Số liệu chỉ lấy từ dữ liệu đã nhập; ô sai tên để trống và được liệt kê."""),
    ("Dạng tài sản", """• Dạng tài sản (Ô tô; Mô tô, xe máy; Nhà; Công trình kiến trúc; Đất; Không có thông tin riêng) quyết định các ô nhập riêng (biển kiểm soát, số tầng, diện tích…).
• Ghi được ở cả 3 cách nhập: tab Nhập liệu (ô "Hình thức đặc thù"), tab Bản ghi > Sửa (ô "Dạng tài sản"), file Excel import (cột "Hình thức").
• Để trống / "Tự nhận" = app tự suy: danh mục (kể cả mục cha như "PHƯƠNG TIỆN ĐƯỜNG BỘ (ô tô)") > nhóm tài sản > tên tài sản.
• Bản ghi đã ghi riêng dạng thì dạng đó được ưu tiên hơn danh mục. Tab Bản ghi có cột "Dạng tài sản", dấu * = ghi riêng trên bản ghi.
• Tab Bản ghi/Tổng hợp: nút "Độ rộng cột…" chọn nhiều cột một lúc, đặt chung độ rộng hoặc "Vừa nội dung"; app nhớ độ rộng theo tên cột."""),
    ("Hỏi đáp", """H: App không nhận ra ô tô, nhà, đất?  Đ: App nhận theo dạng gán ở danh mục, rồi theo tên danh mục, nhóm tài sản, tên tài sản. Nếu vẫn sót, gán dạng ở tab Danh mục hoặc chọn “Hình thức đặc thù” ở tab Nhập liệu.
H: Ô Giá trị còn lại trống?  Đ: Bản ghi chưa nhập Giá trị quản lý còn lại; bổ sung ở tab Bản ghi (Sửa).
H: Số kiểm kê và quản lý không khớp với tính tay?  Đ: Kiểm tra bộ lọc ngày/năm/đơn vị ở khung Phạm vi dữ liệu, bản ghi đã hủy.
H: Danh mục trùng tên?  Đ: Khi nhập Excel, tên lá trùng được thêm "(tên nhóm cha)" và cảnh báo.
H: Sao lưu?  Đ: Thiết lập > Sao lưu cơ sở dữ liệu (hoặc nút Sao lưu trên thanh tiêu đề); nên sao lưu định kỳ."""),
]


class TabTroGiup(ttk.Frame):
    def __init__(self, app, parent):
        super().__init__(parent, padding=8)
        self.app = app
        self.columnconfigure(0, weight=1); self.rowconfigure(0, weight=1)
        nb = ttk.Notebook(self)
        nb.grid(row=0, column=0, sticky="nsew")
        for ten, nd in NOI_DUNG:
            f = ttk.Frame(nb, padding=4)
            f.columnconfigure(0, weight=1); f.rowconfigure(0, weight=1)
            t = tk.Text(f, wrap="word", relief="flat", padx=10, pady=8, height=20)
            vs = ttk.Scrollbar(f, orient="vertical", command=t.yview)
            t.configure(yscrollcommand=vs.set)
            from .. import NGAY_PHAT_HANH, __version__
            t.insert("1.0", nd.replace("{PHIEN_BAN}", __version__).replace("{NGAY}", NGAY_PHAT_HANH))
            if ten == "Giới thiệu":
                self._them_lien_he(t)
            t.configure(state="disabled")
            t.grid(row=0, column=0, sticky="nsew"); vs.grid(row=0, column=1, sticky="ns")
            nb.add(f, text=ten)

    def _them_lien_he(self, t):
        """Cuối phần Giới thiệu: liên kết trang cá nhân (chỉ hiện và sao chép, app không tự mở mạng)."""
        t.insert("end", "\n\nLIÊN HỆ, GÓP Ý\nTrang cá nhân: " + LIEN_KET_FB + "\n")

        def chep():
            self.clipboard_clear()
            self.clipboard_append(LIEN_KET_FB)
            self.app.trang_thai("Đã sao chép liên kết trang cá nhân; dán vào trình duyệt để mở.")
        t.window_create("end", window=ttk.Button(t, text="Sao chép liên kết", command=chep))
        t.insert("end", "\n")
