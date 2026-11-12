# Instal Agen AI Akrilik di Komputer Windows

Berlaku untuk laptop ini maupun komputer lain (Windows 10/11).

## Isi agen
- **Agen Desain** (siap pakai): memantau folder `ORDER_MASUK`, memproses gambar ganci (HD, hapus background, review Claude, garis potong), lalu membuat file CorelDRAW.

## Cara instal
1. Salin file `MarketplaceAgent_installer.zip` ke komputer tujuan, ekstrak ke folder tetap, misalnya `C:\AgenAkrilik`.
2. Klik dua kali **`install.bat`**. Installer akan:
   - memasang Python 3.12 bila belum ada (lewat winget),
   - memasang semua pustaka dan mengunduh model (±2 GB, butuh internet),
   - membuat shortcut di folder instalasi dan menawarkan jalan otomatis saat login.
3. Selesai. Buka folder instalasi dan pakai menu bernomor (`1. Nyalakan Agen Desain`, dst.).

## Pemakaian
- Taruh satu folder per order (isi: semua gambar pembeli) ke **`ORDER_MASUK`** (menu `2. Taruh Order di Sini`).
- Dalam ±1 menit agen memproses; folder pindah ke `HASIL_ORDER\<order>`.
- Buka `orders\done\<order>\_output\report.txt` → cek item bertanda **PERLU CEK DESAINER**.
- File produksi: `<order>_lembar1.cdr` (layer CETAK / POTONG / INFO).

## Syarat
- RAM minimal 16 GB (proses foto orang memakai sampai ±9 GB sesaat). Laptop ini 28 GB.
- Ruang disk ±5 GB (model AI + PyTorch).
- CorelDRAW (versi dengan dukungan otomasi; teruji v26/2025) agar file `.cdr` dibuat. Tanpa CorelDRAW tetap dihasilkan SVG cetak/potong.

## Update
Ekstrak versi baru di atas folder lama, lalu jalankan `install.bat` lagi (`.env`, `ORDER_MASUK`, dan `HASIL_ORDER` tidak disentuh).
