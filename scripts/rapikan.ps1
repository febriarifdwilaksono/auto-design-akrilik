# Rapikan folder: DESIGN\GANCI, DESIGN\TUDING, KEUANGAN + 1 shortcut menu. File teknis disembunyikan.
# Juga memindahkan folder dari versi lama (ORDER_GANCI, HASIL_TUDING, DATA_KEUANGAN, ...).
# Dipanggil oleh install.ps1; aman dijalankan ulang.
param([switch]$Autostart)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

function Test-Locked($dir) {
    # A running agent keeps <hasil>\.agent.lock open.
    $l = Join-Path $dir ".agent.lock"
    if (-not (Test-Path $l)) { return $false }
    try { $fs = [IO.File]::Open($l, 'Open', 'ReadWrite', 'None'); $fs.Close(); return $false } catch { return $true }
}

function Merge-Dir($from, $to) {
    if (-not (Test-Path $from)) { return }
    New-Item -ItemType Directory -Force $to | Out-Null
    Get-ChildItem $from -Force | Where-Object { $_.Name -ne ".agent.lock" } | ForEach-Object {
        $dest = Join-Path $to $_.Name
        if ($_.PSIsContainer -and (Test-Path $dest)) { Merge-Dir $_.FullName $dest }
        else { Move-Item $_.FullName $dest -Force }
    }
    Remove-Item $from -Recurse -Force -ErrorAction SilentlyContinue
}

# 0. Agen harus mati sebelum folder dipindah
$old = @("HASIL_GANCI", "HASIL_TUDING", "HASIL_ORDER", "orders\done", "DESIGN\GANCI\HASIL", "DESIGN\TUDING\HASIL")
$old += Get-ChildItem "$Root\AGEN_LAIN", "$Root\DESIGN\GANCI\AGEN_LAIN" -Directory -ErrorAction SilentlyContinue |
    ForEach-Object { "$($_.FullName)\HASIL_GANCI", "$($_.FullName)\HASIL" }
foreach ($d in $old) {
    $p = if ([IO.Path]::IsPathRooted($d)) { $d } else { Join-Path $Root $d }
    if (Test-Locked $p) { throw "Ada agen yang masih menyala ($p). Tutup semua jendela agen GANCI/TUDING, lalu jalankan Instal / Perbaiki lagi." }
}

# 1. Folder kerja + migrasi nama lama
$G = "$Root\DESIGN\GANCI"; $T = "$Root\DESIGN\TUDING"; $K = "$Root\KEUANGAN"
Merge-Dir "$Root\orders\inbox" "$G\ORDER"
Merge-Dir "$Root\orders\done" "$G\HASIL"
if (Test-Path "$Root\orders") { Remove-Item "$Root\orders" -Recurse -Force -ErrorAction SilentlyContinue }
Merge-Dir "$Root\ORDER_MASUK" "$G\ORDER"
Merge-Dir "$Root\HASIL_ORDER" "$G\HASIL"
Merge-Dir "$Root\ORDER_GANCI" "$G\ORDER"
Merge-Dir "$Root\HASIL_GANCI" "$G\HASIL"
Merge-Dir "$Root\ORDER_TUDING" "$T\ORDER"
Merge-Dir "$Root\HASIL_TUDING" "$T\HASIL"
Merge-Dir "$Root\TEMPLATE_TUDING" "$T\TEMPLATE"
Merge-Dir "$Root\DATA_KEUANGAN" "$K\DATA"
Merge-Dir "$Root\HASIL_KEUANGAN" "$K\HASIL"
Get-ChildItem "$Root\AGEN_LAIN" -Directory -ErrorAction SilentlyContinue | ForEach-Object {
    $n = "$G\AGEN_LAIN\$($_.Name)"
    Merge-Dir "$($_.FullName)\ORDER_MASUK" "$n\ORDER"
    Merge-Dir "$($_.FullName)\HASIL_ORDER" "$n\HASIL"
    Merge-Dir "$($_.FullName)\ORDER_GANCI" "$n\ORDER"
    Merge-Dir "$($_.FullName)\HASIL_GANCI" "$n\HASIL"
    Get-ChildItem $_.FullName -Filter *.lnk -Force | Remove-Item -Force
    Merge-Dir $_.FullName $n
}
if (Test-Path "$Root\AGEN_LAIN") { Remove-Item "$Root\AGEN_LAIN" -Recurse -Force -ErrorAction SilentlyContinue }
New-Item -ItemType Directory -Force "$G\ORDER", "$G\HASIL", "$T\ORDER", "$T\HASIL", "$T\TEMPLATE", "$K\DATA", "$K\HASIL" | Out-Null

# 2. Buang file versi lama (launcher di folder utama dan modul lama app\design\*.py)
$obsolete = @("start_design_agent.bat", "start_tuding_agent.bat", "start_cek_manual.bat", "start_gabung.bat",
              "start_order_tuding_baru.bat", "start_keuangan.bat", "start_potongan.bat", "start_shopee.bat",
              "start_rekap_bulanan.bat", "tambah_agen.bat", "tambah_agen.ps1", "_rapikan.ps1", "install.ps1", "make_package.ps1")
foreach ($f in $obsolete) { if (Test-Path "$Root\$f") { Remove-Item "$Root\$f" -Force } }
Get-ChildItem $Root -Filter "start_agen_*.bat" -Force | Remove-Item -Force
foreach ($m in @("agent", "batch", "config", "corel", "enhance", "ganci", "layout", "qa", "realesrgan", "review_app",
                 "reviewer", "run_ganci", "tuding", "tuding_agent", "tuding_table", "tuding_text")) {
    if (Test-Path "$Root\app\design\$m.py") { Remove-Item "$Root\app\design\$m.py" -Force }
}
if (Test-Path "$Root\app\design\__pycache__") { Remove-Item "$Root\app\design\__pycache__" -Recurse -Force }

# 3. Launcher agen ganci tambahan
Get-ChildItem "$G\AGEN_LAIN" -Directory -ErrorAction SilentlyContinue | ForEach-Object {
    $n = $_.Name
    @"
@echo off
title Agen GANCI $n
cd /d "%~dp0.."
".venv\Scripts\python.exe" -m app.design.ganci.agent --name $n
pause
"@ | Set-Content "$Root\scripts\agen_ganci_$n.bat" -Encoding ascii
}

# 4. Shortcut: 1 menu di folder utama + Desktop
Get-ChildItem $Root -Filter *.lnk -Force | Where-Object { $_.Name -match '^(Agen Desain Akrilik|Inbox Order Desain|Simulator CS Akrilik|\d\. .+|[GTZ]\d\. .+|A\. .+|BUKA MENU.*)\.lnk$' } | Remove-Item -Force
$ws = New-Object -ComObject WScript.Shell
$s = $ws.CreateShortcut("$Root\BUKA MENU - Auto design Akrilik.lnk")
$s.TargetPath = "$Root\start_menu.bat"; $s.WorkingDirectory = $Root; $s.IconLocation = "shell32.dll,43"; $s.WindowStyle = 7; $s.Save()
$d = $ws.CreateShortcut([IO.Path]::Combine([Environment]::GetFolderPath("Desktop"), "Auto design Akrilik.lnk"))
$d.TargetPath = "$Root\start_menu.bat"; $d.WorkingDirectory = $Root; $d.IconLocation = "shell32.dll,43"; $d.WindowStyle = 7; $d.Save()

# 5. Autostart (agen ganci + tuding): perbarui bila sudah ada, buat bila diminta
$startup = [Environment]::GetFolderPath("Startup")
$g = "$startup\Agen Desain Akrilik.lnk"
$t = "$startup\Agen Tuding Akrilik.lnk"
if ($Autostart -or (Test-Path $g)) {
    $s = $ws.CreateShortcut($g); $s.TargetPath = "$Root\scripts\ganci_agen.bat"; $s.WorkingDirectory = $Root; $s.WindowStyle = 7; $s.Save()
    $s = $ws.CreateShortcut($t); $s.TargetPath = "$Root\scripts\tuding_agen.bat"; $s.WorkingDirectory = $Root; $s.WindowStyle = 7; $s.Save()
}
Get-ChildItem $startup -Filter "Agen Desain *.lnk" | Where-Object { $_.Name -ne "Agen Desain Akrilik.lnk" } | ForEach-Object {
    $n = $_.BaseName.Substring("Agen Desain ".Length)
    $bat = "$Root\scripts\agen_ganci_$n.bat"
    if (Test-Path $bat) { $s = $ws.CreateShortcut($_.FullName); $s.TargetPath = $bat; $s.WorkingDirectory = $Root; $s.Save() }
}

# 6. Sembunyikan yang teknis (tetap berfungsi, hanya tidak tampil)
$hide = @(".venv", ".pytest_cache", ".git", ".claude", "app", "tests", "models", "dist", "samples", "scripts", "docs",
          ".env", ".env.example", ".env.txt", ".gitignore", "CLAUDE.md", "AGENTS.md", "INSTALL.md", "README.md",
          "requirements.txt", "install.bat", "start_menu.bat")
foreach ($h in $hide) {
    $p = Join-Path $Root $h
    if (Test-Path $p) { (Get-Item $p -Force).Attributes = (Get-Item $p -Force).Attributes -bor [IO.FileAttributes]::Hidden }
}
Write-Host "Folder dirapikan: DESIGN\GANCI, DESIGN\TUDING, KEUANGAN."
