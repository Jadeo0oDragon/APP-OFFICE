# -*- coding: utf-8 -*-
"""Sinh dữ liệu GIẢ LẬP cho công cụ theo dõi tài sản.
TUYỆT ĐỐI không dùng dữ liệu thật. Tên đơn vị, danh mục, số liệu đều là giả.
Chạy:  python tools/gen_dummy.py   (cần: pip install openpyxl)
Đầu ra (thư mục data_dummy/):
  units.csv, catalog.csv, records.csv, expected_rollup.csv, dummy_input.xlsx
"""
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

SEED = 20261126                      # cố định để kết quả lặp lại được
OUT = Path(__file__).resolve().parent.parent / "data_dummy"

TINH_TRANG = ["Tốt", "Trung bình", "Quá niên hạn", "Hư hỏng"]
NHOM_CL = {"Tốt": "TOT", "Trung bình": "TB",
           "Quá niên hạn": "QN_HH", "Hư hỏng": "QN_HH"}


def tao_don_vi():
    """102 đơn vị cấp xã + 27 đơn vị cấp phòng, mã/tên giả."""
    ds = []
    for i in range(1, 103):
        ds.append((f"X{i:03d}", f"Đơn vị xã giả {i:03d}", "xa", i))
    for i in range(1, 28):
        ds.append((f"P{i:03d}", f"Đơn vị phòng giả {i:03d}", "phong", 200 + i))
    return ds


def tao_danh_muc():
    """Cây 4 lớp: Nhóm (A,B,C) > Mục (I,II) > Loại (1,2) > Lá (1.1, 1.2...).
    Trả về list (key, parent_key, ma_hien_thi, ten, la_la, thu_tu).
    Có 2 tên lá TRÙNG nhau ở 2 nhóm, phân biệt bằng hậu tố trong ngoặc."""
    rows, order = [], 0
    for g, gname in zip("ABC", ["Nhóm giả A", "Nhóm giả B", "Nhóm giả C"]):
        order += 1
        gk = f"N{g}"
        rows.append((gk, "", g, gname, 0, order, ""))
        for r in ("I", "II"):
            rk = f"{gk}-{r}"
            order += 1
            rows.append((rk, gk, r, f"Mục giả {g}.{r}", 0, order, ""))
            for l in (1, 2):
                lk = f"{rk}-{l}"
                order += 1
                rows.append((lk, rk, str(l), f"Loại giả {g}.{r}.{l}", 0, order, ""))
                for t in (1, 2, 3):
                    order += 1
                    rows.append((f"{lk}-{t}", lk, f"{l}.{t}",
                                 f"Tài sản giả {g}{r}{l}{t}", 1, order, ("Cái", "Bộ", "Chiếc")[t - 1]))
    # hai lá trùng tên (khác nhóm) -> thêm hậu tố phân biệt
    for k, grp in (("NA-I-1-1", "nhóm A"), ("NB-I-1-1", "nhóm B")):
        for i, r in enumerate(rows):
            if r[0] == k:
                rows[i] = r[:3] + ("Vật tư giả dùng chung (" + grp + ")",) + r[4:]
    return rows


def tao_ban_ghi(don_vi, danh_muc, rnd):
    """Bản ghi append-only: mỗi dòng = 1 danh mục lá x 1 đơn vị x 1 tình trạng."""
    la = [d for d in danh_muc if d[4] == 1]
    recs, stt = [], 0
    for u in don_vi:
        for d in rnd.sample(la, k=rnd.randint(8, 20)):
            for _ in range(rnd.randint(1, 2)):          # nhập nhiều lần -> cộng dồn
                for tt in rnd.sample(TINH_TRANG, k=rnd.randint(1, 3)):
                    stt += 1
                    kk = rnd.randint(1, 30)
                    ql = kk + rnd.randint(-2, 5)
                    ql = max(ql, 0)
                    gia = rnd.choice([1_000_000, 2_500_000, 7_200_000])
                    recs.append({
                        "stt": stt, "ma_don_vi": u[0], "key_danh_muc": d[0],
                        "sl_quan_ly": ql, "sl_kiem_ke": kk,
                        "nguyen_gia_don_vi": gia, "tinh_trang": tt,
                        "nam_san_xuat": rnd.randint(2005, 2024),
                        "nam_su_dung": rnd.randint(2008, 2026),
                        "ngay_nhap": f"2026-{rnd.randint(1, 11):02d}-{rnd.randint(1, 28):02d}",
                        "huy": 0,
                    })
    return recs


def tinh_dap_an(danh_muc, recs):
    """Đáp án tính bằng Python thuần (độc lập với SQL) để đối chiếu.
    Trả về dict[(key, ma_don_vi)] -> {kiem_ke, quan_ly, nguyen_gia, TOT, TB, QN_HH}."""
    cha = {d[0]: d[1] for d in danh_muc}
    kq = defaultdict(lambda: defaultdict(int))
    for r in recs:
        if r["huy"]:
            continue
        k = r["key_danh_muc"]
        while k:                                  # cộng dồn từ lá lên gốc
            a = kq[(k, r["ma_don_vi"])]
            a["kiem_ke"] += r["sl_kiem_ke"]
            a["quan_ly"] += r["sl_quan_ly"]
            a["nguyen_gia"] += r["sl_kiem_ke"] * r["nguyen_gia_don_vi"]
            a["nguyen_gia_ql"] += r["sl_quan_ly"] * r["nguyen_gia_don_vi"]
            a[NHOM_CL[r["tinh_trang"]]] += r["sl_kiem_ke"]
            k = cha[k]
    return kq


def ghi_csv(ten, header, rows):
    with open(OUT / ten, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def main():
    OUT.mkdir(exist_ok=True)
    rnd = random.Random(SEED)
    dv, dm = tao_don_vi(), tao_danh_muc()
    recs = tao_ban_ghi(dv, dm, rnd)
    dap_an = tinh_dap_an(dm, recs)

    ghi_csv("units.csv", ["ma_don_vi", "ten", "cap", "thu_tu"], dv)
    ghi_csv("catalog.csv",
            ["key", "parent_key", "ma_hien_thi", "ten", "la_la", "thu_tu", "don_vi_tinh"], dm)
    cols = list(recs[0].keys())
    ghi_csv("records.csv", cols, [[r[c] for c in cols] for r in recs])
    ghi_csv("expected_rollup.csv",
            ["key_danh_muc", "ma_don_vi", "kiem_ke", "quan_ly", "nguyen_gia", "nguyen_gia_ql",
             "TOT", "TB", "QN_HH"],
            [[k, u, a["kiem_ke"], a["quan_ly"], a["nguyen_gia"], a["nguyen_gia_ql"],
              a["TOT"], a["TB"], a["QN_HH"]]
             for (k, u), a in sorted(dap_an.items())])

    # file Excel mẫu nhập liệu giả (để thử chức năng nhập Excel sau này)
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Nhap du lieu TS"
    ws.append(cols)
    for r in recs:
        ws.append([r[c] for c in cols])
    wb.save(OUT / "dummy_input.xlsx")
    print(f"OK: {len(dv)} đơn vị, {len(dm)} danh mục, {len(recs)} bản ghi")


if __name__ == "__main__":
    main()
