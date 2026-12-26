# BRIEF — Rombak tema: ikuti referensi baru (tema.js + monitoring-yandere.html)

Project: `C:\Ouput Shiro\Monitoring\Project` (dashboard.html, server.py)
Referensi (SUMBER KEBENARAN):
- `C:\Ouput Shiro\Monitoring\Design\monitoring-yandere.html` (546 KB, 3 blok `<script>`)
- `C:\Ouput Shiro\Monitoring\Design\tema.js` (45,5 KB) — isinya sama persis dengan `<script>` ke-3 di HTML referensi

Tujuan: `dashboard.html` di project harus tampil **sama persis** dengan referensi baru,
tanpa kehilangan satu pun fungsi/data nyata yang sudah jalan.

## Apa yang baru di referensi (vs dashboard sekarang)

Struktur HTML, id, gambar base64 (avatar 5.751 B, hero 129.639 B), 9 `<h2>`, dan
`<script>` pertama (render + CSS yandere) **identik** dengan dashboard sekarang.
Bedanya cuma dua blok `<script>` baru:

### 1. Latar karakter 3D — `<script>` ke-2 di referensi (±328 KB)
- Membuat `#bgk` (div fixed, z-index -1) berisi kanvas + gambar karakter, kepala & tangan
  bergerak; teks bisikan (`#whisper span`) ikut animasi `bgk-hanyut`.
- Aturan CSS-nya: `[data-theme=yandere] #bgk{display:block}` dan
  `[data-theme=yandere] #hero img{visibility:hidden}` → hanya tampil di tema yandere.
- Ada blok `@media(prefers-reduced-motion:reduce)` yang mematikan animasi.
- Bawa **verbatim** (termasuk gambar base64 di dalamnya).

### 2. Sistem tema — `<script>` ke-3 (= `tema.js`, 45,5 KB)
- 20 tema: normal, simple, glass, cyber, neo, terminal, synth, brutal, sakura, ocean,
  galaxy, aurora, lava, winter, autumn, forest, storm, desert, pixel, steam.
  `window.TEMA = T` (id → [nama, bg, panel, garis, teks, teks redup, aksen, warna2, warna3, teks di aksen]).
- Menyuntik daftar pilihan tema (`#tema`) ke dalam `#nav`, menyetel CSS variable per tema
  (`:root[data-theme=…]`), dan menggambar dekorasi kartu di kanvas (fungsi `G` per tema).
- Tema yandere tetap di tombol hati kanan atas (`#mode`), pilihan disimpan di
  `localStorage.tema` seperti sekarang.
- Bawa **verbatim**.

## Aturan wajib

1. Referensi = sumber kebenaran. Markup, CSS, JS referensi dipakai apa adanya; jangan
   ganti konsep, jangan tambah efek yang tidak ada di referensi.
2. **Jangan** bawa data dummy referensi (`rnd`, `Math.random` untuk data, loop dummy).
   Data tetap dari `/api/live`, `/api/history`, `/api/stream`, `/api/links`, `/api/usb/*`.
3. Semua fungsi nyata yang sudah ada wajib tetap jalan: SSE + fallback polling, grafik
   60 menit (60 bucket), lipat 5 section, tombol Segarkan/Jeda/Restart/Matikan, kartu
   Koneksi jadi tombol USB, fullscreen, nav 5 tautan, tema yandere/normal + localStorage.
4. Tidak boleh ada CDN / request ke luar (semua self-contained, 2 font ter-embed tetap 2).
5. Tidak ada error konsol.

## Cara kerjakan

1. Salin dua blok skrip baru dari referensi ke `dashboard.html` (urutan sama: render,
   latar 3D, tema).
2. Pastikan `render(data)` milik kita tetap mengisi elemen yang sama (`#temps`, `#ram`,
   `#cores`, `#power`, `#procs`, `#info`, `#legend`, `#chart`, `#conn`, …) — kalau skrip
   tema/latar butuh struktur tertentu (mis. `<i>` di dalam kartu suhu), jangan sampai
   hilang saat render ulang.
3. Uji di 390×844: tema yandere (default) harus sama persis dengan referensi.

## Kriteria lulus (AC)

- AC1 Tema yandere (default) tampil sama persis dengan referensi: `#bgk` tampil,
  `#hero img` tersembunyi, latar 3D bergerak, bisikan beranimasi.
- AC2 Menu ☰ menampilkan `#tema` berisi 20 tema; klik salah satu → `data-theme` berubah,
  warna kartu/latar/teks ikut, `#bgk` hilang di tema non-yandere, dekorasi kanvas tema
  tergambar (tidak kosong).
- AC3 Tombol hati kanan atas tetap menukar yandere ↔ normal, tersimpan di
  `localStorage.tema`.
- AC4 Data nyata: suhu, RAM, core, daya, proses, detail, grafik 60 menit, koneksi — semua
  terisi dari server (bukan angka dummy), tanpa error konsol.
- AC5 Fungsi lama tetap: Segarkan, Jeda, Restart, Matikan (dialog), lipat 5 section,
  kartu Koneksi → USB, fullscreen, nav 5 tautan.
- AC6 Tidak ada request keluar (kecuali 127.0.0.1/192.168.x), `@font-face` tetap 2.

## Bukti yang harus dilaporkan
Screenshot 390×844: tema yandere (atas + bawah), minimal 3 tema lain (normal, cyber, sakura),
menu ☰ terbuka dengan daftar tema. Sebut angka: jumlah tema di `#tema`, `data-theme` setelah
klik, ada/tidak `#bgk`, `localStorage.tema`, jumlah request keluar, error konsol.

## KEPUTUSAN BOS (font — blocker D2 dari plan)

Referensi inject `<link>` Google Fonts (Orbitron 700, Quicksand 500/700). Aturan "tanpa
request keluar" tetap berlaku, jadi font di-embed lokal:
- Sudah disiapkan: `fonts/fonts-embed.css` (3 `@font-face` base64: Orbitron 700,
  Quicksand 500, Quicksand 700) + file `.woff2` aslinya di `fonts/`.
- Di `dashboard.html`: **buang** baris `const f=document.createElement('link')…googleapis…`
  dari tema.js, lalu tempel isi `fonts/fonts-embed.css` di `<style>` head.
- Total `@font-face` jadi 5 (2 font lama + 3 baru). Family name harus persis
  `Orbitron` dan `Quicksand` supaya CSS tema (cyber/terminal/synth) kena.
- AC6 tetap: tidak ada request keluar.
