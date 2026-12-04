# -*- coding: utf-8 -*-
"""Cấu hình đi theo CSDL + đặc tính danh mục (dạng tài sản, cách tính).
Không chứa dữ liệu thật: mọi tên đơn vị, họ tên, chức vụ do người dùng nhập khi dùng."""
import json
import re

from .danh_muc import LoiDuLieu, bo_dau, chuan_hoa_ten

# ---- 3 loại tài sản mặc định (giá trị lưu ở bản ghi.loai_tai_san; sửa được ở Thiết lập > Danh sách chọn) ----
LOAI_DAC_BIET = "Tài sản đặc biệt"
LOAI_CHUYEN_DUNG = "Tài sản chuyên dùng"
LOAI_PHUC_VU = "Tài sản phục vụ công tác quản lý"
LOAI_TAI_SAN = {"A": LOAI_DAC_BIET, "B": LOAI_CHUYEN_DUNG, "C": LOAI_PHUC_VU}

# ---- 8 nhóm tài sản (bản ghi.loai_tai_san2). Quy ước 'MÃ - Tên': mã nhóm = phần trước ' - ' ----
# Quy ước (người dùng thống nhất): ghi ĐẦY ĐỦ tên, không viết tắt; danh sách sửa/bổ sung được ở Thiết lập > Danh sách chọn.
NHOM_MAC_DINH = ["Đất", "Nhà", "Công trình kiến trúc", "Phương tiện đường bộ", "Phương tiện đường thủy",
                 "Phương tiện đường không", "Thiết bị văn phòng", "Thiết bị chuyên dùng", "Công cụ, dụng cụ",
                 "Vật tư tiêu hao", "Các loại khác"]

HINH_THUC = {None: "Thường", "nha": "Nhà", "dat": "Đất", "cong_trinh": "Công trình kiến trúc",
             "o_to": "Ô tô", "mo_to_xe_may": "Mô tô, xe máy"}
# Trường thông tin riêng theo hình thức (cột ban_ghi, nhãn nhập liệu, kiểu: s = chữ, n = số nguyên, r = số thực)
TRUONG_THEO_HINH_THUC = {
    "o_to": [("bien_kiem_soat", "Biển kiểm soát", "s"), ("so_cho_ngoi", "Số chỗ ngồi", "n")],
    "mo_to_xe_may": [("bien_kiem_soat", "Biển kiểm soát", "s"), ("dung_tich_xi_lanh", "Dung tích xi lanh (cm³)", "n")],
    "nha": [("cap_cong_trinh", "Cấp công trình", "s"), ("so_tang", "Số tầng", "n"),
            ("dien_tich_san", "Diện tích sàn xây dựng (m²)", "r")],
    "cong_trinh": [("cap_cong_trinh", "Cấp công trình", "s"), ("so_tang", "Số tầng", "n"),
                   ("dien_tich_san", "Diện tích sàn xây dựng (m²)", "r")],
    "dat": [("dia_chi", "Địa chỉ", "s"), ("dien_tich", "Diện tích khuôn viên đất (m²)", "r")],
}
TRUONG_RIENG = ["bien_kiem_soat", "so_cho_ngoi", "dung_tich_xi_lanh", "cap_cong_trinh", "so_tang",
                "dien_tich_san", "dia_chi", "dien_tich"]
LOAI_TRU_BAO_CAO = ()     # nhà, đất, công trình kiến trúc VẪN vào báo cáo (không loại trừ); không có dữ liệu = để trống
TINH_THEO = {None: "Số lượng", "khoi_luong": "Khối lượng"}

K_CO_QUAN = "co_quan_cap_tren"             # (để dành) tên cơ quan in ở đầu báo cáo
K_DON_VI = "ten_don_vi_bao_cao"            # tên đơn vị: để trống, người dùng nhập
MAC_DINH = {K_CO_QUAN: "", K_DON_VI: ""}


def lay(con, khoa):
    r = con.execute("SELECT gia_tri FROM cau_hinh WHERE khoa=?", (khoa,)).fetchone()
    return r[0] if r else MAC_DINH.get(khoa, "")


def dat(con, khoa, gia_tri):
    with con:
        con.execute("INSERT INTO cau_hinh(khoa,gia_tri) VALUES(?,?) "
                    "ON CONFLICT(khoa) DO UPDATE SET gia_tri=excluded.gia_tri", (khoa, str(gia_tri)))
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES('dat_cau_hinh',?)", (khoa,))


def nap_mac_dinh(con):
    """CSDL MỚI (chưa có bản ghi): nạp danh sách chọn Loại tài sản (3 loại) và Nhóm tài sản (11 nhóm)
    nếu đang trống. CSDL đã có số liệu thì không đụng để khỏi chặn giá trị cũ."""
    cu = [r[0] for r in con.execute("SELECT gia_tri FROM danh_sach_chon WHERE danh_sach='loai_tai_san2' ORDER BY rowid")]
    if con.execute("SELECT 1 FROM ban_ghi LIMIT 1").fetchone() and cu:
        return False
    with con:
        for ds, gt in (("loai_tai_san", list(LOAI_TAI_SAN.values())), ("loai_tai_san2", NHOM_MAC_DINH)):
            if not con.execute("SELECT 1 FROM danh_sach_chon WHERE danh_sach=? LIMIT 1", (ds,)).fetchone():
                con.executemany("INSERT INTO danh_sach_chon VALUES(?,?)", [(ds, v) for v in gt])
    return True


def tach_ma_nhom(nhom):
    """'TBVP - Thiết bị văn phòng' -> ('TBVP', 'Thiết bị văn phòng'); không có ' - ' -> ('', nhóm)."""
    s = chuan_hoa_ten(nhom)
    if " - " in s:
        a, b = s.split(" - ", 1)
        return a.strip(), b.strip()
    return "", s


# ---------- đặc tính nút danh mục ----------
def dat_dac_tinh_danh_muc(con, key, hinh_thuc=None, tinh_theo=None):
    """hinh_thuc: None|nha|dat|cong_trinh|o_to|mo_to_xe_may ; tinh_theo: None|khoi_luong. Nút con kế thừa nút cha
    nếu chính nó để trống."""
    if hinh_thuc not in HINH_THUC:
        raise LoiDuLieu([f"Hình thức không hợp lệ: {hinh_thuc!r}"])
    if tinh_theo not in TINH_THEO:
        raise LoiDuLieu([f"Cách tính không hợp lệ: {tinh_theo!r}"])
    if not con.execute("SELECT 1 FROM danh_muc WHERE key=?", (key,)).fetchone():
        raise LoiDuLieu([f"Không có danh mục: {key}"])
    with con:
        con.execute("UPDATE danh_muc SET hinh_thuc=?, tinh_theo=? WHERE key=?", (hinh_thuc, tinh_theo, key))
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES('dat_dac_tinh_danh_muc',?)", (key,))


def suy_hinh_thuc_theo_ten(ten):
    """Đoán hình thức từ tên danh mục/nhóm khi người dùng chưa gán ở tab Danh mục (None nếu không nhận ra)."""
    # dấu câu → khoảng trắng để "(ô tô)", "ô tô," vẫn nhận ra
    t = " " + " ".join(re.sub(r"[^\w]+", " ", bo_dau(ten)).split()) + " "
    if " mo to " in t or " xe may " in t or " xe gan may " in t:
        return "mo_to_xe_may"
    if " o to " in t or " phuong tien duong bo " in t:      # mục "PHƯƠNG TIỆN ĐƯỜNG BỘ (ô tô)": mọi nút con là ô tô
        return "o_to"
    if " cong trinh " in t:
        return "cong_trinh"
    if t.startswith(" nha ") or t.strip() == "nha":
        return "nha"
    if t.startswith(" dat ") or t.strip() == "dat":
        return "dat"
    return None


_TU_XE_O_TO = (" o to ", " xe tai ", " xe ban tai ", " xe khach ", " xe cuu thuong ", " xe cuu hoa ", " xe chi huy ", " xe cho ")


def suy_hinh_thuc_phuong_tien(ten):
    """Đoán ô tô / mô tô, xe máy từ TÊN TÀI SẢN khi danh mục chưa gán hình thức (nhà, đất không đoán theo tên bản ghi)."""
    t = " " + bo_dau(ten).strip() + " "
    if " mo to " in t or " xe may " in t or " xe gan may " in t:
        return "mo_to_xe_may"
    if any(k in t for k in _TU_XE_O_TO):
        return "o_to"
    return None


# Hình thức ghi trực tiếp trên từng bản ghi (cột ban_ghi.hinh_thuc); trống = tự nhận; "thuong" = chủ động không có thông tin riêng
HT_BAN_GHI = {"thuong": "Không có thông tin riêng", "o_to": "Ô tô", "mo_to_xe_may": "Mô tô, xe máy", "nha": "Nhà",
              "cong_trinh": "Công trình kiến trúc", "dat": "Đất"}
TU_NHAN = "Tự nhận theo danh mục / tên tài sản"


def ma_hinh_thuc_ban_ghi(v):
    """Nhãn hoặc mã (gõ không dấu cũng được) -> mã lưu trong ban_ghi.hinh_thuc. Trống/'tự nhận' -> None. Sai -> ValueError."""
    s = " ".join(bo_dau(v or "").replace("_", " ").split())
    if not s or s.startswith("tu nhan") or s in ("tu dong", "auto"):
        return None
    for ma, nhan in HT_BAN_GHI.items():
        if s in (ma.replace("_", " "), " ".join(bo_dau(nhan).split())):
            return ma
    alias = {"mo to": "mo_to_xe_may", "xe may": "mo_to_xe_may", "mo to xe may": "mo_to_xe_may", "mo to, xe may": "mo_to_xe_may",
             "cong trinh": "cong_trinh", "thuong": "thuong", "khong co": "thuong"}
    if s in alias or s.replace(",", "") in alias:
        return alias.get(s) or alias[s.replace(",", "")]
    raise ValueError(f"Hình thức không hợp lệ: {v!r} (Ô tô; Mô tô, xe máy; Nhà; Công trình kiến trúc; Đất; Không có thông tin riêng; hoặc để trống = tự nhận)")


def hinh_thuc_hieu_luc(ht_ban_ghi, ht_danh_muc, nhom=None, ten_ts=None, so_cho=None, dung_tich=None):
    """Hình thức dùng cho báo cáo/nhập liệu, theo thứ tự ưu tiên:
    ghi trên bản ghi > gán/suy ở danh mục (kể cả mục cha) > Nhóm tài sản > tên tài sản > trường riêng đã nhập."""
    if ht_ban_ghi:
        return None if ht_ban_ghi == "thuong" else ht_ban_ghi
    if ht_danh_muc:
        return ht_danh_muc
    return ((suy_hinh_thuc_theo_ten(nhom) if nhom else None) or suy_hinh_thuc_phuong_tien(ten_ts or "")
            or ("o_to" if so_cho else ("mo_to_xe_may" if dung_tich else None)))


def dac_tinh_hieu_luc(con):
    """{key: (hinh_thuc, tinh_theo)}: kế thừa từ tổ tiên gần nhất có đặt giá trị; hình thức chưa gán thì
    đoán theo tên của nút gần nhất (Nhà, Đất, Công trình, Ô tô, Mô tô, Xe máy)."""
    r = {k: (p, h, t, ten) for k, p, h, t, ten in con.execute("SELECT key,parent_key,hinh_thuc,tinh_theo,ten FROM danh_muc")}
    out = {}
    for k in r:
        h = t = None
        x, dem = k, 0
        while x and x in r and dem < 100 and (h is None or t is None):
            p, hx, tx, ten = r[x]
            h = h if h is not None else (hx if hx is not None else suy_hinh_thuc_theo_ten(ten))
            t = t if t is not None else tx
            x, dem = p, dem + 1
        out[k] = (h, t)
    return out


# ---------------------------------------------------------------- đổi tên nhóm tài sản hàng loạt
def nhom_dang_dung(con):
    """[(tên nhóm, số bản ghi)] đang có trong bản ghi (kể cả bản ghi đã hủy), theo thứ tự giảm dần."""
    return [(r[0], r[1]) for r in con.execute(
        "SELECT loai_tai_san2, COUNT(*) FROM ban_ghi WHERE IFNULL(loai_tai_san2,'')<>'' "
        "GROUP BY loai_tai_san2 ORDER BY 2 DESC")]


def goi_y_nhom_moi(con, cu):
    """Gợi ý nhóm mới cho tên cũ dạng 'MÃ - Tên': khớp phần Tên (không dấu) với danh sách chọn hiện có. Không khớp -> ''."""
    from .danh_muc import bo_dau
    phan = cu.split(" - ", 1)[-1].strip()
    k = bo_dau(phan).lower()
    for (v,) in con.execute("SELECT gia_tri FROM danh_sach_chon WHERE danh_sach='loai_tai_san2' ORDER BY rowid"):
        if v != cu and bo_dau(v).lower() == k:
            return v
    return ""


def doi_ten_nhom_hang_loat(con, anh_xa, nguoi=""):
    """anh_xa: {tên cũ: tên mới}. Cập nhật loai_tai_san2 của MỌI bản ghi (kể cả đã hủy) và danh sách chọn.
    Bẫy chống sửa bản ghi được gỡ tạm TRONG MỘT giao dịch rồi dựng lại; ghi nhật ký. Trả số bản ghi đã đổi."""
    from .db import TG_SUA
    anh_xa = {c.strip(): m.strip() for c, m in anh_xa.items() if c and m and c.strip() != m.strip()}
    if not anh_xa:
        return 0
    n = 0
    with con:
        con.execute("DROP TRIGGER IF EXISTS tg_bg_khong_sua")
        try:
            for cu, moi in anh_xa.items():
                n += con.execute("UPDATE ban_ghi SET loai_tai_san2=? WHERE loai_tai_san2=?", (moi, cu)).rowcount
                if not con.execute("SELECT 1 FROM danh_sach_chon WHERE danh_sach='loai_tai_san2' AND gia_tri=?", (moi,)).fetchone():
                    con.execute("INSERT INTO danh_sach_chon(danh_sach,gia_tri) VALUES('loai_tai_san2',?)", (moi,))
                if not con.execute("SELECT 1 FROM ban_ghi WHERE loai_tai_san2=? LIMIT 1", (cu,)).fetchone():
                    con.execute("DELETE FROM danh_sach_chon WHERE danh_sach='loai_tai_san2' AND gia_tri=?", (cu,))
        finally:
            con.execute(TG_SUA)
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES('doi_ten_nhom_hang_loat',?)",
                    (f"{len(anh_xa)} nhóm, {n} bản ghi: " + "; ".join(f"{c} -> {m}" for c, m in anh_xa.items()),))
    return n
