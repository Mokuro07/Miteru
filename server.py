#!/usr/bin/env python3
"""
Laptop Monitor - server monitoring suhu & kesehatan laptop untuk dibuka dari HP.

Sumber data:
  1. LibreHardwareMonitor (WAJIB jalan) -> http://127.0.0.1:8085/data.json
     Memberi: suhu CPU per-core, GPU, NVMe, DIMM/RAM, daya, clock, baterai.
  2. psutil sebagai pelengkap & cadangan (beban CPU, proses terberat, disk, jaringan).

Jalankan:  python server.py            (dari folder ini, pakai .venv)
Buka dari HP: http://<IP-laptop>:8765
"""

import csv
import ctypes
import html
import json
import os
import re
import secrets
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:
    import winreg
except ImportError:          # non-Windows: RTSS dianggap tidak terpasang
    winreg = None

if os.name == "nt":
    k32 = ctypes.windll.kernel32
    k32.OpenFileMappingW.restype = ctypes.c_void_p
    k32.OpenFileMappingW.argtypes = [ctypes.c_uint, ctypes.c_bool, ctypes.c_wchar_p]
    k32.MapViewOfFile.restype = ctypes.c_void_p
    k32.MapViewOfFile.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_size_t]
    k32.UnmapViewOfFile.restype = ctypes.c_bool
    k32.UnmapViewOfFile.argtypes = [ctypes.c_void_p]
    k32.CloseHandle.restype = ctypes.c_bool
    k32.CloseHandle.argtypes = [ctypes.c_void_p]

try:
    import psutil
except ImportError:
    psutil = None

BASE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE, "config.json")
LOG_DIR = os.path.join(BASE, "logs")

DEFAULT_CONFIG = {
    "port": 8765,
    "bind": "0.0.0.0",
    "lhm_url": "http://127.0.0.1:8085/data.json",
    "poll_seconds": 1,
    "history_minutes": 60,
    "csv_log": True,
    "csv_interval_seconds": 15,
    "history_log": True,            # simpan riwayat ke logs/history-YYYYMMDD.jsonl
    "stream_heartbeat_seconds": 15, # heartbeat SSE saat tidak ada sampel baru
    # Batas bersumber (bukan angka karangan). Lihat "sumber" tiap entri.
    "bands": {
        "cpu":  {"optimal": 60, "warm": 80, "hot": 90, "critical": 100, "unit": "°C",
                 "sumber": "Intel ARK: TjMax 100 °C"},
        "gpu":  {"optimal": 75, "warm": 83, "hot": 87, "critical": 90, "unit": "°C",
                 "sumber": "nvidia-smi: target throttle 87 °C"},
        "nvme": {"optimal": 60, "warm": 70, "hot": 80, "critical": 85, "unit": "°C",
                 "sumber": "SMART drive: warning 85 °C / critical 87 °C"},
        "ram":  {"optimal": 45, "warm": 50, "hot": 55, "critical": 85, "unit": "°C",
                 "sumber": "sensor modul alarm 55 °C; JEDEC refresh 2x pada 85 °C"},
        "cpu_load": {"optimal": 60, "warm": 85, "hot": 95, "critical": 100, "unit": "%",
                     "sumber": "beban kerja, bukan suhu"},
        "battery": {"optimal": 50, "warm": 40, "hot": 20, "critical": 10, "unit": "%",
                    "sumber": "level baterai, arah terbalik"},
    },
    "top_processes": 5,
    # Izinkan tombol "Matikan" di dashboard web (dibuka dari HP) untuk
    # mematikan sistem. Setel false kalau tidak ingin fitur ini.
    "allow_shutdown": True,
}

BAND_ORDER = ["optimal", "warm", "hot", "critical"]


def load_config():
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, encoding="utf-8") as fh:
                user = json.load(fh)
            for k, v in user.items():
                if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                    cfg[k].update(v)
                else:
                    cfg[k] = v
        except Exception as exc:  # config rusak -> pakai default
            print(f"[config] gagal baca {CONFIG_PATH}: {exc} (pakai default)")
    else:
        try:
            with open(CONFIG_PATH, "w", encoding="utf-8") as fh:
                json.dump(cfg, fh, indent=2)
        except Exception:
            pass
    return cfg


CFG = load_config()
MAX_SAMPLES = int(CFG["history_minutes"] * 60 / max(1, CFG["poll_seconds"]))

# Token acak sekali per proses. Dashboard web memakainya untuk memanggil
# /api/shutdown. Tanpa ini, halaman web lain yang kamu buka bisa diam-diam
# mematikan monitoring (serangan CSRF), karena server ini tanpa password.
CONTROL_TOKEN = secrets.token_urlsafe(24)
SHUTDOWN_STATE = {"requested": False, "at": None, "restart": False}

NUM_RE = re.compile(r"(-?\d+(?:[.,]\d+)?)")
STATE_LOCK = threading.Lock()
NET_STATE = {}          # sampel sebelumnya untuk hitung kecepatan jaringan
PROC_CACHE = {}         # pid -> psutil.Process (agar cpu_percent punya pembanding)
NV_CACHE = {"at": 0.0, "static": None}   # batas/throttle GPU yang nyaris statis
# Daftar proses terberat: query tiap proses itu mahal (~0,4 detik untuk 300
# proses) dan angkanya tidak perlu secepat suhu. Di-cache, lalu dihitung ulang
# tiap TOP_REFRESH_S detik supaya suhu tetap bisa diperbarui tiap 1 detik.
TOP_CACHE = {"at": 0.0, "list": [], "count": None}
TOP_REFRESH_S = 30.0
STATE = {
    "latest": None,          # snapshot terakhir (dict)
    "history": deque(maxlen=MAX_SAMPLES),
    "lhm_ok": False,
    "lhm_error": None,
    "lhm_last_ok_ts": 0.0,   # epoch saat LHM terakhir sukses (buat lhm_age_s)
    "started": time.time(),
    "count": 0,
}
STALE_MAX_S = 15             # nilai LHM terakhir ditahan maks segini saat LHM gagal

# Bus sampel untuk SSE: sampler menaikkan seq lalu notify_all(); handler SSE
# menunggu di Condition ini (di luar STATE_LOCK supaya dua lock tidak saling kunci).
SAMPLE_COND = threading.Condition()
SAMPLE_SEQ = {"n": 0}
HISTORY_WARNED = {"write": False, "load": False}


# --------------------------------------------------------------------------
# Pembacaan LibreHardwareMonitor
# --------------------------------------------------------------------------
def fetch_lhm(url, timeout=2):
    """Ambil data.json dari LHM. Mengembalikan (objek json, None) atau (None, pesan_error)."""
    try:
        req = urllib.request.Request(url, headers={"Cache-Control": "no-cache"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
        if not raw:
            return None, "LHM membalas kosong (web server belum aktif?)"
        return json.loads(raw.decode("utf-8", "replace")), None
    except urllib.error.URLError as exc:
        return None, f"tidak bisa menghubungi LHM: {exc.reason}"
    except Exception as exc:
        return None, f"gagal baca LHM: {exc}"


UNIT_RE = re.compile(
    r"(°C|%|RPM|MHz|GHz|KB/s|MB/s|GB/s|mWh|mAh|ns|W|V|A|Ah|GB|MB|KB)\s*$"
)


def _num(text):
    if not text:
        return None
    m = NUM_RE.search(str(text).replace(",", "."))
    if not m:
        return None
    try:
        return float(m.group(1))
    except ValueError:
        return None


def _fnum(text):
    """Angka dari keluaran nvidia-smi. Nilai datang dengan satuan ("87 C"),
    '[N/A]', atau angka negatif yang berarti "tidak berlaku" - semua harus
    ditangani, kalau tidak batas suhu GPU gagal terbaca."""
    if text is None:
        return None
    t = str(text).strip()
    if not t or "N/A" in t.upper():
        return None
    m = re.search(r"-?\d+(?:\.\d+)?", t)
    if not m:
        return None
    try:
        return float(m.group(0))
    except ValueError:
        return None


def flatten(node, hardware=None, group=None, out=None):
    """Ubah pohon data.json LHM menjadi daftar sensor datar.

    Mengambil Value, Min, dan Max sekaligus (LHM sudah menghitung min/max
    sejak ia dijalankan, jadi kita tidak perlu menghitung sendiri).
    """
    if out is None:
        out = []
    hw = node.get("HardwareId") or hardware
    text = (node.get("Text") or "").strip()
    raw = (node.get("Value") or "").strip()
    children = node.get("Children") or []

    if raw:
        m = UNIT_RE.search(raw)
        out.append({
            "id": node.get("id"),
            "hardware": hw,
            "group": group,
            "name": text,
            "raw": raw,
            "num": _num(raw),
            "unit": m.group(1) if m else "",
            "min": _num(node.get("Min")),
            "max": _num(node.get("Max")),
        })
        group = None  # anak-anak sebuah leaf tidak ada; aman

    for child in children:
        flatten(child, hw, text if not raw else group, out)
    return out


def pick(sensors, hardware_re, group, name_re, unit=None):
    """Cari satu sensor berdasarkan pola hardware/group/nama.

    `unit` WAJIB diisi untuk sensor suhu: tanpa itu, nama seperti "CPU Package"
    bisa cocok dengan sensor daya (W) karena urutan pohon data.json menaruh
    grup Powers sebelum Temperatures. Itu penyebab bug suhu CPU 8-10 °C.
    """
    hw_re = re.compile(hardware_re, re.I)
    grp_re = re.compile(group, re.I) if group else None
    nm_re = re.compile(name_re, re.I)
    for s in sensors:
        if not s["hardware"] or not hw_re.search(s["hardware"]):
            continue
        if grp_re and not grp_re.search(s["group"] or ""):
            continue
        if unit and s["unit"] != unit:
            continue
        if nm_re.search(s["name"]):
            return s
    return None


def pick_all(sensors, hardware_re, group, name_re, unit=None):
    hw_re = re.compile(hardware_re, re.I)
    grp_re = re.compile(group, re.I) if group else None
    nm_re = re.compile(name_re, re.I)
    res = []
    for s in sensors:
        if not s["hardware"] or not hw_re.search(s["hardware"]):
            continue
        if grp_re and not grp_re.search(s["group"] or ""):
            continue
        if unit and s["unit"] != unit:
            continue
        if nm_re.search(s["name"]):
            res.append(s)
    return res


def pick_temp(sensors, hardware_re, name_re, group=r"Temperatures"):
    """Ambil sensor SUHU saja (satuan °C). Tidak pernah mengembalikan Watt/%."""
    return pick(sensors, hardware_re, group, name_re, unit="°C")


def pick_temps(sensors, hardware_re, name_re, group=r"Temperatures"):
    return pick_all(sensors, hardware_re, group, name_re, unit="°C")


def sane_temp(v, low=-10.0, high=125.0):
    """Buang suhu yang tidak masuk akal (mis. nilai daya yang salah baca)."""
    if v is None:
        return None
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if low <= v <= high else None


def val(sensor):
    return sensor["num"] if sensor and sensor["num"] is not None else None


def vmin(sensor, guard=("°C", -10.0, 125.0)):
    """Min bawaan LHM, dengan penyaring kewajaran untuk suhu."""
    if not sensor or sensor.get("min") is None:
        return None
    v = sensor["min"]
    if sensor.get("unit") == "°C":
        return v if guard[1] <= v <= guard[2] else None
    return v


def vmax(sensor, guard=("°C", -10.0, 125.0)):
    if not sensor or sensor.get("max") is None:
        return None
    v = sensor["max"]
    if sensor.get("unit") == "°C":
        return v if guard[1] <= v <= guard[2] else None
    return v


def series_temp(sensors, hardware_re, name_re):
    """Ambil sekumpulan sensor suhu yang punya 'min' dan 'max' bawaan LHM."""
    out = []
    for s in pick_temps(sensors, hardware_re, name_re):
        out.append({
            "name": s["name"],
            "temp": sane_temp(s["num"]),
            "min": vmin(s),
            "max": vmax(s),
        })
    return out


SLOT_CACHE = {"at": 0.0, "info": None}


def load_slot_labels(ttl=600):
    """Versi ber-cache dari pembacaan WMI di bawah.

    Slot RAM tidak berubah saat runtime, jadi panggilan PowerShell mahal ini
    cukup dijalankan sekali per 10 menit, bukan setiap sampel (tiap 2 detik).
    """
    now = time.time()
    if SLOT_CACHE["info"] is not None and (now - SLOT_CACHE["at"]) < ttl:
        return SLOT_CACHE["info"]
    info = _load_slot_labels_uncached()
    if info.get("modules"):
        SLOT_CACHE["info"] = info
        SLOT_CACHE["at"] = now
    return info


def _load_slot_labels_uncached():
    """Peta /memory/dimm/N -> \"Slot 1\"/\"Slot 2\" dari WMI SMBIOS.

    LHM memberi indeks yang aneh (0 dan 2 pada laptop ini, karena satu kanal
    terkunci ke CPU), sedangkan pengguna melihat slot fisik 1 dan 2. WMI
    melaporkan total modul dan jumlah slot, jadi urutannya bisa ditentukan
    dengan benar. Total dari WMI juga benar - LHM melaporkan 24 GB untuk
    modul 12 GiB (salah baca satuan GB/GiB).
    """
    info = {"slots_total": None, "slots_used": None, "total_gb": None,
            "modules": [], "by_index": {}}
    if os.name != "nt":
        return info
    ps = ("$m=@(Get-CimInstance Win32_PhysicalMemory | "
          "Sort-Object DeviceLocator | ForEach-Object { "
          "[pscustomobject]@{loc=$_.DeviceLocator;cap=$_.Capacity;spd=$_.ConfiguredClockSpeed;"
          "man=$_.Manufacturer;part=$_.PartNumber;type=$_.SMBIOSMemoryType} }); "
          "$a=Get-CimInstance Win32_PhysicalMemoryArray; "
          "[pscustomobject]@{modules=$m;slots=$a.MemoryDevices} | ConvertTo-Json -Depth 4 -Compress")
    try:
        raw = subprocess.run(["powershell.exe", "-NoProfile", "-Command", ps],
                             capture_output=True, text=True, timeout=25)
        data = json.loads(raw.stdout.strip() or "{}")
    except Exception:
        return info
    mods = data.get("modules") or []
    if isinstance(mods, dict):
        mods = [mods]
    info["slots_total"] = data.get("slots")
    info["slots_used"] = len(mods)
    total_bytes = sum(m.get("cap") or 0 for m in mods)
    if total_bytes:
        info["total_gb"] = round(total_bytes / 1000 ** 3, 1)
    type_map = {26: "DDR4", 34: "DDR5", 24: "DDR3", 20: "DDR2", 21: "DDR2 FB-DIMM"}
    for i, m in enumerate(mods, start=1):
        # SMBIOS Capacity satuannya BYTE desimal (12 GiB -> 12.884.901.888 B).
        # Karena itu dipakai /1000**3 (GB), BUKAN /1024**3 - kalau salah, modul
        # 12 GiB akan tertulis 12,0 GiB dan terlihat seperti data yang berbohong.
        info["modules"].append({
            "slot": i,
            "locator": m.get("loc"),
            "capacity_gb": round((m.get("cap") or 0) / 1000 ** 3, 1),
            "capacity_gib": round((m.get("cap") or 0) / 1024 ** 3, 1),
            "speed_mts": m.get("spd"),
            "manufacturer": (m.get("man") or "").strip(),
            "part": (m.get("part") or "").strip(),
            "mem_type": type_map.get(m.get("type")),
        })
    return info


def map_dimm_slots(sensors, labels):
    """Hubungkan sensor LHM per-DIMM ke slot fisik 1..N sesuai urutan LHM."""
    dimm_hw = sorted({s["hardware"] for s in sensors
                      if s["hardware"] and s["hardware"].startswith("/memory/dimm/")},
                     key=lambda h: int(h.rsplit("/", 1)[1]) if h.rsplit("/", 1)[1].isdigit() else 0)
    for i, hw in enumerate(dimm_hw):
        label = {"slot": i + 1, "hardware_id": hw}
        if i < len(labels.get("modules", [])):
            label.update(labels["modules"][i])
            label["slot"] = labels["modules"][i]["slot"]
        labels["by_index"][hw] = label
    return dimm_hw


def nvme_temps(sensors):
    return [s for s in sensors if s["group"] and "Temperature" in s["group"]
            and "nvme" in (s["hardware"] or "").lower()
            and "warning" not in s["name"].lower() and "critical" not in s["name"].lower()]


def nvidia_extra():
    """Data GPU dari nvidia-smi: batas daya, batas clock, throttle, pstate.

    LHM tidak melaporkan batas daya/clock sama sekali, jadi tanpa ini angka
    seperti "6 W" tidak punya konteks. nvidia-smi juga memberi pstate dan
    alasan throttling yang tidak tersedia di LHM.

    Dipisah dua bagian supaya hemat waktu:
      - angka yang berubah cepat (suhu, daya, clock) -> dibaca tiap sampel
      - batas & alasan throttle (nyaris statis)      -> di-cache 20 detik
    Dengan begitu cukup SATU panggilan nvidia-smi per sampel.
    """
    exe = shutil.which("nvidia-smi") or "nvidia-smi"

    # --- bagian statis: di-cache ---
    now = time.time()
    if not NV_CACHE.get("at") or (now - NV_CACHE["at"]) > 20:
        static = {"throttle_active": [], "throttle_ignored": []}
        # Alasan throttling yang BENAR-BENAR berarti. Driver NVIDIA juga
        # melaporkan "Reliability" yang nyala terus di beberapa laptop - itu
        # bukan throttle termal/daya, jadi jangan diperingatkan.
        MEANINGFUL = {"sw power cap", "hw slowdown", "hw thermal slowdown",
                      "hw power brake slowdown", "sw thermal slowdown",
                      "display clock setting", "board limit",
                      "applications clocks setting"}
        try:
            q = subprocess.run([exe, "-q", "-d", "PERFORMANCE"], capture_output=True,
                               text=True, timeout=12).stdout
            block = q.split("Clocks Event Reasons")[1].split("Clocks Event Reasons Counters")[0] \
                if "Clocks Event Reasons" in q else ""
            for line in block.splitlines():
                if ":" not in line:
                    continue
                k, _, v = line.partition(":")
                k, v = k.strip(), v.strip()
                if v.lower() != "active":
                    continue
                if k.lower() in MEANINGFUL:
                    static["throttle_active"].append(k)
                else:
                    static["throttle_ignored"].append(k)
        except Exception:
            pass
        # Batas suhu NYATA dari driver: "GPU Target Temperature Specification"
        # = titik GPU mulai menurunkan clock (di sini 87 °C). Batas slowdown
        # dan shutdown datang bernilai negatif = "tidak berlaku".
        try:
            q = subprocess.run([exe, "-q", "-d", "TEMPERATURE"], capture_output=True,
                               text=True, timeout=12).stdout
            for line in q.splitlines():
                if ":" not in line:
                    continue
                k, v = line.split(":", 1)
                k, v = k.strip(), v.strip()
                if "Target Temperature Specification" in k:
                    static["target_temp"] = _fnum(v)
                elif "Slowdown T.Limit" in k:
                    static["slowdown_temp"] = _fnum(v)
                elif "Shutdown T.Limit" in k:
                    static["shutdown_temp"] = _fnum(v)
                elif "Max Operating T.Limit" in k and "Memory" not in k:
                    static["max_operating_temp"] = _fnum(v)
        except Exception:
            pass
        NV_CACHE["static"] = static
        NV_CACHE["at"] = now

    # --- bagian cepat: satu panggilan ---
    fields = ["temperature.gpu", "utilization.gpu", "utilization.memory",
              "power.draw", "enforced.power.limit", "power.max_limit", "power.min_limit",
              "clocks.current.sm", "clocks.max.sm", "clocks.current.memory",
              "clocks.max.memory", "clocks.current.graphics", "fan.speed",
              "pstate", "memory.used", "memory.total"]
    try:
        r = subprocess.run([exe, "--query-gpu=" + ",".join(fields), "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=12)
        if r.returncode != 0 or not r.stdout.strip():
            return dict(NV_CACHE.get("static") or {})
        parts = [p.strip() for p in r.stdout.strip().splitlines()[0].split(",")]
    except Exception:
        return dict(NV_CACHE.get("static") or {})

    def f(i):
        try:
            return float(parts[i])
        except (ValueError, IndexError):
            return None

    out = dict(NV_CACHE.get("static") or {})
    out.update({
        "temp": f(0), "load": f(1), "mem_load": f(2),
        "power": f(3), "power_limit": f(4), "power_max_limit": f(5), "power_min_limit": f(6),
        "clock": f(7), "clock_max": f(8), "clock_mem": f(9), "clock_mem_max": f(10),
        "clock_graphics": f(11), "fan_percent": f(12),
        "pstate": parts[13] if len(parts) > 13 and parts[13] not in ("[N/A]", "") else None,
        "vram_used_smi": f(14), "vram_total_smi": f(15),
    })
    return out


RTSS_CANDIDATES = (
    r"C:\Tools\MSI Afterbunner\RivaTuner Statistics Server\RTSS.exe",
    os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                 r"MSI Afterburner\RivaTuner Statistics Server\RTSS.exe"),
    os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"),
                 r"MSI Afterburner\RivaTuner Statistics Server\RTSS.exe"),
    os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"),
                 r"RivaTuner Statistics Server\RTSS.exe"),
)
RTSS_CACHE = {"at": 0.0, "installed": False}


def _rtss_in_registry():
    """Cek uninstall registry (HKLM + WOW6432Node + HKCU) untuk RivaTuner."""
    if winreg is None:
        return False
    subs = (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
            r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall")
    for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for sub in subs:
            try:
                with winreg.OpenKey(root, sub) as k:
                    count = winreg.QueryInfoKey(k)[0]
                    for i in range(count):
                        try:
                            with winreg.OpenKey(k, winreg.EnumKey(k, i)) as sk:
                                try:
                                    disp, _ = winreg.QueryValueEx(sk, "DisplayName")
                                except OSError:
                                    continue
                                if not isinstance(disp, str) or "rivatuner" not in disp.lower():
                                    continue
                                for name in ("InstallLocation", "DisplayIcon", "UninstallString"):
                                    try:
                                        raw, _ = winreg.QueryValueEx(sk, name)
                                    except OSError:
                                        continue
                                    p = str(raw or "").strip().strip('"').split(",")[0].strip('"')
                                    if not p:
                                        continue
                                    cands = [p] if p.lower().endswith(".exe") else [os.path.join(p, "RTSS.exe")]
                                    cands.append(os.path.join(os.path.dirname(p), "RTSS.exe"))
                                    if any(c and os.path.isfile(c) for c in cands):
                                        return True
                        except OSError:
                            continue
            except OSError:
                continue
    return False


def rtss_installed():
    """True kalau RTSS terpasang (file kandidat atau registry). Cache 60 dtk."""
    now = time.time()
    if now - RTSS_CACHE["at"] < 60:
        return RTSS_CACHE["installed"]
    found = any(os.path.isfile(p) for p in RTSS_CANDIDATES) or _rtss_in_registry()
    RTSS_CACHE["at"] = now
    RTSS_CACHE["installed"] = found
    return found


def read_fps():
    """Baca data framerate dari RivaTuner Statistics Server (RTSS) atau MSI Afterburner.

    Menggunakan Named Shared Memory 'RTSSSharedMemoryV2' dan 'MAHMSharedMemory'.
    Eksekusi sangat cepat (<0.1ms), tanpa overhead IPC, tanpa dependensi eksternal.
    """
    out = {
        "fps": None,
        "fps_inst": None,
        "frametime_ms": None,
        "app": None,
        "pid": None,
        "fps_min": None,
        "fps_avg": None,
        "fps_max": None,
        "rtss_running": False,
        "rtss_installed": False,
        "msi_running": False,
        "status": "STANDBY",
        "band": "cool",
    }
    if os.name != "nt":
        return out
    out["rtss_installed"] = rtss_installed()

    # 1. Coba baca RTSSSharedMemoryV2 (paling lengkap: nama exe game, frametime, live FPS)
    try:
        hMap = k32.OpenFileMappingW(0x0004, False, "RTSSSharedMemoryV2")
        if hMap:
            out["rtss_running"] = True
            ptr = k32.MapViewOfFile(hMap, 0x0004, 0, 0, 0)
            if ptr:
                try:
                    buf = ctypes.string_at(ptr, 64)
                    if buf[:4] == b"SSTR":
                        ver, appEntrySize, appArrOffset, appArrSize = struct.unpack("<IIII", buf[4:20])
                        lastPid, = struct.unpack("<I", ctypes.string_at(ptr + 48, 4))
                        candidate = None
                        for i in range(min(appArrSize, 256)):
                            e_ptr = ptr + appArrOffset + (i * appEntrySize)
                            eb = ctypes.string_at(e_ptr, 320)
                            pid, = struct.unpack("<I", eb[0:4])
                            if not pid:
                                continue
                            raw_name = eb[4:264].split(b"\x00")[0].decode("latin1", errors="replace")
                            name = os.path.basename(raw_name)
                            time0, time1, frames, frameTime = struct.unpack("<IIII", eb[268:284])
                            fps = (1000.0 * frames / (time1 - time0)) if (time1 > time0 and frames > 0) else 0.0
                            fps_inst = (1000000.0 / frameTime) if frameTime > 0 else 0.0
                            statFlags, statTime0, statTime1, statFrames, statCount, fMin, fAvg, fMax = struct.unpack("<IIIIIIII", eb[284:316])

                            if fps > 0 or fps_inst > 0:
                                item = {
                                    "fps": round(fps if fps > 0 else fps_inst, 1),
                                    "fps_inst": round(fps_inst, 1),
                                    "frametime_ms": round(frameTime / 1000.0, 1) if frameTime > 0 else None,
                                    "app": name,
                                    "pid": pid,
                                    "fps_min": fMin if (fMin != 0xFFFFFFFF and fMin > 0) else None,
                                    "fps_avg": fAvg if fAvg > 0 else None,
                                    "fps_max": fMax if fMax > 0 else None,
                                    "is_foreground": (pid == lastPid),
                                }
                                if pid == lastPid:
                                    candidate = item
                                    break
                                elif candidate is None or item["fps"] > candidate["fps"]:
                                    candidate = item
                        if candidate:
                            out.update(candidate)
                            out["status"] = "AKTIF"
                finally:
                    k32.UnmapViewOfFile(ptr)
                k32.CloseHandle(hMap)
    except Exception:
        pass

    # 2. Jika RTSS belum dapat app 3D aktif, cek MAHMSharedMemory (MSI Afterburner)
    if out["fps"] is None:
        try:
            hMapMsi = k32.OpenFileMappingW(0x0004, False, "MAHMSharedMemory")
            if hMapMsi:
                out["msi_running"] = True
                ptr = k32.MapViewOfFile(hMapMsi, 0x0004, 0, 0, 0)
                if ptr:
                    try:
                        buf = ctypes.string_at(ptr, 32)
                        if buf[:4] == b"MAHM":
                            ver, headerSize, numEntries, entrySize = struct.unpack("<IIII", buf[4:20])
                            for i in range(numEntries):
                                e_ptr = ptr + headerSize + (i * entrySize)
                                eb = ctypes.string_at(e_ptr, entrySize)
                                data, minLim, maxLim, dwFlags, dwGpu, dwSrcId = struct.unpack("<fffIII", eb[1300:1324])
                                if dwSrcId == 0x00000050 and 0 < data < 10000:
                                    out["fps"] = round(data, 1)
                                    out["status"] = "AKTIF"
                                elif dwSrcId == 0x00000051 and data > 0:
                                    out["frametime_ms"] = round(data, 1)
                    finally:
                        k32.UnmapViewOfFile(ptr)
                    k32.CloseHandle(hMapMsi)
        except Exception:
            pass

    if out["fps"] is not None and out["fps"] > 0:
        out["band"] = "optimal" if out["fps"] >= 60 else ("warm" if out["fps"] >= 30 else "critical")
    else:
        out["band"] = "cool"
        if not out["rtss_running"] and not out["msi_running"]:
            out["status"] = "OFFLINE"

    return out


def build_snapshot():
    """Rakit satu snapshot lengkap dari LHM + psutil + RTSS."""
    snap = {
        "ts": time.time(),
        "time": datetime.now().strftime("%H:%M:%S"),
        "date": datetime.now().strftime("%d %b %Y"),
        "host": socket.gethostname(),
        "source": {},
        "cpu": {}, "gpu": {}, "fps": {}, "storage": {}, "memory": {}, "battery": {},
        "network": {}, "system": {},
        "alerts": [],
    }

    snap["fps"] = read_fps()

    lhm, err = fetch_lhm(CFG["lhm_url"])
    sensors = []
    lhm_age = None
    if lhm is not None:
        sensors = flatten(lhm)
        snap["source"]["lhm"] = True
        snap["source"]["lhm_sensors"] = len(sensors)
        snap["source"]["lhm_age_s"] = 0.0
        STATE["lhm_last_ok_ts"] = time.time()
    else:
        last = STATE["lhm_last_ok_ts"]
        lhm_age = round(time.time() - last, 1) if last > 0 else None
        snap["source"]["lhm"] = False
        snap["source"]["lhm_error"] = err
        snap["source"]["lhm_age_s"] = lhm_age

    thr = CFG["bands"]

    def band_of(kind, value):
        """Kembalikan nama tingkat untuk sebuah nilai.

        Tingkat: optimal < warm (hangat) < hot (panas) < critical (kritis).
        Entri 'battery' arahnya terbalik (makin rendah makin buruk).
        """
        if value is None:
            return None
        b = thr.get(kind)
        if not b:
            return None
        if kind == "battery":
            if value <= b["critical"]:
                return "critical"
            if value <= b["hot"]:
                return "hot"
            if value <= b["warm"]:
                return "warm"
            return "optimal"
        if value >= b["critical"]:
            return "critical"
        if value >= b["hot"]:
            return "hot"
        if value >= b["warm"]:
            return "warm"
        return "optimal"

    def alert(kind, label, value, unit=None):
        """Tambahkan alert HANYA kalau masuk tingkat panas atau kritis."""
        if value is None:
            return
        lvl = band_of(kind, value)
        if lvl not in ("hot", "critical"):
            return
        u = unit or (thr.get(kind, {}).get("unit") or "")
        shown = "%.0f%s" % (value, u) if u == "%" else "%.1f%s" % (value, u)
        snap["alerts"].append({
            "level": "critical" if lvl == "critical" else "warning",
            "band": lvl, "label": label, "text": shown,
            "value": value, "kind": kind,
        })

    # ---------------- CPU ----------------
    cpu = snap["cpu"]
    cpu["name"] = None
    # Semua pencarian suhu memakai pick_temp (wajib satuan °C) supaya tidak
    # salah mengambil sensor "CPU Package" milik grup Powers (Watt).
    pkg = pick_temp(sensors, r"/intelcpu/|/amdcpu/", r"^CPU Package$")
    if pkg is None:
        pkg = pick_temp(sensors, r"/intelcpu/|/amdcpu/", r"^(Core Average|Core Max)$")
    cores_max = pick_temp(sensors, r"/intelcpu/|/amdcpu/", r"^Core Max$")
    core_avg = pick_temp(sensors, r"/intelcpu/|/amdcpu/", r"^Core Average$")
    cpu["temp"] = sane_temp(val(pkg)) if pkg else sane_temp(val(cores_max))
    cpu["temp_label"] = pkg["name"] if pkg else (cores_max["name"] if cores_max else "CPU")
    cpu["temp_max_core"] = sane_temp(val(cores_max))
    cpu["temp_avg"] = sane_temp(val(core_avg))
    per_core = pick_temps(sensors, r"/intelcpu/|/amdcpu/", r"^(P|E)-Core #\d+$")
    # Clock per-core: nama sama dengan suhu, jadi WAJIB dipisah lewat satuan.
    clk_cores = pick_all(sensors, r"/intelcpu/|/amdcpu/", r"^Clocks$",
                         r"^(P|E)-Core #\d+$", unit="MHz")
    clk_map = {c["name"]: c["num"] for c in clk_cores}
    cpu["cores"] = [{
        "name": s["name"],
        "temp": sane_temp(s["num"]),
        "min": vmin(s),
        "max": vmax(s),
        "clock": clk_map.get(s["name"]),
    } for s in per_core if sane_temp(s["num"]) is not None]
    cpu["load"] = val(pick(sensors, r"/intelcpu/|/amdcpu/", r"^Load$", r"CPU Total", unit="%"))
    cpu["load_max_core"] = val(pick(sensors, r"/intelcpu/|/amdcpu/", r"^Load$", r"CPU Core Max", unit="%"))
    cpu["power"] = val(pick(sensors, r"/intelcpu/|/amdcpu/", r"^Powers$", r"CPU Package", unit="W"))
    pow_pkg = pick(sensors, r"/intelcpu/|/amdcpu/", r"^Powers$", r"CPU Package", unit="W")
    cpu["power_min"] = vmin(pow_pkg)
    cpu["power_max"] = vmax(pow_pkg)
    cpu["power_cores"] = val(pick(sensors, r"/intelcpu/|/amdcpu/", r"^Powers$", r"CPU Cores", unit="W"))
    cpu["power_platform"] = val(pick(sensors, r"/intelcpu/|/amdcpu/", r"^Powers$", r"CPU Platform", unit="W"))
    cpu["power_memory"] = val(pick(sensors, r"/intelcpu/|/amdcpu/", r"^Powers$", r"CPU Memory", unit="W"))
    cpu["clock"] = val(pick(sensors, r"/intelcpu/|/amdcpu/", r"^Clocks$", r"P-Core #1", unit="MHz"))
    clk1 = pick(sensors, r"/intelcpu/|/amdcpu/", r"^Clocks$", r"P-Core #1", unit="MHz")
    cpu["clock_min"] = vmin(clk1)
    cpu["clock_max"] = vmax(clk1)
    cpu["clock_bus"] = val(pick(sensors, r"/intelcpu/|/amdcpu/", r"^Clocks$", r"Bus Speed", unit="MHz"))
    cpu["voltage"] = val(pick(sensors, r"/intelcpu/|/amdcpu/", r"^Voltages$", r"CPU Core", unit="V"))
    volt = pick(sensors, r"/intelcpu/|/amdcpu/", r"^Voltages$", r"CPU Core", unit="V")
    cpu["voltage_min"] = vmin(volt)
    cpu["voltage_max"] = vmax(volt)
    cpu["temp_min"] = vmin(pkg) if pkg else None
    tmax = pick_temps(sensors, r"/intelcpu/|/amdcpu/", r"^Core Max$")
    cpu["temp_max_seen"] = vmax(tmax[0]) if tmax else None
    # Jarak ke TjMax = sisa ruang sebelum CPU throttle.
    d2t_all = pick_temps(sensors, r"/intelcpu/|/amdcpu/", r"Distance to TjMax$")
    d2t = [s for s in d2t_all if s["name"] == "P-Core #1 Distance to TjMax"]
    cpu["distance_to_tjmax"] = val(d2t[0]) if d2t else None
    # TjMax NYATA harus dihitung dari PASANGAN yang sama: suhu sebuah core
    # ditambah jarak core ITU ke TjMax. Mencampur "core terpanas" dengan
    # "jarak P-Core #1" menghasilkan angka salah (pernah keluar 109 °C).
    # Untuk i5-13450HX hasilnya harus 100 °C sesuai spesifikasi Intel.
    core_temp_map = {c["name"]: c["temp"] for c in cpu["cores"]}
    tj_candidates = []
    for s in d2t_all:
        nm = s["name"].replace(" Distance to TjMax", "")
        t = core_temp_map.get(nm)
        if t is not None and s["num"] is not None:
            v = t + s["num"]
            if 80 <= v <= 130:
                tj_candidates.append(v)
    if tj_candidates:
        cpu["tjmax_measured"] = round(max(tj_candidates))
    cpu["tjmax"] = cpu.get("tjmax_measured") or thr["cpu"]["critical"]
    cpu["band"] = band_of("cpu", cpu["temp"])
    cpu["band_limits"] = dict(thr["cpu"])
    if cpu.get("tjmax_measured"):
        cpu["band_limits"]["critical"] = cpu["tjmax_measured"]
    cpu["temperature_sources"] = series_temp(sensors, r"/intelcpu/|/amdcpu/",
                                             r"^(CPU Package|Core Max|Core Average)$")
    cpu["load_per_thread"] = [{
        "name": s["name"], "load": s["num"]
    } for s in pick_all(sensors, r"/intelcpu/|/amdcpu/", r"^Load$", r"^CPU Core #\d+", unit="%")]
    alert("cpu", "Suhu CPU", cpu["temp"])
    alert("cpu_load", "Beban CPU", cpu["load"], "%")

    # ---- Pemeriksaan silang: suhu package tidak boleh jauh di bawah suhu core ----
    # Kalau sumber data salah grup (mis. nilai Watt), pakai suhu core tertinggi.
    core_temps = [c["temp"] for c in cpu["cores"] if c["temp"] is not None]
    if core_temps:
        hottest = max(core_temps)
        if cpu["temp"] is None or cpu["temp"] < hottest - 20:
            cpu["temp"] = hottest
            cpu["temp_source_fallback"] = True
        if cpu["temp_max_core"] is None:
            cpu["temp_max_core"] = hottest
        cpu["temp_avg"] = cpu["temp_avg"] or round(sum(core_temps) / len(core_temps), 1)

    # ---------------- GPU ----------------
    # LHM memberi suhu/junction/daya; nvidia-smi memberi BATAS daya & clock,
    # pstate, dan alasan throttling yang tidak ada di LHM sama sekali.
    gpu = snap["gpu"]
    nv = nvidia_extra()
    gpu["smi_available"] = bool(nv)
    gpu["name"] = None
    for node in (lhm or {}).get("Children", []):
        for hw in node.get("Children", []):
            if (hw.get("HardwareId") or "").startswith("/gpu-nvidia"):
                gpu["name"] = hw.get("Text")
    gtmp = pick_temps(sensors, r"/gpu-nvidia/", r"^GPU Core$")
    gmem = pick_temps(sensors, r"/gpu-nvidia/", r"^GPU Memory Junction$")
    ghost = pick_temps(sensors, r"/gpu-nvidia/", r"^GPU Hot Spot$")
    gpu["temp"] = sane_temp(val(gtmp[0])) if gtmp else None
    gpu["temp_mem"] = sane_temp(val(gmem[0])) if gmem else None
    gpu["hotspot"] = sane_temp(val(ghost[0])) if ghost else None
    gpu["temp_min"] = vmin(gtmp[0]) if gtmp else None
    gpu["temp_max_seen"] = vmax(gtmp[0]) if gtmp else None
    gpu["temp_mem_min"] = vmin(gmem[0]) if gmem else None
    gpu["temp_mem_max_seen"] = vmax(gmem[0]) if gmem else None
    gpu["load"] = val(pick(sensors, r"/gpu-nvidia/", r"^Load$", r"^GPU Core$", unit="%"))
    gpw = pick(sensors, r"/gpu-nvidia/", r"^Powers$", r"^GPU Package$", unit="W")
    gpu["power"] = val(gpw)
    gpu["power_min"] = vmin(gpw)
    gpu["power_max_seen"] = vmax(gpw)
    gclk = pick(sensors, r"/gpu-nvidia/", r"^Clocks$", r"^GPU Core$", unit="MHz")
    gmemclk = pick(sensors, r"/gpu-nvidia/", r"^Clocks$", r"^GPU Memory$", unit="MHz")
    gpu["clock"] = val(gclk)
    gpu["clock_max_seen"] = vmax(gclk)
    gpu["clock_mem"] = val(gmemclk)
    gpu["clock_mem_max_seen"] = vmax(gmemclk)
    gpu["vram_used"] = val(pick(sensors, r"/gpu-nvidia/", r"^Data$", r"GPU Memory Used", unit="MB"))
    gpu["vram_total"] = val(pick(sensors, r"/gpu-nvidia/", r"^Data$", r"GPU Memory Total", unit="MB"))
    gpu["vram_free"] = val(pick(sensors, r"/gpu-nvidia/", r"^Data$", r"GPU Memory Free", unit="MB"))
    gpu["mem_controller_load"] = val(pick(sensors, r"/gpu-nvidia/", r"^Load$", r"GPU Memory Controller", unit="%"))
    gpu["voltage"] = val(pick(sensors, r"/gpu-nvidia/", r"^Voltages$", r"GPU Core Voltage", unit="V"))
    gpu["pcie_rx"] = val(pick(sensors, r"/gpu-nvidia/", r"Throughput", r"GPU PCIe Rx"))
    gpu["pcie_tx"] = val(pick(sensors, r"/gpu-nvidia/", r"Throughput", r"GPU PCIe Tx"))
    for k_src, k_dst in (("power", "power_smi"), ("power_limit", "power_limit"),
                         ("power_max_limit", "power_max_limit"), ("pstate", "pstate"),
                         ("fan_percent", "fan_percent"), ("mem_load", "mem_load"),
                         ("clock_max", "clock_max_smi"), ("clock_mem_max", "clock_mem_max_smi")):
        if k_src in nv:
            gpu[k_dst] = nv[k_src]
    gpu["throttle_active"] = nv.get("throttle_active", [])
    gpu["throttle_ignored"] = nv.get("throttle_ignored", [])
    if gpu["power_limit"]:
        pct = 100.0 * (gpu["power"] or 0) / gpu["power_limit"]
        gpu["power_pct_of_limit"] = round(pct, 1)
    if gpu.get("clock_max_smi"):
        gpu["clock_pct_of_max"] = round(100.0 * (gpu["clock"] or 0) / gpu["clock_max_smi"], 1)
    # Batas suhu NYATA dari driver: "GPU Target Temperature Specification"
    # = titik GPU mulai menurunkan clock (di sini 87 °C). nvidia-smi juga
    # memberi batas slowdown/shutdown, kadang bernilai negatif yang artinya
    # "tidak berlaku", jadi harus disaring.
    if nv.get("target_temp"):
        gpu["throttle_temp"] = nv["target_temp"]
    if nv.get("slowdown_temp") and nv["slowdown_temp"] > 0:
        gpu["slowdown_temp"] = nv["slowdown_temp"]
    if nv.get("shutdown_temp") and nv["shutdown_temp"] > 0:
        gpu["shutdown_temp"] = nv["shutdown_temp"]
    if nv.get("max_operating_temp") and nv["max_operating_temp"] > 0:
        gpu["max_operating_temp"] = nv["max_operating_temp"]
    gpu["band"] = band_of("gpu", gpu["temp"])
    gpu["band_limits"] = dict(thr["gpu"])
    if gpu.get("throttle_temp"):
        gpu["band_limits"]["hot"] = gpu["throttle_temp"]
        gpu["band_limits"]["critical"] = gpu["throttle_temp"] + 3
    alert("gpu", "Suhu GPU", gpu["temp"])
    if gpu["temp_mem"] is not None:
        alert("gpu", "Suhu VRAM", gpu["temp_mem"])
    for reason in gpu["throttle_active"]:
        snap["alerts"].append({"level": "warning", "band": "hot", "kind": "gpu",
                               "label": "GPU throttle", "text": reason, "value": None})

    # ---------------- Penyimpanan ----------------
    st = snap["storage"]
    st_t = pick_temps(sensors, r"/nvme/|/hdd/", r"^(Composite Temperature|Temperature #1)$")
    st["temp"] = sane_temp(val(st_t[0])) if st_t else None
    st["temp_min"] = vmin(st_t[0]) if st_t else None
    st["temp_max_seen"] = vmax(st_t[0]) if st_t else None
    dr_t = pick_temps(sensors, r"/nvme/", r"^Temperature #1$")
    st["drive_temp"] = sane_temp(val(dr_t[0])) if dr_t else None
    # Batas termal SSD dilaporkan sendiri oleh drive (85/87 °C di sini),
    # jauh lebih tepat daripada angka hardcode.
    st["warning_limit"] = sane_temp(val(pick_temp(sensors, r"/nvme/", r"^Warning Temperature$")))
    st["critical_limit"] = sane_temp(val(pick_temp(sensors, r"/nvme/", r"^Critical Temperature$")))
    st["name"] = None
    for node in (lhm or {}).get("Children", []):
        for hw in node.get("Children", []):
            if (hw.get("HardwareId") or "").startswith("/nvme/"):
                st["name"] = hw.get("Text")
    st["life"] = val(pick(sensors, r"/nvme/", r"^Levels$", r"^Life$", unit="%"))
    st["spare"] = val(pick(sensors, r"/nvme/", r"^Levels$", r"Available Spare", unit="%"))
    st["pct_used"] = val(pick(sensors, r"/nvme/", r"^Levels$", r"Percentage Used", unit="%"))
    st["free_gb"] = val(pick(sensors, r"/nvme/|/hdd/", r"^Data$", r"Free Space", unit="GB"))
    st["total_gb"] = val(pick(sensors, r"/nvme/|/hdd/", r"^Data$", r"Total Space", unit="GB"))
    st["used_pct"] = val(pick(sensors, r"/nvme/|/hdd/", r"^Load$", r"Used Space", unit="%"))
    st["read"] = val(pick(sensors, r"/nvme/|/hdd/", r"Throughput", r"Read Rate"))
    st["write"] = val(pick(sensors, r"/nvme/|/hdd/", r"Throughput", r"Write Rate"))
    st["activity"] = val(pick(sensors, r"/nvme/", r"^Load$", r"Write Activity", unit="%"))
    st["data_written_tb"] = None
    st["data_read_tb"] = None
    dw = pick(sensors, r"/nvme/", r"^Data$", r"Data Written", unit="GB")
    dr = pick(sensors, r"/nvme/", r"^Data$", r"Data Read", unit="GB")
    if dw and dw["num"] is not None:
        st["data_written_tb"] = round(dw["num"] / 1024, 1)
    if dr and dr["num"] is not None:
        st["data_read_tb"] = round(dr["num"] / 1024, 1)
    st["power_on_hours"] = val(pick(sensors, r"/nvme/", r"Factors", r"Power On Hours"))
    st["power_on_count"] = val(pick(sensors, r"/nvme/", r"Factors", r"Power On Count"))
    # Tingkat SSD memakai batas drive sendiri kalau ada (85/87 °C di sini).
    st["band_limits"] = dict(thr["nvme"])
    if st.get("warning_limit"):
        st["band_limits"]["hot"] = st["warning_limit"]
    if st.get("critical_limit"):
        st["band_limits"]["critical"] = st["critical_limit"]
    st["band"] = band_of("nvme", st["temp"])
    alert("nvme", "Suhu SSD", st["temp"])

    # ---------------- Memori ----------------
    # Laptop ini punya 2 slot DIMM, masing-masing punya sensor suhu SENDIRI.
    # LHM memberi indeks /memory/dimm/0 dan /2 (bukan 0/1), jadi label slot
    # diambil dari WMI supaya cocok dengan yang dilihat pengguna: Slot 1, Slot 2.
    mem = snap["memory"]
    labels = load_slot_labels()
    dimm_hw = map_dimm_slots(sensors, labels)
    mem["slots_total"] = labels.get("slots_total")
    mem["slots_used"] = labels.get("slots_used")
    mem["total_gb_wmi"] = labels.get("total_gb")
    mem["load"] = val(pick(sensors, r"^/ram$|/ram/", r"^Load$", r"Memory", unit="%"))
    mem["used_gb"] = val(pick(sensors, r"^/ram$|/ram/", r"^Data$", r"Memory Used", unit="GB"))
    mem["avail_gb"] = val(pick(sensors, r"^/ram$|/ram/", r"^Data$", r"Memory Available", unit="GB"))
    # /vram = "Virtual Memory" (pagefile), sering tertukar dengan /ram
    mem["pagefile_load"] = val(pick(sensors, r"^/vram$", r"^Load$", r"Memory", unit="%"))
    mem["pagefile_used_gb"] = val(pick(sensors, r"^/vram$", r"^Data$", r"Memory Used", unit="GB"))

    mem["slots"] = []
    for hw in dimm_hw:
        t = pick_temps(sensors, re.escape(hw), r"^DIMM #\d+$")
        if not t:
            continue
        ts = t[0]
        info = labels["by_index"].get(hw, {})
        # Batas termal DARI MODUL ITU SENDIRI (bukan angka yang saya karang):
        # laptop ini melaporkan high limit 55 °C dan critical 85 °C.
        high = pick(sensors, re.escape(hw), r"^Temperatures$",
                    r"^Thermal Sensor High Limit$", unit="°C")
        crit = pick(sensors, re.escape(hw), r"^Temperatures$",
                    r"^Thermal Sensor Critical High Limit$", unit="°C")
        cap = pick(sensors, re.escape(hw), r"^Data$", r"^Capacity$", unit="GB")
        high_v = sane_temp(val(high)) if high else None
        crit_v = sane_temp(val(crit)) if crit else None
        if high_v == 0.0:
            high_v = None
        if crit_v == 0.0:
            crit_v = None
        temp = sane_temp(val(ts))
        slot = {
            "slot": info.get("slot"),
            "label": "Slot %s" % info.get("slot", "?"),
            "hardware_id": hw,
            "lhm_index": hw.rsplit("/", 1)[-1],
            "temp": temp,
            "min": vmin(ts),
            "max": vmax(ts),
            "high_limit": high_v,
            "critical_limit": crit_v,
            "manufacturer": info.get("manufacturer"),
            "part": info.get("part"),
            "locator": info.get("locator"),
            "capacity_gb": info.get("capacity_gb"),
            "speed_mts": info.get("speed_mts"),
            "mem_type": info.get("mem_type"),
            "capacity_lhm_gb": val(cap),
        }
        # Margin ke batas modul: 100% = tepat di ambang peringatan
        if high_v and temp is not None:
            slot["pct_of_limit"] = round(100.0 * temp / high_v, 1)
        mem["slots"].append(slot)
    mem["dimms"] = [{"name": s["label"], "temp": s["temp"],
                     "max": s["max"], "slot": s["slot"]} for s in mem["slots"]]
    mem["dimm_temp_max"] = max([s["temp"] for s in mem["slots"] if s["temp"] is not None],
                               default=None)
    mem["dimm_temp_min"] = min([s["temp"] for s in mem["slots"] if s["temp"] is not None],
                               default=None)
    if len(mem["slots"]) >= 2:
        a, b = mem["slots"][0]["temp"], mem["slots"][1]["temp"]
        if a is not None and b is not None:
            mem["slot_spread"] = round(abs(a - b), 1)
    if psutil:
        vm = psutil.virtual_memory()
        # Total dari WMI (kapasitas fisik sebenarnya). LHM salah: ia menulis
        # 24 GB untuk modul 12 GiB, jadi jangan pakai angka LHM sebagai total.
        mem["total_gb"] = labels.get("total_gb") or round(vm.total / 1e9, 1)
        mem["total_gib"] = round(vm.total / 1024 ** 3, 2)
        mem["percent_psutil"] = vm.percent
        mem["used_gb_psutil"] = round((vm.total - vm.available) / 1e9, 1)
        mem["avail_gb_psutil"] = round(vm.available / 1e9, 1)
        # Kalau LHM mati, used/avail tetap terisi dari psutil (bukan "--").
        if mem.get("used_gb") is None:
            mem["used_gb"] = mem["used_gb_psutil"]
        if mem.get("avail_gb") is None:
            mem["avail_gb"] = mem["avail_gb_psutil"]
        mem["swap_total_gb"] = round(getattr(vm, "total", 0) and psutil.swap_memory().total / 1e9, 1)
        if mem["load"] is None:
            mem["load"] = vm.percent
    if mem["total_gb"] and mem["used_gb"]:
        mem["used_pct_calc"] = round(100.0 * mem["used_gb"] / mem["total_gb"], 1)
    # Tingkat warna tiap slot RAM + alert. Ambang mengikuti batas MODUL kalau
    # tersedia (di sini 55 °C) - angka generik akan terlalu tinggi dan tak berguna.
    for slot in mem["slots"]:
        slot["band"] = band_of("ram", slot["temp"])
    mem["band"] = band_of("ram", mem["dimm_temp_max"])
    mem["band_limits"] = dict(thr["ram"])
    for s in mem["slots"]:
        lvl = band_of("ram", s["temp"])
        if lvl in ("hot", "critical"):
            snap["alerts"].append({
                "level": "critical" if lvl == "critical" else "warning",
                "band": lvl, "kind": "ram",
                "label": "Suhu %s" % s["label"],
                "text": "%.1f°C" % s["temp"], "value": s["temp"],
            })

    # ---------------- Baterai ----------------
    bat = snap["battery"]
    bat["level"] = val(pick(sensors, r"/battery/", r"^Levels$", r"Charge Level", unit="%"))
    bat["voltage"] = val(pick(sensors, r"/battery/", r"^Voltages$", r"^Voltage$", unit="V"))
    bat["current"] = val(pick(sensors, r"/battery/", r"^Currents$", r"Charge/Discharge Current", unit="A"))
    bat["power"] = val(pick(sensors, r"/battery/", r"^Powers$", r"Charge/Discharge Rate", unit="W"))
    bat["degradation"] = val(pick(sensors, r"/battery/", r"^Levels$", r"Degradation Level", unit="%"))
    bat["design_mwh"] = val(pick(sensors, r"/battery/", r"^Capacities$", r"Designed Capacity", unit="mWh"))
    bat["full_mwh"] = val(pick(sensors, r"/battery/", r"^Capacities$", r"Fully-Charged Capacity", unit="mWh"))
    bat["remaining_mwh"] = val(pick(sensors, r"/battery/", r"^Capacities$", r"Remaining Capacity", unit="mWh"))
    bat["name"] = None
    for node in (lhm or {}).get("Children", []):
        for hw in node.get("Children", []):
            if (hw.get("HardwareId") or "").startswith("/battery/"):
                bat["name"] = hw.get("Text")
    if psutil:
        b = psutil.sensors_battery()
        if b:
            bat["plugged"] = bool(b.power_plugged)
            if bat["level"] is None:
                bat["level"] = b.percent
            if b.secsleft and b.secsleft > 0:
                bat["secsleft"] = int(b.secsleft)
                bat["time_left"] = "%dj %dm" % (b.secsleft // 3600, (b.secsleft % 3600) // 60)
            else:
                bat["secsleft"] = None
                bat["time_left"] = None
    health = None
    if bat.get("full_mwh") and bat.get("design_mwh"):
        health = round(100.0 * bat["full_mwh"] / bat["design_mwh"], 1)
    bat["health"] = health
    # Daya diambil dari arus x tegangan sebagai pembanding silang. LHM kadang
    # melaporkan 0 W saat benar-benar idle; hasil hitung ini memverifikasinya.
    if bat.get("current") is not None and bat.get("voltage") is not None:
        bat["power_calc"] = round(bat["current"] * bat["voltage"], 2)
        bat["power_mismatch"] = bool(
            bat["power"] is not None and abs(bat["power_calc"] - bat["power"]) > 1.5)
    if bat.get("remaining_mwh") and bat.get("design_mwh"):
        bat["charge_pct_calc"] = round(100.0 * bat["remaining_mwh"] / bat["design_mwh"], 1)
    if bat.get("plugged"):
        bat["state"] = "mengisi" if (bat.get("current") or 0) > 0.05 else "penuh / idle"
    elif bat.get("level") is not None:
        bat["state"] = "pakai baterai"
    else:
        bat["state"] = None
    bat["band"] = band_of("battery", bat["level"])
    bat["band_limits"] = dict(thr["battery"])
    if bat.get("plugged") is False and bat["level"] is not None:
        alert("battery", "Baterai lemah", bat["level"], "%")

    # ---------------- Jaringan (rate dari psutil, akurat per-NIC) ----------------
    net = snap["network"]
    net["upload"] = 0.0
    net["download"] = 0.0
    net["ip"] = get_lan_ip()
    if psutil:
        try:
            io = psutil.net_io_counters(pernic=True)
            now = time.time()
            if NET_STATE.get("t") and NET_STATE.get("io"):
                dt = max(0.001, now - NET_STATE["t"])
                best_name, best_rate = None, -1.0
                for name, ctr in io.items():
                    old = NET_STATE["io"].get(name)
                    if not old:
                        continue
                    rate = ((ctr.bytes_sent - old.bytes_sent) +
                            (ctr.bytes_recv - old.bytes_recv)) / dt
                    if rate > best_rate:
                        best_rate, best_name = rate, name
                if best_name:
                    old = NET_STATE["io"][best_name]
                    net["upload"] = round(max(0.0, (io[best_name].bytes_sent - old.bytes_sent) / dt / 1024), 1)
                    net["download"] = round(max(0.0, (io[best_name].bytes_recv - old.bytes_recv) / dt / 1024), 1)
                    net["iface"] = best_name
            NET_STATE["t"] = now
            NET_STATE["io"] = io
        except Exception:
            pass
    if not net.get("iface"):
        up = dn = 0.0
        for s in sensors:
            if not (s["hardware"] or "").startswith("/nic/"):
                continue
            if s["name"] == "Upload Speed" and s["num"]:
                up += s["num"]
            if s["name"] == "Download Speed" and s["num"]:
                dn += s["num"]
        net["upload"] = round(up, 1)
        net["download"] = round(dn, 1)

    # ---------------- Sistem (psutil) ----------------
    sysd = snap["system"]
    if psutil:
        boot = psutil.boot_time()
        sysd["uptime_s"] = int(time.time() - boot)
        sysd["boot_time"] = datetime.fromtimestamp(boot).strftime("%d %b %H:%M")

        # Daftar proses itu BAGIAN PALING MAHAL (psutil harus query tiap proses:
        # di mesin ini ~8 detik untuk 381 proses). B2-1: scan dipindah ke thread
        # terpisah (top_processes_loop); sampler cuma baca cache, tidak menunggu.
        sysd["top"] = TOP_CACHE.get("list") or []

        try:
            main_disk = "C:\\" if os.name == "nt" else "/"
            du = psutil.disk_usage(main_disk)
            sysd["disk_free_gb"] = round(du.free / 1e9, 1)
            sysd["disk_total_gb"] = round(du.total / 1e9, 1)
            sysd["disk_used_pct"] = du.percent
        except Exception:
            pass
        try:
            temps = psutil.sensors_temperatures() or {}
            sysd["os_temps"] = {k: [t.current for t in v[:4]] for k, v in temps.items()}
        except Exception:
            sysd["os_temps"] = {}
    sysd["process_count"] = TOP_CACHE.get("count") or (len(psutil.pids()) if psutil else None)
    sysd["cores"] = psutil.cpu_count(logical=True) if psutil else None
    sysd["cores_physical"] = psutil.cpu_count(logical=False) if psutil else None
    if not cpu["load"] and psutil:
        cpu["load"] = psutil.cpu_percent(interval=None)

    # ---------------- Kipas (kalau ada) ----------------
    fans = [{"name": s["name"], "rpm": s["num"]}
            for s in sensors if s["unit"] == "RPM" and s["num"] is not None]
    snap["fans"] = fans

    # CPU friendly name (dari LHM)
    for node in (lhm or {}).get("Children", []):
        for hw in node.get("Children", []):
            hid = hw.get("HardwareId") or ""
            if hid.startswith("/intelcpu") or hid.startswith("/amdcpu"):
                cpu["name"] = hw.get("Text")
            if hid.startswith("/gpu-nvidia") or hid.startswith("/gpu-amd"):
                gpu["name"] = hw.get("Text")
    if psutil and not cpu.get("name"):
        cpu["name"] = None

    # LHM gagal tapi baru saja sukses: tahan nilai sensor lama (maks STALE_MAX_S)
    # supaya dashboard bisa menandai "data basi" alih-alih langsung "--".
    if lhm is None and lhm_age is not None and lhm_age <= STALE_MAX_S:
        with STATE_LOCK:
            prev = STATE["latest"]
        if prev:
            fresh_load = cpu.get("load")
            for k in ("cpu", "gpu", "storage", "alerts"):
                if k in prev:
                    snap[k] = dict(prev[k]) if isinstance(prev[k], dict) else prev[k]
            if fresh_load is not None:
                snap["cpu"]["load"] = fresh_load   # beban CPU tetap dari psutil
            pm = prev.get("memory") or {}
            for k in ("dimms", "slots", "dimm_temp_max", "dimm_temp_min", "band",
                      "band_limits", "slot_spread", "slots_total", "slots_used"):
                if k in pm:
                    snap["memory"][k] = pm[k]

    return snap


def scan_top_processes():
    """Scan proses terberat (mahal: ~8 dtk untuk 381 proses di mesin ini).

    Dijalankan top_processes_loop di thread sendiri supaya sampler tidak menunggu.
    """
    if psutil is None:
        return
    logical = psutil.cpu_count(logical=True) or 1
    total_mem = psutil.virtual_memory().total or 1
    procs = []
    seen = set()
    n_scan = 0
    for pid in psutil.pids():
        n_scan += 1
        if n_scan % 25 == 0:
            time.sleep(0)   # lepas GIL berkala; sampler tetap jalan
        if pid in (0, 4):      # System Idle Process / System
            continue
        try:
            p = PROC_CACHE.get(pid)
            if p is None:
                p = psutil.Process(pid)
                p.cpu_percent(None)   # priming
                PROC_CACHE[pid] = p
            seen.add(pid)
            cpu_pct = p.cpu_percent(None) / float(logical)
            # memory_info().rss jauh lebih murah daripada memory_percent():
            # yang kedua menghitung ulang total memori untuk SETIAP proses.
            with p.oneshot():
                nm = p.name()
                rss = p.memory_info().rss
            procs.append({
                "pid": pid,
                "name": nm,
                "cpu": round(cpu_pct, 1),
                "mem": round(100.0 * rss / total_mem, 1),
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            PROC_CACHE.pop(pid, None)
    for dead in [k for k in PROC_CACHE if k not in seen]:
        PROC_CACHE.pop(dead, None)
    procs.sort(key=lambda x: (x["cpu"], x["mem"]), reverse=True)
    TOP_CACHE["list"] = procs[:CFG["top_processes"]]
    TOP_CACHE["count"] = len(psutil.pids())
    TOP_CACHE["at"] = time.time()


def top_processes_loop():
    """Thread terpisah untuk scan top-process (B2-1): sampler cuma baca TOP_CACHE."""
    while True:
        try:
            scan_top_processes()
        except Exception as exc:
            print(f"[top] scan gagal: {exc}")
        # tidur bertahap; request_restart me-reset TOP_CACHE (at=0) -> scan segera lagi
        slept = 0.0
        while slept < TOP_REFRESH_S and TOP_CACHE.get("at") != 0.0:
            time.sleep(0.5)
            slept += 0.5


def _link_kind(iface_name, ip):
    """wired = nama interface menandakan USB/Ethernet/RNDIS atau IP di subnet tethering."""
    name = (iface_name or "").upper()
    if any(key in name for key in ("RNDIS", "REMOTE NDIS", "USB", "ETHERNET")):
        return "wired"
    if ip.startswith(("192.168.42.", "192.168.43.", "192.168.137.")):
        return "wired"
    return "wifi"


def net_links():
    """Semua IPv4 non-loopback yang up. Urutan: wired dulu, lalu wifi, urut ip."""
    if psutil is None:
        return []
    try:
        stats = psutil.net_if_stats()
        addrs = psutil.net_if_addrs()
    except Exception:
        return []

    links = []
    for iface, entries in addrs.items():
        st = stats.get(iface)
        if st is not None and not st.isup:
            continue
        for a in entries:
            if getattr(a, "family", None) != socket.AF_INET:
                continue
            ip = getattr(a, "address", "") or ""
            if not ip or ip.startswith("127."):
                continue
            # D9: APIPA (DHCP gagal) & 0.0.0.0 tidak bisa dihubungi dari HP.
            if ip.startswith("169.254.") or ip == "0.0.0.0":
                continue
            links.append({
                "url": "http://%s:%s/" % (ip, CFG["port"]),
                "ip": ip,
                "kind": _link_kind(iface, ip),
                "iface": iface,
                "up": True,
            })
    links.sort(key=lambda l: (0 if l["kind"] == "wired" else 1, l["ip"]))
    return links


def get_lan_ip():
    """IP LAN laptop (untuk ditampilkan di dashboard).

    Urutan: UDP 8.8.8.8 -> interface non-loopback yang up (wired dulu) -> gethostbyname -> "".
    String kosong berarti "tidak diketahui" (bukan 127.0.0.1 yang bohong saat offline).
    """
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.4)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        if ip and not ip.startswith("127."):
            return ip
    except Exception:
        pass

    links = net_links()
    if links:
        return links[0]["ip"]

    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip and not ip.startswith("127."):
            return ip
    except Exception:
        pass

    return ""


# --------------------------------------------------------------------------
# Pencatatan CSV + loop pengambilan sampel
# --------------------------------------------------------------------------
CSV_HEADER = ["waktu", "cpu_C", "cpu_maxcore_C", "cpu_avg_C", "cpu_load_%", "cpu_W",
              "cpu_MHz", "cpu_V", "cpu_tjmax_sisa_C",
              "gpu_C", "gpu_vram_C", "gpu_load_%", "gpu_W", "gpu_W_limit",
              "gpu_MHz", "gpu_pstate", "gpu_throttle",
              "ssd_C", "ssd_life_%", "ram_%", "ram_slot1_C", "ram_slot2_C",
              "ram_slot1_max_C", "ram_slot2_max_C",
              "batt_%", "batt_W", "batt_sehat_%", "net_up_KBps", "net_down_KBps"]


def csv_write(snap):
    os.makedirs(LOG_DIR, exist_ok=True)
    path = os.path.join(LOG_DIR, "sensors-%s.csv" % datetime.now().strftime("%Y%m%d"))
    new = not os.path.exists(path)
    try:
        with open(path, "a", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            if new:
                w.writerow(CSV_HEADER)
            c, g, st, m, b, n = (snap["cpu"], snap["gpu"], snap["storage"],
                                 snap["memory"], snap["battery"], snap["network"])
            slots = m.get("slots") or []
            s0 = slots[0] if len(slots) > 0 else {}
            s1 = slots[1] if len(slots) > 1 else {}
            w.writerow([
                snap["time"],
                fmt(c.get("temp")), fmt(c.get("temp_max_core")), fmt(c.get("temp_avg")),
                fmt(c.get("load")), fmt(c.get("power")), fmt(c.get("clock")),
                fmt(c.get("voltage")), fmt(c.get("distance_to_tjmax")),
                fmt(g.get("temp")), fmt(g.get("temp_mem")), fmt(g.get("load")),
                fmt(g.get("power")), fmt(g.get("power_limit")), fmt(g.get("clock")),
                g.get("pstate") or "", ";".join(g.get("throttle_active") or []),
                fmt(st.get("temp")), fmt(st.get("life")), fmt(m.get("load")),
                fmt(s0.get("temp")), fmt(s1.get("temp")),
                fmt(s0.get("max")), fmt(s1.get("max")),
                fmt(b.get("level")), fmt(b.get("power")), fmt(b.get("health")),
                fmt(n.get("upload")), fmt(n.get("download")),
            ])
    except Exception as exc:
        print(f"[csv] gagal tulis: {exc}")


def fmt(x):
    return "" if x is None else (round(x, 1) if isinstance(x, float) else x)


def history_point(snap):
    c, g, st, m = snap["cpu"], snap["gpu"], snap["storage"], snap["memory"]
    slots = m.get("slots") or []
    fps_val = (snap.get("fps") or {}).get("fps")
    # Saat LHM mati, field LHM di-null-kan supaya grafik tidak menggambar angka
    # basi sebagai nyata (ld/bt/fps tetap nilai baru).
    lhm_ok = (snap.get("source") or {}).get("lhm") is True
    return {
        "t": int(snap["ts"]),
        "cpu": c.get("temp") if lhm_ok else None,
        "gp": g.get("temp") if lhm_ok else None,
        "ss": st.get("temp") if lhm_ok else None,
        "rm": m.get("dimm_temp_max") if lhm_ok else None,
        "ld": c.get("load"),
        "pw": c.get("power") if lhm_ok else None,
        "gpw": g.get("power") if lhm_ok else None,
        "bt": snap["battery"].get("level"),
        "fps": fps_val,
        # suhu tiap slot RAM terpisah, supaya grafik bisa menampilkan keduanya
        "r1": (slots[0].get("temp") if len(slots) > 0 else None) if lhm_ok else None,
        "r2": (slots[1].get("temp") if len(slots) > 1 else None) if lhm_ok else None,
        "vrm": g.get("temp_mem") if lhm_ok else None,
    }


def history_path(ts=None):
    """File log riwayat untuk tanggal LOKAL dari epoch ts (rotasi harian otomatis)."""
    stamp = datetime.fromtimestamp(time.time() if ts is None else ts).strftime("%Y%m%d")
    return os.path.join(LOG_DIR, "history-%s.jsonl" % stamp)


def history_append(point):
    """Tambah satu titik ke file hari ini. Gagal tulis -> log sekali, sampler tetap jalan."""
    if not CFG.get("history_log", True):
        return
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        with open(history_path(point["t"]), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(point, separators=(",", ":")) + "\n")
            fh.flush()
    except Exception as exc:
        if not HISTORY_WARNED["write"]:
            HISTORY_WARNED["write"] = True
            print(f"[history] gagal tulis log riwayat: {exc} (sampler tetap jalan)")


def history_load():
    """Baca riwayat dari disk saat start: file hari ini, lalu kemarin kalau belum cukup.

    Baris korup di-skip, dedupe by t (ambil terakhir), urut by t, ambil MAX_SAMPLES terakhir.
    """
    points = []
    for ts in (time.time(), time.time() - 86400):
        path = history_path(ts)
        if not os.path.exists(path):
            continue
        try:
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        p = json.loads(line)
                    except Exception:
                        continue
                    if isinstance(p, dict) and isinstance(p.get("t"), (int, float)):
                        points.append(p)
        except Exception as exc:
            if not HISTORY_WARNED["load"]:
                HISTORY_WARNED["load"] = True
                print(f"[history] gagal baca {path}: {exc} (mulai dari yang ada)")
            continue
        if len(points) >= MAX_SAMPLES:
            break

    dedup = {}
    for p in points:
        dedup[p["t"]] = p
    ordered = [dedup[t] for t in sorted(dedup)]
    return ordered[-MAX_SAMPLES:]


def sampler():
    last_csv = 0.0
    while True:
        # interval dibaca TIAP putaran (bukan sekali di awal) supaya perubahan
        # poll_seconds di config.json langsung berlaku setelah restart.
        interval = max(0.5, float(CFG.get("poll_seconds", 1)))
        t0 = time.time()
        try:
            snap = build_snapshot()
            point = history_point(snap)
            with STATE_LOCK:
                STATE["latest"] = snap
                STATE["history"].append(point)
                STATE["lhm_ok"] = snap["source"].get("lhm", False)
                STATE["lhm_error"] = snap["source"].get("lhm_error")
                STATE["count"] += 1
            history_append(point)
            with SAMPLE_COND:
                SAMPLE_SEQ["n"] += 1
                SAMPLE_COND.notify_all()
            if CFG.get("csv_log") and (t0 - last_csv) >= CFG.get("csv_interval_seconds", 15):
                csv_write(snap)
                last_csv = t0
        except Exception as exc:
            print(f"[sampler] error: {exc}")
        time.sleep(max(0.15, interval - (time.time() - t0)))


# --------------------------------------------------------------------------
# HTTP server
# --------------------------------------------------------------------------
DASHBOARD_PATH = os.path.join(BASE, "dashboard.html")


def request_shutdown(also_lhm=True):
    """Jadwalkan pematian: server berhenti, lalu LibreHardwareMonitor ditutup.

    Dijalankan di thread terpisah supaya respons HTTP sempat terkirim dulu -
    kalau tidak, HP akan melihat koneksi terputus tanpa penjelasan.
    """
    def _worker():
        time.sleep(0.6)  # beri waktu respons keluar
        print("[shutdown] diminta dari dashboard web - menghentikan server...")
        if also_lhm and os.name == "nt":
            try:
                subprocess.Popen(
                    ["powershell.exe", "-NoProfile", "-Command",
                     "$h=(Get-Process LibreHardwareMonitor -ErrorAction SilentlyContinue | "
                     "Measure-Object).Count; if($h -gt 0){ Start-Process -Verb RunAs "
                     "-FilePath 'cmd.exe' -ArgumentList '/c','taskkill /IM "
                     "LibreHardwareMonitor.exe /F' -WindowStyle Hidden -Wait }"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception as exc:
                print(f"[shutdown] gagal menutup LHM: {exc}")
        time.sleep(1.0)
        os._exit(0)

    if not SHUTDOWN_STATE["requested"]:
        SHUTDOWN_STATE["requested"] = True
        SHUTDOWN_STATE["at"] = time.time()
        threading.Thread(target=_worker, daemon=True).start()
    return True


def request_restart():
    """Mulai ulang pembacaan sensor DI DALAM proses yang sama.

    Kenapa tidak meluncurkan proses baru:
      - python.exe selalu membuat jendela console baru di Windows, jadi
        muncul jendela hitam yang buka-tutup (mengganggu).
      - Proses baru harus berebut port 8765 dengan proses lama; kalau
        waktunya tidak pas, proses baru gagal bind dan server mati total.

    Cara ini bebas dari dua masalah itu: proses tetap satu, port tetap
    dipegang, jendela console tidak berubah. Yang di-reset hanya keadaan
    di memori - cache sensor, riwayat grafik, penghitung sampel - lalu
    konfigurasi dibaca ulang dan sampler mengisi dari nol.
    """
    global CFG, MAX_SAMPLES

    with STATE_LOCK:
        STATE["latest"] = None
        STATE["history"].clear()
        STATE["lhm_ok"] = False
        STATE["lhm_error"] = None
        STATE["count"] = 0
        STATE["started"] = time.time()

    # buang semua cache supaya benar-benar dibaca ulang
    PROC_CACHE.clear()
    NET_STATE.clear()
    NV_CACHE["at"] = 0.0
    NV_CACHE["static"] = None
    TOP_CACHE["at"] = 0.0
    TOP_CACHE["list"] = []
    TOP_CACHE["count"] = None
    SLOT_CACHE["at"] = 0.0
    SLOT_CACHE["info"] = None

    # baca ulang config.json (jadi ubah pengaturan pun cukup pakai restart)
    was_shutdown = SHUTDOWN_STATE["requested"]
    CFG = load_config()
    MAX_SAMPLES = int(CFG["history_minutes"] * 60 / max(1, CFG["poll_seconds"]))
    # D10: riwayat dimuat ulang dari disk — AC 3 berlaku juga untuk tombol Restart.
    try:
        restored = history_load()
    except Exception:
        restored = []
    STATE["history"] = deque(restored, maxlen=MAX_SAMPLES)

    print("[restart] keadaan direset: cache dibuang, riwayat dimuat ulang dari disk (%d titik), "
          "config dibaca ulang (interval %ss)." % (len(restored), CFG["poll_seconds"]))
    SHUTDOWN_STATE["requested"] = was_shutdown
    SHUTDOWN_STATE["at"] = time.time()
    return True


def live_payload():
    """Payload /api/live (dipakai juga oleh event 'sample' di SSE — satu skema data)."""
    with STATE_LOCK:
        latest = STATE["latest"]
        lhm_ok = STATE["lhm_ok"]
        lhm_err = STATE["lhm_error"]
        count = STATE["count"]
    return {
        "ok": latest is not None,
        "lhm": lhm_ok,
        "lhm_error": lhm_err,
        "samples": count,
        "config": {"port": CFG["port"], "poll_seconds": CFG["poll_seconds"],
                   "history_minutes": CFG["history_minutes"],
                   "bands": CFG["bands"],
                   "allow_shutdown": bool(CFG.get("allow_shutdown", True))},
        "control_token": CONTROL_TOKEN,
        "data": latest,
    }


class MonitorServer(ThreadingHTTPServer):
    """ThreadingHTTPServer yang tenang saat klien memutus koneksi keep-alive.

    AbortController 1500 ms / tab ditutup memicu ConnectionResetError yang
    dicetak socketserver sebagai traceback; itu normal, bukan error server.
    """

    daemon_threads = True

    def server_bind(self):
        # Windows: SO_REUSEADDR justru mengizinkan dua proses bind port yang sama
        # (dua sampler menulis logs/history-*.jsonl yang sama). Pakai exclusive.
        if os.name == "nt" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.allow_reuse_address = False
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def handle_error(self, request, client_address):
        exc = sys.exc_info()[1]
        if isinstance(exc, (ConnectionResetError, BrokenPipeError, ConnectionAbortedError)):
            return
        if isinstance(exc, OSError) and getattr(exc, "winerror", None) in (10053, 10054, 10058):
            return
        super().handle_error(request, client_address)


# --- USB / adb (kontrak: docs/architecture-ui.md §1.2–1.4) ---------------
USB_LOCK = threading.Lock()
ADB_SDK_PATH = r"C:\Users\sevar\AppData\Local\Android\Sdk\platform-tools\adb.exe"
USB_TIMEOUT_S = 6


def find_adb():
    """env LM_ADB_PATH = override otoritatif; kalau di-set tapi file tidak ada -> None."""
    env = os.environ.get("LM_ADB_PATH")
    if env:
        return env if os.path.isfile(env) else None
    if os.path.isfile(ADB_SDK_PATH):
        return ADB_SDK_PATH
    return shutil.which("adb")


def run_adb(exe, args, timeout=USB_TIMEOUT_S):
    """-> (rc | None, stdout, stderr). rc None = timeout/OSError, stderr berisi pesannya."""
    try:
        p = subprocess.run([exe, *args], capture_output=True, text=True, errors="replace",
                           timeout=timeout,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return p.returncode, p.stdout or "", p.stderr or ""
    except subprocess.TimeoutExpired:
        return None, "", f"adb tidak menjawab (timeout {timeout} dtk)"
    except OSError as exc:
        return None, "", f"adb gagal dijalankan: {exc}"


def _first_line(text):
    for line in (text or "").splitlines():
        if line.strip():
            return line.strip()
    return ""


def _adb_err(rc, out, err):
    return _first_line(err) or _first_line(out) or f"exit {rc}"


def parse_adb_devices(text):
    """-> (state, serial). Prioritas device > unauthorized > offline > none."""
    found = {"device": None, "unauthorized": None, "offline": None}
    for line in (text or "").splitlines():
        line = line.strip()
        if not line or line.startswith("*") or line.startswith("List of devices"):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        serial, state = parts[0], parts[1]
        # serial dipakai sebagai argumen `-s`; baris berawalan '-' diabaikan (jangan jadi flag)
        if serial.startswith("-") or state not in found or found[state] is not None:
            continue
        found[state] = serial
    for state in ("device", "unauthorized", "offline"):
        if found[state]:
            return state, found[state]
    return "none", None


def _usb_devices():
    """-> (adb | None, state, serial, error | None). error None = `adb devices` sukses."""
    adb = find_adb()
    if not adb:
        return None, "none", None, "adb tidak ditemukan"
    rc, out, err = run_adb(adb, ["devices"])
    if rc is None:
        return adb, "none", None, err
    if rc != 0:
        return adb, "none", None, "adb gagal: " + _adb_err(rc, out, err)
    state, serial = parse_adb_devices(out)
    return adb, state, serial, None


def usb_connect():
    with USB_LOCK:
        adb, state, serial, err = _usb_devices()
        if not adb:
            return {"ok": False, "state": "none", "serial": None, "adb_found": False, "error": err}
        if err:
            return {"ok": False, "state": state, "serial": serial, "adb_found": True, "error": err}
        if state != "device":
            msg = {
                "unauthorized": "HP belum diizinkan (tekan Allow di HP)",
                "offline": "HP offline — cabut lalu colok ulang kabel USB",
            }.get(state, "HP belum terdeteksi")
            return {"ok": False, "state": state, "serial": serial, "adb_found": True, "error": msg}
        rc, out, rerr = run_adb(adb, ["-s", serial, "reverse", "tcp:8765", "tcp:8765"])
        if rc == 0:
            return {"ok": True, "state": state, "serial": serial, "adb_found": True, "error": None}
        msg = rerr if rc is None else "adb reverse gagal: " + _adb_err(rc, out, rerr)
        return {"ok": False, "state": state, "serial": serial, "adb_found": True, "error": msg}


def usb_status():
    """Read-only: hanya `adb devices` + `adb reverse --list`."""
    adb, state, serial, err = _usb_devices()
    if not adb:
        return {"ok": False, "adb_found": False, "state": "none", "serial": None,
                "reverse_active": False, "error": err}
    if err:
        return {"ok": False, "adb_found": True, "state": state, "serial": serial,
                "reverse_active": False, "error": err}
    rc, out, rerr = run_adb(adb, ["reverse", "--list"])
    if rc is None:
        return {"ok": False, "adb_found": True, "state": state, "serial": serial,
                "reverse_active": False, "error": rerr}
    if rc != 0:
        return {"ok": False, "adb_found": True, "state": state, "serial": serial,
                "reverse_active": False, "error": "adb gagal: " + _adb_err(rc, out, rerr)}
    active = any("tcp:8765 tcp:8765" in line for line in out.splitlines())
    return {"ok": True, "adb_found": True, "state": state, "serial": serial,
            "reverse_active": active, "error": None}


class Handler(BaseHTTPRequestHandler):
    server_version = "LaptopMonitor/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt_str, *args):
        if os.environ.get("LM_VERBOSE"):
            super().log_message(fmt_str, *args)

    def _send(self, body, ctype="application/json; charset=utf-8", code=200):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _sse_stream(self):
        """GET /api/stream: satu event 'sample' per sampel baru + heartbeat komentar.

        Tanpa Content-Length dan pakai Connection: close -> framing sah untuk
        BaseHTTPRequestHandler (tidak ada chunked otomatis). Tidak pegang
        STATE_LOCK saat menulis socket.
        """
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.send_header("X-Accel-Buffering", "no")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.close_connection = True

        heartbeat = max(1.0, float(CFG.get("stream_heartbeat_seconds", 15)))
        try:
            self.wfile.write(b"retry: 2000\n\n")
            self.wfile.flush()
            last_seq = -1
            last_write = time.time()
            while True:
                with SAMPLE_COND:
                    if SAMPLE_SEQ["n"] == last_seq:
                        SAMPLE_COND.wait(timeout=min(heartbeat, 5.0))
                    seq = SAMPLE_SEQ["n"]
                now = time.time()
                if seq != last_seq:
                    last_seq = seq
                    data = json.dumps(live_payload())
                    self.wfile.write(("event: sample\ndata: %s\n\n" % data).encode("utf-8"))
                    self.wfile.flush()
                    last_write = now
                elif now - last_write >= heartbeat:
                    self.wfile.write(b": ping\n\n")
                    self.wfile.flush()
                    last_write = now
        except (BrokenPipeError, ConnectionResetError, OSError):
            return

    def do_OPTIONS(self):
        """Preflight untuk permintaan kontrol (dipakai browser saat header khusus)."""
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Control-Token")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        path = self.path.split("?")[0]
        if path not in ("/api/shutdown", "/api/restart", "/api/usb/connect"):
            return self._send(json.dumps({"error": "not found"}), code=404)

        if not CFG.get("allow_shutdown", True):
            return self._send(json.dumps({
                "ok": False, "error": "fitur kontrol dimatikan di config.json (allow_shutdown=false)"
            }), code=403)

        # Dua lapis pengaman terhadap CSRF:
        #  1. header X-Control-Token harus cocok dengan token proses ini
        #  2. Content-Type harus application/json -> memaksa preflight,
        #     sehingga form HTML dari situs lain tidak bisa memicunya
        token = self.headers.get("X-Control-Token") or ""
        ctype = (self.headers.get("Content-Type") or "").lower()
        if not secrets.compare_digest(token, CONTROL_TOKEN):
            return self._send(json.dumps({"ok": False, "error": "token salah"}), code=403)
        if "application/json" not in ctype:
            return self._send(json.dumps({"ok": False, "error": "content-type harus application/json"}), code=415)

        try:
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length).decode("utf-8", "replace") if length else "{}"
            payload = json.loads(body or "{}")
        except Exception:
            payload = {}

        if path == "/api/usb/connect":
            return self._send(json.dumps(usb_connect()))

        if path == "/api/restart":
            request_restart()
            return self._send(json.dumps({
                "ok": True, "action": "restart",
                "message": "server dimulai ulang",
                "wait_seconds": 4,
            }))

        also_lhm = bool(payload.get("lhm", True))
        request_shutdown(also_lhm=also_lhm)
        return self._send(json.dumps({
            "ok": True, "action": "shutdown",
            "message": "sistem dimatikan" + (" (termasuk LibreHardwareMonitor)" if also_lhm else ""),
            "lhm": also_lhm,
        }))

    def do_GET(self):
        path = self.path.split("?")[0]
        with STATE_LOCK:
            latest = STATE["latest"]
            hist = list(STATE["history"])
            lhm_ok = STATE["lhm_ok"]
            lhm_err = STATE["lhm_error"]
            count = STATE["count"]
        if path in ("/", "/index.html"):
            try:
                with open(DASHBOARD_PATH, encoding="utf-8") as fh:
                    return self._send(fh.read(), "text/html; charset=utf-8")
            except Exception as exc:
                return self._send(f"<h1>dashboard.html tidak terbaca</h1><pre>{html.escape(str(exc))}</pre>",
                                  "text/html; charset=utf-8", 500)
        if path in ("/favicon.ico", "/icon-192.png", "/icon-512.png"):
            name, ctype = {"/favicon.ico": ("icon.ico", "image/x-icon"),
                           "/icon-192.png": ("icon-192.png", "image/png"),
                           "/icon-512.png": ("icon-512.png", "image/png")}[path]
            try:
                with open(os.path.join(BASE, "logo", name), "rb") as fh:
                    return self._send(fh.read(), ctype)
            except OSError:
                return self._send("", "text/plain; charset=utf-8", 404)
        if path == "/api/stream":
            return self._sse_stream()
        if path == "/api/links":
            links = net_links()
            host = (self.headers.get("Host") or "").strip()
            host_ip = host.rsplit(":", 1)[0] if ":" in host else host
            current = next((l for l in links if l["ip"] == host_ip), None)
            return self._send(json.dumps({"links": links, "current": current}))
        if path == "/api/usb/status":
            return self._send(json.dumps(usb_status()))
        if path == "/api/live":
            return self._send(json.dumps(live_payload()))
        if path == "/api/history":
            return self._send(json.dumps({"history": hist}))
        if path == "/api/health":
            return self._send(json.dumps({"ok": True, "lhm": lhm_ok, "samples": count,
                                          "uptime_s": int(time.time() - STATE["started"])}))
        if path == "/healthz":
            return self._send("ok", "text/plain; charset=utf-8")
        return self._send(json.dumps({"error": "not found"}), code=404)


def main():
    if psutil is None:
        print("PERINGATAN: psutil tidak terpasang -> info proses/disk terbatas.")
        print("Install: .venv\\Scripts\\python.exe -m pip install psutil")
    host = CFG.get("bind", "0.0.0.0")
    port = int(CFG.get("port", 8765))
    # B-C: bind dulu, baru sampler — kalau bind gagal jangan ada sampel yang ditulis.
    try:
        srv = MonitorServer((host, port), Handler)
    except OSError as exc:
        print(f"GAGAL bind {host}:{port} -> {exc}", flush=True)
        print("Port mungkin sudah dipakai. Ubah 'port' di config.json.", flush=True)
        os._exit(1)
    restored = history_load()
    if restored:
        with STATE_LOCK:
            STATE["history"].extend(restored)
        print(f"[history] {len(restored)} titik riwayat dimuat dari logs/history-*.jsonl")
    threading.Thread(target=sampler, daemon=True).start()
    threading.Thread(target=top_processes_loop, daemon=True).start()
    ip = get_lan_ip()
    print("=" * 58)
    print("  LAPTOP MONITOR aktif")
    print(f"  Di laptop  : http://127.0.0.1:{port}")
    print(f"  Dari HP    : http://{ip}:{port}   <-- buka ini di HP")
    print(f"  Sumber LHM : {CFG['lhm_url']}")
    print(f"  Interval   : {CFG['poll_seconds']}s | riwayat {CFG['history_minutes']} menit")
    print("=" * 58)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nberhenti...")


if __name__ == "__main__":
    main()
