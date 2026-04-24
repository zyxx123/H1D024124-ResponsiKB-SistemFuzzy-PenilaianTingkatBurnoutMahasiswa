/**
 * FuzzyBurn — Frontend Script
 * Menangani interaksi slider, AJAX ke backend Flask,
 * dan rendering hasil fuzzy secara animatif.
 */

// ============================================================
// FUNGSI KEANGGOTAAN (Mirror dari Python — hanya untuk preview live)
// Digunakan agar slider bisa menampilkan derajat keanggotaan
// sebelum tombol "Hitung" ditekan. Kalkulasi utama tetap di Python.
// ============================================================
const membershipJS = {
  tidur: {
    rendah:    (x) => trapezoid(x, 0, 0, 3, 6),
    sedang:    (x) => triangle(x, 3, 6, 9),
    tinggi:    (x) => trapezoid(x, 7, 9, 10, 10),
  },
  tugas: {
    rendah:    (x) => trapezoid(x, 0, 0, 2, 5),
    sedang:    (x) => triangle(x, 2, 5, 8),
    tinggi:    (x) => trapezoid(x, 5, 8, 10, 10),
  },
  belajar: {
    rendah:    (x) => trapezoid(x, 0, 0, 2, 5),
    sedang:    (x) => triangle(x, 2, 5, 8),
    tinggi:    (x) => trapezoid(x, 5, 8, 10, 10),
  },
  istirahat: {
    rendah:    (x) => trapezoid(x, 0, 0, 2, 5),
    sedang:    (x) => triangle(x, 2, 5, 8),
    tinggi:    (x) => trapezoid(x, 5, 8, 10, 10),
  },
};

/** Fungsi trapesium */
function trapezoid(x, a, b, c, d) {
  if (x <= a || x >= d) return 0;
  if (a < x && x <= b) return b !== a ? (x - a) / (b - a) : 1;
  if (b < x && x <= c) return 1;
  if (c < x && x < d)  return d !== c ? (d - x) / (d - c) : 1;
  return 0;
}

/** Fungsi segitiga */
function triangle(x, a, b, c) {
  if (x <= a || x >= c) return 0;
  if (a < x && x <= b) return b !== a ? (x - a) / (b - a) : 1;
  if (b < x && x < c)  return c !== b ? (c - x) / (c - b) : 1;
  return 0;
}

// ============================================================
// INISIALISASI SLIDER
// ============================================================
const sliders     = document.querySelectorAll('.slider');
const varNames    = ['tidur', 'tugas', 'belajar', 'istirahat'];
const kategoriOut = ['rendah', 'sedang', 'tinggi'];

/**
 * Update tampilan slider: nilai numerik + warna progress + fuzzy bars live
 */
function updateSlider(varName) {
  const slider   = document.getElementById(`slider-${varName}`);
  const valEl    = document.getElementById(`val-${varName}`);
  const nilai    = parseFloat(slider.value);
  const pct      = (nilai / 10) * 100;

  // Update nilai tampil
  valEl.textContent = nilai % 1 === 0 ? nilai : nilai.toFixed(1);

  // Update gradient slider
  slider.style.setProperty('--pct', `${pct}%`);

  // Update fuzzy bars preview (live, tanpa klik)
  const membership = membershipJS[varName];
  kategoriOut.forEach(kat => {
    const deg   = membership[kat](nilai);
    const degPct = (deg * 100).toFixed(0);

    const barEl = document.getElementById(`fb-${varName}-${kat}`);
    const valEl2 = document.getElementById(`fv-${varName}-${kat}`);
    if (barEl) barEl.style.width = `${degPct}%`;
    if (valEl2) valEl2.textContent = deg.toFixed(3);
  });
}

// Bind event ke setiap slider
sliders.forEach(slider => {
  const varName = slider.id.replace('slider-', '');

  // Update saat digeser
  slider.addEventListener('input', () => updateSlider(varName));

  // Inisialisasi tampilan awal
  updateSlider(varName);
});

// ============================================================
// HITUNG BURNOUT — AJAX ke Flask
// ============================================================
async function hitungBurnout() {
  const btn = document.getElementById('btn-hitung');

  // Kumpulkan nilai input
  const payload = {};
  varNames.forEach(v => {
    payload[v] = parseFloat(document.getElementById(`slider-${v}`).value);
  });

  // Set loading state
  btn.classList.add('loading');
  btn.disabled = true;

  try {
    const response = await fetch('/hitung', {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify(payload),
    });

    if (!response.ok) throw new Error(`HTTP error: ${response.status}`);

    const data = await response.json();

    if (data.error) {
      tampilkanError(data.error);
      return;
    }

    tampilkanHasil(data);

  } catch (err) {
    tampilkanError('Gagal menghubungi server. Pastikan Flask berjalan.');
    console.error(err);
  } finally {
    btn.classList.remove('loading');
    btn.disabled = false;
  }
}

// ============================================================
// RENDER HASIL
// ============================================================
function tampilkanHasil(data) {
  // Sembunyikan idle, tampilkan hasil
  document.getElementById('result-idle').style.display    = 'none';
  document.getElementById('result-content').style.display = 'flex';

  const nilai    = data.nilai;
  const kategori = data.kategori;

  // === GAUGE ===
  if (nilai !== null) {
    // Path gauge = setengah lingkaran → total arc ≈ 251.2
    const totalArc = 251.2;
    const fillArc  = totalArc * (1 - nilai / 100); // dashoffset berkurang saat nilai naik
    document.getElementById('gauge-fill').style.strokeDashoffset = fillArc;

    // Needle: dari -90° (kiri) ke +90° (kanan)
    const needleAngle = -90 + (nilai / 100) * 180;
    document.getElementById('gauge-needle').setAttribute(
      'transform', `rotate(${needleAngle}, 100, 100)`
    );

    // Angka gauge
    animateNumber('gauge-num', 0, nilai, 1000);

    // Persen progress
    document.getElementById('progress-pct').textContent = `${nilai.toFixed(1)}%`;
    document.getElementById('progress-fill').style.width = `${nilai}%`;
  } else {
    document.getElementById('gauge-num').textContent = '–';
  }

  // === BADGE KATEGORI ===
  const badge = document.getElementById('kategori-badge');
  badge.textContent = kategori ? `BURNOUT ${kategori.toUpperCase()}` : '–';
  badge.className   = 'kategori-badge';
  if (kategori) badge.classList.add(kategori.toLowerCase());

  // === PENJELASAN ===
  document.getElementById('card-text').innerHTML = data.penjelasan;

  // Icon berdasar kategori
  const iconMap = { Rendah: '✅', Sedang: '⚠️', Tinggi: '🔥' };
  document.getElementById('card-icon').textContent =
    kategori ? (iconMap[kategori] || '💡') : '⚠️';

  // === ALPHA per kategori output ===
  if (data.alpha) {
    kategoriOut.forEach(kat => {
      const alphas    = data.alpha[kat] || [];
      const maxAlpha  = alphas.length ? Math.max(...alphas) : 0;
      const barEl     = document.getElementById(`alpha-${kat}`);
      const valEl     = document.getElementById(`av-${kat}`);
      if (barEl) barEl.style.width = `${(maxAlpha * 100).toFixed(0)}%`;
      if (valEl) valEl.textContent  = maxAlpha.toFixed(4);
    });
  }
}

// ============================================================
// ANIMASI ANGKA
// ============================================================
function animateNumber(elId, from, to, duration) {
  const el    = document.getElementById(elId);
  const start = performance.now();

  function update(now) {
    const elapsed = now - start;
    const progress = Math.min(elapsed / duration, 1);
    const ease     = 1 - Math.pow(1 - progress, 3); // ease-out cubic
    const current  = from + (to - from) * ease;

    el.textContent = current.toFixed(1);

    if (progress < 1) requestAnimationFrame(update);
    else el.textContent = to.toFixed(1);
  }

  requestAnimationFrame(update);
}

// ============================================================
// RESET
// ============================================================
function resetForm() {
  // Reset slider ke nilai tengah
  varNames.forEach(v => {
    const slider = document.getElementById(`slider-${v}`);
    slider.value = 5;
    updateSlider(v);
  });

  // Sembunyikan hasil, tampilkan idle
  document.getElementById('result-content').style.display = 'none';
  document.getElementById('result-idle').style.display    = 'flex';

  // Reset gauge
  document.getElementById('gauge-fill').style.strokeDashoffset = '251.2';
  document.getElementById('gauge-needle').setAttribute('transform', 'rotate(-90, 100, 100)');
  document.getElementById('gauge-num').textContent = '–';
  document.getElementById('progress-fill').style.width = '0%';
}

// ============================================================
// TOAST ERROR
// ============================================================
function tampilkanError(msg) {
  // Hapus toast lama jika ada
  const existing = document.querySelector('.toast');
  if (existing) existing.remove();

  const toast = document.createElement('div');
  toast.className   = 'toast';
  toast.textContent = `⚠️  ${msg}`;
  document.body.appendChild(toast);

  setTimeout(() => toast.remove(), 4000);
}

// ============================================================
// KEYBOARD SHORTCUT: Enter = Hitung
// ============================================================
document.addEventListener('keydown', e => {
  if (e.key === 'Enter') hitungBurnout();
});

// Inisialisasi pertama
varNames.forEach(v => updateSlider(v));