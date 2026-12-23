# PLAN-UI — Ikon status, Tombol USB, Fullscreen, Panel lipat

Repo: `C:\Users\sevar\laptop-monitor` (bukan repo git)
SSOT: `docs/brief-revisi-ui.md` · Fase 2: `docs/architecture-ui.md` + `docs/ui-spec-ui.md` · Fase 4: `docs/bug-report-ui.md`
Dokumen ini tidak menambah requirement; kalau beda dengan brief, brief menang. **Revisi UI, bukan bangun ulang.**

---

## 1. Ringkasan + flow

| # | Fitur | Ringkas |
|---|---|---|
| 1 | Ikon status | `#connPill` jadi ikon 32px (Wi-Fi / USB) + dot status; teks pindah ke sr-only + `title`/`aria-label`. Warna ikon = state. |
| 2 | Koneksi USB | Tombol `#btnUsb` di header `#secConn` → `POST /api/usb/connect` → `adb reverse tcp:8765 tcp:8765` → redirect `http://127.0.0.1:8765/`. Aktif walau sedang Wi-Fi. |
| 3 | Fullscreen | `#btnFull` toggle di header (expand ↔ compress), sinkron `fullscreenchange`, tombol keluar = tombol yang sama saat fullscreen. |
| 4 | Panel lipat | 5 section bisa ditutup (`#secDetail`, `#secProc`, `#secConn`, `#secCores`, `#secPower`); 4 inti tetap terbuka; state di `localStorage`. |

```
1: state berubah → data-state (live|connecting|down|paused) + data-mode (wifi|usb) → CSS warna ikon+dot; title/aria-label update
2: tap #btnUsb → POST(token) → adb devices → adb reverse → ok? redirect 127.0.0.1:8765 : tampil error verbatim di #usbMsg
3: tap #btnFull → requestFullscreen() → fullscreenchange → ikon compress + aria-label "Keluar layar penuh"; tap lagi / Esc → exit
4: tap header section / chevron → aria-expanded flip → .foldbody [hidden] → localStorage lm-open-<id>
```

---

## 2. Kondisi repo (udah ada / belum ada)

| Item | Status |
|---|---|
| `dashboard.html` satu file, vanilla JS, tanpa CDN | ADA |
| Header: `#menuBtn`, `.avatar#avatar`, `.host`(`#hName`,`#hMeta`), `#connPill`(`#led`,`#hStat`,`#connDur`,`#connMode`→`#connKind`,`#connLat`), `#bellBtn` | ADA (dashboard.html:810-813) — **id jangan dihapus** |
| Section ber-id | `#secSum`, `#secMem`, `#secChart`, `#secConn`, `#secDetail`, `#secProc` |
| Section tanpa id | **CPU per core** (≈892), **Beban & daya** (≈901), Suhu RAM per slot (≈879) → perlu id baru `#secCores`, `#secPower` |
| `#secConn` | ADA, isi `#connBody` (`aria-busy`) dari `/api/links` |
| Endpoint | `/`, `/api/live`, `/api/history`, `/api/health`, `/api/links`, `/api/stream`, `POST /api/restart`, `POST /api/shutdown` — **jangan ubah bentuk respons** |
| Guard POST | `X-Control-Token` + `Content-Type: application/json` (2 lapis) — pakai ulang helper yang sudah ada |
| adb | `C:\Users\sevar\AppData\Local\Android\Sdk\platform-tools\adb.exe` v37.0.1 ADA di mesin ini |
| `POST /api/usb/connect`, `GET /api/usb/status`, tombol USB, fullscreen, panel lipat | **BELUM ADA** |
| Fitur lulus QA yang wajib utuh | sidebar drawer, lonceng+dismiss, donut, kartu RAM per slot, bar core, kurva halus+tooltip, Segarkan/Rapat/Jeda/Restart/Matikan, status koneksi+gap, SSE+polling |

---

## 3. Keputusan terkunci (FINAL fase 1)

| ID | Keputusan |
|---|---|
| D1 | `#connPill` = `<span class="stat" id="connPill" role="status" data-state data-mode>` isi: 2 SVG inline (wifi/usb, `stroke="currentColor"`, di-toggle CSS `[data-mode]`) + dot `#led` 6px. `#hStat`, `#connDur`, `#connMode`(dengan `#connKind`,`#connLat`) dibungkus `<span class="sr-only" aria-hidden="true">` — **bukan `display:none`, bukan atribut `hidden`**. Teks lengkap di `title` + `aria-label` pill. |
| D2 | Token state: `data-state="live|connecting|down|paused"`; warna ikon+dot via CSS var: `live`→`--b-optimal`, `connecting`→`--b-warm`, `down`→`--b-crit`, `paused`→`--fg-3`. Tidak ada hex hardcode. Warna bukan satu-satunya kanal: dot `connecting` tetap pulse, `down` ikon diberi coretan/slash, `paused` ikon diredupkan (`opacity .55`) — **ASUMSI** (a11y). |
| D3 | `data-mode="usb"` kalau `#connKind` = Kabel **atau** `location.hostname` ∈ {`127.0.0.1`,`localhost`,`[::1]`}; selain itu `wifi`. Satu fungsi setter yang sudah menulis `#connKind` juga menulis `data-mode` — jangan hitung dua kali. |
| D4 | `#btnUsb` (ikon plug + label "Koneksi USB") diletakkan di **baris header `#secConn`**, sibling chevron — jadi tetap terlihat walau body Alamat koneksi dilipat. `disabled` **hanya** saat localhost ("Mode USB aktif"); saat Wi-Fi tetap enabled. |
| D5 | Baris header section lipat: `<div class="shead">` berisi `<h2><button class="foldbtn" aria-expanded aria-controls="…">Judul</button></h2>` + `<span class="hint">` + (khusus `#secConn`) `#btnUsb`. Klik area `.shead` juga toggle, kecuali klik `#btnUsb` (`stopPropagation`). Tidak ada `<button>` bersarang. |
| D6 | Body lipat = `<div class="foldbody" id="<secId>Body" hidden>`; `hidden` di-set lewat JS, animasi opsional CSS. `#secChart` tidak pernah masuk daftar lipat. |
| D7 | Default: tertutup `#secDetail`, `#secProc`, `#secConn`; terbuka `#secCores`, `#secPower`. UIUX boleh membalik dengan alasan tertulis di `ui-spec-ui.md`; syarat D4 tetap berlaku. |
| D8 | `localStorage` key `lm-open-<sectionId>` nilai `"1"`/`"0"`; dibaca & diterapkan **sebelum render data pertama**; `try/catch` + fallback memori. |
| D9 | `#btnFull` ikon 32×32 di header (expand ↔ compress, `aria-label` "Layar penuh" / "Keluar layar penuh"); `hidden` kalau tidak ada `requestFullscreen`/`webkitRequestFullscreen`. Pakai prefixed fallback untuk iPad Safari. |
| D10 | Kontrak USB: HTTP **200** untuk semua hasil operasi (`ok:false` + `error` di body); **403** hanya untuk token/header salah (guard lama). `adb` dicari: env `LM_ADB_PATH` (kalau di-set) → path absolut Sdk → `shutil.which("adb")`. Timeout adb **6 dtk**, subprocess tanpa jendela konsol. |

---

## 4. Acceptance criteria (dari brief, harus bisa diuji)

| # | Kriteria | Bukti yang disertakan |
|---|---|---|
| AC1 | Header 390×844: pill tanpa teks panjang (lebar pill ≤ 40px, `textContent` visual kosong), ikon tampil, `#hName.scrollWidth <= #hName.clientWidth`, `document.documentElement.scrollWidth <= innerWidth` | hasil `getBoundingClientRect()` + screenshot |
| AC2 | Warna/indikator ikon berubah untuk 4 state | `getComputedStyle(icon).color` di 4 state (matikan server→`down`, nyalakan→`connecting`→`live`, tombol Jeda→`paused`) + screenshot tiap state |
| AC3 | Tombol **Koneksi USB** ada, bisa diklik saat mode Wi-Fi, pesan jelas saat HP tidak terdeteksi / belum diizinkan / adb tidak ada | screenshot + teks `#usbMsg` verbatim; cek `disabled=false` di host Wi-Fi |
| AC4 | `POST /api/usb/connect` JSON benar untuk: adb tidak ada, HP tidak ada, HP unauthorized, sukses | `curl` 4 kasus (stub adb via `LM_ADB_PATH` untuk unauthorized/offline/sukses; HP nyata tidak ada di mesin → `none`) |
| AC5 | Fullscreen masuk layar penuh dan ada tombol keluar; ikon sinkron saat keluar | `document.fullscreenElement` null→isi→null lewat klik nyata; `aria-label` flip; screenshot |
| AC6 | 5 section bisa dilipat; 4 section inti (Ringkasan, Komposisi memori, RAM per slot, Grafik) tanpa tombol lipat & tetap tampil | query DOM: 5 `button.foldbtn`, 0 di `#secSum`/`#secMem`/`#secChart`/RAM-slot; screenshot |
| AC7 | Pilihan lipat bertahan setelah refresh | set 5 kombinasi → reload → `aria-expanded` + `localStorage` sama |
| AC8 | Fitur lama masih jalan | checklist 8 item: sidebar, lonceng, donut, RAM slot, bar core, tooltip, 5 tombol, SSE+polling; console error = 0 |

Tambahan turunan (ASUMSI, wajib): toggle lipat **tidak** memanggil render chart (`chartMain`/`chartRam` tidak reset, error konsol 0), dan `#connBody` fetch `/api/links` tetap jalan saat dilipat (DOM build saja yang di-skip).

---

## 5. Edge cases

**Header / ikon (1–11)**
1. 390px tetap overflow → `#hMeta` yang mengalah (ellipsis) sebelum `#hName`; di 320px `#hName` boleh ellipsis tapi **tidak boleh** ada horizontal scroll halaman.
2. Latensi kosong/0/aneh (>2000 ms) → `title` tanpa "· N ms"; jangan tampil angka ngaco.
3. Update tiap tick: tulis `title`/`aria-label` hanya kalau string berubah (hindari screen reader di-announce tiap detik).
4. `#connDur` (mis. "terputus 120 dtk") tidak boleh melebarkan pill — sr-only.
5. Pill **bukan** tombol (tidak ada `onclick`), jangan menambah aksi tak sengaja.
6. Mode `usb` saat localhost: ikon kabel, state tetap ikut koneksi nyata (jangan hardcode hijau).
7. `data-state` awal sebelum sampel pertama = `connecting` (bukan `live`).
8. Jeda (`paused`) tidak boleh dilawan state machine reconnect lama — pill abu, teks sr "dijeda".
9. sr-only: jangan `display:none`/`hidden` (QA & logika baca `#hStat`); jangan pakai `visibility:hidden`.
10. SVG pakai `currentColor` + `aria-hidden="true"` (label ada di pill) — jangan dobel bacaan.
11. Kontras: warna state dipakai di ikon & dot; di tema terang/gelap tetap kebaca (pakai var, bukan hex).

**Koneksi USB (12–24)**
12. Klik dobel → flag `usbBusy` + `disabled` di klien; di server pakai `threading.Lock` (dua `adb reverse` bareng = output adb campur).
13. Sudah localhost → `disabled`, label "Mode USB aktif", `#usbMsg` kosong.
14. Server tidak menjawab (timeout fetch klien 8 dtk > adb 6 dtk) → `#usbMsg` "Server tidak menjawab (timeout)" — bukan "gagal" generik.
15. `error` dari server ditampilkan **apa adanya** (jangan dipetakan ulang di klien).
16. HTTP 403 (token hilang/kedaluwarsa) → pesan "Sesi kontrol ditolak (token)" — jangan redirect.
17. Sukses → `location.href = "http://127.0.0.1:8765/"`; jangan `window.open` (popup diblok di HP).
18. `adb devices` kosong → `state:"none"`, error "HP belum terdeteksi".
19. `unauthorized` → error "HP belum diizinkan (tekan Allow di HP)"; jangan retry otomatis.
20. `offline` → `state:"offline"`, error "HP offline — cabut lalu colok ulang kabel USB" (**ASUMSI**, brief tak memberi teks; state wajib ada).
21. Multi-device → pilih device pertama berstatus `device`; serial dikembalikan; kalau tidak ada `device` tapi ada `unauthorized` → state `unauthorized`.
22. `adb` pertama kali men-start daemon (~1–2 dtk) → timeout 6 dtk; kena timeout → error "adb tidak menjawab (timeout 6 dtk)", server tetap hidup (thread tidak menggantung).
23. `adb reverse` exit≠0 → error "adb reverse gagal: <baris pertama stderr>", `ok:false`, state dari `adb devices`.
24. Windows: `subprocess.run(..., capture_output=True, text=True, errors="replace", timeout=6, creationflags=CREATE_NO_WINDOW)`; `shutil.which` hanya cadangan; jangan hardcode path.
25. `GET /api/usb/status` **read-only**: `adb reverse --list` cari `tcp:8765 tcp:8765`; tidak boleh men-trigger `adb reverse`; adb tidak ada → `{ok:false, adb_found:false, reverse_active:false, error:"adb tidak ditemukan"}`.
26. POST dari HP via Wi-Fi = same-origin (server yang sama) → tidak perlu ubah CORS/guard; tetap wajib token.

**Fullscreen (27–32)**
27. `requestFullscreen()` reject (tanpa gesture / kebijakan browser) → `catch` diam, ikon tak berubah, console error 0.
28. `fullscreenchange` + `webkitfullscreenchange` → satu fungsi sync (`fullscreenElement` truthy → ikon compress + aria-label keluar).
29. iPhone Safari (tanpa API) → `#btnFull` `hidden`; jangan tampil pesan error.
30. Keluar via Esc / gesture back / tombol → ikon balik; jangan ada state ganda.
31. Tombol 32×32 fixed → `#hName.offsetLeft` sebelum vs sesudah tambah tombol **sama** (layout tidak bergeser).
32. `#btnFull` di header tidak boleh mendesak `#hName` di 390px (lihat AC1).

**Panel lipat (33–42)**
33. `localStorage` diblok (private mode) → `try/catch`, state di memori, tanpa error JS.
34. Nilai tersimpan korup/`"2"`/section tak dikenal → pakai default, jangan throw.
35. Saat body `hidden`, tick berikutnya **skip** rebuild DOM body; hanya `.hint` header yang update (≤1 Hz).
36. Saat dibuka lagi → render langsung dari snapshot terakhir (jangan tunggu tick).
37. Toggle tidak boleh memanggil render chart / reset canvas; error konsol 0 (uji juga saat `#secConn` sedang fetch).
38. Klik `.shead` vs `#btnUsb` → `stopPropagation`; keyboard: fokus ke `button.foldbtn`, Enter/Space native.
39. `aria-expanded` + `aria-controls` sinkron dengan `hidden` body di semua jalur (klik, keyboard, init, storage).
40. Default diterapkan saat init tanpa kedip (atribut `hidden` sudah ada di HTML statis untuk 3 section default tertutup).
41. `#secConn` dilipat saat request USB jalan → request lanjut; `#usbMsg` tetap terlihat (ada di header).
42. Section tanpa id (`#secCores`, `#secPower`) id-nya ditambah di HTML; jangan menambah id ke Suhu RAM per slot / `#secChart` (tidak perlu).

**Regresi (43–46)**
43. `#secChart` & tooltip tidak tersentuh; `#secSum`, `#secMem`, kartu RAM slot tetap selalu tampil.
44. `preview/`, `dashboard.v3-backup.html`, `logs/`, `config.json` tidak berubah.
45. Tidak ada CDN / dependensi / framework baru; jalan offline.
46. Semua perubahan jalan di Windows, venv `.venv\Scripts\python.exe`.

---

## 6. Task breakdown (urut + dependensi)

### Backend — `server.py`
| # | Isi | Depends |
|---|---|---|
| B1 | `find_adb()`: env `LM_ADB_PATH` → `C:\Users\sevar\AppData\Local\Android\Sdk\platform-tools\adb.exe` → `shutil.which("adb")`; `run_adb(args, timeout=6)` (tanpa jendela, tangkap `TimeoutExpired`/`OSError` → `(None, err)`) | — |
| B2 | `usb_state()`: parse `adb devices` → `(state, serial)` untuk `device`/`unauthorized`/`offline`/`none`; pilih device pertama | B1 |
| B3 | `POST /api/usb/connect`: guard token+JSON lama, `Lock`, `state` → kalau `device` jalankan `adb reverse tcp:8765 tcp:8765` → JSON `{ok, state, serial, adb_found, error}`; HTTP 200; error string persis brief §5 #18-23 | B2 |
| B4 | `GET /api/usb/status`: `adb reverse --list` → `{ok, adb_found, state, serial, reverse_active, error}`, read-only, tanpa lock tulis | B2 |
| B5 | Registrasi route di `do_POST`/`do_GET` tanpa mengubah handler lama; pastikan `/api/restart`/`/api/shutdown`/SSE tidak terpengaruh | B3,B4 |

### Frontend — `dashboard.html`
| # | Isi | Depends |
|---|---|---|
| F1 | Markup pill: SVG wifi/usb + dot `#led` + sr-only wrapper berisi `#hStat`,`#connDur`,`#connMode`(`#connKind`,`#connLat`); CSS `[data-state]` warna & `[data-mode]` ikon; pill ≤40px | — |
| F2 | Setter tunggal: tulis `data-state`, `data-mode`, `title`, `aria-label` (hanya kalau berubah) dari state koneksi yang sudah ada | F1 |
| F3 | Anggaran header 390px: `.host{flex:1;min-width:0}`, `#hMeta` ellipsis; ukur tanpa h-scroll | F1,F9 |
| F4 | `#btnFull` + modul fullscreen (webkit fallback, `fullscreenchange` sync, `hidden` kalau unsupported, catch reject) | — |
| F5 | `#btnUsb` di `.shead #secConn` + `connectUsb()` (token helper lama, AbortController 8 dtk, `usbBusy`, label loading, error verbatim ke `#usbMsg` role=status, redirect ok, disabled di localhost) | B3 |
| F6 | Id `#secCores`, `#secPower`; helper lipat: `foldbtn` di `<h2>`, `aria-expanded`/`aria-controls`, body `hidden`, klik `.shead` + `stopPropagation` untuk `#btnUsb` | D5,D6 |
| F7 | State lipat: `localStorage` `lm-open-<id>`, default D7, `try/catch`, diterapkan saat init sebelum render pertama (atribut `hidden` statis untuk default tertutup) | F6 |
| F8 | Guard render: body tertutup → skip rebuild, update `.hint` saja; buka → render dari snapshot terakhir; tidak memanggil render chart | F6,F7 |
| F9 | Regresi: pastikan sidebar/lonceng/donut/RAM slot/bar core/tooltip/5 tombol/SSE tidak berubah; `#connBody` tetap fetch saat dilipat | F1–F8 |

### QA — `docs/bug-report-ui.md`
| # | Isi | Depends |
|---|---|---|
| Q1 | Kontrak server via `curl`: 403 tanpa token, 415/400 body salah, `connect` untuk adb-tidak-ada (env `LM_ADB_PATH` + PATH kosong), HP-tidak-ada (nyata), `unauthorized`/`offline`/sukses (stub adb via `LM_ADB_PATH`), `status` read-only | B1–B5 |
| Q2 | Ukur browser 390×844 (dan 360): lebar pill, `#hName` tak terpotong, no h-scroll, warna 4 state, screenshot | F1–F3 |
| Q3 | Klik nyata: `#btnFull` masuk/keluar + sync ikon; `#btnUsb` saat Wi-Fi (loading, disabled, error, tidak dobel-klik); 5 fold + persist setelah reload + 4 section inti tanpa fold; console error 0; checklist 8 fitur lama | F4–F9 |
| Q4 | Daftar jujur yang belum teruji: redirect USB dengan HP nyata, fullscreen iPhone Safari | — |

---

## 7. Target files

**Boleh diedit:** `dashboard.html`, `server.py`.
**Dibuat (dokumen):** `docs/plan-ui.md` (ini), `docs/architecture-ui.md`, `docs/ui-spec-ui.md`, `docs/bug-report-ui.md`.
**Haram disentuh:** `docs/plan.md` + `docs/architecture.md` + `docs/ui-spec.md` + `docs/bug-report.md` (sprint koneksi, sudah tutup), `dashboard.v3-backup.html`, `preview/`, `logs/`, `config.json` (tidak ada key baru), `*.bat`, `stop.py`, `test_fps.py`, `.venv/`, `kabel-adb.ps1`.

---

## 8. Risiko & pertanyaan terbuka

1. **Teks error `offline`** tidak ada di brief → gw usul "HP offline — cabut lalu colok ulang kabel USB" (D/§5 #20). Kalau bos mau lain, sebut sebelum B3.
2. **`LM_ADB_PATH` env** (D10) ditambah supaya kasus adb-tidak-ada/unauthorized/sukses bisa diuji QA tanpa HP dan tanpa rename file sistem. 2 baris di `find_adb()`. Kalau bos tidak mau, QA hanya bisa uji `none` nyata dan sisanya "belum teruji".
3. **Default lipat** D7: UIUX boleh membalik dengan alasan tertulis; syarat `#btnUsb` selalu terjangkau tidak boleh dilanggar.
4. **Fullscreen di iPhone Safari** → tombol disembunyikan (brief mengizinkan sembunyi atau pesan; gw pilih sembunyi = paling hemat).
5. **320px** — `#hName` boleh ellipsis di bawah 360px; AC hanya mengunci 390px.
6. **Status `dijeda`**: pastikan setter lama memang menulis `#hStat` = "dijeda" saat Jeda; kalau tidak, F2 yang menambah pemetaannya (tanpa mengubah perilaku pause).
7. **Redirect ke `127.0.0.1:8765` kalau kabel dicabut** setelah reverse → browser connection refused; di luar kendali halaman. QA catat sebagai keterbatasan, bukan bug.

Dokumen beku; fase 2 mulai — @kai_architect (kontrak `POST /api/usb/connect` + `GET /api/usb/status`, §3 D10 & §5 #12-26) dan @haru_uiux (spesifikasi visual ikon status, `#btnUsb`, `#btnFull`, panel lipat §3 D1-D9). @kaze_frontend @kage_backend menunggu `architecture-ui.md` + `ui-spec-ui.md` sebelum Fase 3.
