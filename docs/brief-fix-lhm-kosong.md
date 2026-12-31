# BRIEF — Fatal: dashboard kosong (`--`) di instalasi baru + FPS hilang

## Laporan bos

1. Teman bos install dari GitHub di laptopnya. Semua langkah Miteru jalan. Tapi dashboard
   kosong: CPU/GPU/SSD `-- °C`, daya/clock/tegangan `--`, VRAM `--`, grafik kosong.
   Yang muncul cuma beban CPU 12% dan Disk C 90 GB (dua-duanya dari psutil, bukan LHM).
   Screenshot: `docs/evidence/lhm-kosong.png`.
2. Bos sendiri: kadang suhu nggak realtime, kayak dummy. FPS nggak muncul padahal lagi main game.

## Temuan awal (gw cek sebelum brief ini, perlu diverifikasi)

**A. Web server LHM mati di instalasi baru.**
`lhm.zip` cuma bawa `LibreHardwareMonitor.exe.config`. File setting `LibreHardwareMonitor.config`
nggak ada di zip → LHM jalan dengan default → `runWebServerMenuItem=false` → port 8085 nggak
pernah buka → `fetch_lhm` gagal → semua suhu `--`.
Di laptop bos jalan karena `LibreHardwareMonitor\LibreHardwareMonitor.config` di folder LHM
sudah ada `runWebServerMenuItem=true` (sisa setup manual dulu).
`miteru\miteru.ps1` sama sekali nggak nyentuh config LHM (sudah gw grep: nggak ada).

**B. FPS butuh RTSS, dan Miteru nggak pernah nyalain RTSS.**
`run-monitor.bat` lama nyalain RTSS, tapi path-nya hardcode
`C:\Tools\MSI Afterbunner\RivaTuner Statistics Server\RTSS.exe` (laptop bos).
`miteru.ps1` nggak nyebut RTSS sama sekali. Di laptop bos sekarang RTSS nggak jalan → FPS `--`.

**C. "Suhu nggak realtime" belum jelas.** Kandidat: `fetch_lhm` timeout 4 dtk (saat game berat
LHM bisa lambat), atau nilai lama nggak ditandai basi.

## Yang harus dibenahi

### A. LHM web server otomatis (WAJIB, ini penyebab `--`)

- Sebelum LHM start (atau sebelum restart), tulis/tambal
  `LibreHardwareMonitor\LibreHardwareMonitor.config` dengan kunci:
  `runWebServerMenuItem=true`, `listenerIp=+`, `listenerPort=8085`,
  `authenticationEnabled=false`, `startMinMenuItem=true`, `minTrayMenuItem=true`.
- Kalau file sudah ada: tambal kunci yang kurang saja, jangan hapus kunci lain (file bisa
  sampai 2,6 MB, isinya ribuan setting sensor/plot).
- Kalau LHM sudah jalan tapi port 8085 nggak buka: restart LHM setelah config ditulis.
- Jangan andalkan warning lama ("Dashboard akan mencoba lagi sendiri") — itu bikin user bingung.

### B. RTSS / FPS

- Cari RTSS di: path bos (`C:\Tools\MSI Afterbunner\RivaTuner Statistics Server\RTSS.exe`),
  path umum (`C:\Program Files (x86)\MSI Afterburner\RivaTuner Statistics Server\RTSS.exe`,
  `C:\Program Files\RivaTuner Statistics Server\RTSS.exe`, `%ProgramFiles%\MSI Afterburner\...`),
  atau registry uninstall.
- Kalau ada dan belum jalan → start (seperti `run-monitor.bat` lama).
- Kalau nggak ada → tile FPS di dashboard kasih pesan jelas ("RTSS belum terpasang"),
  bukan cuma `--`, dan launcher print hint.

### C. "Suhu nggak realtime"

- Periksa apa yang user lihat kalau LHM timeout / lambat: harus jelas, bukan angka beku.
- Kalau ada nilai basi (stale), beri tanda.
- Ukur: simulasi data.json lambat (delay 5 dtk) → apa yang tampil.

## Kriteria lulus

- **AC1** Mesin tanpa `LibreHardwareMonitor.config` (baru) → Miteru → suhu CPU/GPU/SSD muncul
  (bukan `--`), port 8085 kebuka.
- **AC2** Config LHM yang sudah ada nggak rusak: kunci lain tetap, yang ditambal cuma yang kurang.
- **AC3** RTSS ada tapi mati → Miteru nyalain → FPS kebaca saat game. RTSS nggak ada →
  tile FPS kasih pesan jelas.
- **AC4** LHM mati/timeout → dashboard kasih tahu, bukan angka beku.
- **AC5** Nggak ada regresi: menu, installer, lipat, tema, 0 error konsol.

## Bukti yang dilaporkan

Log + screenshot: 8085 sebelum/sesudah, isi config LHM sebelum/sesudah, dashboard dengan suhu
angka, tile FPS saat RTSS ada/nggak ada, kasus LHM mati.
