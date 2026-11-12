# Analisis sampel export EasyBoss (11 Nov 2026)

File: `sampel/Export Order Package-20261111152444.xlsx` — 2.792 baris, 24 kolom (template "Produksi", tanpa data pribadi pembeli ✔).

## Temuan kritis
1. **Data EasyBoss tidak mencerminkan order hari ini.** 2.740 dari 2.792 baris (98%) berumur >30 hari (order tertua 20 Jun 2026), semuanya masih "Pending Shipping". 2.666 baris sudah melewati batas kirim. Hanya 50 baris (95 unit) dari 2 hari terakhir — jauh di bawah 500–700 order/hari menurut pemilik.
   → Dugaan kuat: **toko Shopee (terutama "Unique Official Akrilik", 2.688 baris) tidak tersinkron** karena masalah otorisasi; order lama tertahan di EasyBoss padahal kemungkinan sudah diproses di Seller Center. **Harus diperbaiki pemilik sebelum EasyBoss bisa jadi sumber data.**
2. **Order ganda lintas platform terbukti:** 19 nomor order muncul dua kali (sebagai "TikTok" dan "Tokopedia&Shop") dengan Package No. berbeda. Tanpa dedupe, rekap cutting akan dobel. Sistem harus memakai kunci `Order No. + SKUID + Variation`.
3. Kolom Seller Notes, Internal Notes, Order Label, Shipping Label Printed Time kosong semua.

## Pola SKU → kunci model
- Kode model biasanya segmen pertama (`RMUV19-…`, `AS4-…`), **tetapi** sebagian diawali `Vck-` (`Vck-RMUV10-MODEL-C-2mm`) dan huruf besar/kecil tidak konsisten → abaikan token `VCK`/`DT`, normalisasi huruf besar.
- 204 baris tanpa Platform SKU → kode diambil dari akhir judul (mis. `…AR32`); 47 unit tetap tanpa kode (perlu diberi SKU di marketplace).
- Hasil: 122 model. Terbanyak (unit, termasuk backlog lama): RMUV19 1.521, RMUV10 1.094, BROS3MM 693, NRUV17 597, LABELKULIT 500, ECERANGANTUNGANKUNCI 240, AS4 138, GANCI2MM 107, AR32 95.
- Kode `UV` = produk cetak UV (dikonfirmasi pemilik). Ada juga produk kayu (WS5, gantungan kayu grafir) → routing laser tanpa akrilik.

## Personalisasi di Buyer Message
1.719 baris berisi Buyer Message. Pola:
- Satu nama per item: `BERLY`, `Fahra`, `M Rafa Ar-rasyid`.
- Daftar nomor untuk qty>1: `nomornya:1,2,3,4,5,6 ya kakkk` (NRUV17 qty 6).
- **Satu pesan untuk beberapa item berbeda:** `model A dengan nama M. Daffa model D dengan nama Nabila faranisa` muncul di dua baris SKU berbeda → harus dipecah per item/varian. Ini kasus yang tepat untuk ekstraksi dengan Claude + verifikasi manusia; aturan "salin persis" berlaku.

## Data produksi lain
- Mesin cutting: **laser CO2 Turbo Laser**. Printer UV: **Gongzheng TX800 6090** (ejaan merek dikonfirmasi saat Fase 0). Semua toko menjual akrilik.
- Kurir: SPX Hemat 2.234, SPX Standard 386, Pos 78, JNE 92, J&T Cargo 2.

## Dampak ke rencana
- Fase 1 tetap memakai impor file EasyBoss, **setelah** sinkron toko Shopee diperbaiki dan backlog lama dibersihkan; atau impor dibatasi filter waktu (mis. order ≤3 hari).
- Dedupe lintas platform & normalisasi kunci model masuk MVP.
- Parser Buyer Message: aturan sederhana dulu (nama tunggal, daftar nomor), kasus kompleks ke antrean verifikasi.
