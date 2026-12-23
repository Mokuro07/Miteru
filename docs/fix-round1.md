# PERBAIKAN RONDE 1 — hasil QA (docs/bug-report.md)

QA sudah menguji 7 AC. **2 Critical, 2 Major, 4 Minor.** Verdict: AC1 GAGAL, AC2 GAGAL sebagian,
AC5 LULUS parsial, sisanya lulus.

Kerjakan yang di bawah ini. Jangan sentuh yang sudah lulus.

## FRONTEND (`dashboard.html`) — 4 item

### F-A [CRITICAL] SSE half-open: klien macet di "live" padahal data beku
`dashboard.html:2267-2281 (probe)`, `2318-2334 (schedule/tick)`, `2357-2362 (es.onerror)`
- Kalau stream SSE tetap OPEN padahal jaringan mati (TCP half-open / HP pindah jaringan),
  `probe()` gagal tapi tidak pernah memanggil `onFail()` / set `net.state="down"`.
  `schedule()` tetap 5000 ms karena `sseOk=true`. Pill tetap "live", data beku,
  **tidak pulih walau jaringan kembali**.
- Perbaiki:
  1. `probe()` reject → `onFail()`.
  2. Tambah watchdog "sampel terakhir": kalau `> max(3×POLL, 10 dtk)` tanpa event SSE →
     `sseOk=false`, `es.close()`, `sseFailed=true`, `state="down"`.
  3. Di `tick()` saat `sseOk` tapi data basi → paksa `pull()` lalu `startSSE()` ulang.

### F-B [CRITICAL] Grafik 60 menit beku saat live
`dashboard.html:2242, 2309-2316, 2901`
- `pullHist()` hanya dipanggil saat load, transisi down→live, resume Jeda, dan restart.
  Sampel SSE/polling hanya memperbarui tile & variabel `last` → grafik, legend, dan label
  "kini" beku di snapshot terakhir. **Ini regresi** (versi lama memanggil `pull().then(pullHist)`
  tiap tick).
- Perbaiki: panggil `pullHist()` berkala (mis. tiap 15–30 dtk) **atau** append titik live ke
  `hist` di `onLive()` lalu `renderChart()`. Pastikan padding gap lama dibuang sebelum rebuild.

### F-C [MAJOR] Ambang gap terlalu ketat → 238 band "terputus" palsu
`dashboard.html:2283-2300 (padHistory)`
- Ambang pakai `poll_seconds` nominal 1 dtk. Saat sampler telat 2–3 dtk (beban berat),
  UI menandai itu sebagai putus. QA lihat 238 band, 37 di antaranya jeda normal 2–3 dtk.
- Perbaiki: hitung ambang dari **median interval nyata** 60 titik terakhir
  (mis. `2.5 × median`, minimal 5 dtk), dan jangan tandai gap di bawah ~3 dtk.
- Catatan: plan §4 #15 menulis 2.5×POLL, ui-spec §4.1 menulis 1.5×POLL — pilih satu,
  tulis di laporan.

### F-D [MAJOR] AC1: `terputus` baru muncul 3136 ms setelah server mati (target ≤2 dtk)
`dashboard.html:2332, 2343, 2252-2265, 2357-2362`
- EventSource error baru ketahuan ~1.6 dtk, lalu klien menunggu timer POLL 1 dtk sebelum
  `pull()`, lalu connect gagal ~0.5 dtk.
- Perbaiki: di `es.onerror` langsung set state `down`/`retry` dan panggil `pull()` **segera**
  tanpa menunggu timer. Pertimbangkan timeout fetch lebih pendek saat state sudah tidak live.

## BACKEND (`server.py`) — 3 item

### B-A [MINOR] Header SSE `Connection: close`
`server.py:1561` — plan §4 #18 minta `keep-alive`. Ganti ke keep-alive **atau** perbarui
plan/architecture supaya cocok (pilih satu, jangan diam-diam beda).

### B-B [MINOR] Traceback `ConnectionResetError [WinError 10054]` di log
`server.py:1529-1535` — tiap klien membatalkan koneksi keep-alive (AbortController 1500 ms,
tab ditutup) memicu traceback. Override `handle_error` di `Handler` untuk menelan
`ConnectionResetError` / `BrokenPipeError` / `ConnectionAbortedError` tanpa traceback.

### B-C [MINOR] Sampler jalan sebelum server bind
`server.py:1691-1693` — kalau bind gagal (server dobel-start), proses tetap hidup tanpa
listener dan ikut menulis `logs/history-*.jsonl` yang sama (QA lihat 14 baris non-monotonic,
7 `t` duplikat; loader sudah dedupe jadi `/api/history` bersih, tapi file kotor).
Perbaiki: bind dulu, baru start sampler; kalau bind gagal → hentikan sampler dan `os._exit(1)`.

## Catatan untuk QA (tidak perlu diubah)
- Heartbeat 15 dtk belum terverifikasi dari output — catat sebagai belum teruji, jangan diklaim.
- Klaim "sampler 0.22–0.39 Hz" tidak terkonfirmasi: median interval di
  `logs/history-20261223.jsonl` = **1.0 dtk** (39 sampel terakhir, min 1, max 7 — yang 7 dtk
  itu saat server dimatikan). Jangan jadikan dasar perubahan sampler; cukup perbaiki ambang gap (F-C).

## Setelah selesai
- Backend: lapor B-A/B-B/B-C dengan bukti (`curl -i /api/stream | head`, log bersih, bind gagal → exit).
- Frontend: lapor F-A..F-D dengan bukti (ukur ulang waktu `terputus`, `hist.length` naik saat live,
  jumlah band gap turun).
- QA akan menguji ulang.
