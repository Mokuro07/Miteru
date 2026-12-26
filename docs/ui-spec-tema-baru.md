# UI-SPEC-TEMA-BARU — 20 tema + latar karakter 3D (referensi baru)

Project: `C:\Ouput Shiro\Monitoring\Project` · Target: `dashboard.html` (satu file, tanpa CDN)
SSOT: `docs/brief-tema-baru.md` → `docs/plan-tema-baru.md` (D1–D14) → dokumen ini. Referensi (read-only): `C:\Ouput Shiro\Monitoring\Design\monitoring-yandere.html` + `tema.js`.
Kontrak data & font: `docs/architecture-tema-baru.md` (Kai, paralel).
Dok ini menjabarkan **tampilan** saja: 20 tema, `#tema`, `#profil`, `#bgk`, `#cores` cair, bar "pejalan", FX per tema, dan checklist screenshot. Tidak ada keputusan yang mengubah kode.

---

## 1. Keputusan desain yang mengikat (dan alasannya)

| ID | Keputusan | Alasan |
|---|---|---|
| S1 | **Tampilan = referensi, byte-per-byte.** Semua CSS/JS tema diambil verbatim dari `tema.js` (script 3) + script 2 `#bgk`. Satu-satunya suntingan: baris 115 (`<link>` Google Fonts) sesuai keputusan font D2. | Brief aturan 1: referensi = sumber kebenaran. Menambah/mengurangi efek = melanggar AC1/AC2. |
| S2 | **Palet 20 tema = tabel `T` di `tema.js:4-23`** (`--bg, --panel, --line, --text, --mute, --acc, --cool, --warm, --c1, --c2, --on`). Tidak ada token baru, tidak ada penyesuaian warna. | Tabel §2 diukur: 106/120 pasang lolos 4.5:1; 14 gagal ada di 5 tema (lihat S12) — itu palet referensi, bukan milik kita. |
| S3 | `#tema` = grid **2 kolom** di dalam `#nav`, 20 tombol (urut `T`: normal → steam), tiap tombol: 3 titik warna 11px (`acc`, `c1`, `c2`) + nama tema (`font:600 12px system-ui`, warna `tx`, text-shadow `--bayang`) + `<canvas 260×108>` preview di belakang (`z-index:-1`). Tombol aktif: `aria-pressed="true"` → `border-color:var(--acc); outline:2px solid var(--acc)`. | Markup + CSS dari `tema.js:51-54, 76-79, 119-121`. Grid 2 kolom di nav 292px (konten 264px) → tombol ≈ 128px lebar, nama terpanjang "Glassmorphism"/"Neo Brutalism" muat 1 baris. |
| S4 | `#tema-buka` = tombol full-width di bawah 5 nav: label `🎨 Pilih tema: {Nama} ▾` (tertutup) / `▴` (terbuka), `aria-expanded`, class `.buka` di `#tema`. Default **tertutup** (`#tema:not(.buka){display:none}`). | `tema.js:76, 123-125`. Nav jadi pendek saat dibuka pertama; 20 preview kanvas baru digambar saat `.buka` (interval 160 ms). |
| S5 | `#profil` di **paling atas** `#nav` (prepend): `<img>` 86×86 bulat border 3px `--acc`, `<strong>` 17px (nama), `<small>` warna `--mute` (CPU name statis), 2 tombol `Ganti foto` / `Ubah nama` (flex 1:1, gap 6), input file hidden, input nama `maxlength=24` `aria-label="Nama profil"` (hidden sampai "Ubah nama"). | `tema.js:225-238`. Nama & foto nulis ke `h1.firstChild` + `#av` (gate plan D7). |
| S6 | `#bgk` hanya tampil di `[data-theme=yandere]` (`display:block`), `[data-theme=yandere] #hero img{visibility:hidden}`; di tema lain `#bgk` `display:none` dan `#hero img` kembali tampil. Posisi `#bgk` dihitung dari `#hero img` (lebar ×1,45 ≤600px / ×1,55 desktop), `aspect-ratio:1`, `position:fixed`, `z-index:-1`, `pointer-events:none`. | `monitoring-yandere.html:341-356`. Di non-yandere yang jalan kanvas pemandangan `S[id]` (fixed, `z-index:-1`); `S` tidak punya `yandere` → tidak tumpuk. |
| S7 | `#cores` di semua tema: CSS `#cores i{height:74px!important}` + `#cores i b{opacity:0!important}` → bar diganti **kanvas cairan** per tema (`G[id]`, 20 entri + `yandere`), tinggi cairan `clamp(0.14..1, (suhu−25)/65)`, halus 5%/frame. Kanvas `position:absolute; z-index:2` di `main`, posisi ikut `#cores` (`offsetLeft/Top`). | `tema.js:243, 279-286`. `render()` tetap menulis `<i><b style="height:..%">` (dibaca `wadah.firstElementChild.style.height`); `b` cuma disembunyikan visual. |
| S8 | Bar `.bar` di non-yandere: tinggi 8px, isian `color-mix(in srgb, var(--acc) 50%, var(--line))`, `::after` = ikon SVG per tema (`IKON[id]`) yang **berjalan** `k-jalan 10s` dari kiri ke `--batas` (ujung isian), sebagian tema punya gerak tambahan (`GERAK[id]`: guling/ayun/apung). Di yandere bar tetap gaya referensi lama (darah). | `tema.js:105-110`. `--batas` di-set `atur()` tiap awal putaran 10 dtk (MutationObserver `#temps,#ram,#power,#cores`). |
| S9 | `h2` di non-yandere: ikon `FX[id]` di `:before` (`content:"◆"` dst.) + animasi 6 dtk (atau 16 dtk untuk `putar`); `h2` jadi `justify-content:flex-start; gap:8px`, `h2 span{margin-left:auto}` (angka `#memTot` tetap kanan). Tombol: `::after` efek (`nyala/kilat/lompat/pindai/titik/sapu/ombak`), `:active{scale(.92)}`. Kartu 10 tema `BERCAHAYA` dapat glow `inset 0 0 16px var(--acc)` opacity .08. | `tema.js:57-74`. Di yandere semua ini **tidak berlaku** (selector `:root:not([data-theme=yandere])`). |
| S10 | Tema khusus punya CSS tambahan verbatim (§4.3): `simple`, `glass`, `cyber`, `neo`, `terminal`, `synth`, `brutal`, `sakura`, `ocean`. 11 tema lain = palet + kanvas pemandangan + FX. | `tema.js:32-50`. Jangan "meratakan" tema — perbedaan bentuk (radius 0, clip-path, neumorph, dashed) itu identitas temanya. |
| S11 | **Font — FINAL: EMBED** (keputusan bos di `brief-tema-baru.md` §KEPUTUSAN BOS). 3 `@font-face` dari `fonts/fonts-embed.css` (Orbitron 700, Quicksand 500, Quicksand 700, base64 woff2) ditempel di `<style>` head → total **5**; baris 115 `tema.js` (`<link>` googleapis) **dibuang**. Family name wajib persis `Orbitron`/`Quicksand` supaya `--head:Orbitron` (cyber, synth) dan `--font:Quicksand` (sakura) kena. `fonts/gf.css` (URL gstatic) jangan dipakai. | Tampilan referensi utuh + AC6 (0 request keluar) tetap penuh. Tanpa ini cyber/synth/sakura jatuh ke system-ui dan glyph-nya beda dari referensi. |
| S12 | **Kontras: 14/120 pasang di bawah 4.5:1** (5 tema: `neo`, `brutal`, `sakura`, `winter`, `desert`) — palet referensi, **tidak diubah**. Daftar + lokasi pemakaian di §8. | Brief: tampilan sama persis. Mengubah warna = melanggar AC1. QA catat sebagai batas referensi, bukan bug. |
| S13 | `#mode.onclick` ditimpa `tema.js:128` → hati = yandere ↔ `temaTerakhir` (default `normal`); glyph `♥` (yandere) / `♡` (lain). Baris `theme()` kita tetap ada. | Plan D4. Bukan bug. |
| S14 | ~~Usul `aria-label` di `theme()`~~ **SELESAI tanpa perubahan kode**: `#mode` sudah punya `aria-label="Ganti tema"` statis (`dashboard.html:143`); `theme()` cuma ganti `textContent`/`title`, tema.js cuma `textContent` → `aria-label` tidak pernah hilang. QA cukup cek atributnya masih ada setelah ganti tema. | D17 (plan). Nama aksesibel tombol hati aman. |

---

## 2. Token 20 tema (dari `tema.js`, kontras diukur)

`--panel` di referensi beralfa → kolom "panel solid" = hasil blend di atas `--bg` (yang benar-benar dilihat mata). Angka = rasio WCAG (`contrast.py`); `*` = gagal 4.5:1.

| id | Nama | `--bg` | panel solid | `--line` | `--text` | `--mute` | `--acc` | `--c1` | `--c2` | `--on` | text/bg | text/panel | mute/panel | acc/bg | acc/panel | on/acc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `normal` | Normal | `#0b0c0f` | `#121317` | `#26282f` | `#eef0f4` | `#8d929e` | `#ff6a00` | `#8b87ff` | `#22d3ee` | `#16000a` | 17.14 | 16.27 | 5.96 | 6.81 | 6.47 | 7.04 |
| `simple` | Simple | `#f5f5f4` | `#fefefd` | `#e4e4e7` | `#18181b` | `#6b6b73` | `#2563eb` | `#7c3aed` | `#0891b2` | `#ffffff` | 16.24 | 17.56 | 5.23 | 4.74 | 5.12 | 5.17 |
| `glass` | Glassmorphism | `#2a1f5c` | `#443a70` | `#ffffff40` | `#ffffff` | `#d9d6f5` | `#ff8ad8` | `#a5b4fc` | `#67e8f9` | `#2a0a22` | 14.49 | 10.07 | 7.14 | 6.82 | 4.74 | 8.48 |
| `cyber` | Cyberpunk | `#0a0a12` | `#11101c` | `#fcee0a66` | `#f4f4ff` | `#9a98b8` | `#fcee0a` | `#ff2a6d` | `#00f0ff` | `#0a0a12` | 18.06 | 17.25 | 6.78 | 16.31 | 15.59 | 16.31 |
| `neo` | Neumorphism | `#e3e8ef` | `#e3e8ef` | `#cfd6e0` | `#2d3748` | `#64748b` | `#6366f1` | `#8b5cf6` | `#06b6d4` | `#ffffff` | 9.74 | 9.74 | 3.86* | 3.63* | 3.63* | 4.47* |
| `terminal` | Terminal | `#020803` | `#040e05` | `#1f6b32` | `#b6ffc4` | `#5fbf75` | `#39ff6a` | `#d7ff5f` | `#5fffd7` | `#021004` | 17.42 | 16.90 | 8.59 | 15.10 | 14.66 | 14.55 |
| `synth` | Synthwave | `#1a0b2e` | `#261041` | `#ff4ecd55` | `#ffe9fb` | `#b99ad6` | `#ff4ecd` | `#8c6bff` | `#2de2e6` | `#1a0b2e` | 16.18 | 14.84 | 7.02 | 6.39 | 5.86 | 6.39 |
| `brutal` | Neo Brutalism | `#fdf3d8` | `#ffffff` | `#111111` | `#111111` | `#4a4a4a` | `#ff5c00` | `#5b4bff` | `#00a884` | `#111111` | 17.07 | 18.88 | 8.86 | 2.80* | 3.10* | 6.10 |
| `sakura` | Sakura | `#fff0f4` | `#fffbfc` | `#f8cdd9` | `#5b2a3a` | `#a0687a` | `#e0527c` | `#b57edc` | `#4fb6a8` | `#ffffff` | 10.35 | 11.14 | 4.30* | 3.36* | 3.61* | 3.71* |
| `ocean` | Ocean | `#031a2b` | `#08273d` | `#1d5273` | `#e4f7ff` | `#8ab6cc` | `#2dd4bf` | `#60a5fa` | `#a5f3fc` | `#02201d` | 16.05 | 13.92 | 7.05 | 9.51 | 8.25 | 9.19 |
| `galaxy` | Galaxy | `#05031a` | `#0f0b2b` | `#4c3f8f` | `#efeaff` | `#a79fd0` | `#b388ff` | `#ff80c8` | `#80e8ff` | `#12062b` | 17.29 | 16.21 | 7.72 | 7.62 | 7.15 | 7.25 |
| `aurora` | Aurora | `#031421` | `#081d2d` | `#1f5066` | `#e8fff8` | `#8fb8b0` | `#4dffb4` | `#7aa2ff` | `#c58cff` | `#022016` | 17.84 | 16.41 | 7.89 | 14.46 | 13.30 | 13.33 |
| `lava` | Lava | `#160402` | `#250b06` | `#7a2a12` | `#ffe9dc` | `#c99a86` | `#ff6b1a` | `#ffb02e` | `#ff3d2e` | `#1a0500` | 17.05 | 15.89 | 7.48 | 7.00 | 6.53 | 6.92 |
| `winter` | Winter | `#cfe6f7` | `#f2f8fd` | `#a9cbe4` | `#14304a` | `#456079` | `#2f7fd1` | `#7c6cf0` | `#0e8ea1` | `#ffffff` | 10.52 | 12.65 | 6.13 | 3.21* | 3.86* | 4.14* |
| `autumn` | Autumn | `#2b160a` | `#3d200e` | `#8a5224` | `#fff1dc` | `#d3ac85` | `#ff9a2e` | `#e0533a` | `#f2c14e` | `#2b1200` | 15.44 | 13.37 | 7.09 | 8.11 | 7.02 | 8.34 |
| `forest` | Firefly Forest | `#04140b` | `#092013` | `#22563a` | `#e9ffe6` | `#94bd9b` | `#b6ff5c` | `#5ce6a1` | `#ffe66d` | `#0c1a00` | 17.94 | 16.22 | 8.16 | 15.72 | 14.21 | 15.00 |
| `storm` | Thunderstorm | `#0d1420` | `#151f2f` | `#33496b` | `#e6efff` | `#8fa3c4` | `#8ab4ff` | `#b79cff` | `#6ee7ff` | `#081022` | 15.95 | 14.31 | 6.47 | 8.83 | 7.92 | 9.08 |
| `desert` | Desert | `#f6d7a0` | `#fdedd0` | `#d9a566` | `#4a2a0c` | `#7a5530` | `#b84a15` | `#8f5612` | `#1f756c` | `#ffffff` | 9.31 | 11.18 | 5.74 | 3.76* | 4.52 | 5.21 |
| `pixel` | Pixel Arcade | `#1b1f3b` | `#282d55` | `#f4f4f4` | `#ffffff` | `#b9bde6` | `#ffcd3c` | `#ff5d73` | `#4ade80` | `#1b1f3b` | 16.08 | 13.15 | 7.19 | 10.76 | 8.80 | 10.76 |
| `steam` | Steampunk | `#1d150e` | `#2f2318` | `#8c6a3f` | `#f5e6c8` | `#bfa47c` | `#d99a3d` | `#c97f45` | `#7fb7a4` | `#1d1200` | 14.61 | 12.39 | 6.41 | 7.41 | 6.29 | 7.59 |

Aturan turunan (dari `tema.js:26`): `--warm:#f59e0b` untuk semua tema non-yandere; `--cool = --c2`; `--c1/--c2` dipakai grafik (`cpu`/`gpu`), `--acc` untuk aksen/ikon/h2 tertentu, `--on` = teks di atas tombol `.primary` (khusus non-yandere: `:root:not([data-theme=yandere]) .primary{color:var(--on)}`).

**Donut + dot `#memList`**: yandere tetap hex referensi (`#ff1f3d, #a855f7, #ffa53d, #4a2a30`); non-yandere `var(--acc), var(--c1), var(--c2), var(--line)` (persis referensi). Efeknya tiap tema ikut paletnya — cyber `#fcee0a/#ff2a6d/#00f0ff/#fcee0a66`, sakura `#e0527c/#b57edc/#4fb6a8/#f8cdd9`, normal `#ff6a00/#8b87ff/#22d3ee/#26282f`. Jangan hardcode hex di `render()`.
Yandere tetap token lamanya (`--bg #0e0204`, `--acc #ff2e4d`, …) — tidak berubah.

---

## 3. Layar & wireframe (390×844)

### 3.1 `#nav` terbuka (lebar = min(320px, 75%) = 292px di 390)

```
┌──────────────────────────┐
│      ( foto 86px ⭕ )     │  #profil  (prepend, border-bottom --line)
│        Dokuganryu        │  strong 17px
│   Intel Core i5-13450HX │  small --mute
│ [ Ganti foto ][ Ubah nama]│ 2 tombol flex 1, padding 7px, font 12px
├──────────────────────────┤
│ [ Suhu        ]          │  5 tombol nav kita (block, full width)
│ [ Grafik      ]          │
│ [ Koneksi     ]          │
│ [ Proses      ]          │
│ [ Info        ]          │
│ [ 🎨 Pilih tema: Normal ▾ ]│  #tema-buka (full width, 700 13px)
│ ┌───────────┐┌───────────┐│  #tema grid 2 kol, gap 8
│ │ ●●● Normal││ ●●● Simple││  titik 11px + nama 600 12px + canvas 260×108
│ └───────────┘└───────────┘│
│ … 18 lagi (cyber, sakura, ocean, galaxy, …) │  scroll-y di nav
└──────────────────────────┘
```

Tombol tema aktif: border 2px `--acc` + `outline:2px solid var(--acc)` (`aria-pressed="true"`). Nav `overflow-y:auto` (tema.js) — 20 tombol + profil + 5 nav = daftar panjang, scroll di dalam drawer.

### 3.2 Anatomi tombol `#tema` (≈128×~70px)

```
┌──────────────────────────┐  background: --bg tema (inline)
│ ● ● ●   Cyberpunk        │  i 11px bulat: acc, c1, c2 · span nama (text-shadow --bayang)
│ ░░░░░░ canvas 260×108 ░░░│  preview mini: bg, panel, "44°", bar c1 — digambar tiap 160 ms
└──────────────────────────┘  border 2px #8886 · radius 10 · aria-pressed
```

### 3.3 Lapisan latar (z-index)

```
yandere : body bg ─ #bgk (fixed, z -1, kanvas+karakter 3D) ─ #hero img disembunyikan ─ #whisper di atasnya
non-yandere : body bg tema ─ kanvas pemandangan S[id] (fixed, z -1) ─ #bgk display:none ─ #hero img tampil
semua tema  : #cores kanvas cairan (z 2, di dalam main) · #tema kanvas preview (z -1 di dalam tombol)
```

### 3.4 Ganti tema

```
☰ → #nav → [🎨 Pilih tema ▾] → grid 20 → klik → pakai(id) → theme(id) → render(data)
      → MutationObserver data-theme → tandai(): label #tema-buka, aria-pressed, glyph #mode ♥/♡
      → siapkan(): kanvas pemandangan tema diganti, #bgk on/off (yandere)
      → localStorage.tema = id, localStorage.temaTerakhir = id
```

---

## 4. Spesifikasi komponen (CSS referensi — verbatim, jangan diubah)

### 4.1 `#tema` + `#tema-buka` (`tema.js:51-55, 76-79`)

```css
#nav{overflow-y:auto}
#tema{display:grid;grid-template-columns:1fr 1fr;gap:8px}
#tema button{margin:0!important;padding:8px;font:600 12px system-ui;border-radius:10px!important;
  clip-path:none!important;box-shadow:none!important;border:2px solid #8886!important;text-align:left}
#tema button i{display:inline-block;width:11px;height:11px;border-radius:50%;margin:0 3px 4px 0}
#tema button[aria-pressed=true]{border-color:var(--acc)!important;outline:2px solid var(--acc)}
#tema-buka{width:100%;margin:14px 0 8px!important;text-align:left;font:700 13px system-ui}
#tema:not(.buka){display:none}
#tema button{position:relative;overflow:hidden;isolation:isolate}
#tema button:after{display:none}
#tema canvas{position:absolute;inset:0;width:100%;height:100%;z-index:-1}
#tema button span{display:block;text-shadow:0 0 3px var(--bayang),0 0 3px var(--bayang),0 0 6px var(--bayang)}
```

### 4.2 `#profil` (`tema.js:225-231`)

```css
#nav{padding-top:calc(18px + env(safe-area-inset-top))}
#profil{text-align:center;padding-bottom:14px;margin-bottom:12px;border-bottom:1px solid var(--line)}
#profil img{width:86px;height:86px;border-radius:50%;object-fit:cover;border:3px solid var(--acc)}
#profil strong{display:block;font-size:17px}
#profil small{color:var(--mute)}
#profil div{display:flex;gap:6px;margin-top:8px}
#nav #profil button{margin:0;text-align:center;font-size:12px;padding:7px;flex:1}
#profil input[data-n]{width:100%;margin-top:8px;padding:7px;border-radius:8px;border:1px solid var(--acc);
  background:var(--bg);color:var(--text)}
```

Markup: `<div id="profil"><img alt="Foto profil"><strong></strong><small></small><div><button>Ganti foto</button><button>Ubah nama</button></div><input type="file" accept="image/*" hidden><input data-n maxlength="24" aria-label="Nama profil" hidden></div>`. Foto di-crop persegi 192×192 → jpeg .85 → `localStorage['profil-foto']`; nama → `profil-nama`.

### 4.3 CSS khusus 9 tema (`tema.js:32-50`)

| Tema | Ciri visual (verbatim) |
|---|---|
| `simple` | `.card{border-radius:10px;box-shadow:0 1px 3px #0000000f}` |
| `glass` | bg gradasi radial pink/cyan/violet di `#2a1f5c`; `backdrop-filter:blur(16px)` di `.card/button/header`; header `#2a1f5c66`; `.card{border-radius:22px;box-shadow:0 8px 30px #0003}`; `#nav,dialog{background:#2a1f5cf2}` |
| `cyber` | body grid 28px + `#0a0a12`; `--head:Orbitron`; `.card,button{border-radius:0;clip-path:polygon(12px 0,100% 0,100% calc(100% - 12px),calc(100% - 12px) 100%,0 100%,0 12px)}`; `.card{border-left:3px solid var(--acc)}`; `h2{color:var(--acc);text-transform:uppercase}`; `.big{text-shadow:2px 0 #ff2a6d,-2px 0 #00f0ff}` |
| `neo` | `.card,button{border:0;box-shadow:6px 6px 14px #b8c0cc,-6px -6px 14px #ffffff}`; `.card{border-radius:22px}`; `.bar{box-shadow:inset 2px 2px 4px #b8c0cc,inset -2px -2px 4px #fff}`; `.primary{background:var(--acc)}` |
| `terminal` | `--font:ui-monospace,Menlo,Consolas,monospace`; body scanline 4px + `#020803`; `.card,button,.bar,.bar b{border-radius:0}`; `.card,button{border:1px dashed var(--line)}`; `.big{text-shadow:0 0 10px #39ff6a}` |
| `synth` | bg `linear-gradient(#12062b,#3b0f55 55%,#7a1f5c)` fixed; `--head:Orbitron`; header `#160830ee`; `.card{border-radius:14px;box-shadow:0 0 16px #ff4ecd44}`; `h2,.big{color:#fff;text-shadow:0 0 10px #ff4ecd}`; `#nav,dialog{background:#1f0d38}` |
| `brutal` | `.card,button{border:3px solid #111;border-radius:6px;box-shadow:5px 5px 0 #111}`; `h2{color:#111;font-weight:900;text-transform:uppercase}`; `.grid,.three{gap:14px}`; `.bar{border:2px solid #111;height:12px}`; `.primary{background:var(--acc)}` |
| `sakura` | `--font:Quicksand`; `.card,button{border-radius:24px}`; `.card{box-shadow:0 6px 18px #e0527c22}`; `h2{color:var(--acc)}` |
| `ocean` | bg `linear-gradient(#06324d,#031a2b 45%,#010b14)` fixed; header `#06263def`; `.card{border-radius:18px}`; `#nav,dialog{background:#0a2c44}` |

11 tema lain (`normal, galaxy, aurora, lava, winter, autumn, forest, storm, desert, pixel, steam`) tanpa CSS bentuk tambahan → identitas dari palet + kanvas pemandangan + FX.

### 4.4 FX per tema (`tema.js:57-67`) — ikon `h2:before` + efek tombol + glow kartu

| Tema | `h2:before` | Gerak ikon | Efek tombol | Glow kartu |
|---|---|---|---|---|
| normal | ◆ | denyut | nyala | – |
| simple | — | geser | sapu | – |
| glass | ◉ | denyut | sapu | ✓ |
| cyber | ⚡ | kelip | pindai | ✓ |
| neo | ● | denyut | nyala | – |
| terminal | ▮ | kedip | pindai | – |
| synth | ▲ | kelip | sapu | ✓ |
| brutal | ★ | putar | lompat | – |
| sakura | ✿ | putar | sapu | ✓ |
| ocean | ≈ | ayun | ombak | ✓ |
| galaxy | ✦ | putar | titik | ✓ |
| aurora | ✧ | denyut | ombak | ✓ |
| lava | ♨ | lompat | nyala | ✓ |
| winter | ❄ | putar | titik | ✓ |
| autumn | 🍁 | ayun | sapu | – |
| forest | ✺ | denyut | titik | ✓ |
| storm | ϟ | kelip | kilat | – |
| desert | ☀ | putar | ombak | – |
| pixel | ■ | kedip | lompat | – |
| steam | ⚙ | putar | pindai | – |

### 4.5 Bar "pejalan" + ikon per tema (`tema.js:81-110`)

```css
:root:not([data-theme=yandere]) .bar{position:relative;overflow:visible;height:8px;margin:11px 0}
:root:not([data-theme=yandere]) .bar b{position:relative;border-radius:inherit;background:var(--acc);
  background:color-mix(in srgb,var(--acc) 50%,var(--line))}
:root:not([data-theme=yandere]) .bar:after{content:"";position:absolute;top:50%;width:24px;height:16px;
  translate:-50% -50%;background:center/contain no-repeat;animation:k-jalan 10s linear var(--jam,0s) infinite}
```

Ikon 24×16 per tema (`IKON`): normal panah, simple cincin, glass gelembung, cyber mobil, neo bulatan, terminal prompt `>_`, synth matahari, brutal panah tebal, sakura kelopak, ocean ikan, galaxy planet, aurora bintang, lava tetes, winter salju, autumn daun, forest bola, storm kilat, desert kompas, pixel kepala, steam roda gigi. Gerak tambahan: winter/desert/steam guling, sakura/autumn ayun, ocean/cyber/forest/glass/galaxy apung, pixel apung `steps(2)`.

**`--batas` & `--jam`**: `atur()` dijalankan observer untuk **semua** target (`#temps,#ram,#power,#cores` — `new Set(l.map(r=>r.target))`), bukan cuma `#temps`. `--batas` = lebar isian bar saat ini (dibaca `firstElementChild.style.width`), di-snap langsung kalau isian berubah dari 0 → >0 (tidak menunggu putaran 10 dtk); `--jam` = `-(document.timeline.currentTime/1000)+'s'` dengan fallback `performance.now()` saat tab hidden (`currentTime` 0). Efek: ikon "pejalan" berhenti di ujung isian untuk `#temps` **dan** `#ram` di semua tema non-yandere.

### 4.6 `#cores` cairan (`tema.js:243, 249-286`)

`#cores i{height:74px!important}` + `#cores i b{opacity:0!important}`; kanvas 2× DPR menutupi `#cores`, tiap `<i>` diisi cairan/butiran sesuai `G[id]` (20 + `yandere`): normal air oranye + gelembung, glass kaca, ocean air + ikan, lava lava + percikan, storm air hujan, synth neon + garis, aurora pita, forest kuning api, steam uap + bingkai, sakura/autumn/winter/neo butiran, desert bukit pasir, galaxy bintang, simple kolom biru, brutal balok warna, pixel petak, cyber gedung, terminal angka 0/1.

Kanvas `#cores` **hanya tampil saat `#cores` terlihat**: kalau `#cores` di luar viewport **atau section-nya dilipat** (`r.width` 0 / `r.bottom<0` / `r.top>innerHeight`) → `cv.style.display='none'`; kembali `'block'` saat terlihat. Tanpa ini kanvas numpuk di atas judul section berikutnya (`Beban & daya`).

---

## 5. Matriks state

| Komponen | Default / belum ada data | Aktif | Gagal / tepi | Sukses |
|---|---|---|---|---|
| Tema awal | `localStorage.tema` kosong → `yandere` (data-theme di `<html>`) | `tema` = id dikenal → CSS `:root[data-theme=id]` | `tema` = id asing (`foo`) → tanpa CSS tema, var `:root` (normal), label `#tema-buka` "Yandere" | klik tema → `data-theme` baru + `localStorage.tema` |
| `#tema` | tertutup; `#tema-buka` `aria-expanded="false"`, `▾` | dibuka → 20 tombol + 20 kanvas preview (160 ms) | nav tutup / `document.hidden` → preview skip | `aria-pressed` di tema aktif |
| `#bgk` | yandere: `display:block`, `#hero img` hidden | kanvas 3D + 10 teks `<b>` mengapung | non-yandere: `display:none` | — |
| `#cores` | `render()` kosong → tanpa `<i>` → kanvas kosong, 0 error | cairan naik sesuai suhu (`(t−25)/65`, clamp .14–1) | suhu null → `.14`; section dilipat / di luar viewport → kanvas `display:none` (0×0) | bar tema, kanvas `block` saat terlihat |
| `#profil` | foto avatar referensi + nama "Dokuganryu" + sub CPU name | ganti foto → crop 192² jpeg, `#av` ikut | file batal / bukan gambar → return; kuota penuh → tetap tampil sesi ini | nama baru → `h1.firstChild` + `localStorage.profil-nama` |
| Pemandangan tema | `siapkan()` saat `data-theme` berubah | rAF 4 ms, `L=.38*dt/33` | `prefers-reduced-motion` → gambar sekali (`gambar.f(0)`), tanpa loop | — |

---

## 6. Copy deck

| Tempat | Teks |
|---|---|
| 20 nama tema (urutan grid) | Normal, Simple, Glassmorphism, Cyberpunk, Neumorphism, Terminal, Synthwave, Neo Brutalism, Sakura, Ocean, Galaxy, Aurora, Lava, Winter, Autumn, Firefly Forest, Thunderstorm, Desert, Pixel Arcade, Steampunk |
| `#tema-buka` | `🎨 Pilih tema: {Nama} ▾` / `▴` · fallback nama `Yandere` kalau id asing |
| `#profil` | tombol `Ganti foto`, `Ubah nama`; `alt="Foto profil"`; `aria-label="Nama profil"`; `maxlength="24"` |
| `#mode` | glyph `♥` (yandere) / `♡` (lain); `title` "Ganti tema" |
| `#bgk` teks | 10 kata referensi: `mine ♥`, `jangan pergi`, `only you`, `liat aku`, `never disconnect`, `kamu punyaku`, `forever`, `aku di sini`, `don’t leave me`, `cuma aku ♥` |
| lain | tidak ada teks baru — `#say`, `#since`, h2 `data-n/data-y`, tombol, dialog tetap seperti sprint lalu |

---

## 7. Checklist screenshot 390×844 (20 tema + 4 adegan)

Cara: `Emulation.setDeviceMetricsOverride mobile:false width:390` (bukan `mobile:true` → 426), `data-theme` di-set lewat klik `#tema` (bukan devtools), tunggu ≥1,2 dtk (kanvas pemandangan + FX jalan), bandingkan dengan referensi di viewport sama. **Bandingkan struktur/warna/ornamen, bukan angka** (data nyata vs dummy).

**Wajib tab visible** (headless hidden = rAF/interval mati, sama seperti referensi): kanvas pemandangan tema, `#cores` cairan (cuma digambar saat `#cores` di dalam viewport), dan 20 preview `#tema` (cuma saat `#nav.open #tema.buka` + `!document.hidden`) semuanya kosong kalau tab `hidden` — panggil `Page.bringToFront` dulu sebelum menilai. `#tema` preview juga butuh nav terbuka + `#tema` dibuka. `#bgk` kanvas WebGL (bukan 2D) → jangan cek `getImageData`; bukti = screenshot.

| # | Adegan | Yang dicek |
|---|---|---|
| A1 | **yandere** atas + bawah | `#bgk` tampil (karakter 3D di belakang hero), `#hero img` tak terlihat, `#whisper` + teks `#bgk b` mengapung, bar darah, `#cores` cairan merah, `#drip`, hero/kolam |
| A2 | **nav ☰ terbuka** | `#profil` paling atas (foto 86px, nama, sub, 2 tombol), 5 nav, `#tema-buka` label `🎨 Pilih tema: … ▾`, grid 2 kol 20 tombol (titik warna + nama + preview kanvas), tombol aktif ber-outline `--acc` |
| A3 | **normal** | latar gelap `#0b0c0f`, `#hero img` tampil lagi, `#bgk` hilang, `h2:before` ◆, ikon bar panah oranye berjalan, `#cores` air oranye |
| A4 | **cyber** | latar grid + `#0a0a12`, font Orbitron di h2, kartu sudut terpotong (clip-path) + border kiri `#fcee0a`, h2 uppercase kuning, `.big` glitch merah/cyan, pemandangan kota, `#cores` gedung |
| A5 | **sakura** | latar `#fff0f4`, font Quicksand, kartu radius 24 + shadow pink, h2 pink, pemandangan pohon sakura + kelopak jatuh, `#cores` butiran kelopak, bar ikon kelopak |
| B1–B17 | 17 tema lain (`simple, glass, neo, terminal, synth, brutal, ocean, galaxy, aurora, lava, winter, autumn, forest, storm, desert, pixel, steam`) | per tema: warna bg/panel/aksen sesuai tabel §2; **donut conic 4 warna = `--acc/--c1/--c2/--line` + dot `#memList` sama**; bentuk kartu (radius/shadow/border/clip) sesuai §4.3; ikon `h2:before` + gerak sesuai §4.4; ikon bar + gerak sesuai §4.5; pemandangan khas (glass gelembung · neo blob · terminal hujan angka · synth matahari+grid · brutal poligon · ocean ikan+rumput · galaxy pusaran · aurora pita · lava gunung · winter pohon salju · autumn daun · forest kunang-kunang · storm hujan+kilat · desert bukit+kaktus · pixel platform · steam roda gigi); `#cores` cairan sesuai §4.6 |

Tambahan wajib: (1) reload setelah pilih tema → tema sama + `aria-pressed` sama; (2) `#mode` ♥ ↔ ♡ + `temaTerakhir`; (3) `prefers-reduced-motion` → 0 animasi, layout sama; (4) tema tanpa data (server mati) → tidak ada `NaN`/error, kanvas tetap jalan.

---

## 8. Aksesibilitas

1. **Kontras (diukur, §2; plan D15)** — 14 pasang gagal 4.5:1 di 5 tema referensi:

| Tema | Pasang | Rasio | Dipakai untuk |
|---|---|---|---|
| neo | `--mute #64748b` di panel `#e3e8ef` | 3.86 | `.mute` (12px), h2 non-yandere (`h2{color:var(--mute)}`) |
| neo | `--acc #6366f1` di bg/panel | 3.63 | ikon `h2:before`, border `#connCard`, teks `#conn[data-state=down]` |
| neo | `--on #ffffff` di `--acc` | 4.47 | teks `.primary` (Segarkan / OK) |
| brutal | `--acc #ff5c00` di bg `#fdf3d8` / panel | 2.8 / 3.1 | ikon `h2:before`, `.primary` bg (teks `#111` di atasnya lolos), `#conn` state |
| sakura | `--mute #a0687a` di panel | 4.30 | `.mute`, h2? (sakura `h2{color:var(--acc)}` → 3.36 di bg, **lolos** sebagai teks besar 21px/700 ≥3:1) |
| sakura | `--acc #e0527c` di bg / panel | 3.36 / 3.61 | h2 21px/700 (lolos teks besar), ikon, `.primary` bg (`#fff` di atasnya 3.71 → gagal) |
| winter | `--acc #2f7fd1` di bg / panel | 3.21 / 3.86 | ikon, `.primary` bg (`#fff` 4.14 gagal), `#conn` state |
| desert | `--acc #b84a15` di bg | 3.76 | ikon, `#conn` state |

**Tidak diperbaiki** (palet referensi, AC1). QA catat sebagai "batas kontras referensi" + sebutkan tema mana. Satu-satunya mitigasi non-visual yang boleh: `aria-label`/`title` (sudah ada).

2. `#tema` tombol: nama teks = accessible name; `aria-pressed` true/false; `#tema-buka` `aria-expanded`; klik di dalam `#tema`/`#profil` `stopPropagation` (nav tidak menutup).
3. `#mode`: `aria-label="Ganti tema"` statis (baris 143) — tetap ada setelah `theme()`/tema.js mengganti `textContent`; QA cek atributnya (Q3).
4. Fokus keyboard: outline bawaan browser tetap ada (referensi tidak menghapus `outline`); `#tema button:focus-visible` memakai outline UA di atas border 2px → QA cek terlihat di tema terang (`simple/sakura/winter/desert/brutal`).
5. **Target sentuh < 44px (referensi, jangan diubah; plan D16)**: `#tema button` ≈ 32–34px, `#profil button` ≈ 30px, `#tema-buka` ≈ 32px. Catat sebagai batas referensi; jangan tambah padding (mengubah tampilan).
6. `prefers-reduced-motion:reduce` → `*{animation:none}` (tema.js:75) + `calm`/`diam` (script app & bgk) + `jalan()` skip; pemandangan gambar 1 frame.
7. `#bgk` `pointer-events:none` (tidak menghalangi klik); `#cores` kanvas `pointer-events:none`.
8. Kontras `#tema button span` = `--text` di atas `--bg` tema → semua lolos (kolom `text/bg` §2), text-shadow `--bayang` memperkuat.

---

## 9. Responsif (breakpoint, ikut referensi)

| Lebar | Perilaku |
|---|---|
| ≤600px | `#bgk` skala `×1,45` lebar `#hero img`; `#cores i` 74px; nav 75% lebar (maks 320px); `#tema` tetap 2 kolom |
| 601–899px | `#bgk` `×1,55`; `#tema` 2 kolom; main 1 kolom |
| ≥900px | main grid 2 kol (hero sticky) di yandere; non-yandere 1 kolom sampai 1200 |
| ≥1200px | non-yandere `#konten{column-count:3}` (yandere tetap 2 kol grid) |
| `#tema` 20 tombol | di nav 292px: 2 kolom × 10 baris + preview → nav scroll; `#nav{overflow-y:auto}` sudah dari tema.js |

---

## 10. Di luar spec ini

Tidak diubah: `server.py`, `config.json`, markup/CSS/JS referensi selain penyalinan (kecuali baris 115 tema.js sesuai D2), `render(data)` (hanya menulis `innerHTML` di `#temps/#ram/#power/#cores/#procs/#info/#legend/#chart/#conn`), `function theme()` (top-level), `#mode.onclick` (ditimpa tema.js — bukan bug), endpoint, file backup lama, `preview/`, `logs/`.
Tidak ditambah: tema ke-21, tombol baru, ikon baru, animasi baru, dependency, CDN.

---

## 11. Risiko & catatan

1. ~~Font D2~~ **RESOLVED: EMBED** (keputusan bos). Status build 27 Des: `dashboard.html` 634.046 B sudah berisi 3 `<script>` (app + bgk + tema), `@font-face` masih **2**, 0 referensi googleapis — **sisa F1**: tempel `fonts/fonts-embed.css` (84.437 B) ke `<style>` head → `@font-face` 5, file ≈ **718,5 KB**. Gate: `document.fonts.check('700 16px Orbitron')` dan `document.fonts.check('500 16px Quicksand')` = true; cyber/synth h2 pakai Orbitron, sakura body pakai Quicksand.
2. **Kontras 5 tema** (§8) — jangan "diperbaiki" tanpa izin; QA tulis sebagai batas referensi.
3. **Target sentuh < 44px** di `#tema`/`#profil`/`#tema-buka` — bawaan referensi.
4. **Ukuran file ≈ 718,5 KB** setelah F1: 634.046 (app+bgk+tema, sudah di disk) + 84.437 (`fonts/fonts-embed.css`). Parse di HP; jangan pecah file (referensi 1 file, offline).
5. **Perf**: 2 rAF (bgk + pemandangan) + 1 rAF `#cores` + 1 interval 160 ms preview + 2 MutationObserver + 3 kanvas (+20 mini saat nav buka). `prefers-reduced-motion` & `document.hidden` dimatikan sesuai referensi; jangan matikan efek lain.
6. **`#profil` `sub`** = `h1 small` saat load (CPU name) dan **tidak** ikut berubah saat `onLive` mengganti nama CPU — sama dengan referensi, catat minor.
7. **`#cores` cairan** baca `#cores i b` yang di-`opacity:0!important` — kalau `render()` suatu saat berhenti menulis `<i><b style="height:%">`, cairan jatuh ke level minimum (`.14`) tanpa error. Gate D6 tetap wajib.
8. **`h2:before` ikon** hanya di non-yandere; `theme()` kita menulis ulang `h2.textContent` (menghapus `::before`? tidak — pseudo tetap, hanya text node yang diganti) → aman, tapi `h2` lipat (`role=button`) jangan diberi child element.
9. **`#tema` di nav** = 20 tombol + `#profil` + 5 nav; di 390 nav 292px, scroll di dalam drawer. QA cek scroll & tidak ada tombol terpotong.
10. **Emulasi 390**: pakai `mobile:false` (sama seperti sprint lalu; `mobile:true` memberi `innerWidth` 426 dan semua skala `#bgk`/`#hero` meleset).
