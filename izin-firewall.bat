@echo off
REM Menambahkan aturan firewall supaya HP bisa membuka dashboard.
REM HARUS dijalankan sebagai Administrator (klik kanan > Run as administrator).
net session >nul 2>&1
if errorlevel 1 (
  echo [!] Jalankan file ini sebagai Administrator.
  echo     Klik kanan ^> Run as administrator
  pause
  exit /b 1
)
echo Menambahkan aturan firewall untuk port 8765...
netsh advfirewall firewall delete rule name="Laptop Monitor Dashboard" >nul 2>&1
netsh advfirewall firewall add rule name="Laptop Monitor Dashboard" dir=in action=allow protocol=TCP localport=8765 profile=private,domain
netsh advfirewall firewall add rule name="LibreHardwareMonitor Web" dir=in action=allow protocol=TCP localport=8085 profile=private,domain
echo.
echo Selesai. Kalau jaringan WiFi di rumah berstatus "Public",
echo jalankan juga file izin-network-private.bat (opsional, lebih aman).
pause
