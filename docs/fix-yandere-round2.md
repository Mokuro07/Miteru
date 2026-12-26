# PERBAIKAN RONDE 2 — QA UI yandere (docs/bug-report-yandere.md bagian RONDE 2)

Ronde 1: 6 item DONE, AC5 LULUS. Tapi ada 2 Major baru (regresi dari fix ronde 1).
Semua di `dashboard.html`.

## R2-1 [MAJOR] Label "terputus N dtk" hilang (gap tidak terdeteksi lagi)
`dashboard.html:378-400 (drawChart)`.

`buildHist()` sekarang bikin bucket 60 detik, jadi `histT` selalu berjarak 60 dtk.
`drawChart` masih menghitung gap dari selisih `histT[i]-histT[i-1]` dengan
`thr = max(2.5×median, 5)` → `med = 60` → `thr = 150` → `dt` tidak pernah > thr →
`gapSec` selalu `null` → label "terputus N dtk" di `#legend` tidak pernah muncul,
padahal ada bucket null (garis putus sudah benar, labelnya yang hilang).

Perbaiki: deteksi gap dari **deretan bucket null** (mis. hitung panjang run null
× 60 dtk → `gapSec`), atau set threshold berbasis jarak bucket (mis. 1,5 × 60 dtk).
Pastikan `#legend` kembali menampilkan "terputus N dtk" saat ada gap, dan hilang saat normal.

## R2-2 [MAJOR] Loop reconnect SSE tanpa jeda (211 request / 15 dtk)
`dashboard.html:532` + `551-571` (`es.onerror` → `schedule(0)` → `tick` → `startSSE` → error lagi).

Saat `/api/stream` diblokir/gagal, EventSource dibuat ulang tanpa backoff:
211 request `/api/stream` dalam ~15 dtk (±14/dtk) padahal polling `/api/live` sudah jalan.
Di HP itu buka-tutup TCP terus (boros baterai, log server penuh).

Perbaiki: beri jeda minimum antar percobaan SSE — simpan `sseFailAt`, dan `startSSE()`
hanya jalan kalau sudah lewat backoff (`BACKOFF[min(tries-1,4)]`, minimal 2–5 dtk);
atau berhenti mencoba SSE setelah N kali gagal (cukup polling).
**Jangan** panggil `schedule(0)` dari `es.onerror`.

## Setelah selesai
Lapor dengan bukti: (a) ada bucket null → legend menampilkan "terputus N dtk" dan
saat normal labelnya hilang; (b) jumlah request `/api/stream` per 15 dtk saat stream
diblokir (harus turun drastis dari 211), polling `/api/live` tetap ~1 dtk.
