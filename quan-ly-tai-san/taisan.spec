# -*- mode: python ; coding: utf-8 -*-
# PyInstaller: gói thư mục (--onedir) cho ứng dụng Quản lý theo dõi tài sản.
# CHỈ đóng gói: mã nguồn trong src/taisan. KHÔNG đóng gói: data_dummy, templates, tests, tools, docs, *.db, cau_hinh.json.
from pathlib import Path
RAIZ = Path(SPECPATH)

a = Analysis(
    [str(RAIZ / "chay_ung_dung.py")],
    pathex=[str(RAIZ / "src")],
    datas=[],                                   # không kèm tài nguyên ngoài
    hiddenimports=["taisan.ui.app", "taisan.sao_luu"],
    excludes=["pytest", "numpy", "pandas", "matplotlib", "scipy", "PIL", "IPython", "setuptools", "pip", "wheel",
              "requests", "urllib3", "certifi", "ssl", "_ssl", "http", "xmlrpc", "ftplib", "smtplib", "telnetlib", "imaplib", "poplib",
              "tkinter.test", "test", "lib2to3", "pydoc_data"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="QuanLyTaiSan", console=False, debug=False, strip=False, upx=False)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="QuanLyTaiSan")
