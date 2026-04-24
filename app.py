
from flask import Flask, render_template, request, jsonify
import numpy as np

app = Flask(__name__)


def trapezoid(x, a, b, c, d):
    """Fungsi keanggotaan trapesium: naik dari a-b, datar b-c, turun c-d"""
    if x <= a or x >= d:
        return 0.0
    elif a < x <= b:
        return (x - a) / (b - a) if b != a else 1.0
    elif b < x <= c:
        return 1.0
    elif c < x < d:
        return (d - x) / (d - c) if d != c else 1.0
    return 0.0

def triangle(x, a, b, c):
    """Fungsi keanggotaan segitiga: naik dari a-b, turun dari b-c"""
    if x <= a or x >= c:
        return 0.0
    elif a < x <= b:
        return (x - a) / (b - a) if b != a else 1.0
    elif b < x < c:
        return (c - x) / (c - b) if c != b else 1.0
    return 0.0

membership = {

    # Jam Tidur: rendah (<6 jam), sedang (6-8 jam), tinggi (>8 jam)
    "tidur": {
        "rendah":  lambda x: trapezoid(x, 0, 0, 3, 6),
        "sedang":  lambda x: triangle(x, 3, 6, 9),
        "tinggi":  lambda x: trapezoid(x, 7, 9, 10, 10),
    },

    # Beban Tugas: rendah, sedang, tinggi
    "tugas": {
        "rendah":  lambda x: trapezoid(x, 0, 0, 2, 5),
        "sedang":  lambda x: triangle(x, 2, 5, 8),
        "tinggi":  lambda x: trapezoid(x, 5, 8, 10, 10),
    },

    # Intensitas Belajar: rendah, sedang, tinggi
    "belajar": {
        "rendah":  lambda x: trapezoid(x, 0, 0, 2, 5),
        "sedang":  lambda x: triangle(x, 2, 5, 8),
        "tinggi":  lambda x: trapezoid(x, 5, 8, 10, 10),
    },

    # Waktu Istirahat: rendah, sedang, tinggi
    "istirahat": {
        "rendah":  lambda x: trapezoid(x, 0, 0, 2, 5),
        "sedang":  lambda x: triangle(x, 2, 5, 8),
        "tinggi":  lambda x: trapezoid(x, 5, 8, 10, 10),
    },

    # Output Burnout: rendah (0-40), sedang (20-70), tinggi (50-100)
    # Skala output: 0-100
    "burnout": {
        "rendah":  lambda x: trapezoid(x, 0, 0, 20, 45),
        "sedang":  lambda x: triangle(x, 20, 50, 80),
        "tinggi":  lambda x: trapezoid(x, 55, 80, 100, 100),
    },
}

rules = [
    # === BURNOUT TINGGI ===
    # Tidur kurang + tugas berat → burnout tinggi
    {"if": {"tidur": "rendah", "tugas": "tinggi",   "belajar": "tinggi",   "istirahat": "rendah"},  "then": "tinggi"},
    {"if": {"tidur": "rendah", "tugas": "tinggi",   "belajar": "tinggi",   "istirahat": "sedang"},  "then": "tinggi"},
    {"if": {"tidur": "rendah", "tugas": "tinggi",   "belajar": "sedang",   "istirahat": "rendah"},  "then": "tinggi"},
    {"if": {"tidur": "rendah", "tugas": "sedang",   "belajar": "tinggi",   "istirahat": "rendah"},  "then": "tinggi"},
    {"if": {"tidur": "sedang", "tugas": "tinggi",   "belajar": "tinggi",   "istirahat": "rendah"},  "then": "tinggi"},

    
    # Kondisi campuran antara beban tinggi dan istirahat sedang
    {"if": {"tidur": "sedang", "tugas": "tinggi",   "belajar": "sedang",   "istirahat": "rendah"},  "then": "sedang"},
    {"if": {"tidur": "sedang", "tugas": "sedang",   "belajar": "tinggi",   "istirahat": "rendah"},  "then": "sedang"},
    {"if": {"tidur": "rendah", "tugas": "sedang",   "belajar": "sedang",   "istirahat": "sedang"},  "then": "sedang"},
    {"if": {"tidur": "sedang", "tugas": "tinggi",   "belajar": "sedang",   "istirahat": "sedang"},  "then": "sedang"},
    {"if": {"tidur": "sedang", "tugas": "sedang",   "belajar": "sedang",   "istirahat": "sedang"},  "then": "sedang"},
    {"if": {"tidur": "rendah", "tugas": "rendah",   "belajar": "tinggi",   "istirahat": "rendah"},  "then": "sedang"},
    {"if": {"tidur": "tinggi", "tugas": "tinggi",   "belajar": "tinggi",   "istirahat": "rendah"},  "then": "sedang"},

    
    # Tidur cukup + istirahat cukup + beban rendah/sedang
    {"if": {"tidur": "tinggi", "tugas": "rendah",   "belajar": "rendah",   "istirahat": "tinggi"},  "then": "rendah"},
    {"if": {"tidur": "tinggi", "tugas": "rendah",   "belajar": "sedang",   "istirahat": "tinggi"},  "then": "rendah"},
    {"if": {"tidur": "tinggi", "tugas": "sedang",   "belajar": "rendah",   "istirahat": "tinggi"},  "then": "rendah"},
    {"if": {"tidur": "sedang", "tugas": "rendah",   "belajar": "rendah",   "istirahat": "tinggi"},  "then": "rendah"},
    {"if": {"tidur": "tinggi", "tugas": "rendah",   "belajar": "rendah",   "istirahat": "sedang"},  "then": "rendah"},
    {"if": {"tidur": "sedang", "tugas": "rendah",   "belajar": "sedang",   "istirahat": "sedang"},  "then": "rendah"},
]


def fuzzifikasi(inputs):
    """
    TAHAP 1: FUZZIFIKASI
    Menghitung derajat keanggotaan setiap nilai input
    terhadap setiap kategori linguistik yang ada.
    
    Returns dict: { variabel: { kategori: derajat (0-1) } }
    """
    hasil_fuzz = {}
    for var, nilai in inputs.items():
        hasil_fuzz[var] = {}
        for kategori, fungsi in membership[var].items():
            hasil_fuzz[var][kategori] = fungsi(nilai)
    return hasil_fuzz


def inferensi(hasil_fuzz):
    """
    TAHAP 2: INFERENSI (Mamdani)
    Evaluasi semua rules menggunakan operator AND = MIN.
    Setiap rule menghasilkan nilai aktivasi (alpha-cut).
    
    Returns dict: { kategori_output: [alpha_values] }
    """
    # Kumpulkan alpha per kategori output
    alpha_per_kategori = {"rendah": [], "sedang": [], "tinggi": []}

    for rule in rules:
        kondisi   = rule["if"]
        output_kat = rule["then"]

        # Hitung derajat keanggotaan setiap kondisi dalam rule
        derajat_list = [
            hasil_fuzz[var][kat]
            for var, kat in kondisi.items()
        ]

        # Operator AND = MIN dari semua derajat kondisi
        alpha = min(derajat_list)

        if alpha > 0:
            alpha_per_kategori[output_kat].append(alpha)

    return alpha_per_kategori


def agregasi(alpha_per_kategori, x_output):
    """
    TAHAP 3: AGREGASI
    Gabungkan semua hasil rule untuk setiap titik x pada sumbu output.
    Gunakan MAX untuk menggabungkan rule dengan output kategori sama,
    lalu clip fungsi keanggotaan output pada nilai alpha.
    
    Returns: array nilai keanggotaan agregat di setiap titik x_output
    """
    agregat = np.zeros(len(x_output))

    for kat, alphas in alpha_per_kategori.items():
        if not alphas:
            continue
        # Ambil alpha terbesar untuk kategori ini (OR = MAX)
        alpha_max = max(alphas)

        # Clip (potong) fungsi keanggotaan output pada alpha_max
        fungsi_out = membership["burnout"][kat]
        for i, x in enumerate(x_output):
            mu = min(fungsi_out(x), alpha_max)
            # Gabungkan dengan MAX
            agregat[i] = max(agregat[i], mu)

    return agregat


def defuzzifikasi(agregat, x_output):
    """
    TAHAP 4: DEFUZZIFIKASI (Metode Centroid / Center of Gravity)
    Menghitung titik berat dari area agregasi.
    
    Formula: z* = Σ(x · μ(x)) / Σ(μ(x))
    
    Returns: nilai crisp (0-100) atau None jika area nol
    """
    numerator   = np.sum(x_output * agregat)
    denominator = np.sum(agregat)

    if denominator == 0:
        return None  # Tidak bisa dihitung (semua alpha nol)

    return float(numerator / denominator)


def tentukan_kategori(nilai):
    """Menentukan kategori output berdasarkan nilai crisp 0-100"""
    if nilai is None:
        return None
    if nilai < 35:
        return "Rendah"
    elif nilai < 65:
        return "Sedang"
    else:
        return "Tinggi"


def buat_penjelasan(inputs, fuzz, nilai, kategori):
    """Membuat penjelasan hasil dalam bahasa natural"""
    if nilai is None:
        return "Data tidak cukup untuk menentukan tingkat burnout secara akurat."

    # Identifikasi kondisi dominan
    tidur_kat   = max(fuzz["tidur"],    key=fuzz["tidur"].get)
    tugas_kat   = max(fuzz["tugas"],    key=fuzz["tugas"].get)
    belajar_kat = max(fuzz["belajar"],  key=fuzz["belajar"].get)
    istirahat_kat = max(fuzz["istirahat"], key=fuzz["istirahat"].get)

    penjelasan_map = {
        "Rendah": (
            f"Tingkat burnout kamu tergolong <b>Rendah</b> ({nilai:.1f}/100). "
            f"Pola tidur kamu {tidur_kat}, beban tugas {tugas_kat}, "
            f"intensitas belajar {belajar_kat}, dan waktu istirahat {istirahat_kat}. "
            "Pertahankan keseimbangan ini agar tetap produktif dan sehat!"
        ),
        "Sedang": (
            f"Tingkat burnout kamu tergolong <b>Sedang</b> ({nilai:.1f}/100). "
            f"Tidurmu {tidur_kat}, tugas {tugas_kat}, belajar {belajar_kat}, istirahat {istirahat_kat}. "
            "Waspadai tanda-tanda kelelahan. Pertimbangkan untuk mengatur ulang jadwal dan prioritas."
        ),
        "Tinggi": (
            f"Tingkat burnout kamu tergolong <b>Tinggi</b> ({nilai:.1f}/100). "
            f"Tidurmu {tidur_kat}, beban tugas {tugas_kat}, intensitas belajar {belajar_kat}, "
            f"dan waktu istirahat {istirahat_kat}. "
            "Segera ambil langkah pemulihan: tambah tidur, kurangi beban, dan prioritaskan istirahat!"
        ),
    }

    return penjelasan_map.get(kategori, "Tidak dapat menentukan kategori.")


# ============================================================
# FLASK ROUTES
# ============================================================

@app.route("/")
def index():
    """Halaman utama"""
    return render_template("index.html")


@app.route("/hitung", methods=["POST"])
def hitung():
    """
    Endpoint POST: menerima input JSON, menjalankan proses fuzzy Mamdani,
    mengembalikan hasil JSON.
    """
    try:
        data = request.get_json()

        # Ambil dan validasi input
        inputs = {
            "tidur":     float(data.get("tidur", 0)),
            "tugas":     float(data.get("tugas", 0)),
            "belajar":   float(data.get("belajar", 0)),
            "istirahat": float(data.get("istirahat", 0)),
        }

        # Pastikan semua nilai dalam range [0, 10]
        for k, v in inputs.items():
            if not (0 <= v <= 10):
                return jsonify({"error": f"Nilai {k} harus antara 0 dan 10"}), 400

        # === PROSES FUZZY MAMDANI ===

        # 1. Fuzzifikasi
        hasil_fuzz = fuzzifikasi(inputs)

        # 2. Inferensi
        alpha_per_kategori = inferensi(hasil_fuzz)

        # Cek apakah ada rule yang aktif
        total_alpha = sum(
            sum(alphas) for alphas in alpha_per_kategori.values()
        )

        # 3. Agregasi (diskritisasi sumbu output 0-100, 1000 titik)
        x_output = np.linspace(0, 100, 1000)
        agregat   = agregasi(alpha_per_kategori, x_output)

        # 4. Defuzzifikasi (Centroid)
        nilai_burnout = defuzzifikasi(agregat, x_output)

        # Tentukan kategori & penjelasan
        kategori   = tentukan_kategori(nilai_burnout)
        penjelasan = buat_penjelasan(inputs, hasil_fuzz, nilai_burnout, kategori)

        # Siapkan data debug (derajat keanggotaan tiap variabel)
        fuzz_detail = {
            var: {kat: round(deg, 4) for kat, deg in kats.items()}
            for var, kats in hasil_fuzz.items()
        }

        # Siapkan alpha tiap kategori output
        alpha_detail = {
            kat: [round(a, 4) for a in alphas]
            for kat, alphas in alpha_per_kategori.items()
        }

        # Pesan khusus jika semua rule nol
        if nilai_burnout is None or total_alpha < 0.01:
            return jsonify({
                "nilai":      None,
                "kategori":   None,
                "penjelasan": "Data tidak cukup untuk menentukan tingkat burnout secara akurat.",
                "fuzz":       fuzz_detail,
                "alpha":      alpha_detail,
            })

        return jsonify({
            "nilai":      round(nilai_burnout, 2),
            "kategori":   kategori,
            "penjelasan": penjelasan,
            "fuzz":       fuzz_detail,
            "alpha":      alpha_detail,
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=7000)