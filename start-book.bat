@echo off
setlocal
set "service=%~dp0Privacy Payment System"
if exist "%~dp0_private\payment-location.txt" set /p "service="<"%~dp0_private\payment-location.txt"
if not exist "%service%\start-payment.bat" (
    echo Payment service missing. Check _private\payment-location.txt.
    pause
    exit /b 1
)
if /i "%~1"=="setup" (
    call "%service%\start-payment.bat" setup --reader
) else (
    call "%service%\start-payment.bat" --reader
)
