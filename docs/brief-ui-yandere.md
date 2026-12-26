# BRIEF — Adopsi UI "yandere" ke aplikasi monitoring

Referensi : `C:\Ouput Shiro\Monitoring\Design\monitoring-yandere (10).html` (172 KB, satu file)
Target    : `C:\Users\sevar\laptop-monitor\dashboard.html` (+ `server.py` kalau perlu)
Sifat     : **ganti tampilan**, semua fungsi & data real-time yang sudah jalan tetap jalan.

---

## 0. Anatomi referensi (fakta dari file, jangan dikira-kira)

**Tema.** `<html data-theme="yandere">` default, bisa diganti ke `normal` lewat tombol `#mode`.
Pilihan disimpan di `localStorage` key `tema`. Tema menentukan palet CSS var, font judul,
dan semua ornamen (darah, bisikan, tangan, noda).

**Font.** `Gochi Hand` (judul), `Reenie Beanie`, body `Roboto` — diambil dari Google Fonts
lewat `<link>`. **Wajib di-embed** (woff2/ttf → base64 di CSS) supaya jalan offline;
jaringan ke fonts.gstatic.com tersedia saat ini, jadi bisa diunduh.

**Struktur DOM (urutan persis):**
```
header:  button#menu (☰) · img#av (base64) · h1 "Dokuganryu" + small "Intel Core i5-13450HX"
         · button#full (⛶) · button#mode · svg#drip
nav#nav   (diisi JS: Suhu, Grafik, Koneksi, Proses, Info)
main:
  section#hero   img maskot · #say · #since · svg#ekg (path#pulse, g#gg, path#heart)
  h2#suhu        → #temps   (4 kartu: CPU, GPU, SSD, FPS)
  h2             → .card.mem  (#donut, #memPct, #memList, #memTot)
  h2             → #ram     (2 kartu slot)
  h2             → .card.cores#cores (10 batang)
  h2             → .three#power (6 kartu)
  h2#grafik      → .plot svg#chart (polyline) + label 90/70/50/30°C + #legend + .pool
  h2#koneksi     → .card.row (span "Mode USB" + b#conn "Aktif")
  h2#proses      → #procs
  h2#info        → .card.mute ("Sumber: LibreHardwareMonitor, 220 sensor")
  .btns          → Segarkan · #pause (Jeda/Lanjut) · data-ask="Restart" · data-ask="Matikan"
dialog#dlg       → #dt, #dp, tombol Batal + #ok
```

**Kontrak data.** Fungsi `render(data)` menggambar semuanya. Bentuk `data`:
```js
{
  w, load, core,            // watt CPU, % beban CPU, suhu CPU
  gload, gw, vram,          // % GPU, watt GPU, suhu VRAM
  cpu, gpu, ssd, fps,       // suhu CPU, GPU, SSD, FPS
  ram: [t1, t2],            // suhu 2 slot
  mem: [aplikasi, cache, buffer],   // persen, 3 angka
  cores: [..10 suhu..],
  power: { 'Daya CPU': '13 W', 'Clock': '1.81 GHz', ... },  // 6 entri
  procs: [[nama, '8% / 2.1 GB'], ...]
}
hist = { cpu: [...60], gpu: [...60], ssd: [...60] }   // 60 titik
```
Di file referensi ada `setInterval` yang mengisi `data` dengan `rnd()` (data palsu).
**Loop itu wajib dibuang** dan diganti data dari server kita.

**Perilaku yang sudah ada di referensi dan harus dipertahankan:**
`theme()` (ganti tema + judul h2 dari `data-n`/`data-y`), `#menu` buka `#nav`,
`#pause` (Jeda/Lanjut), `data-ask` buka `#dlg` lalu `#ok` menjalankan aksi,
`#full` fullscreen, `#say` ganti kalimat berkala, `#since` hitung waktu,
`visibilitychange` ganti `document.title`, dan semua animasi (darah, bisikan,
EKG, ombak) — termasuk `prefers-reduced-motion`.

---

## 1. Yang WAJIB tetap jalan (dari aplikasi sekarang)

1. **Data real-time** — SSE `/api/stream` + fallback polling `/api/live`, reconnect
   otomatis (AbortController 1500 ms, backoff 400→2000 ms), status `live`/`menyambung`/`terputus`.
2. **Riwayat 60 menit** — `/api/history` (bersumber `logs/history-YYYYMMDD.jsonl`), grafik
   terisi, gap jujur (garis putus, tidak disambung palsu).
3. **Kontrol** — Segarkan, Jeda, Restart, Matikan (token `X-Control-Token` + JSON, sama
   seperti sekarang), konfirmasi lewat `#dlg`.
4. **Mode USB** — status koneksi + aksi `POST /api/usb/connect` (adb reverse) + pesan error
   yang jelas; daftar alamat dari `/api/links`.
5. **Fullscreen**, **ganti tema**, **menu navigasi**.
6. **Angka & ambang** — band suhu (optimal/hangat/panas/kritis) tetap dari `config.json`,
   bukan angka baru.
7. **Semua endpoint server tidak berubah** (`/api/live`, `/api/history`, `/api/stream`,
   `/api/links`, `/api/usb/connect`, `/api/usb/status`, `/api/health`, `/api/restart`, `/api/shutdown`).

## 2. Pemetaan data (referensi ← server kita)

| `render(data)` | Sumber di `/api/live` | Catatan |
|---|---|---|
| `cpu` | `data.cpu.temp` | |
| `core` | `data.cpu.temp_max_core` | suhu core terpanas |
| `load` | `data.cpu.load` | |
| `w` | `data.cpu.power` | watt |
| `gpu` | `data.gpu.temp` | |
| `gload` | `data.gpu.load` | |
| `gw` | `data.gpu.power` | |
| `vram` | `data.gpu.temp_mem` | |
| `ssd` | `data.storage.temp` | |
| `fps` | `data.fps.fps` | `null` → tampil `--` |
| `ram[]` | `data.memory.dimms[].temp` | 2 slot |
| `mem[]` | `data.memory.used_gb / total_gb` | bagi terpakai: aplikasi 65%, cache 27%, buffer 8% (sama seperti dashboard lama) |
| `cores[]` | `data.cpu.cores[].temp` | 10 batang; label P1–P6 lalu E1–E4 seperti referensi |
| `power{}` | `cpu.power`, `cpu.clock`?, `cpu.voltage`?, `gpu.power`, `gpu.temp_mem`, `system.disk_free_gb` | 6 label persis referensi: Daya CPU, Clock, Tegangan, Daya GPU, VRAM, Disk C: |
| `procs[]` | `data.system.top[]` | `nama`, `"cpu% / mem GB"` |
| `hist.cpu/gpu/ssd` | `/api/history` (`cpu`, `gp`, `ss`) | 60 titik terakhir |
| `#conn` | `/api/links` + status koneksi | lihat §3 |

## 3. Fitur yang tidak punya tempat di referensi — cara menaruhnya

Aturan: **jangan menambah elemen visual baru** dan jangan menambah efek di luar referensi.
Pakai elemen yang sudah ada. Kalau ragu, tanya orchestrator, jangan diam-diam dibuang.

| Fitur lama | Tempat di UI baru |
|---|---|
| Status koneksi (live/menyambung/terputus) | kartu **Koneksi** yang sudah ada: `span` kiri jadi "Mode USB"/"Mode Wi-Fi", `b#conn` jadi "Aktif"/"Menyambung…"/"Terputus" |
| Tombol Koneksi USB | kartu Koneksi itu dijadikan bisa ditekan (tombol) → `POST /api/usb/connect`, pesan error masuk ke `#dlg` atau `#say` |
| Alamat dari `/api/links` | tampilkan di kartu **Detail perangkat** (baris teks, bukan komponen baru) |
| Notifikasi/alert suhu | `#dlg` (judul + isi) saat melewati ambang, atau cukup lewat warna/teks kartu yang sudah ada di referensi ("Terlalu panas, sayang!") |
| Panel lipat | h2 yang sudah ada dijadikan bisa ditekan untuk buka-tutup isinya (tanpa chevron baru) |
| Tooltip grafik | saat chart disentuh, angka muncul di `#legend` (bukan kotak baru) |

## 4. Batasan

- **Tampilan wajib sama persis** dengan referensi: layout, warna, tipografi, ornamen,
  animasi. Jangan ubah konsep, jangan tambah efek.
- Jalan offline: font di-embed, tanpa CDN saat runtime, tanpa library baru.
- Tanpa dependensi Python baru.
- Windows, venv `.venv\Scripts\python.exe`, port 8765, LHM 8085.
- Jangan mengubah `config.json` (kecuali menambah key baru bila perlu).
- Performa: animasi referensi berat (banyak rAF + SVG filter). Pastikan tetap jalan di HP;
  hormati `prefers-reduced-motion` seperti referensi.

## 5. Acceptance criteria

1. Buka `http://<ip>:8765` di 390×844 → tampilan sama dengan referensi (bandingkan screenshot
   per section: header, hero, suhu, memori, RAM, core, daya, grafik, koneksi, proses, info, tombol).
2. Tidak ada data palsu (`rnd()`/`Math.random`) yang mengisi angka sensor. Semua angka dari server.
3. Grafik 60 menit terisi dari `/api/history`; putus jaringan → garis putus + label.
4. SSE jalan; kalau gagal → fallback polling; status di kartu Koneksi berubah.
5. Tombol Segarkan / Jeda / Restart / Matikan jalan (dialog konfirmasi untuk 2 terakhir).
6. Fullscreen masuk/keluar; tema yandere ⇄ normal; pilihan tema tersimpan setelah reload.
7. Mode USB: kartu Koneksi bisa ditekan, memanggil `/api/usb/connect`, pesan error jelas.
8. Menu ☰ membuka nav dengan 5 tautan yang melompat ke section benar.
9. Tidak ada error di konsol; tidak ada CDN eksternal saat runtime (cek Network tab).

## 6. Alur kerja

| Fase | Agent | Output |
|---|---|---|
| 1 | planner | `docs/plan-yandere.md` |
| 2 | architect + uiux (paralel) | `docs/architecture-yandere.md` + `docs/ui-spec-yandere.md` |
| 3 | backend (kalau perlu) + frontend | `server.py` / `dashboard.html` |
| 4 | QA | `docs/bug-report-yandere.md` |

Semua agent **wajib membaca file referensi** sebelum menulis apa pun.
