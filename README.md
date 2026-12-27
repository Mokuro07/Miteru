# Miteru

Dashboard suhu laptop yang dibuka dari HP.

Laptop ini (Lenovo, i5-13450HX + RTX 5050) gampang panas waktu dipakai main atau compile. Miteru membaca sensor di dalamnya lalu menampilkan suhunya di browser HP. Servernya jalan di laptop, jadi tidak ada aplikasi yang perlu dipasang di HP. Namanya dari 見てる, "melihat".

## Yang diukur

- Suhu CPU (package dan tiap core), GPU, VRAM, SSD NVMe, dua modul RAM
- Beban dan daya: persen CPU/GPU, watt, clock, voltase
- Penyimpanan: suhu, ruang kosong, kesehatan (life %), total TB tertulis
- Memori: terpakai dan total, suhu per DIMM
- Baterai: level, charger, watt, kesehatan (Wh penuh vs desain)
- FPS game, dibaca dari shared memory RivaTuner Statistics Server
- Lima proses paling berat

## Batas suhu

Tiap angka diberi tingkat: optimal, hangat, panas, kritis. Batasnya diambil dari perangkat itu sendiri.

| Sensor | Hangat | Panas | Kritis | Sumber |
|---|---|---|---|---|
| CPU | 80° | 90° | 100° | Intel ARK, TJUNCTION i5-13450HX |
| GPU | 83° | 87° | 90° | nvidia-smi, titik throttle driver |
| SSD | 70° | 85° | 87° | SMART drive (Warning / Critical) |
| RAM | 50° | 55° | 85° | sensor modul DDR5, alarm 55°; JEDEC minta refresh 2× di 85° |

RAM di laptop ini alarmnya 55 °C. Jadi modul yang terbaca 53 °C sudah 96% dari ambangnya sendiri, dan dashboard menandainya hangat. CPU baru dianggap panas di 90 °C.

## Koneksi

Lewat Wi-Fi: HP dan laptop di jaringan yang sama, lalu buka `http://<ip-laptop>:8765`. Alamatnya juga muncul di bagian "Detail perangkat" pada dashboard.

Kalau sinyal putus, halaman mencoba lagi sendiri. Request dibatasi 1,5 detik supaya tidak menggantung, jeda coba ulang 400 ms sampai 2 detik, dan begitu tersambung grafik 60 menit diambil ulang dari server. Riwayat ditulis ke `logs/history-YYYYMMDD.jsonl` tiap sampel, jadi restart server tidak menghapusnya. Bagian grafik yang kosong karena putus dibiarkan bolong dengan label "terputus N dtk".

Lewat kabel USB: tekan kartu Koneksi di dashboard. Halaman menjalankan `adb reverse tcp:8765 tcp:8765` lalu membuka `http://127.0.0.1:8765` di HP. Syaratnya USB debugging aktif di HP dan adb ada di laptop. Tombol ini tetap bisa ditekan walau HP sedang tersambung lewat Wi-Fi, dan pesan errornya menyebut apa yang kurang (HP belum terdeteksi, belum diizinkan, atau adb tidak ditemukan).

## Tampilan

Tema bawaannya yandere: latar hitam merah, font tangan, garis detak jantung, dan ornamen darah. Karakter yang sama dipakai sebagai latar halaman: posisinya tetap di belakang konten, kepalanya bergerak mengikuti kursor, matanya berkedip, dan tulisan kecil melayang di sekitarnya.

Tombol hati di header menukar tema yandere dengan tema terakhir yang dipakai. Tema lain ada di menu (☰) lalu "Pilih tema": Normal, Simple, Glassmorphism, Cyberpunk, Neumorphism, Terminal, Synthwave, Neo Brutalism, Sakura, Ocean, Galaxy, Aurora, Lava, Winter, Autumn, Firefly Forest, Thunderstorm, Desert, Pixel Arcade, Steampunk. Tiap tema punya palet dan gambar latar sendiri, dan pilihannya disimpan browser. Karakter latar cuma tampil di tema yandere.

Font ikut di dalam file: Gochi Hand dan Reenie Beanie untuk yandere, Orbitron dan Quicksand untuk tema lain. Halaman tidak memuat apa pun dari internet.

Header berisi menu (☰), avatar, nama laptop dan model CPU, tombol layar penuh, dan tombol tema. Menu membuka lima tautan lompat: Suhu, Grafik, Koneksi, Proses, Info.

Kartu Koneksi menunjukkan jalur yang dipakai (Mode Wi-Fi atau Mode USB) dan statusnya (Aktif, Menyambung…, Terputus). Kartu itu bisa ditekan untuk pindah ke mode USB lewat adb reverse; kalau HP belum terdeteksi, pesannya muncul di dialog.

Grafik 60 menit berisi 60 bucket satu menit. Bagian yang kosong dibiarkan putus, dan legendanya menyebut berapa detik terputus.

Lima bagian bisa dilipat dengan menekan judulnya: CPU per core, Beban & daya, Koneksi, Proses terberat, Detail perangkat. Pilihan lipatnya diingat browser. Ringkasan suhu, komposisi memori, RAM per slot, dan grafik tidak ikut dilipat.

Tombol di bawah: Segarkan, Jeda, Restart, Matikan. Dua yang terakhir minta konfirmasi dulu.

Ikon aplikasinya karakter yang sama, dipakai di tab browser dan shortcut Desktop.

## Menjalankan

Dobel-klik **Miteru** di Desktop (atau `Miteru.exe` di folder ini). Jendela hitamnya biarkan terbuka.

Saat pertama kali, Miteru menyiapkan sendiri yang belum ada: Python, psutil, LibreHardwareMonitor, dan aturan firewall (sekali minta izin admin / UAC). Butuh internet untuk langkah itu; setelahnya jalan offline.

Kalau sudah siap, muncul menu:

| Pilihan | Yang terjadi |
|---|---|
| `1` | Browser laptop membuka `http://127.0.0.1:8765` |
| `2` | Menampilkan alamat untuk HP (`http://<ip-laptop>:8765`). HP harus satu Wi-Fi dengan laptop. |

Berhenti: tekan **Matikan** di halaman web, atau Ctrl+C di jendela Miteru. Dobel-klik Miteru lagi saat server sudah jalan akan langsung membuka menu.

Syarat: Windows 10/11. Tidak perlu memasang Python atau LibreHardwareMonitor manual.

## Endpoint

| URL | Isi |
|---|---|
| `/` | dashboard |
| `/api/live` | snapshot terbaru |
| `/api/history` | riwayat 60 menit |
| `/api/stream` | SSE, satu event tiap sampel |
| `/api/links` | alamat yang bisa dibuka HP |
| `/api/usb/status` | keadaan adb reverse |
| `POST /api/usb/connect` | jalankan adb reverse |
| `/api/health` | status ringkas |
| `/favicon.ico`, `/icon-192.png`, `/icon-512.png` | ikon aplikasi |
| `POST /api/restart`, `POST /api/shutdown` | butuh token kontrol |

## Struktur

| File | Isi |
|---|---|
| `server.py` | server web, pembaca sensor, endpoint |
| `dashboard.html` | tampilan untuk HP, satu file tanpa library |
| `logo/` | ikon aplikasi (ico 16-256, png 192/512) buat favicon dan shortcut Desktop |
| `Miteru.exe` | satu pintu masuk berikon: cek/instal lalu buka menu |
| `miteru\Miteru.cs` | sumber launcher `Miteru.exe` |
| `miteru\miteru.ps1` | logika installer + menu (PowerShell 5.1) |
| `fonts/` | font yang di-embed ke dashboard (sumber + woff2) |
| `config.json` | port, interval, batas suhu |
| `run-monitor.bat` | nyalakan LHM dan server |
| `stop-monitor.bat` | matikan keduanya |
| `cek-status.bat` | cek apa yang sedang jalan |
| `stop.py` | versi terminal dari tombol matikan |
| `kabel-adb.ps1` | jalur kabel: adb reverse lalu buka browser HP |
| `test_fps.py` | baca shared memory RTSS |
| `docs/` | catatan rencana, arsitektur, dan laporan QA tiap revisi |

## Catatan

LibreHardwareMonitor wajib jalan. Windows tidak membagi suhu CPU ke aplikasi biasa, jadi tanpa LHM tidak ada angka suhu sama sekali. Kalau LHM mati, dashboard menulis "sumber mati".

Kipas tidak terdeteksi di laptop ini. Lenovo tidak mengekspos sensor RPM ke LHM.

Nama sensor di `data.json` bisa kembar. "CPU Package" muncul dua kali: di grup Powers (satuan watt) dan di grup Temperatures (satuan °C), dan yang watt ada lebih dulu. Waktu versi awal cuma mencocokkan nama, dashboard membaca watt sebagai derajat, jadi suhu CPU tampil 9 °C. Sekarang setiap pencarian suhu wajib cocok satuan `°C`, nilai di luar −10…125 dibuang, dan suhu package dibandingkan silang dengan core terpanas.

FPS butuh RTSS jalan. Kalau belum, tile FPS menulis `-- FPS · STANDBY`.

## Lisensi

MIT, lihat `LICENSE`. Boleh dipakai, diubah, dan dibagikan, asal nama pembuatnya
(Mokuro07) dan salinan lisensinya tetap ikut. Kalau repo ini di-clone atau di-fork,
sertakan file `LICENSE`-nya.
