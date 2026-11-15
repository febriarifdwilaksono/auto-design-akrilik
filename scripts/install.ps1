# Installer Auto design Akrilik (Windows)
# Jalankan: klik dua kali install.bat di folder utama, atau:
#   powershell -ExecutionPolicy Bypass -File scripts\install.ps1
# Aman dijalankan ulang (update).

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root
Write-Host "=== Instal Auto design Akrilik di $Root ===" -ForegroundColor Cyan

# 1. Python 3.11+
function Find-Python {
    $cands = @(
        "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe",
        "C:\Program Files\Python313\python.exe",
        "C:\Program Files\Python312\python.exe",
        "C:\Program Files\Python311\python.exe"
    )
    foreach ($c in $cands) { if (Test-Path $c) { return $c } }
    $py = Get-Command py -ErrorAction SilentlyContinue
    if ($py) {
        $p = & py -3 -c "import sys;print(sys.executable if sys.version_info>=(3,11) else '')" 2>$null
        if ($p) { return $p.Trim() }
    }
    return $null
}
$Python = Find-Python
if (-not $Python) {
    Write-Host "Python 3.11+ belum ada. Memasang Python 3.12 lewat winget..." -ForegroundColor Yellow
    winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
    $Python = Find-Python
    if (-not $Python) { throw "Python gagal dipasang. Pasang manual dari python.org (centang 'Add to PATH'), lalu jalankan ulang." }
}
Write-Host "Python: $Python"

# 2. Virtual environment + pustaka
if (-not (Test-Path "$Root\.venv\Scripts\python.exe")) { & $Python -m venv "$Root\.venv" }
$VPy = "$Root\.venv\Scripts\python.exe"
& $VPy -m pip install --upgrade pip -q
& $VPy -m pip uninstall -y -q onnxruntime 2>$null   # CPU build conflicts with the GPU (DirectML) build
& $VPy -m pip install -r "$Root\requirements.txt" -q
if ($LASTEXITCODE -ne 0) { throw "Gagal memasang pustaka Python." }
Write-Host "Memasang PyTorch (CPU) untuk Real-ESRGAN..."
& $VPy -m pip install -q torch --index-url https://download.pytorch.org/whl/cpu
if ($LASTEXITCODE -ne 0) { Write-Host "PyTorch gagal dipasang: HD memakai EDSR (kualitas lebih rendah)." -ForegroundColor Yellow }

# 3. Model HD (OpenCV super-resolution)
New-Item -ItemType Directory -Force "$Root\models" | Out-Null
$models = @{
    "EDSR_x4.pb"   = "https://raw.githubusercontent.com/Saafke/EDSR_Tensorflow/master/models/EDSR_x4.pb";
    "FSRCNN_x4.pb" = "https://raw.githubusercontent.com/Saafke/FSRCNN_Tensorflow/master/models/FSRCNN_x4.pb";
    "EDSR_x2.pb"   = "https://raw.githubusercontent.com/Saafke/EDSR_Tensorflow/master/models/EDSR_x2.pb";
    "RealESRGAN_x4plus_anime_6B.pth" = "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.2.4/RealESRGAN_x4plus_anime_6B.pth";
    "RealESRGAN_x4plus.pth" = "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth"
}
foreach ($m in $models.Keys) {
    if (-not (Test-Path "$Root\models\$m")) {
        Write-Host "Mengunduh model $m ..."
        Invoke-WebRequest -Uri $models[$m] -OutFile "$Root\models\$m" -UseBasicParsing
    }
}
# Real-ESRGAN untuk VGA: ubah .pth -> .onnx sekali (dijalankan di GPU lewat DirectML)
Write-Host "Menyiapkan Real-ESRGAN untuk VGA (ONNX)..."
& $VPy -c "from app.design.ganci import realesrgan as r; [r.export_onnx(k) for k in ('anime','photo') if not (r.MODELS / r._onnx_name(k)).exists()]"
if ($LASTEXITCODE -ne 0) { Write-Host "Export ONNX gagal: Real-ESRGAN jalan di CPU (lebih lambat)." -ForegroundColor Yellow }
$gpu = & $VPy -c "from app.design.ganci import realesrgan as r; print(r.device('photo'))"
if ($gpu -eq "GPU") { Write-Host "VGA terdeteksi: penjernih gambar memakai VGA (DirectML)." -ForegroundColor Green }
else { Write-Host "VGA DirectX 12 tidak terdeteksi: penjernih gambar memakai CPU (lebih lambat). Update driver VGA." -ForegroundColor Yellow }

# Model hapus background (rembg) diunduh otomatis saat pertama dipakai.
Write-Host "Menyiapkan model hapus background (sekali, ~1,5 GB)..."
& $VPy -c "from rembg import new_session; new_session('isnet-general-use'); new_session('isnet-anime'); new_session('birefnet-general-lite'); new_session('birefnet-portrait'); new_session('u2net_human_seg')"

# 5. Tanpa API key: semua agen berjalan 100% lokal.

# 6. CorelDRAW check (v26/v27/2026; opsional, tanpa Corel tetap menghasilkan SVG)
try {
    $null = [Type]::GetTypeFromProgID("CorelDRAW.Application", $true)
    Write-Host "CorelDRAW terdeteksi." -ForegroundColor Green
} catch {
    Write-Host "CorelDRAW tidak terdeteksi: agen tetap membuat SVG cetak/potong (impor manual)." -ForegroundColor Yellow
}


# 7. Susun folder: DESIGN\GANCI, DESIGN\TUDING; file teknis disembunyikan
$auto = if ($env:AGENT_AUTOSTART) { $env:AGENT_AUTOSTART } elseif ($env:AGENT_QUIET) { "n" } else { Read-Host "Jalankan Agen GANCI dan TUDING otomatis setiap login Windows? (y/n)" }
if ($auto -eq "y") { & "$Root\scripts\rapikan.ps1" -Autostart } else { & "$Root\scripts\rapikan.ps1" }

# 8. Tes singkat
& $VPy -m pytest -q "$Root\tests" 2>$null | Select-Object -Last 1
Write-Host ""
Write-Host "=== Selesai ===" -ForegroundColor Green
Write-Host "Buka menu (ikon 'Auto design Akrilik' di Desktop). Folder kerja:"
Write-Host "  DESIGN\GANCI (ORDER, HASIL)  |  DESIGN\TUDING (ORDER, HASIL, TEMPLATE)"
Write-Host "Baca BACA_DULU.txt untuk penjelasan singkat."
Write-Host "Menu utama: ikon 'Auto design Akrilik' di Desktop." -ForegroundColor Green
Start-Process "$Root\start_menu.bat" -WindowStyle Hidden
