# UI-SPEC-UI — Ikon status, Tombol USB, Fullscreen, Panel lipat

Repo: `C:\Users\sevar\laptop-monitor` · Frontend: `dashboard.html` (satu file, vanilla JS, tanpa CDN)
SSOT: `docs/brief-revisi-ui.md` → `docs/plan-ui.md` (D1–D10, §5 #1–46) → dokumen ini.
Kontrak server: `docs/architecture-ui.md` (final, 316 baris — sudah dicocokkan dengan dok ini; lihat §10 #1).
Dok ini hanya menjabarkan **tampilan**. Tidak menambah fitur, tidak mengubah logika data.

**Revisi UI, bukan redesign.** Token, font, kartu, dan ritme section yang sudah ada dipakai apa adanya.

---

## 0. Evaluasi design-system (tidak dipakai)

`ui-ux-pro-max --design-system "hardware monitor telemetry dashboard dark compact icon status"` → pola *Real-Time / Operations Landing*, style *Glassmorphism*, palet `#0F172A/#1B2336/#22C55E`.
**Dievaluasi, tidak diterapkan**: repo sudah punya sistem token sendiri (`:root` `dashboard.html:29-48`) dan halaman ini bukan landing page. Mengganti palet = refactor di luar sprint dan membatalkan kontras yang sudah diukur QA ronde lalu. Yang gw ambil dari hasil itu cuma prinsip: *status live hanya kalau sumbernya hidup, state basi harus kelihatan* — sudah dipenuhi `data-state`.

---

## 1. Keputusan desain yang mengikat (dan alasannya)

| ID | Keputusan | Alasan |
|---|---|---|
| S1 | `#connPill` jadi **lingkaran 34×34** (bukan pill teks). Isi: 1 ikon 18px (wifi **atau** plug, di-toggle `[data-mode]`) + dot `#led` 7px di pojok kanan-bawah. | 34 = ukuran `.iconbtn`/`.avatar` existing → header tetap satu ritme. AC1 minta ≤40px; 34 menyisakan ruang untuk `#btnFull` tanpa mendesak `#hName`. |
| S2 | Warna state **hanya** lewat `data-state` → var `--st` di dalam `#connPill`. Tidak ada hex baru. `data-state` ∈ `live\|connecting\|down\|paused`; **`sumber mati` (state ke-5 yang sudah ada di `paintConn`) dipetakan ke `down`**, teks aslinya tetap di label. | Plan D2 mengunci 4 token. `sumber mati` sudah merah (`led bad`) di kode lama — memetakannya ke `down` tidak mengubah arti, dan menghindari token ke-5 di luar plan. |
| S3 | Kanal non-warna: `connecting` = dot pulse (`breathe`), `down` = coret diagonal `--b-crit` melintang ikon, `paused` = ikon `opacity .55`. | Plan D2 (ASUMSI a11y). Buta warna tetap bisa bedakan 4 state. |
| S4 | Label lengkap pindah ke `title` + `aria-label` dengan format tetap: `Status: {hStat} · {connKind} · {lat}`; segmen `lat` **dibuang** kalau `#connLat` bukan `/^\d+ ms$/` atau >2000 ms; `connKind` `—` dibuang. Ditulis hanya kalau string berubah. | Brief §1. Plan #2/#3. String stabil = screen reader tidak di-announce tiap tick. |
| S5 | `#btnFull` = `.iconbtn` **34×34** (plan D9 menulis 32; gw pakai 34 supaya identik dengan `#menuBtn`/`#bellBtn` yang sudah di kiri-kanan-nya). Hit target 44 via `::after{inset:-5px}`. | 2px beda tidak terlihat, tapi 32 bikin ikon 15px di tengah terlihat lebih kecil dari tetangganya. Target sentuh tetap ≥44 tanpa mengubah ukuran visual. |
| S6 | `#btnUsb` = chip **tinggi 32** (ikut `.btn-mini` existing) di dalam `.shead` `#secConn`, di kanan chevron, hit target 44 via `::after{inset:-6px}`. `disabled` hanya saat localhost; label berubah jadi "Mode USB aktif". | Plan D4. Tinggi 32 menjaga baris header section tidak menggelembung; `::after` memenuhi aturan 44px. |
| S7 | **`#usbMsg` diletakkan di bawah `.shead`, di luar `.foldbody`** (bukan di dalam baris shead). `hidden` kalau kosong. | Plan #41 minta pesan tetap terlihat walau Alamat koneksi dilipat. Pesan error panjang ("HP belum diizinkan (tekan Allow di HP)") tidak muat di baris 390px bersama judul + tombol. Satu baris penuh di bawah judul = tetap terlihat, tetap terbaca. |
| S8 | 5 section lipat dapat kelas `class="fold"`; header-nya `min-height:44px` + `.foldbtn` setinggi 44px. Section inti **tidak** berubah sama sekali. | 44px target untuk judul yang jadi tombol. Section inti (`#secSum`, `#secMem`, RAM slot, `#secChart`) tidak disentuh → nol risiko regresi grafik/donut. |
| S9 | Default lipat **tetap seperti plan D7**: tertutup `#secDetail`, `#secProc`, `#secConn`; terbuka `#secCores`, `#secPower`. Tidak gw balik. | Dua yang terbuka = metrik yang dilihat sambil main (suhu per core, watt/beban); menutupnya menambah satu tap di setiap kunjungan. Tiga yang tertutup isinya tabel panjang yang jarang dibaca. |
| S10 | `.hint` di dalam `section.fold` warnanya `--fg-3` (bukan `--fg-4`). | `--fg-4` `#5f6875` cuma 3.29:1 di `--surface` (gagal 4.5:1). Hint di section lipat sekarang membawa ringkasan hidup ("12 core · maks 62°") → itu teks informatif, wajib ≥4.5:1. `--fg-3` = 6.0:1. |
| S11 | Hint `#secConn` dan `#secDetail` dikosongkan (elemen tetap ada). | `#secConn`: tombol + chevron sudah menjelaskan aksinya; teks "Buka alamat ini di HP" bikin baris 390px pecah. `#secDetail`: "sentuh untuk buka" jadi bohong begitu ada chevron lipat. |
| S12 | Hapus rule lama `@media (max-width:420px){#connLat{display:none}}`. | `#connLat` sekarang di dalam sr-only; `display:none` di bawah 420px membuat teks status hilang dari pembaca layar justru di layar HP. |

---

## 2. Token (dipakai yang sudah ada; tidak ada token baru)

Sumber: `dashboard.html:29-48`. Diukur dengan `ui-spec-handoff/scripts/contrast.py` (bukan dikira):

| Peran | Nilai | Di `--bg #0a0b0e` | Di `--surface #111318` | Dipakai untuk |
|---|---|---|---|---|
| `--fg` | `#f7f8f8` | 18.5:1 | 17.46:1 | label `#btnUsb` |
| `--fg-2` | `#c9d1dc` | 12.78:1 | 12.07:1 | (existing) |
| `--fg-3` | `#8b93a1` | 6.36:1 | 6.0:1 | `.hint` di section lipat, `.foldbtn`, pesan netral |
| `--fg-4` | `#5f6875` | 3.49:1 | **3.29:1** | **tidak** dipakai untuk teks baru (pre-existing di `#hMeta`) |
| `--b-optimal` | `#38bdf8` | 9.19:1 | 8.67:1 | state `live` |
| `--b-warm` | `#f5a524` | 9.64:1 | 9.1:1 | state `connecting` |
| `--b-crit` | `#ef4444` | 5.23:1 | 4.94:1 | state `down` |
| `--fg-3` | `#8b93a1` | 6.36:1 | 6.0:1 | state `paused` |
| `--accent` | `#7170ff` | 5.12:1 | 4.83:1 | focus ring 2px |
| chip `#btnUsb` bg `rgba(113,112,255,.14)` di atas `--surface` → `#1e2038` | `#f7f8f8` di atasnya | — | 14.96:1 | label tombol USB |
| pesan error `#fca5a5` (warna `.al.critical` existing) | di `--surface` | — | 9.79:1 | `#usbMsg[data-kind="err"]` |

Tipografi: ikon = SVG 18px (pill) / 14px (`#btnUsb`) / 15px (`#btnFull`, ikut `.iconbtn`). Judul section lipat = ikut `h2` existing (`11px/600`, uppercase, `letter-spacing .075em`, `--fg-3`). Hint = `10.5px`, `--fg-3`. `#usbMsg` = `12px/1.4`. Semua angka pakai `font-variant-numeric:var(--num)`.

Spacing/radius: `.shead` gap 8px; section margin-top 17px (existing); radius chip 999px, `.foldbtn` focus radius 6px, `.card` 14px (existing).

---

## 3. Layar & wireframe (mobile first, 390×844)

### 3.1 Header — sebelum vs sesudah

```
SEBELUM (390px)  host ≈ 91px → "Halo, Laptop" ke-ellipsis
┌──────────────────────────────────────────────────────────┐
│ [☰] (PC) Halo, Laptop…      ● live · Wi-Fi 8 ms    [🔔]  │
└──────────────────────────────────────────────────────────┘

SESUDAH (390px)  host ≈ 144px  (fixed 5×34=170, gap 5×10=50, pad 26)
┌──────────────────────────────────────────────────────────┐
│ [☰] (PC) Halo, Laptop      (wifi) (⛶) [🔔]               │
│                              └ ● dot pojok                │
└──────────────────────────────────────────────────────────┘
```

Hitungan di atas **estimasi dari CSS** (belum diukur di browser) — AC1 tetap wajib diukur QA (`getBoundingClientRect`, `#hName.scrollWidth <= clientWidth`).

Pill, 4 state (`data-mode="wifi"` / `"usb"` menukar ikon):

```
live        connecting      down            paused
┌────┐      ┌────┐          ┌────┐          ┌────┐
│ (((│      │ (((│          │ (((│  ╲       │ (((│
│   ●│      │   ◐│ pulse    │   ○│  slash   │    │  tanpa dot, ikon .55
└────┘      └────┘          └────┘          └────┘
 biru        kuning          merah           abu
```

### 3.2 `#secConn` — header dengan tombol USB + pesan

```
┌──────────────────────────────────────────────────────────┐
│ ALAMAT KONEKSI ▸              [🔌 Koneksi USB]           │  ← .shead 44px, .hint kosong
│ HP belum diizinkan (tekan Allow di HP)                   │  ← #usbMsg (di luar .foldbody)
├──────────────────────────────────────────────────────────┤  ← .foldbody hidden (default)
```

Saat lipat dibuka: `.foldbody` berisi `.card#connBody` seperti sekarang (tidak berubah).

### 3.3 Section lipat — tertutup vs terbuka

```
TERTUTUP (default secDetail/secProc/secConn)        TERBUKA
┌────────────────────────────────────────────────┐  ┌──────────────────────────────────────┐
│ DETAIL PERANGKAT ▸             5 grup          │  │ DETAIL PERANGKAT ▾          5 grup   │
└────────────────────────────────────────────────┘  ├──────────────────────────────────────┤
                                                    │ (isi .card existing)                 │
                                                    └──────────────────────────────────────┘
```

Section inti (Ringkasan suhu, Komposisi memori, Suhu RAM per slot, Suhu 60 menit) **tanpa** chevron, tanpa `section.fold`, tampil persis seperti sekarang.

### 3.4 Fullscreen

```
normal:  header [☰] (PC) Halo, Laptop     (wifi) (⛶) [🔔]      aria-label "Layar penuh"
fullscreen (html:fullscreen):                                    #btnFull[data-on="1"] = border+isi accent
         header [☰] (PC) Halo, Laptop     (wifi) (⛶) [🔔]      aria-label "Keluar layar penuh"
         ↑ header sticky tetap terlihat → tombol keluar selalu terjangkau, tanpa Esc
```

Tidak didukung (`!document.fullscreenEnabled && !webkitRequestFullscreen`): `#btnFull` `hidden` → elemen lain tidak bergeser karena tombol memang tidak dirender (plan #31: `#hName.offsetLeft` sama).

---

## 4. Spesifikasi komponen (CSS lengkap, tempel ke `<style>` yang ada)

### 4.1 `#connPill` (ganti isi `.stat` lama; `.stat` dipertahankan sebagai kelas)

Markup:

```html
<div class="stat" id="connPill" role="status" aria-live="polite" data-state="connecting" data-mode="wifi">
  <svg class="ic ic-wifi" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M2.5 8.5a15 15 0 0 1 19 0"/><path d="M5.6 12.2a10.4 10.4 0 0 1 12.8 0"/><path d="M8.8 15.9a5.6 5.6 0 0 1 6.4 0"/><circle cx="12" cy="19.2" r="1.1" fill="currentColor" stroke="none"/></svg>
  <svg class="ic ic-usb" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 3v5M15 3v5M7 8h10v4a5 5 0 0 1-10 0V8ZM12 17v4"/></svg>
  <span class="led" id="led"></span>
  <span class="sr-only" aria-hidden="true"><span id="hStat">live</span><span id="connDur" hidden></span><span id="connMode"><span id="connKind">—</span> <span id="connLat"></span></span></span>
</div>
```

CSS (semua state lewat `--st`; `.led/.led.bad/.led.pulse/.led.warn` lama **tidak dihapus**, ID selector menang):

```css
#connPill{position:relative;display:grid;place-items:center;width:34px;height:34px;padding:0;
  gap:0;border-radius:999px;border:1px solid var(--line);background:rgba(255,255,255,.02);
  color:var(--fg-3);flex:none;cursor:default}
#connPill .ic{display:block;width:18px;height:18px;color:var(--st,var(--b-optimal))}
#connPill .ic-usb{display:none}
#connPill[data-mode="usb"] .ic-wifi{display:none}
#connPill[data-mode="usb"] .ic-usb{display:block}
#connPill #led{position:absolute;right:3px;bottom:3px;width:7px;height:7px;border-radius:50%;
  background:currentColor;color:var(--st,var(--b-optimal));
  box-shadow:0 0 0 2px var(--bg),0 0 7px currentColor}
#connPill[data-state="live"]{--st:var(--b-optimal)}
#connPill[data-state="connecting"]{--st:var(--b-warm)}
#connPill[data-state="down"]{--st:var(--b-crit)}
#connPill[data-state="paused"]{--st:var(--fg-3)}
#connPill[data-state="connecting"] #led{animation:breathe 2.4s ease-in-out infinite}
#connPill[data-state="paused"] .ic{opacity:.55}
#connPill[data-state="paused"] #led{box-shadow:0 0 0 2px var(--bg)}
#connPill[data-state="down"]::after{content:"";position:absolute;left:50%;top:50%;
  width:22px;height:1.6px;border-radius:2px;background:var(--b-crit);
  transform:translate(-50%,-50%) rotate(-45deg);pointer-events:none}
```

Catatan implementasi:
- `paintConn()` **boleh tetap** menulis `led.className = cls` (tidak merusak); jangan hapus `#hStat/#connDur/#connMode/#connKind/#connLat`.
- Setter baru (F2) menulis `data-state` (peta: `live`→`live`, `menyambung…`→`connecting`, `terputus`/`sumber mati`→`down`, `dijeda`→`paused`), `data-mode` (`usb` kalau `#connKind` mulai dengan `Kabel` **atau** `isLocalHost()`), lalu `title` + `aria-label` per S4. Tulis hanya kalau beda.
- `#connPill` bukan tombol: tanpa `tabindex`, tanpa `onclick`.

### 4.2 `#btnFull`

```html
<button type="button" class="iconbtn" id="btnFull" aria-label="Layar penuh" title="Layar penuh" data-on="0">
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path class="fs-in" d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/><path class="fs-out" d="M9 4v5H4M15 4v5h5M9 20v-5H4M15 20v-5h5"/></svg>
</button>
```

```css
#btnFull{position:relative}
#btnFull::after{content:"";position:absolute;inset:-5px}       /* hit target 44×44 */
#btnFull .fs-out{display:none}
#btnFull[data-on="1"] .fs-in{display:none}
#btnFull[data-on="1"] .fs-out{display:block}
#btnFull[data-on="1"]{border-color:rgba(113,112,255,.55);color:var(--fg);background:rgba(113,112,255,.16)}
#btnFull[hidden]{display:none}                                  /* .iconbtn display:grid menang atas [hidden] UA */
#btnFull:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
```

Perilaku (F4): klik → `requestFullscreen()` (fallback `webkitRequestFullscreen`), `catch{}` diam; satu fungsi `syncFs()` di `fullscreenchange` + `webkitfullscreenchange` menyetel `data-on`, `aria-label`, `title` ("Keluar layar penuh" / "Layar penuh"). `#btnFull` tetap di posisi yang sama saat fullscreen (header sticky), jadi tombol keluar = tombol yang sama.

### 4.3 `.shead` section lipat + `.foldbtn` + `.foldbody`

Markup (`#secCores`, `#secPower` dapat id; `class="fold"` di 5 section):

```html
<section id="secCores" class="fold">
  <div class="shead">
    <h2><button type="button" class="foldbtn" aria-expanded="true" aria-controls="secCoresBody">CPU per core<span class="chev" aria-hidden="true">▸</span></button></h2>
    <span class="hint" id="coreHint"></span>
  </div>
  <div class="foldbody" id="secCoresBody"> …isi existing… </div>
</section>
```

```css
section.fold > .shead{min-height:44px;align-items:center;margin-bottom:4px;cursor:pointer}
.foldbtn{display:inline-flex;align-items:center;gap:6px;min-height:44px;padding:0 2px;margin:0;
  border:0;background:none;color:inherit;font:inherit;letter-spacing:inherit;text-transform:inherit;
  cursor:pointer;white-space:nowrap}
.foldbtn .chev{font-family:var(--mono);font-size:9px;color:var(--fg-4);transition:transform .18s}
.foldbtn[aria-expanded="true"] .chev{transform:rotate(90deg)}
.foldbtn:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:6px}
section.fold > .shead .hint{color:var(--fg-3);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.foldbody[hidden]{display:none}
```

Perilaku (F6–F8):
- Default tertutup = atribut `hidden` **sudah ada di HTML statis** untuk `#secDetailBody`, `#secProcBody`, `#secConnBody` (tanpa kedip, plan #40).
- Klik `.shead` toggle, kecuali `e.target.closest('#btnUsb')` → `return` (plan D5/#38).
- `aria-expanded` + `aria-controls` + `hidden` selalu ditulis di satu fungsi `setFold(sec, open)`; key `localStorage` `lm-open-<sectionId>` = `"1"`/`"0"`, `try/catch`, fallback memori; nilai korup → default.
- Body tertutup → tick hanya menulis `.hint`, skip rebuild body; buka → render dari snapshot terakhir. Toggle tidak memanggil render chart.

Hint per section (diperbarui ≤1 Hz, hanya saat berubah):

| Section | Default | Hint tertutup |
|---|---|---|
| `#secDetail` | tertutup | kosong |
| `#secProc` | tertutup | `#procHint` existing (mis. "3 proses · 41%") |
| `#secConn` | tertutup | kosong (S11) |
| `#secCores` | terbuka | `#coreHint` existing (mis. "16 core · maks 62°") |
| `#secPower` | terbuka | **baru** `#powerHint` (mis. "42 W · beban 18%") — elemen baru, id belum ada di plan |

### 4.4 `#btnUsb` + `#usbMsg` (di `#secConn`)

```html
<section id="secConn" class="fold">
  <div class="shead">
    <h2><button type="button" class="foldbtn" aria-expanded="false" aria-controls="secConnBody">Alamat koneksi<span class="chev" aria-hidden="true">▸</span></button></h2>
    <span class="hint"></span>
    <button type="button" id="btnUsb" aria-label="Koneksi USB">
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 3v5M15 3v5M7 8h10v4a5 5 0 0 1-10 0V8ZM12 17v4"/></svg>
      <span id="btnUsbLabel">Koneksi USB</span>
    </button>
  </div>
  <p id="usbMsg" role="status" aria-live="polite" hidden></p>
  <div class="foldbody" id="secConnBody" hidden> …#connBody existing… </div>
</section>
```

```css
#btnUsb{position:relative;display:inline-flex;align-items:center;gap:6px;min-height:32px;padding:0 11px;
  border-radius:999px;border:1px solid rgba(113,112,255,.45);background:rgba(113,112,255,.14);
  color:var(--fg);font:inherit;font-size:12px;font-weight:510;cursor:pointer;flex:none;white-space:nowrap}
#btnUsb::after{content:"";position:absolute;inset:-6px}         /* hit target 44×44 */
#btnUsb svg{display:block;flex:none}
#btnUsb:hover{border-color:rgba(113,112,255,.7);background:rgba(113,112,255,.2)}
#btnUsb:active{transform:translateY(1px)}
#btnUsb:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
#btnUsb:disabled,#btnUsb[aria-busy="true"]{cursor:default}
#btnUsb:disabled{opacity:.55}
#btnUsb[aria-busy="true"]{opacity:.75}
#btnUsb[hidden]{display:none}
#usbMsg{margin:0 2px 8px;font-size:12px;line-height:1.4;color:var(--fg-3);overflow-wrap:anywhere}
#usbMsg[data-kind="err"]{color:#fca5a5}
#usbMsg[hidden]{display:none}
@media (prefers-reduced-motion:reduce){#btnUsb:active{transform:none}}
```

Perilaku (F5):
- `disabled` hanya saat `isLocalHost()` → label "Mode USB aktif", `aria-label` sama, `#usbMsg` kosong. Saat Wi-Fi: **enabled**.
- Klik → `usbBusy=true`, `disabled`, `aria-busy="true"`, label "Menghubungkan…", `#usbMsg` dikosongkan, `fetch` + `AbortController` 8 dtk, pakai helper token lama (`X-Control-Token` + `Content-Type: application/json`).
- `ok:true` → `location.href = "http://127.0.0.1:8765/"` (bukan `window.open`).
- `ok:false` / HTTP 200 + error → `#usbMsg[data-kind="err"]` = `error` **verbatim**; `#usbMsg.hidden = false`.
- 403 → `#usbMsg[data-kind="err"]` = "Sesi kontrol ditolak (token)"; **kalau `body.error` ada dan bukan `token salah`** (mis. `fitur kontrol dimatikan di config.json (allow_shutdown=false)`) tampilkan `body.error` verbatim — lihat §10 #11.
- Timeout/AbortError → "Server tidak menjawab (timeout)".
- `fetch` reject jaringan → "Tidak bisa menghubungi server"; body bukan JSON → "Balasan server tidak valid"; HTTP 404/415/5xx → `body.error` verbatim kalau ada, kalau tidak `Server membalas HTTP <kode>` (arch §1.5).
- Selesai gagal → `usbBusy=false`, `disabled` kembali `isLocalHost()`, `aria-busy` dihapus, label "Koneksi USB".
- Loading bisa bertahan sampai 8 dtk (batas klien). Server worst case ±12 dtk (arch §1.4 #7): kalau klien sudah menampilkan timeout, server boleh masih selesai — jangan retry otomatis, biarkan user tap lagi (aman, `adb reverse` idempoten).

---

## 5. State matrix (wajib ada)

| Komponen | Loading | Empty / kosong | Error | Sukses |
|---|---|---|---|---|
| `#connPill` | `data-state="connecting"`, dot kuning pulse, label "Status: menyambung…" | `connKind` `—` → segmen mode dibuang dari label; ikon tetap | `down` + slash + label "Status: terputus · Wi-Fi · 120 dtk"; `sumber mati` → warna sama, label "sumber mati" | `live`, dot biru solid, label "Status: live · Wi-Fi · 8 ms" |
| `#btnUsb` | disabled + `aria-busy="true"`, label "Menghubungkan…", `#usbMsg` kosong | localhost → disabled, "Mode USB aktif" | `#usbMsg[data-kind="err"]` merah, teks server verbatim; tombol aktif lagi | redirect `http://127.0.0.1:8765/` (halaman baru = loading normal browser) |
| `#btnFull` | n/a (API sinkron) | `#btnFull[hidden]` kalau API tak ada | `requestFullscreen()` reject → diam, `data-on` tetap `0`, console error 0 | `data-on="1"`, ikon compress, `aria-label="Keluar layar penuh"`, border accent |
| Section lipat | n/a | `#secConnBody` masih skeleton `.skel` saat fetch — toggle tidak menghentikan fetch | storage diblok → state di memori, tanpa error JS | tertutup: `aria-expanded="false"` + body `hidden`; terbuka: sebaliknya; bertahan setelah reload |

---

## 6. Copy deck (dikunci, Bahasa Indonesia)

| Tempat | Teks |
|---|---|
| Label pill (`aria-label`/`title`) | `Status: {hStat} · {connKind} · {lat}` (segmen opsional dibuang, lihat S4) |
| `#btnUsb` idle | `Koneksi USB` |
| `#btnUsb` loading | `Menghubungkan…` |
| `#btnUsb` disabled (localhost) | `Mode USB aktif` |
| `#usbMsg` error server | apa adanya dari `error` (mis. `HP belum terdeteksi`, `HP belum diizinkan (tekan Allow di HP)`, `adb tidak ditemukan`, `HP offline — cabut lalu colok ulang kabel USB`, `adb tidak menjawab (timeout 6 dtk)`, `adb reverse gagal: <pesan>`) |
| `#usbMsg` 403 | `Sesi kontrol ditolak (token)` (fallback kalau `body.error` kosong / `token salah`) |
| `#usbMsg` 403 `allow_shutdown=false` | `fitur kontrol dimatikan di config.json (allow_shutdown=false)` (verbatim dari `body.error`) |
| `#usbMsg` timeout klien | `Server tidak menjawab (timeout)` |
| `#usbMsg` jaringan putus | `Tidak bisa menghubungi server` |
| `#usbMsg` body bukan JSON | `Balasan server tidak valid` |
| `#usbMsg` HTTP lain | `body.error` verbatim, fallback `Server membalas HTTP <kode>` |
| `#btnFull` normal / fullscreen | `Layar penuh` / `Keluar layar penuh` |
| Hint `#secCores` | existing `#coreHint`, format `{n} core · maks {t}°` |
| Hint `#secPower` | `{watt} W · beban {persen}%` |
| Hint `#secProc` | existing `#procHint` |

---

## 7. Aksesibilitas (checklist yang bisa di-grep / diukur)

1. `#connPill` punya `role="status"` + `aria-live="polite"` + `aria-label`; SVG `aria-hidden="true"`; wrapper sr-only `aria-hidden="true"`; `title` sama dengan `aria-label`.
2. `#hStat`, `#connDur`, `#connMode`, `#connKind`, `#connLat` **tetap di DOM**; sr-only pakai kelas `.sr-only` existing (bukan `display:none`/`hidden`/`visibility:hidden`).
3. Target sentuh: `.foldbtn` 44px tinggi; `#btnFull` 34px + `::after` 5px = 44; `#btnUsb` 32px + `::after` 6px = 44.
4. Focus ring: `outline:2px solid var(--accent);outline-offset:2px` di `.foldbtn`, `#btnUsb`, `#btnFull` (kontras ring 4.83:1 di `--surface`).
5. Keyboard: `.foldbtn`, `#btnUsb`, `#btnFull` semua `<button>` native → Enter/Space gratis. Urutan DOM header: `#menuBtn` → `#avatar` (bukan fokusabel) → `.host` → `#connPill` (bukan fokusabel) → `#btnFull` → `#bellBtn`; urutan tab header jadi `#menuBtn` → `#btnFull` → `#bellBtn`, lalu `#btnUsb` di `#secConn`.
6. Status tidak hanya warna: solid/pulse/slash/opacity (S3).
7. `prefers-reduced-motion:reduce` sudah mematikan animasi global (`dashboard.html:379`) → pulse mati, state tetap terbaca dari warna + label.
8. Kontras: semua teks baru ≥4.5:1 (tabel §2); `--fg-4` tidak dipakai untuk teks baru.
9. `aria-expanded` + `aria-controls` sinkron dengan `hidden` di semua jalur (klik, keyboard, init, storage).
10. `#usbMsg` = `role="status" aria-live="polite"`, diisi hanya saat berubah.

---

## 8. Responsif (breakpoint)

| Lebar | Perilaku |
|---|---|
| ≥520px | `.hint` section lipat tampil penuh; header longgar; tidak ada aturan tambahan |
| 390–519px | target utama AC. Header: fixed 5×34 + 5 gap 10 + pad 26 → `#hName` ≈ 144px; `#hMeta` ellipsis dulu sebelum `#hName` (sudah ada `.host .meta{overflow:hidden;text-overflow:ellipsis}`). `.shead` `#secConn`: judul + `#btnUsb` ≈ 221px < 368 → muat satu baris |
| ≤360px | tambah `@media (max-width:360px){.greet{display:none}}` → "Halo, " hilang, `#hName` dapat ~30px lagi; `#hName` boleh ellipsis di bawah 360 (plan #5); **tidak boleh** horizontal scroll |
| 320px | sama seperti 360; `.foldbtn` tetap `white-space:nowrap`, hint ter-ellipsis |
| Landscape HP / tinggi <500px | header sticky tetap; tidak ada perubahan |

`html,body` sudah `overflow-x:hidden` (`body` line 62) — jangan diandalkan sebagai penutup bug; QA ukur `documentElement.scrollWidth <= innerWidth`.

---

## 9. Di luar spec ini (haram disentuh)

`server.py`, endpoint `/api/usb/*` (kontrak = `docs/architecture-ui.md`), `config.json`, `*.bat`, `stop.py`, `test_fps.py`, `.venv/`, `kabel-adb.ps1`, `dashboard.v3-backup.html`, `preview/`, `logs/`, `docs/plan.md`, `docs/architecture.md`, `docs/ui-spec.md`, `docs/bug-report.md`.
Tidak disentuh juga: sidebar drawer, lonceng + dismiss, donut, kartu RAM per slot, bar core, kurva grafik + tooltip, 5 tombol kontrol, `#secChart`, `#secSum`, `#secMem`, section Suhu RAM per slot. Tanpa CDN, tanpa dependensi baru, tanpa token warna baru.

---

## 10. Risiko & catatan (baca sebelum Fase 3)

1. **`docs/architecture-ui.md` sudah ada dan dicocokkan** (316 baris). Yang dikonfirmasi cocok: field `{ok, state, serial, adb_found, error}` + HTTP 200 untuk semua hasil operasi; `error` selalu ada (`string | null`); `#btnFull` 34px; `#usbMsg` di luar `.foldbody`; `sumber mati` → `data-state="down"`; wrapper lipat bernama `#secConnBody` (jangan rename `#connBody`); key `localStorage` `lm-open-<sectionId>` dengan default sama seperti S9. Klien cuma bergantung pada `ok` dan `error` verbatim — **architecture menang** kalau ada beda.
2. **`sumber mati`** ada di `paintConn()` (`dashboard.html:2160`) tapi tidak ada di 4 state plan D2. Gw petakan ke `data-state="down"` (warna crit) dan **label tetap "sumber mati"**. Jangan hapus teks itu saat refactor setter (F2).
3. **Live region + `aria-hidden`**: `aria-label` pada `role="status"` tidak diumumkan konsisten oleh semua screen reader. Kalau QA menemukan perubahan state tidak terbaca, **lepas `aria-hidden` dari wrapper sr-only** (biarkan teks sr-only jadi konten live), sisanya D1 tetap. Catat sebagai deviation, bukan perubahan desain.
4. **`.iconbtn{display:grid}` menang atas `[hidden]`** (UA). Tanpa `#btnFull[hidden]{display:none}`, tombol fullscreen di iPhone Safari tetap kelihatan.
5. **`#connLat{display:none}` di ≤420px** (line 765) harus dihapus (S12); kalau tidak, teks status hilang dari pembaca layar di HP.
6. **`#usbMsg` di luar `.foldbody`** (S7) — kalau Kaze menaruhnya di dalam `#connBody`, pesan hilang saat Alamat koneksi dilipat (melanggar plan #41).
7. **`::after` hit-expander** `#btnUsb` mengembang 6px ke kiri dan menimpa area hint (hint bukan elemen interaktif → aman). `#btnFull` mengembang 5px ke tetangga gap 10px → tidak bertabrakan dengan `#bellBtn` (34px + 10 gap; expander 5px < gap).
8. **Angka lebar header di §3.1 estimasi dari CSS**, bukan hasil ukur. AC1 bukti tetap `getBoundingClientRect()` QA di 390×844.
9. **403 ada dua sebab**: token salah dan `allow_shutdown=false`. Arch §1.5 memetakan semua 403 → "Sesi kontrol ditolak (token)" (plan #16). Spec ini minta: `body.error` verbatim kalau ada dan bukan `token salah`, fallback ke teks token. Butuh OK Kai/Kaze (satu `if` di `connectUsb`); kalau ditolak, pakai arch apa adanya — teks token tetap muncul, cuma kurang spesifik untuk kasus kill-switch.
10. **`#powerHint`** adalah elemen baru (id belum ada di plan). Kalau planner menolak, `#secPower` tanpa hint — default terbuka, jadi tidak ada informasi yang hilang.
11. **`class="fold"` di 5 section** adalah tambahan kecil di markup (bukan di plan D5, kompatibel). QA bisa query `section.fold` = 5 dan `button.foldbtn` = 5.
