# PLAN-TEMA-BARU — 20 tema + latar karakter 3D dari referensi baru

Project: `C:\Ouput Shiro\Monitoring\Project` (git repo) · Target: `dashboard.html`
SSOT: `docs/brief-tema-baru.md` · Referensi (read-only): `C:\Ouput Shiro\Monitoring\Design\monitoring-yandere.html` (688 baris, 546 KB, 3 `<script>`) + `tema.js` (286 baris, 45.552 B)
Fase 2: `docs/architecture-tema-baru.md` + `docs/ui-spec-tema-baru.md` · Fase 4: `docs/bug-report-tema-baru.md`
Dokumen ini tidak menambah requirement; kalau beda dengan brief, brief menang. **Tambah 2 blok script, jangan ubah yang lama.**

---

## 1. Ringkasan + flow

Referensi baru = script kita sekarang (render + CSS yandere) **+ 2 blok `<script>` baru**:
- **script 2** (`monitoring-yandere.html:338-398`, **328.062 B**) — latar karakter 3D `#bgk` (kanvas + gambar karakter, kepala/tangan gerak, `#whisper` ikut animasi, CSS `[data-theme=yandere] #bgk{display:block}` + `#hero img{visibility:hidden}`, `prefers-reduced-motion`). **IIFE**, 0 referensi ke `data`/`hist`/`render`.
- **script 3** (`:399-686`, **45.552 B** — sudah dicek `cmp` **identik byte-per-byte** dengan `tema.js`) — 20 tema: `window.TEMA`, `window.FX`, inject `<style> :root[data-theme=…]`, `#tema` di `#nav` (tombol `#tema-buka` + grid 20 tombol), dekorasi kanvas kartu (`G`/`S`), `#profil` di `#nav`, `#cores` liquid canvas, jam animasi bar (`--jam`). **IIFE**.

```
load: script app (theme(localStorage.tema||'yandere'); boot()) → script bgk → script tema
      tema.js: baca #nav/#mode/#av/h1 → append #tema, prepend #profil, inject CSS 20 tema
pilih tema (#tema) → pakai(id) → typeof theme==='function' → theme(id) [punya kita] → render(data)
      → MutationObserver data-theme → tandai() (label, aria-pressed, glyph #mode '♡'/'♥')
hati #mode → pakai(yandere ? (temaTerakhir||'normal') : 'yandere')   ← onclick DITIMPA tema.js
render(data) kita tetap menggambar #temps/#ram/#cores/#power/#procs/#info/#legend/#chart/#conn
      → MutationObserver tema.js (`#temps,#ram,#power,#cores`) → atur() bar, --jam; canvas liquid baca #cores i tiap frame
```

---

## 2. Kondisi repo (udah ada / belum ada) — semua diverifikasi Hime

| Item | Status |
|---|---|
| `dashboard.html` Project | ADA 260.527 B (Dec 23 18:53), 1 `<script>` app, `function theme(t)` **top-level** (baris 187), `let data = emptyData()` (215), `#mode.onclick` (193), `theme(t); boot();` (799) |
| Markup yang disentuh tema.js | `#av` (140), `h1` = `<h1>Dokuganryu<small>Intel Core i5-13450HX</small></h1>` (141), `#mode` (143), `#nav` kosong (146), `#hero` + `#whisper` (137,148), `#temps` (152), `#ram` (158), `#cores` (161), `#power` (164) — **semua ada** |
| `render()` kita | `#temps.innerHTML = …` (315), `#cores.innerHTML = <div>NN°<i><b style="height:..%"></b></i>P1</div>` (334-336) — bentuk sama dengan yang dibaca tema.js (`#cores i`, `#cores i b`, `.bar`) |
| `onLive` | cuma set `h1 small` textContent (regex buang `13th Gen`/`(R)/(TM)`); **tidak** sentuh `h1.firstChild`, **tidak** `nav.innerHTML` |
| `#bgk`, `#tema`, `TEMA`, `FX`, `#profil` | **BELUM ADA** di dashboard |
| Server / config | `server.py`, `config.json` — **tidak perlu diubah** |
| Git | repo aktif; commit terakhir `660264c`; `docs/brief-tema-baru.md` masih untracked |
| Referensi | script3 == `tema.js` (cmp identik); `T` 20 tema (`normal,simple,glass,cyber,neo,terminal,synth,brutal,sakura,ocean,galaxy,aurora,lava,winter,autumn,forest,storm,desert,pixel,steam`), `S` 20 generator (1:1, tidak ada yang hilang) |
| **Pelanggaran AC6 di referensi** | `tema.js:115` inject `<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@700&family=Quicksand:wght@500;700&display=swap">`; CSS tema pakai Orbitron (3×) & Quicksand (2×) → **request keluar** — lihat D2 (BLOCKER) |

---

## 3. Keputusan terkunci (FINAL fase 1)

| ID | Keputusan |
|---|---|
| D1 | Salin `<script>` ke-2 (328.062 B) + ke-3 (45.552 B) **verbatim** ke `dashboard.html` setelah script app, urutan app → bgk → tema (sama dengan referensi). Suntingan yang diizinkan: baris link font (D2) + **3 baris bugfix ronde tema** (brief-fix-tema-lipat-knob: `cv.style.display` saat `#cores` tersembunyi, observer `jam` semua target + `now()` fallback, snap `--batas` saat data pertama). |
| D2 | **RESOLVED — EMBED (keputusan bos, brief §"KEPUTUSAN BOS").** 3 `@font-face` tambahan dari `fonts/fonts-embed.css` (Orbitron 700, Quicksand 500, Quicksand 700) → total **5**; family name wajib persis `Orbitron`/`Quicksand`; baris 115 `tema.js` (link googleapis) dibuang; `fonts/gf.css` jangan dipakai; opsi (b) batal. Gate QA: `@font-face` = 5, `fonts.googleapis\|fonts.gstatic` = 0, `document.fonts.check('700 16px Orbitron')` / `('500 16px Quicksand')` = true **diukur setelah pindah ke tema cyber/sakura** (di yandere = false karena `font-display:swap` lazy-load). Verified Hime: file 718.511 B, `@font-face` 5, `<link>` 0, `<script>` 3, `^function theme(` 1, `h1.textContent\|h1.innerHTML` 0, `nav.innerHTML` 0, `rnd(` 0. |
| D3 | Script app **jangan** dibungkus IIFE — tema.js `pakai()` panggil `theme(id)` hanya kalau `typeof theme === 'function'` (global). `function theme(t)` wajib tetap top-level. Gate: `grep -c "^function theme("` = 1 + di browser `typeof theme` = `"function"`. |
| D4 | `#mode.onclick` **akan ditimpa** tema.js:128 → perilaku jadi yandere ↔ `temaTerakhir` (default `normal`), bukan selalu normal. Itu perilaku referensi; **jangan "diperbaiki"**. Glyph `#mode`: `theme()` kita set `☾`, lalu `tandai()` (MutationObserver) set `♡`/`♥` → final dari referensi. Baris `theme()` kita jangan dihapus. |
| D5 | `#nav` final: `#profil` (prepend) → 5 tombol nav kita → `#tema-buka` → `#tema` (append). Tidak boleh ada kode app yang reset `#nav.innerHTML` / `nav.append` setelah init. Gate: `grep -c "nav.innerHTML"` = 0. |
| D6 | `render(data)` kita tetap pemilik isi `#temps,#ram,#power,#cores,#procs,#info,#legend,#chart,#conn`; tema.js hanya baca/tulis atribut/style (`--jam`, `--m`, `--b`, `#cores i{height:74px!important}`, `#cores i b{opacity:0!important}`). Markup core `<i><b>` jangan diubah; wrapper `#temps` dkk jangan diganti node-nya (harus `innerHTML`). |
| D7 | `#profil` menulis `h1.firstChild.textContent` (nama) dan `#av.src`. `h1` kita = `Dokuganryu<small>…</small>` → firstChild text node ✓. Gate: `grep -c "h1.textContent\|h1.innerHTML"` = 0; `onLive` hanya `h1 small`. localStorage `profil-foto` (dataURL 192×192 jpeg), `profil-nama`. |
| D8 | `#bgk` (script 2) self-contained: IIFE, base64 di dalam, CSS sendiri, `#hero img` disembunyikan hanya di `[data-theme=yandere]`. Tidak membaca `data`/`hist`/`render` (dicek: 0 hit) → tidak bentrok. Butuh `#hero`, `#whisper` (ada). |
| D9 | Tidak ada data dummy: `tema.js` 0 `rnd(`; `Math.random`/`R()` hanya ornamen (`splat`, `S` generator, `daun`). Gate `rnd(` = 0 di `dashboard.html`. |
| D10 | Perf: file naik 260.527 B → **≈718,6 KB** dengan font (a) (260.527 + 328.062 + 45.552 + 84.437) / **≈634 KB** tanpa font (b); tambah 2 rAF loop (bgk + dekorasi tema), 1 `setInterval` 160 ms (mini preview, hanya saat `#nav.open #tema.buka` + `!document.hidden`), 2 MutationObserver, 3 canvas. `prefers-reduced-motion` dimatikan di kedua script (CSS + `calm`/`diam`). Jangan tambah loop/efek baru. |
| D11 | CSS tema diinject tema.js (`:root[data-theme=<id>]`) → menang atas `:root` kita; `[data-theme=yandere]` dari script app tetap. Di non-yandere: `#bgk` `display:none`, `#hero img` tampil, kanvas "pemandangan" tema (`S[id]`) yang aktif; `S` tidak punya entri `yandere` → di yandere dekorasi tema skip. |
| D12 | Urutan init aman: tema.js `atur()` jalan saat `#temps`/`#ram` masih kosong → `batas` kosong; MutationObserver `jam` memanggil `atur(w)` saat `render()` pertama mengganti `innerHTML` → bar dapat `--jam`. QA cek bar beranimasi setelah data masuk. |
| D13 | `server.py`, `config.json`, endpoint: **tidak diubah**. Tidak ada endpoint baru. |
| D14 | Backup `dashboard.v5-pre-tema.html` sebelum edit. **Jangan commit** — bos yang commit (pisah docs vs dashboard seperti sprint lalu). |
| D15 | **Kontras 5 tema = batas referensi, bukan bug.** Ukur Haru: 106/120 pasangan lolos 4.5:1; gagal di `neo` (mute 3.86, acc 3.63, on/acc 4.47), `brutal` (acc 2.80/3.10), `sakura` (mute 4.30, acc 3.36/3.61, on/acc 3.71), `winter` (acc 3.21/3.86, on/acc 4.14), `desert` (acc 3.76) — elemen kena: `h2:before`, `.primary`, `#conn[data-state]`, `.mute`. **Jangan perbaiki palet** (referensi = sumber kebenaran); QA catat sebagai known limit di `bug-report-tema-baru.md`. |
| D16 | **Target sentuh `#tema`/`#profil`/`#tema-buka` ≈30–34px (<44px) = bawaan referensi**, bukan bug; jangan ubah ukuran. QA catat sebagai known limit. |
| D17 | **S14 (aria-label `#mode`) tidak perlu diubah** — markup sudah `<button id="mode" aria-label="Ganti tema">` (baris 143, verified Hime); `theme()` cuma ganti `textContent` + `title`, tema.js cuma ganti `textContent` → `aria-label` tidak hilang. QA cukup cek atribut masih ada setelah ganti tema (gate Q3). |

---

## 4. Acceptance criteria (brief §AC, harus bisa diuji)

| # | Kriteria | Bukti |
|---|---|---|
| AC1 | Yandere (default) sama persis referensi: `#bgk` tampil, `#hero img` tersembunyi, latar 3D gerak, bisikan beranimasi | screenshot 390×844 atas+bawah vs referensi; `getComputedStyle(#bgk).display` = `block`; `getComputedStyle(#hero img).visibility` = `hidden`; 2 screenshot beda waktu → pixel beda (bergerak) |
| AC2 | ☰ menampilkan `#tema` 20 tema; klik → `data-theme` berubah, warna ikut, `#bgk` hilang di non-yandere, dekorasi kanvas tergambar | `document.querySelectorAll('#tema button').length` = **20**; setelah klik: `document.documentElement.dataset.theme`, `#bgk` display `none`, `canvas` dekorasi `toDataURL().length > 1000`; screenshot normal/cyber/sakura |
| AC3 | Tombol hati `#mode` tukar yandere ↔ normal, tersimpan di `localStorage.tema` | klik `#mode` 2× → `data-theme` `yandere`→`normal`→`yandere` (atau `temaTerakhir`); `localStorage.tema` sama; reload → tema tetap |
| AC4 | Data nyata: suhu, RAM, core, daya, proses, detail, grafik 60 menit, koneksi terisi dari server, 0 error konsol | `#temps .card` = 5 (CPU/GPU/SSD/FPS + 1), `#cores > div` = 10, `#power .card` = 6, `#ram .card` = 2, `#procs .row` ≥ 1, `#chart polyline` ≥ 3, `#conn` = `Aktif`; console error 0 |
| AC5 | Fungsi lama: Segarkan, Jeda, Restart, Matikan (dialog), lipat 5 section, kartu Koneksi → USB, fullscreen, nav 5 tautan | checklist klik nyata + 3 request Segarkan + 0 saat paused; 5 `h2[role=button]`; `#connCard` POST; `document.fullscreenElement`; 5 nav + `#tema-buka` |
| AC6 | 0 request keluar, `@font-face` tetap (2 → 5 kalau D2(a)) | Network tab: 0 request ke domain luar; `grep -cE "fonts.googleapis\|fonts.gstatic" dashboard.html` = **0**; `grep -c "@font-face"` = 5 (D2a) / 2 (D2b) |

Tambahan turunan (ASUMSI, wajib): `#profil` muncul di atas menu (foto/nama/`sub` dari `h1 small`), `#cores` liquid menggantikan bar (CSS `b{opacity:0}`), pilih tema saat `data` belum ada tidak throw, `prefers-reduced-motion` mematikan animasi bgk+tema.

---

## 5. Edge cases

**Font & tema (1–12)**
1. D2(a): 3 `@font-face` baru (Orbitron 700, Quicksand 500, Quicksand 700) base64 woff2 latin; unduhan gagal → BLOCKER, jangan fallback CDN. D2(b): hapus baris 115 tema.js; `font-family` di CSS tema biarkan (jatuh ke system-ui).
2. `localStorage.tema` = id tema (mis. `cyber`) → reload: `theme('cyber')` dipanggil app → judul h2 jadi `data-n`, tema CSS aktif, `tandai()` nandai `aria-pressed`. `temaTerakhir` = `cyber` → tombol hati: yandere → `cyber` (bukan `normal`).
3. `localStorage.tema` = id tak dikenal (mis. `foo`) → `T['foo']` undefined → label `#tema-buka` = "Yandere", CSS `:root[data-theme=foo]` tidak ada → var `:root` (normal). Tidak error.
4. Pilih tema sebelum snapshot pertama → `theme()` → `render(emptyData())` → tidak throw (sudah dijamin sprint lalu); h2 judul tetap diganti.
5. `theme()` kita set `#mode.textContent='☾'`, `tandai()` set `♡`/`♥` — final `tandai()` (microtask). Jangan lapor sebagai bug.
6. Klik tema cepat 2× → `theme()` 2×, `render` 2×; aman, tidak dobel listener.
7. Klik di dalam `#tema` → `stopPropagation` (nav tidak tertutup); klik `#tema-buka` toggle `aria-expanded` + class `buka`; label ikut.
8. Nav terbuka → `mini` interval 160 ms gambar 20 preview kanvas; nav tutup / `document.hidden` → skip. Cek 0 error, 20 kanvas terisi.
9. `S[id]` semua ada (20/20) → tidak ada `undefined is not a function` saat nav dibuka.
10. `#tema` tombol tema `yandere` tidak ada di grid (20 tema non-yandere; yandere lewat `#mode`) — sesuai referensi.
11. `prefers-reduced-motion: reduce` → `jalan()`/`mini`/dekorasi diam; CSS animasi mati; tidak error.
12. Tema non-yandere: `#bgk` `display:none`, kanvas pemandangan tema (`z-index:-1`) aktif; balik yandere → `#bgk` block, pemandangan skip (`S.yandere` undefined). Cek dua canvas tidak tumpuk.

**Profil (`#profil`) (13–17)**
13. `sub` = `h1 small` saat load (CPU name); kalau `onLive` mengubah `h1 small` setelahnya, `sub` tidak ikut (statis) — sama dengan referensi, catat minor.
14. "Ubah nama" → `h1.firstChild.textContent` + `nm`; `onLive` hanya `h1 small` → nama tidak ketimpa. Gate `h1.textContent`/`h1.innerHTML` = 0.
15. "Ganti foto" → canvas 192×192 jpeg → dataURL ~15-30 KB → `localStorage['profil-foto']`; quota error → `try/catch`, foto tetap tampil sesi itu; reload → foto dari storage; hapus key → avatar referensi.
16. File bukan gambar / batal pilih → `file.files[0]` undefined → `return` (aman).
17. `h1.firstChild` null kalau markup h1 diubah → gate: h1 harus `<h1>Teks<small>…</small></h1>`.

**Interaksi dengan render kita (18–24)**
18. `render()` ganti `#temps/#ram/#power/#cores` `innerHTML` → MutationObserver `jam` → `atur(w)`; bar dapat `--jam`; cek animasi bar jalan setelah data masuk (bukan cuma di referensi).
19. `#cores` kosong/null → `<div>—</div>` tanpa `<i>` → loop liquid guard `if(!wadah)return`; tidak error.
20. `#cores i b` disembunyikan CSS `!important` dan `i` jadi 74px → cek `#cores` tinggi tidak meluber di 390px.
21. Tema dekorasi menggambar di kartu `.card` dengan pseudo `--b`/`--m` (splat referensi) — `render()` tidak boleh menimpa style inline kartu; `render` kita bikin kartu baru tiap tick → tema.js `st` (style global) tetap berlaku; cek tidak ada `style=` di kartu dari render kita yang menimpa `--b`.
22. `#temps`/`#ram` di `atur()` butuh `.bar` → `firstElementChild` = `<b style="width:..%">`; jangan ganti struktur bar.
23. `#profil` `prepend` ke `#nav` → 5 tombol nav kita tetap ada setelahnya; urutan nav links + `#tema-buka` dicek.
24. `document.onclick` kita (`#nav` close) tetap jalan; `#tema`/`#profil` stopPropagation.

**Fungsi lama & regresi (25–31)**
25. SSE/polling/reconnect, `buildHist` 60 bucket, lipat 5 h2, Segarkan/Jeda/Restart/Matikan, `#connCard` USB, fullscreen, nav 5 link, `localStorage lm-open-*` — tidak tersentuh tema.js (0 referensi `#chart`,`hist`,`render`,`#dlg`,`#conn`,`#pause`,`#refresh`,`#full`) → QA ulang semua.
26. `theme()` panggil `render(data)` → pastikan `data` selalu objek valid (emptyData) saat init.
27. `#say`/`#since`/`visibilitychange` tidak diubah.
28. Tidak ada `rnd(`; `Math.random` hanya ornamen (daftar baris di laporan QA).
29. Tidak ada CDN/`<link>` eksternal; `@font-face` sesuai D2; ukuran file ≈634 KB (catat).
30. 0 error konsol di semua tema (iterasi 20 tema + buka/tutup nav + reduced-motion).
31. `server.py`, `config.json`, backup lama, `preview/`, `logs/` tidak berubah.

---

## 6. Task breakdown (urut + dependensi)

### Frontend — `dashboard.html`
| # | Isi | Depends |
|---|---|---|
| F0 | Backup `dashboard.html` → `dashboard.v5-pre-tema.html` — **DONE (Kaze, verified Hime: 260.527 B, `cmp` identik dengan dashboard sebelum diedit)** | — |
| F1 | **D2 EMBED** — `fonts/fonts-embed.css` (3 `@font-face` base64) ditempel di `<style>` head; baris link googleapis di tema.js dibuang — **DONE (Kaze, verified Hime: file 718.511 B, `@font-face` 5, `<link>` 0)** | — |
| F2 | Sisipkan `<script>` bgk (referensi baris 338-398, 328.062 B) verbatim setelah script app | F0 |
| F3 | Sisipkan `<script>` tema (= `tema.js`, 45.552 B) verbatim setelah bgk; hapus/ganti baris 115 sesuai F1 | F1,F2 |
| F4 | Cek `function theme` tetap top-level; biarkan `#mode.onclick` ditimpa tema.js; jangan bungkus script app | — |
| F5 | Pastikan tidak ada reset `#nav` setelah init; `#profil` prepend, `#tema` append (otomatis dari tema.js) | F3 |
| F6 | Pastikan `h1` tidak pernah di-`innerHTML`; `onLive` hanya `h1 small`; `#cores` tetap `<i><b>`; `#temps/#ram/#power/#cores` via `innerHTML` | — |
| F7 | Verifikasi 0 `rnd(`/data dummy, 0 referensi tema.js ke `data`/`hist`/`render`; tidak tambah loop | F3 |
| F8 | Cek reduced-motion + `document.hidden` + perf (parse time, frame time emulasi) di 390; catat angka | F3 |
| F9 | Uji manual 20 tema + nav + profil + reload; perbaiki hanya kalau ada error nyata (bukan ubah desain) | F3-F8 |

### QA — `docs/bug-report-tema-baru.md`
| # | Isi | Depends |
|---|---|---|
| Q1 | Gate grep: `<script>` = 3; `@font-face` = 5 (a) / 2 (b); `fonts.googleapis\|fonts.gstatic` = 0; `rnd(` = 0; `data-ask` = 2; `^function theme(` = 1; `h1.textContent\|h1.innerHTML` = 0; `nav.innerHTML` = 0; ukuran file; `#tema`/`#bgk` ada | F1–F7 |
| Q2 | Screenshot 390×844: yandere atas+bawah, normal, cyber, sakura, menu ☰ + `#tema` terbuka; bandingkan dengan referensi (struktur/warna/ornamen) | F2–F9 |
| Q3 | Tema: 20 tombol `#tema`; klik → `data-theme`; `#bgk` display; kanvas dekorasi `toDataURL` panjang > 1000; `localStorage.tema`; `#mode` yandere ↔ `temaTerakhir`; `#mode` `aria-label` masih ada setelah ganti tema (D17); reload; id tema tak dikenal; reduced-motion | F3–F9 |
| Q4 | Regresi: SSE/poll, grafik 60 bucket, lipat 5, 4 tombol (3 request Segarkan, 0 paused), `#connCard` USB, fullscreen, nav 5 link, profil (ganti nama/foto + reload), 0 error konsol, 0 request luar. Catat known limit (bukan bug): kontras 5 tema (D15), target sentuh 30–34px (D16) | F3–F9 |
| Q5 | Belum teruji (jujur): HP nyata (perf 2 rAF + 3 canvas, upload foto, deviceorientation), bandingkan visual piksel-per-piksel, perilaku iOS Safari | — |

---

## 7. Target files

**Boleh diedit:** `dashboard.html`.
**Dibuat:** `dashboard.v5-pre-tema.html` (backup F0), `docs/plan-tema-baru.md` (ini), `docs/architecture-tema-baru.md`, `docs/ui-spec-tema-baru.md`, `docs/bug-report-tema-baru.md`.
**Haram disentuh:** `server.py`, `config.json`, `dashboard.v1-backup.html`, `dashboard.v3-backup.html`, `dashboard.v4-pre-yandere.html`, `preview/`, `logs/`, `*.bat`, `stop.py`, `test_fps.py`, `.venv/`, `kabel-adb.ps1`, `lhm.zip`, `LibreHardwareMonitor/`, file referensi di `C:\Ouput Shiro\Monitoring\Design\` (read-only), dokumen sprint lama.

---

## 8. Risiko & pertanyaan terbuka

1. **BLOCKER — font CDN (D2).** Referensi inject `<link>` Orbitron + Quicksand dari Google Fonts (`tema.js:115`); AC6 melarang request keluar dan bilang `@font-face` tetap 2. Pilih **(a) embed 3 font tambahan** (`@font-face` jadi 5) atau **(b) hapus link** (glyph tema cyber/terminal/synth beda). Rekomendasi (a); default kalau tidak ada jawaban: (a).
2. **Ukuran file ≈634 KB** single-file — parse di HP bisa terasa; tidak boleh dipecah (referensi 1 file, offline). QA catat waktu load.
3. **Perf di HP nyata**: 2 rAF + 3 canvas + 20 mini canvas saat nav buka. Jangan matikan (referensi), cukup ukur & catat.
4. **`#mode.onclick` ditimpa tema.js** → perilaku hati berubah jadi yandere ↔ tema terakhir (bukan selalu normal). Itu referensi; QA jangan lapor sebagai regresi.
5. **`#profil` nulis `h1.firstChild`** → kalau nanti ada yang mengubah h1 jadi `<h1><span>…</span></h1>` atau `h1.innerHTML`, nama profil & judul bisa rusak. Gate sudah ada di Q1.
6. **`localStorage.profil-foto`** bisa makan kuota (~15-30 KB per foto); `try/catch` ada, tapi kalau bos mau, foto bisa dibatasi — tidak diminta, biarkan.
7. **`theme()` kita masih nulis `localStorage.tema`** untuk id tema apa pun (bukan cuma yandere/normal) — sudah sesuai karena `pakai()` juga lewat `theme()`. `temaTerakhir` ditulis `tandai()`; jangan hapus.
8. **`#tema` di `#nav`**: 20 tombol + `#profil` + 5 nav = nav panjang; scroll di dalam nav ikut CSS referensi. QA cek 390px.

## 9. Status eksekusi (revisi r1)

| Item | Status | Bukti (verified Hime) |
|---|---|---|
| F0 backup | DONE | `dashboard.v5-pre-tema.html` 260.527 B, `cmp` identik dengan `dashboard.html` |
| `architecture-tema-baru.md` | ADA | 20.859 B, 236 baris — urutan app→bgk→tema, `pakai()`↔`theme()`, hook, font (a), guard perf |
| `ui-spec-tema-baru.md` | ADA | 311 baris — tabel 20 tema + kontras, wireframe `#nav`, checklist A1–A5 + B1–B17, S14 dicabut |
| Aset font (D2 a) | SIAP | `fonts/fonts-embed.css` 84.437 B (3 blok, 0 `googleapis/gstatic`); Orbitron 700 static; Quicksand variable (`fvar`+`gvar`, 2 blok ke file sama valid). `fonts/gf.css` **jangan dipakai** |
| F2 (script bgk) + F3 (tema) | DONE | Kaze; review Haru: app identik backup, bgk identik referensi, tema identik `tema.js` kecuali baris 115. **Verified Hime (diff script): script bgk byte-identik (`===`, 328.038 char); script tema beda **1 baris saja** — link googleapis diganti komentar `/* font CDN dihapus (D2) … */`, sisanya identik (288→289 baris, 45.503→45.389 char)**. `<script>` 3, file 718.511 B |
| F1 (font) | **DONE — D2 RESOLVED EMBED** | Verified Hime: `@font-face` 5, `<link>` 0, `googleapis\|gstatic` 0. Kaze/Haru ukur: cyber `fonts.check('700 16px Orbitron')` true, sakura `Quicksand 500/700` true |
| Ukuran file | FINAL | **718.511 B (718,5 KB)** = 634.046 + 84.437 |
| Fix donut (temuan bos) | DONE | `dashboard.html:326` sekarang persis referensi: `y ? ['#ff1f3d','#a855f7','#ffa53d','#4a2a30'] : ['var(--acc)','var(--c1)','var(--c2)','var(--line)']` (verified Hime). Ukur Kaze: cyber → rgb(252,238,10)·rgb(255,42,109)·rgb(0,240,255)·rgba(252,238,10,.4); sakura → rgb(224,82,124)·rgb(181,126,220)·rgb(79,182,168)·rgb(248,205,217); normal → rgb(255,106,0)·rgb(139,135,255)·rgb(34,211,238)·rgb(38,40,47); yandere hex tetap. `ff6a00` sisa 4 hit = `:root` + tabel `T` + `IKON.normal` (bukan donut). File 718.522 B |
| Fix ronde bug tema (`brief-fix-tema-lipat-knob.md`) | DONE | Verified Hime di kode: (1) loop `#cores` baris 1210 — `if(!r.width\|\|r.bottom<0\|\|r.top>innerHeight){cv.style.display='none';return;} if(cv.style.display!=='block')cv.style.display='block'`; (2) `const now=()=>document.timeline.currentTime\|\|performance.now()` (1143) dipakai `atur()` (1144) + observer (1146); observer `new Set(l.map(r=>r.target)).forEach(...)` → `#ram` ikut `atur`; (3) susulan `\|\|(s.v===0&&isi>0)` snap `--batas`. Ukur Kaze (tab visible, 390): normal `#temps` 73→74 / 59.8→59.7 / 43→43%, `#ram` 65.88→65.65 / 69.18→68.82%; `--jam` berubah tiap render (−2.82s → −4.73s cyber → −6.90s sakura); `#cores` dibuka display block 355×256 `toDataURL` 104.350 char → dilipat display `none` overlap judul 0 → dibuka lagi 103.418 char. File **718.760 B**, 3 script `node --check` lolos, console error 0, 0 request keluar. Catatan: canvas tema memang `none` saat `#cores` di luar viewport (guard lama) |
| Review F3+F1 (Haru) | LOLOS | 390 `mobile:false`: `#bgk` block, `#hero img` hidden, header 55px, `#tema button` 20, `#profil img` 86px, urutan nav `profil → 5 nav → tema-buka → tema`, 20 preview kanvas unik, cyber/sakura font+warna+clip-path, `#cores` `b` opacity 0 / `i` 74px, `#mode` balik ke `temaTerakhir`, reload persist, 0 error |
| Cek bugfix Haru (independen, tema glass, viewport 762, tab visible) | LOLOS | `#temps` 76→75 / 61→61.3 / 45→45%; `#ram` 70.94→70.9412 / 75.65→75.6471% (sebelum fix `#ram` 0 `--batas`); `--jam` `#temps`/`#ram` sama-sama ke-set, −36.5465s → −38.4701s (1,6 dtk); `#cores` block 452×256 → dilipat `none` 0×0 overlap `#hPower` false → block 452×256. Catatan QA: tab `hidden` → rAF mati, `#cores` tetap `none` & `--batas` nggak update → ukur di tab visible |

**Catatan QA ronde 1 (dari Kaze + Haru, verified logis di kode):**
- `document.fonts.check('700 16px Orbitron')` / `('500 16px Quicksand')` = **false di tema yandere** (font belum dipakai → `font-display:swap` lazy-load). Ukur **setelah** pindah ke cyber/sakura atau panggil `document.fonts.load(...)` dulu. Jangan lapor bug.
- Semua kanvas (`#bgk` WebGL, pemandangan tema, `#cores` cairan, 20 preview `#tema`) **kosong kalau tab `hidden`** (rAF/interval mati) — panggil `Page.bringToFront`/tab visible dulu. `#cores` cuma digambar saat di viewport; preview `#tema` butuh `#nav.open` + `#tema.buka`; `#bgk` WebGL → bukti **screenshot**, jangan `getImageData`.
- `docSW` 409 di 390 = paritas referensi (bukan regresi).

Dokumen beku (revisi r2). F1–F3 DONE, review Haru lolos → **Fase 4 QA ronde 1**: @kuro_qa_bot gas Q1–Q5 (`docs/bug-report-tema-baru.md`) pakai checklist screenshot `ui-spec-tema-baru.md` §7 (A1–A5 + B1–B17) + catatan QA di atas; server Project nyala di 8765 (LHM 8085). @kaze_frontend standby kalau ada temuan; @kai_architect @haru_uiux review laporan QA. Belum di-commit — bos yang commit.
