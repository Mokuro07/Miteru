# BRIEF REVISI — Koneksi Wireless tahan putus + Mode Wired

Proyek: **Monitor Suhu Laptop** (`C:\Users\sevar\laptop-monitor`)
Status: aplikasi sudah jalan & stabil. Ini **revisi koneksi**, bukan bangun ulang.

## 0. Kondisi sekarang (fakta terukur, jangan diasumsikan lain)

| Hal | Kenyataan |
|---|---|
| Backend | `server.py` — `http.server.ThreadingHTTPServer`, bind `0.0.0.0:8765` |
| Sensor | LibreHardwareMonitor di `127.0.0.1:8085` + `psutil` + `nvidia-smi` |
| Frontend | `dashboard.html` — SPA vanilla JS satu file, chart pakai `<canvas>` |
| Endpoint ada | `GET /`, `/api/live`, `/api/history`, `/api/health`, `/healthz`, `POST /api/restart`, `POST /api/shutdown` |
| Riwayat | `STATE["history"]` = `deque(maxlen = history_minutes*60/poll_seconds)` → **murni di RAM** |
| Polling | `poll_seconds: 1` (config.json) |
| CSV | `csv_write()` jalan tiap `csv_interval_seconds: 15` ke `logs/` |
| IP | `get_lan_ip()` cuma satu IP (UDP socket ke 8.8.8.8) → selalu IP Wi-Fi |
| Klien | `schedule()` → `setTimeout(pull().then(pullHist), POLL*1000)` |

**Kelemahan yang jadi sasaran revisi (sudah diverifikasi di kode):**

1. `fetch("/api/live")` **tanpa timeout / AbortController**. Saat Wi-Fi putus, request
   bisa menggantung puluhan detik; `schedule()` tetap menembak tiap detik → request
   menumpuk, UI beku di angka terakhir, baru "terputus" setelah TCP gagal.
2. `catch` cuma set `led bad` + teks "terputus". **Tidak ada backoff, tidak ada retry
   segera** saat jaringan kembali (`online` event tidak dipakai).
3. Riwayat **hilang total kalau `server.py` restart** (deque di RAM). CSV ada tapi
   tidak pernah dipakai untuk memulihkan grafik.
4. Tidak ada transport push. Semua tarik-tarik tiap 1 detik.
5. `get_lan_ip()` tidak pernah melihat interface USB tethering.

## 1. REVISI A — Wireless (Wi-Fi sama) tahan putus

Tujuan user: **"begitu terputus, langsung auto nyambung lagi, riwayat suhu 1 jam
tidak hilang cuma karena sinyal terputus."**

### A1. Klien: gagal cepat, nyambung cepat
- Semua `fetch` pakai `AbortController` + timeout pendek (≤ 1500 ms). Timeout = gagal,
  jangan menunggu TCP.
- Loop jadi state machine: `live` → `putus` → `menyambung` → `live`.
- Backoff eksponensial saat putus: 400 ms → 800 → 1600 → maks 3000 ms. Reset ke normal
  begitu satu request sukses.
- Retry **segera** (tanpa menunggu backoff) saat: `window.online`, `visibilitychange`
  jadi terlihat, dan `pointerdown` di halaman.
- Jangan menumpuk request: kalau masih ada request in-flight, tick berikutnya dilewati.

### A2. Riwayat 1 jam tidak boleh hilang
- Server: **persist riwayat ke disk** (append-only JSONL di `logs/history.jsonl`,
  satu baris per sampel, atau rotasi harian). Saat start, `STATE["history"]` diisi
  ulang dari file itu (ambil N terakhir sesuai `MAX_SAMPLES`).
- Klien: begitu status kembali `live`, **wajib** `pullHist()` ulang supaya grafik
  tersambung lagi tanpa lubang — sekarang `pullHist` jalan tiap tick, tapi pastikan
  setelah putus panjang grafik di-render ulang penuh.
- Tulis di UI kalau ada lubang data (misal "terputus 12 dtk") — jujur, jangan
  menyambung garis seolah tidak pernah putus. **Cek: apakah `hist` punya penanda waktu
  per titik (`t`)?** Kalau ada, pakai untuk mendeteksi gap.

### A3. Status koneksi terlihat
- Indikator di header: `live` / `menyambung…` / `terputus`. Sudah ada `#hStat` + `#led`,
  pakai itu. Tambahkan lama terputus (mis. "terputus 12 dtk") kalau memungkinkan.

## 2. REVISI B — Mode Wired (kabel USB)

Tujuan user: **"feedback laptop↔HP lebih cepat, real-time akurat."**

### B1. Dua rute wired yang harus didukung
| Rute | Cara | IP yang muncul di laptop |
|---|---|---|
| **USB Tethering** | HP → Settings → Tethering → USB tethering | interface RNDIS, biasanya `192.168.42.x` |
| **ADB reverse** | `adb reverse tcp:8765 tcp:8765` (HP wajib USB debugging) | HP akses `http://127.0.0.1:8765` |

- Server harus **mengenumerasi semua interface IPv4 non-loopback** (Wi-Fi + RNDIS/USB)
  dan tahu mana yang wired. Di Windows: `psutil.net_if_addrs()` + `psutil.net_if_stats()`
  (sudah ada psutil). Interface tethering biasanya bernama mengandung "Remote NDIS",
  "RNDIS", "USB" — tapi jangan hardcode nama, klasifikasikan dari nama + subnet.
- Endpoint baru: **`GET /api/links`** → `{ links: [{ url, ip, kind: "wifi"|"wired", iface, up }], current }`.
- Tampilkan di UI: alamat mana yang harus dibuka di HP, ditandai mana yang kabel.
  (User nggak nyaman baca terminal — alamat harus kelihatan di dashboard/launcher.)

### B2. Transport lebih cepat
- Tambah **SSE**: `GET /api/stream` → `text/event-stream`, kirim satu event tiap
  sampel baru (server sudah punya sampler 1 Hz). Klien pakai `EventSource`.
- Kalau SSE tidak tersedia/gagal → fallback ke polling yang sudah ada (jangan hapus).
- Di mode wired, interval sampel boleh lebih rapat (mis. 0.5 s) **hanya kalau**
  `poll_seconds` di config mengizinkan; jangan ubah default tanpa alasan.
- Klien menampilkan **mode** (Wi-Fi / Kabel) + **latensi** (ms, dari selisih waktu
  request) supaya user bisa membandingkan.

### B3. Keamanan & batasan
- SSE & `/api/links` **read-only**, tidak perlu token kontrol (token hanya untuk
  restart/shutdown yang sudah ada).
- Jangan bocorkan path/credential. `/api/links` hanya IP + nama interface.
- Tetap jalan normal kalau tidak ada kabel sama sekali (mode Wi-Fi saja).

## 3. Batasan kerja (WAJIB)

- **Jangan rusak fitur yang sudah ada**: sidebar drawer, notifikasi lonceng + dismiss,
  donut komposisi memori, bar chart per core, kartu RAM per slot, grafik kurva halus,
  hover/touch tooltip, tombol Segarkan/Rapat/Jeda/Restart/Matikan.
- **Dependensi**: stdlib Python + `psutil` yang sudah terpasang. Jangan tambah paket
  baru (kecuali benar-benar perlu dan disetujui orchestrator).
- **Tanpa CDN / internet**: dashboard harus tetap jalan offline (font sistem, tanpa
  library eksternal).
- Jangan ubah `config.json` default yang sudah ada kecuali menambah key baru.
- Semua perubahan harus **jalan di Windows** (host: Windows 11, Python 3.14 venv di
  `.venv\Scripts\python.exe`).

## 4. Alur & deliverable

| Fase | Agent | Output |
|---|---|---|
| 1 | planner | `docs/plan.md` — spec, acceptance criteria, edge case, task breakdown, file target |
| 2 | architect + uiux (paralel) | `docs/architecture.md` (kontrak API, skema data, alur reconnect) + `docs/ui-spec.md` (indikator koneksi, badge mode, tampilan link) |
| 3 | backend + frontend (paralel) | implementasi di `server.py` + `dashboard.html` |
| 4 | qa | `docs/bug-report.md` |

### Acceptance criteria (harus bisa diuji)
1. Matikan Wi-Fi sebentar → status berubah `terputus` **≤ 2 detik**, lalu kembali
   `live` **≤ 2 detik** setelah Wi-Fi nyala (tanpa reload halaman).
2. Setelah putus 30 detik, grafik 60 menit **masih lengkap** — tidak ada bagian yang
   hilang, dan gap-nya jujur (tidak disambung palsu).
3. Restart `server.py` → riwayat 60 menit **masih ada** setelah server hidup lagi.
4. `GET /api/links` mengembalikan minimal IP Wi-Fi; kalau USB tethering aktif,
   muncul juga entri `kind: "wired"`.
5. `GET /api/stream` mengirim event tiap sampel baru; kalau ditutup, klien jatuh balik
   ke polling tanpa error di konsol.
6. UI menampilkan mode (Wi-Fi/Kabel) + latensi.
7. Semua fitur lama masih jalan (sidebar, lonceng, donut, bar core, RAM slot, tooltip grafik).

## 5. Catatan verifikasi

- Jangan cuma lapor "sudah dites". Sertakan bukti: perintah yang dijalankan + output.
- Tes manual yang disarankan: `curl -N http://127.0.0.1:8765/api/stream` (SSE),
  `curl http://127.0.0.1:8765/api/links`, dan putus-sambung jaringan.
- Kalau ada yang tidak bisa diuji di mesin ini (mis. adb reverse tanpa HP terpasang),
  tulis jujur di laporan — jangan diklaim sudah teruji.
