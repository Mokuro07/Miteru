@echo off
REM ============================================================
REM  Mematikan Laptop Monitor
REM
REM  Mematikan dua hal sekaligus:
REM    1. dashboard web + pembaca sensor (server.py)
REM    2. LibreHardwareMonitor (sumber suhu)
REM
REM  Tanpa argumen = keduanya dimatikan.
REM  Ketik "stop-monitor.bat webserver" kalau hanya ingin mematikan
REM  dashboard tapi LibreHardwareMonitor tetap jalan.
REM ============================================================
setlocal enabledelayedexpansion
cd /d "%~dp0"

set MODE=%~1
if "%MODE%"=="" set MODE=all

echo === Mematikan Laptop Monitor ===
echo.

REM ---------- 1. Dashboard + pembaca sensor ----------
set KILLED_PY=0
for /f "usebackq tokens=*" %%P in (`powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*server.py*' -or $_.CommandLine -like '*Monitoring\Project*' } | Select-Object -ExpandProperty ProcessId"`) do (
  echo   menghentikan dashboard (PID %%P) ...
  taskkill /PID %%P /T /F >nul 2>&1
  set KILLED_PY=1
)
if "!KILLED_PY!"=="0" echo   dashboard memang tidak sedang jalan.

REM ---------- 2. LibreHardwareMonitor ----------
if /I "%MODE%"=="all" (
  tasklist /FI "IMAGENAME eq LibreHardwareMonitor.exe" 2>nul | find /I "LibreHardwareMonitor.exe" >nul
  if !errorlevel! equ 0 (
    echo   menghentikan LibreHardwareMonitor ...
    REM LibreHardwareMonitor butuh hak admin untuk memuat driver-nya, jadi
    REM prosesnya juga hanya bisa dihentikan oleh admin. Satu prompt UAC.
    powershell -NoProfile -Command "Start-Process -Verb RunAs -FilePath 'cmd.exe' -ArgumentList '/c','taskkill /IM LibreHardwareMonitor.exe /F' -WindowStyle Hidden -Wait" >nul 2>&1
    timeout /t 2 /nobreak >nul
    tasklist /FI "IMAGENAME eq LibreHardwareMonitor.exe" 2>nul | find /I "LibreHardwareMonitor.exe" >nul
    if !errorlevel! equ 0 (
      echo   [!] gagal dihentikan. Jalankan skrip ini sebagai Administrator.
    ) else (
      echo   LibreHardwareMonitor berhenti.
    )
  ) else (
    echo   LibreHardwareMonitor memang tidak sedang jalan.
  )
) else (
  echo   LibreHardwareMonitor dibiarkan jalan (mode %MODE%).
)

REM ---------- 3. pastikan port bebas ----------
echo.
echo Memeriksa port 8765 ...
netstat -ano | findstr ":8765" | findstr "LISTENING" >nul
if !errorlevel! equ 0 (
  echo   [!] masih ada yang memakai port 8765.
) else (
  echo   port 8765 bebas.
)

echo.
echo Selesai. Monitoring sudah dimatikan.
echo Catatan: data histori tetap tersimpan di folder logs\.
timeout /t 6 /nobreak >nul
