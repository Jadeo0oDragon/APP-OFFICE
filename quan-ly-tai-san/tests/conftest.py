# -*- coding: utf-8 -*-
"""Fixture dùng chung cho test (dữ liệu GIẢ, đáp án tính tay trong chú thích)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from taisan import cau_hinh as ch  # noqa: E402
from taisan.danh_muc import nap_danh_muc, nap_don_vi  # noqa: E402
from taisan.db import ket_noi  # noqa: E402
from taisan.nhap_lieu import them_ban_ghi  # noqa: E402

C, B = ch.LOAI_PHUC_VU, ch.LOAI_CHUYEN_DUNG
TBVP, TBKT, PT = "Thiết bị văn phòng", "Thiết bị chuyên dùng", "Phương tiện đường bộ"
TR = 1_000_000


@pytest.fixture
def db():
    con = ket_noi()
    nap_danh_muc(con, [
        dict(key="A", parent_key=None, ma_hien_thi="A", ten="Nhóm giả", thu_tu=1),
        dict(key="MT", parent_key="A", ma_hien_thi="1", ten="Máy vi tính giả", thu_tu=2, don_vi_tinh="Bộ"),
        dict(key="MAY", parent_key="A", ma_hien_thi="2", ten="Máy chủ giả", thu_tu=3, don_vi_tinh="Cái"),
        dict(key="XE", parent_key="A", ma_hien_thi="3", ten="Xe giả", thu_tu=4, don_vi_tinh="Chiếc"),
        dict(key="DT", parent_key="A", ma_hien_thi="4", ten="Vật tư khối lượng giả", thu_tu=5, don_vi_tinh="m2"),
        dict(key="NHA", parent_key="A", ma_hien_thi="5", ten="Nhà giả", thu_tu=6, don_vi_tinh="Căn"),
        dict(key="NHA1", parent_key="NHA", ma_hien_thi="5.1", ten="Nhà làm việc giả", thu_tu=7, don_vi_tinh="Căn")])
    ch.dat_dac_tinh_danh_muc(con, "XE", "o_to", None)
    ch.dat_dac_tinh_danh_muc(con, "DT", None, "khoi_luong")
    ch.dat_dac_tinh_danh_muc(con, "NHA", "nha", None)          # nút con NHA1 kế thừa hình thức nhà
    nap_don_vi(con, [dict(ma_don_vi="U1", ten="Đơn vị giả 1", cap="xa", thu_tu=1),
                     dict(ma_don_vi="U2", ten="Đơn vị giả 2", cap="xa", thu_tu=2)])
    ch.nap_mac_dinh(con)
    them_ban_ghi(con, [
        # 1) U1 máy tính Dell: QL 10 (NG 200tr, HM 50tr, CL 150tr); KK 9 (NG 180tr, CL 126tr)
        dict(ma_don_vi="U1", key_danh_muc="MT", ma_tai_san="MT01", ten_tai_san="Máy vi tính Dell", loai_tai_san=C,
             loai_tai_san2=TBVP, nguon_goc="NGUON_A", nam_su_dung=2020, sl_quan_ly=10, sl_kiem_ke=9,
             nguyen_gia_don_vi=20 * TR, gia_tri_kk_con_lai_don_vi=15 * TR),
        # 2) U1 máy chủ: QL=KK=2, NG 300tr (nguồn khác), HM 60tr, CL 240tr; KK còn lại 200tr
        dict(ma_don_vi="U1", key_danh_muc="MAY", ma_tai_san="MAY01", ten_tai_san="Máy chủ", nhan_hieu="HSX giả",
             loai_tai_san=C, loai_tai_san2=TBKT, nguon_goc="MUA", nam_su_dung=2022, sl_quan_ly=2, sl_kiem_ke=2,
             nguyen_gia_don_vi=150 * TR, gia_tri_kk_con_lai_don_vi=120 * TR),
        # 3) U1 ô tô (): NG 800tr, HM 100tr
        dict(ma_don_vi="U1", key_danh_muc="XE", ma_tai_san="XE01", ten_tai_san="Ô tô giả", loai_tai_san=C,
             loai_tai_san2=PT, nguon_goc="NGUON_B", nam_su_dung=2018, sl_quan_ly=1, sl_kiem_ke=1,
             nguyen_gia_don_vi=800 * TR, gia_tri_kk_con_lai_don_vi=700 * TR),
        # 4) U2 máy tính, CHƯA nhập giá trị quản lý còn lại
        dict(ma_don_vi="U2", key_danh_muc="MT", ma_tai_san="MT02", ten_tai_san="Máy vi tính HP", loai_tai_san=C,
             loai_tai_san2=TBVP, nguon_goc="NGUON_B", nam_su_dung=2021, sl_quan_ly=4, sl_kiem_ke=4,
             nguyen_gia_don_vi=20 * TR),
        # 5) loại CHUYÊN DÙNG: không lẫn vào mẫu C
        dict(ma_don_vi="U1", key_danh_muc="MT", ma_tai_san="MT03", ten_tai_san="Thiết bị chuyên dùng", loai_tai_san=B,
             loai_tai_san2=TBKT, nguon_goc="NGUON_A", sl_quan_ly=3, sl_kiem_ke=3, nguyen_gia_don_vi=20 * TR,
             gia_tri_kk_con_lai_don_vi=20 * TR),
        # 6) đất tính theo khối lượng (500 m2), chưa chọn nhóm tài sản
        dict(ma_don_vi="U1", key_danh_muc="DT", ma_tai_san="DT01", ten_tai_san="Lô đất giả", loai_tai_san=C,
             nguon_goc="KHAC", sl_quan_ly=500, sl_kiem_ke=500, nguyen_gia_don_vi=2 * TR,
             gia_tri_kk_con_lai_don_vi=2 * TR),
        # 6b) nhà (loại chuyên dùng): vào báo cáo tổng hợp
        dict(ma_don_vi="U1", key_danh_muc="NHA1", ma_tai_san="NHA01", ten_tai_san="Nhà giả", loai_tai_san=B,
             loai_tai_san2="Nhà", nguon_goc="NGUON_A", sl_quan_ly=1, sl_kiem_ke=1, nguyen_gia_don_vi=5000 * TR,
             gia_tri_kk_con_lai_don_vi=4000 * TR, cap_cong_trinh="Cấp III", so_tang=3, dien_tich_san=120.5),
        # 7) chưa chọn loại tài sản -> cảnh báo
        dict(ma_don_vi="U1", key_danh_muc="MT", ten_tai_san="Chưa phân loại", sl_quan_ly=1, nguyen_gia_don_vi=1 * TR),
    ])
    return con

