# -*- coding: utf-8 -*-
"""Nạp/kiểm tra danh mục (cây) và đơn vị. Kiểm tra TRƯỚC khi ghi, lỗi thì không ghi gì."""
import re
import unicodedata


class LoiDuLieu(ValueError):
    """Lỗi dữ liệu đầu vào; .loi là danh sách mô tả từng lỗi."""
    def __init__(self, loi):
        super().__init__("; ".join(loi[:5]) + (" ..." if len(loi) > 5 else ""))
        self.loi = loi


def bo_dau(s):
    """Bỏ dấu tiếng Việt + chữ thường để so khớp (gõ 'sung ngan' tìm được 'Súng ngắn')."""
    s = unicodedata.normalize("NFD", str(s or "").replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn").casefold()


def tim_theo_goi_y(text, ung_vien, ten_loai="mục"):
    """Tìm 1 mục theo chữ người dùng gõ (không phân biệt hoa/thường/dấu; gõ 1 phần, nhiều từ, thứ tự bất kỳ).
    ung_vien: list (khóa, nhãn). Trả khóa nếu khớp đúng 1 mục; không khớp gì -> None;
    khớp nhiều -> ValueError kèm gợi ý. Khớp nguyên tên luôn được ưu tiên."""
    t = bo_dau(chuan_hoa_ten(text))
    if not t:
        return None
    ds = [(k, bo_dau(chuan_hoa_ten(n))) for k, n in ung_vien]
    chinh = [k for k, n in ds if n == t]
    if len(chinh) == 1:
        return chinh[0]
    tu = t.split()
    khop = [k for k, n in ds if all(x in n for x in tu)]
    if len(khop) == 1:
        return khop[0]
    if len(khop) > 1:
        nhan = dict(ung_vien)
        raise ValueError(f"{ten_loai.capitalize()} '{chuan_hoa_ten(text)}' khớp {len(khop)} mục, hãy gõ rõ hơn. "
                         "Gợi ý: " + "; ".join(nhan[k] for k in khop[:5]) + (" …" if len(khop) > 5 else ""))
    return None


def chuan_hoa_ten(s):
    """Cắt khoảng trắng đầu/cuối, gộp khoảng trắng liên tiếp, thống nhất dấu nháy."""
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s.replace("’", "'").replace("‘", "'")


def kiem_tra_danh_muc(rows):
    """rows: list dict(key,parent_key,ma_hien_thi,ten,thu_tu). Trả về list lỗi."""
    loi, keys = [], {}
    for r in rows:
        k = r["key"]
        if not k:
            loi.append("Thiếu key")
        elif k in keys:
            loi.append(f"Trùng key: {k}")
        keys[k] = r
    cha = {k: (r.get("parent_key") or None) for k, r in keys.items()}
    co_con = {p for p in cha.values() if p}
    for k, p in cha.items():
        if p and p not in keys:
            loi.append(f"Thiếu danh mục cha '{p}' của '{k}'")
    for k in keys:                                  # phát hiện vòng lặp
        seen, x = set(), k
        while x and x in cha:
            if x in seen:
                loi.append(f"Vòng lặp tại '{k}'")
                break
            seen.add(x)
            x = cha[x]
    ten_la = {}
    for k, r in keys.items():
        if k not in co_con:
            t = chuan_hoa_ten(r["ten"]).casefold()
            if t in ten_la:
                loi.append(f"Tên lá trùng: '{r['ten']}' ({k}, {ten_la[t]}); thêm hậu tố phân biệt")
            ten_la[t] = k
    return loi


def nap_danh_muc(con, rows):
    """Thêm mới hoặc cập nhật (theo key). la_la tự suy ra từ cây."""
    loi = kiem_tra_danh_muc(rows)
    if loi:
        raise LoiDuLieu(loi)
    co_con = {r.get("parent_key") for r in rows if r.get("parent_key")}
    # thêm theo thứ tự cha trước con
    cha = {r["key"]: (r.get("parent_key") or None) for r in rows}
    def sau(k):
        d = 0
        while cha.get(k):
            k, d = cha[k], d + 1
        return d
    with con:
        for i, r in enumerate(sorted(rows, key=lambda r: sau(r["key"]))):
            con.execute(
                """INSERT INTO danh_muc(key,parent_key,ma_hien_thi,ten,la_la,thu_tu,don_vi_tinh)
                   VALUES(?,?,?,?,?,?,?)
                   ON CONFLICT(key) DO UPDATE SET parent_key=excluded.parent_key,
                     ma_hien_thi=excluded.ma_hien_thi, ten=excluded.ten,
                     la_la=excluded.la_la, thu_tu=excluded.thu_tu,
                     don_vi_tinh=excluded.don_vi_tinh""",
                (r["key"], r.get("parent_key") or None, r.get("ma_hien_thi", ""),
                 chuan_hoa_ten(r["ten"]), 0 if r["key"] in co_con else 1,
                 int(r.get("thu_tu") or i), chuan_hoa_ten(r.get("don_vi_tinh")) or None))
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES('nap_danh_muc',?)",
                    (f"{len(rows)} dòng",))
    chuan_hoa_thu_tu(con)


def nap_don_vi(con, rows):
    """rows: list dict(ma_don_vi,ten,cap,thu_tu,nhom_dia_ban)."""
    loi = []
    ma = set()
    for r in rows:
        if r["ma_don_vi"] in ma:
            loi.append(f"Trùng mã đơn vị: {r['ma_don_vi']}")
        ma.add(r["ma_don_vi"])
        if r["cap"] not in ("xa", "phong"):
            loi.append(f"Cấp không hợp lệ: {r['ma_don_vi']}={r['cap']}")
    if loi:
        raise LoiDuLieu(loi)
    with con:
        for r in rows:
            con.execute(
                """INSERT INTO don_vi(ma_don_vi,ten,cap,thu_tu,nhom_dia_ban)
                   VALUES(?,?,?,?,?)
                   ON CONFLICT(ma_don_vi) DO UPDATE SET ten=excluded.ten,
                     cap=excluded.cap, thu_tu=excluded.thu_tu,
                     nhom_dia_ban=excluded.nhom_dia_ban""",
                (r["ma_don_vi"], chuan_hoa_ten(r["ten"]), r["cap"],
                 int(r.get("thu_tu") or 0), r.get("nhom_dia_ban")))
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES('nap_don_vi',?)",
                    (f"{len(rows)} dòng",))


# ---------- Nhập danh mục / đơn vị từ Excel (có xem trước) ----------
def _doc_bang(duong_dan, cot_map, bat_buoc):
    """Đọc sheet đầu thành list (số dòng Excel, dict). cot_map: tiêu đề thường -> trường."""
    from openpyxl import load_workbook
    wb = load_workbook(duong_dan, read_only=True, data_only=True)
    try:
        ws = next((w for w in wb.worksheets if w.title != "Huong dan" and w.sheet_state == "visible"),
                  wb.worksheets[0])
        it = ws.iter_rows(values_only=True)
        try:
            th = next(it)
        except StopIteration:
            raise LoiDuLieu(["File Excel rỗng"])
        cot = [cot_map.get(str(h or "").replace("*", "").strip().casefold()) for h in th]
        thieu = [b for b in bat_buoc if b not in cot]
        if thieu:
            raise LoiDuLieu([f"Thiếu cột: {thieu}. Hãy dùng file mẫu của app."])
        out = []
        for n, row in enumerate(it, 2):
            if all(v in (None, "") for v in row):
                continue
            d = {c: (str(v).strip() if isinstance(v, str) else v) for c, v in zip(cot, row) if c}
            out.append((n, d))
        return out
    finally:
        wb.close()


MAP_DM = {"mã danh mục (khóa)": "key", "mã danh mục": "key", "key": "key",
          "mã cha": "parent_key", "parent_key": "parent_key",
          "stt hiển thị": "ma_hien_thi", "ma_hien_thi": "ma_hien_thi",
          "tên danh mục": "ten", "ten": "ten", "đơn vị tính": "don_vi_tinh", "don_vi_tinh": "don_vi_tinh",
          "thứ tự": "thu_tu", "thu_tu": "thu_tu",
          "hình thức": "hinh_thuc", "dạng tài sản": "hinh_thuc", "hinh_thuc": "hinh_thuc",
          "cấp": "cap_cay", "cấp (1,2,3…)": "cap_cay", "cap_cay": "cap_cay",
          "stt": "ma_hien_thi", "tt": "ma_hien_thi", "tên": "ten", "danh mục": "ten", "danh mục tài sản": "ten",
          "đvt": "don_vi_tinh"}
MAP_DV = {"mã đơn vị": "ma_don_vi", "ma_don_vi": "ma_don_vi", "tên đơn vị": "ten", "ten": "ten",
          "cấp (xa/phong)": "cap", "cấp": "cap", "cap": "cap", "thứ tự": "thu_tu",
          "thu_tu": "thu_tu", "nhóm địa bàn": "nhom_dia_ban", "nhom_dia_ban": "nhom_dia_ban"}


def _so_la_ma(t):
    """Chuỗi số La Mã (I, II, IV, ...) -> số nguyên; không phải La Mã -> 0."""
    if not re.fullmatch(r"[IVXLC]+", t or ""):
        return 0
    gt = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
    tong = 0
    for i, c in enumerate(t):
        v = gt[c]
        tong += -v if i + 1 < len(t) and gt[t[i + 1]] > v else v
    return tong


def _ma_hinh_thuc(nhan, ten):
    """Cột 'Hình thức' trong Excel (Ô tô, Mô tô, xe máy, Nhà, Đất, Công trình kiến trúc) -> mã.
    Ô trống: gợi ý theo tên nếu tên có ghi chú '(ô tô)' hoặc '(mô tô)'. Trả (mã hoặc None, là_gợi_ý)."""
    from .cau_hinh import HINH_THUC
    t = bo_dau(chuan_hoa_ten(nhan))
    if t:
        for ma, ten_h in HINH_THUC.items():
            if ma and bo_dau(ten_h) == t:
                return ma, False
        if t in ("mo to", "xe may", "mo to xe may"):
            return "mo_to_xe_may", False
        return "?", False
    n = bo_dau(ten)
    if "(o to)" in n:
        return "o_to", True
    if "(mo to" in n or "(xe may" in n:
        return "mo_to_xe_may", True
    return None, False


def cap_tu_stt(ds):
    """Suy cấp (1 = nhóm gốc) từ cột STT: A / I / 1 / 1.1 / 1.1.1 ...
    ds: list (số dòng Excel, dict). Trả (list cấp, list lỗi).
    Quy tắc: chữ cái đơn = nhóm gốc; I, II, III... đúng thứ tự liên tiếp trong 1 nhóm gốc = cấp 2
    (chữ I, V, X vừa là chữ cái vừa là La Mã nên xét theo thứ tự); số nguyên = cấp 3 nếu nhóm
    gốc có La Mã, ngược lại cấp 2; mỗi dấu chấm thêm 1 cấp."""
    cap, loi = [], []
    la_ma, co_la_ma, truoc = 0, False, 0
    for n, d in ds:
        t = str(d.get("ma_hien_thi") or "").strip().upper()
        c = 0
        if re.fullmatch(r"[A-Z]", t) and not (t in "IVXLC" and _so_la_ma(t) == la_ma + 1):
            c, la_ma, co_la_ma = 1, 0, False
        elif _so_la_ma(t) == la_ma + 1:
            c, la_ma, co_la_ma = 2, la_ma + 1, True
        elif re.fullmatch(r"\d+(\.\d+)*", t):
            c = (3 if co_la_ma else 2) + t.count(".")
        else:
            loi.append(f"Dòng {n}: không suy được cấp từ STT '{d.get('ma_hien_thi')}'. "
                       "Hãy thêm cột 'Cấp' (1, 2, 3…) hoặc sửa STT")
            cap.append(None)
            continue
        if c > truoc + 1:
            loi.append(f"Dòng {n}: STT '{d.get('ma_hien_thi')}' nhảy cấp (từ cấp {truoc} lên {c})")
        cap.append(c)
        truoc = c
    return cap, loi


def dung_cay_tu_cap(con, ds, tu_phan_biet=True):
    """Dựng danh sách dòng (key, parent_key...) từ file KHÔNG có khóa/mã cha.
    Khóa nội bộ do app sinh; nút trùng (cùng cha + cùng tên) với nút đã có thì dùng lại khóa cũ.
    Trả (rows, loi, canh_bao)."""
    loi, canh_bao = [], []
    co_cot_cap = any(d.get("cap_cay") not in (None, "") for _, d in ds)
    if co_cot_cap:
        cap = []
        for n, d in ds:
            try:
                cap.append(int(float(str(d.get("cap_cay")).strip())))
            except (TypeError, ValueError, OverflowError):
                loi.append(f"Dòng {n}: cột 'Cấp' phải là số nguyên 1, 2, 3…")
                cap.append(None)
        truoc = 0
        for (n, _), c in zip(ds, cap):
            if c is not None and (c < 1 or c > truoc + 1):
                loi.append(f"Dòng {n}: cấp {c} không hợp lệ (cấp trước là {truoc})")
            truoc = c or truoc
    else:
        cap, l2 = cap_tu_stt(ds)
        loi += l2
    if loi:
        return [], loi, canh_bao
    # Bước 1: dựng cây theo vị trí (chưa gán khóa) để biết nút nào là lá và đặt tên phân biệt
    ten_goc = [chuan_hoa_ten(d.get("ten")) for _, d in ds]
    cha_idx, stack = [], []
    for i, c in enumerate(cap):
        del stack[c - 1:]
        cha_idx.append(stack[-1] if stack else None)
        stack.append(i)
    co_con = {p for p in cha_idx if p is not None}
    ten = list(ten_goc)
    da_thay = {}
    for i, (n, d) in enumerate(ds):
        if i in co_con:
            continue
        t = ten[i].casefold()
        if t not in da_thay:
            da_thay[t] = n
            continue
        if not tu_phan_biet:
            loi.append(f"Dòng {n}: tên lá '{ten[i]}' trùng dòng {da_thay[t]}")
            continue
        ten_cha = ten_goc[cha_idx[i]] if cha_idx[i] is not None else "nhóm khác"
        moi, j = f"{ten[i]} ({ten_cha})", 2
        while moi.casefold() in da_thay:
            moi, j = f"{ten[i]} ({ten_cha} {j})", j + 1
        canh_bao.append(f"Dòng {n}: tên lá trùng dòng {da_thay[t]}, đã đổi thành '{moi}'")
        ten[i] = moi
        da_thay[moi.casefold()] = n
    if loi:
        return [], loi, canh_bao
    # Bước 2: gán khóa. Nút cùng cha + cùng tên với nút đã có thì dùng lại khóa cũ
    hien_co, con_so = {}, {}
    for k, p, tn in con.execute("SELECT key,parent_key,ten FROM danh_muc"):
        hien_co[(p or "", chuan_hoa_ten(tn).casefold())] = k
        m = re.search(r"(\d+)$", k)
        if m:
            con_so[p or ""] = max(con_so.get(p or "", 0), int(m.group(1)))
    max_tt = con.execute("SELECT IFNULL(MAX(thu_tu),0) FROM danh_muc").fetchone()[0]
    khoa, rows, dung = [], [], set()
    for i, (n, d) in enumerate(ds):
        cha = khoa[cha_idx[i]] if cha_idx[i] is not None else ""
        k = hien_co.get((cha, ten[i].casefold()))
        if k is None or k in dung:
            while True:
                con_so[cha] = con_so.get(cha, 0) + 1
                k = f"{cha}.{con_so[cha]}" if cha else f"G{con_so[cha]}"
                if k not in dung and not con.execute("SELECT 1 FROM danh_muc WHERE key=?", (k,)).fetchone():
                    break
        dung.add(k)
        khoa.append(k)
        rows.append({"key": k, "parent_key": cha or None, "ma_hien_thi": str(d.get("ma_hien_thi") or "").strip(),
                     "ten": ten[i], "don_vi_tinh": d.get("don_vi_tinh"), "thu_tu": max_tt + i + 1, "_dong": n})
        ma_h, goi_y = _ma_hinh_thuc(d.get("hinh_thuc"), ten_goc[i])
        if ma_h == "?":
            loi.append(f"Dòng {n}: Hình thức '{d.get('hinh_thuc')}' không hợp lệ (Nhà, Đất, Công trình kiến trúc, Ô tô, Mô tô, xe máy)")
        elif ma_h:
            rows[-1]["hinh_thuc"] = ma_h
            if goi_y:
                canh_bao.append(f"Dòng {n}: '{ten_goc[i]}' được tự gán hình thức '{ma_h}' theo tên (sửa ở tab Danh mục nếu sai)")
    for i, r in enumerate(rows):
        if i not in co_con and not str(r.get("don_vi_tinh") or "").strip():
            canh_bao.append(f"Dòng {r['_dong']}: '{r['ten']}' chưa có đơn vị tính")
    return rows, loi, canh_bao


def xem_truoc_danh_muc(con, duong_dan, tu_phan_biet=True):
    """Kiểm tra file danh mục kết hợp với danh mục đang có trong CSDL. Không ghi.
    File có cột khóa/mã cha thì dùng như cũ; file KHÔNG có (hoặc để trống cột khóa) thì app tự
    dựng cây từ STT hoặc cột 'Cấp' và tự sinh khóa nội bộ.
    Trả dict(tong, moi, cap_nhat, loi=[mô tả], canh_bao=[...], _rows)."""
    ds = _doc_bang(duong_dan, MAP_DM, ("ten",))
    tu_dong = all(not str(d.get("key") or "").strip() for _, d in ds)
    rows, loi, canh_bao = [], [], []
    for n, d in ds:
        if not str(d.get("ten") or "").strip():
            loi.append(f"Dòng {n}: thiếu tên danh mục")
    if loi:
        return {"tong": len(ds), "moi": 0, "cap_nhat": 0, "loi": loi, "canh_bao": [], "_rows": [], "_gop": []}
    if tu_dong:
        rows, loi, canh_bao = dung_cay_tu_cap(con, ds, tu_phan_biet)
        if loi:
            return {"tong": len(ds), "moi": 0, "cap_nhat": 0, "loi": loi, "canh_bao": canh_bao,
                    "_rows": [], "_gop": []}
    else:
        for n, d in ds:
            d["key"] = str(d.get("key") or "").strip()
            d["parent_key"] = str(d.get("parent_key") or "").strip() or None
            d["ma_hien_thi"] = str(d.get("ma_hien_thi") or "").strip()
            if not d["key"]:
                loi.append(f"Dòng {n}: có dòng thiếu mã danh mục trong khi các dòng khác có (để trống TOÀN BỘ cột khóa nếu muốn app tự sinh)")
                continue
            rows.append(d)
    trong_file = {r["key"] for r in rows}
    hien_co = {r[0]: r for r in con.execute(
        "SELECT key,parent_key,ma_hien_thi,ten,thu_tu,don_vi_tinh FROM danh_muc")}
    gop = [dict(key=k, parent_key=v[1], ma_hien_thi=v[2], ten=v[3], thu_tu=v[4], don_vi_tinh=v[5])
           for k, v in hien_co.items() if k not in trong_file] + rows
    loi += kiem_tra_danh_muc(gop)
    # danh mục đã có bản ghi không được trở thành dòng tổng
    co_con = {r["parent_key"] for r in gop if r.get("parent_key")}
    for k, in con.execute("SELECT DISTINCT key_danh_muc FROM ban_ghi"):
        if k in co_con:
            ten = hien_co[k][3] if k in hien_co else k
            loi.append(f"Danh mục '{ten}' đã có bản ghi, không thể thành dòng tổng (có danh mục con)")
    moi = sum(1 for r in rows if r["key"] not in hien_co)
    return {"tong": len(rows), "moi": moi, "cap_nhat": len(rows) - moi,
            "loi": loi, "canh_bao": canh_bao, "_rows": rows, "_gop": gop}


def nhap_danh_muc_tu_excel(con, duong_dan, tu_phan_biet=True):
    kq = xem_truoc_danh_muc(con, duong_dan, tu_phan_biet)
    if kq["loi"]:
        raise LoiDuLieu(kq["loi"])
    # nạp cả nhóm đã có trong CSDL để la_la tính đúng theo cây gộp
    nap_danh_muc(con, kq["_gop"])
    with con:
        for r in kq["_rows"]:
            if r.get("hinh_thuc"):
                con.execute("UPDATE danh_muc SET hinh_thuc=? WHERE key=?", (r["hinh_thuc"], r["key"]))
    chuan_hoa_thu_tu(con)
    return {"moi": kq["moi"], "cap_nhat": kq["cap_nhat"]}


def xem_truoc_don_vi(con, duong_dan):
    ds = _doc_bang(duong_dan, MAP_DV, ("ma_don_vi", "ten", "cap"))
    rows, loi = [], []
    for n, d in ds:
        d["ma_don_vi"] = str(d.get("ma_don_vi") or "").strip()
        d["cap"] = str(d.get("cap") or "").strip().casefold()
        if not d["ma_don_vi"] or not str(d.get("ten") or "").strip():
            loi.append(f"Dòng {n}: thiếu mã hoặc tên đơn vị")
        elif d["cap"] not in ("xa", "phong"):
            loi.append(f"Dòng {n}: cấp phải là xa hoặc phong (đang là {d['cap']!r})")
        else:
            rows.append(d)
    ma = [r["ma_don_vi"] for r in rows]
    loi += [f"Trùng mã đơn vị: {m}" for m in sorted({x for x in ma if ma.count(x) > 1})]
    co = {r[0] for r in con.execute("SELECT ma_don_vi FROM don_vi")}
    moi = sum(1 for r in rows if r["ma_don_vi"] not in co)
    return {"tong": len(rows), "moi": moi, "cap_nhat": len(rows) - moi, "loi": loi, "_rows": rows}


def nhap_don_vi_tu_excel(con, duong_dan):
    kq = xem_truoc_don_vi(con, duong_dan)
    if kq["loi"]:
        raise LoiDuLieu(kq["loi"])
    nap_don_vi(con, kq["_rows"])
    return {"moi": kq["moi"], "cap_nhat": kq["cap_nhat"]}


# ---------- Thao tác từng nút (dùng cho giao diện) ----------
def _ten_la_da_co(con, ten, tru_key=None):
    t = chuan_hoa_ten(ten).casefold()
    for k, tn in con.execute("SELECT key, ten FROM danh_muc WHERE la_la=1"):
        if k != tru_key and chuan_hoa_ten(tn).casefold() == t:
            return True
    return False


def thu_tu_cay(rows):
    """rows: list (key, parent_key, thu_tu). Trả danh sách key theo thứ tự duyệt cây: CHA TRƯỚC CON, anh em theo (thu_tu, key).
    Nút mồ côi (cha không tồn tại) được coi như nút gốc; nút nằm trong vòng lặp cha–con vẫn được liệt kê ở cuối."""
    ton_tai = {k for k, _, _ in rows}
    con_cua = {}
    for k, p, t in rows:
        con_cua.setdefault(p if p in ton_tai else None, []).append((t or 0, k))
    ra, thay = [], set()
    cho = [k for _, k in sorted(con_cua.get(None, []), reverse=True)]
    while cho:
        k = cho.pop()
        if k in thay:
            continue
        thay.add(k)
        ra.append(k)
        cho.extend(x for _, x in sorted(con_cua.get(k, []), reverse=True))
    ra += [k for k, _, _ in rows if k not in thay]                 # phần tử trong vòng lặp (dữ liệu hỏng)
    return ra


def chuan_hoa_thu_tu(con, chi_khi_lech=False):
    """Đánh số lại thu_tu = 1..N theo thứ tự duyệt cây (cha trước con, giữ nguyên thứ tự anh em).
    Gọi sau mọi thao tác làm đổi cây hoặc thứ tự. chi_khi_lech=True: chỉ ghi khi thứ tự hiện tại đang sai. Trả True nếu đã ghi."""
    rows = con.execute("SELECT key,parent_key,thu_tu FROM danh_muc").fetchall()
    moi = thu_tu_cay(rows)
    hien = {k: t for k, _, t in rows}
    if chi_khi_lech:                                               # chỉ ghi khi đang có nút con đứng trước nút cha
        vt = {k: i for i, k in enumerate(sorted(hien, key=lambda k: (hien[k] or 0, k)))}
        if not any(vt[k] < vt[p] for k, p, _ in rows if p in vt):
            return False
    with con:
        con.executemany("UPDATE danh_muc SET thu_tu=? WHERE key=?", [(i, k) for i, k in enumerate(moi, 1)])
    return True


def khoa_moi(con, parent_key=None):
    """Khóa nội bộ tự sinh: G<n> cho nhóm gốc, <khóa cha>.<n> cho nút con (n chưa dùng)."""
    n = 1
    for k, in con.execute("SELECT key FROM danh_muc WHERE parent_key IS ?", (parent_key,)):
        m = re.search(r"(\d+)$", k)
        if m:
            n = max(n, int(m.group(1)) + 1)
    while True:
        k = f"{parent_key}.{n}" if parent_key else f"G{n}"
        if not con.execute("SELECT 1 FROM danh_muc WHERE key=?", (k,)).fetchone():
            return k
        n += 1


def them_danh_muc(con, key, parent_key, ma_hien_thi, ten, don_vi_tinh=None):
    """Thêm 1 nút. Cha phải tồn tại và CHƯA có bản ghi (vì cha trở thành dòng tổng)."""
    parent_key = parent_key or None
    ten = chuan_hoa_ten(ten)
    if not ten:
        raise LoiDuLieu(["Phải nhập tên danh mục"])
    key = str(key or "").strip() or khoa_moi(con, parent_key)
    if con.execute("SELECT 1 FROM danh_muc WHERE key=?", (key,)).fetchone():
        raise LoiDuLieu([f"Mã danh mục đã tồn tại: {key}"])
    if parent_key:
        if not con.execute("SELECT 1 FROM danh_muc WHERE key=?", (parent_key,)).fetchone():
            raise LoiDuLieu([f"Không có danh mục cha: {parent_key}"])
        if con.execute("SELECT 1 FROM ban_ghi WHERE key_danh_muc=? LIMIT 1", (parent_key,)).fetchone():
            raise LoiDuLieu([f"Danh mục cha '{parent_key}' đã có bản ghi, không thể thêm danh mục con"])
    if _ten_la_da_co(con, ten):
        raise LoiDuLieu([f"Tên lá đã tồn tại: '{ten}'. Thêm hậu tố phân biệt trong ngoặc"])
    with con:
        n = con.execute("SELECT IFNULL(MAX(thu_tu),0)+1 FROM danh_muc").fetchone()[0]
        con.execute("""INSERT INTO danh_muc(key,parent_key,ma_hien_thi,ten,la_la,thu_tu,don_vi_tinh)
                       VALUES(?,?,?,?,1,?,?)""",
                    (key, parent_key, str(ma_hien_thi or "").strip(), ten, n,
                     chuan_hoa_ten(don_vi_tinh) or None))
        if parent_key:
            con.execute("UPDATE danh_muc SET la_la=0 WHERE key=?", (parent_key,))
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES('them_danh_muc',?)", (key,))
    chuan_hoa_thu_tu(con)


def sua_danh_muc(con, key, ma_hien_thi, ten, don_vi_tinh=None):
    """Sửa mã hiển thị, tên, đơn vị tính. Khóa nội bộ và cây không đổi."""
    ten = chuan_hoa_ten(ten)
    r = con.execute("SELECT la_la FROM danh_muc WHERE key=?", (key,)).fetchone()
    if not r:
        raise LoiDuLieu([f"Không có danh mục: {key}"])
    if not ten:
        raise LoiDuLieu(["Tên không được trống"])
    if r[0] == 1 and _ten_la_da_co(con, ten, tru_key=key):
        raise LoiDuLieu([f"Tên lá đã tồn tại: '{ten}'"])
    with con:
        con.execute("UPDATE danh_muc SET ma_hien_thi=?, ten=?, don_vi_tinh=? WHERE key=?",
                    (str(ma_hien_thi or "").strip(), ten, chuan_hoa_ten(don_vi_tinh) or None, key))
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES('sua_danh_muc',?)", (key,))


def dat_ngung_dung_danh_muc(con, key, ngung=True):
    """Ngừng dùng (hoặc dùng lại) nút và TOÀN BỘ nhánh con. Không xóa số liệu."""
    if not con.execute("SELECT 1 FROM danh_muc WHERE key=?", (key,)).fetchone():
        raise LoiDuLieu([f"Không có danh mục: {key}"])
    with con:
        con.execute("""WITH RECURSIVE t(k) AS (SELECT ? UNION ALL
                       SELECT c.key FROM danh_muc c JOIN t ON c.parent_key=t.k)
                       UPDATE danh_muc SET ngung_dung=? WHERE key IN (SELECT k FROM t)""",
                    (key, 1 if ngung else 0))
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES(?,?)",
                    ("ngung_dung_danh_muc" if ngung else "dung_lai_danh_muc", key))


def dat_ngung_dung_don_vi(con, ma_don_vi, ngung=True):
    if not con.execute("SELECT 1 FROM don_vi WHERE ma_don_vi=?", (ma_don_vi,)).fetchone():
        raise LoiDuLieu([f"Không có đơn vị: {ma_don_vi}"])
    with con:
        con.execute("UPDATE don_vi SET ngung_dung=? WHERE ma_don_vi=?", (1 if ngung else 0, ma_don_vi))
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES(?,?)",
                    ("ngung_dung_don_vi" if ngung else "dung_lai_don_vi", ma_don_vi))


def luu_danh_sach_chon(con, danh_sach, gia_tri):
    """Thay toàn bộ 1 danh sách chọn (loai_tai_san, loai_tai_san2, nguon_goc)."""
    if danh_sach not in ("loai_tai_san", "loai_tai_san2", "nguon_goc"):
        raise LoiDuLieu([f"Danh sách không hợp lệ: {danh_sach}"])
    gt = []
    for v in gia_tri:
        v = chuan_hoa_ten(v)
        if v and v not in gt:
            gt.append(v)
    with con:
        con.execute("DELETE FROM danh_sach_chon WHERE danh_sach=?", (danh_sach,))
        con.executemany("INSERT INTO danh_sach_chon VALUES(?,?)", [(danh_sach, v) for v in gt])
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES('luu_danh_sach_chon',?)", (danh_sach,))


def _con_chau(con, key):
    """Tập khóa của nút và toàn bộ nút con cháu."""
    out, cho = set(), [key]
    while cho:
        k = cho.pop()
        if k in out:
            continue
        out.add(k)
        cho += [r[0] for r in con.execute("SELECT key FROM danh_muc WHERE parent_key=?", (k,))]
    return out


def _chinh_la_la(con, key):
    """Cập nhật cờ lá của 1 nút theo việc còn con hay không."""
    if key:
        co = con.execute("SELECT 1 FROM danh_muc WHERE parent_key=? LIMIT 1", (key,)).fetchone()
        con.execute("UPDATE danh_muc SET la_la=? WHERE key=?", (0 if co else 1, key))


def chuyen_danh_muc(con, key, cha_moi):
    """Chuyển nút (kèm con cháu) sang nút cha khác (None = nhóm gốc). Khóa không đổi nên số liệu
    đã nhập đi theo nút. Cha mới không được là chính nó/con cháu của nó và chưa có bản ghi."""
    cha_moi = cha_moi or None
    r = con.execute("SELECT parent_key,ten,la_la FROM danh_muc WHERE key=?", (key,)).fetchone()
    if not r:
        raise LoiDuLieu([f"Không có danh mục: {key}"])
    cha_cu = r[0]
    if cha_moi == cha_cu:
        return
    if cha_moi:
        if not con.execute("SELECT 1 FROM danh_muc WHERE key=?", (cha_moi,)).fetchone():
            raise LoiDuLieu([f"Không có danh mục cha: {cha_moi}"])
        if cha_moi in _con_chau(con, key):
            raise LoiDuLieu(["Không thể chuyển nút vào chính nó hoặc nút con của nó"])
        if con.execute("SELECT 1 FROM ban_ghi WHERE key_danh_muc=? LIMIT 1", (cha_moi,)).fetchone():
            raise LoiDuLieu(["Nút cha mới đã có bản ghi, không thể thêm danh mục con"])
    with con:
        con.execute("UPDATE danh_muc SET parent_key=?, thu_tu=(SELECT IFNULL(MAX(thu_tu),0)+1 FROM danh_muc) "
                    "WHERE key=?", (cha_moi, key))
        _chinh_la_la(con, cha_cu)
        _chinh_la_la(con, cha_moi)
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES('chuyen_danh_muc',?)",
                    (f"{key} -> {cha_moi or 'gốc'}",))
    chuan_hoa_thu_tu(con)


def xoa_danh_muc(con, key):
    """Xóa nút và con cháu CHỈ KHI chưa có bản ghi/định mức nào (nếu đã dùng thì chọn 'Ngừng dùng').
    Trả số nút đã xóa."""
    if not con.execute("SELECT 1 FROM danh_muc WHERE key=?", (key,)).fetchone():
        raise LoiDuLieu([f"Không có danh mục: {key}"])
    tap = _con_chau(con, key)
    ds = ",".join("?" * len(tap))
    for bang in ("ban_ghi", "dinh_muc_quy_tac"):
        if con.execute(f"SELECT 1 FROM {bang} WHERE key_danh_muc IN ({ds}) LIMIT 1", list(tap)).fetchone():
            raise LoiDuLieu([f"Nhóm đã có dữ liệu ở bảng '{bang}', không xóa được. Dùng 'Ngừng dùng' để ẩn."])
    cha = con.execute("SELECT parent_key FROM danh_muc WHERE key=?", (key,)).fetchone()[0]
    with con:
        # xóa từ lá lên để không vi phạm khóa ngoại
        con.execute("PRAGMA defer_foreign_keys=ON")
        con.executemany("DELETE FROM danh_muc WHERE key=?", [(k,) for k in tap])
        _chinh_la_la(con, cha)
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES('xoa_danh_muc',?)",
                    (f"{key} ({len(tap)} nút)",))
    return len(tap)


def doi_thu_tu_danh_muc(con, key, huong):
    """Đưa nút lên (-1) hoặc xuống (+1) trong cùng cha. Trả True nếu có đổi."""
    r = con.execute("SELECT parent_key FROM danh_muc WHERE key=?", (key,)).fetchone()
    if not r:
        raise LoiDuLieu([f"Không có danh mục: {key}"])
    anh_em = [k for k, in con.execute(
        "SELECT key FROM danh_muc WHERE parent_key IS ? ORDER BY thu_tu, key", (r[0],))]
    i = anh_em.index(key)
    j = i + (1 if huong > 0 else -1)
    if not 0 <= j < len(anh_em):
        return False
    anh_em[i], anh_em[j] = anh_em[j], anh_em[i]
    with con:
        for t, k in enumerate(anh_em, 1):       # thứ tự mới giữa các anh em (số tạm, chuẩn hóa toàn cây ngay bên dưới)
            con.execute("UPDATE danh_muc SET thu_tu=? WHERE key=?", (t, k))
    chuan_hoa_thu_tu(con)                       # cụm con đi theo cha; không để số thứ tự của các nhóm khác nhau đè nhau
    return True
