@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"

if not exist "venv\Scripts\pythonw.exe" (
    echo [*] Ilk calistirma algilandi, kurulum baslatiliyor...
    if exist "setup.bat" (
        call setup.bat
        exit /b
    ) else (
        start "" pythonw main.py
        exit /b
    )
)

start "" "venv\Scripts\pythonw.exe" main.py
