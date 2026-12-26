@echo off
REM ============================================================
REM  TOMBOL CEK STATUS - Monitor Suhu Laptop
REM  Dobel-klik untuk melihat: dashboard jalan/mati, pembaca suhu
REM  jalan/mati, dan apakah alamat web sedang melayani.
REM ============================================================
title CEK STATUS Monitor Laptop
cd /d "C:\Ouput Shiro\Monitoring\Project"

if not exist "stop.py" (
  echo.
  echo  [!] Tidak menemukan folder project.
  echo      Cek apakah ada di C:\Ouput Shiro\Monitoring\Project
  echo.
  pause
  exit /b 1
)

echo.
".venv\Scripts\python.exe" stop.py --status
echo.
echo  ------------------------------------------------------------
echo   Jalan   : dobel-klik "1. NYALAKAN Monitor Laptop"
echo   Matikan : tombol "Matikan" di dashboard web (dari HP),
echo             atau stop-monitor.bat di folder project
echo  ------------------------------------------------------------
echo.
echo  Tekan tombol apa saja untuk menutup.
pause >nul
