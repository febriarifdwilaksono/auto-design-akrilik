# Buat paket installer untuk komputer lain: dist\MarketplaceAgent_installer.zip
# Tidak ikut: .venv, .env (API key), models (diunduh installer), order & output, cache.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Stage = Join-Path $env:TEMP "Auto design Akrilik"
if (Test-Path $Stage) { Remove-Item $Stage -Recurse -Force }
New-Item -ItemType Directory $Stage | Out-Null

$include = @("app", "tests", "docs", "scripts", "requirements.txt", "install.bat", "start_menu.bat", ".env.example",
             "INSTALL.md", "CLAUDE.md", "AGENTS.md", "BACA_DULU.txt", "README.md")
foreach ($i in $include) { if (Test-Path (Join-Path $Root $i)) { Copy-Item (Join-Path $Root $i) $Stage -Recurse } }
# Design agent only: finance module is not shipped yet
Remove-Item (Join-Path $Stage "app\finance") -Recurse -Force -ErrorAction SilentlyContinue
Get-ChildItem (Join-Path $Stage "tests") -Filter "test_finance_*" | Remove-Item -Force
Get-ChildItem (Join-Path $Stage "scripts") -Filter "keuangan_*" | Remove-Item -Force
# Design agent only: finance module is not shipped yet
Remove-Item (Join-Path $Stage "app\finance") -Recurse -Force -ErrorAction SilentlyContinue
Get-ChildItem (Join-Path $Stage "tests") -Filter "test_finance_*" | Remove-Item -Force
Get-ChildItem (Join-Path $Stage "scripts") -Filter "keuangan_*" | Remove-Item -Force
# Tuding templates only (never orders or results)
New-Item -ItemType Directory -Force (Join-Path $Stage "DESIGN\TUDING") | Out-Null
Copy-Item (Join-Path $Root "DESIGN\TUDING\TEMPLATE") (Join-Path $Stage "DESIGN\TUDING\TEMPLATE") -Recurse
Get-ChildItem (Join-Path $Stage "scripts") -Filter "agen_ganci_*.bat" | Remove-Item -Force
Get-ChildItem $Stage -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force
Remove-Item (Join-Path $Stage "DESIGN\TUDING\TEMPLATE\_cadangan") -Recurse -Force -ErrorAction SilentlyContinue
# Customer / finance exports must never leave this computer.
Get-ChildItem (Join-Path $Stage "docs") -Recurse -Include *.xlsx, *.xls, *.zip -ErrorAction SilentlyContinue | Remove-Item -Force
Get-ChildItem (Join-Path $Stage "DESIGN\TUDING\TEMPLATE") -Filter "Backup_of_*" -ErrorAction SilentlyContinue | Remove-Item -Force

New-Item -ItemType Directory -Force (Join-Path $Root "dist") | Out-Null
$zip = Join-Path $Root "dist\Auto_design_Akrilik.zip"
if (Test-Path $zip) { Remove-Item $zip }
& (Join-Path $Root ".venv\Scripts\python.exe") -c "import shutil,sys; shutil.make_archive(sys.argv[1][:-4], 'zip', sys.argv[2], sys.argv[3])" $zip (Split-Path $Stage) (Split-Path $Stage -Leaf)
Remove-Item $Stage -Recurse -Force
Write-Host "Paket dibuat: $zip ($([math]::Round((Get-Item $zip).Length/1KB)) KB)"
