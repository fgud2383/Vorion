@echo off
chcp 65001 >nul
cd /d "%~dp0"
title VORION - Setup Olusturucu

echo.
echo ================================================
echo   VORION-1.0.0-Windows-Setup.exe Olusturuluyor
echo ================================================
echo.

if not exist "..\dist\VORION\VORION.exe" (
    echo [HATA] ..\dist\VORION\VORION.exe bulunamadi!
    echo Once ana klasordeki build_windows.bat dosyasini calistirin.
    pause
    exit /b 1
)

set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"

if "%ISCC%"=="" (
    echo [HATA] Inno Setup 6 kurulu degil!
    echo Indirmek icin: https://jrsoftware.org/isdl.php
    echo Kurduktan sonra bu dosyayi tekrar calistirin.
    pause
    exit /b 1
)

"%ISCC%" "vorion_installer.iss"
if errorlevel 1 (
    echo [HATA] Setup olusturulurken hata cikti.
    pause
    exit /b 1
)

echo.
echo ================================================
echo   HAZIR: installer\Output\VORION-1.0.0-Windows-Setup.exe
echo ================================================
echo.
pause
