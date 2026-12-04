# -*- coding: utf-8 -*-
"""Nhập bản ghi (từ form hoặc Excel), hủy bản ghi. Mọi kiểm tra ở đây."""
import datetime as dt

from .danh_muc import chuan_hoa_ten, LoiDuLieu

CAC_TRUONG = ["ma_don_vi", "key_danh_muc", "ma_tai_san", "ten_tai_san", "so_serial_bks",
              "loai_tai_san", "loai_tai_san2", "nguon_goc", "nam_san_xuat",
              "nam_su_dung", "sl_quan_ly", "sl_kiem_ke", "nguyen_gia_don_vi", "gia_tri_kk_con_lai_don_vi",
              "tinh_trang", "ghi_chu", "ngay_nhap", "nguoi_nhap",
              "nhan_hieu", "hao_mon_luy_ke_don_vi",
              "bien_kiem_soat", "so_cho_ngoi", "dung_tich_xi_lanh", "cap_cong_trinh", "so_tang",
              "dien_tich_san", "dia_chi", "dien_tich", "hinh_thuc"]


def _so_nguyen(v, ten, bat_buoc=True):
    if v is None or str(v).strip() == "":
        if bat_buoc:
            raise ValueError(f"Thiếu {ten}")
        return None
    try:
        f = float(v)
    except ValueError:
        raise ValueError(f"{ten} không phải số: {v!r}")
    if f != int(f):
        raise ValueError(f"{ten} phải là số nguyên: {v!r}")
    n = int(f)
    if n < 0:
        raise ValueError(f"{ten} không được âm: {n}")
    return n


def _so_thuc(v, ten):
    """Số thực không âm (diện tích). Chấp nhận dấu phẩy thập phân."""
    if v is None or str(v).strip() == "":
        return None
    try:
        f = float(str(v).strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"{ten} không phải số: {v!r}")
    if f < 0:
        raise ValueError(f"{ten} không được âm")
    return f


def kiem_tra_ban_ghi(con, r, don_vi_ok, la_ok, tinh_trang_ok, ds_chon=None):
    """Trả về bản ghi đã chuẩn hóa hoặc ném ValueError mô tả lỗi."""
    o = {k: r.get(k) for k in CAC_TRUONG}
    o["ma_don_vi"] = str(o["ma_don_vi"] or "").strip()
    if o["ma_don_vi"] not in don_vi_ok:
        raise ValueError(f"Đơn vị không có trong danh sách: {o['ma_don_vi']!r}")
    o["key_danh_muc"] = str(o["key_danh_muc"] or "").strip()
    if o["key_danh_muc"] not in la_ok:
        raise ValueError(f"Danh mục không tồn tại hoặc không phải lá: {o['key_danh_muc']!r}")
    o["sl_quan_ly"] = _so_nguyen(o["sl_quan_ly"], "Số lượng quản lý", False) or 0
    # SL kiểm kê để trống = bằng số lượng (quản lý); chỉnh/phân loại chất lượng sau bằng chức năng Sửa
    o["sl_kiem_ke"] = (o["sl_quan_ly"] if str(o["sl_kiem_ke"] if o["sl_kiem_ke"] is not None else "").strip() == ""
                       else _so_nguyen(o["sl_kiem_ke"], "SL kiểm kê"))
    o["nguyen_gia_don_vi"] = _so_nguyen(o["nguyen_gia_don_vi"], "Nguyên giá", False)
    o["gia_tri_kk_con_lai_don_vi"] = _so_nguyen(o["gia_tri_kk_con_lai_don_vi"], "Giá trị còn lại", False)
    o["hao_mon_luy_ke_don_vi"] = _so_nguyen(o["hao_mon_luy_ke_don_vi"], "Hao mòn lũy kế", False)
    for truong in ("bien_kiem_soat", "cap_cong_trinh", "dia_chi"):
        o[truong] = chuan_hoa_ten(o[truong]) or None
    if o["bien_kiem_soat"]:
        o["bien_kiem_soat"] = o["bien_kiem_soat"].upper()
    from .cau_hinh import ma_hinh_thuc_ban_ghi
    o["hinh_thuc"] = ma_hinh_thuc_ban_ghi(o["hinh_thuc"])
    o["so_cho_ngoi"] = _so_nguyen(o["so_cho_ngoi"], "Số chỗ ngồi", False)
    o["dung_tich_xi_lanh"] = _so_nguyen(o["dung_tich_xi_lanh"], "Dung tích xi lanh", False)
    o["so_tang"] = _so_nguyen(o["so_tang"], "Số tầng", False)
    o["dien_tich_san"] = _so_thuc(o["dien_tich_san"], "Diện tích sàn xây dựng")
    o["dien_tich"] = _so_thuc(o["dien_tich"], "Diện tích")
    for truong in ("ma_tai_san", "ten_tai_san", "so_serial_bks", "ghi_chu", "nhan_hieu"):
        o[truong] = chuan_hoa_ten(o[truong]) or None
    o["nam_san_xuat"] = _so_nguyen(o["nam_san_xuat"], "Năm sản xuất", False)
    o["nam_su_dung"] = _so_nguyen(o["nam_su_dung"], "Năm sử dụng", False)
    for truong in ("loai_tai_san", "loai_tai_san2", "nguon_goc"):
        v = chuan_hoa_ten(o[truong]) or None
        if v is not None and ds_chon and ds_chon.get(truong) and v not in ds_chon[truong]:
            raise ValueError(f"{truong} không có trong danh sách chọn: {v!r}")
        o[truong] = v
    tt = chuan_hoa_ten(o["tinh_trang"]) or None
    if tt is not None and tt not in tinh_trang_ok:
        raise ValueError(f"Tình trạng không có trong danh sách: {tt!r}")
    o["tinh_trang"] = tt
    ngay = str(o["ngay_nhap"] or dt.date.today().isoformat())[:10]
    try:
        dt.date.fromisoformat(ngay)
    except ValueError:
        raise ValueError(f"Ngày nhập không hợp lệ: {ngay!r} (định dạng AAAA-TT-NN)")
    o["ngay_nhap"] = ngay
    o["nguoi_nhap"] = o["nguoi_nhap"] or ""
    return o


def tap_ds_chon(con):
    """{danh sách: tập giá trị} của các danh sách chọn."""
    d = {}
    for ds, v in con.execute("SELECT danh_sach, gia_tri FROM danh_sach_chon"):
        d.setdefault(ds, set()).add(v)
    return d


def _tap_hop_hop_le(con):
    dv = {r[0] for r in con.execute("SELECT ma_don_vi FROM don_vi WHERE ngung_dung=0")}
    la = {r[0] for r in con.execute(
        "SELECT key FROM danh_muc WHERE la_la=1 AND ngung_dung=0")}
    tt = {r[0] for r in con.execute("SELECT tinh_trang FROM tinh_trang_map")}
    return dv, la, tt


def them_ban_ghi(con, ds, nguoi_nhap=""):
    """Thêm danh sách bản ghi. TẤT CẢ HOẶC KHÔNG: có lỗi thì không ghi dòng nào,
    ném LoiDuLieu kèm số dòng lỗi (dòng đếm từ 1)."""
    dv, la, tt = _tap_hop_hop_le(con)
    chon = tap_ds_chon(con)
    ok, loi = [], []
    for i, r in enumerate(ds, 1):
        try:
            o = kiem_tra_ban_ghi(con, r, dv, la, tt, chon)
            o["nguoi_nhap"] = o["nguoi_nhap"] or nguoi_nhap
            ok.append(o)
        except ValueError as e:
            loi.append(f"Dòng {i}: {e}")
    if loi:
        raise LoiDuLieu(loi)
    cot = ",".join(CAC_TRUONG)
    ph = ",".join("?" * len(CAC_TRUONG))
    with con:
        con.executemany(f"INSERT INTO ban_ghi({cot}) VALUES({ph})",
                        [tuple(o[k] for k in CAC_TRUONG) for o in ok])
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES('them_ban_ghi',?)",
                    (f"{len(ok)} bản ghi",))
    return len(ok)


def them_ban_ghi_theo_chat_luong(con, chung, so_luong, nguoi_nhap=""):
    """Form nhập 3 ô: so_luong = {'Tốt':n,'Trung bình':n,'Quá niên hạn':n,'Hư hỏng':n}.
    Tách thành tối đa 4 bản ghi (mỗi tình trạng 1 bản ghi); SL quản lý ghi vào
    bản ghi đầu tiên để không nhân đôi. 'chung' chứa các trường còn lại."""
    ds, dau = [], True
    for tt, n in so_luong.items():
        if n:
            r = dict(chung, tinh_trang=tt, sl_kiem_ke=n)
            r["sl_quan_ly"] = chung.get("sl_quan_ly", 0) if dau else 0
            ds.append(r)
            dau = False
    if not ds:
        raise LoiDuLieu(["Chưa nhập số lượng nào"])
    return them_ban_ghi(con, ds, nguoi_nhap)


def huy_ban_ghi(con, id_, ly_do):
    """Hủy bản ghi (không xóa). Ghi nhật ký."""
    if not str(ly_do or "").strip():
        raise LoiDuLieu(["Phải nhập lý do hủy"])
    with con:
        c = con.execute(
            """UPDATE ban_ghi SET huy=1, ly_do_huy=?, ngay_huy=datetime('now','localtime')
               WHERE id=? AND huy=0""", (ly_do, id_))
        if c.rowcount != 1:
            raise LoiDuLieu([f"Không có bản ghi chưa hủy với id={id_}"])
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES('huy_ban_ghi',?)",
                    (f"id={id_}",))


def sua_ban_ghi(con, id_, thay_doi, ly_do, chia_chat_luong=None, nguoi_sua=""):
    """SỬA = hủy bản ghi cũ (ghi lý do) + ghi bản mới liên kết thay_the_cho=id_ (giữ vết kiểm toán,
    báo cáo luôn chỉ tính bản còn hiệu lực). thay_doi: dict trường -> giá trị mới.
    chia_chat_luong: {tình trạng: SL kiểm kê} -> tách thành nhiều bản ghi (SL quản lý ghi vào bản đầu).
    Tất cả hoặc không. Trả list id bản ghi mới."""
    if not str(ly_do or "").strip():
        raise LoiDuLieu(["Phải nhập lý do sửa"])
    c = con.execute("SELECT * FROM ban_ghi WHERE id=? AND huy=0", (id_,)).fetchone()
    if c is None:
        raise LoiDuLieu([f"Không có bản ghi chưa hủy với id={id_}"])
    goc = {k: c[k] for k in CAC_TRUONG}
    goc.update(thay_doi)
    if chia_chat_luong:
        ds, dau = [], True
        for tt, n in chia_chat_luong.items():
            if n:
                ds.append(dict(goc, tinh_trang=tt, sl_kiem_ke=n, sl_quan_ly=goc["sl_quan_ly"] if dau else 0))
                dau = False
        if not ds:
            raise LoiDuLieu(["Phân loại chất lượng: chưa nhập số lượng nào"])
    else:
        ds = [goc]
    dv, la, tt = _tap_hop_hop_le(con)
    chon = tap_ds_chon(con)
    ok, loi = [], []
    for i, r in enumerate(ds, 1):
        try:
            o = kiem_tra_ban_ghi(con, r, dv, la, tt, chon)
            o["nguoi_nhap"] = nguoi_sua or c["nguoi_nhap"]
            ok.append(o)
        except ValueError as e:
            loi.append(f"Bản ghi {i}: {e}")
    if loi:
        raise LoiDuLieu(loi)
    cot = ",".join(CAC_TRUONG + ["thay_the_cho"])
    ph = ",".join("?" * (len(CAC_TRUONG) + 1))
    moi = []
    with con:
        for o in ok:
            cur = con.execute(f"INSERT INTO ban_ghi({cot}) VALUES({ph})",
                              tuple(o[k] for k in CAC_TRUONG) + (id_,))
            moi.append(cur.lastrowid)
        con.execute("""UPDATE ban_ghi SET huy=1, ly_do_huy=?, ngay_huy=datetime('now','localtime')
                       WHERE id=? AND huy=0""",
                    (f"Sửa → #{','.join(map(str, moi))}: {ly_do.strip()}", id_))
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES('sua_ban_ghi',?)",
                    (f"id={id_} -> {moi}",))
    return moi
