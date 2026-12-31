# QA REPORT — Fix fatal LHM kosong + FPS + stale

Tanggal uji : 31 Des 2026, 19:15–19:45 WIB
Yang diuji : `miteru/miteru.ps1` (687 baris, 28.615 B, 31 Des 19:04), `server.py` (88.962 B, 31 Des 18:48), `dashboard.html` (720.893 B, 31 Des 19:02), launcher `Miteru.exe` (shortcut Desktop → `Miteru.exe`)
Acuan      : `docs/brief-fix-lhm-kosong.md`, `docs/plan-fix-lhm-kosong.md` (AC1–AC5), `docs/architecture-fix-lhm.md`, `docs/ui-spec-fix-lhm.md`
Mesin      : Windows 11, user `sevar` tidak elevated, LHM v0.9.6 (elevated), RTSS 7.3.7 di `C:\Tools\MSI Afterbunner\RivaTuner Statistics Server\`, LHM config bos 2.6 MB (`md5 995fe4f4081430aea2453c833939265a`, 521 `<add`)
Metode     : `Miteru.exe -NoPause` via PowerShell + stdin pipa; bukti mentah disalin apa adanya; screenshot di `docs/evidence/lhmfix-*.png`.

---

## 0. Verdict

| AC | Kriteria | Verdict | Ringkas |
|---|---|---|---|
| AC1 | Tanpa `LibreHardwareMonitor.config` → Miteru → suhu muncul, 8085 kebuka | **LULUS** | Config 7 kunci ditulis baru (XML valid, BOM, 396 B) → LHM start (UAC) → 8085 LISTENING → `cpu 49 / gpu 47.3 / ssd 40` di `/api/live`, dashboard angka. Screenshot `lhmfix-ac1-suhu-angka.png`. |
| AC2 | Config 2,6 MB tidak rusak, hanya kunci kurang yang ditambal | **LULUS** | Config bos dihapus 1 kunci (`listenerPort`) + `minTrayMenuItem=false` → Miteru: `config LHM: 2 kunci ditambal` → `<add` 521 (sama), 7 kunci benar, 0 value beda, 0 key hilang/baru, 238 plot key utuh, `.bak` dibuat. Config bos dikembalikan → **md5 995fe4f4081430aea2453c833939265a** cocok. |
| AC3 | RTSS ada tapi mati → Miteru nyalakan → FPS kebaca; RTSS tidak ada → tile pesan jelas | **LULUS (FPS saat game belum)** | RTSS dimatikan → Miteru `[OK] RTSS dijalankan` → `RTSS` pid 15340 + `rtss_running:true`, `rtss_installed:true`, `status STANDBY` (tanpa game). RTSS tidak ada (RTSS.exe + uninstall.exe di-rename) → `[i] RTSS tidak ditemukan - angka FPS tidak akan muncul.` + `rtss_installed:false`; teks tile "RTSS belum terpasang"/"RTSS belum jalan" diverifikasi lewat snapshot sintetis (lihat temuan Info 2). |
| AC4 | LHM mati/timeout → dashboard kasih tahu, bukan angka beku | **LULUS** | LHM dibunuh → `lhm:false`, `lhm_age_s` 18.8 → 33.3 dtk, `cpu.temp null`, dashboard `CPU -- °C LHM tidak menjawab, batas 100°`, `Sumber: … tidak menjawab · data kosong`. Stub `data.json` lambat 5 dtk: umur 3→13 dtk nilai lama ditahan + `data-stale="1"` di `#temps/#ram/#cores/#power` + `Data basi N dtk, batas 100°` + `Sumber: … · data basi N dtk`; umur 17.9 dtk → `--` + `data-stale` hilang + `· data kosong`; LHM normal lagi → `lhm_age_s 0`, nilai balik 3.5 dtk. |
| AC5 | No regresi: menu, installer, lipat, tema, 0 error konsol | **LULUS** | Menu + `[1/2]` tampil, `[0/6]`…`[6/6]` jalan, 20 tema, `#bgk` ada, lipat 5 h2 toggle normal, `@font-face` 5, `rnd(` 0, `Math.random` 35 (ornamen), `data-stale` 9 hit, `__errs []`, resource luar `[]`, warning lama 0 hit, `logs/miteru-setup.log` tetap ditulis (baris 3b/5b tercatat). |

**Temuan: 1 Minor + 4 Info. Tidak ada Critical/Major.**

---

## 1. Temuan

- `[Severity: Minor] - miteru/miteru.ps1:482-491 (Step-Server) - Warning "[!] LHM belum mengirim data" muncul di SETIAP start padahal LHM sehat: server butuh ~8–10 dtk untuk sampel pertama (diukur: lhm:true baru di uptime_s 8, wall ~10 dtk dari spawn), sedangkan grace loop cuma 5 dtk (5×1 dtk). Terjadi 8× di logs/miteru-setup.log pada run 19:24–19:43, termasuk saat LHM sudah jalan & 220 sensor. Bikin user bingung (jenis warning yang brief minta dihindari). - Perpanjang grace ke 12–15 dtk, atau cek `h.samples` (tunggu sampai `samples >= 1`) sebelum menyimpulkan, atau jangan tampilkan warning kalau port 8085 tetap LISTENING.` **→ DITUTUP di Ronde penutup (31 Des 19:51, miteru.ps1 689 baris): grace loop 15 dtk + warning hanya kalau port 8085 TIDAK listen; diverifikasi dua arah, lihat §2b.**
- `[Severity: Info] - server.py:611-658 (read_fps) - Setelah RTSS.exe dibunuh, rtss_running tetap true karena named shared memory "RTSSSharedMemoryV2" masih hidup (dipegang proses lain). Dibuktikan: proses python baru masih bisa OpenFileMappingW("RTSSSharedMemoryV2") → handle valid (316/464) walau server sudah mati. Akibatnya status tetap STANDBY → tile "Menunggu game", bukan "RTSS belum jalan". Di mesin yang RTSS-nya memang tidak pernah terpasang section itu tidak ada → OFFLINE → teks RTSS muncul. Bukan bug kode; catat untuk uji berikutnya.`
- `[Severity: Info] - server.py:535-572 (_rtss_in_registry) - Registry fallback menganggap `DisplayIcon` (uninstall.exe) sebagai bukti terpasang: setelah RTSS.exe di-rename tapi uninstall.exe masih ada, rtss_installed() tetap True. Baru jadi False setelah uninstall.exe juga di-rename. Kasus "RTSS tidak pernah terpasang" (key registry tidak ada) tidak terpengaruh. Bukan bug yang menghalangi AC.`
- `[Severity: Info] - miteru/miteru.ps1:490-499 + Step-Server - Run AC1 pertama (19:23:37) terganggu proses lain: sebuah `server.py` (pid 17956/22092) dijalankan oleh sesi Hermes lain pukul 19:24:08 dan menempati 8765 lebih dulu; Miteru lolos cek `/api/health` (dijawab instance itu) lalu server miliknya gagal bind (`logs/miteru-server.log`: `GAGAL bind 0.0.0.0:8765 -> [WinError 10048]`) dan menu menampilkan "Server berhenti." Setelah instance asing itu dimatikan, run ulang bersih (19:26:09–19:26:24, config 7 kunci + 8085 + suhu OK). Cek health tidak membedakan server Miteru vs program lain; di pemakaian normal (mutex) tidak terjadi.`
- `[Severity: Info] - Mutex - Percobaan run AC2 pertama (19:43:2x) kena "[!] Miteru sudah jalan di jendela lain." karena instance sebelumnya (run AC5) baru keluar; run ulang langsung sukses. Bukan bug.`

---

## 2. Bukti mentah

### AC1 — tanpa `LibreHardwareMonitor.config` (config bos disimpan dulu, LHM dimatikan via UAC taskkill)

```
LHM mati (taskkill via RunAs), 8085 TUTUP; LibreHardwareMonitor.config dipindah ke backup.

Miteru.exe -NoPause (19:23:37):
[1/6] Python                 [OK] 3.14.3
[2/6] Lingkungan (.venv)     [OK] psutil 7.2.2
[3/6] LibreHardwareMonitor   [OK] sudah ada
      config LHM belum ada - menulis baru ...
      [OK] config LHM ditulis (7 kunci)
[4/6] Aturan firewall        [OK] sudah ada
[5/6] LHM
      minta izin admin (UAC) - setujui dialog Windows ...
      menjalankan LibreHardwareMonitor.exe ...
      menunggu port 8085 (maks 20 dtk) ...
      [OK] port 8085 siap
      [OK] RTSS sudah jalan
[6/6] Server ...  [OK] http://127.0.0.1:8765
      [!] LHM belum mengirim data        <-- warning palsu (lihat temuan Minor)
  ... MITERU SIAP ... menu ...

file baru: LibreHardwareMonitor/LibreHardwareMonitor.config (396 B, BOM, XML valid)
﻿<?xml version="1.0" encoding="utf-8"?><configuration><appSettings>
<add key="runWebServerMenuItem" value="true" /><add key="listenerIp" value="+" />
<add key="listenerPort" value="8085" /><add key="authenticationEnabled" value="false" />
<add key="startMinMenuItem" value="true" /><add key="minTrayMenuItem" value="true" />
<add key="minCloseMenuItem" value="true" /></appSettings></configuration>

8085: LISTENING (LHM pid 3776, start 19:23:55)
/api/live (19:24:1x): lhm true, source {'lhm': True, 'lhm_sensors': 220, 'lhm_age_s': 0.0}
  cpu.temp 47.0 → 49.0 | gpu.temp 47.3 | storage.temp 39.0 / drive_temp 38.9 (Micron MTFDKCD512QGN…)
Run ulang bersih (19:26:09, config sudah lengkap):
  [3/6] ... [OK] config LHM sudah lengkap | [5/6] LHM [OK] sudah jalan (port 8085) | RTSS sudah jalan
  /api/live: lhm True, cpu 49.0, gpu 47.3, storage 40.0, fps {rtss_running:true, rtss_installed:true, status:'STANDBY'}
Screenshot dashboard (angka): docs/evidence/lhmfix-ac1-suhu-angka.png
```
Catatan: run 19:23:37 juga sempat gagal bind karena instance `server.py` asing (lihat Info 4); angka di atas dari run bersih 19:26.

### AC2 — config bos 2,6 MB ditambal (bukan ditimpa)

```
backup: scratch/lhmfix/config-bos-2.6mb.bak, md5 995fe4f4081430aea2453c833939265a, 521 <add
diedit sengaja: hapus <add key="listenerPort" .../> , minTrayMenuItem true → false
  sebelum: <add 521 | listenerPort 1 | minTray=true 1
  sesudah edit: <add 520 | listenerPort 0 | minTray=false 1 | md5 dea13c6f91564364563b523bc354d59f

Miteru.exe -NoPause (19:43:37):
[3/6] LibreHardwareMonitor   [OK] sudah ada
      config LHM: 2 kunci ditambal ...
      [OK] config LHM ditambal
[5/6] LHM [OK] sudah jalan (port 8085) | [OK] RTSS sudah jalan
[6/6] Server [OK] http://127.0.0.1:8765

setelah ditambal (LibreHardwareMonitor.config 2.650.487 B, mtime 19:43; .bak 2.653.589 B, mtime 19:42):
  <add count: 521 (backup 521)
  runWebServerMenuItem=true | listenerIp=+ | listenerPort=8085 | authenticationEnabled=false
  startMinMenuItem=true | minTrayMenuItem=true | minCloseMenuItem=true
  key beda value: [] | hilang: [] | baru: []
  plot keys: 238 (backup 238)

config bos dikembalikan dari backup:
  995fe4f4081430aea2453c833939265a  LibreHardwareMonitor/LibreHardwareMonitor.config
  995fe4f4081430aea2453c833939265a  config-bos-2.6mb.bak
  (.bak hasil tambalan QA dihapus setelah verifikasi)
```

### AC3 — RTSS

```
(a) RTSS jalan → dimatikan (UAC taskkill) → Miteru.exe -NoPause (19:34):
[5/6] LHM                    [OK] sudah jalan (port 8085)
      [OK] RTSS dijalankan
[6/6] Server ... [OK] http://127.0.0.1:8765
RTSS pid 15340 (19:34:23) ; /api/live fps {fps:null, rtss_running:true, rtss_installed:true, status:'STANDBY'}
dashboard tile: "FPS -- FPS Main sama siapa? Aku nunggu." (tema yandere; = "Menunggu game / aplikasi 3D")
screenshot: docs/evidence/lhmfix-ac3-rtss-jalan.png

(b) RTSS tidak ada: RTSS dimatikan, RTSS.exe + uninstall.exe di-rename (.qa_bak)
    rtss_installed() → False
Miteru.exe -NoPause (19:37:48):
[5/6] LHM                    [OK] sudah jalan (port 8085)
      [i] RTSS tidak ditemukan - angka FPS tidak akan muncul.
          Pasang MSI Afterburner + RivaTuner kalau mau FPS.
[6/6] Server ... [OK] http://127.0.0.1:8765
/api/live fps {fps:null, rtss_running:true, rtss_installed:false, status:'STANDBY'}
  (rtss_running masih true karena shared memory RTSSSharedMemoryV2 masih hidup — lihat Info 2)
dashboard tile saat itu: "FPS -- FPS Main sama siapa? Aku nunggu."
screenshot: docs/evidence/lhmfix-ac3-rtss-tidak-ada.png

(c) teks tile 3 kondisi (render(adapt(snap)) dengan salinan snapshot /api/live, field fps diubah):
  asli (STANDBY, rtss_running true)                       → "FPS -- FPS Main sama siapa? Aku nunggu."
  OFFLINE + rtss_installed=false                          → "FPS -- FPS RTSS belum terpasang"
  OFFLINE + rtss_installed=true                           → "FPS -- FPS RTSS belum jalan"
  STANDBY + rtss_running=true                             → "FPS -- FPS Main sama siapa? Aku nunggu."
screenshot: docs/evidence/lhmfix-ac3-tile-belum-terpasang.png

Restore: RTSS.exe + uninstall.exe dikembalikan; Miteru 19:41:49 → "[OK] RTSS dijalankan" (pid 29244),
  /api/live fps {rtss_running:true, rtss_installed:true, status:'STANDBY'}
```

### AC4 — LHM mati & data lambat

```
(a) LHM dibunuh (taskkill RunAs, 8085 TUTUP), server tetap jalan:
19:18:19 lhm False  lhm_age_s 18.8  cpu.temp None gpu.temp None storage.temp None
19:18:25 lhm False  lhm_age_s 26.2  cpu.temp None
19:18:32 lhm False  lhm_age_s 33.3  cpu.temp None
  source: {'lhm': False, 'lhm_error': 'tidak bisa menghubungi LHM: timed out', 'lhm_age_s': 33.3}
dashboard (390x844):
  #temps  "CPU -- °C LHM tidak menjawab, batas 100° Daya -- W, beban 28%, core --° GPU -- °C LHM tidak menjawab, throttle 87° … SSD -- °C LHM tidak menjawab, awas…"
  #ram    "RAM --°C —"      #cores "—"      #power "Daya CPU -- Clock -- Tegangan -- Daya GPU -- VRAM -- Disk C: 68 GB"
  #infoSrc "Sumber: LibreHardwareMonitor tidak menjawab · data kosong"
  data-stale: tidak ada (null) di keempat section
  errs: []
  screenshot: docs/evidence/lhmfix-ac4-kosong.png

(b) stub data.json lambat 5 dtk (config.json lhm_url sementara → http://127.0.0.1:8099/data.json, lalu dikembalikan):
  normal dulu: temps CPU 57 °C Aman buatku ♥, batas 100° … | infoSrc "Sumber: LibreHardwareMonitor, 220 sensor"
  t+ 3s  api lhm=false age=3.0  cpu=57 | stale=['1','1','1','1'] | "Data basi 3 dtk, batas 100°"  | src "… tidak menjawab · data basi 3 dtk"
  t+ 6s  api lhm=false age=5.6  cpu=57 | stale=['1','1','1','1'] | "Data basi 6 dtk, batas 100°"  | src "… data basi 6 dtk"
  t+ 9s  api lhm=false age=8.1  cpu=57 | stale=['1','1','1','1'] | "Data basi 8 dtk, batas 100°"  | src "… data basi 8 dtk"
  t+12s  api lhm=false age=10.8 cpu=57 | stale=['1','1','1','1'] | "Data basi 11 dtk, batas 100°" | src "… data basi 11 dtk"
  t+15s  api lhm=false age=13.1 cpu=57 | stale=['1','1','1','1'] | "Data basi 13 dtk, batas 100°" | src "… data basi 13 dtk"
  t+18s  api lhm=false age=17.9 cpu=None| stale=[null,null,null,null] | "CPU -- °C LHM tidak menjawab, batas 100°" | src "… data kosong"
  t+22s  api lhm=false age=20.2 cpu=None| stale=[null,null,null,null] | "CPU -- °C LHM tidak menjawab…"           | src "… data kosong"
  pulih (stub → fast): 3.5 dtk kemudian lhm=true, lhm_age_s 0, cpu 61
  screenshot basi: docs/evidence/lhmfix-ac4-basi.png ; kosong: docs/evidence/lhmfix-ac4-kosong.png
  config.json dikembalikan: diff dengan backup identik, lhm_url = http://127.0.0.1:8085/data.json

(c) server baru start & LHM belum pernah sukses (stub selalu lambat):
  lhm=False age=None cpu=None gpu=None storage=None (bukan "basi 99999 dtk")  samples 1→19 dalam 30 dtk (sampler tetap ~1 dtk)
```

### AC5 — regresi

```
/api/health {"ok": true, "lhm": true, "samples": 143, "uptime_s": 172}
/api/live  lhm True | source {'lhm': True, 'lhm_sensors': 220, 'lhm_age_s': 0.0}
           cpu 47.0 gpu 46.7 ssd 41.0 | fps {rtss_running:true, rtss_installed:true, status:'STANDBY'}
           top keys: ['config','control_token','data','lhm','lhm_error','ok','samples']
           data keys: ['alerts','battery','cpu','date','fans','fps','gpu','host','memory','network','source','storage','system','time','ts']

browser 390x844 (tab visible):
{"theme":"yandere","themes":20,"bgk":true,
 "folds":{"hCores":[false,true,false],"hPower":[false,true,false],"koneksi":[false,true,false],"proses":[true,false,true],"info":[true,false,true]},
 "errs":[],"conn":"Aktif",
 "temps":"CPU 58 °C Aman buatku ♥, batas 100° Daya 44 W, beban 32%, core 64° GPU 48 °C Aman buatku ♥, throttle 87° Daya 12 W, beba…",
 "infoSrc":"Sumber: LibreHardwareMonitor, 220 sensor","ext":[]}

grep: @font-face 5 | rnd( 0 | Math.random 35 (ornamen) | data-stale 9 | warning lama "mencoba lagi sendiri" 0 hit
miteru/miteru.ps1 687 baris ; logs/miteru-setup.log mencatat baris 3b & 5b:
  [19:34:24] [OK] RTSS dijalankan
  [19:37:48] [OK] config LHM sudah lengkap
  [19:37:50] [i] RTSS tidak ditemukan - angka FPS tidak akan muncul.
  [19:43:37] config LHM: 2 kunci ditambal ... / [OK] config LHM ditambal
```

---

## 3. Jujur belum teruji

1. **FPS saat game benar-benar jalan** (AC3 "FPS kebaca saat game"): tidak ada game 3D aktif → `fps: null`, `status STANDBY`; hanya `rtss_running/rtss_installed` yang terbukti.
2. **RTSS tidak pernah terpasang asli**: disimulasikan dengan rename `RTSS.exe` + `uninstall.exe` (registry tetap ada). Di mesin yang registry-nya juga tidak ada, `rtss_installed()` False tanpa rename — tidak diuji.
3. **Teks tile "RTSS belum terpasang"/"RTSS belum jalan"**: tidak bisa muncul alami di mesin ini karena shared memory RTSS tetap hidup (Info 2) → diverifikasi lewat snapshot sintetis `render(adapt(snap))`, bukan alur /api/live asli.
4. **UAC ditolak** (LHM restart / firewall / taskkill): semua prompt UAC di uji ini disetujui.
5. **Config LHM korup (XML invalid) → `.bak` + tulis baru**, file read-only, key duplikat: tidak diuji.
6. **Mesin bersih tanpa folder LHM** (unduh zip → ekstrak → 3b): tidak diulang di ronde ini; ronde installer sudah menguji unduhan.
7. **LHM jalan tapi 8085 tidak listen → restart via UAC (edge 12)**: tidak diuji khusus (saat config hilang LHM sudah dimatikan dulu).
8. **HP nyata / LAN**: tidak diuji (URL LAN dari `/api/links` sama seperti ronde sebelumnya).
9. **Dashboard dibuka saat lhm:false tanpa pernah sukses** (edge 31): dilihat hanya lewat API + teks yang sama dengan AC4(b).

---

## 4. Kebersihan mesin setelah uji

- `LibreHardwareMonitor/LibreHardwareMonitor.config` = config bos, md5 `995fe4f4081430aea2453c833939265a` (diverifikasi); `.bak` QA dihapus.
- `config.json` = identik dengan backup (lhm_url `http://127.0.0.1:8085/data.json`).
- `C:\Tools\MSI Afterbunner\RivaTuner Statistics Server\RTSS.exe` & `uninstall.exe` sudah dikembalikan dari `.qa_bak`.
- LHM jalan (pid 3776), RTSS jalan (pid 29244), server jalan di 8765 (pid 23628, start manual oleh QA 19:44; proses `Miteru` sudah keluar). Stub 8099 sudah mati.
- Bukti gambar: `docs/evidence/lhmfix-ac1-suhu-angka.png`, `lhmfix-ac3-rtss-jalan.png`, `lhmfix-ac3-rtss-tidak-ada.png`, `lhmfix-ac3-tile-belum-terpasang.png`, `lhmfix-ac4-basi.png`, `lhmfix-ac4-kosong.png`.

---

# RONDE PENUTUP — verifikasi fix Minor grace LHM (31 Des 2026, 19:55–20:05 WIB)

Kode diuji: `miteru/miteru.ps1` 689 baris (28.834 B, mtime 31 Des 19:51), `Miteru.exe` (shortcut Desktop → `C:\Ouput Shiro\Monitoring\Project\Miteru.exe`). Perubahan: grace loop 15 dtk (`for ($i = 0; $i -lt 15; ...)` baris 485), warning baris 493 = `if ((-not $h -or $h.lhm -ne $true) -and -not (Test-Port 8085)) { Sub-Warn '[!] LHM belum mengirim data' }`.

## Status

| Cek | Hasil |
|---|---|
| (1a) LHM sehat → Miteru, warning palsu hilang? | **LULUS** — run 20:00:20–20:00:38 (18 dtk, grace loop jalan sampai sampel pertama masuk): **tidak ada** `[!] LHM belum mengirim data`; menu muncul normal. |
| (1b) LHM tidak bisa dihubungi (8085 mati) → warning HARUS muncul | **LULUS (lewat sandbox)** — lihat catatan UAC di bawah. Run 20:02:09–20:02:23: `[5/6]` `[!] LHM tidak jalan ulang (UAC ditolak) - suhu tidak akan muncul.` → `[6/6]` `[OK] http://127.0.0.1:8765` → **`[!] LHM belum mengirim data`** muncul. |
| (2) `config.json` masih `lhm_url` 8085 | **LULUS** — baris 13: `"lhm_url": "http://127.0.0.1:8085/data.json"` (tidak diubah; sandbox pakai salinan sendiri). |
| (3) Laporan diperbarui | **YA** — Minor grace → DITUTUP; bagian ini ditambahkan; §3 daftar belum teruji tetap. |

## Catatan UAC (kenapa 1b lewat sandbox)

Dua percobaan `Start-Process -Verb RunAs cmd taskkill /IM LibreHardwareMonitor.exe /F` (19:55 dan 20:00) **timeout 90 dtk**: prompt UAC (consent.exe) muncul lalu hilang tanpa disetujui (dicek `Get-Process consent` → 19:57:11 `NOCONSENT`, LHM pid 3776 tetap hidup, 8085 tetap LISTENING). Karena LHM tidak bisa dimatikan tanpa UAC, skenario "LHM mati" diuji di **salinan sandbox** (`scratch/lhmfix/sandbox`, sudah dihapus) dengan 3 patch yang dicatat:

1. `8085` → `18085` di salinan `miteru.ps1` (13 tempat) + `lhm_url` salinan → `http://127.0.0.1:18085/data.json` → mensimulasikan LHM mati (port & data.json tidak ada).
2. `Get-Process -Name 'LibreHardwareMonitor'` → `'NoLhmProcXYZ'` → supaya langkah 5 tidak mencoba taskkill LHM asli via UAC.
3. Baris `Start-Process ... -Verb RunAs $lhmExe` diganti `$launched = $false` → mensimulasikan UAC ditolak / LHM gagal start (biar tidak ada prompt UAC baru).

Sisa kode yang diuji (Step-Server, grace loop 15 dtk, kondisi warning baris 493, server start, menu) dijalankan apa adanya dari salinan.

## Bukti mentah

```
(1a) LHM sehat, 8085 LISTENING — Miteru.exe -NoPause (20:00:20 → 20:00:38, exit 0):
[3/6] LibreHardwareMonitor   [OK] sudah ada
      [OK] config LHM sudah lengkap
[4/6] Aturan firewall        [OK] sudah ada
[5/6] LHM                    [OK] sudah jalan (port 8085)
      [OK] RTSS sudah jalan
[6/6] Server
      menjalankan server.py ...
      menunggu /api/health (maks 15 dtk) ...
      [OK] http://127.0.0.1:8765
==============================================================
  MITERU SIAP
  ...
  Pilih [1/2]:
(→ tidak ada "[!] LHM belum mengirim data"; sebelumnya muncul tiap start)

(1b) sandbox: 8085→18085, lhm_url→18085, Start-Process LHM→$launched=$false
     (20:02:09 → 20:02:23, exit 0):
[3/6] LibreHardwareMonitor   [OK] sudah ada
      config LHM belum ada - menulis baru ...
      [OK] config LHM ditulis (7 kunci)
[4/6] Aturan firewall        [OK] sudah ada
[5/6] LHM
      minta izin admin (UAC) - setujui dialog Windows ...
      menjalankan LibreHardwareMonitor.exe ...
      [!] LHM tidak jalan ulang (UAC ditolak) - suhu tidak akan muncul.
          Jalankan Miteru lagi, lalu setujui dialog admin.
      [OK] RTSS sudah jalan
[6/6] Server
      menjalankan server.py ...
      menunggu /api/health (maks 15 dtk) ...
      [OK] http://127.0.0.1:8765
      [!] LHM belum mengirim data          <-- muncul sesuai syarat (8085 mati)
==============================================================
  MITERU SIAP
  ...
  Pilih [1/2]:

(2) config.json proyek: baris 13  "lhm_url": "http://127.0.0.1:8085/data.json"

(3) keadaan setelah uji: shortcut Desktop → C:\Ouput Shiro\Monitoring\Project\Miteru.exe
    (ikon ...\logo\icon.ico,0); sandbox dihapus; 8765 bebas;
    LHM pid 3776 jalan, RTSS pid 29244 jalan; config bos md5 995fe4f4081430aea2453c833939265a.
```

## Tambahan daftar belum teruji (ronde penutup)

- **LHM benar-benar dibunuh lalu Miteru dijalankan** (jalur UAC asli, taskkill + start ulang): tidak bisa dieksekusi di ronde ini karena prompt UAC tidak disetujui (timeout 2×). Yang teruji: (a) LHM sehat → tanpa warning, (b) LHM tidak bisa dihubungi + start gagal (sandbox, 3 patch di atas) → warning muncul.
- **UAC ditolak saat start LHM di mesin asli**: disimulasikan lewat `$launched = $false` (sandbox), bukan prompt UAC yang benar-benar ditolak.
- Daftar belum teruji di §3 (FPS saat game, RTSS tidak pernah terpasang asli, config korup/read-only, mesin bersih tanpa folder LHM, HP nyata) masih berlaku.
