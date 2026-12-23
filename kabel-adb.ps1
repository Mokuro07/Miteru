# ============================================================
#  KABEL - Buka Monitor Suhu di HP lewat USB (ADB reverse)
#
#  Cara kerja:
#    adb reverse tcp:8765 tcp:8765  -> port 8765 di HP diteruskan
#    ke port 8765 di laptop lewat kabel USB.
#    Lalu browser di HP dibuka otomatis ke http://127.0.0.1:8765
#
#  Syarat (sekali saja):
#    HP -> Setelan -> Opsi pengembang -> USB debugging: NYALA
#    Saat HP dicolok, muncul "Allow USB debugging?" -> Allow
# ============================================================

$ErrorActionPreference = 'Continue'
$adb = 'C:\Users\sevar\AppData\Local\Android\Sdk\platform-tools\adb.exe'
$port = 8765

function Say($t) { Write-Host $t }

Say ""
Say "=============================================="
Say "  MONITOR SUHU - Mode Kabel (USB)"
Say "=============================================="
Say ""

if (-not (Test-Path $adb)) {
    Say "[!] adb tidak ditemukan di:"
    Say "    $adb"
    Say "    Pasang Android Platform Tools dulu."
    exit 1
}

# 1) server monitor harus jalan
$up = $false
try {
    $r = Invoke-WebRequest -Uri "http://127.0.0.1:$port/api/health" -TimeoutSec 2 -UseBasicParsing
    if ($r.StatusCode -eq 200) { $up = $true }
} catch { }
if (-not $up) {
    Say "[!] Server monitor BELUM jalan di port $port."
    Say "    Dobel-klik dulu:  1. NYALAKAN Monitor Laptop.bat"
    Say "    Biarkan jendela hitamnya terbuka, lalu jalankan file ini lagi."
    exit 1
}
Say "[1/4] Server monitor hidup  OK"

# 2) cari HP
& $adb start-server | Out-Null
$lines = (& $adb devices) | Select-Object -Skip 1 | Where-Object { $_.Trim() -ne '' }
$serial = $null
$state = $null
foreach ($l in $lines) {
    $p = $l -split "`t"
    if ($p.Count -ge 2) {
        $st = $p[1].Trim()
        if ($st -in @('device', 'unauthorized', 'offline', 'no permissions')) {
            $serial = $p[0].Trim()
            $state = $st
            break
        }
    }
}

if (-not $serial) {
    Say ""
    Say "[2/4] HP belum terdeteksi."
    Say ""
    Say "  Cek 3 hal ini:"
    Say "   1. Kabel USB sudah nyambung ke laptop (coba kabel lain kalau tetap diam)"
    Say "   2. Di HP: Setelan -> Tentang ponsel -> ketuk 'Nomor bentukan' 7x"
    Say "      -> kembali -> Opsi pengembang -> 'USB debugging' NYALA"
    Say "   3. Cabut-colok kabel, lalu di HP muncul 'Allow USB debugging?' -> Allow"
    Say ""
    Say "  Setelah itu jalankan file ini lagi."
    exit 1
}

if ($state -eq 'unauthorized') {
    Say ""
    Say "[2/4] HP terdeteksi, TAPI belum diizinkan."
    Say ""
    Say "  Lihat layar HP: muncul kotak 'Allow USB debugging?' -> tekan Allow."
    Say "  Kalau kotaknya tidak muncul: cabut-colok kabelnya."
    Say "  Lalu jalankan file ini lagi."
    exit 1
}

if ($state -ne 'device') {
    Say ""
    Say "[2/4] HP terdeteksi tapi statusnya '$state' (belum siap)."
    Say "  Cabut-colok kabel, terima dialog di HP, lalu jalankan lagi."
    exit 1
}

Say "[2/4] HP terdeteksi  OK  ($serial)"

# 3) teruskan port laptop -> HP lewat kabel
$rev = & $adb -s $serial reverse tcp:$port tcp:$port 2>&1
if ($LASTEXITCODE -ne 0) {
    Say "[3/4] GAGAL meneruskan port: $rev"
    exit 1
}
Say "[3/4] Port $port diteruskan lewat kabel  OK"

# 4) buka dashboard di browser HP
& $adb -s $serial shell am start -a android.intent.action.VIEW -d "http://127.0.0.1:$port/" | Out-Null
if ($LASTEXITCODE -ne 0) {
    Say "[4/4] Gagal membuka browser otomatis."
    Say "      Buka manual di HP: http://127.0.0.1:$port/"
    exit 1
}
Say "[4/4] Browser HP dibuka ke http://127.0.0.1:$port/  OK"

Say ""
Say "=============================================="
Say "  SELESAI - dashboard sudah terbuka di HP."
Say "  Di dashboard, pill header harusnya:  Kabel*"
Say ""
Say "  Jendela ini boleh ditutup."
Say "  Kalau kabel dicabut, sambungannya ikut putus;"
Say "  jalankan file ini lagi setelah dicolok."
Say "=============================================="
Say ""
