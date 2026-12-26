# PLAN-YANDERE — Adopsi UI referensi "yandere" ke dashboard

Repo: `C:\Users\sevar\laptop-monitor` (bukan repo git)
SSOT: `docs/brief-ui-yandere.md` · Referensi (read-only): `C:\Ouput Shiro\Monitoring\Design\monitoring-yandere (10).html` (339 baris, 172 KB)
Fase 2: `docs/architecture-yandere.md` + `docs/ui-spec-yandere.md` · Fase 4: `docs/bug-report-yandere.md`
Dokumen ini tidak menambah requirement; kalau beda dengan brief, brief menang. **Ganti tampilan, bukan ganti fungsi.**

---

## 1. Ringkasan + flow

`dashboard.html` lama (3283 baris, tema terang) **diganti total** dengan markup + CSS + JS ornamen referensi (tema yandere gelap, font tangan, darah/bisikan/EKG/ombak). Loop data palsu referensi (`rnd`, `Math.random`, `setInterval` baris 205-208) dibuang, diganti data server lewat adapter `adapt(snap)` → `render(data)` + `hist` dari `/api/history`. Semua fungsi lama (SSE+polling+reconnect, riwayat 60 menit + gap jujur, kontrol 4 tombol, USB connect, fullscreen, tema, nav) menempel di elemen referensi tanpa menambah elemen visual baru.

```
init: isi data kosong → theme(localStorage.tema||'yandere') → adapt(snap) → render → loadHist → gambar chart
tiap sampel: SSE /api/stream (fallback polling /api/live, abort 1500ms, backoff 400→2000ms)
             → snap → adapt → render(data) → status kartu Koneksi
putus: state terputus → kartu Koneksi "Terputus" → reconnect → live → pullHist penuh (gap diputus di chart)
klik kartu Koneksi → POST /api/usb/connect → ok? location='http://127.0.0.1:8765/' : #dlg(error verbatim)
klik h2 (5 section) → aria-expanded → body [hidden] → localStorage lm-open-<id>
```

---

## 2. Kondisi repo (udah ada / belum ada)

| Item | Status |
|---|---|
| `dashboard.html` lama | ADA 3283 baris — sidebar drawer, lonceng, `#connPill` header, `#btnFull`, `#btnUsb`, panel lipat `.foldbtn`, tombol Rapat, SSE+reconnect, chart+tooltip, tema? **tidak ada tema** |
| `server.py` | ADA 1882 baris — `/api/live`, `/api/history` (`cpu,gp,ss,t,rm,ld,pw,...`), `/api/stream` (SSE), `/api/links` (`{links,current}`), `/api/usb/connect`, `/api/usb/status`, `/api/restart`, `/api/shutdown`, `/api/health` (berisi `config.bands`) — **tidak perlu diubah** |
| Field `/api/live` untuk mapping | ADA semua: `cpu.{temp,temp_max_core,load,power,clock,voltage,name,cores[].temp,band,band_limits}`, `gpu.{temp,load,power,temp_mem,band}`, `storage.{temp,band,life,free_gb,read,write,data_read_tb,data_written_tb}`, `fps.{fps,band}`, `memory.{used_gb,total_gb,dimms[].{name,temp,capacity_gb,speed_mts,mem_type,slot,band}}`, `system.{top[].{name,cpu,mem},disk_free_gb}`, `alerts[]`, `host`, `ts`, `time` |
| `config.json` | `bands` (cpu/gpu/nvme/ram/cpu_load/battery), `top_processes:5`, `stream_heartbeat_seconds:15` — jangan diubah |
| Referensi | ADA: tema via `<html data-theme>`, `localStorage.tema`, font Google (`<link>` baris 9) — **belum di-embed**; 2 gambar base64 (`#av`, maskot hero) |
| `docs/plan-ui.md` / `architecture-ui.md` / `ui-spec-ui.md` | ADA (sprint sebelumnya, sudah landing di dashboard lama) — **jangan diedit**; `bug-report-ui.md` belum ada (QA fase 4 sprint lalu belum tutup) |

---

## 3. Keputusan terkunci (FINAL fase 1)

| ID | Keputusan |
|---|---|
| D1 | **Satu file** `dashboard.html` = markup (referensi baris 108-153) + CSS (baris 10-107 + aturan dinamis splat/drip/leleh) + JS ornamen referensi + logika aplikasi. Ornamen disalin **verbatim**; yang dibuang hanya data dummy (`rnd`, `data`, `hist` init, `setInterval` dummy). |
| D2 | **Font di-embed**: `@font-face` base64 woff2 subset latin — **hanya 2**: Gochi Hand 400 + Reenie Beanie 400 (referensi `<link>` baris 9 tidak pernah memuat Roboto; `C:\Windows\Fonts` tidak ada Roboto → body referensi render pakai `system-ui`/Segoe UI). `--font: Roboto, system-ui, sans-serif` tetap apa adanya (jatuh ke system-ui = sama dengan referensi). `<link>` Google Fonts dihapus. **Revisi r1 (OK Haru, verified Hime): D2 lama "Roboto 400+700" dibatalkan — glyph beda dari referensi.** |
| D3 | **Mapping** = tabel brief §2. `adapt(snap)` menghasilkan `{w,load,core,gload,gw,vram,cpu,gpu,ssd,fps,ram[],mem[],cores[],power{},procs[]}`; `hist` = `{cpu,gpu,ssd}` dari `/api/history` **`{history:[…]}`** field `cpu/gp/ss` (60 titik terakhir, urut `t`). Nilai `null` → `--` (jangan `NaN`/`undefined`). **Revisi r1 (verified Hime): `memory.dimms[]` = `{name,temp,max,slot}` (temp saja); metadata slot (`capacity_gb`, `speed_mts`, `mem_type`, `band`) ada di `memory.slots[]` — `ram[]` = `dimms[].temp` atau `slots[].temp`, label kartu dari `slots[]`.** |
| D4 | **Ambang dari `config.json`**, bukan angka baru: pakai `snap.cpu.band`/`gpu.band`/`storage.band`/`memory.slots[].band` (bukan `dimms[].band` — revisi r1) + `band_limits`. Teks `"Terlalu panas, sayang!"` muncul saat band `hot`/`critical` (bukan `v>80`). Bar & warna tetap pakai var referensi. |
| D5 | **Kartu Koneksi** (`section#koneksi` → `.card.row` dijadikan `<button type="button" class="card row" id="connCard">`): span kiri = `#connModeLabel` ("Mode USB" jika `hostname` ∈ {127.0.0.1,localhost,[::1]} atau `current.kind==='wired'`, else "Mode Wi-Fi"), `b#conn` = "Aktif" / "Menyambung…" / "Terputus". Klik = aksi USB (F11). `disabled` hanya di localhost. **r2: tetap dua bagian (`Mode USB` + `Aktif`), BUKAN satu string "Mode USB aktif"** (sudah sesuai `syncConnMode()` Kaze). |
| D6 | **Alamat `/api/links`** → baris teks tambahan di dalam kartu Detail perangkat (`section#info` → `.card.mute` yang sudah ada), format `Wi-Fi · http://<ip>:<port>` / `Kabel · …`, link `current` ditandai `(ini)`. Di-refresh tiap 30 dtk + saat status koneksi berubah. |
| D7 | **Alert suhu**: band `hot` → `#say` kalimat referensi; band `critical` → `#dlg` sekali per kejadian (re-arm setelah turun di bawah `hot`, cek `!dlg.open`). Lonceng + dismiss lama **dihapus** (SUPERSEDED brief §3: notif lewat `#dlg`/teks). |
| D8 | **Panel lipat** = 5 h2 yang ada, tanpa chevron baru: `h2#koneksi`→`.card.row#connCard`, `h2#proses`→`#procs`, `h2#info`→`.card.mute#infoCard`, `h2#hCores` (id baru, h2 CPU per core)→`#cores`, `h2#hPower` (id baru, h2 Beban & daya)→`#power`. h2 dapat `role="button" tabindex="0" aria-expanded aria-controls`, Enter/Space. Body = atribut `hidden`. **4 section inti tidak dilipat**: `#suhu`→`#temps`, memori, RAM, `#grafik`→chart. |
| D9 | **Default lipat** (deviasi sadar dari sprint lama): **terbuka** `#koneksi`, `#hCores`, `#hPower`; **tertutup** `#proses`, `#info`. Alasan: kartu Koneksi = satu-satunya tombol USB + indikator status, tidak boleh tersembunyi. Key `localStorage` lama dipertahankan: `lm-open-secConn`, `lm-open-secCores`, `lm-open-secPower`, `lm-open-secProc`, `lm-open-secDetail`. |
| D10 | **Chart** `svg#chart` (viewBox `0 0 59 100`, rumus `i, (100-v)*1.25`, `vector-effect:non-scaling-stroke`): satu `<polyline>` per segmen kontigu; segmen diputus kalau `t` loncat > **`max(2.5×median 60 titik, 5)` DETIK** (revisi r1: `t` = epoch detik, bukan ms; verified `server.py:1340`), nilai `null` juga memutus. Label gap ditulis di `#legend` ("terputus N dtk"). Segmen <2 titik tidak digambar. |
| D11 | **Tooltip** = `#legend`: default menampilkan nilai terakhir (seperti `render`), saat pointer/touch di chart → nilai titik terdekat (CPU/GPU/SSD + `time`), lepas → balik. Tanpa elemen baru. |
| D12 | **Kontrol**: Segarkan (pull+pullHist), `#pause` (Jeda/Lanjut; `paused` → skip `render`+`pullHist`, SSE/poll tetap hidup tapi hasil dibuang, status Koneksi tetap update), Restart/Matikan lewat `data-ask` → `#dlg` → `#ok` → `POST` token lama (`X-Control-Token`). **Tombol Rapat dihapus** (SUPERSEDED brief §1: referensi hanya 4 tombol). |
| D13 | **Fullscreen** = handler referensi (`#full` + `gagal()`) + listener `fullscreenchange` untuk `aria-label`/`title` (ikon tetap glyph ⛶ referensi; jangan tambah tombol keluar baru — tombol yang sama + Esc). |
| D14 | **Tema** = `theme(t)` referensi verbatim, default `yandere`, simpan `localStorage.tema`, `#mode` glyph ♥/☾, judul h2 dari `data-y`/`data-n`. `theme()` memanggil `render(data)` → `data`/`hist` global wajib sudah ada sebelum `theme()` dipanggil saat init. |
| D15 | **Judul**: `h1` "Dokuganryu" tetap; `h1 small` = `snap.cpu.name` kalau ada, fallback teks referensi "Intel Core i5-13450HX". `#av` + maskot hero disalin base64 **byte-identik**. |
| D16 | **`#since`** tetap hitung sejak halaman dibuka (`Date.now()-start`), bukan uptime server. `visibilitychange` judul tab referensi verbatim. |
| D17 | **Server tidak diubah** (B1 = verifikasi field; B2 hanya kalau ada field kurang, butuh OK). Semua endpoint tetap; tidak ada endpoint baru. |
| D18 | Elemen lama **diganti/dihapus** oleh referensi: sidebar drawer, lonceng, `#connPill` header, `#btnFull`/`#btnUsb` header, `.foldbtn` chevron, tombol Rapat, `#sec*` id lama. Kecuali: key `localStorage` (`lm-open-*`, `tema`) dan endpoint. |
| D19 | Performa: `render()` maksimal 1×/sampel (bukan per rAF); animasi rAF referensi tidak diubah/ditambah; `prefers-reduced-motion` dihormati seperti referensi (CSS `animation:none` + `calm`/`diam` di JS). |

---

## 4. Acceptance criteria (dari brief §5, harus bisa diuji)

| # | Kriteria | Bukti |
|---|---|---|
| AC1 | 390×844: tampilan sama dengan referensi | screenshot berdampingan per section (header, hero, suhu, memori, RAM, core, daya, grafik, koneksi, proses, info, tombol) — 12 pasang. Bandingkan **struktur/tipografi/warna/rasio**, bukan angka (referensi data dummy). Viewport harus 390 **asli** (`Emulation.setDeviceMetricsOverride mobile:false` atau device toolbar DevTools) — `mobile:true` bikin `innerWidth` 426 dan semua clamp meleset |
| AC2 | Tidak ada data palsu | `grep -c "rnd(" dashboard.html` = 0; `Math.random` hanya di baris ornamen (daftar baris); `data`/`hist` diisi dari `adapt()`/`/api/history` |
| AC3 | Chart 60 menit dari `/api/history`; putus → garis putus + label | jumlah `<polyline>` di `#chart` = jumlah segmen; `#legend` berisi "terputus N dtk" saat gap; uji dengan server dimatikan 10 dtk |
| AC4 | SSE jalan; gagal → polling; status kartu Koneksi berubah | Network tab: `EventSource /api/stream`; matikan server → `#conn` "Terputus" ≤2 dtk; nyalakan → "Aktif" ≤2 dtk; `sseFailed` → `/api/live` polling |
| AC5 | Segarkan/Jeda/Restart/Matikan jalan; dialog untuk 2 terakhir | klik tiap tombol; `#dlg` terbuka untuk `data-ask`; `curl` log server menerima POST; `#ok` menjalankan aksi |
| AC6 | Fullscreen masuk/keluar; tema yandere ⇄ normal; tema bertahan reload | `document.fullscreenElement` null→isi→null; `data-theme` flip; reload → `localStorage.tema` sama; judul h2 ikut ganti |
| AC7 | Kartu Koneksi bisa ditekan → `/api/usb/connect`, error jelas | klik di host Wi-Fi → POST; tanpa HP → `#dlg` isi `error` verbatim ("HP belum terdeteksi" / "adb tidak ditemukan"); tidak dobel-klik |
| AC8 | ☰ membuka nav 5 tautan ke section benar | `#nav button` = 5 (Suhu, Grafik, Koneksi, Proses, Info); klik → `scrollY` berubah ke section |
| AC9 | Console error 0; 0 CDN saat runtime | console log kosong; Network tab: 0 request ke domain luar; `grep -E "fonts.googleapis\|fonts.gstatic"` = 0; `@font-face` **= 2** (Gochi Hand + Reenie Beanie, revisi r1) |

Tambahan turunan (ASUMSI, wajib): fold 5 h2 jalan + persist (`lm-open-*`) dan 4 section inti tidak punya `aria-expanded`; tooltip lewat `#legend`; `prefers-reduced-motion` mematikan loop berat.

---

## 5. Edge cases

**Data & mapping (1–14)**
1. Field `null` (`fps` tanpa game, `gpu.power` saat idle, `cpu.clock`/`voltage`, `temp_mem`) → `--`; `toFixed`/`Math.round` wajib di-guard (null → `--`, bukan `NaN`).
2. `fps` 0 = angka valid → tampil `0 FPS`; hanya `null` → `--`.
3. `memory.dimms`/`memory.slots` 0/1/2 slot → render 0/1/2 kartu tanpa error; >2 → ambil 2 pertama. Temp dari `dimms[].temp` (fallback `slots[].temp`); label kartu dari `slots[]`: `mem_type` (DDR5), `capacity_gb` (fallback `capacity_lhm_gb`); `band` dari `slots[].band`.
4. `used_gb`/`total_gb` null → 0; persen `use` di-clamp 0..100; `#memTot` = `used_gb / total_gb` nyata (bukan `use*.26 / 26`).
5. `cores[]` bukan 10 (mis. 12) → label `P1..P6`, lalu `E1..En`; jumlah batang = panjang array (referensi 10, jangan hardcode 10).
6. Suhu >100 atau <0 → lebar bar di-clamp 0..100%.
7. `storage` field detail kartu SSD: `life` (%), `free_gb`, `read`/`write` atau `data_read_tb`/`data_written_tb` — kalau salah satu null, hilangkan bagian itu dari kalimat, jangan tulis "null".
8. `system.top` kosong (scan belum jalan) → `#procs` kosong dengan baris "—" (jangan error); `top` > 5 → ikuti `config.top_processes`.
9. `system.disk_free_gb` null → `-- GB`.
10. `alerts[]` tidak dipakai untuk render kartu (band per sensor cukup) — jangan bikin komponen notif baru.
11. `adapt()` idempoten & tidak memutasi `snap`; `render()` boleh memutasi `d.power` (referensi) — kirim objek baru tiap tick.
12. `hist` < 60 titik (server baru start) → gambar yang ada, x tetap tersebar 0..59.
13. `hist` titik `null` → putus segmen (jangan diperlakukan 0).
14. `hist` `t` mundur/duplikat → urutkan, buang duplikat; titik terakhir selalu paling kanan.

**Chart & tooltip (15–20)**
15. Gap: `t` loncat > `max(2.5×median, 5)` **detik** → segmen baru; label di `#legend`; jangan menyambung garis lurus melintasi gap. `t` dalam detik (epoch), jadi jangan bandingkan dengan 5000.
16. Segmen 1 titik → tidak digambar (polyline butuh ≥2), tapi nilainya tetap muncul di legend.
17. `render()` menggambar ulang seluruh `#chart` (grid + polyline) — jangan append (polyline dobel).
18. Tooltip: `pointerdown`/`pointermove` di `#chart` → hitung indeks dari posisi relatif (`getBoundingClientRect`), tampilkan di `#legend`; `pointerup`/`pointerleave`/`pointercancel` → balik ke nilai terakhir. Jangan `preventDefault` yang memblokir scroll halaman.
19. Titik hasil tooltip di luar data (hist kosong) → abaikan.
20. `render()` berikutnya menimpa `#legend` → tooltip otomatis reset tiap tick (aman).

**Koneksi, SSE, kontrol (21–30)**
21. Urutan init: `data`/`hist` kosong → `theme()` (memanggil `render`) → baru fetch; `render` dengan data kosong tidak boleh throw.
22. State machine lama dipakai apa adanya: SSE `/api/stream`, fallback polling, AbortController 1500 ms, backoff 400→2000 ms, retry saat `online`/`visibilitychange`/`pointerdown`, guard in-flight. Jangan dua transport aktif.
23. Status teks: `Aktif` (live), `Menyambung…` (connecting), `Terputus` (down), `Dijeda` hanya di tombol `#pause` (bukan kartu Koneksi).
24. `paused` → skip `render`+`pullHist`; SSE/poll tetap jalan (hasil dibuang); reconnect tidak dilawan; status Koneksi tetap di-update; Lanjut → render + pullHist segera.
25. Restart → server `os._exit` → SSE putus → state terputus → auto-reconnect; halaman tidak error.
26. POST 403 (token salah) → `#dlg` pesan "Sesi kontrol ditolak (token)", tanpa retry.
27. `#dlg` sudah terbuka (alert suhu) saat klik Restart/Matikan → jangan `showModal()` dua kali; `#ok` hanya menjalankan aksi terakhir yang membuka dialog.
28. Matikan: setelah `#ok`, tampilkan state terputus; jangan auto-reload.
29. Segarkan → pull `/api/live` + `/api/history` lalu render; tombol tidak boleh dobel-request (guard in-flight).
30. `#pause` label "Jeda" ↔ "Lanjut" (teks persis referensi).

**USB & links (31–36)**
31. Klik `#connCard` saat Wi-Fi → `POST /api/usb/connect` (token, `AbortController` 8 dtk, flag `usbBusy`, `aria-busy`); `b#conn` = "Menyambung…".
32. `ok:true` → `location.href='http://127.0.0.1:8765/'` (bukan `window.open`).
33. Gagal → `#dlg`: judul "Koneksi USB", isi = `error` verbatim; timeout → "Server tidak menjawab (timeout)"; `#ok` cuma menutup (tidak POST apa pun).
34. Localhost/127.0.0.1 → kartu `disabled`, label "Mode USB" + "Aktif", tidak ada POST.
35. `/api/links` gagal → baris alamat di kartu Detail tidak ditambah (jangan error); `current` null → tidak ada tanda `(ini)`.
36. Klik dobel → guard `usbBusy`; kartu `aria-busy="true"` selama request.

**Tema, fullscreen, nav, fold (37–46)**
37. `theme()` mengganti `h2[data-n]` textContent → atribut `role`/`tabindex`/`aria-expanded`/`aria-controls` dan listener di h2 harus tetap ada (atribut tidak hilang; jangan pakai innerHTML yang menghapus atribut).
38. `theme()` memanggil `render(data)` → `data`/`hist` harus objek valid (lihat #21).
39. `localStorage` diblok → `try/catch`, default `yandere`, tanpa error JS.
40. `#full` ditolak browser → `gagal()` membuka `#dlg`; `#ok` "Oke" tidak menjalankan aksi apa pun; iPhone Safari → jalur `gagal()` (tombol tetap ada, tampilan sama persis).
41. `fullscreenchange` (Esc/gesture) → `aria-label`/`title` balik ("Layar penuh"); tidak ada state ganda.
42. `#menu` toggle `#nav`; klik di luar menutup; nav diisi sekali (jangan dobel saat re-render); `scrollTo` offset -90 seperti referensi.
43. Fold: klik h2 / Enter / Space → toggle; `aria-expanded` sinkron dengan `hidden`; `localStorage` gagal → fallback memori.
44. Fold `#koneksi` tertutup oleh user → kartu USB hilang; boleh (pilihan user), tapi default terbuka (D9) dan tidak ada error.
45. Fold tidak boleh menyentuh `.pool` canvas (di kartu grafik, tidak foldable) / `#chart` — tidak ada rAF yang error.
46. `#say` ganti kalimat berkala, `#since` tiap 1 dtk — interval tidak boleh memanggil `render()`; `document.hidden` → judul tab ganti (referensi).

**Offline, performa, regresi (47–52)**
47. `grep` CDN: 0 `fonts.googleapis`/`fonts.gstatic`/`https://` eksternal; hanya namespace `http://www.w3.org/2000/svg` dan URL `127.0.0.1:8765`.
48. Font embed gagal unduh → BLOCKER dilaporkan, jangan fallback ke CDN.
49. `prefers-reduced-motion: reduce` → CSS animation mati + loop `calm`/`diam` berhenti (whisper, tetes, ombak, kolam, ekg) — tidak ada error.
50. Ukuran `dashboard.html` wajar (< 400 KB); gambar base64 (`#av`, maskot) byte-identik dengan referensi (hash sama).
51. `config.json`, `logs/`, `preview/`, `*.bat`, `stop.py`, `test_fps.py`, `dashboard.v3-backup.html`, file referensi → tidak berubah.
52. Semua jalan offline, tanpa library baru, tanpa dependensi Python baru, Windows + venv `.venv\Scripts\python.exe`.

---

## 6. Task breakdown (urut + dependensi)

### Backend — `server.py` (kecil)
| # | Isi | Depends |
|---|---|---|
| B1 | Verifikasi field mapping ada & terisi di `/api/live` + `/api/history` (curl, catat yang null di mesin ini: fps tanpa game, gpu.power idle, dll). **Tidak ada perubahan kode.** | — |
| B2 | Hanya jika B1 menemukan field kurang: tambah key baru di snapshot (jangan ubah key lama) + catat di `architecture-yandere.md`, butuh OK bos. | B1 |

### Frontend — `dashboard.html`
| # | Isi | Depends |
|---|---|---|
| F0 | Backup `dashboard.html` → `dashboard.v4-pre-yandere.html` | — |
| F1 | Embed font: unduh woff2 latin **Gochi Hand 400 + Reenie Beanie 400 saja** → base64 `@font-face` (2 blok); hapus `<link>` Google Fonts | — |
| F2 | Salin markup referensi (baris 108-153) verbatim: header, hero, section, dialog, `.btns`; tambah id minimal (D5, D6, D8); `#connCard` jadi `<button>` | — |
| F3 | Salin CSS referensi verbatim + aturan dinamis (splat, drip, leleh); tambah CSS minimal: reset `button#connCard` (tampilan tetap sama), `h2[role=button]` cursor, `#chart` touch-action | F2 |
| F4 | Salin JS ornamen referensi verbatim (whisper, splat/stain, hand, drip, leleh, kolam, ombak, ekg/spill, tetes, pointerdown stain); buang blok data dummy (`rnd`, `data`, `hist` init, `setInterval` dummy) | F2 |
| F5 | Adaptasi `render(data)`: `#memTot` nyata, detail kartu SSD dari `storage.*`, ambang dari `band`, `#ram` dari `dimms[].temp` + label `slots[]`, `fps` null → `--`, clamp bar, label core dinamis | F4 |
| F6 | `adapt(snap)` + `loadHist()`: mapping brief §2, null-safe, urut `t` (detik), ambil `.history` dari `/api/history`, 60 titik; `hist` global. `config.top_processes` **tidak ada** di envelope `/api/live` (isinya `port, poll_seconds, history_minutes, bands, allow_shutdown`) → fallback `5` (r2, verified Hime) | F5 |
| F7 | Koneksi: state machine lama (SSE `/api/stream` + polling `/api/live` + abort 1500 ms + backoff 400→2000 ms + reconnect + pullHist penuh) → tulis status ke `#connModeLabel`/`#conn` (bukan `#connPill`); `/api/links` → baris alamat di kartu Detail | F6 |
| F8 | Chart: polyline per segmen kontigu, gap `max(2.5×median, 5)` detik + null, label gap di `#legend`; tooltip pointer/touch → `#legend` | F6 |
| F9 | Kontrol: Segarkan, `#pause` (Jeda/Lanjut, hormati `paused`), `data-ask` → `#dlg` → `#ok` POST token (`/api/restart`, `/api/shutdown`), `#full` + `fullscreenchange`, `#mode`/`theme()`, `#menu`/`#nav`, `#say`/`#since`/`visibilitychange` | F7 |
| F10 | Fold 5 h2 (D8): `role=button`, `tabindex=0`, `aria-expanded`, `aria-controls`, body `hidden`, `localStorage lm-open-*` (D9), Enter/Space | F2 |
| F11 | USB: `#connCard` klik → POST `/api/usb/connect` (token, abort 8 dtk, `usbBusy`, `aria-busy`), ok → redirect, gagal → `#dlg` error verbatim, disabled di localhost | F7 |
| F12 | Alert suhu: band `hot` → `#say`; `critical` → `#dlg` sekali per kejadian (re-arm di bawah `hot`), cek `!dlg.open` | F5, F9 |
| F13 | Bersih-bersih & verifikasi: 0 CDN, 0 `rnd(`, `prefers-reduced-motion` jalan, console error 0, hash gambar = referensi | F1–F12 |

### QA — `docs/bug-report-yandere.md`
| # | Isi | Depends |
|---|---|---|
| Q1 | Gate grep: `rnd(` = 0; `Math.random` hanya baris ornamen (daftar); `fonts.googleapis\|fonts.gstatic` = 0; `@font-face` = 2; `[hidden]{display:none!important}` ADA (tanpa itu `.card.row`/`.cores`/`.three` tetap tampil walau `hidden`); `data-ask` = 2; id referensi lengkap (`#temps`,`#donut`,`#memPct`,`#memList`,`#memTot`,`#ram`,`#cores`,`#power`,`#chart`,`#legend`,`#conn`,`#procs`,`#info`,`#say`,`#since`,`#ekg`,`#pulse`,`#heart`,`#dlg`,`#dt`,`#dp`,`#ok`,`#pause`,`#full`,`#mode`,`#menu`,`#nav`,`#av`,`#drip`,`#whisper`) | F1–F13 |
| Q2 | Screenshot 390×844 **viewport 390 asli** (`mobile:false`/DevTools device mode, bukan `mobile:true` → 426) berdampingan vs referensi per section (12 pasang, bandingkan struktur/tipografi/warna bukan angka) + cek jumlah elemen (4 kartu suhu, 10 core, 6 power, 2 RAM, 4 baris memori, 5 nav, 5 baris proses). **Catatan**: `documentElement.scrollWidth` 409 di 390 = **paritas referensi** (`#whisper` fixed 160 span, referensi 0 aturan `overflow-x`) — catat sebagai known parity, bukan bug | F2–F8 |
| Q3 | Fungsi: SSE di Network; matikan server → `#conn` "Terputus" ≤2 dtk; nyalakan → "Aktif" ≤2 dtk + chart 60 menit penuh; gap (server mati 10 dtk) → polyline pecah + label; tooltip sentuh → legend berubah; Segarkan/Jeda/Lanjut; Restart via dialog (uji nyata); Matikan (uji request + nyalakan ulang, atau cukup 403/200 tanpa bunuh laptop — catat) | F7–F12 |
| Q4 | UI: tema yandere⇄normal + reload; fullscreen masuk/keluar; USB klik di Wi-Fi → `#dlg` error jelas (tanpa HP: "HP belum terdeteksi"); ☰ + 5 nav; fold 5 h2 + persist + 4 inti tanpa fold; `prefers-reduced-motion` emulasi; Network tab 0 eksternal; console error 0 | F9–F13 |
| Q5 | Daftar jujur yang belum teruji (gabungan §8 + `architecture-yandere.md` §7.9): HP nyata untuk adb reverse + redirect, fullscreen nyata, screenshot berdampingan 12 pasang, gap saat server dimatikan, render font piksel-per-piksel, performa di HP asli (catat FPS/CPU dari DevTools emulasi saja) | — |

---

## 7. Target files

**Boleh diedit:** `dashboard.html`, `server.py` (hanya bila B2 disetujui).
**Dibuat:** `dashboard.v4-pre-yandere.html` (backup F0), `docs/plan-yandere.md` (ini), `docs/architecture-yandere.md`, `docs/ui-spec-yandere.md`, `docs/bug-report-yandere.md`.
**Haram disentuh:** file referensi di `C:\Ouput Shiro\Monitoring\Design\` (read-only), `config.json`, `dashboard.v3-backup.html`, `preview/`, `logs/`, `*.bat`, `stop.py`, `test_fps.py`, `.venv/`, `kabel-adb.ps1`, dokumen sprint lama (`docs/plan.md`, `docs/plan-ui.md`, `docs/architecture*.md`, `docs/ui-spec*.md`, `docs/bug-report.md`, `docs/brief-*.md`).

---

## 8. Risiko & pertanyaan terbuka

1. **Tombol Rapat** ada di dashboard lama tapi tidak ada di referensi; brief §1 hanya menyebut Segarkan/Jeda/Restart/Matikan → gw anggap SUPERSEDED (dihapus). Kalau bos mau dipertahankan, harus dicari tempat di elemen referensi.
2. **Sidebar drawer, lonceng, `#connPill`, chevron lipat** diganti `#nav`, `#dlg`/`#say`, kartu Koneksi, h2 — konfirmasi tidak ada yang mau dipertahankan.
3. **Default lipat** D9: Koneksi **terbuka** (beda dari sprint lama yang menutup Alamat koneksi) karena kartu itu = tombol USB + status. Kalau bos mau tetap tertutup, USB jadi tidak terjangkau saat default.
4. **Alert `critical` lewat `#dlg`** saat user sedang lihat grafik — dialog modal menghentikan interaksi; alternatif hanya `#say` + warna. Gw pilih `#dlg` untuk critical (brief §3 mengizinkan keduanya).
5. **`#since`** = waktu sejak halaman dibuka (perilaku referensi), bukan uptime laptop. Kalau mau uptime, butuh field server baru.
6. **`h1 small`** ambil `snap.cpu.name` (ada di `/api/live`); kalau null → teks referensi. H1 "Dokuganryu" tetap hardcode.
7. **Backup `dashboard.v4-pre-yandere.html`** dibuat sebelum ganti — boleh?
8. **Font — RESOLVED r1** (temuan Haru, verified Hime di referensi baris 9 + `server.py`): embed 2 font saja (Gochi Hand + Reenie Beanie); Roboto tidak pernah dimuat referensi → body jatuh ke Segoe UI, dan itu yang harus direplikasi. `@font-face` = 2 (bukan 4).
9. **Matikan** di QA: menguji nyata = server mati (bukan laptop); aman, tapi QA wajib nyalakan ulang lewat `run-monitor.bat` dan catat langkahnya.

**Revisi r1 (sebelum Fase 3, 3 koreksi fakta dari Haru — sudah dicek ulang Hime di kode, plan sudah dipatch):**
- D2: font 2 saja (Roboto tidak dipakai referensi).
- D3/D4/§5#3: `memory.dimms[]` = `{name,temp,max,slot}`; metadata (`capacity_gb`,`speed_mts`,`mem_type`,`band`) di `memory.slots[]`.
- D10/§5#15/F8: `/api/history` → `{history:[…]}`, `t` = epoch **detik** → ambang gap `max(2.5×median, 5)` detik.
- Tambahan gate QA: `[hidden]{display:none!important}` wajib ada (kalau tidak, `.card.row`/`.cores`/`.three` tetap tampil walau `hidden`).

**Revisi r2 (setelah Fase 2 + build Kaze — semua diverifikasi Hime di kode):**
- D5: label kartu Koneksi **tetap dua bagian** ("Mode USB" + "Aktif"), bukan satu string "Mode USB aktif"; `syncConnMode()` Kaze sudah cocok.
- F6: `config` di envelope `/api/live` cuma `port, poll_seconds, history_minutes, bands, allow_shutdown` → `top_processes` tidak ikut, fallback `5` (sama dengan `config.json`).
- AC1/Q2: screenshot berdampingan wajib di viewport **390 asli** (`mobile:false`/DevTools device mode); `mobile:true` bikin `innerWidth` 426 dan semua clamp meleset. Bandingkan struktur/tipografi/warna, bukan angka.
- Q2: `documentElement.scrollWidth` 409 di 390 = **paritas referensi** (`#whisper` fixed 160 span; referensi 0 aturan `overflow-x` — dicek Hime) → catat known parity, bukan bug.
- Q5: daftar "belum teruji" digabung dengan `architecture-yandere.md` §7.9.

## 9. Ronde 1 QA (`docs/bug-report-yandere.md` → `docs/fix-yandere-round1.md`) — status per Y

| Item | Status | Verifikasi Hime (bukan klaim Haru) |
|---|---|---|
| Y1 Segarkan | DONE | `dashboard.html:178` `#refresh` + handler 198-208: busy guard `data-busy`, `paused` → label "Dijeda — tekan Lanjut" + `return` (0 request), `Promise.all([pull,pullHist,refreshLinks])`, label "Tersegarkan ✓". Jumlah request nyata **belum** gw ukur (daemon browser timeout) → QA ronde 2 |
| Y2 Grafik 60 menit | DONE | `buildHist()` 573-600: 60 bucket 1 menit, avg abaikan null, bucket kosong → `null`, bentuk `hist` tetap 3×60. Ukur Hime di 390: `histT.length 60`, `step 60 dtk`, rentang bucket pertama–terakhir 3540 dtk, 3 polyline, 0 null (server penuh). Ukur Kaze: 6 polyline (1 bucket kosong → segmen putus, bukan disambung) — bukti gap jujur jalan |
| Y3 Nav offset | DONE | baris 196: `rect.top + scrollY - 90` (bukan `offsetTop`) |
| Y4 `sseOk` | DONE (+Y4b cadence) | `onLive(snap, fromSSE)` 486-488: `if (fromSSE) sseOk = true`; `probe()` 513-518 panggil `onLive(live)` tanpa `fromSSE`; `tick()` 558+ `if (netState !== 'live') setConn('connecting')` → nggak kedip. **Y4b (fix Kaze, verified Hime di `schedule()` 554):** `sseOk ? 5000 : (netState === 'live' ? Math.max(1,POLL)*1000 : BACKOFF[...])` — sebelumnya polling sukses reset `tries=0` → `BACKOFF[0]` 400 ms → ~2,5 poll/dtk; sekarang 1/dtk. Ukur Kaze: 3 poll / 3,4 dtk, `sseOk` false, 0 error |
| Y5 Terputus ≤2 dtk | DONE (dengan batas) | `sseStaleCheck()` 537-548: interval 250 ms, `limit = max(1.5×POLL×1000, 1200)` = 1500 ms (POLL=1), probe `/api/live` timeout 1000 ms → **server mati (refused) ≈0,76-1,8 dtk (Kaze 758 ms setelah sampel basi; Haru 1,84 dtk); server hang (probe timeout penuh) worst case 2,5 dtk**. `document.hidden` → watchdog skip (disengaja, ikut dashboard lama). Ukur sendiri di headless **tidak valid** (tab hidden → timer Chrome di-throttle, gw dapat 7,51 dtk) → QA ronde 2 wajib ukur di tab visible |
| Y4c EventSource error asinkron | DONE | `es.onerror = () => { closeES(); onFail(); schedule(0); }` (baris 532). Ukur Haru: dalam 2 dtk cuma **3 percobaan EventSource** (~1/dtk), `sseOk=false`, `netState=live`, `#conn` tetap `Aktif` tanpa kedip, `tries=0` → **tidak ada busy-loop** walau `schedule(0)` dipanggil tiap error (tick tetap lewat `pull()` → `Math.max(1,POLL)*1000`) |
| Y6 Header 55 px | DONE | `onLive` 493-497: regex buang `^\d+(st|nd|rd|th) Gen ` + `(R)/(TM)`. Ukur 390 (`innerWidth` 390, `mobile:false`): `header` **55,3 px**, `h1 small` = "Intel Core i5-13450HX", tinggi 16 px (1 baris), `docSW` 409 (paritas referensi) |

**Catatan untuk QA ronde 2:** (a) ukur Y5 di tab visible — headless hidden bikin timer throttle dan hasilnya kelihatan belum fix; (b) uji dua mode putus: server dimatikan (target ≤2 dtk) dan server hang/probe timeout (batas atas 2,5 dtk — catat sebagai limit, bukan bug kalau 2-2,5 dtk); (c) Y1 hitung request nyata di Network (harus 3: `/api/live`, `/api/history`, `/api/links`) + saat `paused` 0 request; (d) Y5 pulih sendiri setelah server nyala (`Menyambung…` → `Aktif`, `sseOk` true) — belum gw verifikasi ulang.

Dokumen beku (revisi r3). Ronde 1 selesai di `dashboard.html`; @kaze_frontend review diff 6 titik sebelum QA ronde 2, @kuro_qa_bot ulangi Q3 (Y5 visible-tab + Y1 request count) + Q4 regresi, lalu update `docs/bug-report-yandere.md`.
