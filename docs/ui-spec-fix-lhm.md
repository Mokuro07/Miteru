# UI-SPEC-FIX-LHM — copy console 3b/5/5b + tampilan stale & FPS di dashboard

Project: `C:\Ouput Shiro\Monitoring\Project` · Brief: `docs/brief-fix-lhm-kosong.md` · Plan: `docs/plan-fix-lhm-kosong.md` (D1–D12)
Fase 2 · U1–U3 (Haru). Kontrak teknis: `docs/architecture-fix-lhm.md` (Kai). Console mengikuti `docs/ui-spec-installer.md` (palet, ASCII, ≤78 kolom).

---

## 1. Keputusan desain yang mengikat (dan alasannya)

| ID | Keputusan | Alasan |
|---|---|---|
| S1 | **Penomoran langkah tetap `[1/6]`–`[6/6]`.** Langkah 3b (config LHM) = sub-baris di bawah `[3/6] LibreHardwareMonitor`; langkah 5b (RTSS) = sub-baris setelah status LHM di `[5/6] LHM`. Tidak ada `[7/6]`. | Plan #34: penomoran yang sudah diuji QA jangan diubah. Sub-baris pakai fungsi `Sub` yang sudah ada (indent 6). |
| S2 | Penanda baru **`[i]`** (info/hint, warna `Cyan`) untuk "RTSS tidak ditemukan" — bukan `[!]`. | RTSS tidak ada = bukan masalah yang bisa dibereskan Miteru (user harus pasang sendiri), jadi jangan bikin merah/kuning seperti error. `[OK]/[!]/[X]` tetap seperti spec installer. |
| S3 | Copy console ASCII murni, ≤78 kolom, palet 6 warna yang sama (`White/Gray/Cyan/Green/Yellow/Red`); `[i]` pakai `Cyan`. | Konsisten dengan `ui-spec-installer.md` §2 (kontras terukur dua palet console). |
| S4 | **Dashboard: tidak ada elemen baru.** Tanda basi menempel di teks yang sudah ada: baris status kartu suhu di `#temps` (selalu terlihat) + baris `Sumber:` di `#infoCard` (detail). | Plan D9 "tanpa elemen baru". **Tapi** `#infoCard` default **terlipat** (`aria-expanded="false"`, `hidden`) — kalau tanda basi cuma di situ, user tidak melihat apa-apa sampai membuka "Detail perangkat". Lihat S5. |
| S5 | **Tanda basi utama ada di `#temps`** (section inti, tidak pernah dilipat): baris status tiap kartu suhu jadi `Data basi {N} dtk, {limit}` (stale) atau `LHM tidak menjawab, {limit}` (kosong), warna `var(--acc)`. Baris `Sumber:` di `#infoCard` tetap diisi 3 keadaan sebagai detail. **DISETUJUI** (Hime + Kai, architecture §5.2). | AC4 "dashboard kasih tahu, bukan angka beku" harus kelihatan tanpa klik; `#infoCard` default terlipat. Tanpa elemen baru. |
| S6 | Warna teks basi = **`var(--acc)`**, bukan `--b-warn` (variabel itu tidak ada di CSS dashboard) dan bukan `--warm`. | `--warm` #f59e0b di panel tema terang: simple **2.13:1**, sakura **2.09:1**, winter **2.01:1**, desert **1.95:1** — gagal 4.5:1. `--acc` sudah dipakai untuk aksen di semua tema (termasuk 5 tema yang gagal kontras = D15, sudah dicatat). |
| S7 | Angka basi diredupkan lewat **`.big`** saja (`opacity:.6`), teks status tidak. `#cores` kanvas `opacity:.6`. | Kalau seluruh kartu diredupkan, teks "Data basi N dtk" ikut pudar padahal itu justru penjelasannya. Diukur: angka `.big` (40px, teks besar ≥3:1) pada 60%: yandere 6.17:1, normal 6.42:1, simple 4.63:1 — aman; neo 3.33:1 masih lolos ambang teks besar 3:1 (dan neo memang D15). |
| S8 | Tile FPS: teks `.mute` diganti **hanya** saat `fps == null && fps.status === 'OFFLINE'`: `rtss_installed === false` → `RTSS belum terpasang`; `rtss_installed === true` → `RTSS belum jalan`. Selain itu teks lama (yandere `Main sama siapa? Aku nunggu.` / normal `Menunggu game / aplikasi 3D`). | Plan D9a. Teks teknis ini **tidak** punya varian yandere — pesan diagnostik harus jelas di dua tema. Tetap kelas `.mute` (kontras tema, D15 hanya 5 tema). |
| S9 | `data-stale="1"` dipasang di **`#temps`, `#ram`, `#cores`, `#power`** hanya saat `stale` (`d.lhm === false && d.lhmAge != null && d.lhmAge <= 15`); dihapus saat normal **dan** saat `kosong`. Sebelum sampel pertama (`ready=false`) tidak ada tanda. | Architecture §5.4: `#power` (Daya CPU/Clock/Tegangan/VRAM) juga data LHM → ikut ditandai (bukan opsional). Saat `kosong` angka sudah `--`, tidak perlu diredupkan. |
| S10 | Teks console & dashboard ASCII untuk console; dashboard boleh pakai `·` (sudah dipakai `Sumber: … · …`). Tidak ada emoji. | Konsol cmd font bisa kotak; dashboard UTF-8. |
| S11 | Tidak menyentuh `#say` untuk tanda basi (plan D9b), tidak mengubah `#connCard`/`#conn` (itu status SSE, bukan kesegaran LHM). | Dua status beda arti: server hidup ≠ LHM menjawab. |

---

## 2. Console — wireframe (62 kolom, ASCII)

### 2.1 Langkah 3 + 3b (config LHM) — tiga kemungkinan

```
[3/6] LibreHardwareMonitor
      lhm.zip lokal ada - mengekstrak ...
      [OK] diekstrak dari lhm.zip
      config LHM belum ada - menulis baru ...
      [OK] config LHM ditulis (7 kunci)
```

```
[3/6] LibreHardwareMonitor                 [OK] sudah ada
      config LHM: 2 kunci ditambal ...
      [OK] config LHM ditambal
```

```
[3/6] LibreHardwareMonitor                 [OK] sudah ada
      [OK] config LHM sudah lengkap
```

File config korup / read-only (lanjut, bukan gagal):

```
      [!] config LHM lama tidak bisa dibaca - dibuat baru (backup: .bak)
      [!] config LHM tidak bisa ditulis - LHM jalan tanpa web server
```

### 2.2 Langkah 5 — LHM + restart (kalau 8085 mati) + 5b RTSS

```
[5/6] LHM
      minta izin admin (UAC) - setujui dialog Windows ...
      menjalankan LibreHardwareMonitor.exe ...
      menunggu port 8085 (maks 20 dtk) ...
      [OK] port 8085 siap
      [OK] RTSS sudah jalan
```

```
[5/6] LHM
      LHM jalan tapi port 8085 mati - menghentikan LHM dulu (UAC) ...
      minta izin admin (UAC) - setujui dialog Windows ...
      menjalankan LibreHardwareMonitor.exe ...
      menunggu port 8085 (maks 20 dtk) ...
      [OK] port 8085 siap
      [OK] RTSS dijalankan
```

```
[5/6] LHM
      ...
      [OK] port 8085 siap
      [i] RTSS tidak ditemukan - angka FPS tidak akan muncul.
          Pasang MSI Afterburner + RivaTuner kalau mau FPS.
```

### 2.3 Warning langkah 5 (menggantikan warning lama `Dashboard akan mencoba lagi sendiri.`)

```
      [!] LHM tidak membuka port 8085 - suhu tidak akan muncul.
          Jalankan Miteru lagi, setujui dialog admin; cek log LHM.
```

```
      [!] LHM tidak jalan ulang (UAC ditolak) - suhu tidak akan muncul.
          Jalankan Miteru lagi, lalu setujui dialog admin.
```

```
      [!] RTSS gagal dijalankan - angka FPS tidak akan muncul.
```

---

## 3. Copy deck console (dikunci, ASCII, ≤78 kolom)

| # | Baris | Warna | Kapan |
|---|---|---|---|
| C1 | `config LHM belum ada - menulis baru ...` | Gray | 3b, file belum ada |
| C2 | `[OK] config LHM ditulis (7 kunci)` | `[OK]` Green, teks Gray | 3b selesai tulis baru |
| C3 | `config LHM: {n} kunci ditambal ...` | Gray | 3b, file ada, n = jumlah kunci yang ditambah/ditimpa |
| C4 | `[OK] config LHM ditambal` | Green/Gray | 3b selesai tambal |
| C5 | `[OK] config LHM sudah lengkap` | Green/Gray | 3b, 7 kunci sudah benar (0 tulis, 0 backup) |
| C6 | `[!] config LHM lama tidak bisa dibaca - dibuat baru (backup: .bak)` | Yellow | XML korup |
| C7 | `[!] config LHM tidak bisa ditulis - LHM jalan tanpa web server` | Yellow | read-only / gagal tulis (lanjut) |
| C8 | `LHM jalan tapi port 8085 mati - menghentikan LHM dulu (UAC) ...` | Gray | langkah 5, proses LHM ada tapi 8085 mati |
| C9 | `[!] LHM tidak membuka port 8085 - suhu tidak akan muncul.` | Yellow | timeout 20 dtk (ganti warning lama) |
| C10 | `Jalankan Miteru lagi, setujui dialog admin; cek log LHM.` | Gray (indent 10) | baris ke-2 C9 |
| C11 | `[!] LHM tidak jalan ulang (UAC ditolak) - suhu tidak akan muncul.` | Yellow | UAC ditolak saat restart (D4) |
| C12 | `Jalankan Miteru lagi, lalu setujui dialog admin.` | Gray (indent 10) | baris ke-2 C11 |
| C13 | `[OK] RTSS sudah jalan` | Green/Gray | 5b, proses RTSS sudah ada |
| C14 | `[OK] RTSS dijalankan` | Green/Gray | 5b, RTSS ada & distart |
| C15 | `[!] RTSS gagal dijalankan - angka FPS tidak akan muncul.` | Yellow | start gagal (izin/path) |
| C16 | `[i] RTSS tidak ditemukan - angka FPS tidak akan muncul.` | `[i]` Cyan, teks Gray | 5b, RTSS tidak ada |
| C17 | `Pasang MSI Afterburner + RivaTuner kalau mau FPS.` | Gray (indent 10) | baris ke-2 C16 |
| C18 | `[OK] port 8085 siap` | Green/Gray | tetap seperti sekarang |
| C19 | `[OK] LHM sudah jalan (port 8085)` | Green/Gray | tetap (skip start; 3b tetap jalan) |

Aturan: `{n}` = angka bulat; `[i]` indent 6, baris ke-2 indent 10 (sama seperti `Sub-Warn`). Baris C9/C11 menggantikan teks lama `Dashboard akan mencoba lagi sendiri.` — **teks lama harus hilang** dari `miteru.ps1`.

---

## 4. Dashboard — tampilan

### 4.1 Tile FPS (`#temps` kartu ke-4, `.mute`)

| Kondisi | Teks `.mute` |
|---|---|
| `fps` angka / `status` `STANDBY` | teks lama: yandere `Main sama siapa? Aku nunggu.` · normal `Menunggu game / aplikasi 3D` |
| `fps == null` + `status === 'OFFLINE'` + `rtss_installed === false` | `RTSS belum terpasang` |
| `fps == null` + `status === 'OFFLINE'` + `rtss_installed === true` | `RTSS belum jalan` |
| `fps == null` + `status === 'OFFLINE'` + field `rtss_installed` tidak ada (server lama) | teks lama (fallback, jangan error) |
| `bands.fps === 'critical'` | tetap `Terlalu panas, sayang!` / `Panas` (prioritas pertama) |

Angka besar tetap `--` saat `fps == null`. Tidak ada perubahan kelas/ukuran — tetap `.mute` (10.5px mobile / 12px).

### 4.2 Baris `Sumber:` (`#infoSrc`, di dalam `#infoCard`)

| Keadaan | Teks | Warna |
|---|---|---|
| normal (`lhm:true`, age 0) | `Sumber: LibreHardwareMonitor, {n} sensor` | `.mute` (sekarang) |
| basi (`lhm:false`, `0 < age ≤ 15`) | `Sumber: LibreHardwareMonitor tidak menjawab · data basi {N} dtk` | `var(--acc)` |
| kosong (`lhm:false`, age > 15 atau `lhm_last_ok_ts` 0) | `Sumber: LibreHardwareMonitor tidak menjawab · data kosong` | `var(--acc)` |

`{N}` = `Math.round(lhm_age_s)`. Saat `lhm_age_s` null/tidak ada → pakai varian `data kosong` (jangan "basi 99999 dtk").

### 4.3 Tanda basi utama di `#temps` (S5)

Definisi (architecture §5.1): `stale = d.ready && d.lhm === false && d.lhmAge != null && d.lhmAge <= 15`; `kosong = d.ready && d.lhm === false && !stale`. Baris status tiap kartu suhu CPU/GPU/SSD (elemen `<div>` tanpa kelas, baris ke-3 kartu) berubah dari `{bandLabel}, {limit}` menjadi:

```
Data basi {N} dtk, {limit}     <- stale
LHM tidak menjawab, {limit}    <- kosong
```

Contoh `{limit}` (terukur di mesin ini): `batas 100°` (CPU), `throttle 87°` (GPU), `awas 85°` (SSD) — nilainya dari `limits{}` yang sudah ada, jangan di-hardcode. Warna teks `var(--acc)`; `{N}` = `Math.round(d.lhmAge)`. Kartu FPS **tidak** kena aturan ini. Saat `lhm:true` kembali → teks band normal lagi (render tiap tick).

### 4.4 CSS (tambahan, 2 baris + 1 opsional)

```css
[data-stale="1"] .big { opacity: .6 }
#temps[data-stale="1"] .card > div:not([class]), #infoSrc[data-stale="1"] { color: var(--acc) }
#cores[data-stale="1"] { opacity: .6 }   /* OPSIONAL: kanvas cairan ikut redup */
```

Atribut `data-stale="1"` di `#temps`, `#ram`, `#cores`, `#power` (+ `#infoSrc` untuk warna) saat `stale`; dihapus saat normal / `kosong`. Teks status tidak diredupkan (tetap ≥4.5:1) — hanya `.big`.

### 4.5 Alur state (satu tick)

| Kondisi server | `data-stale` | Angka | Status kartu suhu | `#infoSrc` |
|---|---|---|---|---|
| `lhm:true` | dihapus | penuh | band normal | `Sumber: … {n} sensor` |
| `lhm:false`, `0 < age ≤ 15` | `"1"` | `.6` | `Data basi {N} dtk, {limit}` | `… · data basi {N} dtk` |
| `lhm:false`, `age > 15` (`kosong`) | dihapus | `--` | `LHM tidak menjawab, {limit}` | `… · data kosong` |
| `lhm:false`, `age` null (belum pernah sukses) | dihapus | `--` | `LHM tidak menjawab, {limit}` | `… · data kosong` |
| `ready=false` (sebelum sampel pertama) | dihapus | `--` | `--` (tanpa tanda basi) | tidak diisi |

### 4.6 Grafik saat basi (dari architecture §150)

`/api/history` mengembalikan field LHM (`cpu, gp, ss, rm, pw, gpw, r1, r2, vrm`) = `null` saat `lhm:false`; `ld`, `bt`, `fps`, `t` tetap. Efek di dashboard: polyline terputus di titik-titik itu (perilaku gap jujur yang sudah ada), `#legend` menampilkan `--` untuk seri yang null — **tidak ada teks/elemen baru** untuk grafik.

**TERVERIFIKASI (Kaze, runtime, 6 bucket palsu: 2 valid – 2 null – 2 valid):** `hist.cpu` null 57/60, polyline **3** (satu per seri, putus di null), legend `● CPU 47° ● GPU 47° ● SSD 40° terputus 120 dtk`, tooltip di titik null → `● CPU --°` — 0 error konsol.


### 4.7 Empty state `#ram` saat `kosong` (temuan, usul)

Saat LHM mati >15 dtk, `memory.dimms`/`slots` tidak disalin → `adapt()` menghasilkan `ram: []` → `render()` `#ram` jadi **grid kosong** (cuma judul "Ingatan tentang kita" yang tersisa). Bandingkan: `#cores` sudah punya fallback `'<div>—</div>'` (dashboard.html:342), `#procs` punya baris `—`.

Usul (1 baris di `render()`, tanpa CSS/elemen baru): `#ram` kosong → satu kartu placeholder, gaya sama dengan kartu RAM biasa:

```html
<div class="card">RAM<div class="big">--<em>°C</em></div><div class="bar"><b style="width:0%"></b></div><div class="mute">—</div></div>
```

Alasan: di state `kosong` (yang diuji AC4) section RAM tidak boleh hilang tanpa jejak; placeholder `--` konsisten dengan kartu suhu. Kalau planner/Kaze tidak mau, catat sebagai known minor: "`#ram` kosong saat LHM >15 dtk mati (judul saja)".

---

## 5. Matriks state (dashboard)

| Komponen | Normal | Basi (≤15 dtk) | Kosong (>15 dtk) | Error / field absen |
|---|---|---|---|---|
| Kartu suhu `#temps` | band + limit, angka penuh | angka `.6`, `Data basi N dtk, {limit}` acc | `--`, `LHM tidak menjawab, {limit}` acc | `lhmAge` undefined → perlakukan normal (jangan error) |
| `#ram` | angka penuh | angka `.6` | `--` | sama |
| `#cores` | cairan penuh | kanvas `.6` (opsional) | cairan level min (`.14`) | sama |
| `#power` | penuh | angka `.6` | `--` | sama |
| `#infoSrc` | `Sumber: … N sensor` | `… · data basi N dtk` acc | `… · data kosong` acc | `src` kosong → elemen tidak diisi (perilaku lama) |
| Tile FPS | angka / teks lama | — | `--` + `RTSS belum terpasang` / `RTSS belum jalan` | `rtssInstalled` undefined → teks lama; `bands.fps==='critical'` menang |

---

## 6. Copy deck dashboard (dikunci)

| Tempat | Teks |
|---|---|
| Tile FPS | `RTSS belum terpasang` · `RTSS belum jalan` |
| `#infoSrc` normal | `Sumber: LibreHardwareMonitor, {n} sensor` |
| `#infoSrc` basi | `Sumber: LibreHardwareMonitor tidak menjawab · data basi {N} dtk` |
| `#infoSrc` kosong | `Sumber: LibreHardwareMonitor tidak menjawab · data kosong` |
| Status kartu suhu (basi) | `Data basi {N} dtk, {limit}` |
| Status kartu suhu (kosong) | `LHM tidak menjawab, {limit}` |
| `{limit}` | dari `limits{}`: mis. `batas 100°` / `throttle 87°` / `awas 85°` — jangan hardcode |

Tidak ada teks lain yang berubah: `#say`, `#since`, `#conn`, `#connModeLabel`, `#legend`, dialog, menu tema, 20 tema — tetap.

---

## 7. Checklist screenshot (bukti AC1/AC3/AC4)

| # | Adegan | Yang dicek |
|---|---|---|
| 1 | AC1: config LHM dihapus → `Miteru.exe -NoPause` | console: `[3/6]` + `config LHM belum ada - menulis baru ...` + `[OK] config LHM ditulis (7 kunci)`; `[5/6] … [OK] port 8085 siap`; dashboard: suhu CPU/GPU/SSD angka (bukan `--`), `Sumber: … N sensor` |
| 2 | AC2: config 2,6 MB ditambal | console: `config LHM: 2 kunci ditambal ...` + `[OK] config LHM ditambal`; `[OK] config LHM sudah lengkap` di run kedua |
| 3 | AC3: RTSS ada & mati | console: `[OK] RTSS dijalankan`; `fps.rtss_running=true`; tile FPS saat tidak main game = `Menunggu game / aplikasi 3D` (normal) |
| 4 | AC3: RTSS tidak ada | console: `[i] RTSS tidak ditemukan - angka FPS tidak akan muncul.` + baris 2; tile FPS: `--` + `RTSS belum terpasang` (screenshot) |
| 5 | AC3: RTSS terpasang tapi mati | tile FPS: `--` + `RTSS belum jalan` |
| 6 | AC4: LHM dimatikan, detik ke-5 | angka masih tampil tapi `.big` redup (opacity .6), status `Data basi 5 dtk, batas 100°` warna acc, `#info` dibuka → `Sumber: … data basi 5 dtk`; `#temps[data-stale="1"]` |
| 7 | AC4: LHM mati >15 dtk | angka `--`, status `LHM tidak menjawab, batas 100°` (acc), `data-stale` hilang, `Sumber: … data kosong` (saat `#info` dibuka), `#cores` `—`, `#ram` placeholder `RAM --` (§4.7) |
| 8 | AC4: LHM balik normal | `data-stale` hilang, angka penuh, `Sumber: … N sensor` |
| 9 | Console langkah 5 UAC ditolak saat restart | `[!] LHM tidak bisa dijalankan ulang (UAC ditolak) - suhu tidak akan muncul.` + baris 2, alur lanjut ke `[6/6]` |
| 10 | Grafik saat LHM mati | polyline CPU/GPU/SSD terputus (null dari `/api/history`), `#legend` `--`, tanpa elemen baru |
| 11 | Regresi | 20 tema + `#bgk` + lipat 5 h2 + menu 1/2 + Matikan + `@font-face` 5 + `rnd(` 0 + console error 0 |

---

## 8. Aksesibilitas

1. Tanda basi tidak hanya warna: teks `Data basi N dtk` + `data-stale` (atribut) + opacity. Warna `var(--acc)` hanya penguat.
2. Kontras: `--acc` di panel lolos di 15 tema; 5 tema gagal = D15 (sudah dicatat, bukan baru). `--warm` **ditolak** untuk teks ini (1.95–2.15:1 di panel terang).
3. Angka redup `.6`: yandere 6.17:1, normal 6.42:1, simple 4.63:1 — teks besar 40px (ambang 3:1) aman; neo 3.33:1 (D15).
4. Teks status kartu tidak diredupkan → tetap ≥4.5:1 saat basi.
5. Tidak ada animasi/blink untuk tanda basi (data bisa basi lama; kedip = gangguan). `prefers-reduced-motion` tidak terpengaruh.
6. Console: `[i]` Cyan (11.27:1 Campbell / 16.75:1 legacy), ASCII, ≤78 kolom.
7. `#infoCard` tetap default terlipat (tidak diubah) — tanda basi utama ada di `#temps` yang selalu tampil.

---

## 9. Di luar spec ini

Tidak diubah: `config.json`, `run-monitor.bat`, `Miteru.exe` (launcher, `miteru\Miteru.cs`), `lhm.zip`, `fonts/`, `logo/`, 20 tema + `#bgk`, lipat 5 h2, menu 1/2, Matikan, `@font-face` 5, `adapt()` field lama, `/api/live` & `/api/health` bentuk lama.
Tidak dibuat: elemen HTML baru, ikon baru, toast/banner baru, teks di `#say`, perubahan `#connCard`.

---

## 10. Risiko & catatan

1. ~~S5 butuh OK~~ **DISETUJUI** (Hime + Kai; architecture §5.2/§5.4) — tanda basi di baris status `#temps` + `#infoSrc` 3 keadaan; `#power` ikut `data-stale`.
2. **`--b-warn` tidak ada** di CSS dashboard (plan D9 menulis `--b-warn`/`--acc`). Spec pakai `var(--acc)`; `--warm` gagal kontras di tema terang (diukur).
3. **`#power` ikut `data-stale`** (keputusan arsitek, bukan opsional) — Daya/Clock/Tegangan/VRAM juga data LHM.
4. **`rtss_installed` tidak ada (server lama)** → tile FPS pakai teks lama, jangan `undefined` tampil.
5. **`lhm_age_s` null saat belum pernah sukses** → varian `data kosong`, bukan `basi 99999 dtk` (plan #29).
6. **Teks teknis FPS tanpa varian yandere** (S8) — di tema yandere teks `RTSS belum terpasang` menggantikan kalimat manis; disengaja, pesan diagnostik.
7. **Angka FPS nyata butuh game jalan** — QA mungkin cuma bisa bukti `rtss_running:true` + teks; catat di Q5.
