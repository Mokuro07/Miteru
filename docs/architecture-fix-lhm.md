# ARCHITECTURE-FIX-LHM — Kontrak langkah 3b/5b `miteru.ps1`, stale di `server.py`, tanda basi di `dashboard.html`

Project: `C:\Ouput Shiro\Monitoring\Project` · Brief: `docs/brief-fix-lhm-kosong.md` · Rencana: `docs/plan-fix-lhm-kosong.md` (revisi r1, D1–D13) · UI: `docs/ui-spec-fix-lhm.md` (260 baris, C1–C19)
Dokumen ini kontrak fase 2 untuk `@kage_backend` (B1–B3), `@kaze_frontend` (F1–F5), QA (Q1–Q5). Fakta §0 diverifikasi dari kode di disk (27 Des 2026).

**Erratum launcher:** launcher di repo sekarang **`Miteru.exe`** (sumber `miteru\Miteru.cs`, argumen diteruskan ke `miteru\miteru.ps1`); `Miteru.bat` sudah tidak ada. Semua penyebutan lama `Miteru.bat` dibaca `Miteru.exe`; QA pakai `Miteru.exe -NoPause`.

**Keputusan bos (fase 2) — FINAL, sudah tercermin di kontrak di bawah:**
1. `/api/history` saat stale (`lhm:false`) → field LHM **null** (setuju).
2. `STALE_MAX_S = 15` dtk **OK**.
3. Restart LHM otomatis (UAC tambahan) **boleh**; kalau UAC ditolak → **tetap lanjut + pesan jelas** (W-restart / W-LHM, §2).
4. `run-monitor.bat` **dibiarkan** (tidak diubah).
5. QA AC3 cukup bukti `fps.rtss_running:true` + teks tile FPS; angka FPS nyata saat game boleh belum teruji.
6. `minCloseMenuItem` **ikut** ditulis (7 kunci, §1).
7. `fetch_lhm` timeout **2 dtk OK**; boleh naik ke 3 dtk kalau QA menemukan masalah.
8. Cara baca/tulis XML 2,6 MB: **keputusan arsitek = `[xml]` DOM + `XmlWriter` atomik** (§1, A1).

---

## 0. Fakta terverifikasi (dari kode, bukan asumsi)

| Hal | Nilai nyata |
|---|---|
| `server.py` `fetch_lhm` | baris **148**: `def fetch_lhm(url, timeout=4)` — dipanggil `build_snapshot()` tanpa argumen timeout → default 4 dtk |
| `read_fps()` | baris **516-626**; `out` awal: `fps, fps_inst, frametime_ms, app, pid, fps_min, fps_avg, fps_max, rtss_running(False), msi_running(False), status("STANDBY"), band("cool")`; baris 622-623: tidak ada RTSS & MSI → `status="OFFLINE"` |
| `build_snapshot()` | baris **629+**; `snap["source"]`: sukses → `{lhm:True, lhm_sensors:N}`; gagal → `{lhm:False, lhm_error:err}`; **tidak ada** `lhm_age_s` |
| `STATE` | baris **129-136**: `latest, history, lhm_ok, lhm_error, started, count` — belum ada `lhm_last_ok_ts` |
| `sampler()` | baris **1411-1437**: `build_snapshot()` → `history_point(snap)` → `STATE["latest"]=snap`, `history.append(point)`, `lhm_ok`, `lhm_error`, `count` → `history_append(point)` → `sleep(max(0.15, interval - elapsed))` |
| `history_point()` | baris **1340**: `t, cpu, gp, ss, rm, ld, pw, gpw, bt, fps, r1, r2, vrm` — `ld` dari psutil, `bt` level baterai, `fps` dari `snap.fps.fps` |
| `/api/live` | envelope `{ok, lhm, lhm_error, samples, config, control_token, data}` (tidak berubah) |
| `/api/health` | `{ok:true, lhm:<bool>, samples, uptime_s}` (tidak berubah) |
| `dashboard.html` `adapt()` | baris **239+**; `s = snap.data`; `f = s.fps`; `src` (baris **287**): `'Sumber: LibreHardwareMonitor, N sensor'` kalau `s.source.lhm_sensors != null`; output belum bawa `lhm`/`lhm_age_s`/`fps_status`/`rtss_installed` |
| `render()` | baris **322**: kartu `#temps` → `<div>${bandLabel(band,y)}, ${l}</div>` (`l` = `batas 100°` / `throttle 95°` / `awas 70°`); baris **324-325**: tile FPS → teks `Menunggu game / aplikasi 3D` (tidak baca `fps.status`) ; baris **351**: `#infoSrc` diisi `d.src` — `#infoCard` default **terlipat** (`hidden`, baris 182) |
| `miteru\miteru.ps1` | `Step-Lhm` baris **216-239** (skip kalau exe ada); `Step-LhmStart` baris **254-266**: `Test-Port 8085` → skip, `Start-Process -Verb RunAs` → poll 20 dtk → warning lama `Dashboard akan mencoba lagi sendiri.`; main memanggil `Step-Python, Step-Venv, Step-Lhm, Step-Firewall, Step-LhmStart, Step-Server` (baris 502-507). **0 kode config LHM, 0 kode RTSS** |
| Config LHM | `LibreHardwareMonitor\LibreHardwareMonitor.config` ADA di mesin bos (2.653.627 B, `appSettings` XML, BOM UTF-8); `lhm.zip` **tidak** membawanya |
| RTSS | `run-monitor.bat` start `C:\Tools\MSI Afterbunner\RivaTuner Statistics Server\RTSS.exe`; `miteru.ps1` tidak menyebut RTSS |

---

## 1. A1 — Kontrak langkah 3b: tulis/tambal `LibreHardwareMonitor.config`

**Lokasi:** sub-langkah **3b** di dalam `Step-Lhm` (langkah 3), dijalankan **setelah** `LibreHardwareMonitor.exe` terverifikasi ada, **sebelum** `Step-LhmStart` (langkah 5). Tanpa UAC (folder project milik user). Penomoran console tetap `[3/6]`; 3b dicetak sebagai sub-baris (`Sub …`).

**Path:** `$root\LibreHardwareMonitor\LibreHardwareMonitor.config`

**7 kunci wajib (D3):**

| key | value |
|---|---|
| `runWebServerMenuItem` | `true` |
| `listenerIp` | `+` |
| `listenerPort` | `8085` |
| `authenticationEnabled` | `false` |
| `startMinMenuItem` | `true` |
| `minTrayMenuItem` | `true` |
| `minCloseMenuItem` | `true` |

Port LHM tetap **8085** (bukan `config.json` `port`); `config.json` `lhm_url` menunjuk 8085.

**Algoritma (XML DOM — dilarang regex/string replace):**

1. **File belum ada** → buat dokumen baru:
   ```xml
   <?xml version="1.0" encoding="utf-8"?>
   <configuration>
     <appSettings>
       <add key="runWebServerMenuItem" value="true" />
       … 7 kunci …
     </appSettings>
   </configuration>
   ```
   tulis atomik (lihat bawah) → pesan `[OK] config LHM ditulis (7 kunci)`.
2. **File ada** →
   a. Backup `LibreHardwareMonitor.config.bak` **sekali** (kalau `.bak` belum ada) sebelum menulis.
   b. Parse `[xml]` (XmlDocument). **Parse gagal** → warning `[!] config LHM lama tidak bisa dibaca, dibuat baru (backup: .bak)` (copy ui-spec) → tulis file minimal 7 kunci (langkah 1) → lanjut, jangan crash.
   c. Ambil `configuration/appSettings` (kalau elemen `appSettings` tidak ada → buat + append ke `configuration`).
   d. Untuk tiap dari 7 kunci: cari `add[@key='<k>']`:
      - **tidak ada** → `CreateElement('add')` + `SetAttribute('key', k)` + `SetAttribute('value', v)` + append ke `appSettings`;
      - **ada, value beda** → set `value` ke target (semua node duplikat di-set ke target — "yang terakhir menang", tidak hapus node);
      - **ada, value sama** → tidak diubah.
   e. **Jangan hapus/tambah kunci lain** — kunci `/<sensor>/plot` (ribuan) wajib utuh; jumlah `<add` sesudah ≥ sebelum (AC2).
   f. Tulis atomik: `XmlWriter` (settings: `Encoding = UTF8Encoding($true)` → BOM, `Indent = $false`, `CloseOutput = $true`) ke `LibreHardwareMonitor.config.tmp` di folder sama → `Move-Item -Force` ke target. Kalau proses mati di tengah, file asli tetap utuh.
   g. Pesan: ada perubahan → `[OK] config LHM ditambal (N kunci)` (N = jumlah kunci yang ditambah/diubah); tidak ada perubahan → `[OK] config LHM sudah lengkap` (0 tulis, 0 backup baru).
3. **Gagal tulis** (read-only/locked/akses ditolak) → `[!] config LHM tidak bisa ditulis` + lanjut (LHM tetap distart; langkah 5 akan memberi W-LHM kalau 8085 tetap mati).
4. **Folder `LibreHardwareMonitor\` tidak ada** (langkah 3 gagal → exit 1) → 3b tidak pernah jalan.

Catatan ukuran: `[xml]` DOM untuk 2,6 MB ± 100 ms — cukup (D2 plan); jangan ganti ke streaming.

---

## 2. A2 — Kontrak langkah 5: restart LHM saat 8085 mati (D4–D5)

Urutan `Step-LhmStart` (setelah revisi F4: `-Verb RunAs`; sekarang + restart):

| # | Kondisi | Aksi | Pesan |
|---|---|---|---|
| 1 | `Test-Port 8085` true | `Step-Skip 5 'LHM' 'sudah jalan (port 8085)'` (config sudah ditambal di 3b) | `[OK] LHM — sudah jalan (port 8085)` |
| 2 | 8085 mati **dan** `Get-Process LibreHardwareMonitor` ada (LHM jalan tanpa web server — kasus bos) | `Start-Process -Verb RunAs -FilePath cmd.exe -ArgumentList '/c','taskkill /IM LibreHardwareMonitor.exe /F' -WindowStyle Hidden -Wait` (UAC) | sub-baris `LHM jalan tapi port 8085 mati - menghentikan LHM dulu (UAC) ...` |
| 2a | UAC ditolak / `taskkill` gagal | warning W-restart (copy ui-spec) → **lanjut ke langkah 6 tanpa start ulang** (jangan dua LHM) | `[!] …` |
| 3 | 8085 mati (proses tidak ada / sudah di-kill) | `Start-Process -FilePath $lhmExe -WorkingDirectory (Split-Path $lhmExe) -Verb RunAs` (manifest `requireAdministrator`, D5/F4) | sub `menjalankan LibreHardwareMonitor.exe ...` |
| 3a | UAC ditolak (`Start-Process` throw) | **langsung W-LHM**, tanpa menunggu 20 dtk → lanjut langkah 6 | `[!] LHM tidak membuka port 8085` + baris 2 |
| 4 | start OK | poll TCP 8085 20×1 dtk | ok → `[OK] port 8085 siap`; timeout → W-LHM (`[!] LHM tidak membuka port 8085` + baris tindakan copy ui-spec) → lanjut |

- **Warning lama `Dashboard akan mencoba lagi sendiri.` wajib 0 hit** di `miteru.ps1` (D13). Ganti dengan copy baru dari `ui-spec-fix-lhm.md`.
- Jumlah prompt UAC di langkah 5: **0** (8085 sudah listen), **1** (start bersih), **2** (proses LHM ada tapi 8085 mati: kill + start). Terpisah dari UAC firewall langkah 4.
- 3b tidak minta UAC. UAC hanya di langkah 4 (firewall), 5 (restart/start LHM), dan Matikan dari web.

---

## 3. A3 — Kontrak langkah 5b: RTSS (D6) + `rtss_installed` di server (D7c)

### 3.1 `miteru.ps1` langkah 5b (sub-baris, setelah langkah 5, sebelum `Step-Server`)

Kandidat path berurutan:

| # | Path |
|---|---|
| 1 | `C:\Tools\MSI Afterbunner\RivaTuner Statistics Server\RTSS.exe` (path bos) |
| 2 | `%ProgramFiles(x86)%\MSI Afterburner\RivaTuner Statistics Server\RTSS.exe` |
| 3 | `%ProgramFiles%\MSI Afterburner\RivaTuner Statistics Server\RTSS.exe` |
| 4 | `%ProgramFiles%\RivaTuner Statistics Server\RTSS.exe` |
| 5 | Registry: `HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*`, `HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*`, `HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*` → `DisplayName -match 'RivaTuner'` → `InstallLocation` (+ `\RTSS.exe`) atau folder dari `DisplayIcon`/`UninstallString`; cari `RTSS.exe` rekursif 1 level |

| Kondisi | Aksi | Pesan |
|---|---|---|
| `Get-Process RTSS` ada | skip | `[OK] RTSS — sudah jalan` |
| ketemu & belum jalan | `Start-Process -FilePath <rtss> -WorkingDirectory (Split-Path <rtss>)` (**tanpa RunAs**, sama seperti `run-monitor.bat`); tunggu proses muncul maks **2 dtk** | muncul → `[OK] RTSS dijalankan`; tidak muncul → `[!] RTSS gagal dijalankan` → lanjut |
| tidak ketemu | **bukan gagal** — hint, exit code tetap 0 | `[i] RTSS tidak ditemukan — angka FPS tidak akan muncul…` (Cyan, `[i]` D13) |

### 3.2 `server.py` `read_fps()` → `rtss_installed`

- Tambah key `"rtss_installed": <bool>` di `out` (bentuk lama utuh).
- Nilai: cek file kandidat (1)-(4) **atau** registry uninstall (sama seperti 3.1, lewat `winreg` stdlib — bukan subprocess; `server.py` belum meng-import `winreg` → tambah `try: import winreg except ImportError: winreg = None` di blok import, non-Windows/absen → anggap tidak terpasang) → True kalau ketemu.
- **Cache 60 dtk** di level modul: `RTSS_CACHE = {"at": 0.0, "installed": False}`; hanya refresh kalau `time.time() - at >= 60` (edge #25: jangan scan registry tiap sampel). Thread-safe: sampler satu-satunya pemanggil `read_fps()`; `/api/live` membaca snapshot tersimpan — tidak perlu lock tambahan.
- `status` tetap `'OFFLINE'` kalau `not rtss_running and not msi_running` (tidak berubah).

---

## 4. A4 — Kontrak stale di `server.py` (D7–D8)

| Item | Kontrak |
|---|---|
| `fetch_lhm` default | `timeout=2` (dari 4). `build_snapshot` tetap memanggil `fetch_lhm(CFG["lhm_url"])` → ikut 2 dtk. Sampler tidak stall > 2 dtk |
| `STATE` | tambah `"lhm_last_ok_ts": 0.0` |
| Konstanta | `STALE_MAX_S = 15` |
| `build_snapshot` — LHM sukses | `STATE["lhm_last_ok_ts"] = time.time()`; `snap["source"] = {"lhm": True, "lhm_sensors": N, "lhm_age_s": 0.0}` |
| `build_snapshot` — LHM gagal | `last = STATE["lhm_last_ok_ts"]`; `age = round(now - last, 1)` kalau `last > 0` else `None`; `snap["source"] = {"lhm": False, "lhm_error": err, "lhm_age_s": age}` |
| Nilai lama ditahan | kalau `age is not None and age <= STALE_MAX_S` **dan** `STATE["latest"]` ada → salin dari snapshot sebelumnya (`STATE["latest"]`): `cpu`, `gpu`, `storage`, `alerts` (utuh), dan dari `memory`: `dimms`, `slots`, `dimm_temp_max`, `dimm_temp_min`, `band`, `band_limits`, `slot_spread`, `slots_total`, `slots_used`; `memory.used_gb/total_gb/avail_gb/percent_psutil/load` tetap nilai baru (psutil). `ts/time/date/fps/system/network/battery` tetap baru |
| Nilai kedaluwarsa | `age > 15` atau `last == 0` (belum pernah sukses) → biarkan semua nilai LHM `None` seperti sekarang (`--`) |
| `/api/live` | bentuk **tidak berubah**: `{ok, lhm, lhm_error, samples, config, control_token, data}`; field baru hanya di dalam `data.source.lhm_age_s` dan `data.fps.rtss_installed`; `lhm` = `STATE["lhm_ok"]` |
| `/api/health` | bentuk tidak berubah: `{ok:true, lhm, samples, uptime_s}` |
| `/api/history` & `history_point` | **titik saat `snap["source"]["lhm"] is False` → field LHM di-null-kan**: `cpu, gp, ss, rm, pw, gpw, r1, r2, vrm = None`; `ld` (beban CPU, psutil), `bt` (baterai), `fps` tetap nilai baru; `t` tetap. Alasan: grafik tidak boleh menggambar angka basi sebagai nyata (plan §8.1) — `null` memutus segmen di chart (kontrak yandere) |
| `data.ts` | tetap epoch detik float |

Catatan implementasi (B1, verified Kage): `memory.used_gb`/`avail_gb` aslinya cuma dari LHM; saat LHM mati ditambah fallback ke `used_gb_psutil`/`avail_gb_psutil` supaya donut memori tetap punya angka (psutil, bukan LHM). Boleh — bukan perubahan kontrak.

---

## 5. A5 — Kontrak dashboard (`adapt()` + `render()`)

### 5.1 Field baru dari `adapt(snap)` (D10)

`snap` = envelope `/api/live` / event `sample`; `s = snap.data`; `f = s.fps || {}`; `src0 = s.source || {}`:

| Field output | Rumus | Catatan |
|---|---|---|
| `lhm` | `src0.lhm === true` | false kalau absen |
| `lhmAge` | `src0.lhm_age_s != null ? Number(src0.lhm_age_s) : null` | null kalau absen |
| `fpsStatus` | `f.status \|\| null` | `'OFFLINE'` / `'STANDBY'` |
| `rtssInstalled` | `f.rtss_installed === true ? true : (f.rtss_installed === false ? false : undefined)` | `undefined` kalau field absen (server lama) |
| `rtssRunning` | `f.rtss_running === true` | opsional, untuk debug |

Semua field baru **opsional-safe**: absen → perilaku lama (fallback teks lama). `emptyData()` tidak perlu diubah (tambahkan default `lhm:true, lhmAge:null, fpsStatus:null, rtssInstalled:undefined`).

Turunan di `render(d)`:
- `stale = d.ready && d.lhm === false && d.lhmAge != null && d.lhmAge <= 15`
- `kosong = d.ready && d.lhm === false && !stale`
- Sebelum sampel pertama (`ready=false`) → tidak ada tanda basi (jangan kedip "tidak menjawab").

### 5.2 Baris status kartu `#temps` — **S5 (DISETUJUI)**

Ganti `<div>${bandLabel(band,y)}, ${l}</div>` di 3 kartu (CPU/GPU/SSD) jadi:

| Kondisi | Teks | Warna |
|---|---|---|
| normal | `${bandLabel(band, y)}, ${l}` (tetap) | (tetap) |
| `stale` | `Data basi ${Math.round(d.lhmAge)} dtk, ${l}` | `var(--acc)` |
| `kosong` | `LHM tidak menjawab, ${l}` | `var(--acc)` |

- `l` tetap label batas per kartu (`batas 100°`, `throttle 95°`, `awas 70°`).
- Kartu FPS tidak kena S5.
- `#infoSrc` (di `#infoCard`, default terlipat) tetap diisi 3 keadaan (detail):
  - normal: `Sumber: LibreHardwareMonitor, N sensor`
  - stale: `Sumber: LibreHardwareMonitor tidak menjawab · data basi N dtk`
  - kosong: `Sumber: LibreHardwareMonitor tidak menjawab · data kosong`

### 5.3 Tile FPS (D9a)

Kalau `v(d.fps) == null` dan `d.fpsStatus === 'OFFLINE'` (dan `d.bands.fps !== 'critical'`):
- `d.rtssInstalled === false` → teks `.mute` = `RTSS belum terpasang`
- `d.rtssInstalled === true` → `RTSS belum jalan`
- `d.rtssInstalled === undefined` → fallback teks lama `Menunggu game / aplikasi 3D`
- `d.fpsStatus !== 'OFFLINE'` (RTSS/`MSI jalan`, tidak ada game) → teks lama (yandere: `Main sama siapa? Aku nunggu.`).

### 5.4 Penanda basi (D9d)

- Set atribut `data-stale="1"` di **`#temps`, `#ram`, `#cores`, `#power`** saat `stale`; hapus atribut saat normal / `kosong`.
- CSS: `[data-stale="1"] .big { opacity: .6 }` — **teks status tidak diredupkan** (tetap ≥4.5:1); warna status pakai `var(--acc)`.
- **`--b-warn` tidak ada di CSS (0 hit) → jangan dipakai; `--warm` dilarang untuk teks status** (kontras 1.95–2.13:1 di tema terang). `#power` ikut (bukan opsional).
- Tanpa elemen baru; `#say` tidak dipakai; `localStorage` tidak berubah.

### 5.5 Placeholder `#ram` saat `kosong` (Haru §4.7 — DISETUJUI, sudah diimplementasi)

Saat `kosong` (>15 dtk / belum pernah sukses) `memory.dimms`/`slots` tidak disalin → `ram: []` → `#ram` jadi grid kosong tanpa jejak. Kontrak: kalau `d.ram.length === 0` → render satu kartu placeholder (tanpa CSS/elemen baru):
`<div class="card">RAM<div class="big">--<em>°C</em></div><div class="bar"><b style="width:0%"></b></div><div class="mute">—</div></div>`
(sejajar dengan fallback `#cores` `<div>—</div>` dan `#procs` baris `—`). Sudah diimplementasi Kaze (`dashboard.html:361`).

---

## 6. Struktur file & versi

```
C:\Ouput Shiro\Monitoring\Project\
├─ miteru\miteru.ps1            ← EDIT (F1–F3): Step-Lhm +3b config, Step-LhmStart restart+W-LHM baru, 5b RTSS
├─ server.py                    ← EDIT (B1–B3): timeout 2, lhm_last_ok_ts/lhm_age_s, salin nilai ≤15 dtk, history null, rtss_installed
├─ dashboard.html               ← EDIT (F4): adapt field baru, S5, tile FPS, data-stale, #infoSrc 3 keadaan
├─ LibreHardwareMonitor\LibreHardwareMonitor.config (+ .bak)  ← runtime, ditulis Miteru (3b)
├─ config.json, Miteru.exe, run-monitor.bat, lhm.zip, fonts\, logo\   ← JANGAN SENTUH
└─ docs\architecture-fix-lhm.md (ini) · plan-fix-lhm-kosong.md · ui-spec-fix-lhm.md · bug-report-fix-lhm.md (QA)
```

| Lapisan | Dipakai | Versi |
|---|---|---|
| PowerShell | `miteru.ps1` | 5.1.26100.10248 (bawaan) — `[xml]`/`XmlWriter`/`Expand-Archive` stdlib, tanpa modul baru |
| Python | `server.py` | stdlib + psutil existing; `winreg` (stdlib) untuk registry RTSS; tanpa paket baru |
| Frontend | `dashboard.html` | vanilla JS, 0 CDN, 20 tema tetap |
| LHM | v0.9.6 + config 7 kunci | port 8085 |
| RTSS | MSI Afterburner / RivaTuner | eksternal, opsional |

---

## 7. Catatan / bentrok

1. **S5 disetujui** (Hime + arsitek): tanda basi wajib di baris status kartu `#temps` karena `#infoCard` default terlipat. `#infoSrc` tetap diisi untuk detail.
2. **`#power` ikut `data-stale`** (bukan opsional) — Daya/Clock/Tegangan/VRAM juga data LHM.
3. **Warna**: `var(--acc)`; `--b-warn` tidak ada (0 hit), `--warm` dilarang untuk teks (kontras tema terang).
4. **`[i]` Cyan** untuk info non-gagal (RTSS tidak ditemukan); `[OK]/[!]/[X]` tetap. Penomoran langkah **tetap `[1/6]`–`[6/6]`**; 3b & 5b sub-baris. Warning lama `Dashboard akan mencoba lagi sendiri.` **0 hit**.
5. **`/api/history` saat `lhm:false` → null** untuk field LHM (keputusan plan §8.1); `ld`, `bt`, `fps` tetap.
6. **`STALE_MAX_S = 15`**; timeout `fetch_lhm` 2 dtk.
7. **`rtss_installed`** di server: file kandidat (1)-(4) + registry, **cache 60 dtk** (jangan scan tiap sampel).
8. **UAC**: 3b tanpa UAC; langkah 5 bisa 0–2 prompt (kill + start) tergantung kondisi; firewall tetap 1 prompt kalau rule belum ada; Matikan dari web tetap prompt `taskkill` LHM.
9. **`run-monitor.bat` tidak diubah** — tetap utility yang tidak menulis config LHM/RTSS.
10. **Regresi**: 20 tema, `#bgk`, lipat 5 h2, tooltip, Segarkan/Jeda/Restart/Matikan, kartu Koneksi USB, fullscreen, installer — tidak disentuh; `adapt()` wajib tahan field baru absen.

---

## 8. Peta QA (Q1–Q5) ke kontrak

| Q | Cek kontrak |
|---|---|
| Q1 | AC1: backup config bos → rename `LibreHardwareMonitor.config` → matikan LHM → `Miteru.exe -NoPause` → `[OK] config LHM ditulis (7 kunci)`, file berisi 7 kunci, 8085 listen, `curl /api/live` → `cpu.temp` angka, `lhm:true`, `source.lhm_age_s:0.0`; kembalikan config bos |
| Q2 | AC2: config bos 2,6 MB → hapus 1 kunci + ubah 1 nilai → jalankan 3b → `<add` sesudah ≥ sebelum, kunci plot utuh, `listenerPort=8085`, `.bak` ada; jalankan lagi → `[OK] config LHM sudah lengkap` |
| Q3 | AC3: RTSS mati → `[OK] RTSS dijalankan` + `Get-Process RTSS` + `fps.rtss_running:true`; RTSS tidak ada → `[i] RTSS tidak ditemukan…` exit 0 + `fps.rtss_installed:false` + tile `RTSS belum terpasang`; RTSS jalan tanpa game → tile teks lama. **Bukti cukup `rtss_running:true` + teks tile; angka FPS nyata saat game boleh belum teruji (keputusan bos #5)** |
| Q4 | AC4: LHM dimatikan → 0–15 dtk: `source.lhm:false`, `lhm_age_s` naik, angka lama + `data-stale="1"` di `#temps/#ram/#cores/#power` + `Data basi N dtk, batas 100°` (`var(--acc)`) + `#infoSrc` `… data basi N dtk`; >15 dtk: `--` + `LHM tidak menjawab, batas 100°` + `#infoSrc` `… data kosong` + `data-stale` hilang; `/api/history` titik saat itu `cpu:null`; stub delay 5 dtk → sampler ~1–2 dtk (bukan 5), `lhm_age_s` naik |
| Q5 | AC5 regresi: 20 tema, `#bgk`, lipat 5 h2, tooltip, 4 tombol, `#connCard` USB, fullscreen, menu 1/2, `Miteru.exe -NoPause`, `@font-face` 5, `rnd(` 0, console error 0, `logs\miteru-setup.log` tetap; belum teruji: FPS angka saat game nyata, RTSS tidak terpasang asli |
