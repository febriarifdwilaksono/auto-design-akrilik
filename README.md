# Auto design Akrilik

Agen lokal untuk usaha akrilik, tanpa API berbayar. Ada dua agen.

**Agen Design** (`app/design`, folder `DESIGN\`):
- **GANCI**: foto jadi HD, background dihapus, garis potong dan lubang otomatis, hasil **1 file CorelDRAW per invoice**.
- **TUDING**: nama otomatis dari template CorelDRAW (RMUV10, RMUV19), label `0004 3mm`, dan semua order jadi 1 file gabungan.

**Agen Keuangan** (`app/finance`, folder `KEUANGAN\`): rekap laba per toko dari export marketplace + master HPP.

Folder kerja:
```
DESIGN\GANCI\   ORDER, HASIL, AGEN_LAIN
DESIGN\TUDING\  ORDER, HASIL, TEMPLATE
KEUANGAN\       DATA, HASIL
```

## Instal (3 langkah)

1. Buka **[Releases → versi terbaru](../../releases/latest)**, lalu download **`Auto_design_Akrilik.zip`** (harus login GitHub sebagai kolaborator).
2. Klik kanan ZIP → **Extract All** ke misalnya `D:\`. Hasilnya folder `D:\Auto design Akrilik`.
3. Buka folder itu, lalu klik dua kali **`install.bat`**. Tunggu sampai selesai (pertama kali sekitar 10–30 menit, karena mengunduh sekitar 2 GB model).

Setelah selesai, menu utama terbuka sendiri, dan ikon **Auto design Akrilik** muncul di Desktop.

Syarat: Windows 10/11, internet saat instal, dan **CorelDRAW** terpasang.

## Pakai sehari-hari

Buka ikon **Auto design Akrilik** di Desktop (atau **BUKA MENU** di folder utama). Bagian **AGEN DESIGN**:

| | GANCI | TUDING |
|---|---|---|
| 1 | **Nyalakan Agen** (status hijau = menyala) | **Nyalakan Agen** |
| 2 | **Taruh Order**: buat folder invoice, di dalamnya subfolder ukuran (`4x4`, `6x6`), lalu seret fotonya | **Taruh Order**: file `.txt` (Template Copas) atau Excel |
| 3 | **Lihat Hasil**: `INV-xxxx.cdr`. Kalau ada `PERLU_CEK.txt`, cek ganci yang ditandai CEK | **Lihat Hasil**: CDR per invoice + gabungan di `_SEMUA_ORDER` |

Contoh order ganci:
```
DESIGN\GANCI\ORDER\
   INV-3865\
      4x4\   foto1.jpg  foto2.jpg
      6x6\   foto3.jpg
```

## Update

Klik **Cek Update** di menu, lalu download ZIP terbaru dan ekstrak **menimpa** folder lama. Setelah itu klik **Instal / Perbaiki**. Order, hasil, dan template tidak terhapus. Folder versi lama (`ORDER_GANCI`, `HASIL_TUDING`, `DATA_KEUANGAN`, dst.) otomatis dipindah ke `DESIGN\` dan `KEUANGAN\`. Matikan agen dulu sebelum Instal / Perbaiki.

## Menambah kolaborator

Pemilik repo: **Settings → Collaborators → Add people**, lalu masukkan username GitHub orangnya.
