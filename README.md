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


## Login admin dan keamanan (wajib sebelum dipakai publik)
- Link Admin pada footer membuka `/admin`, yaitu halaman login tersendiri. Setelah login berhasil dan cookie sesi terverifikasi, browser berpindah ke `/admin/panel`. Pengguna tanpa sesi yang valid akan diarahkan kembali ke `/admin`.
- Di FastAPI Cloud → Environment Variables, isi `SESSION_SECRET` dengan nilai acak minimal 32 karakter. Contoh membuatnya di komputer: `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Salin hasilnya ke variabel tersebut. Jangan memakai contoh teks atau password akun. Gunakan satu nilai yang sama untuk semua replica.
- Pastikan `COOKIE_SECURE=true` dan website diakses melalui HTTPS. Jangan bagikan nilai `SESSION_SECRET`, `MONGODB_URI`, `ADMIN_PASSWORD`, cookie, atau token sesi.
- Login memakai pembatasan percobaan, sesi cookie HttpOnly/SameSite, token CSRF untuk perubahan data, serta header keamanan. Mutasi admin memerlukan token CSRF yang diikat ke sesi.
- `ADMIN_EMAIL` dan `ADMIN_PASSWORD` hanya membuat akun awal jika email belum ada di MongoDB. Mengubah Environment Variables tidak mengganti password akun admin yang sudah tersimpan.
- Jika `SESSION_SECRET` diganti, seluruh sesi admin lama otomatis tidak berlaku dan semua admin perlu login ulang.
- Alamat dashboard: `/admin/panel`; jangan bagikan link tersebut sebagai pengganti login.
- Endpoint pelacakan booking publik hanya mengembalikan status dan informasi pembayaran yang diperlukan, bukan nama, nomor telepon, email, alamat, atau catatan pribadi pelanggan. Kode booking baru menggunakan nilai acak yang lebih panjang.

## Pemeriksaan setelah deploy
1. Buka `/admin`: harus tampil halaman login terpisah.
2. Login: halaman akan pindah ke `/admin/panel` hanya setelah server mengembalikan sesi yang valid.
3. Buka `/admin/panel` di jendela baru tanpa login: harus diarahkan ke `/admin`.
4. Pada `/docs`, endpoint admin tetap dilindungi sesi; jangan gunakan tombol Execute untuk mengubah data tanpa sesi admin.

- Berkas HTML dashboard admin disimpan di folder `private/`, di luar folder statis `public/`; akses dashboard hanya melalui rute `/admin/panel` setelah sesi divalidasi.
- Halaman pelacakan publik hanya menampilkan kode booking, paket, tanggal, status dan nominal pembayaran. Data pribadi pemesan tidak dikirim ke browser publik.
- Endpoint bukti pembayaran memeriksa tipe dan signature berkas dasar.

- Saat mengganti berkas GitHub, hapus berkas lama `public/admin.html` bila masih ada. Dashboard yang baru berada di `private/admin.html`, bukan folder statis.
