# -*- coding: utf-8 -*-
"""Sinh bộ dữ liệu GIẢ LẬP để thử tải: đơn vị, danh mục, và file nhập liệu 10.000 dòng (đúng cột file mẫu của app).
Mọi tên/số đều giả; biển kiểm soát dạng 00X-000.NN không tồn tại thật.
Chạy: python tools/gen_10000.py <thu_muc_dau_ra> [so_dong=10000]"""
import random
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src")); sys.path.insert(0, str(RAIZ / "tools"))
import gen_dummy as g  # noqa: E402
from openpyxl import Workbook  # noqa: E402
from taisan.danh_muc import nap_danh_muc, nap_don_vi  # noqa: E402
from taisan.cau_hinh import LOAI_TAI_SAN, NHOM_MAC_DINH  # noqa: E402
from taisan.db import ket_noi  # noqa: E402
from taisan.mau_excel import tao_mau_danh_muc, tao_mau_don_vi  # noqa: E402

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
N = int(sys.argv[2]) if len(sys.argv) > 2 else 10000
rnd = random.Random(20261129)

dm = [dict(zip(["key", "parent_key", "ma_hien_thi", "ten", "la_la", "thu_tu", "don_vi_tinh"], r)) for r in g.tao_danh_muc()]
t = max(d["thu_tu"] for d in dm)
# nhóm giả cho phương tiện, nhà, đất để thử các biểu mẫu 3x–6x
dac_biet = [("NE", None, "E", "PHƯƠNG TIỆN ĐƯỜNG BỘ (ô tô)", 0, ""), ("NE-1", "NE", "I", "Xe phục vụ giả", 0, ""),
            ("NE-1-1", "NE-1", "1", "Xe con giả 4-5 chỗ", 1, "Chiếc"), ("NE-1-2", "NE-1", "2", "Xe tải giả", 1, "Chiếc"),
            ("NE-1-3", "NE-1", "3", "Xe chuyên dùng giả", 1, "Chiếc"),
            ("NF", None, "F", "Mô tô, xe máy giả", 0, ""), ("NF-1", "NF", "1", "Xe mô tô giả", 1, "Chiếc"),
            ("NG", None, "G", "Đất giả", 0, ""), ("NG-1", "NG", "1", "Khu đất giả", 1, "Khu"),
            ("NH", None, "H", "Nhà giả", 0, ""), ("NH-1", "NH", "1", "Nhà làm việc giả", 1, "Cái")]
for k, p, ma, ten, la, dvt in dac_biet:
    t += 1
    dm.append(dict(key=k, parent_key=p or "", ma_hien_thi=ma, ten=ten, la_la=la, thu_tu=t, don_vi_tinh=dvt))
dv = [dict(zip(["ma_don_vi", "ten", "cap", "thu_tu"], r)) for r in g.tao_don_vi()]

tmp = Path(tempfile.mkdtemp())
con = ket_noi(str(tmp / "x.db"))
nap_danh_muc(con, dm); nap_don_vi(con, dv)
tao_mau_danh_muc(con, out / "1_danh_muc_gia.xlsx", kem_du_lieu=True)
tao_mau_don_vi(con, out / "2_don_vi_gia.xlsx", kem_du_lieu=True)
chon = {}
for ds, v in con.execute("SELECT danh_sach, gia_tri FROM danh_sach_chon"):
    chon.setdefault(ds, []).append(v)
tt = [r[0] for r in con.execute("SELECT tinh_trang FROM tinh_trang_map")]
ten_la = {r[0]: r[1] for r in con.execute("SELECT key, ten FROM danh_muc WHERE la_la=1")}
don_vi = [(r[0], r[1]) for r in con.execute("SELECT ma_don_vi, ten FROM don_vi")]
con.close()

COT = ["Mã tài sản", "Tên tài sản", "Danh mục tài sản", "Loại tài sản", "Nhóm tài sản", "Mã số/Số Serial/BKS…", "Năm sản xuất",
       "Năm sử dụng", "Đơn vị", "Nguồn gốc", "Số lượng quản lý", "Nguyên giá (đơn giá)", "Giá trị quản lý còn lại (đơn giá)",
       "Số lượng kiểm kê", "Tình trạng", "Ghi chú (Bộ phận quản lý…)", "Ngày nhập", "Nhãn hiệu", "Biển kiểm soát", "Số chỗ ngồi",
       "Dung tích xi lanh (cm³)", "Cấp công trình", "Số tầng", "Diện tích sàn xây dựng (m²)", "Địa chỉ",
       "Diện tích khuôn viên đất (m²)", "Hình thức"]
chung = [k for k in ten_la if not k.startswith(("NE-", "NF-", "NG-", "NH-"))]
wb = Workbook(); ws = wb.active; ws.title = "Nhap du lieu"
ws.append(COT)
for i in range(1, N + 1):
    ma, ten_dv = rnd.choice(don_vi)
    x = rnd.random()
    key = (rnd.choice(chung) if x < .80 else rnd.choice(["NE-1-1", "NE-1-2", "NE-1-3"]) if x < .88 else "NF-1" if x < .93
           else "NH-1" if x < .97 else "NG-1")
    ten = ten_la[key]
    nsx = rnd.randint(2005, 2024)
    gia = rnd.choice([1_500_000, 4_800_000, 12_000_000, 45_000_000, 130_000_000, 380_000_000])
    ql = 1 if key.startswith(("NE", "NF", "NG", "NH")) else rnd.randint(1, 20)
    kk = max(ql + rnd.choice([0, 0, 0, -1, 1]), 0)
    gtcl = int(gia * rnd.uniform(.2, .95))
    loai = LOAI_TAI_SAN["B"] if key.startswith(("NE", "NF")) else rnd.choice([LOAI_TAI_SAN["B"], LOAI_TAI_SAN["C"]])   # không dùng loại "đặc biệt" (mặc định tắt)
    nhom = ("Phương tiện đường bộ" if key.startswith(("NE", "NF")) else "Nhà" if key == "NH-1" else "Đất" if key == "NG-1"
            else rnd.choice([n for n in NHOM_MAC_DINH if n not in ("Đất", "Nhà", "Công trình kiến trúc", "Phương tiện đường bộ")]))
    ex = dict(bks="", cho="", dt="", cap="", tang="", san="", dc="", dtd="", ht="")
    if key.startswith("NE"):
        gia = rnd.choice([650_000_000, 900_000_000, 1_200_000_000]); gtcl = int(gia * rnd.uniform(.3, .9))
        ex.update(bks=f"{rnd.randint(10, 99)}A-{rnd.randint(100, 999)}.{rnd.randint(10, 99)}", cho=rnd.choice([5, 7, 16]))
        if i % 11 == 0: ex["ht"] = "Ô tô"
    elif key == "NF-1":
        gia = rnd.choice([25_000_000, 40_000_000]); gtcl = int(gia * rnd.uniform(.2, .8))
        ex.update(bks=f"{rnd.randint(10, 99)}B1-{rnd.randint(100, 999)}.{rnd.randint(10, 99)}", dt=rnd.choice([110, 125, 150]))
    elif key == "NH-1":
        gia = rnd.choice([2_000_000_000, 5_000_000_000]); gtcl = int(gia * rnd.uniform(.5, .9))
        ex.update(cap=rnd.choice(["Cấp III", "Cấp IV"]), tang=rnd.randint(1, 3), san=rnd.randint(80, 600))
    elif key == "NG-1":
        gia = rnd.choice([3_000_000_000, 8_000_000_000]); gtcl = gia
        ex.update(dc=f"Địa chỉ giả số {rnd.randint(1, 99)}", dtd=rnd.randint(500, 5000))
    ws.append([f"GL{i:05d}", f"{ten} số {i}", ten, loai, nhom,
               f"SN{rnd.randint(10000, 99999)}" if not ex["bks"] else "", nsx, min(nsx + rnd.randint(0, 3), 2026), f"{ma} – {ten_dv}",
               rnd.choice(["NGUON_A", "NGUON_B"]), ql, gia, gtcl, kk, rnd.choice(tt), "", f"2026-{rnd.randint(1, 11):02d}-{rnd.randint(1, 28):02d}",
               "Hãng giả", ex["bks"], ex["cho"], ex["dt"], ex["cap"], ex["tang"], ex["san"], ex["dc"], ex["dtd"], ex["ht"]])
wb.save(out / "3_nhap_lieu_gia_10000.xlsx")
print("OK", N, "dòng ->", out)
