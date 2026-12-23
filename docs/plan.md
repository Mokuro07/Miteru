# PLAN — Revisi Koneksi: Wi-Fi tahan putus + Mode Wired (SSE)

Repo: `C:\Users\sevar\laptop-monitor` (bukan repo git — tidak ada commit/PR)
SSOT: `docs/brief-revisi-koneksi.md` · Fase 2: `docs/architecture.md` + `docs/ui-spec.md` · Fase 4: `docs/bug-report.md`
Dokumen ini tidak menambah requirement; kalau beda dengan brief, brief menang.

---

## 1. Ringkasan + flow

**A. Wi-Fi tahan putus.** Fetch diberi timeout pendek + AbortController → gagal cepat. Loop jadi state machine `live → putus → menyambung → live` dengan backoff eksponensial, retry instan saat jaringan kembali, dan grafik 60 menit dipulihkan dari server (riwayat kini dipersist ke disk, jadi restart server pun tidak menghapus).

**B. Mode wired + SSE.** Server mengenumerasi semua interface IPv4 non-loopback (Wi-Fi + RNDIS/USB tethering) lewat `GET /api/links`, dan menambah `GET /api/stream` (SSE) yang mengirim satu event per sampel; klien pakai `EventSource`, fallback ke polling yang sudah ada.

```
A: tick → fetch(timeout 1.5s) ─┬─ ok → live → pullHist → render (gap ditandai)
                               └─ gagal/timeout → putus (backoff 400→800→1600→3000)
                                     └─ online / visibilitychange / pointerdown → retry segera
B: buka dashboard → GET /api/links → panel alamat (Wi-Fi / Kabel) → EventSource /api/stream
                                     └─ error/unsupported → kembali ke polling (tanpa error konsol)
```

---

## 2. Kondisi repo (udah ada / belum ada)

| Item | Status |
|---|---|
| `server.py` — `ThreadingHTTPServer`, bind `0.0.0.0:8765` | ADA (daemon threads default → SSE tidak menahan shutdown) |
| Endpoint `GET /`, `/api/live`, `/api/history`, `/api/health`, `/healthz`, `POST /api/restart`, `POST /api/shutdown` | ADA — **jangan diubah bentuk responsnya** |
| `STATE["history"]` deque `maxlen=MAX_SAMPLES` (3600 @1Hz) | ADA, **murni RAM** → hilang saat restart |
| `history_point(snap)` | ADA, **sudah punya `"t"` (epoch int, `server.py:1253`)** → deteksi gap bisa tanpa ubah format |
| CSV `logs/sensors-YYYYMMDD.csv` tiap 15s | ADA (granularitas 15s, bukan pengganti riwayat 1 Hz) |
| `get_lan_ip()` | ADA — **satu IP saja** (UDP ke 8.8.8.8) → buta ke RNDIS, dan gagal saat offline |
| Klien `schedule()` → `setTimeout(pull().then(pullHist), POLL*1000)` | ADA — **tanpa AbortController/timeout, tanpa guard in-flight, tanpa backoff** |
| `POLL` klien | Diambil dari `live.config.poll_seconds` (config = 1) |
| `#hStat` + `#led` di header | ADA → dipakai untuk indikator koneksi |
| `EventSource` di `dashboard.html` | **0** → belum ada SSE |
| `GET /api/links`, `GET /api/stream`, `logs/history.jsonl` | **BELUM ADA** |
| `config.json` | ADA: `port, bind, lhm_url, poll_seconds=1, history_minutes=60, csv_log, csv_interval_seconds=15, bands, top_processes` |
| Fitur lama yang wajib utuh | sidebar drawer, lonceng+dismiss, donut memori, bar per core, kartu RAM per slot, kurva halus, hover/touch tooltip, Segarkan/Rapat/Jeda/Restart/Matikan |

---

## 3. Acceptance criteria (dari brief §4, harus bisa diuji)

| # | Kriteria | Bukti yang harus disertakan |
|---|---|---|
| 1 | Wi-Fi dimatikan → `terputus` **≤2 dtk**; dinyalakan → `live` **≤2 dtk**, tanpa reload | rekaman waktu (`performance.now`) + screenshot/console log; `curl` mati = connection refused |
| 2 | Setelah putus 30 dtk, grafik 60 menit lengkap, gap jujur (tidak disambung palsu) | jumlah titik sebelum vs sesudah; label "terputus N dtk" muncul di segmen gap |
| 3 | Restart `server.py` → riwayat 60 menit masih ada | `GET /api/history` panjang array sebelum vs sesudah restart |
| 4 | `GET /api/links` minimal IP Wi-Fi; kalau tethering aktif ada entri `kind:"wired"` | output `curl -s http://127.0.0.1:8765/api/links` |
| 5 | `GET /api/stream` kirim event tiap sampel; ditutup → klien balik ke polling tanpa error konsol | `curl -N http://127.0.0.1:8765/api/stream` (2-3 event) + console bersih |
| 6 | UI menampilkan mode (Wi-Fi/Kabel) + latensi | screenshot header + nilai ms |
| 7 | Semua fitur lama masih jalan | checklist manual 7 item (sidebar, lonceng, donut, bar core, RAM slot, tooltip, 5 tombol) |

Tambahan yang gw anggap wajib (ASUMSI, turunan langsung AC 1-2): grafik **tidak** menarik garis lurus melintasi gap, dan `paused` (Jeda) tidak dilawan oleh reconnect.

---

## 4. Edge cases

**Timeout & state machine (klien)**
1. `fetch` tanpa timeout → menggantung puluhan detik; semua request wajib `AbortController` + `setTimeout(abort, ≤1500)`.
2. `schedule()` menembak tiap tick tanpa cek in-flight → request menumpuk. Kalau masih ada in-flight, **skip tick**, jangan abort lalu kirim baru (itu bikin dua request hidup).
3. Timeout harus dibedakan dari error HTTP: timeout → `putus`; HTTP 500 → juga `putus` tapi pesan beda; HTTP 200 → reset backoff.
4. Backoff 400→800→1600→3000 **maks 3000**, reset ke 0 begitu satu request sukses; jangan tumbuh tanpa batas.
5. `online` / `visibilitychange` (jadi terlihat) / `pointerdown` → retry **segera** dan reset backoff (jangan dobel retry kalau in-flight).
6. Halaman di background → timer di-throttle browser; jangan anggap itu "putus" (jangan tampilkan `terputus` kalau tab hidden, cukup `menyambung…` saat kembali).
7. `paused` (Jeda) → tidak boleh di-retry oleh state machine; resume manual memakai pull + pullHist.
8. `btnRestart` → server `os._exit(0)`; SSE putus mendadak, klien harus masuk `putus` lalu auto-reconnect (EventSource reconnect + fallback polling).
9. Latensi: ukur RTT di klien (`performance.now` sebelum/sesudah fetch); nilai aneh (>2000ms) jangan ditampilkan sebagai angka valid.

**Riwayat**
10. Persist = append-only JSONL; tulis **per sampel**, jangan batch yang bisa hilang saat crash.
11. Baris terakhir korup/terpotong (crash saat write) → **skip baris yang gagal di-parse**, jangan bikin server gagal start.
12. Load saat start: ambil `MAX_SAMPLES` terakhir; kalau window 60 menit melewati tengah malam, baca **dua file** (kemarin + hari ini) — rotasi harian tidak boleh memutus grafik.
13. `history_minutes`/`poll_seconds` diubah → `MAX_SAMPLES` berubah; load ulang harus ikut nilai baru, dan file lama tidak boleh membanjiri deque.
14. Disk penuh / file tidak bisa ditulis → sampler **tetap jalan** (jangan mati), catat error sekali, jangan spam log tiap detik.
15. Gap: pakai `t` antar titik; **ambang = `max(2.5 × median interval 60 titik terakhir, 5000 ms)`** (bukan `poll_seconds` nominal — sampler bisa telat 2–3 dtk saat beban berat dan itu bukan putus). Gap <3 dtk tidak pernah ditandai; jumlah titik padding = `floor(dt/median) - 1`. Klien wajib memutus garis dan menulis "terputus N dtk", bukan interpolasi.
16. `pullHist()` setelah `live` wajib menggambar ulang **penuh** (bukan append), supaya titik yang hilang saat putus ikut masuk.
17. `/api/history` bentuk respons tidak berubah (array titik dengan `t`), supaya kode chart lama tidak perlu ditulis ulang.

**SSE**
18. Header wajib: `Content-Type: text/event-stream; charset=utf-8`, `Cache-Control: no-cache`, **`Connection: close`** (architecture D2 — `BaseHTTPRequestHandler` tidak kirim chunked otomatis, jadi `keep-alive` tanpa `Content-Length` bikin browser menunggu framing yang tak pernah datang), `X-Accel-Buffering: no`; flush tiap event. `protocol_version = "HTTP/1.1"` wajib (default HTTP/1.0 menutup koneksi tiap respons → SSE mati).
19. Heartbeat komentar (`: ping\n\n`) tiap ~15 dtk → tanpa itu proxy/browser menutup koneksi diam-diam.
20. Klien putus (tab ditutup) → `BrokenPipeError`/`ConnectionResetError` harus ditangkap, thread selesai, jangan meninggalkan loop.
21. Satu SSE = satu thread (ThreadingHTTPServer); 2-3 tab = 2-3 thread, masih aman. Jangan kunci global di sekitar write.
22. Event payload = **sampel penuh** (sama seperti `/api/live`), bukan delta — klien tidak boleh punya dua skema data.
23. EventSource tidak tersedia / gagal (`onerror`) → tutup, kembali ke polling; jangan retry SSE terus-menerus sambil polling (dua transport aktif = data dobel).
24. `poll_seconds` 0.5 hanya dipakai kalau config memang 0.5; **jangan ubah default** `config.json` jadi 0.5.
25. `/api/stream` read-only: tanpa token, tanpa menulis state, jangan blok shutdown (`daemon_threads` sudah aktif).

**Links / interface**
26. `get_lan_ip()` gagal saat offline (UDP 8.8.8.8) → fallback ke interface non-loopback `up` pertama; jangan lempar exception, jangan balik `127.0.0.1` sebagai "IP Wi-Fi".
27. Klasifikasi `wired` jangan hardcode nama interface: nama mengandung `RNDIS`/`Remote NDIS`/`USB`/`Ethernet` **atau** IP di subnet tethering (`192.168.42.0/24`, `192.168.43.0/24`, `192.168.137.0/24`) → `wired`; sisanya `wifi`.
28. Interface `up=false` / tanpa IPv4 → jangan dimasukkan, atau masuk dengan `up:false` (jangan sampai UI menyuruh buka IP mati).
29. ADB reverse **tidak terdeteksi** sebagai interface (HP akses `127.0.0.1:8765`) → jangan diklaim muncul di `/api/links`; tampilkan sebagai catatan statis di panel (lihat §7 Q2).
30. `current` = link yang IP-nya cocok dengan `Host` header request ini; kalau tidak cocok (mis. adb reverse / localhost), `current` = link utama atau `null` — jangan mengarang.
31. `/api/links` tidak boleh membocorkan path/credential: hanya `url`, `ip`, `kind`, `iface`, `up`.

**Fitur lama**
32. Chart `<canvas>`: gap membuat titik tidak terhubung → pastikan tooltip/hover tetap akurat (indeks titik bergeser kalau ada segmen putus).
33. Donut memori, bar core, kartu RAM slot, lonceng: tidak boleh ikut ter-render ulang tiap SSE event (boros) — hanya bagian yang berubah.
34. `preview/` dan `dashboard.v1-backup.html` / `dashboard.v3-backup.html` **jangan disentuh**.

---

## 5. Task breakdown (urut + dependensi)

### Backend — `server.py`
| # | Isi | Depends |
|---|---|---|
| B1 | Helper persist riwayat: `history_append(point)` (append JSONL, flush), `history_load()` (baca `MAX_SAMPLES` terakhir, skip baris korup, lintas 2 file saat lewat tengah malam), rotasi harian `logs/history-YYYYMMDD.jsonl` | — |
| B2 | Panggil `history_append` di sampler (per sampel) + `history_load` saat start sebelum thread sampler jalan; gagal tulis = log sekali, sampler lanjut | B1 |
| B3 | Bus sampel untuk SSE: counter/Condition + `notify_all()` tiap sampel baru (tanpa mengubah loop sampler) | — |
| B4 | `GET /api/stream`: header SSE, `retry: 2000`, kirim sampel penuh tiap event, heartbeat 15s, tangkap `BrokenPipe/ConnectionReset`, tanpa token | B3 |
| B5 | `GET /api/links`: enumerasi `psutil.net_if_addrs()` + `net_if_stats()`, filter IPv4 non-loopback & `up`, klasifikasi `kind` (nama + subnet), `current` dari `Host` header, respons `{links:[…], current}` | — |
| B6 | Perbaiki `get_lan_ip()`: fallback interface pertama yang `up` saat offline; jangan ubah signature yang dipakai tempat lain | B5 |
| B7 | Pastikan `POST /api/restart` / `/api/shutdown` tidak menggantung karena SSE (daemon threads; `os._exit` tetap) | B4 |

### Frontend — `dashboard.html`
| # | Isi | Depends |
|---|---|---|
| F1 | `fetchJSON(url, timeoutMs=1500)` dengan `AbortController`; bedakan timeout vs HTTP error vs network error | — |
| F2 | State machine `live/putus/menyambung` + backoff 400→800→1600→3000 + guard in-flight (skip tick) + reset backoff saat sukses | F1 |
| F3 | Retry segera: `window.online`, `visibilitychange` (visible), `pointerdown`; hormati `paused` | F2 |
| F4 | Setelah `live`: `pullHist()` gambar ulang penuh; deteksi gap dari `t` (>2.5× poll), putus garis + label "terputus N dtk" | F2 |
| F5 | Header: `#hStat` + `#led` → `live` / `menyambung…` / `terputus` + durasi putus (dihitung dari waktu mulai putus) | F2 |
| F6 | `EventSource('/api/stream')` → render sampel; `onerror` → tutup, balik polling; jangan dua transport aktif | F2 |
| F7 | Panel alamat dari `/api/links` (Wi-Fi / Kabel, tanda `wired`, alamat siap-salin) + badge mode + latensi ms (RTT klien) | F1, B5 |

### QA — `docs/bug-report.md`
| # | Isi | Depends |
|---|---|---|
| Q1 | Bukti nyata: `curl -N /api/stream` (2-3 event), `curl /api/links`, restart server + panjang `/api/history`, putus-sambung Wi-Fi (atau simulasi firewall/`netsh`), checklist 7 fitur lama, catat jujur yang tidak bisa diuji (mis. tethering tanpa HP) | B1–B7, F1–F7 |

---

## 6. Target files

**Boleh diedit:** `server.py`, `dashboard.html`, `config.json` (hanya **append** key baru; nilai lama jangan diubah).
**Dibuat (runtime, jangan dianggap source):** `logs/history-YYYYMMDD.jsonl`.
**Dokumen (fase 2-4):** `docs/architecture.md`, `docs/ui-spec.md`, `docs/bug-report.md`.
**Haram disentuh:** `dashboard.v1-backup.html`, `dashboard.v3-backup.html`, `preview/`, `LibreHardwareMonitor/`, `lhm.zip`, `.venv/`, `logs/sensors-*.csv`, `logs/broken/`, `*.bat` launcher, `stop.py`, `test_fps.py`.

---

## 7. Risiko & pertanyaan terbuka

1. **SSE & `protocol_version` — RESOLVED (fix round 1).** Verified di `server.py`: `protocol_version = "HTTP/1.1"` (baris 1557), SSE kirim `Connection: close` + `X-Accel-Buffering: no` (1587-1588), `MonitorServer.handle_error()` menelan `ConnectionResetError/BrokenPipeError/ConnectionAbortedError` (1546-1552), `SO_EXCLUSIVEADDRUSE` di Windows (1543) + bind sebelum sampler. Sisa: pastikan **tidak ada dua proses** `server.py` (proses lama 04:35 masih pegang 8765) — kalau ya, history bisa dobel.
2. **`get_lan_ip()` saat offline** bisa melempar atau balik loopback → harus ada fallback (B6); kalau tidak, `/api/links` `current` ngaco justru saat jaringan putus.
3. **ADB reverse tidak bisa dideteksi** (tidak ada interface baru) → jangan diklaim muncul di `/api/links`. Usul: panel menampilkan catatan statis "ADB: `adb reverse tcp:8765 tcp:8765` lalu buka `http://127.0.0.1:8765`". **Butuh OK bos** apakah catatan itu boleh tampil permanen.
4. **Rotasi harian vs satu file** — gw pilih `logs/history-YYYYMMDD.jsonl` (1 Hz ≈ 3600 baris/jam, ~15 MB/hari kalau satu file). Kalau bos mau satu file `logs/history.jsonl`, bilang sebelum B1 mulai.
5. **Key config baru** (usul, opsional): `stream_heartbeat_seconds: 15`. Kalau bos tidak mau config nambah, pakai konstanta 15 di kode.
6. **`current` di `/api/links`** — gw definisikan sebagai link yang IP-nya cocok dengan `Host` header; kalau bos mau "IP utama laptop" saja, bilang.
7. **Latensi** = RTT fetch di klien (termasuk kerja server), bukan ping ICMP; jangan diklaim sebagai latency jaringan murni.
8. **Tethering USB tidak bisa diuji** tanpa HP terpasang di mesin ini → QA wajib tulis "belum teruji" untuk AC 4 bagian `wired`, jangan diklaim lulus.

---

## 8. Status fix round 1 (`docs/fix-round1.md`) — verified Hime

| Item | Status | Bukti yang gw cek sendiri di kode |
|---|---|---|
| F-A SSE half-open | DONE (Kaze) | `sseStaleCheck()` tiap 300 ms (limit 1.8×POLL), `sseWatchdog()` di `tick()`, `probe()` reject → `onFail()` |
| F-B grafik beku saat live | DONE | `maybeHist()` dipanggil dari `tick()`, `pullHist()` tiap ≥15 dtk |
| F-C ambang gap | DONE | `padHistory`: `thresh = Math.max(2.5 * med, 5000)` (dashboard.html:2298) — **plan §4 #15 sudah disinkron ke median** |
| F-D terputus ≤2 dtk | DONE | `es.onerror` → `onFail()` + `pull()` segera; timeout fetch 1000 ms saat non-live |
| B-A header SSE | DONE | `Connection: close` + `X-Accel-Buffering: no` (server.py:1587-1588); **plan §4 #18 sudah diubah ke `Connection: close`** (D2 menang, keep-alive bikin browser nunggu framing) |
| B-B traceback reset | DONE | `MonitorServer.handle_error()` menelan `ConnectionResetError/BrokenPipeError/ConnectionAbortedError` (1546-1552) |
| B-C bind sebelum sampler | DONE | `SO_EXCLUSIVEADDRUSE` (1543) + bind gagal → `os._exit(1)` sebelum `history_load()`/sampler |

**Catatan operasional buat QA (gw cek `netstat`):** port `8765` masih dipegang **PID 5520** — proses `server.py` yang start sebelum fix ini. Uji ulang **wajib** hentikan proses itu dulu (`stop-monitor.bat` atau `taskkill /PID 5520 /F`), kalau tidak QA akan melihat perilaku lama dan melaporkan bug yang sudah dibenerin.

**Yang belum terverifikasi:** heartbeat 15 dtk (belum terlihat di output), tethering USB (tanpa HP), dan `sseStaleCheck` di tab terlihat (di headless `document.hidden=true` jadi jalur itu di-skip) — QA wajib tulis "belum teruji" untuk ketiganya.
