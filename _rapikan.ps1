# Rapikan tampilan folder: menu GANCI (G1..G5), TUDING (T1..T4), lainnya (Z1..Z2); file teknis disembunyikan.
# Dipanggil oleh install.ps1; aman dijalankan ulang.
param([switch]$Autostart)
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

function Move-Contents($from, $to) {
    if (Test-Path $from) {
        New-Item -ItemType Directory -Force $to | Out-Null
        Get-ChildItem $from -Force | Where-Object { $_.Name -ne ".agent.lock" } | ForEach-Object { Move-Item $_.FullName "$to\" -Force }
        Remove-Item $from -Recurse -Force -ErrorAction SilentlyContinue
    }
}

# 1. Folder kerja (ganci dan tuding terpisah) + migrasi nama lama
Move-Contents "$Root\orders\inbox" "$Root\ORDER_GANCI"
Move-Contents "$Root\orders\done" "$Root\HASIL_GANCI"
if (Test-Path "$Root\orders") { Remove-Item "$Root\orders" -Recurse -Force -ErrorAction SilentlyContinue }
Move-Contents "$Root\ORDER_MASUK" "$Root\ORDER_GANCI"
Move-Contents "$Root\HASIL_ORDER" "$Root\HASIL_GANCI"
Get-ChildItem "$Root\AGEN_LAIN" -Directory -ErrorAction SilentlyContinue | ForEach-Object {
    Move-Contents "$($_.FullName)\ORDER_MASUK" "$($_.FullName)\ORDER_GANCI"
    Move-Contents "$($_.FullName)\HASIL_ORDER" "$($_.FullName)\HASIL_GANCI"
}
New-Item -ItemType Directory -Force "$Root\ORDER_GANCI", "$Root\HASIL_GANCI", "$Root\ORDER_TUDING", "$Root\HASIL_TUDING", "$Root\TEMPLATE_TUDING" | Out-Null

# 2. Launcher (disembunyikan; dipanggil lewat menu)
@"
@echo off
title Agen GANCI
cd /d "%~dp0"
echo Agen GANCI berjalan. Taruh folder order ganci ke ORDER_GANCI. Tutup jendela ini untuk berhenti.
".venv\Scripts\python.exe" -m app.design.agent --watch ORDER_GANCI --done HASIL_GANCI
pause
"@ | Set-Content "$Root\start_design_agent.bat" -Encoding ascii
@"
@echo off
title Agen TUDING
cd /d "%~dp0"
echo Agen TUDING berjalan. Taruh file order (.txt) ke ORDER_TUDING. Tutup jendela ini untuk berhenti.
".venv\Scripts\python.exe" -m app.design.tuding_agent --watch ORDER_TUDING --done HASIL_TUDING
pause
"@ | Set-Content "$Root\start_tuding_agent.bat" -Encoding ascii
@"
@echo off
title Gabung Lembar GANCI
cd /d "%~dp0"
echo Menggabungkan semua order ganci yang sudah siap ke lembar akrilik penuh...
".venv\Scripts\python.exe" -m app.design.batch --done HASIL_GANCI
pause
"@ | Set-Content "$Root\start_gabung.bat" -Encoding ascii
@"
@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" -m app.design.tuding_table "%~dp0."
"@ | Set-Content "$Root\start_order_tuding_baru.bat" -Encoding ascii

# 3. Menu
Get-ChildItem $Root -Filter *.lnk | Where-Object { $_.Name -match '^(Agen Desain Akrilik|Inbox Order Desain|Simulator CS Akrilik|\d\. .+|[GTZ]\d\. .+|A\. .+)\.lnk$' } | Remove-Item -Force
$ws = New-Object -ComObject WScript.Shell
function Menu($file, $target, $arguments, $icon) {
    $s = $ws.CreateShortcut("$Root\$file.lnk")
    $s.TargetPath = $target; $s.Arguments = $arguments; $s.WorkingDirectory = $Root; $s.IconLocation = $icon
    $s.Save()
}
Menu "A. BUKA MENU - Auto design Akrilik" "$Root\start_menu.bat" "" "shell32.dll,43"
# Desktop shortcut: one click from anywhere
$d = $ws.CreateShortcut([IO.Path]::Combine([Environment]::GetFolderPath("Desktop"), "Auto design Akrilik.lnk"))
$d.TargetPath = "$Root\start_menu.bat"; $d.WorkingDirectory = $Root; $d.IconLocation = "shell32.dll,43"; $d.WindowStyle = 7; $d.Save()
Menu "G1. GANCI - Nyalakan Agen" "$Root\start_design_agent.bat" "" "shell32.dll,238"
Menu "G2. GANCI - Taruh Order" "explorer.exe" "`"$Root\ORDER_GANCI`"" "shell32.dll,45"
Menu "G3. GANCI - Lihat Hasil" "explorer.exe" "`"$Root\HASIL_GANCI`"" "shell32.dll,4"
Menu "G4. GANCI - Cek Manual" "$Root\start_cek_manual.bat" "" "shell32.dll,22"
Menu "G5. GANCI - Gabung Lembar" "$Root\start_gabung.bat" "" "shell32.dll,146"
Menu "T1. TUDING - Nyalakan Agen" "$Root\start_tuding_agent.bat" "" "shell32.dll,238"
Menu "T2. TUDING - Taruh Order" "explorer.exe" "`"$Root\ORDER_TUDING`"" "shell32.dll,45"
Menu "T3. TUDING - Lihat Hasil" "explorer.exe" "`"$Root\HASIL_TUDING`"" "shell32.dll,4"
Menu "T4. TUDING - Template" "explorer.exe" "`"$Root\TEMPLATE_TUDING`"" "shell32.dll,126"
Menu "T5. TUDING - Buat Order Baru (Excel)" "$Root\start_order_tuding_baru.bat" "" "shell32.dll,70"
Menu "T6. TUDING - Template Copas (teks)" "notepad.exe" "`"$Root\TEMPLATE_TUDING\TEMPLATE_COPAS_TUDING.txt`"" "shell32.dll,1"
Menu "T7. TUDING - Contoh Format Excel" "explorer.exe" "`"$Root\TEMPLATE_TUDING\CONTOH_ORDER_TUDING.xlsx`"" "shell32.dll,1"
Menu "Z1. Tambah Agen Ganci Baru" "$Root\tambah_agen.bat" "" "shell32.dll,264"
Menu "Z2. Instal atau Update" "$Root\install.bat" "" "shell32.dll,162"

# 4. Autostart (kedua agen): perbarui bila sudah ada, buat bila diminta
$startup = [Environment]::GetFolderPath("Startup")
$g = "$startup\Agen Desain Akrilik.lnk"
$t = "$startup\Agen Tuding Akrilik.lnk"
if ($Autostart -or (Test-Path $g)) {
    $s = $ws.CreateShortcut($g); $s.TargetPath = "$Root\start_design_agent.bat"; $s.WorkingDirectory = $Root; $s.WindowStyle = 7; $s.Save()
    $s = $ws.CreateShortcut($t); $s.TargetPath = "$Root\start_tuding_agent.bat"; $s.WorkingDirectory = $Root; $s.WindowStyle = 7; $s.Save()
}

# 5. Sembunyikan yang teknis (tetap berfungsi, hanya tidak tampil)
$hide = @(".venv", ".pytest_cache", "app", "tests", "models", "dist", "samples", ".env", ".env.example", ".env.txt",
          ".gitignore", "CLAUDE.md", "AGENTS.md", "INSTALL.md", "requirements.txt", "make_package.ps1", "install.ps1",
          "install.bat", "tambah_agen.ps1", "tambah_agen.bat", "start_design_agent.bat", "start_tuding_agent.bat",
          "start_cek_manual.bat", "start_gabung.bat", "start_order_tuding_baru.bat", "_rapikan.ps1", "docs", "start_menu.bat", "README.md", "start_keuangan.bat", "start_potongan.bat", "start_shopee.bat")
Get-ChildItem $Root -Filter "start_agen_*.bat" | ForEach-Object { $hide += $_.Name }
foreach ($h in $hide) {
    $p = Join-Path $Root $h
    if (Test-Path $p) { (Get-Item $p -Force).Attributes = (Get-Item $p -Force).Attributes -bor [IO.FileAttributes]::Hidden }
}
Write-Host "Folder dirapikan."
