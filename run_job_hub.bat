@echo off
setlocal
title Semi-Auto Job Hub - Local Server (127.0.0.1:8787)
cd /d "%~dp0"

netstat -ano | findstr ":8787 " | findstr "LISTENING" >nul 2>&1
if %errorlevel%==0 (
    echo [Job Hub] Server dang chay san tai http://127.0.0.1:8787 - Dang mo trinh duyet...
    start "" "http://127.0.0.1:8787"
    timeout /t 2 >nul
    exit /b 0
)

set "PY_EXE=C:\Users\ADMIN\AppData\Local\Programs\Python\Python313\python.exe"
if exist "%PY_EXE%" (
    echo [Job Hub] Dang khoi dong server & mo trinh duyet...
    "%PY_EXE%" -u bulk_mailer.py --port 8787 --open-browser
) else (
    where py >nul 2>&1
    if not errorlevel 1 (
        echo [Job Hub] Dang khoi dong server qua py launcher...
        py -u bulk_mailer.py --port 8787 --open-browser
    ) else (
        echo [Job Hub] Dang khoi dong server qua python...
        python -u bulk_mailer.py --port 8787 --open-browser
    )
)
if errorlevel 1 (
    echo.
    echo [Loi] Khong the khoi dong server. Nhan phim bat ky de dong...
    pause >nul
)
