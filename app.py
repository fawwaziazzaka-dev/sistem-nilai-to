import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fpdf import FPDF
import hashlib
import html
import io
import re
from datetime import date

# --- KONFIGURASI HALAMAN STREAMLIT ---
st.set_page_config(
    page_title="Sistem Informasi Nilai TO, TKA & UTBK",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- INJEKSI CSS: LATAR BIRU TENANG, TERANG & TIPIS + SEMUA TABEL TANPA GARIS ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    :root {
        color-scheme: light;
    }

    /* 60% DOMINANT: Latar belakang biru tenang, terang & tipis */
    html, body, [class*="css"], .stApp {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        background: linear-gradient(180deg, #F3F9FF 0%, #EBF4FE 100%) !important;
        color: #1E293B !important;
    }

    /* Top Header Bar transparan selaras latar */
    [data-testid="stHeader"] {
        background-color: rgba(243, 249, 255, 0.85) !important;
        backdrop-filter: blur(6px);
    }

    /* Ruang bernapas (Whitespace & 8-pt Grid System) */
    .block-container {
        padding-top: 1.75rem !important;
        padding-bottom: 3rem !important;
        padding-left: 2.25rem !important;
        padding-right: 2.25rem !important;
        max-width: 1480px;
    }

    /* Sidebar: Biru es lembut sedikit lebih tegas untuk pemisah navigasi */
    [data-testid="stSidebar"] {
        background-color: #E3EFFC !important;
        border-right: 1px solid #C8DDF5;
    }
    [data-testid="stSidebar"] * {
        color: #1E293B;
    }

    /* 30% SECONDARY SURFACE: Kartu putih bersih untuk grafik & ringkasan */
    [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF !important;
        border: 1px solid #D2E4F8 !important;
        border-radius: 16px !important;
        padding: 1.15rem 1.25rem !important;
        box-shadow: 0 8px 24px -8px rgba(15, 52, 96, 0.07);
        transition: border-color 0.25s ease, box-shadow 0.25s ease;
    }

    [data-testid="stVerticalBlockBorderWrapper"]:hover {
        border-color: #93C5FD !important;
        box-shadow: 0 12px 28px -8px rgba(14, 116, 144, 0.11);
    }

    /* Tipografi Judul & Label */
    h1, h2, h3, h4, h5, h6 {
        color: #0F172A !important;
    }
    p, label, .stMarkdown {
        color: #334155;
    }

    /* Header Banner Utama */
    .dashboard-header {
        background: linear-gradient(120deg, #E0F2FE 0%, #DBEAFE 55%, #EFF6FF 100%);
        border: 1px solid #BAE6FD;
        border-radius: 16px;
        padding: 1.35rem 1.75rem;
        margin-bottom: 1.25rem;
        box-shadow: 0 4px 16px -4px rgba(14, 165, 233, 0.08);
    }
    .dashboard-title {
        font-size: 1.65rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        color: #0F172A !important;
        margin: 0;
    }
    .dashboard-subtitle {
        font-size: 0.92rem;
        color: #475569 !important;
        margin-top: 0.3rem;
        margin-bottom: 0;
    }

    /* Styling Tabs yang Bersih & Modern */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #DFEEFD;
        padding: 6px;
        border-radius: 12px;
        border: 1px solid #C5DDF7;
    }
    .stTabs [data-baseweb="tab"] {
        height: 42px;
        border-radius: 8px;
        padding: 0 18px;
        font-weight: 600;
        font-size: 0.9rem;
        color: #475569 !important;
        border: none !important;
        background-color: transparent;
        transition: all 0.2s ease;
    }
    .stTabs [data-baseweb="tab"]:hover {
        color: #0F172A !important;
        background-color: rgba(255, 255, 255, 0.65);
    }
    .stTabs [aria-selected="true"] {
        background-color: #FFFFFF !important;
        color: #0284C7 !important;
        border: 1px solid #BAE6FD !important;
        box-shadow: 0 2px 8px rgba(2, 132, 199, 0.10);
    }
    .stTabs [data-baseweb="tab-highlight"] {
        display: none;
    }

    /* Input & Selectbox agar selaras dengan tema terang */
    [data-baseweb="select"] > div,
    [data-baseweb="input"] > div {
        background-color: #F8FBFF !important;
        border-color: #CBDFF5 !important;
        color: #0F172A !important;
    }

    /* Kartu KPI Kustom */
    .kpi-card {
        background: #F6FAFF;
        border: 1px solid #D6E7FA;
        border-radius: 12px;
        padding: 0.85rem 1rem;
        text-align: left;
    }
    .kpi-label {
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #64748B;
        margin-bottom: 0.25rem;
    }
    .kpi-value {
        font-size: 1.45rem;
        font-weight: 800;
        font-variant-numeric: tabular-nums;
        color: #0F172A;
        line-height: 1.2;
    }
    .kpi-sub {
        font-size: 0.75rem;
        color: #059669;
        margin-top: 0.2rem;
        font-weight: 600;
    }

    /* Badge Sub-tes */
    .subtest-badge {
        display: inline-block;
        background: #E0F2FE;
        color: #0369A1;
        border: 1px solid #BAE6FD;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        padding: 2px 10px;
        border-radius: 999px;
        margin-bottom: 0.35rem;
    }

    /* SEMUA TABEL TANPA GARIS (BORDERLESS & CLEAN) */
    [data-testid="stDataFrame"],
    [data-testid="stTable"] {
        border: none !important;
    }
    .clean-table-scroll {
        width: 100%;
        overflow-x: auto;
        overflow-y: auto;
        border: none !important;
        background: transparent !important;
        padding-right: 2px;
    }
    .clean-table-scroll::-webkit-scrollbar {
        width: 5px;
        height: 5px;
    }
    .clean-table-scroll::-webkit-scrollbar-thumb {
        background: #CBDFF5;
        border-radius: 999px;
    }
    table.clean-borderless {
        width: 100%;
        border-collapse: collapse;
        border-spacing: 0;
        border: none !important;
        background: transparent !important;
        font-size: 0.85rem;
    }
    table.clean-borderless thead,
    table.clean-borderless tbody,
    table.clean-borderless tr,
    table.clean-borderless th,
    table.clean-borderless td {
        border: none !important;
        outline: none !important;
    }
    table.clean-borderless thead th {
        position: sticky;
        top: 0;
        background-color: #E4F0FD;
        color: #0369A1;
        font-weight: 700;
        font-size: 0.74rem;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        padding: 9px 12px;
        text-align: left;
        white-space: nowrap;
        z-index: 1;
    }
    table.clean-borderless thead th:first-child {
        border-top-left-radius: 8px;
        border-bottom-left-radius: 8px;
    }
    table.clean-borderless thead th:last-child {
        border-top-right-radius: 8px;
        border-bottom-right-radius: 8px;
    }
    table.clean-borderless tbody tr {
        transition: background-color 0.18s ease;
    }
    table.clean-borderless tbody tr:nth-child(even) {
        background-color: rgba(241, 247, 254, 0.65);
    }
    table.clean-borderless tbody tr:hover {
        background-color: rgba(224, 242, 254, 0.75);
    }
    table.clean-borderless tbody td {
        padding: 8px 12px;
        color: #1E293B;
        vertical-align: middle;
        white-space: nowrap;
    }
    table.clean-borderless .align-right {
        text-align: right;
        font-variant-numeric: tabular-nums;
    }
    table.clean-borderless .cell-muted {
        color: #64748B;
        font-size: 0.80rem;
        font-variant-numeric: tabular-nums;
    }
    table.clean-borderless .cell-accent {
        font-weight: 700;
        color: #0284C7;
        font-variant-numeric: tabular-nums;
    }
    table.clean-borderless .cell-primary {
        font-weight: 500;
        color: #0F172A;
    }

    /* Divider lembut */
    hr {
        border-color: #CFE2F7 !important;
        margin-top: 1.5rem !important;
        margin-bottom: 1.5rem !important;
    }
</style>
""", unsafe_allow_html=True)

# LIST MATA PELAJARAN PILIHAN TKA SMA
DAFTAR_MAPEL_PILIHAN = [
    "-",
    "Matematika Lanjut",
    "Bahasa Inggris Lanjut",
    "Fisika",
    "Kimia",
    "Biologi",
    "Ekonomi",
    "Sosiologi",
    "Geografi",
    "Sejarah",
    "Bahasa Jepang",
    "Bahasa Mandarin",
    "Bahasa Jerman",
    "Bahasa Prancis",
    "Bahasa Arab",
    "Bahasa Korea"
]

# KONFIGURASI RENTANG KETERCAPAIAN SKOR SKALA 50
URUTAN_KATEGORI = [
    "≥ 800",
    "750 - 799",
    "700 - 749",
    "650 - 699",
    "600 - 649",
    "550 - 599",
    "500 - 549",
    "450 - 499",
    "400 - 449",
    "< 400"
]

WARNA_KATEGORI = {
    "≥ 800": "#059669",
    "750 - 799": "#10B981",
    "700 - 749": "#14B8A6",
    "650 - 699": "#0284C7",
    "600 - 649": "#3B82F6",
    "550 - 599": "#6366F1",
    "500 - 549": "#8B5CF6",
    "450 - 499": "#F59E0B",
    "400 - 449": "#F97316",
    "< 400": "#E11D48"
}

PALET_GARIS_HARMONIS = [
    "#0284C7", "#059669", "#D97706", "#7C3AED",
    "#DB2777", "#0D9488", "#EA580C", "#2563EB"
]

KOLOM_IMPORT_STANDAR = [
    "nis", "nama", "kategori", "nama_to", "tanggal",
    "tka_b_indo", "tka_b_inggris", "tka_math",
    "tka_mapel1_nama", "tka_mapel1_nilai", "tka_mapel2_nama", "tka_mapel2_nilai",
    "utbk_pu", "utbk_pk", "utbk_ppu", "utbk_pbm",
    "utbk_lit_indo", "utbk_lit_ing", "utbk_pm", "total_utbk"
]

ALIAS_KOLOM_IMPORT = {
    "nis": "nis",
    "nis siswa": "nis",
    "id siswa": "nis",
    "nama": "nama",
    "nama siswa": "nama",
    "nama lengkap": "nama",
    "kategori": "kategori",
    "kategori to": "kategori",
    "jenis to": "kategori",
    "nama_to": "nama_to",
    "nama to": "nama_to",
    "seri to": "nama_to",
    "try out": "nama_to",
    "to": "nama_to",
    "tanggal": "tanggal",
    "tgl": "tanggal",
    "tanggal pelaksanaan": "tanggal",
    "tka_b_indo": "tka_b_indo",
    "tka b indo": "tka_b_indo",
    "tka bahasa indonesia": "tka_b_indo",
    "tka_b_inggris": "tka_b_inggris",
    "tka b inggris": "tka_b_inggris",
    "tka bahasa inggris": "tka_b_inggris",
    "tka_math": "tka_math",
    "tka matematika": "tka_math",
    "tka mtk": "tka_math",
    "tka_mapel1_nama": "tka_mapel1_nama",
    "mapel pilihan 1": "tka_mapel1_nama",
    "tka_mapel1_nilai": "tka_mapel1_nilai",
    "nilai mapel pilihan 1": "tka_mapel1_nilai",
    "tka_mapel2_nama": "tka_mapel2_nama",
    "mapel pilihan 2": "tka_mapel2_nama",
    "tka_mapel2_nilai": "tka_mapel2_nilai",
    "nilai mapel pilihan 2": "tka_mapel2_nilai",
    "utbk_pu": "utbk_pu",
    "pu": "utbk_pu",
    "penalaran umum": "utbk_pu",
    "utbk_pk": "utbk_pk",
    "pk": "utbk_pk",
    "pengetahuan kuantitatif": "utbk_pk",
    "utbk_ppu": "utbk_ppu",
    "ppu": "utbk_ppu",
    "utbk_pbm": "utbk_pbm",
    "pbm": "utbk_pbm",
    "utbk_lit_indo": "utbk_lit_indo",
    "lit indo": "utbk_lit_indo",
    "literasi b indo": "utbk_lit_indo",
    "literasi bahasa indonesia": "utbk_lit_indo",
    "utbk_lit_ing": "utbk_lit_ing",
    "lit ing": "utbk_lit_ing",
    "literasi b ing": "utbk_lit_ing",
    "literasi bahasa inggris": "utbk_lit_ing",
    "utbk_pm": "utbk_pm",
    "pm": "utbk_pm",
    "penalaran matematika": "utbk_pm",
    "total_utbk": "total_utbk",
    "total utbk": "total_utbk",
    "rata-rata utbk": "total_utbk",
    "rata rata utbk": "total_utbk",
    "skor utbk": "total_utbk"
}

# ==========================================
# FUNGSI GENERATOR LAPORAN PDF (DIAGRAM + KETERANGAN)
# ==========================================
def pdf_text(val) -> str:
    """Mensterilkan karakter Unicode agar kompatibel dengan font standar PDF (Latin-1)."""
    s = str(val)
    replacements = {
        "≥": ">=",
        "≤": "<=",
        "—": "-",
        "–": "-",
        "•": "-",
        "“": '"',
        "”": '"',
        "‘": "'",
        "’": "'",
        "…": "..."
    }
    for k, v in replacements.items():
        s = s.replace(k, v)
    return s.encode("latin-1", errors="replace").decode("latin-1")

def buat_chart_donut_utbk_pdf(df_sumber: pd.DataFrame, label_to: str) -> io.BytesIO:
    """Merender diagram donut distribusi rata-rata UTBK skala 50 ke buffer PNG."""
    s_kat = df_sumber["total_utbk"].apply(kategorikan_skor)
    vc = s_kat.value_counts()

    labels = [k for k in URUTAN_KATEGORI if vc.get(k, 0) > 0]
    sizes = [int(vc[k]) for k in labels]
    colors = [WARNA_KATEGORI[k] for k in labels]
    total = sum(sizes)
    mean_val = df_sumber["total_utbk"].mean()

    fig, ax = plt.subplots(figsize=(7.6, 3.6), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")

    wedges, _ = ax.pie(
        sizes,
        colors=colors,
        startangle=90,
        counterclock=False,
        wedgeprops=dict(width=0.42, edgecolor="white", linewidth=2)
    )
    ax.text(
        0, 0.08, "Rata-rata",
        ha="center", va="center", fontsize=9, color="#64748B", fontweight="bold"
    )
    ax.text(
        0, -0.14, f"{mean_val:.2f}",
        ha="center", va="center", fontsize=14, color="#0F172A", fontweight="bold"
    )

    legend_labels = [
        f"{k.replace('≥', '>=')} : {v} data ({(v / total * 100):.1f}%)"
        for k, v in zip(labels, sizes)
    ]
    ax.legend(
        wedges,
        legend_labels,
        title="Rentang Skor (Skala 50)",
        loc="center left",
        bbox_to_anchor=(1.02, 0.5),
        frameon=True,
        facecolor="#F8FAFC",
        edgecolor="#CBD5E1",
        fontsize=8.5,
        title_fontsize=9
    )
    ax.set_title(
        f"Proporsi Capaian Rata-rata Skor UTBK ({label_to})",
        fontsize=11, fontweight="bold", color="#0F172A", pad=10
    )
    ax.axis("equal")
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=180)
    plt.close(fig)
    buf.seek(0)
    return buf

def buat_chart_grid_subtes_pdf(df_sumber: pd.DataFrame, utbk_labels: dict) -> io.BytesIO:
    """Merender grid 7 diagram donut sub-tes UTBK beserta legenda warna."""
    fig, axes = plt.subplots(2, 4, figsize=(9.2, 4.4), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")
    axes_flat = axes.flatten()

    items = list(utbk_labels.items())
    for idx, (col_db, label_sub) in enumerate(items):
        ax = axes_flat[idx]
        s_kat = df_sumber[col_db].apply(kategorikan_skor)
        vc = s_kat.value_counts()
        labels = [k for k in URUTAN_KATEGORI if vc.get(k, 0) > 0]
        sizes = [int(vc[k]) for k in labels]
        colors = [WARNA_KATEGORI[k] for k in labels]
        mean_sub = df_sumber[col_db].mean()

        ax.pie(
            sizes,
            colors=colors,
            startangle=90,
            counterclock=False,
            wedgeprops=dict(width=0.44, edgecolor="white", linewidth=1.4)
        )
        ax.text(0, 0.10, "Mean", ha="center", va="center", fontsize=7, color="#64748B")
        ax.text(0, -0.14, f"{mean_sub:.1f}", ha="center", va="center", fontsize=9.5, color="#0F172A", fontweight="bold")
        ax.set_title(label_sub, fontsize=8.5, fontweight="bold", color="#0F172A", pad=4)
        ax.axis("equal")

    # Slot ke-8 digunakan sebagai kotak legenda rentang warna
    ax_leg = axes_flat[7]
    ax_leg.axis("off")
    handles = [
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=WARNA_KATEGORI[k], markersize=8)
        for k in URUTAN_KATEGORI
    ]
    leg_texts = [k.replace("≥", ">=") for k in URUTAN_KATEGORI]
    ax_leg.legend(
        handles,
        leg_texts,
        title="Skala Warna",
        loc="center",
        frameon=True,
        facecolor="#F8FAFC",
        edgecolor="#CBD5E1",
        fontsize=7.2,
        title_fontsize=8,
        ncol=2
    )

    plt.tight_layout(pad=0.8)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=180)
    plt.close(fig)
    buf.seek(0)
    return buf

def buat_chart_tren_utbk_pdf(filtered_df: pd.DataFrame, urutan_to: list, utbk_labels: dict, is_single_student: bool) -> io.BytesIO:
    """Merender 2 grafik garis: (1) Tren Rata-rata UTBK dan (2) Tren 7 Sub-tes UTBK."""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.4, 5.8), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")

    # Panel 1: Tren Rata-rata Total UTBK
    agg_total = (
        filtered_df.groupby("nama_to", as_index=False)
        .agg(mean_val=("total_utbk", "mean"), max_val=("total_utbk", "max"), min_val=("total_utbk", "min"))
    )
    agg_total["nama_to"] = pd.Categorical(agg_total["nama_to"], categories=urutan_to, ordered=True)
    agg_total = agg_total.sort_values("nama_to")

    x_labels = agg_total["nama_to"].astype(str).tolist()
    y_mean = agg_total["mean_val"].tolist()

    ax1.plot(x_labels, y_mean, marker="o", linewidth=2.4, color="#0284C7", label="Rata-rata Skor UTBK")
    if not is_single_student and len(filtered_df["nama"].unique()) > 1:
        ax1.fill_between(
            x_labels,
            agg_total["min_val"].tolist(),
            agg_total["max_val"].tolist(),
            color="#BAE6FD",
            alpha=0.35,
            label="Rentang Min - Maks Siswa"
        )

    for xi, yi in enumerate(y_mean):
        ax1.annotate(
            f"{yi:.1f}",
            (xi, yi),
            textcoords="offset points",
            xytext=(0, 7),
            ha="center",
            fontsize=8,
            fontweight="bold",
            color="#0F172A"
        )

    ax1.set_title("Tren Rata-rata Skor UTBK Antar Seri TO", fontsize=10.5, fontweight="bold", color="#0F172A", pad=8)
    ax1.set_ylabel("Skor UTBK", fontsize=8.5, color="#334155")
    ax1.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.tick_params(labelsize=8)
    if len(y_mean) > 0:
        ax1.set_ylim(max(0, min(agg_total["min_val"]) - 40), max(agg_total["max_val"]) + 45)
    ax1.legend(loc="upper left", fontsize=8, frameon=True, facecolor="#F8FAFC", edgecolor="#CBD5E1")

    # Panel 2: Tren 7 Sub-tes UTBK
    for idx, (col_db, label_sub) in enumerate(utbk_labels.items()):
        agg_sub = filtered_df.groupby("nama_to", as_index=False)[col_db].mean()
        agg_sub["nama_to"] = pd.Categorical(agg_sub["nama_to"], categories=urutan_to, ordered=True)
        agg_sub = agg_sub.sort_values("nama_to")
        ax2.plot(
            agg_sub["nama_to"].astype(str).tolist(),
            agg_sub[col_db].tolist(),
            marker="o",
            markersize=4.5,
            linewidth=1.8,
            color=PALET_GARIS_HARMONIS[idx % len(PALET_GARIS_HARMONIS)],
            label=label_sub
        )

    ax2.set_title("Tren Rata-rata per Sub-tes UTBK", fontsize=10.5, fontweight="bold", color="#0F172A", pad=8)
    ax2.set_ylabel("Skor Sub-tes", fontsize=8.5, color="#334155")
    ax2.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.tick_params(labelsize=8)
    ax2.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.18),
        ncol=4,
        fontsize=7.5,
        frameon=True,
        facecolor="#F8FAFC",
        edgecolor="#CBD5E1"
    )

    plt.tight_layout(h_pad=1.6)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=180)
    plt.close(fig)
    buf.seek(0)
    return buf

def buat_chart_tren_tka_pdf(filtered_df: pd.DataFrame, urutan_to: list) -> io.BytesIO:
    """Merender grafik garis perkembangan nilai TKA wajib & pilihan."""
    fig, ax = plt.subplots(figsize=(8.4, 3.1), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")

    tka_cols = [
        ("tka_b_indo", "TKA B. Indonesia"),
        ("tka_b_inggris", "TKA B. Inggris"),
        ("tka_math", "TKA Matematika"),
        ("tka_mapel1_nilai", "Mapel Pilihan 1"),
        ("tka_mapel2_nilai", "Mapel Pilihan 2")
    ]

    for idx, (col_db, label_tka) in enumerate(tka_cols):
        agg_tka = filtered_df.groupby("nama_to", as_index=False)[col_db].mean()
        agg_tka["nama_to"] = pd.Categorical(agg_tka["nama_to"], categories=urutan_to, ordered=True)
        agg_tka = agg_tka.sort_values("nama_to")
        ax.plot(
            agg_tka["nama_to"].astype(str).tolist(),
            agg_tka[col_db].tolist(),
            marker="s",
            markersize=4.5,
            linewidth=1.8,
            color=PALET_GARIS_HARMONIS[idx % len(PALET_GARIS_HARMONIS)],
            label=label_tka
        )

    ax.set_title("Tren Rata-rata Nilai TKA Antar Seri TO", fontsize=10.5, fontweight="bold", color="#0F172A", pad=8)
    ax.set_ylabel("Skor TKA", fontsize=8.5, color="#334155")
    ax.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(labelsize=8)
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.22),
        ncol=3,
        fontsize=7.8,
        frameon=True,
        facecolor="#F8FAFC",
        edgecolor="#CBD5E1"
    )

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=180)
    plt.close(fig)
    buf.seek(0)
    return buf

class LaporanEvaluasiPDF(FPDF):
    def header(self):
        if self.page_no() > 1:
            self.set_font("Helvetica", "B", 8.5)
            self.set_text_color(100, 116, 139)
            self.cell(0, 6, pdf_text("Laporan Evaluasi & Analisis Nilai Try Out (UTBK & TKA)"), align="L")
            self.ln(4)
            self.set_draw_color(203, 223, 245)
            self.line(12, self.get_y(), 198, self.get_y())
            self.ln(4)

    def footer(self):
        self.set_y(-13)
        self.set_draw_color(203, 223, 245)
        self.line(12, self.get_y(), 198, self.get_y())
        self.set_font("Helvetica", "", 8)
        self.set_text_color(100, 116, 139)
        self.cell(95, 7, pdf_text(f"Dicetak pada {date.today().strftime('%d-%m-%Y')}"), align="L")
        self.cell(91, 7, pdf_text(f"Halaman {self.page_no()} dari {{nb}}"), align="R")

def generate_laporan_pdf(
    filtered_df: pd.DataFrame,
    sel_kategori: str,
    sel_siswa: str,
    sel_nis: str,
    sel_to_fokus: str,
    utbk_labels: dict
) -> bytes:
    """Menyusun dokumen PDF lengkap berisi diagram, keterangan analisis, dan tabel rekap."""
    df_capai = filtered_df.copy()
    if sel_to_fokus != "Semua TO":
        df_capai = df_capai[df_capai["nama_to"] == sel_to_fokus]
    if df_capai.empty:
        df_capai = filtered_df.copy()

    urutan_to = filtered_df.sort_values(["tanggal", "id"])["nama_to"].drop_duplicates().tolist()
    is_single_student = sel_siswa != "Semua Siswa"

    # Statistik utama
    mean_utbk = df_capai["total_utbk"].mean()
    max_utbk = df_capai["total_utbk"].max()
    min_utbk = df_capai["total_utbk"].min()
    median_utbk = df_capai["total_utbk"].median()
    best_row = df_capai.loc[df_capai["total_utbk"].idxmax()]

    # Analisis sub-tes terkuat & terlemah
    sub_means = {label: df_capai[col].mean() for col, label in utbk_labels.items()}
    sub_terkuat = max(sub_means.items(), key=lambda x: x[1])
    sub_terlemah = min(sub_means.items(), key=lambda x: x[1])

    # Rentang skor dominan
    s_kat_utama = df_capai["total_utbk"].apply(kategorikan_skor)
    kat_dominan = s_kat_utama.value_counts().idxmax()
    jml_dominan = int(s_kat_utama.value_counts().max())
    pct_dominan = (jml_dominan / len(df_capai) * 100) if len(df_capai) > 0 else 0

    # Render gambar grafik
    img_donut = buat_chart_donut_utbk_pdf(df_capai, sel_to_fokus)
    img_grid = buat_chart_grid_subtes_pdf(df_capai, utbk_labels)
    img_tren_utbk = buat_chart_tren_utbk_pdf(filtered_df, urutan_to, utbk_labels, is_single_student)
    img_tren_tka = buat_chart_tren_tka_pdf(filtered_df, urutan_to)

    pdf = LaporanEvaluasiPDF(orientation="P", unit="mm", format="A4")
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.set_margins(12, 12, 12)

    # =========================================================================
    # HALAMAN 1: HEADER, RINGKASAN KPI & DIAGRAM DISTRIBUSI RATA-RATA UTBK
    # =========================================================================
    pdf.add_page()

    # Banner Header
    pdf.set_fill_color(224, 242, 254)
    pdf.set_draw_color(186, 230, 253)
    pdf.rect(12, 12, 186, 24, style="DF")

    pdf.set_xy(16, 15)
    pdf.set_font("Helvetica", "B", 15)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 7, pdf_text("LAPORAN EVALUASI & ANALISIS NILAI TRY OUT"), ln=True)

    pdf.set_x(16)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(51, 65, 85)
    info_filter = (
        f"Kategori: {sel_kategori}  |  Siswa: {sel_siswa}  |  NIS: {sel_nis}  |  "
        f"Fokus Diagram: {sel_to_fokus} ({len(df_capai)} record)"
    )
    pdf.cell(0, 6, pdf_text(info_filter), ln=True)
    pdf.ln(7)

    # 4 Kotak KPI Utama
    kpi_items = [
        ("RATA-RATA UTBK", f"{mean_utbk:.2f}", "Skor Mean Sampel", (2, 132, 199)),
        ("SKOR TERTINGGI", f"{max_utbk:.2f}", f"{best_row['nama'][:18]} ({best_row['nama_to']})", (5, 150, 105)),
        ("NILAI TENGAH", f"{median_utbk:.2f}", "Median Sampel", (99, 102, 241)),
        ("SKOR TERENDAH", f"{min_utbk:.2f}", "Batas Bawah Sampel", (217, 119, 6))
    ]
    start_x = 12
    y_kpi = pdf.get_y()
    box_w = 44.2
    gap = 3.0
    for idx, (lbl, val, sub, rgb) in enumerate(kpi_items):
        bx = start_x + idx * (box_w + gap)
        pdf.set_fill_color(246, 250, 255)
        pdf.set_draw_color(210, 228, 248)
        pdf.rect(bx, y_kpi, box_w, 21, style="DF")

        pdf.set_xy(bx + 2.5, y_kpi + 2)
        pdf.set_font("Helvetica", "B", 7)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(box_w - 5, 4, pdf_text(lbl), ln=True)

        pdf.set_x(bx + 2.5)
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_text_color(*rgb)
        pdf.cell(box_w - 5, 6.5, pdf_text(val), ln=True)

        pdf.set_x(bx + 2.5)
        pdf.set_font("Helvetica", "", 7)
        pdf.set_text_color(71, 85, 105)
        pdf.cell(box_w - 5, 4, pdf_text(sub), ln=True)

    pdf.set_y(y_kpi + 25)

    # Kotak Keterangan Ringkasan Eksekutif
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 7, pdf_text("1. Ringkasan Keterangan Capaian"), ln=True)

    ket_ringkasan = (
        f"Berdasarkan {len(df_capai)} data evaluasi pada cakupan '{sel_to_fokus}', rata-rata skor UTBK tercatat sebesar "
        f"{mean_utbk:.2f} dengan nilai tengah (median) {median_utbk:.2f}. Sebaran capaian terbanyak berada pada rentang "
        f"skor {kat_dominan} sebanyak {jml_dominan} data ({pct_dominan:.1f}%). "
        f"Secara rata-rata per bidang uji, sub-tes dengan capaian tertinggi adalah {sub_terkuat[0]} ({sub_terkuat[1]:.2f}), "
        f"sedangkan sub-tes yang memerlukan penguatan lebih lanjut adalah {sub_terlemah[0]} ({sub_terlemah[1]:.2f})."
    )
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(203, 213, 225)
    y_box1 = pdf.get_y()
    pdf.set_font("Helvetica", "", 9.2)
    pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(186, 5.2, pdf_text(ket_ringkasan), border=1, fill=True)
    pdf.ln(4)

    # Diagram 1: Donut Rata-rata UTBK
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 7, pdf_text("2. Diagram Distribusi Rata-rata Skor UTBK (Skala 50)"), ln=True)

    y_img1 = pdf.get_y()
    pdf.image(img_donut, x=14, y=y_img1, w=180)
    pdf.set_y(y_img1 + 83)

    # Keterangan Diagram 1 & Tabel Top 5 Sorotan Capaian
    pdf.set_font("Helvetica", "I", 8.8)
    pdf.set_text_color(71, 85, 105)
    pdf.multi_cell(
        186, 4.6,
        pdf_text(
            "Keterangan Diagram: Grafik donat di atas mengelompokkan capaian rata-rata skor UTBK ke dalam interval skala 50. "
            "Angka di bagian tengah menunjukkan nilai rata-rata keseluruhan sampel aktif. Tabel di bawah menampilkan 5 capaian tertinggi:"
        )
    )
    pdf.ln(2)

    top5_df = (
        df_capai[["nama", "nis", "nama_to", "total_utbk"]]
        .sort_values(by="total_utbk", ascending=False)
        .head(5)
        .reset_index(drop=True)
    )
    # Header Tabel Top 5
    pdf.set_fill_color(228, 240, 253)
    pdf.set_text_color(3, 105, 161)
    pdf.set_font("Helvetica", "B", 8.5)
    col_w_top = [12, 78, 34, 34, 28]
    headers_top = ["No.", "Nama Siswa", "NIS", "Seri TO", "Skor UTBK"]
    for h_txt, cw in zip(headers_top, col_w_top):
        pdf.cell(cw, 6.5, pdf_text(h_txt), border=0, fill=True, align="R" if h_txt == "Skor UTBK" else "L")
    pdf.ln()

    pdf.set_font("Helvetica", "", 8.5)
    for idx, r in top5_df.iterrows():
        fill_row = idx % 2 == 1
        pdf.set_fill_color(244, 248, 254)
        pdf.set_text_color(30, 41, 59)
        pdf.cell(col_w_top[0], 6, str(idx + 1), fill=fill_row)
        pdf.cell(col_w_top[1], 6, pdf_text(r["nama"]), fill=fill_row)
        pdf.cell(col_w_top[2], 6, pdf_text(r["nis"]), fill=fill_row)
        pdf.cell(col_w_top[3], 6, pdf_text(r["nama_to"]), fill=fill_row)
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.set_text_color(2, 132, 199)
        pdf.cell(col_w_top[4], 6, f"{r['total_utbk']:.2f}", fill=fill_row, align="R")
        pdf.set_font("Helvetica", "", 8.5)
        pdf.ln()

    # =========================================================================
    # HALAMAN 2: DIAGRAM GRID 7 SUB-TES UTBK & TABEL KETERANGAN SUB-TES
    # =========================================================================
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 7, pdf_text(f"3. Diagram Rincian 7 Sub-tes UTBK (Skala 50) - {sel_to_fokus}"), ln=True)

    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(71, 85, 105)
    pdf.multi_cell(
        186, 4.8,
        pdf_text(
            "Diagram grid berikut memperlihatkan proporsi sebaran nilai pada masing-masing dari 7 sub-tes UTBK. "
            "Perbandingan antar sub-tes membantu mengidentifikasi bidang literasi atau penalaran yang sudah kuat maupun yang masih tertinggal."
        )
    )
    pdf.ln(2)

    y_img2 = pdf.get_y()
    pdf.image(img_grid, x=12, y=y_img2, w=186)
    pdf.set_y(y_img2 + 92)

    pdf.set_font("Helvetica", "B", 10.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 7, pdf_text("Keterangan & Ringkasan Statistik per Sub-tes UTBK"), ln=True)

    # Tabel Ringkasan 7 Sub-tes (Total lebar = 186mm)
    col_w_sub = [52, 20, 22, 34, 58]
    headers_sub = ["Sub-tes UTBK", "Mean", "Tertinggi", "Rentang Dominan", "Capaian Tertinggi (Siswa - TO)"]
    pdf.set_fill_color(228, 240, 253)
    pdf.set_text_color(3, 105, 161)
    pdf.set_font("Helvetica", "B", 8)
    for h_txt, cw in zip(headers_sub, col_w_sub):
        align_h = "R" if h_txt in ("Mean", "Tertinggi") else "L"
        pdf.cell(cw, 6.5, pdf_text(h_txt), fill=True, align=align_h)
    pdf.ln()

    pdf.set_font("Helvetica", "", 8)
    for idx, (col_db, label_sub) in enumerate(utbk_labels.items()):
        fill_row = idx % 2 == 1
        pdf.set_fill_color(244, 248, 254)
        s_sub = df_capai[col_db]
        m_val = s_sub.mean()
        mx_val = s_sub.max()
        dom_kat = s_sub.apply(kategorikan_skor).value_counts().idxmax()
        top_r = df_capai.loc[s_sub.idxmax()]
        top_desc = f"{top_r['nama'][:22]} ({top_r['nama_to']})"

        pdf.set_text_color(15, 23, 42)
        pdf.cell(col_w_sub[0], 6.2, pdf_text(label_sub), fill=fill_row)
        pdf.set_text_color(2, 132, 199)
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(col_w_sub[1], 6.2, f"{m_val:.2f}", fill=fill_row, align="R")
        pdf.set_text_color(5, 150, 105)
        pdf.cell(col_w_sub[2], 6.2, f"{mx_val:.1f}", fill=fill_row, align="R")
        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(51, 65, 85)
        pdf.cell(col_w_sub[3], 6.2, pdf_text(f"  {dom_kat}"), fill=fill_row)
        pdf.cell(col_w_sub[4], 6.2, pdf_text(top_desc), fill=fill_row)
        pdf.ln()

    pdf.ln(4)
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(203, 213, 225)
    pdf.set_font("Helvetica", "", 8.8)
    pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(
        186, 4.8,
        pdf_text(
            f"Catatan Analisis Sub-tes: Selisih antara sub-tes terkuat ({sub_terkuat[0]}: {sub_terkuat[1]:.2f}) dan "
            f"sub-tes terendah ({sub_terlemah[0]}: {sub_terlemah[1]:.2f}) sebesar {(sub_terkuat[1] - sub_terlemah[1]):.2f} poin. "
            f"Fokus pendalaman materi pada {sub_terlemah[0]} berpotensi meningkatkan skor rata-rata UTBK secara signifikan."
        ),
        border=1,
        fill=True
    )

    # =========================================================================
    # HALAMAN 3: GRAFIK TREN PERKEMBANGAN UTBK & TKA BESERTA KETERANGAN
    # =========================================================================
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 7, pdf_text("4. Grafik Tren Perkembangan Skor UTBK Antar Seri TO"), ln=True)

    y_img3 = pdf.get_y()
    pdf.image(img_tren_utbk, x=13, y=y_img3, w=182)
    pdf.set_y(y_img3 + 124)

    # Hitung delta tren TO pertama vs terakhir
    if len(urutan_to) >= 2:
        to_awal, to_akhir = urutan_to[0], urutan_to[-1]
        skor_awal = filtered_df[filtered_df["nama_to"] == to_awal]["total_utbk"].mean()
        skor_akhir = filtered_df[filtered_df["nama_to"] == to_akhir]["total_utbk"].mean()
        delta = skor_akhir - skor_awal
        arah = "kenaikan" if delta > 0 else ("penurunan" if delta < 0 else "stabilitas")
        ket_tren = (
            f"Keterangan Tren UTBK: Dari pelaksanaan {to_awal} (rata-rata {skor_awal:.2f}) hingga {to_akhir} "
            f"(rata-rata {skor_akhir:.2f}), terjadi {arah} skor rata-rata sebesar {abs(delta):.2f} poin ({delta:+.2f}). "
            f"Grafik bagian bawah memperlihatkan konsistensi pergerakan setiap sub-tes dari waktu ke waktu."
        )
    else:
        ket_tren = (
            f"Keterangan Tren UTBK: Saat ini data baru tersedia untuk 1 seri evaluasi ({urutan_to[0]}). "
            f"Grafik tren pertumbuhan antar seri akan terbentuk otomatis setelah data TO berikutnya ditambahkan."
        )

    pdf.set_font("Helvetica", "", 8.8)
    pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(186, 4.8, pdf_text(ket_tren))
    pdf.ln(3)

    # Grafik Tren TKA
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 7, pdf_text("5. Grafik Tren Nilai TKA (Tes Kemampuan Akademik)"), ln=True)

    tka_cols_check = ["tka_b_indo", "tka_b_inggris", "tka_math", "tka_mapel1_nilai", "tka_mapel2_nilai"]
    total_skor_tka = filtered_df[tka_cols_check].sum().sum()

    y_img4 = pdf.get_y()
    pdf.image(img_tren_tka, x=13, y=y_img4, w=182)
    pdf.set_y(y_img4 + 68)

    if total_skor_tka > 0:
        ket_tka = (
            "Keterangan Nilai TKA: Grafik di atas menampilkan perkembangan nilai mata pelajaran wajib TKA "
            "(Bahasa Indonesia, Bahasa Inggris, Matematika) serta dua mata pelajaran pilihan sesuai peminatan siswa."
        )
    else:
        ket_tka = (
            "Keterangan Nilai TKA: Seluruh komponen nilai TKA pada filter aktif masih bernilai 0 (belum diinput atau "
            "seri TO yang dipilih hanya mengujikan komponen sub-tes UTBK)."
        )
    pdf.set_font("Helvetica", "I", 8.6)
    pdf.set_text_color(71, 85, 105)
    pdf.multi_cell(186, 4.6, pdf_text(ket_tka))

    # =========================================================================
    # HALAMAN 4: TABEL REKAPITULASI CAPAIAN SKOR SISWA
    # =========================================================================
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 7, pdf_text(f"6. Lampiran Tabel Rekapitulasi Capaian Skor Siswa ({sel_to_fokus})"), ln=True)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(0, 5, pdf_text("Diurutkan berdasarkan Rata-rata Skor UTBK tertinggi ke terendah."), ln=True)
    pdf.ln(2)

    df_lampiran = df_capai.sort_values(by="total_utbk", ascending=False).reset_index(drop=True)
    # Total lebar kolom = 186mm
    col_w_lamp = [10, 48, 24, 12, 12, 12, 12, 13, 13, 12, 18]
    headers_lamp = ["No.", "Nama Siswa", "Seri TO", "PU", "PK", "PPU", "PBM", "L.Ind", "L.Ing", "PM", "Rata2"]

    def cetak_header_lampiran():
        pdf.set_fill_color(228, 240, 253)
        pdf.set_text_color(3, 105, 161)
        pdf.set_font("Helvetica", "B", 7.8)
        for h_txt, cw in zip(headers_lamp, col_w_lamp):
            align_h = "R" if h_txt not in ("No.", "Nama Siswa", "Seri TO") else "L"
            pdf.cell(cw, 6.5, pdf_text(h_txt), fill=True, align=align_h)
        pdf.ln()

    cetak_header_lampiran()

    for idx, r in df_lampiran.iterrows():
        if pdf.get_y() > 272:
            pdf.add_page()
            cetak_header_lampiran()

        fill_row = idx % 2 == 1
        pdf.set_fill_color(244, 248, 254)
        pdf.set_font("Helvetica", "", 7.8)
        pdf.set_text_color(30, 41, 59)

        pdf.cell(col_w_lamp[0], 5.8, str(idx + 1), fill=fill_row)
        pdf.cell(col_w_lamp[1], 5.8, pdf_text(r["nama"][:26]), fill=fill_row)
        pdf.cell(col_w_lamp[2], 5.8, pdf_text(r["nama_to"][:13]), fill=fill_row)
        pdf.cell(col_w_lamp[3], 5.8, f"{r['utbk_pu']:g}", fill=fill_row, align="R")
        pdf.cell(col_w_lamp[4], 5.8, f"{r['utbk_pk']:g}", fill=fill_row, align="R")
        pdf.cell(col_w_lamp[5], 5.8, f"{r['utbk_ppu']:g}", fill=fill_row, align="R")
        pdf.cell(col_w_lamp[6], 5.8, f"{r['utbk_pbm']:g}", fill=fill_row, align="R")
        pdf.cell(col_w_lamp[7], 5.8, f"{r['utbk_lit_indo']:g}", fill=fill_row, align="R")
        pdf.cell(col_w_lamp[8], 5.8, f"{r['utbk_lit_ing']:g}", fill=fill_row, align="R")
        pdf.cell(col_w_lamp[9], 5.8, f"{r['utbk_pm']:g}", fill=fill_row, align="R")

        pdf.set_font("Helvetica", "B", 7.8)
        pdf.set_text_color(2, 132, 199)
        pdf.cell(col_w_lamp[10], 5.8, f"{r['total_utbk']:.2f}", fill=fill_row, align="R")
        pdf.ln()

    return bytes(pdf.output())

# ==========================================
# FUNGSI HELPER IMPORT EXCEL / CSV / GOOGLE SHEETS
# ==========================================
def buat_template_df() -> pd.DataFrame:
    """Membuat contoh DataFrame template siap unduh untuk Excel / CSV."""
    return pd.DataFrame([
        {
            "nis": "SISWA-21",
            "nama": "Contoh Nama Siswa",
            "kategori": "Eksternal",
            "nama_to": "TO 4",
            "tanggal": str(date.today()),
            "tka_b_indo": 0,
            "tka_b_inggris": 0,
            "tka_math": 0,
            "tka_mapel1_nama": "-",
            "tka_mapel1_nilai": 0,
            "tka_mapel2_nama": "-",
            "tka_mapel2_nilai": 0,
            "utbk_pu": 560,
            "utbk_pk": 540,
            "utbk_ppu": 580,
            "utbk_pbm": 550,
            "utbk_lit_indo": 590,
            "utbk_lit_ing": 570,
            "utbk_pm": 530,
            "total_utbk": 0
        }
    ])

def konversi_url_google_sheets(url: str) -> str | None:
    """Mengubah tautan Google Sheets menjadi URL unduhan CSV langsung."""
    match_id = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", url.strip())
    if not match_id:
        return None
    sheet_id = match_id.group(1)
    match_gid = re.search(r"[#&?]gid=(\d+)", url.strip())
    gid = match_gid.group(1) if match_gid else "0"
    return f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"

def proses_dataframe_import(df_mentah: pd.DataFrame) -> tuple[pd.DataFrame | None, str | None]:
    """Menormalisasi header kolom, tipe data, dan menghitung rata-rata UTBK otomatis."""
    if df_mentah is None or df_mentah.empty:
        return None, "File atau sheet yang dimuat kosong."

    df_clean = df_mentah.copy()
    new_cols = []
    for c in df_clean.columns:
        key = re.sub(r"\s+", " ", str(c).strip().lower().replace(".", ""))
        new_cols.append(ALIAS_KOLOM_IMPORT.get(key, key))
    df_clean.columns = new_cols
    df_clean = df_clean.loc[:, ~df_clean.columns.duplicated()]

    kolom_wajib = ["nis", "nama", "nama_to"]
    kurang = [k for k in kolom_wajib if k not in df_clean.columns]
    if kurang:
        return None, f"Kolom wajib berikut tidak ditemukan: {', '.join(kurang)}. Gunakan template agar struktur sesuai."

    defaults = {
        "kategori": "Eksternal",
        "tanggal": str(date.today()),
        "tka_b_indo": 0.0,
        "tka_b_inggris": 0.0,
        "tka_math": 0.0,
        "tka_mapel1_nama": "-",
        "tka_mapel1_nilai": 0.0,
        "tka_mapel2_nama": "-",
        "tka_mapel2_nilai": 0.0,
        "utbk_pu": 0.0,
        "utbk_pk": 0.0,
        "utbk_ppu": 0.0,
        "utbk_pbm": 0.0,
        "utbk_lit_indo": 0.0,
        "utbk_lit_ing": 0.0,
        "utbk_pm": 0.0,
        "total_utbk": 0.0
    }
    for col, val in defaults.items():
        if col not in df_clean.columns:
            df_clean[col] = val

    df_clean = df_clean[KOLOM_IMPORT_STANDAR].copy()

    for col in ["nis", "nama", "nama_to"]:
        df_clean[col] = df_clean[col].fillna("").astype(str).str.strip()
    df_clean = df_clean[(df_clean["nis"] != "") & (df_clean["nama"] != "") & (df_clean["nama_to"] != "")]

    if df_clean.empty:
        return None, "Tidak ada baris valid yang memiliki NIS, Nama Siswa, dan Seri TO."

    df_clean["kategori"] = (
        df_clean["kategori"]
        .fillna("Eksternal")
        .astype(str)
        .str.strip()
        .apply(lambda x: "Internal" if x.lower() == "internal" else "Eksternal")
    )

    tgl_parsed = pd.to_datetime(df_clean["tanggal"], errors="coerce")
    df_clean["tanggal"] = tgl_parsed.fillna(pd.Timestamp(date.today())).dt.strftime("%Y-%m-%d")

    for col in ["tka_mapel1_nama", "tka_mapel2_nama"]:
        df_clean[col] = (
            df_clean[col]
            .fillna("-")
            .astype(str)
            .str.strip()
            .replace({"": "-", "nan": "-", "None": "-"})
        )

    kolom_angka = [
        "tka_b_indo", "tka_b_inggris", "tka_math",
        "tka_mapel1_nilai", "tka_mapel2_nilai",
        "utbk_pu", "utbk_pk", "utbk_ppu", "utbk_pbm",
        "utbk_lit_indo", "utbk_lit_ing", "utbk_pm", "total_utbk"
    ]
    for col in kolom_angka:
        s_num = df_clean[col].astype(str).str.replace(",", ".", regex=False)
        df_clean[col] = pd.to_numeric(s_num, errors="coerce").fillna(0.0)

    sub_utbk = ["utbk_pu", "utbk_pk", "utbk_ppu", "utbk_pbm", "utbk_lit_indo", "utbk_lit_ing", "utbk_pm"]
    mask_auto = df_clean["total_utbk"] <= 0
    df_clean.loc[mask_auto, "total_utbk"] = (df_clean.loc[mask_auto, sub_utbk].sum(axis=1) / 7.0).round(2)

    return df_clean.reset_index(drop=True), None

def simpan_batch_nilai_to(df_siap: pd.DataFrame, mode_simpan: str) -> tuple[int, int]:
    """Menyimpan banyak baris nilai TO sekaligus ke SQLite."""
    jml_insert = 0
    jml_update = 0

    with get_connection() as conn:
        cursor = conn.cursor()
        for _, r in df_siap.iterrows():
            if mode_simpan == "Perbarui jika NIS + Seri TO sudah ada (Upsert)":
                cursor.execute(
                    "SELECT id FROM nilai_to WHERE LOWER(nis)=? AND LOWER(nama_to)=?",
                    (r["nis"].lower(), r["nama_to"].lower())
                )
                existing = cursor.fetchone()
                if existing:
                    cursor.execute('''
                        UPDATE nilai_to SET
                            nama=?, kategori=?, tanggal=?,
                            tka_b_indo=?, tka_b_inggris=?, tka_math=?,
                            tka_mapel1_nama=?, tka_mapel1_nilai=?,
                            tka_mapel2_nama=?, tka_mapel2_nilai=?,
                            utbk_pu=?, utbk_pk=?, utbk_ppu=?, utbk_pbm=?,
                            utbk_lit_indo=?, utbk_lit_ing=?, utbk_pm=?, total_utbk=?
                        WHERE id=?
                    ''', (
                        r["nama"], r["kategori"], r["tanggal"],
                        float(r["tka_b_indo"]), float(r["tka_b_inggris"]), float(r["tka_math"]),
                        r["tka_mapel1_nama"], float(r["tka_mapel1_nilai"]),
                        r["tka_mapel2_nama"], float(r["tka_mapel2_nilai"]),
                        float(r["utbk_pu"]), float(r["utbk_pk"]), float(r["utbk_ppu"]), float(r["utbk_pbm"]),
                        float(r["utbk_lit_indo"]), float(r["utbk_lit_ing"]), float(r["utbk_pm"]), float(r["total_utbk"]),
                        existing[0]
                    ))
                    jml_update += 1
                    continue

            cursor.execute('''
                INSERT INTO nilai_to (
                    nis, nama, kategori, nama_to, tanggal,
                    tka_b_indo, tka_b_inggris, tka_math,
                    tka_mapel1_nama, tka_mapel1_nilai, tka_mapel2_nama, tka_mapel2_nilai,
                    utbk_pu, utbk_pk, utbk_ppu, utbk_pbm, utbk_lit_indo, utbk_lit_ing, utbk_pm, total_utbk
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                r["nis"], r["nama"], r["kategori"], r["nama_to"], r["tanggal"],
                float(r["tka_b_indo"]), float(r["tka_b_inggris"]), float(r["tka_math"]),
                r["tka_mapel1_nama"], float(r["tka_mapel1_nilai"]),
                r["tka_mapel2_nama"], float(r["tka_mapel2_nilai"]),
                float(r["utbk_pu"]), float(r["utbk_pk"]), float(r["utbk_ppu"]), float(r["utbk_pbm"]),
                float(r["utbk_lit_indo"]), float(r["utbk_lit_ing"]), float(r["utbk_pm"]), float(r["total_utbk"])
            ))
            jml_insert += 1

        conn.commit()
    return jml_insert, jml_update

# ==========================================
# HELPER VISUALISASI PLOTLY & TABEL
# ==========================================
def terapkan_gaya_plotly(fig, height: int = 340, is_pie: bool = False):
    """Menyelaraskan tampilan grafik Plotly dengan kartu putih & latar biru tipis."""
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color="#1E293B", size=12),
        title_font=dict(size=15, color="#0F172A"),
        height=height,
        legend=dict(
            bgcolor="rgba(246, 250, 255, 0.9)",
            bordercolor="#D6E7FA",
            borderwidth=1,
            font=dict(size=11, color="#334155")
        ),
        hoverlabel=dict(
            bgcolor="#FFFFFF",
            bordercolor="#0284C7",
            font=dict(family="Inter, sans-serif", size=12, color="#0F172A")
        )
    )
    if is_pie:
        fig.update_traces(marker=dict(line=dict(color="#FFFFFF", width=2)))
    else:
        fig.update_xaxes(
            showgrid=False,
            linecolor="#CBD5E1",
            tickfont=dict(color="#475569")
        )
        fig.update_yaxes(
            gridcolor="#E2EDF9",
            zerolinecolor="#CBD5E1",
            tickfont=dict(color="#475569")
        )
    return fig

def kategorikan_skor(nilai: float) -> str:
    if nilai >= 800:
        return "≥ 800"
    elif nilai >= 750:
        return "750 - 799"
    elif nilai >= 700:
        return "700 - 749"
    elif nilai >= 650:
        return "650 - 699"
    elif nilai >= 600:
        return "600 - 649"
    elif nilai >= 550:
        return "550 - 599"
    elif nilai >= 500:
        return "500 - 549"
    elif nilai >= 450:
        return "450 - 499"
    elif nilai >= 400:
        return "400 - 449"
    else:
        return "< 400"

def susun_data_pie_dengan_siswa(df_sumber: pd.DataFrame, col_db: str) -> pd.DataFrame:
    """Menyusun jumlah data per kategori skala 50 beserta daftar nama siswa untuk tooltip."""
    temp = df_sumber[['nama', 'nama_to', col_db]].copy()
    temp['Kategori Skor'] = temp[col_db].apply(kategorikan_skor)

    rows = []
    for kat in URUTAN_KATEGORI:
        sub = temp[temp['Kategori Skor'] == kat].sort_values(by=col_db, ascending=False)
        jml = len(sub)
        if jml > 0:
            daftar_item = [
                f"• {r['nama']} ({r['nama_to']}: {round(r[col_db], 2):g})"
                for _, r in sub.head(10).iterrows()
            ]
            if jml > 10:
                daftar_item.append(f"• ...dan {jml - 10} lainnya")
            daftar_str = "<br>" + "<br>".join(daftar_item)
        else:
            daftar_str = "-"

        rows.append({
            'Kategori Skor': kat,
            'Jumlah': jml,
            'Daftar Siswa': daftar_str
        })
    return pd.DataFrame(rows)

def buat_tabel_sorotan(df_sumber: pd.DataFrame, col_db: str) -> pd.DataFrame:
    """Mengambil 5 catatan capaian skor tertinggi pada kolom tertentu secara netral."""
    sorotan_df = (
        df_sumber[['nama', 'nama_to', col_db]]
        .sort_values(by=col_db, ascending=False)
        .head(5)
        .reset_index(drop=True)
    )
    sorotan_df.insert(0, 'No.', [str(i) for i in range(1, len(sorotan_df) + 1)])
    sorotan_df.columns = ['No.', 'Nama Siswa', 'Seri TO', 'Skor']
    sorotan_df['Skor'] = sorotan_df['Skor'].apply(lambda x: f"{round(x, 2):g}")
    return sorotan_df

def buat_tabel_rekap_subtes(df_sumber: pd.DataFrame, col_db: str) -> pd.DataFrame:
    """Menyusun daftar capaian skor siswa dari nilai tertinggi ke bawah secara netral."""
    rekap_df = (
        df_sumber[['nama', 'nama_to', col_db]]
        .sort_values(by=col_db, ascending=False)
        .reset_index(drop=True)
    )
    rekap_df.insert(0, 'No.', [str(i) for i in range(1, len(rekap_df) + 1)])
    rekap_df.columns = ['No.', 'Nama Siswa', 'Seri TO', 'Skor']
    rekap_df['Skor'] = rekap_df['Skor'].apply(lambda x: f"{round(x, 2):g}")
    return rekap_df

def render_tabel_tanpa_garis(
    df_tabel: pd.DataFrame,
    height: int | None = None,
    right_cols: list[str] | None = None,
    accent_cols: list[str] | None = None,
    muted_cols: list[str] | None = None
):
    """Merender seluruh jenis tabel secara bersih tanpa garis tepi maupun garis sel."""
    right_set = set(right_cols or [])
    accent_set = set(accent_cols or [])
    muted_set = set(muted_cols or [])

    for col in df_tabel.columns:
        if pd.api.types.is_numeric_dtype(df_tabel[col]):
            right_set.add(col)

    headers_html = []
    for col in df_tabel.columns:
        th_cls = " class='align-right'" if col in right_set else ""
        headers_html.append(f"<th{th_cls}>{html.escape(str(col))}</th>")

    rows_html = []
    for _, row in df_tabel.iterrows():
        cells_html = []
        for col in df_tabel.columns:
            val = row[col]
            if pd.isna(val):
                val_str = "-"
            elif isinstance(val, float):
                val_str = f"{round(val, 2):g}"
            else:
                val_str = str(val)

            classes = []
            if col in right_set:
                classes.append("align-right")
            if col in accent_set:
                classes.append("cell-accent")
            elif col in muted_set:
                classes.append("cell-muted")
            elif col not in right_set:
                classes.append("cell-primary")

            cls_attr = f" class='{' '.join(classes)}'" if classes else ""
            cells_html.append(f"<td{cls_attr}>{html.escape(val_str)}</td>")
        rows_html.append(f"<tr>{''.join(cells_html)}</tr>")

    style_attr = f" style='max-height: {height}px;'" if height else ""
    table_html = (
        f"<div class='clean-table-scroll'{style_attr}>"
        f"<table class='clean-borderless'>"
        f"<thead><tr>{''.join(headers_html)}</tr></thead>"
        f"<tbody>{''.join(rows_html)}</tbody>"
        f"</table>"
        f"</div>"
    )
    st.markdown(table_html, unsafe_allow_html=True)

# DATA AWAL (60 RECORD)
INITIAL_DATA_TO = [
    ('SISWA-01', 'Adnan Kautsar Elmuhariah', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 466.0, 444.0, 535.0, 530.0, 595.0, 491.0, 386.0, 492.43),
    ('SISWA-01', 'Adnan Kautsar Elmuhariah', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 559.0, 485.0, 516.0, 511.0, 583.5, 591.0, 422.0, 523.93),
    ('SISWA-01', 'Adnan Kautsar Elmuhariah', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 560.0, 474.0, 437.0, 576.0, 581.5, 573.0, 288.0, 498.5),
    ('SISWA-02', 'Ahmad Bayu Febriatno', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 354.0, 326.0, 557.0, 502.0, 531.0, 390.0, 289.0, 421.29),
    ('SISWA-02', 'Ahmad Bayu Febriatno', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 494.0, 448.0, 528.0, 454.0, 553.5, 475.0, 479.0, 490.21),
    ('SISWA-02', 'Ahmad Bayu Febriatno', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 559.0, 407.0, 418.0, 488.0, 491.5, 436.0, 438.0, 462.5),
    ('SISWA-03', 'Arwanpriyanto Pamungkas', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 477.0, 391.0, 480.0, 520.0, 491.0, 525.0, 331.0, 459.29),
    ('SISWA-03', 'Arwanpriyanto Pamungkas', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 552.0, 467.0, 436.0, 637.0, 612.0, 553.0, 485.0, 534.57),
    ('SISWA-03', 'Arwanpriyanto Pamungkas', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 506.0, 453.0, 576.0, 643.0, 574.0, 557.0, 386.0, 527.86),
    ('SISWA-04', 'Fatih Nashiruddin', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 583.0, 442.0, 594.0, 483.0, 581.0, 556.0, 529.0, 538.29),
    ('SISWA-04', 'Fatih Nashiruddin', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 584.0, 485.0, 593.0, 571.0, 592.0, 556.0, 564.0, 563.57),
    ('SISWA-04', 'Fatih Nashiruddin', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 557.0, 508.0, 604.0, 509.0, 556.5, 429.0, 534.0, 528.21),
    ('SISWA-05', 'Fawwaz Izzuddin Az Zaka', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 595.0, 537.0, 569.0, 539.0, 528.5, 483.0, 521.0, 538.93),
    ('SISWA-05', 'Fawwaz Izzuddin Az Zaka', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 558.0, 553.0, 641.0, 468.0, 565.5, 462.0, 580.0, 546.79),
    ('SISWA-05', 'Fawwaz Izzuddin Az Zaka', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 560.0, 639.0, 650.0, 559.0, 591.0, 563.0, 619.0, 597.29),
    ('SISWA-06', 'Febyan Syafti', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 417.0, 472.0, 499.0, 470.0, 414.0, 465.0, 446.0, 454.71),
    ('SISWA-06', 'Febyan Syafti', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 430.0, 448.0, 531.0, 434.0, 497.0, 439.0, 426.0, 457.86),
    ('SISWA-06', 'Febyan Syafti', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 520.0, 462.0, 417.0, 469.0, 524.0, 464.0, 431.0, 469.57),
    ('SISWA-07', 'Husni Fauzan Hadi', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 511.0, 510.0, 422.0, 560.0, 474.5, 498.0, 451.0, 489.5),
    ('SISWA-07', 'Husni Fauzan Hadi', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 469.0, 408.0, 486.0, 475.0, 458.5, 582.0, 459.0, 476.79),
    ('SISWA-07', 'Husni Fauzan Hadi', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 499.0, 480.0, 498.0, 458.0, 553.5, 569.0, 387.0, 492.07),
    ('SISWA-08', 'Imran Albuqori', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 477.0, 489.0, 503.0, 572.0, 575.0, 547.0, 557.0, 531.43),
    ('SISWA-08', 'Imran Albuqori', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 598.0, 450.0, 567.0, 622.0, 593.0, 573.0, 560.0, 566.14),
    ('SISWA-08', 'Imran Albuqori', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 571.0, 478.0, 640.0, 665.0, 554.0, 595.0, 370.0, 553.29),
    ('SISWA-09', 'Moch Nabil Fawaz Afnand', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 475.0, 387.0, 475.0, 468.0, 558.0, 438.0, 452.0, 464.71),
    ('SISWA-09', 'Moch Nabil Fawaz Afnand', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 482.0, 411.0, 518.0, 531.0, 563.0, 530.0, 504.0, 505.57),
    ('SISWA-09', 'Moch Nabil Fawaz Afnand', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 511.0, 502.0, 580.0, 529.0, 504.5, 441.0, 410.0, 496.79),
    ('SISWA-10', 'Muhamad Dzakwan', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 470.0, 472.0, 433.0, 612.0, 471.0, 514.0, 449.0, 488.71),
    ('SISWA-10', 'Muhamad Dzakwan', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 522.0, 491.0, 514.0, 486.0, 582.0, 435.0, 492.0, 503.14),
    ('SISWA-10', 'Muhamad Dzakwan', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 519.0, 507.0, 576.0, 582.0, 547.5, 460.0, 486.0, 525.36),
    ('SISWA-11', 'Muhammad Abdul Razzaq', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 456.0, 431.0, 536.0, 563.0, 529.0, 619.0, 431.0, 509.29),
    ('SISWA-11', 'Muhammad Abdul Razzaq', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 469.0, 390.0, 413.0, 572.0, 554.5, 492.0, 448.0, 476.93),
    ('SISWA-11', 'Muhammad Abdul Razzaq', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 557.0, 457.0, 538.0, 508.0, 510.5, 506.0, 413.0, 498.5),
    ('SISWA-12', 'Muhammad Akmal Hisyam', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 591.0, 575.0, 563.0, 578.0, 561.0, 577.0, 464.0, 558.43),
    ('SISWA-12', 'Muhammad Akmal Hisyam', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 547.0, 544.0, 547.0, 598.0, 583.5, 569.0, 594.0, 568.93),
    ('SISWA-12', 'Muhammad Akmal Hisyam', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 509.0, 567.0, 594.0, 640.0, 585.5, 618.0, 507.0, 574.36),
    ('SISWA-13', 'Muhammad Farid', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 468.0, 460.0, 533.0, 630.0, 582.5, 554.0, 435.0, 523.21),
    ('SISWA-13', 'Muhammad Farid', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 569.0, 449.0, 570.0, 499.0, 571.0, 579.0, 412.0, 521.29),
    ('SISWA-13', 'Muhammad Farid', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 574.0, 444.0, 577.0, 575.0, 524.5, 575.0, 563.0, 547.5),
    ('SISWA-14', 'Muhammad Haidar Bagdadi', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 557.0, 485.0, 608.0, 542.0, 549.0, 518.0, 488.0, 535.29),
    ('SISWA-14', 'Muhammad Haidar Bagdadi', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 509.0, 527.0, 519.0, 535.0, 525.5, 507.0, 553.0, 525.07),
    ('SISWA-14', 'Muhammad Haidar Bagdadi', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 564.0, 542.0, 622.0, 500.0, 522.5, 397.0, 509.0, 522.36),
    ('SISWA-15', 'Muhammad Ilham Maulidin', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 573.0, 433.0, 506.0, 525.0, 536.0, 424.0, 403.0, 485.71),
    ('SISWA-15', 'Muhammad Ilham Maulidin', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 523.0, 450.0, 587.0, 567.0, 487.0, 413.0, 493.0, 502.86),
    ('SISWA-15', 'Muhammad Ilham Maulidin', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 499.0, 451.0, 545.0, 531.0, 502.5, 443.0, 410.0, 483.07),
    ('SISWA-16', 'Muhammad Wahyu Pratama', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 481.0, 416.0, 532.0, 530.0, 547.0, 365.0, 501.0, 481.71),
    ('SISWA-16', 'Muhammad Wahyu Pratama', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 495.0, 459.0, 568.0, 553.0, 594.5, 423.0, 452.0, 506.36),
    ('SISWA-16', 'Muhammad Wahyu Pratama', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 580.0, 383.0, 535.0, 482.0, 511.5, 436.0, 400.0, 475.36),
    ('SISWA-17', 'Rasyid Fazri Elfira', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 525.0, 480.0, 434.0, 521.0, 451.5, 595.0, 478.0, 497.79),
    ('SISWA-17', 'Rasyid Fazri Elfira', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 437.0, 453.0, 520.0, 568.0, 523.5, 523.0, 558.0, 511.79),
    ('SISWA-17', 'Rasyid Fazri Elfira', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 507.0, 472.0, 580.0, 564.0, 526.0, 508.0, 370.0, 503.86),
    ('SISWA-18', 'Sholahuddin Al Ayyubi', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 540.0, 544.0, 523.0, 591.0, 493.0, 458.0, 493.0, 520.29),
    ('SISWA-18', 'Sholahuddin Al Ayyubi', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 589.0, 465.0, 607.0, 594.0, 532.0, 514.0, 515.0, 545.14),
    ('SISWA-18', 'Sholahuddin Al Ayyubi', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 571.0, 439.0, 598.0, 553.0, 565.5, 565.0, 463.0, 536.36),
    ('SISWA-19', 'Varid Riadi', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 525.0, 479.0, 476.0, 405.0, 518.5, 466.0, 450.0, 474.21),
    ('SISWA-19', 'Varid Riadi', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 496.0, 394.0, 524.0, 508.0, 601.0, 367.0, 425.0, 473.57),
    ('SISWA-19', 'Varid Riadi', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 501.0, 432.0, 574.0, 458.0, 465.0, 534.0, 446.0, 487.14),
    ('SISWA-20', 'Zainulislamiyah', 'Eksternal', 'TO 1', '2026-09-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 481.0, 444.0, 529.0, 469.0, 535.0, 421.0, 417.0, 470.86),
    ('SISWA-20', 'Zainulislamiyah', 'Eksternal', 'TO 2', '2026-10-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 442.0, 499.0, 487.0, 466.0, 441.5, 520.0, 484.0, 477.07),
    ('SISWA-20', 'Zainulislamiyah', 'Eksternal', 'TO 3 (REGULER)', '2026-11-01', 0.0, 0.0, 0.0, '-', 0.0, '-', 0.0, 438.0, 466.0, 497.0, 474.0, 525.0, 443.0, 461.0, 472.0),
]

# --- HELPER KEAMANAN & DATABASE ---
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

def get_connection():
    return sqlite3.connect("database_to.db", check_same_thread=False)

def init_db():
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                email TEXT PRIMARY KEY,
                password TEXT NOT NULL,
                role TEXT CHECK(role IN ('admin', 'pelihat')) NOT NULL
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS nilai_to (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nis TEXT NOT NULL,
                nama TEXT NOT NULL,
                kategori TEXT CHECK(kategori IN ('Internal', 'Eksternal')) NOT NULL,
                nama_to TEXT NOT NULL,
                tanggal DATE NOT NULL,
                tka_b_indo REAL DEFAULT 0,
                tka_b_inggris REAL DEFAULT 0,
                tka_math REAL DEFAULT 0,
                tka_mapel1_nama TEXT DEFAULT '-',
                tka_mapel1_nilai REAL DEFAULT 0,
                tka_mapel2_nama TEXT DEFAULT '-',
                tka_mapel2_nilai REAL DEFAULT 0,
                utbk_pu REAL DEFAULT 0,
                utbk_pk REAL DEFAULT 0,
                utbk_ppu REAL DEFAULT 0,
                utbk_pbm REAL DEFAULT 0,
                utbk_lit_indo REAL DEFAULT 0,
                utbk_lit_ing REAL DEFAULT 0,
                utbk_pm REAL DEFAULT 0,
                total_utbk REAL DEFAULT 0
            )
        ''')

        cursor.execute("INSERT OR IGNORE INTO users VALUES (?, ?, 'admin')", ('fawwaz.i.azzaka', hash_password('admin123')))
        cursor.execute("INSERT OR IGNORE INTO users VALUES (?, ?, 'pelihat')", ('pelihat@gmail.com', hash_password('user123')))

        cursor.execute("SELECT COUNT(*) FROM nilai_to")
        if cursor.fetchone()[0] == 0:
            cursor.executemany('''
                INSERT INTO nilai_to (
                    nis, nama, kategori, nama_to, tanggal,
                    tka_b_indo, tka_b_inggris, tka_math,
                    tka_mapel1_nama, tka_mapel1_nilai, tka_mapel2_nama, tka_mapel2_nilai,
                    utbk_pu, utbk_pk, utbk_ppu, utbk_pbm, utbk_lit_indo, utbk_lit_ing, utbk_pm, total_utbk
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', INITIAL_DATA_TO)

        conn.commit()

init_db()

# --- MANAJEMEN SESI (DEFAULT: MODE PELIHAT TANPA LOGIN) ---
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.role = "pelihat"
    st.session_state.email = "Pelihat (Publik)"

def login(email_input, password_input):
    email_clean = email_input.strip().lower()
    hashed_input = hash_password(password_input)

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT role, password FROM users WHERE LOWER(email)=?", (email_clean,))
        user = cursor.fetchone()

    if user and (user[1] == hashed_input or user[1] == password_input):
        st.session_state.logged_in = True
        st.session_state.role = user[0]
        st.session_state.email = email_clean
        st.rerun()
    else:
        st.sidebar.error("❌ Email atau password salah!")

def logout():
    st.session_state.logged_in = False
    st.session_state.role = "pelihat"
    st.session_state.email = "Pelihat (Publik)"
    st.rerun()

# --- SIDEBAR: STATUS AKSES & LOGIN ADMIN OPSIONAL ---
st.sidebar.markdown("## 🎓 Portal Evaluasi TO")
if st.session_state.logged_in:
    st.sidebar.success(f"👤 **{st.session_state.email}** (`{st.session_state.role.upper()}`)")
    if st.sidebar.button("Logout 🚪", use_container_width=True):
        logout()
else:
    st.sidebar.info("👁️ Mode: **Pelihat (Publik)**")
    with st.sidebar.expander("🔐 Login Admin"):
        with st.form("sidebar_login_form"):
            email_input = st.text_input("Email / ID Admin", placeholder="fawwaz.i.azzaka")
            pass_input = st.text_input("Password", type="password")
            btn_login = st.form_submit_button("Masuk", use_container_width=True)
            if btn_login:
                if not email_input or not pass_input:
                    st.warning("Isi Email dan Password.")
                else:
                    login(email_input, pass_input)

st.sidebar.divider()

if st.session_state.logged_in and st.session_state.role == "admin":
    menu_options = [
        "📊 Dashboard & Grafik Nilai",
        "➕ Tambah Data TO (Admin)",
        "✏️ Edit / Hapus Data TO (Admin)",
        "👥 Kelola Akun User (Admin)"
    ]
else:
    menu_options = ["📊 Dashboard & Grafik Nilai"]

menu = st.sidebar.radio("Navigasi Utama", menu_options)

# ==========================================
# 1. DASHBOARD & GRAFIK PERKEMBANGAN (READ)
# ==========================================
if menu == "📊 Dashboard & Grafik Nilai":
    st.markdown("""
        <div class="dashboard-header">
            <h1 class="dashboard-title">📈 Dashboard Rekap & Analisis Nilai Try Out</h1>
            <p class="dashboard-subtitle">Visualisasi distribusi capaian skor skala 50, tren perkembangan UTBK & TKA, serta unduh laporan PDF lengkap.</p>
        </div>
    """, unsafe_allow_html=True)

    with get_connection() as conn:
        df = pd.read_sql_query("SELECT * FROM nilai_to ORDER BY tanggal ASC, id ASC", conn)

    if df.empty:
        st.warning("Belum ada data nilai TO yang tersimpan.")
    else:
        with st.container(border=True):
            f_col1, f_col2, f_col3 = st.columns(3)
            with f_col1:
                kategori_opt = ["Semua"] + sorted(df['kategori'].unique().tolist())
                sel_kategori = st.selectbox("Filter Kategori TO", kategori_opt)
            with f_col2:
                siswa_opt = ["Semua Siswa"] + sorted(df['nama'].unique().tolist())
                sel_siswa = st.selectbox("Filter Nama Siswa", siswa_opt)
            with f_col3:
                nis_opt = ["Semua NIS"] + sorted(df['nis'].unique().tolist())
                sel_nis = st.selectbox("Filter NIS", nis_opt)

        filtered_df = df.copy()
        if sel_kategori != "Semua":
            filtered_df = filtered_df[filtered_df['kategori'] == sel_kategori]
        if sel_siswa != "Semua Siswa":
            filtered_df = filtered_df[filtered_df['nama'] == sel_siswa]
        if sel_nis != "Semua NIS":
            filtered_df = filtered_df[filtered_df['nis'] == sel_nis]

        if filtered_df.empty:
            st.info("Tidak ada data yang cocok dengan filter yang dipilih.")
            st.stop()

        urutan_to = filtered_df.sort_values(['tanggal', 'id'])['nama_to'].drop_duplicates().tolist()
        show_labels = sel_siswa != "Semua Siswa"

        utbk_sub_cols = ['utbk_pu', 'utbk_pk', 'utbk_ppu', 'utbk_pbm', 'utbk_lit_indo', 'utbk_lit_ing', 'utbk_pm']
        utbk_labels = {
            'utbk_pu': 'Penalaran Umum (PU)',
            'utbk_pk': 'Penget. Kuantitatif (PK)',
            'utbk_ppu': 'PPU',
            'utbk_pbm': 'PBM',
            'utbk_lit_indo': 'Literasi B. Indo',
            'utbk_lit_ing': 'Literasi B. Ing',
            'utbk_pm': 'Penalaran Math (PM)'
        }

        # --- PANEL EXPORT LAPORAN PDF ---
        st.write("")
        with st.container(border=True):
            pdf_c1, pdf_c2, pdf_c3 = st.columns([2.2, 1.3, 1.5])
            with pdf_c1:
                st.markdown("##### 📄 Export Laporan Evaluasi (PDF)")
                st.caption("Berisi ringkasan statistik, diagram distribusi skala 50, grafik 7 sub-tes, tren UTBK & TKA, keterangan analisis, serta tabel rekapitulasi.")
            with pdf_c2:
                sel_to_pdf = st.selectbox(
                    "Cakupan Seri TO pada Diagram PDF",
                    ["Semua TO"] + urutan_to,
                    key="pdf_to_scope"
                )
            with pdf_c3:
                st.write("")
                if st.button("🖨️ Susun Laporan PDF", use_container_width=True):
                    with st.spinner("Menyusun diagram dan keterangan laporan PDF..."):
                        pdf_bytes = generate_laporan_pdf(
                            filtered_df=filtered_df,
                            sel_kategori=sel_kategori,
                            sel_siswa=sel_siswa,
                            sel_nis=sel_nis,
                            sel_to_fokus=sel_to_pdf,
                            utbk_labels=utbk_labels
                        )
                        slug_nama = re.sub(r"[^a-zA-Z0-9]+", "_", sel_siswa.lower()).strip("_")
                        st.session_state["ready_pdf_bytes"] = pdf_bytes
                        st.session_state["ready_pdf_name"] = f"laporan_nilai_to_{slug_nama}_{date.today()}.pdf"

                if "ready_pdf_bytes" in st.session_state:
                    st.download_button(
                        label="⬇️ Unduh File PDF (.pdf)",
                        data=st.session_state["ready_pdf_bytes"],
                        file_name=st.session_state["ready_pdf_name"],
                        mime="application/pdf",
                        type="primary",
                        use_container_width=True
                    )

        st.write("")
        tab_diagram, tab_utbk, tab_tka, tab_data = st.tabs([
            "🎯 Diagram",
            "📊 Grafik Perkembangan UTBK",
            "📉 Grafik Perkembangan TKA",
            "📋 Tabel Data Lengkap"
        ])

        # --- TAB 1: DIAGRAM ---
        with tab_diagram:
            st.write("")
            opsi_subtes_pie = {
                "Total / Rata-rata UTBK": "total_utbk",
                **{v: k for k, v in utbk_labels.items()},
                "TKA - B. Indonesia": "tka_b_indo",
                "TKA - B. Inggris": "tka_b_inggris",
                "TKA - Matematika": "tka_math"
            }

            pc1, pc2 = st.columns(2)
            with pc1:
                sel_to_pie = st.selectbox("Filter Seri TO", ["Semua TO"] + urutan_to, key="pie_to_filter")
            with pc2:
                mode_tampilan_pie = st.selectbox(
                    "Pilih Sub-tes / Mode Tampilan",
                    ["Semua Sub-tes UTBK (Grid 7 Sub-tes)"] + list(opsi_subtes_pie.keys()),
                    key="pie_subtest_filter"
                )

            df_capai = filtered_df.copy()
            if sel_to_pie != "Semua TO":
                df_capai = df_capai[df_capai['nama_to'] == sel_to_pie]

            if df_capai.empty:
                st.info("Tidak ada data pada seri TO yang dipilih.")
            else:
                if mode_tampilan_pie == "Semua Sub-tes UTBK (Grid 7 Sub-tes)":
                    with st.container(border=True):
                        st.markdown(
                            f"""
                            <div style="
                                background: linear-gradient(90deg, #E0F2FE 0%, #ECFDF5 60%, #F8FAFC 100%);
                                border-left: 4px solid #0284C7;
                                padding: 12px 18px;
                                border-radius: 10px;
                                margin-bottom: 14px;
                            ">
                                <span style="font-size: 1.15rem; font-weight: 700; color: #0F172A;">🌟 Sorotan Utama: Distribusi Rata-rata Skor UTBK</span><br>
                                <span style="font-size: 0.86rem; color: #475569;">
                                    Seri Aktif: <b style="color:#0F172A;">{sel_to_pie}</b> &bull; Sampel: <b style="color:#0F172A;">{len(df_capai)} record</b> &bull; Interval Skala 50
                                </span>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )

                        mean_utbk = df_capai['total_utbk'].mean()
                        max_utbk = df_capai['total_utbk'].max()
                        median_utbk = df_capai['total_utbk'].median()
                        best_row = df_capai.loc[df_capai['total_utbk'].idxmax()]

                        counts_avg = susun_data_pie_dengan_siswa(df_capai, 'total_utbk')
                        active_avg = counts_avg[counts_avg['Jumlah'] > 0]

                        col_hero_chart, col_hero_side = st.columns([1.35, 1])

                        with col_hero_chart:
                            fig_hero_avg = px.pie(
                                active_avg,
                                names='Kategori Skor',
                                values='Jumlah',
                                hole=0.52,
                                color='Kategori Skor',
                                color_discrete_map=WARNA_KATEGORI,
                                category_orders={'Kategori Skor': URUTAN_KATEGORI},
                                custom_data=['Daftar Siswa'],
                                title=f"Proporsi Capaian Rata-rata UTBK ({sel_to_pie})"
                            )
                            fig_hero_avg.update_traces(
                                textposition='inside',
                                textinfo='percent+value',
                                pull=[0.035 if i == 0 else 0 for i in range(len(active_avg))],
                                hovertemplate=(
                                    "<b>Rentang Rata-rata:</b> %{label}<br>"
                                    "<b>Jumlah:</b> %{value} data (%{percent})<br>"
                                    "<b>Siswa:</b>%{customdata[0]}<extra></extra>"
                                )
                            )
                            fig_hero_avg.update_layout(
                                margin=dict(t=48, b=16, l=12, r=12),
                                annotations=[
                                    dict(
                                        text=f"<span style='font-size:13px; color:#64748B;'>Rata-rata</span><br><b style='font-size:24px; color:#0F172A;'>{mean_utbk:.2f}</b>",
                                        x=0.5,
                                        y=0.5,
                                        showarrow=False
                                    )
                                ]
                            )
                            fig_hero_avg = terapkan_gaya_plotly(fig_hero_avg, height=450, is_pie=True)
                            st.plotly_chart(fig_hero_avg, use_container_width=True)

                        with col_hero_side:
                            st.markdown("##### 📌 Statistik Utama")
                            k1, k2, k3 = st.columns(3)
                            with k1:
                                st.markdown(f"""
                                    <div class="kpi-card">
                                        <div class="kpi-label">Rata-rata</div>
                                        <div class="kpi-value" style="color:#0284C7;">{mean_utbk:.2f}</div>
                                        <div class="kpi-sub" style="color:#64748B;">Skor Mean</div>
                                    </div>
                                """, unsafe_allow_html=True)
                            with k2:
                                st.markdown(f"""
                                    <div class="kpi-card">
                                        <div class="kpi-label">Tertinggi</div>
                                        <div class="kpi-value" style="color:#059669;">{max_utbk:.2f}</div>
                                        <div class="kpi-sub">✨ {best_row['nama'].split()[0]}</div>
                                    </div>
                                """, unsafe_allow_html=True)
                            with k3:
                                st.markdown(f"""
                                    <div class="kpi-card">
                                        <div class="kpi-label">Median</div>
                                        <div class="kpi-value" style="color:#6366F1;">{median_utbk:.2f}</div>
                                        <div class="kpi-sub" style="color:#64748B;">Nilai Tengah</div>
                                    </div>
                                """, unsafe_allow_html=True)

                            st.write("")
                            st.markdown("##### ✨ Sorotan Capaian Rata-rata UTBK")
                            sorotan_avg_df = buat_tabel_sorotan(df_capai, 'total_utbk')
                            render_tabel_tanpa_garis(
                                sorotan_avg_df,
                                height=225,
                                right_cols=['Skor'],
                                accent_cols=['Skor'],
                                muted_cols=['No.', 'Seri TO']
                            )

                    st.divider()
                    st.markdown(f"#### 🧩 Rincian Diagram 7 Sub-tes UTBK (Skala 50) — `{sel_to_pie}`")

                    subtest_items = list(utbk_labels.items())
                    for i in range(0, len(subtest_items), 3):
                        cols = st.columns(3)
                        for j in range(3):
                            if i + j < len(subtest_items):
                                col_db, label_sub = subtest_items[i + j]
                                counts_df = susun_data_pie_dengan_siswa(df_capai, col_db)
                                active_counts = counts_df[counts_df['Jumlah'] > 0]
                                mean_sub = df_capai[col_db].mean()

                                with cols[j]:
                                    with st.container(border=True):
                                        st.markdown("<span class='subtest-badge'>Sub-tes UTBK</span>", unsafe_allow_html=True)
                                        fig_pie = px.pie(
                                            active_counts,
                                            names='Kategori Skor',
                                            values='Jumlah',
                                            hole=0.45,
                                            color='Kategori Skor',
                                            color_discrete_map=WARNA_KATEGORI,
                                            category_orders={'Kategori Skor': URUTAN_KATEGORI},
                                            custom_data=['Daftar Siswa'],
                                            title=label_sub
                                        )
                                        fig_pie.update_traces(
                                            textposition='inside',
                                            textinfo='percent+value',
                                            hovertemplate=(
                                                "<b>Rentang:</b> %{label}<br>"
                                                "<b>Jumlah:</b> %{value} data (%{percent})<br>"
                                                "<b>Siswa:</b>%{customdata[0]}<extra></extra>"
                                            )
                                        )
                                        fig_pie.update_layout(
                                            margin=dict(t=42, b=10, l=8, r=8),
                                            annotations=[
                                                dict(
                                                    text=f"<span style='font-size:10px; color:#64748B;'>Mean</span><br><b style='font-size:15px; color:#0F172A;'>{mean_sub:.1f}</b>",
                                                    x=0.5,
                                                    y=0.5,
                                                    showarrow=False
                                                )
                                            ]
                                        )
                                        fig_pie = terapkan_gaya_plotly(fig_pie, height=315, is_pie=True)
                                        st.plotly_chart(fig_pie, use_container_width=True)

                                        st.markdown(f"**✨ Sorotan Capaian {label_sub}**")
                                        sorotan_df = buat_tabel_sorotan(df_capai, col_db)
                                        render_tabel_tanpa_garis(
                                            sorotan_df,
                                            height=220,
                                            right_cols=['Skor'],
                                            accent_cols=['Skor'],
                                            muted_cols=['No.', 'Seri TO']
                                        )

                    st.divider()
                    with st.container(border=True):
                        st.markdown("##### 📊 Tabel Ringkasan Ketercapaian Skala 50 (Rata-rata & Sub-tes)")
                        rekap_rows = []
                        ringkasan_items = [("total_utbk", "⭐ Rata-rata / Total UTBK")] + list(utbk_labels.items())
                        for col_db, label_sub in ringkasan_items:
                            s_kat = df_capai[col_db].apply(kategorikan_skor)
                            vc = s_kat.value_counts()
                            row_dict = {"Kategori / Sub-tes": label_sub}
                            for kat in URUTAN_KATEGORI:
                                jml = int(vc.get(kat, 0))
                                pct = (jml / len(df_capai) * 100) if len(df_capai) > 0 else 0
                                row_dict[kat] = f"{jml} ({pct:.1f}%)"
                            rekap_rows.append(row_dict)
                        render_tabel_tanpa_garis(
                            pd.DataFrame(rekap_rows),
                            right_cols=URUTAN_KATEGORI
                        )

                    st.divider()
                    st.subheader("📋 Daftar Capaian Skor Siswa (Rata-rata & per Sub-tes)")

                    st.markdown("**🌟 Rekap Utama: Rata-rata / Total Skor UTBK**")
                    df_rekap_avg = buat_tabel_rekap_subtes(df_capai, 'total_utbk')
                    render_tabel_tanpa_garis(
                        df_rekap_avg,
                        height=340,
                        right_cols=['Skor'],
                        accent_cols=['Skor'],
                        muted_cols=['No.', 'Seri TO']
                    )

                    st.write("")
                    st.markdown("##### 📝 Rekapitulasi per Sub-tes UTBK")
                    for i in range(0, len(subtest_items), 3):
                        cols_rekap = st.columns(3)
                        for j in range(3):
                            if i + j < len(subtest_items):
                                col_db, label_sub = subtest_items[i + j]
                                with cols_rekap[j]:
                                    st.markdown(f"**📝 Rekap {label_sub}**")
                                    df_rekap_sub = buat_tabel_rekap_subtes(df_capai, col_db)
                                    render_tabel_tanpa_garis(
                                        df_rekap_sub,
                                        height=360,
                                        right_cols=['Skor'],
                                        accent_cols=['Skor'],
                                        muted_cols=['No.', 'Seri TO']
                                    )
                        st.write("")

                else:
                    col_db = opsi_subtes_pie[mode_tampilan_pie]
                    counts_df = susun_data_pie_dengan_siswa(df_capai, col_db)
                    total_n = counts_df['Jumlah'].sum()
                    counts_df['Persentase (%)'] = (counts_df['Jumlah'] / total_n * 100).round(2) if total_n > 0 else 0.0
                    mean_single = df_capai[col_db].mean()

                    with st.container(border=True):
                        col_p1, col_p2 = st.columns([3, 2])
                        with col_p1:
                            fig_pie_single = px.pie(
                                counts_df[counts_df['Jumlah'] > 0],
                                names='Kategori Skor',
                                values='Jumlah',
                                hole=0.48,
                                color='Kategori Skor',
                                color_discrete_map=WARNA_KATEGORI,
                                category_orders={'Kategori Skor': URUTAN_KATEGORI},
                                custom_data=['Daftar Siswa'],
                                title=f"Distribusi Skala 50: {mode_tampilan_pie} ({sel_to_pie})"
                            )
                            fig_pie_single.update_traces(
                                textposition='inside',
                                textinfo='percent+label',
                                hovertemplate=(
                                    "<b>Rentang:</b> %{label}<br>"
                                    "<b>Jumlah:</b> %{value} data (%{percent})<br>"
                                    "<b>Siswa:</b>%{customdata[0]}<extra></extra>"
                                )
                            )
                            fig_pie_single.update_layout(
                                annotations=[
                                    dict(
                                        text=f"<span style='font-size:12px; color:#64748B;'>Rata-rata</span><br><b style='font-size:20px; color:#0F172A;'>{mean_single:.2f}</b>",
                                        x=0.5,
                                        y=0.5,
                                        showarrow=False
                                    )
                                ]
                            )
                            fig_pie_single = terapkan_gaya_plotly(fig_pie_single, height=460, is_pie=True)
                            st.plotly_chart(fig_pie_single, use_container_width=True)

                        with col_p2:
                            st.markdown(f"##### Rincian Skala 50 ({mode_tampilan_pie})")
                            render_tabel_tanpa_garis(
                                counts_df[['Kategori Skor', 'Jumlah', 'Persentase (%)']],
                                right_cols=['Jumlah', 'Persentase (%)'],
                                accent_cols=['Jumlah']
                            )

                            st.write("")
                            st.markdown(f"##### ✨ Sorotan Capaian {mode_tampilan_pie}")
                            sorotan_df = buat_tabel_sorotan(df_capai, col_db)
                            render_tabel_tanpa_garis(
                                sorotan_df,
                                right_cols=['Skor'],
                                accent_cols=['Skor'],
                                muted_cols=['No.', 'Seri TO']
                            )

                    st.divider()
                    st.subheader(f"📋 Daftar Capaian Skor Siswa — {mode_tampilan_pie}")
                    df_rekap_single = buat_tabel_rekap_subtes(df_capai, col_db)
                    render_tabel_tanpa_garis(
                        df_rekap_single,
                        height=420,
                        right_cols=['Skor'],
                        accent_cols=['Skor'],
                        muted_cols=['No.', 'Seri TO']
                    )

        # --- TAB 2: GRAFIK UTBK ---
        with tab_utbk:
            st.write("")
            with st.container(border=True):
                st.subheader("📈 Tren Rata-Rata / Total Skor UTBK")
                fig_total = px.line(
                    filtered_df,
                    x='nama_to',
                    y='total_utbk',
                    color='nama' if sel_siswa == "Semua Siswa" else None,
                    color_discrete_sequence=PALET_GARIS_HARMONIS,
                    text='total_utbk' if show_labels else None,
                    markers=True,
                    hover_data=['tanggal', 'nama', 'nis'],
                    category_orders={'nama_to': urutan_to}
                )
                if show_labels:
                    fig_total.update_traces(textposition="top center")
                fig_total.update_layout(xaxis_title="Pelaksanaan TO", yaxis_title="Total Skor UTBK")
                fig_total = terapkan_gaya_plotly(fig_total, height=420, is_pie=False)
                st.plotly_chart(fig_total, use_container_width=True)

            st.write("")
            with st.container(border=True):
                st.subheader("🧩 Breakdown Perkembangan per Sub-tes UTBK")
                df_utbk_melted = filtered_df.melt(
                    id_vars=['tanggal', 'nama_to', 'nama', 'nis'],
                    value_vars=utbk_sub_cols,
                    var_name='Subtest UTBK',
                    value_name='Skor'
                )
                df_utbk_melted['Subtest UTBK'] = df_utbk_melted['Subtest UTBK'].map(utbk_labels)

                fig_utbk_sub = px.line(
                    df_utbk_melted,
                    x='nama_to',
                    y='Skor',
                    color='Subtest UTBK',
                    color_discrete_sequence=PALET_GARIS_HARMONIS,
                    line_group='nama',
                    text='Skor' if show_labels else None,
                    markers=True,
                    hover_data=['tanggal', 'nama'],
                    category_orders={'nama_to': urutan_to}
                )
                if show_labels:
                    fig_utbk_sub.update_traces(textposition="top center")
                fig_utbk_sub.update_layout(xaxis_title="Pelaksanaan TO", yaxis_title="Skor Sub-tes", hovermode="x unified")
                fig_utbk_sub = terapkan_gaya_plotly(fig_utbk_sub, height=430, is_pie=False)
                st.plotly_chart(fig_utbk_sub, use_container_width=True)

        # --- TAB 3: GRAFIK TKA ---
        with tab_tka:
            st.write("")
            with st.container(border=True):
                st.subheader(f"📉 Tren Nilai TKA — {sel_siswa if show_labels else 'Seluruh Siswa'}")

                tka_records = []
                for _, row in filtered_df.iterrows():
                    tka_records.append({'nama_to': row['nama_to'], 'nama': row['nama'], 'tanggal': row['tanggal'], 'Mata Pelajaran': 'B. Indonesia', 'Nilai': row['tka_b_indo']})
                    tka_records.append({'nama_to': row['nama_to'], 'nama': row['nama'], 'tanggal': row['tanggal'], 'Mata Pelajaran': 'B. Inggris', 'Nilai': row['tka_b_inggris']})
                    tka_records.append({'nama_to': row['nama_to'], 'nama': row['nama'], 'tanggal': row['tanggal'], 'Mata Pelajaran': 'Matematika', 'Nilai': row['tka_math']})

                    m1_label = f"Pilihan 1 ({row['tka_mapel1_nama']})" if row['tka_mapel1_nama'] not in ('', '-') else "Mapel Pilihan 1"
                    tka_records.append({'nama_to': row['nama_to'], 'nama': row['nama'], 'tanggal': row['tanggal'], 'Mata Pelajaran': m1_label, 'Nilai': row['tka_mapel1_nilai']})

                    m2_label = f"Pilihan 2 ({row['tka_mapel2_nama']})" if row['tka_mapel2_nama'] not in ('', '-') else "Mapel Pilihan 2"
                    tka_records.append({'nama_to': row['nama_to'], 'nama': row['nama'], 'tanggal': row['tanggal'], 'Mata Pelajaran': m2_label, 'Nilai': row['tka_mapel2_nilai']})

                df_tka_melted = pd.DataFrame(tka_records)

                fig_tka = px.line(
                    df_tka_melted,
                    x='nama_to',
                    y='Nilai',
                    color='Mata Pelajaran',
                    color_discrete_sequence=PALET_GARIS_HARMONIS,
                    line_group='nama',
                    text='Nilai' if show_labels else None,
                    markers=True,
                    hover_data=['tanggal', 'nama'],
                    category_orders={'nama_to': urutan_to}
                )
                if show_labels:
                    fig_tka.update_traces(textposition="top center")
                fig_tka.update_layout(xaxis_title="Pelaksanaan TO", yaxis_title="Skor TKA", hovermode="x unified")
                fig_tka = terapkan_gaya_plotly(fig_tka, height=440, is_pie=False)
                st.plotly_chart(fig_tka, use_container_width=True)

        # --- TAB 4: TABEL DATA LENGKAP ---
        with tab_data:
            st.write("")
            with st.container(border=True):
                st.subheader("📋 Data Mentah Rekapitulasi TO")
                render_tabel_tanpa_garis(
                    filtered_df,
                    height=500,
                    accent_cols=['total_utbk'],
                    muted_cols=['id', 'nis', 'tanggal']
                )

                st.write("")
                csv = filtered_df.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="📥 Download Rekap Data (CSV)",
                    data=csv,
                    file_name=f"rekap_nilai_to_{date.today()}.csv",
                    mime='text/csv'
                )

# ==========================================
# 2. TAMBAH DATA (SATUAN & IMPORT SPREADSHEET - ADMIN ONLY)
# ==========================================
elif menu == "➕ Tambah Data TO (Admin)":
    st.title("➕ Input Nilai Try Out (Admin)")

    tab_import, tab_manual = st.tabs([
        "📥 Import Excel / CSV / Google Sheets",
        "✍️ Input Manual (Satuan)"
    ])

    with tab_import:
        st.write("")
        with st.container(border=True):
            st.subheader("1️⃣ Unduh Template Spreadsheet")
            st.caption("Gunakan template berikut agar nama kolom otomatis dikenali sistem. Kolom `total_utbk` boleh diisi `0` untuk dihitung otomatis dari rata-rata 7 sub-tes UTBK.")

            df_tmpl = buat_template_df()
            dl_col1, dl_col2, _ = st.columns([1, 1, 2])

            with dl_col1:
                try:
                    buffer_xlsx = io.BytesIO()
                    with pd.ExcelWriter(buffer_xlsx, engine="openpyxl") as writer:
                        df_tmpl.to_excel(writer, index=False, sheet_name="Template_Nilai_TO")
                    st.download_button(
                        label="📗 Download Template Excel (.xlsx)",
                        data=buffer_xlsx.getvalue(),
                        file_name="template_input_nilai_to.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
                except ImportError:
                    st.warning("Instal `openpyxl` (`pip install openpyxl`) untuk unduh `.xlsx`.")

            with dl_col2:
                st.download_button(
                    label="📄 Download Template CSV (.csv)",
                    data=df_tmpl.to_csv(index=False).encode("utf-8"),
                    file_name="template_input_nilai_to.csv",
                    mime="text/csv",
                    use_container_width=True
                )

        st.write("")
        with st.container(border=True):
            st.subheader("2️⃣ Pilih Sumber Data Spreadsheet")
            sumber_import = st.radio(
                "Sumber File",
                ["📂 Upload File Excel (.xlsx / .xls) atau CSV", "🔗 Tautan Google Sheets (Publik / View Link)"],
                horizontal=True
            )

            df_mentah_import = None

            if sumber_import == "📂 Upload File Excel (.xlsx / .xls) atau CSV":
                uploaded_file = st.file_uploader(
                    "Pilih file nilai siswa",
                    type=["xlsx", "xls", "csv"],
                    help="Mendukung format Microsoft Excel (.xlsx, .xls) maupun CSV (.csv)."
                )
                if uploaded_file is not None:
                    try:
                        nama_file = uploaded_file.name.lower()
                        if nama_file.endswith(".csv"):
                            df_mentah_import = pd.read_csv(uploaded_file)
                        else:
                            excel_file = pd.ExcelFile(uploaded_file)
                            sheet_terpilih = excel_file.sheet_names[0]
                            if len(excel_file.sheet_names) > 1:
                                sheet_terpilih = st.selectbox("Pilih Nama Sheet Excel", excel_file.sheet_names)
                            df_mentah_import = pd.read_excel(excel_file, sheet_name=sheet_terpilih)
                    except ImportError:
                        st.error("Library `openpyxl` belum terpasang. Jalankan `pip install openpyxl` di terminal.")
                    except Exception as e:
                        st.error(f"Gagal membaca file: {e}")

            else:
                gsheet_url = st.text_input(
                    "Tempel Tautan Google Sheets",
                    placeholder="https://docs.google.com/spreadsheets/d/1ABCdEfGhIjKlMnOpQrStUvWxYz/edit#gid=0"
                )
                st.caption("Pastikan pengaturan berbagi Google Sheets diatur ke **Siapa saja yang memiliki link dapat melihat (Viewer)**.")
                if gsheet_url.strip():
                    export_csv_url = konversi_url_google_sheets(gsheet_url)
                    if not export_csv_url:
                        st.error("Format tautan Google Sheets tidak valid. Pastikan menyalin URL lengkap dari browser.")
                    else:
                        try:
                            df_mentah_import = pd.read_csv(export_csv_url)
                        except Exception as e:
                            st.error(f"Tidak dapat mengakses Google Sheets. Periksa izin berbagi tautan. Detail: {e}")

            if df_mentah_import is not None:
                df_siap, err_msg = proses_dataframe_import(df_mentah_import)
                if err_msg:
                    st.error(f"❌ {err_msg}")
                else:
                    st.success(f"✅ Berhasil memvalidasi **{len(df_siap)} baris data** siap disimpan.")
                    st.markdown("##### 👀 Pratinjau Data Sebelum Disimpan")
                    render_tabel_tanpa_garis(
                        df_siap,
                        height=340,
                        accent_cols=["total_utbk"],
                        muted_cols=["nis", "tanggal"]
                    )

                    st.write("")
                    mode_simpan = st.radio(
                        "Pengaturan Duplikasi Data",
                        [
                            "Perbarui jika NIS + Seri TO sudah ada (Upsert)",
                            "Tambahkan semua baris sebagai record baru"
                        ],
                        horizontal=True
                    )

                    if st.button("💾 Simpan Semua Data ke Database", type="primary", use_container_width=True):
                        jml_baru, jml_ubah = simpan_batch_nilai_to(df_siap, mode_simpan)
                        st.success(
                            f"🎉 Proses selesai! **{jml_baru} data baru** ditambahkan dan **{jml_ubah} data lama** diperbarui."
                        )

    with tab_manual:
        st.write("")
        with st.container(border=True):
            with st.form("form_tambah_nilai"):
                st.subheader("📌 Informasi Siswa & TO")
                c1, c2, c3, c4 = st.columns(4)
                with c1:
                    nis = st.text_input("NIS Siswa", placeholder="Contoh: SISWA-21")
                with c2:
                    nama = st.text_input("Nama Siswa", placeholder="Contoh: Budi Santoso")
                with c3:
                    kategori = st.selectbox("Kategori TO", ["Internal", "Eksternal"])
                with c4:
                    nama_to = st.text_input("Nama/Seri TO", placeholder="Contoh: TO 4")

                tanggal = st.date_input("Tanggal Pelaksanaan", value=date.today())

                st.divider()
                st.subheader("📚 Nilai TKA (Tes Kemampuan Akademik)")

                st.markdown("##### 1. Mata Pelajaran Wajib TKA")
                tw1, tw2, tw3 = st.columns(3)
                with tw1:
                    tka_b_indo = st.number_input("B. Indonesia", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                with tw2:
                    tka_b_inggris = st.number_input("B. Inggris", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                with tw3:
                    tka_math = st.number_input("Matematika", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)

                st.markdown("##### 2. Mata Pelajaran Pilihan TKA SMA")
                tp1, tp2 = st.columns(2)
                with tp1:
                    mapel1_nama = st.selectbox("Mapel Pilihan 1", DAFTAR_MAPEL_PILIHAN, index=0)
                    mapel1_nilai = st.number_input("Nilai Mapel Pilihan 1", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                with tp2:
                    mapel2_nama = st.selectbox("Mapel Pilihan 2", DAFTAR_MAPEL_PILIHAN, index=0)
                    mapel2_nilai = st.number_input("Nilai Mapel Pilihan 2", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)

                st.divider()
                st.subheader("🎯 Nilai Sub-tes UTBK")
                ut1, ut2, ut3, ut4 = st.columns(4)
                with ut1:
                    utbk_pu = st.number_input("Penalaran Umum (PU)", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                    utbk_lit_indo = st.number_input("Literasi B. Indonesia", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                with ut2:
                    utbk_pk = st.number_input("Pengetahuan Kuantitatif (PK)", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                    utbk_lit_ing = st.number_input("Literasi B. Inggris", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                with ut3:
                    utbk_ppu = st.number_input("PPU", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                    utbk_pm = st.number_input("Penalaran Matematika (PM)", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                with ut4:
                    utbk_pbm = st.number_input("PBM", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                    manual_total_utbk = st.number_input(
                        "Total / Rata-rata UTBK (Isi 0 untuk hitung otomatis)",
                        min_value=0.0, max_value=1000.0, value=0.0, step=0.01
                    )

                submitted = st.form_submit_button("Simpan Data Nilai", use_container_width=True)
                if submitted:
                    if not nis.strip() or not nama.strip() or not nama_to.strip():
                        st.error("Mohon lengkapi NIS, Nama Siswa, dan Nama TO!")
                    else:
                        if manual_total_utbk == 0.0:
                            final_total_utbk = round((utbk_pu + utbk_pk + utbk_ppu + utbk_pbm + utbk_lit_indo + utbk_lit_ing + utbk_pm) / 7.0, 2)
                        else:
                            final_total_utbk = manual_total_utbk

                        with get_connection() as conn:
                            cursor = conn.cursor()
                            cursor.execute('''
                                INSERT INTO nilai_to (
                                    nis, nama, kategori, nama_to, tanggal,
                                    tka_b_indo, tka_b_inggris, tka_math,
                                    tka_mapel1_nama, tka_mapel1_nilai, tka_mapel2_nama, tka_mapel2_nilai,
                                    utbk_pu, utbk_pk, utbk_ppu, utbk_pbm, utbk_lit_indo, utbk_lit_ing, utbk_pm, total_utbk
                                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            ''', (
                                nis.strip(), nama.strip(), kategori, nama_to.strip(), str(tanggal),
                                tka_b_indo, tka_b_inggris, tka_math,
                                mapel1_nama, mapel1_nilai, mapel2_nama, mapel2_nilai,
                                utbk_pu, utbk_pk, utbk_ppu, utbk_pbm, utbk_lit_indo, utbk_lit_ing, utbk_pm, final_total_utbk
                            ))
                            conn.commit()
                        st.success(f"✅ Data nilai TO '{nama_to}' untuk {nama} berhasil disimpan! (Skor UTBK: {final_total_utbk})")

# ==========================================
# 3. EDIT & HAPUS DATA TO (UPDATE/DELETE - ADMIN ONLY)
# ==========================================
elif menu == "✏️ Edit / Hapus Data TO (Admin)":
    st.title("✏️ Kelola & Hapus Record Data Nilai")

    with get_connection() as conn:
        df_edit = pd.read_sql_query("SELECT * FROM nilai_to ORDER BY id DESC", conn)

    if df_edit.empty:
        st.info("Belum ada data nilai untuk dikelola.")
    else:
        with st.container(border=True):
            render_tabel_tanpa_garis(
                df_edit,
                height=420,
                accent_cols=['id', 'total_utbk'],
                muted_cols=['nis', 'tanggal']
            )
        st.divider()

        col_act1, col_act2 = st.columns([1, 2])

        with col_act1:
            with st.container(border=True):
                st.subheader("🗑️ Hapus Data TO")
                id_hapus = st.number_input("Masukkan ID Data yang akan dihapus", min_value=1, step=1)
                if st.button("Hapus Record Data", type="primary"):
                    with get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.execute("SELECT id FROM nilai_to WHERE id=?", (id_hapus,))
                        if cursor.fetchone():
                            cursor.execute("DELETE FROM nilai_to WHERE id=?", (id_hapus,))
                            conn.commit()
                            st.success(f"Data dengan ID {id_hapus} berhasil dihapus!")
                            st.rerun()
                        else:
                            st.error(f"Data ID {id_hapus} tidak ditemukan.")

        with col_act2:
            with st.container(border=True):
                st.subheader("✏️ Edit Data TO")
                id_edit = st.number_input("Masukkan ID Data yang akan diedit", min_value=1, step=1)

                with get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT * FROM nilai_to WHERE id=?", (id_edit,))
                    row = cursor.fetchone()

                if row:
                    st.success(f"Editing ID: {id_edit} - Nama: {row[2]} ({row[4]})")
                    with st.form("form_update"):
                        ec1, ec2 = st.columns(2)
                        with ec1:
                            u_nis = st.text_input("NIS", value=row[1])
                            u_nama = st.text_input("Nama", value=row[2])
                        with ec2:
                            u_kategori = st.selectbox("Kategori", ["Internal", "Eksternal"], index=0 if row[3] == "Internal" else 1)
                            u_nama_to = st.text_input("Nama TO", value=row[4])

                        st.markdown("**Nilai TKA Wajib & Pilihan**")
                        et1, et2, et3 = st.columns(3)
                        with et1:
                            u_tka_indo = st.number_input("TKA B. Indo", value=float(row[6]), step=1.0)
                        with et2:
                            u_tka_ing = st.number_input("TKA B. Inggris", value=float(row[7]), step=1.0)
                        with et3:
                            u_tka_math = st.number_input("TKA Matematika", value=float(row[8]), step=1.0)

                        m1_idx = DAFTAR_MAPEL_PILIHAN.index(row[9]) if row[9] in DAFTAR_MAPEL_PILIHAN else 0
                        m2_idx = DAFTAR_MAPEL_PILIHAN.index(row[11]) if row[11] in DAFTAR_MAPEL_PILIHAN else 0

                        ep1, ep2 = st.columns(2)
                        with ep1:
                            u_mapel1_nama = st.selectbox("Mapel Pilihan 1", DAFTAR_MAPEL_PILIHAN, index=m1_idx)
                            u_mapel1_nilai = st.number_input("Nilai Mapel Pilihan 1", value=float(row[10]), step=1.0)
                        with ep2:
                            u_mapel2_nama = st.selectbox("Mapel Pilihan 2", DAFTAR_MAPEL_PILIHAN, index=m2_idx)
                            u_mapel2_nilai = st.number_input("Nilai Mapel Pilihan 2", value=float(row[12]), step=1.0)

                        st.markdown("**Nilai Sub-tes UTBK**")
                        eu1, eu2, eu3, eu4 = st.columns(4)
                        with eu1:
                            u_pu = st.number_input("PU", value=float(row[13]), step=1.0)
                            u_lit_indo = st.number_input("Lit. B. Indo", value=float(row[17]), step=1.0)
                        with eu2:
                            u_pk = st.number_input("PK", value=float(row[14]), step=1.0)
                            u_lit_ing = st.number_input("Lit. B. Ing", value=float(row[18]), step=1.0)
                        with eu3:
                            u_ppu = st.number_input("PPU", value=float(row[15]), step=1.0)
                            u_pm = st.number_input("PM", value=float(row[19]), step=1.0)
                        with eu4:
                            u_pbm = st.number_input("PBM", value=float(row[16]), step=1.0)
                            u_total_utbk = st.number_input("Total UTBK (0 = auto)", value=float(row[20]), step=0.01)

                        btn_update = st.form_submit_button("Update Data", use_container_width=True)
                        if btn_update:
                            final_u_total = round((u_pu + u_pk + u_ppu + u_pbm + u_lit_indo + u_lit_ing + u_pm) / 7.0, 2) if u_total_utbk == 0.0 else u_total_utbk
                            with get_connection() as conn:
                                cursor = conn.cursor()
                                cursor.execute('''
                                    UPDATE nilai_to SET
                                        nis=?, nama=?, kategori=?, nama_to=?,
                                        tka_b_indo=?, tka_b_inggris=?, tka_math=?,
                                        tka_mapel1_nama=?, tka_mapel1_nilai=?,
                                        tka_mapel2_nama=?, tka_mapel2_nilai=?,
                                        utbk_pu=?, utbk_pk=?, utbk_ppu=?, utbk_pbm=?,
                                        utbk_lit_indo=?, utbk_lit_ing=?, utbk_pm=?, total_utbk=?
                                    WHERE id=?
                                ''', (
                                    u_nis, u_nama, u_kategori, u_nama_to,
                                    u_tka_indo, u_tka_ing, u_tka_math,
                                    u_mapel1_nama, u_mapel1_nilai,
                                    u_mapel2_nama, u_mapel2_nilai,
                                    u_pu, u_pk, u_ppu, u_pbm,
                                    u_lit_indo, u_lit_ing, u_pm, final_u_total, id_edit
                                ))
                                conn.commit()
                            st.success(f"Data ID {id_edit} berhasil di-update!")
                            st.rerun()

# ==========================================
# 4. KELOLA AKUN USER (ADMIN ONLY)
# ==========================================
elif menu == "👥 Kelola Akun User (Admin)":
    st.title("👥 Kelola Akun Pengguna Sistem")

    col_u1, col_u2 = st.columns([3, 2])

    with col_u1:
        with st.container(border=True):
            st.subheader("📋 Daftar Akun Terdaftar")
            with get_connection() as conn:
                df_users = pd.read_sql_query("SELECT email AS 'Email / ID User', role AS 'Role / Hak Akses' FROM users", conn)
            render_tabel_tanpa_garis(df_users, accent_cols=['Role / Hak Akses'])

            st.divider()
            st.subheader("🗑️ Hapus Akun User")
            user_to_delete = st.selectbox("Pilih Email Akun yang Akan Dihapus", df_users['Email / ID User'].tolist())
            if st.button("Hapus Akun Ini", type="primary"):
                if user_to_delete == st.session_state.email:
                    st.error("Anda tidak bisa menghapus akun Anda sendiri yang sedang digunakan!")
                else:
                    with get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.execute("DELETE FROM users WHERE email=?", (user_to_delete,))
                        conn.commit()
                    st.success(f"Akun `{user_to_delete}` berhasil dihapus!")
                    st.rerun()

    with col_u2:
        with st.container(border=True):
            st.subheader("➕ Tambah Akun Baru")
            with st.form("form_tambah_user"):
                new_email = st.text_input("Email / ID Akun Baru", placeholder="contoh: siswa1@gmail.com")
                new_pass = st.text_input("Password Baru", type="password")
                new_role = st.selectbox("Role / Hak Akses", ["pelihat", "admin"])

                submit_user = st.form_submit_button("Tambah Akun", use_container_width=True)
                if submit_user:
                    if not new_email.strip() or not new_pass:
                        st.error("Mohon isi Email dan Password akun baru!")
                    else:
                        try:
                            with get_connection() as conn:
                                cursor = conn.cursor()
                                cursor.execute(
                                    "INSERT INTO users VALUES (?, ?, ?)",
                                    (new_email.strip().lower(), hash_password(new_pass), new_role)
                                )
                                conn.commit()
                            st.success(f"✅ Akun `{new_email}` dengan role `{new_role.upper()}` berhasil dibuat!")
                            st.rerun()
                        except sqlite3.IntegrityError:
                            st.error("Email tersebut sudah terdaftar!")
