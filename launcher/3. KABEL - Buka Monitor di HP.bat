@echo off
REM ============================================================
REM  TOMBOL KABEL - buka Monitor Suhu di HP lewat USB
REM  Dobel-klik file ini setelah HP dicolok pakai kabel USB.
REM ============================================================
title KABEL - Buka Monitor di HP
cd /d "C:\Ouput Shiro\Monitoring\Project"
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Ouput Shiro\Monitoring\Project\kabel-adb.ps1"
echo.
pause
