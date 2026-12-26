@echo off
REM ============================================================
REM  TOMBOL NYALAKAN - Monitor Suhu Laptop
REM  Dobel-klik file ini untuk menyalakan dashboard + sumber suhu.
REM  Setelah jendela gelap terbuka dan menampilkan alamat "Dari HP",
REM  buka alamat itu di HP. BIARKAN jendela ini tetap terbuka.
REM ============================================================
title MONITOR SUHU LAPTOP - jangan ditutup
cd /d "C:\Ouput Shiro\Monitoring\Project"

if not exist "run-monitor.bat" (
  echo [!] Tidak menemukan folder project.
  echo     Cek folder C:\Ouput Shiro\Monitoring\Project
  echo.
  pause
  exit /b 1
)

call "run-monitor.bat"
