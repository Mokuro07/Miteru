# UI-SPEC — Revisi Koneksi: indikator status, badge mode, panel alamat, gap grafik

Proyek: `C:\Users\sevar\laptop-monitor` · Fase 2 (dokumen saja, nol kode)
SSOT: `docs/brief-revisi-koneksi.md` · `docs/plan.md` (AC 1-7, edge case) · kontrak API di `docs/architecture.md`
File yang disentuh nanti: `dashboard.html` saja.

**Fakta as-built yang dipakai (dibaca dari `dashboard.html`, bukan asumsi):**
- Token warna di `:root` baris 29-44: `--bg #0a0b0e`, `--surface #111318`, `--surface-2 #161a21`, `--fg #f7f8f8`, `--fg-2 #c9d1dc`, `--fg-3 #8b93a1`, `--fg-4 #5f6875`, `--accent #7170ff`, `--b-optimal #38bdf8`, `--b-warm #f5a524`, `--b-hot #fb923c`, `--b-crit #ef4444`. Font: `--sans` (Inter/system), `--mono`, angka `--num` tabular.
- Header: `.hrow` = `#menuBtn`, `.avatar`, `.host` (`#hName` + `#hMeta`), `.stat` (`#led` + `#hStat`), `#bellBtn`. `.stat` = pill radius 999, font 11px, `flex:none`.
- Status sekarang ditulis di `render()` baris 1091-1092: `#hStat` = `dijeda` / `live` / `sumber mati`, `#led` dapat `.bad` saat LHM mati.
- Grafik: `hist[]` dari `/api/history`, tiap titik punya `t`. Chart **sudah** memutus garis saat nilai `null` (`flushSeg()` di baris ~1745) dan X-axis memetakan **indeks** → px, label waktu dihitung dari `hist.length * POLL`.
- Sidebar `aside.side` (#side) = brand + 4 nav link (Suhu/Grafik/Proses/Info) + foot; muncul sebagai drawer di layar sempit.
- Breakpoint cuma satu: `@media(min-width:520px)`, plus `prefers-reduced-motion` global (baris 379) yang mematikan semua animasi.
- Belum ada: `EventSource`, `AbortController`, `/api/links`, `/api/stream`, elemen apa pun untuk mode/latensi.

---

## 0. Keputusan desain yang mengikat (dan alasannya)

| # | Keputusan | Alasan |
|---|---|---|
| D1 | **Tidak ada palet baru.** Status memakai token yang sudah ada: `--b-optimal` (live), `--b-warm` (menyambung), `--b-crit` (terputus), `--fg-3` (dijeda). | Kontras sudah terukur di latar gelap (tabel §1). Nambah warna baru = dua bahasa warna untuk arti yang sama. |
| D2 | **Status + mode + latensi masuk ke SATU pill `.stat` yang sudah ada**, bukan pill kedua. | Header di 390px sudah berisi menu + avatar + nama + pill + lonceng; pill kedua bikin `#hName` terpotong. Satu pill = nol perubahan layout header. |
| D3 | **Durasi putus (`12 dtk`) `aria-hidden="true"`**, hanya teks status yang diumumkan. | Angka itu berubah tiap detik; kalau ikut di `aria-live`, screen reader membacakan "terputus 1 detik, terputus 2 detik, …". |
| D4 | **Gap grafik diisi titik `null` (padding)**, bukan cuma "jangan gambar garis". | Chart sudah memutus garis saat `null` (`flushSeg`) dan X-axis-nya berbasis indeks. Dengan padding, sumbu waktu tetap jujur (1 indeks = 1 poll) dan nol kode chart baru. |
| D5 | **Panel alamat jadi section `#secConn` di dalam konten**, bukan di sidebar, bukan modal. | Brief: user tidak nyaman dengan terminal — alamat harus terbaca langsung. Sidebar di HP = drawer tertutup (tersembunyi), modal = butuh klik ekstra. |
| D6 | **Baris alamat = tombol salin utuh setinggi 44px**, bukan ikon salin kecil di samping teks. | Target sentuh 44px; satu aksi per baris, tidak ada dua tombol berdempetan di layar 390px. |
| D7 | **Catatan ADB reverse pakai `<details>` tertutup**, bukan teks permanen. | ADB hanya dipakai kalau USB debugging aktif; teks permanen 2 baris memenuhi panel untuk hal yang jarang. Tetap bisa dihapus satu blok kalau bos menolak (plan §7 Q2). |
| D8 | **Nol CDN, nol font baru, nol library.** Ikon pakai SVG inline 16px seperti yang sudah ada. | Batasan brief §3: harus jalan offline. |

---

## 1. Token & kontras (diukur, bukan dikira)

| Peran | Nilai | Di `--bg` | Di `--surface` | Dipakai untuk |
|---|---|---|---|---|
| Teks utama | `#f7f8f8` | 18.5:1 | 17.46:1 | nama host, angka besar |
| Teks sekunder | `#c9d1dc` | 12.78:1 | 12.07:1 | isi baris |
| Teks meta | `#8b93a1` | 6.36:1 | 6.0:1 | label kecil, hint, iface |
| Teks redup | `#5f6875` | **3.49:1** | 3.29:1 | **jangan** untuk teks baru < 18px (gagal 4.5:1); dipakai existing untuk `#hMeta` 11px — pre-existing, jangan ditambah |
| live / ok | `#38bdf8` | 9.19:1 | 8.67:1 | led + teks mode Kabel? tidak — lihat bawah |
| menyambung | `#f5a524` | 9.64:1 | 9.1:1 | led + band gap |
| terputus | `#ef4444` | 5.23:1 | 4.94:1 | led + teks status |
| aksen | `#7170ff` | 5.12:1 | 4.83:1 | focus ring, tombol salin |

Aturan: teks status memakai `--fg-3` (netral) atau warna status hanya pada **led**; teks berwarna status (`--b-crit`) hanya untuk kata "terputus". Alasannya: warna led sudah membawa arti, teks berwarna ganda bikin header ramai.

Tipografi: status 11px/510 (ikut `.stat` existing), durasi 11px `--num`, mode+latensi 11px, URL alamat `--mono` 12.5px, label section 12px uppercase `letter-spacing .06em` (ikut `.shead`), hint 11.5px `--fg-3`.

---

## 2. Header: pill status + mode + latensi

```
[☰] [PC] Laptop                        ● live · Kabel 3 ms      [🔔]
         AMD Ryzen 7 · 12:04
```

Struktur (satu pill, tiga span):

```html
<div class="stat" id="connPill" role="status" aria-live="polite">
  <span class="led pulse" id="led"></span>
  <span id="hStat">live</span>
  <span id="connDur" aria-hidden="true" hidden></span>   <!-- " · 12 dtk" -->
  <span class="sep" aria-hidden="true">·</span>
  <span id="connMode">—</span>                           <!-- "Kabel 3 ms" -->
</div>
```

### 2.1 State status (presedensi atas ke bawah)

| Kondisi | `#led` | `#hStat` | `#connDur` | Arti |
|---|---|---|---|---|
| `paused` (Jeda aktif) | `.led` (tanpa pulse) | `dijeda` | hidden | user menghentikan refresh; reconnect **tidak boleh** melawannya (plan edge 7) |
| request gagal/timeout | `.led.bad` | `terputus` | tampil `· N dtk` | tidak ada data baru; N dihitung dari waktu mulai putus, naik tiap detik |
| sedang mencoba lagi | `.led.pulse` warna `--b-warm` | `menyambung…` | `· N dtk` tetap tampil | backoff berjalan; ini state antara, bukan state diam |
| live tapi LHM mati | `.led.bad` | `sumber mati` | hidden | perilaku lama dipertahankan (sensor bukan koneksi) |
| normal | `.led.pulse` | `live` | hidden | — |

Aturan transisi: `live → terputus` saat satu request gagal (timeout 1500 ms saat `live`, 1000 ms saat bukan `live`) **atau** `EventSource.onerror` (langsung `onFail()` + `pull()` segera, tanpa menunggu timer) — target AC 1: `terputus` ≤ 2 dtk. `terputus → menyambung…` saat tick backoff mulai mengirim request. `menyambung… → live` begitu ada respons sukses (reset backoff). Jangan pernah lompat `terputus → live` tanpa lewat `menyambung…`, karena user perlu melihat bahwa sistem sedang berusaha.

Backoff yang dipakai (dikunci `architecture.md` D3): **400 → 800 → 1600 → 2000 ms (cap 2000)**, reset ke 0 begitu satu request sukses. Cap 2000, bukan 3000: dengan cap 3000, jaringan yang kembali tanpa event `online` bisa baru dicoba di detik ke-3 dan melanggar AC 1 (`live` ≤ 2 dtk).

Warna led untuk `menyambung…`: tambahkan kelas `.led.warn { background: var(--b-warm); color: var(--b-warm); }` — 4 baris CSS, token sudah ada.

### 2.2 Mode + latensi (`#connMode`)

| Keadaan | Teks | Alasan |
|---|---|---|
| SSE/polling aktif, mode diketahui | `Kabel 3 ms` / `Wi-Fi 12 ms` | mode dulu, angka kedua — mata membaca kata sebelum angka |
| Mode belum diketahui (sebelum `/api/links` pertama sukses) | `—` | jangan menebak "Wi-Fi"; di adb reverse mode tidak bisa dideteksi |
| Latensi tidak terukur (belum ada sampel / >2000 ms / data basi >8 dtk) | `Kabel —` | plan edge 9: angka aneh tidak ditampilkan sebagai valid |
| Status `terputus` | mode tetap ditampilkan (nilai terakhir), latensi jadi `—` | mode terakhir masih informatif; latensi sudah tidak berlaku |

Definisi mode untuk UI: `Kabel` kalau transport aktif = SSE **dan** `current.kind === "wired"`; `Kabel` juga kalau halaman dibuka lewat `127.0.0.1` (adb reverse, `current === null`) **dan** SSE aktif — beri tanda `Kabel*` dengan `title="lewat ADB reverse / localhost"`. Kalau bukan keduanya → `Wi-Fi`. Kalau SSE jatuh ke polling, mode ikut `current.kind` (Wi-Fi/Kabel) tanpa bintang. `current === null` **tidak boleh** diisi `kind` karangan (architecture D6) — fallback-nya `Wi-Fi` atau `Kabel*` sesuai aturan di atas, tidak pernah `undefined`.

Latensi = RTT fetch di klien (plan §7.7), ditampilkan sebagai bilangan bulat ms, tanpa desimal. Di mode SSE, umur koneksi stream **bukan** latensi (architecture §3.3): angka diambil dari request non-stream terakhir. Karena itu saat SSE aktif, dashboard tetap menjalankan **probe ringan `/api/live` tiap 5 detik** (pakai `fetchJSON` yang sama, timeout 1500 ms) khusus untuk menyegarkan latensi dan memicu refresh `#secConn`.

| Aturan probe | Detail |
|---|---|
| Kesegaran | angka ms ditampilkan kalau umurnya ≤ 8 dtk; lewat itu tampil `—` (jangan tampilkan angka basi) |
| Probe latensi gagal saat SSE hidup | status **tetap** `live` — probe ini cuma pengukur, bukan penentu status; latensi jadi `—` |
| Probe sukses | reset backoff (satu request sukses = backoff 0), latensi diperbarui, `#secConn` boleh di-refresh |
| Nilai > 2000 ms / `NaN` | tampil `—` (plan edge 9) |
| Timeout fetch | **1500 ms saat `live`, 1000 ms saat state bukan `live`** (`architecture.md` D11) — saat putus, gagal harus lebih cepat supaya AC 1 (`live` ≤2 dtk) tetap mungkin |

**Dua probe berbeda, jangan disatukan (`architecture.md` D12):**

| Probe | Kapan jalan | Kalau gagal |
|---|---|---|
| Probe latensi (5 dtk) | SSE/polling `live` | tidak mengubah status, cuma latensi `—` |
| Probe stale (`sseStaleCheck`, tiap 300 ms, limit 1.8 × POLL, throttle 1200 ms) | ada sampel SSE yang telat | baru memanggil `onFail()` → `terputus`. Kalau probe **sukses**, diam: status tetap `live`, `lastSampleAt` tidak dipalsukan |
| Watchdog (`tick()`, > max(3×POLL, 10 dtk) tanpa sampel) | SSE `sseOk` | langsung tutup ES + `onFail()` + `pull()` + `startSSE()` ulang — ini penangkap half-open, karena di kondisi half-open probe-nya ikut hang |

Alasan aturan ini: sampler sesekali butuh >2 dtk (LHM/`top_processes` berat). Kalau `sseStaleCheck` 1.8 dtk langsung menandai `terputus`, UI kedip merah tiap kali sampler telat — alarm palsu yang lebih sering daripada half-open sungguhan.

### 2.3 Layar sempit

`@media (max-width:420px)`: `#connMode` menyembunyikan angka ms (span `#connLat` `display:none`), teks mode tetap. Alasan: di 390px pill jadi ~150px dan `#hName` mulai terpotong; AC 6 diuji di desktop, dan mode tetap terlihat di HP.

---

## 3. Section `#secConn` — "Alamat koneksi"

Diletakkan **setelah `#secChart`** (sebelum `#secDetail`), plus satu item nav sidebar "Koneksi" (`href="#secConn"`, ikon SVG 16px garis `currentColor`) supaya konsisten dengan 4 nav yang ada.

```
Alamat koneksi                              buka alamat ini di HP
┌──────────────────────────────────────────────────────────────┐
│ [Kabel]  http://192.168.42.12:8765            ● dipakai       │
│          Remote NDIS Compatible Device · salin alamat        │
├──────────────────────────────────────────────────────────────┤
│ [Wi-Fi]  http://192.168.100.88:8765                          │
│          Wi-Fi · salin alamat                                │
└──────────────────────────────────────────────────────────────┘
▸ Pakai ADB reverse (USB debugging)  —  adb reverse tcp:8765 tcp:8765
```

### 3.1 Baris link (`.lnk`)

| Elemen | Spec |
|---|---|
| Kontainer | `.lnk` = `<button type="button">` selebar 100%, `min-height:56px`, padding `10px 12px`, radius `--r-sm`, border `1px solid var(--line)`, background `var(--surface-2)`, text-align left, `display:grid; grid-template-columns:auto 1fr; gap:2px 10px` |
| Badge jenis | `.lnk .kind` = 10px uppercase `letter-spacing .06em`, padding `2px 6px`, radius 6px. `wired` → warna `--b-optimal`, border `rgba(56,189,248,.35)`, bg `rgba(56,189,248,.12)`. `wifi` → `--fg-3`, border `var(--line)`, bg `rgba(255,255,255,.03)`. Teks: `Kabel` / `Wi-Fi` |
| URL | `--mono` 12.5px `--fg`, satu baris, `overflow-wrap:anywhere` (bukan ellipsis — alamat harus terbaca utuh) |
| Sub-baris | `iface` + `· salin alamat`, 11px `--fg-3` |
| Penanda aktif | `● dipakai` 10.5px `--b-optimal` di kanan baris, hanya untuk link yang cocok `Host` (`current`); kalau `current === null` tidak ada penanda |
| Aksi klik | Salin URL ke clipboard, lalu teks sub-baris berubah jadi `tersalin ✓` selama 1.6 dtk (warna `--b-optimal`), kembali sendiri. Kalau `navigator.clipboard` tidak ada/gagal: tampilkan `salin manual: pilih teks di atas` |
| Hover/active | `border-color: rgba(113,112,255,.45)`, `background: rgba(113,112,255,.08)`; `:active` `translateY(1px)`; `:focus-visible` outline 2px `--accent` offset 2px |
| `up:false` | tidak dirender sama sekali (plan edge 28: jangan suruh user membuka IP mati) |

### 3.2 Catatan ADB (D7)

`<details>` tertutup default, ringkasan: `Pakai ADB reverse (USB debugging)`. Isi: satu baris kode `--mono` 12px `adb reverse tcp:8765 tcp:8765` + satu kalimat `lalu buka http://127.0.0.1:8765 di HP`. Alasan ditulis di sini: ADB reverse tidak muncul sebagai interface (plan edge 29), jadi tidak ada di daftar link dan tidak bisa ditandai otomatis.

### 3.3 State panel

| State | Tampilan |
|---|---|
| Loading (sebelum `/api/links` pertama jawab) | 2 baris skeleton setinggi 56px, `background: linear-gradient(90deg, var(--surface-2), #1b2029, var(--surface-2))` + animasi shimmer 1.4s; teks `membaca alamat…` untuk screen reader (`aria-busy="true"` di panel) |
| Sukses ≥1 link | daftar baris seperti §3.1 |
| Sukses tapi cuma 1 link (tanpa kabel) | tetap tampil 1 baris + catatan kecil di bawah: `Mode kabel belum terdeteksi.` (11.5px `--fg-3`) — jujur, bukan error |
| Gagal fetch `/api/links` | baris teks: `Alamat belum bisa dibaca. Coba lagi setelah koneksi kembali.` + tombol `Coba lagi` (`.btn-mini`, 32px, `btnRefresh`-style). Panel **tidak** menghalangi bagian lain halaman |
| Kosong (server jawab tapi `links: []`) | `Tidak ada alamat aktif.` — sama seperti gagal tapi tanpa tombol coba lagi |

Panel di-refresh: sekali saat load, saat status berubah jadi `live` setelah `terputus`, tiap probe 5 detik saat SSE aktif (§2.2), dan saat `#btnRefresh` diklik. Tidak tiap detik (hemat, dan alamat jarang berubah).

---

## 4. Grafik: gap jujur (AC 2)

### 4.1 Padding gap sebelum render

`hist` dari server berupa array titik `{t, ...}`. Ambang gap **bukan** konstanta `1.5 × POLL` (itu bikin 238 band palsu saat sampler telat) — pakai median nyata (`architecture.md` §2, `plan.md` §4 #15, keputusan Kaze di `dashboard.html:2298`):

```
median  = median dari 60 interval terakhir (t[i] - t[i-1])
thresh  = max(2.5 × median, 5000 ms)
gapMs(i) = t[i] - t[i-1]
kalau gapMs > thresh:
    sisipkan floor(gapMs / median) - 1 titik {__gap: true} di antara keduanya
```

Aturan tambahan:
- Gap **< 3000 ms tidak pernah ditandai**, walau median-nya kecil. Sampler yang telat 1-2 dtk bukan "terputus".
- Pembagi padding pakai `median`, bukan `POLL`, supaya jumlah titik sisipan mengikuti irama data yang sebenarnya.
- Titik sisipan ditandai `{__gap: true}` (bukan sekadar semua-null) — chart butuh penanda itu untuk membedakan lubang data dari sensor yang mengembalikan `null` (mis. GPU tidak ada).
- Efek visual: `flushSeg()` yang sudah ada memutus garis, dan karena X-axis berbasis indeks, jarak horizontal antar titik tetap 1 sampel → sumbu waktu (`-12m`, `-6m`, `kini`) tidak berbohong.
- Nol perubahan pada fungsi chart selain memastikan titik gap dilewati tooltip/hover (plan edge 32).

### 4.2 Penanda gap di kanvas

| Elemen | Spec |
|---|---|
| Band | `fillRect` vertikal dari `plotT` ke `plotB` selebar gap, `rgba(245,165,36,.10)` + garis tepi kiri/kanan 1px `rgba(245,165,36,.28)` (putus-putus 3px) |
| Label | Di tengah band, 9px `--mono`, warna `#8b93a1`, teks `terputus 12 dtk`. Kalau lebar band < 46px, label **tidak** digambar (numpang tooltip) |
| Batas atas | Hanya satu label per gap, tidak ditumpuk dengan label ambang panas (`--b-hot`) |
| Tooltip/hover | Indeks `null` dilewati; hover di area gap menampilkan satu baris `data hilang · 12 dtk` di tooltip yang sama |
| Motion | Tidak ada animasi pada band (prefers-reduced-motion aman) |

### 4.3 Hubungan dengan status

Gap di grafik = **data tidak ada di server** (server restart tanpa persist, atau sampel terlewat). Putusnya Wi-Fi **tidak** membuat gap: laptop tetap merekam, HP cuma tidak bisa mengambil. Jadi setelah `live`, `pullHist()` wajib menggambar ulang penuh (plan edge 16) — grafik langsung terisi kembali tanpa padding palsu. Dua hal ini berbeda dan tidak boleh dicampur di UI: status header = kondisi koneksi sekarang; band gap = lubang data historis.

---

## 5. Alert koneksi (pakai `.alerts` yang sudah ada)

Saat status masuk `terputus` lebih dari 3 detik, dorong satu alert ke `#alerts` (format existing `.al`): tag `KONEKSI`, isi `Koneksi ke laptop terputus`, `why` = `12 dtk`. Alert hilang otomatis begitu `live` kembali. Jangan pakai lonceng (`renderBell`) untuk ini — lonceng untuk alert sensor (suhu), mencampurnya membuat riwayat dismiss user kacau.

---

## 6. State wajib — ringkasan

| Komponen | Loading | Empty | Error | Sukses |
|---|---|---|---|---|
| Pill status | `menghubungkan…` di `#hMeta` (sudah ada) | — | `terputus · N dtk` + led merah | `live` + mode + latensi |
| `#connMode` | `—` | `—` | mode terakhir, latensi `—` | `Kabel 3 ms` / `Wi-Fi 12 ms` |
| `#secConn` | 2 baris skeleton + `aria-busy` | `Tidak ada alamat aktif.` | teks + `Coba lagi` | daftar baris + penanda `dipakai` |
| Grafik | `hist` kosong → kosong biasa (existing) | — | band gap + label `terputus N dtk` | kurva penuh |
| Alert koneksi | — | — | muncul setelah putus >3 dtk | hilang saat live |

---

## 7. Copy deck (Bahasa Indonesia, dikunci)

| Konteks | Teks |
|---|---|
| Status live | `live` |
| Sedang mencoba | `menyambung…` (elipsis satu karakter `…`) |
| Putus | `terputus` + ` · 12 dtk` |
| Dijeda | `dijeda` (existing) |
| Sumber mati | `sumber mati` (existing) |
| Mode | `Kabel`, `Wi-Fi`, `Kabel*` (adb) |
| Latensi tak terukur | `—` |
| Judul section | `Alamat koneksi` |
| Hint section | `Buka alamat ini di HP` |
| Sub-baris link | `{iface} · salin alamat` → setelah klik `{iface} · tersalin ✓` |
| Penanda aktif | `dipakai` |
| Tanpa kabel | `Mode kabel belum terdeteksi.` |
| Gagal ambil links | `Alamat belum bisa dibaca. Coba lagi setelah koneksi kembali.` |
| Tombol coba lagi | `Coba lagi` |
| Kosong | `Tidak ada alamat aktif.` |
| ADB ringkas | `Pakai ADB reverse (USB debugging)` |
| ADB isi | `adb reverse tcp:8765 tcp:8765` + `lalu buka http://127.0.0.1:8765 di HP` |
| Gap grafik | `terputus 12 dtk` |
| Tooltip gap | `data hilang · 12 dtk` |
| Alert koneksi | tag `KONEKSI` · `Koneksi ke laptop terputus` · `12 dtk` |

Nada: sama seperti teks existing — huruf kecil, tanpa tanda seru, tanpa emoji.

---

## 8. Aksesibilitas

1. Pill status `role="status" aria-live="polite"`; durasi putus `aria-hidden="true"` (D3) supaya tidak dibacakan tiap detik.
2. Baris alamat = `<button>` asli (bukan `div` dengan onclick) → bisa Tab, Enter, dan dibacakan sebagai tombol. `aria-label` = `Salin alamat {url}`.
3. `#secConn` punya `<h2>` (ikut pola `.shead` existing) supaya masuk struktur heading.
4. Kontras teks baru ≥4.5:1 (tabel §1). `--fg-4` (3.49:1) tidak dipakai untuk teks baru.
5. Target sentuh: baris alamat 56px, tombol `Coba lagi` 32px tinggi (konsisten dengan tombol footer existing 28-32px; ini pengecualian yang dicatat, bukan diabaikan).
6. `:focus-visible` outline 2px `--accent` offset 2px di semua kontrol baru.
7. `prefers-reduced-motion: reduce` (blok global existing baris 379) sudah mematikan shimmer skeleton dan pulse; pastikan skeleton tidak pakai `animation` inline yang lolos dari aturan itu.
8. Gap tidak hanya dikodekan lewat warna: ada label teks `terputus N dtk` dan tooltip `data hilang`.
9. Status tidak hanya lewat warna led: selalu ada teks (`live` / `terputus` / `menyambung…`).

---

## 9. Responsif

- Satu breakpoint existing: `520px`. Di bawah 520px: `.lnk` tetap satu kolom (badge di kiri atas, URL di kanan), `#secConn` full width; skeleton 2 baris.
- `@media (max-width:420px)`: sembunyikan angka ms di pill (mode tetap). Alasan: menjaga `#hName` tidak terpotong di 390px.
- Tidak ada horizontal scroll: URL panjang pakai `overflow-wrap:anywhere` (bukan ellipsis) — alamat harus bisa dibaca utuh.
- Di 1440px: `body` sudah `max-width:880px` → panel tidak melebar; daftar link tetap satu kolom (tidak perlu grid dua kolom, jumlah link maksimal 2-3).

---

## 10. Di luar spec ini

- Tidak ada perubahan pada: sidebar drawer, lonceng + dismiss, donut memori, bar per core, kartu RAM slot, kurva halus, tooltip suhu, 5 tombol footer, lembar konfirmasi restart/matikan.
- Tidak ada halaman baru, tidak ada modal baru, tidak ada file baru selain `docs/ui-spec.md` ini.
- Tidak ada kontrol user untuk memilih transport (SSE vs polling) — otomatis, sesuai plan.
- Tidak ada penghitung "uptime koneksi" atau grafik latensi historis: brief tidak minta, dan menambah grafik baru = fitur baru.

## 11. Risiko yang gw catat

1. **`#connMode` bergantung pada `current.kind`** — kalau `/api/links` gagal saat halaman dibuka, mode tampil `—` sampai panel berhasil dimuat ulang. Diterima: lebih baik `—` daripada menebak.
2. **Mode `Kabel*` (adb reverse) adalah tafsiran UI**, bukan data dari server: server tidak bisa membedakan localhost dari adb. Kalau nanti server menambah penanda sendiri, bintang itu harus diganti.
3. **Label gap tidak muncul di band < 46px** — gap pendek (2-3 detik) hanya terlihat sebagai garis putus + tooltip. Diterima; memaksa label akan bertabrakan dengan label ambang.
4. **Skeleton shimmer butuh keyframes baru** — pastikan ada di dalam blok yang dimatikan `prefers-reduced-motion` (existing rule `*{animation:none!important}` sudah menangani, tapi cek ulang saat QA).
5. **`--fg-4` 3.49:1** sudah dipakai `#hMeta` existing (11px). Bukan bagian revisi ini; kalau mau dibersihkan, itu tiket terpisah.
