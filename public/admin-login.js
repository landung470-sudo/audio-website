(() => {
  const form = document.getElementById('adminLoginForm');
  const button = document.getElementById('adminLoginButton');
  const message = document.getElementById('loginMessage');
  if (!form || !button || !message) return;

  async function requestJson(url, options = {}) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 20000);
    try {
      const response = await fetch(url, {
        ...options,
        credentials: 'same-origin',
        cache: 'no-store',
        signal: controller.signal,
        headers: { 'Content-Type': 'application/json', ...(options.headers || {}) }
      });
      let data = {};
      try { data = await response.json(); } catch (_) {}
      if (!response.ok) {
        const detail = typeof data.detail === 'string' ? data.detail : 'Permintaan masuk gagal.';
        throw new Error(detail);
      }
      return data;
    } catch (error) {
      if (error.name === 'AbortError') throw new Error('Server terlalu lama merespons. Coba lagi beberapa saat.');
      if (error instanceof TypeError) throw new Error('Tidak dapat terhubung ke server. Periksa koneksi dan coba lagi.');
      throw error;
    } finally {
      clearTimeout(timeout);
    }
  }

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (button.disabled) return;
    message.textContent = '';
    const payload = Object.fromEntries(new FormData(form));
    button.disabled = true;
    button.setAttribute('aria-busy', 'true');
    const originalText = button.textContent;
    button.textContent = 'Memeriksa akun admin…';

    try {
      const login = await requestJson('/api/admin/login', {
        method: 'POST',
        body: JSON.stringify(payload)
      });
      if (!login.admin || !login.csrf_token) {
        throw new Error('Server belum membuat sesi admin. Periksa pengaturan SESSION_SECRET.');
      }
      const session = await requestJson('/api/admin/me');
      if (!session.admin || !session.csrf_token) {
        throw new Error('Login diterima, tetapi sesi tidak tersimpan di browser. Pastikan website dibuka melalui HTTPS dan cookie diizinkan.');
      }
      message.textContent = 'Login berhasil. Membuka panel…';
      window.location.replace('/admin/panel');
    } catch (error) {
      message.textContent = error.message || 'Login gagal. Silakan coba kembali.';
      const password = document.getElementById('adminPassword');
      if (password) password.focus();
    } finally {
      button.disabled = false;
      button.removeAttribute('aria-busy');
      button.textContent = originalText;
    }
  });
})();
