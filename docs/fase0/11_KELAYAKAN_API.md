# Fase 0 — Tabel Kelayakan Integrasi & Rencana Audit

Status: semua baris **belum terverifikasi** untuk akun pemilik. Kolom "Jalur MVP" adalah jalur yang bisa dibangun tanpa menunggu persetujuan API.

| Sistem | Kebutuhan sistem | Jalur ideal | Jalur MVP (tanpa API) | Status | Langkah verifikasi | Penanggung jawab |
|---|---|---|---|---|---|---|
| EasyBoss | Order, varian, catatan, status, resi | API/partner resmi | Impor file export CSV/XLSX | Belum diverifikasi | Kuesioner B1–B5; cek menu export; tanya CS EasyBoss soal API | Pemilik + developer |
| Shopee | Order, logistik, (chat/iklan) | Shopee Open Platform | Lewat export EasyBoss | Belum diverifikasi | Daftar akun developer; catat scope, rate limit, webhook, syarat callback/IP | Developer |
| Tokopedia + TikTok Shop | Order, logistik, CS | TikTok Shop Partner Center (Indonesia) | Lewat export EasyBoss | Belum diverifikasi; cek migrasi Tokopedia | Bandingkan ID order dari dua feed; cek status dual-listing toko | Developer |
| ChatPlusAI | Konteks chat, takeover | API/webhook/export bila ada | Tetap dipakai apa adanya; A1 hanya draf internal | Belum diverifikasi | Kuesioner C1–C3; demo fitur export | Pemilik |
| CorelDRAW v26 | Template, proof, ekspor | COM (pywin32) + makro | Desainer manual dengan template | Terpasang; ProgID & VBA belum dicek | Uji skrip kecil: buka template, ganti teks, ekspor PDF (setelah izin) | Developer |
| Mesin cutting | File job | Hot folder / SDK vendor | Cutting sheet A4 + file manual | Model belum diketahui | Kuesioner F1–F2 | Pemilik |
| Printer UV + RIP | Antrean cetak | Hot folder RIP | File + layout jig dicetak manual | Model belum diketahui | Kuesioner F3–F4 | Pemilik |
| Printer A4/label/resi | Cetak traveler & dokumen | Print spooler Windows | Sama | Bergantung driver | Daftar model printer (G4) | Developer |
| Kamera packing | Video per resi | Perekam lokal dipicu scan | Rekam manual, nama file = resi | Belum ada | Pilih kamera; uji penyimpanan | Developer |
| Telegram / WA Business | Notifikasi internal | Bot API / API resmi | Dashboard saja | Belum dipilih | Kuesioner J3 | Pemilik |
| Claude API | Bahasa, klasifikasi, rencana | Messages API + SDK resmi | Belum dipakai di MVP Fase 1 | Butuh API key Console | Buat key saat Fase 4, simpan di `.env` | Pemilik |

## Urutan audit
1. Pemilik mengisi kuesioner A, B, D, E, F (bagian [BLOKIR]).
2. Developer membaca sampel export EasyBoss dan memetakan kolom → entitas `orders`/`order_lines`.
3. Validasi 1 order per kanal: ID, item, qty, resi, tanggal cocok dengan tampilan marketplace.
4. Paralel: daftar akun developer Shopee & TikTok Shop (tidak memblokir MVP).
5. Hasil dicatat di tabel ini (kolom Status) + keputusan di `12_LOG_KEPUTUSAN.md`.

## Keputusan bawaan (bisa diubah pemilik)
- Sumber order Fase 1 = impor file EasyBoss.
- Tidak ada aksi tulis ke marketplace, EasyBoss, atau ChatPlusAI sampai Fase 4+.
- Claude API belum dipanggil di Fase 1–2 kecuali untuk alat bantu internal yang disetujui.
