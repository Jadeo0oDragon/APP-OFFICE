# -*- coding: utf-8 -*-
"""Dựng ảnh minh họa giao diện (mockup) bằng dữ liệu GIẢ LẬP qua lõi thật.
Chỉ để duyệt bố cục. Chạy: python tools/demo_ui.py <thư_mục_ra>"""
import html, random, subprocess, sys
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src")); sys.path.insert(0, str(RAIZ / "tools"))
import gen_dummy as g
from taisan.db import ket_noi
from taisan.danh_muc import nap_danh_muc, nap_don_vi
from taisan.nhap_lieu import them_ban_ghi
from taisan.tong_hop import tong_hop
from decimal import Decimal, ROUND_HALF_UP
from taisan.bao_cao_chi_tiet import bao_cao_chi_tiet, NHAN as NHAN_CT
from taisan.dinh_muc import tinh_dinh_muc, nap_can_cu, dat_gia_tri_can_cu, them_quy_tac, thua_thieu

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
e = html.escape

# ---- dữ liệu giả qua lõi thật ----
con = ket_noi()
DM = g.tao_danh_muc(); DV = g.tao_don_vi()
nap_danh_muc(con, [dict(zip(["key","parent_key","ma_hien_thi","ten","la_la","thu_tu"], r)) for r in DM])
nap_don_vi(con, [dict(zip(["ma_don_vi","ten","cap","thu_tu"], r)) for r in DV])
rnd = random.Random(g.SEED)
recs = g.tao_ban_ghi(DV, DM, rnd)
for r in recs: r["nguon_goc"] = rnd.choice(["Mua sắm", "Điều chuyển", "Viện trợ"])
them_ban_ghi(con, [{k: v for k, v in r.items() if k != "stt" and k != "huy"} for r in recs])
nap_can_cu(con, [{"ma": "QUAN_SO", "ten": "Số người (giả lập)", "don_vi_tinh": "người"},
                 {"ma": "SO_TRU_SO", "ten": "Số trụ sở (giả lập)", "don_vi_tinh": "trụ sở"}])
for u in DV:
    dat_gia_tri_can_cu(con, "QUAN_SO", u[0], rnd.randint(20, 120))
    dat_gia_tri_can_cu(con, "SO_TRU_SO", u[0], rnd.randint(1, 3))
la = [d for d in DM if d[4]]
for i, d in enumerate(la[:6]):
    if i % 3 == 0: them_quy_tac(con, d[0], "he_so", {"he_so": 0.1, "can_cu": "QUAN_SO"}, "2026-01-01", "VB giả lập 01")
    elif i % 3 == 1: them_quy_tac(con, d[0], "bac_thang", {"can_cu": "QUAN_SO", "bac": [[0, 60, 2], [61, 999, 4]]}, "2026-01-01", "VB giả lập 01")
    else: them_quy_tac(con, d[0], "cong_thuc", {"bieu_thuc": "SO_TRU_SO*3"}, "2026-01-01", "VB giả lập 01")
from openpyxl import load_workbook
from taisan.nhap_excel import xem_truoc
from taisan.danh_muc import xem_truoc_danh_muc
from taisan.mau_excel import tao_mau_danh_muc
_wb = load_workbook(RAIZ / "data_dummy" / "dummy_input.xlsx"); _ws = _wb.active
_ws["B3"] = "ZZ99"; _ws["K10"] = -2; _ws["C25"] = "NA"; _ws["B40"] = "X999"
_wb.save("/tmp/demo_loi.xlsx")
XT = xem_truoc(con, "/tmp/demo_loi.xlsx")
tao_mau_danh_muc(con, "/tmp/dm_demo.xlsx", kem_du_lieu=True)
_wb = load_workbook("/tmp/dm_demo.xlsx"); _w = _wb["Danh muc"]
_w.append(["NB-I-1-1", "NB-I-1", "1.1", "Trùng khóa", None]); _w.append(["NZ1", "NZ", "1", "Thiếu cha", None])
_w.append(["NA-I-1-1x", "NA-I-1-1", "1.1.1", "Con của lá đã có bản ghi", None]); _wb.save("/tmp/dm_demo.xlsx")
XD = xem_truoc_danh_muc(con, "/tmp/dm_demo.xlsx")
KQ = tong_hop(con, pham_vi="xa"); TT = thua_thieu(con, "2026-11-26", "xa")
ten = {d[0]: d for d in DM}

CSS = """
*{box-sizing:border-box}body{margin:0;width:1280px;height:760px;background:#f0f0f0;font:13px 'Segoe UI','DejaVu Sans',sans-serif;color:#111;overflow:hidden}
.tb{background:#fff;height:30px;border-bottom:1px solid #ccc;padding:6px 10px;font-size:12px}
.tabs{display:flex;padding:6px 8px 0;border-bottom:1px solid #aaa;background:#f0f0f0}
.tab{padding:6px 14px;border:1px solid #bbb;border-bottom:none;margin-right:2px;background:#e6e6e6;border-radius:3px 3px 0 0}
.tab.on{background:#fff;font-weight:600;position:relative;top:1px}
.pg{overflow:hidden;background:#fff;margin:0 8px;height:640px;border:1px solid #aaa;border-top:none;padding:12px;position:relative}
.st{position:absolute;bottom:0;left:0;right:0;height:26px;background:#f0f0f0;border-top:1px solid #ccc;padding:5px 10px;font-size:12px}
fieldset{border:1px solid #bbb;margin:0 0 10px;padding:8px 10px;border-radius:2px}legend{padding:0 4px;font-weight:600}
.r{display:flex;align-items:center;margin:5px 0}.r label{width:120px}.in{border:1px solid #7a7a7a;background:#fff;padding:3px 6px;height:24px;min-width:200px;display:inline-block}
.cb::after{content:'▾';float:right;margin-left:8px}.btn{display:inline-block;border:1px solid #adadad;background:#e1e1e1;padding:4px 16px;margin-right:8px;border-radius:2px}
.btn.p{border-color:#0078d7;background:#cce4f7;font-weight:600}.btn.w{background:#fde7e9;border-color:#d13438}
table{border-collapse:collapse;width:100%}th{background:#e8e8e8;border:1px solid #c8c8c8;padding:4px 6px;text-align:left;font-weight:600}
td{border:1px solid #e0e0e0;padding:3px 6px}td.n,th.n{text-align:right}tr.sel td{background:#cce8ff}tr.g td{background:#f3f3f3;font-weight:600}
.warn{color:#b00020}.ok{color:#0a7d2c}.mut{color:#666}.neg{color:#c00;font-weight:600}.pos{color:#0a6}
.row{display:flex;gap:12px}.dlg{position:absolute;left:380px;top:200px;width:520px;background:#f0f0f0;border:1px solid #0078d7;box-shadow:0 6px 24px #0006;z-index:9}
.dlg h4{margin:0;background:#fff;padding:7px 10px;border-bottom:1px solid #ccc;font-size:13px}.dlg div.b{padding:12px}
.tree div{padding:2px 0;white-space:nowrap}.tree .sel{background:#cce8ff}
"""
TABS = ["Nhập liệu", "Bản ghi", "Danh mục", "Đơn vị", "Định mức", "Tổng hợp", "Xuất báo cáo", "Nhật ký"]

def trang(tab, body, status, extra=""):
    t = "".join(f'<div class="tab{" on" if x == tab else ""}">{x}</div>' for x in TABS)
    return (f'<html><head><meta charset="utf-8"><style>{CSS}</style></head><body>'
            f'<div class="tb">Theo dõi tài sản  ·  Dữ liệu: D:\\TaiSan\\taisan.db  ·  Chạy offline  ·  Người dùng: Quản trị</div>'
            f'<div class="tabs">{t}</div><div class="pg">{body}<div class="st">{status}</div></div>{extra}</body></html>')

def row(lbl, val, cb=False):
    return f'<div class="r"><label>{lbl}</label><span class="in{" cb" if cb else ""}">{e(str(val))}</span></div>'

def bang(cols, rows, sel=None, num=()):
    h = "".join(f'<th class="{"n" if i in num else ""}">{e(c)}</th>' for i, c in enumerate(cols))
    b = ""
    for ri, r in enumerate(rows):
        cls = ' class="sel"' if ri == sel else (' class="g"' if isinstance(r, tuple) and False else "")
        b += f"<tr{cls}>" + "".join(f'<td class="{"n" if i in num else ""}">{c}</td>' for i, c in enumerate(r)) + "</tr>"
    return f"<table><tr>{h}</tr>{b}</table>"

fmt = lambda x: f"{int(x):,}".replace(",", ".")
u3 = [d for d in DV if d[2] == "xa"][2]
leaf = la[4]

# ---- 1. Nhập liệu ----
vua = [r for r in recs if r["ma_don_vi"] == u3[0]][:4]
form = (f'<fieldset><legend>Thông tin tài sản</legend>'
        + row("Đơn vị", f"{u3[0]} – {u3[1]}", True) + row("Danh mục (lá)", f"{ten[leaf[0]][2]} – {leaf[3]}", True)
        + row("Loại tài sản", "Loại giả 1", True) + row("Nguồn gốc", "Nguồn giả A", True)
        + row("Mã tài sản", "") + row("Số serial / BKS", "") + row("Năm sản xuất", 2019) + row("Năm sử dụng", 2021)
        + row("SL quản lý (phát sinh)", 12) + row("Nguyên giá (đơn giá, đ)", "2.500.000")
        + row("Ngày nhập", "2026-11-26") + '</fieldset>')
cl = ('<fieldset><legend>SL kiểm kê theo chất lượng (phát sinh tăng)</legend>'
      + row("Tốt", 7) + row("Trung bình", 3) + row("Quá niên hạn", 1) + row("Hư hỏng", 1)
      + '<div class="r"><label><b>Tổng kiểm kê</b></label><b>12</b>&nbsp;&nbsp;<span class="ok">✔ Khớp SL quản lý (chênh lệch 0)</span></div></fieldset>'
      '<div><span class="btn p">Lưu (Ctrl+S)</span><span class="btn">Lưu và nhập tiếp</span><span class="btn">Làm mới</span></div>')
lst = bang(["Giờ", "Đơn vị", "Danh mục", "Tình trạng", "SL QL", "SL KK"],
           [[f"00:2{i}", r["ma_don_vi"], e(ten[r["key_danh_muc"]][3]), e(r["tinh_trang"]), r["sl_quan_ly"], r["sl_kiem_ke"]]
            for i, r in enumerate(vua)], num=(4, 5))
loi1 = "".join(f'<div class="warn">✖ Dòng {n}: {e(m)}</div>' for n, m in XT["loi"][:4])
bulk = ('<fieldset><legend>Nhập hàng loạt từ Excel</legend>'
        '<span class="btn">⬇ Tải file mẫu nhập liệu</span><span class="btn">Chọn file…</span><span class="btn p">Kiểm tra</span><span class="btn">Nhập</span>'
        f'<div style="margin-top:6px">File: <b>NhapLieu_dot3.xlsx</b> · đọc <b>{fmt(XT["tong"])}</b> dòng · hợp lệ <b class="ok">{fmt(XT["hop_le"])}</b> · lỗi <b class="warn">{XT["so_loi"]}</b></div>'
        f'{loi1}<div class="mut" style="margin:4px 0">Có lỗi: <u>Xuất file lỗi ra Excel</u> · chọn “Nhập các dòng hợp lệ, bỏ qua dòng lỗi” hoặc sửa file rồi kiểm tra lại.</div>'
        '<div class="mut">File đã nhập một lần sẽ bị chặn (tránh nhân đôi số liệu cộng dồn). Cột trong mẫu khớp đúng các ô ở form bên trên.</div></fieldset>')
body = (f'<div class="row"><div style="width:600px">{form}{bulk}</div><div style="width:610px">{cl}'
        f'<fieldset><legend>Vừa nhập trong phiên này</legend>{lst}<div class="mut" style="margin-top:6px">Sai thì vào tab “Bản ghi” để hủy rồi nhập lại (bản ghi không xóa, không sửa).</div></fieldset></div></div>')
pages = {"1_nhap_lieu": trang("Nhập liệu", body, "Đã lưu 3 bản ghi lúc 00:41 · Tổng bản ghi: %s" % fmt(len(recs)))}

# ---- 2. Bản ghi + hộp thoại hủy ----
flt = ('<div class="r"><label style="width:60px">Đơn vị</label><span class="in cb" style="min-width:150px">Tất cả</span>&nbsp;&nbsp;'
       '<label style="width:70px">Danh mục</label><span class="in cb">Tất cả</span>&nbsp;&nbsp;<label style="width:60px">Từ ngày</label><span class="in" style="min-width:100px">2026-01-01</span>'
       '&nbsp;<label style="width:60px">Đến ngày</label><span class="in" style="min-width:100px">2026-11-26</span>&nbsp;&nbsp;<span class="btn">Lọc</span><span class="btn">Xuất Excel</span></div>')
rows = [[i + 1, r["ngay_nhap"], r["ma_don_vi"], e(ten[r["key_danh_muc"]][3]), e(r["tinh_trang"]), r["sl_quan_ly"], r["sl_kiem_ke"], fmt(r["nguyen_gia_don_vi"]), "" if i != 4 else '<span class="warn">Đã hủy</span>']
        for i, r in enumerate(recs[300:312])]
body = flt + bang(["#", "Ngày nhập", "Đơn vị", "Danh mục", "Tình trạng", "SL QL", "SL KK", "Nguyên giá ĐG", "Trạng thái"], rows, sel=2, num=(5, 6, 7)) + \
    '<div style="margin-top:10px"><span class="btn w">Hủy bản ghi đã chọn…</span><span class="mut">Trang 1/%d (500 dòng/trang) &nbsp; ◀ ▶</span></div>' % (len(recs) // 500 + 1)
dlg = ('<div class="dlg"><h4>Hủy bản ghi #%d</h4><div class="b">Đơn vị %s · %s · SL kiểm kê %d<br><br>Lý do hủy (bắt buộc):<br>'
       '<span class="in" style="width:100%%;height:50px">Nhập nhầm đơn vị</span><br><br>'
       '<span class="mut">Bản ghi bị loại khỏi mọi báo cáo, vẫn lưu vết trong nhật ký.</span><br><br><span class="btn w">Xác nhận hủy</span><span class="btn">Đóng</span></div></div>' %
       (303, recs[302]["ma_don_vi"], e(ten[recs[302]["key_danh_muc"]][3]), recs[302]["sl_kiem_ke"]))
pages["2_ban_ghi_huy"] = trang("Bản ghi", body, "Lọc: %s bản ghi" % fmt(len(recs)), dlg)

# ---- 3. Danh mục ----
def cay(nut, d=0):
    s = ""
    for r in DM:
        if r[1] == nut:
            sel = ' class="sel"' if r[0] == "NA-I-1" else ""
            s += f'<div{sel} style="padding-left:{d*18}px">{"▾ " if not r[4] else "• "}{e(r[2])}  {e(r[3])}</div>'
            if d < 3: s += cay(r[0], d + 1)
    return s
side = ('<fieldset><legend>Chi tiết nút đang chọn</legend>' + row("Khóa nội bộ", "NA-I-1 (không đổi)") + row("Mã hiển thị", "1") + row("Tên", "Loại giả A.I.1")
        + row("Nút cha", "NA-I – Mục giả A.I", True) + row("Loại nút", "Nhóm (có con) – chỉ xem tổng") + '<div><span class="btn p">Lưu</span><span class="btn">Thêm con</span><span class="btn">Ngừng dùng</span></div></fieldset>'
        '<fieldset><legend>Nhập danh mục từ Excel – xem trước &amp; kiểm tra</legend>'
        '<span class="btn">⬇ Tải mẫu danh mục (trống)</span><span class="btn">⬇ Xuất danh mục hiện có để sửa</span><br>'
        '<div class="r"><span class="in" style="width:330px">D:\\danh_muc_cap_nhat.xlsx</span>&nbsp;<span class="btn">Chọn file…</span><span class="btn p">Kiểm tra</span></div>'
        f'<div>Đọc <b>{XD["tong"]}</b> dòng: mới <b>{XD["moi"]}</b> · cập nhật <b>{XD["cap_nhat"]}</b></div>'
        + "".join(f'<div class="warn">✖ {e(m)}</div>' for m in XD["loi"][:4]) +
        '<div class="mut" style="margin:6px 0">Có lỗi thì không nhập dòng nào. Danh mục không có trong file không bị xóa; muốn bỏ thì “Ngừng dùng”.</div><span class="btn">Nhập (đang khóa vì còn lỗi)</span></fieldset>')
body = f'<div class="row"><div style="width:520px"><fieldset class="tree" style="height:560px;overflow:hidden"><legend>Cây danh mục (4 lớp)</legend>{cay("")}</fieldset></div><div style="width:690px">{side}</div></div>'
pages["3_danh_muc"] = trang("Danh mục", body, "57 danh mục · 27 nhóm lá")

# ---- 4. Định mức ----
cc = bang(["Căn cứ", "Đơn vị tính", "Số đơn vị đã nhập"], [["QUAN_SO", "người", "129/129"], ["SO_TRU_SO", "trụ sở", "129/129"]])
rt = bang(["Danh mục", "Kiểu", "Hiệu lực từ", "Căn cứ pháp lý", "Phiên bản"],
          [[e(ten[la[0][0]][3]), "Hệ số × căn cứ", "2026-01-01", "VB giả lập 01", "1"], [e(ten[la[1][0]][3]), "Bậc thang", "2026-01-01", "VB giả lập 01", "1"],
           [e(ten[la[2][0]][3]), "Công thức", "2026-01-01", "VB giả lập 01", "2"]], sel=2)
_dm0 = tinh_dinh_muc(con, "2026-11-26", [u3[0]])[(la[0][0], u3[0])]
_st = con.execute("SELECT gia_tri FROM can_cu_gia_tri WHERE ma_can_cu='SO_TRU_SO' AND ma_don_vi=?", (u3[0],)).fetchone()[0]
_thu = int((Decimal(str(_st)) * 3 + Decimal("0.7") * _dm0).quantize(Decimal(1), rounding=ROUND_HALF_UP))
ed = ('<fieldset><legend>Sửa quy tắc → tạo phiên bản mới</legend>' + row("Danh mục", e(ten[la[2][0]][3]), True) + row("Kiểu tính", "Công thức", True)
      + row("Công thức", "SO_TRU_SO*3 + 70%*DM('" + la[0][0] + "')") + row("Làm tròn", "Gần nhất", True) + row("Hiệu lực từ", "2026-07-01") + row("Số văn bản căn cứ", "VB giả lập 02")
      + '<div class="r"><label>Thử công thức</label><span class="in cb" style="min-width:150px">%s</span>&nbsp;→ <b>%d</b></div>' % (u3[0], _thu)
      + '<div class="ok">✔ Cú pháp hợp lệ · không có tham chiếu vòng</div><div style="margin-top:6px"><span class="btn p">Lưu phiên bản mới</span><span class="btn">Nhập định mức từ Excel…</span></div></fieldset>')
body = f'<div class="row"><div style="width:540px"><fieldset><legend>Căn cứ tính</legend>{cc}<div style="margin-top:6px"><span class="btn">Thêm căn cứ</span><span class="btn">Nhập giá trị theo đơn vị…</span></div></fieldset><fieldset><legend>Quy tắc (phiên bản mới nhất hiệu lực)</legend>{rt}</fieldset></div><div style="width:660px">{ed}</div></div>'
pages["4_dinh_muc"] = trang("Định mức", body, "App không kèm số liệu định mức thật – tự nhập và sửa khi quy định thay đổi")

# ---- 5. Tổng hợp ----
us = [d for d in DV if d[2] == "xa"][:6]
def dong(r, d):
    pad = f'<span style="padding-left:{d*16}px">{e(r[2])}  {e(r[3])}</span>'
    cells = [KQ.get((r[0], u[0]), {}).get("kiem_ke", 0) for u in us]
    tong = sum(v["kiem_ke"] for (k, _), v in KQ.items() if k == r[0])
    return [pad] + [fmt(c) if c else "" for c in cells] + [f"<b>{fmt(tong)}</b>"]
rows, trs = [], []
def duyet(p, d):
    for r in DM:
        if r[1] == p and (d < 3 or r[0].startswith("NA-I-1")):
            rows.append(dong(r, d)); trs.append(d)
            if d < 3: duyet(r[0], d + 1)
duyet("", 0)
rows = rows[:15]
tb = bang(["Danh mục"] + [u[0] for u in us] + ["Tổng"], rows, num=tuple(range(1, 8)))
flt = ('<div class="r"><label style="width:70px">Phạm vi</label>◉ Cấp xã &nbsp;○ Cấp phòng &nbsp;○ Cả hai (tổng tỉnh) &nbsp;&nbsp;<label style="width:90px">Chỉ số</label><span class="in cb" style="min-width:150px">SL kiểm kê</span> &nbsp; <span class="mut">(hoặc SL quản lý, nguyên giá, Tốt/TB/Quá niên hạn-Hư hỏng/Chưa phân loại)</span></div>'
       '<div class="r"><label style="width:70px">Từ ngày</label><span class="in" style="min-width:100px"></span>&nbsp;&nbsp;<label style="width:70px">Đến ngày</label><span class="in" style="min-width:100px"></span>&nbsp;&nbsp;<label style="width:90px">Năm sử dụng</label><span class="in" style="min-width:90px"></span>&nbsp;&nbsp;<label style="width:90px">Năm sản xuất</label><span class="in" style="min-width:90px"></span>&nbsp; <span class="btn p">Tổng hợp</span><span class="btn">Lưu bộ lọc</span></div>')
pager = ('<div class="r"><label style="width:70px">Cột đơn vị</label><b>1–6 / 102</b>&nbsp;(cấp xã)&nbsp;&nbsp;<span class="btn">◀</span><span class="btn">▶</span>&nbsp;'
         'Nhóm địa bàn <span class="in cb" style="min-width:140px">Tất cả</span>&nbsp;&nbsp;Nhảy tới đơn vị <span class="in cb" style="min-width:110px">X050</span>'
         '&nbsp;&nbsp;<span class="mut">Số cột/trang <span class="in cb" style="min-width:60px">20</span> (20/32/64/Tất cả) · </span><span class="btn p">Xuất Excel đầy đủ…</span></div>')
pages["5_tong_hop"] = trang("Tổng hợp", flt + pager + tb, "Hiển thị theo trang cột (6 cột demo) · dòng đầu cố định · mọi bản ghi đến hiện tại · dòng cha = tổng con trực tiếp")

# ---- 6. Xuất báo cáo ----
dong6 = []
for k, v in list(TT.items())[:6]:
    cls = "neg" if v["thua_thieu"] < 0 else "pos"
    kq = [x for (kk, _), x in KQ.items() if kk == k]
    tot = sum(x["TOT"] for x in kq); tb_ = sum(x["TB"] for x in kq); qn = sum(x["QN_HH"] for x in kq)
    dong6.append([e(ten[k][3]), fmt(v["da_cap"]), fmt(v["dinh_muc"]), f'<span class="{cls}">{"+" if v["thua_thieu"] > 0 else ""}{fmt(v["thua_thieu"])}</span>', fmt(tot), fmt(tb_), fmt(qn), fmt(v["da_cap"] - tot - tb_ - qn)])
pv = bang(["Danh mục", "Tổng số đã cấp", "Định mức", "Thừa(+)/Thiếu(−)", "Tốt", "Trung bình", "Quá niên hạn/Hư hỏng", "Chưa phân loại"], dong6, num=tuple(range(1, 8)))
left = ('<fieldset><legend>1. Chọn mẫu (thư mục templates)</legend>◉ Ma trận thực lực theo đơn vị<br>○ Báo cáo thực lực, định mức, chất lượng<br>○ Bảng bản ghi nhập liệu<br><div class="mut" style="margin-top:4px">Thêm mẫu mới: chép 2 file vào thư mục, không sửa mã.</div></fieldset>'
        '<fieldset><legend>2. Phạm vi &amp; thời điểm</legend>◉ Cấp xã &nbsp;○ Cấp phòng &nbsp;○ Tổng tỉnh (xã + phòng)<br><div class="r"><label style="width:140px">Thời điểm báo cáo</label><span class="in cb">Đến bản ghi hiện tại</span></div>'
        '<div class="r"><label style="width:140px">Định mức hiệu lực</label><span class="in">2026-11-26</span></div></fieldset>'
        '<fieldset><legend>3. Chỉ số xuất (mỗi chỉ số 1 sheet)</legend>☑ SL kiểm kê &nbsp;☑ SL quản lý &nbsp;☑ Chênh lệch &nbsp;☐ Nguyên giá<br>☑ Tốt &nbsp;☑ Trung bình &nbsp;☑ Quá niên hạn/Hư hỏng &nbsp;☑ Chưa phân loại<br>'
        '<div class="mut" style="margin-top:4px">☑ Nhóm dòng theo cấp cây (thu gọn được) · ☑ Đóng băng cột tên · ☑ In A3 ngang, lặp tiêu đề · ☑ Ẩn ô bằng 0</div></fieldset>'
        '<fieldset><legend>4. Xuất</legend><span class="in" style="width:420px">D:\\BaoCao\\BC_capxa_2026-11-26.xlsx</span><br><br><span class="btn p">Xuất Excel</span><span class="btn">Mở thư mục</span>'
        '<div style="margin-top:8px;border:1px solid #888;height:16px;background:#fff"><div style="width:62%;height:14px;background:#0a7d2c"></div></div>'
        '<div class="mut">Đang xuất sheet 5/8 · 62% · mỗi sheet ~1.600 dòng × 129 cột đơn vị + các cột tổng · ghi từng dòng, không treo máy</div></fieldset>')
body = (f'<div class="row"><div style="width:440px">{left}</div><div style="width:760px"><fieldset><legend>Xem trước dòng đầu của mẫu báo cáo</legend>{pv}'
        + ('<div class="warn" style="margin-top:8px">⚠ Có danh mục còn SL chưa phân loại chất lượng – kiểm tra trước khi nộp.</div>' if any(r[-1] != '0' for r in dong6) else '<div class="ok" style="margin-top:8px">✔ Không còn SL chưa phân loại chất lượng.</div>') + '</fieldset></div></div>')
pages["6_xuat_bao_cao"] = trang("Xuất báo cáo", body, "Mẫu cấp phòng dùng chung mẫu cấp xã, chỉ đổi tên đơn vị")

cot7 = ["danh_muc", "nam_su_dung", "nguon_goc", "don_vi", "sl_quan_ly", "sl_kiem_ke", "nguyen_gia_ql", "tinh_trang"]
_, dong7 = bao_cao_chi_tiet(con, cot7, loc_danh_muc=["NA-I-1"], pham_vi="xa")
dong7 = [d for d in dong7 if d[3].startswith("X00")][:9]
xs = "".join(f'<div class="r"><label style="width:30px">{i+1}.</label><span class="in" style="min-width:210px">{NHAN_CT[c]}</span>&nbsp;<span class="btn" style="padding:2px 8px">▲</span><span class="btn" style="padding:2px 8px">▼</span><span class="btn" style="padding:2px 8px">✕</span></div>' for i, c in enumerate(cot7))
left7 = ('<fieldset><legend>1. Loại báo cáo</legend>○ Ma trận danh mục × đơn vị<br>◉ <b>Báo cáo chi tiết theo nhóm</b> (chọn cột theo thứ tự ưu tiên)</fieldset>'
         f'<fieldset><legend>2. Cột báo cáo – thứ tự ưu tiên từ trước ra sau</legend>{xs}'
         '<div class="mut" style="margin-top:4px">Thêm cột: Năm sản xuất · Loại tài sản · Chênh lệch · Nguyên giá kiểm kê</div>'
         '<span class="btn">+ Thêm cột</span><span class="btn">Mặc định</span></fieldset>'
         '<fieldset><legend>3. Phạm vi</legend>◉ Cấp xã ○ Cấp phòng ○ Tổng tỉnh &nbsp;·&nbsp; Danh mục: <span class="in cb" style="min-width:150px">1 Loại giả A.I.1</span><br>'
         '☑ Dòng “Cộng” sau mỗi giá trị của cột đầu tiên · <span class="btn p">Xuất Excel</span></fieldset>')
hdr7 = [NHAN_CT[c] for c in cot7]
pv7 = bang(hdr7, [[e(str(x)) if not isinstance(x, int) or j < 3 else fmt(x) for j, x in enumerate(d)] for d in dong7], num=(4, 5, 6))
body = f'<div class="row"><div style="width:520px">{left7}</div><div style="width:690px"><fieldset><legend>Xem trước (9 dòng đầu)</legend>{pv7}<div class="mut" style="margin-top:6px">Đổi thứ tự cột = đổi cách nhóm và sắp xếp. Cột “Nguyên giá quản lý” = SL quản lý × đơn giá.</div></fieldset></div></div>'
pages["7_bao_cao_chi_tiet"] = trang("Xuất báo cáo", body, "Cột chiều (danh mục, năm, nguồn gốc, đơn vị, tình trạng) nhóm theo thứ tự; cột số đo được cộng dồn")
for k, h in pages.items():
    f = OUT / f"{k}.html"; f.write_text(h, encoding="utf-8")
    subprocess.run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                    "--window-size=1280,760", f"--screenshot={OUT / (k + '.png')}", f.as_uri()],
                   check=True, capture_output=True)
print("ok", list(pages))
