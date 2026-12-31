param([switch]$NoPause)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$logs = Join-Path $root 'logs'
New-Item -ItemType Directory -Force -Path $logs | Out-Null
$setupLog = Join-Path $logs 'miteru-setup.log'
$script:serverLog = Join-Path $logs 'miteru-server.log'
$script:serverErr = Join-Path $logs 'miteru-server.err'
$script:serverProc = $null
$script:interactive = $true
try { $null = [Console]::KeyAvailable } catch { $script:interactive = $false }

function Log-Raw([string]$text) {
  try { Add-Content -Path $setupLog -Value ('[' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss') + '] ' + $text) -Encoding ASCII } catch {}
}
function Say([string]$text, [string]$color = 'Gray') {
  Write-Host $text -ForegroundColor $color
  Log-Raw $text
}
function Step-Skip([int]$n, [string]$label, [string]$detail) {
  $pad = $label.PadRight(22)
  Write-Host ("[$n/6] ") -ForegroundColor Cyan -NoNewline
  Write-Host ($pad + ' ') -ForegroundColor Gray -NoNewline
  Write-Host '[OK] ' -ForegroundColor Green -NoNewline
  Write-Host $detail -ForegroundColor Gray
  Log-Raw ("[$n/6] $pad [OK] $detail")
}
function Step-Head([int]$n, [string]$label) {
  Write-Host ("[$n/6] ") -ForegroundColor Cyan -NoNewline
  Write-Host $label -ForegroundColor Gray
  Log-Raw ("[$n/6] $label")
}
function Sub([string]$text, [string]$color = 'Gray') {
  Write-Host ('      ' + $text) -ForegroundColor $color
  Log-Raw ('      ' + $text)
}
function Sub-Ok([string]$detail) {
  Write-Host '      ' -NoNewline
  Write-Host '[OK] ' -ForegroundColor Green -NoNewline
  Write-Host $detail -ForegroundColor Gray
  Log-Raw ('      [OK] ' + $detail)
}
function Sub-Warn([string]$line1, [string]$line2 = '') {
  Write-Host ('      ' + $line1) -ForegroundColor Yellow
  Log-Raw ('      ' + $line1)
  if ($line2) {
    Write-Host ('          ' + $line2) -ForegroundColor Gray
    Log-Raw ('          ' + $line2)
  }
}
function Sub-Info([string]$line1, [string]$line2 = '') {
  Write-Host '      ' -NoNewline
  Write-Host '[i] ' -ForegroundColor Cyan -NoNewline
  Write-Host $line1 -ForegroundColor Gray
  Log-Raw ('      [i] ' + $line1)
  if ($line2) {
    Write-Host ('          ' + $line2) -ForegroundColor Gray
    Log-Raw ('          ' + $line2)
  }
}

$LhmKeys = [ordered]@{
  runWebServerMenuItem = 'true'
  listenerIp = '+'
  listenerPort = '8085'
  authenticationEnabled = 'false'
  startMinMenuItem = 'true'
  minTrayMenuItem = 'true'
  minCloseMenuItem = 'true'
}

$Errors = @{
  E1 = @('Tidak bisa memasang Python (offline?).', 'Sudah coba winget dan unduhan python.org, dua-duanya gagal.', 'Sambungkan internet, lalu jalankan Miteru lagi.')
  E2 = @('Gagal memasang psutil.', 'Perintah: .venv\Scripts\python.exe -m pip install psutil', 'Sambungkan internet, lalu jalankan Miteru lagi. .venv tetap dipakai.')
  E3 = @('Gagal mengunduh LibreHardwareMonitor (offline?).', 'URL: https://github.com/LibreHardwareMonitor/releases (v0.9.6)', 'Tanpa LHM tidak ada angka suhu. Sambungkan internet lalu jalankan lagi.')
  E4 = @('Server tidak menjawab di http://127.0.0.1:8765 setelah 15 dtk.', '15 baris terakhir logs\miteru-server.log dicetak di atas.', 'Jalankan Miteru lagi. Kalau tetap gagal, periksa baris error di log itu.')
  E5 = @('Port 8765 dipakai program lain (bukan Miteru).', 'Tutup program itu, atau ubah "port" di config.json.', 'Lalu jalankan Miteru lagi.')
}
function Fail([string]$code) {
  $e = $Errors[$code]
  Write-Host ('  [X] ' + $e[0]) -ForegroundColor Red
  Write-Host ('      ' + $e[1]) -ForegroundColor Gray
  Write-Host ('      ' + $e[2]) -ForegroundColor White
  Write-Host '      Log: logs\miteru-setup.log' -ForegroundColor Gray
  Log-Raw ('  [X] ' + $e[0])
  Log-Raw ('      ' + $e[1])
  Log-Raw ('      ' + $e[2])
  Log-Raw '      Log: logs\miteru-setup.log'
  if (-not $NoPause) {
    Write-Host ''
    Write-Host '  Tekan Enter untuk menutup jendela ini.' -ForegroundColor Gray
    [void](Read-Host)
  }
  exit 1
}

function Test-Port([int]$port, [int]$timeoutMs = 400) {
  $c = New-Object System.Net.Sockets.TcpClient
  try {
    $ar = $c.BeginConnect('127.0.0.1', $port, $null, $null)
    if ($ar.AsyncWaitHandle.WaitOne($timeoutMs)) { $c.EndConnect($ar); return $true }
    return $false
  } catch { return $false }
  finally { try { $c.Close() } catch {} }
}

function Invoke-Capture([string]$exe, [string[]]$argList) {
  $old = $ErrorActionPreference
  $ErrorActionPreference = 'Continue'
  $out = $null
  $code = -1
  try {
    $out = & $exe @argList 2>$null
    $code = $LASTEXITCODE
  } catch { $code = -1 }
  finally { $ErrorActionPreference = $old }
  return @{ code = $code; out = ((@($out) -join "`n").Trim()) }
}

function Test-PythonPath([string]$p) {
  if (-not $p) { return $false }
  if ($p -notmatch '\.exe$') { return $false }
  if ($p -match '\\WindowsApps\\') { return $false }
  if ($p -match '\\AppData\\Local\\hermes\\') { return $false }
  if (-not (Test-Path -LiteralPath $p)) { return $false }
  return $true
}
function Get-PythonInfo([string]$exe) {
  $r = Invoke-Capture $exe @('-c', "import sys;print('%d.%d.%d' % sys.version_info[:3]);print(sys.version_info >= (3, 10))")
  if ($r.code -ne 0) { return $null }
  $lines = $r.out -split "`n"
  if ($lines.Count -lt 2) { return $null }
  if ($lines[1].Trim() -ne 'True') { return $null }
  return @{ path = $exe; version = $lines[0].Trim() }
}
function Find-Python {
  foreach ($cmd in @('py', 'python', 'python3')) {
    if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) { continue }
    $argList = if ($cmd -eq 'py') { @('-3', '-c', 'import sys;print(sys.executable)') } else { @('-c', 'import sys;print(sys.executable)') }
    $r = Invoke-Capture $cmd $argList
    if ($r.code -ne 0) { continue }
    $exe = ($r.out -split "`n")[-1].Trim()
    if (-not (Test-PythonPath $exe)) { continue }
    $info = Get-PythonInfo $exe
    if ($info) { return $info }
  }
  $globs = @(
    (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python3*\python.exe'),
    'C:\Program Files\Python3*\python.exe',
    (Join-Path $env:LOCALAPPDATA 'Python\pythoncore-3*\python.exe')
  )
  foreach ($g in $globs) {
    foreach ($f in (Get-ChildItem -Path $g -ErrorAction SilentlyContinue | Sort-Object FullName -Descending)) {
      if (-not (Test-PythonPath $f.FullName)) { continue }
      $info = Get-PythonInfo $f.FullName
      if ($info) { return $info }
    }
  }
  return $null
}
function Install-Python {
  $winget = Get-Command winget -ErrorAction SilentlyContinue
  if ($winget) {
    Sub 'tidak ada Python yang cocok - memasang Python 3.13 lewat winget ...'
    try {
      $p = Start-Process -FilePath $winget.Source -ArgumentList 'install', '-e', '--id', 'Python.Python.3.13', '--silent', '--accept-package-agreements', '--accept-source-agreements', '--disable-interactivity' -PassThru -NoNewWindow
      if (-not $p.WaitForExit(300000)) { try { $p.Kill() } catch {} }
    } catch {}
    $info = Find-Python
    if ($info) { return $info }
    Sub 'mengunduh installer python.org ...'
  } else {
    Sub 'winget tidak ada - mengunduh installer python.org ...'
  }
  $url = 'https://www.python.org/ftp/python/3.13.3/python-3.13.3-amd64.exe'
  $dst = Join-Path $env:TEMP 'miteru\python-3.13.3-amd64.exe'
  try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    New-Item -ItemType Directory -Force -Path (Split-Path $dst) | Out-Null
    Invoke-WebRequest -Uri $url -OutFile $dst -UseBasicParsing
  } catch { Fail 'E1' }
  try {
    $p = Start-Process -FilePath $dst -ArgumentList '/quiet', 'InstallAllUsers=0', 'PrependPath=1', 'Include_launcher=1' -PassThru -Wait
    if ($p.ExitCode -ne 0) { Fail 'E1' }
  } catch { Fail 'E1' }
  $info = Find-Python
  if (-not $info) { Fail 'E1' }
  return $info
}
function Step-Python {
  $info = Find-Python
  if ($info) { Step-Skip 1 'Python' $info.version; return $info }
  Step-Head 1 'Python'
  $info = Install-Python
  Sub-Ok $info.version
  return $info
}

function Step-Venv([hashtable]$py) {
  $venvDir = Join-Path $root '.venv'
  $venvPy = Join-Path $venvDir 'Scripts\python.exe'
  if (Test-Path $venvPy) {
    $chk = Invoke-Capture $venvPy @('-c', 'import psutil;print(psutil.__version__)')
    if ($chk.code -eq 0) { Step-Skip 2 'Lingkungan (.venv)' ('psutil ' + $chk.out); return }
    $alive = Invoke-Capture $venvPy @('-c', 'print(1)')
    if ($alive.code -ne 0) { Remove-Item -Recurse -Force $venvDir -ErrorAction SilentlyContinue }
  }
  Step-Head 2 'Lingkungan (.venv)'
  if (-not (Test-Path $venvPy)) {
    Sub 'membuat .venv ...'
    $r = Invoke-Capture $py.path @('-m', 'venv', $venvDir)
    if ($r.code -ne 0 -or -not (Test-Path $venvPy)) { Fail 'E2' }
  }
  Sub 'pip install psutil ...'
  $r = Invoke-Capture $venvPy @('-m', 'pip', 'install', '--disable-pip-version-check', 'psutil')
  if ($r.code -ne 0) { Fail 'E2' }
  $chk = Invoke-Capture $venvPy @('-c', 'import psutil;print(psutil.__version__)')
  if ($chk.code -ne 0) { Fail 'E2' }
  Sub-Ok ('psutil ' + $chk.out)
}

function Expand-Lhm([string]$zip) {
  $tmp = Join-Path $env:TEMP ('miteru\lhm-' + [guid]::NewGuid().ToString('N').Substring(0, 8))
  New-Item -ItemType Directory -Force -Path $tmp | Out-Null
  try {
    Expand-Archive -Path $zip -DestinationPath $tmp -Force
    $found = Get-ChildItem -Path $tmp -Recurse -Filter 'LibreHardwareMonitor.exe' -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $found) { throw 'exe tidak ada di zip' }
    $dest = Join-Path $root 'LibreHardwareMonitor'
    New-Item -ItemType Directory -Force -Path $dest | Out-Null
    Copy-Item -Path (Join-Path $found.Directory.FullName '*') -Destination $dest -Recurse -Force
  } finally {
    Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
  }
}
function Save-XmlAtomic([System.Xml.XmlDocument]$doc, [string]$path) {
  $tmp = $path + '.tmp'
  $settings = New-Object System.Xml.XmlWriterSettings
  $settings.Encoding = New-Object System.Text.UTF8Encoding($true)
  $settings.Indent = $false
  $settings.CloseOutput = $true
  $w = [System.Xml.XmlWriter]::Create($tmp, $settings)
  try { $doc.Save($w) } finally { $w.Dispose() }
  Move-Item -Force -LiteralPath $tmp -Destination $path
}
function Step-LhmConfig {
  $cfgPath = Join-Path $root 'LibreHardwareMonitor\LibreHardwareMonitor.config'
  $bakPath = $cfgPath + '.bak'
  $doc = $null
  $corrupt = $false
  if (Test-Path -LiteralPath $cfgPath) {
    try {
      $doc = New-Object System.Xml.XmlDocument
      $doc.XmlResolver = $null
      $doc.Load($cfgPath)
    } catch { $corrupt = $true }
  } else {
    Sub 'config LHM belum ada - menulis baru ...'
    $doc = [xml]'<?xml version="1.0" encoding="utf-8"?><configuration><appSettings></appSettings></configuration>'
    $app = $doc.SelectSingleNode('/configuration/appSettings')
    foreach ($k in $LhmKeys.Keys) {
      $el = $doc.CreateElement('add')
      $el.SetAttribute('key', $k)
      $el.SetAttribute('value', [string]$LhmKeys[$k])
      [void]$app.AppendChild($el)
    }
    try { Save-XmlAtomic $doc $cfgPath } catch { Sub-Warn '[!] config LHM tidak bisa ditulis - LHM jalan tanpa web server'; return }
    Sub-Ok ("config LHM ditulis ($($LhmKeys.Count) kunci)")
    return
  }
  if ($corrupt) {
    if (-not (Test-Path -LiteralPath $bakPath)) { try { Copy-Item -LiteralPath $cfgPath -Destination $bakPath -Force } catch {} }
    Sub-Warn '[!] config LHM lama tidak bisa dibaca - dibuat baru (backup: .bak)'
    $doc = [xml]'<?xml version="1.0" encoding="utf-8"?><configuration><appSettings></appSettings></configuration>'
    $app = $doc.SelectSingleNode('/configuration/appSettings')
    foreach ($k in $LhmKeys.Keys) {
      $el = $doc.CreateElement('add')
      $el.SetAttribute('key', $k)
      $el.SetAttribute('value', [string]$LhmKeys[$k])
      [void]$app.AppendChild($el)
    }
    try { Save-XmlAtomic $doc $cfgPath } catch { Sub-Warn '[!] config LHM tidak bisa ditulis - LHM jalan tanpa web server'; return }
    Sub-Ok ("config LHM ditulis ($($LhmKeys.Count) kunci)")
    return
  }
  $app = $doc.SelectSingleNode('/configuration/appSettings')
  if (-not $app) {
    if (-not $doc.DocumentElement) { Sub-Warn '[!] config LHM tidak bisa ditulis - LHM jalan tanpa web server'; return }
    $app = $doc.CreateElement('appSettings')
    [void]$doc.DocumentElement.AppendChild($app)
  }
  $changed = 0
  foreach ($k in $LhmKeys.Keys) {
    $target = [string]$LhmKeys[$k]
    $nodes = $app.SelectNodes("add[@key='$k']")
    if (-not $nodes -or $nodes.Count -eq 0) {
      $el = $doc.CreateElement('add')
      $el.SetAttribute('key', $k)
      $el.SetAttribute('value', $target)
      [void]$app.AppendChild($el)
      $changed++
    } else {
      $hit = $false
      foreach ($nd in $nodes) { if ($nd.GetAttribute('value') -ne $target) { $nd.SetAttribute('value', $target); $hit = $true } }
      if ($hit) { $changed++ }
    }
  }
  if ($changed -eq 0) { Sub-Ok 'config LHM sudah lengkap'; return }
  Sub ("config LHM: $changed kunci ditambal ...")
  if (-not (Test-Path -LiteralPath $bakPath)) { try { Copy-Item -LiteralPath $cfgPath -Destination $bakPath -Force } catch {} }
  try { Save-XmlAtomic $doc $cfgPath } catch { Sub-Warn '[!] config LHM tidak bisa ditulis - LHM jalan tanpa web server'; return }
  Sub-Ok 'config LHM ditambal'
}

function Step-Lhm {
  $lhmExe = Join-Path $root 'LibreHardwareMonitor\LibreHardwareMonitor.exe'
  if (Test-Path $lhmExe) {
    Step-Skip 3 'LibreHardwareMonitor' 'sudah ada'
  } else {
    Step-Head 3 'LibreHardwareMonitor'
    $done = $null
    $local = Join-Path $root 'lhm.zip'
    if (Test-Path $local) {
      Sub 'lhm.zip lokal ada - mengekstrak ...'
      try { Expand-Lhm $local; if (Test-Path $lhmExe) { $done = 'diekstrak dari lhm.zip' } } catch {}
    }
    if (-not $done) {
      Sub 'mengunduh 6.6 MB dari GitHub ...'
      $zip = Join-Path $env:TEMP 'miteru\lhm.zip'
      try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        New-Item -ItemType Directory -Force -Path (Split-Path $zip) | Out-Null
        Invoke-WebRequest -Uri 'https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases/download/v0.9.6/LibreHardwareMonitor.zip' -OutFile $zip -UseBasicParsing
        Expand-Lhm $zip
        if (Test-Path $lhmExe) { $done = 'diunduh v0.9.6' }
      } catch {}
    }
    if (-not $done) { Fail 'E3' }
    Sub-Ok $done
  }
  Step-LhmConfig
}

function Step-Firewall {
  $r = Invoke-Capture 'netsh' @('advfirewall', 'firewall', 'show', 'rule', 'name=Laptop Monitor Dashboard')
  if ($r.code -eq 0) { Step-Skip 4 'Aturan firewall' 'sudah ada'; return }
  Step-Head 4 'Aturan firewall'
  Sub 'minta izin admin (UAC) - setujui dialog Windows ...'
  $ok = $false
  try {
    $p = Start-Process -FilePath 'powershell' -Verb RunAs -Wait -PassThru -ArgumentList '-NoProfile', '-Command', 'New-NetFirewallRule -DisplayName ''Laptop Monitor Dashboard'' -Direction Inbound -Protocol TCP -LocalPort 8765 -Action Allow -Profile Any'
    if ($p -and $p.ExitCode -eq 0) { $ok = $true }
  } catch { $ok = $false }
  if ($ok) { Sub-Ok 'ditambahkan' } else { Sub-Warn '[!] Aturan firewall tidak ditambahkan - HP mungkin tidak bisa membuka.' 'Monitoring tetap jalan di laptop.' }
}

function Find-Rtss {
  $cands = @('C:\Tools\MSI Afterbunner\RivaTuner Statistics Server\RTSS.exe')
  $pf86 = [Environment]::GetEnvironmentVariable('ProgramFiles(x86)')
  $pf = $env:ProgramFiles
  if ($pf86) { $cands += (Join-Path $pf86 'MSI Afterburner\RivaTuner Statistics Server\RTSS.exe') }
  if ($pf) {
    $cands += (Join-Path $pf 'MSI Afterburner\RivaTuner Statistics Server\RTSS.exe')
    $cands += (Join-Path $pf 'RivaTuner Statistics Server\RTSS.exe')
  }
  foreach ($c in $cands) { if (Test-Path -LiteralPath $c) { return $c } }
  $roots = @('HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*')
  foreach ($rk in $roots) {
    $items = Get-ItemProperty -Path $rk -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -match 'RivaTuner' }
    foreach ($it in $items) {
      $dirs = @()
      if ($it.InstallLocation) { $dirs += $it.InstallLocation }
      foreach ($s in @($it.DisplayIcon, $it.UninstallString)) {
        if ($s) {
          $s2 = ([string]$s).Trim('"')
          if ($s2 -match '^(.+?\.exe)') { $s2 = $Matches[1] }
          $d = Split-Path -Parent $s2
          if ($d) { $dirs += $d }
        }
      }
      foreach ($d in $dirs) {
        if (-not (Test-Path -LiteralPath $d)) { continue }
        $p = Join-Path $d 'RTSS.exe'
        if (Test-Path -LiteralPath $p) { return $p }
        $hit = Get-ChildItem -LiteralPath $d -Filter 'RTSS.exe' -Recurse -Depth 1 -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($hit) { return $hit.FullName }
      }
    }
  }
  return $null
}
function Step-Rtss {
  if (Get-Process -Name 'RTSS' -ErrorAction SilentlyContinue) { Sub-Ok 'RTSS sudah jalan'; return }
  $rtss = Find-Rtss
  if (-not $rtss) {
    Sub-Info 'RTSS tidak ditemukan - angka FPS tidak akan muncul.' 'Pasang MSI Afterburner + RivaTuner kalau mau FPS.'
    return
  }
  $started = $true
  try { Start-Process -FilePath $rtss -WorkingDirectory (Split-Path $rtss) | Out-Null } catch { $started = $false }
  if ($started) { for ($i = 0; $i -lt 4; $i++) { Start-Sleep -Milliseconds 500; if (Get-Process -Name 'RTSS' -ErrorAction SilentlyContinue) { break } } }
  if (Get-Process -Name 'RTSS' -ErrorAction SilentlyContinue) { Sub-Ok 'RTSS dijalankan' } else { Sub-Warn '[!] RTSS gagal dijalankan - angka FPS tidak akan muncul.' }
}

function Step-LhmStart {
  if (Test-Port 8085) { Step-Skip 5 'LHM' 'sudah jalan (port 8085)'; Step-Rtss; return }
  Step-Head 5 'LHM'
  $lhmExe = Join-Path $root 'LibreHardwareMonitor\LibreHardwareMonitor.exe'
  if (Get-Process -Name 'LibreHardwareMonitor' -ErrorAction SilentlyContinue) {
    Sub 'LHM jalan tapi port 8085 mati - menghentikan LHM dulu (UAC) ...'
    Sub 'minta izin admin (UAC) - setujui dialog Windows ...'
    $killed = $true
    try {
      $p = Start-Process -FilePath 'cmd.exe' -Verb RunAs -ArgumentList '/c', 'taskkill /IM LibreHardwareMonitor.exe /F' -WindowStyle Hidden -Wait -PassThru
      if ($p -and $p.ExitCode -ne 0) { $killed = $false }
    } catch { $killed = $false }
    if (-not $killed) {
      Sub-Warn '[!] LHM tidak jalan ulang (UAC ditolak) - suhu tidak akan muncul.' 'Jalankan Miteru lagi, lalu setujui dialog admin.'
      Step-Rtss
      return
    }
  }
  Sub 'minta izin admin (UAC) - setujui dialog Windows ...'
  Sub 'menjalankan LibreHardwareMonitor.exe ...'
  # LHM manifest = requireAdministrator -> wajib RunAs (UAC sekali), sama seperti run-monitor.bat
  $launched = $true
  try { Start-Process -FilePath $lhmExe -WorkingDirectory (Split-Path $lhmExe) -Verb RunAs | Out-Null } catch { $launched = $false }
  if (-not $launched) {
    Sub-Warn '[!] LHM tidak jalan ulang (UAC ditolak) - suhu tidak akan muncul.' 'Jalankan Miteru lagi, lalu setujui dialog admin.'
    Step-Rtss
    return
  }
  Sub 'menunggu port 8085 (maks 20 dtk) ...'
  $ok = $false
  for ($i = 0; $i -lt 20; $i++) { Start-Sleep -Seconds 1; if (Test-Port 8085) { $ok = $true; break } }
  if ($ok) { Sub-Ok 'port 8085 siap' } else { Sub-Warn '[!] LHM tidak membuka port 8085 - suhu tidak akan muncul.' 'Jalankan Miteru lagi, setujui dialog admin; cek log LHM.' }
  Step-Rtss
}

function Get-Health {
  try {
    $r = Invoke-RestMethod -Uri 'http://127.0.0.1:8765/api/health' -TimeoutSec 2
    if ($r -and $r.ok -eq $true) { return $r }
  } catch {}
  return $null
}
function Step-Server {
  Step-Head 6 'Server'
  $venvPy = Join-Path $root '.venv\Scripts\python.exe'
  $out = Join-Path $logs 'miteru-server.log'
  $err = Join-Path $logs 'miteru-server.err'
  try {
    [System.IO.File]::WriteAllText($out, '')
    [System.IO.File]::WriteAllText($err, '')
  } catch {
    $ts = Get-Date -Format 'yyyyMMdd-HHmmss'
    $out = Join-Path $logs ("miteru-server-$ts.log")
    $err = Join-Path $logs ("miteru-server-$ts.err")
    try { [System.IO.File]::WriteAllText($out, ''); [System.IO.File]::WriteAllText($err, '') } catch {}
  }
  $script:serverLog = $out
  $script:serverErr = $err
  Sub 'menjalankan server.py ...'
  try {
    $script:serverProc = Start-Process -FilePath $venvPy -ArgumentList '-u', 'server.py' -WorkingDirectory $root -NoNewWindow -PassThru -RedirectStandardOutput $out -RedirectStandardError $err
  } catch { Fail 'E4' }
  Sub 'menunggu /api/health (maks 15 dtk) ...'
  $h = $null
  for ($i = 0; $i -lt 15; $i++) {
    Start-Sleep -Seconds 1
    try { $script:serverProc.Refresh(); if ($script:serverProc.HasExited) { break } } catch { break }
    $h = Get-Health
    if ($h) { break }
  }
  if (-not $h) {
    foreach ($f in @($out, $err)) {
      Get-Content -LiteralPath $f -Tail 15 -ErrorAction SilentlyContinue | ForEach-Object { Sub $_ 'Gray' }
    }
    Fail 'E4'
  }
  Sub-Ok 'http://127.0.0.1:8765'
  if ($h.lhm -ne $true) {
    # LHM sehat butuh ~8-10 dtk untuk sampel pertama (QA: lhm:true baru muncul di uptime_s 8)
    # -> tunggu maks 15 dtk selama port 8085 masih LISTENING
    for ($i = 0; $i -lt 15; $i++) {
      if (-not (Test-Port 8085)) { break }
      Start-Sleep -Seconds 1
      $h = Get-Health
      if ($h -and $h.lhm -eq $true) { break }
    }
  }
  # warning hanya kalau LHM memang tidak jalan (8085 mati); kalau 8085 listen tapi sampel belum masuk -> dashboard yang tandai basi
  if ((-not $h -or $h.lhm -ne $true) -and -not (Test-Port 8085)) { Sub-Warn '[!] LHM belum mengirim data' }
}

function Get-Links {
  try { return Invoke-RestMethod -Uri 'http://127.0.0.1:8765/api/links' -TimeoutSec 2 } catch { return $null }
}
function Get-LogHpUrl {
  try {
    $m = Select-String -LiteralPath $script:serverLog -Pattern 'Dari HP\s*:\s*(http://\S+)' -ErrorAction SilentlyContinue | Select-Object -Last 1
    if ($m) { return $m.Matches[0].Groups[1].Value }
  } catch {}
  return $null
}
function Get-HpUrl {
  $r = Get-Links
  if ($r -and $r.links -and @($r.links).Count -gt 0) { return @($r.links)[0].url }
  return (Get-LogHpUrl)
}
function Show-FullMenu {
  $hp = Get-HpUrl
  Say ('=' * 62) 'Cyan'
  Say '  MITERU SIAP' 'White'
  Say ('=' * 62) 'Cyan'
  Write-Host '  Laptop : ' -ForegroundColor Gray -NoNewline
  Write-Host 'http://127.0.0.1:8765' -ForegroundColor White
  Log-Raw '  Laptop : http://127.0.0.1:8765'
  if ($hp) {
    Write-Host '  HP     : ' -ForegroundColor Gray -NoNewline
    Write-Host $hp -ForegroundColor White
    Log-Raw ('  HP     : ' + $hp)
  } else {
    Say '  HP     : (tidak ada jaringan LAN)' 'Gray'
  }
  Say ''
  Write-Host '  [1] ' -ForegroundColor Cyan -NoNewline
  Write-Host 'Buka di Laptop' -ForegroundColor White
  Log-Raw '  [1] Buka di Laptop'
  Write-Host '  [2] ' -ForegroundColor Cyan -NoNewline
  Write-Host 'Buka di Handphone' -ForegroundColor White
  Log-Raw '  [2] Buka di Handphone'
  Say ''
  Say '  Berhenti: tekan Matikan di web, atau Ctrl+C di jendela ini.' 'Gray'
  Write-Host '  Pilih [1/2]: ' -NoNewline
}
function Show-CompactMenu {
  Write-Host '  [1] ' -ForegroundColor Cyan -NoNewline
  Write-Host 'Buka di Laptop' -ForegroundColor White
  Write-Host '  [2] ' -ForegroundColor Cyan -NoNewline
  Write-Host 'Buka di Handphone' -ForegroundColor White
  Write-Host 'Pilih [1/2]: ' -NoNewline
}
function Show-HpList {
  $r = Get-Links
  if ($r -and $r.links -and @($r.links).Count -gt 0) {
    Say '  Alamat untuk HP (harus satu Wi-Fi dengan laptop):' 'Gray'
    foreach ($l in @($r.links)) {
      $kind = if ($l.kind -eq 'wired') { 'Kabel' } else { 'Wi-Fi' }
      $suffix = "  ($kind)"
      if ($r.current -and $r.current.ip -eq $l.ip) { $suffix += ' (ini)' }
      Write-Host '    - ' -ForegroundColor Gray -NoNewline
      Write-Host $l.url -ForegroundColor White -NoNewline
      Write-Host $suffix -ForegroundColor Gray
      Log-Raw ('    - ' + $l.url + $suffix)
    }
    return
  }
  $u = Get-LogHpUrl
  if ($u) {
    Say '  Alamat untuk HP (harus satu Wi-Fi dengan laptop):' 'Gray'
    Write-Host '    - ' -ForegroundColor Gray -NoNewline
    Write-Host $u -ForegroundColor White
    Log-Raw ('    - ' + $u)
    return
  }
  Say '  [!] Tidak ada jaringan LAN (Wi-Fi mati?).' 'Yellow'
}

function Test-ServerAlive {
  if ($script:serverProc) {
    try { $script:serverProc.Refresh(); return (-not $script:serverProc.HasExited) } catch { return $false }
  }
  return [bool](Get-Health)
}
function Read-Choice {
  while ($true) {
    if (-not (Test-ServerAlive)) {
      Say '  Server berhenti. Jendela ini boleh ditutup.' 'Gray'
      return $null
    }
    if ($script:interactive) {
      if ([Console]::KeyAvailable) {
        $k = [Console]::ReadKey($true)
        if ($k.Key -eq 'D1' -or $k.Key -eq 'NumPad1') { Write-Host '1'; Log-Raw '1'; return '1' }
        if ($k.Key -eq 'D2' -or $k.Key -eq 'NumPad2') { Write-Host '2'; Log-Raw '2'; return '2' }
        if ($k.Key -eq 'Enter') { Write-Host ''; return 'enter' }
        return 'other'
      }
      Start-Sleep -Milliseconds 200
    } else {
      $s = Read-Host
      if ($null -eq $s) { return 'eof' }
      return $s.Trim()
    }
  }
}
function Start-Menu([bool]$showFull) {
  $first = $showFull
  while ($true) {
    if ($first) { Show-FullMenu } else { Show-CompactMenu }
    $first = $false
    $c = Read-Choice
    if ($null -eq $c -or $c -eq 'eof') { return }
    switch ($c) {
      '1' {
        Say '  Membuka http://127.0.0.1:8765 di browser...' 'Gray'
        Start-Process 'http://127.0.0.1:8765' | Out-Null
      }
      '2' { Show-HpList }
      default { Say '  Pilihan tidak dikenal. Ketik 1 atau 2.' 'Yellow' }
    }
  }
}

function Set-Shortcut {
  try {
    $desktop = [Environment]::GetFolderPath('Desktop')
    if (-not $desktop) { return }
    foreach ($name in @('1. NYALAKAN Monitor Laptop.lnk', '2. CEK STATUS Monitor Laptop.lnk', '3. KABEL - Buka Monitor di HP.lnk')) {
      $p = Join-Path $desktop $name
      if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force -ErrorAction SilentlyContinue }
    }
    $ws = New-Object -ComObject WScript.Shell
    $sc = $ws.CreateShortcut((Join-Path $desktop 'Miteru.lnk'))
    $sc.TargetPath = Join-Path $root 'Miteru.exe'
    $sc.WorkingDirectory = $root
    $ico = Join-Path $root 'logo\icon.ico'
    if (Test-Path -LiteralPath $ico) { $sc.IconLocation = $ico + ',0' } else { Say '  [!] logo\icon.ico tidak ada - shortcut tanpa ikon.' 'Yellow' }
    $sc.Description = 'Miteru - monitor suhu laptop'
    $sc.WindowStyle = 1
    $sc.Save()
  } catch { Say ('  [!] Shortcut Desktop gagal dibuat: ' + $_.Exception.Message) 'Yellow' }
}

$mutex = $null
$hasMutex = $false
try {
  try { $mutex = New-Object System.Threading.Mutex($false, 'Global\MiteruSetup') }
  catch { $mutex = New-Object System.Threading.Mutex($false, 'Local\MiteruSetup') }
  try { $hasMutex = $mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $hasMutex = $true }
  if (-not $hasMutex) {
    Say '  [!] Miteru sudah jalan di jendela lain. Pakai jendela itu.' 'Yellow'
    if (-not $NoPause) {
      Write-Host ''
      Write-Host '  Tekan Enter untuk menutup jendela ini.' -ForegroundColor Gray
      [void](Read-Host)
    }
    exit 0
  }

  Say ('=' * 62) 'Cyan'
  Say '  MITERU - monitor suhu laptop' 'White'
  Say ('=' * 62) 'Cyan'
  Log-Raw ('--- mulai, root: ' + $root)
  Set-Shortcut

  $skipSteps = $false
  if (Test-Port 8765) {
    $h = Get-Health
    if ($h) {
      Write-Host '  [0/6] ' -ForegroundColor Cyan -NoNewline
      Say 'Server sudah jalan - langsung ke menu' 'Gray'
      $skipSteps = $true
    } else {
      Fail 'E5'
    }
  }

  if (-not $skipSteps) {
    $py = Step-Python
    Step-Venv $py
    Step-Lhm
    Step-Firewall
    Step-LhmStart
    Step-Server
  }

  Start-Menu $true
} finally {
  if ($script:serverProc) {
    try {
      $script:serverProc.Refresh()
      if (-not $script:serverProc.HasExited) { Stop-Process -Id $script:serverProc.Id -Force -ErrorAction SilentlyContinue }
    } catch {}
  }
  if ($hasMutex -and $mutex) { try { $mutex.ReleaseMutex() } catch {} }
  if ($mutex) { try { $mutex.Dispose() } catch {} }
}
