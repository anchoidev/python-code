@echo off
chcp 65001 >nul
echo ========================================
echo BUILD EXE FILE FOR CLOUDFLARE TOOL
echo ========================================
echo.

REM Kiểm tra Python đã cài đặt chưa
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python chưa được cài đặt!
    echo    Vui lòng cài đặt Python từ https://www.python.org/
    pause
    exit /b 1
)

echo ✅ Python đã được cài đặt
echo.

REM Cài đặt dependencies
echo 📦 Đang cài đặt dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ❌ Lỗi khi cài đặt dependencies!
    pause
    exit /b 1
)

echo.
echo 📦 Đang cài đặt PyInstaller...
pip install pyinstaller
if errorlevel 1 (
    echo ❌ Lỗi khi cài đặt PyInstaller!
    pause
    exit /b 1
)

echo.
echo 🔨 Đang build file EXE...
echo.

REM Build EXE với PyInstaller
pyinstaller --onefile --console --name "CloudflareDomainTool" --icon=NONE add_cf.py

if errorlevel 1 (
    echo ❌ Lỗi khi build EXE!
    pause
    exit /b 1
)

echo.
echo ========================================
echo ✅ BUILD THÀNH CÔNG!
echo ========================================
echo.
echo 📁 File EXE được tạo tại: dist\CloudflareDomainTool.exe
echo.
echo 💡 Bạn có thể copy file này sang bất kỳ PC Windows nào để chạy
echo    (không cần cài đặt Python)
echo.
pause

