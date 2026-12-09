PERBAIKAN BUILD FASTAPI CLOUD

Log sebelumnya menunjukkan setuptools mendeteksi folder public dan private sebagai
lebih dari satu paket Python tingkat atas. Ini bukan error kode login atau MongoDB.

Perbaikan: pyproject.toml sekarang mendeklarasikan backend setuptools secara eksplisit,
menonaktifkan auto-discovery paket folder frontend, dan hanya mengemas modul main.py.
Folder public/ dan private/ tetap dipertahankan sebagai aset aplikasi.

Pasang isi ZIP ke root repositori GitHub (gabungkan/timpa file), jangan unggah ZIP sebagai
satu file. Pastikan pyproject.toml ada tepat di root repositori yang dipakai FastAPI Cloud.
Jangan hapus Environment Variables maupun database. Commit ke branch deployment dan deploy ulang.
