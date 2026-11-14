# Buat agen ganci tambahan dengan nama & folder sendiri di DESIGN\GANCI\AGEN_LAIN\<Nama>.
# Contoh: powershell -ExecutionPolicy Bypass -File scripts\tambah_agen_ganci.ps1 -Nama TokoB
param([string]$Nama, [switch]$Autostart)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
if (-not $Nama) { $Nama = Read-Host "Nama agen (mis. TokoA, Desainer2)" }
$Nama = ($Nama -replace '[^A-Za-z0-9_-]', '')
if (-not $Nama) { throw "Nama tidak valid (pakai huruf/angka)." }

$dir = "$Root\DESIGN\GANCI\AGEN_LAIN\$Nama"
New-Item -ItemType Directory -Force "$dir\ORDER", "$dir\HASIL" | Out-Null
$bat = "$Root\scripts\agen_ganci_$Nama.bat"
@"
@echo off
title Agen GANCI $Nama
cd /d "%~dp0.."
".venv\Scripts\python.exe" -m app.design.ganci.agent --name $Nama
pause
"@ | Set-Content $bat -Encoding ascii

$ws = New-Object -ComObject WScript.Shell
$s = $ws.CreateShortcut("$dir\Nyalakan Agen $Nama.lnk"); $s.TargetPath = $bat; $s.WorkingDirectory = $Root; $s.IconLocation = "shell32.dll,238"; $s.Save()
if ($Autostart) {
    $s = $ws.CreateShortcut("$([Environment]::GetFolderPath('Startup'))\Agen Desain $Nama.lnk"); $s.TargetPath = $bat; $s.WorkingDirectory = $Root; $s.WindowStyle = 7; $s.Save()
}
Write-Host "Agen '$Nama' dibuat di DESIGN\GANCI\AGEN_LAIN\$Nama  (ORDER, HASIL)."
Start-Process explorer.exe "`"$dir`""
