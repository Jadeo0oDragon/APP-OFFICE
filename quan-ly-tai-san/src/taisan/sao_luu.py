# -*- coding: utf-8 -*-
"""Kiểm tra và khôi phục cơ sở dữ liệu từ bản sao lưu. Không phụ thuộc giao diện."""
import datetime as dt
import os
import sqlite3

BANG_BAT_BUOC = ("ban_ghi", "don_vi", "danh_muc", "nhat_ky")


class LoiSaoLuu(Exception):
    pass


def kiem_tra_file_sao_luu(duong_dan):
    """Mở file ở chế độ chỉ-đọc, kiểm tra là CSDL SQLite nguyên vẹn của ứng dụng. Trả về số bản ghi hiệu lực."""
    if not os.path.isfile(duong_dan):
        raise LoiSaoLuu("Không tìm thấy file sao lưu.")
    try:
        uri = "file:" + duong_dan.replace("\\", "/").replace("?", "%3f").replace("#", "%23") + "?mode=ro"
        c = sqlite3.connect(uri, uri=True)
        try:
            if c.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise LoiSaoLuu("File sao lưu bị hỏng (kiểm tra toàn vẹn không đạt).")
            co = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            thieu = [b for b in BANG_BAT_BUOC if b not in co]
            if thieu:
                raise LoiSaoLuu("File này không phải bản sao lưu của ứng dụng (thiếu bảng: " + ", ".join(thieu) + ").")
            return c.execute("SELECT COUNT(*) FROM ban_ghi WHERE huy=0").fetchone()[0]
        finally:
            c.close()
    except sqlite3.DatabaseError as e:
        raise LoiSaoLuu(f"Không đọc được file sao lưu: {e}") from e


def khoi_phuc(con, file_sao_luu, thu_muc_an_toan):
    """Ghi đè dữ liệu của kết nối `con` bằng nội dung file sao lưu.
    Trước đó tự chép CSDL hiện tại sang thu_muc_an_toan (truoc_khoi_phuc_<thời điểm>.db) để quay lại được.
    Trả về đường dẫn bản chép an toàn. Sau khi gọi, mở lại CSDL bằng ket_noi() để nâng cấp lược đồ nếu bản sao lưu cũ."""
    kiem_tra_file_sao_luu(file_sao_luu)
    os.makedirs(thu_muc_an_toan, exist_ok=True)
    an_toan = os.path.join(thu_muc_an_toan, f"truoc_khoi_phuc_{dt.datetime.now():%Y%m%d_%H%M%S}.db")
    con.commit()
    dich = sqlite3.connect(an_toan)
    try:
        con.backup(dich)
    finally:
        dich.close()
    nguon = sqlite3.connect(file_sao_luu)
    try:
        nguon.backup(con)
    finally:
        nguon.close()
    return an_toan
