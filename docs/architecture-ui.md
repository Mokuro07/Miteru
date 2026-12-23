# ARCHITECTURE-UI — Kontrak `POST /api/usb/connect` + `GET /api/usb/status`, persistensi klien, struktur file

Repo: `C:\Users\sevar\laptop-monitor` (bukan repo git)
SSOT requirement: `docs/brief-revisi-ui.md` · Rencana: `docs/plan-ui.md` (D10, §5 #12–26, §6 B1–B5) · Visual: `docs/ui-spec-ui.md`
Dokumen ini **kontrak final fase 2** untuk `@kage_backend` (server.py) dan `@kaze_frontend` (dashboard.html). Kalau beda dengan plan/brief, catatan bentrok ada di §5.

---

## 0. Fakta terverifikasi (bukan asumsi)

| Hal | Nilai nyata |
|---|---|
| Python runtime | `C:\Users\sevar\laptop-monitor\.venv\Scripts\python.exe` → **3.14.9** |
| `adb` di mesin | `C:\Users\sevar\AppData\Local\Android\Sdk\platform-tools\adb.exe`, **v37.0.1** (1.0.41) |
| `config.json` key | `_catatan, bands, bind, csv_interval_seconds, csv_log, history_log, history_minutes, lhm_url, poll_seconds, port, stream_heartbeat_seconds, top_processes` — **tidak ada `allow_shutdown`** → `CFG.get("allow_shutdown", True)` = True |
| Port | `config.json` `port: 8765`, `bind: 0.0.0.0` |
| Guard POST lama (`server.py:1647-1673`) | urutan: **404** path tidak di whitelist → **403** `allow_shutdown=false` → **403** token salah → **415** content-type bukan `application/json` → body JSON di-parse, gagal → `payload = {}` (tidak ada 400) |
| Whitelist POST sekarang (`server.py:1649`) | `("/api/shutdown", "/api/restart")` → **harus ditambah `/api/usb/connect`** |
| Helper respons | `Handler._send(body, ctype="application/json; charset=utf-8", code=200)` (`server.py:1583`), sudah kirim `Cache-Control: no-store` + `Access-Control-Allow-Origin: *` |
| Token | `CONTROL_TOKEN = secrets.token_urlsafe(24)` (`server.py:116`), dikirim ke klien lewat `live_payload()` field `control_token`; klien simpan di `CONTROL` (`dashboard.html:2239`) dan kirim via `postControl` (`dashboard.html:2883`) |
| `#connBody` | sudah ada di dalam `#secConn`; wrapper lipat baru = `#secConnBody` (jangan rename `#connBody`) |

---

## 1. Kontrak API

Semua respons JSON: `Content-Type: application/json; charset=utf-8` lewat `self._send(json.dumps(...))`. Key `ok` bertipe boolean, `error` bertipe `string | null` (**key selalu ada**; `null` = tidak ada error).

### 1.1 Routing & guard (wajib, dipakai ulang — jangan tulis guard baru)

`do_POST` (`server.py:1649`) diubah jadi:

```python
if path not in ("/api/shutdown", "/api/restart", "/api/usb/connect"):
    return self._send(json.dumps({"error": "not found"}), code=404)
```

Sisanya **tetap urutan lama apa adanya** (allow_shutdown → token → content-type → parse body). Artinya untuk `POST /api/usb/connect`:

| Urutan | Kondisi | HTTP | Body |
|---|---|---|---|
| 1 | path bukan whitelist | 404 | `{"error": "not found"}` (tanpa `ok`, ikut kode lama) |
| 2 | `CFG.get("allow_shutdown", True)` false | 403 | `{"ok": false, "error": "fitur kontrol dimatikan di config.json (allow_shutdown=false)"}` |
| 3 | `X-Control-Token` ≠ `CONTROL_TOKEN` (atau kosong) | 403 | `{"ok": false, "error": "token salah"}` |
| 4 | `Content-Type` tidak memuat `application/json` | 415 | `{"ok": false, "error": "content-type harus application/json"}` |
| 5 | body kosong / `{}` / JSON rusak | — | diabaikan, `payload = {}`; **tidak ada 400** |

Catatan: `allow_shutdown=false` mematikan `/api/usb/connect` juga (guard lama). Usul konfirmasi ada di §5.4.

### 1.2 `POST /api/usb/connect` (BARU)

**Request**

```http
POST /api/usb/connect HTTP/1.1
Host: 192.168.x.x:8765
Content-Type: application/json
X-Control-Token: <control_token dari /api/live>

{}
```

Body tidak dibaca isinya (kirim `{}`). Klien wajib pakai helper token lama; tidak ada CORS/guard baru (same-origin dari HP via Wi-Fi, plan #26).

**Respons sukses (HTTP 200)**

```json
{"ok": true, "state": "device", "serial": "R58M12345AB", "adb_found": true, "error": null}
```

**Field**

| Field | Tipe | Keterangan |
|---|---|---|
| `ok` | bool | `true` hanya kalau `state=="device"` **dan** `adb reverse tcp:8765 tcp:8765` exit 0 |
| `state` | `"device" \| "unauthorized" \| "offline" \| "none"` | hasil `adb devices`; `"none"` juga kalau adb tidak ada / gagal jalan |
| `serial` | `string \| null` | serial perangkat terpilih (state `device`/`unauthorized`/`offline`); `null` untuk `none` / adb tidak ada |
| `adb_found` | bool | `find_adb()` mengembalikan path yang ada di disk |
| `error` | `string \| null` | **persis** tabel §1.2.1; klien tampilkan verbatim; `null` saat sukses |

**Matriks hasil (HTTP selalu 200 untuk semua baris; 403/415 hanya dari guard §1.1)**

| # | Kondisi | `ok` | `state` | `serial` | `adb_found` | `error` (verbatim) |
|---|---|---|---|---|---|---|
| 1 | adb tidak ditemukan | false | `none` | null | false | `adb tidak ditemukan` |
| 2 | `adb devices` timeout 6 dtk | false | `none` | null | true | `adb tidak menjawab (timeout 6 dtk)` |
| 3 | adb gagal dijalankan (OSError, mis. file bukan exe) | false | `none` | null | true | `adb gagal dijalankan: <pesan OSError>` *(ASUMSI)* |
| 4 | `adb devices` exit ≠ 0 | false | `none` | null | true | `adb gagal: <baris pertama stderr>` *(ASUMSI)* |
| 5 | tidak ada device (`adb devices` kosong) | false | `none` | null | true | `HP belum terdeteksi` |
| 6 | device `unauthorized` | false | `unauthorized` | serial | true | `HP belum diizinkan (tekan Allow di HP)` |
| 7 | device `offline` | false | `offline` | serial | true | `HP offline — cabut lalu colok ulang kabel USB` |
| 8 | device + `adb reverse` exit 0 | **true** | `device` | serial | true | `null` |
| 9 | device + `adb reverse` exit ≠ 0 | false | `device` | serial | true | `adb reverse gagal: <baris pertama stderr>` |
| 10 | device + `adb reverse` timeout 6 dtk | false | `device` | serial | true | `adb tidak menjawab (timeout 6 dtk)` |

Aturan `<baris pertama stderr>`: ambil baris non-kosong pertama dari `stderr`; kalau kosong pakai baris pertama `stdout`; kalau dua-duanya kosong → `exit <rc>` (ASUMSI). Jangan pernah `error: ""` — kalau `ok:false`, `error` wajib string non-kosong.

**Urutan operasi (di dalam `with USB_LOCK:`)**

1. `adb = find_adb()` → `None` → baris 1.
2. `run_adb(adb, ["devices"], 6)` → parse → `(state, serial)`.
3. `state != "device"` → balas baris 5/6/7 (jangan panggil `adb reverse`).
4. `run_adb(adb, ["-s", serial, "reverse", "tcp:8765", "tcp:8765"], 6)` → exit 0 → baris 8; selain itu baris 9/10.

### 1.3 `GET /api/usb/status` (BARU, read-only)

- **Tanpa token** (sama seperti `/api/links`, `/api/live`, `/api/history`). Tidak kena guard `allow_shutdown`.
- **Read-only**: hanya boleh memanggil `adb devices`; `adb reverse --list` **hanya** saat `state == "device"`. **Dilarang** memanggil `adb reverse` (menambah) atau mengubah state apa pun. Tidak perlu `USB_LOCK`.
- HTTP **200** untuk semua hasil (tidak ada 403; path salah → 404 `{"error": "not found"}` kode lama).
- Tidak diwajibkan dipanggil klien F5 (klien cukup `POST /api/usb/connect`); endpoint ini untuk QA + operasional.

**Respons**

```json
{"ok": true, "adb_found": true, "state": "device", "serial": "R58M12345AB", "reverse_active": true, "error": null}
```

HP tidak tersambung (state `none`) adalah **hasil yang sukses dibaca**, bukan error:

```json
{"ok": true, "adb_found": true, "state": "none", "serial": null, "reverse_active": false, "error": null}
```

| Field | Tipe | Keterangan |
|---|---|---|
| `ok` | bool | `true` kalau adb ditemukan **dan** `adb devices` selesai tanpa timeout/exit≠0 (state terdeteksi, termasuk `none`/`unauthorized`/`offline`). `false` hanya kalau: adb tidak ada, timeout, `adb devices` exit≠0, atau `adb reverse --list` exit≠0 saat `state=="device"` |
| `adb_found` | bool | hasil `find_adb()` |
| `state` | `"device"\|"unauthorized"\|"offline"\|"none"` | sama seperti POST; `"none"` kalau adb tidak ada |
| `serial` | `string \| null` | sama seperti POST |
| `reverse_active` | bool | `true` kalau output `adb reverse --list` (dipanggil hanya saat `state=="device"`) punya baris yang memuat `tcp:8765 tcp:8765` (cek substring `"tcp:8765 tcp:8765" in line`); selain itu `false` tanpa memanggil perintah |
| `error` | `string \| null` | `null` kalau `ok:true` (termasuk saat HP tidak ada → `state:"none"`); kalau adb tidak ada → `"adb tidak ditemukan"`; timeout → `"adb tidak menjawab (timeout 6 dtk)"`; `adb devices` exit≠0 atau `adb reverse --list` exit≠0 saat state `device` → `"adb gagal: <baris pertama stderr>"` |

Kasus adb tidak ada (wajib persis, plan #25):

```json
{"ok": false, "adb_found": false, "state": "none", "serial": null, "reverse_active": false, "error": "adb tidak ditemukan"}
```

(`state`+`serial` tetap dikirim supaya bentuk respons konsisten — superset dari contoh di plan #25, bukan perubahan kontrak.)

### 1.4 Aturan adb (B1, B2) — dipakai POST & GET

**`find_adb() -> str | None`** — resolusi berurutan, **env = override otoritatif**:

```python
def find_adb():
    env = os.environ.get("LM_ADB_PATH")
    if env:
        return env if os.path.isfile(env) else None   # di-set = tidak fallback (QA bisa paksa "adb tidak ada")
    sdk = r"C:\Users\sevar\AppData\Local\Android\Sdk\platform-tools\adb.exe"
    if os.path.isfile(sdk):
        return sdk
    return shutil.which("adb")
```

- `LM_ADB_PATH` **tidak di-set** → Sdk path → `shutil.which("adb")`.
- `LM_ADB_PATH` **di-set** → dipakai apa adanya; kalau file tidak ada → `None` (jangan lanjut ke Sdk). Ini syarat QA Q1 bisa menguji "adb tidak ada" tanpa rename file sistem (lihat §5.2).

**`run_adb(exe, args, timeout=6) -> (rc: int | None, stdout: str, stderr: str)`**

```python
subprocess.run([exe, *args], capture_output=True, text=True, errors="replace",
               timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
```
- `subprocess.TimeoutExpired` → `(None, "", "adb tidak menjawab (timeout 6 dtk)")` (thread tidak menggantung, server tetap hidup).
- `OSError` → `(None, "", f"adb gagal dijalankan: {exc}")`.
- `rc` ≠ None → `(rc, stdout, stderr)`.

**Parse `adb devices`** → `(state, serial)`:
- Ambil baris setelah header `List of devices attached`; skip baris kosong / berawalan `*`.
- Tiap baris: `serial, state_tok = line.split()[:2]`.
- Baris dengan serial berawalan `-` **diabaikan** (hardening: serial dipakai sebagai argumen `-s`, jangan sampai terbaca sebagai flag).
- Token dikenali: `device`, `unauthorized`, `offline`. Token lain (`recovery`, `sideload`, `no permissions`, …) **diabaikan** (ASUMSI).
- Prioritas pilih: `device` pertama → `unauthorized` pertama → `offline` pertama → `("none", None)`. Serial yang dikembalikan = serial baris terpilih (multi-device, plan #21).

**`adb reverse` wajib pakai `-s <serial>`**: `["-s", serial, "reverse", "tcp:8765", "tcp:8765"]`. Tanpa `-s`, adb gagal `more than one device/emulator` saat multi-device (tambahan arsitek, lihat §5.6). Port **8765 literal** sesuai plan/brief (bukan `CFG["port"]`, lihat §5.8).

**Konkurensi**: `USB_LOCK = threading.Lock()` level modul. `POST /api/usb/connect` membungkus seluruh urutan adb dengan `with USB_LOCK:` (blokir, bukan timeout). Klik kedua di klien sudah dicegah `usbBusy`+`disabled`; lock adalah lapis kedua server (plan #12). GET tidak memakai lock.

**Anggaran waktu (jujur)**: tiap panggilan adb ≤ 6 dtk; `connect` bisa 2 panggilan (devices + reverse) → **worst case ±12 dtk**, sedangkan `AbortController` klien **8 dtk** (plan #14). Kalau adb benar-benar macet dua-duanya, klien sudah menampilkan `Server tidak menjawab (timeout)` sementara server masih selesai ≤12 dtk dan membalas 200 (diabaikan klien). Normal (daemon start) 1–2 dtk. Retry aman: `adb reverse` idempoten.

### 1.5 Kontrak klien F5 (`connectUsb()`) — teks tampil di `#usbMsg`

Klien (`dashboard.html`) mengirim `fetch("/api/usb/connect", {method:"POST", headers:{"Content-Type":"application/json","X-Control-Token":CONTROL||""}, body:"{}", signal: AbortController 8 dtk})`. Pemetaan hasil (teks **persis**):

| Kondisi respons | Tampil di `#usbMsg` | Aksi |
|---|---|---|
| HTTP 200 + `ok:true` | — (kosong) | `location.href = "http://127.0.0.1:8765/"` (jangan `window.open`) |
| HTTP 200 + `ok:false` | `data.error` **verbatim** | tombol aktif lagi, `usbBusy=false` |
| HTTP 403 | `body.error` verbatim kalau ada **dan** ≠ `token salah` (mis. kill-switch `allow_shutdown=false`); selain itu (atau body bukan JSON) → `Sesi kontrol ditolak (token)` | tombol aktif lagi; jangan redirect |
| HTTP 404/415/5xx | `data.error` verbatim kalau body JSON punya `error`; selain itu `Server membalas HTTP <kode>` *(ASUMSI)* | tombol aktif lagi |
| Abort (8 dtk) | `Server tidak menjawab (timeout)` | tombol aktif lagi |
| `fetch` reject jaringan | `Tidak bisa menghubungi server` *(ASUMSI)* | tombol aktif lagi |
| HTTP 200 tapi body bukan JSON | `Balasan server tidak valid` *(ASUMSI)* | tombol aktif lagi |

Karena klien menampilkan `error` verbatim, **satu-satunya tempat** teks error diubah = `server.py`. Ganti teks `offline` (mis. keputusan bos) tidak perlu menyentuh `dashboard.html`.

### 1.6 Contoh verifikasi QA (Q1)

```bash
cd /c/Users/sevar/laptop-monitor
TOKEN=$(.venv/Scripts/python.exe -c "import json,urllib.request;print(json.load(urllib.request.urlopen('http://127.0.0.1:8765/api/live'))['control_token'])")

# 403 tanpa token
curl -s -o /dev/null -w "%{http_code}\n" -X POST -H "Content-Type: application/json" -d '{}' http://127.0.0.1:8765/api/usb/connect
# 415 content-type salah
curl -s -w "\n%{http_code}\n" -X POST -H "X-Control-Token: $TOKEN" -H "Content-Type: text/plain" -d '{}' http://127.0.0.1:8765/api/usb/connect
# adb tidak ada (override env; server dijalankan ulang dengan env ini)
LM_ADB_PATH='C:\nope\adb.exe' .venv/Scripts/python.exe server.py   # lalu:
curl -s -X POST -H "X-Control-Token: $TOKEN" -H "Content-Type: application/json" -d '{}' http://127.0.0.1:8765/api/usb/connect
# → {"ok": false, "state": "none", "serial": null, "adb_found": false, "error": "adb tidak ditemukan"}
# status read-only
curl -s http://127.0.0.1:8765/api/usb/status
```

Stub `adb` untuk kasus `unauthorized`/`offline`/`device`+sukses (Q1): file `.bat`/`.exe` palsu yang mencetak output `adb devices` / `adb reverse --list` yang diinginkan lalu `exit 0`; arahkan `LM_ADB_PATH` ke stub itu, jalankan ulang `server.py`. (Stub bukan bagian repo — simpan di folder temp QA, jangan commit ke `logs/`/`preview/`.)

### 1.7 Alur pindah Wi-Fi → localhost (end-to-end)

| Langkah | Siapa | Yang terjadi |
|---|---|---|
| 1 | HP | Buka `http://<LAN-IP>:8765/` (server bind `0.0.0.0`). `isLocalHost()` false → `data-mode="wifi"`. `CONTROL` = `control_token` dari `/api/live`. |
| 2 | Klien | Tap `#btnUsb` → `usbBusy=true`, `disabled`, `aria-busy="true"`, label "Menghubungkan…", `#usbMsg` dikosongkan → `POST /api/usb/connect` (token + `Content-Type: application/json`, body `{}`, `AbortController` 8 dtk). |
| 3 | Server | Guard §1.1 → `with USB_LOCK:` → `find_adb()` → `adb devices` → pilih `device` → `adb -s <serial> reverse tcp:8765 tcp:8765` → HTTP 200 `ok:true`. |
| 4 | HP (OS adb) | `adb reverse` bikin listener `127.0.0.1:8765` **di HP** yang diteruskan ke `127.0.0.1:8765` di laptop (port sama, `config.json` `port` 8765). |
| 5 | Klien | `location.href = "http://127.0.0.1:8765/"` — navigasi penuh, bukan SPA/popup. |
| 6 | HP (browser) | Halaman baru dimuat dari server yang sama lewat tunnel. `location.hostname === "127.0.0.1"` → `isLocalHost()` true → `data-mode="usb"`; `#btnUsb` `disabled` + label "Mode USB aktif"; `#usbMsg` kosong (plan #13). |
| 7 | Halaman baru | `CONTROL` diisi ulang dari `/api/live` di origin baru. Token **sama** (token per-proses, `secrets.token_urlsafe(24)` saat start); SSE/polling/riwayat jalan normal. |

Konsekuensi & batas:
- `adb reverse` bertahan sampai kabel dicabut, daemon adb mati, atau `adb reverse --remove-all`. Kabel dicabut **setelah** redirect → browser `ERR_CONNECTION_REFUSED`; di luar kendali halaman (plan §8 #7, QA catat sebagai keterbatasan).
- Tab lama di halaman Wi-Fi tetap hidup dan tetap bisa kirim POST (token sama) — tidak saling mengunci. `GET /api/usb/status` bisa dipakai untuk cek `reverse_active` dari origin mana pun.
- `Host` header berubah dari `<ip>:8765` ke `127.0.0.1:8765`; `/api/links` `current` jadi `null` di origin localhost (host tidak ada di daftar link) — perilaku lama, bukan bug.
- Server restart → token baru → halaman lama dapat 403 `token salah` sampai reload (perilaku lama, sama seperti tombol Restart). `#usbMsg` tampil `Sesi kontrol ditolak (token)` (plan #16).
- Tidak ada CORS/guard baru: POST same-origin dengan halaman Wi-Fi; origin `http://127.0.0.1:8765` = server yang sama.

### 1.8 Batas keamanan

| Batas | Aturan |
|---|---|
| Siapa bisa memanggil | Server bind `0.0.0.0` → semua host di LAN. `/api/live` sudah membawa `control_token` tanpa auth (keterbatasan lama, **bukan** fase ini). `/api/usb/connect` tidak menambah kemampuan baru dibanding `/api/restart`/`/api/shutdown` yang sudah ada, tapi tetap wajib 2 lapis guard lama: `X-Control-Token` + `Content-Type: application/json` (preflight CSRF). |
| Kill-switch | `allow_shutdown=false` → 403 untuk connect juga (§1.1, §5.4). |
| Injeksi perintah | **Dilarang** `shell=True`. Argumen selalu list tetap: `["devices"]`, `["-s", serial, "reverse", "tcp:8765", "tcp:8765"]`, `["reverse", "--list"]`. Tidak ada satu pun field dari body request yang masuk ke argumen adb → tidak ada command injection lewat request. Serial berasal dari output `adb devices`; baris berawalan `-` diabaikan (§1.4). |
| Port | Tetap `tcp:8765 tcp:8765`; klien tidak bisa minta port lain. |
| `LM_ADB_PATH` | Env lokal operator/QA di mesin ini — **bukan** input jaringan, jangan pernah dibaca dari request/body/query. |
| Kebocoran error | Pesan error tidak memuat path adb, stdout mentah, atau stack trace. Klien menampilkan `error` verbatim, jadi jaga tetap pendek & bersih. |
| `GET /api/usb/status` tanpa token | Membocorkan `state` + `serial` ke LAN. Risiko diterima (setara `/api/links` yang membocorkan IP); respons **tidak** boleh memuat output mentah adb, path adb, atau token. Kalau bos mau endpoint ini bertoken: tambah cek token di handler GET, klien tidak terpengaruh (tidak memakainya), QA `curl` ikut kirim header. |
| DoS sederhana | `USB_LOCK` mengantrikan request connect; tiap satu ≤ 2×6 dtk. Tidak ada rate limit (sama seperti endpoint lama). |
| Redirect | Hanya ke literal `http://127.0.0.1:8765/` (bukan dari `error`/body server) → tidak bisa dipakai open redirect. |

---

## 2. Persistensi (tidak ada database)

Proyek ini tidak pakai DB (riwayat = `logs/history-YYYYMMDD.jsonl`, config = `config.json`). Satu-satunya state baru fase ini ada di **`localStorage` klien** — skema:

| Key | Nilai valid | Default (kalau key tidak ada / korup) | Ditulis oleh |
|---|---|---|---|
| `lm-open-secDetail` | `"0"` \| `"1"` | `"0"` (tertutup) | `setFold()` F7 |
| `lm-open-secProc` | `"0"` \| `"1"` | `"0"` (tertutup) | `setFold()` F7 |
| `lm-open-secConn` | `"0"` \| `"1"` | `"0"` (tertutup) | `setFold()` F7 |
| `lm-open-secCores` | `"0"` \| `"1"` | `"1"` (terbuka) | `setFold()` F7 |
| `lm-open-secPower` | `"0"` \| `"1"` | `"1"` (terbuka) | `setFold()` F7 |

Aturan:
- Nilai selain `"0"`/`"1"` (mis. `"2"`, `""`, JSON rusak) → pakai default, jangan throw (plan #34).
- Key tak dikenal diabaikan; jangan `localStorage.clear()`.
- Akses `localStorage` dibungkus `try/catch`; kalau diblok (private mode) → state di memori, tanpa error JS (plan #33).
- Dibaca & diterapkan **sebelum render data pertama**; atribut `hidden` statis untuk 3 section default tertutup (`#secDetailBody`, `#secProcBody`, `#secConnBody`) supaya tidak kedip (plan #40).
- `config.json` **tidak berubah** (tidak ada key baru).

Tidak ada tabel/kolom/migrasi SQL di fase ini.

---

## 3. Struktur folder (target fase ini)

```
C:\Users\sevar\laptop-monitor\
├─ server.py                       ← EDIT: find_adb(), run_adb(), usb_state(), USB_LOCK, route POST /api/usb/connect + GET /api/usb/status, whitelist do_POST
├─ dashboard.html                  ← EDIT: F1–F9 (pill ikon, #btnUsb+#usbMsg, #btnFull, 5 panel lipat)
├─ config.json                     ← JANGAN SENTUH
├─ docs\
│  ├─ brief-revisi-ui.md           (SSOT, beku)
│  ├─ plan-ui.md                   (fase 1, beku)
│  ├─ architecture-ui.md           (dokumen ini)
│  ├─ ui-spec-ui.md                (Haru, fase 2)
│  ├─ bug-report-ui.md             (QA, fase 4 — belum ada)
│  └─ plan.md / architecture.md / ui-spec.md / bug-report.md   ← sprint koneksi, JANGAN SENTUH
├─ logs\  preview\  dashboard.v3-backup.html  *.bat  stop.py  test_fps.py  kabel-adb.ps1   ← JANGAN SENTUH
└─ .venv\Scripts\python.exe        (runtime 3.14.9)
```

Tidak ada folder/berkas baru di repo selain `docs/bug-report-ui.md` (QA). Tidak ada `package.json`/`requirements.txt` baru.

---

## 4. Library / versi

| Lapisan | Yang dipakai | Versi / catatan |
|---|---|---|
| Backend | Python stdlib: `subprocess`, `shutil`, `os`, `threading`, `secrets`, `json` | Python **3.14.9** (`.venv`). **Tanpa paket pip baru** |
| Backend (existing) | `psutil` (opsional, sudah ada), `http.server.ThreadingHTTPServer` | jangan ubah |
| Eksternal | `adb.exe` Android SDK platform-tools | **37.0.1** di `C:\Users\sevar\AppData\Local\Android\Sdk\platform-tools\adb.exe`; override QA via env `LM_ADB_PATH` |
| Frontend | Vanilla JS + CSS var existing (`--b-optimal`, `--b-warm`, `--b-crit`, `--fg-3`) | tanpa framework, tanpa CDN, jalan offline |
| Kontrak visual | `docs/ui-spec-ui.md` (Haru) | `#btnFull` 34px, `#btnUsb` 32px, `#connPill` ≤40px |

---

## 5. Catatan bentrok / keputusan arsitek (butuh OK di grup)

1. **`#btnFull` 32px (plan D9) vs 34px (ui-spec S5)** → **34px menang** (ikut `.iconbtn` existing; AC hanya mengunci pill ≤40px). Tidak menyentuh kontrak API. Hime catat sebagai deviasi.
2. **`LM_ADB_PATH` = override otoritatif, bukan fallback** (§1.4). Plan B1 menulis rantai `env → Sdk → which`; kalau env yang menunjuk file tidak ada lalu fallback ke Sdk (yang ADA di mesin ini), QA **tidak bisa** menguji kasus "adb tidak ditemukan" (Q1). Dengan override, `LM_ADB_PATH=C:\nope\adb.exe` → `adb_found:false`. Usul dikunci begini; kalau bos mau fallback murni, Q1 harus rename `adb.exe` sementara.
3. **Tidak ada HTTP 400** untuk "body salah" (Q1 menyebut `415/400`): guard lama menelan JSON rusak jadi `{}` dan `connect` tidak membaca body. QA uji **415** (content-type) + **403** (token) saja; jangan tambah aturan 400 baru (di luar brief).
4. **`allow_shutdown=false` memblokir `/api/usb/connect` (403)** karena memakai guard lama. Konsisten dengan arti "fitur kontrol dimatikan". Kalau bos mau USB tetap jalan saat `allow_shutdown=false`, perlu guard terpisah — usul: **jangan**, biar kill-switch tetap satu.
5. **Teks `offline`**: dikunci `"HP offline — cabut lalu colok ulang kabel USB"` (usul Hime, disetujui sebagai kontrak; klien verbatim → ganti teks cukup di server).
6. **`adb reverse` pakai `-s <serial>`** (tambahan arsitek atas B3) — tanpa itu multi-device gagal. Output JSON tidak berubah.
7. **Worst case `connect` ±12 dtk > timeout klien 8 dtk** (§1.4). Diterima: klien tampil timeout, server selesai; retry aman. Kalau QA lihat server masih sibuk setelah timeout, itu sesuai kontrak, bukan bug.
8. **Port 8765 literal** di `adb reverse` dan redirect klien (`http://127.0.0.1:8765/`) sesuai plan/brief — bukan `CFG["port"]`. Kalau `config.json` `port` diubah, fitur USB tidak ikut (di luar scope).
9. **`#usbMsg` di luar `.foldbody`** (spec S7 Haru) — tidak mengubah kontrak server; pesan tetap tampil saat `#secConn` dilipat (plan #41). `#btnUsb` di `.shead` `#secConn` (plan D4) — aksi `stopPropagation` di klien.
10. **`sumber mati` → `data-state="down"`** (spec Haru): state klien saja, bukan field API. Server tidak mengirim `data-state`.
11. **`GET /api/usb/status` tanpa token** — read-only, sama seperti `/api/links`; kalau bos mau endpoint ini juga bertoken, klien tidak memakainya jadi tidak ada dampak, tapi QA `curl` harus kirim token — usul: **biarkan tanpa token**.

### Putusan setelah implementasi (fase 3)

12. **403 dua sebab — diputuskan: dibedakan.** Klien tampilkan `body.error` verbatim kalau ada dan ≠ `token salah` (kill-switch `allow_shutdown=false` → `fitur kontrol dimatikan di config.json (allow_shutdown=false)`); token salah tetap → `Sesi kontrol ditolak (token)` sesuai plan #16. Kaze sudah begitu, Haru sudah catat di copy deck — **arch §1.5 disesuaikan, tidak ada perubahan kode**.
13. **`GET /api/usb/status` saat HP tidak ada — kontrak direvisi:** `ok:true`, `state:"none"`, `reverse_active:false`, `error:null`; `adb reverse --list` **hanya** dipanggil saat `state=="device"`. Alasan: `adb reverse --list` exit 1 tanpa device itu kondisi normal, bukan kegagalan status; `ok:false` + `"adb gagal: error: no devices/emulators found"` bikin endpoint kelihatan rusak tiap HP dicabut. Kage: satu `if` di `usb_status()` (skip `--list` kalau state ≠ device, `error:null`). Kasus adb tidak ada (plan #25) tidak berubah.
14. **Artefak stub Windows**: timeout adb 6 dtk pada stub `.bat` terukur ±8 dtk karena proses anak (`ping`) masih memegang pipe (`process.kill` cuma bunuh `cmd`). Bukan bug server — `adb.exe` asli tidak begitu. QA jangan flag; batas kontrak tetap 6 dtk per panggilan.
