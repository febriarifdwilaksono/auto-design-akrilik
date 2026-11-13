# Buat paket installer untuk komputer lain: dist\MarketplaceAgent_installer.zip
# Tidak ikut: .venv, .env (API key), models (diunduh installer), order & output, cache.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Stage = Join-Path $env:TEMP "Auto design Akrilik"
if (Test-Path $Stage) { Remove-Item $Stage -Recurse -Force }
New-Item -ItemType Directory $Stage | Out-Null

$include = @("app", "tests", "docs", "requirements.txt", "install.ps1", "install.bat",
             "start_design_agent.bat", "start_cek_manual.bat", "start_gabung.bat", "start_tuding_agent.bat", "start_order_tuding_baru.bat", ".env.example", "INSTALL.md", "CLAUDE.md", "tambah_agen.ps1", "tambah_agen.bat", "BACA_DULU.txt", "_rapikan.ps1", "TEMPLATE_TUDING", "start_menu.bat", "README.md")
foreach ($i in $include) { Copy-Item (Join-Path $Root $i) $Stage -Recurse }
Get-ChildItem $Stage -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force
Remove-Item (Join-Path $Stage "TEMPLATE_TUDING\_cadangan") -Recurse -Force -ErrorAction SilentlyContinue
# Customer / finance exports must never leave this computer.
Get-ChildItem (Join-Path $Stage "docs") -Recurse -Include *.xlsx, *.xls, *.zip -ErrorAction SilentlyContinue | Remove-Item -Force
Get-ChildItem (Join-Path $Stage "TEMPLATE_TUDING") -Filter "Backup_of_*" -ErrorAction SilentlyContinue | Remove-Item -Force

New-Item -ItemType Directory -Force (Join-Path $Root "dist") | Out-Null
$zip = Join-Path $Root "dist\Auto_design_Akrilik.zip"
if (Test-Path $zip) { Remove-Item $zip }
& (Join-Path $Root ".venv\Scripts\python.exe") -c "import shutil,sys; shutil.make_archive(sys.argv[1][:-4], 'zip', sys.argv[2], sys.argv[3])" $zip (Split-Path $Stage) (Split-Path $Stage -Leaf)
Remove-Item $Stage -Recurse -Force
Write-Host "Paket dibuat: $zip ($([math]::Round((Get-Item $zip).Length/1KB)) KB)"
