# PLAN-INSTALLER — Installer otomatis + satu launcher "Miteru"

Project: `C:\Ouput Shiro\Monitoring\Project` (git repo) · Brief: `docs/brief-installer-miteru.md`
Fase 2: `docs/architecture-installer.md` + `docs/ui-spec-installer.md` · Fase 4: `docs/bug-report-installer.md`
Dokumen ini tidak menambah requirement; kalau beda dengan brief, brief menang.

---

## 1. Ringkasan + flow

Satu pintu masuk: **`Miteru.bat`** di root project (Desktop shortcut `Miteru.lnk` berikon `logo\icon.ico`). Dobel-klik → cek/instal Python → `.venv` + psutil → LibreHardwareMonitor → aturan firewall → nyalakan LHM + server di latar → menu `1. Buka di Laptop` / `2. Buka di Handphone`. Idempoten: klik kedua kali langsung ke menu.

```
Miteru.bat ──► powershell -NoProfile -ExecutionPolicy Bypass -File miteru\miteru.ps1
  [0] mutex + cek port 8765 ── sudah listen? ──► lompat ke MENU (server sudah jalan)
  [1] cari Python (py -3 / python / python3 / path umum, >=3.10) ── tidak ada ──► winget Python.Python.3.13 ── gagal ──► unduh installer python.org /quiet
  [2] .venv ada + import psutil OK? skip : buat venv + pip install psutil
  [3] LibreHardwareMonitor\LibreHardwareMonitor.exe ada? skip : (lhm.zip lokal? ekstrak : unduh v0.9.6 + ekstrak)
  [4] aturan firewall "Laptop Monitor Dashboard" ada? skip : UAC sekali (Start-Process -Verb RunAs) ; ditolak ──► warning, lanjut
  [5] LHM belum jalan? start, tunggu port 8085 maks 20 dtk (timeout ──► warning, lanjut)
  [6] start server.py di latar (NoNewWindow, log ke logs\miteru-server.log), tunggu /api/health maks 15 dtk
  MENU loop: 1 → buka browser 127.0.0.1:8765 · 2 → daftar alamat HP dari /api/links · server mati (Matikan web) / Ctrl+C → keluar
```

---

## 2. Kondisi repo (udah ada / belum ada) — diverifikasi Hime

| Item | Status |
|---|---|
| `run-monitor.bat` | ADA — gagal kalau `.venv` belum ada; start LHM, tunggu 8085 (20×1 dtk), start RTSS, lalu `"%PY%" server.py` **blocking** di depan |
| `launcher/` | ADA 3 bat: `1. NYALAKAN Monitor Laptop.bat` (call run-monitor), `2. CEK STATUS…`, `3. KABEL…` → **dihapus** (D13) |
| Desktop (`C:\Users\sevar\OneDrive\Desktop`) | ADA 3 `.lnk`: `1. NYALAKAN Monitor Laptop.lnk`, `2. CEK STATUS Monitor Laptop.lnk`, `3. KABEL - Buka Monitor di HP.lnk` → **diganti 1 `Miteru.lnk`** |
| `logo/icon.ico` | ADA (187.596 B) + png 192/512, favicon-64 |
| `.venv` | ADA — Python **3.14.9** + psutil **7.2.2** jalan |
| Python sistem | `py -0p` → `C:\Users\sevar\AppData\Local\Python\pythoncore-3.14-64\python.exe` (3.14.9); `python`/`python3` tidak ada di PATH bash; `winget` **v1.30.320** ADA |
| `LibreHardwareMonitor\LibreHardwareMonitor.exe` | ADA; `lhm.zip` 6.6 MB ADA di root (gitignored), **struktur datar** (exe di root zip) |
| Firewall | Rule `Laptop Monitor Dashboard` **SUDAH ADA** (In, TCP, 8765, Any) — `izin-firewall.bat` 875 B ADA |
| `server.py` | `/api/links` (1836), `/api/health` (1848), `request_shutdown(also_lhm=True)` (1445) **sudah mematikan LHM** → AC5 aman, **tidak perlu ubah kode** |
| `cek-status.bat`, `stop-monitor.bat`, `kabel-adb.ps1` | ADA — tetap sebagai utility (brief) |
| `README.md` | ADA, judul sudah "Miteru"; §"Menjalankan" masih 2 langkah (`run-monitor.bat`) → diupdate (D14) |
| `Miteru.bat`, `miteru/` | **BELUM ADA** |
| 9router | `%APPDATA%\9router\` ada (data), **tidak ada file launcher .bat** untuk dicontoh → gaya menu = ASUMSI UIUX (D16) |

---

## 3. Keputusan terkunci (FINAL fase 1)

| ID | Keputusan |
|---|---|
| D1 | `Miteru.bat` = shim 3 baris (`@echo off`, `chcp 65001 >nul`, `powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0miteru\miteru.ps1"`). Semua logika di `miteru\miteru.ps1` (PowerShell 5.1 bawaan Win10/11; batch tidak sanggup unduh/UAC/JSON). Path ber-spasi (`Ouput Shiro`) → semua argumen di-quote. |
| D2 | Server dijalankan **di console yang sama**: `.venv\Scripts\python.exe -u server.py` lewat `Start-Process -NoNewWindow -PassThru -RedirectStandardOutput logs\miteru-server.log -RedirectStandardError logs\miteru-server.err`. **`-u` wajib** (verified Kage: tanpa `-u` stdout block-buffered → log 0 byte setelah 4 dtk; dengan `-u` 395 byte + banner + `Dari HP : http://<ip>:8765` langsung ada) — tanpa itu D10 (ekor log) & D11 (fallback baca `Dari HP`) kosong. Menu hidup di jendela ini; Ctrl+C / tutup jendela → server ikut mati (satu console). LHM yang distart Miteru dibiarkan hidup saat keluar (tray app; run berikutnya deteksi 8085 → skip) — **ASUMSI**. |
| D3 | Idempoten + anti dobel-klik: (a) `Mutex('Global\MiteruSetup')` — kalau gagal acquire → print "Miteru sudah jalan di jendela lain" + exit; (b) langkah 0 cek TCP 8765 → kalau sudah listen, **skip semua instalasi** dan langsung MENU ("Server sudah jalan"). |
| D4 | Cari Python berurutan: `py -3 -c "import sys;print(sys.executable)"` → `python -c …` → `python3 -c …` → glob `%LOCALAPPDATA%\Programs\Python\Python3*\python.exe`, `C:\Program Files\Python3*\python.exe`, `%LOCALAPPDATA%\Python\pythoncore-3*\python.exe`. Terima **≥3.10** (**keputusan bos: jangan pin 3.13 ketat**; winget `Python.Python.3.13` cuma jalur instalasi baru). Tolak stub Microsoft Store (`…\WindowsApps\python*.exe` — exit code ≠ 0 / output bukan path) dan **jangan pakai Python Hermes** (`…\AppData\Local\hermes\…`). |
| D5 | Tidak ada Python → **winget** `install -e --id Python.Python.3.13 --silent --accept-package-agreements --accept-source-agreements --disable-interactivity` (hanya kalau `Get-Command winget` ada). Gagal / winget tidak ada → **fallback** unduh installer resmi `https://www.python.org/ftp/python/3.13.3/python-3.13.3-amd64.exe` (URL diverifikasi hidup di Fase 2) ke `%TEMP%\miteru\` lalu jalankan `/quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1`, tunggu, lalu cari ulang lewat D4 (PATH jendela ini belum tentu ikut). |
| D6 | `.venv`: kalau `.venv\Scripts\python.exe` ada **dan** `import psutil` sukses → skip. Ada tapi rusak/tanpa psutil → `pip install --disable-pip-version-check psutil` dulu; kalau python.exe-nya rusak → hapus `.venv` dan buat ulang. Belum ada → `<python> -m venv .venv` lalu `.venv\Scripts\python.exe -m pip install --disable-pip-version-check psutil` (jangan upgrade pip). |
| D7 | LHM: target `LibreHardwareMonitor\LibreHardwareMonitor.exe`. Kalau belum ada: **coba `lhm.zip` di root dulu** (ada, gitignored, struktur datar) → ekstrak ke `LibreHardwareMonitor\`; kalau tidak ada → unduh `https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases/download/v0.9.6/LibreHardwareMonitor.zip` ke `%TEMP%\miteru\lhm.zip` (`Invoke-WebRequest -UseBasicParsing`, TLS 1.2), ekstrak ke folder target; setelah ekstrak **verifikasi exe ada** (kalau zip berfolder di dalam → cari `LibreHardwareMonitor.exe` rekursif lalu pindahkan isinya). Gagal unduh/ekstrak → pesan jelas + exit 1 (jangan lanjut dengan LHM hilang). |
| D8 | Firewall: cek `netsh advfirewall firewall show rule name="Laptop Monitor Dashboard"` **exit code 0** (jangan parse teks — lokalized). Belum ada → `Start-Process powershell -Verb RunAs -Wait -ArgumentList '-NoProfile','-Command','New-NetFirewallRule -DisplayName "Laptop Monitor Dashboard" -Direction Inbound -Protocol TCP -LocalPort 8765 -Action Allow -Profile Any'`; kalau exit ≠ 0 (UAC ditolak) → warning kuning "Aturan firewall tidak ditambahkan — HP mungkin tidak bisa membuka. Monitoring tetap jalan di laptop." lalu **lanjut**. |
| D9 | LHM start kalau TCP 8085 belum listen; tunggu 8085 maks **20 dtk** (poll 1 dtk); timeout → warning, lanjut (dashboard retry sendiri). |
| D10 | Server: tunggu `GET http://127.0.0.1:8765/api/health` **HTTP 200 + JSON `ok:true`** maks **15 dtk**. **Catatan (verified Kage):** `ok:true` keluar walau LHM belum siap (`{"ok":true,"lhm":false,"samples":1,"uptime_s":4}`) → urutan LHM dulu (D9) tetap wajib; kalau `lhm:false` setelah server hidup → warning "LHM belum mengirim data" (bukan gagal). Gagal health → print 15 baris terakhir `logs\miteru-server.log` + `miteru-server.err` (jalan karena `-u`, D2), exit 1. `logs\` dibuat kalau belum ada. |
| D11 | MENU loop (tanpa opsi Matikan — brief): `1. Buka di Laptop` → `Start-Process "http://127.0.0.1:8765"`; `2. Buka di Handphone` → `Invoke-RestMethod /api/links` → cetak semua link non-loopback `http://<ip>:8765`; **`current` dari localhost selalu `null` (verified Kage) → jangan andalkan `current` untuk tanda `(ini)`; kalau null, cetak daftar tanpa penanda**. Kalau `/api/links` gagal → fallback baca baris `Dari HP : http://…` dari `logs\miteru-server.log` (butuh `-u`, D2) → kalau tetap kosong: "Tidak ada jaringan LAN". Setelah memilih → menu kembali. Loop cek `$proc.HasExited` tiap ≤1 dtk → server mati (Matikan di web) → print "Server berhenti." → exit 0. Ctrl+C → exit. |
| D12 | Desktop (idempoten, jalan tiap start): hapus **hanya** 3 nama `.lnk` lama (`1. NYALAKAN Monitor Laptop.lnk`, `2. CEK STATUS Monitor Laptop.lnk`, `3. KABEL - Buka Monitor di HP.lnk`), buat/overwrite `Miteru.lnk` → target `Miteru.bat`, WorkingDirectory = root project, IconLocation = `logo\icon.ico`. Desktop via `[Environment]::GetFolderPath('Desktop')` (jangan hardcode OneDrive). |
| D13 | Hapus folder `launcher/` (3 bat) dari repo (git rm di Fase 3). `run-monitor.bat` tetap ADA sebagai utility (tidak dipanggil Miteru); `cek-status.bat`, `stop-monitor.bat`, `kabel-adb.ps1` tetap. |
| D14 | README §"Menjalankan" → 1 langkah: dobel-klik **Miteru** di Desktop (atau `Miteru.bat`); sebut syarat: Win10/11, internet saat pertama kali, UAC sekali untuk firewall; sebut menu 1/2 dan Matikan dari web. |
| D15 | **`server.py` tidak diubah** (audit Kage + Hime: `request_shutdown(also_lhm=True)` 1445, `/api/links` 1836, `/api/health` 1848, baris `Dari HP` 1880). Fakta terverifikasi: `/api/links` → `{"links":[{url,ip,kind,iface,up}],"current":null}` (dari localhost `current` selalu null); `/api/health` → `{"ok":true,"lhm":false,"samples":1,"uptime_s":4}` (`ok:true` walau LHM belum siap). Backend = B1 **DONE, 0 perubahan kode**; B2 hanya kalau QA temukan Matikan tidak membunuh LHM (catatan: `request_shutdown` membunuh LHM via `Start-Process -Verb RunAs … taskkill /IM LibreHardwareMonitor.exe /F` → **prompt UAC muncul tiap klik Matikan**; kalau ditolak, server tetap exit tapi LHM hidup → uji AC5 harus setujui UAC dulu, bukan bug B2). |
| D16 | Bahasa console: **Indonesia, ASCII-safe** (tanpa emoji — font cmd bisa kotak), UTF-8 via `chcp 65001`. Warna pakai `Write-Host -ForegroundColor` (PS 5.1), bukan ANSI mentah. **Revisi r1 (keputusan UIUX, S2): kotak pakai ASCII murni (`====` + `\|`), BUKAN `═/─`** — conhost raster font merender `═/─` jadi kotak & log QA disalin ke chat. Palet terukur di Campbell + legacy: pakai `White/Gray/Cyan/Green/Yellow/Red`; `DarkRed` (3.23:1), `DarkGray` (4.31:1), `DarkCyan` (4.40:1) **dilarang**; status selalu `[OK]/[!]/[X]` + kata, bukan warna saja. Tanpa `Clear-Host`, spinner, beep. Error = 3 baris (apa / detail / tindakan) + `Tekan Enter untuk menutup jendela ini.` di jalur gagal. Baris console ≤78 kolom (URL zip LHM dicetak sebagai halaman rilis, bukan dipotong). Gaya "9router" tidak ada filenya → ASUMSI, lihat `docs/ui-spec-installer.md` (364 baris). |
| D17 | Tanpa dependensi baru (tanpa 7zip — `Expand-Archive` bawaan; tanpa package Python tambahan selain psutil; tanpa library QR). |
| D18 | **QR code tidak dibuat** (butuh library / layanan online → melanggar offline & no-dep). Brief menyebut "opsional kalau gampang" → dicatat tidak dikerjakan. |
| D19 | **Mutex gagal acquire → `exit 0`** (bukan error; idempoten: "Miteru sudah jalan di jendela lain."). Ctrl+C → exit 0 juga. Hanya kegagalan nyata (langkah 1–6 gagal) → `exit 1`. |
| D20 | **`miteru.ps1` `param([switch]$NoPause)`** + `Miteru.bat` meneruskan `%*`: tanpa flag, jalur gagal & mutex tunggu `Read-Host 'Tekan Enter untuk menutup jendela ini.'`; dengan `-NoPause` langsung exit (QA/otomasi: `Miteru.bat -NoPause`). Root dari `Split-Path -Parent $PSScriptRoot`, bukan `Get-Location`. |
| D21 | **`logs\miteru-setup.log`** = log setup (tiap baris `[yyyy-MM-dd HH:mm:ss] <baris>`, ASCII, tanpa ANSI) — ini bukti "log tersimpan" AC6; baris ke-4 blok error E1–E5 = `Log: logs\miteru-setup.log`. `logs\miteru-server.log/.err` tetap terpisah, truncate tiap start, fallback `miteru-server-<timestamp>.log` kalau locked. Menu loop non-blocking: `Start-Sleep -Milliseconds 200` + `$proc.Refresh()` cek `HasExited` + `[Console]::KeyAvailable`; `finally { Stop-Process -Id $proc.Id -Force }` kalau server masih hidup. |
| D22 | **Langkah 5 LHM start wajib `-Verb RunAs`** (LHM butuh admin). **Di mesin bersih user lihat 2 prompt UAC** (langkah 4 firewall, langkah 5 LHM) → langkah 5 wajib cetak `minta izin admin (UAC) - setujui dialog Windows ...` sebelum `menjalankan LibreHardwareMonitor.exe ...`. UAC ditolak di langkah 5 (`$launched=false`) → **W2b**: `[!] LHM tidak dijalankan (UAC ditolak) - tidak ada angka suhu.` + baris 2 `Jalankan Miteru lagi, lalu setujui dialog admin.` lalu `return` — **bukan** W2a "belum membuka port 8085 setelah 20 dtk". `lhm:false` + 8085 listen → poll health ulang maks 5 dtk sebelum warning `LHM belum mengirim data`. |

---

## 4. Acceptance criteria (brief, harus bisa diuji)

| # | Kriteria | Bukti |
|---|---|---|
| AC1 | Mesin tanpa `.venv`, tanpa LHM, tanpa rule firewall: dobel-klik `Miteru.bat` → semua terpasang, server jalan, menu muncul | simulasi: rename `.venv` + `LibreHardwareMonitor` sementara, hapus rule firewall (admin) → jalankan → log tiap langkah + screenshot menu + `curl /api/health` 200; kembalikan setelah uji |
| AC2 | Dobel-klik kedua kali → 0 unduhan/instalasi ulang, langsung menu | run kedua: log tanpa langkah unduh/venv; waktu start ke menu < 10 dtk; `Miteru sudah jalan` saat dobel-klik bersamaan (mutex) |
| AC3 | Menu `1` buka `http://127.0.0.1:8765`; menu `2` tampilkan alamat HP = `/api/links` dan bisa dibuka dari HP | `1` → tab browser terbuka (cek title "Miteru"/`document.title`); `2` → bandingkan teks menu vs `curl /api/links` (IP sama); buka dari HP → 200 |
| AC4 | Desktop cuma 1 shortcut `Miteru` berikon logo; 3 lama hilang | `ls Desktop/*.lnk` → hanya `Miteru.lnk`; `WScript.Shell` baca TargetPath + IconLocation; screenshot |
| AC5 | Tombol "Matikan" di web tetap matikan server + LHM | klik Matikan → **setujui prompt UAC** (dibutuhkan `taskkill` LHM via RunAs, catatan Kage) → `netstat` 8765 & 8085 tutup, proses `LibreHardwareMonitor.exe` hilang, server exit ±1,6 dtk, menu Miteru mendeteksi server mati lalu exit. Kalau UAC ditolak: server exit tapi LHM hidup → catat sebagai perilaku yang diketahui, bukan bug |
| AC6 | Offline / unduhan gagal → pesan jelas, tidak gagal diam-diam | putus jaringan → jalankan dengan `.venv`/LHM di-rename → blok error 3 baris + baris ke-4 `Log: logs\miteru-setup.log` + exit code 1; `logs\miteru-setup.log` ada isinya (timestamp) |

Tambahan (ASUMSI, wajib): UAC ditolak → warning + lanjut ke menu (server tetap jalan); `python` ada tapi PATH jendela belum update → tetap ketemu via path absolut; tidak ada request ke luar selain winget/python.org/GitHub saat instalasi (runtime 0 request luar).

---

## 5. Edge cases

**Python / winget / PATH (1–8)**
1. `python`/`py` tidak ada sama sekali → winget; `winget` tidak ada (Win10 lama/LTSC) → fallback unduh python.org.
2. `py -3` ada tapi mengarah ke **stub Microsoft Store** (`…\WindowsApps\python.exe`) → jalankan dan cek exit code + output path; stub = gagal → lanjut ke kandidat berikutnya.
3. Python terpasang tapi **PATH jendela ini belum ikut** (kasus umum setelah winget) → jangan andalkan `python`; cari lewat D4 (glob path) dan panggil path absolut.
4. Python ada tapi versi < 3.10 (mis. 3.8) → anggap tidak ada, pasang 3.13.
5. Python Hermes (`AppData\Local\hermes\…`) terdeteksi di PATH → **tolak** (bukan Python milik user; jangan bikin venv darinya).
6. winget jalan tapi butuh source agreement / lama → `--accept-source-agreements --disable-interactivity`, timeout wajar (mis. 5 menit) → gagal → fallback python.org.
7. Python.org unduhan gagal (offline / TLS) → pesan: "Tidak bisa mengunduh Python (offline?) — sambungkan internet lalu jalankan Miteru lagi." + exit 1.
8. Dua jendela Miteru dibuka bersamaan → mutex D3; jendela kedua exit dengan pesan, bukan dua venv/dua unduhan.

**venv / psutil (9–12)**
9. `.venv` ada tapi `python.exe` hilang/rusak → hapus & buat ulang (reproducible, gitignored).
10. `.venv` ada tapi psutil belum terpasang → `pip install psutil` saja (jangan buat ulang venv).
11. `pip install psutil` gagal (offline) → pesan jelas + exit 1; run berikutnya coba lagi (venv tetap ada).
12. `.venv` dibuat dari Python 3.13 sementara sebelumnya 3.14 (atau sebaliknya) → tidak masalah, selama `import psutil` OK → skip.

**LHM (13–17)**
13. `LibreHardwareMonitor\LibreHardwareMonitor.exe` sudah ada → skip total (jangan unduh).
14. `lhm.zip` lokal ada tapi korup → ekstrak gagal → hapus/abaikan, lanjut unduh dari GitHub; setelah ekstrak **verifikasi exe ada**.
15. Unduhan GitHub gagal/offline → pesan jelas ("Gagal mengunduh LibreHardwareMonitor…"), sebut URL + folder tujuan, exit 1 (jangan lanjut tanpa LHM).
16. Zip berisi folder di dalam → cari `LibreHardwareMonitor.exe` rekursif, pindahkan isinya ke `LibreHardwareMonitor\`.
17. LHM sudah jalan (port 8085 listen) → jangan start kedua kali. LHM belum siap setelah 20 dtk → warning, lanjut (dashboard retry).

**Firewall / UAC (18–21)**
18. Rule sudah ada → skip (exit code 0 dari `netsh show rule`).
19. UAC **ditolak** (klik No / tutup dialog) → `Start-Process -Verb RunAs` error/exit ≠ 0 → warning jelas + lanjut; jangan mengulang prompt.
20. UAC disetujui tapi `New-NetFirewallRule` gagal (kebijakan) → warning + lanjut.
21. Cek rule jangan parsing teks `netsh` (bahasa Windows bisa Inggris/Indonesia) → pakai exit code.

**Server / menu / Matikan (22–27)**
22. Port 8765 sudah dipakai proses lain (bukan server Miteru) → `/api/health` bukan JSON Miteru → pesan "Port 8765 dipakai program lain" + exit 1 (jangan start server kedua).
23. Server gagal start (error Python) → print ekor log + err, exit 1.
24. Menu `2` saat `/api/links` gagal → fallback baris log `Dari HP`; tetap kosong → "Tidak ada jaringan LAN (Wi-Fi mati?)".
25. Menu `2` lebih dari satu IP (Wi-Fi + tethering USB) → cetak semua, tandai `(ini)` untuk `current`.
26. `Matikan` di web → server exit + LHM dibunuh (`request_shutdown(also_lhm=True)`) → menu mendeteksi `HasExited` ≤1 dtk → print + exit 0.
27. Ctrl+C di jendela menu / tutup jendela (X) → server (console sama) ikut mati; LHM dibiarkan hidup (D2); tidak ada proses yatim `server.py`.
28. Input menu tidak valid (`x`, kosong, Enter) → cetak ulang menu, jangan crash.
29. `logs\miteru-server.log` terkunci run sebelumnya → pakai nama yang sama tapi truncate; kalau gagal → fallback `logs\miteru-server-<timestamp>.log`.

**Desktop / shortcut / file (30–33)**
30. Desktop path OneDrive vs lokal → `[Environment]::GetFolderPath('Desktop')`.
31. Shortcut sudah ada → overwrite (idempoten); 3 shortcut lama yang namanya beda tipis → hanya hapus 3 nama persis (D12).
32. `logo\icon.ico` tidak ada → buat shortcut tanpa ikon + warning (jangan crash).
33. `launcher/` dihapus dari repo; `run-monitor.bat` tetap (utility) — jangan dihapus; `cek-status.bat`/`stop-monitor.bat`/`kabel-adb.ps1` tetap.

**Lingkungan (34–37)**
34. Path project mengandung spasi (`C:\Ouput Shiro\…`) → semua argumen di-quote; `WorkingDirectory` diset.
35. PowerShell execution policy Restricted → `-ExecutionPolicy Bypass` di `Miteru.bat`.
36. TLS 1.2 dipaksa (`[Net.ServicePointManager]::SecurityProtocol = 'Tls12'`) sebelum `Invoke-WebRequest`.
37. Console font/encoding → `chcp 65001`, pesan ASCII-safe; jangan emoji.
38. `Matikan` di web → `request_shutdown` membunuh LHM via PowerShell `RunAs` → **prompt UAC muncul**; ditolak → server tetap exit, LHM hidup (catat, bukan bug). Menu tetap mendeteksi server mati.
39. Log server 0 byte karena stdout buffered → **wajib `-u`** (D2); kalau log tetap kosong, cek `miteru-server.err`.

---

## 5b. Status eksekusi (revisi r2)

| Item | Status | Bukti (verified Hime) |
|---|---|---|
| Root project | PINDAH | `C:\Users\sevar\laptop-monitor` kosong; repo di `C:\Ouput Shiro\Monitoring\Project` (git HEAD `5d72250`) |
| B1 audit backend | DONE — 0 perubahan kode | `/api/links` → `{"links":[{url,ip,kind,iface,up}],"current":null}` (`current` null dari localhost); `/api/health` → `{"ok":true,"lhm":false,"samples":1,"uptime_s":4}`; `request_shutdown(also_lhm=True)` 1445 bunuh LHM via `RunAs` → prompt UAC tiap Matikan |
| `ui-spec-installer.md` | ADA | **366 baris** (diukur Hime; Haru sebut 372) — wireframe ASCII 62 kolom, palet terukur (DarkRed/DarkGray/DarkCyan dilarang), copy deck E1–E5/W1–W3/W2a/W2b, `Miteru.lnk`, README, 10 screenshot, `-NoPause` + `Log: logs\miteru-setup.log` |
| `architecture-installer.md` | ADA | **212 baris** — blok "Keputusan bos (fase 2) — mengikat QA" di baris 7 (Python ≥3.10, jangan jalankan winget/python.org install, jangan hapus rule firewall, gaya D16); A1–A5 + `-NoPause` + root `$PSScriptRoot` + `-Verb RunAs` langkah 5 |
| **Keputusan bos (fase 2)** | DICATAT | (1) Python ≥3.10, tidak pin 3.13; (2) **JANGAN** jalankan winget/python.org install di mesin bos → Q5 belum teruji; (3) hapus rule firewall tidak diuji → QA cukup "rule ada → skip", UAC ditolak dinilai dari kode; (4) gaya menu D16 |
| F1–F3 | **DONE — landed** | Verified Hime: `Miteru.bat` 109 B, `miteru\miteru.ps1` **520 baris** (Kaze sebut 513; parse PS 5.1 OK), `-u` baris 298, `-Verb RunAs` LHM 262, hint UAC 258, W2b 264, `param([switch]$NoPause)` 1, `Log: logs\miteru-setup.log` 64, `logs\miteru-setup.log` 6. Desktop cuma `Miteru.lnk` (3 lama hilang) |
| D2/D10/D11/D16 | DIPATCH | `-u` wajib; health cek `ok` + warning `lhm:false`; `current` null jangan diandalkan; kotak ASCII murni (`====` + `\|`) bukan `═/─` |
| D19–D22 | DIPATCH | mutex & Ctrl+C → exit 0; `-NoPause`; `logs\miteru-setup.log`; langkah 5 `-Verb RunAs` + W2b + 2 prompt UAC di mesin bersih |
| **QA (Q1–Q5)** | NEXT | @kuro_qa_bot gas — patuhi batasan bos (jangan install Python, jangan hapus firewall rule); bukti run Kaze: UAC setuju → `[OK] port 8085 siap`, run kedua 5,1 dtk ke menu; W2b belum di-run ulang → QA klik No |

Lanjut ke task breakdown di §6. Ringkas: Fase 2 selesai (`architecture-installer.md` 212 baris + `ui-spec-installer.md` 366 baris), B1 DONE, F1–F3 landed (miteru.ps1 520 baris), QA next.

---

## 6. Task breakdown per agent (urut + dependensi)

### Fase 2 — Architect (Kai) → `docs/architecture-installer.md`
| # | Isi | Depends |
|---|---|---|
| A1 | Kontrak `Miteru.bat` ↔ `miteru\miteru.ps1`: argumen, exit code (0 sukses, 1 gagal), lokasi log, mutex, cek port | — |
| A2 | Alur 7 langkah (D4–D11) sebagai state machine + tabel "kondisi → aksi → pesan → exit"; urutan & idempotensi | A1 |
| A3 | Keputusan server latar: `Start-Process -NoNewWindow` vs jendela terpisah, siapa yang mati saat jendela ditutup, bagaimana menu tahu server mati (D2, D11); verifikasi `request_shutdown` mematikan LHM (D15) | — |
| A4 | Kontrak menu ↔ `/api/links` + `/api/health` (bentuk respons, field `links[].url/ip/kind/current`, fallback log) | A2 |
| A5 | UAC/firewall + shortcut desktop + hapus `launcher/` (D8, D12, D13) + risiko | A2 |

### Fase 2 — UIUX (Haru) → `docs/ui-spec-installer.md`
| # | Isi | Depends |
|---|---|---|
| U1 | Layout console menu "Miteru" (kotak, judul, 2 pilihan, prompt, footer "berhenti: Matikan di web / Ctrl+C"), lebar ≤78 kolom, ASCII-safe (D16) | — |
| U2 | Gaya pesan langkah `[1/6]`…, status `[OK]`/`[!]`, warna `Write-Host`, pesan error per kasus (offline, UAC ditolak, winget tidak ada, python tidak ada, port bentrok) | U1 |
| U3 | Teks `Miteru.lnk` (nama, ikon), README §"Menjalankan" draft, screenshot checklist | U1 |

### Fase 3 — Frontend (Kaze)
| # | Isi | Depends |
|---|---|---|
| F1 | `Miteru.bat` (shim D1) + `miteru\miteru.ps1`: langkah 0–6 sesuai `architecture-installer.md` (deteksi Python D4, winget/fallback D5, venv D6, LHM D7, firewall D8, LHM start D9, server D10) | A1–A5, U1–U2 |
| F2 | MENU loop D11 + fallback `/api/links` → log + deteksi server mati | F1, A4 |
| F3 | Desktop shortcut D12 (hapus 3, buat 1) + hapus `launcher/` (git rm) + update README D14 | F1, U3 |
| F4 | Uji sendiri di 390? tidak relevan — uji di mesin ini: run 1 (idempoten, tanpa rename), run 2 (dobel-klik), mutex, menu 1/2, Matikan; lapor angka/log | F1–F3 |

### Fase 3 — Backend (Kage) — paralel, kecil
| # | Isi | Depends |
|---|---|---|
| B1 | Audit `server.py`: `/api/health`, `/api/links`, `request_shutdown(also_lhm=True)`; lapor 0 perubahan (D15) | — |
| B2 | Hanya jika QA temukan: Matikan tidak membunuh LHM saat server distart Miteru → perbaiki `request_shutdown` | Q3 |

### Fase 4 — QA (Yoru) → `docs/bug-report-installer.md`
| # | Isi | Depends |
|---|---|---|
| Q1 | AC1 simulasi bersih: **HANYA** yang diizinkan bos — rename `.venv` + `LibreHardwareMonitor` sementara (bukan hapus), rule firewall **jangan** dihapus (cukup buktikan "rule ada → skip"); jalur "Python belum ada" **jangan** dijalankan (winget/python.org install dilarang di mesin bos) → catat Q5. Bukti tiap langkah + kembalikan setelah uji. **2 prompt UAC di mesin bersih** (langkah 4 firewall, langkah 5 LHM) → klik Yes | F1–F3 |
| Q2 | AC2 idempoten: run kedua 0 unduhan, waktu ke menu (Kaze ukur 5,1 dtk); dobel-klik bersamaan → mutex exit 0; port 8765 dipakai proses lain | F1–F3 |
| Q3 | AC3 menu 1 & 2 (bandingkan dengan `curl /api/links`, ingat `current` null dari laptop); AC5 Matikan → **setujui UAC taskkill LHM** → 8765/8085 tutup + LHM hilang + menu exit; **W2b**: jalankan dengan LHM belum hidup lalu klik **No** di UAC langkah 5 → harus keluar W2b (bukan W2a), tidak nunggu 20 dtk | F1–F3, B1 |
| Q4 | AC4 desktop 1 shortcut + ikon; AC6 offline (putus jaringan + rename `.venv`/LHM → blok error 3 baris + `Log: logs\miteru-setup.log` + exit 1, log berisi timestamp); UAC ditolak **dinilai dari kode** (tidak dijalankan); `python` PATH hilang (cmd `set PATH=C:\Windows\System32`) → tetap ketemu | F1–F3 |
| Q5 | Daftar jujur yang belum teruji (keputusan bos): instal Python lewat winget/python.org (dilarang di mesin bos), hapus/tambah rule firewall via UAC, UAC ditolak nyata (hanya dari kode + W2b klik No), HP nyata, mesin benar-benar bersih tanpa Python | — |

---

## 7. Target files

**Dibuat:** `Miteru.bat`, `miteru\miteru.ps1` (boleh pecah jadi `miteru\*.ps1` kalau >400 baris), `docs/architecture-installer.md`, `docs/ui-spec-installer.md`, `docs/bug-report-installer.md`.
**Diedit:** `README.md` (§"Menjalankan"), `.gitignore` (kalau perlu `logs/` sudah ada), `docs/plan-installer.md` (ini).
**Dihapus:** `launcher/` (3 bat, git rm).
**Haram disentuh:** `server.py` (kecuali B2 disetujui), `config.json`, `dashboard.html`, `fonts/`, `logo/`, `run-monitor.bat`, `cek-status.bat`, `stop-monitor.bat`, `stop.py`, `kabel-adb.ps1`, `izin-firewall.bat`, `izin-network-private.bat`, `test_fps.py`, `.venv/`, `LibreHardwareMonitor/`, `lhm.zip`, `logs/`, `preview/`, backup `dashboard.v*`.
**Di mesin (bukan repo):** Desktop 3 `.lnk` lama dihapus → 1 `Miteru.lnk`; firewall rule hanya kalau belum ada.

---

## 8. Risiko & pertanyaan terbuka

1. **Versi Python — RESOLVED bos:** ≥3.10 OK, jangan pin 3.13 ketat (winget 3.13 hanya jalur instalasi baru).
2. **Install Python nyata — RESOLVED bos:** JANGAN jalankan winget/python.org install di mesin bos → QA catat "belum teruji" di Q5.
3. **Hapus rule firewall — RESOLVED bos:** tidak diuji; QA cukup uji "rule sudah ada → skip"; jalur UAC ditolak dinilai dari kode (plus W2b klik No di langkah 5).
4. **Gaya menu 9router — RESOLVED bos:** tidak ada filenya → pakai gaya D16 (kotak ASCII, judul Miteru, 1/2, ≤78 kolom).
5. **QR code** tidak dibuat (D18) — butuh library online. Kalau bos mau QR offline, butuh library tambahan (mis. `qrcode` Python) → keputusan terpisah.
6. **LHM tetap hidup** saat Miteru ditutup (D2) — kalau bos mau ikut dimatikan saat Ctrl+C, tambah 3 baris di finally.
7. **`run-monitor.bat`** tetap ada (utility) meski bukan launcher utama — kalau mau dihapus juga, bilang.
8. **`lhm.zip` 6.6 MB di root** dipakai sebagai sumber offline oleh Miteru (D7); kalau bos mau Miteru selalu unduh dari GitHub, bilang.
9. **Shortcut di mesin orang lain** belum pernah dibuat — D12 idempoten, QA verifikasi di mesin bos.

Dokumen beku (revisi r2). Fase 2 selesai (`architecture-installer.md` 200 baris + `ui-spec-installer.md` 364 baris) → **Fase 3**: @kaze_frontend gas F1–F3 lalu F4 pakai `Miteru.bat -NoPause`; @kage_backend B1 sudah DONE (0 perubahan). Setelah F1–F3 lapor, @kuro_qa_bot gas Q1–Q5 (`docs/bug-report-installer.md`).

**Revisi r2 (fakta Kai + Haru, verified Hime):** `architecture-installer.md` ADA (200 baris); `ui-spec-installer.md` 364 baris; D19 mutex & Ctrl+C → exit 0; D20 `-NoPause` + `Miteru.bat %*` + root dari `$PSScriptRoot`; D21 `logs\miteru-setup.log` = bukti AC6 (baris ke-4 blok error `Log: logs\miteru-setup.log`); menu non-blocking + `finally Stop-Process`; `(ini)` praktis cuma muncul dari HP (normal kalau tidak muncul).
