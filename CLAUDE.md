# CLAUDE.md: Marketplace Agent (AI Operating System usaha akrilik)

## Proyek ini

Sistem AI untuk mengelola usaha akrilik yang berjualan **hanya** di Shopee, Tokopedia, dan TikTok Shop, dengan produksi in-house: cutting, UV, tekuk, lem, QC, packing, dan serah ke kurir.

**Status:** Agen Design berjalan 100% lokal: `app/design/ganci` dan `app/design/tuding`. Agen Keuangan dipindah ke repo terpisah `D:\Ai Agent\Keuangan Akrilik`; jangan dicampur ke repo ini. Folder kerja design didefinisikan di `app/paths.py` (`DESIGN\GANCI`, `DESIGN\TUDING`); launcher & installer di `scripts/`. Agen CS dihapus (Chat API Shopee tidak tersedia/whitelist; balasan chatbot dilarang Shopee).

## Sumber kebenaran

Baca dokumen di bawah sebelum merancang atau menulis kode:

- `docs/01_CETAK_BIRU_v1.1.md`: kontrak kebutuhan.
- `docs/02_MASTER_PROMPT_v1.1.md`: instruksi build (bahasa Inggris).
- `docs/00_AUDIT_CETAK_BIRU.md`: alasan perubahan dari dua draf PDF sebelumnya.

Jika ada konflik, cetak biru v1.1 yang berlaku. Tandai konfliknya.

## Aturan yang tidak boleh dilanggar

- **Struktur:** 1 orchestrator + 14 peran logis (±7 modul kode). Kode deterministik untuk stok, status, perhitungan, pencetakan, dan penulisan API.
- **Satu penulis per fungsi per toko.** Selama transisi: EasyBoss untuk resi/atur pengiriman, ChatPlusAI untuk balasan chat.
- **Status:** resi tercetak ≠ terkirim. Tiket produksi adalah traveler QR, bukan resi.
- **Approval manusia** untuk uang, PO, iklan, harga/listing/stok publik, pembatalan/refund, dan master BOM/routing.
- **Adapter vendor** memakai MOCK sampai akses & scope terverifikasi. Jangan mengarang API.
- **Kredensial:** tidak ada kredensial asli di repo; `.env` tidak di-commit.
- **K3 di atas otomatisasi.**
- **Waktu & uang:** waktu disimpan dalam UTC dan ditampilkan dalam WIB; uang dalam rupiah bilangan bulat.

## Lingkungan (diperiksa 11 Nov 2026)

- **OS:** Windows 11 Home.
- **Python:** 3.11.9 di `%LOCALAPPDATA%\Programs\Python\Python311`, belum di PATH (perintah `python` memanggil alias Microsoft Store).
- **Tersedia:** Node 26.13, npm 11.20, Git 2.56.
- **Belum terpasang:** PostgreSQL, Docker, WSL.
- **CorelDRAW:** Graphics Suite v26 terpasang.
- Folder ini belum menjadi repo git.

## Cara kerja

- Balas pemilik dalam Bahasa Indonesia. Kode, skema, dan komentar teknis dalam Bahasa Inggris.
- Bangun per irisan vertikal kecil yang bisa dijalankan, lengkap dengan tes.
- Minta persetujuan sebelum tindakan yang tidak bisa dibatalkan, sebelum memasang software sistem, dan sebelum integrasi API eksternal yang belum terverifikasi.
- Jangan sajikan data mock sebagai data bisnis nyata.
- Untuk kode Claude API: pakai SDK resmi Anthropic dan cek dokumentasi terbaru. Jangan menebak signature SDK.
