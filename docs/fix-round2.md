# PERBAIKAN RONDE 2 — sisa temuan QA (docs/bug-report.md bagian RONDE 2)

Hasil ronde 2: **AC1 LULUS, AC5 LULUS, AC2 LULUS sebagian.** Sisa 1 Major + 3 Minor.

## BACKEND — 1 Major + 1 Minor

### B2-1 [MAJOR] Sampler ke-blok 6–8 dtk tiap ~11 dtk → 323 band "terputus" palsu
`server.py:1111-1148 (scan top-process)`, `server.py:128 (TOP_REFRESH_S = 4.0)`

- `psutil.process_iter` memindai 381 proses dan makan **7.99 dtk** di mesin ini
  (komentar kode mengasumsikan ~0.4 dtk). Karena `TOP_REFRESH_S = 4 dtk`, sampler
  terblokir 6–8 dtk tiap ~11 dtk.
- Akibatnya grafik 60 menit berisi **323 band "terputus"** (227 di antaranya 6–10 dtk)
  padahal jaringan sehat. AC2 "grafik 60 menit lengkap" belum tercapai secara visual.
  Gap-nya jujur (data memang tidak diambil), tapi penyebabnya server, bukan jaringan.
- Terkonfirmasi mandiri: median interval 1 dtk, tapi ada jeda `[5,6,5,6,6,6,7,6]` dtk
  berulang tiap ~11 dtk di `logs/history-20261223.jsonl` (119 sampel terakhir).
- **Perbaiki (pilih salah satu, ukur ulang sampai beres):**
  1. Jalankan scan top-process di **thread terpisah** — sampler cuma baca `TOP_CACHE`
     (tidak pernah menunggu scan). Ini yang paling tepat.
  2. atau naikkan `TOP_REFRESH_S` ke 30–60 dtk (scan lebih jarang, blokir lebih jarang).
  3. atau ganti sumber yang lebih murah (mis. `psutil.process_iter` dengan attrs minimal
     + cache nama).
- **Acceptance:** median interval ~1 dtk **dan** tidak ada jeda ≥3 dtk dalam 60 sampel
  berturut-turut saat jaringan sehat; jumlah band gap turun drastis.

### B2-2 [MINOR] Pesan "GAGAL bind" tidak tercetak saat stdout pipe
`server.py main()` blok `except OSError` — `os._exit(1)` melewati flush.
Tambah `flush=True` pada print sebelum `os._exit(1)`.

## FRONTEND — 1 Minor

### F2-1 [MINOR] Watchdog SSE di-skip saat `net.inflight` true
`dashboard.html:2346-2352 (sseStaleCheck)` — 1 dari 8 trial offline baru `terputus`
setelah 4.51 dtk (target ≤2 dtk). Watchdog di-skip selama `net.inflight` true.
Perbaiki: jangan blokir watchdog oleh `net.inflight` (hitung umur sampel terpisah dari
inflight) supaya batas atas deteksi = 1.8 dtk + timeout probe 1 dtk.

## DOKUMEN — 1 Minor

### D2-1 `docs/architecture.md:217` — kalimat "ui-spec §4.1 masih 1.5×POLL → Haru wajib
menyusulkan" sudah tidak berlaku (ui-spec sudah diperbarui ke median, baris 175-187).
Coret kalimat itu. (Bisa planner atau architect.)

## Setelah selesai
Lapor dengan bukti:
- B2-1: 60 sampel terakhir → median interval + jumlah jeda ≥3 dtk (sebelum vs sesudah).
- F2-1: ulang trial half-open, tulis 4 angka waktu deteksi.
- D2-1: sebut baris yang dihapus.
