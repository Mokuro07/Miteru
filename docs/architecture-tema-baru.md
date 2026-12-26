# ARCHITECTURE-TEMA-BARU — Kontrak `pakai()` ↔ `theme()`, urutan init, hook tema.js, font D2, guard performa

Project: `C:\Ouput Shiro\Monitoring\Project` (git repo) · Target: `dashboard.html` · Server/config **tidak berubah**
SSOT: `docs/brief-tema-baru.md` · Rencana: `docs/plan-tema-baru.md` (D1–D17) · Visual: `docs/ui-spec-tema-baru.md`
Referensi (read-only): `C:\Ouput Shiro\Monitoring\Design\monitoring-yandere.html` (546 KB, 688 baris, 3 `<script>`) + `tema.js` (45.552 B, 286 baris)
Semua fakta di §0–§3 diverifikasi langsung dari `tema.js`, script 2 referensi, dan `dashboard.html` Project (27 Des 2026).

---

## 0. Fakta terverifikasi

| Hal | Nilai nyata |
|---|---|
| `dashboard.html` sekarang | 260.527 B, **1 `<script>` app** (top-level, bukan IIFE), `function theme(t)` di baris **187**, `let data = emptyData()` (215), `theme(t); boot();` (799), `onLive(snap, fromSSE)` sudah ada (`if (fromSSE) sseOk = true`) |
| Referensi | script 1 = app kita (identik), **script 2** = `#bgk` (328.062 B, 1 IIFE), **script 3** = `tema.js` (45.552 B, **3 IIFE**, byte-identik dengan `Design\tema.js`) |
| Isi `tema.js` | IIFE-1: `T` **20 tema**, CSS `:root[data-theme=…]` + `IKON`, `#tema`/`#tema-buka` di `#nav`, `pakai()`, `tandai()`, override `#mode.onclick`, `<link>` font di baris **115**. IIFE-2: kanvas "pemandangan" fixed `z-index:-1`, `S` **20 generator**, `G` dekorasi kartu, rAF `jalan`, `setInterval` mini 160 ms. IIFE-3: `#profil` (prepend `#nav`), `#cores` liquid canvas, `atur()` + `MutationObserver` `jam` (`#temps,#ram,#power,#cores`) |
| `T` / `S` | 20 / 20, 1:1 (tidak ada tema tanpa generator). `yandere` **tidak** ada di `T`/`S` (tema yandere milik app) |
| `pakai()` | `tema.js:118`: `const pakai=id=>{if(typeof theme==='function')theme(id);else{root.dataset.theme=id;simpan('tema',id)}}` → **wajib `theme` global** |
| `#mode.onclick` | `tema.js:128` menimpa: `pakai(root.dataset.theme==='yandere' ? (T[simpan('temaTerakhir')]?simpan('temaTerakhir'):'normal') : 'yandere')` — perilaku referensi, jangan dilawan |
| `#mode` aria-label | sudah statis `aria-label="Ganti tema"` (dashboard.html:143); `theme()` & `tandai()` hanya menulis `textContent`/`title` → tidak hilang (D17) |
| Aset font D2 embed | `fonts/orbitron-700.woff2` 6.528 B, `quicksand-500.woff2` 28.244 B, `quicksand-700.woff2` 28.244 B, `fonts-embed.css` 84.437 B (**3 `@font-face`**, Orbitron 700, Quicksand 500, Quicksand 700, base64 woff2, `font-display:swap`), `gf.css` (referensi URL gstatic — **jangan** dipakai) |
| `localStorage` | `tema` (app `theme()`), `temaTerakhir` (`tandai()`, hanya kalau id ≠ `yandere`), `profil-foto`, `profil-nama` (IIFE-3), plus `lm-open-*` lama — semua `try/catch` |
| Ukuran final | **718.511 B** (718,5 KB) — 3 script + 5 `@font-face` semua di head; tanpa font 634.046 B — catat di QA |

---

## 1. Struktur script & urutan init

### 1.1 Susunan akhir `dashboard.html`

```html
<style> … @font-face × 2 (lama) + [D2 embed] 3 blok dari fonts-embed.css → total 5 … CSS app + CSS referensi … </style>
<body> … markup app (header/hero/sections/…/#nav kosong) … </body>
<script>  // SCRIPT 1 — app (top-level, function theme global, TANPA IIFE)
  … theme(), boot(), adapt(), render(), onLive(), SSE/poll, fold, USB, fullscreen …
  let t='yandere'; try{t=localStorage.getItem('tema')||t}catch(e){}; theme(t); boot();
</script>
<script>  // SCRIPT 2 — bgk (IIFE, 328.062 B, verbatim referensi baris 338-398)
  #bgk canvas WebGL + whisper + pointermove/deviceorientation + MutationObserver data-theme
</script>
<script>  // SCRIPT 3 — tema (IIFE ×3, 45.552 B, verbatim tema.js; satu-satunya suntingan: baris 115 sesuai D2)
  IIFE-1 tema/nav · IIFE-2 pemandangan+mini · IIFE-3 profil+cores+jam
</script>
```

Urutan **app → bgk → tema** wajib sama dengan referensi. Ketiganya di akhir `<body>`, script 2 & 3 IIFE → tidak ada tabrakan `const`/`let` top-level dengan app.

### 1.2 Timeline init (urut kejadian)

| # | Saat | Yang terjadi | State |
|---|---|---|---|
| 1 | script 1 (sync) | definisi semua fungsi; `let data = emptyData()`, `hist` kosong | `data.ready=false` |
| 2 | script 1 baris 799 | `theme(t)` → `root.dataset.theme = t` (dari `localStorage.tema` atau `'yandere'`), `localStorage.tema = t`, `#mode.textContent`, swap `h2[data-n]` (`data-y`/`data-n`), `#say`, `render(data)` dengan data kosong | tema terpasang **sebelum** tema.js ada; tidak boleh manggil fungsi tema.js |
| 3 | script 1 baris 799 | `boot()` → `setConn('connecting')`, `syncConnMode()`, `refreshLinks()`, `pullHist()`, `pull().then(startSSE + schedule)`, `setInterval(refreshLinks, 30s)` | fetch async |
| 4 | script 2 (sync) | buat `#bgk`, `taruh()` (posisi ikut `#hero img`), rAF WebGL; CSS `[data-theme=yandere] #bgk{display:block}` + `[data-theme=yandere] #hero img{visibility:hidden}` | yandere: bgk tampil |
| 5 | script 3 IIFE-1 (sync) | inject `<style>` 20 tema; [D2 embed] font sudah di head — baris 115 `<link>` **dihapus**; build 20 tombol `#tema` + `#tema-buka`, append ke `#nav`; `tandai()`; `MutationObserver(tandai)` di `data-theme` | `#tema-buka` label dari `T[id]` |
| 6 | script 3 IIFE-2 (sync) | buat kanvas pemandangan fixed `z-index:-1`; `siapkan()`; rAF `jalan`; `setInterval(mini, 160 ms)` | hanya gambar saat tema non-yandere & nav buka |
| 7 | script 3 IIFE-3 (sync) | `#profil` prepend ke `#nav` (sebelum 5 tombol nav app); CSS `#cores i{height:74px!important}#cores i b{opacity:0!important}`; `atur()` di `#temps,#ram`; `MutationObserver(jam)` childList di `#temps,#ram,#power,#cores`; kanvas liquid `#cores` | `atur()` saat `#temps/#ram` masih hasil `render(emptyData())` |
| 8 | async | `pull()` pertama selesai → `onLive(snap)` → `adapt` → `render(data)` ganti `innerHTML` `#temps/#ram/#power/#cores` | observer `jam` → set `--jam` + `atur(w)` → bar dapat `--batas`, animasi jalan |

Konsekuensi yang wajib dijaga:
- **`theme()` dipanggil sebelum tema.js ada** → di dalam `theme()` dilarang memanggil `pakai`/`tandai`/`T`/`S` (tidak ada di script 1).
- **`tema.js` jalan sebelum data pertama** → `atur()`/`#cores` liquid harus tahan `#temps/#cores` kosong atau berisi `--` (IIFE-3 sudah `if(!wadah)return`; `atur` pakai `parseFloat(...)||0`).
- `render(data)` pertama memicu observer `jam` (childList) → `--jam` di-set → animasi bar mulai. QA cek bar beranimasi **setelah** data masuk, bukan saat load.

---

## 2. Kontrak `pakai()` ↔ `theme()` (global)

### 2.1 Signature & pemilik

| Fungsi | Pemilik | Kontrak |
|---|---|---|
| `pakai(id)` | tema.js (IIFE-1, lokal) | dipanggil tombol `#tema` / `#mode.onclick`; kalau `typeof theme === 'function'` → `theme(id)`; kalau tidak → fallback set `root.dataset.theme` + `localStorage.tema` **tanpa** render/h2 swap (tema tetap ganti via CSS, tapi judul & data tidak ikut) |
| `theme(t)` | **app**, top-level global (`dashboard.html:187`) | `function theme(t)` — wajib **global**, nama `theme`, 1 argumen string id tema. Boleh dipanggil `pakai()` kapan saja (termasuk sebelum data ada) |
| `tandai()` | tema.js (IIFE-1) | jalan via `MutationObserver(data-theme)` **dan** langsung saat load; tidak dipanggil app |

### 2.2 Yang dilakukan `theme(t)` app (kontrak tetap)

1. `root.dataset.theme = t`
2. `localStorage.setItem('tema', t)` (try/catch)
3. `#mode.textContent = yan() ? '♥' : '☾'`; `#mode.title = 'Ganti tema'` (lalu `tandai()` menimpa jadi `♥`/`♡` — final dari tema.js)
4. `h2[data-n]`: `textContent = yan() ? data-y : data-n`, lalu `<span>` chevron di-append balik (jangan hilangkan atribut `role/tabindex/aria-expanded/aria-controls` — atribut di elemen `h2` tidak tersentuh `textContent`)
5. `#say.textContent = lines[li]`
6. `render(data)` — `data` selalu objek valid (`emptyData()` saat init)

Aturan:
- **`theme` harus top-level, script app JANGAN dibungkus IIFE** (D3). Gate: `grep -c '^function theme('` = 1; di browser `typeof theme === 'function'`; tidak ada `const theme`/`let theme` lain.
- Jangan daftarkan ulang `#mode.onclick` setelah tema.js load — tema.js:128 yang menang. Baris app `$('#mode').onclick = …` (193) biarkan (ditimpa).
- `id` tak dikenal (`foo`): `theme('foo')` → `dataset.theme='foo'` → tidak ada CSS `:root[data-theme=foo]` → var `:root` (tema normal); `tandai()` → label `Yandere`, tidak ada `aria-pressed` yang cocok; `temaTerakhir` jadi `foo` (nanti `#mode` fallback ke `normal` karena `T['foo']` undefined). **Tidak boleh throw.**
- Pilih tema saat `data.ready=false` → `render(emptyData())` aman (sudah dijamin sprint yandere).
- `#mode` aria-label tidak boleh hilang (D17): `theme()` hanya sentuh `textContent`/`title`.

### 2.3 Siklus lengkap pilih tema

```
klik tombol #tema[data-id=cyber]
 → pakai('cyber')                     [tema.js:118]
 → theme('cyber')                     [app:187]  dataset.theme=cyber, localStorage.tema=cyber, h2 swap, render(data)
 → MutationObserver(data-theme) → tandai()  [tema.js:125]  label #tema-buka "🎨 Pilih tema: Cyberpunk ▾",
                                                           aria-pressed tombol cyber, #mode ♡, localStorage.temaTerakhir=cyber
 → MutationObserver(data-theme) → siapkan() [tema.js IIFE-2]  pilih generator S.cyber, gambar pemandangan
 → MutationObserver(data-theme) → taruh()   [script bgk]  #bgk display:none (CSS), #hero img kembali tampil
```

Klik `#mode` (hati): `pakai(dataset.theme==='yandere' ? temaTerakhir||'normal' : 'yandere')` → `theme()` → `tandai()` → `#mode` jadi `♥`/`♡`. **Bukan** bug kalau hati kembali ke tema terakhir, bukan selalu `normal` (D4).

---

## 3. Hook tema.js / bgk ke DOM app

| Selector | Dibaca/ditulis | Syarat di app (gate QA) |
|---|---|---|
| `#nav` | tema.js: `append(#tema-buka, #tema)`, IIFE-3 `prepend(#profil)`; klik `#tema`/`#profil`/`#tema-buka` `stopPropagation` | **Jangan** `nav.innerHTML = …` setelah init; tombol nav app dibuat sebelum tema.js → urutan final: `#profil`, 5 tombol nav, `#tema-buka`, `#tema`. Gate: `grep -c 'nav.innerHTML'` = 0 |
| `#mode` | tema.js: `mode.onclick=…`, `mode.textContent`; app `theme()`: `textContent`, `title` | tombol `#mode` tetap ada, `aria-label="Ganti tema"` tidak dihapus |
| `#av` | tema.js IIFE-3: `av.src = img.src` (foto profil) | `#av` tetap `<img>`; app tidak menimpa `#av.src` |
| `h1` | tema.js IIFE-3: `h1.firstChild.textContent` (baca + tulis nama), `h1.querySelector('small')` (sub statis) | `h1` wajib `<h1>Teks<small>…</small></h1>` (firstChild = text node). Gate: `grep -cE 'h1\.textContent\|h1\.innerHTML'` = 0; `onLive` hanya `h1 small` |
| `#temps`, `#ram` | tema.js `atur()`: baca `.bar` → `firstElementChild.style.width`; set `--batas` di `.bar`; CSS `.bar:after` ikon "pejalan" pakai `--jam` | render tetap `innerHTML`; tiap `.bar` punya first child `<b style="width:X%">`; jangan ganti struktur `.bar` |
| `#power`, `#cores` | observer `jam` (childList) → set `--jam` di section + `atur(w)` | render tetap `innerHTML` di keempat container (`#temps,#ram,#power,#cores`) supaya childList ke-fire |
| `#cores` | IIFE-3 liquid: baca `#cores i` dan `i.firstElementChild.style.height` (%); CSS `#cores i{height:74px!important}` + `#cores i b{opacity:0!important}` | markup core `<div>NN°<i><b style="height:..%"></b></i>P1</div>` **jangan diubah**; `#cores` kosong/`—` → guard `if(!wadah)return` |
| `#hero`, `#hero img` | script bgk: `acuan = #hero img` untuk posisi `#bgk`; CSS `[data-theme=yandere] #hero img{visibility:hidden}` | `#hero` + `img` tetap ada; di non-yandere `#bgk` `display:none` |
| `#whisper` | script bgk: CSS animasi `#whisper span` (hanyut) | `#whisper` tetap ada; jangan hapus span-nya |
| `#tema-buka`, `#tema`, `#profil`, `#bgk` | dibuat tema.js/bgk — **tidak ada** di markup app | jangan bikin elemen dengan id sama di app |
| `data-theme` di `<html>` | semua script pasang `MutationObserver` di `attributeFilter:['data-theme']` | satu-satunya penulis = `theme()` app (+ fallback `pakai()` kalau `theme` tidak global) |

Markup yang **tidak boleh** diubah app: `h1` (text node + `small`), `#av`, `#hero img`, `#whisper`, `#cores` (`<i><b>`), `.bar` (first child `<b>`), `#nav` (jangan reset). `render()` tetap pemilik isi `#temps/#ram/#power/#cores/#procs/#info/#legend/#chart/#conn` (D6).

---

## 4. Font offline — D2 **FINAL: EMBED** (keputusan bos, `brief-tema-baru.md` §KEPUTUSAN BOS)

| | Kontrak final (a) embed |
|---|---|
| Sumber | tempel isi `fonts/fonts-embed.css` (3 blok base64) ke `<style>` head `dashboard.html`, setelah 2 `@font-face` lama |
| `@font-face` total | **5** (Gochi Hand 400, Reenie Beanie 400, Orbitron 700, Quicksand 500, Quicksand 700) |
| Family/weight | harus persis `'Orbitron' 700`, `'Quicksand' 500`, `'Quicksand' 700` — CSS tema minta `font-family:Orbitron` 3× dan `Quicksand` 2× (cyber/terminal/synth) |
| Baris 115 `tema.js` | inject `<link>` googleapis **dibuang** (Kaze sudah ganti jadi komentar saat F3; `grep fonts.googleapis\|fonts.gstatic` = 0) |
| Request keluar | **0** (AC6) |
| Ukuran | +84.437 B base64 → total file **718.511 B** (terverifikasi di disk; 634.046 + 84.437 + 28 B) |
| Gate QA | `grep -c '@font-face'` = **5**; `grep -cE 'fonts.googleapis\|fonts.gstatic'` = 0; `document.fonts.check('700 16px Orbitron')` & `check('500 16px Quicksand')` = true **setelah pindah ke tema cyber/sakura** (di yandere = false karena `font-display:swap` lazy-load — bukan bug; atau panggil `document.fonts.load()` dulu) |
| Status | F1/F2/F3 **DONE**, lolos review arsitek + Haru (file 718.511 B, `@font-face` 5 semua di head, `<link>` 0) |

- Jangan pakai `fonts/gf.css` (itu URL `fonts.gstatic.com` — referensi saja).
- Jangan ubah deklarasi `font-family` di CSS tema.
- Gagal unduh font = BLOCKER (tidak ada fallback CDN).
- Opsi (b) (hapus link, `@font-face` = 2) **dibatalkan** — jangan dipakai.

---

## 5. Guard performa

| Sumber | Jumlah / perilaku | Guard |
|---|---|---|
| rAF script bgk | 1 loop WebGL, throttle `ts-lalu<33` (~30 fps), berhenti kalau `diam` (reduced-motion) | hanya jalan saat tema yandere? — loop tetap ada; CSS `#bgk{display:none}` di tema lain. `prefers-reduced-motion` → `requestAnimationFrame` tidak dijadwalkan |
| rAF tema IIFE-2 (`jalan`) | 1 loop gambar pemandangan + dekorasi kartu, throttle 4 ms (≈ per frame), `if(!gambar||diam…)` | `diam` (reduced-motion) → return; `siapkan()` set `gambar` hanya untuk tema non-yandere (`S[yandere]` undefined → `gambar` null di yandere) |
| `setInterval` mini | 160 ms; `if(!document.querySelector('#nav.open #tema.buka') \|\| document.hidden) return;` → 20 kanvas 260×108 hanya saat nav + panel tema terbuka | tidak jalan saat nav tertutup / tab hidden |
| `MutationObserver` | 3× di `data-theme` (tandai, siapkan, taruh) + 1× childList di `#temps,#ram,#power,#cores` (`jam`) | observer `jam` hanya set `--jam` + `atur` (querySelectorAll `.bar`) — ringan, jalan 1× per `render()` |
| Kanvas | bgk WebGL (DPR ≤1.5), pemandangan fixed (resize saat lebar berubah), `#cores` liquid (DPR 2, resize saat lebar berubah), 20 mini (hanya nav buka) | jangan tambah loop/kanvas baru; `render()` tetap 1×/sampel (bukan per rAF) |
| `resize` | bgk `taruh()`; tema `siapkan()` debounce 300 ms | — |
| CSS animasi | `.bar:after` `k-jalan 10s`, ikon `GERAK` (`k-guling`/`k-ayun`/`k-apung`), `#bgk b` `bgk-apung`, `#whisper span` | `@media(prefers-reduced-motion:reduce)` di tema.js (`animation:none!important`) + bgk CSS + app CSS; `#tema button` dikecualikan dari efek global |
| Jangan lakukan | — | jangan bungkus `render()` di rAF; jangan panggil `pakai()` dari interval; jangan matikan efek referensi untuk hemat (D10) |

---

## 6. Persistensi klien (`localStorage`)

| Key | Nilai | Ditulis | Catatan |
|---|---|---|---|
| `tema` | id tema (`yandere`, `normal`, `cyber`, …) | app `theme()` | dibaca saat init (`localStorage.tema \|\| 'yandere'`); id tak dikenal → fallback `:root` |
| `temaTerakhir` | id tema non-yandere terakhir | tema.js `tandai()` | dipakai `#mode.onclick` untuk balik dari yandere; `T[id]` dicek dulu |
| `profil-nama` | string ≤24 | tema.js IIFE-3 | kosong → `awal.nama` ("Dokuganryu") |
| `profil-foto` | dataURL jpeg 192×192 (~15–30 KB) | tema.js IIFE-3 | gagal/quota → `try/catch`, avatar referensi tetap |
| `lm-open-secConn\|Cores\|Power\|Proc\|Detail` | `"0"`/`"1"` | app fold (sprint lama) | tidak disentuh tema.js |

Semua akses `localStorage` di tema.js lewat `simpan()`/`ambil()` ber-`try/catch`; app `theme()` juga `try/catch`. Tidak ada DB, `config.json` tidak berubah.

---

## 7. Struktur folder

```
C:\Ouput Shiro\Monitoring\Project\
├─ dashboard.html                  ← EDIT: +2 <script> verbatim, +3 @font-face (D2 embed), 0 perubahan lain
├─ dashboard.v5-pre-tema.html      ← backup F0 (260.527 B, sudah dibuat Kaze)
├─ server.py  config.json  *.bat  stop.py  test_fps.py  preview\  logs\   ← JANGAN SENTUH
├─ fonts\
│  ├─ orbitron-700.woff2  quicksand-500.woff2  quicksand-700.woff2        (aset D2 embed)
│  ├─ fonts-embed.css              ← tempel isinya ke <style> dashboard.html
│  └─ gf.css                       ← referensi URL gstatic, JANGAN dipakai
├─ docs\
│  ├─ brief-tema-baru.md           (SSOT)
│  ├─ plan-tema-baru.md            (fase 1, beku)
│  ├─ architecture-tema-baru.md    (dokumen ini)
│  ├─ ui-spec-tema-baru.md         (Haru)
│  ├─ bug-report-tema-baru.md      (QA, belum ada)
│  └─ docs sprint lama             ← JANGAN SENTUH
└─ .venv\Scripts\python.exe        (Python 3.14.9)

C:\Ouput Shiro\Monitoring\Design\  ← READ-ONLY: monitoring-yandere.html, tema.js, files.zip
```

---

## 8. Library / versi

| Lapisan | Dipakai | Versi |
|---|---|---|
| Backend | tidak berubah | Python 3.14.9 (`.venv`), `server.py` 83 KB |
| Endpoint | `/api/live`, `/api/stream`, `/api/history`, `/api/links`, `/api/usb/connect`, `/api/restart`, `/api/shutdown` | tanpa perubahan |
| Frontend | Vanilla JS; referensi = 3 script (app + bgk WebGL + tema 3 IIFE) | 0 library, 0 CDN |
| Font | 5 `@font-face` base64 woff2 (2 lama + Orbitron 700, Quicksand 500, Quicksand 700) | embedded (D2 embed) |
| Eksternal | `adb.exe` 37.0.1 (fitur USB) | tidak berubah |

---

## 9. Catatan / bentrok & hal jujur

1. **D2 font — FINAL: EMBED (keputusan bos, `brief-tema-baru.md` §KEPUTUSAN BOS).** 3 `@font-face` tambahan (Orbitron 700, Quicksand 500, Quicksand 700) dari `fonts/fonts-embed.css` → total **5**; baris 115 `tema.js` dibuang Kaze (jadi komentar). **F1 DONE** — `dashboard.html` final **718.511 B**, 5 `@font-face` semua di `<style>` head, `<link>` 0, CDN 0. Opsi (b) dibatalkan.
2. **Caveat QA font & kanvas** (bukan bug): `document.fonts.check('700 16px Orbitron')`/`('500 16px Quicksand')` = **false di tema yandere** (`font-display:swap` lazy-load) → ukur setelah pindah ke cyber/sakura atau panggil `document.fonts.load()` dulu. Semua kanvas (`#bgk`, pemandangan, `#cores`, 20 preview `#tema`) **kosong kalau tab `hidden`** (rAF/interval mati) → tab visible dulu; `#cores` hanya digambar saat di viewport; preview butuh `#nav.open` + `#tema.buka`; `#bgk` WebGL bukti = screenshot, bukan `getImageData`/`toDataURL`.
3. **`#mode.onclick` ditimpa tema.js** (D4) — hati = yandere ↔ `temaTerakhir` (default `normal`). Bukan regresi; QA jangan lapor.
4. **`#mode.textContent` final = `♡`/`♥` dari `tandai()`** — `theme()` menulis `☾` dulu, lalu microtask observer menimpa. Jangan lapor sebagai kedip/bug.
5. **`#profil` `sub` statis** — diisi `h1 small` saat tema.js load, tidak ikut `onLive` (plan #13). Karena `onLive` membuang prefix `"13th Gen "`, kalau load terjadi setelah sampel pertama `sub` = `Intel Core i5-13450HX`; kalau sebelum, tetap teks markup `Intel Core i5-13450HX` — sama.
6. **`#cores` liquid menggantikan bar** — CSS tema `#cores i b{opacity:0!important}` + `i{height:74px!important}`; angka tetap dari `render()`, bar diisi kanvas. Jangan ubah markup `<i><b>`.
7. **`#nav` jadi panjang** (`#profil` + 5 nav + `#tema-buka` + 20 tombol) — scroll di dalam nav ikut CSS referensi; QA cek 390px (plan #8).
8. **Ukuran file final 718.511 B** (634.046 tanpa font) — single-file, tidak dipecah; QA catat waktu parse/load di 390.
9. **Perf di HP nyata belum teruji** (2 rAF + 3 kanvas + 20 mini saat nav buka, WebGL bgk, upload foto profil) — masuk Q5.
10. **Server 8765** bisa dinyalakan `run-monitor.bat` buat QA; `server.py`/`config.json` tidak disentuh.
11. **Known limit referensi (bukan bug, D15/D16)**: kontras 5 tema (`neo`, `brutal`, `sakura`, `winter`, `desert` — 14/120 pasangan < 4.5:1) dan target sentuh `#tema`/`#profil`/`#tema-buka` 30–34px. Jangan diperbaiki.

---

## 10. Peta QA (Q1–Q5) ke kontrak

| Q | Cek kontrak |
|---|---|
| Q1 | `<script>` = 3; `@font-face` = 5 (a); `fonts.googleapis\|fonts.gstatic` = 0; `rnd(` = 0; `^function theme(` = 1; `typeof theme === 'function'`; `h1.textContent\|h1.innerHTML` = 0; `nav.innerHTML` = 0; `#bgk`/`#tema` ada; ukuran file |
| Q2 | Screenshot 390 (`mobile:false`) yandere atas+bawah, normal, cyber, sakura, nav+`#tema` terbuka vs referensi (struktur/warna, bukan angka) |
| Q3 | 20 tombol `#tema`; klik → `data-theme` + `localStorage.tema` + `aria-pressed`; `#bgk` display block↔none; `#hero img` visibility hidden↔visible; `#mode` yandere ↔ `temaTerakhir`; `aria-label` `#mode` masih ada; id tema `foo` tidak throw; reload → tema tetap; `--jam`/`--batas` ter-set setelah data masuk; reduced-motion |
| Q4 | Regresi: SSE/poll, chart 60 bucket + gap detik, fold 5, Segarkan/Jeda/Restart/Matikan, `#connCard` USB, fullscreen, nav 5 link, `#profil` ganti nama/foto + reload, 0 error konsol, 0 request luar |
| Q5 | Belum teruji: HP nyata (perf 2 rAF + 3 kanvas + WebGL, upload foto, deviceorientation), piksel-per-piksel vs referensi, iOS Safari |
