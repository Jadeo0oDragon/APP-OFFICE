@echo off
rem ===== Đóng gói Quản lý theo dõi tài sản thành thư mục chạy được (không cần cài Python trên máy dùng) =====
rem Chạy file này trên máy đã cài Python + Internet (chỉ cần Internet lúc cài thư viện). Kết quả: dist\QuanLyTaiSan\
chcp 65001 >nul
cd /d "%~dp0"
echo [1/4] Cai thu vien (openpyxl, xlsxwriter, pyinstaller)...
python -m pip install -r requirements.txt pyinstaller || goto loi
echo [2/4] Dong goi...
python -m PyInstaller --noconfirm --clean --distpath dist --workpath build taisan.spec || goto loi
echo [3/4] Kiem tra noi dung goi (khong duoc co du lieu thu nghiem)...
python tools\kiem_tra_goi.py dist\QuanLyTaiSan || goto loi
echo [4/4] Tu kiem tra chay thu...
dist\QuanLyTaiSan\QuanLyTaiSan.exe --kiem-tra
timeout /t 3 >nul
type dist\QuanLyTaiSan\kiem_tra_goi.txt
echo.
echo HOAN TAT. Thu muc chay: %~dp0dist\QuanLyTaiSan  (chep nguyen thu muc nay sang may dung)
pause
exit /b 0
:loi
echo.
echo CO LOI - xem thong bao phia tren.
pause
exit /b 1
