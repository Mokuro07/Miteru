# UI-SPEC-INSTALLER — console Miteru, menu, shortcut, README

> **ERRATUM (31 Des):** launcher sekarang **`Miteru.exe`** (sumber `miteru\Miteru.cs`, argumen diteruskan ke `miteru\miteru.ps1`), bukan `Miteru.bat`. Semua penyebutan `Miteru.bat` di dok ini = `Miteru.exe`; target shortcut Desktop & README ikut `Miteru.exe`. Teks console/menu/lnk lainnya tidak berubah.

Project: `C:\Ouput Shiro\Monitoring\Project` · Brief: `docs/brief-installer-miteru.md` · Plan: `docs/plan-installer.md` (D1–D18)
Fase 2 · U1–U3 (Haru). Kontrak teknis: `docs/architecture-installer.md` (Kai).
Dok ini mengatur **teks, tata letak, warna, dan urutan tampil** console + shortcut Desktop + README. Tidak ada logika baru di luar plan.

Fakta mesin yang dipakai (dicek 27 Des): PowerShell **5.1.26100**, Windows 11 build 26300, `winget` ada, `logo\icon.ico` ada, `launcher\` masih ada 3 bat, Desktop 3 `.lnk` lama, `README.md` §"Menjalankan" masih 2 langkah (`izin-firewall.bat` + `run-monitor.bat`).

---

## 1. Keputusan desain yang mengikat (dan alasannya)

| ID | Keputusan | Alasan |
|---|---|---|
| S1 | **Lebar maksimum 78 kolom**, blok kotak/garis pakai **62 kolom**; semua teks indentasi kelipatan 2, sub-langkah 6 spasi. | Console cmd bawaan 80 kolom di jendela sempit (25 baris). 78 = batas aman tanpa wrap; 62 bikin blok tetap rapi di 80 kolom. |
| S2 | **ASCII murni untuk semua teks** (`=`, `-`, `|`, `[OK]`, `[!]`, `[X]`, `->`). **Tidak pakai** karakter kotak `═ ─ │` dan tidak ada emoji. | Plan D16 minta "ASCII-safe (tanpa emoji)" tapi U1 menyebut kotak `═/─`. Kontradiksi itu gw putuskan: ASCII murni. Alasannya: conhost lama dengan raster font merender `═/─` jadi kotak, dan QA sering menyalin output ke log/chat — ASCII aman di dua-duanya. Tampilan tetap kotak (`====` + `|`). |
| S3 | **Tanpa `Clear-Host`**, tanpa spinner animasi, tanpa beep. | QA butuh seluruh log langkah `[1/6]`–`[6/6]` di satu layar untuk bukti (brief: "log/screenshot tiap langkah"). Spinner juga bikin log tersalin kotor. |
| S4 | Warna hanya lewat `Write-Host -ForegroundColor` dengan **6 warna terukur aman**: `White`, `Gray`, `Cyan`, `Green`, `Yellow`, `Red` (bright). **Dilarang** `DarkRed`, `DarkGray`, `DarkBlue`, `DarkCyan`. | Diukur di dua palet console: Campbell (Windows Terminal) `DarkRed` #C50F1F = **3.23:1**, `DarkGray` #767676 = **4.31:1** → gagal 4.5:1; legacy conhost `DarkCyan` #008080 = **4.40:1**. Enam warna yang dipakai lolos di dua palet (tabel §2). |
| S5 | Status selalu **teks + warna**, tidak pernah warna saja: `[OK]` hijau, `[!]` kuning, `[X]` merah. | Buta warna / console monokrom (redirect ke log) tetap terbaca. |
| S6 | **Satu baris per langkah kalau tidak ada kerja** (`[4/6] Aturan firewall  [OK] sudah ada`); langkah yang bekerja = baris judul + sub-baris 6 spasi, sub-baris terakhir = status. | 6 langkah + banner + menu muat di jendela 30 baris tanpa scroll berlebihan; langkah skip tidak bikin layar penuh. |
| S7 | Banner hanya sekali di awal (`MITERU` + 1 baris subjudul). Menu siap pakai blok `MITERU SIAP` sendiri; setelah memilih, menu dicetak **ringkas** (2 pilihan + prompt) tanpa banner. | Layar tidak berulang-ulang penuh saat user bolak-balik pilih 1/2. |
| S8 | Prompt selalu `Pilih [1/2]: ` (huruf besar P, spasi setelah titik dua). Input tidak dikenal → pesan 1 baris + menu ringkas lagi, **tidak** crash/keluar. | Plan #28. |
| S9 | Pesan error selalu 3 baris dengan pola **apa / sebab / tindakan**: baris 1 `[X] {ringkasan}`, baris 2 `{detail teknis singkat}` (URL, path, perintah), baris 3 `{yang harus dilakukan user}`. Exit code 1. | Brief AC6: "pesan jelas, tidak gagal diam-diam". User non-terminal (profil bos) butuh kalimat tindakan, bukan stack trace. |
| S10 | Warning (`[!]`) tidak menghentikan alur: UAC ditolak, LHM timeout 20 dtk. Pesan 2 baris: `[!] {akibat}` + `{apa yang masih jalan}`. | Plan D8/D9: monitoring tetap jalan walau HP tidak bisa buka. |
| S11 | `Miteru.lnk`: nama tampil `Miteru`, deskripsi `Miteru - monitor suhu laptop`, ikon `logo\icon.ico`, target `Miteru.bat`, WorkingDirectory = root project, **tanpa** hotkey, window style normal. | Brief §3. Ikon + nama pendek = satu-satunya yang dilihat user di Desktop. |
| S12 | README §"Menjalankan" ditulis ulang jadi **1 langkah** (dobel-klik Miteru) + tabel menu 1/2 + 3 catatan (internet sekali, UAC sekali, berhenti lewat Matikan/Ctrl+C). Tabel "Struktur" mengganti baris `launcher/` → `Miteru.bat` + `miteru\miteru.ps1`. | Plan D14. `launcher/` dihapus (D13), README tidak boleh menyebut folder yang sudah tidak ada. |

---

## 2. Palet console (diukur, dua palet)

Latar default console = hitam. Campbell = Windows Terminal (default Win11), Legacy = conhost `cmd` lama.

| Peran | `-ForegroundColor` | Campbell di `#0c0c0c` | Legacy di `#000000` | Dipakai untuk |
|---|---|---|---|---|
| Judul / aksen utama | `White` | 17.47:1 | 21.0:1 | `MITERU`, `MITERU SIAP`, label menu `[1] Buka di Laptop`, baris tindakan error |
| Teks biasa | `Gray` | 12.18:1 | 11.54:1 | detail `[OK]`, sub-baris, alamat URL, isi daftar HP |
| Nomor langkah / pilihan | `Cyan` | 11.27:1 | 16.75:1 | `[1/6]`, `[1]`/`[2]`, garis `====` |
| `[OK]` | `Green` | 8.49:1 | 15.3:1 | status sukses |
| `[!]` + teks warning | `Yellow` | 16.91:1 | 19.56:1 | UAC ditolak, LHM timeout, tidak ada LAN |
| `[X]` + ringkasan error | `Red` | 5.09:1 | 5.25:1 | gagal + exit 1 |
| **Dilarang** `DarkRed` | — | **3.23:1** | 1.8:1 | — |
| **Dilarang** `DarkGray` | — | **4.31:1** | 5.32:1 | — |
| **Dilarang** `DarkCyan` | — | 6.14:1 | **4.40:1** | — |

Aturan: `Red` hanya untuk `[X]` + kalimat ringkas (1 baris); detail & tindakan pakai `Gray`/`White` supaya tetap terbaca kalau console dipaksa tema terang/monokrom.

---

## 3. Wireframe console (62 kolom, ASCII)

### 3.1 Awal + langkah (semua skip = 6 baris)

```
==============================================================
  MITERU - monitor suhu laptop
==============================================================
[1/6] Python                 [OK] 3.14.9
[2/6] Lingkungan (.venv)     [OK] psutil 7.2.2
[3/6] LibreHardwareMonitor   [OK] sudah ada
[4/6] Aturan firewall        [OK] sudah ada
[5/6] LHM                    [OK] sudah jalan (port 8085)
[6/6] Server                 [OK] http://127.0.0.1:8765
```

### 3.2 Langkah yang bekerja (contoh unduh LHM + UAC)

```
[2/6] Lingkungan (.venv)
      membuat .venv ...
      pip install psutil ...
      [OK] psutil 7.2.2
[3/6] LibreHardwareMonitor
      lhm.zip lokal ada - mengekstrak ...
      [OK] LibreHardwareMonitor\LibreHardwareMonitor.exe siap
[4/6] Aturan firewall
      minta izin admin (UAC) - setujui dialog Windows ...
      [!] Aturan firewall tidak ditambahkan - HP mungkin tidak bisa membuka.
          Monitoring tetap jalan di laptop.
[5/6] LHM
      minta izin admin (UAC) - setujui dialog Windows ...
      menjalankan LibreHardwareMonitor.exe ...
      menunggu port 8085 (maks 20 dtk) ...
      [OK] port 8085 siap
[6/6] Server
      menunggu /api/health (maks 15 dtk) ...
      [OK] http://127.0.0.1:8765
```

### 3.3 Menu siap

```
==============================================================
  MITERU SIAP
==============================================================
  Laptop : http://127.0.0.1:8765
  HP     : http://192.168.100.20:8765

  [1] Buka di Laptop
  [2] Buka di Handphone

  Berhenti: tekan Matikan di web, atau Ctrl+C di jendela ini.
  Pilih [1/2]:
```

Kalau tidak ada LAN: baris HP jadi `  HP     : (tidak ada jaringan LAN)`.
Kalau server sudah jalan dari jendela lain (plan D3 langkah 0): banner + satu baris `[0/6] Server sudah jalan - langsung ke menu`, lalu menu.

### 3.4 Pilih 2 (daftar alamat HP)

```
  Alamat untuk HP (harus satu Wi-Fi dengan laptop):
    - http://192.168.100.20:8765  (Wi-Fi)
    - http://192.168.100.21:8765  (Kabel) (ini)
```

Satu alamat → tetap satu baris `-`. Tidak ada link → `  [!] Tidak ada jaringan LAN (Wi-Fi mati?).`

**Tanda `(ini)`**: `current` dari `/api/links` **selalu `null` saat dibuka dari laptop** (`127.0.0.1`) — jadi `(ini)` praktis cuma muncul kalau halaman dibuka dari HP lewat LAN. Tidak muncul = normal, bukan bug (architecture A4).

### 3.5 Menu ringkas setelah memilih

```
  [1] Buka di Laptop
  [2] Buka di Handphone
  Pilih [1/2]:
```

### 3.6 Error (pola 3 baris) — contoh

```
  [X] Gagal mengunduh LibreHardwareMonitor (offline?).
      URL: https://github.com/LibreHardwareMonitor/releases (v0.9.6)
      Tanpa LHM tidak ada angka suhu. Sambungkan internet lalu jalankan lagi.
      Log: logs\miteru-setup.log
```

```
  [X] Port 8765 dipakai program lain (bukan Miteru).
      Tutup program itu, atau ubah "port" di config.json.
      Lalu jalankan Miteru lagi.
```

### 3.7 Keluar

| Kejadian | Baris terakhir | Exit |
|---|---|---|
| Server dimatikan dari web | `  Server berhenti. Jendela ini boleh ditutup.` | 0 |
| Jendela lain sudah jalan (mutex) | `  [!] Miteru sudah jalan di jendela lain. Pakai jendela itu.` | 0 |
| Ctrl+C / jendela ditutup | `  Dihentikan.` (kalau handler sempat jalan) | 0 |
| Gagal (semua `[X]`) | 3 baris error | 1 |

---

## 4. Spesifikasi komponen

### 4.1 Baris langkah

| Bentuk | Format | Warna |
|---|---|---|
| Header langkah | `[n/6] {label}` — `n` 1..6 | `[n/6]` Cyan, label Gray |
| Skip selesai | `[n/6] {label,-22} [OK] {detail}` (label dipad ke 22 kolom) | `[OK]` Green, detail Gray |
| Sub-baris kerja | `      {teks}` (6 spasi) | Gray |
| Sub-baris status | `      [OK] {detail}` / `      [!] {akibat}` | marker hijau/kuning, teks Gray/kuning |

Label tetap (jangan diubah Kaze, biar sejajar):

| n | Label | Detail `[OK]` contoh |
|---|---|---|
| 1 | `Python` | `3.14.9` / `3.13.3` |
| 2 | `Lingkungan (.venv)` | `psutil 7.2.2` |
| 3 | `LibreHardwareMonitor` | `sudah ada` · `diekstrak dari lhm.zip` · `diunduh v0.9.6` |
| 4 | `Aturan firewall` | `sudah ada` · `ditambahkan` |
| 5 | `LHM` | `sudah jalan (port 8085)` · `port 8085 siap` |
| 6 | `Server` | `http://127.0.0.1:8765` |

Sub-baris kerja baku (pilih sesuai kondisi, jangan bikin varian baru):

- `py -3 -> Python {versi}` · `python -> Python {versi}` · `python3 -> Python {versi}`
- `tidak ada Python yang cocok - memasang Python 3.13 lewat winget ...`
- `winget tidak ada - mengunduh installer python.org ...`
- `membuat .venv ...` · `pip install psutil ...`
- `lhm.zip lokal ada - mengekstrak ...` · `mengunduh 6.6 MB dari GitHub ...`
- `minta izin admin (UAC) - setujui dialog Windows ...` — dipakai di langkah 4 **dan** langkah 5 (LHM manifest `requireAdministrator`, wajib `-Verb RunAs`; mesin bersih = 2 prompt UAC berurutan)
- `menjalankan LibreHardwareMonitor.exe ...` · `menunggu port 8085 (maks 20 dtk) ...`
- `menjalankan server.py ...` · `menunggu /api/health (maks 15 dtk) ...`

### 4.2 Menu

| Bagian | Teks | Warna |
|---|---|---|
| Garis atas/bawah | 62 × `=` | Cyan |
| Judul | `  MITERU SIAP` | White |
| Alamat | `  Laptop : {url}` / `  HP     : {url}` | label Gray, URL White |
| Pilihan | `  [1] Buka di Laptop` / `  [2] Buka di Handphone` | `[1]`/`[2]` Cyan, teks White |
| Footer | `  Berhenti: tekan Matikan di web, atau Ctrl+C di jendela ini.` | Gray |
| Prompt | `  Pilih [1/2]: ` (pakai `Read-Host` tanpa `-Prompt` tambahan) | default |
| Input salah | `  Pilihan tidak dikenal. Ketik 1 atau 2.` | Yellow |

### 4.3 Daftar alamat HP

- Header: `  Alamat untuk HP (harus satu Wi-Fi dengan laptop):` Gray
- Tiap link: `    - {url}  ({Wi-Fi|Kabel})` + ` (ini)` **hanya** kalau `current` dari `/api/links` tidak null (dari laptop selalu null → tanpa `(ini)`, normal). URL White, keterangan Gray.
- Urutan ikut `/api/links` (server sudah urut wired dulu lalu ip).
- Fallback log (`Dari HP : …`) → satu baris `    - {url}` tanpa keterangan jenis.
- Kosong → `  [!] Tidak ada jaringan LAN (Wi-Fi mati?).` Yellow.

### 4.4 Banner

```
==============================================================
  MITERU - monitor suhu laptop
==============================================================
```
62 `=` Cyan, judul White. Dicetak sekali di awal; tidak diulang saat menu kembali.

---

## 5. Matriks state per langkah

| Langkah | OK (skip) | OK (dikerjakan) | Warning (lanjut) | Gagal (exit 1) |
|---|---|---|---|---|
| 1 Python | `[OK] 3.14.9` | `[OK] 3.13.3` (winget / python.org) | — | `[X] Tidak bisa memasang Python (offline?).` |
| 2 .venv | `[OK] psutil 7.2.2` | `[OK] psutil 7.2.2` (venv dibuat / pip) | — | `[X] Gagal memasang psutil.` |
| 3 LHM | `[OK] sudah ada` | `[OK] diekstrak dari lhm.zip` / `diunduh v0.9.6` | — | `[X] Gagal mengunduh LibreHardwareMonitor (offline?).` |
| 4 Firewall | `[OK] sudah ada` | `[OK] ditambahkan` | `[!] Aturan firewall tidak ditambahkan - HP mungkin tidak bisa membuka.` | — |
| 5 LHM jalan | `[OK] sudah jalan (port 8085)` | `[OK] port 8085 siap` | `[!] LHM belum membuka port 8085 setelah 20 dtk.` (W2a, timeout) · `[!] LHM tidak dijalankan (UAC ditolak) - tidak ada angka suhu.` (W2b) | — |
| 6 Server | `[OK] http://127.0.0.1:8765` | `[OK] http://127.0.0.1:8765` | `[!] LHM belum mengirim data` (W4; health `ok:true` + `lhm:false` — poll ulang maks 5 dtk dulu kalau 8085 listen) | `[X] Server tidak menjawab di http://127.0.0.1:8765 setelah 15 dtk.` (15 baris log dicetak di atasnya) |
| 0 (pra) | `[0/6] Server sudah jalan - langsung ke menu` | — | `[!] Miteru sudah jalan di jendela lain. Pakai jendela itu.` (exit 0) | `[X] Port 8765 dipakai program lain (bukan Miteru).` |

---

## 6. Copy deck (dikunci, ASCII, Bahasa Indonesia)

Semua string di bawah **persis**; `{…}` = placeholder.

**Error (3 baris + 1 baris log, exit 1)** — tiap E1–E5 dicetak 3 baris di bawah, lalu baris ke-4 (Gray): `Log: logs\miteru-setup.log` (bukti AC6 "log tersimpan").

| # | Baris 1 (`Red`) | Baris 2 (`Gray`) | Baris 3 (`White`) |
|---|---|---|---|
| E1 Python gagal | `[X] Tidak bisa memasang Python (offline?).` | `Sudah coba winget dan unduhan python.org, dua-duanya gagal.` | `Sambungkan internet, lalu jalankan Miteru lagi.` |
| E2 psutil gagal | `[X] Gagal memasang psutil.` | `Perintah: .venv\Scripts\python.exe -m pip install psutil` | `Sambungkan internet, lalu jalankan Miteru lagi. .venv tetap dipakai.` |
| E3 LHM gagal | `[X] Gagal mengunduh LibreHardwareMonitor (offline?).` | `URL: https://github.com/LibreHardwareMonitor/releases (v0.9.6)` | `Tanpa LHM tidak ada angka suhu. Sambungkan internet lalu jalankan lagi.` |
| E4 server gagal | `[X] Server tidak menjawab di http://127.0.0.1:8765 setelah 15 dtk.` | `15 baris terakhir logs\miteru-server.log dicetak di atas.` | `Jalankan Miteru lagi. Kalau tetap gagal, periksa baris error di log itu.` |
| E5 port bentrok | `[X] Port 8765 dipakai program lain (bukan Miteru).` | `Tutup program itu, atau ubah "port" di config.json.` | `Lalu jalankan Miteru lagi.` |

Baris ke-4 semua error (Gray): `Log: logs\miteru-setup.log`.

**Warning (2 baris, lanjut)**

| # | Baris 1 (`Yellow`) | Baris 2 (`Gray`) |
|---|---|---|
| W1 UAC ditolak | `[!] Aturan firewall tidak ditambahkan - HP mungkin tidak bisa membuka.` | `Monitoring tetap jalan di laptop.` |
| W2a LHM timeout | `[!] LHM belum membuka port 8085 setelah 20 dtk.` | `Dashboard akan mencoba lagi sendiri.` |
| W2b LHM UAC ditolak | `[!] LHM tidak dijalankan (UAC ditolak) - tidak ada angka suhu.` | `Jalankan Miteru lagi, lalu setujui dialog admin.` |
| W4 LHM belum kirim data | `[!] LHM belum mengirim data` | — (satu baris; muncul di langkah 6 kalau `/api/health` `ok:true` tapi `lhm:false` setelah poll ulang maks 5 dtk saat 8085 listen; kalau 8085 mati → langsung) |
| W5 shortcut gagal | `[!] Shortcut Desktop gagal dibuat: {pesan error}` | — |
| W3 tidak ada LAN | `[!] Tidak ada jaringan LAN (Wi-Fi mati?).` | — |

**Lain-lain**

| Tempat | Teks |
|---|---|
| Banner | `MITERU - monitor suhu laptop` |
| Judul menu | `MITERU SIAP` |
| Footer menu | `Berhenti: tekan Matikan di web, atau Ctrl+C di jendela ini.` |
| Prompt | `Pilih [1/2]: ` |
| Input salah | `Pilihan tidak dikenal. Ketik 1 atau 2.` |
| Buka laptop | `Membuka http://127.0.0.1:8765 di browser...` |
| Header daftar HP | `Alamat untuk HP (harus satu Wi-Fi dengan laptop):` |
| Server sudah jalan | `[0/6] Server sudah jalan - langsung ke menu` |
| Jendela lain | `[!] Miteru sudah jalan di jendela lain. Pakai jendela itu.` |
| Server berhenti | `Server berhenti. Jendela ini boleh ditutup.` |
| Ctrl+C | `Dihentikan.` |
| Selesai / exit | `Tekan Enter untuk menutup jendela ini.` — hanya di jalur gagal (exit 1) **dan** tanpa `-NoPause` (switch QA/otomasi: `Miteru.bat -NoPause` langsung exit, tanpa nunggu Enter) |

---

## 7. U3 — `Miteru.lnk`, README, checklist screenshot

### 7.1 Shortcut Desktop (plan D12)

| Properti | Nilai |
|---|---|
| Nama file | `Miteru.lnk` (di `[Environment]::GetFolderPath('Desktop')`) |
| Target | `{root}\Miteru.bat` |
| WorkingDirectory | `{root}` (root project, path ber-spasi → di-quote oleh WScript.Shell) |
| IconLocation | `{root}\logo\icon.ico,0` |
| Description | `Miteru - monitor suhu laptop` |
| WindowStyle | 1 (normal) |
| Hotkey | kosong |
| Dihapus (persis 3 nama) | `1. NYALAKAN Monitor Laptop.lnk`, `2. CEK STATUS Monitor Laptop.lnk`, `3. KABEL - Buka Monitor di HP.lnk` |

`logo\icon.ico` tidak ada → buat shortcut tanpa `IconLocation` + warning `[!] logo\icon.ico tidak ada - shortcut tanpa ikon.` (plan #32).

### 7.2 README §"Menjalankan" (draft siap tempel, ganti baris 58–65)

```markdown
## Menjalankan

Dobel-klik **Miteru** di Desktop (atau `Miteru.bat` di folder ini). Jendela hitamnya biarkan terbuka.

Saat pertama kali, Miteru menyiapkan sendiri yang belum ada: Python, psutil, LibreHardwareMonitor, dan aturan firewall (sekali minta izin admin / UAC). Butuh internet untuk langkah itu; setelahnya jalan offline.

Kalau sudah siap, muncul menu:

| Pilihan | Yang terjadi |
|---|---|
| `1` | Browser laptop membuka `http://127.0.0.1:8765` |
| `2` | Menampilkan alamat untuk HP (`http://<ip-laptop>:8765`). HP harus satu Wi-Fi dengan laptop. |

Berhenti: tekan **Matikan** di halaman web, atau Ctrl+C di jendela Miteru. Dobel-klik Miteru lagi saat server sudah jalan akan langsung membuka menu.

Syarat: Windows 10/11. Tidak perlu memasang Python atau LibreHardwareMonitor manual.
```

Dan di tabel "Struktur" (§82–98), ganti baris `launcher/` dengan dua baris:

```markdown
| `Miteru.bat` | satu pintu masuk: cek/instal lalu buka menu |
| `miteru\miteru.ps1` | logika installer + menu (PowerShell 5.1) |
```

### 7.3 Checklist screenshot QA (console 80×30, font default)

| # | Adegan | Yang dicek |
|---|---|---|
| 1 | Run bersih (AC1) | banner + 6 langkah, tiap langkah ada `[OK]`/`[!]`, tidak ada baris > 78 kolom, tidak ada wrap aneh |
| 2 | Run kedua (AC2) | 6 langkah semua skip (`[OK] sudah ada`), total ≤ 8 baris, menu muncul |
| 3 | Menu siap | blok `MITERU SIAP`, `Laptop :` + `HP :` benar, `[1]`/`[2]`, footer, prompt `Pilih [1/2]:` |
| 4 | Pilih `2` | daftar alamat (`- http://…  (Wi-Fi)`), tanda `(ini)` kalau `current` ada, kembali ke menu ringkas |
| 5 | UAC ditolak | `[!] Aturan firewall tidak ditambahkan - HP mungkin tidak bisa membuka.` + baris ke-2, alur lanjut ke menu |
| 6 | Offline (LHM/venv di-rename) | blok error 3 baris E3 + baris `Log: logs\miteru-setup.log`, exit 1, `Tekan Enter untuk menutup jendela ini.` (pakai `-NoPause` kalau dijalankan otomasi) |
| 7 | Port 8765 bentrok | blok E5, exit 1 |
| 8 | Matikan di web | `Server berhenti. Jendela ini boleh ditutup.` ≤1 dtk setelah server mati |
| 9 | Desktop | hanya `Miteru.lnk`, ikon logo, Properties: Target + IconLocation benar |
| 10 | README | §"Menjalankan" 1 langkah, tabel menu, tidak ada lagi `izin-firewall.bat`/`run-monitor.bat` sebagai langkah wajib |

---

## 8. Aksesibilitas & batasan console

1. Kontras: 6 warna di §2 lolos ≥4.5:1 di dua palet console; `DarkRed`/`DarkGray`/`DarkCyan` dilarang (3.23 / 4.31 / 4.40).
2. Status tidak hanya warna: `[OK]` / `[!]` / `[X]` + kata.
3. Tanpa animasi/blink/beep; `Clear-Host` tidak dipakai.
4. Lebar ≤ 78 kolom — **semua baris console wajib muat**, termasuk URL. Karena URL zip rilis (95 kolom) tidak muat, E3 mencetak halaman rilisnya (`…/releases (v0.9.6)`, 71 kolom dengan indent). Jangan potong URL jadi setengah; jangan andalkan wrap console.
5. Semua input dibaca dengan `Read-Host`; input kosong / spasi / huruf = input salah (bukan crash).
6. Teks Indonesia, ASCII; tidak ada emoji (plan D16).
7. Jendela: biarkan ukuran default; jangan `mode con` / resize paksa.

---

## 9. Di luar spec ini

Tidak diubah: `server.py`, `config.json`, `dashboard.html`, `run-monitor.bat`, `cek-status.bat`, `stop-monitor.bat`, `stop.py`, `kabel-adb.ps1`, `izin-firewall.bat`, `izin-network-private.bat`, `test_fps.py`, `logo/`, `fonts/`, `.venv/`, `LibreHardwareMonitor/`, `lhm.zip`, `logs/`, `preview/`, backup `dashboard.v*`.
Tidak dibuat: QR code (plan D18), opsi menu "Matikan" (brief: lewat web), spinner. Log yang ada: `logs\miteru-setup.log` (log langkah installer, dari architecture A1 — baris ke-4 blok error menunjuk ke sini), `logs\miteru-server.log` + `logs\miteru-server.err` (truncate tiap start; fallback `miteru-server-<timestamp>.log` kalau terkunci).

---

## 10. Risiko & catatan

1. **Box-drawing `═/─` tidak dipakai (S2)** — beda dari kalimat U1 di plan; alasan di S2. Kalau bos mau kotak Unicode, ganti 4 baris format di `miteru.ps1` (tidak mengubah teks).
2. **`Clear-Host` tidak dipakai** → setelah menu muncul, langkah `[1/6]`–`[6/6]` masih terlihat di atas (bagus buat QA, layar agak panjang).
3. **Baris `Pilih [1/2]:`** pakai `Read-Host` — jangan tambah `-Prompt` (bisa dobel). Prompt dicetak sendiri dengan `Write-Host -NoNewline`.
4. **Jendela langsung tertutup saat exit 1** kalau Miteru dijalankan lewat double-click `.bat` → karena itu ada baris `Tekan Enter untuk menutup jendela ini.` di jalur gagal. `-NoPause` (architecture A1) mematikan pause itu untuk QA/otomasi — dipakai di F4/Q1 supaya skrip uji tidak menggantung.
5. **Warna console bisa dimatikan user** (Properties → Colors) → semua info tetap ada di teks `[OK]/[!]/[X]` (S5).
6. **`Dari HP :` fallback** (plan D11) tidak punya jenis link — tampil `- {url}` tanpa `(Wi-Fi)`; QA jangan anggap hilang.
7. **Mutex**: pesan `[!] Miteru sudah jalan di jendela lain…` exit 0, bukan error merah — dua jendela bukan kegagalan.
