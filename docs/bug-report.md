# QA REPORT — Revisi Koneksi (Wi-Fi tahan putus + Mode Wired/SSE)

Tanggal uji : 23 Des 2026, 04:19–04:38 WIB
Mesin       : Dokuganryu (Windows 11, i5-13450HX, LHM 127.0.0.1:8085)
Server      : `C:\Users\sevar\laptop-monitor\server.py` via `.venv\Scripts\python.exe` (pid 29756 saat laporan ditulis)
Klien       : Chromium (browser harness) → `http://127.0.0.1:8765`
Acuan       : `docs/qa-brief-koneksi.md`, `docs/plan.md` §3, `docs/architecture.md`, `docs/ui-spec.md`
Skala       : Critical / Major (=Medium) / Minor (=Low)

> **Status terbaru: lihat bagian "RONDE 2" di akhir dokumen.** Verdict AC1/AC2/AC5 di tabel §0 adalah hasil Ronde 1 (sebelum fix-round1).

---

## 0. Verdict ringkas

| AC | Kriteria | Verdict | Angka / bukti kunci |
|---|---|---|---|
| 1 | Wi-Fi mati → `terputus` ≤2 dtk; nyala → `live` ≤2 dtk, tanpa reload | **GAGAL** | kill server → `terputus` @ **3136 ms** (MutationObserver in-page). Simulasi jaringan putus (CDP offline): **tidak pernah** `terputus` dalam 32 dtk, dan **tidak pulih** walau online 2 menit (data beku). |
| 2 | Putus 30 dtk → grafik 60 menit lengkap, gap jujur | **GAGAL (sebagian)** | Gap outage 29 dtk tercatat (`gapTail … 29 …`), TAPI grafik **beku** saat live (`hist.length` 3758→3758 dalam 20 dtk) dan ada **238 band gap**, 37 di antaranya jeda normal 2–3 dtk. |
| 3 | Restart `server.py` → riwayat 60 menit masih ada | **LULUS** | `history_len` 739 → 743 (kill + start ulang); 848 → 849 (`POST /api/restart`). |
| 4 | `/api/links` minimal IP Wi-Fi; tethering → `kind:"wired"` | **LULUS (Wi-Fi) / TIDAK TERUJI (wired)** | `{"ip":"192.168.100.20","kind":"wifi","iface":"Wi-Fi"}`; tidak ada HP terpasang → entri `wired` belum pernah terlihat. |
| 5 | `/api/stream` event tiap sampel; SSE ditutup → balik polling tanpa error konsol | **LULUS (parsial)** | 6 event `sample` dalam 10 dtk, `retry: 2000`, HTTP/1.1. Fallback polling jalan (`sseFailed=true`, `errs=[]`). Tapi saat SSE zombie (half-open) klien **tidak** fallback. |
| 6 | UI menampilkan mode + latensi | **LULUS** | Pill: `live · Kabel* 143 ms` (screenshot `docs/evidence/header-pill.png`). Mode Wi-Fi/Kabel asli butuh akses dari HP. |
| 7 | Fitur lama masih jalan | **LULUS (dengan catatan)** | Sidebar, lonceng, jeda/lanjut, hover tooltip (`HOVER.idx=2393`), donut, 2 kartu RAM, 10 bar core, 5 tombol — semua ada & merespons. Grafik ikut kena temuan F2/F3. |

---

## 1. Temuan

- `[Severity: Critical] - dashboard.html:2267-2281 (probe) + 2318-2334 (schedule/tick) + 2357-2362 (es.onerror) - Kalau stream SSE tetap OPEN padahal jaringan mati (TCP half-open / HP pindah jaringan), probe() gagal tapi tidak pernah memanggil onFail()/set net.state="down", dan schedule() tetap 5000 ms karena sseOk=true. Pill tetap "live", data beku, dan tidak pulih walau jaringan kembali. - Di probe() reject → onFail(); tambah watchdog waktu sampel terakhir (mis. > 3×poll atau > 10 dtk tanpa event → sseOk=false, es.close(), sseFailed=true, state="down"); di tick saat sseOk tapi data basi → paksa pull() + startSSE() ulang.`
- `[Severity: Critical] - dashboard.html:2242, 2309-2316, 2901 - hist grafik tidak pernah di-update saat live: pullHist() hanya dipanggil saat load, saat transisi down→live, saat resume Jeda, dan setelah restart. Sampel SSE/polling hanya memperbarui tile & variabel last, sehingga grafik 60 menit + legend + label "kini" beku di snapshot terakhir (regresi vs dashboard.v3-backup.html:954 yang memanggil pull().then(pullHist) tiap tick). - Panggil pullHist() berkala (mis. tiap 15–30 dtk) atau append titik live ke hist di onLive() lalu renderChart(); pastikan padding gap lama dibuang sebelum rebuild (lihat F3).`
- `[Severity: Major] - dashboard.html:2283-2300 (padHistory, ambang 1.5×POLL) + server.py:1391-1416 (sampler) - Ambang gap memakai poll_seconds nominal 1 dtk, padahal sampler nyata hanya ~0.22–0.39 Hz (build_snapshot ~2–3 dtk/sampel). Akibatnya 238 band "terputus N dtk" menutupi hampir seluruh latar grafik, 37 di antaranya cuma jeda 2–3 dtk yang bukan putus. Catatan: angka 1.5×POLL cocok dengan ui-spec §4.1, tapi plan §4 #15 menulis 2.5×POLL — spesifikasi sendiri bentrok. - Perbaiki akar masalah: buat sampler benar-benar mendekati poll_seconds (ukur biaya build_snapshot), ATAU hitung ambang dari interval median nyata (mis. 2.5 × median dt 60 titik terakhir), dan samakan dulu plan vs ui-spec.`
- `[Severity: Major] - dashboard.html:2332, 2343, 2252-2265 + 2357-2362 - AC1: setelah server mati mendadak, klien baru menampilkan terputus pada 3136 ms (target ≤2 dtk). EventSource error baru ketahuan ~1.6 dtk, lalu klien menunggu timer POLL 1 dtk sebelum pull(), lalu connect gagal ~0.5 dtk. - Di es.onerror langsung set state "down"/"retry" dan panggil pull() segera tanpa menunggu timer; pertimbangkan timeout fetch lebih pendek saat state sudah tidak live.`
- `[Severity: Minor] - server.py:1561 - Header SSE mengirim "Connection: close", plan §4 #18 minta "Connection: keep-alive". Fungsional jalan (BaseHTTPRequestHandler menutup koneksi saat handler selesai), tapi menyimpang dari kontrak. - Ganti ke keep-alive atau perbarui plan/architecture supaya cocok dengan implementasi.`
- `[Severity: Minor] - server.py:1529-1535 (Handler tidak override handle_error) - Setiap klien membatalkan koneksi keep-alive HTTP/1.1 (AbortController 1500 ms, tab ditutup) memicu traceback ConnectionResetError [WinError 10054] di logs/srv.log. - Override handle_error di Handler untuk menelan ConnectionResetError/BrokenPipeError/ConnectionAbortedError tanpa traceback.`
- `[Severity: Minor] - server.py:1691-1693 - Thread sampler dijalankan sebelum ThreadingHTTPServer bind. Kalau bind gagal (server dobel-start), proses tetap hidup tanpa listener dan bisa ikut menulis logs/history-*.jsonl yang sama; file JSONL berisi 14 baris non-monotonic + 7 t duplikat (loader dedupe+sort, jadi /api/history tetap bersih, tapi file kotor). - Bind server dulu, baru start sampler; kalau bind gagal → hentikan sampler dan os._exit(1).`
- `[Severity: Minor] - server.py:1574-1588 - Heartbeat 15 dtk tidak pernah terkirim selama pengujian karena sampler selalu mengirim sampel < 15 dtk; hanya terverifikasi dari kode, bukan dari output. - Tidak perlu diubah; catat sebagai belum terverifikasi.`

---

## 2. Bukti mentah per AC

### AC 1 — Wi-Fi putus ≤2 dtk, nyala ≤2 dtk, tanpa reload

**Uji A — jaringan browser diputus (CDP `Network.emulateNetworkConditions offline=true`).** Polling state tiap ~0.15 dtk selama 12 dtk:

```
(0.01, 'live', 'live', True, False)
(0.19, 'live', 'live', True, False)
...
(4.32, 'live', 'live', True, False)
(7.23, 'live', 'live', True, False)
...
(12.04, 'live', 'live', True, False)
final {'t': 41252, 'hStat': 'live', 'led': 'led pulse', 'dur': '', 'net': 'live', 'sseOk': True, 'sseFailed': False, 'errs': []}
```
Bukti jaringan memang mati (dicek dari dalam halaman):
```
fetch('/api/live?x=...') -> ERR TypeError Failed to fetch ms 53
navigator.onLine -> False
```
Ditunggu 20 dtk lagi, tetap:
```
{"hStat":"live","led":"led pulse","dur":"","net":"live","sseOk":true,"sseFailed":false,"es":1,"tries":0,"errs":[],"lastT":1797974907}
```
Jaringan dikembalikan (`offline=false`), ditunggu 11 dtk:
```
elapsed_s=11.0 {'hStat': 'live', 'net': 'live', 'sseOk': True, 'sseFailed': False, 'es': 1, 'histLen': 3437, 'lastT': 1797974907, 'now': 1797975027, 'errs': []}
```
→ Status tidak pernah `terputus`, data tidak pernah masuk lagi (`lastT` beku 1797974907, `now` 1797975027), `es.readyState` tetap 1 (OPEN). **AC1 gagal.**

**Uji B — server dimatikan (`taskkill /PID 31288 /F`), diukur in-page dengan MutationObserver:**

```
SUCCESS: The process with PID 31288 has been terminated.
{"log":[["led:led pulse",194],["led:led pulse",1621],["terputus",3136],["led:led bad",3136],
 ["menyambung…",4113],["led:led pulse warn",4113],["terputus",4115],["led:led bad",4115],
 ["led:led bad",5109],["menyambung…",5113],["led:led pulse warn",5113],["terputus",5119],["led:led bad",5119],
 ["led:led bad",7120],["menyambung…",7121],["led:led pulse warn",7121],["terputus",7128],["led:led bad",7128],["led:led bad",9105]],
 "hStat":"terputus","net":"down","sseFailed":true,"tries":4,"errs":[]}
```
→ `terputus` pada **3136 ms** (target ≤2000 ms). Retry berulang (tries=4) dengan jeda ~1/2/2 dtk — jeda 400/800 ms tertahan throttle timer tab background Chromium (min 1 dtk); backoff di kode = 400/800/1600/2000 ms (dashboard.html:2118).

### AC 2 — putus 30 dtk, grafik 60 menit lengkap, gap jujur

Server dimatikan 04:30:44, dinyalakan 04:31:17 (29 dtk). Setelah klien pulih, gap outage terlihat di daftar gap klien:
```
{"hStat":"live","net":"live","sseOk":false,"sseFailed":true,"histLen":3893,"gaps":231,
 "gapTail":[6,6,29,3,7],"maxGap":455,"lastT":1797975363,"now":1797975393,"errs":[]}
```
Grafik **tidak** bertambah saat live (SSE aktif, 20 dtk):
```
t0 {'len': 3758, 'lastT': 1797975228, 'sseOk': True, 'net': 'live', 'now': 1797975236, 'lastTs': 1797975235, 'hStat': 'live'}
t1 {'len': 3758, 'lastT': 1797975228, 'sseOk': True, 'net': 'live', 'now': 1797975256, 'lastTs': 1797975255, 'hStat': 'live'}
delta_hist_len 0 delta_lastT 0 delta_lastTs 20
```
Gap palsu — data nyata dari server:
```
$ curl -s http://127.0.0.1:8765/api/history | (hitung delta t)
history_len 877 first 1797971471 last 1797975431 span_s 3960
rate_hz 0.22
dt==1 639 dt==2 31 dt==3 6 dt>3 200
gaps@1.5xPOLL 237 gaps@2.5xPOLL 206
```
State klien saat load:
```
{"hStat":"live","connKind":"Kabel*","connLat":"10 ms","histLen":3375,"gaps":189,
 "gap_lt_5s":52,"gap_max":455,"gap_hist":[17,6,6,6,6,5,7,5,10,15,8,7,4,6,455]}
```
Screenshot grafik (latar hampir seluruhnya band oranye, hanya satu label `terputus 455 dtk` yang muat): `docs/evidence/chart-gap.png`.

### AC 3 — restart server.py → riwayat 60 menit masih ada

```
$ date +%T ; curl -s /api/history | (hitung)
04:30:43
history_len 739 first_t 1797971471 last_t 1797975031
{"ok": true, "lhm": true, "samples": 294, "uptime_s": 984}

# taskkill + start ulang proses server.py
04:31:22
{"ok": true, "lhm": false, "samples": 0, "uptime_s": 4}
history_len 743 first_t 1797971471 last_t 1797975053
```
```
$ curl -s -X POST -H "Content-Type: application/json" -H "X-Control-Token: <token>" -d '{}' /api/restart
len_before=848
{"ok": true, "action": "restart", "message": "server dimulai ulang", "wait_seconds": 4}
len_after=849
{"ok": true, "lhm": false, "samples": 0, "uptime_s": 7}
```
File JSONL (termasuk sisa dua penulis, lihat F Minor server.py:1691):
```
rows 871 dup_t 7 non_monotonic 14
```
`/api/history` hasil load tetap monoton (dedupe + sort di server.py:1384-1388 bekerja).

### AC 4 — `/api/links`

```
$ curl -s http://127.0.0.1:8765/api/links
{"links": [{"url": "http://192.168.100.20:8765/", "ip": "192.168.100.20", "kind": "wifi", "iface": "Wi-Fi", "up": true}], "current": null}

$ curl -s -H "Host: 192.168.100.20:8765" http://127.0.0.1:8765/api/links
{"links": [{"url": "http://192.168.100.20:8765/", "ip": "192.168.100.20", "kind": "wifi", "iface": "Wi-Fi", "up": true}], "current": {"url": "http://192.168.100.20:8765/", "ip": "192.168.100.20", "kind": "wifi", "iface": "Wi-Fi", "up": true}}

$ curl -s -H "Host: <script>alert(1)</script>:8765" http://127.0.0.1:8765/api/links
{"links": [...], "current": null}
```
`current` cocok dengan Host; Host aneh → `null`, tidak ada refleksi input.

### AC 5 — `/api/stream`

```
$ timeout 2 curl -sN -D - -o /dev/null http://127.0.0.1:8765/api/stream
HTTP/1.1 200 OK
Server: LaptopMonitor/1.0 Python/3.14.9
Date: Tue, 22 Dec 2026 21:36:53 GMT
Content-Type: text/event-stream; charset=utf-8
Cache-Control: no-cache
Connection: close
X-Accel-Buffering: no
Access-Control-Allow-Origin: *

$ timeout 10 curl -sN http://127.0.0.1:8765/api/stream | grep -c "^event: sample"
6

$ timeout 3 curl -sN http://127.0.0.1:8765/api/stream | head -c 220
retry: 2000

event: sample
data: {"ok": true, "lhm": true, "lhm_error": null, "samples": 25, "config": {"port": 8765, "poll_seconds": 1, "history_minutes": 60, "bands": {"cpu": {"optimal": 60, "warm": 80, "hot": 90, "cri
```
Fallback polling setelah SSE error (server dimatikan lalu hidup lagi), tanpa error JS:
```
{"hStat": "live", "net": "live", "sseOk": false, "sseFailed": true, "tries": 0, "errs": []}
```
`window.__errs` (error + unhandledrejection) kosong sepanjang semua uji.

### AC 6 — UI mode + latensi

```
headerText: "DO\nHalo, Dokuganryu\n13th Gen Intel Core i5-13450HX · 04:27:45\nlive\n·\nKabel* 10 ms"
(hit lain: "live · Kabel* 143 ms")
```
Screenshot: `docs/evidence/header-pill.png`. `Kabel*` untuk akses 127.0.0.1 sesuai ui-spec baris 96 (title `lewat ADB reverse / localhost`).

### AC 7 — fitur lama

```
{"sideOpen":true,"sideClosed":true,"bellOpen":true,"pausedText":"Lanjut","pausedFlag":true,
 "resumeText":"Jeda","resumeFlag":false,"hoverIdx":2393,"donutChildren":1,"slotCards":2,
 "coreBars":10,"ramChart":true}
buttons: btnRefresh, btnDensity, btnPause, btnRestart, btnOff (5 tombol ada)
DOM: bellBtn, bellPanel, bellClear, donutC, slots, side/sideNav, chartMain, chartRam, secConn, connBody
```
Kartu suhu, donut memori, bar core, kartu RAM slot terlihat normal di `docs/evidence/header-pill.png`.

---

## 3. Yang TIDAK bisa diuji di mesin ini (jujur, bukan lulus)

- **Putus/sambung adapter Wi-Fi fisik** — tidak dilakukan (akan memutus jaringan laptop dan sesi ini). Pengganti: CDP offline (jaringan browser diputus) + kill proses server. Klien HP nyata tidak diuji.
- **USB tethering / RNDIS → `kind:"wired"`** — tidak ada HP terpasang; tidak ada interface USB/Ethernet di `psutil.net_if_addrs()`. Bagian wired AC 4 **belum teruji**.
- **`adb reverse`** — tidak ada perangkat ADB; hanya diverifikasi sebagai catatan statis di panel `#secConn` (dashboard.html:2451-2452).
- **Heartbeat 15 dtk** (`: ping`) — tidak pernah terkirim karena sampler selalu mengirim sampel < 15 dtk; hanya dicek dari kode server.py:1585-1588.
- **Restart lewat tombol UI** — tidak diklik; diuji lewat `POST /api/restart` dengan token dari `/api/live`.

---

## 4. Catatan keamanan (pra-revisi, bukan dari revisi ini)

`Access-Control-Allow-Origin: *` + `control_token` ikut di body `/api/live` + preflight mengizinkan `X-Control-Token`:

```
$ curl -s -X OPTIONS -D - -o /dev/null -H "Origin: http://evil.example" \
    -H "Access-Control-Request-Method: POST" -H "Access-Control-Request-Headers: content-type,x-control-token" \
    http://127.0.0.1:8765/api/shutdown
HTTP/1.1 204 No Content
Access-Control-Allow-Origin: *
Access-Control-Allow-Headers: Content-Type, X-Control-Token
Access-Control-Allow-Methods: GET, POST, OPTIONS
```
Artinya halaman web apa pun yang dibuka di laptop bisa membaca token lalu `POST /api/shutdown` / `/api/restart`. Severity Minor untuk pemakaian lokal, tapi lapisan CSRF yang dikomentari di server.py:1611 jadi tidak berguna. Tidak diuji dengan benar-benar memanggil shutdown.

---

## 5. Ringkasan untuk keputusan

- **Wajib diperbaiki sebelum revisi ditutup:** F1 (SSE zombie → tidak pernah terputus/pulih), F2 (grafik beku saat live), F3 (gap palsu menutupi grafik), F4 (terputus 3.1 dtk > 2 dtk).
- **Disarankan sekalian:** F5–F7 (header SSE, traceback log, urutan bind/sampler).
- AC 3, 6, 7 lulus; AC 4 lulus untuk Wi-Fi (wired belum teruji); AC 1, 2, 5 gagal sebagian.

---

# RONDE 2 — uji ulang setelah fix-round1 (23 Des 2026, 05:05–05:15 WIB)

Kode diuji: `dashboard.html` (04:54), `server.py` (04:41). Server: pid 25932 (dari dev), lalu pid 10064 (restart QA 05:10). Klien: Chromium, tab visible (`Page.bringToFront`).

## Verdict AC yang diuji ulang

| AC | Ronde 1 | Ronde 2 | Angka kunci |
|---|---|---|---|
| 1 | GAGAL | **LULUS (1 outlier 4.5 dtk)** | kill server → `terputus` **1499 ms** (dulu 3136 ms). Half-open (CDP offline) → **0.71 / 0.98 / 1.40 / 1.86 dtk** (4 trial bersih); 1 trial lain **4.51 dtk**. Online → `live` **0.04–0.21 dtk**, data segar ≤3.2 dtk. |
| 2 | GAGAL sebagian | **LULUS sebagian** | `hist.length` 5706→5720 dalam 18 dtk (dulu beku). Band <5 dtk: **0** (dulu 52 dari 189). Total band **323** (227 × 6–10 dtk, 76 × 11–20 dtk, 20 × >20 dtk) — penyebab di R2-1. |
| 5 | LULUS parsial | **LULUS** | 9 event `sample` / 10 dtk; `/api/stream` diblokir → `sseFailed=true`, polling jalan, `hist.length` 5729→5742, `window.__errs=[]`. |

## Status perbaikan fix-round1

- **F-A DONE** — `sseStaleCheck()` (dashboard.html:2345-2366) + `probe()` reject → `onFail()` (2280-2284). Tidak ada lagi "live selamanya" saat half-open. 8 trial offline: 7 di ≤1.86 dtk, 1 di 4.51 dtk (lihat R2-2).
- **F-B DONE** — `maybeHist()` tiap ≥15 dtk (dashboard.html:2368-2370, dipanggil dari `tick()` 2392/2397). `hist.length` 5479→5493 dalam 25 dtk, `histAt` maju.
- **F-C DONE (sebagian)** — `padHistory` pakai median (dashboard.html:2290-2298): `thresh = max(2.5 × median, 5000)`, gap <3 dtk tidak ditandai. Band ≤4 dtk hilang total. Sisa 323 band berasal dari sampler macet (R2-1).
- **F-D DONE** — `es.onerror` langsung `onFail()` + `pull()` (dashboard.html:2422-2430); timeout fetch 1000 ms saat state ≠ live (2257). Kill server → 1499 ms.
- **B-A DONE (dokumen)** — architecture D2 + plan §4 #18 sinkron ke `Connection: close`; header server tetap `Connection: close` (cocok dengan kontrak baru).
- **B-B DONE** — 28 request dibatalkan paksa (15× `/api/live`, 10× `/api/history`, 3× SSE mid-stream) di instance terpisah port 8899 → **0 traceback** di log.
- **B-C DONE** — instance kedua `server.py` saat port 8765 terpakai → **exit code 1**, tidak ada baris baru di JSONL.

## Temuan ronde 2

- `[Severity: Major] - server.py:1111-1148 (scan top-process) + server.py:128 (TOP_REFRESH_S=4.0) - Pemindaian psutil atas 381 proses butuh 7.99 dtk di mesin ini (komentar kode mengasumsikan ~0.4 dtk) dan TOP_REFRESH_S=4 dtk → sampler terblokir 6–8 dtk tiap ~11 dtk. Akibatnya grafik 60 menit berisi 323 band "terputus" (227 di antaranya 6–10 dtk) walau jaringan sehat; AC2 "grafik 60 menit lengkap" belum tercapai secara visual. Data memang benar tidak ada di server (gap jujur), tapi penyebabnya server, bukan klien/jaringan. - Jalankan scan proses di thread terpisah (sampler cuma baca TOP_CACHE), atau naikkan TOP_REFRESH_S ke 30–60 dtk, atau ganti sumber yang lebih murah; ukur ulang sampai median interval ~1 dtk dan jumlah band turun drastis.`
- `[Severity: Minor] - dashboard.html:2346-2352 (sseStaleCheck) - Pada 1 dari 8 trial offline, terputus baru muncul 4.51 dtk (di atas target 2 dtk). Pemicunya probe() dari tick 5 dtk, bukan watchdog; watchdog di-skip selama net.inflight true. Penyebab pasti outlier belum terkonfirmasi (KECURIGAAN). - Jangan blokir watchdog oleh net.inflight (atau hitung umur sampel terpisah dari inflight) supaya batas atas deteksi = 1.8 dtk + timeout probe 1 dtk.`
- `[Severity: Minor] - server.py main() (blok GAGAL bind) - Pesan "GAGAL bind ..." tidak tercetak saat stdout berupa pipe karena os._exit(1) melewati flush (exit code 1 dan tidak ada baris JSONL baru sudah benar). - Tambah flush=True pada print sebelum os._exit(1), atau sys.exit(1) setelah socket ditutup.`
- `[Severity: Minor] - docs/architecture.md:217 - Kalimat "ui-spec §4.1 masih 1.5×POLL → Haru wajib menyusulkan" sudah tidak berlaku; ui-spec §4.1 (baris 175-187) sudah diperbarui ke median. - Coret kalimat itu supaya dokumen tidak saling bertentangan.`

## Bukti mentah ronde 2

**AC1 — half-open (CDP offline), 4 trial dari fresh reload, tab visible:**
```
trial 0 terputus_dalam_s=1.86 [{'age': 725,  'at': 'at http://127.0.0.1:8765/:2282:5'}]   <- probe() dari tick
trial 1 terputus_dalam_s=0.71 [{'age': 4943, 'at': 'at http://127.0.0.1:8765/:2361:5'}]   <- sseStaleCheck
trial 2 terputus_dalam_s=0.98 [{'age': 3414, 'at': 'at http://127.0.0.1:8765/:2361:5'}]   <- sseStaleCheck
trial 3 terputus_dalam_s=1.40 [{'age': 1890, 'at': 'at http://127.0.0.1:8765/:2361:5'}]   <- sseStaleCheck
```
Outlier (trial paling awal):
```
(4.27, 'live', 'live', True, False, 0)
(4.38, 'live', 'live', True, False, 0)
(4.51, 'terputus', 'down', True, False, 1)
```

**AC1 — server dimatikan mendadak (in-page MutationObserver):**
```
SUCCESS: The process with PID 25932 has been terminated.
{"log":[["terputus",1499],["menyambung…",2315],["terputus",2321],["menyambung…",3923],
 ["terputus",3927],["menyambung…",5933],["terputus",5946]],
 "hStat":"terputus","net":"down","sseFailed":true,"tries":5,"errs":null}
```

**AC1 — pulih setelah server hidup lagi (tanpa reload):**
```
recovery_to_live_s=0.04 [(0.04, 'live', 'live', False, True)]
{"hStat":"live","net":"live","sseOk":false,"sseFailed":true,"histLen":5621,"gaps":322,"minGap":6,"errs":null}
```

**AC2 — hist naik saat live (SSE, 25 dtk):**
```
t0 {'len': 5479, 'lastT': 1797977203, 'sseOk': True, 'net': 'live', 'now': 1797977213, 'lastTs': 1797977205, 'histAt': 1797977203881, 'hStat': 'live'}
t1 {'len': 5493, 'lastT': 1797977217, 'sseOk': True, 'net': 'live', 'now': 1797977238, 'lastTs': 1797977237, 'histAt': 1797977221177, 'gaps': 313, 'gapDurs': [6, 7, 8, 9, 8], 'hStat': 'live'}
delta_hist_len 14 delta_lastT 14 delta_lastTs 32 histAt_age_ms 16972
```

**AC2 — distribusi band gap (algoritma klien dijalankan di /api/history):**
```
history_len 1807 median_last60_ms 1000 thresh_ms 5000
bands 323 min_dur 6 max_dur 455
bands 5-10s 227 11-20s 76 >20s 20
bands <5s 0
total_dur_s 4197
```
Penyebab R2-1 (scan proses psutil, diukur langsung):
```
proses 381 waktu_scan_s 7.99
```
Screenshot: `docs/evidence/chart-gap-ronde2.png` (band tinggal di segmen >5 dtk), `docs/evidence/header-pill-ronde2.png`.

**AC5 — SSE + fallback polling (tanpa error JS):**
```
SSE normal:   {"sseOk":true,"sseFailed":false,"net":"live","hStat":"live","histLen":5706,"errs":[]}
setelah 18s:  {"sseOk":true,"histLen":5720,"lastT":1797977485,"histAt":1797977486578,"errs":[]}
SSE diblokir: {"sseOk":false,"sseFailed":true,"net":"live","hStat":"live","histLen":5729,"errs":[]}
polling 10s:  {"sseOk":false,"sseFailed":true,"net":"live","hStat":"live","histLen":5742,"errs":[]}

$ timeout 10 curl -sN http://127.0.0.1:8765/api/stream | grep -c "^event: sample"
9
$ timeout 2 curl -sN -D - -o /dev/null http://127.0.0.1:8765/api/stream
HTTP/1.1 200 OK
Content-Type: text/event-stream; charset=utf-8
Cache-Control: no-cache
Connection: close
X-Accel-Buffering: no
Access-Control-Allow-Origin: *
```

**B-B — traceback ConnectionResetError (instance terpisah port 8899):**
```
--- abort 15x /api/live ---
--- abort 10x /api/history ---
--- abort 3x SSE ---
=== LOG ===
listening 8899
=== traceback count ===
0
```

**B-C — bind gagal (port 8765 sedang dipakai pid 25932):**
```
$ timeout 6 .venv/Scripts/python.exe server.py ; echo exit_code=$?
exit_code=1
(JSONL tidak bertambah dari proses ini; 1642 → 1645 berasal dari server yang sedang jalan)
```

## Belum teruji (tetap sama seperti Ronde 1)

- Heartbeat 15 dtk (`: ping`) — belum pernah teramati; sampler selalu mengirim < 15 dtk (bahkan saat macet 6–8 dtk).
- Putus/sambung adapter Wi-Fi fisik, USB tethering (`kind:"wired"`), `adb reverse`, klien HP nyata.

---

# RONDE 3 (final) — uji ulang setelah fix-round2 (23 Des 2026, 05:26–05:48 WIB)

Kode diuji: `server.py` (05:19, B2-1 scan di thread sendiri + B2-2 flush), `dashboard.html` (05:23, F2-1 watchdog lepas dari `net.inflight`), `docs/architecture.md` (D2-1). Server pid 30524 (anak dari shim venv pid 15100), start 05:26:03, `lhm:true`.

## Verdict akhir

| AC | Ronde 1 | Ronde 2 | **Ronde 3 (final)** | Angka kunci |
|---|---|---|---|---|
| 1 | GAGAL | LULUS (1 outlier) | **LULUS** | half-open 4 trial: **1.95 / 1.96 / 1.91 / 0.20 dtk** (semua ≤2 dtk); kill server 1499 ms (R2); pulih ke `live` 0.04–0.21 dtk tanpa reload |
| 2 | GAGAL sebagian | LULUS sebagian | **LULUS (ada masa transisi)** | band >5 dtk: **247/jam → 2 dalam 10,2 menit (~12/jam, −95%)**; 0 band dalam 5 menit terakhir; 60 interval terakhir median 1, max 2, ≥3 dtk **0**; `hist.length` +12 dalam 22 dtk |
| 3 | LULUS | — | **LULUS** | `POST /api/restart`: 2574 → 2575 titik; JSONL sejak fix 342 baris, 0 duplikat, 0 non-monotonic |
| 4 | LULUS (Wi-Fi) | — | **LULUS (Wi-Fi)** | `{"ip":"192.168.100.20","kind":"wifi","iface":"Wi-Fi"}`; `wired` tetap **belum teruji** (tidak ada HP) |
| 5 | LULUS parsial | LULUS | **LULUS** | 8 event `sample`/8 dtk; `/api/stream` diblokir → `sseFailed=true`, polling jalan, `errs=[]` |
| 6 | LULUS | — | **LULUS** | pill `live · Kabel* 8 ms` (`docs/evidence/header-pill-ronde3.png`) |
| 7 | LULUS | — | **LULUS** | sidebar, lonceng, jeda/lanjut, hover (`HOVER.idx=4301`), 2 kartu RAM, 10 bar core, 5 tombol, `#connBody` lengkap |

**Tidak ada temuan Critical / Major tersisa. ZERO CRITICAL BUG.**

## Status perbaikan fix-round2

- **B2-1 DONE (dengan sisa Minor R3-1)** — `top_processes_loop()` (server.py:1202) jalan di thread sendiri; sampler tidak lagi menunggu scan. Sebelum fix: 247 band >5 dtk per 60 menit, jeda 5–7 dtk tiap ~11 dtk. Sesudah fix (10,2 menit data, 466 titik): **2 band** (05:26:13 8 dtk — tepat saat start, dan 05:31:47 7 dtk), lalu 0 band selama 5 menit terakhir. Laju sampling naik 0.29–0.35 Hz → **0.76 Hz**.
- **B2-2 DONE** — bind gagal mencetak pesan lalu exit 1:
```
$ timeout 6 .venv/Scripts/python.exe server.py   (port 8765 sedang dipakai)
GAGAL bind 0.0.0.0:8765 -> [WinError 10048] Only one usage of each socket address (protocol/network address/port) is normally permitted
Port mungkin sudah dipakai. Ubah 'port' di config.json.
exit_code=1
```
- **F2-1 DONE** — `sseStaleCheck` tidak lagi melihat `net.inflight` (pakai flag `staleProbe` sendiri, dashboard.html:2350-2353). 4 trial half-open semuanya ≤2 dtk (tidak ada lagi outlier 4,5 dtk).
- **D2-1 DONE** — kalimat "ui-spec §4.1 masih 1.5×POLL → Haru wajib menyusulkan" sudah tidak ada di `docs/architecture.md`.

## Temuan ronde 3 (semua Minor)

- `[Severity: Minor] - server.py:1202 (top_processes_loop) - Scan psutil 381 proses (~8 dtk) masih berebut GIL dengan sampler: 117 dari 465 interval = 2 dtk (25%), dan 2 jeda 7–8 dtk dalam 10,2 menit pertama. Median tetap 1 dtk dan 60 interval terakhir sudah max 2 dtk / 0 jeda ≥3 dtk, tapi acceptance "tidak ada jeda ≥3 dtk dalam 60 sampel" belum konsisten (05:31:47 sempat 7 dtk). - Perpanjang TOP_REFRESH_S ke 30–60 dtk, atau `time.sleep(0)` tiap ~25 proses di loop scan supaya GIL dilepas berkala.`
- `[Severity: Minor] - dashboard.html:2287-2312 (padHistory) - Masa transisi: grafik 60 menit masih memuat 383 band karena ~50 menit di dalam window adalah data pre-fix (sebelum 05:26). Bukan bug — band akan hilang sendiri saat data pre-fix keluar dari window (~06:26). - Tidak ada aksi kode; kalau mau cepat bersih, restart server lalu hapus/rotate baris pre-fix di logs/history-20261223.jsonl (opsional).`

## Bukti mentah ronde 3

**AC1 — 4 trial half-open (CDP offline), fresh reload tiap trial, tab visible:**
```
trial 0 terputus_dalam_s=1.95 [{'age': 692,  'at': 'at http://127.0.0.1:8765/:2282:5'}]
trial 1 terputus_dalam_s=1.96 [{'age': 478,  'at': 'at http://127.0.0.1:8765/:2282:5'}]
trial 2 terputus_dalam_s=1.91 [{'age': 35,   'at': 'at http://127.0.0.1:8765/:2282:5'}]
trial 3 terputus_dalam_s=0.20 [{'age': 1831, 'at': 'at http://127.0.0.1:8765/:2362:5'}]
SUMMARY [1.95, 1.96, 1.91, 0.2]
```
(`:2282` = probe() gagal dari tick, `:2362` = sseStaleCheck → onFail)

**AC2 — sampler sebelum vs sesudah fix (dari `/api/history`):**
```
60 menit SEBELUM fix (05:26): titik 1680, bands>5s 247
sejak fix 05:26: titik 466, span_min 10.2, rate_hz 0.76
deltas [(1, 336), (2, 117), (3, 10), (7, 1), (8, 1)]
bands>5s 2  -> 05:26:13 (8s), 05:31:47 (7s)
60 interval terakhir: median 1, max 2, >=3s 0, ==2s 16, ==1s 44
total titik dalam window 60 menit: 1940
```
**AC2 — hist naik saat live + gap di klien:**
```
t0 {'len': 6742, 'lastT': 1797978652, 'sseOk': True, 'net': 'live', 'now': 1797978659, 'histAt': 1797978653672, 'gaps': 382, 'gapDurs': [7, 6, 7, 7, 11, 8], 'hStat': 'live', 'connKind': 'Kabel*', 'connLat': '45 ms'}
t1 {'len': 6754, 'lastT': 1797978669, 'sseOk': True, 'net': 'live', 'now': 1797978681, 'histAt': 1797978669862, 'gaps': 382, 'hStat': 'live', 'connKind': 'Kabel*', 'connLat': '2 ms'}
delta_hist 12 delta_lastT 17 delta_lastTs 25
```
Screenshot: `docs/evidence/chart-gap-ronde3.png`, `docs/evidence/header-pill-ronde3.png`.

**AC3 — restart in-process + integritas JSONL:**
```
$ POST /api/restart (token dari /api/live)
len_before=2574
{"ok": true, "action": "restart", "message": "server dimulai ulang", "wait_seconds": 4}
len_after=2575
{"ok": true, "lhm": true, "samples": 1, "uptime_s": 6}

rows_since_fix 342 dup 0 non_monotonic 0
all rows 2671 dup 7 non_monotonic 14   (sisa lama sebelum fix)
```

**AC5 — SSE + fallback polling (tanpa error JS):**
```
SSE aktif:    {"sseOk":true,"sseFailed":false,"net":"live","hStat":"live","histLen":6789,"gaps":383,"connKind":"Kabel*","connLat":"8 ms","errs":[]}
10s kemudian: {"sseOk":true,"histLen":6800,"lastT":1797978725,"histAt":1797978727770,"errs":[]}
SSE diblokir: {"sseOk":false,"sseFailed":true,"net":"live","hStat":"live","histLen":6813,"errs":[]}
polling 10s:  {"sseOk":false,"sseFailed":true,"net":"live","hStat":"live","histLen":6813,"errs":[]}
polling t0 {'len': 6843, 'histAt': 1797978784490}
polling t1 {'len': 6855, 'histAt': 1797978800135}  -> delta_hist 12

$ timeout 8 curl -sN http://127.0.0.1:8765/api/stream | grep -c "^event: sample"
8
$ timeout 2 curl -sN -D - -o /dev/null http://127.0.0.1:8765/api/stream | head -8
HTTP/1.1 200 OK
Content-Type: text/event-stream; charset=utf-8
Cache-Control: no-cache
Connection: close
X-Accel-Buffering: no
Access-Control-Allow-Origin: *
```

**AC7 — fitur lama (interaksi DOM):**
```
{"side":true,"bell":true,"pause":"Lanjut","resume":"Jeda","hover":4301,"slots":2,"cores":10,
 "buttons":["btnRefresh","btnDensity","btnPause","btnRestart","btnOff"],
 "connBody":"WI-FI\nhttp://192.168.100.20:8765/\nWi-Fi · salin alamat\nMode kabel belum terdeteksi.\nPakai ADB reverse (USB debugging)"}
```

## Belum teruji (final, tetap jujur)

- Heartbeat 15 dtk (`: ping`) — belum pernah teramati (sampler selalu < 15 dtk); hanya terverifikasi dari kode server.py:1585-1588.
- Putus/sambung adapter Wi-Fi fisik (semua uji putus pakai CDP offline + kill server), USB tethering / `kind:"wired"`, `adb reverse`, klien HP nyata.

## Kesimpulan

Revisi Koneksi **siap ditutup**: AC1, AC2, AC3, AC5, AC6, AC7 lulus; AC4 lulus untuk Wi-Fi (bagian wired belum bisa diuji di mesin ini). Tidak ada Critical/Major tersisa; 2 Minor (GIL contention sisa + masa transisi window grafik) tidak memblokir.
