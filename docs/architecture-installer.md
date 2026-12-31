# ARCHITECTURE-INSTALLER — Kontrak `Miteru.bat` ↔ `miteru\miteru.ps1`, state machine 0–6, menu ↔ API, UAC/shortcut

Project: `C:\Ouput Shiro\Monitoring\Project` (git, HEAD `5d72250`) · `server.py` **tidak berubah** (B1 audit: 0 perubahan)
SSOT: `docs/brief-installer-miteru.md` · Rencana: `docs/plan-installer.md` (revisi r1, D1–D18) · UI: `docs/ui-spec-installer.md` (359 baris)
**Erratum launcher (27 Des 2026):** launcher di repo sekarang **`Miteru.exe`** (dari `miteru\Miteru.cs`, 193.024 B; argumen diteruskan ke `miteru\miteru.ps1`) — **`Miteru.bat` sudah tidak ada**. Semua penyebutan `Miteru.bat` di dokumen ini dibaca `Miteru.exe` (shortcut target `Miteru.exe`, QA pakai `Miteru.exe -NoPause`). Lihat juga erratum di `ui-spec-installer.md`.

Dokumen ini kontrak fase 2 untuk `@kaze_frontend` (F1–F4) dan QA (Q1–Q5). Fakta di §0 diverifikasi langsung di mesin ini (27 Des 2026).

**Keputusan bos (fase 2) — mengikat QA:**
1. **Python ≥ 3.10 OK**, jangan pin 3.13 ketat (D4 tetap: winget `Python.Python.3.13` hanya jalur instalasi baru, fallback python.org 3.13.3).
2. **JANGAN jalankan `winget install` / installer python.org di mesin bos.** Jalur "Python belum ada" (D5) tetap ada di `miteru.ps1`, QA tidak menguji → catat di Q5 "belum teruji".
3. **Hapus rule firewall butuh admin → tidak diuji.** QA cukup uji jalur "rule sudah ada → skip"; jalur UAC ditolak dinilai dari kode (tidak dijalankan).
4. **Gaya menu 9router tidak ada filenya** → pakai gaya D16 (`ui-spec-installer.md`): kotak ASCII `====`/`|`, judul Miteru, pilihan 1/2, ASCII-safe, ≤78 kolom.

---

## 0. Fakta terverifikasi

| Hal | Nilai nyata |
|---|---|
| Root project | `C:\Ouput Shiro\Monitoring\Project` — **path ber-spasi** → semua argumen wajib di-quote |
| PowerShell | **5.1.26100.10248** (Windows PowerShell bawaan) — `Start-Process`, `Expand-Archive`, `Invoke-RestMethod`, `Invoke-WebRequest -UseBasicParsing`, `WScript.Shell` COM tersedia |
| `server.py` | 1.891 baris / 83.682 B; `request_shutdown(also_lhm=True)` baris **1445-1472**; `/api/links` **1836-1841**; `/api/health` **1848-1850**; banner `Dari HP` baris **1880**; port dari `config.json` (`port: 8765`, `bind: 0.0.0.0`) |
| `request_shutdown` | worker thread: `sleep 0.6` → (kalau `also_lhm` & Windows) PowerShell `Start-Process -Verb RunAs -FilePath cmd.exe -ArgumentList '/c','taskkill /IM LibreHardwareMonitor.exe /F' -WindowStyle Hidden -Wait` → `sleep 1.0` → `os._exit(0)`. **Prompt UAC muncul tiap Matikan** selama LHM jalan; ditolak → server tetap exit, LHM hidup |
| `/api/health` | `{"ok": true, "lhm": <bool>, "samples": <int>, "uptime_s": <int>}` — `ok:true` tetap keluar walau `lhm:false` |
| `/api/links` | `{"links": [{"url":"http://<ip>:8765/","ip":"<ip>","kind":"wifi"\|"wired","iface":"Wi-Fi","up":true}], "current": <link>\|null}` — `net_links()` sudah membuang loopback/APIPA/`0.0.0.0` dan hanya interface up, urut wired dulu; dari localhost `Host=127.0.0.1` → **`current` selalu `null`** |
| `.venv` | ADA — Python **3.14.9** + psutil **7.2.2** (`import psutil` OK) |
| Python sistem | `py -3` → `C:\Users\sevar\AppData\Local\Python\pythoncore-3.14-64\python.exe` = **3.14.3** (beda patch dari `.venv` 3.14.9 — tidak masalah, D4 terima ≥3.10); `winget` **v1.30.320** ADA |
| LHM | `LibreHardwareMonitor\LibreHardwareMonitor.exe` ADA; `lhm.zip` 6.6 MB ADA di root (**struktur datar**, gitignored); **manifest exe = `requireAdministrator`** (string ada 2× di biner) → start wajib `-Verb RunAs` (UAC sekali) |
| Firewall | rule `Laptop Monitor Dashboard` SUDAH ADA (In, TCP 8765, Any) |
| Desktop | `[Environment]::GetFolderPath('Desktop')` → `C:\Users\sevar\OneDrive\Desktop` (3 `.lnk` lama); **jangan hardcode** |
| `launcher/` | ADA 3 bat lama (target `git rm -r launcher` di F3); `run-monitor.bat`, `cek-status.bat`, `stop-monitor.bat`, `kabel-adb.ps1` **tetap** |
| `Miteru.bat`, `miteru\` | **BELUM ADA** (dibuat F1) |
| `.gitignore` | sudah punya `logs/`, `.venv/`, `LibreHardwareMonitor/`, `lhm.zip` → tidak perlu diubah untuk installer |

---

## 1. A1 — Kontrak `Miteru.bat` ↔ `miteru\miteru.ps1`

### 1.1 `Miteru.bat` (shim 3 baris, D1)

```bat
@echo off
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0miteru\miteru.ps1" %*
```

- `%~dp0` berakhir `\` → path jadi `"C:\Ouput Shiro\Monitoring\Project\miteru\miteru.ps1"` (quote wajib karena spasi).
- `%*` meneruskan argumen (QA bisa `Miteru.bat -NoPause`); user dobel-klik = tanpa argumen.
- Exit code: cmd mewariskan `%ERRORLEVEL%` dari `powershell` → `exit /b` tidak perlu. **0 = sukses, 1 = gagal**.
- `chcp 65001` → UTF-8 (pesan tetap ASCII-safe, D16).

### 1.2 `miteru\miteru.ps1` — parameter & lokasi

```powershell
param([switch]$NoPause)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot      # C:\Ouput Shiro\Monitoring\Project
```

| Item | Kontrak |
|---|---|
| Argumen | `-NoPause` opsional: lewati `Read-Host` di jalur gagal/mutex (untuk QA & otomasi). Tanpa flag = tunggu Enter (jendela dobel-klik tidak langsung ketutup) |
| Root | `Split-Path -Parent $PSScriptRoot` — **jangan** `Get-Location` (WorkingDirectory bisa beda) |
| `logs\` | dibuat kalau belum ada (`New-Item -ItemType Directory -Force`) |
| Log setup | `logs\miteru-setup.log` — tiap baris `Write-Host` juga di-append `[yyyy-MM-dd HH:mm:ss] <baris>` (ASCII, tanpa ANSI). Helper `Write-Log` |
| Log server | `logs\miteru-server.log` (stdout) + `logs\miteru-server.err` (stderr) — di-truncate tiap start; kalau gagal (locked) → `logs\miteru-server-<yyyyMMdd-HHmmss>.log/.err` dan path aktual dipakai untuk ekor log |
| Mutex | `New-Object System.Threading.Mutex($false, 'Global\MiteruSetup')`; `WaitOne(0)` gagal → print `Miteru sudah jalan di jendela lain.` → tunggu Enter (kecuali `-NoPause`) → **exit 0** (idempoten, bukan error) |
| Exit 0 | menu keluar normal: server mati (Matikan dari web) / Ctrl+C / mutex skip |
| Exit 1 | semua jalur gagal: Python gagal dipasang, venv/psutil gagal, LHM gagal diunduh/ekstrak, port 8765 dipakai program lain, server gagal start/health timeout |
| Jalur gagal | 3 baris (apa / detail / tindakan) + `Tekan Enter untuk menutup jendela ini.` (kecuali `-NoPause`) → `exit 1`. Semua jalur gagal lewat helper `Fail($apa,$detail,$tindakan)` |
| Ctrl+C | `try { … } finally { if ($proc -and -not $proc.HasExited) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue } }` — server tidak boleh jadi proses yatim. LHM **tidak** dimatikan (D2) |

---

## 2. A2 — State machine langkah 0–6

Label console: `[1/6]` … `[6/6]` untuk 6 langkah (Python, venv, LHM, firewall, LHM start, server); langkah 0 diam (pre-check). Semua langkah **idempoten**: kondisi sudah terpenuhi → print `[OK] <ringkas> — dilewati` tanpa aksi.

| Langkah | Cek kondisi | Aksi kalau belum | Pesan sukses | Gagal → |
|---|---|---|---|---|
| **0** pre-check | `WaitOne(0)` mutex; TCP `127.0.0.1:8765` listen? | (a) mutex gagal → pesan + exit 0. (b) port listen → `GET /api/health` 2 dtk: JSON `ok:true` → `[OK] Server sudah jalan` → **lompat ke MENU** (skip 1–6); bukan JSON Miteru / non-200 → `Fail("Port 8765 dipakai program lain", …, "Tutup program itu atau ubah port di config.json")` exit 1 | `[OK] …` | exit 1 (port bentrok) |
| **1** Python (D4/D5) | kandidat berurutan: `py -3 -c "import sys;print(sys.executable)"` → `python -c …` → `python3 -c …` → glob `%LOCALAPPDATA%\Programs\Python\Python3*\python.exe`, `C:\Program Files\Python3*\python.exe`, `%LOCALAPPDATA%\Python\pythoncore-3*\python.exe`. **Tolak** path `…\WindowsApps\python*.exe` dan `…\AppData\Local\hermes\…`; terima **≥ 3.10** (cek `sys.version_info`) | (a) `winget` ada → `winget install -e --id Python.Python.3.13 --silent --accept-package-agreements --accept-source-agreements --disable-interactivity` (timeout 5 mnt). (b) gagal / winget tidak ada → unduh `https://www.python.org/ftp/python/3.13.3/python-3.13.3-amd64.exe` ke `%TEMP%\miteru\` (TLS 1.2, `Invoke-WebRequest -UseBasicParsing`) → jalankan `/quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1` → tunggu exit 0. **Setelah keduanya: scan ulang D4** (PATH jendela ini belum tentu ikut) | `[OK] Python 3.x.y — <path>` | unduh gagal/offline → `Fail("Tidak bisa mengunduh Python (offline?)", …, "Sambungkan internet lalu jalankan Miteru lagi.")` exit 1; install gagal → `Fail("Python gagal dipasang", <exit code>, …)` exit 1 |
| **2** venv + psutil (D6) | `.venv\Scripts\python.exe` ada **dan** `.venv\Scripts\python.exe -c "import psutil"` exit 0 → skip | (a) exe ada tapi psutil hilang → `.venv\Scripts\python.exe -m pip install --disable-pip-version-check psutil`. (b) exe hilang/rusak → hapus `.venv`, `<python> -m venv .venv`, lalu pip install psutil. Jangan upgrade pip | `[OK] .venv siap (psutil 7.x)` | pip gagal (offline) → `Fail("Gagal memasang psutil", <3 baris stderr terakhir>, "Cek internet lalu jalankan Miteru lagi.")` exit 1; venv tetap ada untuk run berikutnya |
| **3** LHM (D7) | `LibreHardwareMonitor\LibreHardwareMonitor.exe` ada → skip | (a) `lhm.zip` di root ada → `Expand-Archive -Force` ke `LibreHardwareMonitor\`. (b) tidak ada / ekstrak gagal → unduh `https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases/download/v0.9.6/LibreHardwareMonitor.zip` ke `%TEMP%\miteru\lhm.zip` (TLS 1.2) → ekstrak. **Verifikasi** exe ada; kalau zip berisi folder di dalam → cari `LibreHardwareMonitor.exe` rekursif dan pindahkan isinya ke `LibreHardwareMonitor\` | `[OK] LibreHardwareMonitor v0.9.6` | unduh/ekstrak gagal → `Fail("Gagal mengunduh LibreHardwareMonitor", "<pesan> — URL rilis: …/releases (v0.9.6), tujuan: <root>\LibreHardwareMonitor", "Sambungkan internet lalu jalankan Miteru lagi.")` exit 1 (jangan lanjut tanpa LHM) |
| **4** firewall (D8) | `netsh advfirewall firewall show rule name="Laptop Monitor Dashboard"` → **`$LASTEXITCODE -eq 0`** (jangan parse teks — lokalized) | `Start-Process powershell -Verb RunAs -Wait -PassThru -ArgumentList '-NoProfile','-Command','New-NetFirewallRule -DisplayName "Laptop Monitor Dashboard" -Direction Inbound -Protocol TCP -LocalPort 8765 -Action Allow -Profile Any'` | `[OK] Aturan firewall ada` / `[OK] Aturan firewall ditambahkan` | UAC ditolak / exit ≠ 0 → **warning** `[!] Aturan firewall tidak ditambahkan — HP mungkin tidak bisa membuka. Monitoring tetap jalan di laptop.` → **lanjut** (bukan exit) |
| **5** LHM start (D9, **revisi F4**: manifest exe = `requireAdministrator`) | TCP `127.0.0.1:8085` listen? → skip | `Start-Process -FilePath <root>\LibreHardwareMonitor\LibreHardwareMonitor.exe -WorkingDirectory <root>\LibreHardwareMonitor -Verb RunAs` (**wajib `-Verb RunAs`** — tanpa itu UAC nyangkut ±2 mnt lalu ditolak; tray app, UAC **sekali**). Kalau `Start-Process` throw (UAC ditolak) → **langsung W2 tanpa menunggu 20 dtk**, lanjut ke langkah 6. Kalau lancar → poll TCP 8085 tiap 1 dtk maks **20 dtk** | `[OK] port 8085 siap` | timeout → warning W2 `[!] LHM belum membuka port 8085 setelah 20 dtk.` + `Dashboard akan mencoba lagi sendiri.` → **lanjut** |
| **6** server (D2/D10) | `$proc` belum ada (kecuali lompat dari langkah 0) | truncate `logs\miteru-server.log/.err` (fallback timestamp); `Start-Process -FilePath <root>\.venv\Scripts\python.exe -ArgumentList '-u','server.py' -WorkingDirectory <root> -NoNewWindow -PassThru -RedirectStandardOutput <log> -RedirectStandardError <err>`; poll `GET http://127.0.0.1:8765/api/health` (`-TimeoutSec 2`) tiap 1 dtk maks **15 dtk** sampai HTTP 200 + `ok -eq $true` | `[OK] Server jalan — http://127.0.0.1:8765`; kalau `lhm -eq $false` → warning `[!] LHM belum mengirim data` (lanjut) | timeout / `$proc.HasExited` → ekor 15 baris terakhir `.log` + `.err` → `Fail("Server gagal start", …, "Lihat logs\miteru-server.err")` exit 1 |

Urutan wajib: **0 → 1 → 2 → 3 → 4 → 5 → 6 → MENU**. Langkah 5 sebelum 6 (D10: `ok:true` keluar walau LHM belum siap, jadi LHM harus distart dulu).

**`-u` wajib** di `-ArgumentList` server (D2, verified Kage: tanpa `-u` stdout block-buffered → log 0 B; dengan `-u` banner + `Dari HP` langsung ada). Tanpa `-u`, ekor log & fallback menu 2 kosong.

---

## 3. A3 — Server di console yang sama (keputusan D2)

| Pertanyaan | Keputusan |
|---|---|
| `-NoNewWindow` vs jendela terpisah | **`-NoNewWindow` + `-RedirectStandardOutput/-RedirectStandardError`** (file beda; PS 5.1 menolak file sama untuk dua stream). Server menempel di console Miteru; menu hidup di jendela yang sama |
| Ctrl+C di menu | CTRL_C_EVENT sampai ke python (console sama) → server berhenti; `finally` PS `Stop-Process` kalau masih hidup → **tidak ada `server.py` yatim** |
| Tutup jendela (X) | Windows menutup console → semua proses terikat mati (server ikut) |
| Matikan dari web | `request_shutdown(also_lhm=True)`: sleep 0.6 → RunAs `taskkill /IM LibreHardwareMonitor.exe /F` (UAC) → sleep 1.0 → `os._exit(0)` → server exit ±1.6 dtk setelah POST. Menu mendeteksi `$proc.HasExited` → `Server berhenti.` → exit 0 |
| LHM | tray app, manifest `requireAdministrator` → distart dengan `-Verb RunAs` (UAC sekali tiap LHM belum jalan); **dibiarkan hidup** saat Miteru keluar (D2). Run berikutnya: langkah 5 lihat 8085 listen → skip. Dimatikan hanya oleh Matikan di web (kalau UAC disetujui) |
| Menu tahu server mati | jangan `Read-Host` blocking. Loop: `Start-Sleep -Milliseconds 200` → `$proc.Refresh()`; kalau `$proc.HasExited` → `Server berhenti.` exit 0; kalau `[Console]::KeyAvailable` → baca key, `1`/`2` aksi, key lain → cetak ulang menu. Cek `HasExited` efektif ≤ 1 dtk |
| Server mati di tengah langkah 6 | health poll gagal → ekor log → exit 1 |

---

## 4. A4 — Kontrak MENU ↔ API

### 4.1 Sumber data

| Endpoint | Bentuk respons | Dipakai untuk | Aturan |
|---|---|---|---|
| `GET /api/health` | `{"ok":true,"lhm":false,"samples":1,"uptime_s":4}` | langkah 0 (deteksi server Miteru) + langkah 6 (tunggu siap) | HTTP **200** + JSON `ok -eq $true` = server Miteru hidup. `lhm:false` → warning `[!] LHM belum mengirim data`, **bukan** gagal. Non-JSON / non-200 di port yang listen → "Port 8765 dipakai program lain" |
| `GET /api/links` | `{"links":[{"url":"http://192.168.100.20:8765/","ip":"192.168.100.20","kind":"wifi","iface":"Wi-Fi","up":true}],"current":null}` | menu `2` | Cetak **`links[].url`** apa adanya (sudah `http://<ip>:8765/`, tanpa loopback/APIPA, urut wired dulu). `current` dari localhost **selalu `null`** → **jangan** andalkan untuk tanda `(ini)`; kalau `current` tidak null (tidak terjadi dari localhost) tandai `(ini)` di link yang `ip`-nya sama. `links` kosong → `Tidak ada jaringan LAN (Wi-Fi mati?)` |
| `logs\miteru-server.log` | baris banner `  Dari HP    : http://<ip>:8765   <-- buka ini di HP` | fallback menu `2` kalau `/api/links` gagal | Regex: `Dari HP\s*:\s*(http://\S+)` → cetak URL; butuh `-u` (D2). Kalau tetap kosong → `Tidak ada jaringan LAN (Wi-Fi mati?)` |

### 4.2 Aksi menu

| Pilihan | Aksi | Setelah |
|---|---|---|
| `1` | `Start-Process "http://127.0.0.1:8765"` (browser default) | kembali ke menu |
| `2` | `Invoke-RestMethod http://127.0.0.1:8765/api/links -TimeoutSec 2` → cetak tiap `url`; gagal → fallback log; kosong → pesan | kembali ke menu |
| lainnya / kosong / Enter | cetak ulang menu (jangan crash) | — |
| server mati | `Server berhenti.` | exit 0 |

Menu **tidak punya opsi Matikan** (brief: Matikan dari web). Footer: berhenti lewat Matikan di web / Ctrl+C. Format wireframe & copy persis `docs/ui-spec-installer.md` (ASCII murni, ≤78 kolom, tanpa `Clear-Host`/spinner/beep, warna White/Gray/Cyan/Green/Yellow/Red saja).

---

## 5. A5 — UAC / firewall / shortcut / `launcher/` + risiko

### 5.1 Firewall (D8)
- Cek: `netsh advfirewall firewall show rule name="Laptop Monitor Dashboard"` → `$LASTEXITCODE -eq 0`. Jangan grep teks (output lokalized).
- Tambah: `Start-Process powershell -Verb RunAs -Wait -PassThru -ArgumentList '-NoProfile','-Command','New-NetFirewallRule -DisplayName "Laptop Monitor Dashboard" -Direction Inbound -Protocol TCP -LocalPort 8765 -Action Allow -Profile Any'` → `ExitCode -eq 0` = sukses.
- UAC ditolak (`Win32Exception` / ExitCode ≠ 0) → **satu** warning, lanjut; **jangan** ulang prompt.
- `config.json` port 8765 = port rule; kalau port diubah manual, rule tidak ikut (di luar scope, catat).

### 5.2 Shortcut desktop (D12, idempoten tiap start)
```powershell
$desktop = [Environment]::GetFolderPath('Desktop')          # jangan hardcode OneDrive
$ws = New-Object -ComObject WScript.Shell
$sc = $ws.CreateShortcut((Join-Path $desktop 'Miteru.lnk'))
$sc.TargetPath       = Join-Path $root 'Miteru.bat'
$sc.WorkingDirectory = $root
$sc.IconLocation     = (Join-Path $root 'logo\icon.ico') + ',0'   # kalau ico tidak ada → warning, tanpa ikon
$sc.Description      = 'Miteru - monitor suhu laptop'
$sc.Save()
```
- Hapus **hanya** 3 nama persis: `1. NYALAKAN Monitor Laptop.lnk`, `2. CEK STATUS Monitor Laptop.lnk`, `3. KABEL - Buka Monitor di HP.lnk` (kalau ada). Jangan hapus `.lnk` lain.
- Overwrite `Miteru.lnk` tiap run (idempoten). `logo\icon.ico` hilang → buat shortcut tanpa ikon + warning, jangan crash.

### 5.3 `launcher/` (D13)
- `git rm -r launcher` dikerjakan Kaze di F3 (bukan oleh script saat runtime). `run-monitor.bat`, `cek-status.bat`, `stop-monitor.bat`, `kabel-adb.ps1`, `izin-firewall.bat` **tetap**.
- `README.md` §"Menjalankan" → 1 langkah (dobel-klik Miteru), sebut Win10/11, internet saat pertama, UAC sekali untuk firewall, menu 1/2, Matikan dari web (D14).

### 5.4 Risiko & batasan (catat di QA, bukan bug)
| # | Risiko | Mitigasi / status |
|---|---|---|
| 1 | Uji "Python belum terpasang" = menjalankan `winget install`/installer di mesin bos | **DIPUTUSKAN BOS: JANGAN jalankan winget/python.org install di mesin bos.** Jalur D5 tetap ditulis di `miteru.ps1` (rapi), QA tidak menguji — catat di Q5 "belum teruji" |
| 2 | Uji AC1 firewall butuh hapus rule (admin) | **DIPUTUSKAN BOS:** QA cukup uji "rule sudah ada → skip"; jalur UAC ditolak dinilai dari kode, tidak dijalankan |
| 3 | Prompt UAC tiap Matikan (LHM taskkill RunAs) | perilaku `request_shutdown` existing; QA setujui UAC dulu, ditolak = server exit + LHM hidup |
| 4 | `-NoNewWindow` + redirect: log baru muncul karena `-u` | wajib `-u`; kalau log tetap 0 B cek `.err` |
| 5 | `lhm.zip` lokal dipakai lebih dulu (offline-friendly) | sesuai D7; kalau korup → hapus, lanjut unduh |
| 6 | Versi Python: mesin bos 3.14.9, mesin baru dapat 3.13 (winget) | D4 terima ≥3.10; venv ikut versi Python yang dipakai saat dibuat |
| 7 | Path ber-spasi (`Ouput Shiro`) | semua argumen di-quote; `-WorkingDirectory` diset; `$root` dari `$PSScriptRoot` |
| 8 | Execution policy Restricted | `-ExecutionPolicy Bypass` di `Miteru.bat` |
| 9 | QR code tidak dibuat (D18) | di luar scope; butuh library/online |
| 10 | 9router tidak ada filenya → gaya menu ASUMSI | ikut `ui-spec-installer.md` |
| 11 | **LHM manifest `requireAdministrator`** → start LHM tanpa `-Verb RunAs` nyangkut ±2 mnt di prompt UAC lalu ditolak (temuan F4 Kaze) | langkah 5 wajib `-Verb RunAs`: tiap LHM belum jalan = **1 prompt UAC** (terpisah dari UAC firewall kalau rule belum ada). Ditolak → `Start-Process` throw → **W2 langsung** (tanpa nunggu 20 dtk) → lanjut server. Jalur "UAC disetujui → `[OK] port 8085 siap`" belum terbukti otomatis di sesi Kaze → QA klik **Yes** |
| 12 | Python sistem 3.14.3 (`py -3`) vs `.venv` 3.14.9 | beda patch, tidak masalah — D4 terima ≥3.10; venv yang ada dipakai apa adanya |

---

## 6. Struktur file & versi

```
C:\Ouput Shiro\Monitoring\Project\
├─ Miteru.bat                      ← BARU (F1): shim 3 baris (D1)
├─ miteru\miteru.ps1               ← BARU (F1/F2/F3): semua logika (boleh dipecah miteru\*.ps1 kalau >400 baris)
├─ logs\miteru-setup.log           ← dibuat script (append per run)
├─ logs\miteru-server.log/.err     ← stdout/stderr server (-u), truncate tiap start
├─ README.md                       ← EDIT §"Menjalankan" (F3)
├─ launcher\                       ← DIHAPUS (git rm, F3)
├─ run-monitor.bat, cek-status.bat, stop-monitor.bat, kabel-adb.ps1, izin-firewall.bat   ← TETAP
├─ server.py  config.json  dashboard.html  fonts\  logo\  .venv\  LibreHardwareMonitor\  lhm.zip  ← JANGAN SENTUH
└─ docs\architecture-installer.md (ini) · plan-installer.md · ui-spec-installer.md · bug-report-installer.md (QA)
```

| Lapisan | Dipakai | Versi |
|---|---|---|
| Shell | Windows PowerShell | **5.1.26100.10248** (bawaan) — tanpa modul/package baru |
| Python | `.venv` existing / winget `Python.Python.3.13` / python.org `3.13.3` | mesin ini 3.14.9 + psutil 7.2.2 |
| LHM | `lhm.zip` lokal / GitHub v0.9.6 | exe `LibreHardwareMonitor.exe` |
| Server | `server.py` + `dashboard.html` | tidak diubah (1.891 baris / 83.682 B) |
| Unduhan (hanya saat instalasi) | `python.org`, `github.com` (LHM), `winget` | runtime 0 request luar |

---

## 7. Peta QA (Q1–Q5) ke kontrak

| Q | Cek kontrak |
|---|---|
| Q1 | AC1 simulasi: rename `.venv` + `LibreHardwareMonitor` sementara (rule firewall **jangan dihapus** — bos: cukup uji "rule ada → skip") → jalankan `Miteru.bat -NoPause` → log `[1/6]`–`[6/6]` + `[OK]`; **klik Yes di prompt UAC LHM (langkah 5) → tunggu `[OK] port 8085 siap`**; `curl /api/health` 200 `ok:true` (+ `lhm:true` kalau LHM hidup); `logs\miteru-setup.log` ada; menu tampil; kembalikan sesudah uji |
| Q2 | AC2: run kedua 0 unduhan/venv (semua `[OK] … dilewati`), waktu ke menu; dobel-klik bersamaan → jendela kedua `Miteru sudah jalan di jendela lain.` exit 0; port 8765 dipakai program lain (health bukan JSON Miteru) → pesan + exit 1 |
| Q3 | AC3: `1` → browser ke `http://127.0.0.1:8765`; `2` → URL sama dengan `curl /api/links` (`links[].url`), `current:null` → tanpa `(ini)`; buka dari HP 200. AC5: Matikan → setujui UAC → `netstat` 8765/8085 tutup, `LibreHardwareMonitor.exe` hilang, menu cetak `Server berhenti.` exit 0 |
| Q4 | AC4: Desktop hanya `Miteru.lnk`, target `Miteru.bat`, `IconLocation logo\icon.ico,0`, WorkingDirectory root; 3 `.lnk` lama hilang. AC6: offline + `.venv`/LHM di-rename → 3 baris error + exit 1 + `Tekan Enter…` (di `-NoPause` tidak menunggu). UAC ditolak → warning + lanjut menu. `PATH` tanpa python (`set PATH=C:\Windows\System32`) → tetap ketemu via path absolut |
| Q5 | Belum teruji (jujur): **mesin tanpa Python sama sekali (winget/python.org install — DIPUTUSKAN BOS: tidak dijalankan di mesin bos)**, **hapus rule firewall + UAC firewall ditolak (bos: cukup "rule ada → skip" + tinjau kode)**, UAC nyata ditolak, **jalur UAC LHM disetujui → `[OK] port 8085 siap`** (belum terbukti otomatis di sesi Kaze; QA klik Yes), HP nyata, shortcut di mesin orang lain |

---

**Revisi F4 (temuan Kaze, verified Kai):** `LibreHardwareMonitor.exe` manifest `requireAdministrator` (string ada 2× di biner) → langkah 5 wajib `-Verb RunAs`; UAC ditolak → W2 langsung tanpa menunggu 20 dtk → lanjut langkah 6. `py -3` = 3.14.3, `.venv` = 3.14.9.
