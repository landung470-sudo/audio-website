# MBH AUDIO — FastAPI + MongoDB

Full-stack starter untuk website rental sound system MBH AUDIO. Frontend statis ada di `public/`, backend API memakai Python FastAPI, dan database memakai MongoDB Atlas.

## Deploy di hosting FastAPI
- **Root / app directory:** `mbh_audio_pro` (atau direktori repo yang berisi `main.py`)
- **Build/install command:** `pip install -r requirements.txt`
- **Start command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
- Pastikan hosting menggunakan Python 3.12.

## Environment variables
Salin `.env.example` ke `.env` untuk lokal, atau masukkan setiap variabel sebagai Environment Variables di hosting:
- `MONGODB_URI`: connection string MongoDB Atlas
- `MONGODB_DB`: nama database, default `mbh_audio`
- `SESSION_SECRET`: secret acak yang panjang dan rahasia
- `ADMIN_NAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`: akun admin awal
- `WHATSAPP_NUMBER`: nomor WA internasional tanpa tanda +
- `COOKIE_SECURE=true` jika memakai HTTPS

Jangan commit `.env` atau membagikan URI/password database.

## Lokal
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```
Buka http://127.0.0.1:8000 dan cek API di `/docs`.

## Catatan sebelum produksi
- Pastikan MongoDB Atlas Network Access mengizinkan outbound IP hosting (gunakan allowlist yang disarankan provider; hindari 0.0.0.0/0 bila provider memberi IP tetap).
- File bukti pembayaran saat ini disimpan di folder `uploads/`. Pada hosting dengan filesystem ephemeral, pindahkan upload ke object storage persisten sebelum menerima transaksi nyata.
- QRIS dan transfer masih diverifikasi manual; belum ada payment gateway.
- Uji booking, login, status pembayaran, dan kebijakan backup sebelum publikasi.

## Pembaruan tampilan
- Teks antarmuka utama dan panel admin menggunakan Bahasa Indonesia.
- Tombol **Booking Sekarang**, **Rencanakan Acara**, tombol diskusi kebutuhan, dan tombol **Pilih paket** membuka formulir pemesanan dalam jendela pop-up.
- Formulir tetap menggunakan API pemesanan dan perhitungan estimasi yang sama.
