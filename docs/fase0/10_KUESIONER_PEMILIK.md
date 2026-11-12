# Fase 0 — Kuesioner & Checklist Pemilik

Isi jawaban langsung di file ini (ganti `…`). Bagian bertanda **[BLOKIR]** harus dijawab sebelum Fase 1 dimulai. Jangan menulis password, token, nomor telepon, atau data pembeli di sini.

## A. Toko & kanal [BLOKIR]
| # | Pertanyaan | Jawaban |
|---|---|---|
| A1 | Daftar toko per kanal (nama toko saja): Shopee / Tokopedia / TikTok Shop | 3 toko Shopee, 1 toko TikTok Shop, 1 toko Tokopedia (tautan toko diberikan pemilik di chat 11 Nov 2026) |
| A2 | Apakah Tokopedia dan TikTok Shop dikelola sebagai satu toko terintegrasi? | Ya, sudah jadi satu |
| A3 | Rata-rata order per hari (biasa / saat kampanye) | 500–700 / 1.000–2.000 |
| A4 | Rata-rata chat per hari | ±1.000 |
| A5 | Toko mana yang terhubung ke EasyBoss dan ChatPlusAI? | … |

## B. EasyBoss [BLOKIR]
| # | Pertanyaan | Jawaban |
|---|---|---|
| B1 | Bisa export order ke Excel/CSV? Dari menu apa? | Bisa (menu belum disebut) |
| B2 | Apakah export memuat: nomor order, SKU/variasi, qty, catatan pembeli, status, nomor resi, waktu cetak resi? | Ya, lengkap; kolom export bisa dipilih |
| B3 | Seberapa sering data diperbarui? | … |
| B4 | Apakah EasyBoss menyediakan API/integrasi partner untuk akun Anda? | … |
| B5 | Lampirkan 1 contoh export (data pembeli disensor) ke `docs/fase0/sampel/` | ☐ |

## C. ChatPlusAI
| # | Pertanyaan | Jawaban |
|---|---|---|
| C1 | Fitur yang dipakai: auto-reply / follow-up / knowledge base / takeover manusia | … |
| C2 | Apakah ada export percakapan atau API/webhook? | … |
| C3 | Siapa yang menyetel aturan auto-reply saat ini? | … |

## D. Produk [BLOKIR]
| # | Pertanyaan | Jawaban |
|---|---|---|
| D1 | Jumlah SKU/varian aktif | ±1.000 model, >2.000 varian |
| D2 | 20–50 SKU terlaris — isi di `templates/product_master.csv` | ☐ |
| D3 | SKU mana yang dibuat stok dulu (MTS), dibuat per pesanan (MTO), atau blank dipotong dulu (hybrid)? | Semua MTO — tidak ada stok produk jadi |
| D4 | Ada paket/bundle? Isi di `templates/listing_components.csv` | ☐ |
| D5 | BOM per SKU di `templates/bom_lines.csv` | ☐ |
| D6 | Routing per SKU di `templates/routing_steps.csv` (termasuk cetak-dulu-baru-potong atau potong-dulu-baru-cetak) | ☐ |

## E. Personalisasi & pembatalan [BLOKIR]
| # | Pertanyaan | Jawaban |
|---|---|---|
| E1 | Dari mana pembeli mengirim nama/logo: catatan pesanan, variasi, atau chat? | … |
| E2 | Apakah proof selalu dikirim ke pembeli sebelum produksi? | … |
| E3 | Maksimal revisi per order | … |
| E4 | Batas waktu pembeli membalas proof (jam) | … |
| E5 | Jika pembeli tidak membalas: produksi apa adanya / minta perpanjangan / ajukan batal? | … |
| E6 | Jika pembeli minta batal saat produk custom sudah diproduksi: siapa yang memutuskan dan aturannya? | … |
| E7 | Masa pengemasan / pre-order yang disetel di listing custom (hari) | … |

## F. Produksi & mesin [BLOKIR]
| # | Pertanyaan | Jawaban |
|---|---|---|
| F1 | Mesin cutting: laser CO2 / CNC / manual? Merk & model | … |
| F2 | Software mesin cutting & format file (DXF/AI/PDF/LightBurn/RDWorks/…) | … |
| F3 | Printer UV: merk, model, software RIP | … |
| F4 | Apakah UV memakai jig? Berapa slot per jig dan bernomor? | … |
| F5 | Jumlah operator per stasiun & jam shift | … |
| F6 | Kapasitas kasar per shift (contoh: lembar dipotong, jig dicetak) | … |
| F7 | Ukuran lembar akrilik standar & supplier | … |
| F8 | Lem yang dipakai (nama produk) | … |

## G. Pengiriman
| # | Pertanyaan | Jawaban |
|---|---|---|
| G1 | Kurir yang dipakai & jam pickup/cut-off (WIB) | … |
| G2 | Kapan resi dicetak sekarang? | … |
| G3 | Ada rekaman video packing saat ini? | … |
| G4 | Printer resi (model, ukuran label) | … |

## H. Stok & pembelian
| # | Pertanyaan | Jawaban |
|---|---|---|
| H1 | Stok dicatat di mana sekarang? | … |
| H2 | Daftar supplier utama, lead time, MOQ (nama boleh disamarkan) | … |
| H3 | Data 30–90 hari terakhir: pembelian & pemakaian tersedia? | … |

## I. K3
| # | Pertanyaan | Jawaban |
|---|---|---|
| I1 | Ada exhaust/fume extractor di laser? Berfungsi? | … |
| I2 | APAR di dekat laser & pemanas? Jenis apa? | … |
| I3 | Ventilasi di area lem? | … |
| I4 | SDS (lembar data keselamatan) lem & tinta UV tersedia? | ☐ |

## J. Sistem & anggaran
| # | Pertanyaan | Jawaban |
|---|---|---|
| J1 | Apakah laptop ini juga laptop produksi? | … |
| J2 | Rencana mini-PC + UPS untuk server: kapan? | … |
| J3 | Kanal notifikasi tim: dashboard saja / Telegram / WhatsApp Business resmi | … |
| J4 | Budget bulanan Claude API (Rp) & batas kill switch | … |
| J5 | Siapa saja peran pengguna (pemilik, head manager, admin, CS, desainer, operator…) | … |

## K. Persetujuan pemasangan software (untuk Fase 1)
Saya akan meminta izin sebelum memasang: PostgreSQL (native Windows), menambahkan Python ke PATH, dan inisialisasi repo git. ☐ Setuju
