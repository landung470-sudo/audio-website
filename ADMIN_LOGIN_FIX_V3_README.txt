PERBAIKAN LOGIN ADMIN MBH AUDIO - V3

Penyebab yang ditangani:
- JavaScript lama mencoba mengubah properti hidden pada elemen yang tidak ditemukan.
- File HTML dan JavaScript bisa tidak sinkron atau browser masih menyimpan JavaScript versi lama.

CARA PASANG DI FASTAPI CLOUD:
1. Ekstrak ZIP ini.
2. Di repositori GitHub yang terhubung, ganti SELURUH isi folder public dengan folder public dari ZIP ini.
3. Pastikan public/index.html dan public/app.js keduanya ikut terunggah. Jangan hanya unggah salah satunya.
4. Commit ke branch utama dan tunggu deployment FastAPI Cloud selesai.
5. Buka halaman utama website, tekan Ctrl+Shift+R atau gunakan jendela Incognito.
6. Buka Admin dan coba login lagi.

Yang berubah hanya public/app.js dan public/index.html (versi cache script dinaikkan). Backend, database MongoDB, data pemesanan, dan fitur lain tidak diubah.

Jika masih gagal, buka DevTools (F12) > Console dan Network. Kirim pesan error terbaru serta status permintaan /api/admin/login (tanpa mengirim password, cookie, atau token).
