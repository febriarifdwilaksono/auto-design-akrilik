# Temuan pemeriksaan EasyBoss (11 Nov 2026, read-only)

Diperiksa lewat browser setelah pemilik login sendiri. Tidak ada data yang diubah atau diekspor.

## Fakta yang terlihat
- 12 toko terotorisasi: Jersey Ritel, Jersey Manual, Dikasi Custom Jersey, Enimbus, Enimbus (2), Enimbus Tiktok, UNIQUE TIKTOK, Unique Official Store, ukami Tiktok, UKAMI, UKAMI MALL, YEY.
- **4 toko Shopee bermasalah otorisasi** (peringatan di dashboard) → sinkron order bisa terganggu.
- Order Processing: Pending 2.297 (YEY 2.173), Pending Pickup 10, Shipped 3.091, After-sales 5.707, Cancel 5.650 (13 baru).
- Order pending tertua tercatat "Delay 18 hari" → perlu dicek: order lama yang tidak dibersihkan atau benar tertunda.
- **Semua 2.297 order pending berstatus "Unmapped"** dan kolom *Merchant SKU* kosong → mapping produk EasyBoss belum dipakai.
- Semua "Unprinted invoice"; 2.231 pickup, 66 drop off.
- Kuota: 38.079 order/bulan, sub-akun 3/5.
- Pengumuman EasyBoss: "Tokopedia Store Features Will Soon Be Discontinued" (2 Sep 2025) → sejalan dengan migrasi Tokopedia ke TikTok Shop.

## Struktur data per order (yang tersedia)
Platform & toko, nomor order platform, metode bayar, nama produk, qty, variasi, harga satuan, **Platform SKU**, gudang, Merchant SKU, jumlah dirilis, penerima (tersamarkan), provinsi, **Buyer Message**, nomor paket EasyBoss (EB…), kurir, mode pickup/drop-off, waktu order, waktu bayar, delay.

## Temuan penting untuk desain
- **Platform SKU sudah berpola**: `KODEMODEL-VcK-Deskripsi-Varian-DT`, contoh `RMUV11-VcK-SlideOpenClose-Hitam-DT`, `AR32-VcK-WallMountGlasses-DT`. Kode depan (RMUV11, AR32) bisa dipakai sebagai **kunci model untuk rekap cutting** tanpa mengisi 2.000 varian manual.
- Ada toko jersey (bukan akrilik) di akun yang sama → sistem harus memfilter toko akrilik saja.
- Menu tersedia: Order Processing, All Orders, Scan to Inspect, Scan to Ship, Cancel Order, Profit Details, After-sales, Logistics Tracking, Auto Pack, Print Settings, Tagging Rules, Warehouse Allocation, Purchase, Warehouse, Data.

## Contoh SKU & catatan pembeli (dari order pending)
- Pola SKU tidak seragam: `RMUV11-VcK-…`, `AR32-VcK-…`, `AR23-VCK-WaterPlantsPot` (huruf besar beda), `NRUV17-DT-Hitam-Gold`, `WS5-15-Hole` (rak kayu — bukan akrilik). Kunci model = segmen pertama sebelum `-`; perlu normalisasi huruf besar/kecil.
- Personalisasi ada di **Buyer Message**, contoh order nomor kamar NRUV17 qty 3: `01,02,03`. → Ekstraksi harus memetakan isi catatan ke tiap unit.
- Kode "UV" di SKU (RMUV, NRUV) tampaknya menandai produk cetak UV — perlu konfirmasi pemilik.

## Dialog Export Order (dilihat, tidak diekspor, template tidak disimpan)
- Metode: *Export details* atau *Export product summary* (rekap per produk → cocok untuk cutting).
- Mode: per order / per produk / per paket.
- Bisa membuat template kolom kustom. Kolom tersedia meliputi: Order Info (Platform, Order No., Store, Payment Method, Order Status, Seller Notes, Internal Notes, Order Label, **Buyer Message**), Package Info (Package No., Logistics Name, **Tracking No.**), nilai (Release Amount, Commission, Service Charges, Discount, Shipping Fee, Profit, Refund…), Time (Order, Payment, Shipping Time, **Shipment Delivery Deadline**, **Shipping Label Printed Time**, Pick List Printed Time, Close, Delivery), Details (Product ID, **Variation**, Parent SKU, **Platform SKU**, Title, SKUID, **Product Quantity**, Product Image Link, Merchant SKU, Product Code), Buyer Info (nama, telepon, alamat — **jangan diekspor untuk sistem produksi**).

## Template export yang direkomendasikan untuk Fase 1 (dibuat pemilik sendiri)
Mode *Display by product*. Kolom: Platform, Store, Order No., Order Status, Package No., Logistics Name, Tracking No., Order Time, Payment Time, Shipment Delivery Deadline, Shipping Label Printed Time, Shipping Time, Product ID, SKUID, Parent SKU, Platform SKU, Title, Variation, Product Quantity, Product Image Link, Buyer Message, Seller Notes, Internal Notes, Order Label.
Tanpa Buyer Info (nama/telepon/alamat) — tidak dibutuhkan untuk produksi (UU PDP, minimisasi data).

## Belum diperiksa
Menu Products, Warehouse, Data, Print Settings, Scan to Inspect/Ship.
