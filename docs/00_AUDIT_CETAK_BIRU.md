# Audit Cetak Biru AI Agent Usaha Akrilik

**Tanggal audit:** 11 November 2026
**Hasil perbaikan:** [`01_CETAK_BIRU_v1.1.md`](01_CETAK_BIRU_v1.1.md) · [`02_MASTER_PROMPT_v1.1.md`](02_MASTER_PROMPT_v1.1.md) · [`../CLAUDE.md`](../CLAUDE.md)

## Dokumen yang diaudit

| Kode | File | Isi |
|---|---|---|
| **Dok-14** | `blueprint_ai_agent_akrilik_claude.pdf` | Technical Blueprint v1.0, 24 halaman, 1 orchestrator + 14 agen |
| **Dok-7** | `Cetak Biru AI Agent Manufaktur Akrilik.pdf` | Claude System Blueprint v1.0, 3 halaman, 7 agen |

## Metode

1. Teks kedua PDF diekstrak penuh dengan `pdftotext`, dengan tata letak dan dengan urutan baca, lalu dibaca seluruhnya. Renderer gambar PDF tidak tersedia di laptop ini, jadi penilaian tata letak terbatas pada keterbacaan mesin.
2. Isi dicek dari sisi proses bisnis (alur order sampai kirim di marketplace Indonesia), praktik produksi akrilik (laser/UV/tekuk/lem), arsitektur perangkat lunak, keamanan data, dan kebijakan platform.
3. Kondisi laptop tempat proyek ini berada diperiksa: OS, Python, Node, Git, PostgreSQL, Docker/WSL, versi CorelDRAW.
4. Informasi model Claude dicocokkan dengan daftar model & harga resmi Anthropic (per 3 Nov 2026).
5. **Tidak dilakukan:** verifikasi ulang secara online atas sumber vendor [S1]–[S8] di Dok-14 (ChatPlusAI, EasyBoss, TikTok Shop, Shopee, CorelDRAW). Klaim tersebut dipertahankan dengan label sumber. Klaim tanggal 29 Oktober 2026 tentang dual-listing ditandai *perlu verifikasi*.

## Kesimpulan

**Dok-14 adalah fondasi yang benar dan dijadikan basis v1.1.** Prinsipnya tepat:

- satu database;
- kode deterministik untuk stok/status;
- tiga lapisan status;
- "resi ≠ kirim";
- approval manusia;
- audit akses API sebelum membangun;
- transisi bertahap dari EasyBoss/ChatPlusAI.

Kekurangannya terutama pada **detail operasional yang belum dirancang** (personalisasi, waktu cetak resi, pembatalan, stok barang jadi, K3, kampanye) dan **beberapa inkonsistensi internal**.

**Dok-7 tidak layak dijadikan basis.** Dokumen ini berguna sebagai ringkasan ide, tetapi memuat kesalahan teknis (model usang, konsep MCP keliru, SQLite, API key di `config.json`) dan dua fitur yang berisiko melanggar kebijakan platform (cart recovery otomatis, auto-bid iklan tanpa approval). Tidak ada QC, keuangan, approval, maupun audit. Detail yang berguna tetap diserap (lihat bagian akhir).

## Perbandingan singkat

| Aspek | Dok-7 | Dok-14 | v1.1 |
|---|---|---|---|
| Kedalaman | Konsep & alur | Kebutuhan, arsitektur, SOP, uji terima | Dok-14 + desain operasional yang hilang |
| Struktur agen | 7, tanggung jawab tumpang tindih | 1 + 14 peran logis | 1 + 14 peran → ±7 modul kode |
| QC | Tidak ada | Ada | Ada + cek teks personalisasi |
| Approval/audit/keamanan | Tidak ada | Ada | Ada + UU PDP, enkripsi, notifikasi tanpa PII |
| Model Claude | Claude 3.5 Sonnet (usang) | Tidak spesifik | Opus/Sonnet/Haiku 5.5 + cara memilih via evaluasi |
| Database | SQLite | PostgreSQL | PostgreSQL native Windows + antrean berbasis Postgres |
| Sikap terhadap API pihak ketiga | Diasumsikan tersedia | Diaudit dulu | Diaudit dulu; MVP memakai impor file EasyBoss |
| Kebijakan platform | Cart recovery otomatis, auto-bid | Hati-hati | Hati-hati + tabel penulis tunggal per fase |

---

## Temuan: Dok-7 (7 agen)

Tingkat: **Kritis** = salah arah atau berisiko pelanggaran; **Tinggi** = menyebabkan kegagalan operasional; **Sedang** = celah desain; **Rendah** = kerapian/kejelasan.

| ID | Tingkat | Temuan | Perbaikan di v1.1 |
|---|---|---|---|
| B-01 | Kritis | Mesin AI ditulis "Claude 3.5 Sonnet", model generasi lama yang tidak layak untuk build baru | §7.4: model saat ini (`claude-opus-5-5` default; Sonnet/Haiku 5.5 untuk rute volume tinggi setelah lolos evaluasi) |
| B-02 | Kritis | Follow-up keranjang otomatis setelah 2 jam. Data keranjang umumnya tidak tersedia untuk seller lewat API, dan pesan proaktif berisiko melanggar kebijakan platform & UU PDP | §6.4, §10: hanya lewat fitur resmi platform; mode awal *tidak diaktifkan* |
| B-03 | Tinggi | "Claude Code API melalui MCP" mencampur runtime (Claude API), alat developer (Claude Code), dan protokol tool (MCP) | §7.4: peran masing-masing dijelaskan; MCP hanya opsional untuk tanya-jawab pemilik secara read-only |
| B-04 | Tinggi | Resi dicetak otomatis saat order masuk. Untuk produk custom, ini memicu pickup sebelum barang siap dan menjadi akar masalah "resi tercetak tapi belum dikirim" | §3.6: traveler QR internal + kebijakan kapan mengatur pengiriman |
| B-05 | Tinggi | Tidak ada QC, retur, keuangan/margin, approval, audit log, idempotensi, RBAC | Seluruh struktur Dok-14 dipertahankan dan diperluas |
| B-06 | Tinggi | SQLite untuk sistem dengan banyak stasiun yang men-scan bersamaan | §7.3: PostgreSQL |
| B-07 | Tinggi | API key disimpan di `config.json` di dalam folder proyek | §7.5: `.env` di luar repo / Windows Credential Manager, token terenkripsi |
| B-08 | Sedang | Auto-bid iklan lewat "Tokopedia Marketing API / Shopee Ads API / TikTok Shop Ads API" tanpa verifikasi ketersediaan dan tanpa approval | §6.4, §10: API iklan *perlu verifikasi*; Fase 5 mulai dari impor laporan; perubahan lewat approval + batas rupiah + rollback |
| B-09 | Sedang | Tokopedia diperlakukan sebagai API terpisah, padahal dokumentasi menunjukkan migrasi ke TikTok Shop Partner Center | §6.4, §9.1: audit identitas pesanan, cegah hitung ganda |
| B-10 | Sedang | Nesting ditaruh di Design Agent, padahal nesting lembar adalah domain cutting | §4: nesting cutting → A7; A6 hanya layout UV/jig |
| B-11 | Sedang | Kepemilikan langkah packing/kirim tumpang tindih (Production Coordinator vs Admin Agent); "dikirim" dinilai hanya dari status order | §4 (A11), §9.3: handover butuh bukti scan |
| B-12 | Sedang | Menyebut lem kloroform dan pemanas akrilik tanpa membahas keselamatan kerja | §5.5: checklist K3 per stasiun + aturan AI |
| B-13 | Rendah | Struktur folder proyek rusak di PDF (karakter pohon hilang) | Struktur repo diserahkan ke Fase 0 di master prompt |
| B-14 | Rendah | Prompt meminta "kode program lengkap" sekaligus dan mencampur FastMCP/LangChain | Master prompt: irisan vertikal kecil, SDK resmi Anthropic |
| B-15 | Rendah | Menargetkan sistem "mirip ChatPlus.ai/EasyBoss" sejak awal, sehingga sistem yang sudah berjalan diganti terlalu dini | §6.2: tabel penulis tunggal per fase |

**Diserap dari Dok-7:**

- contoh produk (ganci, plakat, tuding);
- add-on (baut, packing kayu);
- alert supervisor via Telegram/WhatsApp, kini khusus internal dan lewat API resmi (§6.5);
- layar monitor bengkel, kini menjadi TV lantai produksi (§11.1);
- laporan stok dari tim via chat, kini menjadi input terstruktur (§6.5);
- forecast 30 hari.

---

## Temuan: Dok-14 (1 + 14 agen, v1.0)

| ID | Tingkat | Temuan | Perbaikan di v1.1 |
|---|---|---|---|
| A-01 | Tinggi | **Inkonsistensi:** pemicu A8 (UV) adalah "cutting selesai" dan SOP mengasumsikan cutting → UV, padahal prinsip #5 menyatakan routing per SKU. Pada praktiknya ganci sering UV dulu di lembar lalu dipotong (print-then-cut), atau dipotong dulu lalu UV memakai jig | §3.4, §4 (A8): pemicu berbasis dependensi routing; kedua pola didukung |
| A-02 | Tinggi | Alur intake personalisasi tidak dirancang: sumber teks/logo, batas waktu respons pembeli, persetujuan proof, batas revisi, kebijakan timeout. Ini titik paling rawan salah nama | §3.5: state machine, aturan "salin persis, jangan koreksi ejaan", bukti persetujuan |
| A-03 | Tinggi | Pada AS-IS resi dipakai sebagai tiket kerja assembling, tetapi TO-BE tidak menggantinya, sehingga akar masalah "resi tercetak belum dikirim" tetap terbuka | §2 (akar masalah), §3.6, §12.1: traveler QR |
| A-04 | Tinggi | Hanya mengenal make-to-order. Tidak ada stok barang jadi, blank setengah jadi, atau bundle; ledger stok hanya untuk bahan | §3.3, §5.1, §9.1: MTO/MTS/HYBRID, `items` bertipe, `listing_components` |
| A-05 | Tinggi | Webhook marketplace membutuhkan endpoint HTTPS publik, sedangkan laptop di jaringan rumahan/CGNAT tidak bisa menerimanya | §7.2: MVP pakai polling/impor file; relay cloud opsional di fase lanjut |
| A-06 | Tinggi | K3 tidak dibahas: api & asap laser cutting akrilik, uap pelarut lem, iritasi tinta UV, luka bakar dari pemanas tekuk | §5.5, §12.1, R11 |
| A-07 | Sedang | Tidak ada bukti packing berupa video per resi, padahal ini praktik penting untuk sengketa barang pecah/kurang di marketplace | §4 (A11), §8, §12.1, uji nomor 20 |
| A-08 | Sedang | Permintaan pembatalan dari pembeli dan batas waktu respons platform tidak dimodelkan; produk custom yang sedang diproduksi berisiko rugi | §3.7, event `order.cancel_requested`, alert P1, uji nomor 19 |
| A-09 | Sedang | Kesehatan toko (keterlambatan kirim, pembatalan, respons chat, rating, penalti) tidak ada di dashboard | §11.1 panel 8 |
| A-10 | Sedang | Ulasan/rating tidak dikelola (balasan ulasan, umpan balik ke QC) | §4 (A1, A10), §8, §10 |
| A-11 | Sedang | Forecast memakai rata-rata harian tanpa musim kampanye (tanggal kembar, Harbolnas, Ramadan, wisuda) | §3.8, §5.2, `campaign_calendar` |
| A-12 | Sedang | Pengelolaan listing & stok publik tidak punya pemilik peran | A12 menjadi "Marketplace Ads & Listing"; tool `catalog.*` |
| A-13 | Sedang | Tidak ada kanal notifikasi internal untuk pemilik/head manager/operator | §6.5 |
| A-14 | Sedang | Tanya-jawab pemilik (definisi sukses dokumen) tidak dirancang antarmuka maupun guardrail-nya | §11.3, tool `metrics.query` (whitelist, bukan SQL bebas) |
| A-15 | Sedang | Model data kurang entitas: supplier, item bertipe, stasiun/mesin, operator/shift, personalisasi, permintaan batal, retur, ulasan, kampanye, komponen bundle | §9.1 |
| A-16 | Sedang | State machine disebut tetapi tidak didefinisikan; daftar event kurang (paid, cancel_requested, return, personalization, label.voided, pickup, stock.adjusted, machine.down, dll.) | §9.3, §9.4 |
| A-17 | Sedang | Matriks otorisasi tidak mencakup: atur pengiriman, menjawab permintaan batal, balas ulasan, kirim proof, ubah master BOM/routing, write-off stok, override prioritas | §10 |
| A-18 | Sedang | Prinsip "satu penulis" tidak dijabarkan per fungsi per fase (EasyBoss vs sistem baru, ChatPlusAI vs A1) | §6.2 |
| A-19 | Sedang | Rekomendasi model Claude tidak konkret; tidak ada metode evaluasi kualitas (golden set, shadow mode, red-team) atau batas biaya | §7.4 |
| A-20 | Sedang | Antrean Redis kurang cocok untuk Windows 11 Home tanpa WSL/Docker (keduanya belum terpasang) | §7.3: antrean berbasis PostgreSQL |
| A-21 | Rendah | Konvensi waktu (WIB/UTC) dan uang (rupiah integer) tidak disebut | §9.2, prinsip #10 |
| A-22 | Rendah | Potongan pajak di settlement marketplace tidak disebut | §4 (A13): dicatat sebagai komponen; konfirmasi ke konsultan pajak |
| A-23 | Rendah | Aturan pelindungan data pribadi tidak disebut namanya | §7.5: UU No. 27 Tahun 2022; data pembeli hanya untuk pemenuhan pesanan |
| A-24 | Rendah | Roadmap tanpa estimasi durasi; tidak ada register risiko, RACI, atau rencana pelatihan, padahal adopsi scan oleh operator adalah risiko terbesar | §13 (durasi indikatif), §16, §17 |
| A-25 | Rendah | Perangkat pendukung tidak dirinci (scanner, tablet, printer label QR, kamera packing, UPS, mini-PC) | §7.7 |
| A-26 | Rendah | **Inkonsistensi:** daftar prioritas MVP tidak memuat A10 QC, padahal paket MVP mewajibkan scan QC dan gerbang "tidak dipacking sebelum QC" | §13: A10 masuk prioritas MVP |
| A-27 | Rendah | **Inkonsistensi nama:** master prompt memakai `operations`, `ads_stats`, `finance`, sedangkan §9 memakai `operation_runs`, `ads_daily_stats`, `cost_entries/settlements` | Nama diseragamkan di §9.1 dan master prompt v1.1 |
| A-28 | Rendah | A2 menghasilkan "daftar A4 cutting", tumpang tindih dengan cutting sheet A7 | §4 (A2): cutting sheet milik A7, WO milik A3 |
| A-29 | Rendah | Master prompt merujuk "versi Markdown pendamping" yang tidak ikut diberikan | `01_CETAK_BIRU_v1.1.md` adalah versi Markdown tersebut |
| A-30 | Rendah | Beberapa tabel PDF (AS-IS, konektor, entitas, roadmap, persiapan data) kolomnya tercampur saat teks diekstrak mesin, sehingga berisiko salah baca jika PDF diberikan ke Claude | Semua tabel ditulis ulang sebagai tabel Markdown |
| A-31 | Rendah | Satuan stok lembar vs offcut, film pelindung, primer UV, dan penomoran slot jig belum diatur | §5.2, §5.3 |

**Dipertahankan tanpa perubahan substansi:**

- tujuh prinsip desain;
- struktur 1 + 14;
- tiga lapisan status;
- matriks konektor;
- urutan pemeriksaan aman;
- kontrak tool & respons;
- matriks otorisasi;
- panel dashboard;
- 15 uji terima;
- persiapan data;
- semua referensi [S1]–[S8].

---

## Hal yang perlu diputuskan atau diverifikasi pemilik

1. **Kebijakan personalisasi:** batas revisi, batas waktu respons pembeli, dan tindakan bila pembeli tidak merespons (§3.5).
2. **Kebijakan pembatalan produk custom:** siapa yang memutuskan dan apa dasarnya (§3.7).
3. **Mesin dan software:** jenis mesin cutting (laser CO2/CNC/manual) beserta software-nya, serta model printer UV & RIP (§6.1).
4. **Laptop:** apakah laptop yang diaudit sama dengan laptop produksi; kapan mini-PC + UPS disiapkan (§7.2).
5. **Kanal notifikasi internal:** dashboard saja, Telegram, atau WhatsApp Business resmi (§6.5).
6. **Budget bulanan Claude API** dan ambang kill switch (§7.4).
7. **Verifikasi online:** klaim vendor [S1]–[S8] dan perubahan TikTok Shop/Tokopedia pada Fase 0.
