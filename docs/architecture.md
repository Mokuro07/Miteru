# ARCHITECTURE — Revisi Koneksi: Wi-Fi tahan putus + Mode Wired (SSE)

Repo: `C:\Users\sevar\laptop-monitor` (bukan git repo)
SSOT: `docs/brief-revisi-koneksi.md` · Rencana: `docs/plan.md` · UI: `docs/ui-spec.md`
Dokumen ini **tidak menambah requirement** — hanya mengunci kontrak yang dibutuhkan `server.py` dan `dashboard.html` supaya bisa dikerjakan paralel tanpa saling nebak.

## 0. Kondisi kode yang sudah gw verifikasi (bukan asumsi)

| Yang dicek | Hasil |
|---|---|
| `protocol_version` di `server.py` | **0 hit** → `BaseHTTPRequestHandler` default `HTTP/1.0`. Wajib diubah (lihat D1). |
| Handler | `class Handler(BaseHTTPRequestHandler)` `:1374`, `do_GET` `:1448`, `do_POST` `:1404`; `ThreadingHTTPServer((host, port), Handler)` `:1495` |
| `_send()` `:1381` | selalu kirim `Content-Length` + `Cache-Control: no-store` + `Access-Control-Allow-Origin: *`. **Tidak bisa dipakai untuk SSE** (SSE tidak boleh punya Content-Length). |
| `GET /api/live` `:1463` | `{ok, lhm, lhm_error, samples, config:{port, poll_seconds, history_minutes, bands, allow_shutdown}, control_token, data}` |
| `GET /api/history` `:1477` | `{"history": [...]}`; titik = `history_point()` `:1248` dengan key: `t, cpu, gp, ss, rm, ld, pw, gpw, bt, fps, r1, r2, vrm` (`t` = epoch int) |
| `STATE["history"]` `:129` | `deque(maxlen=MAX_SAMPLES)`, `MAX_SAMPLES = history_minutes*60/poll_seconds` `:109` → 3600 @1Hz. Murni RAM. |
| `sampler()` `:1266` | loop `while True`, `interval = max(0.5, CFG.poll_seconds)`, append ke `STATE["history"]` di dalam `STATE_LOCK`, lalu `csv_write` tiap `csv_interval_seconds`. Thread dimulai di `main()` **sebelum** `ThreadingHTTPServer` bind. |
| `get_lan_ip()` `:1183` | UDP ke `8.8.8.8:80` → fallback `gethostbyname` → fallback **`127.0.0.1`** (bohong saat offline). Dipakai `net["ip"]` di snapshot `:1055`. |
| Klien `pull()` `:2017` | `fetch("/api/live")` tanpa timeout/AbortController; `.catch` → `led bad` + `#hStat = "terputus"`. |
| Klien `pullHist()` `:2033` | `fetch("/api/history")` → `hist = r.history`, `renderChart()`, `drawSparklines()`; error ditelan diam-diam. |
| Klien `schedule()` `:2041` | `setTimeout(POLL*1000)` → `pull().then(pullHist)`; `POLL` awal **`2`** (`:1085`), baru jadi `1` setelah `/api/live` pertama sukses. |
| `#hStat` + `#led` | `:1091-1092` → state yang **sudah ada**: `"live"`, `"terputus"`, `"dijeda"`, `"sumber mati"` (LHM mati tapi HTTP hidup). |
| `EventSource` | 0 hit. `/api/links`, `/api/stream`, `logs/history-*.jsonl` belum ada. |
| `config.json` | key: `port, bind, lhm_url, poll_seconds, history_minutes, csv_log, csv_interval_seconds, bands, top_processes`. Tidak ada key persist/SSE. |

---

## 1. Kontrak API

Semua endpoint lama **bentuk respons tidak berubah**. Yang baru cuma dua, keduanya **GET, read-only, tanpa token**.

### 1.1 `GET /api/links` (BARU)

```json
{
  "links": [
    { "url": "http://192.168.100.88:8765/", "ip": "192.168.100.88", "kind": "wifi",
      "iface": "Wi-Fi", "up": true },
    { "url": "http://192.168.42.129:8765/", "ip": "192.168.42.129", "kind": "wired",
      "iface": "Remote NDIS based Internet Sharing Device", "up": true }
  ],
  "current": { "url": "http://192.168.100.88:8765/", "ip": "192.168.100.88", "kind": "wifi",
               "iface": "Wi-Fi", "up": true }
}
```

Aturan yang dikunci:
- `links` = semua interface IPv4 non-loopback yang `up`; **`up:false` tidak dimasukkan** (jangan sampai UI nyuruh buka IP mati).
- **APIPA `169.254.0.0/16` TIDAK dimasukkan** (D9). Itu alamat link-local hasil DHCP gagal — `up:true` tapi tidak bisa dihubungi dari HP. Menampilkannya sebagai "Kabel" persis jenis kebohongan yang revisi ini mau hilangkan. Filter di `net_links()`: `if ip.startswith("169.254."): continue` (juga `0.0.0.0`). `current` otomatis tidak pernah menunjuk alamat yang tidak ada di `links`.
- Urutan: `wired` dulu, lalu `wifi`; di dalam kelompok urut `ip`.
- `kind`: `"wired"` kalau nama interface mengandung `RNDIS` / `Remote NDIS` / `USB` / `Ethernet` **atau** IP di `192.168.42.0/24`, `192.168.43.0/24`, `192.168.137.0/24`; selain itu `"wifi"`. Jangan hardcode nama interface.
- `url` = `http://{ip}:{port}/`, `port` dari `CFG["port"]` (8765).
- **`current` = objek link yang `ip`-nya sama dengan host dari header `Host` request** (host bisa `ip:port` → ambil bagian sebelum `:`; kalau `Host` = `localhost`/`127.0.0.1`/nama host → **`current: null`**). `current` harus **salah satu objek yang sama persis** dengan elemen `links` (bukan salinan field beda), supaya `#connMode` bisa baca `current.kind` — ini permintaan UIUX dan gw kunci di sini.
- `current: null` adalah kasus sah (ADB reverse / localhost / IP tidak dikenal). Frontend wajib `@if`/guard null → tampilkan mode "—" atau pakai `links[0]` untuk tampilan alamat, tapi **jangan** mengarang `kind`.
- Tidak ada field selain `url, ip, kind, iface, up` — jangan bocorkan MAC, gateway, atau path.
- Kalau `psutil` None atau enumerasi gagal → `{"links": [], "current": null}` **dengan HTTP 200**, bukan 500.

### 1.2 `GET /api/stream` (BARU, SSE)

Request: `Accept: text/event-stream` (EventSource kirim otomatis). Respons:

```
HTTP/1.1 200 OK
Content-Type: text/event-stream; charset=utf-8
Cache-Control: no-cache
Connection: close
X-Accel-Buffering: no

retry: 2000

event: sample
data: {<payload PERSIS sama dengan GET /api/live>}

: ping

event: sample
data: {...}
```

Aturan yang dikunci (lihat D1/D2 — ini yang bikin SSE hidup atau mati total):
- `Handler.protocol_version = "HTTP/1.1"` **wajib** di-set di class Handler.
- Handler SSE **tidak memanggil `_send()`**; tulis header sendiri lewat `self.send_response(200)` + `send_header(...)` + `end_headers()`, **tanpa `Content-Length`**, lalu tulis ke `self.wfile` dan `self.wfile.flush()` tiap event.
- **`Connection: close`, bukan `keep-alive`** (D2). Tanpa Content-Length + tanpa chunked, keep-alive bikin browser menunggu framing yang tidak pernah datang. `Connection: close` adalah framing yang sah: stream hidup sampai koneksi ditutup.
- `data:` = **payload `/api/live` utuh** (key sama: `ok, lhm, lhm_error, samples, config, control_token, data`). Frontend cukup panggil `render(live)` yang sama — **satu skema data, bukan dua**. Jangan kirim delta.
- Nama event: `sample`. Tidak ada event lain.
- `retry: 2000` dikirim sekali di awal stream.
- Heartbeat `: ping\n\n` tiap `stream_heartbeat_seconds` (default 15) selama tidak ada sampel baru.
- Setiap sambungan SSE = satu thread (ThreadingHTTPServer). Jangan pegang `STATE_LOCK` saat menulis ke socket — ambil snapshot di dalam lock, lepas lock, baru `write` + `flush`.
- `BrokenPipeError` / `ConnectionResetError` saat write → **keluar dari loop dengan bersih** (return), jangan print traceback tiap detik.
- Tidak ada token, tidak menulis state, tidak mengubah `STATE["count"]`.
- `POST /api/restart` / `/api/shutdown` tetap `os._exit` dan tetap jalan walau ada 1-3 koneksi SSE terbuka (`ThreadingHTTPServer.daemon_threads` default True).
- Kalau `poll_seconds` = 0.5 di config, sampler sudah jalan 0.5s (`max(0.5, ...)`), jadi SSE otomatis ikut — tidak ada kode tambahan.

### 1.3 Endpoint lama (tidak berubah, dipakai apa adanya)

| endpoint | respons | catatan untuk revisi ini |
|---|---|---|
| `GET /` | `dashboard.html` | — |
| `GET /api/live` | payload di §1.2 | tetap sumber `POLL`, `CONTROL`, `bands` |
| `GET /api/history` | `{"history":[ titik... ]}` | **bentuk tidak berubah**; `t` sudah ada → deteksi gap di klien |
| `GET /api/health` | `{ok, lhm, samples, uptime_s}` | dipakai tombol restart |
| `GET /healthz` | `ok` (text/plain) | — |
| `POST /api/restart`, `/api/shutdown` | `{ok, ...}` + token | jangan disentuh |

---

## 2. Persistensi riwayat (Revisi A2)

**File:** `logs/history-YYYYMMDD.jsonl` — nama file dari tanggal **lokal** titik (`time.strftime("%Y%m%d", time.localtime(t))`), rotasi harian otomatis karena nama file ikut tanggal.

**Satu baris = satu titik, JSON persis `history_point()`** (key sama, urutan tidak penting):
```json
{"t":1766480000,"cpu":58.0,"gp":46.0,"ss":39.0,"rm":44.0,"ld":23.5,"pw":35.2,"gpw":12.0,"bt":100,"fps":null,"r1":44.0,"r2":null,"vrm":52.0}
```
- Ditulis di sampler **per sampel** (`history_append`), `flush()` tiap baris. Jangan batch — crash harus kehilangan paling banyak 1 baris.
- Gagal tulis (disk penuh / permission) → **sampler tetap jalan**, print error **sekali** (flag `warned`), jangan spam tiap detik.
- File tidak ada → bukan error, mulai kosong.

**Load saat start (`history_load`)** — dipanggil di `main()` **sebelum** `threading.Thread(target=sampler)`:
1. Baca file hari ini; kalau jumlah titik < `MAX_SAMPLES`, lanjut baca file kemarin (`YYYYMMDD - 1`) — supaya window 60 menit yang melewati tengah malam tetap utuh.
2. Parse per baris; **baris korup / JSON invalid → skip**, jangan gagalkan start.
3. Gabung, urutkan by `t`, **dedupe by `t` (ambil kemunculan terakhir)** — restart dalam detik yang sama bisa menulis `t` dobel.
4. Ambil `MAX_SAMPLES` terakhir, isi `STATE["history"]` (deque maxlen sudah memotong sisanya).
5. `MAX_SAMPLES` selalu dihitung dari config sekarang (`history_minutes*60/poll_seconds`) — kalau config berubah, load mengikuti nilai baru, file lama tidak membanjiri deque.

**Kontrak untuk klien:** `/api/history` tetap array titik dengan `t`. Gap dideteksi dari `t` dengan ambang **median nyata** (revisi fix-round1, D11): `median` = median 60 interval terakhir, `thresh = max(2.5 × median, 5000 ms)`, gap `< 3000 ms` **tidak pernah** ditandai, jumlah titik padding = `floor(dt / median) - 1`. Alasan: `poll_seconds` di config tidak selalu sama dengan jarak antar titik nyata (sampler bisa telat karena LHM/CPU berat) — ambang `1.5 × POLL` menghasilkan ratusan band palsu. Klien **wajib** memutus garis (jangan interpolasi) dan menulis durasi gap (lihat ui-spec). Padding hanya di klien (objek `{__gap:true}`), tidak pernah dikirim balik ke server; server **tidak** menyisipkan titik palsu.

---

## 3. Alur reconnect (Revisi A1) — kontrak state machine klien

### 3.1 State yang ditampilkan (`#hStat` + `#led`)

| kondisi | `#hStat` | `#led` class | catatan |
|---|---|---|---|
| `paused` (tombol Jeda) | `dijeda` | `led` (tanpa pulse) | tidak ada request sama sekali |
| HTTP 200 + `live.lhm === true` | `live` | `led pulse` | normal |
| HTTP 200 + `live.lhm === false` | **`sumber mati`** | `led bad` | **state lama, wajib dipertahankan** — jaringan hidup, LHM mati |
| gagal / timeout / HTTP 5xx | `terputus N dtk` | `led bad` | `N` dihitung dari waktu mulai putus; `N` boleh 0 → tampil `terputus` |
| sedang mencoba lagi setelah putus | `menyambung…` | `led pulse` | opsional ditampilkan saat request retry in-flight |

**Jangan** melebur `sumber mati` ke `terputus`. Itu dua kegagalan berbeda dan kode lama sudah membedakannya.

### 3.2 Parameter yang dikunci

| parameter | nilai | alasan |
|---|---|---|
| timeout fetch | **1500 ms** saat `live`; **1000 ms** saat state `down`/`menyambung` (fix-round1 F-D) | AC 1: `terputus` ≤ 2 dtk. Timeout = gagal, jangan tunggu TCP. |
| backoff saat putus | 400 → 800 → 1600 → **2000 (cap)** ms | **D3**: cap 2000, bukan 3000 — brief bilang "maks 3000" (2000 sah), tapi AC 1 minta `live` ≤ 2 dtk setelah jaringan balik; cap 3000 bisa melanggar AC. |
| reset backoff | ke 0 begitu **satu** request sukses | — |
| guard in-flight | tick berikutnya **di-skip** kalau request masih jalan; jangan abort lalu kirim baru | cegah request menumpuk |
| retry segera (reset backoff) | `window.online`, `visibilitychange` → terlihat, `pointerdown` | tanpa nunggu backoff |
| tab hidden | jangan tandai `terputus`; saat kembali terlihat → retry segera | timer browser di-throttle di background |
| `paused` | state machine **berhenti**; tombol Lanjut → `pull()` + `pullHist()` | jangan dilawan reconnect |
| setelah `live` lagi | `pullHist()` **gambar ulang penuh** (`hist = r.history`, `renderChart()`) | titik yang terlewat saat putus ikut masuk |

Semua `fetch` di dashboard (`pull`, `pullHist`, tombol Segarkan, `/api/health` di alur restart) memakai helper `fetchJSON(url, timeoutMs=1500)` yang sama — satu jalur, bukan lima `fetch` berbeda.

### 3.3 Latensi (AC 6)

- Diukur di klien: `performance.now()` sebelum `fetch` dan sesudah respons pertama diterima (`r.ok`), **RTT fetch penuh** — bukan ICMP ping. Sebut di laporan sebagai "latensi request", jangan diklaim latency jaringan.
- Nilai > 2000 ms atau `NaN` → jangan tampilkan angka (tampil `—`), jangan tampilkan `9999 ms`.
- Di mode SSE, latensi yang ditampilkan = RTT request terakhir yang **bukan** stream (mis. `/api/links` atau `/api/live` berkala), bukan umur koneksi SSE.

---

## 4. `get_lan_ip()` — perbaikan (plan B6)

Urutan fallback: UDP `8.8.8.8:80` (seperti sekarang) → `psutil.net_if_addrs()` interface non-loopback yang `up` (utamakan `wired`, lalu `wifi`) → `socket.gethostbyname(gethostname())` → **`""` (string kosong), JANGAN `127.0.0.1`**.
- Signature tetap `get_lan_ip() -> str` (dipakai `net["ip"]` di snapshot `:1055` dan banner start `main()`).
- Nilai `""` artinya "tidak diketahui"; dashboard yang menampilkan `net.ip` harus tahan string kosong.
- `/api/links` **tidak** memakai `get_lan_ip()`; dia enumerasi sendiri (biar bisa multi-interface).

---

## 5. Config baru (`config.json` — append key saja, nilai lama jangan diubah)

```json
"history_log": true,
"stream_heartbeat_seconds": 15
```
- Kode wajib pakai `CFG.get("history_log", True)` dan `CFG.get("stream_heartbeat_seconds", 15)` — jalan juga kalau key belum ada di file.
- `poll_seconds` **tetap 1**. Jangan ubah default.

---

## 6. File

**Boleh diubah (2):** `server.py`, `dashboard.html`. **Config (append key):** `config.json`.
**Dibuat runtime:** `logs/history-YYYYMMDD.jsonl` (jangan di-commit/anggap source, jangan diedit tangan).
**Baru (dokumen):** `docs/architecture.md` (ini), `docs/ui-spec.md` (Haru), `docs/bug-report.md` (QA).
**Haram disentuh:** `dashboard.v1-backup.html`, `dashboard.v3-backup.html`, `preview/`, `LibreHardwareMonitor/`, `lhm.zip`, `.venv/`, `logs/sensors-*.csv`, `logs/broken/`, `*.bat`, `stop.py`, `test_fps.py`, `docs/plan.md`, `docs/brief-revisi-koneksi.md`.

---

## 7. Keputusan + bentrok dengan plan

**D1 — `protocol_version = "HTTP/1.1"` di `class Handler`.** Tanpa ini `BaseHTTPRequestHandler` menutup koneksi tiap respons dan SSE mati total. Ini yang dikonfirmasi plan risiko 1.
Aman untuk endpoint lama: `_send()` selalu mengirim `Content-Length`, jadi HTTP/1.1 keep-alive tidak menggantung. Efek sampingnya koneksi klien bertahan (satu thread per koneksi selama keep-alive); itu normal. Kalau QA melihat `curl` biasa menggantung setelah respons selesai, cek apakah `_send()` masih mengirim `Content-Length` — jangan balikin `protocol_version` ke HTTP/1.0.

**D2 — SSE pakai `Connection: close`, bukan `keep-alive` (BENTROK plan edge 18).** Plan minta header `Connection: keep-alive`; itu benar untuk server SSE yang pakai chunked encoding, tapi `BaseHTTPRequestHandler` di sini **tidak** mengirim chunked otomatis. Dengan HTTP/1.1 + `keep-alive` + tanpa `Content-Length`, browser menunggu body sampai batas framing yang tidak pernah datang. `Connection: close` + tulis+flush mentah adalah bentuk yang sah dan paling sederhana untuk handler ini; EventSource tetap auto-reconnect. **Yang dipakai: `Connection: close`.**

**D3 — backoff cap 2000 ms, bukan 3000 (BENTROK ringan plan edge 4).** Brief bilang "maks 3000 ms" (jadi 2000 masih di dalam batas), AC 1 minta pulih ≤ 2 dtk. Dengan cap 3000, jaringan yang balik tanpa event `online` bisa baru dicoba di detik ke-3 → AC gagal. 400/800/1600/2000 memenuhi dua-duanya.

**D4 — `sumber mati` dipertahankan.** State lama `#hStat` (`:1092`) membedakan "LHM mati" dari "jaringan putus". State machine baru tidak boleh menimpanya; hanya `terputus`/`menyambung…`/`dijeda` yang baru.

**D5 — `POLL` awal 2 (bukan 1).** `var POLL = 2` (`:1085`) baru jadi `1` setelah `/api/live` pertama. Jangan "membetulkan" jadi 1 sebelum `live` pertama; timeout 1500 ms + `POLL` 2 awal aman.

**D6 — `current` di `/api/links` = objek link yang cocok `Host`, atau `null`.** Dikunci sesuai permintaan UIUX (`#connMode` baca `current.kind`). Kasus `null` wajib ditangani frontend, bukan diisi karangan.

**D7 — ADB reverse tidak muncul di `/api/links`.** Tidak ada interface baru saat `adb reverse`; jangan diklaim. Panel UI menampilkan catatan statis (keputusan bos di plan Q2 — kalau ditolak, hapus satu blok `<details>`).

**D8 — tethering USB tidak bisa diuji di mesin ini.** QA wajib menulis "belum teruji" untuk bagian `wired` di AC 4, bukan "lulus".

**D9 — APIPA `169.254.x.x` dibuang dari `/api/links`.** `Ethernet 2` di mesin ini punya `169.254.157.5` dengan `up:true`; lolos kontrak lama, tampil sebagai "Kabel", padahal tidak bisa dibuka dari HP. Kontrak lama ("semua IPv4 non-loopback yang up") **diperbaiki**: alamat link-local DHCP-gagal bukan alamat yang bisa dipakai. Frontend tidak perlu berubah — panel cukup tidak menerima entri itu. Efek samping yang diharapkan: di mesin tanpa tethering, `/api/links` bisa berisi **satu** entri (`wifi`) saja, dan `current` untuk request lewat IP itu tetap cocok.

**D11 — ambang gap = median nyata, bukan `poll_seconds` (revisi fix-round1).** `thresh = max(2.5 × median(60 interval terakhir), 5000 ms)`, gap `< 3000 ms` tidak pernah ditandai. `poll_seconds` di config ≠ jarak antar titik nyata (sampler bisa telat saat LHM/CPU berat), dan `1.5 × POLL` di ui-spec §4.1 menghasilkan ratusan band palsu. Kode `dashboard.html`, `ui-spec.md` §4.1 (baris 175-187), dan `plan.md` §4 #15 sudah sepakat. Catatan: ambang ini cuma menyembunyikan gejala — penyebab sampler telat (scan `top_processes` psutil memblokir loop) ditangani **B2-1** di `server.py`; kalau B2-1 belum landing, band palsu tetap muncul untuk jeda > 5 dtk.

**D12 — watchdog SSE dua tingkat.** `sseStaleCheck` (300 ms, ambang `1.8 × POLL`) hanya boleh menandai `terputus` **kalau `probe()` juga gagal** (atau sudah gagal sekali). Kalau tidak, sampel yang telat 1x (LHM berat, GC) bikin UI kedip `terputus` padahal server sehat — user melihat alarm palsu. Watchdog kedua: tanpa sampel `> max(3 × POLL, 10 dtk)` saat `sseOk` → tutup `EventSource`, `onFail()`, kembali ke polling (ini yang menangkap half-open beneran, karena probe HTTP juga akan gagal/hang saat half-open).

**D10 — `POST /api/restart` (tombol Restart di dashboard) WAJIB memuat ulang riwayat dari disk.** `request_restart()` `:1452` sekarang `STATE["history"].clear()` lalu `deque(STATE["history"], maxlen=MAX_SAMPLES)` — riwayat 60 menit hilang padahal file JSONL-nya ada, dan user melihat grafik kosong persis seperti sebelum revisi. AC 3 ("restart → riwayat 60 menit masih ada") berlaku untuk **dua** jalur restart: proses dimatikan-nyalakan **dan** tombol Restart. Patch 3 baris setelah `MAX_SAMPLES` dihitung ulang:
```python
restored = history_load()
STATE["history"] = deque(restored, maxlen=MAX_SAMPLES)
```
(ganti `deque(STATE["history"], maxlen=MAX_SAMPLES)` yang sekarang). Reset cache sensor, `latest=None`, `count=0`, `started=now` tetap seperti sekarang — yang berubah cuma riwayat tidak dikosongkan. Kalau `history_load()` gagal/baca file kosong → `[]`, jangan lempar exception ke handler HTTP.

---

## 8. Kontrak test / QA (peta ke AC brief §4)

| AC | Cara bukti |
|---|---|
| 1 | Matikan Wi-Fi (atau `netsh interface set interface "Wi-Fi" disable`) → catat `performance.now()` saat `#hStat` jadi `terputus` (≤2000 ms), nyalakan → catat saat `live` (≤2000 ms), tanpa reload. |
| 2 | Putus 30 dtk → `/api/history` sebelum vs sesudah: jumlah titik + `t` gap; `curl /api/history` cek tidak ada titik interpolasi; UI menampilkan label gap. |
| 3 | Dua jalur: (a) `curl -s /api/history \| <panjang>` → matikan-nyalakan `server.py` → ulangi; (b) tombol Restart (`POST /api/restart`) → ulangi; **keduanya** harus mengembalikan jumlah titik yang sama/lebih (bukan 0-2). Cek `logs/history-YYYYMMDD.jsonl` ada dan barisnya valid JSON. |
| 4 | `curl -s http://127.0.0.1:8765/api/links` → minimal 1 entri `wifi`; `wired` = belum teruji tanpa HP. Cek `current` cocok `Host` (pakai `-H "Host: <ip>:8765"`). |
| 5 | `curl -N http://127.0.0.1:8765/api/stream` → ≥2 event `sample` + baris `retry: 2000`; tutup dengan Ctrl-C → server tetap hidup, tidak ada traceback; dashboard console bersih saat fallback. |
| 6 | Header menampilkan mode (`Wi-Fi`/`Kabel`) + `N ms`; di 390px ms disembunyikan by design (ui-spec), bukan bug. |
| 7 | Checklist manual 7 fitur lama: sidebar drawer, lonceng+dismiss, donut memori, bar per core, kartu RAM slot, hover/touch tooltip grafik, 5 tombol (Segarkan/Rapat/Jeda/Restart/Matikan). |
| tambahan | `curl -s /api/live` dan `/api/history` bentuknya **identik** dengan sebelum revisi (bandingkan key). `logs/sensors-*.csv` tetap bertambah tiap 15 dtk. |
