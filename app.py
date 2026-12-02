import textwrap
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime

# ============================================================
# 1. KONFIGURASI HALAMAN
# ============================================================

st.set_page_config(
    page_title="SPK Produksi Sepatu",
    page_icon="👟",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# 2. CUSTOM CSS
# ============================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', sans-serif;
}

.stApp {
    background: #F8FAFC;
}

[data-testid="stSidebar"] {
    background: #FFFFFF;
    border-right: 1px solid #E2E8F0;
}

.hero {
    background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%);
    padding: 34px;
    border-radius: 22px;
    color: white;
    margin-bottom: 25px;
    box-shadow: 0 12px 30px rgba(37,99,235,0.18);
}

.hero h1 {
    color: white;
    font-size: 30px;
    font-weight: 800;
    margin: 10px 0;
}

.hero p {
    color: #DBEAFE;
    font-size: 14px;
    margin: 0;
}

.hero-label {
    font-size: 11px;
    letter-spacing: 2px;
    font-weight: 800;
    color: #BFDBFE;
}

.panel {
    background: #FFFFFF;
    padding: 22px;
    border: 1px solid #E2E8F0;
    border-radius: 18px;
    margin-bottom: 16px;
    box-shadow: 0 5px 18px rgba(15,23,42,0.04);
}

/* Container bawaan Streamlit (st.container(border=True)) dibuat mirip panel */
div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div[data-testid="stVerticalBlock"] .panel-marker) {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 18px;
    padding: 10px;
    box-shadow: 0 5px 18px rgba(15,23,42,0.04);
}

.result-card {
    background: linear-gradient(135deg, #ECFDF5, #F0FDF4);
    border: 1px solid #A7F3D0;
    border-radius: 20px;
    padding: 26px;
    margin-bottom: 18px;
}

.result-label {
    color: #047857;
    font-weight: 800;
    font-size: 12px;
    letter-spacing: 1.5px;
}

.result-number {
    color: #065F46;
    font-size: 42px;
    font-weight: 800;
    margin: 8px 0;
}

.result-sub {
    color: #047857;
    font-size: 13px;
}

.status {
    display: inline-block;
    background: #D1FAE5;
    color: #065F46;
    padding: 8px 14px;
    border-radius: 30px;
    font-size: 11px;
    font-weight: 800;
    margin-top: 12px;
}

.section-label {
    color: #64748B;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 1.5px;
    margin-bottom: 12px;
}

div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #E2E8F0;
    border-radius: 16px;
    padding: 16px;
    box-shadow: 0 4px 15px rgba(15,23,42,0.04);
}

div[data-testid="stMetricValue"] {
    color: #1E3A8A;
    font-weight: 800;
}

.stButton > button {
    border-radius: 12px;
    font-weight: 700;
    transition: 0.2s;
}

.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #1E3A8A, #2563EB);
    color: white;
    border: none;
    padding: 12px;
}

.stButton > button:hover {
    transform: translateY(-2px);
}

.rule-card {
    background: white;
    border: 1px solid #E2E8F0;
    padding: 17px;
    border-radius: 14px;
    margin-bottom: 12px;
}

.rule-title {
    color: #1E3A8A;
    font-weight: 800;
    margin-bottom: 8px;
}

div[data-testid="stProgress"] > div > div {
    background-color: #10B981;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
}

.stTabs [data-baseweb="tab"] {
    border-radius: 10px;
    padding: 10px 14px;
    font-weight: 700;
}

.footer {
    text-align: center;
    color: #94A3B8;
    font-size: 12px;
    padding: 20px;
}
</style>
""", unsafe_allow_html=True)


# ============================================================
# 3. FUNGSI FORMAT ANGKA & RENDER HTML
# ============================================================

def fmt(nilai, digit=2):
    return (
        f"{nilai:,.{digit}f}"
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )


def render_html(konten):
    """
    Render HTML tanpa dianggap code block oleh Markdown.
    Menghapus indentasi di awal baris dan baris kosong,
    yang menjadi penyebab HTML tampil sebagai teks kode.
    """
    bersih = "\n".join(
        baris.strip()
        for baris in textwrap.dedent(konten).splitlines()
        if baris.strip()
    )
    st.markdown(bersih, unsafe_allow_html=True)


# ============================================================
# 4. FUNGSI KEANGGOTAAN FUZZY
# ============================================================

def linear_turun(x, a, b):

    if a >= b:
        raise ValueError(
            "Batas minimum harus lebih kecil dari maksimum."
        )

    if x <= a:
        return 1.0

    elif x >= b:
        return 0.0

    else:
        return (b - x) / (b - a)


def linear_naik(x, a, b):

    if a >= b:
        raise ValueError(
            "Batas minimum harus lebih kecil dari maksimum."
        )

    if x <= a:
        return 0.0

    elif x >= b:
        return 1.0

    else:
        return (x - a) / (b - a)


# ============================================================
# 5. PERHITUNGAN FUZZY TSUKAMOTO
# ============================================================

def hitung_tsukamoto(
    permintaan,
    persediaan,
    xmin, xmax,
    ymin, ymax,
    zmin, zmax
):

    domain = [
        ("Permintaan", xmin, xmax),
        ("Persediaan", ymin, ymax),
        ("Produksi", zmin, zmax)
    ]

    for nama, a, b in domain:

        if a >= b:
            raise ValueError(
                f"Domain {nama} tidak valid. "
                "Minimum harus lebih kecil dari maksimum."
            )

    if not xmin <= permintaan <= xmax:
        raise ValueError("Permintaan berada di luar domain.")

    if not ymin <= persediaan <= ymax:
        raise ValueError("Persediaan berada di luar domain.")

    # A. FUZZIFIKASI

    mu_turun = linear_turun(
        permintaan, xmin, xmax
    )

    mu_naik = linear_naik(
        permintaan, xmin, xmax
    )

    mu_sedikit = linear_turun(
        persediaan, ymin, ymax
    )

    mu_banyak = linear_naik(
        persediaan, ymin, ymax
    )

    rentang_z = zmax - zmin

    # B. BASIS ATURAN IF - AND - THEN

    aturan = [

        {
            "Kode": "R1",
            "IF": "Permintaan TURUN AND Persediaan BANYAK",
            "THEN": "Produksi BERKURANG",
            "alpha": min(mu_turun, mu_banyak),
            "jenis": "turun"
        },

        {
            "Kode": "R2",
            "IF": "Permintaan TURUN AND Persediaan SEDIKIT",
            "THEN": "Produksi BERKURANG",
            "alpha": min(mu_turun, mu_sedikit),
            "jenis": "turun"
        },

        {
            "Kode": "R3",
            "IF": "Permintaan NAIK AND Persediaan BANYAK",
            "THEN": "Produksi BERTAMBAH",
            "alpha": min(mu_naik, mu_banyak),
            "jenis": "naik"
        },

        {
            "Kode": "R4",
            "IF": "Permintaan NAIK AND Persediaan SEDIKIT",
            "THEN": "Produksi BERTAMBAH",
            "alpha": min(mu_naik, mu_sedikit),
            "jenis": "naik"
        }

    ]

    # C. INFERENSI

    for rule in aturan:

        alpha = rule["alpha"]

        if rule["jenis"] == "turun":

            z = zmax - alpha * rentang_z

        else:

            z = zmin + alpha * rentang_z

        rule["z"] = z
        rule["hasil"] = alpha * z

    # D. DEFUZZIFIKASI

    total_alpha = sum(
        r["alpha"] for r in aturan
    )

    if np.isclose(total_alpha, 0):

        raise ValueError(
            "Total alpha-predikat sama dengan nol. "
            "Defuzzifikasi tidak dapat dilakukan."
        )

    pembilang = sum(
        r["hasil"] for r in aturan
    )

    hasil = pembilang / total_alpha

    return {
        "keanggotaan": {
            "Permintaan TURUN": mu_turun,
            "Permintaan NAIK": mu_naik,
            "Persediaan SEDIKIT": mu_sedikit,
            "Persediaan BANYAK": mu_banyak
        },
        "aturan": aturan,
        "total_alpha": total_alpha,
        "pembilang": pembilang,
        "hasil": hasil
    }


# ============================================================
# 6. GRAFIK KURVA KEANGGOTAAN
# ============================================================

def grafik_keanggotaan(
    judul,
    label,
    minimum,
    maksimum,
    input_nilai,
    fungsi1,
    fungsi2,
    nama1,
    nama2
):

    x = np.linspace(minimum, maksimum, 250)

    y1 = [
        fungsi1(v, minimum, maksimum)
        for v in x
    ]

    y2 = [
        fungsi2(v, minimum, maksimum)
        for v in x
    ]

    mu1 = fungsi1(
        input_nilai, minimum, maksimum
    )

    mu2 = fungsi2(
        input_nilai, minimum, maksimum
    )

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=x,
        y=y1,
        mode="lines",
        name=nama1,
        line=dict(color="#F59E0B", width=3)
    ))

    fig.add_trace(go.Scatter(
        x=x,
        y=y2,
        mode="lines",
        name=nama2,
        line=dict(color="#2563EB", width=3)
    ))

    fig.add_vline(
        x=input_nilai,
        line_dash="dash",
        line_color="#0F172A",
        annotation_text="Posisi Input"
    )

    fig.add_trace(go.Scatter(
        x=[input_nilai, input_nilai],
        y=[mu1, mu2],
        mode="markers",
        name="Derajat Keanggotaan",
        marker=dict(
            color="#10B981",
            size=10,
            line=dict(color="white", width=2)
        ),
        hovertemplate="μ = %{y:.4f}<extra></extra>"
    ))

    fig.update_layout(
        title=judul,
        height=330,
        paper_bgcolor="white",
        plot_bgcolor="white",
        xaxis_title=label,
        yaxis_title="Derajat Keanggotaan (μ)",
        yaxis=dict(
            range=[0, 1.05],
            gridcolor="#E2E8F0"
        ),
        xaxis=dict(gridcolor="#E2E8F0"),
        margin=dict(l=10, r=10, t=50, b=30),
        legend=dict(
            orientation="h",
            y=-0.25
        )
    )

    return fig


def grafik_produksi(zmin, zmax, hasil):

    x = np.linspace(zmin, zmax, 250)

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=x,
        y=[
            linear_turun(v, zmin, zmax)
            for v in x
        ],
        mode="lines",
        name="Berkurang",
        line=dict(color="#F59E0B", width=3)
    ))

    fig.add_trace(go.Scatter(
        x=x,
        y=[
            linear_naik(v, zmin, zmax)
            for v in x
        ],
        mode="lines",
        name="Bertambah",
        line=dict(color="#10B981", width=3)
    ))

    fig.add_vline(
        x=hasil,
        line_dash="dash",
        line_color="#1E3A8A",
        annotation_text="Hasil Produksi"
    )

    fig.update_layout(
        title="Kurva Produksi Sepatu",
        height=330,
        paper_bgcolor="white",
        plot_bgcolor="white",
        xaxis_title="Jumlah Produksi (pasang)",
        yaxis_title="Derajat Keanggotaan (μ)",
        yaxis=dict(
            range=[0, 1.05],
            gridcolor="#E2E8F0"
        ),
        xaxis=dict(gridcolor="#E2E8F0")
    )

    return fig


# ============================================================
# 7. SESSION STATE DAN SINKRONISASI INPUT
# ============================================================

DEFAULT = {
    "xmin": 200,
    "xmax": 1000,
    "ymin": 50,
    "ymax": 300,
    "zmin": 300,
    "zmax": 1200,
    "permintaan": 600,
    "persediaan": 175,
    "riwayat": [],
    "hasil_terakhir": None
}

for key, value in DEFAULT.items():

    if key not in st.session_state:
        st.session_state[key] = value


# Fungsi saat slider digeser
def sync_from_slider(nama):

    nilai = st.session_state[f"slider_{nama}"]

    st.session_state[f"input_{nama}"] = nilai
    st.session_state[nama] = nilai


# Fungsi saat angka diubah
def sync_from_input(nama):

    nilai = st.session_state[f"input_{nama}"]

    st.session_state[f"slider_{nama}"] = nilai
    st.session_state[nama] = nilai


# Inisialisasi widget
for nama in ["permintaan", "persediaan"]:

    if f"slider_{nama}" not in st.session_state:
        st.session_state[f"slider_{nama}"] = (
            st.session_state[nama]
        )

    if f"input_{nama}" not in st.session_state:
        st.session_state[f"input_{nama}"] = (
            st.session_state[nama]
        )


# ============================================================
# 8. SIDEBAR DAN PRESET SKENARIO
# ============================================================

with st.sidebar:

    st.markdown("## ⚙️ Pengaturan Sistem")

    st.caption(
        "Pengaturan domain dan simulasi What-If Analysis."
    )

    preset_data = {
        "Permintaan Tinggi & Stok Menipis": {
            "permintaan": 850,
            "persediaan": 80
        },

        "Permintaan Turun & Stok Menumpuk": {
            "permintaan": 350,
            "persediaan": 260
        },

        "Kondisi Normal/Seimbang": {
            "permintaan": 600,
            "persediaan": 175
        }
    }

    preset = st.selectbox(
        "Preset Skenario Cepat",
        [
            "Kustom",
            "Permintaan Tinggi & Stok Menipis",
            "Permintaan Turun & Stok Menumpuk",
            "Kondisi Normal/Seimbang"
        ]
    )

    if st.button(
        "Terapkan Skenario",
        use_container_width=True
    ):

        if preset != "Kustom":

            data = preset_data[preset]

            # Mengubah nilai utama
            st.session_state.permintaan = data["permintaan"]
            st.session_state.persediaan = data["persediaan"]

            # Mengubah slider
            st.session_state.slider_permintaan = data["permintaan"]
            st.session_state.slider_persediaan = data["persediaan"]

            # Mengubah input angka
            st.session_state.input_permintaan = data["permintaan"]
            st.session_state.input_persediaan = data["persediaan"]

            st.rerun()

    st.divider()

    st.markdown("### Domain Permintaan")

    st.number_input(
        "Minimum Permintaan",
        min_value=0,
        step=10,
        key="xmin"
    )

    st.number_input(
        "Maksimum Permintaan",
        min_value=1,
        step=10,
        key="xmax"
    )

    st.markdown("### Domain Persediaan")

    st.number_input(
        "Minimum Persediaan",
        min_value=0,
        step=10,
        key="ymin"
    )

    st.number_input(
        "Maksimum Persediaan",
        min_value=1,
        step=10,
        key="ymax"
    )

    st.markdown("### Domain Produksi")

    st.number_input(
        "Minimum Produksi",
        min_value=0,
        step=10,
        key="zmin"
    )

    st.number_input(
        "Maksimum Produksi",
        min_value=1,
        step=10,
        key="zmax"
    )

    st.divider()

    st.caption(
        "Domain default mengikuti ketentuan kasus produksi sepatu."
    )


# ============================================================
# 9. VALIDASI DOMAIN DAN PENYESUAIAN INPUT
# ============================================================

xmin = int(st.session_state.xmin)
xmax = int(st.session_state.xmax)

ymin = int(st.session_state.ymin)
ymax = int(st.session_state.ymax)

zmin = int(st.session_state.zmin)
zmax = int(st.session_state.zmax)

domain_valid = (
    xmin < xmax
    and ymin < ymax
    and zmin < zmax
)

if domain_valid:

    # Memastikan input tidak keluar dari domain
    permintaan_baru = int(
        np.clip(st.session_state.permintaan, xmin, xmax)
    )

    persediaan_baru = int(
        np.clip(st.session_state.persediaan, ymin, ymax)
    )

    # Menyinkronkan ulang semua widget setelah domain berubah
    st.session_state.permintaan = permintaan_baru
    st.session_state.persediaan = persediaan_baru

    st.session_state.slider_permintaan = permintaan_baru
    st.session_state.input_permintaan = permintaan_baru

    st.session_state.slider_persediaan = persediaan_baru
    st.session_state.input_persediaan = persediaan_baru


# ============================================================
# 10. HERO HEADER
# ============================================================

render_html("""
<div class="hero">
    <div class="hero-label">SISTEM PENDUKUNG KEPUTUSAN</div>
    <h1>👟 Sistem Penentuan Jumlah Produksi Sepatu</h1>
    <p>
        Sistem rekomendasi jumlah produksi mingguan
        menggunakan metode Fuzzy Inference System
        (FIS) Tsukamoto.
    </p>
</div>
""")


# ============================================================
# 11. LAYOUT INPUT DAN HASIL
# ============================================================

kolom_input, kolom_hasil = st.columns(
    [35, 65],
    gap="large"
)


# ============================================================
# 12. KOLOM INPUT
# ============================================================

with kolom_input:

    st.markdown(
        '<div class="section-label">01 / DATA INPUT</div>',
        unsafe_allow_html=True
    )

    # Panel dibuat dengan container bawaan Streamlit
    # (div HTML yang dibuka/ditutup terpisah tidak bisa membungkus widget)
    with st.container(border=True):

        st.markdown(
            '<span class="panel-marker"></span>',
            unsafe_allow_html=True
        )

        st.markdown("### Input Kondisi Produksi")

        st.caption(
            "Masukkan data permintaan dan persediaan sepatu."
        )

        if domain_valid:

            # ------------------------------------------------
            # INPUT PERMINTAAN
            # ------------------------------------------------

            st.markdown("**Permintaan Sepatu**")

            st.slider(
                "Permintaan (pasang/minggu)",
                min_value=xmin,
                max_value=xmax,
                key="slider_permintaan",
                on_change=sync_from_slider,
                args=("permintaan",)
            )

            st.number_input(
                "Jumlah Permintaan",
                min_value=xmin,
                max_value=xmax,
                step=1,
                key="input_permintaan",
                on_change=sync_from_input,
                args=("permintaan",)
            )

            permintaan = int(
                st.session_state.input_permintaan
            )

            st.session_state.permintaan = permintaan

            st.markdown("---")

            # ------------------------------------------------
            # INPUT PERSEDIAAN
            # ------------------------------------------------

            st.markdown("**Sisa Persediaan Gudang**")

            st.slider(
                "Persediaan (pasang)",
                min_value=ymin,
                max_value=ymax,
                key="slider_persediaan",
                on_change=sync_from_slider,
                args=("persediaan",)
            )

            st.number_input(
                "Jumlah Persediaan",
                min_value=ymin,
                max_value=ymax,
                step=1,
                key="input_persediaan",
                on_change=sync_from_input,
                args=("persediaan",)
            )

            persediaan = int(
                st.session_state.input_persediaan
            )

            st.session_state.persediaan = persediaan

        else:

            st.error(
                "Domain tidak valid. Pastikan setiap nilai "
                "minimum lebih kecil daripada nilai maksimum."
            )

    tombol_hitung = st.button(
        "🚀 Hitung Rekomendasi Produksi",
        type="primary",
        use_container_width=True,
        disabled=not domain_valid
    )

    if tombol_hitung:

        try:

            hasil_baru = hitung_tsukamoto(

                float(st.session_state.permintaan),

                float(st.session_state.persediaan),

                xmin, xmax,
                ymin, ymax,
                zmin, zmax

            )

            st.session_state.hasil_terakhir = hasil_baru

            st.session_state.riwayat.append({

                "Waktu": datetime.now().strftime(
                    "%d-%m-%Y %H:%M:%S"
                ),

                "Permintaan": st.session_state.permintaan,

                "Persediaan": st.session_state.persediaan,

                "Produksi Eksak": hasil_baru["hasil"],

                "Produksi Dibulatkan": int(
                    round(hasil_baru["hasil"])
                ),

                "Total Alpha": hasil_baru["total_alpha"]

            })

            st.success("Perhitungan berhasil dilakukan.")

        except ValueError as error:

            st.error(str(error))


# ============================================================
# 13. KOLOM HASIL KEPUTUSAN
# ============================================================

with kolom_hasil:

    st.markdown(
        '<div class="section-label">02 / HASIL KEPUTUSAN</div>',
        unsafe_allow_html=True
    )

    hasil = st.session_state.hasil_terakhir

    if hasil is None:

        render_html("""
        <div class="panel">
            <h3 style="color:#1E3A8A;">Belum Ada Hasil Perhitungan</h3>
            <p style="color:#64748B;">
                Masukkan nilai permintaan dan persediaan,
                kemudian klik tombol Hitung Rekomendasi Produksi.
            </p>
        </div>
        """)

    else:

        nilai_hasil = hasil["hasil"]

        nilai_bulat = int(round(nilai_hasil))

        titik_tengah = (zmin + zmax) / 2

        if nilai_hasil > titik_tengah:

            status = "▲ Produksi Ditingkatkan"
            warna_bg, warna_teks = "#D1FAE5", "#065F46"
            warna_kartu = "linear-gradient(135deg, #ECFDF5, #D1FAE5)"
            warna_border = "#6EE7B7"
            warna_label = "#047857"
            warna_angka = "#065F46"
            warna_sub = "#047857"

        elif nilai_hasil < titik_tengah:

            status = "▼ Produksi Dikurangi"
            warna_bg, warna_teks = "#FEF3C7", "#92400E"
            warna_kartu = "linear-gradient(135deg, #FFFBEB, #FEF3C7)"
            warna_border = "#FCD34D"
            warna_label = "#B45309"
            warna_angka = "#92400E"
            warna_sub = "#A16207"

        else:

            status = "● Produksi Stabil"
            warna_bg, warna_teks = "#DBEAFE", "#1E3A8A"
            warna_kartu = "linear-gradient(135deg, #EFF6FF, #DBEAFE)"
            warna_border = "#93C5FD"
            warna_label = "#1D4ED8"
            warna_angka = "#1E3A8A"
            warna_sub = "#1D4ED8"

        render_html(f"""
        <div class="result-card" style="background:{warna_kartu};border:1px solid {warna_border};">
            <div class="result-label" style="color:{warna_label};">REKOMENDASI JUMLAH PRODUKSI</div>
            <div class="result-number" style="color:{warna_angka};">{fmt(nilai_bulat, 0)} Pasang</div>
            <div class="result-sub" style="color:{warna_sub};">
                Nilai eksak: {fmt(nilai_hasil, 4)} pasang/minggu
            </div>
            <span class="status" style="background:{warna_bg};color:{warna_teks};">{status}</span>
            <div class="result-sub" style="margin-top:10px;color:{warna_sub};">
                Titik tengah domain produksi: {fmt(titik_tengah, 0)} pasang
            </div>
        </div>
        """)

        # TABEL HASIL PERHITUNGAN
        st.markdown("#### Tabel Hasil Perhitungan")

        df_hasil_perhitungan = pd.DataFrame([
            {
                "Aturan": rule["Kode"],
                "Keterangan": rule["IF"] + " → " + rule["THEN"],
                "α-Predikat": rule["alpha"],
                "Nilai z": rule["z"],
                "α × z": rule["hasil"]
            }
            for rule in hasil["aturan"]
        ])

        baris_total = pd.DataFrame([{
            "Aturan": "TOTAL",
            "Keterangan": "Hasil defuzzifikasi (Weighted Average)",
            "α-Predikat": hasil["total_alpha"],
            "Nilai z": np.nan,
            "α × z": hasil["pembilang"]
        }])

        df_hasil_perhitungan = pd.concat(
            [df_hasil_perhitungan, baris_total],
            ignore_index=True
        )

        st.dataframe(
            df_hasil_perhitungan.style.format({
                "α-Predikat": "{:.4f}",
                "Nilai z": lambda nilai: "-" if pd.isna(nilai) else f"{nilai:.4f}",
                "α × z": "{:.4f}"
            }),
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            f"Nilai akhir produksi = {fmt(hasil['pembilang'], 4)} ÷ "
            f"{fmt(hasil['total_alpha'], 4)} = {fmt(nilai_hasil, 4)} "
            "pasang/minggu."
        )

        # KPI

        k1, k2, k3 = st.columns(3)

        k1.metric(
            "Permintaan Input",
            fmt(st.session_state.permintaan, 0) + " pasang"
        )

        k2.metric(
            "Persediaan Input",
            fmt(st.session_state.persediaan, 0) + " pasang"
        )

        k3.metric(
            "Total α-Predikat",
            fmt(hasil["total_alpha"], 4)
        )

        st.write("")

        # ====================================================
        # 14. TAB ANALISIS
        # ====================================================

        tab1, tab2, tab3, tab4 = st.tabs([

            "📈 Kurva Keanggotaan",

            "🧩 Fuzzifikasi",

            "⚙️ Mesin Inferensi",

            "∑ Defuzzifikasi"

        ])

        # ----------------------------------------------------
        # TAB 1: VISUALISASI
        # ----------------------------------------------------

        with tab1:

            st.markdown("### Visualisasi Kurva Keanggotaan")

            c1, c2 = st.columns(2)

            with c1:

                fig_permintaan = grafik_keanggotaan(

                    "Kurva Permintaan",

                    "Permintaan (pasang)",

                    xmin,
                    xmax,

                    st.session_state.permintaan,

                    linear_turun,
                    linear_naik,

                    "Turun",
                    "Naik"

                )

                st.plotly_chart(
                    fig_permintaan,
                    use_container_width=True
                )

            with c2:

                fig_persediaan = grafik_keanggotaan(

                    "Kurva Persediaan",

                    "Persediaan (pasang)",

                    ymin,
                    ymax,

                    st.session_state.persediaan,

                    linear_turun,
                    linear_naik,

                    "Sedikit",
                    "Banyak"

                )

                st.plotly_chart(
                    fig_persediaan,
                    use_container_width=True
                )

            fig_z = grafik_produksi(
                zmin,
                zmax,
                nilai_hasil
            )

            st.plotly_chart(
                fig_z,
                use_container_width=True
            )

            st.caption(
                "Garis putus-putus menunjukkan posisi nilai input "
                "dan hasil produksi pada kurva."
            )

        # ----------------------------------------------------
        # TAB 2: FUZZIFIKASI
        # ----------------------------------------------------

        with tab2:

            st.markdown("### Hasil Fuzzifikasi")

            st.caption(
                "Derajat keanggotaan setiap himpunan fuzzy."
            )

            for nama, nilai in hasil["keanggotaan"].items():

                kiri, kanan = st.columns([4, 1])

                kiri.markdown(f"**{nama}**")

                kanan.markdown(
                    f"**{nilai:.4f}**"
                )

                st.progress(
                    float(np.clip(nilai, 0, 1))
                )

            st.info(
                "Fuzzifikasi mengubah nilai tegas permintaan "
                "dan persediaan menjadi derajat keanggotaan "
                "pada setiap himpunan fuzzy."
            )

        # ----------------------------------------------------
        # TAB 3: MESIN INFERENSI
        # ----------------------------------------------------

        with tab3:

            st.markdown("### Basis Aturan Fuzzy")

            st.caption(
                "Empat aturan IF–AND–THEN dengan operator "
                "Zadeh (min)."
            )

            for rule in hasil["aturan"]:

                render_html(f"""
                <div class="rule-card">
                    <div class="rule-title">{rule['Kode']}</div>
                    <div><b>IF</b> {rule['IF']}</div>
                    <div><b>THEN</b> {rule['THEN']}</div>
                    <br>
                    <div style="color:#64748B;font-size:13px;">
                        α-predikat = {fmt(rule['alpha'], 4)}<br>
                        Nilai tegas z = {fmt(rule['z'], 4)}<br>
                        α × z = {fmt(rule['hasil'], 4)}
                    </div>
                </div>
                """)

            df_aturan = pd.DataFrame([

                {
                    "Rule": r["Kode"],
                    "IF": r["IF"],
                    "THEN": r["THEN"],
                    "α-Predikat": r["alpha"],
                    "Nilai z": r["z"],
                    "α × z": r["hasil"]
                }

                for r in hasil["aturan"]

            ])

            st.markdown("#### Tabel Evaluasi Aturan")

            st.dataframe(

                df_aturan.style.format({

                    "α-Predikat": "{:.4f}",
                    "Nilai z": "{:.4f}",
                    "α × z": "{:.4f}"

                }),

                use_container_width=True,
                hide_index=True

            )

        # ----------------------------------------------------
        # TAB 4: DEFUZZIFIKASI
        # ----------------------------------------------------

        with tab4:

            st.markdown("### Perhitungan Defuzzifikasi")

            st.write(
                "Metode Tsukamoto menggunakan rata-rata "
                "terbobot untuk mendapatkan nilai output tegas."
            )

            st.markdown("**Rumus Weighted Average:**")

            st.latex(
                r"Z = \frac{\sum_{i=1}^{n}\alpha_i z_i}"
                r"{\sum_{i=1}^{n}\alpha_i}"
            )

            st.markdown("**Substitusi angka hasil perhitungan:**")

            for r in hasil["aturan"]:

                st.latex(
                    r"\alpha_{" + r["Kode"][1] + r"}"
                    r"\times z_{" + r["Kode"][1] + r"}"
                    r" = "
                    + fmt(r["alpha"], 4)
                    + r"\times"
                    + fmt(r["z"], 4)
                    + r" = "
                    + fmt(r["hasil"], 4)
                )

            st.markdown("**Jumlah pembilang:**")

            st.latex(
                r"\sum \alpha_i z_i = "
                + fmt(hasil["pembilang"], 4)
            )

            st.markdown("**Jumlah penyebut:**")

            st.latex(
                r"\sum \alpha_i = "
                + fmt(hasil["total_alpha"], 4)
            )

            st.markdown("**Hasil akhir:**")

            st.latex(
                r"Z = \frac{"
                + fmt(hasil["pembilang"], 4)
                + r"}{"
                + fmt(hasil["total_alpha"], 4)
                + r"}"
            )

            st.latex(
                r"Z = " + fmt(nilai_hasil, 4)
            )

            st.success(
                "Rekomendasi produksi: "
                + fmt(nilai_bulat, 0)
                + " pasang per minggu."
            )


# ============================================================
# 15. RIWAYAT SIMULASI
# ============================================================

st.divider()

st.markdown(
    '<div class="section-label">03 / DOKUMENTASI SIMULASI</div>',
    unsafe_allow_html=True
)

st.markdown("### Riwayat Simulasi")

if st.session_state.riwayat:

    df_riwayat = pd.DataFrame(
        st.session_state.riwayat
    )

    st.dataframe(

        df_riwayat.style.format({

            "Produksi Eksak": "{:.4f}",
            "Total Alpha": "{:.4f}"

        }),

        use_container_width=True,
        hide_index=True

    )

    c1, c2, c3 = st.columns([1, 1, 3])

    with c1:

        if st.button(
            "🗑️ Reset Riwayat",
            use_container_width=True
        ):

            st.session_state.riwayat = []

            st.rerun()

    with c2:

        csv = df_riwayat.to_csv(
            index=False
        ).encode("utf-8-sig")

        st.download_button(

            "⬇️ Download CSV",

            data=csv,

            file_name="laporan_produksi_sepatu.csv",

            mime="text/csv",

            use_container_width=True

        )

else:

    st.info(
        "Belum ada riwayat perhitungan. "
        "Lakukan simulasi untuk menyimpan hasil."
    )


# ============================================================
# 16. INFORMASI METODE
# ============================================================

with st.expander("📚 Informasi Metode Fuzzy Tsukamoto"):

    st.markdown("""
    **Nama Sistem:** Sistem Pendukung Keputusan
    Penentuan Jumlah Produksi Sepatu.

    **Metode:** Fuzzy Inference System Tsukamoto.

    **Tahapan perhitungan:**

    1. Fuzzifikasi: menentukan derajat keanggotaan
       permintaan dan persediaan.
    2. Inferensi: mengevaluasi aturan IF–AND–THEN
       menggunakan operator Zadeh (min).
    3. Menentukan nilai tegas z berdasarkan
       α-predikat pada konsekuen monoton.
    4. Defuzzifikasi: menghitung rata-rata terbobot.

    **Variabel fuzzy:**

    - Permintaan: TURUN dan NAIK.
    - Persediaan: SEDIKIT dan BANYAK.
    - Produksi: BERKURANG dan BERTAMBAH.

    **Basis aturan:**

    - R1: IF Permintaan TURUN AND Persediaan BANYAK
      THEN Produksi BERKURANG.
    - R2: IF Permintaan TURUN AND Persediaan SEDIKIT
      THEN Produksi BERKURANG.
    - R3: IF Permintaan NAIK AND Persediaan BANYAK
      THEN Produksi BERTAMBAH.
    - R4: IF Permintaan NAIK AND Persediaan SEDIKIT
      THEN Produksi BERTAMBAH.

    **Catatan:** Domain dan satuan menggunakan
    ketentuan kasus produksi sepatu.
    """)

render_html("""
<div class="footer">
    SPK PENENTUAN JUMLAH PRODUKSI SEPATU<br>
    Fuzzy Inference System (FIS) Tsukamoto
</div>
""")