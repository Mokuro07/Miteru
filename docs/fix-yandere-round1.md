# PERBAIKAN RONDE 1 — QA UI yandere (docs/bug-report-yandere.md)

Verdict QA: **tidak ada Critical**, 1 Major, 4 Minor, 2 Info. Plus 1 temuan orchestrator
(grafik 60 menit) yang QA catat sebagai Info tapi menurut gw itu regresi fungsi.

Semua di `dashboard.html`.

## WAJIB

### Y1 [MAJOR — QA] Tombol "Segarkan" tidak punya handler
`dashboard.html:178` (`.btns .primary`). Klik tidak memicu request apa pun.
Tambah handler: `pull()` + `pullHist()` + `refreshLinks()`, reset backoff, dan hormati `paused`
(kalau sedang dijeda, jangan paksa). Pastikan ada umpan balik singkat bahwa data disegarkan.

### Y2 [MAJOR — orchestrator] Grafik cuma 60 DETIK, padahal labelnya "60 menit lalu"
`dashboard.html` `buildHist()`: `out.slice(-60)` mengambil 60 sampel terakhir (jarak 1 dtk).
Akibatnya sumbu "60 menit lalu → sekarang" menampilkan 1 menit terakhir saja. Ini regresi
dari dashboard lama yang benar-benar 60 menit.
Perbaiki: `/api/history` berisi ±3600 titik (1 menit = 60 titik). Kelompokkan jadi **60 bucket
1 menit** (rata-rata tiap bucket; abaikan null), lalu kirim 60 nilai itu ke `hist`.
Bucket tanpa data → `null` supaya garis putus (gap jujur tetap jalan).
Jangan ubah bentuk `hist` (tetap 60 angka per seri) supaya `render()` referensi tidak berubah.

### Y3 [MINOR — QA] Offset scroll nav meleset 71 px
`dashboard.html:196`: `el.offsetTop - 90` padahal `offsetParent`-nya `main`.
Ganti: `const y = el.getBoundingClientRect().top + scrollY - 90; scrollTo({top:y,behavior:'smooth'})`.

### Y4 [MINOR — QA] `onLive()` selalu set `sseOk = true`, termasuk saat data dari polling
`dashboard.html:478`. Saat `/api/stream` diblokir, polling jadi 2,5–5 dtk (bukan 1 dtk).
Set `sseOk` hanya di handler `sample` EventSource (atau tambah parameter `fromSSE`).

### Y5 [MINOR — QA] Status "Terputus" baru muncul 2,96 dtk setelah server mati (target ≤2 dtk)
`dashboard.html:493-506`. Tambah watchdog umur sampel (mis. 3×POLL) seperti revisi koneksi
sebelumnya, supaya batas atas deteksi ≤2 dtk.

### Y6 [MINOR — QA] Subtitle header 2 baris → header 71 px vs referensi 55 px
`dashboard.html:485`: `snap.cpu.name` = "13th Gen Intel Core i5-13450HX" (2 baris di 390px).
Referensi: "Intel Core i5-13450HX" (1 baris). Buang prefix "13th Gen " (atau setara) supaya
satu baris dan tinggi header sama dengan referensi.

## CATATAN (tidak perlu diubah, tapi jangan dirusak)
- `document.documentElement.scrollWidth` 409 > 390 ada di LIVE **dan** REFERENSI → ornamen
  referensi, bukan regresi.
- `Math.random` yang tersisa hanya untuk ornamen (darah, bisikan, EKG) — benar, jangan dihapus.

## Setelah selesai
Lapor dengan bukti: handler Segarkan (request yang terlihat), isi `hist` 60 bucket (rentang
waktu yang tercakup), offset nav, `sseOk` saat polling, waktu deteksi putus, tinggi header.
