# UI-SPEC-YANDERE — spec visual adopsi referensi "yandere"

Repo: `C:\Users\sevar\laptop-monitor` · Target: `dashboard.html` (satu file, vanilla JS, tanpa CDN)
SSOT: `docs/brief-ui-yandere.md` → `docs/plan-yandere.md` (D1–D19) → dokumen ini. Referensi (read-only): `C:\Ouput Shiro\Monitoring\Design\monitoring-yandere (10).html`.
Kontrak data: `docs/architecture-yandere.md` (Kai, paralel).
Dok ini hanya menjabarkan **tampilan**. Logika transport/kontrol = spec lama + plan-yandere; tidak ada elemen visual baru di luar referensi.

---

## 1. Keputusan desain yang mengikat (dan alasannya)

| ID | Keputusan | Alasan |
|---|---|---|
| S1 | **Font di-embed: Gochi Hand 400 + Reenie Beanie 400 saja.** Roboto **tidak** di-embed; `--font:Roboto,system-ui,sans-serif` tetap verbatim. | `<link>` referensi (baris 9) cuma minta Gochi Hand + Reenie Beanie; Roboto tidak pernah di-fetch. Di laptop ini Roboto **tidak terpasang** (`C:\Windows\Fonts` kosong dari Roboto) → referensi render body pakai Segoe UI. Kalau kita embed Roboto, semua teks body kita beda glyph dari referensi di screenshot AC1. Di HP Android, `Roboto` resolve ke font sistem = sama dengan referensi. Jadi tidak embed = paritas di dua-duanya. **Deviasi dari plan D2** — lihat §10 #1. |
| S2 | Markup referensi baris 108–153 disalin **verbatim**; tambahan hanya atribut/id yang disebut plan: `#connCard` (+`#connModeLabel`), `#infoCard` (+`#infoSrc`, `#links`), `#hCores`, `#hPower`, `role/tabindex/aria-expanded/aria-controls` di 5 h2, `hidden` statis di `#procs`+`#infoCard`, `aria-hidden` di ornamen. Tidak ada chevron, tidak ada elemen baru. | Brief §4: tampilan wajib sama persis. Atribut a11y tidak mengubah piksel. |
| S3 | `#connCard` = `<button type="button" class="card row" id="connCard">` + CSS reset di §4.1. `[data-theme=yandere] #connCard{border-color:var(--line)}` **wajib**. | `[data-theme=yandere] button` (0,1,1) menang atas `.card` (0,1,0) untuk `border-color` → tanpa override, kartu Koneksi bergaris `#8a0312` sementara kartu lain `--line #4a101a`. Background splat tetap ikut aturan `.card` (0,3,0) yang lebih spesifik, jadi tidak perlu di-override. |
| S4 | Lipat = 5 h2 referensi (`#koneksi`, `#proses`, `#info`, `#hCores`, `#hPower`) dengan `role="button" tabindex="0" aria-expanded aria-controls`. **Tanpa chevron.** Target klik diperluas lewat `h2[role=button]::after` (top -10px, bottom -9px), bukan margin/padding. | Brief §3: lipat lewat h2, tanpa chevron baru. `::after` tidak menggeser layout sama sekali → ritme 22/10 px referensi utuh di mobile maupun `.blok h2{margin-top:6px}` di desktop. |
| S5 | Penanda "tertutup" tanpa elemen baru: `h2[role=button][aria-expanded="false"]{opacity:.78}`. | Satu-satunya kanal visual tambahan yang tidak menambah bentuk; opacity dipakai ornamen referensi juga. |
| S6 | **`[hidden]{display:none!important}` wajib** ditambah. | `#connCard` (`.row{display:flex}`), `#cores` (`.cores{display:grid}`), `#power` (`.three{display:grid}`) — display author menang atas `[hidden]` UA → lipat tidak akan menyembunyikan apa pun tanpa rule ini. |
| S7 | **RAM card**: suhu dari `memory.dimms[i].temp`; kapasitas/tipe/band dari `memory.slots[i]` (cocokkan `slot`, fallback indeks). | `memory.dimms[]` di `server.py:969` cuma `{name,temp,max,slot}` — **tidak** punya `capacity_gb`/`mem_type`/`band` seperti ditulis plan D3/brief §2. Yang punya = `memory.slots[]` (`server.py:947-964`, `band` di :996). Lihat §10 #2. |
| S8 | **`hist` dari `/api/history`** = `resp.history` (array objek `{t,cpu,gp,ss,…}`), `t` = epoch **detik** (`server.py:1340`). Ambang gap = `max(2.5×median, 5)` **detik** (bukan 5000). | Plan D10 menulis "5000 ms" — kalau `t` detik, ambang 5000 tidak pernah kena. Lihat §10 #3. |
| S9 | `#conn` (`<b>`) dapat `data-state="live|connecting|down"`; warna: `down` → `var(--acc)`, `connecting` → `var(--warm)`, `live` → warna teks default. `disabled` + label "Mode USB"+"Aktif" saat localhost. | Status tidak hanya teks (a11y), pakai var tema yang sudah ada. Di yandere `--acc`=`--warm`=`#ff2e4d` (5.4:1 di panel), di normal `--acc`=`#ff6a00`, `--warm`=`#f5a623` (6.35:1 / 9.0:1). |
| S10 | `#infoCard` dapat baris alamat dari `/api/links` memakai kelas `.row` yang sudah ada (tanpa kelas/elemen baru): `<div class="row"><span>Wi-Fi</span><span>http://…</span></div>`, link `current` ditambah ` (ini)`. `#infoSrc` tetap "Sumber: LibreHardwareMonitor, N sensor". | Brief §3: alamat di kartu Detail perangkat, baris teks. `.row` sudah ada di referensi (dipakai `#procs`/`#memList`) → 0 komponen baru. |
| S11 | Tooltip grafik = `#legend` (format §4.5); gap ditulis `terputus N dtk` di `#legend`. | Brief §3 + plan D11. Tidak ada kotak baru. |
| S12 | Target sentuh: `button::after{inset:-1px}` (`.btns` 42px → 44px), `@media(max-width:600px){header button::after{inset:-5px}}` (header 34px → 44px), `#connCard{min-height:44px}` (kartu `overflow:hidden`, expander `::after` akan terpotong). | Ukuran visual referensi tidak berubah; target tetap ≥44px. |
| S13 | Fokus keyboard: `button:focus-visible, h2[role=button]:focus-visible { outline:2px solid var(--acc); outline-offset:2px }`. `#mode` dapat `aria-label="Ganti tema"`. | Referensi tidak punya style fokus eksplisit; outline UA di atas latar gelap tipis. Tidak terlihat saat mouse/touch. |
| S14 | Ornamen dekoratif diberi `aria-hidden="true"`: `#whisper`, `#drip`, `#ekg`, `.spill`, `.pool`, `.kolam`. | Tidak mengubah tampilan; mencegah screen reader membacakan "卌 卌 卌". |
| S15 | Default lipat ikut plan D9: **terbuka** `#koneksi`, `#hCores`, `#hPower`; **tertutup** `#proses`, `#info`. Key `lm-open-secConn|secCores|secPower|secProc|secDetail` (id lama dipetakan: `secDetail`→`#info`). | Kartu Koneksi = tombol USB + indikator status; tidak boleh tersembunyi default. `#secDetail` lama = "Detail perangkat" = `#info` baru. |
| S16 | `#say` saat band `hot`/`critical` = `"Kamu panas... gara-gara aku ya?"` (kalimat ke-10 daftar referensi); band normal → rotasi kalimat referensi apa adanya. | Brief §3: alert suhu lewat kalimat referensi; tidak menambah teks baru. |

---

## 2. Token (dari referensi, tidak ada token baru; kontras diukur)

Diukur `ui-spec-handoff/scripts/contrast.py`. Panel yandere = `#1c060bbd` di atas `#0e0204` ≈ `#180509`.

| Peran | Yandere | Di `--bg #0e0204` | Di `--panel ≈#180509` | Normal | Di `--panel #141519` |
|---|---|---|---|---|---|
| `--text` | `#ffe3e3` | 16.86:1 | 16.3:1 | `#eef0f4` | 15.99:1 |
| `--mute` | `#c98a90` | 7.31:1 | 7.07:1 | `#8d929e` | 5.85:1 |
| `--acc` | `#ff2e4d` | 5.59:1 | 5.4:1 | `#ff6a00` | 6.35:1 |
| `--warm` | `#ff2e4d` | — | 5.4:1 | `#f5a623` | 9.0:1 |
| `--cool` | `#ff8a9b` | — | 8.79:1 | `#38bdf8` | 8.52:1 |
| `--c1` (CPU di legend) | `#ff2e4d` | — | 5.4:1 | `#8b87ff` | 6.09:1 |
| `--c2` (GPU di legend) | `#ffb3bd` | — | 11.68:1 | `#22d3ee` | 10.1:1 |
| SSD legend | `#f5a623` | — | 10.05:1 | `#f5a623` | 9.0:1 |
| dialog bg | `#1c060b` | text 16.06:1 | mute 6.96:1 | `#141519` | acc 6.35:1 |

Semua teks referensi lolos 4.5:1 di dua tema. Ornamen (`#whisper` opacity .16, splat, drip) dekoratif → `aria-hidden`, tidak dihitung sebagai teks.

Tipografi (persis referensi): body `14px/1.45 Roboto→system-ui`; `h1` 700 23px Gochi Hand (18px di normal), `h1 small` 12px; `h2` 700 21px Gochi Hand (15px normal), `margin 22px 0 10px`; `.big` 40px/700 (di `#temps` mobile 31px); `#say` 17px mobile / 22px desktop; `#since` 10.5px mobile / 13px; `.mute` 12px (di `#temps` 10.5px); `#donut` 26px/700; `.three strong` 19px; `#temps` label Reenie Beanie 15.5px mobile / 27px desktop.

Radius: `.card` 16px (yandere `6px 20px`), `button` 12px, `#av` 12px, `dialog` 16px, `#nav` 0.
Breakpoint: **≤600px** (compact), **≥900px** (2 kolom + hero sticky), **≥1200px** (3 kolom normal). `prefers-reduced-motion:reduce` → semua animasi/transisi mati (baris 73 referensi).

---

## 3. Layar & wireframe (390×844, tema yandere)

```
┌─────────────────────────────────────────────┐
│ ☰  (av)  Dokuganryu                    ⛶ ♥  │  header sticky, pad 7px 12px
│          Intel Core i5-13450HX              │  h1 23px Gochi, small 12px
├─────────────────────────────────────────────┤  #drip (darah menetes, 90px)
│                 (maskot 58%)                │  #hero
│         Kamu panas... gara-gara aku ya?     │  #say 17px acc
│         Udah 3 menit 12 detik kamu sama aku │  #since 10.5px mute
│   ~~~ EKG + hati ~~~                        │  #ekg (viewBox 0 22 400 76 di mobile)
│                                             │
│ Suhu tubuhmu ♥                              │  h2 21px acc
│ ┌──────────────┐ ┌──────────────┐           │  #temps grid 2 kol, gap 7
│ │ CPU          │ │ GPU          │           │
│ │ 44 °C        │ │ 45 °C        │           │  .big 31px + Reenie 15.5 label
│ │ Aman buatku♥ │ │ Aman buatku♥ │           │
│ │ Daya 13 W... │ │ Daya 8 W...  │           │  .mute 10.5px
│ │ ▓▓▓▓░░ bar   │ │ ▓▓▓▓░░       │           │  .bar 8px + lelehan
│ └──────────────┘ └──────────────┘           │
│ ┌──────────────┐ ┌──────────────┐           │
│ │ SSD          │ │ FPS          │           │
│ │ 39 °C        │ │ -- FPS       │           │
│ └──────────────┘ └──────────────┘           │
│                                             │
│ Isi kepalamu                     4.6 / 25.5 GB │  h2 + #memTot (span)
│ ┌────────────────────────────────────────┐  │  .card.mem (+ .spill darah)
│ │  ( donut 26% )   ⬤ Aplikasi      65%  │  │  #donut conic 120px
│ │                  ⬤ Cache         27%  │  │  #memList .row
│ │                  ⬤ Buffer         8%  │  │
│ │                  ⬤ Kosong         0%  │  │
│ └────────────────────────────────────────┘  │
│                                             │
│ Ingatan tentang kita                        │  h2
│ ┌──────────────┐ ┌──────────────┐           │  #ram grid 2
│ │ Slot 1       │ │ Slot 2       │           │
│ │ 48.8°C       │ │ 50.8°C       │           │  .big warna --cool/--warm
│ │ ▓▓▓ bar      │ │ ▓▓▓ bar      │           │
│ │ DDR5 12.9 GB │ │ DDR5 12.9 GB │           │
│ └──────────────┘ └──────────────┘           │
│                                             │
│ Detak jantungmu          (h2 role=button)   │  ▾ buka (default)
│ ┌────────────────────────────────────────┐  │  #cores .card.cores 5 kol
│ │ 40°  40°  38°  41°  39°                │  │  16 item → 4 baris
│ │ ▐▐   ▐▐   ▐▐   ▐▐   ▐▐   (bar 50px)    │  │
│ │ P1   P2   P3   P4   P5                 │  │  label P1..P6, E1..En
│ └────────────────────────────────────────┘  │
│                                             │
│ Tenagamu buat aku                           │  h2 (default buka)
│ ┌──────────┐ ┌──────────┐ ┌──────────┐      │  #power .three 3 kol
│ │ Daya CPU │ │ Clock    │ │ Tegangan │      │
│ │ 13 W     │ │ 1.81 GHz │ │ 1.21 V   │      │
│ └──────────┘ └──────────┘ └──────────┘      │  6 kartu
│                                             │
│ Aku selalu mencatat...                      │  h2#grafik
│ ┌────────────────────────────────────────┐  │
│ │90°C╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌│  │  svg#chart 130px, 4 grid
│ │    polyline CPU/GPU/SSD (putus di gap) │  │  (putus = 2+ polyline)
│ │ 60 menit lalu            sekarang      │  │  .axis .mute
│ │ ● CPU 44° ● GPU 45° ● SSD 39°          │  │  #legend (tooltip di sini)
│ │ ~~~~ ombak canvas ~~~~                 │  │  .pool 72px
│ └────────────────────────────────────────┘  │
│                                             │
│ Jangan putuskan aku                         │  h2#koneksi (default buka)
│ ┌────────────────────────────────────────┐  │  #connCard <button class="card row">
│ │ Mode Wi-Fi                     Aktif   │  │  #connModeLabel        #conn
│ └────────────────────────────────────────┘  │
│                                             │
│ Siapa yang rebut perhatianmu?               │  h2#proses (default TUTUP, opacity .78)
│  ( #procs hidden )                          │
│                                             │
│ Semua tentangmu                             │  h2#info (default TUTUP)
│  ( #infoCard hidden: Sumber + 2 baris addr )│
│                                             │
│ [Segarkan] [Jeda] [Restart] [Matikan]       │  .btns 4 tombol
└─────────────────────────────────────────────┘
```

Desktop ≥900px (yandere): `main` grid 2 kolom — `#hero` sticky kiri (`top:96px`, maskot + `.kolam` canvas 175px), `#konten` kanan 2 kolom (`.blok` per h2 + isinya).


### 3.1 Elemen referensi yang dipakai apa adanya (tidak didesain ulang)

| Blok | Elemen (verbatim dari referensi) |
|---|---|
| Kepala | `<header>` sticky + `#menu` ☰ + `#av` (base64, hash sama) + `h1` "Dokuganryu" + `h1 small` + `#full` ⛶ + `#mode` + `svg#drip` + filter SVG `#goo`/`#wet` |
| Ornamen latar | `#whisper` (90 span ≤600px / 156 desktop), splat kartu via `<style>` dinamis, `.spill`, `.pool` canvas, `.kolam` canvas (≥900px), tetes/benang/cipr di `#hero`, stain `pointerdown` di semua `button` |
| Navigasi | `#nav` (diisi JS: Suhu, Grafik, Koneksi, Proses, Info; `scrollTo` offset -90) |
| Hero | `#hero`: maskot base64, `#say`, `#since`, `#ekg` (`#pulse`, `#gg`, `#heart`) |
| Suhu | `#suhu` + `#temps` 4 kartu `.card` (CPU/GPU/SSD/FPS), `.big`, `.bar` + lelehan `ooze`/`drop` |
| Memori | h2 + `#memTot` + `.card.mem` → `#donut` (`conic-gradient`) + `#memPct` + `#memList` 4 `.row` |
| RAM | `#ram` 2 kartu `.card` |
| Core | `#cores.card.cores` (grid 5 kolom, `.cores i b` bar 50px) |
| Daya | `#power.three` 6 kartu `.card` |
| Grafik | `.plot` + `svg#chart` (viewBox `0 0 59 100`) + 4 label 90/70/50/30°C + `.axis` + `#legend` + `.pool` |
| Koneksi | `#koneksi` + `#connCard` (`.card.row`) |
| Proses | `#proses` + `#procs` |
| Info | `#info` + `#infoCard` (`.card.mute`) |
| Aksi | `.btns`: Segarkan · `#pause` · `data-ask="Restart"` · `data-ask="Matikan"` |
| Dialog | `dialog#dlg` → `#dt`, `#dp`, form `method="dialog"` (Batal + `#ok`) |
| Animasi | `fall`, `ooze`, `drop`, `wave`, `flick`, `breathe`-equivalent, whisper `animate()`, `spill` rAF, `leleh` rAF, `ombak` rAF, `kolam` rAF, `jatuh` timer — semua disalin; `prefers-reduced-motion` mematikan CSS + `calm`/`diam` |

Yang **tidak** disalin: blok data dummy (`rnd`, `data`, `hist` init, `setInterval` baris 205–208), `<link>` Google Fonts, dan teks "220 sensor" statis (diganti `data.source.lhm_sensors`).

### 3.2 Di mana fitur lama menempel (nol elemen visual baru)

| Fitur lama | Elemen referensi yang dipakai | Tanda terlihat |
|---|---|---|
| Status koneksi live/menyambung/terputus | `#connModeLabel` + `b#conn` di `#connCard` | teks `Aktif` / `Menyambung…` / `Terputus`; `#conn[data-state]` warna (`down` `--acc`, `connecting` `--warm`) |
| Tombol Koneksi USB | `#connCard` dijadikan `<button>` | klik → POST; `aria-busy` → `#conn` "Menyambung…"; `disabled` di localhost → "Mode USB"+"Aktif" |
| Alamat `/api/links` | `#links` di dalam `#infoCard`, baris `.row` (kelas yang sudah ada) | `Wi-Fi · http://… (ini)` |
| Alert suhu | `#say` (hot) + `#dlg` (critical, sekali per kejadian) | kalimat "Kamu panas... gara-gara aku ya?" / dialog "Panas banget, sayang!" |
| Panel lipat 5 section | h2 yang sudah ada (`role=button`, `::after` hit-area) | `aria-expanded` + body `hidden`; tertutup → h2 `opacity .78` |
| Tooltip grafik | `#legend` | nilai titik terdekat + `· HH:MM`; gap → `terputus N dtk` |
| Jeda | `#pause` (label Jeda/Lanjut) | `paused` → skip render/pullHist; status koneksi tetap update |
| Restart / Matikan | `data-ask` + `#dlg` + `#ok` | dialog konfirmasi referensi; POST token lama |
| Fullscreen | `#full` + `gagal()` | glyph ⛶ tetap; `aria-label` "Layar penuh" ↔ "Keluar layar penuh" |
| Tema | `#mode` + `theme()` | `data-theme` flip, h2 `data-y`/`data-n`, `localStorage.tema` |
| Grafik 60 menit + gap jujur | `svg#chart` polyline per segmen | garis putus (tanpa sambungan palsu) |
| Nav | `#nav` | 5 tombol lompat ke section |

### 3.3 Aturan tema yandere / normal

| Hal | `data-theme="yandere"` (default) | `data-theme="normal"` |
|---|---|---|
| Palet | `--bg #0e0204`, `--panel #1c060bbd`, `--line #4a101a`, `--text #ffe3e3`, `--mute #c98a90`, `--acc/--warm/--c1 #ff2e4d`, `--cool #ff8a9b`, `--c2 #ffb3bd` | `--bg #0b0c0f`, `--panel #141519`, `--line #26282f`, `--text #eef0f4`, `--mute #8d929e`, `--acc #ff6a00`, `--cool #38bdf8`, `--warm #f5a623`, `--c1 #8b87ff`, `--c2 #22d3ee` |
| Font judul | Gochi Hand, h1 23px / h2 21px | h1 18px / h2 15px (`--head: var(--font)`) |
| Label `#temps` | Reenie Beanie 15.5px (mobile) / 27px (desktop), `#ff6a7c` | `.mute` 12px Roboto/system |
| Ornamen | `#hero`, `#drip`, `#whisper`, `.spill`, `.pool`, `.kolam`, splat kartu, lelehan `.bar`, stain tombol | **mati semua** (hero/drip/whisper/spill/pool display:none; loop rAF early-return saat `!yan()`) |
| Kartu | radius `6px 20px` | radius `16px` |
| Layout ≥900px | `main` grid 2 kol, `#hero` sticky, `#konten` 2 kolom | 1 kolom; ≥1200px `#konten` 3 kolom |
| Donut | `#ff1f3d`, `#a855f7`, `#ffa53d`, `#4a2a30` | `#ff6a00`, `#8b87ff`, `#22d3ee`, `#3f444f` |
| Copy | `data-y` + varian yandere (`Aman buatku ♥`, `Mau ninggalin aku? ♥`, dst.) | `data-n` + varian normal (`Optimal`, `Restart laptop?`, dst.) |

Aturan: `theme(t)` menulis `root.dataset.theme`, `localStorage.tema` (`try/catch`), glyph `#mode` (♥/☾), semua `h2[data-n]` (textContent diganti; **atribut `role/tabindex/aria-expanded/aria-controls` tetap**), `#say`, lalu `render(data)` — jadi `data` & `hist` wajib objek valid sebelum `theme()` dipanggil saat init. Font & gambar base64 tidak berubah antar tema.

### 3.4 Checklist screenshot per section (AC1 — 12 pasang, 390×844, tema yandere)

Bandingkan **struktur, tipografi, warna, posisi** — bukan angka (referensi pakai data dummy `rnd`, kita data server nyata). Ambil screenshot penuh + crop per blok.

| # | Blok | Yang dicek |
|---|---|---|
| 1 | header | ☰, `#av` 38px, "Dokuganryu" Gochi 23px, small, ⛶, ♥, drip menetes di bawah header |
| 2 | hero | maskot 58% lebar, `#say` acc 17px, `#since` 10.5px, EKG + hati, tetes |
| 3 | suhu | 4 kartu (CPU/GPU/SSD/FPS), `.big` 31px, label Reenie, `.bar` 8px + lelehan, splat kartu |
| 4 | memori | donut conic 120px + `%` 26px, 4 baris `.row` (Aplikasi/Cache/Buffer/Kosong), `#memTot` di kanan h2 |
| 5 | RAM | 2 kartu slot, `.big` warna `--cool`, bar, `.mute` "DDR5 12.9 GB" |
| 6 | core | 10 batang grid 5 kolom, label P1–P6 + E1–E4, bar 50px |
| 7 | daya | 6 kartu `.three`, `strong` 19px |
| 8 | grafik | 4 grid line, 3 polyline (CPU/GPU/SSD), label 90/70/50/30°C, `.axis`, `#legend`, `.pool` ombak |
| 9 | koneksi | 1 kartu `.card.row`: label kiri, status kanan |
| 10 | proses | 5 baris `.row` (nama kiri, `x% / y GB` kanan) |
| 11 | info | 1 baris Sumber (+ baris alamat kalau dibuka) |
| 12 | tombol | `.btns` 4 tombol (Segarkan primary), lebar/wrap sama; dialog `#dlg` (buka Restart) border acc 2px, `h3` Gochi 26px |

Plus 3 tambahan: `#nav` terbuka (5 tombol), tema normal (1 pasang header+suhu), `prefers-reduced-motion` (tanpa animasi, layout sama).

---

## 4. Spesifikasi komponen (CSS tambahan lengkap — tempel di akhir `<style>` referensi)

Semua aturan di bawah **tambahan**; CSS referensi disalin verbatim (F3).

### 4.1 `#connCard` (kartu Koneksi = tombol USB + status)

Markup:

```html
<h2 id="koneksi" data-n="Koneksi" data-y="Jangan putuskan aku"
    role="button" tabindex="0" aria-expanded="true" aria-controls="connCard"></h2>
<button type="button" class="card row" id="connCard" data-state="live">
  <span id="connModeLabel">Mode Wi-Fi</span><b id="conn" data-state="live">Aktif</b>
</button>
```

```css
#connCard{width:100%;min-height:44px;align-items:center;text-align:left;
  font:inherit;color:inherit;cursor:pointer}
[data-theme=yandere] #connCard{border-color:var(--line)}
#connCard:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
#connCard:active{transform:translateY(1px)}
#connCard:disabled{cursor:default;opacity:.9}
#connCard[aria-busy="true"] #conn{opacity:.7}
#conn[data-state="down"]{color:var(--acc)}
#conn[data-state="connecting"]{color:var(--warm)}
@media (prefers-reduced-motion:reduce){#connCard:active{transform:none}}
```

Perilaku (F11): klik → `POST /api/usb/connect` (token lama, `AbortController` 8 dtk, `usbBusy`, `aria-busy="true"`, `#conn` = "Menyambung…"); `ok:true` → `location.href='http://127.0.0.1:8765/'`; gagal → `#dlg` (judul "Koneksi USB", isi `error` verbatim, `#ok` = "Oke", tidak POST apa pun); localhost → `disabled`, label "Mode USB"+"Aktif".

### 4.2 Lipat 5 h2

```css
[hidden]{display:none!important}
h2[role=button]{position:relative;cursor:pointer;align-items:center;-webkit-user-select:none;user-select:none}
h2[role=button]::after{content:"";position:absolute;left:0;right:0;top:-10px;bottom:-9px}
h2[role=button][aria-expanded="false"]{opacity:.78}
h2[role=button]:focus-visible{outline:2px solid var(--acc);outline-offset:4px;border-radius:6px}
```

| h2 | `aria-controls` | Default | Key |
|---|---|---|---|
| `#koneksi` | `connCard` | terbuka | `lm-open-secConn` |
| `#hCores` | `cores` | terbuka | `lm-open-secCores` |
| `#hPower` | `power` | terbuka | `lm-open-secPower` |
| `#proses` | `procs` | **tertutup** (`hidden` statis) | `lm-open-secProc` |
| `#info` | `infoCard` | **tertutup** (`hidden` statis) | `lm-open-secDetail` |

`aria-expanded` di-set saat init dari `localStorage` (default di atas) sebelum render pertama. Klik h2 / Enter / Space → `setFold()` (satu fungsi: `aria-expanded` + `hidden` + simpan). `theme()` mengganti `textContent` h2 → atribut + listener di h2 tetap (plan #37), **jangan** taruh child element di h2 lipat (akan terhapus).

### 4.3 `#infoCard` (Detail perangkat + alamat)

```html
<h2 id="info" data-n="Detail perangkat" data-y="Semua tentangmu"
    role="button" tabindex="0" aria-expanded="false" aria-controls="infoCard"></h2>
<div class="card mute" id="infoCard" hidden>
  <span id="infoSrc">Sumber: LibreHardwareMonitor, 220 sensor</span>
  <div id="links"></div>
</div>
```

```css
#infoCard .row{font-size:12px}
#infoCard .row:last-child{border-bottom:0;padding-bottom:0}
#infoCard .row span:last-child{overflow-wrap:anywhere;text-align:right}
#infoCard .row span:first-child{flex:none}
```

Baris dari `/api/links` (F7, refresh 30 dtk + saat status koneksi berubah):
`<div class="row"><span>Wi-Fi</span><span>http://192.168.x.x:8765/ (ini)</span></div>` — label `Kabel` untuk `kind==='wired'`, `Wi-Fi` lainnya; `(ini)` hanya untuk `current`. Gagal fetch → `#links` kosong, tanpa error.

### 4.4 `#legend` (nilai terakhir + tooltip + label gap)

```css
#legend{display:flex;flex-wrap:wrap;gap:2px 10px}
#legend span{white-space:nowrap}
```

Format (persis referensi, spasi di akhir tiap span dipertahankan):
- default: `<span style="color:var(--c1)">● CPU 44° </span><span style="color:var(--c2)">● GPU 45° </span><span style="color:#f5a623">● SSD 39° </span>`
- saat pointer/touch di `#chart`: nilai titik terdekat (indeks dari `getBoundingClientRect()`), lalu teks ` · 21:04` (jam lokal dari `hist[i].t`, epoch detik ×1000).
- gap: tambahan teks `terputus N dtk` (N = selisih `t` di titik putus, dibulatkan) di akhir `#legend`.
- nilai `null` → `--`; `hist` kosong → `● CPU --° …`.

### 4.5 Kartu `#temps`, RAM, power, cores (nilai & teks)

Sumber nilai = output `adapt(snap)` (architecture-yandere §2): `bands{cpu,gpu,ssd,fps}`, `limits{cpu,gpu,ssd}`, `ssdDetail`, `memTot`, `ram[]`, `procs[]`, `power{}`, `cores[]`, `src`, `hot`, `crit`. `render(d)` tidak membaca snapshot mentah — kalau nama field beda, **architecture menang**.

| Elemen | Isi |
|---|---|
| `#temps` CPU | `d.cpu` °C; limit `batas {cpu.band_limits.critical}°`; detail `Daya {w} W, beban {load}%, core {core}°`; status band `hot`/`critical` → `Terlalu panas, sayang!` (yandere) / `Panas`, selain itu `Aman buatku ♥` / `Optimal` |
| `#temps` GPU | `d.gpu`; limit `throttle {gpu.band_limits.hot}°`; detail `Daya {gw} W, beban {gload}%, VRAM {vram}°`; status dari `gpu.band` |
| `#temps` SSD | `d.ssd`; limit `awas {storage.band_limits.hot}°`; detail `Sehat {life}%, {free_gb} GB kosong, R {read} W {write}` — bagian yang null dihilangkan (bukan "null") |
| `#temps` FPS | `d.fps` → `null` ⇒ `--`; `0` ⇒ `0 FPS`; `fps.band` `critical` → `Terlalu panas, sayang!` |
| bar `width` | `clamp(0,100,v)%`; bar RAM `v/85*100` di-clamp 0..100 |
| `#ram` | `Slot {n}`; `.big` warna `var(--warm)` kalau `slot.band` hot/critical else `var(--cool)`; `.mute` `{mem_type} {capacity_gb} GB` (fallback `—`) |
| `#cores` | 1 item per `cpu.cores[]` (bukan hardcode 10); label `P1..P6` lalu `E1..E(n-6)`; tinggi bar `clamp(0,100,temp)%`; teks `{Math.round(t)}°` |
| `#power` | 6 kartu: `Daya CPU` (`cpu.power`), `Clock` (`cpu.clock` GHz 2 desimal), `Tegangan` (`cpu.voltage` V 2 desimal), `Daya GPU` (`gpu.power`), `VRAM` (`gpu.temp_mem` °C), `Disk C:` (`system.disk_free_gb` GB); null → `--` |
| `#memTot` | `{used_gb.toFixed(1)} / {total_gb} GB` (nyata dari `memory.used_gb/total_gb`) |
| `#procs` | `system.top[]` → `.row` kiri `name`, kanan `.mute` `{cpu}% / {mem} GB`; kosong → 1 baris `—` |

### 4.6 Dialog `#dlg` — 4 pemakai, satu aksi terakhir

`#ok` menyimpan aksi terakhir (`restart` / `shutdown` / `none`); `#ok` cuma submit form `method="dialog"` (menutup) lalu jalankan aksi kalau ada. `showModal()` hanya kalau `!dlg.open` (plan #27).

| Pemicu | `#dt` | `#dp` | `#ok` |
|---|---|---|---|
| Restart (`data-ask`) | yandere `Mau ninggalin aku? ♥` / normal `Restart laptop?` | yandere `Kalau di-restart, aku nggak bisa lihat kamu...` / normal `Pekerjaan yang belum disimpan bisa hilang.` | `Restart` |
| Matikan (`data-ask`) | yandere `Mau ninggalin aku? ♥` / normal `Matikan laptop?` | yandere `Kalau di-matikan, aku nggak bisa lihat kamu...` / normal `Pekerjaan yang belum disimpan bisa hilang.` | `Matikan` |
| Alert kritis | yandere `Panas banget, sayang!` / normal `Suhu kritis` | `{label} {value}°C — batas kritis {limit}°C` | `Oke` |
| USB gagal | `Koneksi USB` | `error` verbatim / `Server tidak menjawab (timeout)` / `Sesi kontrol ditolak (token)` | `Oke` |
| Fullscreen ditolak | `Nggak bisa layar penuh` | `Browser ini menolak. Coba buka file-nya langsung di Chrome, atau pasang ke layar utama.` | `Oke` |

---

## 5. State matrix (wajib ada)

| Komponen | Loading | Empty / kosong | Error | Sukses |
|---|---|---|---|---|
| `#temps`/`#ram`/`#cores`/`#power` | sebelum sampel pertama: angka `--`, bar 0%, teks `Menunggu data…` | `system.top` kosong → `—`; `fps` null → `--` | nilai null → `--` (tanpa `NaN`/`undefined`); LHM mati → semua `--`, kartu Koneksi tetap "Aktif" kalau SSE hidup | angka + band dari `band_limits` |
| `#chart`/`#legend` | `hist` belum ada → 4 grid + 0 polyline, legend `--` | `hist` 1 titik → tanpa polyline (butuh ≥2), legend tetap isi | gap → polyline pecah + `terputus N dtk`; `t` mundur → urut, buang duplikat | 3 polyline (CPU/GPU/SSD) segmen kontigu |
| `#connCard` | `aria-busy="true"`, `#conn` = "Menyambung…", disabled | localhost → disabled, "Mode USB" + "Aktif" | gagal → `#dlg` isi error verbatim; kartu kembali aktif | `ok:true` → redirect `http://127.0.0.1:8765/` |
| `#infoCard` | `#infoSrc` tetap, `#links` kosong | `/api/links` gagal/kosong → hanya baris Sumber | tanpa `(ini)` kalau `current` null | 1–2 baris `.row` alamat |
| Lipat | n/a | `#procs`/`#infoCard` `hidden` statis saat init | `localStorage` diblok → state di memori, error 0 | `aria-expanded` + `hidden` sinkron, bertahan reload |
| `#say`/`#since` | `#say` langsung kalimat ke-0; `#since` mulai `Udah 0 menit 0 detik…` | — | — | rotasi 2.2–6 dtk; hot → kalimat panas; critical → dialog sekali per kejadian |

---

## 6. Copy deck (dikunci)

Referensi verbatim: 25 kalimat `#say` (baris 183), 31 kalimat `#whisper` (baris 200-201), judul `h1` "Dokuganryu", `h2` `data-n`/`data-y` (baris 123–147), tombol `Segarkan`, `Jeda`/`Lanjut`, `Restart`, `Matikan`, `Batal`, `Oke`, `Koneksi USB`, `Layar penuh`, `Ganti tema`, `Menu`, `Mode USB`, `Mode Wi-Fi`, `Aktif`, `Menyambung…`, `Terputus`, `Aman buatku ♥`, `Optimal`, `Terlalu panas, sayang!`, `Panas`, `Main sama siapa? Aku nunggu.`, `Menunggu game / aplikasi 3D`, `Aplikasi`, `Cache`, `Buffer`, `Kosong`, `Daya CPU`, `Clock`, `Tegangan`, `Daya GPU`, `VRAM`, `Disk C:`, `Sumber: LibreHardwareMonitor, 220 sensor`, `Udah {m} menit {s} detik kamu sama aku. Aku hitung.`, `Balik sini... ♥`, `Dari mana aja? Aku nungguin...`, `terputus {N} dtk`.

Baru (di luar referensi, wajib): `Menunggu data…`, `Sesi kontrol ditolak (token)`, `Server tidak menjawab (timeout)`, `{label} {value}°C — batas kritis {limit}°C`, ` (ini)`, `Kabel`.

---

## 7. Aksesibilitas (checklist)

1. `#connCard`, `#pause`, `[data-ask]`, `.btns .primary`, `#menu`, `#full`, `#mode` = `<button>` asli → Enter/Space gratis. `#mode` `aria-label="Ganti tema"`.
2. 5 h2 lipat: `role="button" tabindex="0" aria-expanded aria-controls`, Enter/Space, fokus terlihat (§4.2). 4 section inti (`#suhu`, memori, RAM, `#grafik`) **tanpa** `aria-expanded`/`role`.
3. `#conn` `data-state` + teks (bukan warna saja). `#connCard[aria-busy]` saat request.
4. Ornamen `aria-hidden="true"` (`#whisper`, `#drip`, `#ekg`, `.spill`, `.pool`, `.kolam`); `#av` `alt=""`.
5. Kontras semua teks ≥4.5:1 di dua tema (tabel §2).
6. Target: `.btns` 44, header 44 (≤600px via `::after`), `#connCard` min-height 44, h2 lipat ≈44 (via `::after`), `#nav button` 42 → `::after` 44.
7. `prefers-reduced-motion:reduce` → CSS mati + loop rAF `calm`/`diam` berhenti (plan #49); tidak ada state yang hanya disampaikan lewat animasi.
8. `#dlg` native `<dialog>` (focus trap + Esc bawaan); `#ok` hanya menjalankan aksi terakhir.
9. `#legend` diperbarui tiap tick — bukan live region (jangan `aria-live`); angka sudah ada di kartu.

---

## 8. Responsif (breakpoint, ikut referensi)

| Lebar | Perilaku |
|---|---|
| ≤600px | header pad `7px 12px`, `#av` 38px, tombol header `6px 12px` (34px + expander 44), `main` pad `0 10px 6px`, `#temps` 2 kol gap 7, `.big` 31px, `#say` 17px `margin-top:-30px`, `#since` 10.5px, `#ekg` viewBox `0 22 400 76`, `#drip` 90px, `#whisper` 90 span, `.pool` 72px |
| 601–899px | aturan desktop dasar: `#drip` 52px, `#say` 22px, `#since` 13px, `main` pad 14px, `.big` 40px |
| ≥900px | `body` max 1360px, `main` grid 2 kol (`#hero` sticky `top:96px` + `.kolam` 175px), `#konten` `column-count:2`, `.blok{break-inside:avoid}`, `h2` margin-top 6px |
| ≥1200px | `[data-theme=normal] #konten{column-count:3}` |

Header 390px: fixed `☰` 40 + `#av` 38 + `⛶` 40 + `♥` 40 + gap 4×10 + pad 24 = 222px → `h1` ≈ 168px (estimasi CSS; "Dokuganryu" 23px Gochi ≈ 110px, small ≈ 125px → muat). QA ukur nyata.

---

## 9. Di luar spec ini

Tidak boleh diubah: file referensi di `C:\Ouput Shiro\Monitoring\Design\`, `config.json`, `server.py` (kecuali B2 disetujui), `dashboard.v3-backup.html`, `preview/`, `logs/`, `*.bat`, `stop.py`, `test_fps.py`, `.venv/`, `kabel-adb.ps1`, semua `docs/*` sprint lama.
Tidak boleh ditambah: elemen visual baru, chevron, toast, badge, font weight lain, CDN, library, efek baru di luar referensi. `dashboard.v4-pre-yandere.html` = backup F0 (boleh dibuat, tidak diedit).

---

## 10. Risiko & catatan (baca sebelum Fase 3)

1. ~~Roboto tidak di-embed~~ **SELESAI**: dikonfirmasi architecture-yandere §0/§2.1/§3.3 — `@font-face` = 2 (Gochi Hand, Reenie Beanie), Roboto tidak di-embed, `--font` tetap. Plan D2 sudah direvisi (r1).
2. ~~`dimms[]` tidak punya metadata~~ **SELESAI**: architecture §3.1 — `temp` dari `dimms[].temp` (fallback `slots[].temp`), `label`/`band` dari `slots[]` via `slot`. Terverifikasi ke data nyata.
3. ~~`t` detik~~ **SELESAI**: architecture §1.3/§3.2 — `res.history`, `t` int epoch detik, ambang `max(2.5×median, 5)` detik, label `terputus N dtk`.
4. **`[hidden]{display:none!important}` wajib** (S6) — tanpa itu `#connCard`/`#cores`/`#power` tidak bisa dilipat (display author menang).
5. **`theme()` menghapus child h2** (`h.textContent=…`) → h2 lipat tanpa child; `aria-expanded`/`role`/`tabindex` aman (atribut). Jangan taruh span di h2 lipat.
6. **`#connCard` border yandere** beda tanpa override S3 (hanya border-color; background splat ikut `.card` 0,3,0).
7. **`stain()` jalan di semua `<button>`** → `#connCard` ikut dapat `--b/--z/--p`; tidak berpengaruh visual (aturan `.card` lebih spesifik) tapi klik kartu memunculkan splat — perilaku referensi, biarkan.
8. **`h2[role=button]::after` bawah -9px** menimpa 9px atas kartu di bawahnya → klik 9px itu men-toggle lipat, bukan kartu. Kartu tidak punya kontrol di 9px teratas (border+padding) → aman; QA jangan kira bug.
9. **Header 390px** angkanya estimasi CSS (§8); AC1 bukti = screenshot berdampingan + `getBoundingClientRect` per blok (bukan `scrollWidth` halaman — lihat #12).
10. **`#connModeLabel`** = "Mode USB" saat `isLocalHost()` atau `links.current.kind==='wired'`; `#conn` tidak pernah "Dijeda" (plan #23) — "Dijeda" hanya label tombol `#pause`.
11. **`#secDetail` lama → `#info`** untuk key `lm-open-secDetail` (S15); QA cek persist pakai nama key lama, bukan `lm-open-secInfo`.
12. **`docSW` 409 di viewport 390 = paritas, bukan bug** (diukur Kaze: dashboard baru **dan** file referensi sama-sama 409; sumbernya `#whisper` fixed 160 span, referensi memang tanpa `overflow-x:hidden`). Jangan jadikan `documentElement.scrollWidth <= innerWidth` gate untuk sprint ini — gate-nya: `#whisper` tetap `display:none` di tema normal, dan tidak ada elemen konten (header/hero/kartu/tombol) yang melewati 390. Ukur di 390 asli (`mobile:false`/DevTools device mode) — `mobile:true` memberi `innerWidth` 426.
13. **Status build**: `dashboard.html` sudah diganti Kaze (810 baris, 252 KB) dan markup/id/CSS tambahan §4 sudah terpasang (`[hidden]!important` :108, `#connCard` :109-113, h2 `role=button` 5 buah, `#connCard`/`#infoCard`/`#links` ada). Sisa untuk QA: §3.4 (12 pasang screenshot — Kaze catat emulasi 390 memberi `innerWidth` 426, QA ukur ulang), gap saat server dimatiin 10 dtk, fullscreen nyata, redirect USB dengan HP (architecture §7.9).
