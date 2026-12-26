# BRIEF — Perbaikan 2 bug tema (lipat numpuk + knob bar RAM)

Sumber: laporan bos. Dua bug, dua-duanya di `dashboard.html`, dua-duanya dari skrip tema
(`<script>` ke-3, salinan `tema.js`). Kode app (`<script>` pertama) tidak diubah.

---

## BUG 1 — Lipat section bikin kanvas tema numpuk di atas judul berikutnya

**Gejala (dari bos):** pencet judul "Beban & daya" / "CPU per core" → isinya hilang, tapi
gambar dekorasi tema (`main > canvas`, `position:absolute; z-index:2`, digambar skrip
"CPU PER CORE: isian khas tiap tema") tetap nempel di posisi lamanya → numpuk di atas judul
"Beban & daya" dan kartu di bawahnya.

**Akar** — di loop rAF skrip tema:

```js
let lalu=0;(function f(ts=0){requestAnimationFrame(f);
 const r=inti.getBoundingClientRect(),id=root.dataset.theme,isi=G[id]||G.normal;
 if(!r.width||r.bottom<0||r.top>innerHeight)return;   // <-- di sini
```

Saat `#cores` dilipat (`hidden` → `display:none`), `r.width` = 0 → `return` **tanpa**
membersihkan / menyembunyikan `cv` → frame terakhir tertinggal di layar.

**Perbaikan:** sembunyikan kanvas saat tidak terlihat, tampilkan lagi saat kembali:

```js
if(!r.width||r.bottom<0||r.top>innerHeight){cv.style.display='none';return;}
cv.style.display='block';
```

(Cukup sekali set kalau mau hemat: `if(cv.style.display!=='block')cv.style.display='block'`.)
Jalur normal sudah `g.clearRect(0,0,W,H)` tiap frame, jadi begitu dibuka lagi gambar balik sendiri.

**Cek juga:** tidak ada kanvas lain (`#chart` itu SVG; kanvas tema latar `position:fixed` di body
aman) yang ikut numpuk.

---

## BUG 2 — Animasi knob di bar RAM hilang duluan (semua tema non-yandere)

**Gejala (dari bos):** di bar suhu CPU/GPU/SSD, knob (ikon kecil `::after`) jalan dari kiri sampai
ujung isian baru hilang. Di bar Slot 1 / Slot 2 (`#ram`) knob hilang sebelum sampai ujung isian.
Berlaku di semua tema non-yandere (tema yandere tidak punya knob).

**Akar** — MutationObserver `jam` cuma memproses record pertama:

```js
const jam=new MutationObserver(l=>{const w=l[0].target;w.style.setProperty('--jam',...);atur(w)});
document.querySelectorAll('#temps,#ram,#power,#cores').forEach(e=>jam.observe(e,{childList:true}));
```

Satu kali `render()` mengubah `#temps, #ram, #cores, #power` sekaligus → satu batch record
isinya `["temps","ram","cores","power"]` (terukur) → `l[0].target` selalu `#temps`.
Akibatnya `atur(#ram)` **tidak pernah** jalan → bar RAM tidak punya `--batas` → CSS pakai
fallback `var(--batas,40%)` → knob berhenti di 40% lalu hilang, padahal isian bar 68–72%.

**Perbaikan:** proses semua target, dedupe:

```js
const jam=new MutationObserver(l=>{
  new Set(l.map(r=>r.target)).forEach(w=>{
    w.style.setProperty('--jam', -(now()/1000)+'s');
    atur(w);
  });
});
```

**Tambahan wajib (biar cocok saat diuji headless):** `document.timeline.currentTime` bernilai 0
kalau tab `hidden` (headless/QA) → `p=Math.floor(0/10000)` selalu 0 → `batas[k]` tidak pernah
diperbarui (`isi<s.v-6` false) → `--batas` mandek 0% juga di #temps. Pakai:

```js
const now=()=>document.timeline.currentTime||performance.now();
```

di dua tempat: `p=Math.floor(now()/10000)` (dalam `atur`) dan `--jam` (observer).

---

## Kriteria lulus (AC)

- **AC1** Lipat "CPU per core" → kanvas dekorasi hilang total, tidak ada gambar numpuk di atas
  judul "Beban & daya"; buka lagi → dekorasi balik. Sama untuk lipat/buka bagian lain.
- **AC2** Tema non-yandere (uji: normal, glass, cyber, sakura): bar `#ram` punya
  `--batas` ≈ lebar isiannya (mis. `68%`, `72%`), knob jalan sampai ujung baru hilang.
- **AC3** Bar `#temps` juga benar: `--batas` ≈ lebar isian (mis. `77%`), `--jam` bukan `0s`
  terus-menerus (berubah tiap render).
- **AC4** Tidak ada regresi: tema yandere tetap normal (tanpa knob), 20 tema tetap jalan,
  lipat 5 section tetap jalan, 0 error konsol, 0 request keluar.

## Bukti yang dilaporkan

- Nilai `--batas` & `--jam` (inline style) bar `#temps` dan `#ram` — sebelum/sesudah, di tema
  normal (dan satu tema lain).
- Screenshot: `#cores` dilipat (kanvas hilang), `#cores` dibuka lagi.
- Screenshot bar RAM dengan knob di dekat ujung isian.
- Jumlah error konsol.
