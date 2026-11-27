@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
cd /d "%~dp0"

set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
title VORION - Windows Kurulum

echo.
echo ============================================
echo        VORION  Windows Kurulum
echo ============================================
echo.

if not exist "requirements.txt" (
    echo [HATA] requirements.txt bulunamadi!
    echo Lutfen once ZIP dosyasina sag tiklayip "Tumunu Ayikla" diyerek
    echo bir klasore cikartin, sonra setup.bat dosyasini calistirin.
    echo.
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
    echo [HATA] Bu bilgisayarda Python bulunamadi.
    echo.
    echo Cozum:
    echo   1. https://www.python.org/downloads/ adresinden Python 3.11 veya 3.12 indirin.
    echo   2. Kurulumda "Add python.exe to PATH" kutucugunu ISARETLEYIN.
    echo   3. Kurulum bitince setup.bat dosyasini tekrar calistirin.
    echo.
    pause
    exit /b 1
)

for /f "tokens=*" %%i in ('%PY_CMD% --version') do echo [OK] %%i bulundu.

if not exist "venv\Scripts\python.exe" (
    echo [*] Sanal ortam ^(venv^) olusturuluyor...
    %PY_CMD% -m venv venv
    if errorlevel 1 (
        echo [HATA] Sanal ortam olusturulamadi.
        pause
        exit /b 1
    )
)

call "venv\Scripts\activate.bat"

if not exist "config" mkdir "config"
if not exist "config\api_keys.json" (
    if exist "config\api_keys.example.json" (
        copy /Y "config\api_keys.example.json" "config\api_keys.json" >nul
        echo [OK] config\api_keys.json olusturuldu.
    )
)

echo [*] Gerekli kutuphaneler yukleniyor ^(ilk seferde 1-2 dakika surebilir^)...
python -m pip install --upgrade pip --progress-bar off >nul 2>&1
pip install -r requirements.txt --progress-bar off
if errorlevel 1 (
    echo.
    echo [UYARI] Bazi paketler kurulamadi.
    echo PyAudio hatasi aliyorsaniz Python 3.11 veya 3.12 kullandiginizdan emin olun.
    echo.
    pause
    exit /b 1
)
echo [OK] Tum Python kutuphaneleri basariyla kuruldu.

if exist "Fonts" (
    echo [*] Grift fontlari kontrol ediliyor...
    set "FONT_FAIL=0"
    for %%f in ("Fonts\*.ttf") do (
        copy /Y "%%f" "%WINDIR%\Fonts\" >nul 2>&1
        if errorlevel 1 set "FONT_FAIL=1"
    )
    if "!FONT_FAIL!"=="1" (
        echo [BILGI] Font kurulumu icin yonetici yetkisi gerekir ^(zorunlu degil, varsayilan font ile calisir^).
    ) else (
        echo [OK] Fontlar kuruldu.
    )
)

if exist "make_shortcut.py" (
    echo [*] Masaustu kisayolu olusturuluyor...
    python make_shortcut.py >nul 2>&1
    if not errorlevel 1 echo [OK] Masaustune VORION kisayolu eklendi.
)

echo.
echo ============================================
echo          KURULUM BASARIYLA TAMAMLANDI!
echo ============================================
echo.
set /p choice="VORION simdi baslatilsin mi? (e/h): "
if /i "%choice%"=="e" (
    start "" "venv\Scripts\pythonw.exe" main.py
)
