@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PORT=8749"
set "SHARED="
set "RENDER="
set "DATA_DIR="
node server.js --open
if errorlevel 1 pause
