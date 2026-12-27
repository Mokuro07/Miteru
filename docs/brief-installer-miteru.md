# BRIEF — Installer otomatis + satu launcher "Miteru"

## Tujuan (kata bos)

Satu tombol di Desktop namanya **Miteru**. Dobel-klik:

- Kalau ada yang belum terpasang di laptop (Python, psutil, LibreHardwareMonitor, aturan
  firewall), dia **pasang sendiri**.
- Kalau sudah ada, **lewati** dan langsung lanjut.
- Setelah siap, nyalakan LHM + server, lalu keluar menu:

```
1. Buka di Laptop
2. Buka di Handphone
```

Gaya menunya seperti launcher 9router. Matikan cukup dari tombol "Matikan" di web (sudah ada),
jadi launcher matikan tidak perlu.

## Keadaan sekarang yang diganti

- Desktop punya **3 shortcut**: "1. NYALAKAN Monitor Laptop", "2. CEK STATUS Monitor Laptop",
  "3. KABEL - Buka Monitor di HP". Bos mau **1 saja: "Miteru"**.
- `run-monitor.bat` langsung gagal kalau `.venv` belum ada ("python venv tidak ditemukan").
- `izin-firewall.bat` harus diklik manual sebagai admin.
- `LibreHardwareMonitor/` tidak ikut repo (di-gitignore), user baru harus unduh sendiri.
- `cek-status.bat`, `stop-monitor.bat`, `kabel-adb.ps1` tetap ada di repo sebagai utility,
  tapi bukan launcher utama.

## Yang harus dibuat

### 1. `Miteru.bat` di root project — satu pintu masuk

Alur, idempoten (aman dijalankan berkali-kali):

1. **Cek Python** (`py -3`, `python`, `python3`, atau path umum). Kalau tidak ada, pasang otomatis:
   - utama: `winget install -e --id Python.Python.3.13 --silent --accept-package-agreements --accept-source-agreements`
     (atau versi lain yang didukung psutil),
   - fallback: unduh installer resmi python.org lalu jalankan senyap (`/quiet InstallAllUsers=0 PrependPath=1`).
   - Setelah dipasang, lanjut. PATH bisa belum ikut di jendela yang sama, jadi panggil python
     lewat path lengkapnya.
2. **`.venv`**: kalau belum ada → `python -m venv .venv` lalu `.venv\Scripts\python -m pip install psutil`.
   Kalau sudah ada → lewati (boleh cek `import psutil`, pasang kalau hilang).
3. **LibreHardwareMonitor**: kalau `LibreHardwareMonitor\LibreHardwareMonitor.exe` belum ada → unduh
   `LibreHardwareMonitor.zip` dari rilis GitHub v0.9.6
   (`https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases/download/v0.9.6/LibreHardwareMonitor.zip`),
   ekstrak ke folder `LibreHardwareMonitor\`. Kalau unduhan gagal (offline) → pesan jelas, berhenti.
4. **Firewall**: cek aturan "Laptop Monitor Dashboard" (port 8765). Kalau belum ada → tambahkan
   (butuh admin → minta UAC sekali lewat PowerShell `Start-Process -Verb RunAs`). Kalau user
   menolak UAC → kasih tahu HP mungkin tidak bisa membuka, tapi monitoring tetap jalan.
5. **Nyalakan LHM** kalau belum jalan, tunggu port 8085 siap (maks ±20 dtk).
6. **Jalankan `server.py`** lalu tampilkan menu.

### 2. Menu setelah siap

```
  Miteru
  1. Buka di Laptop
  2. Buka di Handphone
  (berhenti: tombol Matikan di web, atau Ctrl+C)
```

- `1` → buka `http://127.0.0.1:8765` di browser bawaan (`start "" "http://127.0.0.1:8765"`).
- `2` → tampilkan alamat LAN (`http://<ip>:8765`, ambil dari `/api/links` atau hitung sendiri),
  semua IP kalau lebih dari satu. QR code opsional kalau gampang.
- Setelah memilih, menu kembali (server tetap jalan).

Catatan teknis: server sekarang jalan di depan (blocking). Kalau menu mau hidup berdampingan,
server harus dijalankan di latar / jendela lain, lalu menu di jendela ini. Itu keputusan arsitek.

### 3. Desktop

- Hapus 3 shortcut lama, ganti 1: **Miteru** (ikon `logo/icon.ico`), target `Miteru.bat`.
- Folder `launcher/` (isi 3 bat lama) dihapus kalau sudah tidak dipakai.

### 4. README

Bagian "Menjalankan" diperbarui: satu langkah, dobel-klik Miteru.

## Kriteria lulus

- **AC1** Di mesin tanpa `.venv`, tanpa `LibreHardwareMonitor`, tanpa aturan firewall:
  dobel-klik `Miteru.bat` → semua terpasang otomatis, server jalan, menu muncul.
- **AC2** Dobel-klik kedua kali → tidak ada unduhan/instalasi ulang, langsung ke menu (idempoten).
- **AC3** Menu `1` membuka browser ke `http://127.0.0.1:8765`; menu `2` menampilkan alamat HP
  yang benar (sama dengan `/api/links`) dan bisa dibuka dari HP.
- **AC4** Desktop cuma ada 1 shortcut "Miteru" berikon logo; 3 shortcut lama hilang.
- **AC5** Tombol "Matikan" di web tetap mematikan server + LHM.
- **AC6** Kalau offline / unduhan gagal → pesan jelas, tidak gagal diam-diam.

## Bukti yang dilaporkan

Log/screenshot tiap langkah: cek Python, buat venv, unduh LHM, aturan firewall, menu, buka laptop,
alamat HP. Untuk AC1 boleh disimulasikan dengan me-rename `.venv` dan `LibreHardwareMonitor`
sementara (kembalikan setelah uji).
