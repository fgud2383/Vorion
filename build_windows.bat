@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
title VORION - Windows Build ve Setup

echo.
echo ==============================================
echo   VORION.exe ve Windows Setup Olusturuluyor
echo ==============================================
echo.

if not exist "requirements.txt" (
    echo [HATA] requirements.txt bulunamadi! Once ZIP dosyasini klasore cikartin.
    pause
    exit /b 1
)

set "PY_CMD="
where python >nul 2>&1
if not errorlevel 1 (
    set "PY_CMD=python"
) else (
    where py >nul 2>&1
    if not errorlevel 1 set "PY_CMD=py -3"
)

if "%PY_CMD%"=="" (
    echo [HATA] Python bulunamadi. Python 3.11 veya 3.12 kurun.
    pause
    exit /b 1
)

if not exist "venv\Scripts\python.exe" (
    echo [1/5] Sanal ortam olusturuluyor...
    %PY_CMD% -m venv venv
)

call "venv\Scripts\activate.bat"

echo [2/5] Kutuphaneler ve PyInstaller yukleniyor...
python -m pip install --upgrade pip --progress-bar off >nul 2>&1
pip install -r requirements.txt pyinstaller --progress-bar off
if errorlevel 1 (
    echo [UYARI] Paket kurulumunda hata olustu.
    pause
    exit /b 1
)

echo [3/5] Ikon kontrol ediliyor...
if exist "make_windows_icon.py" python make_windows_icon.py >nul 2>&1

echo [4/5] VORION.exe derleniyor ^(2-3 dakika surebilir^)...
pyinstaller --noconfirm --clean vorion.spec

if not exist "dist\VORION\VORION.exe" (
    echo [HATA] dist\VORION\VORION.exe olusturulamadi!
    pause
    exit /b 1
)

echo [OK] dist\VORION\VORION.exe olusturuldu.
echo.
echo [5/5] Inno Setup 6 kontrol ediliyor...

set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"

if not "%ISCC%"=="" (
    if exist "installer\vorion_installer.iss" (
        echo [*] Inno Setup bulundu, tek-tik kurulum dosyasi uretiliyor...
        "%ISCC%" "installer\vorion_installer.iss"
        if not errorlevel 1 (
            echo.
            echo ==============================================
            echo   TAMAMLANDI!
            echo   Setup: installer\Output\VORION-1.0.0-Windows-Setup.exe
            echo ==============================================
            echo.
            pause
            exit /b 0
        )
    )
)

echo.
echo [BILGI] dist\VORION.exe hazir!
echo Tek-tik Setup.exe uretmek icin Inno Setup 6 kurup ^(https://jrsoftware.org/isdl.php^)
echo installer\build_installer.bat dosyasina cift tiklayabilirsiniz.
echo.
pause
