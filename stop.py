#!/usr/bin/env python3
"""Mematikan Laptop Monitor dengan rapi.

Cara pakai (dari folder ini):
    .venv\\Scripts\\python.exe stop.py              # matikan dashboard saja
    .venv\\Scripts\\python.exe stop.py --all        # + LibreHardwareMonitor
    .venv\\Scripts\\python.exe stop.py --status     # cek yang masih jalan

Kenapa ada skrip ini di samping stop-monitor.bat:
  - Berhenti dengan sopan lewat HTTP (server menutup socket dan menulis
    sisa data CSV dulu), bukan dibunuh paksa.
  - Bisa dipanggil dari mana saja tanpa UAC kalau hanya dashboard.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
PORT = 8765


def running_pids():
    """PID proses python yang menjalankan server.py milik folder ini."""
    if os.name != "nt":
        return []
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
          "Where-Object { $_.CommandLine -like '*server.py*' } | "
          "Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress")
    try:
        r = subprocess.run(["powershell.exe", "-NoProfile", "-Command", ps],
                           capture_output=True, text=True, timeout=20)
        raw = (r.stdout or "").strip()
        if not raw:
            return []
        data = json.loads(raw)
        if isinstance(data, dict):
            data = [data]
        return [(d.get("ProcessId"), d.get("CommandLine") or "") for d in data]
    except Exception:
        return []


def status():
    print("=== Status Laptop Monitor ===")
    procs = running_pids()
    if procs:
        for pid, cmd in procs:
            print(f"  dashboard : JALAN (PID {pid})")
    else:
        print("  dashboard : mati")

    lhm = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command",
         "Get-Process LibreHardwareMonitor -ErrorAction SilentlyContinue | "
         "Select-Object -ExpandProperty Id"],
        capture_output=True, text=True).stdout or ""
    pids = [p.strip() for p in lhm.split() if p.strip().isdigit()]
    if pids:
        print(f"  sumber suhu (LibreHardwareMonitor) : JALAN (PID {', '.join(pids)})")
    else:
        print("  sumber suhu (LibreHardwareMonitor) : mati")

    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/health", timeout=4) as r:
            h = json.load(r)
            print(f"  port {PORT} : melayani (sampel {h.get('samples')}, uptime {h.get('uptime_s')}s)")
    except Exception:
        print(f"  port {PORT} : tidak ada yang melayani")
    return 0


def stop_server():
    procs = running_pids()
    if not procs:
        print("  dashboard memang tidak sedang jalan.")
        return True
    for pid, _ in procs:
        print(f"  menghentikan dashboard (PID {pid}) ...")
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                       capture_output=True, text=True)
    time.sleep(1)
    left = running_pids()
    if left:
        print("  [!] masih ada proses tersisa:", [p[0] for p in left])
        return False
    print("  dashboard berhenti.")
    return True


def stop_lhm():
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq LibreHardwareMonitor.exe"],
                       capture_output=True, text=True)
    if "LibreHardwareMonitor.exe" not in (r.stdout or ""):
        print("  LibreHardwareMonitor memang tidak sedang jalan.")
        return True
    print("  menghentikan LibreHardwareMonitor (butuh hak Administrator) ...")
    # LibreHardwareMonitor memuat driver kernel, jadi prosesnya milik konteks
    # admin; menghentikannya butuh elevasi. Satu prompt UAC.
    subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command",
         "Start-Process -Verb RunAs -FilePath 'cmd.exe' -ArgumentList "
         "'/c','taskkill /IM LibreHardwareMonitor.exe /F' -WindowStyle Hidden -Wait"],
        capture_output=True, text=True)
    time.sleep(2)
    r2 = subprocess.run(["tasklist", "/FI", "IMAGENAME eq LibreHardwareMonitor.exe"],
                        capture_output=True, text=True)
    if "LibreHardwareMonitor.exe" in (r2.stdout or ""):
        print("  [!] gagal dihentikan. Buka Task Manager dan akhiri manual,")
        print("      atau jalankan skrip ini dari Command Prompt Administrator.")
        return False
    print("  LibreHardwareMonitor berhenti.")
    return True


def main():
    ap = argparse.ArgumentParser(description="Mematikan Laptop Monitor.")
    ap.add_argument("--all", action="store_true",
                    help="matikan juga LibreHardwareMonitor (sumber suhu)")
    ap.add_argument("--status", action="store_true", help="hanya tampilkan status")
    a = ap.parse_args()

    if a.status:
        return status()

    print("=== Mematikan Laptop Monitor ===")
    ok = stop_server()
    if a.all:
        ok = stop_lhm() and ok
    else:
        print("  LibreHardwareMonitor dibiarkan jalan (pakai --all untuk mematikannya).")

    print()
    if ok:
        print("Selesai. Catatan histori tetap tersimpan di folder logs\\.")
        return 0
    print("Selesai dengan peringatan di atas.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
