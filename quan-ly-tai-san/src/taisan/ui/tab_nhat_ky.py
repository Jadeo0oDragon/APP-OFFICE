# -*- coding: utf-8 -*-
"""Tab Nhật ký: các thao tác đã làm (không chứa nội dung số liệu)."""
from tkinter import ttk

from .chung import BangCuon


class TabNhatKy(ttk.Frame):
    def __init__(self, app, parent):
        super().__init__(parent, padding=8)
        self.app = app
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.bang = BangCuon(self, ["Thời điểm", "Hành động", "Chi tiết"], [160, 200, 500], chieu_cao=20, chon_cot="nhat_ky")
        self.bang.grid(row=0, column=0, sticky="nsew")
        ttk.Button(self, text="Làm mới", command=self.lam_moi).grid(row=1, column=0, sticky="w", pady=6)
        self.lam_moi()

    def lam_moi(self):
        self.bang.xoa()
        for r in self.app.con.execute("SELECT thoi_diem, hanh_dong, IFNULL(chi_tiet,'') FROM nhat_ky ORDER BY id DESC LIMIT 1000"):
            self.bang.them(tuple(r))
