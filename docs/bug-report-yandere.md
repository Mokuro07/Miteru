# QA REPORT — Adopsi UI "yandere" ke Monitor Suhu Laptop

Tanggal uji : 23 Des 2026, 17:40–18:10 WIB
Mesin       : Dokuganryu (Windows 11, LHM 127.0.0.1:8085, server 127.0.0.1:8765)
Kode diuji  : `dashboard.html` (17:31, 257.811 B), `server.py` (13:43, 83.127 B)
Referensi   : `C:\Ouput Shiro\Monitoring\Design\monitoring-yandere (10).html`
Viewport    : 390×844 (CDP `Emulation.setDeviceMetricsOverride`, dpr 1), URL `http://192.168.100.20:8765/` (mode Wi-Fi) dan `file:///…/monitoring-yandere (10).html` untuk referensi
Skala       : Critical / Major (=Medium) / Minor (=Low) / Info

---

## 0. Verdict AC

| # | Kriteria | Verdict | Bukti kunci |
|---|---|---|---|
| 1 | 390×844 tampilan sama dengan referensi (screenshot per section) | **LULUS (1 beda kecil)** | 12 screenshot live + 11 referensi di `docs/evidence/yandere-*.png`; computed style cocok (warna, font, radius, grid). Beda: `h1 small` lebih panjang → header 71px vs 55px (R-5). |
| 2 | Tidak ada data palsu (`rnd`/`Math.random`) | **LULUS** | Angka UI = `/api/live` (CPU 48≈50, GPU 46≈46.1, SSD 39=39, RAM 49.5/52.0, 10 core, 5 proses, 62% memori). Semua `Math.random` di file hanya ornamen (darah, bisikan, EKG, ombak). |
| 3 | Grafik 60 menit dari `/api/history`; putus → garis putus + label | **LULUS** | 60 titik dari `/api/history` (`cpu/gp/ss`); server dimatikan 29 dtk → `#chart` 3 → **6 polyline**, legend `… terputus 29 dtk`, `gapSec=29`. |
| 4 | SSE jalan; gagal → fallback polling; status di kartu Koneksi berubah | **LULUS (rate fallback lebih lambat)** | SSE `readyState=1`; kill server → `Terputus` **2.96 dtk**; hidup → `Aktif` **0.05 dtk**; `/api/stream` diblokir → polling jalan (4 `/api/live`/10 dtk), status `Aktif`, 0 error. |
| 5 | Segarkan / Jeda / Restart / Matikan jalan (dialog utk 2 terakhir) | **GAGAL SEBAGIAN** | Jeda/Lanjut, Restart (dialog → uptime reset 1553→2), Matikan (dialog) jalan. **Segarkan tidak punya handler** → tidak ada request apa pun. |
| 6 | Fullscreen masuk/keluar; tema yandere ⇄ normal; tersimpan setelah reload | **LULUS** | `#full` klik nyata → `fullscreenElement` ada, aria `Keluar layar penuh`; klik lagi → keluar, aria balik. `#mode` → `data-theme=normal`, `localStorage.tema=normal`, h2 berubah, reload tetap normal; balik yandere tersimpan. |
| 7 | Kartu Koneksi bisa ditekan → `/api/usb/connect`, pesan error jelas | **LULUS** | `#connCard` = `<button>` enabled di Wi-Fi (`Mode Wi-Fi | Aktif`); klik → dialog `Koneksi USB` / `HP belum terdeteksi`; status balik `Aktif`. |
| 8 | Menu ☰ buka nav 5 tautan ke section benar | **LULUS (offset meleset 71px)** | ☰ → `#nav.open`, 5 tombol (Suhu/Grafik/Koneksi/Proses/Info); klik → scroll, semua target terlihat di viewport (`elTop` 161/260/581/682/729 dari 844). |
| 9 | Tanpa error konsol; tanpa CDN eksternal | **LULUS** | `window.__errs = []` setelah lipat, tema, nav, jeda, fullscreen, USB, kill/restart server; `performance.getEntriesByType('resource')` 6 entri semua same-origin; tak ada `<link>`; font base64. |

**Tidak ada temuan Critical.**

---

## 1. Temuan

- `[Severity: Major] - dashboard.html:178 (.btns .primary "Segarkan") - Tombol tidak punya event handler sama sekali (hanya ada di CSS + markup; tidak ada onclick/addEventListener untuknya di seluruh file). Klik tidak memicu request apa pun → AC5 gagal sebagian. - Tambah handler: pull() + pullHist() + refreshLinks() (dan reset backoff), mis. document.querySelector('.btns .primary').onclick = () => { if (paused) return; pull().then(pullHist); refreshLinks(); };`
- `[Severity: Minor] - dashboard.html:196 (nav scroll) - scrollTo pakai el.offsetTop - 90, padahal offsetParent #suhu/#grafik/… adalah MAIN (bukan body): offsetTop = posisi absolut − 71px. Section mendarat 161px dari atas (bukan 90px); Koneksi/Proses/Info mentok di maxScroll 1475 sehingga target di 581/682/729px dari atas (masih terlihat, tapi bukan "di atas"). - Ganti ke const y = el.getBoundingClientRect().top + scrollY - 90; scrollTo({top:y, behavior:'smooth'}).`
- `[Severity: Minor] - dashboard.html:478 (onLive) - onLive() selalu set sseOk = true, termasuk saat data datang dari polling (pull()). Saat /api/stream gagal/diblokir: es = null tapi sseOk = true, lalu tick() masuk cabang SSE (probe tiap 5 dtk) → laju polling jadi ~2,5–5 dtk (4 /api/live per 10 dtk), bukan 1 dtk seperti kontrak polling. - Set sseOk hanya di handler 'sample' EventSource (bukan di onLive), atau tambahkan parameter fromSSE.`
- `[Severity: Minor] - dashboard.html:493-506 (onFail/probe) - Status "Terputus" baru muncul 2.96 dtk setelah server dimatikan (plan Q3 target ≤2 dtk). EventSource onerror → closeES → onFail baru terpicu setelah ~2.5 dtk; pemulihan cepat (0.05 dtk). - Panggil onFail() langsung di es.onerror (sudah) dan pertimbangkan watchdog umur sampel seperti revisi koneksi (3×POLL) supaya batas atas ≤2 dtk.`
- `[Severity: Minor] - dashboard.html:485 (h1 small) - Sesuai plan D15, subtitle diisi snap.cpu.name → "13th Gen Intel Core i5-13450HX" (2 baris di 390px) sehingga header 71px vs referensi 55px (referensi: "Intel Core i5-13450HX", 1 baris). Bukan bug fungsional, tapi beda visual dari referensi. - Kalau mau identik: potong prefix "13th Gen " atau pakai teks referensi saat width < 420px.`
- `[Severity: Info] - dashboard.html:552 (buildHist) - Grafik menampilkan 60 titik terakhir (~60–95 dtk), bukan 60 menit; ini sesuai plan D3/D10 dan kontrak `hist` referensi (60 titik). Sumber data tetap `/api/history` 60 menit. Dicatat supaya tidak dikira salah.`
- `[Severity: Info] - dashboard.html CSS ornamen - document.documentElement.scrollWidth 409 > innerWidth 390 di LIVE **dan** di REFERENSI (409) → overflow horizontal berasal dari ornamen referensi, bukan regresi.`

---

## 2. Bukti mentah

### AC1 — live vs referensi (390×844)

Computed style (dipilih, live vs ref):

| Elemen | Properti | Live | Referensi |
|---|---|---|---|
| header | height | 71px | 55px |
| header | bg / color / padding | rgb(14,2,4) / rgb(255,227,227) / 7px 12px | sama |
| h1 | font / size | "Gochi Hand", cursive / 23px | sama |
| #av | 38×38, radius 12 | ✓ | ✓ |
| #mode / #full / #menu | bg rgb(51,6,14), radius 12px | ✓ | ✓ |
| #temps | grid | 174px 174px | 174px 174px |
| #temps .card | bg / radius / padding | rgba(28,6,11,.74) / 6px 20px / 8px 10px | sama |
| #temps .big | size / color / bg-clip | 31px / transparent / rgb(255,234,234) | sama |
| h2 | font / size / color | Gochi 18px / rgb(255,46,77) | sama |
| .card.mem | 355×233, radius 6px 20px | ✓ | ✓ |
| #ram | grid 172.5px 172.5px | ✓ | ✓ |
| #cores | grid 5 kolom 58.6px | ✓ | ✓ |
| #power | grid 113px ×3 | ✓ | ✓ |
| #chart | 293×130 | ✓ | ✓ |
| #legend | 325×17, 12px, rgb(201,138,144) | ✓ | ✓ |
| .btns button | 91×42, bg rgb(163,7,26), radius 12px | ✓ | ✓ |

Teks header & kartu (innerText):
```
ref : h1 small "Intel Core i5-13450HX"  (h=16px)
live: h1 small "13th Gen Intel Core i5-13450HX" (h=32px)
ref : card0 "CPU | 47 °C | Aman buatku ♥, batas 100° | Daya 8 W, beban 6%, core 42°"  (h=124)
live: card0 "CPU | 56 °C | Aman buatku ♥, batas 100° | Daya 40 W, beban 38%, core 57°" (h=138, teks lebih panjang → wrap)
```
h2 (urutan & isi sama di keduanya): Suhu tubuhmu ♥ · Isi kepalamu · Ingatan tentang kita · Detak jantungmu · Tenagamu buat aku · Aku selalu mencatat... · Jangan putuskan aku · Siapa yang rebut perhatianmu? · Semua tentangmu

Screenshot (390×844): `docs/evidence/yandere-ref-{header,hero,suhu,mem,ram,cores,power,grafik,koneksi,proses,btns}.png` dan `docs/evidence/yandere-live-{header,hero,suhu,mem,ram,cores,power,grafik,koneksi,proses,info,btns}.png`, plus `yandere-ref-390.png`, `yandere-live-top-390.png`.
Referensi tidak punya `#infoCard` (elemen info-nya `.card.mute`) — di live `#infoCard` = `.card.mute` + baris alamat `#links` di dalamnya.

### AC2 — data asli (bukan rnd)

```
/api/live  : cpu 50, gpu 46.1, ssd 39, ram dimms [49.5, 52], used 16.1/25.8, lhm_sensors 220
UI         : cpu 48 °C, gpu 46 °C, ssd 39 °C, ram ["49.5°C","52.0°C"], memPct 62%, memTot "16.0 / 25.8 GB", info "Sumber: LibreHardwareMonitor, 220 sensor"
cores UI   : 43,46,45,46,40,46,45,45,44,45   (label P1–P6, E1–E4)
cores live : 43,46,45,47,44,47,45,45,45,44   (selisih 1–3° = UI memakai sampel sebelumnya)
power UI   : Daya CPU=22 W, Clock=4.52 GHz, Tegangan=0.94 V, Daya GPU=9 W, VRAM=54 °C, Disk C:=70 GB
procs UI   : python.exe 9%/2.5 GB, MsMpEng.exe 4%/2.0 GB, Hermes.exe 2%/2.6 GB, Hermes.exe 1%/0.6 GB, python.exe 1%/0.2 GB
procs live : python.exe 8.7%/2.5GB, MsMpEng.exe 4.4%/2GB, Hermes.exe 1.9%/2.6GB, Hermes.exe 1.2%/0.6GB, python.exe 1.2%/0.2GB
```
`grep -o "Math\.random" dashboard.html | wc -l` → 18 hit di 12 baris, semuanya di fungsi ornamen (`splat`, `drip`, `leleh`, `ombak`, `kolam`, `ganti`, `whisper`, `jatuh`); tidak ada di `adapt()`/`render()`/`drawChart()`/`buildHist()`.

### AC3 — grafik + gap jujur

Sebelum kill: `polylines 3`, `histT 60`, legend `● CPU 56° ● GPU 50° ● SSD 39°`.
Server dimatikan (pid 30880) 12 dtk, dinyalakan lagi (pid 16844), tunggu 1 tick `pullHist`:
```
histLen 60, polylines 6, gapSec 29,
legend "● CPU 61° ● GPU 50° ● SSD 40° terputus 29 dtk"
deltas histT > 2 dtk: [3, 29, 3]
/api/history: len 3600, deltas in last 60: [3, 2, 2, 2, 29, 3]
```
→ 3 seri × 2 segmen = 6 polyline (garis benar-benar putus di gap 29 dtk) + label `terputus 29 dtk` di `#legend`.

### AC4 — SSE, fallback, status

```
SSE aktif   : sseOk true, es.readyState 1
kill server : (2.53 Aktif) (2.73 Aktif) (2.96 Terputus) → state=down, conn="Terputus"
server hidup: (0.05 Aktif) → state=live, conn="Aktif"
/api/stream diblokir (CDP setBlockedURLs) + reload:
  t0 {"conn":"Aktif","sseOk":true,"es":null}
  t1 {"conn":"Aktif","sseOk":true,"es":null,"errs":[]}
  req dalam 10 dtk: live ×4, history ×3, links ×2
```
Kartu Koneksi: `<button id="connCard" class="card row">` teks `Mode Wi-Fi | Aktif` → saat putus `Terputus` (data-state=down) → kembali `Aktif`.

### AC5 — tombol

```
Segarkan : performance resource count 20 → 20 setelah klik (tidak ada request)   ← TIDAK JALAN
Jeda     : txt "Lanjut", paused true  → klik lagi: txt "Jeda", paused false
Restart  : dialog open, dt "Mau ninggalin aku? ♥", dp "Kalau di-restart, aku nggak bisa lihat kamu...", ok "Restart"
           Batal → dialog close. OK → /api/health {samples:1, uptime_s:2} (sebelumnya uptime_s 1553)
Matikan  : dialog open, dp "Kalau di-matikan, aku nggak bisa lihat kamu...", Batal → close (tidak dikonfirmasi)
errs     : []
```

### AC6 — fullscreen + tema

```
#full (klik mouse nyata via CDP, setelah Emulation.setFocusEmulationEnabled):
  sebelum: fs false, aria "Layar penuh"
  klik    : fs true,  aria "Keluar layar penuh"
  klik    : fs false, aria "Layar penuh"
(tanpa focus-emulation, requestFullscreen ditolak → handler menampilkan dialog "Nggak bisa layar penuh / Browser ini menolak…", tanpa error konsol)

tema:
  awal   : data-theme yandere, #mode "♥", localStorage.tema "yandere", h2 "Suhu tubuhmu ♥"
  klik   : data-theme normal,  #mode "☾", localStorage.tema "normal",  h2 "Ringkasan suhu", body bg rgb(11,12,15)
  reload : data-theme normal, localStorage.tema "normal"
  klik   : balik yandere, localStorage.tema "yandere"
```

### AC7 — kartu Koneksi = tombol USB

```
sebelum : {"conn":"Aktif","mode":"Mode Wi-Fi","disabled":false,"state":"live"}
klik    : (mousePressed/mouseReleased di koordinat #connCard)
hasil   : dlgOpen true, dt "Koneksi USB", dp "HP belum terdeteksi"
          conn "Aktif", state "live", aria-busy null, errs []
```
Server: `POST /api/usb/connect` → `{"ok":false,"state":"none","serial":null,"adb_found":true,"error":"HP belum terdeteksi"}` (dicek juga via curl).

### AC8 — nav ☰

```
awal: open false, n 5
klik ☰: open true, items ["Suhu","Grafik","Koneksi","Proses","Info"]
klik tiap tautan (tunggu 1.4 dtk):
  Suhu    scrollY 257  elTop 161  visible true
  Grafik  scrollY 1475 elTop 260  visible true
  Koneksi scrollY 1475 elTop 581  visible true
  Proses  scrollY 1475 elTop 682  visible true
  Info    scrollY 1475 elTop 729  visible true
offsetTop: suhu 347 (abs 418), grafik 1664 (abs 1735), koneksi 1985 (abs 2056), proses 2086 (abs 2157), info 2133 (abs 2204)
maxScroll 1475 → 3 section terakhir mentok di dasar halaman (selisih offsetTop vs absolut = 71px, offsetParent = MAIN)
```

### AC9 — konsol & jaringan

```
window.__errs = []  setelah: lipat hCores/proses, ganti tema 2×, nav, Jeda/Lanjut, fullscreen, USB, kill/restart server, /api/stream diblokir
performance resources: 6 entri, semua same-origin (filter non-origin → [])
grep "<link" dashboard.html → 0
grep -o "https\?://[^\"' )]*" → hanya http://www.w3.org/2000/svg (namespace SVG) dan http://127.0.0.1:8765/
@font-face: 2 (Gochi Hand, Reenie Beanie) src data:font/woff2;base64
```

---

## 3. Yang TIDAK bisa diuji di mesin ini (jujur)

- **HP sungguhan / adb reverse**: tidak ada perangkat tersambung → klik kartu Koneksi hanya diuji sampai pesan "HP belum terdeteksi" (error verbatim dari server). Redirect ke `http://127.0.0.1:8765/` setelah `adb reverse` sukses **belum teruji**.
- **Fullscreen di HP / iOS Safari**: diuji di Chromium headless 390×844 dengan `Emulation.setFocusEmulationEnabled` (berhasil masuk/keluar); perilaku iPhone Safari (tanpa Fullscreen API) belum teruji.
- **Mode normal (tema terang) tampilan penuh**: hanya dicek data-theme, warna body, teks h2, dan persistensi; perbandingan screenshot tema normal vs referensi tidak dilakukan (referensi default yandere).
- **`prefers-reduced-motion`**: tidak diemulasikan.
- **Performa di HP nyata** (banyak rAF + filter SVG): hanya diukur di Chromium desktop-headless; tidak ada FPS/CPU HP nyata.

---

## 4. Catatan

- Server sempat mati sebelum pengujian (proses 13:52 hilang) — QA menyalakan ulang dengan `.venv\Scripts\python.exe server.py` (pid 16844, log `logs/srv-live.log`).
- State localStorage di profil browser QA: `tema=yandere` (default), lipat kembali ke default (proses/info tertutup, cores/power/koneksi terbuka).
- Rekomendasi sebelum tutup: perbaiki R-1 (Segarkan) — satu-satunya item yang membuat AC5 gagal; R-2..R-5 opsional.

---

# RONDE 2 — uji ulang fix ronde 1 (23 Des 2026, 18:20–18:40 WIB)

Kode diuji: `dashboard.html` (18:19, 259.733 B). `server.py` tidak berubah (13:43). Server dijalankan QA (pid 35532, `lhm:true`). Viewport 390×844, tab **visible** (`document.hidden=false`, `Page.bringToFront`) sesuai catatan watchdog.

## Verdict ulang

| Item | Status | Bukti |
|---|---|---|
| Y1 Segarkan ada handler | **DONE** | klik → `Menyegarkan…` (busy=1) → request `live/history/links` (resource 43→46) → `Tersegarkan ✓`; saat Jeda → `Dijeda — tekan Lanjut` lalu balik `Segarkan`. |
| Y2 buildHist 60 bucket 1 menit | **DONE** | `histT.length=60`, `histT[59]-histT[0] = 59 menit`, 60 bucket non-null. |
| Y3 offset nav | **DONE** | klik "Suhu" → `elTop = 90` (dulu 161). Grafik/Koneksi/Proses/Info tetap mentok `maxScroll 1459` (target di 260/581/682/729, semua terlihat). |
| Y4 sseOk hanya dari SSE | **DONE** | `/api/stream` diblokir → `sseOk=false`, `es=null`, polling `/api/live` **13×/10 dtk** (dulu 4×/10 dtk). **Tapi muncul R2-2 (loop reconnect SSE).** |
| Y5 watchdog sseStaleCheck | **DONE** | kill server (tab visible) → `Terputus` pada **1576 ms** (dulu 2960 ms); pulih `Aktif` < 1 dtk. |
| Y6 subtitle 1 baris | **DONE** | `h1 small` = `Intel Core i5-13450HX` (tinggi 16 px), `header` = **55.3 px** (sama dengan referensi 55 px). |
| AC5 | **LULUS** | Segarkan + Jeda/Lanjut + Restart (dialog) + Matikan (dialog) semua jalan. |
| AC3 | **GAGAL SEBAGIAN (regresi R2-1)** | garis putus OK (6 polyline, 2 bucket null), **label `terputus N dtk` hilang** (`gapSec = null`). |

## Temuan ronde 2

- `[Severity: Major] - dashboard.html:378-400 (drawChart) - drawChart belum ikut model bucket: gap dihitung dari selisih histT[i]-histT[i-1] dengan thr = max(2.5×med, 5). Karena histT sekarang selalu berjarak 60 dtk (med=60 → thr=150), dt > thr tidak pernah benar → gapSec selalu null → label "terputus N dtk" di #legend tidak pernah muncul walau ada bucket null. Regresi dari ronde 1 (AC3: "garis putus + label"). - Hitung gap dari deretan bucket null: mis. hitung panjang run null (×60 dtk) → gapSec = run×60 (atau 60×run + sisa), lalu legendHtml sudah otomatis menampilkan "terputus N dtk". Alternatif: thr = 1,5 × jarak bucket (90 dtk) dan deteksi bucket null berurutan.`
- `[Severity: Major] - dashboard.html:532 + 551-571 (es.onerror → schedule(0) → tick → startSSE) - Saat /api/stream gagal/diblokir, EventSource dibuat ulang tanpa backoff: onerror → closeES → onFail → schedule(0) → tick → startSSE → error lagi → … Hasil ukur: **211 request `/api/stream` dalam ~15 dtk (±14/dtk)** saat stream diblokir, sementara polling /api/live jalan normal. Di HP ini berarti koneksi TCP dibuka-tutup terus (boros baterai + log server). - Beri jeda minimum antar percobaan SSE (mis. simpan sseFailAt; startSSE hanya kalau Date.now()-sseFailAt > BACKOFF[min(tries-1,4)] atau ≥ 2–5 dtk), atau hitung gagal berturut-turut dan berhenti mencoba SSE setelah N kali (cukup polling). Jangan panggil schedule(0) dari es.onerror.`

## Bukti mentah ronde 2

```
halaman (390x844, LAN IP, tab visible):
{"hidden":false,"vis":"visible","iw":390,"headerH":55.3,"h1small":"Intel Core i5-13450HX","h1smallH":16,"h1smallW":161,
 "refreshBtn":true,"refreshText":"Segarkan","histLen":60,"histT0":1798021860,"histT59":1798025400,"histSpanMin":59,
 "histNonNull":60,"polylines":3,"legend":"● CPU 69° ● GPU 53° ● SSD 43°","conn":"Aktif","sseOk":true,"es":1}

Y1 Segarkan:
sebelum: 43
saat klik: {"txt":"Menyegarkan…","busy":"1"}
sesudah:  {"count":46,"last":["live","live","history","links"],"txt":"Tersegarkan ✓","busy":"1"}
saat paused: {"txt":"Dijeda — tekan Lanjut","paused":true} → setelah 1.6s {"txt":"Segarkan"}

Y3 nav:
{'nav': 'Suhu', 'scrollY': 312, 'elTop': 90, 'visible': True}
{'nav': 'Grafik', 'scrollY': 1459, 'elTop': 260, 'visible': True}
{'nav': 'Koneksi', 'scrollY': 1459, 'elTop': 581, 'visible': True}
{'nav': 'Proses', 'scrollY': 1459, 'elTop': 682, 'visible': True}
{'nav': 'Info', 'scrollY': 1459, 'elTop': 729, 'visible': True}
maxScroll 1459

Y5 kill server (pid 38384):
log: [["Terputus",1576],["Menyambung…",1587],["Terputus",2588],["Menyambung…",3411], ...]
conn "Terputus", state "down"

Y2 + gap (server mati ±3,5 menit: 18:31:10 → 18:35:17, lalu reload):
{"conn":"Aktif","histLen":60,"nonNull":58,"nullIdx":[56,57],"polylines":6,
 "legend":"● CPU 48° ● GPU 49° ● SSD 42°","gapSec":null,"histSpanMin":59,"sseOk":true,"es":1}
→ 6 polyline (garis putus di 2 bucket null) TAPI tanpa label "terputus N dtk".
Screenshot: docs/evidence/yandere-r2-gap.png

Y4 + R2-2 (/api/stream diblokir via CDP setBlockedURLs, reload, 10 dtk):
t0 {"conn":"Aktif","sseOk":false,"es":null}
req 10 dtk: Counter({'stream': 211, 'links': 13, 'history': 13, 'live': 13})
t1 {"conn":"Aktif","sseOk":false,"es":null,"errs":[]}
unblock → {"conn":"Aktif","sseOk":true,"es":1}

Regresi lain (setelah reload, collector error aktif):
load:  {"conn":"Aktif","histLen":60,"polylines":6,"errs":[],"theme":"yandere","headerH":55.3}
fold:  {"coresHidden":true,"procsHidden":false,"procsRows":5}
tema:  {"theme":"normal","ls":"normal"} → balik yandere
usb:   {"dlg":true,"dt":"Koneksi USB","dp":"HP belum terdeteksi"}
errs:  {"errs":[]}
```

## Kesimpulan ronde 2

Y1–Y6 semuanya terpasang dan bekerja; AC5 sekarang **LULUS**, AC1 (header 55.3 px) makin dekat ke referensi. Dua Major baru: **R2-1** label gap hilang di grafik bucket (AC3 turun jadi gagal sebagian) dan **R2-2** loop reconnect SSE tanpa backoff (211 request/15 dtk). Keduanya perbaikan kecil di `drawChart()` dan `es.onerror`/`startSSE()`.
