@echo off
REM Opsional: ubah jaringan WiFi yang sedang dipakai menjadi "Private"
REM supaya Windows memperbolehkan akses dari perangkat di rumah (HP).
REM HARUS dijalankan sebagai Administrator.
net session >nul 2>&1
if errorlevel 1 (
  echo [!] Jalankan sebagai Administrator.
  pause
  exit /b 1
)
for /f "tokens=1 delims=:" %%A in ('netsh wlan show interfaces ^| findstr /R /C:"^ *Name"') do set WIFI=%%A
echo Mengubah profil jaringan menjadi Private...
powershell -NoProfile -Command "Get-NetConnectionProfile | Set-NetConnectionProfile -NetworkCategory Private"
echo.
echo Selesai. Cek dengan:  Get-NetConnectionProfile
pause
