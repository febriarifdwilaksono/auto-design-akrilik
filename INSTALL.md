# Instal Auto design Akrilik di Komputer Windows

Berlaku untuk laptop ini maupun komputer lain (Windows 10/11).

## Isi
- **Agen Design**
  - **Ganci**: memantau `DESIGN\GANCI\ORDER`, memproses gambar (HD, hapus background, garis potong, lubang ring), lalu membuat file CorelDRAW di `DESIGN\GANCI\HASIL`.
  - **Tuding**: memantau `DESIGN\TUDING\ORDER` (Excel/teks), mengisi template di `DESIGN\TUDING\TEMPLATE`, hasil di `DESIGN\TUDING\HASIL`.
- **Agen Keuangan**: rekap laba dari export marketplace; data di `KEUANGAN\DATA`, hasil di `KEUANGAN\HASIL`.

## Cara instal
1. Ekstrak `Auto_design_Akrilik.zip` ke folder tetap, misalnya `D:\Auto design Akrilik`.
2. Klik dua kali **`install.bat`** (menjalankan `scripts\install.ps1`). Installer akan:
   - memasang Python 3.12 bila belum ada (lewat winget),
   - memasang semua pustaka dan mengunduh model (±2 GB, butuh internet),
   - menyusun folder `DESIGN\` dan `KEUANGAN\`, membuat shortcut **BUKA MENU** dan ikon Desktop, dan menawarkan jalan otomatis saat login.
3. Selesai. Pakai menu (ikon **Auto design Akrilik** di Desktop).

## Syarat
- RAM minimal 16 GB (proses foto orang memakai sampai ±9 GB sesaat).
- Ruang disk ±5 GB (model AI + PyTorch).
- CorelDRAW (teruji v26) agar file `.cdr` dibuat. Tanpa CorelDRAW tetap dihasilkan SVG cetak/potong.

## Update
Matikan agen, ekstrak versi baru di atas folder lama, lalu jalankan `install.bat` lagi. Order, hasil, template, dan data keuangan tidak terhapus; folder dari versi lama dipindah otomatis.
