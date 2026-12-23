@echo off
REM ============================================================
REM  Laptop Monitor - launcher
REM  Menyalakan LibreHardwareMonitor (sumber suhu) + server web.
REM  Tutup jendela ini untuk mematikan monitoring.
REM ============================================================
setlocal enabledelayedexpansion
cd /d "%~dp0"

set LHM=%~dp0LibreHardwareMonitor\LibreHardwareMonitor.exe
set PY=%~dp0.venv\Scripts\python.exe

if not exist "%PY%" (
  echo [!] python venv tidak ditemukan di .venv
  echo     Buat dulu:  python -m venv .venv  ^&^&  .venv\Scripts\python -m pip install psutil
  pause
  exit /b 1
)

echo [1/3] Menyalakan LibreHardwareMonitor...
tasklist /FI "IMAGENAME eq LibreHardwareMonitor.exe" | find /I "LibreHardwareMonitor.exe" >nul
if errorlevel 1 (
  start "" "%LHM%"
  echo       menunggu driver sensor siap...
  timeout /t 10 /nobreak >nul
) else (
  echo       sudah jalan.
)

echo [2/3] Menunggu web server LHM (port 8085)...
set READY=0
for /l %%i in (1,1,20) do (
  if !READY!==0 (
    powershell -NoProfile -Command "try{(New-Object Net.Sockets.TcpClient).Connect('127.0.0.1',8085);exit 0}catch{exit 1}" >nul 2>&1
    if !errorlevel! equ 0 (set READY=1) else (timeout /t 1 /nobreak >nul)
  )
)
if "!READY!"=="0" echo       [!] port 8085 belum terbuka - dashboard akan coba lagi otomatis.

REM Cek & jalankan RivaTuner Statistics Server (RTSS) untuk pelacakan FPS
set RTSS_EXE=C:\Tools\MSI Afterbunner\RivaTuner Statistics Server\RTSS.exe
if exist "%RTSS_EXE%" (
  tasklist /FI "IMAGENAME eq RTSS.exe" 2>nul | find /I "RTSS.exe" >nul
  if errorlevel 1 (
    echo [*] Menyalakan RTSS untuk pemantauan FPS game...
    start "" "%RTSS_EXE%"
  )
)

echo [3/3] Menyalakan dashboard...
echo.
echo   ============================================================
echo    Buka di HP (harus WiFi yang sama) - lihat baris "Dari HP"
echo    Tutup jendela ini / Ctrl+C untuk berhenti
echo   ============================================================
echo.
"%PY%" server.py
pause
