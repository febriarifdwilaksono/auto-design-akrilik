# Tutorial Instal & Update: Auto design Akrilik

Panduan langkah demi langkah untuk memasang **Agen Design (GANCI + TUDING)** di komputer Windows, termasuk semua alat pendukungnya. Semua berjalan **100% di komputer sendiri**: tanpa API berbayar, dan foto pelanggan tidak dikirim ke internet.

---

## 1. Cek dulu komputernya

| Kebutuhan | Minimal | Disarankan |
|---|---|---|
| Sistem operasi | Windows 10 64-bit | Windows 11 |
| RAM | 16 GB | 24 GB atau lebih |
| Ruang disk kosong | 8 GB | 15 GB |
| VGA | apa saja | VGA dengan **DirectX 12** (AMD Radeon, Intel Arc/Iris Xe, atau NVIDIA): penjernih gambar sekitar 8x lebih cepat |
| Internet | hanya saat instal/update (unduhan sekitar 3 GB) | |
| CorelDRAW | v26 / v27 (Graphics Suite 2025/2026) | supaya file `.cdr` langsung jadi |

> Tanpa CorelDRAW agen tetap jalan: hasilnya file SVG cetak/potong yang bisa diimpor manual.

---

## 2. Siapkan software pendukung (sekali saja)

Lewati yang sudah terpasang.

1. **CorelDRAW Graphics Suite**: pasang dan aktifkan seperti biasa. Buka sekali sampai selesai login/aktivasi, lalu tutup.
   https://www.coreldraw.com/
2. **Driver VGA terbaru** (supaya VGA bisa dipakai AI):
   - AMD Radeon: https://www.amd.com/en/support/download/drivers.html
   - Intel: https://www.intel.com/content/www/us/en/download-center/home.html
   - NVIDIA: https://www.nvidia.com/Download/index.aspx
3. **Python 3.12**: *tidak perlu dipasang manual*; installer memasangnya lewat `winget`. Kalau winget gagal, unduh dari https://www.python.org/downloads/windows/ dan **centang "Add python.exe to PATH"** saat memasang.
4. **Git** (opsional, hanya untuk cara update B): https://git-scm.com/download/win

---

## 3. Unduh program

Repo ini **privat**. Minta pemilik menambahkan akun GitHub Anda sebagai kolaborator dulu (lihat bagian 9).

**Cara A: ZIP (paling mudah)**
1. Login GitHub, lalu buka **https://github.com/febriarifdwilaksono/auto-design-akrilik/releases/latest**
2. Di bagian **Assets**, klik **`Auto_design_Akrilik.zip`**.
3. Klik kanan file ZIP, pilih **Extract All…**, lalu pilih `D:\`. Hasilnya folder `D:\Auto design Akrilik`.
   Jangan jalankan dari dalam ZIP, dan jangan taruh di folder Downloads/Desktop yang sering dibersihkan.

**Cara B: Git (update lebih cepat)**
```bash
git clone https://github.com/febriarifdwilaksono/auto-design-akrilik.git "D:\Auto design Akrilik"
```

---

## 4. Jalankan installer

1. Buka folder `D:\Auto design Akrilik`.
2. Klik dua kali **`install.bat`**.
   - Kalau muncul *"Windows protected your PC"*, klik **More info**, lalu **Run anyway**.
   - Kalau muncul jendela izin winget/Python, klik **Yes**.
3. Tunggu. Pertama kali butuh **15–40 menit**, tergantung internet. Installer akan:
   1. memasang Python 3.12 (kalau belum ada);
   2. membuat lingkungan `.venv` dan memasang pustaka dari `requirements.txt`;
   3. memasang PyTorch (CPU);
   4. mengunduh model AI (daftar lengkap di bagian 5);
   5. menyiapkan Real-ESRGAN untuk VGA (mengubah model ke ONNX) dan mengecek VGA;
   6. mengunduh model hapus background (sekitar 1,5 GB);
   7. mengecek CorelDRAW;
   8. membuat folder `DESIGN\`, shortcut **BUKA MENU**, dan ikon **Auto design Akrilik** di Desktop;
   9. bertanya *"Jalankan Agen GANCI dan TUDING otomatis setiap login Windows? (y/n)"*: ketik **y** lalu Enter (disarankan);
   10. menjalankan tes singkat, lalu membuka menu utama.
4. Pesan yang perlu diperhatikan di jendela installer:
   - `VGA terdeteksi: penjernih gambar memakai VGA (DirectML).` berarti VGA siap dipakai.
   - `CorelDRAW terdeteksi.` berarti file `.cdr` akan dibuat.
   - `... passed` di akhir berarti semua tes lulus.

---

## 5. Alat & model yang dipasang otomatis

Tidak perlu diunduh manual; link ini hanya untuk referensi atau kalau unduhan gagal.

| Alat / model | Fungsi | Sumber |
|---|---|---|
| Python 3.12 | menjalankan agen | https://www.python.org/downloads/windows/ |
| ONNX Runtime DirectML | menjalankan AI di VGA (AMD/Intel/NVIDIA) | https://pypi.org/project/onnxruntime-directml/ |
| PyTorch (CPU) | memuat model Real-ESRGAN & cadangan CPU | https://pytorch.org/get-started/locally/ |
| rembg | hapus background (BiRefNet, ISNet, U2Net) | https://github.com/danielgatis/rembg |
| OpenCV contrib | olah gambar, perapian tepi (guided filter) | https://pypi.org/project/opencv-contrib-python-headless/ |
| onnx, onnxconverter-common | ubah model ke format VGA (ONNX/fp16) | https://pypi.org/project/onnx/ |
| pywin32 | mengendalikan CorelDRAW | https://pypi.org/project/pywin32/ |
| `RealESRGAN_x4plus.pth` | penjernih foto (HD sampai 4K) | https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth |
| `RealESRGAN_x4plus_anime_6B.pth` | penjernih gambar kartun/anime | https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.2.4/RealESRGAN_x4plus_anime_6B.pth |
| `EDSR_x4.pb`, `EDSR_x2.pb` | cadangan HD tanpa PyTorch | https://github.com/Saafke/EDSR_Tensorflow/tree/master/models |
| `FSRCNN_x4.pb` | HD mode cepat | https://github.com/Saafke/FSRCNN_Tensorflow/tree/master/models |
| BiRefNet, ISNet, U2Net-human | model hapus background (ke `%USERPROFILE%\.u2net`) | https://github.com/danielgatis/rembg/releases/tag/v0.0.0 |

Unduh manual (kalau installer gagal mengunduh): simpan file `.pth`/`.pb` ke folder `models\` di dalam folder program, lalu jalankan `install.bat` lagi.

---

## 6. Cara pakai singkat

Buka ikon **Auto design Akrilik** di Desktop.

**GANCI**
1. Buat folder per invoice di `DESIGN\GANCI\ORDER`, dengan subfolder ukuran:
   ```
   DESIGN\GANCI\ORDER\
      INV-3865\
         4x4\   foto1.jpg  foto2.jpg
         6x6\   foto3.jpg
   ```
2. Sekitar 1–2 menit kemudian hasilnya ada di `DESIGN\GANCI\HASIL\INV-3865\_output\` (`.cdr` + proof + `report.txt`).
3. Kalau ada `PERLU_CEK.txt`, cek ganci yang ditandai **CEK** di CorelDRAW atau lewat menu **Cek Manual**.

Gambar blur atau kecil otomatis dijernihkan sampai 4K oleh VGA, lalu dicetak di 300 dpi.

**TUDING**: klik **Buat Order Baru**, isi Excel, lalu simpan di `DESIGN\TUDING\ORDER`. Hasil ada di `DESIGN\TUDING\HASIL`. Detail ada di `BACA_DULU.txt`.

---

## 7. Update ke versi baru

Order, hasil, dan template **tidak** terhapus saat update.

1. **Matikan agen**: tutup jendela "Agen GANCI" dan "Agen TUDING" (atau klik Matikan di menu).
2. Ambil versi baru:
   - **Cara A (ZIP):** klik **Cek Update** di menu (atau buka link Releases di bagian 3), unduh `Auto_design_Akrilik.zip` terbaru, lalu **Extract All** ke folder yang sama (`D:\`). Pilih **Replace** kalau ditanya.
   - **Cara B (Git):** buka Command Prompt di folder program, lalu jalankan:
     ```bash
     git pull
     ```
3. Klik dua kali **`install.bat`** lagi. Langkah ini memasang pustaka/model baru dan melewati yang sudah ada, jadi jauh lebih cepat dari instal pertama.
4. Nyalakan agen lagi dari menu.

---

## 8. Masalah yang sering terjadi

| Gejala | Penyebab & solusi |
|---|---|
| `report.txt` berisi `CorelDRAW GAGAL: Invalid class string` | CorelDRAW tidak terdaftar. Buka CorelDRAW sekali sampai selesai aktivasi, tutup, lalu restart agen. Versi 26 dan 27 didukung. |
| Agen diam, file `.cdr` tidak muncul | Ada CorelDRAW macet di latar belakang. Buka Task Manager, pilih **CorelDRAW**, klik **End task**, lalu nyalakan agen lagi. |
| Installer: `VGA DirectX 12 tidak terdeteksi` | Update driver VGA (bagian 2), lalu jalankan `install.bat` lagi. Agen tetap jalan di CPU, hanya lebih lambat. |
| Installer berhenti saat mengunduh | Internet putus. Jalankan `install.bat` lagi; file yang sudah terunduh tidak diunduh ulang. |
| `Python gagal dipasang` | Pasang Python 3.12 manual (centang "Add to PATH"), lalu jalankan `install.bat` lagi. |
| Proses sangat lambat atau komputer berat | Tutup aplikasi lain. Foto orang dengan latar ramai butuh RAM sampai sekitar 9 GB sesaat. |
| Muncul "Windows protected your PC" | Klik **More info**, lalu **Run anyway**. |

---

## 9. Menambah kolaborator (khusus pemilik repo)

GitHub → repo **auto-design-akrilik** → **Settings → Collaborators → Add people**, lalu masukkan username GitHub orangnya. Orang itu menerima undangan lewat email, lalu bisa mengunduh dari halaman Releases.
