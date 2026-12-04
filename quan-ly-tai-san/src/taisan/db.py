# -*- coding: utf-8 -*-
"""Kết nối SQLite và tạo lược đồ. Lớp thấp nhất, không chứa nghiệp vụ."""
import sqlite3

TG_SUA = """CREATE TRIGGER IF NOT EXISTS tg_bg_khong_sua BEFORE UPDATE ON ban_ghi
WHEN NEW.id<>OLD.id OR NEW.ma_don_vi<>OLD.ma_don_vi OR NEW.key_danh_muc<>OLD.key_danh_muc
  OR NEW.sl_quan_ly<>OLD.sl_quan_ly OR NEW.sl_kiem_ke<>OLD.sl_kiem_ke
  OR IFNULL(NEW.nguyen_gia_don_vi,-1)<>IFNULL(OLD.nguyen_gia_don_vi,-1)
  OR IFNULL(NEW.gia_tri_kk_con_lai_don_vi,-1)<>IFNULL(OLD.gia_tri_kk_con_lai_don_vi,-1)
  OR IFNULL(NEW.tinh_trang,'')<>IFNULL(OLD.tinh_trang,'')
  OR IFNULL(NEW.ma_tai_san,'')<>IFNULL(OLD.ma_tai_san,'')
  OR IFNULL(NEW.ten_tai_san,'')<>IFNULL(OLD.ten_tai_san,'')
  OR IFNULL(NEW.so_serial_bks,'')<>IFNULL(OLD.so_serial_bks,'')
  OR IFNULL(NEW.loai_tai_san,'')<>IFNULL(OLD.loai_tai_san,'')
  OR IFNULL(NEW.loai_tai_san2,'')<>IFNULL(OLD.loai_tai_san2,'')
  OR IFNULL(NEW.nguon_goc,'')<>IFNULL(OLD.nguon_goc,'')
  OR IFNULL(NEW.nam_san_xuat,0)<>IFNULL(OLD.nam_san_xuat,0)
  OR IFNULL(NEW.nam_su_dung,0)<>IFNULL(OLD.nam_su_dung,0)
  OR IFNULL(NEW.ghi_chu,'')<>IFNULL(OLD.ghi_chu,'')
  OR IFNULL(NEW.nhan_hieu,'')<>IFNULL(OLD.nhan_hieu,'')
  OR IFNULL(NEW.hao_mon_luy_ke_don_vi,-1)<>IFNULL(OLD.hao_mon_luy_ke_don_vi,-1)
  OR IFNULL(NEW.bien_kiem_soat,'')<>IFNULL(OLD.bien_kiem_soat,'')
  OR IFNULL(NEW.so_cho_ngoi,-1)<>IFNULL(OLD.so_cho_ngoi,-1)
  OR IFNULL(NEW.dung_tich_xi_lanh,-1)<>IFNULL(OLD.dung_tich_xi_lanh,-1)
  OR IFNULL(NEW.cap_cong_trinh,'')<>IFNULL(OLD.cap_cong_trinh,'')
  OR IFNULL(NEW.so_tang,-1)<>IFNULL(OLD.so_tang,-1)
  OR IFNULL(NEW.dien_tich_san,-1)<>IFNULL(OLD.dien_tich_san,-1)
  OR IFNULL(NEW.dia_chi,'')<>IFNULL(OLD.dia_chi,'')
  OR IFNULL(NEW.dien_tich,-1)<>IFNULL(OLD.dien_tich,-1)
  OR IFNULL(NEW.hinh_thuc,'')<>IFNULL(OLD.hinh_thuc,'')
  OR NEW.ngay_nhap<>OLD.ngay_nhap OR OLD.huy=1
BEGIN SELECT RAISE(ABORT,'Bản ghi chỉ-thêm: không sửa nội dung, chỉ hủy (hoặc dùng chức năng Sửa = hủy bản cũ + ghi bản mới)'); END;"""

SCHEMA_MAU = """
CREATE TABLE IF NOT EXISTS don_vi(
  ma_don_vi TEXT PRIMARY KEY,
  ten TEXT NOT NULL,
  cap TEXT NOT NULL CHECK(cap IN ('xa','phong')),
  thu_tu INTEGER NOT NULL DEFAULT 0,
  nhom_dia_ban TEXT,
  ngung_dung INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS danh_muc(
  key TEXT PRIMARY KEY,
  parent_key TEXT REFERENCES danh_muc(key),
  ma_hien_thi TEXT NOT NULL DEFAULT '',
  ten TEXT NOT NULL,
  la_la INTEGER NOT NULL DEFAULT 0,
  thu_tu INTEGER NOT NULL DEFAULT 0,
  ngung_dung INTEGER NOT NULL DEFAULT 0,
  don_vi_tinh TEXT,                  -- cái, bộ, chiếc... (hiển thị cạnh số lượng)
  hinh_thuc TEXT,                    -- NULL=thường | nha | dat | o_to | mo_to_xe_may (kế thừa từ nút cha)
  tinh_theo TEXT                     -- NULL/so_luong | khoi_luong (kế thừa từ nút cha)
);
CREATE INDEX IF NOT EXISTS ix_dm_parent ON danh_muc(parent_key);
CREATE TABLE IF NOT EXISTS tinh_trang_map(
  tinh_trang TEXT PRIMARY KEY,
  nhom_chat_luong TEXT NOT NULL CHECK(nhom_chat_luong IN ('TOT','TB','QN_HH'))
);
CREATE TABLE IF NOT EXISTS ban_ghi(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ma_don_vi TEXT NOT NULL REFERENCES don_vi(ma_don_vi),
  key_danh_muc TEXT NOT NULL REFERENCES danh_muc(key),
  ma_tai_san TEXT, ten_tai_san TEXT, so_serial_bks TEXT,
  loai_tai_san TEXT, loai_tai_san2 TEXT, nguon_goc TEXT,
  nam_san_xuat INTEGER, nam_su_dung INTEGER,
  sl_quan_ly INTEGER NOT NULL CHECK(sl_quan_ly >= 0),
  sl_kiem_ke INTEGER NOT NULL CHECK(sl_kiem_ke >= 0),
  nguyen_gia_don_vi INTEGER CHECK(nguyen_gia_don_vi IS NULL OR nguyen_gia_don_vi >= 0),
  gia_tri_kk_con_lai_don_vi INTEGER CHECK(gia_tri_kk_con_lai_don_vi IS NULL OR gia_tri_kk_con_lai_don_vi >= 0),
  tinh_trang TEXT,
  ghi_chu TEXT,
  ngay_nhap TEXT NOT NULL,
  nguoi_nhap TEXT NOT NULL DEFAULT '',
  huy INTEGER NOT NULL DEFAULT 0,
  ly_do_huy TEXT, ngay_huy TEXT,
  thay_the_cho INTEGER,     -- id bản ghi cũ bị thay khi SỬA (hủy bản cũ + ghi bản mới)
  nhan_hieu TEXT,                       -- mẫu 6A/7B/7C
  hao_mon_luy_ke_don_vi INTEGER CHECK(hao_mon_luy_ke_don_vi IS NULL OR hao_mon_luy_ke_don_vi >= 0),
  bien_kiem_soat TEXT,
  so_cho_ngoi INTEGER,
  dung_tich_xi_lanh INTEGER,
  cap_cong_trinh TEXT,
  so_tang INTEGER,
  dien_tich_san REAL,
  dia_chi TEXT,
  dien_tich REAL,
  hinh_thuc TEXT                        -- o_to|mo_to_xe_may|nha|cong_trinh|dat|thuong; NULL = tự nhận
);
CREATE INDEX IF NOT EXISTS ix_bg_dv ON ban_ghi(ma_don_vi);
CREATE INDEX IF NOT EXISTS ix_bg_dm ON ban_ghi(key_danh_muc);
CREATE INDEX IF NOT EXISTS ix_bg_ngay ON ban_ghi(ngay_nhap);
-- Bản ghi chỉ-thêm: cấm xóa; chỉ cho phép đổi các cột hủy, và chỉ 0 -> 1.
CREATE TRIGGER IF NOT EXISTS tg_bg_khong_xoa BEFORE DELETE ON ban_ghi
BEGIN SELECT RAISE(ABORT,'Bản ghi không được xóa, hãy hủy bản ghi'); END;
{TG_SUA}
-- Chỉ nhập ở danh mục lá.
CREATE TRIGGER IF NOT EXISTS tg_bg_chi_la BEFORE INSERT ON ban_ghi
WHEN (SELECT la_la FROM danh_muc WHERE key=NEW.key_danh_muc) IS NOT 1
BEGIN SELECT RAISE(ABORT,'Chỉ được nhập ở danh mục lá'); END;
CREATE TABLE IF NOT EXISTS can_cu(
  ma TEXT PRIMARY KEY,            -- tên căn cứ dùng trong công thức, VD: QUAN_SO
  ten TEXT NOT NULL,
  don_vi_tinh TEXT
);
CREATE TABLE IF NOT EXISTS can_cu_gia_tri(
  ma_can_cu TEXT NOT NULL REFERENCES can_cu(ma),
  ma_don_vi TEXT NOT NULL REFERENCES don_vi(ma_don_vi),
  gia_tri REAL NOT NULL CHECK(gia_tri >= 0),
  PRIMARY KEY(ma_can_cu, ma_don_vi)
);
CREATE TABLE IF NOT EXISTS dinh_muc_quy_tac(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  key_danh_muc TEXT NOT NULL REFERENCES danh_muc(key),
  kieu TEXT NOT NULL CHECK(kieu IN ('co_dinh','he_so','bac_thang','cong_thuc','theo_nhom')),
  tham_so TEXT NOT NULL,          -- JSON
  lam_tron TEXT NOT NULL DEFAULT 'gan' CHECK(lam_tron IN ('khong','gan','len','xuong')),
  hieu_luc_tu TEXT NOT NULL,      -- AAAA-TT-NN
  so_van_ban TEXT NOT NULL DEFAULT '',   -- căn cứ pháp lý, nhập tay
  ghi_chu TEXT,
  ngay_tao TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  huy INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_dmq_key ON dinh_muc_quy_tac(key_danh_muc, hieu_luc_tu);
CREATE TABLE IF NOT EXISTS danh_sach_chon(   -- danh sách cố định để chọn (sửa được trong app)
  danh_sach TEXT NOT NULL,          -- loai_tai_san | loai_tai_san2 | nguon_goc
  gia_tri TEXT NOT NULL,
  PRIMARY KEY(danh_sach, gia_tri)
);
CREATE TABLE IF NOT EXISTS cau_hinh(          -- cấu hình đi theo CSDL (dùng chung khi lên mạng LAN)
  khoa TEXT PRIMARY KEY,
  gia_tri TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS nhap_file(        -- chống nhập trùng file (số liệu cộng dồn!)
  sha256 TEXT PRIMARY KEY,
  ten_file TEXT, thoi_diem TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  so_dong INTEGER
);
CREATE TABLE IF NOT EXISTS nhat_ky(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  thoi_diem TEXT NOT NULL DEFAULT (datetime('now','localtime')),
  hanh_dong TEXT NOT NULL,
  chi_tiet TEXT            -- không ghi nội dung số liệu
);
"""

TINH_TRANG_MAC_DINH = [
    ("Tốt", "TOT"), ("Trung bình", "TB"),
    ("Quá niên hạn", "QN_HH"), ("Hư hỏng", "QN_HH"),
]


NEW_COT = "gia_tri_kk_con_lai_don_vi"
SCHEMA = SCHEMA_MAU.replace("{TG_SUA}", TG_SUA)


CAN_CU_MAC_DINH = [("QUAN_SO", "Số người", "người"), ("SO_TRU_SO", "Số trụ sở làm việc", "trụ sở"),
                   ("SO_DON_VI", "Số đơn vị (mỗi đơn vị = 1)", "đơn vị")]


def _nang_cap(con):
    """Nâng cấp CSDL cũ: thêm cột còn thiếu (không mất dữ liệu)."""
    cot = {r[1] for r in con.execute("PRAGMA table_info(danh_muc)")}
    for c in ("don_vi_tinh", "hinh_thuc", "tinh_theo"):
        if c not in cot:
            con.execute(f"ALTER TABLE danh_muc ADD COLUMN {c} TEXT")
    cot = {r[1] for r in con.execute("PRAGMA table_info(ban_ghi)")}
    if "gia_tri_con_lai_don_vi" in cot and NEW_COT not in cot:      # bản 4b: đổi tên cho đúng nghĩa (KK nhập tay)
        con.execute("DROP TRIGGER IF EXISTS tg_bg_khong_sua")
        con.execute(f"ALTER TABLE ban_ghi RENAME COLUMN gia_tri_con_lai_don_vi TO {NEW_COT}")
        cot = {r[1] for r in con.execute("PRAGMA table_info(ban_ghi)")}
    for c, kieu in (("ten_tai_san", "TEXT"), (NEW_COT, "INTEGER"), ("thay_the_cho", "INTEGER"),
                    ("nhan_hieu", "TEXT"), ("hao_mon_luy_ke_don_vi", "INTEGER"), *[('bien_kiem_soat', 'TEXT'), ('so_cho_ngoi', 'INTEGER'), ('dung_tich_xi_lanh', 'INTEGER'), ('cap_cong_trinh', 'TEXT'), ('so_tang', 'INTEGER'), ('dien_tich_san', 'REAL'), ('dia_chi', 'TEXT'), ('dien_tich', 'REAL'), ('hinh_thuc', 'TEXT')]):
        if c not in cot:
            con.execute(f"ALTER TABLE ban_ghi ADD COLUMN {c} {kieu}")
    con.execute("DROP VIEW IF EXISTS v_dm_loai_tru")           # bản cũ có view loại nhà/đất khỏi báo cáo: đã bỏ
    con.execute("DROP TRIGGER IF EXISTS tg_bg_khong_sua")       # nâng bẫy lên bản đủ cột
    con.execute(TG_SUA)
    sql_qt = con.execute("SELECT sql FROM sqlite_master WHERE name='dinh_muc_quy_tac'").fetchone()
    if sql_qt and "theo_nhom" not in sql_qt[0]:                  # thêm kiểu quy tắc 'theo_nhom': dựng lại bảng, giữ nguyên dữ liệu
        con.execute("DROP INDEX IF EXISTS ix_dmq_key")
        con.execute("ALTER TABLE dinh_muc_quy_tac RENAME TO dmq_cu")
        con.execute(sql_qt[0].replace("'cong_thuc'))", "'cong_thuc','theo_nhom'))", 1))
        con.execute("INSERT INTO dinh_muc_quy_tac SELECT * FROM dmq_cu")
        con.execute("DROP TABLE dmq_cu")
        con.execute("CREATE INDEX IF NOT EXISTS ix_dmq_key ON dinh_muc_quy_tac(key_danh_muc, hieu_luc_tu)")
    con.execute("CREATE INDEX IF NOT EXISTS ix_bg_ten ON ban_ghi(ten_tai_san)")
    con.execute("CREATE INDEX IF NOT EXISTS ix_bg_ma ON ban_ghi(ma_tai_san)")
    con.execute("CREATE INDEX IF NOT EXISTS ix_bg_serial ON ban_ghi(so_serial_bks)")


def ket_noi(duong_dan=":memory:"):
    """Mở kết nối, bật WAL + khóa ngoại, tạo lược đồ nếu chưa có."""
    con = sqlite3.connect(duong_dan)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    if duong_dan != ":memory:":
        con.execute("PRAGMA journal_mode=WAL")
    con.executescript(SCHEMA)
    _nang_cap(con)
    con.executemany("INSERT OR IGNORE INTO can_cu(ma,ten,don_vi_tinh) VALUES(?,?,?)", CAN_CU_MAC_DINH)
    con.executemany("INSERT OR IGNORE INTO tinh_trang_map VALUES(?,?)",
                    TINH_TRANG_MAC_DINH)
    con.commit()
    from .danh_muc import chuan_hoa_thu_tu            # tự sửa CSDL cũ bị lệch thứ tự cây (con đứng trước cha)
    chuan_hoa_thu_tu(con, chi_khi_lech=True)
    return con
