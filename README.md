# MBH AUDIO — FastAPI + MongoDB

Paket ini disusun untuk FastAPI Cloud dengan seluruh berkas aplikasi berada langsung di root repositori.

## Deploy ke FastAPI Cloud dari GitHub
1. Ekstrak ZIP ini di komputer.
2. Unggah/commit ISI folder ini langsung ke root repositori GitHub (jangan mengunggah ZIP sebagai satu berkas).
3. Di FastAPI Cloud → Settings → Build & Deploy → Root Directory, kosongkan nilainya agar memakai root repositori.
4. Jika repositori memiliki `uv.lock` lama, hapus file itu atau perbarui lock agar mengikuti `pyproject.toml` ini.
5. Pastikan commit dikirim ke default branch yang terhubung ke FastAPI Cloud.
6. Simpan dan deploy ulang.

FastAPI Cloud membaca dependensi dari `pyproject.toml`; `requirements.txt` juga disertakan. `requires-python` mengunci runtime ke Python 3.12.x.

## Environment Variables
- `MONGODB_URI`: URI MongoDB Atlas (simpan rahasia; jangan commit ke GitHub).
- `MONGODB_DB`: `mbh_audio`
- `SESSION_SECRET`: secret acak yang panjang.
- `ADMIN_NAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`: kredensial admin awal.
- `WHATSAPP_NUMBER`: nomor WhatsApp internasional tanpa tanda +.
- `COOKIE_SECURE`: `true` jika memakai HTTPS.

Jangan unggah `.env` berisi rahasia ke GitHub.

## Catatan
- FastAPI Cloud mengelola proses startup; jangan mengatur Start Command Uvicorn manual pada platform ini.
- Upload lokal berada di `uploads/`; gunakan object storage persisten sebelum produksi jika filesystem hosting bersifat sementara.
- QRIS/transfer masih memerlukan verifikasi manual kecuali payment gateway diintegrasikan.


### Penyimpanan bukti pembayaran

File bukti pembayaran disimpan pada `mbh_media_storage/uploads/`, bukan `/app/uploads`, agar tidak bentrok dengan path yang sudah ditempati di deployment ini. Periksa kebijakan penyimpanan FastAPI Cloud sebelum mengandalkan disk lokal untuk penyimpanan permanen; untuk bukti transaksi jangka panjang, gunakan penyimpanan objek persisten atau GridFS.


## Panel admin terpisah & pengelolaan konten
- Buka panel pengelola melalui `https://alamat-website/admin`. Halaman ini hanya menampilkan panel admin, tidak menampilkan halaman depan.
- Menu admin mencakup ringkasan, pemesanan, paket sewa, layanan tambahan, inventaris, pengeluaran, konten/tulisan halaman depan, pengaturan website, dan pembayaran.
- Konten tersimpan di MongoDB pada dokumen pengaturan `site_content`; data pemesanan dan katalog yang sudah ada tidak dihapus.
- Footer halaman depan memiliki tautan Admin menuju `/admin`.
