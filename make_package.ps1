# Buat paket installer untuk komputer lain: dist\MarketplaceAgent_installer.zip
# Tidak ikut: .venv, .env (API key), models (diunduh installer), order & output, cache.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Stage = Join-Path $env:TEMP "MarketplaceAgent_pkg"
if (Test-Path $Stage) { Remove-Item $Stage -Recurse -Force }
New-Item -ItemType Directory $Stage | Out-Null

$include = @("app", "tests", "docs", "requirements.txt", "install.ps1", "install.bat",
             "start_design_agent.bat", "start_cek_manual.bat", "start_gabung.bat", "start_tuding_agent.bat", "start_order_tuding_baru.bat", ".env.example", "INSTALL.md", "CLAUDE.md", "tambah_agen.ps1", "tambah_agen.bat", "BACA_DULU.txt", "_rapikan.ps1", "TEMPLATE_TUDING")
foreach ($i in $include) { Copy-Item (Join-Path $Root $i) $Stage -Recurse }
Get-ChildItem $Stage -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force
Remove-Item (Join-Path $Stage "TEMPLATE_TUDING\_cadangan") -Recurse -Force -ErrorAction SilentlyContinue
Get-ChildItem (Join-Path $Stage "TEMPLATE_TUDING") -Filter "Backup_of_*" -ErrorAction SilentlyContinue | Remove-Item -Force

New-Item -ItemType Directory -Force (Join-Path $Root "dist") | Out-Null
$zip = Join-Path $Root "dist\MarketplaceAgent_installer.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path "$Stage\*" -DestinationPath $zip
Remove-Item $Stage -Recurse -Force
Write-Host "Paket dibuat: $zip ($([math]::Round((Get-Item $zip).Length/1KB)) KB)"
