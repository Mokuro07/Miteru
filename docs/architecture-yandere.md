# ARCHITECTURE-YANDERE — Kontrak data UI yandere (`/api/live`, `/api/stream`, `/api/history`, `/api/links`, USB/kontrol)

Repo: `C:\Users\sevar\laptop-monitor` (bukan repo git) · Server tidak diubah (D17: B1 verifikasi, B2 hanya kalau ada field kurang — **tidak diperlukan**)
SSOT: `docs/brief-ui-yandere.md` · Rencana: `docs/plan-yandere.md` (revisi r1) · Visual: `docs/ui-spec-yandere.md`
Dokumen ini **kontrak data final** untuk `@kaze_frontend` dan QA. Semua nilai di §0–§2 diverifikasi langsung dari server yang jalan di `127.0.0.1:8765` (LHM hidup, 23 Des 2026).

---

## 0. Fakta terverifikasi (dari respons nyata, bukan asumsi)

| Hal | Nilai nyata |
|---|---|
| `GET /api/live` | **Envelope**: `{ok, data, config, control_token, lhm, lhm_error, samples}`. Snapshot ada di **`envelope.data`** — bukan di root. |
| `GET /api/stream` | SSE; `retry: 2000`, tiap sampel `event: sample` + `data: <JSON envelope yang sama persis dengan /api/live>`, heartbeat `: ping` tiap `stream_heartbeat_seconds` (15 dtk). |
| `GET /api/history` | `{"history": [ … ]}` — **dibungkus key `history`**. `t` = `int` epoch **DETIK** (contoh `1798017901`), bukan ms. Mesin ini: n=3600. |
| `data.ts` | float epoch **detik** (`1798022073.158961`); `data.time` string jam, `data.date` string tanggal. |
| `GET /api/links` | `{"links": [{"url","ip","kind","iface","up"}], "current": {…} \| null}`; `kind` = `"wifi"`/`"wired"`; `current` = link yang `ip`-nya cocok dengan header `Host` (dari `127.0.0.1` → `null`; dari HP via LAN → link Wi-Fi). |
| `memory.dimms[]` | `{name, temp, max, slot}` — **4 key, tanpa metadata kapasitas**. Contoh: `{"name":"Slot 1","temp":58.0,"max":61.8,"slot":1}` |
| `memory.slots[]` | `{slot, label, temp, min, max, high_limit, critical_limit, manufacturer, part, locator, capacity_gb, speed_mts, mem_type, capacity_lhm_gb, pct_of_limit, band}` — **metadata di sini**. Contoh: `capacity_gb 12.9`, `mem_type "DDR5"`, `speed_mts 4800`, `band "hot"` |
| `cpu` | `temp, temp_max_core, load, power, clock, voltage, name ("13th Gen Intel Core i5-13450HX"), band ("optimal"), band_limits, cores[].{name,temp,min,max,clock}` — mesin ini 10 core (`P-Core #1`…) |
| `gpu` | `temp 59.8, load 22.0, power 25.4, temp_mem 64.0, band "optimal"` |
| `storage` | `temp 43.0, band "optimal", life 91.0, free_gb 71.5, read 0.0, write 23.6` |
| `fps` | `{fps: null, band: "cool", status: "STANDBY", …}` — `null` saat tidak ada game; key selalu ada |
| `system` | `top: [ {pid, name, cpu, mem} ×5 ]` (bisa `[]` ±20 dtk pertama setelah start, cache `TOP_REFRESH_S=30`), `disk_free_gb 70.2`, `uptime_s`, `cores 16`, `cores_physical 10` |
| `data.alerts[]` | `[{level:"warning", band:"hot", kind:"ram", label:"Suhu Slot 1", text:"58.3°C", value:58.3}]` — **tidak dipakai render** (D7/plan #10: cukup `band` per sensor) |
| `envelope.config` | `{allow_shutdown, bands, history_minutes, poll_seconds, port}` — **tidak ada `top_processes`** di envelope (adapt fallback 5; lihat §2) |
| `control_token` | di envelope `/api/live` & tiap event SSE → klien simpan ke `CONTROL` |
| Font / gambar | `@font-face` = 2 (Gochi Hand 400, Reenie Beanie 400, base64 woff2 latin), 0 `<link>` eksternal; 2 gambar base64 hash sama dengan referensi |

---

## 1. Kontrak API (semua endpoint **lama**, tidak ada yang baru)

### 1.1 `GET /api/live` — envelope

```json
{
  "ok": true,
  "lhm": true,
  "lhm_error": null,
  "samples": 1234,
  "control_token": "…",
  "config": {"allow_shutdown": true, "bands": {…}, "history_minutes": 60, "poll_seconds": 1, "port": 8765},
  "data": {
    "ts": 1798022073.158961, "time": "17:34", "date": "23/12",
    "cpu": {"temp": 79.0, "temp_max_core": 77.0, "load": 39.8, "power": 57.4, "clock": 4318.5,
            "voltage": 1.229, "name": "13th Gen Intel Core i5-13450HX", "band": "optimal",
            "band_limits": {…}, "cores": [{"name": "P-Core #1", "temp": 70.0, …}]},
    "gpu": {"temp": 59.8, "load": 22.0, "power": 25.4, "temp_mem": 64.0, "band": "optimal"},
    "storage": {"temp": 43.0, "band": "optimal", "life": 91.0, "free_gb": 71.5, "read": 0.0, "write": 23.6},
    "fps": {"fps": null, "band": "cool", "status": "STANDBY"},
    "memory": {"used_gb": 15.0, "total_gb": 25.8, "dimms": [{"name","temp","max","slot"}],
               "slots": [{"slot","label","temp","capacity_gb","mem_type","speed_mts","band","critical_limit"}]},
    "system": {"top": [{"pid","name","cpu","mem"}], "disk_free_gb": 70.2},
    "alerts": [{"level","band","kind","label","text","value"}],
    "source": {"lhm_sensors": 200}
  }
}
```

Aturan: field boleh `null` (mis. `fps.fps`, `gpu.power` idle, `cpu.clock`/`voltage`); key tetap ada. Klien wajib `null`-safe → tampil `--` (plan #1–2). `system.top` boleh `[]` di sampel awal (plan #8).

### 1.2 `GET /api/stream` (SSE)

```
retry: 2000

event: sample
data: {"ok":true,"data":{…},"config":{…},"control_token":"…",…}

: ping
```

- Payload `sample` = **envelope yang sama dengan `/api/live`** → `JSON.parse(ev.data)` lalu kirim ke `onLive(snap)` / `adapt(snap)`.
- `: ping` komentar heartbeat — diabaikan `EventSource`, bukan event.
- Header: `Content-Type: text/event-stream; charset=utf-8`, `Cache-Control: no-cache`, `Connection: close`.
- Klien: `es.addEventListener('sample', …)`; saat `sseFailed`/`error` → fallback polling `/api/live` (AbortController 1500 ms, backoff 400→2000 ms), reconnect di `online`/`visibilitychange`/`pointerdown`; **jangan dua transport aktif** (plan #22).
- Status kartu Koneksi: `Aktif` (live) / `Menyambung…` (connecting) / `Terputus` (down); `paused` hanya di tombol `#pause` (plan #23–24).

### 1.3 `GET /api/history` — chart 60 menit

```json
{"history": [{"t": 1798017901, "cpu": 63.0, "gp": 53.7, "ss": 40.0, "rm": 56.8, "ld": 37.3,
              "pw": 38.7, "gpw": 15.7, "bt": 78.2, "fps": null, "r1": 54.0, "r2": 56.8, "vrm": 60.0}]}
```

- Ambil `res.history` (bukan `res`). Ambil **60 titik terakhir**; urutkan naik by `t`; buang duplikat `t` (plan #14).
- **`t` = epoch DETIK (int).** Jangan pernah dibandingkan dengan ambang milidetik.
- **Gap** (D10 r1): `median` = median selisih `t` dari 60 titik; `thresh = max(2.5 × median, 5)` **detik**; `t[i] - t[i-1] > thresh` → putus segmen; label di `#legend` `terputus N dtk` (N = `round(dt)`).
- Nilai `null` (`cpu`/`gp`/`ss` bisa null) → putus segmen, **jangan** dianggap 0 (plan #13).
- Segmen < 2 titik tidak digambar (polyline butuh ≥2), tapi nilainya tetap untuk legend (plan #16).
- Mapping ke seri chart: `cpu → cpu`, `gpu → gp`, `ssd → ss`.
- `hist` < 60 titik (server baru start) → gambar yang ada, x tetap tersebar 0..59 (plan #12).

### 1.4 `GET /api/links`

```json
{"links": [{"url": "http://192.168.100.20:8765/", "ip": "192.168.100.20", "kind": "wifi", "iface": "Wi-Fi", "up": true}], "current": null}
```

- Dipakai D6: baris alamat di kartu Detail — `Wi-Fi · http://<ip>:<port>` / `Kabel · …`; link yang sama dengan `current` (bukan `null`) ditandai `(ini)`. Refresh tiap 30 dtk + saat status koneksi berubah. Gagal → jangan tambah baris (plan #35).
- `current` ditentukan server dari header `Host`; dari `127.0.0.1` nilainya `null` (normal, bukan error).

### 1.5 `POST /api/usb/connect` (kontrak sprint UI, tidak berubah)

- Request: `POST`, header `Content-Type: application/json` + `X-Control-Token: CONTROL`, body `{}`, `AbortController` 8 dtk. Klien: `usbBusy` + `aria-busy` + `#conn` = `Menyambung…` (plan #31, #36).
- Respons 200: `{ok, state, serial, adb_found, error}` — `state ∈ device|unauthorized|offline|none`; `error` string verbatim atau `null`.
- Pemetaan klien (`#dlg` judul "Koneksi USB", isi = pesan, `#ok` cuma menutup — tidak POST apa pun, plan #33):

| Kondisi | Isi `#dlg` | Aksi |
|---|---|---|
| 200 + `ok:true` | — | `location.href = "http://127.0.0.1:8765/"` |
| 200 + `ok:false` | `data.error` verbatim (`HP belum terdeteksi` / `HP belum diizinkan (tekan Allow di HP)` / `HP offline — cabut lalu colok ulang kabel USB` / `adb tidak ditemukan` / `adb reverse gagal: …`) | kartu aktif lagi |
| 403 | `body.error` verbatim kalau ada dan ≠ `token salah` (kill-switch `allow_shutdown=false`); selain itu `Sesi kontrol ditolak (token)` | kartu aktif lagi |
| Abort 8 dtk | `Server tidak menjawab (timeout)` | kartu aktif lagi |
| HTTP lain / non-JSON | `body.error` verbatim, else `Server membalas HTTP <kode>` / `Balasan server tidak valid` | kartu aktif lagi |
| localhost (`127.0.0.1`/`localhost`/`[::1]`) | — | kartu `disabled`, label "Mode USB" + "Aktif", tanpa POST (plan #34) |

- Daftar lengkap state/error & guard ada di `docs/architecture-ui.md` §1.2 (acuan tunggal; jangan bikin versi kedua).

### 1.6 `POST /api/restart`, `POST /api/shutdown`

- Sama seperti sprint UI: token + `Content-Type: application/json`, body `{}`; `shutdown` boleh `{"lhm": true}`. 403 token → `#dlg` "Sesi kontrol ditolak (token)", tanpa retry (plan #26). Restart → server `os._exit` → SSE putus → `Terputus` → auto-reconnect (plan #25). Dialog `#dlg` hanya satu: kalau sudah terbuka jangan `showModal()` dua kali; `#ok` menjalankan aksi terakhir (plan #27).

---

## 2. Kontrak `adapt(snap)` — satu pintu data → tampilan

**Input:** envelope `/api/live` atau payload event `sample` (keduanya sama). `adapt` sendiri yang membuka `snap.data`; pemanggil **jangan** unwrap dua kali.

**Output** (bentuk aktual `dashboard.html:230-292`, dipakai `render(d)`):

| Key | Tipe | Sumber | Catatan |
|---|---|---|---|
| `ready` | bool | selalu `true` | `false` hanya objek kosong awal (lihat `emptyData()`) |
| `w` | number\|null | `cpu.power` | W |
| `load` | number\|null | `cpu.load` | % |
| `core` | number\|null | `cpu.temp_max_core` | °C |
| `gload` | number\|null | `gpu.load` | % |
| `gw` | number\|null | `gpu.power` | W |
| `vram` | number\|null | `gpu.temp_mem` | °C |
| `cpu`,`gpu`,`ssd` | number\|null | `cpu.temp`, `gpu.temp`, `storage.temp` | °C |
| `fps` | number\|null | `fps.fps` | `0` valid; hanya `null` → `--` |
| `ram[]` | array `{slot,t,band,warm,label}` | `memory.dimms[]` + `memory.slots[]` | **`t` = `dimms[i].temp` (fallback `slots[i].temp`)**; `label` = `mem_type + capacity_gb GB` dari `slots[]` (fallback `capacity_lhm_gb`); `band` = `slots[].band`; maks 2 kartu |
| `mem[]` | `[use*0.65, use*0.27, use*0.08]` | `memory.used_gb / total_gb` | `use` di-clamp 0..100 (plan #4) |
| `memTot` | string | `used_gb / total_gb` | `"15.0 / 25.8 GB"`; null → `"-- / -- GB"` |
| `cores[]` | number\|null[] | `cpu.cores[].temp` | panjang = panjang array (10 di mesin ini); jangan hardcode |
| `power{}` | 6 key string siap tampil | `cpu.power`, `cpu.clock/1000` (GHz), `cpu.voltage`, `gpu.power`, `gpu.temp_mem`, `system.disk_free_gb` | null → `--` |
| `procs[]` | array `[name, "x% / y GB"]` | `system.top[]` | slice `(snap.config && snap.config.top_processes) \|\| 5` — **`config.top_processes` tidak ada di envelope**, jadi praktis selalu fallback 5; `top` kosong → array kosong (jangan crash) |
| `bands{}` | `{cpu,gpu,ssd,fps}` | `*.band` | untuk teks "Terlalu panas, sayang!" & re-arm alert (D4) |
| `limits{}` | `{cpu,gpu,ssd}` | `*.band_limits` | untuk dialog critical |
| `ssdDetail` | string | `storage.life/free_gb/read/write` | bagian yang null dihilangkan (plan #7) |
| `src` | string | `data.source.lhm_sensors` | `Sumber: LibreHardwareMonitor, N sensor` |
| `hot` | bool | ada band `hot`/`critical` di cpu/gpu/ssd/ram/fps | memicu `#say` |
| `crit` | `{label,value,limit}`\|null | band `critical` pertama (prioritas cpu → gpu → ssd → ram) | memicu `#dlg` sekali per kejadian (re-arm setelah turun di bawah `hot`/critical) |

Aturan: `adapt` idempoten, tidak memutasi `snap`; `render(d)` boleh memutasi objek hasil (bukan snapshot) — objek baru tiap tick (plan #11).

### 2.1 Embed font offline & performance guard (diverifikasi di `dashboard.html`)

**Font (offline, 0 CDN)**

| Hal | Kontrak |
|---|---|
| Blok `@font-face` | **2** (`dashboard.html:10-11`): `font-family:'Gochi Hand'` dan `'Reenie Beanie'`, `font-style:normal`, `font-weight:400`, `font-display:swap`, `src:url(data:font/woff2;base64,…) format('woff2')` — woff2 subset latin, base64 di dalam file |
| Fallback body | `--font: Roboto, system-ui, sans-serif` tetap; Roboto **tidak** di-embed (r1) → jatuh ke `system-ui`/Segoe UI = sama dengan referensi |
| `<link>` eksternal | **0**; 0 request ke domain luar saat runtime; hanya `xmlns` SVG + `127.0.0.1:8765` |
| Cek | `grep -c "@font-face"` = 2; `document.fonts` → kedua family `loaded`; gagal unduh font = BLOCKER (jangan fallback ke CDN) |

**Performance guard**

| Guard | Aturan |
|---|---|
| `render()` | maksimal **1× per sampel** (SSE/poll ~1 Hz), **bukan** per rAF (D19); interval `#say`/`#since` tidak boleh memanggil `render()` (plan #46) |
| Loop ornamen rAF | semua di-throttle: `spill` 33 ms (desktop) / 50 ms (≤600px), `leleh` 40 ms, `kolam` 33 ms, `ombak` 33 ms, `ekg` 40 ms; **early-return saat `!yan()`** (tema normal = 0 animasi) |
| `prefers-reduced-motion: reduce` | CSS `*{animation:none!important;transition:none!important}` (`:74`) + flag JS `calm` (`:716`) & `diam` (`:755`) mematikan whisper, `jatuh`, `ombak`, `kolam`; `#connCard:active{transform:none}`; tanpa error |
| Tab tersembunyi | `jatuh` cek `document.hidden`; `visibilitychange` hanya ganti `document.title` + `#say` (referensi) — tidak memicu render |
| Canvas `kolam` | resize buffer DPR 2 hanya saat `clientWidth` berubah (`if(cv.width!==W*2)`) — tidak reallocate tiap frame |
| `paused` | skip `render` + `pullHist`; SSE/poll tetap jalan tapi hasil dibuang (plan #24) |
| Data | `hist` di-cap 60 titik; `render` menggambar ulang `#chart` (bukan append polyline — plan #17) |

---

## 3. Konfirmasi revisi r1 (dicek ulang ke data nyata)

1. **`dimms[]` vs `slots[]` — TERKONFIRMASI.** `memory.dimms[]` = `{name, temp, max, slot}` saja; `capacity_gb`/`speed_mts`/`mem_type`/`band`/`critical_limit` ada di `memory.slots[]`. Kontrak: temp dari `dimms[].temp` (fallback `slots[].temp`), metadata & `band` dari `slots[]` (dicocokkan via `slot`). Brief §2 yang menyebut `dimms[].capacity_gb`/`dimms[].band` salah alamat — plan r1 & `adapt()` sudah benar.
2. **`t` detik — TERKONFIRMASI.** `server.py:1340` → `t = int(ts)`; sampel nyata `1798017901` (span 4087 dtk untuk 3600 titik). Ambang gap = `max(2.5 × median, 5)` **detik**, bukan 5000 ms. `data.ts` juga detik (float).
3. **Font 2 — TERKONFIRMASI.** Referensi tidak memuat Roboto; `@font-face` = 2, `--font` tetap `Roboto, system-ui, sans-serif` (jatuh ke Segoe UI, sama seperti referensi).
4. **`[hidden]{display:none!important}`** — wajib ada; tanpa itu `#connCard`/`#cores`/`#power` (display grid/flex) tetap tampil saat `hidden`.

---

## 4. Persistensi klien (localStorage)

| Key | Nilai | Default | Catatan |
|---|---|---|---|
| `tema` | `"yandere"` \| `"normal"` | `"yandere"` | `theme()` referensi; diblok → default, `try/catch` (plan #39) |
| `lm-open-secConn` | `"0"` \| `"1"` | `"1"` (terbuka — D9, kartu USB) | h2 `#koneksi` → `#connCard` |
| `lm-open-secCores` | `"0"` \| `"1"` | `"1"` (terbuka) | h2 `#hCores` → `#cores` |
| `lm-open-secPower` | `"0"` \| `"1"` | `"1"` (terbuka) | h2 `#hPower` → `#power` |
| `lm-open-secProc` | `"0"` \| `"1"` | `"0"` (tertutup) | h2 `#proses` → `#procs` |
| `lm-open-secDetail` | `"0"` \| `"1"` | `"0"` (tertutup) | h2 `#info` → `#infoCard` |

Key lama dipertahankan (D9/D18); nilai korup → default; `localStorage` diblok → state memori tanpa error. Tidak ada DB, `config.json` tidak berubah.

---

## 5. Struktur folder (target fase ini)

```
C:\Users\sevar\laptop-monitor\
├─ dashboard.html                  ← DIGANTI total (UI yandere, 810 baris, 252 KB) — satu file, 0 CDN
├─ dashboard.v4-pre-yandere.html   ← backup F0 (dashboard lama 3283 baris)
├─ dashboard.v3-backup.html        ← JANGAN SENTUH
├─ server.py                       ← TIDAK DIUBAH (1882 baris)
├─ config.json                     ← JANGAN SENTUH
├─ docs\
│  ├─ brief-ui-yandere.md          (SSOT, beku)
│  ├─ plan-yandere.md              (fase 1 + revisi r1, beku)
│  ├─ architecture-yandere.md      (dokumen ini)
│  ├─ ui-spec-yandere.md           (Haru)
│  ├─ bug-report-yandere.md        (QA, belum ada)
│  └─ docs sprint lama             ← JANGAN SENTUH
├─ logs\ preview\ *.bat stop.py test_fps.py kabel-adb.ps1   ← JANGAN SENTUH
└─ .venv\Scripts\python.exe        (Python 3.14.9)
```

Referensi `C:\Ouput Shiro\Monitoring\Design\monitoring-yandere (10).html` — **read-only**, tidak disalin ke repo.

---

## 6. Library / versi

| Lapisan | Dipakai | Versi |
|---|---|---|
| Backend | Python stdlib (tidak berubah) | Python **3.14.9** (`.venv`) |
| Endpoint | `/api/live`, `/api/stream`, `/api/history`, `/api/links`, `/api/usb/connect`, `/api/restart`, `/api/shutdown` | `server.py` 1882 baris, **tanpa perubahan** |
| Frontend | Vanilla JS + CSS referensi; `EventSource`, `fetch`, `AbortController`, `requestFullscreen`, `localStorage` | 0 library, 0 CDN, 0 URL eksternal |
| Font | Gochi Hand 400 + Reenie Beanie 400 (woff2 latin base64, `@font-face` = 2) | embedded |
| Gambar | 2 base64 (`#av`, maskot hero) | sha256 sama dengan referensi (`b8d4059cc086…`, `8a36a526952d…`) |
| Eksternal | `adb.exe` 37.0.1 (untuk fitur USB, sudah ada) | tidak berubah |

---

## 7. Catatan / bentrok yang perlu diketahui

1. **Envelope `.data`**: plan D3 tidak menyebut wrapper; kenyataannya `/api/live` dan event SSE mengirim envelope `{ok, data, config, control_token, …}`. `adapt(snap)` sudah membuka `snap.data` (`dashboard.html:231`) dan SSE memeriksa `snap.data` sebelum `onLive(snap)` (`:519`) — **benar**, jangan diubah jadi unwrap ganda.
2. **`config.top_processes` tidak ada di envelope `/api/live`** (envelope `config` cuma `allow_shutdown, bands, history_minutes, poll_seconds, port`). `adapt()` pakai fallback `5` — sesuai `config.json` saat ini (`top_processes: 5`). Tidak perlu ubah server; kalau nanti `top_processes` diubah di config, angka tampil tetap 5 (catat sebagai batasan).
3. **`/api/usb/connect` 403**: ikut putusan sprint UI — `body.error` verbatim kalau ada dan ≠ `token salah`, fallback `Sesi kontrol ditolak (token)`. Tidak ada perubahan server.
4. **`GET /api/usb/status`** tidak dipakai UI yandere (tidak ada elemen status reverse) — hanya QA/ops.
5. **`data.alerts[]`** ada di snapshot tapi **tidak** dipakai render (D7/plan #10) — jangan bikin komponen notif baru.
6. **`system.top` kosong ±20 dtk pertama** setelah server start (`TOP_REFRESH_S=30`) — `adapt` menghasilkan `procs: []`; render harus tetap aman (plan #8).
7. **`current: null` di `/api/links`** saat dibuka dari `127.0.0.1` — bukan error; hanya berarti tidak ada tanda `(ini)`.
8. **Server 8765** sedang jalan (dinyalakan Kage untuk verifikasi, LHM hidup) — QA/Kaze boleh pakai; matikan lewat `stop-monitor.bat`.
9. **Belum teruji (jujur, untuk QA Q5)**: fullscreen nyata (headless menolak `requestFullscreen`; Kaze uji via mock), redirect USB dengan HP nyata, screenshot berdampingan 12 pasang vs referensi (viewport emulasi Kaze `innerWidth` 426 saat diminta 390 — QA perlu ukur ulang), perilaku saat server dimatikan 10 dtk (gap chart + `Terputus`) belum diuji Kaze karena server milik Kage.
10. **Sisa sprint UI lama**: `docs/bug-report-ui.md` belum ada — QA sprint lama belum tutup; jangan campur dengan QA yandere.
11. **`docSW` 409 di viewport 390 = paritas referensi, bukan bug** (Kaze ukur `mobile:false`; sumber `#whisper` fixed 160 span, referensi memang tanpa `overflow-x:hidden`). Gate QA: `#whisper` `display:none` di tema normal + tidak ada blok konten (header/hero/kartu/tombol) lebar > 390; ukur di 390 asli (`mobile:false`/DevTools device mode), bukan `mobile:true`. Rincian di `ui-spec-yandere.md` §10 #12.
12. **Label kartu Koneksi di localhost = dua bagian**: `#connModeLabel` "Mode USB" + `#conn` "Aktif" (bukan satu string "Mode USB aktif"). `syncConnMode()` Kaze sudah benar; tidak ada perubahan.
13. **Checklist kontrak untuk QA (Q1/Q3/Q4)**: (a) event SSE `sample` = envelope, snapshot di `.data`; (b) gap chart pakai `t` **detik** + `max(2.5×median, 5)`; (c) `GET /api/usb/status` tanpa HP → `ok:true, state:"none", error:null` (revisi sprint UI, lihat `architecture-ui.md` §5.13); (d) `POST /api/usb/connect` 403 dua sebab — token salah vs `allow_shutdown=false`; (e) `GET /api/links` dari `127.0.0.1` → `current:null` (normal).

---

## 8. Peta QA (Q1–Q5) ke kontrak

| Q | Cek kontrak |
|---|---|
| Q1 | Gate grep: `rnd(` = 0, `Math.random` hanya baris ornamen, `fonts.googleapis\|fonts.gstatic` = 0, `@font-face` = 2, `[hidden]{display:none!important}` ADA, `data-ask` = 2, id referensi lengkap |
| Q2 | 390×844 berdampingan vs referensi; jumlah elemen (4 suhu, 10 core, 6 power, 2 RAM, 4 memori, 5 nav, 5 proses) — `procs` = `system.top` (5) |
| Q3 | SSE `/api/stream` event `sample` (envelope `.data`); server mati → `#conn` `Terputus` ≤2 dtk; nyala → `Aktif`; gap 10 dtk → polyline pecah + `#legend` `terputus N dtk` (`t` detik, ambang `max(2.5×median,5)`); tooltip → `#legend`; Segarkan/Jeda/Lanjut; Restart/Matikan via `#dlg` |
| Q4 | Tema yandere⇄normal + reload (`localStorage.tema`); fullscreen nyata (`document.fullscreenElement` null→isi→null, `aria-label` flip); USB di Wi-Fi → `#dlg` isi `error` verbatim (tanpa HP: `HP belum terdeteksi`); ☰ 5 nav; fold 5 h2 + persist (`lm-open-*`) + 4 section inti tanpa `aria-expanded`; `prefers-reduced-motion`; Network 0 eksternal; console error 0 |
| Q5 | Daftar jujur: HP nyata untuk adb reverse + redirect, render font piksel-per-piksel, performa HP asli, fullscreen di browser non-headless |
