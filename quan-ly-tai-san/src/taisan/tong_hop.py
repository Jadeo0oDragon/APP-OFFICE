# -*- coding: utf-8 -*-
"""Bộ tổng hợp: cộng dồn bản ghi theo cây danh mục x đơn vị bằng SQL đệ quy.
Không dùng SUMIFS theo tên; dòng cha = tổng con trực tiếp (qua bảng tổ tiên)."""

CHI_SO = ["kiem_ke", "quan_ly", "nguyen_gia", "nguyen_gia_ql", "TOT", "TB", "QN_HH", "CHUA_PL"]


def _dieu_kien(pham_vi="ca_hai", tu_ngay=None, den_ngay=None,
               nam_su_dung=None, nam_san_xuat=None, ds_don_vi=None):
    """Dựng mệnh đề WHERE và tham số. Khoảng năm: (tu, den) hoặc None."""
    w, p = ["b.huy=0"], []
    if pham_vi in ("xa", "phong"):
        w.append("d.cap=?"); p.append(pham_vi)
    elif pham_vi != "ca_hai":
        raise ValueError(f"Phạm vi không hợp lệ: {pham_vi}")
    if tu_ngay:
        w.append("b.ngay_nhap>=?"); p.append(tu_ngay)
    if den_ngay:
        w.append("b.ngay_nhap<=?"); p.append(den_ngay)
    for cot, kc in (("nam_su_dung", nam_su_dung), ("nam_san_xuat", nam_san_xuat)):
        if kc:
            w.append(f"b.{cot} BETWEEN ? AND ?"); p += [kc[0], kc[1]]
    if ds_don_vi:
        w.append("b.ma_don_vi IN (%s)" % ",".join("?" * len(ds_don_vi)))
        p += list(ds_don_vi)
    return " AND ".join(w), p


def tong_hop(con, **loc):
    """Trả về dict {(key_danh_muc, ma_don_vi): {chỉ số: giá trị}} cho mọi nút
    (lá và cha). Chỉ số: kiem_ke, quan_ly, nguyen_gia (= SL kiểm kê x đơn giá),
    nguyen_gia_ql (= SL quản lý x đơn giá), TOT, TB, QN_HH,
    CHUA_PL (tình trạng trống/không ánh xạ). Chênh lệch = kiem_ke - quan_ly."""
    where, p = _dieu_kien(**loc)
    sql = f"""
    WITH RECURSIVE t(anc, node) AS (
        SELECT key, key FROM danh_muc
        UNION ALL
        SELECT t.anc, c.key FROM t JOIN danh_muc c ON c.parent_key = t.node),
    bg AS (
        SELECT b.key_danh_muc k, b.ma_don_vi u, b.sl_kiem_ke kk, b.sl_quan_ly ql,
               b.sl_kiem_ke * IFNULL(b.nguyen_gia_don_vi,0) ng,
               b.sl_quan_ly * IFNULL(b.nguyen_gia_don_vi,0) ngql,
               IFNULL(m.nhom_chat_luong,'CHUA_PL') nh
        FROM ban_ghi b JOIN don_vi d ON d.ma_don_vi=b.ma_don_vi
        LEFT JOIN tinh_trang_map m ON m.tinh_trang=b.tinh_trang
        WHERE {where})
    SELECT t.anc, bg.u, SUM(kk), SUM(ql), SUM(ng), SUM(ngql),
           SUM(CASE WHEN nh='TOT' THEN kk ELSE 0 END),
           SUM(CASE WHEN nh='TB' THEN kk ELSE 0 END),
           SUM(CASE WHEN nh='QN_HH' THEN kk ELSE 0 END),
           SUM(CASE WHEN nh='CHUA_PL' THEN kk ELSE 0 END)
    FROM bg JOIN t ON t.node = bg.k GROUP BY t.anc, bg.u"""
    return {(r[0], r[1]): dict(zip(CHI_SO, r[2:])) for r in con.execute(sql, p)}


def tong_theo_danh_muc(kq, key, chi_so="kiem_ke"):
    """Tổng toàn tỉnh (mọi đơn vị trong kq) của 1 danh mục."""
    return sum(v[chi_so] for (k, _), v in kq.items() if k == key)


def tong_nhom_danh_muc(kq, keys, ma_don_vi=None, chi_so="kiem_ke"):
    """Một dòng báo cáo = nhiều danh mục: cộng các key (và 1 đơn vị nếu chỉ định).
    Nếu các key lồng nhau (cha và con) thì CHỈ tính cha để tránh đếm 2 lần."""
    tap = set(keys)
    return sum(v[chi_so] for (k, u), v in kq.items()
               if k in tap and (ma_don_vi is None or u == ma_don_vi))
