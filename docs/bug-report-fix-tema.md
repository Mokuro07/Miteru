# QA REPORT — Perbaikan 2 bug tema (lipat numpuk + knob bar RAM)

Tanggal uji : 27 Des 2026, 03:45–03:55 WIB
File diuji  : `C:\Ouput Shiro\Monitoring\Project\dashboard.html` (27 Des 03:42, 718.760 B)
Server      : `http://127.0.0.1:8765` (pid 2900, `.venv\Scripts\python.exe -u server.py`), file yang disajikan **identik** dengan disk (`cmp` → `SERVED == disk`)
Referensi   : `docs/brief-fix-tema-lipat-knob.md`
Viewport    : 390×844, Chromium (CDP), tab visible (`document.hidden=false`, `Page.bringToFront`) untuk uji kanvas; fallback `performance.now()` diuji terpisah dengan memaksa `document.timeline.currentTime = 0`
Skala       : Critical / Major / Minor / Info

---

## 0. Verdict AC

| AC | Kriteria | Verdict | Bukti kunci |
|---|---|---|---|
| AC1 | Lipat "CPU per core" → kanvas dekorasi hilang, tidak numpuk; buka lagi → balik | **LULUS** | `main > canvas`: `display:block` (355×256) → lipat `display:none`, `getBoundingClientRect().height = 0` → buka lagi `display:block` 355×256. `overlapWithHPower:false`. Screenshot `fixtema-cores-folded-hpower.png` (tidak ada sisa gambar di bawah heading "Beban & daya"). |
| AC2 | Tema non-yandere: bar `#ram` punya `--batas` ≈ lebar isian; knob sampai ujung | **LULUS** | normal: `--batas 72.1176% / 77.4118%` vs fill `72.1176% / 77.4118%`; glass: `72.3529% / 77.6471%` = fill; cyber: `72.3529% / 77.6471%` = fill; sakura: `72.3529% / 77.6471%` vs fill `72.3529% / 78%`. Animasi `::after` = `k-jalan` (+`k-apung`/`k-ayun`). Screenshot knob di ujung: `fixtema-ram-knob-end.png`. |
| AC3 | Bar `#temps` benar: `--batas` ≈ isian, `--jam` berubah tiap render | **LULUS** | normal: `--batas 74% / 62.2% / 44%` vs fill `73% / 62.4% / 44%`; `--jam` di `#temps`/`#ram`: `-47.9207s → -48.955s → -50.927s` (berubah tiap render, bukan `0s`). |
| AC4 | No regresi: yandere normal, 20 tema, lipat 5 section, 0 error konsol, 0 request keluar | **LULUS** | yandere: `::after` `animationName = none` (tanpa knob); `Object.keys(TEMA).length = 20`; 5 lipat (hCores/hPower/koneksi/proses/info) toggle + `aria-expanded` benar; `window.__errs = []`; resource non-origin `[]`. |

**ZERO CRITICAL BUG. Tidak ada temuan Critical/Major/Minor.**

---

## 1. Temuan (hanya catatan Info)

- `[Severity: Info] - dashboard.html:1144 (atur) - --batas sengaja dibekukan per siklus 10 dtk (p = floor(now/10000); hanya diperbarui kalau isian naik >6% atau siklus baru). Jadi --batas bisa beda ≤6% dari lebar isian saat ini (mis. #temps 75% vs fill 77%). Ini sesuai komentar desain ("supaya geraknya tidak tersentak"); knob tetap berhenti di ujung isian pada awal siklus. Bukan bug.`
- `[Severity: Info] - dashboard.html:1146 - --jam dipasang di wadah (#temps / #ram), bukan di tiap .bar; nilainya diwarisi CSS ke .bar:after. Kalau QA lain membaca --jam, ambil dari container (bukan dari .bar). Bukan bug.`
- `[Severity: Info] - dashboard.html:1210 - Perbaikan kanvas hanya di loop #cores (satu-satunya kanvas dekorasi position:absolute z-index:2 di main). Kanvas lain aman: mini-preview tema ada di dalam tombol #tema (z-index:-1, w=0 saat menu tertutup), kanvas latar body position:fixed z-index:-1, kanvas .kolam di #hero position:static. Tidak ada yang ikut menumpuk.`

---

## 2. Bukti mentah

### AC1 — lipat/buka #cores

```
halaman (390x844, visible, tema yandere):
hidden: False | vis: visible | timeline: 13879.5 | perf: 14117
scroll #cores ke tengah:
coresRect: {"top":287,"w":355,"h":256}
cv: {"disp":"block","w":710,"h":511,"left":"10px","top":"1229px","cssW":"355px","rectW":355,"rectTop":286}

buka  : {"cvDisp":"block","cvW":710,"cvH":511,"coresHidden":false,"cvRect":256}
lipat : {"cvDisp":"none","cvW":710,"cvH":511,"coresHidden":true,"exp":"false","cvRectH":0,"cvRectTop":0}
kanvas absolute di main: [{"disp":"none","z":"2","rectH":0}]
buka lagi: {"cvDisp":"block","cvW":710,"cvH":511,"coresHidden":false,"cvRectH":256}
errs: []

cek tumpang tindih dengan heading "Beban & daya" (setelah lipat, scroll ke #hPower):
{"hPower":{"top":107,"bottom":132},"coresHidden":true,
 "absCanvases":[{"disp":"none","top":0,"h":0,"w":0}],"overlapWithHPower":false}

setelah dibuka lagi + scroll ke #cores:
{"disp":"block","h":256,"w":355,"coresHidden":false}
```
Screenshot: `docs/evidence/fixtema-cores-open.png`, `docs/evidence/fixtema-cores-folded.png`, `docs/evidence/fixtema-cores-folded-hpower.png`, `docs/evidence/fixtema-cores-open-again.png`.
Pemeriksaan visual `fixtema-cores-folded-hpower.png`: di bawah heading "Beban & daya" hanya wallpaper + padding, tidak ada bar/chart dekorasi tersisa; kartu "Beban & daya" tampil normal.

### AC2 — `--batas` bar `#ram` per tema (inline style vs lebar isian)

```
normal : --batas 72.1176% / 77.4118%   fill 72.1176% / 77.4118%   anim k-jalan 10s
glass  : --batas 72.3529% / 77.6471%   fill 72.3529% / 77.6471%   anim k-jalan, k-apung
cyber  : --batas 72.3529% / 77.6471%   fill 72.3529% / 77.6471%   anim k-jalan, k-apung
sakura : --batas 72.3529% / 77.6471%   fill 72.3529% / 78%        anim k-jalan, k-ayun
```
Knob di dekat ujung isian (tema normal, fase animasi 8.88 dtk dari 10 dtk):
```
bar 1: batas 72.7059%, left 90.2031px dari lebar bar 143px (max left = batas-8px = 96px), opacity 0.56
bar 2: batas 78.2353%, left 102.766px dari 143px
```
Screenshot: `docs/evidence/fixtema-ram-knob-end.png` (knob terlihat di ujung isian kedua bar RAM).

### AC3 — `--batas` & `--jam` bar `#temps`

```
normal t0: tbars [["75%","76%"],["62.3%","62.2%"],["44%","44%"]]
normal t1: tbars [["75%","77%"],["62.3%","62.3%"],["44%","44%"]]
#temps --jam: -47.9207s → -48.955s → -50.9271s
#ram   --jam: -47.9207s → -48.955s → -50.9271s
glass  tjam -59.9129s → -60.9269s ; cyber -64.0451s → -65.5586s ; sakura -67.5727s → -69.0449s
```
Semua tema: `#temps` `--batas` ≈ fill (selisih ≤2% karena pembekuan per siklus 10 dtk).

### Fallback `document.timeline.currentTime = 0` (simulasi tab hidden)

```
sebelum override: t=211020.2  jam=-210.7007s  ram=[72.9412%/72.9412%, 78.8235%/78.8235%]
patch DocumentTimeline.prototype.currentTime → 0  ("patched: 0")
dengan currentTime=0:
  jamT -210.7007s, jamR -210.7007s
  temps: [["77%","75%"],["62%","61.9%"],["45%","45%"]]
  ram  : [["72.9412%","72.9412%"],["78.8235%","78.8235%"]]
  1.5 dtk kemudian: jamR -214.2326s (maju → pakai performance.now())
restore → t=216277, jamR -216.2421s
```
→ `--batas` tetap benar (bukan 0%) dan `--jam` tetap berjalan walau `currentTime` 0.

### AC4 — regresi

```
tema picker: 20 id ["normal","simple","glass","cyber","neo","terminal","synth","brutal","sakura","ocean","galaxy","aurora","lava","winter","autumn","forest","storm","desert","pixel","steam"], 20 tombol
yandere (#mode): theme=yandere, #ram .bar ::after animationName "none", content "none"
lipat 5 section (klik h2, lalu klik lagi):
  hCores  (false, hidden true/exp false, false)
  hPower  (false, hidden true/exp false, false)
  koneksi (false, hidden true/exp false, false)
  proses  (true,  hidden false/exp true, true)
  info    (true,  hidden false/exp true, true)
errs: []
ext : []   (resource non-origin)
conn: {"conn":"Aktif","histLen":60,"polylines":3}
legend: "● CPU 76° ● GPU 62° ● SSD 46°"   gapSec: null
grep: 5 @font-face (data:font/woff2;base64) ; 2 <link> = favicon.ico + icon-192.png (same-origin) ;
      URL eksternal: hanya http://www.w3.org/2000/svg (namespace SVG) + http://127.0.0.1:8765/
```
Screenshot `docs/evidence/fixtema-yandere-top.png` (tema yandere utuh).

---

## 3. Yang tidak bisa diuji / catatan

- Diuji di Chromium desktop-headless (CDP) 390×844; belum diuji di HP/WebView nyata.
- Animasi knob hanya diverifikasi lewat nilai computed (`::after` `left`/`opacity` pada fase 8.88 dtk) + screenshot; bukan rekaman video.
- Uji `document.timeline.currentTime = 0` dilakukan dengan menimpa getter di `DocumentTimeline.prototype` (simulasi tab hidden), bukan dengan men-tab-kan halaman ke background.
- State localStorage browser QA: `tema = normal` (default file `data-theme="yandere"` tidak diubah). Server tidak disentuh/direstart.
