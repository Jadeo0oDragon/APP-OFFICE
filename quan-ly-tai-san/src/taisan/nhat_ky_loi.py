# -*- coding: utf-8 -*-
"""Ghi nhật ký lỗi kỹ thuật ra file loi_ung_dung.log (cạnh cau_hinh.json) để chẩn đoán khi ứng dụng gặp sự cố.
Chỉ ghi: thời điểm, phiên bản, TÊN loại lỗi, vị trí trong mã (file:dòng:hàm). KHÔNG ghi nội dung thông báo lỗi
(có thể chứa dữ liệu người dùng) và không ghi dữ liệu tài sản."""
import datetime as dt
import faulthandler
import os
import sys
import threading
import traceback

_DUONG_DAN = None
_TEP_FAULT = None
GIOI_HAN = 512 * 1024


def cai_dat(thu_muc):
    """Gọi 1 lần khi khởi động: bật ghi lỗi nghiêm trọng (kể cả sập ở mức C) và bắt lỗi chưa xử lý."""
    global _DUONG_DAN, _TEP_FAULT
    try:
        os.makedirs(thu_muc, exist_ok=True)
        _DUONG_DAN = os.path.join(thu_muc, "loi_ung_dung.log")
        if os.path.exists(_DUONG_DAN) and os.path.getsize(_DUONG_DAN) > GIOI_HAN:
            os.replace(_DUONG_DAN, _DUONG_DAN + ".cu")
        _TEP_FAULT = open(_DUONG_DAN, "a", encoding="utf-8")
        _TEP_FAULT.write(f"\n=== Khởi động {dt.datetime.now():%d/%m/%Y %H:%M:%S} ===\n")
        _TEP_FAULT.flush()
        faulthandler.enable(file=_TEP_FAULT, all_threads=True)      # ghi khi tiến trình sập đột ngột
    except Exception:                                               # noqa: BLE001  (không để việc ghi log làm hỏng ứng dụng)
        _DUONG_DAN = None
    sys.excepthook = lambda t, v, tb: ghi(v, tb, "chưa bắt (luồng chính)")
    threading.excepthook = lambda a: ghi(a.exc_value, a.exc_traceback, "chưa bắt (luồng phụ)")


def duong_dan():
    return _DUONG_DAN


def ghi(loi, tb=None, nguon=""):
    """Ghi tên loại lỗi + chuỗi vị trí. Không ghi str(loi)."""
    if not _DUONG_DAN:
        return
    try:
        tb = tb if tb is not None else getattr(loi, "__traceback__", None)
        vt = " <- ".join(f"{os.path.basename(f.filename)}:{f.lineno}:{f.name}" for f in reversed(traceback.extract_tb(tb)[-8:]))
        with open(_DUONG_DAN, "a", encoding="utf-8") as f:
            f.write(f"{dt.datetime.now():%H:%M:%S} [{nguon}] {type(loi).__name__} tại {vt}\n")
    except Exception:                                               # noqa: BLE001
        pass
