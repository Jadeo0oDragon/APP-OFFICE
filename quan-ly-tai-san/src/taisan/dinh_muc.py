# -*- coding: utf-8 -*-
"""Cơ chế định mức mở: căn cứ (số người, số trụ sở...), quy tắc có phiên bản,
công thức tùy biến bằng bộ phân tích AN TOÀN (ast, không dùng eval).
Không kèm số liệu định mức thật: mọi số liệu do người dùng nhập sau khi bàn giao.

Cách tính: định mức của từng đơn vị = quy tắc(căn cứ của đơn vị), làm tròn theo
quy tắc, rồi cộng các đơn vị trong phạm vi báo cáo.
(CHƯA KIỂM CHỨNG: quy cách làm tròn theo quy định ngành - cần đối chiếu mẫu thật.)
"""
import ast
import json
import re
from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING, ROUND_FLOOR

from .danh_muc import LoiDuLieu, bo_dau
from .tong_hop import tong_hop

HAM_CHO_PHEP = {"MIN", "MAX", "ROUND", "DM"}


class LoiCongThuc(LoiDuLieu):
    def __init__(self, msg):
        super().__init__([msg])


def _dec(v):
    return Decimal(str(v))


def _tien_xu_ly(bt):
    """Cho phép viết 70% như Excel: 70% -> (70/100)."""
    return re.sub(r"(\d+(?:\.\d+)?)\s*%", r"(\1/100)", bt)


def phan_tich(bieu_thuc):
    """Phân tích + kiểm tra cú pháp. Trả (cây ast, tập tên căn cứ, tập key DM)."""
    try:
        cay = ast.parse(_tien_xu_ly(bieu_thuc).strip(), mode="eval")
    except SyntaxError:
        raise LoiCongThuc(f"Công thức sai cú pháp: {bieu_thuc!r}")
    ten, dm = set(), set()

    def duyet(n):
        if isinstance(n, ast.Expression):
            duyet(n.body)
        elif isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) \
                and not isinstance(n.value, bool):
            pass
        elif isinstance(n, ast.Name):
            ten.add(n.id.upper())
        elif isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            duyet(n.left); duyet(n.right)
        elif isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            duyet(n.operand)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) \
                and n.func.id.upper() in HAM_CHO_PHEP and not n.keywords:
            f = n.func.id.upper()
            if f == "DM":
                if len(n.args) != 1 or not (isinstance(n.args[0], ast.Constant)
                                            and isinstance(n.args[0].value, str)):
                    raise LoiCongThuc("DM() cần đúng 1 tham số là key danh mục dạng chuỗi")
                dm.add(n.args[0].value)
            else:
                for a in n.args:
                    duyet(a)
        else:
            raise LoiCongThuc(f"Thành phần không được phép trong công thức: {ast.dump(n)[:60]}")

    duyet(cay)
    return cay, ten, dm


def _lam_tron(x, cach):
    mode = {"gan": ROUND_HALF_UP, "len": ROUND_CEILING, "xuong": ROUND_FLOOR}.get(cach)
    return x if mode is None else x.quantize(Decimal(1), rounding=mode)


def _tinh_bt(cay, can_cu, dm_fn):
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant):
            return _dec(n.value)
        if isinstance(n, ast.Name):
            k = n.id.upper()
            if k not in can_cu:
                raise LoiCongThuc(f"Căn cứ chưa có giá trị: {k}")
            return _dec(can_cu[k])
        if isinstance(n, ast.UnaryOp):
            v = ev(n.operand)
            return -v if isinstance(n.op, ast.USub) else v
        if isinstance(n, ast.BinOp):
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Add): return a + b
            if isinstance(n.op, ast.Sub): return a - b
            if isinstance(n.op, ast.Mult): return a * b
            if b == 0:
                raise LoiCongThuc("Chia cho 0")
            return a / b
        f = n.func.id.upper()                       # ast.Call
        if f == "DM":
            return dm_fn(n.args[0].value)
        v = [ev(a) for a in n.args]
        if f == "MIN": return min(v)
        if f == "MAX": return max(v)
        return v[0].quantize(Decimal(1) if len(v) < 2 else Decimal(1).scaleb(-int(v[1])),
                             rounding=ROUND_HALF_UP)
    return ev(cay)


def _bieu_thuc_cua_quy_tac(kieu, ts):
    """Đưa mọi kiểu quy tắc (trừ bậc thang) về 1 biểu thức."""
    if kieu == "co_dinh":
        return str(ts["gia_tri"])
    if kieu == "he_so":
        return f"{ts['he_so']}*{ts['can_cu']}"
    return ts["bieu_thuc"]


# ---------- Nhập căn cứ và quy tắc ----------

def nap_can_cu(con, ds):
    """ds: list dict(ma, ten, don_vi_tinh)."""
    with con:
        for r in ds:
            con.execute("""INSERT INTO can_cu(ma,ten,don_vi_tinh) VALUES(?,?,?)
                ON CONFLICT(ma) DO UPDATE SET ten=excluded.ten,
                don_vi_tinh=excluded.don_vi_tinh""",
                        (r["ma"].upper(), r["ten"], r.get("don_vi_tinh")))


def dat_gia_tri_can_cu(con, ma_can_cu, ma_don_vi, gia_tri):
    if gia_tri < 0:
        raise LoiDuLieu(["Giá trị căn cứ không được âm"])
    with con:
        con.execute("""INSERT INTO can_cu_gia_tri VALUES(?,?,?)
            ON CONFLICT(ma_can_cu,ma_don_vi) DO UPDATE SET gia_tri=excluded.gia_tri""",
                    (ma_can_cu.upper(), ma_don_vi, gia_tri))
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES('dat_can_cu',?)",
                    (ma_can_cu.upper(),))


THUOC_TINH_NHOM = {"nhom_dia_ban": "Nhóm đơn vị (cột Nhóm địa bàn ở tab Đơn vị)", "cap": "Cấp đơn vị (xa / phong)"}
KIEU_QUY_TAC = ("co_dinh", "he_so", "bac_thang", "cong_thuc", "theo_nhom")
LAM_TRON = ("khong", "gan", "len", "xuong")


def _chuan(x):
    return bo_dau(str(x)).lower().strip()


def doc_tham_so(kieu, gia_tri, can_cu="", thuoc_tinh="nhom_dia_ban", lam_tron_tong="khong"):
    """Chuyển chuỗi người dùng nhập (ô nhập hoặc ô Excel) thành tham_so của quy tắc. Ném LoiDuLieu nếu sai.
    co_dinh: '2' | he_so: '30%' hoặc '0.3' (+ căn cứ) | cong_thuc: 'MAX(1, QUAN_SO/50)' |
    bac_thang: '0-50:1; 51-150:2' (+ căn cứ) | theo_nhom: 'Loại 1:3; Loại 2:2; *:0' (+ thuộc tính nhóm)."""
    s = str(gia_tri if gia_tri is not None else "").strip()
    try:
        if kieu == "co_dinh":
            return {"gia_tri": float(s.replace(",", ".")) if "." in s.replace(",", ".") else int(s)}
        if kieu == "he_so":
            h = s.replace(",", ".")
            h = str(float(h[:-1]) / 100) if h.endswith("%") else str(float(h))
            return {"he_so": h, "can_cu": str(can_cu).strip().upper()}
        if kieu == "cong_thuc":
            if not s:
                raise ValueError
            ts = {"bieu_thuc": s}
        elif kieu == "bac_thang":
            bac = []
            for p in s.split(";"):
                if p.strip():
                    kh, gt = p.split(":")
                    lo, hi = kh.split("-")
                    bac.append([int(lo), int(hi), float(gt.replace(",", "."))])
            return {"can_cu": str(can_cu).strip().upper(), "bac": [[a, b, int(c) if c == int(c) else c] for a, b, c in bac]}
        elif kieu == "theo_nhom":
            bang, mac_dinh = {}, 0
            for p in s.split(";"):
                if p.strip():
                    nhom, gt = p.rsplit(":", 1)
                    v = float(gt.replace(",", "."))
                    v = int(v) if v == int(v) else v
                    if nhom.strip() == "*":
                        mac_dinh = v
                    else:
                        bang[nhom.strip()] = v
            if not bang:
                raise ValueError
            ts = {"thuoc_tinh": thuoc_tinh or "nhom_dia_ban", "bang": bang, "mac_dinh": mac_dinh}
        else:
            raise LoiDuLieu([f"Kiểu quy tắc không hợp lệ: {kieu}"])
    except (ValueError, TypeError):
        raise LoiDuLieu([f"Tham số sai định dạng cho kiểu '{kieu}': {s!r}"])
    return ts


def mo_ta_tham_so(kieu, ts):
    """Chuỗi hiển thị ngắn gọn của tham số (cũng là dạng xuất ra Excel và nhập lại được)."""
    if kieu == "co_dinh":
        return str(ts.get("gia_tri"))
    if kieu == "he_so":
        return f"{ts.get('he_so')} × {ts.get('can_cu')}"
    if kieu == "cong_thuc":
        return ts.get("bieu_thuc", "")
    if kieu == "bac_thang":
        return "; ".join(f"{a}-{b}:{c}" for a, b, c in ts.get("bac", []))
    return "; ".join([f"{k}:{v}" for k, v in ts.get("bang", {}).items()] + ([f"*:{ts['mac_dinh']}"] if ts.get("mac_dinh") else []))


def kiem_tra_quy_tac(con, key_danh_muc, kieu, tham_so, can_cu_them=()):
    """Kiểm tra quy tắc TRƯỚC khi lưu (không ghi gì). Ném LoiDuLieu nếu sai."""
    can_cu_co = {r[0] for r in con.execute("SELECT ma FROM can_cu")} | set(can_cu_them)
    key_co = {r[0] for r in con.execute("SELECT key FROM danh_muc")}
    if key_danh_muc not in key_co:
        raise LoiDuLieu([f"Danh mục không tồn tại: {key_danh_muc}"])
    if kieu not in KIEU_QUY_TAC:
        raise LoiDuLieu([f"Kiểu quy tắc không hợp lệ: {kieu}"])
    if tham_so.get("lam_tron_tong", "khong") not in LAM_TRON:
        raise LoiDuLieu(["Cách làm tròn tổng không hợp lệ"])
    refs_dm, ten = set(), set()
    if kieu == "bac_thang":
        for b in tham_so.get("bac", []):
            if len(b) != 3 or b[0] > b[1] or b[2] < 0:
                raise LoiDuLieu([f"Bậc thang sai: {b}"])
        if tham_so.get("can_cu", "").upper() not in can_cu_co:
            raise LoiDuLieu(["Căn cứ của bậc thang chưa khai báo"])
    elif kieu == "theo_nhom":
        if tham_so.get("thuoc_tinh") not in THUOC_TINH_NHOM:
            raise LoiDuLieu(["Thuộc tính nhóm phải là nhom_dia_ban hoặc cap"])
        if not tham_so.get("bang") or any(v < 0 for v in tham_so["bang"].values()) or tham_so.get("mac_dinh", 0) < 0:
            raise LoiDuLieu(["Bảng theo nhóm trống hoặc có giá trị âm"])
    else:
        _, ten, refs_dm = phan_tich(_bieu_thuc_cua_quy_tac(kieu, tham_so))
        if kieu == "he_so":
            ten = {tham_so["can_cu"].upper()}
    chua = ten - can_cu_co
    if chua:
        raise LoiDuLieu([f"Căn cứ chưa khai báo: {sorted(chua)}"])
    if refs_dm - key_co:
        raise LoiDuLieu([f"Danh mục tham chiếu không tồn tại: {sorted(refs_dm - key_co)}"])
    do_thi = {}                                   # phát hiện vòng tham chiếu giữa các danh mục
    for k, kd, ts in con.execute(
            """SELECT key_danh_muc,kieu,tham_so FROM dinh_muc_quy_tac
               WHERE huy=0 AND id IN (SELECT MAX(id) FROM dinh_muc_quy_tac
               WHERE huy=0 GROUP BY key_danh_muc)"""):
        if kd == "cong_thuc":
            do_thi[k] = phan_tich(json.loads(ts)["bieu_thuc"])[2]
    do_thi[key_danh_muc] = refs_dm

    def co_vong(u, duong):
        if u in duong:
            return True
        return any(co_vong(v, duong | {u}) for v in do_thi.get(u, ()))
    if co_vong(key_danh_muc, frozenset()):
        raise LoiDuLieu(["Công thức tham chiếu vòng giữa các danh mục"])


def them_quy_tac(con, key_danh_muc, kieu, tham_so, hieu_luc_tu,
                 so_van_ban="", lam_tron="gan", ghi_chu=None):
    """Thêm PHIÊN BẢN mới của quy tắc (không ghi đè bản cũ). Kiểm tra trước khi lưu."""
    if not so_van_ban.strip():
        raise LoiDuLieu(["Phải nhập số văn bản căn cứ"])
    kiem_tra_quy_tac(con, key_danh_muc, kieu, tham_so)
    with con:
        c = con.execute(
            """INSERT INTO dinh_muc_quy_tac(key_danh_muc,kieu,tham_so,lam_tron,
               hieu_luc_tu,so_van_ban,ghi_chu) VALUES(?,?,?,?,?,?,?)""",
            (key_danh_muc, kieu, json.dumps(tham_so, ensure_ascii=False), lam_tron,
             hieu_luc_tu, so_van_ban, ghi_chu))
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES('them_quy_tac',?)",
                    (f"{key_danh_muc} hieu_luc_tu={hieu_luc_tu}",))
    return c.lastrowid


def thu_hoi_quy_tac(con, key_danh_muc):
    """Bỏ quy tắc của danh mục: đánh dấu hủy mọi phiên bản (còn lưu vết, không xóa). Trả số phiên bản đã hủy."""
    with con:
        n = con.execute("UPDATE dinh_muc_quy_tac SET huy=1 WHERE key_danh_muc=? AND huy=0", (key_danh_muc,)).rowcount
        con.execute("INSERT INTO nhat_ky(hanh_dong,chi_tiet) VALUES('thu_hoi_quy_tac',?)", (key_danh_muc,))
    return n


# ---------- Tính định mức ----------

def _quy_tac_hieu_luc(con, ngay):
    """Mỗi danh mục: bản có hieu_luc_tu <= ngày báo cáo mới nhất (id lớn nhất nếu trùng)."""
    kq = {}
    for k, kieu, ts, lt, hl, vb in con.execute(
            """SELECT key_danh_muc,kieu,tham_so,lam_tron,hieu_luc_tu,so_van_ban
               FROM dinh_muc_quy_tac WHERE huy=0 AND hieu_luc_tu<=?
               ORDER BY hieu_luc_tu, id""", (ngay,)):
        kq[k] = (kieu, json.loads(ts), lt, hl, vb)
    return kq


def tinh_dinh_muc(con, ngay, ds_don_vi, qt_them=None):
    """Trả {(key, ma_don_vi): Decimal} cho mọi danh mục có quy tắc hiệu lực tại ngày.
    qt_them: {key: (kieu, tham_so, lam_tron, hieu_luc, so_vb)} ghi đè để THỬ quy tắc chưa lưu."""
    qt = _quy_tac_hieu_luc(con, ngay)
    qt.update(qt_them or {})
    cc = {}
    for ma, u, v in con.execute("SELECT ma_can_cu,ma_don_vi,gia_tri FROM can_cu_gia_tri"):
        cc.setdefault(u, {})[ma] = v
    thuoc_tinh = {m: {"cap": c, "nhom_dia_ban": n or ""} for m, c, n in con.execute("SELECT ma_don_vi, cap, nhom_dia_ban FROM don_vi")}
    kq = {}
    for u in ds_don_vi:
        bo_nho, can_cu = {}, dict(cc.get(u, {}))
        can_cu.setdefault("SO_DON_VI", 1)            # căn cứ có sẵn: mỗi đơn vị = 1 (cộng các đơn vị = số đơn vị)

        def dm_cua(key, duong=()):
            if key in bo_nho:
                return bo_nho[key]
            if key in duong:
                raise LoiCongThuc(f"Tham chiếu vòng tại {key}")
            if key not in qt:
                raise LoiCongThuc(f"Danh mục {key} chưa có quy tắc định mức")
            kieu, ts, lt, _, _ = qt[key]
            if kieu == "theo_nhom":
                gia = _chuan(thuoc_tinh.get(u, {}).get(ts["thuoc_tinh"], ""))
                v = _dec(next((x for k2, x in ts["bang"].items() if _chuan(k2) == gia), ts.get("mac_dinh", 0)))
            elif kieu == "bac_thang":
                x = _dec(can_cu.get(ts["can_cu"].upper(), 0))
                v = next((_dec(b[2]) for b in ts["bac"] if b[0] <= x <= b[1]), Decimal(0))
            else:
                cay = phan_tich(_bieu_thuc_cua_quy_tac(kieu, ts))[0]
                v = _tinh_bt(cay, can_cu, lambda k2: dm_cua(k2, duong + (key,)))
            bo_nho[key] = _lam_tron(v, lt)
            return bo_nho[key]

        for key in qt:
            kq[(key, u)] = dm_cua(key)
    return kq


def thua_thieu(con, ngay=None, pham_vi="ca_hai", **loc):
    """Báo cáo theo danh mục có quy tắc: đã cấp (SL kiểm kê cộng dồn), định mức,
    thừa/thiếu = đã cấp - định mức (dương = thừa, âm = thiếu).
    Trả {key: {'da_cap','dinh_muc','thua_thieu'}} cộng các đơn vị trong phạm vi."""
    import datetime as dt
    ngay = ngay or dt.date.today().isoformat()
    sql = "SELECT ma_don_vi FROM don_vi WHERE ngung_dung=0"
    p = []
    if pham_vi in ("xa", "phong"):
        sql += " AND cap=?"; p.append(pham_vi)
    ds = [r[0] for r in con.execute(sql, p)]
    dmuc = tinh_dinh_muc(con, ngay, ds)
    kq_th = tong_hop(con, pham_vi=pham_vi, **loc)
    out = {}
    for (key, u), v in dmuc.items():
        o = out.setdefault(key, {"da_cap": 0, "dinh_muc": Decimal(0)})
        o["dinh_muc"] += v
    for (key, u), v in kq_th.items():
        if key in out:
            out[key]["da_cap"] += v["kiem_ke"]
    qt = _quy_tac_hieu_luc(con, ngay)
    for key, o in out.items():                       # làm tròn SAU KHI cộng các đơn vị (nếu quy tắc yêu cầu)
        o["dinh_muc"] = _lam_tron(o["dinh_muc"], qt[key][1].get("lam_tron_tong", "khong"))
        o["thua_thieu"] = o["da_cap"] - o["dinh_muc"]
    return out


def thu_quy_tac(con, key_danh_muc, kieu, tham_so, lam_tron, ma_don_vi, ngay):
    """Tính thử 1 quy tắc cho 1 đơn vị mà KHÔNG lưu. Ném LoiDuLieu nếu sai."""
    if kieu not in ("bac_thang", "theo_nhom"):
        phan_tich(_bieu_thuc_cua_quy_tac(kieu, tham_so))
    qt = {key_danh_muc: (kieu, tham_so, lam_tron, ngay, "thử")}
    return tinh_dinh_muc(con, ngay, [ma_don_vi], qt_them=qt)[(key_danh_muc, ma_don_vi)]


def ds_quy_tac(con, ngay):
    """Quy tắc đang hiệu lực tại ngày: list dict(key, ten, kieu, tham_so, lam_tron, hieu_luc_tu, so_van_ban)."""
    qt = _quy_tac_hieu_luc(con, ngay)
    ten = dict(con.execute("SELECT key, ten FROM danh_muc"))
    thu_tu = dict(con.execute("SELECT key, thu_tu FROM danh_muc"))
    return [{"key": k, "ten": ten.get(k, k), "kieu": v[0], "tham_so": v[1], "lam_tron": v[2],
             "hieu_luc_tu": v[3], "so_van_ban": v[4]}
            for k, v in sorted(qt.items(), key=lambda x: thu_tu.get(x[0], 0))]
