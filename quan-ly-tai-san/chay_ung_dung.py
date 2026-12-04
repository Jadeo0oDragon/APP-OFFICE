# -*- coding: utf-8 -*-
"""Chạy ứng dụng: python chay_ung_dung.py [đường_dẫn_file_csdl.db]"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
from taisan.ui.app import main  # noqa: E402

main()
