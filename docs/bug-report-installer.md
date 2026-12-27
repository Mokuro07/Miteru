# QA REPORT — Installer otomatis + launcher "Miteru"

Tanggal uji : 27 Des 2026, 14:45–14:58 WIB
Yang diuji : `Miteru.bat` (4 baris), `miteru\miteru.ps1` (520 baris, 20.588 B), shortcut Desktop `Miteru.lnk`, folder `launcher\` (dihapus), `README.md` bagian "Menjalankan"
Acuan      : `docs/brief-installer-miteru.md` (AC1–AC6), `docs/plan-installer.md`, `docs/architecture-installer.md`, `docs/ui-spec-installer.md`
Mesin      : Windows 11 (build 26300), user `sevar` **tidak elevated** (`net session` gagal), Python 3.14.3, LHM v0.9.6, 1 adapter Wi-Fi `192.168.100.20`
Metode     : semua eksekusi lewat `powershell -NoProfile -Command "Set-Location '<root>'; & '.\Miteru.bat' -NoPause"` dengan stdin pipa (mode non-interaktif), output mentah disimpan apa adanya.

---

## 0. Verdict

| AC | Kriteria | Verdict | Ringkas |
|---|---|---|---|
| AC1 | Mesin tanpa `.venv` / LHM / aturan firewall → dobel-klik pasang semua, server jalan, menu muncul | **LULUS (sebagian belum bisa diuji)** | `.venv` dibuat + `pip install psutil 7.2.2` (73 dtk) — OK. LHM diunduh 6.6 MB v0.9.6 dari GitHub di salinan root bersih — OK. Firewall & Python cuma diuji "sudah ada → skip". LHM start via UAC (disetujui) → port 8085 siap 8 dtk. |
| AC2 | Dobel-klik kedua kali → tanpa unduh/instal ulang, langsung menu | **LULUS** | 6/6 `[OK]` semua skip, total **5 dtk** (14:48:23→14:48:28), tanpa jaringan. |
| AC3 | Menu `1` buka browser; `2` tampilkan alamat HP = `/api/links` | **LULUS (HP nyata belum)** | `1` → `Membuka http://127.0.0.1:8765 di browser...` + proses chrome baru (14:49:14/17). `2` → `http://192.168.100.20:8765/ (Wi-Fi)` = `GET /api/links` → `{"links":[{"url":"http://192.168.100.20:8765/","ip":"192.168.100.20","kind":"wifi","iface":"Wi-Fi","up":true}]}`. |
| AC4 | Desktop cuma 1 shortcut "Miteru" berikon; 3 lama hilang | **LULUS** | Desktop: `Miteru.lnk` saja (yang lain `Nyalakan Bot Cipi Capa.lnk`, tidak terkait). Target `C:\Ouput Shiro\Monitoring\Project\Miteru.bat`, WorkDir root, Icon `logo\icon.ico,0`, Desc `Miteru - monitor suhu laptop`. `launcher/` → `git status`: `D launcher/1..3`. |
| AC5 | "Matikan" di web mematikan server + LHM | **LULUS** | `POST /api/shutdown` (token dari `/api/live`) → `{"ok":true,"action":"shutdown","lhm":true}` → 8765 tutup < 1 dtk; `logs\miteru-server.log` = `[shutdown] diminta dari dashboard web - menghentikan server...`; LHM (pid 13340) mati setelah UAC disetujui. |
| AC6 | Offline / unduhan gagal → pesan jelas, tidak gagal diam-diam | **LULUS (disimulasikan)** | Salinan root tanpa LHM + proxy HKCU `127.0.0.1:9` → `[X] Gagal mengunduh LibreHardwareMonitor (offline?).` + URL + saran + `Log: logs\miteru-setup.log`, **exit 1**, tidak ada folder/zip sisa. |

**ZERO CRITICAL BUG. Tidak ada temuan Critical / Major / Minor.**

---

## 1. Temuan (Info saja)

- `[Severity: Info] - miteru/miteru.ps1:407-427 (Read-Choice) - Mode non-interaktif (stdin pipa, mis. dijalankan dari skrip) memakai Read-Host yang memblokir; selama menunggu input, matinya server tidak terdeteksi (baru ketahuan setelah ada input/EOF). Mode dobel-klik (interaktif, [Console]::KeyAvailable) memeriksa tiap 200 ms, jadi perilaku normal user tidak terpengaruh. Bukan bug; catat kalau nanti Miteru dipanggil dari skrip lain.`
- `[Severity: Info] - miteru/miteru.ps1:473-481 - Instance kedua (mutex) keluar dengan exit 0 setelah pesan "[!] Miteru sudah jalan di jendela lain." Sengaja supaya tidak dianggap error; bukan bug.`
- `[Severity: Info] - server.py:1454-1464 (dipanggil tombol Matikan) - Taskkill LHM memakai Start-Process -Verb RunAs. Kalau user menolak UAC: server tetap mati, LHM tetap hidup (sesuai catatan Kaze & plan). Saat UAC disetujui: LHM ikut mati (terbukti di uji AC5).`
- `[Severity: Info] - miteru/miteru.ps1:447-464 (Set-Shortcut) - Setiap run menulis ulang Desktop\Miteru.lnk (termasuk saat dijalankan dari root lain). Saat QA menguji salinan root di folder scratch, shortcut sempat menunjuk ke salinan itu; sudah dikembalikan dengan menjalankan Miteru dari root asli (target terverifikasi lagi). Bukan bug — memang perilaku idempoten.`

---

## 2. Bukti mentah

### AC2 — run idempoten (server belum jalan, .venv & LHM & rule sudah ada)

```
14:48:23 → 14:48:28 (5 dtk), exit=0
==============================================================
  MITERU - monitor suhu laptop
==============================================================
[1/6] Python                 [OK] 3.14.3
[2/6] Lingkungan (.venv)     [OK] psutil 7.2.2
[3/6] LibreHardwareMonitor   [OK] sudah ada
[4/6] Aturan firewall        [OK] sudah ada
[5/6] LHM                    [OK] sudah jalan (port 8085)
[6/6] Server
      menjalankan server.py ...
      menunggu /api/health (maks 15 dtk) ...
      [OK] http://127.0.0.1:8765
==============================================================
  MITERU SIAP
==============================================================
  Laptop : http://127.0.0.1:8765
  HP     : http://192.168.100.20:8765/

  [1] Buka di Laptop
  [2] Buka di Handphone

  Berhenti: tekan Matikan di web, atau Ctrl+C di jendela ini.
  Pilih [1/2]: 2
  Alamat untuk HP (harus satu Wi-Fi dengan laptop):
    - http://192.168.100.20:8765/  (Wi-Fi)
  [1] Buka di Laptop
  [2] Buka di Handphone
Pilih [1/2]:
```
Setelah EOF: `8765 TIDAK listening` (server yang dijalankan Miteru dimatikan di blok `finally`).

### AC1 — `.venv` di-rename (`mv .venv .venv_qa_bak`), run berikutnya

```
14:51:28 → 14:52:41 (73 dtk), exit=0
[1/6] Python                 [OK] 3.14.3
[2/6] Lingkungan (.venv)
      membuat .venv ...
      pip install psutil ...
      [OK] psutil 7.2.2
[3/6] LibreHardwareMonitor   [OK] sudah ada
[4/6] Aturan firewall        [OK] sudah ada
[5/6] LHM
      minta izin admin (UAC) - setujui dialog Windows ...
      menjalankan LibreHardwareMonitor.exe ...
      menunggu port 8085 (maks 20 dtk) ...
      [OK] port 8085 siap
[6/6] Server
      menjalankan server.py ...
      menunggu /api/health (maks 15 dtk) ...
      [OK] http://127.0.0.1:8765
... MITERU SIAP ... menu ...
```
`logs\miteru-setup.log` (14:52:30–14:52:41) mencatat langkah yang sama; LHM baru pid 9188 (14:52:32).
Catatan: `LibreHardwareMonitor\` **tidak bisa di-rename** saat LHM jalan (`mv: Device or resource busy`), jadi jalur "LHM belum ada → unduh" diuji di salinan root bersih (lihat bawah).

### AC1 — salinan root bersih (tanpa `.venv`, `LibreHardwareMonitor`, `lhm.zip`, `logs`)

Salinan: `Miteru.bat miteru server.py config.json dashboard.html fonts logo` (2.2 MB) di folder scratch.

```
14:53:41 → 14:54:15 (34 dtk), exit=0
[1/6] Python                 [OK] 3.14.3
[2/6] Lingkungan (.venv)
      membuat .venv ...
      pip install psutil ...
      [OK] psutil 7.2.2
[3/6] LibreHardwareMonitor
      mengunduh 6.6 MB dari GitHub ...
      [OK] diunduh v0.9.6
[4/6] Aturan firewall        [OK] sudah ada
[5/6] LHM                    [OK] sudah jalan (port 8085)
[6/6] Server
      menjalankan server.py ...
      menunggu /api/health (maks 15 dtk) ...
      [OK] http://127.0.0.1:8765
... MITERU SIAP ... menu ...
```
→ buat `.venv` + pip + unduh LHM + ekstrak + jalankan server semuanya jalan di mesin tanpa sisa setup.

### AC3 — menu 1 & 2

```
  Pilih [1/2]: 1
  Membuka http://127.0.0.1:8765 di browser...
  [1] Buka di Laptop
  [2] Buka di Handphone
Pilih [1/2]:
```
Proses chrome baru saat itu: `chrome 19584 2:49:14 PM`, `chrome 9884 2:49:17 PM` (sebelumnya tidak ada yang start 14:49).
```
GET /api/links → {"links": [{"url": "http://192.168.100.20:8765/", "ip": "192.168.100.20", "kind": "wifi", "iface": "Wi-Fi", "up": true}], "current": null}
```
Menu `2` → `- http://192.168.100.20:8765/  (Wi-Fi)` (sama).

### AC4 — Desktop & launcher

```
Target  : C:\Ouput Shiro\Monitoring\Project\Miteru.bat
WorkDir : C:\Ouput Shiro\Monitoring\Project
Icon    : C:\Ouput Shiro\Monitoring\Project\logo\icon.ico,0
Desc    : Miteru - monitor suhu laptop
Style   : 1

Get-ChildItem Desktop -Filter *.lnk | ? Name -match 'Monitor|NYALAKAN|KABEL|CEK STATUS|Miteru'
  → Miteru.lnk   (Nyalakan Bot Cipi Capa.lnk = bot lain, bukan monitor)

git status --short:
 M README.md
D  "launcher/1. NYALAKAN Monitor Laptop.bat"
D  "launcher/2. CEK STATUS Monitor Laptop.bat"
D  "launcher/3. KABEL - Buka Monitor di HP.bat"
?? Miteru.bat  ?? miteru/  ...
```
`README.md` §Menjalankan: "Dobel-klik **Miteru** di Desktop (atau `Miteru.bat` di folder ini) ... Saat pertama kali, Miteru menyiapkan sendiri yang belum ada: Python, psutil, LibreHardwareMonitor, dan aturan firewall (sekali minta izin admin / UAC) ... | `1` | Browser laptop membuka ... | `2` | Menampilkan alamat untuk HP ... Berhenti: tekan **Matikan** di halaman web, atau Ctrl+C ..."

### AC5 — Matikan dari web (Miteru jalan di latar, menu terbuka)

```
GET /api/live → control_token (32 char)
POST /api/shutdown  headers {Content-Type: application/json, X-Control-Token: <token>}  body {}
→ {"ok": true, "action": "shutdown", "message": "sistem dimatikan (termasuk LibreHardwareMonitor)", "lhm": true}

3 dtk kemudian: netstat :8765 → TUTUP
logs\miteru-server.log → [shutdown] diminta dari dashboard web - menghentikan server...
PowerShell muncul prompt UAC (consent.exe pid 3112) untuk taskkill LHM.
  - percobaan 1 (UAC disetujui): LibreHardwareMonitor pid 13340 hilang.
  - setelah itu Miteru (menu) keluar setelah stdin EOF; server sudah mati.
```
Catatan: UAC disetujui di mesin ini (bukan ditolak). Skenario ditolak tidak diuji langsung — menurut kode server.py:1454-1464 server tetap `os._exit(0)` dan LHM dibiarkan hidup.

### AC6 — unduhan gagal (offline disimulasikan)

Salinan root (tanpa `LibreHardwareMonitor`), proxy HKCU diarahkan ke port mati `127.0.0.1:9` (ProxyEnable=1), lalu run:

```
14:54:28 → 14:54:32 (4 dtk), exit=1
[1/6] Python                 [OK] 3.14.3
[2/6] Lingkungan (.venv)     [OK] psutil 7.2.2
[3/6] LibreHardwareMonitor
      mengunduh 6.6 MB dari GitHub ...
  [X] Gagal mengunduh LibreHardwareMonitor (offline?).
      URL: https://github.com/LibreHardwareMonitor/releases (v0.9.6)
      Tanpa LHM tidak ada angka suhu. Sambungkan internet lalu jalankan lagi.
      Log: logs\miteru-setup.log
```
Proxy langsung direvert (`ProxyEnable=0`, `ProxyServer` dihapus). Isi folder salinan setelah gagal: tidak ada `LibreHardwareMonitor\`, tidak ada `lhm.zip` sisa.

### E5 — port 8765 dipakai program lain

`python -m http.server 8765` (pid 8700) lalu run Miteru:
```
exit=1
==============================================================
  MITERU - monitor suhu laptop
==============================================================
  [X] Port 8765 dipakai program lain (bukan Miteru).
      Tutup program itu, atau ubah "port" di config.json.
      Lalu jalankan Miteru lagi.
      Log: logs\miteru-setup.log
```

### Mutex — dua jendela Miteru

Instance 1 jalan (menu terbuka) → instance 2:
```
14:49:41 → 14:49:43, exit=0
  [!] Miteru sudah jalan di jendela lain. Pakai jendela itu.
```

### Server sudah jalan → langsung menu (tanpa langkah 1-6)

`server.py` dinyalakan manual, lalu Miteru:
```
  [0/6] Server sudah jalan - langsung ke menu
==============================================================
  MITERU SIAP
  ...
  Pilih [1/2]: 9
  Pilihan tidak dikenal. Ketik 1 atau 2.
  [1] Buka di Laptop
  [2] Buka di Handphone
Pilih [1/2]: 2
  Alamat untuk HP (harus satu Wi-Fi dengan laptop):
    - http://192.168.100.20:8765/  (Wi-Fi)
```

---

## 3. Jujur belum teruji (butuh mesin bersih / admin / HP)

1. **Install Python otomatis (E1)**: `winget install Python.Python.3.13` dan fallback unduhan python.org — dilarang dijalankan di mesin bos. Jalur kode ada di `miteru.ps1:120-215` (winget → python.org → error E1), tidak dieksekusi.
2. **Menambah aturan firewall baru** (butuh admin/UAC): cuma diuji "rule sudah ada → skip" (`netsh advfirewall firewall show rule name=Laptop Monitor Dashboard` → code 0). Jalur `New-NetFirewallRule` via RunAs + pesan `[!] Aturan firewall tidak ditambahkan` (UAC ditolak) belum dijalankan.
3. **UAC ditolak** untuk LHM (`Start-Process -Verb RunAs` gagal → `[!] LHM tidak jalan ...`): tidak diuji langsung; di kode ada `$launched = $false` → peringatan lalu lanjut.
4. **UAC ditolak** saat Matikan (taskkill LHM): tidak diuji; kode server.py:1454-1464 tetap `os._exit(0)` (LHM hidup).
5. **Ctrl+C** di jendela Miteru: tidak bisa dikirim lewat stdin pipa; hanya EOF yang diuji (server dimatikan di `finally`).
6. **Mode interaktif keyboard** (`[Console]::KeyAvailable`, angka langsung tanpa Enter, 200 ms polling deteksi server mati): hanya mode pipa/Read-Host yang dieksekusi. Perilaku deteksi "Server berhenti." di mode interaktif dibaca dari kode, belum diukur.
7. **HP nyata** membuka `http://192.168.100.20:8765/` (AC3 bagian HP): hanya URL yang dicocokkan dengan `/api/links`; akses dari perangkat HP tidak diuji (sama seperti ronde sebelumnya).
8. **Unduhan LHM lewat `lhm.zip` lokal** (kalau `lhm.zip` ada di root tapi folder LHM belum ada): tidak diuji karena folder LHM tidak bisa di-rename saat LHM jalan; di salinan root `lhm.zip` tidak ikut disalin sehingga yang teruji adalah jalur unduh GitHub.
9. **Offline nyata** (kabel/Wi-Fi dicabut): disimulasikan dengan proxy mati untuk `Invoke-WebRequest`; `pip install` saat offline (E2) tidak diuji.
10. **Dobel-klik betulan lewat shortcut** (bukan `powershell & .\Miteru.bat`): perilaku jendela hitam, `chcp 65001`, dan pause `Tekan Enter` (tanpa `-NoPause`) tidak diuji — semua run memakai `-NoPause`.

---

## 4. Catatan kebersihan mesin setelah uji

- `.venv_qa_bak` dan folder salinan scratch sudah dihapus; `.venv` baru (dibuat Miteru saat uji AC1) dipakai sekarang, `psutil 7.2.2`.
- Shortcut Desktop `Miteru.lnk` sudah dikembalikan menunjuk `C:\Ouput Shiro\Monitoring\Project\Miteru.bat` (ikon `logo\icon.ico,0`).
- Proxy HKCU sudah revert (`ProxyEnable=0`).
- Port 8765 bebas; tidak ada server yatim.
- **LHM mati** karena uji Matikan (UAC disetujui, pid 13340/9188 berhenti). Nyalakan lagi dengan dobel-klik Miteru (atau jalankan LHM manual).
- File log yang dihasilkan uji: `logs\miteru-setup.log` (berisi run 14:47–14:52), `logs\miteru-server.log`, `logs\miteru-server.err` (kosong).
