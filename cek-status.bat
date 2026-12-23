@echo off
REM Pintasan cepat: tampilkan apa saja yang sedang jalan.
setlocal
cd /d "%~dp0"
"%~dp0.venv\Scripts\python.exe" "%~dp0stop.py" --status
echo.
pause
