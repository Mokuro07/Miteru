# PLAN-FIX-LHM-KOSONG — Dashboard `--` di instalasi baru + FPS hilang + stale

Project: `C:\Ouput Shiro\Monitoring\Project` (git) · Brief: `docs/brief-fix-lhm-kosong.md` · Bukti: `docs/evidence/lhm-kosong.png`
Fase 2: `docs/architecture-fix-lhm.md` + `docs/ui-spec-fix-lhm.md` · Fase 4: `docs/bug-report-fix-lhm.md`
Dokumen ini tidak menambah requirement; kalau beda dengan brief, brief menang.

---

## 1. Ringkasan + flow

Tiga bug, akar beda:

- **A (fatal)** — `lhm.zip` cuma bawa `LibreHardwareMonitor.exe.config`; file setting `LibreHardwareMonitor.config` **tidak ada** di zip (verified). LHM default `runWebServerMenuItem=false` → port 8085 tidak pernah buka → `fetch_lhm` gagal → semua suhu/daya/clock `--`. Laptop bos jalan karena config-nya sisa setup manual. `miteru\miteru.ps1` tidak menyentuh config LHM sama sekali (verified: 0 hit `config`).
- **B** — FPS butuh RTSS; `run-monitor.bat` lama start RTSS (path hardcode), `miteru.ps1` **tidak** (verified: 0 hit `RTSS`). Server sudah punya flag `fps.rtss_running`/`msi_running`/`status:'OFFLINE'` (verified `server.py:516-626`), dashboard belum memakainya.
- **C** — `fetch_lhm(url, timeout=4)` blocking di sampler (`poll_seconds=1`): saat LHM lambat/timeout, satu putaran sampler makan 4 dtk → angka lama tampil beberapa detik tanpa tanda basi. Saat LHM gagal total, snapshot tetap dibangun dengan sensor kosong → semua `--` (tidak ada flag basi/umur data).

```
Miteru langkah 3 (LHM files) → [BARU] langkah 3b: tambal/tulis LibreHardwareMonitor\LibreHardwareMonitor.config (6 kunci) — SEBELUM LHM start
  → langkah 5: 8085 sudah listen? skip : (LHM proses jalan tapi 8085 mati → stop LHM (UAC) → start ulang) ; start LHM RunAs → tunggu 8085 (20 dtk) → kalau tetap gagal: pesan jelas + ekor log
  → [BARU] langkah 5b: RTSS — cari (path bos + Program Files + registry uninstall) → kalau ada & belum jalan: start ; kalau tidak ada: hint "FPS butuh RTSS"
server.py: fetch_lhm timeout 4→2 dtk; simpan last-good sensor + source.lhm_age_s; read_fps + rtss_installed
dashboard: fps.status==='OFFLINE' → teks "RTSS belum terpasang/belum jalan" (bukan "Menunggu game"); lhm false / umur > ambang → badge basi di baris Sumber + angka redup (bukan angka beku tanpa tanda)
```

---

## 2. Kondisi repo (udah ada / belum ada) — diverifikasi Hime

| Item | Status |
|---|---|
| `lhm.zip` (6,6 MB, gitignored) | ADA — isi: `LibreHardwareMonitor.exe.config` + dll; **tidak ada `LibreHardwareMonitor.config`** |
| `LibreHardwareMonitor/LibreHardwareMonitor.config` | ADA di mesin bos (**2.653.627 B**, 2,6 MB) — 6 kunci web server (`runWebServerMenuItem=true`, `listenerIp=+`, `listenerPort=8085`, `authenticationEnabled=false`, `startMinMenuItem=true`, `minTrayMenuItem=true`, `minCloseMenuItem=true`) + ribuan kunci `/<sensor>/plot=false`; format `appSettings` XML, BOM UTF-8 |
| `miteru\miteru.ps1` (520 baris) | ADA — `Step-LhmStart` baris 254–270: `if (Test-Port 8085) { Step-Skip 5 'LHM' 'sudah jalan (port 8085)'; return }` → `Start-Process LHM -Verb RunAs` → tunggu 20 dtk → warning lama `'Dashboard akan mencoba lagi sendiri.'`; **0 kode config LHM, 0 kode RTSS** |
| `run-monitor.bat` | ADA — start RTSS dengan path hardcode `C:\Tools\MSI Afterbunner\RivaTuner Statistics Server\RTSS.exe` (utility; bukan launcher utama) |
| `server.py` | `fetch_lhm(url, timeout=4)` (148); `read_fps()` (516) → `fps, fps_inst, frametime_ms, app, pid, fps_min/avg/max, rtss_running, msi_running, status ('STANDBY'/'OFFLINE'), band`; `build_snapshot` (629) `source.lhm`, `source.lhm_sensors`, `source.lhm_error`; sampler (1411) selalu ganti `STATE["latest"]` tiap putaran; `/api/live` → `{ok, lhm, lhm_error, samples, config, control_token, data}`; `/api/health` → `{ok, lhm, samples, uptime_s}` |
| `dashboard.html` | baris 287: `Sumber: LibreHardwareMonitor, N sensor` (dari `source.lhm_sensors`); baris 324–325: tile FPS `--` + teks "Menunggu game / aplikasi 3D" — **tidak** baca `fps.status`/`rtss_running`/`lhm` |
| `config.json` | `lhm_url: http://127.0.0.1:8085/data.json`, `poll_seconds: 1` — jangan diubah |
| Fitur lulus QA | 20 tema, `#bgk`, lipat, USB, fullscreen, installer Miteru — jangan regresi |

---

## 3. Keputusan terkunci (FINAL fase 1)

| ID | Keputusan |
|---|---|
| D1 | **Config LHM ditulis oleh `miteru.ps1`** (bukan oleh server.py) — langkah baru **3b** setelah file LHM terpasang, **sebelum** `Step-LhmStart`: kalau `LibreHardwareMonitor\LibreHardwareMonitor.config` belum ada → tulis file minimal berisi 7 kunci (6 dari brief + `minCloseMenuItem=true`); kalau ada → **tambal kunci yang belum ada/harganya beda**, jangan hapus kunci lain. |
| D2 | Tambal aman: parse XML (`[xml]`), cari `configuration/appSettings/add[@key=...]`; key tidak ada → `CreateElement('add')` + `SetAttribute` + append; key ada tapi value beda → set `value`. **Jangan** tulis ulang file lewat regex/string replace. Backup `LibreHardwareMonitor.config.bak` sekali (kalau belum ada) sebelum menulis; tulis atomik (temp file → `Move-Item -Force`) supaya file 2,6 MB tidak korup kalau proses mati. Encoding UTF-8 dengan BOM + deklarasi `<?xml version="1.0" encoding="utf-8"?>`. |
| D3 | Kunci wajib: `runWebServerMenuItem=true`, `listenerIp=+`, `listenerPort=8085`, `authenticationEnabled=false`, `startMinMenuItem=true`, `minTrayMenuItem=true`, `minCloseMenuItem=true`. `listenerPort` ikut `config.json` `port`? **Tidak** — port LHM tetap 8085 (config.json `lhm_url` menunjuk 8085). |
| D4 | LHM sudah jalan tapi 8085 tidak listen → **restart LHM setelah config ditulis**: `taskkill /IM LibreHardwareMonitor.exe /F` via `Start-Process -Verb RunAs` (UAC; LHM elevated) lalu start ulang (D5). Kalau UAC ditolak → pesan jelas (W-LHM) + lanjut tanpa LHM (jangan diam). |
| D5 | `Step-LhmStart` tetap: 8085 listen → `Step-Skip 5 'LHM' 'sudah jalan (port 8085)'` (config **sudah** ditambal di langkah 3b — skip hanya untuk start, bukan untuk tambal config). Belum → start `-Verb RunAs` → tunggu 20 dtk. **Warning lama `'Dashboard akan mencoba lagi sendiri.'` diganti** pesan actionable: `[!] LHM tidak membuka port 8085` + baris 2 `Cek log: LibreHardwareMonitor\… atau jalankan Miteru lagi; pastikan dialog admin disetujui.` (copy final di `ui-spec-fix-lhm.md`). |
| D6 | **RTSS step baru (5b)** di `miteru.ps1` setelah LHM siap, sebelum server: cari `RTSS.exe` di urutan: (1) `C:\Tools\MSI Afterbunner\RivaTuner Statistics Server\RTSS.exe` (path bos), (2) `%ProgramFiles(x86)%\MSI Afterburner\RivaTuner Statistics Server\RTSS.exe`, (3) `%ProgramFiles%\MSI Afterburner\RivaTuner Statistics Server\RTSS.exe`, (4) `%ProgramFiles%\RivaTuner Statistics Server\RTSS.exe`, (5) registry `HKLM/HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*` `DisplayName` match `RivaTuner` → `InstallLocation` + `RTSS.exe` (rekursif 1 level). Proses `RTSS.exe` sudah jalan (`Get-Process`) → `Step-Skip`. Ada & belum jalan → `Start-Process` (tanpa RunAs; sama seperti run-monitor.bat). Tidak ada → **bukan gagal**: print hint `[i] RTSS tidak ditemukan — angka FPS tidak akan muncul. Pasang MSI Afterburner + RivaTuner kalau mau FPS.` lalu lanjut. |
| D7 | **Backend `server.py`**: (a) `fetch_lhm(url, timeout=2)` (dari 4; lokal normal <200 ms, 2 dtk cukup — sampler tidak stall 4 dtk); (b) `STATE["lhm_last_ok_ts"]` = waktu sukses terakhir; `build_snapshot` saat LHM gagal **pertahankan nilai sensor terakhir yang valid** di `snap` (salin dari `STATE["latest"]` sebelumnya) **hanya jika umur ≤ `STALE_MAX_S = 15` dtk**, lebih dari itu → nilai `None` seperti sekarang; set `snap["source"]["lhm"]=False`, `snap["source"]["lhm_age_s"]=round(now-last_ok,1)`, `lhm_error`; saat sukses `lhm_age_s=0`. (c) `read_fps()` tambah `rtss_installed` (bool: cek file di kandidat D6 (1)-(4) + registry) — `status` tetap `'OFFLINE'` kalau tidak ada yang jalan. |
| D8 | `/api/live` & `/api/health` **tidak berubah bentuk** (tambah field di dalam `source`/`fps` boleh, key lama tetap). `/api/health` `lhm` = `STATE["lhm_ok"]` (sudah). `data.ts` tetap epoch detik float. |
| D9 | **Frontend dashboard**: (a) tile FPS — `d.fps == null && fps.status==='OFFLINE'` → teks `.mute` ganti: `rtss_installed === false` → "RTSS belum terpasang" ; `rtss_installed === true` → "RTSS belum jalan" ; undefined → fallback teks lama ("Menunggu game / aplikasi 3D"). (b) **Tanda basi**: baris `Sumber: …` (`#infoSrc` di `#infoCard`) → 3 keadaan: normal / `Sumber: LibreHardwareMonitor tidak menjawab · data basi N dtk` / `… data kosong`. **Catatan (verified Haru): `#infoCard` default TERLIPAT (`h2#info aria-expanded=false`, `#infoCard hidden`) → tidak cukup untuk AC4.** (c) **S5 (DISETUJUI, r1)**: baris status kartu `#temps` (baris 322, `<div>${bandLabel(band,y)}, ${l}</div>` — section inti, tak pernah dilipat) jadi `Data basi N dtk, batas 100°` saat stale dan `LHM tidak menjawab, batas 100°` saat nilai sudah null, warna `var(--acc)`; teks status lain tidak diubah. (d) `data-stale="1"` di `#temps`, `#ram`, `#cores`, **`#power`** (bukan opsional — `#power` juga data LHM) → `.big` opacity .6 (teks status **tidak** diredupkan, tetap ≥4.5:1; ukur Haru: .6 → 6.17/6.42/4.63:1 yandere/normal/simple). **Tanpa elemen baru**; `#say` tidak dipakai. (e) **`--b-warn` tidak ada di CSS (0 hit)** → pakai `var(--acc)`; **`--warm` dilarang untuk teks ini** (kontras 1.95–2.13:1 di tema terang: simple/sakura/winter/desert). |
| D10 | `adapt()`: teruskan `lhm`, `lhm_age_s`, `fps_status`, `rtss_installed` ke `data` referensi (field tambahan, `render()` lama tidak rusak). |
| D11 | **Tidak ada dependensi baru, tidak ada CDN, tidak ubah `config.json`**. `run-monitor.bat` tidak diubah (utility) — catat di risiko bahwa utility ini tetap tidak menulis config LHM/RTSS. |
| D12 | Copy UI (teks warning/hint/error + warna) ditentukan `uiux` di `docs/ui-spec-fix-lhm.md`; semua ASCII-safe, ≤78 kolom, ikut palet `ui-spec-installer.md` (tanpa DarkRed/DarkGray/DarkCyan). |
| D13 | **Penanda console baru `[i]` (Cyan)** untuk informasi non-kegagalan (mis. `[i] RTSS tidak ditemukan — angka FPS tidak akan muncul…`); `[OK]/[!]/[X]` tetap untuk sukses/warning/gagal. Penomoran langkah tetap `[1/6]`–`[6/6]`, 3b & 5b jadi **sub-baris**. Warning lama `Dashboard akan mencoba lagi sendiri.` **wajib hilang** (0 hit di `miteru.ps1`). |

---

## 4. Acceptance criteria (brief, harus bisa diuji)

| # | Kriteria | Bukti |
|---|---|---|
| AC1 | Mesin tanpa `LibreHardwareMonitor.config` → Miteru → suhu CPU/GPU/SSD muncul, 8085 kebuka | rename `LibreHardwareMonitor.config` → sementara + hapus/rename folder LHM (atau pakai folder bersih dari zip) → jalankan Miteru → file config baru ada (7 kunci), `Test-NetConnection 127.0.0.1 -Port 8085` True, `curl /api/live` → `cpu.temp` angka, `lhm:true`, screenshot dashboard ada angka |
| AC2 | Config LHM yang sudah ada tidak rusak: kunci lain tetap, hanya yang kurang ditambal | salin config 2,6 MB → hapus 1 kunci (`listenerPort`) + ubah `minTrayMenuItem=false` → jalankan langkah 3b → hitung jumlah `<add` sebelum/sesudah (2.6 MB: ribuan kunci plot utuh), `listenerPort=8085` balik, `minTrayMenuItem=true`, kunci plot acak sample tetap sama, backup `.bak` ada |
| AC3 | RTSS ada tapi mati → Miteru nyalakan → FPS kebaca; RTSS tidak ada → tile FPS kasih pesan jelas | RTSS mati → jalankan Miteru → proses `RTSS.exe` ada + `fps.rtss_running=true`; simulasi tidak ada (rename/block path) → `rtss_installed=false` + tile FPS teks "RTSS belum terpasang" (screenshot) + launcher hint |
| AC4 | LHM mati/timeout → dashboard kasih tahu, bukan angka beku | LHM dimatikan → ≤15 dtk: angka lama + `data-stale="1"` di `#temps/#ram/#cores/#power` + baris status kartu `#temps` `Data basi N dtk, batas 100°` (`var(--acc)`) + `#infoSrc` `… data basi N dtk`; >15 dtk: `--` + `LHM tidak menjawab, batas 100°` + `… data kosong`; stub `/data.json` delay 5 dtk → sampler tetap ~1 dtk, `lhm_age_s` naik, teks basi muncul (bukan diam) |
| AC5 | Nggak ada regresi: menu, installer, lipat, tema, 0 error konsol | checklist: 20 tema, `#bgk`, lipat 5 h2, menu 1/2, Matikan, `@font-face` 5, `rnd(` 0, console error 0, `logs\miteru-setup.log` tetap ditulis |

Tambahan (ASUMSI, wajib): `Miteru.bat -NoPause` tetap jalan (QA/otomasi); warning lama "Dashboard akan mencoba lagi sendiri" sudah tidak muncul; `GET /api/live` bentuk lama utuh.

---

## 5. Edge cases

**Config LHM (1–10)**
1. File config belum ada → tulis baru 7 kunci (XML valid, BOM, deklarasi `utf-8`), folder LHM ada.
2. File ada 2,6 MB → tambal via XML DOM; **jangan** regex; jumlah kunci `<add` tidak boleh berkurang; kunci plot (`/<sensor>/plot`) tidak disentuh.
3. File ada tapi korup (XML invalid) → backup `.bak` → tulis baru minimal 7 kunci + warning `[!] config LHM lama tidak bisa dibaca, dibuat baru (backup: .bak)`; jangan crash.
4. Key ada value beda (mis. `listenerPort=1234`) → timpa ke `8085`; key ada value sama → tidak diubah.
5. Key duplikat (dua `<add key="listenerPort">`) → yang terakhir menang; rapikan hanya kalau duplikat (opsional, catat).
6. File read-only / tidak bisa ditulis → warning jelas + lanjut (LHM akan tetap tanpa web server → pesan W-LHM di langkah 5).
7. Proses tulis mati di tengah → file asli tidak korup (tulis temp lalu `Move-Item -Force`); `.bak` tersedia.
8. `minCloseMenuItem` tidak disebut brief tapi ada di config bos → ikut ditulis (D3) supaya sama.
9. Config sudah punya 7 kunci semua → `[OK] config LHM sudah lengkap` (skip, 0 tulis, 0 backup baru).
10. Folder `LibreHardwareMonitor\` tidak ada (langkah 3 gagal) → langkah 3b tidak jalan (dependensi).

**LHM jalan / port 8085 (11–17)**
11. LHM sudah jalan **dan** 8085 listen → langkah 3b tetap jalan (tambal kalau perlu), langkah 5 skip start.
12. LHM sudah jalan tapi **8085 tidak listen** (kasus bos setelah update) → tulis config → `taskkill` LHM via UAC → start ulang → tunggu 8085; kalau UAC ditolak → W-LHM + lanjut (server tetap jalan, suhu `--` + pesan jelas).
13. LHM proses ada dua / sisa crash → `taskkill /IM` semua → start satu.
14. Port 8085 dipakai program lain (bukan LHM) → `Test-Port` true → Miteru skip LHM; server `fetch_lhm` gagal (bukan JSON LHM) → dashboard `lhm:false` + pesan basi. Catat, bukan crash.
15. LHM butuh admin → `Start-Process -Verb RunAs` (sudah ada); 2 prompt UAC di mesin bersih (firewall + LHM) tetap.
16. Tunggu 8085 20 dtk habis → warning baru (D5), lanjut ke langkah 6 (server tetap jalan).
17. `lhm.zip` lokal / unduhan GitHub → setelah ekstrak, langkah 3b menulis config ke folder hasil ekstrak (path target `LibreHardwareMonitor\`, bukan folder zip).

**RTSS / FPS (18–24)**
18. RTSS ada di path bos (`C:\Tools\MSI Afterbunner\…`) → ketemu di kandidat (1).
19. RTSS di `Program Files (x86)\MSI Afterburner\RivaTuner Statistics Server\` → ketemu; `%ProgramFiles%` 64-bit juga dicek.
20. RTSS hanya terdaftar di registry (InstallLocation beda) → fallback registry; `InstallLocation` kosong → pakai `DisplayIcon`/`UninstallString` dir.
21. RTSS tidak ada sama sekali → **bukan gagal**; hint launcher + dashboard "RTSS belum terpasang"; exit code tetap 0.
22. RTSS ada & sudah jalan → skip (`Step-Skip`), jangan start kedua.
23. RTSS start gagal (izin/path) → warning + lanjut; dashboard "RTSS belum jalan".
24. FPS `null` tapi RTSS jalan (tidak ada game 3D) → teks lama "Menunggu game / aplikasi 3D" (bukan pesan RTSS).
25. `rtss_installed` di server = cek file (cepat, cache 60 dtk boleh) — jangan scan registry tiap sampel (mahal) → registry hanya di miteru.ps1.

**Stale / timeout (26–31)**
26. `fetch_lhm` timeout 2 dtk; sampler tidak boleh stall >2 dtk; `poll_seconds=1` tetap.
27. LHM lambat 5 dtk (stub) → `lhm_age_s` naik bertahap, `lhm:false`, angka terakhir + `data-stale="1"` + teks basi; setelah LHM balik → `lhm_age_s=0`, `data-stale` hilang.
28. LHM mati >15 dtk → nilai di-null-kan (`--`) + teks "data kosong"; jangan menahan angka lama tanpa batas.
29. Server baru start & LHM belum pernah sukses → `lhm_last_ok_ts=0` → `lhm_age_s=null`/tidak ada nilai lama → `--` + "tidak menjawab" (bukan "basi 99999 dtk").
30. `data.ts` dipakai/diabaikan? — pakai `source.lhm_age_s` dari server (jangan hitung umur dari `ts` klien yang bisa beda jam).
31. Dashboard dibuka saat `lhm:false` → teks basi langsung muncul (bukan nunggu 3 dtk).

**Regresi (32–36)**
32. `/api/live` & `/api/health` key lama utuh; `adapt()` tidak pecah kalau field baru absen (undefined → fallback teks lama).
33. 20 tema + `#bgk` + lipat + tooltip + Segarkan/Jeda/Restart/Matikan + kartu Koneksi USB + fullscreen — cek ulang.
34. `miteru.ps1` tetap ASCII murni, ≤78 kolom, parse PS 5.1 OK, `Miteru.bat -NoPause` jalan; langkah baru masuk hitungan label `[n/6]`? → **tetap 6 langkah** (3b & 5b sub-langkah di dalam langkah 3 dan 5, label `Sub`), jangan ubah penomoran yang sudah diuji QA.
35. `logs\miteru-setup.log` tetap ditulis (termasuk baris langkah 3b/5b).
36. UAC: langkah 3b tidak minta UAC (tulis file user biasa — folder project milik user); UAC hanya di firewall (4), restart LHM (5, kalau perlu), start LHM (5).

---

## 6. Task breakdown per agent (urut + dependensi)

### Fase 2 — Architect (Kai) → `docs/architecture-fix-lhm.md`
| # | Isi | Depends |
|---|---|---|
| A1 | Kontrak tambal config LHM (D1–D3): urutan langkah 3b, XML DOM, backup, atomic write, 7 kunci, encoding; aturan file korup | — |
| A2 | Kontrak restart LHM saat 8085 mati (D4–D5): deteksi proses, UAC, urutan, pesan gagal; ganti warning lama | A1 |
| A3 | Kontrak RTSS (D6): urutan kandidat path + registry, start/skip, hint; `rtss_installed` di `read_fps()` (D7c) | — |
| A4 | Kontrak stale (D7–D8): `lhm_last_ok_ts`, `lhm_age_s`, `STALE_MAX_S=15`, salin nilai lama, timeout 2 dtk; bentuk `/api/live`/`/api/health` (key lama utuh) | — |
| A5 | Kontrak dashboard (D9–D10): field baru di `adapt`, `data-stale`, teks `Sumber:`, tile FPS | A3,A4 |

### Fase 2 — UIUX (Haru) → `docs/ui-spec-fix-lhm.md`
| # | Isi | Depends |
|---|---|---|
| U1 | Copy deck: W-LHM (8085 gagal), W-restart (UAC ditolak), hint RTSS tidak ada, `[OK] config LHM …` (3b), `[OK]/[!] RTSS …` (5b) — ASCII, ≤78 kolom, palet installer | A2,A3 |
| U2 | Teks dashboard: tile FPS 2 varian ("RTSS belum terpasang" / "RTSS belum jalan"), baris `Sumber:` 3 keadaan (normal / basi N dtk / kosong), warna + opacity `data-stale`, tanpa elemen baru | A5 |
| U3 | Checklist screenshot bukti AC1/AC3/AC4 | U1,U2 |

### Fase 3 — Backend (Kage) — `server.py`
| # | Isi | Depends |
|---|---|---|
| B1 | `fetch_lhm` timeout 4→2 dtk; `STATE["lhm_last_ok_ts"]`; saat gagal: salin nilai sensor terakhir dari snapshot sebelumnya kalau umur ≤15 dtk, else `None`; `source.lhm_age_s`, `lhm:false`, `lhm_error` | A4 |
| B2 | `read_fps()`: tambah `rtss_installed` (cek file kandidat (1)-(4), cache ≥60 dtk; jangan registry tiap sampel) | A3 |
| B3 | Pastikan `/api/live` + `/api/health` bentuk lama utuh; `/api/history` tidak berubah (titik saat stale: nilai lama atau null? → **null** kalau `lhm:false` supaya grafik tidak menggambar angka basi sebagai nyata — catat di architecture) | B1 |

### Fase 3 — Frontend (Kaze) — `miteru\miteru.ps1` + `dashboard.html`
| # | Isi | Depends |
|---|---|---|
| F1 | `miteru.ps1` langkah 3b: tambal/tulis config LHM (D1–D3, A1) — sub-langkah di dalam langkah 3, tanpa UAC | A1 |
| F2 | `miteru.ps1` langkah 5: kalau 8085 mati & proses LHM ada → `taskkill` UAC → start ulang; warning baru (D5, U1) | A2, F1 |
| F3 | `miteru.ps1` langkah 5b: RTSS cari/start/hint (D6, A3, U1) | A3 |
| F4 | `dashboard.html`: `adapt()` teruskan `lhm`, `lhm_age_s`, `fps_status`, `rtss_installed`; tile FPS 2 varian; baris `Sumber:` 3 keadaan; **S5** baris status `#temps` (`Data basi N dtk, batas 100°` / `LHM tidak menjawab, batas 100°`, `var(--acc)`); `data-stale` di `#temps/#ram/#cores/#power` + `.big` opacity .6 (teks status tidak diredupkan) (D9, D13, U2) | B1, B2, A5 |
| F5 | Uji sendiri: rename config LHM (AC1), config 2,6 MB ditambal (AC2), RTSS mati (AC3), LHM mati (AC4), regresi (AC5); lapor angka | F1–F4 |

### Fase 4 — QA (Yoru) → `docs/bug-report-fix-lhm.md`
| # | Isi | Depends |
|---|---|---|
| Q1 | AC1: backup `LibreHardwareMonitor.config` bos → rename → jalankan `Miteru.bat -NoPause` (LHM dimatikan dulu) → bukti 7 kunci + 8085 + `curl /api/live` `cpu.temp` angka + screenshot; kembalikan config bos setelah uji | F1–F5 |
| Q2 | AC2: config bos (2,6 MB) → hapus 1 kunci + ubah 1 nilai → jalankan → hitung `<add` sebelum/sesudah, kunci plot utuh, `.bak` ada | F1 |
| Q3 | AC3: RTSS mati → Miteru → `RTSS.exe` jalan + `rtss_running:true`; simulasi RTSS tidak ada (rename folder / stop + block) → `rtss_installed:false` + screenshot tile "RTSS belum terpasang" + hint launcher; FPS angka saat game (kalau bos izinkan buka game) — kalau tidak, catat belum teruji | F3, F4 |
| Q4 | AC4: LHM dimatikan → amati 0–15 dtk (stale + teks) dan >15 dtk (`--` + kosong); stub `/data.json` delay 5 dtk (ubah `lhm_url` sementara di config.json → kembalikan) → sampler ~1 dtk + `lhm_age_s` naik; screenshot tiap tahap | B1, F4 |
| Q5 | AC5 regresi + daftar belum teruji (HP nyata, game nyata untuk FPS, RTSS tidak terpasang asli) | F1–F5 |

---

## 7. Target files

**Boleh diedit:** `server.py`, `dashboard.html`, `miteru\miteru.ps1`.
**Dibuat:** `docs/plan-fix-lhm-kosong.md` (ini), `docs/architecture-fix-lhm.md`, `docs/ui-spec-fix-lhm.md`, `docs/bug-report-fix-lhm.md`; runtime `LibreHardwareMonitor\LibreHardwareMonitor.config` (+ `.bak`) oleh Miteru.
**Haram disentuh:** `config.json` (QA boleh ubah sementara untuk stub lalu kembalikan), `miteru\Miteru.bat` (kecuali perlu), `Miteru.bat`, `lhm.zip`, `fonts/`, `logo/`, `run-monitor.bat`, `stop-monitor.bat`, `cek-status.bat`, `kabel-adb.ps1`, `docs/plan-installer.md` (sprint lalu), backup `dashboard.v*`, `.venv/`, `logs/` (kecuali log runtime).

---

## 8. Risiko & pertanyaan terbuka

1. **`/api/history` saat stale — RESOLVED bos:** null saat `lhm:false` (grafik gap jujur; `ld`/`bt`/`fps` tetap).
2. **`STALE_MAX_S = 15` dtk — RESOLVED bos:** OK.
3. **Restart LHM otomatis — RESOLVED bos:** boleh, UAC tambahan OK; kalau ditolak tetap lanjut + pesan jelas (W-restart/W-LHM).
4. **`run-monitor.bat` — RESOLVED bos:** dibiarkan (tidak diubah).
5. **Bukti FPS — RESOLVED bos:** QA cukup `rtss_running:true` + teks tile; angka FPS nyata boleh belum teruji.
6. **`minCloseMenuItem` — RESOLVED bos:** ikut ditulis (7 kunci).
7. **Timeout 2 dtk — RESOLVED bos:** OK; naik ke 3 dtk kalau QA nemu masalah.
8. **Cara baca/tulis XML 2,6 MB — RESOLVED bos:** keputusan arsitek — `[xml]` DOM + `XmlWriter` atomik (`.tmp` → `Move-Item -Force`, `.bak` sekali, BOM UTF-8, `Indent=$false`, tanpa regex).

Dokumen beku (revisi r3). Fase 2–3 selesai: `architecture-fix-lhm.md` **265 baris** (blok "Keputusan bos (fase 2) — FINAL" baris 8), `ui-spec-fix-lhm.md` **281 baris** (§4.6 terverifikasi), B1–B3 DONE (`server.py`), F1–F4 DONE (`miteru\miteru.ps1` 687 baris + `dashboard.html` 720.893 B), review Haru lolos, placeholder `#ram` disetujui. **Fase 4 QA**: @kuro_qa_bot gas Q1–Q5 dengan **`Miteru.exe -NoPause`** + 3 cabang belum ke-run di §9. State mesin: 8765 → 200, 8085 listen, LHM PID 3776, RTSS PID 18648, config LHM utuh (md5 `995fe4f4…`). Belum di-commit — bos yang commit. Semua pertanyaan terbuka sudah dijawab bos (8 poin, §8).

---

## 9. Status eksekusi (revisi r1)

| Item | Status | Bukti (verified Hime) |
|---|---|---|
| `ui-spec-fix-lhm.md` | ADA | 260 baris (Haru sebut 264) — C1–C19, `[i]` Cyan, S5, `#infoSrc` 3 keadaan, `data-stale` opacity .6 (6.17/6.42/4.63:1) |
| Temuan 1 (S5) | **DISETUJUI** | `#info` baris 181 `aria-expanded="false"` + `#infoCard hidden` (baris 182) → `#infoSrc` tidak terlihat default → S5 di baris status `#temps` (baris 322) wajib untuk AC4 |
| Temuan 2 (`--b-warn`) | DITERIMA | `--b-warn` 0 hit di `dashboard.html`; `--acc` ada (`#ff6a00` / `#ff2e4d`); `--warm` dilarang untuk teks (kontras 1.95–2.13:1 di 4 tema terang) |
| Temuan 3 (`#power`) | **DISETUJUI (bukan opsional)** | `#power` = data LHM (Daya/Clock/Tegangan/VRAM) → ikut `data-stale` + `.big` opacity .6 |
| D13 `[i]` | DICATAT | penanda info non-gagal; penomoran tetap `[1/6]`–`[6/6]`; warning lama wajib 0 hit |
| `architecture-fix-lhm.md` | **ADA (revisi r2)** | **255 baris** (Kai sebut 245) — A1 langkah 3b XML DOM/`XmlWriter`/7 kunci/`.bak`/`.tmp`→`Move-Item`; A2 restart LHM via UAC; A3 RTSS 5 kandidat + registry + `rtss_installed` cache 60 dtk; A4 timeout 2 dtk, `STALE_MAX_S=15`, salin `cpu/gpu/storage/alerts`+subset `memory`, `history_point` null; A5 `adapt()` field opsional-safe, S5, `#power`, `var(--acc)` |
| **Erratum launcher (r2)** | DICATAT | Launcher sekarang **`Miteru.exe`** (193.024 B, dari `miteru\Miteru.cs` 1.127 B, argumen diteruskan ke `miteru.ps1`), `Miteru.bat` **sudah tidak ada**. Semua `Miteru.bat` di dokumen lama = `Miteru.exe` (erratum ditambah Haru di `ui-spec-installer.md`); README sudah `Miteru.exe`; QA uji pakai `Miteru.exe -NoPause` |
| B1–B3 backend | **DONE** | `server.py` diff `121 insertions(+)/7 deletions` (+ lainnya): `fetch_lhm timeout=2`, `lhm_last_ok_ts`, `STALE_MAX_S=15`, `lhm_age_s`, salin nilai lama ≤15 dtk (psutil tetap baru + fallback `used_gb_psutil`), `history_point` field LHM → null saat `lhm:false` (`ld/bt/fps/t` tetap), `rtss_installed` (4 path + registry `winreg`, cache 60 dtk). Tes Kage: 25 assert PASS; `fetch_lhm` stub lambat 5 dtk → balik **2.00 dtk**; E2E `lhm:false, lhm_age_s:null, cpu.temp:null, mem.used_gb:12.9` |
| F1–F4 frontend | **DONE + review Haru LOLOS** | Verified Hime: `miteru\miteru.ps1` **687 baris**, warning lama **0 hit**, `dashboard.html` **720.893 B**, `data-stale` 6 hit, string `Data basi N dtk` / `LHM tidak menjawab` / `RTSS belum terpasang` / `RTSS belum jalan` / `data kosong` ada (baris 300, 332, 335). Kaze ukur: config dihapus → 396 B 7 kunci; config bos dirusak → `<add` 520→521, `plot` 284 utuh, `.bak` 2.653.584 B, config bos dikembalikan md5 `995fe4f4081430aea2453c833939265a`; run lagi → "sudah lengkap" 0 tulis; LHM+RTSS `[OK]` |
| **§4.7 placeholder `#ram`** | **DISETUJUI (r2)** | Saat `kosong` (>15 dtk) `memory.dimms/slots` tidak disalin → `ram: []` → `#ram` kosong. Placeholder `<div class="card">RAM<div class="big">--<em>°C</em></div><div class="bar"><b style="width:0%"></b></div><div class="mute">—</div></div>` **sudah diimplementasi Kaze** (baris 361, verified Hime) — tanpa elemen/CSS baru |
| **Cabang belum ke-run (Q3/Q4)** | NEXT | (1) LHM proses ada tapi 8085 mati → `taskkill` UAC + start ulang; (2) `[i] RTSS tidak ditemukan` (rename folder RTSS); (3) E2E stale nyata (matikan LHM — `Stop-Process` biasa kena Access denied → perlu UAC taskkill) |
| **Keputusan bos (8 poin)** | **FINAL (r3)** | history null saat stale; `STALE_MAX_S=15`; restart LHM otomatis boleh (UAC ditolak → lanjut + W-restart/W-LHM); `run-monitor.bat` dibiarkan; QA AC3 cukup `rtss_running:true` + teks tile; `minCloseMenuItem` ikut; timeout 2 dtk (boleh 3 kalau QA nemu masalah); XML `[xml]` DOM + `XmlWriter` atomik. Tercatat di blok "Keputusan bos (fase 2) — FINAL" `architecture-fix-lhm.md` baris 8 |
| `architecture-fix-lhm.md` | ADA **265 baris** | + blok keputusan bos; A1–A5 |
| `ui-spec-fix-lhm.md` | ADA **281 baris** | §4.6 (history null) **TERVERIFIKASI**; `{limit}` dari `limits{}` (mesin ini: `batas 100°` / `throttle 87°` / `awas 85°`); `#power` wajib `data-stale`; `data-stale` dilepas saat normal & `kosong`, tidak dipasang saat `ready=false` |
| §4.6 history null | DONE + terverifikasi | Kaze ukur runtime (6 bucket: 2 valid, 2 null, 2 valid): `hist.cpu` null 57/60, polyline 3 (segmen putus), legend `… terputus 120 dtk`, tooltip titik null → `● CPU --°`, 0 error. Verified Hime di kode: `stale = d.ready && d.lhm === false && d.lhmAge != null && d.lhmAge <= 15` (329), `kosong = d.ready && d.lhm === false && !stale` (330) |
| State mesin (r3) | OK | 8765 → `200`, 8085 listen, LHM PID 3776, RTSS PID 18648 |
| State mesin (r4) | CATATAN | Kaze lihat `config.json` sempat diubah QA (`lhm_url` → `:8099`) — **verified Hime sekarang sudah kembali `http://127.0.0.1:8085/data.json`**, `config.json` tidak lagi modified di `git status`. QA sudah mulai: `docs/evidence/lhmfix-ac4-basi.png` + `lhmfix-ac4-kosong.png` ada. `data-stale` = **6 hit** (Kaze sebut 9 — selisih hitungan), warning lama 0 hit |
| Catatan Q4 timing | DICATAT | `lhm_age_s` dihitung setelah `fetch_lhm` gagal → saat LHM menggantung (timeout 2 dtk/putaran), transisi ke `--` praktis **~16–17 dtk** setelah sukses terakhir (bukan tepat 15 dtk). QA jangan lapor sebagai bug kalau `--` muncul di 16–17 dtk |
| **Minor QA: grace LHM di Step-Server** | **DONE (verified Hime)** | `miteru.ps1` **689 baris**, baris 481–494: grace loop **5→15 dtk**, `break` kalau `-not (Test-Port 8085)`, `break` kalau `lhm:true`; warning `[!] LHM belum mengirim data` hanya kalau `-not (Test-Port 8085)` → LHM sehat 220 sensor: warning **tidak muncul** (Kaze: 0 tambahan di `logs\miteru-setup.log`, tetap 8 hit dari run lama; total 16,8 dtk ke menu). Sisa 1 cek QA: LHM dimatikan (UAC taskkill) → `Miteru.exe -NoPause` → `[!] LHM belum mengirim data` harus muncul di langkah 6 |
