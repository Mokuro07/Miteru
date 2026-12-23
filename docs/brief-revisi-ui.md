# BRIEF REVISI UI — Ikon status, Tombol USB, Fullscreen, Panel lipat

Proyek: **Monitor Suhu Laptop** — `C:\Users\sevar\laptop-monitor`
Status: aplikasi jalan & stabil (revisi koneksi sudah lulus QA 3 ronde). Ini **revisi UI**, bukan bangun ulang.

## 0. Kondisi sekarang (fakta dari kode, jangan diasumsikan lain)

| Hal | Kenyataan |
|---|---|
| Frontend | `dashboard.html` satu file, vanilla JS, ~126 KB, tanpa CDN |
| Backend | `server.py` — `ThreadingHTTPServer`, `protocol_version = HTTP/1.1` |
| Header | `<header><div class="hrow">` berisi: `#menuBtn`, `.avatar#avatar` ("PC"), `.host` (`Halo, ` + `#hName` + `#hMeta`), `.stat#connPill`, `#bellBtn` |
| Pill status | `#connPill` = `<span class="led" id="led">` + `<span id="hStat">live</span>` + `#connDur` + `<span class="sep">·</span>` + `<span id="connMode"><span id="connKind">Wi-Fi</span> <span id="connLat">8 ms</span></span>` |
| Endpoint ada | `GET /`, `/api/live`, `/api/history`, `/api/health`, `/api/links`, `/api/stream` (SSE), `POST /api/restart`, `POST /api/shutdown` |
| Kontrol POST | wajib header `X-Control-Token` + `Content-Type: application/json` (dua lapis CSRF) |
| adb | ada di `C:\Users\sevar\AppData\Local\Android\Sdk\platform-tools\adb.exe` (v37.0.1) |
| Section | `#secSum` Ringkasan suhu, `#secMem` Komposisi memori, **Suhu RAM per slot**, **CPU per core**, **Beban & daya**, `#secChart` Grafik, `#secConn` Alamat koneksi, `#secDetail` Detail perangkat, `#secProc` Proses terberat |

Catatan: `#hStat` / `#connMode` / `#connKind` / `#connLat` dipakai logika internal + QA.
**Jangan hapus id-nya** — kalau mau disembunyikan secara visual, pakai sr-only, bukan `display:none`.

---

## 1. Ikon status live/Wi-Fi — ganti teks jadi ikon ringkas

**Masalah:** pill `● live · Wi-Fi 8 ms` makan lebar di header 390px dan mendesak area profil
(avatar + nama). Teksnya panjang dan nggak perlu dibaca tiap saat.

**Yang diminta:**
- Ganti teks pill jadi **ikon/logo ringkas saja** — tanpa teks panjang.
  Ikon mengikuti mode: **Wi-Fi** kalau lewat Wi-Fi, **USB/kabel** kalau lewat kabel/localhost.
- Status tetap kelihatan dari **indikator kecil / warna pada ikon**:
  - `live` → hijau (`--b-optimal`)
  - `menyambung…` → kuning (`--b-warm`)
  - `terputus` → merah (`--b-crit`)
  - `dijeda` → abu (`--fg-3`)
- Latensi (`8 ms`) dan teks status lengkap **boleh hilang dari tampilan** — taruh di
  `title` / `aria-label` supaya masih bisa dibaca (hover di desktop, aksesibilitas).
- Harus tetap muat di 390px tanpa mendesak `#hName` (nama profil) — ini tujuan utamanya.
- `#hStat`, `#connMode`, `#connKind`, `#connLat`, `#connDur` **tetap ada di DOM** (boleh sr-only)
  supaya logika status & QA nggak pecah.

## 2. Tombol Koneksi USB — bisa dipencet dari HP, aktif walau sedang Wi-Fi

**Yang diminta:** tombol interaktif di UI (bukan cuma teks alamat) yang memindahkan sesi ke **mode USB**.
Tombol **harus tetap aktif & bisa diklik meskipun sekarang terhubung lewat Wi-Fi** — user mau gampang pindah.

**Backend (`server.py`) — endpoint baru:**
- `POST /api/usb/connect` — token + JSON seperti `/api/restart`.
  Langkah: cari adb → cek ada device (`adb devices`) → `adb reverse tcp:8765 tcp:8765` →
  balas JSON `{ok, state, serial, adb_found, error}`.
  - `state`: `device` | `unauthorized` | `offline` | `none`
  - `error` jelas per kasus: "HP belum terdeteksi", "HP belum diizinkan (tekan Allow di HP)",
    "adb tidak ditemukan", "adb reverse gagal: <pesan>"
  - **Jangan** bikin server menggantung: beri timeout ke pemanggilan adb (mis. 6 dtk).
- `GET /api/usb/status` — opsional tapi berguna: apakah reverse sedang aktif (cek `adb reverse --list`).
- Path adb: cari di `C:\Users\sevar\AppData\Local\Android\Sdk\platform-tools\adb.exe`,
  lalu `shutil.which("adb")` sebagai cadangan. Jangan hardcode mati.

**Frontend (`dashboard.html`):**
- Tombol **"Koneksi USB"** (ikon + label) di area yang mudah dijangkau — usulkan: di dalam
  `#secConn` sebagai tombol utama, dan/atau ikon di header. Boleh dua-duanya, tapi jangan dobel fungsi.
- Klik → `POST /api/usb/connect` → kalau `ok: true` → arahkan halaman ke
  `http://127.0.0.1:8765/` (alamat hasil adb reverse). Kalau gagal → tampilkan pesan
  dari `error` apa adanya (jangan "gagal" generik).
- Tombol **disabled/hidden hanya** saat tidak relevan (mis. sudah di localhost = sudah mode USB),
  **bukan** saat sedang Wi-Fi.
- Saat request jalan: state loading (teks/ikon berubah, jangan bisa diklik dua kali).
- Tetap jalan tanpa JS framework, tanpa CDN.

## 3. Tombol Fullscreen

**Yang diminta:** tombol untuk masuk mode layar penuh supaya address bar + navigation bar Chrome
hilang, dan **tetap ada cara keluar**.

- Pakai Fullscreen API: `document.documentElement.requestFullscreen()` / `document.exitFullscreen()`.
- Tombol toggle (ikon expand ↔ compress) di header atau sidebar; **harus ada juga tombol keluar
  yang jelas saat sudah fullscreen** (jangan mengandalkan Esc saja — di HP nggak ada Esc).
- Sinkron dengan event `fullscreenchange` (kalau keluar lewat gesture/back, ikon ikut balik).
- Kalau browser tidak mendukung (`!document.fullscreenEnabled`) → sembunyikan tombol atau
  tampilkan pesan singkat. **iOS Safari tidak mendukung Fullscreen API** — tangani jangan sampai error.
- Jangan mengganggu layout: elemen lain tidak boleh bergeser saat tombol ditambah.

## 4. Panel lipat (buka-tutup) — dikerjakan SETELAH poin 1–3

**Yang diminta:** bar/panel yang bisa dibuka-tutup pada **5 bagian** ini:
1. **Detail perangkat** (`#secDetail`)
2. **Proses terberat** (`#secProc`)
3. **Alamat koneksi** (`#secConn`)
4. **Beban & daya** (section setelah CPU per core)
5. **CPU per core** (section setelah Suhu RAM per slot)

**Yang TIDAK boleh dilipat (metrik inti, tetap tampil normal):**
`#secSum` (Ringkasan suhu), `#secMem` (Komposisi memori), **Suhu RAM per slot**, `#secChart` (Grafik).

**Perilaku:**
- Header section tetap terlihat (judul + ringkasan singkat, mis. "12 core · maks 62°").
  Klik header (atau tombol chevron) → isi section buka/tutup.
- Pilihan diingat: `localStorage` (mis. key `lm-open-<id>`), jadi nggak reset tiap refresh.
- Default: usulkan **tertutup** untuk 3 yang paling berat (Detail perangkat, Proses terberat,
  Alamat koneksi) dan **terbuka** untuk Beban & daya + CPU per core — silakan UIUX putuskan
  dengan alasan, tapi tulis di laporan.
- Harus tetap bisa diakses keyboard + punya `aria-expanded` (aksesibilitas).
- **Jangan** menyembunyikan section lewat `display:none` kalau itu memutus render grafik/kanvas —
  cek: `#secChart` tidak ikut dilipat, tapi pastikan toggle tidak memicu error JS.
- Saat ditutup, jangan memanggil ulang render berat tiap tick (hemat baterai).

---

## Batasan kerja

- **Jangan rusak yang sudah lulus QA**: sidebar drawer, lonceng + dismiss, donut, kartu RAM per slot,
  bar core, grafik kurva halus + hover/touch tooltip, tombol Segarkan/Rapat/Jeda/Restart/Matikan,
  status koneksi (live/menyambung/terputus + gap jujur), SSE + fallback polling.
- Tanpa dependensi baru, tanpa CDN, harus jalan offline.
- Semua perubahan jalan di Windows; venv `.venv\Scripts\python.exe`.
- Jangan ubah `config.json` default kecuali menambah key baru.

## Alur & deliverable

| Fase | Agent | Output |
|---|---|---|
| 1 | planner | `docs/plan-ui.md` — spec 4 poin, AC, edge case, task breakdown, file target |
| 2 | architect + uiux (paralel) | `docs/architecture-ui.md` (kontrak `POST /api/usb/connect`, `GET /api/usb/status`) + `docs/ui-spec-ui.md` (ikon status, tombol USB, fullscreen, panel lipat) |
| 3 | backend + frontend (paralel) | implementasi `server.py` + `dashboard.html` |
| 4 | QA | `docs/bug-report-ui.md` |

### Acceptance criteria (harus bisa diuji)
1. Header 390px: **tidak ada teks panjang** "(live wifi)"; yang tampil ikon; `#hName` tidak terpotong.
2. Warna/indikator ikon berubah sesuai state: live / menyambung / terputus / dijeda.
3. Tombol **Koneksi USB** ada di UI, **bisa diklik saat mode Wi-Fi**, dan memberi pesan jelas kalau
   HP tidak terdeteksi / belum diizinkan.
4. `POST /api/usb/connect` mengembalikan JSON yang benar untuk: adb tidak ada, HP tidak ada,
   HP unauthorized, dan sukses (kalau ada HP).
5. Tombol fullscreen masuk layar penuh dan **ada tombol untuk keluar**; ikon sinkron saat keluar.
6. 5 section bisa dilipat; 4 section inti (Ringkasan, Komposisi memori, RAM per slot, Grafik)
   **tidak** ikut dilipat dan tetap tampil normal.
7. Pilihan lipat diingat setelah refresh.
8. Semua fitur lama masih jalan (sidebar, lonceng, donut, RAM slot, bar core, tooltip, 5 tombol).

### Catatan verifikasi
- Bukti harus berupa angka/output nyata, bukan "sudah dites".
- Yang tidak bisa diuji di mesin ini (mis. HP benar-benar tersambung untuk `adb reverse`) —
  **tulis jujur**, jangan diklaim lulus.
