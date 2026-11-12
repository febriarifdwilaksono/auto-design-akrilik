# Buat agen desain tambahan dengan nama & folder sendiri di AGEN_LAIN\<Nama>.
# Contoh: powershell -ExecutionPolicy Bypass -File tambah_agen.ps1 -Nama TokoB
param([string]$Nama, [switch]$Autostart)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $Nama) { $Nama = Read-Host "Nama agen (mis. TokoA, Desainer2)" }
$Nama = ($Nama -replace '[^A-Za-z0-9_-]', '')
if (-not $Nama) { throw "Nama tidak valid (pakai huruf/angka)." }

$dir = "$Root\AGEN_LAIN\$Nama"
New-Item -ItemType Directory -Force "$dir\ORDER_GANCI", "$dir\HASIL_GANCI" | Out-Null
$bat = "$Root\start_agen_$Nama.bat"
@"
@echo off
title Agen Desain $Nama
cd /d "%~dp0"
".venv\Scripts\python.exe" -m app.design.agent --name $Nama
pause
"@ | Set-Content $bat -Encoding ascii
(Get-Item $bat -Force).Attributes = "Hidden"

$ws = New-Object -ComObject WScript.Shell
$s = $ws.CreateShortcut("$dir\1. Nyalakan Agen $Nama.lnk"); $s.TargetPath = $bat; $s.WorkingDirectory = $Root; $s.IconLocation = "shell32.dll,238"; $s.Save()
if ($Autostart) {
    $s = $ws.CreateShortcut("$([Environment]::GetFolderPath('Startup'))\Agen Desain $Nama.lnk"); $s.TargetPath = $bat; $s.WorkingDirectory = $Root; $s.WindowStyle = 7; $s.Save()
}
Write-Host "Agen '$Nama' dibuat di AGEN_LAIN\$Nama  (menu, ORDER_GANCI, HASIL_GANCI)."
Start-Process explorer.exe "`"$dir`""
