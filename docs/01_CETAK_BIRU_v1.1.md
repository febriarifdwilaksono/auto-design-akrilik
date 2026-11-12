# Cetak Biru AI Operating System — Usaha Akrilik Marketplace

**Versi 1.1 (konsolidasi & perbaikan)** · 11 November 2026 · Bahasa utama: Indonesia
Lampiran: master prompt bahasa Inggris di [`02_MASTER_PROMPT_v1.1.md`](02_MASTER_PROMPT_v1.1.md) · Alasan setiap perubahan: [`00_AUDIT_CETAK_BIRU.md`](00_AUDIT_CETAK_BIRU.md)

Dokumen ini menggantikan:

- `blueprint_ai_agent_akrilik_claude.pdf`, Technical Blueprint v1.0 (1 orchestrator + 14 agen, 24 halaman). **Dipakai sebagai basis.**
- `Cetak Biru AI Agent Manufaktur Akrilik.pdf`, Claude System Blueprint v1.0 (7 agen, 3 halaman). Detail operasional yang berguna diserap; bagian yang keliru diperbaiki (lihat Lampiran A).

> **Status:** rancangan kebutuhan + arsitektur. Belum ada toko, ChatPlusAI, EasyBoss, CorelDRAW, printer, atau mesin yang terhubung. Dokumen ini tidak memuat kata sandi atau kredensial.

## Konvensi dokumen

- **[V]**: klaim vendor/sumber publik yang dikutip. Belum berarti akun pemilik punya akses.
- **[PV]**: perlu verifikasi pada Fase 0. Jangan dibangun sebagai asumsi.
- **[A]**: asumsi kerja. Ganti dengan data pemilik.
- **(baru v1.1)**: bagian tambahan atau perbaikan terhadap v1.0.
- Istilah: *SKU internal* = kode produk milik usaha; *listing* = produk di marketplace; *WO* = work order; *traveler* = tiket kerja internal ber-QR yang menempel di keranjang/tray produksi; *put-wall* = rak konsolidasi bernomor, satu slot per order.

## Daftar isi

1. Ringkasan eksekutif
2. Operasi saat ini (AS-IS)
3. Model operasi target (TO-BE)
4. Struktur agen: 1 orchestrator + 14 peran spesialis
5. Master data produk, rumus, aturan akrilik, dan K3
6. Integrasi dan penulis tunggal per fungsi
7. Arsitektur teknis
8. Kontrak tool/API
9. Model data, state machine, dan event
10. Matriks otorisasi AI vs manusia
11. Dashboard, alert, dan tanya-jawab pemilik
12. SOP stasiun dan penanganan pengecualian
13. Roadmap bertahap
14. Kriteria keberhasilan dan uji terima
15. Data dan akses yang harus disiapkan pemilik
16. Register risiko
17. Adopsi tim dan pelatihan
18. Referensi dan status bukti
- Lampiran A: Pemetaan dokumen 7-agen ke v1.1
- Lampiran B: Log perubahan v1.0 → v1.1

---

## 1. Ringkasan eksekutif

**Tujuan.** Menjadi satu sumber kebutuhan untuk membangun sistem AI yang membantu mengelola usaha akrilik dengan kanal penjualan eksklusif Shopee, Tokopedia, dan TikTok Shop, produksi in-house, dan pengiriman lewat ekspedisi.

**Keputusan arsitektur.** Satu Orchestrator AI (A0) + 14 peran agen spesialis (A1–A14) di atas **satu database operasional**, antrean job/event yang durable, konektor marketplace, worker Windows lokal, dan dashboard. Jangan membuat 14 bot yang menyimpan data masing-masing. Agen menangani penalaran, prioritas, bahasa, analisis, dan pengecualian. **Kode deterministik** menangani stok, status, perhitungan, pencetakan, audit, dan transaksi API.

**14 peran ≠ 14 program.** Peran adalah pembagian tanggung jawab. Di kode, peran dikelompokkan menjadi ±7 modul (`orders`, `production`, `inventory`, `cs`, `design`, `growth_finance`, `manager`). Jumlah modul ini kebetulan sama dengan jumlah agen di dokumen 7-agen, tetapi tanggung jawabnya kini terdefinisi jelas. Claude hanya dipanggil saat butuh bahasa, klasifikasi, perencanaan, desain, atau penanganan pengecualian.

**Peluang otomatisasi terbesar:**

- rekap order per model/SKU (jumlah order *dan* jumlah unit);
- traveler ber-QR sebagai pengganti resi yang selama ini dipakai sebagai tiket produksi;
- work order untuk cutting, desain, UV, dan assembly;
- monitoring WIP;
- alert untuk resi yang sudah dicetak tetapi belum diserahkan;
- intake personalisasi dan proof;
- reminder stok menipis dan persiapan kampanye;
- CS berbasis data faktual;
- laporan kepala produksi;
- evaluasi iklan setelah HPP.

**Batas realitas.** AI tidak memotong, menekuk, merekatkan, mencetak UV, mengemas, atau menyerahkan paket. AI membuat file dan instruksi, memprioritaskan antrean, memantau status yang diinput operator, dan hanya menggerakkan mesin jika ada antarmuka resmi + interlock keselamatan. Uang, budget iklan, pembelian, pembatalan/refund, dan file produksi final memakai persetujuan manusia.

**Rencana transisi.** EasyBoss tetap menjadi sumber order dan pencetak resi. ChatPlusAI tetap menjadi sistem CS aktif. Sistem baru dimulai sebagai **lapisan baca + orkestrasi produksi**, bukan pengganti. Fungsi lama dipindahkan per toko/per alur setelah konektor, uji data, dan SOP lolos (tabel penulis tunggal di §6.2).

**Definisi sukses.** Pemilik bisa bertanya, misalnya:

- "Hari ini model A berapa unit, dan muncul di berapa order?"
- "Stok akrilik bening 3 mm cukup berapa hari, termasuk lonjakan 12.12?"
- "Order mana yang resinya sudah dicetak tetapi masih tertahan?"
- "Stasiun mana yang jadi bottleneck?"
- "Iklan mana yang untung sesudah HPP?"

Jawabannya harus berisi angka, timestamp, dan sumber, bukan perkiraan AI.

### Prinsip desain yang tidak boleh dilanggar

1. **Single source of truth.** Satu record order kanonik. Identitas asli per platform/toko dipertahankan dan direkonsiliasi dengan jelas.
2. **Tidak ada double action.** Setiap fungsi (balas chat, atur pengiriman/cetak resi, ubah stok publik, ubah iklan) hanya punya **satu penulis** per toko pada satu waktu.
3. **Event-driven + idempotent.** Order, retur, resi, pembayaran, stok, dan WIP diproses sekali meski data masuk berulang (webhook, polling, impor file).
4. **Human-in-the-loop.** Wajib ada approval eksplisit untuk uang, diskon di luar batas, iklan, pembelian, desain berisiko, dan keputusan yang memengaruhi pelanggan.
5. **Produksi berdasarkan SKU, BOM, dan routing berversi.** AI tidak menebak bahan, tebal, urutan, atau setting mesin. Urutan UV, cutting, dan tekuk/lem **ditentukan routing per SKU**, tidak di-hardcode.
6. **Pemasaran hanya di marketplace.** Tidak ada iklan Meta/Google atau pesan massal WhatsApp ke pembeli. Data pembeli dari marketplace hanya dipakai untuk memenuhi pesanan. Notifikasi **internal** ke tim lewat Telegram/WhatsApp resmi tetap boleh (§6.5).
7. **Kepatuhan & keamanan.** Akses resmi, UU PDP, log audit, dan sistem manual cadangan.
8. **(baru) Tiket produksi ≠ label pengiriman.** Produksi berjalan dengan traveler internal ber-QR. Resi dicetak menurut kebijakan pengiriman (§3.6), bukan untuk dijadikan tiket kerja.
9. **(baru) K3 di atas otomatisasi.** Tidak ada rekomendasi AI yang melewati interlock, SOP keselamatan, atau kapasitas aman (§5.5).
10. **(baru) Presisi waktu & uang.** Waktu disimpan dalam UTC dan ditampilkan dalam WIB. Uang disimpan sebagai rupiah bilangan bulat. Selalu bedakan *unit* vs *jumlah order*, dan *estimasi* vs *transaksi terverifikasi*.

---

## 2. Operasi saat ini (AS-IS)

| # | Proses sekarang | Pelaku / alat | Masalah yang dapat dibantu AI |
|---|---|---|---|
| 1 | Tim melaporkan lembar akrilik kosong/menipis; pemilik membeli estimasi kebutuhan satu bulan | Tim stok + pemilik | Terlambat tahu stok, estimasi kasar, pemborosan |
| 2 | Tim melaporkan dus, lakban, kertas resi, lem, skrup, baut, dan bahan pendukung | Gudang + pemilik | Bahan packing/assembly habis tanpa peringatan |
| 3 | Menjalankan iklan native di marketplace | Pemilik / admin iklan | ROAS tidak terlihat bersama margin dan kapasitas |
| 4 | Melayani chat, menawarkan produk, follow-up | ChatPlusAI + CS | Info stok/status/order bisa tidak sinkron |
| 5 | Print pesanan/resi, rekap per model, mengejar resi yang tercetak tetapi belum terkirim | EasyBoss + admin | Rekap manual, order tertahan, cetak ganda |
| 6 | Membuat file personalisasi & desain UV di CorelDRAW | Desainer | Pekerjaan template berulang, risiko salah nama/ukuran |
| 7 | Membagikan **resi** ke tim assembling dan daftar A4 produk/qty ke tim cutting | Admin | Dokumen berpindah manual, status tidak terlacak; **resi dicetak lebih awal hanya agar bisa jadi tiket kerja** |
| 8 | Cutting berdasarkan model & jumlah | Operator cutting | Urutan tidak optimal, scrap, salah ketebalan |
| 9 | UV dan/atau tekuk/lem sesuai model | Operator UV + assembling | Ketergantungan antarbagian, pekerjaan tertahan |
| 10 | QC, packing, label, ekspedisi | QC/packing + kurir | Salah isi, resi belum diserahkan, SLA terlewat |
| 11 | Pengawasan seluruh proses | Head manager | Sulit melihat hambatan secara real-time |

**Akar masalah yang harus ditutup (baru v1.1).** Karena resi dipakai sebagai tiket kerja (baris 7), resi dicetak jauh sebelum barang siap. Inilah sumber utama kasus "resi tercetak tetapi belum dikirim". TO-BE mengganti fungsi ini dengan traveler internal (§3.6, §12.1).

Status "resi tercetak" ≠ "sudah diserahkan ke ekspedisi". Simpan keduanya terpisah, beserta waktu handover fisik dan bukti scan kurir.

---

## 3. Model operasi target (TO-BE)

### 3.1 Alur checkout → ekspedisi

```
01 Marketplace          02 Validasi & master data       03 Siapkan job
Order terbayar     →    Mapping SKU, BOM, routing   →    WO + traveler QR
Data diimpor            Personalisasi lengkap?           Reservasi bahan/blank/stok jadi
(dedupe)                Deadline ship_by                 Antrean desain/UV/cutting

04 Produksi                          05 QC per unit             06 Kirim
Langkah sesuai routing SKU     →     Pass / rework / reject →   Konsolidasi order (put-wall)
(UV ↔ cutting ↔ tekuk ↔ lem)         Semua komponen lengkap     Atur pengiriman → label
Scan di setiap langkah                                          Packing + video → handover + bukti
```

**Gerbang wajib**

- WO tidak dirilis jika SKU belum ter-mapping, BOM/routing belum disetujui, atau personalisasi belum dikunci.
- Order tidak masuk packing jika ada unit yang belum lolos QC atau komponen (baut, dudukan, aksesori) belum lengkap.
- Cetak resi ≠ handover. Status "diserahkan" hanya boleh berasal dari scan atau bukti handover. Status "dikirim" mengikuti platform/kurir.

### 3.2 Tiga lapisan status yang berbeda

| Lapisan | Contoh status | Sumber aktual |
|---|---|---|
| Marketplace | dibayar, siap diproses, dibatalkan, dikirim, diterima, retur | API marketplace / EasyBoss sesuai kontrak data |
| Produksi internal | validasi, menunggu personalisasi, cutting, UV, tekuk, lem, QC, siap packing | Operator (scan) + event aplikasi lokal |
| Pengiriman fisik | pengiriman diatur, label dicetak, dikemas (video), menunggu pickup, diserahkan, discan kurir | Operator packing + data kurir/platform |

Jangan mengubah status platform hanya karena produksi internal selesai. Setiap perubahan menyimpan aktor, waktu, sumber, dan alasan. State machine lengkap ada di §9.3.

### 3.3 Tipe pemenuhan produk (baru v1.1)

| Tipe | Contoh | Perilaku sistem |
|---|---|---|
| **MTO** (make-to-order) | plakat custom, ganci nama | WO dibuat per order line; butuh intake personalisasi |
| **MTS** (make-to-stock) | display polos terlaris | Diambil dari stok barang jadi (FG). WO produksi dibuat saat stok FG turun di bawah titik pesan ulang |
| **Hybrid** | blank ganci dipotong massal, lalu dicetak nama saat ada order | Stok setengah jadi (blank) + WO personalisasi per order |
| **Bundle/kit** | paket plakat + dudukan + baut | Satu listing → beberapa komponen (`listing_components`) |

Ledger stok mencakup bahan baku, consumable, offcut, barang setengah jadi, dan barang jadi (§9.1).

### 3.4 Contoh order campuran (ilustrasi, bukan data toko)

Order: 3 plakat UV + 2 display polos.

- **Plakat UV ×3:** intake personalisasi → proof → persetujuan pembeli → langkah sesuai routing SKU (cutting → UV → lem/assembly bila perlu) → QC ×3.
- **Display polos ×2 (MTS):** diambil dari stok FG. Jika kosong, dibuat WO cutting → tekuk → QC ×2.
- Paket tidak boleh berstatus "siap packing" sebelum kelima unit lolos QC dan aksesorinya tersedia. Selama menunggu, unit yang sudah lolos disimpan di slot put-wall milik order tersebut.
- Laporan cutting menampilkan total potongan per model/material. Laporan admin menampilkan unit per SKU **dan** jumlah order yang memesan SKU itu. Keduanya metrik yang berbeda.

**Contoh routing berbeda untuk produk serupa (baru v1.1):**

- **Ganci pola A, print-then-cut:** UV mencetak di lembar utuh dengan registration mark → laser cutting mengikuti mark → QC.
- **Ganci pola B, cut-then-print:** laser memotong blank → blank dipasang di jig → UV mencetak per slot jig → QC.

Kedua pola sah, dan routing SKU yang menentukan mana yang dipakai. Desain/layout UV harus memetakan **order ID ke posisi slot jig** agar nama tidak tertukar.

### 3.5 Intake personalisasi & persetujuan proof (baru v1.1)

Data personalisasi berasal dari catatan pesanan, pilihan variasi, dan chat pembeli (lewat ChatPlusAI/kanal resmi). Ini titik yang paling rawan salah nama.

State `personalization_request`:

`awaiting_input → input_received → extracted → proof_draft → proof_internal_ok → proof_sent → customer_approved → final_locked`

Cabang: `revision_requested` (maksimal N revisi, default 2 [A]) · `input_timeout` · `cancelled`.

**Aturan**

- AI mengekstrak teks/logo dari catatan dan chat, lalu menyalinnya **persis** (ejaan, huruf besar/kecil, tanda baca, emoji/karakter khusus). AI **tidak boleh membetulkan ejaan nama**. Jika ragu, tanyakan ke pembeli.
- Teks hasil ekstraksi ditampilkan berdampingan dengan sumber aslinya untuk dicek desainer/CS.
- Proof dikirim lewat chat order di platform sebagai pesan transaksional. Persetujuan pembeli disimpan sebagai bukti (`message_id`, waktu).
- Timeout: reminder dijadwalkan sebelum muncul risiko melewati `ship_by`. Setelah batas waktu, kasus dieskalasi ke CS lead. Kebijakan saat pembeli tidak merespons (produksi dengan default, minta perpanjangan, atau ajukan pembatalan sesuai aturan platform) **diputuskan pemilik** [PV] dan dicantumkan di deskripsi listing.
- File final diberi nama `ORDERID_LINE_SKU_vN` lalu dikunci. Perubahan setelah `final_locked` membuat versi baru dan butuh approval.

### 3.6 Kapan mengatur pengiriman dan mencetak resi (baru v1.1)

- **Tiket produksi adalah traveler internal ber-QR**, bukan resi. Traveler memuat WO, SKU, qty, langkah routing, deadline, dan slot put-wall.
- **MTS / stok siap:** atur pengiriman saat order siap diambil dari rak, mengikuti jendela pickup harian.
- **MTO/custom:** atur pengiriman saat order mencapai `ready_to_pack` (semua unit lolos QC). Pengecualian: boleh lebih awal sesuai batas waktu platform jika produksi dipastikan selesai sebelum pickup. Jangan mengatur pengiriman lebih awal hanya demi mendapatkan resi.
- Gunakan 1–2 jendela pickup per hari yang diselaraskan dengan cut-off kurir (jam WIB dikonfigurasi).
- Selama transisi, **EasyBoss tetap menjadi penulis** untuk aksi atur pengiriman/cetak resi. Sistem baru hanya menghasilkan daftar "siap diatur pengiriman" (§6.2).
- Masa pengemasan/pre-order per listing harus selaras dengan waktu produksi nyata per SKU [PV batas tiap platform].

### 3.7 Pembatalan, retur, komplain (baru v1.1)

**Permintaan pembatalan dari pembeli** (`order.cancel_requested`):

1. Sistem langsung menahan (`on_hold`) WO terkait agar biaya tidak bertambah, kecuali kebijakan menyatakan lain.
2. Sistem menghitung tahap dan biaya WIP (bahan terpakai, desain selesai).
3. Alert P1 dikirim ke CS lead beserta rekomendasi. Keputusan terima/tolak diambil manusia **dalam batas waktu platform**, karena permintaan bisa otomatis disetujui platform jika tidak direspons [PV].
4. Jika dibatalkan: lepas reservasi, catat bahan terpakai sebagai scrap/offcut/FG, dan perbarui catatan keuangan.

**Retur/komplain** (`return.requested`):

1. Sistem menyusun paket bukti secara otomatis: video packing, foto QC, scan handover, riwayat chat.
2. Keputusan (terima, banding, refund parsial) diambil manusia sesuai kebijakan platform.
3. `return.received` → inspeksi → restock FG / rework / scrap → koreksi keuangan → umpan balik ke QC (root cause).

### 3.8 Kampanye & lonjakan pesanan (baru v1.1)

Tanggal kembar (misalnya 11.11 dan 12.12), Harbolnas, Ramadan/Lebaran, musim wisuda, dan Hari Guru bisa melipatgandakan order. Rata-rata harian saja pasti meleset.

- Simpan `campaign_calendar`: tanggal, platform, perkiraan uplift dari data historis, dan SKU fokus.
- **T-21/T-14:** forecast kebutuhan bahan dan kapasitas per stasiun; siapkan draft PO sesuai lead time supplier.
- **T-14/T-7:** buat stok MTS dan blank setengah jadi lebih dulu untuk SKU terlaris; siapkan rencana lembur/shift.
- **T-3:** selaraskan iklan dengan kapasitas. Jangan menaikkan iklan untuk SKU yang bahannya kritis.
- **H+3:** evaluasi forecast vs aktual untuk memperbaiki faktor uplift.

---

## 4. Struktur: 1 orchestrator + 14 peran spesialis

**A0, Orchestrator / AI Operating Manager.** Membaca event, memanggil peran spesialis, mengelola prioritas deadline, meminta approval, menjalankan eskalasi, mengirim notifikasi internal, dan merangkum lintas departemen. Peran spesialis tidak saling mengubah data. Semua mutasi lewat service/tool yang terotorisasi.

| ID | Peran | Tanggung jawab utama | Bentuk otomatisasi | Modul kode |
|---|---|---|---|---|
| A1 | CS & Sales | Chat prajual, FAQ, rekomendasi, add-on, follow-up yang diizinkan, intake personalisasi, kirim proof, draf balasan ulasan, eskalasi | Draf → kirim sesuai izin & penulis tunggal | `cs` |
| A2 | Order Admin | Sinkron/impor order, validasi, mapping SKU, rekap order vs unit, permintaan pembatalan, daftar siap atur pengiriman | Dominan otomatis | `orders` |
| A3 | Production Planner | Routing, WO, traveler, antrean, batching, SLA, kapasitas kampanye | Otomatis + approval pengecualian | `production` |
| A4 | Acrylic & Goods Stock | Stok lembar/warna/tebal, offcut, blank setengah jadi, barang jadi; reservasi; forecast | Otomatis baca; mutasi lewat scan/ledger | `inventory` |
| A5 | Supplies & Procurement | Dus, lakban, lem, skrup, baut, kertas label; draft PO; penerimaan barang | PO perlu persetujuan | `inventory` |
| A6 | Design & Prepress | Template CorelDRAW, personalisasi, layout UV per jig, proof, preflight, ekspor | Template otomatis; file final bertahap | `design` |
| A7 | Cutting & Nesting | Batch cutting, nesting lembar/offcut, cutting sheet A4, file siap-buka di mesin | Penjadwalan otomatis; mesin dijalankan operator | `production` |
| A8 | UV Printing | Antrean cetak per jig/lembar, cek print-ready, catatan hasil | Koordinasi + preflight | `production` |
| A9 | Assembly | Tekuk, lem, pasang aksesori, waktu curing, tracking WIP | Instruksi + scan selesai | `production` |
| A10 | Quality Control | Checklist, mismatch, reject, rework, traceability, umpan balik dari ulasan buruk | Validasi aturan + input operator | `production` |
| A11 | Packing & Shipping | Konsolidasi put-wall, pick-list, packing + video, label, handover, alert pickup | Campuran otomatis/fisik | `orders` |
| A12 | Marketplace Ads & Listing | Analisis iklan native, saran bid/budget, usulan perubahan listing & stok publik, kalender kampanye | Saran otomatis; perubahan dibatasi + approval | `growth_finance` |
| A13 | Finance & Margin | HPP, fee marketplace, laba setelah iklan, settlement, rekonsiliasi | Otomatis hitung; audit keuangan | `growth_finance` |
| A14 | Head Manager Intelligence | Dashboard KPI, bottleneck, laporan shift, kesehatan toko, tanya-jawab pemilik berbasis bukti | Otomatis memantau & merangkum | `manager` |

### 4.1 Spesifikasi per peran (trigger → input → output → aturan)

**A1: CS & Sales**
- **Trigger:** chat masuk, order belum dibayar, perubahan pesanan, komplain, pertanyaan pascakirim, personalisasi belum lengkap, ulasan baru. Event keranjang/view **hanya** jika data dan fitur follow-up resmi tersedia.
- **Input:** katalog SKU, harga & promo aktual, stok/kapasitas, SLA produksi, status order/tracking, kebijakan retur, histori chat yang sah diproses.
- **Output:** jawaban berbasis data, rekomendasi ukuran/model & add-on (misalnya baut tambahan, packing kayu), tautan produk yang benar, draf/auto-reply, tag intent, handoff ke manusia, tiket komplain, hasil ekstraksi personalisasi, pengiriman proof, draf balasan ulasan.
- **Aturan:** jangan mengarang stok, ongkir, janji kirim, atau diskon. Jangan menghubungi pembeli dari data keranjang yang tidak diizinkan platform. Satu penulis per thread; selama ChatPlusAI aktif, A1 hanya menyusun draf internal. Jangan mengoreksi ejaan nama personalisasi.

**A2: Order Admin**
- **Trigger:** order baru/berubah, impor data, permintaan pembatalan, resi dicetak, cut-off mendekat.
- **Input:** order line & variasi dari EasyBoss/API resmi, mapping SKU & bundle, deadline, file pelanggan, status platform.
- **Output:** rekap per model (jumlah order & jumlah unit), antrean SKU belum ter-mapping (memblokir WO), daftar order tidak valid, daftar siap atur pengiriman, alert label tercetak padahal produksi/handover belum selesai.
- **Aturan:** setiap print job punya ID unik. Batal/retur wajib direkonsiliasi. Label bukan bukti kirim. Cutting sheet milik A7 dan WO milik A3; A2 tidak menduplikasinya.

**A3: Production Planner**
- **Trigger:** order valid & personalisasi terkunci, perubahan deadline, hasil stasiun, bahan kosong, rework, kampanye mendatang.
- **Input:** routing SKU, BOM, kapasitas mesin/operator per shift, antrean, due date, ukuran batch, waktu proses, prioritas, stok FG/blank.
- **Output:** WO per order line (atau per batch MTS), traveler QR, batch cutting/UV, stasiun berikutnya, WIP board, estimasi risiko terlambat, rencana kapasitas kampanye.
- **Aturan:** operasi dengan dua prasyarat (misalnya blank sudah dipotong + desain disetujui) harus menunggu keduanya. Jangan memaksa semua SKU memakai routing yang sama. Untuk SKU MTS, ambil dari stok FG dulu sebelum membuat WO baru.

**A4: Acrylic & Goods Stock**
- **Trigger:** order baru, reservasi, pemakaian, scrap/offcut, penerimaan pembelian, stock opname, kampanye.
- **Input:** stok lembar per jenis/tebal/warna/ukuran/lot/kondisi, offcut layak pakai, blank, barang jadi, BOM, yield nesting, PO terbuka, pemakaian historis, kalender kampanye.
- **Output:** stok tersedia vs terpesan, kebutuhan 30 hari (termasuk uplift kampanye), saran pemesanan ke A5, alarm stok negatif, laporan scrap & akurasi stok.
- **Aturan:** mutasi stok fisik hanya lewat ledger/scan, bukan tebakan LLM. Offcut layak pakai dicatat terpisah dari scrap.

**A5: Supplies & Procurement**
- **Trigger:** reorder point consumable (dus, lakban, kertas label/resi, lem, skrup/baut, bubble wrap/inner) dan saran bahan akrilik dari A4.
- **Input:** stok aktual, pemakaian menurut BOM & packing BOM, lead time, MOQ, harga historis, anggaran, PO terbuka.
- **Output:** draft PO gabungan per supplier, kuantitas rekomendasi, tanggal paling lambat memesan, perbandingan harga, alert keterlambatan penerimaan, pencatatan penerimaan.
- **Aturan:** tidak boleh checkout atau transfer otomatis. Pemilik menyetujui supplier, nilai, kuantitas, dan total sebelum eksekusi. Mengirim PO ke supplier berarti mengirim pesan atas nama usaha, jadi butuh approval.

**A6: Design & Prepress (CorelDRAW)**
- **Trigger:** order perlu nama, logo, teks, foto, layout khusus, atau cetak UV.
- **Input:** template master, data personalisasi terkunci, file pelanggan, bidang cetak & batas aman, layer putih/varnish, profil printer/RIP, peta slot jig, font berlisensi.
- **Output:** job ticket, proof (PNG/PDF), file sumber CDR, ekspor print-ready (PDF/format RIP), **layout UV yang memetakan order ID ke slot jig** atau ke lembar print-then-cut dengan registration mark. Nama file `ORDERID_LINE_SKU_vN`.
- **Aturan:** pekerjaan template boleh otomatis. Artwork custom, resolusi rendah, lisensi font/logo, CMYK/white ink, registrasi, dan teks sensitif harus lewat QC prepress. Nesting untuk **cutting** bukan tugas A6, melainkan A7. Otomasi CorelDRAW dilakukan lewat makro VBA/VSTA/JavaScript atau COM dari worker Windows lokal, sesuai versi yang terpasang [PV].

**A7: Cutting & Nesting**
- **Trigger:** WO punya material valid dan spesifikasi cutting lengkap. Untuk pola print-then-cut, lembar juga harus sudah dicetak.
- **Input:** pola potong, dimensi, ketebalan, warna, kerf, aturan nesting, ukuran lembar & offcut, jenis mesin (laser CO2/CNC/manual) [PV], kapasitas.
- **Output:** batch per material, cutting sheet A4, file siap-buka di hot folder mesin bila integrasinya terbukti, target qty, pemakaian bahan, hasil aktual, scrap/offcut.
- **Aturan:** nesting dikerjakan algoritme deterministik/engine CAD. AI mengawasi dan menjelaskan, tidak menebak geometri presisi. Mesin dijalankan oleh operator.

**A8: UV Printing**
- **Trigger:** **dependensi routing sudah terpenuhi.** Untuk cut-then-print: blank tersedia + desain lolos preflight. Untuk print-then-cut: lembar tersedia + layout final terkunci.
- **Input:** aset cetak, ukuran, substrat/warna, setting mesin & profil RIP yang disetujui, peta jig, urutan batch, jumlah, lot.
- **Output:** antrean cetak per jig/lembar, checklist proof, hasil baik/reject, kebutuhan cetak ulang, sinkronisasi ke langkah berikutnya.
- **Aturan:** start job, curing, dan perawatan mesin tunduk pada SOP operator. Jangan menyalakan mesin secara otomatis tanpa interlock dan otorisasi.

**A9: Assembly (tekuk / lem / pasang)**
- **Trigger:** langkah sebelumnya selesai sesuai dependensi SKU.
- **Input:** WO, instruksi foto/video, tipe tekuk, posisi lem, waktu curing, jenis baut/skrup, toleransi.
- **Output:** daftar kit komponen, scan langkah selesai, unit bagus/rework, WIP per meja.
- **Aturan:** satu produk bisa punya beberapa operasi. Urutan tekuk vs lem berbeda per model dan wajib terdokumentasi. Jangan mempercepat curing di luar spesifikasi.

**A10: Quality Control**
- **Trigger:** unit akan meninggalkan stasiun dan/atau masuk packing; ada ulasan buruk terkait kualitas.
- **Input:** SKU, gambar standar, qty, dimensi, warna, ketebalan, kualitas UV, kecocokan teks personalisasi dengan file terkunci, kondisi fisik, komponen, toleransi.
- **Output:** pass/fail per unit/lot, foto temuan, tiket rework, root cause, identitas operator.
- **Aturan:** AI boleh membantu deteksi visual dari foto, tetapi pemeriksaan fisik tetap dilakukan operator. Status fail tidak boleh berubah menjadi pass tanpa catatan penyelesaian.

**A11: Packing & Shipping**
- **Trigger:** semua line item lolos QC dan komponen lengkap.
- **Input:** order lengkap, packing BOM, label sah, kurir, SLA, dimensi paket.
- **Output:** slot put-wall, pick-list, checklist packing, **video packing per resi**, label dari sumber resmi, timestamp handover, alert untuk resi tercetak/paket siap yang belum di-pickup.
- **Aturan:** wajib ada scan fisik paket + bukti kurir. Status "diserahkan" tidak boleh berasal dari printer.

**A12: Marketplace Ads & Listing**
- **Trigger:** laporan iklan harian/periodik, target berubah, stok/kapasitas berubah, kalender kampanye.
- **Input:** impression, klik, spend, order/revenue teratribusi, fee, HPP, stock cover, kapasitas, rasio retur/batal, performa listing.
- **Output:** ranking kampanye/SKU, rekomendasi bid/budget, daftar produk bermargin negatif atau berstok kritis yang iklannya harus ditahan, usulan perubahan judul/foto/stok publik, rencana kampanye.
- **Aturan:** iklan hanya di Shopee, Tokopedia, TikTok Shop. Perubahan budget/listing butuh approval + batas harian + rollback. ROAS ≠ laba.

**A13: Finance & Margin**
- **Trigger:** pesanan selesai, biaya pembelian masuk, biaya iklan/fee diterima, refund/retur, settlement.
- **Input:** harga bersih, diskon, komisi & biaya layanan, biaya program ongkir, subsidi, potongan pajak di settlement [PV], refund, biaya bahan, waste, consumable, standar biaya tenaga/mesin, iklan.
- **Output:** margin per SKU/order/kanal, selisih rekonsiliasi, laba setelah iklan, HPP terstandar, rekomendasi harga/iklan.
- **Aturan:** angka final harus berasal dari settlement dan bukti biaya. Angka yang belum lengkap diberi label estimasi. Perlakuan pajak dikonfirmasi ke konsultan; sistem hanya mencatat komponennya.

**A14: Head Manager Intelligence**
- **Trigger:** update WIP, risiko SLA, stok kritis, reject, downtime, backlog, laporan shift, pertanyaan pemilik.
- **Input:** status semua stasiun & order, QC fail, target harian, kapasitas, lembur, absensi (hanya jika disetujui karyawan), metrik kesehatan toko.
- **Output:** dashboard prioritas, 10 order paling berisiko, beban per stasiun, bottleneck, daftar eskalasi, laporan shift/harian, jawaban tanya-jawab pemilik lengkap dengan angka, timestamp, dan sumber.
- **Aturan:** setiap rekomendasi wajib menyertakan sumber data. Pemilik/head manager tetap bertanggung jawab atas penugasan fisik dan keselamatan.

**Catatan efisiensi.** Sebagian besar tugas dijalankan oleh workflow biasa. Claude hanya dipanggil ketika bahasa, klasifikasi, perencanaan, desain, atau penanganan pengecualian benar-benar membutuhkannya. Ini menekan biaya dan memudahkan debugging.

---

## 5. Master data produk, rumus, aturan akrilik, K3

### 5.1 `product_master`

| Field | Kegunaan |
|---|---|
| `internal_sku`, `product_family`, `model_name` | Identitas produk yang tetap walau nama listing berubah |
| `fulfillment_type` (MTO/MTS/HYBRID) (baru) | Menentukan apakah order diambil dari stok FG, memakai blank, atau dibuatkan WO penuh |
| `channel_listing_map[]` | platform + shop_id + item_id + variant_id → SKU internal |
| `listing_components[]` (baru) | Bundle/kit: satu listing → beberapa SKU/komponen |
| `dimension_mm`, `thickness_mm`, `color`, `material_grade` | Acuan cutting, stok, konsistensi produksi |
| `bom_version`, `bom_lines[]` | Bahan per unit: luas/lembar, lem, skrup, dus, inner wrap, dan lainnya |
| `routing_version`, `operations[]`, `dependencies[]` | Urutan UV/cutting/tekuk/lem/QC per model, termasuk pola print-then-cut atau cut-then-print |
| `machine_type` per operasi (baru) | Laser CO2 / CNC / manual / UV flatbed; memengaruhi kerf dan format file |
| `design_template_id`, `print_spec_id`, `jig_id` (baru) | Template CDR, preset cetak/RIP, peta slot jig |
| `personalization_schema` (baru) | Field wajib (nama, tanggal, logo), batas karakter, font yang diizinkan |
| `packing_spec_id`, `qc_spec_id` | Standar inspeksi dan kemasan |
| `labor_standard_min`, `machine_standard_min`, `waste_factor` | Kapasitas, estimasi biaya, forecast |
| `status`, `effective_from`, `approved_by` | Kontrol revisi agar order lama tidak berubah diam-diam |

### 5.2 Rumus

- **Available** = on-hand fisik − reserved untuk WO aktif. Berlaku untuk bahan, blank, dan FG.
- **Reorder point** = pemakaian rata-rata per hari × lead time supplier + safety stock.
- **Target pembelian horizon 30 hari** = forecast 30 hari (baseline + uplift kampanye dalam horizon) + safety stock − available − PO masuk yang dapat dipercaya. Hasilnya dibatasi MOQ, ukuran kemasan, anggaran kas, dan kualitas forecast.
- **Kebutuhan cutting** = qty × kebutuhan bersih per unit ÷ yield nesting (yield sudah memperhitungkan kerf & scrap). Bukan sekadar qty × luas produk.
- **Konversi lembar (baru).** Lembar utuh disimpan dalam satuan *lembar*, offcut dalam *mm × mm*. Luas berguna dihitung dari ukuran nyata, bukan luas total. Ukuran lembar standar mengikuti supplier (misalnya 1220 × 2440 mm) [A].
- **Prioritas eskalasi** = deadline − estimasi sisa waktu proses (slack). Estimasi dibedakan dari tanggal resmi marketplace.
- **HPP per unit (baru)** = bahan (luas × harga per mm² ÷ yield) + consumable BOM + packing BOM + (menit tenaga × tarif) + (menit mesin × tarif) + alokasi scrap/rework.
- **Laba kontribusi per order (baru)** = harga bersih yang diterima (setelah diskon & subsidi) − fee/komisi/biaya layanan marketplace − HPP − alokasi iklan − biaya lain di settlement. Semua dalam rupiah bilangan bulat.

Angka 30 hari adalah horizon perencanaan yang diminta pemilik, bukan hard-code. Hitung ulang bila lead time, tren, kampanye, atau kapasitas berubah.

### 5.3 Aturan khusus produksi akrilik

- Simpan stok per material, tebal, warna, dimensi lembar, lot, dan kondisi. Jangan campur akrilik bening 2 mm dengan bening 3 mm. Bedakan cast vs extruded bila keduanya dipakai [A].
- Catat offcut layak pakai terpisah dari scrap. Nesting harus mempertimbangkan ukuran sisa aktual.
- Jumlah produk selesai cutting ≠ jumlah produk akhir siap kirim.
- **UV:** pisahkan tahap personalisasi, prepress, file final, setting mesin, cetak aktual, dan QC. Catat langkah melepas film pelindung serta membersihkan debu/statis sebelum mencetak. Pakai primer/adhesion promoter bila spesifikasi mengharuskan.
- **Jig UV:** setiap slot punya nomor. Layout cetak dan lembar kerja menunjukkan order ID per slot. QC mencocokkan teks dengan file terkunci.
- **Assembly:** model bisa hanya butuh tekuk, hanya lem, keduanya, pemasangan skrup, atau tanpa assembly sama sekali.
- **Packing:** lindungi dari gores/pecah (film pelindung tetap terpasang, bubble wrap, pelindung sudut). Cek jumlah isi, label, video, dan bukti serah ke kurir.

### 5.4 Kalender & kapasitas (baru v1.1)

- Kapasitas per stasiun per shift (menit tersedia × efisiensi) disimpan sebagai master data.
- Planner membandingkan beban (menit standar × qty) dengan kapasitas untuk 7–14 hari ke depan, termasuk masa kampanye.
- Hari libur nasional dan jadwal kurir disimpan sebagai kalender kerja.

### 5.5 K3 per stasiun (baru v1.1)

| Stasiun | Bahaya utama | Kontrol minimum di checklist |
|---|---|---|
| Laser cutting (jika memakai laser CO2) | Api (akrilik mudah terbakar), asap/uap hasil potong | Operator tidak meninggalkan mesin saat memotong; exhaust/fume extractor & air assist dicek berfungsi sebelum mulai; APAR yang sesuai di dekat mesin; interlock tutup tidak di-bypass; residu dibersihkan |
| CNC router / gergaji (jika ada) | Benda berputar, serpihan, debu, bising | Pelindung mata & telinga, penjepit benda kerja, pengumpul debu |
| UV printer | Tinta UV bisa mengiritasi dan menyensitisasi kulit; cahaya UV | Sarung tangan nitril, hindari kontak kulit, jangan menatap lampu UV, ventilasi, simpan tinta sesuai SDS |
| Tekuk (pemanas akrilik) | Luka bakar, kebakaran | Alas tahan panas, pemanas tidak ditinggal menyala, sarung tangan tahan panas |
| Lem pelarut (misalnya kloroform/diklorometana atau lem akrilik lain) | Uap toksik, iritasi, mudah terhirup | Ventilasi lokal/ruang terbuka, sarung tangan tahan pelarut sesuai SDS, wadah tertutup, jauh dari sumber panas, dilarang makan/minum di area kerja; evaluasi alternatif yang lebih aman bila kualitasnya memadai |
| Packing | Cutter, angkat beban | Cutter berpengaman, aturan angkat |

**Aturan untuk AI:** dilarang menyarankan melewati interlock/SOP, menaikkan target melebihi kapasitas aman, menjalankan mesin tanpa operator, atau mempercepat curing di luar spesifikasi. Laporan insiden/near-miss menjadi alert P0/P1. Simpan SDS (lembar data keselamatan) setiap bahan kimia sebagai dokumen referensi. Pemilik tetap bertanggung jawab memenuhi aturan keselamatan kerja yang berlaku.

---

## 6. Integrasi dan penulis tunggal per fungsi

### 6.1 Matriks konektor

| Sistem | Peran rencana | Jalur integrasi yang disarankan | Status kepastian |
|---|---|---|---|
| Shopee | Order, katalog, logistik, promosi yang diizinkan | Shopee Open Platform / konektor OMS resmi | Perlu akun, scope, dan hak akses; API chat & iklan [PV] |
| Tokopedia + TikTok Shop | Order, listing, stok, logistik, CS bila disetujui | TikTok Shop Partner Center / kanal resmi Indonesia | Model integrasi toko & identitas pesanan [PV] |
| ChatPlusAI | Inbox & CS yang sudah berjalan; referensi fitur & data | API/export/webhook/partner resmi jika disediakan; jika tidak, tetap memakai produknya apa adanya | **Dicek 11 Nov 2026:** situs & manual publik tidak menyebut API/webhook untuk bot pihak ketiga. Yang ada hanya ekspor ulasan dan webhook keluar ke DingTalk untuk alarm. ChatPlusAI sendiri tersambung ke marketplace sebagai ISV resmi. Konfirmasi ke vendor [PV] |
| EasyBoss | OMS/WMS yang sudah berjalan, rekap, resi, stok | API/export CSV/laporan/partner resmi | Akses API belum terverifikasi; **MVP memakai impor file export** |
| CorelDRAW (laptop Windows) | Template, makro, prepress, ekspor | Makro VBA/VSTA/JavaScript; COM dari worker Windows lokal | Scripting didukung vendor [V]. Versi di laptop audit: CorelDRAW Graphics Suite v26. ProgID & komponen VBA [PV] |
| Mesin cutting (laser/CNC) | Job & monitoring | File siap-buka di hot folder (format sesuai software mesin) + scan operator; SDK hanya jika vendor menyediakan | Model mesin & software belum diketahui |
| Printer UV + RIP | Antrean cetak | Ekspor file ke hot folder RIP bila didukung; operator yang memulai cetak | Bergantung vendor/model |
| Printer A4, label QR, thermal resi | Work order, traveler, checklist, resi | Print spooler Windows + template | Bergantung printer/driver |
| Kamera packing | Video bukti per resi | Perekam lokal yang dipicu scan resi | Perlu uji perangkat |
| Kurir (JNE, Pos, SPX, dll.) | Pickup, label, tracking, handover | Lewat marketplace/OMS; API kurir hanya jika resmi | Tidak semua kurir memberi API langsung ke seller |
| Telegram / WhatsApp Business Platform | Notifikasi **internal** | Telegram Bot API / API resmi WhatsApp Business | Bukan untuk pesan ke pembeli; tanpa pustaka WhatsApp tidak resmi |
| Claude API | Penalaran, bahasa, klasifikasi, perencanaan | Messages API + tool use lewat SDK resmi Anthropic | Butuh API key & billing Console, terpisah dari langganan chat |

Hasil verifikasi eksternal di dokumen v1.0 (11 Nov 2026) [S1–S4]:

- situs ChatPlusAI menyebut dukungan inbox lintas Shopee, Tokopedia, dan TikTok Shop;
- EasyBoss memaparkan modul order/inventory/warehouse;
- CorelDRAW mendukung makro/skrip;
- Anthropic menyediakan Claude API dan SDK.

Semua itu **tidak berarti** ada API privat ChatPlusAI/EasyBoss yang bisa langsung dipakai akun pemilik.

### 6.2 Penulis tunggal per fungsi per fase (baru v1.1)

| Fungsi | Fase 0–1 | Fase 2–3 | Fase 4+ (setelah gate lolos) |
|---|---|---|---|
| Ambil data order | EasyBoss (sistem baru mengimpor/membaca) | Sama, atau API resmi read-only | API resmi langsung bila terbukti lebih andal |
| Balas chat pembeli | ChatPlusAI + CS manusia | Sama; A1 hanya membuat draf internal | A1 menjadi penulis untuk toko/alur tertentu **setelah** auto-reply ChatPlusAI dimatikan untuk alur itu |
| Atur pengiriman & cetak resi | EasyBoss | EasyBoss; sistem memberi daftar "siap diatur" | Sistem baru per toko (opsional) |
| Status produksi | Manual | Sistem baru (scan) | Sistem baru |
| Stok bahan & barang | Manual/spreadsheet | Ledger sistem baru | Ledger sistem baru |
| Stok publik & listing | Marketplace/EasyBoss | Sama; A12 memberi usulan | Sistem baru lewat approval |
| Iklan | Manual di marketplace | Manual; A12 memberi saran | Perubahan lewat API sah + approval + batas |

Pada satu waktu hanya ada satu penulis per fungsi per toko. Memindahkan peran penulis adalah perubahan terkontrol: ada tanggal, persetujuan pemilik, uji paralel, dan rencana rollback.

### 6.3 Urutan pemeriksaan yang aman

1. Inventaris nama toko dan shop_id/identitas kanal, tanpa membagikan password ke model AI.
2. Baca export EasyBoss: kolom, waktu refresh, multi-shop, status resi, varian, retur, nomor order, catatan pembeli.
3. Tinjau ChatPlusAI lewat demo/screenshot/data yang diizinkan: inbox, auto-reply, follow-up, knowledge base, takeover manusia, kemampuan integrasi/ekspor.
4. Daftar sebagai developer/seller resmi bila diperlukan. Cek scope API, biaya, rate limit, webhook, serta persyaratan callback/IP per marketplace.
5. Validasi satu order contoh per kanal sampai ID, item, stok, resi, dan tanggal kirim cocok.
6. Uji pembatalan, permintaan pembatalan, pembayaran tertunda, pesanan custom, split order, duplikasi data, dan perubahan listing.
7. Jangan reverse-engineer sistem pihak ketiga, berbagi cookie login, melanggar batas akses, atau melakukan scraping yang dilarang.

### 6.4 Catatan khusus Indonesia

- Dokumentasi TikTok Shop mencatat migrasi Tokopedia Open API lama ke TikTok Shop Partner Center dan perubahan dual-listing (dirujuk v1.0 per 29 Oktober 2026) [S5][PV]. Jangan membuat tiga konektor yang mengasumsikan Tokopedia dan TikTok Shop selalu terpisah. Audit identitas pesanan agar dua feed tidak terhitung ganda.
- CS TikTok Shop punya Customer Service API, tetapi onboarding dan scope-nya bisa memerlukan review [S6]. Cadangannya: ChatPlusAI atau operasi manual yang sah.
- API iklan tiap platform (Shopee Ads, TikTok/Tokopedia Ads) **jangan diasumsikan tersedia** untuk akun pemilik [PV]. Fase 5 dimulai dengan impor laporan iklan.
- Pengingat keranjang/follow-up hanya boleh lewat fitur resmi platform (misalnya voucher atau pesan yang disediakan platform), bila fiturnya ada [PV].

### 6.5 Notifikasi internal (baru v1.1)

- Kanal utama: dashboard (inbox notifikasi per peran) + TV lantai produksi (andon).
- Kanal push opsional: Telegram Bot (mudah, gratis) atau WhatsApp Business Platform resmi (berbayar sesuai tarif Meta). Hanya untuk pemilik/karyawan terdaftar (allowlist), bukan pembeli.
- Isi notifikasi tidak memuat data pribadi pembeli (gunakan order ID internal). Tautan menuju dashboard yang mensyaratkan login.
- Batasi frekuensi: digest untuk P2/P3, kirim segera untuk P0/P1.
- Laporan tim lewat chat (misalnya "lem habis") diubah menjadi input terstruktur lewat tombol/form di dashboard atau scan. OCR foto laporan hanya pelengkap.

---

## 7. Arsitektur teknis

### 7.1 Komponen

```
Sumber data                     Integrasi aman                Sistem pusat
Shopee / Tokopedia / TikTok  →  API resmi / impor file    →   PostgreSQL + antrean job durable
EasyBoss (export)               Polling, dedupe, (webhook     Orchestrator (A0) + tool bertipe
ChatPlusAI (bila tersedia)      via relay, fase lanjut)       Audit log, approval center

Claude API                      Dashboard (web)               Worker Windows lokal
Bahasa, klasifikasi,            Pemilik, head manager,        CorelDRAW (COM/makro), printer,
perencanaan; 14 peran logis     admin, operator (HP/tablet),  scanner, kamera packing,
                                TV lantai produksi            hot folder mesin (jika ada)
```

Aplikasi yang mengendalikan aturan dan audit. Claude tidak memegang kredensial, shell, atau hak mutasi tanpa guardrail.

### 7.2 Topologi bertahap (diperbaiki v1.1)

| Tahap | Topologi | Catatan |
|---|---|---|
| Pilot (Fase 0–2) | Semua di laptop Windows: backend, PostgreSQL, worker, dashboard di LAN | Sinkron order lewat impor file/polling; laptop tidak boleh sleep selama jam kerja |
| Operasional | **Mini-PC yang selalu hidup + UPS** sebagai server LAN (backend, DB, antrean); laptop/PC desain sebagai worker CorelDRAW & printer | Operator tetap bisa bekerja saat internet putus karena server ada di LAN |
| Webhook (opsional) | Relay HTTPS kecil di cloud (VPS atau tunnel terkelola) yang menerima webhook lalu meneruskannya ke antrean lokal | Webhook butuh endpoint HTTPS publik. Koneksi rumahan/CGNAT umumnya tidak bisa menerimanya langsung. Cek syarat callback/IP tiap platform [PV] |
| Cadangan | Backup DB & file desain terenkripsi ke lokasi lain (cloud storage) | Aturan 3-2-1, uji restore berkala |

Laptop bukan server 24 jam yang andal: bisa sleep, reboot, update OS, kehilangan listrik, atau logout. Jangan menjanjikan sistem tersedia ketika laptop mati.

### 7.3 Stack yang direkomendasikan

- **Backend:** Python 3.11+ dengan FastAPI. Cocok untuk otomasi CorelDRAW via COM (pywin32) dan pustaka geometri/nesting. Gunakan TypeScript hanya jika ada alasan kuat.
- **Database:** PostgreSQL, dipasang native di Windows (tidak perlu Docker/WSL). SQLite hanya untuk prototipe satu pengguna, tidak untuk banyak stasiun yang men-scan bersamaan.
- **Antrean job:** antrean durable berbasis PostgreSQL (pola `SELECT … FOR UPDATE SKIP LOCKED` atau pustaka antrean berbasis Postgres) dengan idempotency key, retry, dan dead-letter. Ini menghindari Redis, yang tidak tersedia native di Windows.
- **Frontend:** web dashboard (React) yang responsif untuk HP/tablet operator, plus tampilan TV; RBAC.
- **Worker Windows lokal:** layanan Python terpisah untuk CorelDRAW, print spooler, scanner, kamera, dan hot folder. Berjalan sebagai Windows service/scheduled task dengan restart otomatis.
- **Penyimpanan file:** struktur folder per order/WO (desain, proof, foto QC, video packing, cutting sheet), backup otomatis, pemisahan data sensitif, dan kebijakan retensi video.

### 7.4 Lapisan AI: Claude (diperbaiki v1.1)

**Koreksi atas dokumen 7-agen.** "Claude 3.5 Sonnet" adalah model generasi lama dan tidak boleh dipakai untuk build baru. Frasa "Claude Code API melalui MCP" mencampur tiga hal yang berbeda:

- **Claude API (Messages API + tool use)** adalah runtime sistem yang berjalan terus, memakai API key & billing Console.
- **Claude Code** adalah alat bantu developer untuk *membangun* repositori, bukan runtime 24 jam. Langganan chat Claude ≠ API key.
- **MCP** adalah protokol untuk mengekspos tool ke klien Claude. Di sistem ini MCP **opsional** dan hanya untuk satu hal: server MCP **read-only** agar pemilik bisa bertanya ke data lewat Claude Desktop. Tidak ada tool mutasi lewat MCP.

**Pilihan framework.** Gunakan SDK resmi Anthropic untuk Python (tool use dengan tool runner atau loop manual). Runtime tidak membutuhkan LangChain/FastMCP. Claude Agent SDK (Claude Code sebagai library, sudah membawa tool shell/file) **tidak dipakai** di runtime operasional karena bertentangan dengan prinsip "Claude tidak memegang shell".

**Model.** Harga per 1 juta token (input/output) menurut daftar Anthropic per 3 Nov 2026 [S10]:

| Model | ID | Harga | Peran yang disarankan |
|---|---|---|---|
| Claude Opus 5.5 | `claude-opus-5-5` | $4 / $20 | Default: perencanaan pengecualian, analisis iklan/margin, ringkasan manajer, tanya-jawab pemilik |
| Claude Sonnet 5.5 | `claude-sonnet-5-5` | $2 / $10 | Kandidat untuk draf CS & ekstraksi personalisasi bervolume tinggi, setelah lolos evaluasi |
| Claude Haiku 5.5 | `claude-haiku-5-5` | $0,10 / $0,50 (prompt ≤100K token) | Kandidat untuk klasifikasi intent/tag sederhana bervolume tinggi, setelah lolos evaluasi |

**Cara memilih model.** Mulai dari `claude-opus-5-5` dengan effort rendah/sedang. Lalu bandingkan model yang lebih murah pada **golden set** yang sama, dan turunkan model hanya jika kualitasnya setara. Cache prompt berlaku per model, jadi terlalu banyak tingkat model bisa menghilangkan penghematan dari cache. Harga dan model bisa berubah; cek halaman resmi saat implementasi.

**Penghematan biaya**

- Jangan panggil Claude untuk penjumlahan qty, stok, margin, status sederhana, dedupe, pencetakan, atau webhook.
- Gunakan **prompt caching** untuk prefix yang stabil: instruksi sistem, katalog, kebijakan retur, FAQ. Letakkan konten yang berubah (waktu, isi chat) setelah prefix yang di-cache.
- Gunakan **Batch API** (diskon 50%) untuk tugas yang tidak perlu realtime: ringkasan historis, analisis iklan mingguan, evaluasi.
- Pasang batas biaya harian per rute + kill switch. Catat token & biaya per rute (per 100 chat, per 1.000 order).

**Ilustrasi biaya (bukan janji).** Satu draf balasan CS dengan Sonnet 5.5, dengan asumsi:

- 6.000 token katalog dibaca dari cache (≈$0,10 per 1 juta token);
- 1.000 token konteks baru ($2 per 1 juta token);
- ±800 token output termasuk penalaran ($10 per 1 juta token).

Biayanya ≈ US$0,011 per draf, atau ≈ US$3,2/hari untuk 300 chat. Angka nyata harus diukur dari log penggunaan.

**Kualitas & keselamatan AI (baru v1.1)**

- Siapkan golden set berisi 100–200 percakapan & order nyata yang dianonimkan, rubrik penilaian, dan target yang diturunkan dari baseline.
- **Shadow mode:** AI menyusun draf, manusia yang mengirim. Ukur tingkat penerimaan draf sebelum auto-send diizinkan.
- Setiap klaim faktual (stok, harga, status, estimasi kirim) harus berasal dari hasil tool. Jika tool tidak memberi data, AI menjawab "akan dicek" lalu menyerahkan ke manusia.
- Lakukan uji prompt injection (red-team): pesan pembeli yang mencoba memerintah sistem tidak boleh memicu tool mutasi.
- Catatan teknis untuk developer ada di master prompt (misalnya: forced `tool_choice` tidak didukung di model terbaru, tangani `stop_reason: "refusal"`).

### 7.5 Keamanan dan tata kelola data

- Token OAuth/provider disimpan terenkripsi. Rahasia disimpan di `.env` di luar repo atau di Windows Credential Manager, **bukan** di `config.json` dalam repo. Jangan menaruh password, token, atau data pelanggan lengkap di prompt, log terbuka, repo, atau dokumen.
- RBAC: pemilik, head manager, admin, CS, procurement, desainer, cutting, UV, assembly, QC, packing, iklan.
- Setiap aksi sensitif mencatat actor, tool, object_id, before/after, approval_id, timestamp, dan hasil.
- Minimalkan data pribadi. Alamat/telepon hanya terlihat oleh peran packing/admin yang memerlukannya. Data pembeli dari API marketplace hanya dipakai untuk memenuhi pesanan, sesuai **UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi** dan ketentuan platform.
- Backup terjadwal (DB + CDR/artwork + video sesuai retensi), uji restore, antivirus, HTTPS/TLS di LAN bila memungkinkan, dan pembaruan keamanan rutin.
- Enkripsi disk laptop/mini-PC: Windows 11 Home tidak punya BitLocker penuh. Aktifkan *Device encryption* jika perangkat mendukung, atau gunakan edisi Pro untuk server.
- Pertahanan prompt injection: teks chat pelanggan tidak punya hak memerintah shell, mengubah stok, atau memindahkan uang. Tool adalah API tervalidasi, bukan shell bebas.

### 7.6 Kesiapan laptop yang diperiksa saat audit (baru v1.1)

Pemeriksaan pada 11 Nov 2026 di laptop tempat folder proyek ini berada (belum tentu laptop produksi):

| Item | Status | Tindakan |
|---|---|---|
| OS | Windows 11 Home | Atur jam aktif Windows Update; nonaktifkan sleep selama jam kerja |
| CPU/RAM | AMD Ryzen AI 9 365, ±28 GB RAM | Cukup untuk pilot |
| Python | 3.11.9 terpasang di folder pengguna, **belum ada di PATH** (alias Microsoft Store aktif) | Tambahkan ke PATH / nonaktifkan alias App Execution |
| Node.js / npm | v26.13 / 11.20 | Siap untuk dashboard |
| Git | 2.56 | Siap; repo belum diinisialisasi |
| PostgreSQL | Belum terpasang | Pasang versi native Windows |
| Docker / WSL | Belum terpasang | Tidak wajib untuk stack di atas |
| CorelDRAW | CorelDRAW Graphics Suite v26 (64-bit) terpasang | Cek komponen VBA & ProgID COM pada Fase 0 |

### 7.7 Perangkat pendukung (baru v1.1)

- scanner barcode/QR di setiap stasiun;
- HP/tablet di setiap stasiun (cukup browser);
- printer label kecil untuk traveler QR;
- printer thermal 100×150 mm untuk resi;
- printer A4;
- kamera di meja packing;
- TV/monitor di lantai produksi;
- rak put-wall bernomor dan tray per WO;
- UPS untuk server, router, dan printer;
- koneksi internet cadangan.

Spesifikasi dan jumlahnya ditetapkan pada Fase 0.

---

## 8. Kontrak tool/API

Semua penulisan data lewat service yang memeriksa autentikasi, validasi, otorisasi, dan audit. LLM tidak mengakses database produksi secara langsung untuk mutasi.

| Tool (contoh nama) | Aksi | Guardrail |
|---|---|---|
| `orders.list(filters)` | Baca order + item + SLA | Read-only, paginated, source timestamp |
| `orders.get(order_uid)` | Detail satu order | Masking PII menurut role |
| `orders.sync(channel, cursor)` / `orders.import_file(file)` | Impor/mapping order | Idempotent + checksum; SKU tak dikenal masuk antrean mapping |
| `orders.generate_work_orders(order_uid)` | Buat WO + traveler | SKU/BOM/routing valid, pembayaran terverifikasi, personalisasi terkunci |
| `orders.handle_cancel_request(order_uid, decision)` (baru) | Terima/tolak permintaan batal | Approval CS lead; dalam batas waktu platform; penulis tunggal |
| `orders.list_ready_to_arrange()` (baru) | Daftar order siap atur pengiriman | Read-only |
| `shipping.arrange_shipment(order_uid, method)` (baru) | Atur pengiriman/ambil resi | Hanya jika sistem ini penulis untuk toko tersebut; state `ready_to_pack` atau sesuai kebijakan; dedupe |
| `orders.print_label(order_uid, template)` | Antrikan cetak label | Cek ID printer, dedupe, audit reprint |
| `labels.void_or_reprint(label_id, reason)` (baru) | Batalkan/cetak ulang label | Alasan wajib; approval admin |
| `personalization.extract(order_uid)` (baru) | Usulkan teks/logo dari catatan & chat | Output berupa usulan + sumber + tingkat keyakinan; tidak pernah mengunci otomatis |
| `personalization.lock(request_id, evidence)` (baru) | Kunci data final | Wajib ada bukti persetujuan pembeli atau keputusan CS |
| `inventory.check(item_id, qty, unit)` | Baca stok riil/available | Kembalikan unit & umur data |
| `inventory.reserve(job_id, lines)` | Reservasi bahan/blank/FG | Transaksi atomik, stok tidak boleh negatif |
| `inventory.post_consumption(scan_event)` | Catat pemakaian/scrap/offcut | Autentikasi operator/perangkat, traceability |
| `inventory.receive(po_id, lines)` (baru) | Catat penerimaan barang | Dicocokkan dengan PO; selisih menjadi exception |
| `inventory.adjust(item_id, delta, reason)` (baru) | Penyesuaian/opname/write-off | Di atas ambang butuh approval |
| `procurement.propose_po(supplier_id, lines)` | Draft PO | Tidak melakukan pembelian |
| `procurement.submit_po(approved_draft_id)` | Kirim PO resmi | Approval pemilik, batas total, idempotency |
| `design.create_proof(work_order_id, template_id)` | Buat proof | Versioning, font/aset tervalidasi |
| `design.export_print_ready(approved_proof_id)` | Ekspor file final + layout jig | Preflight + approval + worker lokal |
| `production.mark_operation(job_id, step, counts)` | Update hasil stasiun | Prasyarat dicek, autentikasi scan |
| `qc.record_result(job_id, unit_or_lot, result)` | QC pass/fail | Alasan wajib untuk reject |
| `packing.verify_order(order_uid, scanned_items)` | Verifikasi paket lengkap | Semua item QC pass + cocok dengan label |
| `packing.attach_video(package_id, file_ref)` (baru) | Tautkan video packing | Berasal dari worker lokal; hash file disimpan |
| `shipping.mark_handover(package_id, evidence)` | Catat serah fisik | Bukti dari operator/kurir, bukan dari cetak resi |
| `returns.record(order_uid, details)` / `returns.compile_evidence(order_uid)` (baru) | Catat retur / susun bukti | Penyusunan bukti read-only; keputusan oleh manusia |
| `cs.get_context(thread_id)` | Ambil fakta produk/order | PII dibatasi, source of truth |
| `cs.send_reply(thread_id, text)` | Kirim pesan | Penulis tunggal + kebijakan platform + eskalasi |
| `cs.send_proof(thread_id, proof_id)` (baru) | Kirim proof ke pembeli | Template transaksional; penulis tunggal |
| `reviews.draft_reply(review_id)` / `reviews.post_reply(approval_id)` (baru) | Balas ulasan | Approval sebelum diposting |
| `catalog.propose_change(...)` / `catalog.apply_approved_change(approval_id)` (baru) | Ubah listing/stok publik | Approval + rollback |
| `ads.propose_changes(campaign_ids)` | Saran bid/budget | Berdasarkan stok/margin/batas |
| `ads.apply_approved_change(approval_id)` | Terapkan perubahan budget bila API sah | Allowlist kampanye + spend cap + rollback |
| `notify.internal(target, severity, message, object_ref)` (baru) | Notifikasi internal | Tanpa PII pembeli, rate limit, allowlist penerima |
| `metrics.query(metric_name, filters)` (baru) | Data untuk tanya-jawab pemilik | Read-only, hanya metrik yang di-whitelist (bukan SQL bebas) |
| `manager.get_exception_queue()` | Daftar hambatan | Read-only, sertakan bukti |

**Kontrak respons minimum:** `ok`, `data`, `source`, `source_timestamp`, `request_id`, `idempotency_key`, `warnings`, `errors`. Untuk mutasi, tambahkan `audit_event_id`, `approval_id`, `before`, `after`.

**Aturan retry.** Retry hanya untuk kegagalan sementara. Tindakan berisiko memakai idempotency key, verifikasi hasil, dan dead-letter queue jika gagal berulang. Jangan membuat resi/PO/chat ganda ketika API timeout.

---

## 9. Model data, state machine, event

### 9.1 Entitas minimum

| Entitas | Field inti |
|---|---|
| `marketplace_accounts` | platform, shop_id, authorized_scopes, token_ref, status, writer_flags (fungsi yang ditulis sistem ini) |
| `product_master` | internal_sku, name, variant, dimensions, fulfillment_type, status, bom_version, routing_version |
| `listing_mappings` | platform, shop_id, listing_id, variant_id, internal_sku |
| `listing_components` (baru) | listing_mapping_id, internal_sku/komponen, qty |
| `orders` | order_uid, platform, shop_id, external_order_id, paid_at, ship_by, platform_status, buyer_note |
| `order_lines` | line_uid, order_uid, internal_sku, qty, customization_ref, price, line_status |
| `personalization_requests` (baru) | request_id, line_uid, fields, source_refs, state, revision_count, approved_evidence, locked_at |
| `cancellation_requests` (baru) | order_uid, requested_at, platform_deadline, wip_cost, decision, decided_by |
| `bom_lines` | internal_sku, version, item_id, qty_per_unit, unit, yield_assumption |
| `routing_steps` | internal_sku, version, step_id, station, machine_type, predecessor_steps[], qc_required |
| `work_orders` | work_order_id, line_uid / batch_ref, qty, priority, state, due_at, routing_version, traveler_code |
| `operation_runs` | work_order_id, step, planned_qty, good_qty, reject_qty, operator_id, station_id, timestamps |
| `items` (baru) | item_id, type (RAW/CONSUMABLE/OFFCUT/SEMI_FINISHED/FINISHED_GOOD), spesifikasi, unit, reorder_point |
| `stock_ledger` / `material_lots` | item_id, lot, dimensions, qty_delta, reason, ref, on_hand_after, reserved, unit |
| `suppliers` (baru) | supplier_id, nama, lead_time, MOQ, kontak (akses terbatas) |
| `purchase_orders` | po_id, supplier_id, lines, status, approval_id, expected_receipt |
| `design_jobs` | job_id, template_id, jig_id, source_file, proof_version, approval, print_ready_path |
| `stations` / `machines` (baru) | station_id, machine_type, kapasitas per shift, status (aktif/down) |
| `operators` / `shifts` (baru) | operator_id, role, station_id, shift (data absensi hanya dengan persetujuan) |
| `qc_results` | job_id, unit_or_lot, result, reason, photo_refs, operator_id |
| `packages` / `handover_events` | package_id, order_uid, label_id, putwall_slot, packed_at, video_ref, handover_at, courier_event |
| `returns` (baru) | return_id, order_uid, reason, evidence_refs, decision, inspection_result |
| `chat_threads` / `message_log` | thread_id, platform, shop_id, order_uid, sender, message_id, sent_at, writer_system |
| `reviews` (baru) | review_id, platform, order_uid, rating, text, reply_status |
| `campaign_calendar` (baru) | campaign_id, platform, tanggal, uplift_factor, sku_fokus |
| `ads_daily_stats` | platform, campaign_id, day, spend, sales_attributed, orders, impressions, clicks |
| `cost_entries` / `settlements` | order_uid, cost_type, amount_idr, evidence_ref, is_estimate |
| `approvals` / `audit_events` | action, object_ref, requested_by, approved_by, limit, timestamp, result |
| `exceptions` / `notifications` | type, severity, object_ref, assigned_to, due_at, resolution |

Unique key order adalah `platform + shop_id + external_order_id`, dan setiap order line punya ID sendiri. Untuk Tokopedia/TikTok yang terintegrasi, audit identitas pesanan agar dua feed tidak terhitung ganda.

### 9.2 Konvensi data (baru v1.1)

- **ID internal:** UUIDv7/ULID. ID eksternal disimpan sebagai teks apa adanya.
- **Waktu:** `timestamptz` dalam UTC. Tampilan dan cut-off dalam WIB (Asia/Jakarta).
- **Uang:** rupiah bilangan bulat (BIGINT), tidak pernah float.
- **Satuan:** dimensi dalam mm; luas dengan satuan eksplisit; qty unit berupa bilangan bulat; consumable berupa desimal + satuan.
- **Versi:** master data berversi (`effective_from`). Order lama menunjuk versi yang dipakai saat order dibuat.

### 9.3 State machine (baru v1.1)

- **`order_line.production_state`:** `pending_validation → awaiting_personalization → ready_for_planning → in_production → qc_passed → ready_to_pack`. Cabang: `on_hold`, `rework`, `cancelled`.
- **`work_order.state`:** `created → material_reserved → released → in_progress(step) → qc_pending → qc_passed → closed`. Cabang: `qc_failed → rework`, `on_hold`, `cancelled`.
- **`package.fulfillment_state`:** `not_ready → ready_to_pack → shipment_arranged → label_printed → packed → awaiting_pickup → handed_over → carrier_scanned → delivered`. Cabang: `pickup_failed`, `label_voided`, `returned`.
  - `handed_over` mensyaratkan `packed` + bukti.
  - Urutan `shipment_arranged`/`label_printed` terhadap `packed` boleh berbeda sesuai kebijakan §3.6.
- **`personalization_request`:** lihat §3.5.
- **`purchase_order`:** `draft → pending_approval → approved → sent → partially_received → received → closed`. Cabang: `rejected`, `cancelled`.
- **`exception`:** `open → assigned → in_progress → resolved → verified`. Cabang: `wont_fix` (wajib dengan alasan).
- **`approval`:** `requested → approved | rejected | expired`.

Transisi di luar daftar ini ditolak oleh service dan dicatat.

### 9.4 Event standar

**Order & personalisasi:** `order.received`, `order.paid`, `order.validated`, `order.changed`, `order.cancel_requested`, `order.cancelled`, `sku.unmapped`, `personalization.requested`, `personalization.received`, `personalization.proof_sent`, `personalization.approved`, `personalization.timeout`.

**Produksi:** `work_order.created`, `work_order.on_hold`, `material.reserved`, `material.shortage`, `design.proof_ready`, `design.approved`, `cutting.completed`, `uv.completed`, `bending.completed`, `gluing.completed`, `assembly.completed`, `qc.passed`, `qc.failed`, `rework.opened`.

**Pengiriman & retur:** `packing.completed`, `packing.video_saved`, `shipment.arranged`, `label.printed`, `label.voided`, `pickup.requested`, `pickup.failed`, `courier.handover_confirmed`, `carrier.scan_received`, `return.requested`, `return.received`, `review.received`.

**Stok, mesin, dan lainnya:** `supplier.po_approved`, `stock.received`, `stock.adjusted`, `stocktake.completed`, `machine.down`, `machine.up`, `ad.change_approved`, `campaign.upcoming`, `safety.incident_reported`.

Setiap event memuat `event_id`, `occurred_at`, `received_at`, `shop_id`, `object_id`, `actor`, `source`, `payload_version`, dan `idempotency_key`.

---

## 10. Matriks otorisasi AI vs manusia

| Tindakan | Mode awal | Penanggung jawab |
|---|---|---|
| Membaca & merekap pesanan | Otomatis | AI + audit data |
| Membuat WO, traveler, cutting sheet dari SKU valid | Otomatis | Admin/planner memantau |
| Menandai selesai cutting/UV/assembly | Scan/input operator | Operator stasiun |
| Menjawab FAQ berdasarkan katalog sah | Draf dulu; auto hanya bila lolos shadow mode & izin terbukti | CS lead |
| Mengekstrak personalisasi | Otomatis sebagai usulan | Desainer/CS memverifikasi |
| Mengirim proof ke pembeli (baru) | Draf → kirim setelah dicek prepress | CS lead / desainer |
| Follow-up pembeli yang pernah bertanya | Hanya jika kanal & kebijakan mengizinkan | CS lead |
| Pesan promosi dari data keranjang | Tidak diaktifkan tanpa hak akses & dasar kebijakan | Pemilik + CS lead |
| Menjawab permintaan pembatalan (baru) | Approval, dalam batas waktu platform | CS lead / pemilik |
| Mengatur pengiriman & cetak resi (baru) | Penulis tunggal (EasyBoss lebih dulu); sistem hanya jika sudah ditetapkan | Admin |
| Membalas ulasan (baru) | Draf → approval | CS lead |
| Mengirim PO, membayar supplier | Approval eksplisit; pembayaran selalu manual | Pemilik |
| Mengganti harga, promo, stok publik, listing | Approval | Pemilik / admin e-commerce |
| Mengubah budget/bid iklan | Approval + batas rupiah + rollback | Pemilik |
| Mengubah BOM/routing/template master (baru) | Approval + versi baru | Head manager / pemilik |
| Penyesuaian stok / write-off di atas ambang (baru) | Approval | Head manager |
| Override prioritas produksi (baru) | Dilakukan manusia, tercatat | Head manager |
| Membuat proof desain template | Otomatis | Desainer/prepress |
| Mengirim file final ke mesin / menjalankan mesin | Approval prepress/operator + SOP K3 | Operator berwenang |
| Menerima reject QC sebagai lolos | Tidak boleh otomatis | QC lead |
| Refund, pembatalan, konflik pelanggan | Approval + kebijakan platform | CS lead / pemilik |
| Menyatakan paket sudah diserahkan | Hanya dari bukti handover/scan | Packing lead |

Setelah masa uji, auto-approval boleh diterapkan untuk tindakan berisiko rendah dengan batas terukur dan prosedur rollback. Ini bukan berarti otonomi AI dinaikkan secara menyeluruh.

---

## 11. Dashboard, alert, tanya-jawab pemilik

### 11.1 Panel utama

1. **Penjualan:** order dibayar per marketplace, order & unit per SKU, GMV vs pendapatan bersih, pembatalan, retur, order terlambat.
2. **Produksi:** WO baru, WIP per stasiun, menunggu personalisasi/proof, menunggu UV, menunggu tekuk/lem, rework, QC, siap packing, keterlambatan per departemen.
3. **Resi vs kirim:** order siap diatur pengiriman, label dicetak >X jam tetapi belum packing, packing selesai tetapi belum handover, handover tetapi belum discan kurir.
4. **Stok:** days of cover per akrilik (tebal/warna), offcut, blank, FG, consumable kritis, PO belum datang, scrap, akurasi stok, kesiapan kampanye.
5. **Iklan:** spend, penjualan teratribusi, ROAS/ACOS, biaya per order, kontribusi setelah fee & HPP, SKU berstok kritis yang iklannya masih menyala.
6. **Kualitas:** defect rate, waktu rework, reject per model/stasiun, salah packing, retur karena kualitas, ulasan ≤3 bintang.
7. **Profitabilitas:** margin per produk/kanal/promosi setelah iklan, ongkir/packaging, bahan, waste.
8. **Kesehatan toko (baru):** keterlambatan kirim, pembatalan oleh penjual, tingkat & waktu respons chat, rating, poin penalti. Definisi mengikuti ketentuan resmi tiap platform.
9. **Operasi AI:** jumlah auto-reply, handoff, tingkat penerimaan draf, error tool, biaya Claude API per rute, approval tertunda, exception terbuka.
10. **TV lantai produksi (baru):** antrean per stasiun, order prioritas/terlambat, target vs aktual shift. Tanpa data pribadi pembeli.

### 11.2 Alert prioritas

| Prioritas | Pemicu | Respons |
|---|---|---|
| P0, kritis | Risiko data ganda/kehilangan order, aksi uang tanpa approval, kebocoran data, insiden keselamatan | Hentikan otomasi terkait, segera eskalasi ke pemilik |
| P1, tinggi | Deadline kirim mendekat, kekurangan bahan yang memblokir, banyak label belum diserahkan, permintaan pembatalan menunggu keputusan, personalisasi mendekati timeout | Tugaskan head manager + operator/CS terkait |
| P2, sedang | QC fail, desain tidak lengkap, bahan di bawah reorder point, kampanye bermargin negatif, ulasan buruk | Tiket dengan due time & rekomendasi |
| P3, info | Rekap shift, saran jadwal, peluang nesting lebih efisien | Ringkasan dashboard/digest |

### 11.3 Tanya-jawab pemilik berbasis bukti (baru v1.1)

- **Antarmuka:** kolom tanya di dashboard. Opsional: bot Telegram khusus pemilik (allowlist) atau server MCP read-only untuk Claude Desktop.
- **Sumber jawaban:** Claude hanya menjawab dari `metrics.query` dan tool baca. Setiap jawaban mencantumkan angka, periode, timestamp sumber, dan tautan ke tampilan dashboard. Estimasi diberi label.
- **Pertanyaan yang wajib bisa dijawab:**
  - "Hari ini total model A berapa unit, dan muncul di berapa order? Pisahkan Shopee/Tokopedia/TikTok."
  - "Tampilkan resi yang dicetak sebelum jam 12 tetapi belum ada bukti handover."
  - "Akrilik bening 3 mm cukup sampai kapan jika permintaan seperti 14 hari terakhir? Bagaimana jika 12.12 naik 3×?"
  - "WO UV mana yang tertahan karena proof belum disetujui pembeli?"
  - "Kalau iklan SKU X ditambah, kapasitas cutting dan UV cukup tidak?"
  - "Berapa estimasi laba SKU Y setelah fee, bahan, packing, dan alokasi iklan?"
  - "Permintaan pembatalan mana yang harus diputuskan hari ini, dan berapa biaya WIP-nya?"

---

## 12. SOP stasiun dan pengecualian

### 12.1 SOP operator per stasiun

- **Semua stasiun:** scan traveler sebelum mulai dan setelah selesai ("tanpa scan, tidak pindah"). Cek checklist K3 stasiun di awal shift.
- **Cutting:** scan batch → cocokkan material/tebal/warna → cek exhaust & air assist (laser) → proses tanpa meninggalkan mesin → input good/reject/offcut → scan pindah stasiun.
- **Desain & UV:** cek personalisasi terkunci → proof → approve → ekspor final + layout jig → label file job → lepas film pelindung & bersihkan → pasang di jig sesuai nomor slot → cek setting/RIP → cetak → catat good/reject → pindah ke langkah berikutnya.
- **Tekuk & lem:** scan job → ikuti instruksi model → nyalakan ventilasi & pakai APD untuk lem → catat good/reject → tunggu curing → serahkan ke QC/stasiun berikutnya.
- **QC:** cocokkan SKU, jumlah, teks personalisasi vs file terkunci, hasil cetak, ukuran, kebersihan, dan komponen → pass/rework/reject → foto bila ada masalah.
- **Konsolidasi:** unit yang lolos QC masuk ke slot put-wall order-nya; sistem menandai order yang sudah lengkap.
- **Packing:** scan order (kamera mulai merekam) → tampilkan item & jumlah → scan semua item → kemas sesuai SOP → pastikan label cocok → tandai packed (video tersimpan) → serahkan fisik ke kurir & rekam buktinya.

### 12.2 Kondisi yang harus diuji sejak awal

- Order dibatalkan setelah resi dicetak, sebelum cutting, sesudah cutting, atau sebelum handover. Permintaan pembatalan untuk produk custom yang sedang diproduksi.
- Order yang sama masuk lewat webhook + polling + export EasyBoss.
- Satu order berisi dua model/varian, dan satu unit gagal QC.
- Model yang butuh UV dan tekuk/lem dengan urutan khusus; pola print-then-cut dan cut-then-print.
- Pesanan custom tanpa file/logo, teks salah ejaan, gambar beresolusi rendah, pembeli tidak merespons proof.
- Total luas stok cukup, tetapi tidak ada lembar/offcut yang memenuhi dimensi.
- Listing baru yang SKU-nya belum ter-mapping; bundle dengan komponen yang stoknya habis.
- Barang sudah dikemas, tetapi kurir belum mengambil hingga cut-off; pickup gagal.
- Barang hilang/rusak, retur, refund parsial, sengketa (butuh video packing), perubahan pesanan.
- Internet putus, Claude API error, marketplace down, printer macet, CorelDRAW crash, listrik padam.
- Operator salah scan, curing belum selesai, scrap belum dikurangi, mesin rusak.
- Lonjakan kampanye melebihi kapasitas.

**Fallback.** Jika AI atau koneksi gagal, tim tetap bekerja dari antrean terakhir di server LAN dan traveler fisik. Event diimpor/disinkronkan setelah pulih. Order tidak boleh hilang karena AI mati.

---

## 13. Roadmap bertahap

Durasi bersifat **indikatif**, dengan asumsi 1 developer dibantu Claude Code dan data/akses tersedia tepat waktu. Ini bukan komitmen.

| Fase | Deliverable | Gate sebelum lanjut | Durasi indikatif |
|---|---|---|---|
| 0. Audit & normalisasi | Daftar toko, contoh export EasyBoss, alur ChatPlusAI, 20–50 SKU (BOM/routing/tipe pemenuhan), mesin/printer & software, role karyawan, kebijakan personalisasi & pembatalan, inventaris K3, golden set awal | Pemilik menyetujui pemetaan, sumber data, dan kebijakan | 1–2 minggu |
| 1. Integrasi read-only | Impor order (file EasyBoss dulu), mapping SKU, ID kanonik, dashboard order vs unit & SLA, alert resi vs handover | Rekonsiliasi sampel sama dengan sumber | 2–3 minggu |
| 2. Admin + produksi | WO + traveler QR, cutting sheet A4, antrean desain/UV, scan WIP, QC, put-wall, packing board + video, exception center, notifikasi internal, TV lantai | Order uji end-to-end lolos tanpa kehilangan item; operator memakai scan ≥2 minggu | 3–5 minggu |
| 3. Stok + procurement | Ledger (bahan, consumable, offcut, blank, FG), reservasi, forecast 30 hari + kalender kampanye, draft PO | Stock opname cocok, stok negatif nol, audit PO lolos | 2–3 minggu |
| 4. CS & desain | Knowledge base, draf CS (shadow mode), intake personalisasi & proof, otomasi template CorelDRAW + preflight + layout jig | Kualitas draf & prepress memenuhi target dari baseline; red-team lulus | 3–6 minggu |
| 5. Iklan, keuangan, listing | Impor laporan iklan, ROAS/ACOS, margin & settlement, rekomendasi budget, usulan listing | Data iklan/settlement teruji, approval bekerja | 2–4 minggu |
| 6. Optimisasi lanjut | Nesting, kapasitas prediktif, analitik kualitas, integrasi mesin (setelah ada SDK vendor & cek K3), otomasi lebih tinggi | Error rate rendah, rollback & audit siap | Berkelanjutan |

**Prioritas MVP:** A2 Order Admin, A3 Planner, A4 Stok (dasar), A10 QC, A11 Packing/Shipping, dan A14 Head Manager, dengan A0 versi minimal. A1 dan A6 masuk setelah sumber data dan template matang.

### 13.1 Paket minimum MVP

- Impor dari 1 sumber order yang andal + ID kanonik; bisa diperluas ke 3 kanal.
- SKU mapping, BOM, routing, tipe pemenuhan, dan inventaris bahan minimal untuk produk terlaris.
- Dashboard order per SKU (jumlah order vs jumlah unit) dan SLA.
- WO + traveler QR otomatis, cutting sheet A4, daftar job desain/UV.
- Board scan di cutting, UV, assembly, QC, dan packing; put-wall; video packing.
- Alert resi dicetak tetapi belum diserahkan; daftar order siap atur pengiriman.
- Approval center, audit log, backup, dan mode manual.

---

## 14. Kriteria keberhasilan dan uji terima

Uji fungsional (1–15 dari v1.0, 16–24 baru):

1. Satu order dari tiap kanal tercatat tepat satu kali meski disinkronkan berulang.
2. Rekap model A/B menghasilkan dua angka yang akurat: jumlah order dan jumlah unit.
3. Order campuran tidak bisa dipacking jika satu SKU belum lolos QC.
4. Resi tercetak tidak menghasilkan status "diserahkan/dikirim" sebelum ada handover/scan yang sah.
5. BOM dan routing yang berbeda menghasilkan langkah dan material yang berbeda.
6. Reservasi tidak membuat stok available negatif; perubahan stok dapat diaudit.
7. Draft PO tidak dieksekusi sebelum ada approval yang valid.
8. AI CS tidak mengarang stok/promosi/status; kasus yang meragukan dialihkan ke manusia.
9. Desain personalisasi sesuai order, lengkap dengan file, versi, approval, dan hasil preflight.
10. Budget iklan tidak berubah tanpa approval/batas.
11. Retur/batal/refund memicu pembaruan perhitungan dan status yang konsisten.
12. Jika printer, internet, Corel, atau Claude gagal, antrean dan fallback manual tetap bekerja.
13. Setiap tool write menghasilkan log siapa/kapan/objek/hasil dan dapat direkonsiliasi.
14. Waktu kirim dan bottleneck dapat ditelusuri dari event, bukan dari ingatan operator.
15. Setiap role hanya bisa melihat dan mengubah data sesuai kewenangannya.
16. Teks personalisasi hasil ekstraksi identik karakter-per-karakter dengan sumbernya; ketidakpastian memicu konfirmasi, bukan koreksi diam-diam.
17. Layout jig memetakan setiap order ke slot yang benar; QC menolak unit yang teksnya tidak cocok dengan file terkunci.
18. WO tidak dibuat untuk SKU yang belum ter-mapping; SKU tersebut muncul di antrean mapping.
19. Permintaan pembatalan menahan WO dan memunculkan alert P1 berisi biaya WIP sebelum batas waktu.
20. Setiap paket yang diserahkan punya video packing yang tertaut ke resinya.
21. Order MTS diambil dari stok FG sebelum WO baru dibuat; bundle mengurangi stok semua komponennya.
22. Forecast yang horizonnya mencakup kampanye menghasilkan kebutuhan lebih besar dari baseline dan memicu draft PO tepat waktu sesuai lead time.
23. Hanya satu sistem yang menulis untuk setiap fungsi per toko (uji: jika dua penulis dikonfigurasi, sistem menolak).
24. Notifikasi internal tidak memuat nama/alamat/telepon pembeli.

Target numerik ditetapkan dari baseline: SLA, salah packing, waktu rekap admin, tingkat chat terselesaikan, scrap cutting, biaya AI, dan tingkat penerimaan draf. Jangan menetapkan angka kinerja palsu tanpa baseline.

---

## 15. Data dan akses yang harus disiapkan pemilik

| Prioritas | Yang dibutuhkan | Contoh bentuk aman |
|---|---|---|
| Wajib | Daftar toko Shopee/Tokopedia/TikTok Shop dan status integrasinya | Nama toko, ID toko non-rahasia |
| Wajib | Contoh export EasyBoss (order, resi, produk, gudang, catatan pembeli) | CSV/XLSX dummy atau data yang dianonimkan |
| Wajib | Struktur kategori, kode model, varian, SKU, bundle | Tabel SKU master |
| Wajib | BOM 20–50 model utama, bahan/tebal/warna, consumable per unit, tipe pemenuhan (MTO/MTS/hybrid) | Spreadsheet material per unit |
| Wajib | Routing tiap model (termasuk print-then-cut / cut-then-print) dan toleransi QC | Diagram/lembar SOP |
| Wajib | Jumlah operator, stasiun cutting/UV/tekuk/lem/QC/packing, kapasitas per shift | Tabel kapasitas |
| Wajib | Daftar printer & mesin: jenis cutting (laser/CNC), software mesin, model UV & RIP, format file | Model & foto konfigurasi, tanpa password |
| Wajib | Format cutting sheet A4, contoh label/resi, contoh jig UV dengan penomoran slot | Contoh dengan identitas pelanggan disensor |
| Wajib (baru) | Kebijakan personalisasi: batas revisi, batas waktu respons pembeli, tindakan bila pembeli tidak merespons, masa pengemasan per listing | Dokumen kebijakan singkat |
| Wajib (baru) | Kebijakan pembatalan untuk produk custom & siapa yang menyetujuinya | Dokumen kebijakan singkat |
| Penting | Data 30–90 hari: permintaan, stok masuk/keluar, pembelian | Export per hari/SKU/material |
| Penting | Harga supplier, lead time, MOQ, supplier alternatif | Tabel pembelian, nominal boleh disamarkan |
| Penting | Template CDR, contoh UV ganci/plakat/tuding, font berlisensi, profil warna | Sampel yang diizinkan |
| Penting | Aturan CS, FAQ, janji produksi, retur/refund, contoh eskalasi, add-on yang ditawarkan | SOP dan percakapan anonim |
| Penting | Akses resmi developer/partner, kemampuan export ChatPlusAI/EasyBoss | Dokumen scope dan bukti menu, bukan password |
| Penting (baru) | Kalender kampanye tahun lalu & data penjualan selama kampanye | Export per tanggal |
| Penting (baru) | SDS bahan kimia (lem, tinta UV, pembersih) & daftar APD/APAR | Dokumen dari supplier |
| Opsional | Ads spend, settlement, fee, HPP, biaya mesin/tenaga | Export finance/ads |
| Opsional (baru) | Penerima notifikasi internal & kanalnya (dashboard/Telegram/WA) | Daftar peran; jangan menulis nomor pribadi di dokumen |

**Belum diketahui (simpan sebagai open questions, jangan dikarang):** jumlah toko per kanal, total varian SKU, volume order/chat harian, model mesin cutting/UV & software-nya, struktur folder desain, ukuran tim, API scope yang disetujui, budget AI bulanan, data stok saat ini, kebijakan personalisasi/pembatalan, dan apakah laptop audit sama dengan laptop produksi.

---

## 16. Register risiko (baru v1.1)

| # | Risiko | Dampak | Mitigasi | Pemilik |
|---|---|---|---|---|
| R1 | Akses API marketplace/ChatPlusAI/EasyBoss tidak disetujui | Integrasi tertunda | Mulai dari impor file; adapter mock; jangan bergantung pada satu jalur | Developer + pemilik |
| R2 | Operator tidak konsisten men-scan | Data WIP salah, dashboard tidak dipercaya | Aturan "tanpa scan tidak pindah", UI satu ketukan, pelatihan, head manager sebagai penggerak | Head manager |
| R3 | Double action (dua sistem membalas chat/mencetak resi) | Pelanggan bingung, resi ganda | Tabel penulis tunggal §6.2, writer_flags per toko, uji nomor 23 | Developer |
| R4 | AI CS mengarang fakta | Komplain, penalti | Jawaban berbasis tool, shadow mode, golden set, handoff | CS lead |
| R5 | Salah nama/teks personalisasi | Produksi ulang, ulasan buruk | Ekstraksi persis + konfirmasi, layout jig ber-ID, QC teks | Desainer + QC |
| R6 | Laptop mati/sleep/update | Sistem berhenti | Mini-PC + UPS untuk operasional, fallback manual | Pemilik |
| R7 | Kebocoran data pembeli/token | Pelanggaran UU PDP & ketentuan platform | Enkripsi, RBAC, masking, tanpa PII di notifikasi/prompt | Developer |
| R8 | Biaya API melonjak | Anggaran terlampaui | Batas harian, kill switch, caching, batch, monitoring per rute | Developer |
| R9 | Perubahan kebijakan/API platform (misalnya migrasi Tokopedia) | Konektor rusak | Adapter terisolasi, monitoring error, audit berkala | Developer |
| R10 | Lonjakan kampanye melebihi kapasitas | Telat kirim, penalti | Kalender kampanye, produksi stok lebih awal, rencana lembur, tahan iklan SKU kritis | Head manager |
| R11 | Insiden keselamatan (api laser, uap pelarut) | Cedera, kerugian | Checklist K3 §5.5, APAR, ventilasi, AI tidak menyarankan bypass | Pemilik |
| R12 | Sengketa barang pecah/kurang tanpa bukti | Kerugian akibat refund | Video packing per resi, foto QC | Packing lead |

---

## 17. Adopsi tim dan pelatihan (baru v1.1)

- Mulai dari satu keluarga produk secara end-to-end sebelum diperluas.
- Pelatihan singkat per stasiun (±30 menit) + poster SOP ber-QR di setiap meja.
- Head manager bertanggung jawab atas adopsi; adakan tinjauan mingguan untuk masalah dan usulan perbaikan dari operator.
- Metrik per operator tidak dipakai untuk sanksi selama 2 bulan pertama. Data absensi/kinerja individu hanya dipakai dengan pemberitahuan dan persetujuan.
- **RACI ringkas:**
  - pemilik: approval & kebijakan;
  - head manager: operasi & adopsi;
  - admin: data order & mapping;
  - desainer: template & proof;
  - developer: sistem & keamanan.

---

## 18. Referensi dan status bukti

Sumber publik [S1]–[S8] dikutip dari dokumen v1.0. Penyusun v1.0 memverifikasinya pada 11 Nov 2026; audit v1.1 **tidak memverifikasi ulang**.

- [S1] ChatPlusAI: https://chatplus.ai/id/ (integrasi CS lintas marketplace; tidak memverifikasi API akun).
- [S2] EasyBoss: https://www.easyboss.com/id/ (OMS/warehouse; tidak memverifikasi endpoint akun).
- [S3] CorelDRAW macros & scripts: https://product.corel.com/help/CorelDRAW/Documentation-Windows/CorelDRAW-en/CorelDRAW-Use-macros-and-scripts-to-automate-tasks.html
- [S4] Anthropic Claude API & SDK: https://platform.claude.com/docs/en/cli-sdks-libraries/overview
- [S5] TikTok Shop Partner Center (perubahan Indonesia, migrasi Tokopedia): https://partner.tiktokshop.com/docv2/page/pcr7j9rd · https://partner.tiktokshop.com/docv2/page/nvx9wggt
- [S6] TikTok Shop Customer Service API: https://partner.us.tiktokshop.com/docv2/page/659645f9a46cdd02bc8aeacf · https://partner.tiktokshop.com/docv2/page/send-message-202606
- [S7] Shopee Open Platform: https://open.shopee.com/ · https://open.shopee.com/documents?module=94&type=1
- [S8] CorelDRAW developer guide (lingkungan otomasi): https://community.coreldraw.com/sdk/w/guide/190/3-2---which-automation-environments-are-supported

Ditambahkan pada v1.1:

- [S9] UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi (JDIH resmi pemerintah).
- [S10] Anthropic, model & harga: https://platform.claude.com/docs/en/about-claude/models/overview · https://platform.claude.com/docs/en/about-claude/pricing (angka di dokumen ini mengikuti daftar per 3 Nov 2026).
- [S11] UU No. 1 Tahun 1970 tentang Keselamatan Kerja, sebagai dasar umum K3 (konfirmasi kewajiban rinci ke ahli K3).

**Instruksi akhir untuk Claude.** Jadikan dokumen ini kontrak kebutuhan. Mulai dari audit integrasi dan MVP yang bisa diuji. Jangan mengarang hak akses API. Jangan menggandakan pengiriman, chat, atau pesanan. Jangan mengganti SOP keselamatan dengan instruksi AI. Berikan pemilik kontrol akhir atas uang, pelanggan, dan produksi fisik.

---

## Lampiran A: Pemetaan dokumen 7-agen ke v1.1

| Dokumen 7-agen | Di v1.1 | Catatan perbaikan |
|---|---|---|
| 1. Head Manager (Supervisor & Orchestrator) | A0 Orchestrator + A14 Head Manager Intelligence | Kendali proses dipisahkan dari pemantauan/laporan |
| 2. Customer Service (Sales & Cart Recovery) | A1 | Cart recovery otomatis 2 jam dihapus; hanya lewat fitur resmi platform |
| 3. Order Admin (auto-print resi, rekap) | A2 + A11 | Auto-print resi saat order masuk diganti traveler QR + kebijakan §3.6 |
| 4. Design & Layout (CorelDRAW, nesting) | A6 (layout UV/jig, proof) + A7 (nesting cutting) | Nesting cutting dipindah ke A7 |
| 5. Production Coordinator | A3 + A7 + A8 + A9 + A10 + A11 | Ditambah QC, yang sebelumnya tidak ada |
| 6. Inventory & Procurement | A4 + A5 | Ditambah ledger, offcut, blank, FG, dan approval PO |
| 7. Marketplace Ads (auto-bid) | A12 + A13 | Auto-bid tanpa approval diganti saran + approval + batas; laba dihitung setelah HPP |
| SQLite lokal | PostgreSQL | Banyak stasiun menulis bersamaan |
| `config.json` berisi API key | `.env` di luar repo / Credential Manager | Keamanan rahasia |
| Claude 3.5 Sonnet / "Claude Code API via MCP" | Claude API (Opus/Sonnet/Haiku 5.5) + MCP read-only opsional | Lihat §7.4 |
| WhatsApp/Telegram untuk alert supervisor | §6.5 | Dipertahankan, hanya untuk internal & lewat API resmi |
| Workshop Monitor Display | TV lantai produksi §11.1 | Dipertahankan |
| Add-on (baut, packing kayu); produk ganci/plakat/tuding | A1, contoh di §3.4 | Dipertahankan |

## Lampiran B: Log perubahan v1.0 → v1.1

Ringkasan; rincian & alasannya ada di [`00_AUDIT_CETAK_BIRU.md`](00_AUDIT_CETAK_BIRU.md).

**Ditambahkan:**

- tipe pemenuhan MTO/MTS/hybrid/bundle;
- intake personalisasi & proof;
- kebijakan atur pengiriman & traveler QR;
- pembatalan/retur/komplain;
- kampanye;
- K3;
- video packing dan put-wall;
- notifikasi internal;
- tanya-jawab pemilik;
- penulis tunggal per fungsi per fase;
- state machine dan konvensi data;
- topologi bertahap & relay webhook;
- stack ramah Windows;
- pilihan model Claude & evaluasi;
- kesiapan laptop dan perangkat pendukung;
- register risiko dan adopsi tim;
- uji terima nomor 16–24.

**Diperbaiki:**

- pemicu A8 kini berbasis routing, bukan selalu setelah cutting;
- A12 kini mencakup listing & kampanye;
- prioritas MVP kini memasukkan A10 QC;
- nama entitas diseragamkan dengan master prompt;
- tabel PDF yang sulit dibaca mesin ditulis ulang sebagai tabel Markdown.

**Dipertahankan:** seluruh prinsip, struktur 1+14, matriks konektor, kontrak tool, matriks otorisasi, roadmap, dan referensi v1.0.
