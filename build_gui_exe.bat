@echo off
chcp 65001 >nul
setlocal

echo ========================================
echo BUILD GUI EXE (CloudflareApp)
echo ========================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python chưa được cài đặt!
    pause
    exit /b 1
)

echo 📦 Cài dependencies...
pip install -r requirements.txt >nul
if errorlevel 1 (
    echo ❌ Lỗi khi cài dependencies!
    pause
    exit /b 1
)

echo 📦 Cài PyInstaller...
pip install pyinstaller >nul
if errorlevel 1 (
    echo ❌ Lỗi khi cài PyInstaller!
    pause
    exit /b 1
)

echo.
echo 🔨 Đang build GUI EXE...
python -m PyInstaller --onefile --noconsole --clean --noconfirm --name "CloudflareApp" cf_app.py
if errorlevel 1 (
    echo ❌ Build thất bại!
    pause
    exit /b 1
)

echo.
echo ✅ BUILD THÀNH CÔNG!
echo 📁 File EXE: dist\CloudflareApp.exe
echo.
pause


