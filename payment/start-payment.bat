@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "runtime=_private\venv\Scripts\python.exe"
if not exist "%runtime%" (
    python -m venv "_private\venv" || goto error
)
"%runtime%" -c "import flask, requests, waitress; from qrcode.image.svg import SvgPathFillImage" 2>nul
if errorlevel 1 (
    "%runtime%" -m pip install -r requirements.txt || goto error
)
set "mode="
if /i "%~1"=="setup" set "mode=setup"
if /i "%~2"=="--reader" set "mode=%mode% --reader"
if /i "%~1"=="--reader" set "mode=--reader"
if /i "%~1"=="test" (
    "%runtime%" -B -m unittest discover -s tests -v || goto error
    exit /b 0
)
"%runtime%" -B server.py %mode% || goto error
exit /b 0
:error
echo Startup failed. Check the message above.
pause
exit /b 1
