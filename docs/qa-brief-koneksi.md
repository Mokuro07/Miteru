# QA BRIEF — Revisi Koneksi (Wi-Fi tahan putus + Mode Wired/SSE)

Proyek: `C:\Users\sevar\laptop-monitor`
Server: sudah jalan di `http://127.0.0.1:8765` (kode baru sudah aktif).
Output yang diminta: **`docs/bug-report.md`**

## Yang diuji

Dua revisi yang dikerjakan backend + frontend:

- **A. Wireless tahan putus** — `server.py` (persist riwayat JSONL, `protocol_version` HTTP/1.1)
  + `dashboard.html` (AbortController 1500 ms, state machine live/putus/menyambung,
  backoff 400/800/1600/2000 ms, retry segera, gap jujur di grafik).
- **B. Mode wired** — `GET /api/links` (enumerasi interface Wi-Fi + USB/RNDIS),
  `GET /api/stream` (SSE, satu event per sampel + heartbeat 15 s), klien `EventSource`
  + fallback polling, pill `.stat` berisi status + mode + latensi, section `#secConn`.

Acuan: `docs/plan.md` §3 (7 AC), `docs/architecture.md` §1/§3/§8, `docs/ui-spec.md`.

## Acceptance criteria (wajib dibuktikan satu-satu)

| # | Kriteria | Cara uji |
|---|---|---|
| 1 | Wi-Fi mati → `terputus` ≤2 dtk; nyala → `live` ≤2 dtk, tanpa reload | putus-sambung adapter / cabut jaringan; ukur dengan `performance.now` di konsol |
| 2 | Setelah putus 30 dtk, grafik 60 menit lengkap, gap jujur (tidak disambung palsu) | bandingkan `hist.length` sebelum/sesudah; lihat label gap |
| 3 | Restart `server.py` → riwayat 60 menit masih ada | `curl /api/history` panjang array sebelum vs sesudah restart |
| 4 | `GET /api/links` minimal IP Wi-Fi; kalau tethering aktif ada `kind:"wired"` | `curl -s http://127.0.0.1:8765/api/links` |
| 5 | `GET /api/stream` kirim event tiap sampel; kalau ditutup klien balik ke polling tanpa error konsol | `curl -N http://127.0.0.1:8765/api/stream` + console browser |
| 6 | UI menampilkan mode (Wi-Fi/Kabel) + latensi | screenshot header |
| 7 | Semua fitur lama masih jalan | sidebar, lonceng+dismiss, donut, bar core, RAM slot, tooltip grafik, 5 tombol |

## Bukti yang harus ada di `docs/bug-report.md`

- Output **mentah** perintah (jangan diringkas jadi "sudah dites").
- Untuk tiap AC: LULUS / GAGAL + angka + potongan output.
- Daftar yang **tidak bisa diuji** di mesin ini (mis. USB tethering tanpa HP terpasang,
  `adb reverse`) — tulis jujur, jangan diklaim lulus.
- Severity temuan: Critical / Major / Minor, plus file:baris kalau menyangkut kode.

## Catatan teknis untuk QA

- Server dijalankan dengan: `cd C:\Users\sevar\laptop-monitor && .venv\Scripts\python.exe server.py`
  (venv: `.venv\Scripts\python.exe`, jangan pakai python sistem).
- LHM di `127.0.0.1:8085`. Kalau `lhm:false` di `/api/health`, tunggu beberapa detik.
- Riwayat tersimpan di `logs/history-YYYYMMDD.jsonl` (append per sampel).
- Endpoint lama: `/`, `/api/live`, `/api/history`, `/api/health`, `/healthz`,
  `POST /api/restart`, `POST /api/shutdown`.
- Cek cepat: `curl -s http://127.0.0.1:8765/api/links`, `timeout 4 curl -sN http://127.0.0.1:8765/api/stream`.
