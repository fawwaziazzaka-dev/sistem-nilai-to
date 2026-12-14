import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fpdf import FPDF
import openpyxl
import urllib.request
import hashlib
import html
import io
import re
from datetime import date

# --- KONFIGURASI HALAMAN STREAMLIT ---
st.set_page_config(
    page_title="Sistem Informasi Nilai TO & UTBK",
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
    "utbk_pu", "utbk_pk", "utbk_ppu", "utbk_pbm",
    "utbk_lit_indo", "utbk_lit_ing", "utbk_pm", "total_utbk"
]

SUB_UTBK_COLS = [
    "utbk_pu", "utbk_pk", "utbk_ppu", "utbk_pbm",
    "utbk_lit_indo", "utbk_lit_ing", "utbk_pm"
]

ALIAS_KOLOM_IMPORT = {
    "id": "id",
    "id data": "id",
    "no id": "id",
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
    "rata2 utbk": "total_utbk",
    "skor utbk": "total_utbk"
}

# ==========================================
# FUNGSI GENERATOR LAPORAN PDF EVALUASI UTBK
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
    """Merender diagram donut utama distribusi rata-rata UTBK skala 50 ke buffer PNG."""
    s_kat = df_sumber["total_utbk"].apply(kategorikan_skor)
    vc = s_kat.value_counts()

    labels = [k for k in URUTAN_KATEGORI if vc.get(k, 0) > 0]
    sizes = [int(vc[k]) for k in labels]
    colors = [WARNA_KATEGORI[k] for k in labels]
    total = sum(sizes)
    mean_val = df_sumber["total_utbk"].mean()

    fig, ax = plt.subplots(figsize=(7.6, 3.35), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")

    wedges, _ = ax.pie(
        sizes,
        colors=colors,
        startangle=90,
        counterclock=False,
        wedgeprops=dict(width=0.43, edgecolor="white", linewidth=2)
    )
    ax.text(0, 0.09, "Rata-rata", ha="center", va="center", fontsize=8.8, color="#64748B", fontweight="bold")
    ax.text(0, -0.14, f"{mean_val:.2f}", ha="center", va="center", fontsize=13.5, color="#0F172A", fontweight="bold")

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
        fontsize=8.2,
        title_fontsize=8.8
    )
    ax.set_title(
        f"Proporsi Capaian Rata-rata Skor UTBK ({label_to})",
        fontsize=10.8, fontweight="bold", color="#0F172A", pad=8
    )
    ax.axis("equal")
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=180)
    plt.close(fig)
    buf.seek(0)
    return buf

def buat_chart_donut_subtes_tunggal_pdf(df_sumber: pd.DataFrame, col_db: str) -> io.BytesIO:
    """Merender diagram donut individual untuk 1 sub-tes UTBK lengkap dengan legenda jumlah & persen."""
    s_kat = df_sumber[col_db].apply(kategorikan_skor)
    vc = s_kat.value_counts()

    labels = [k for k in URUTAN_KATEGORI if vc.get(k, 0) > 0]
    sizes = [int(vc[k]) for k in labels]
    colors = [WARNA_KATEGORI[k] for k in labels]
    total = sum(sizes)
    mean_sub = df_sumber[col_db].mean()

    fig, ax = plt.subplots(figsize=(4.4, 2.2), dpi=190)
    fig.patch.set_facecolor("#FFFFFF")

    wedges, _ = ax.pie(
        sizes,
        colors=colors,
        startangle=90,
        counterclock=False,
        wedgeprops=dict(width=0.45, edgecolor="white", linewidth=1.5)
    )
    ax.text(0, 0.11, "Mean", ha="center", va="center", fontsize=7.5, color="#64748B", fontweight="bold")
    ax.text(0, -0.15, f"{mean_sub:.1f}", ha="center", va="center", fontsize=11, color="#0F172A", fontweight="bold")

    legend_labels = [
        f"{k.replace('≥', '>=')}: {v} ({(v / total * 100):.0f}%)"
        for k, v in zip(labels, sizes)
    ]
    ax.legend(
        wedges,
        legend_labels,
        loc="center left",
        bbox_to_anchor=(0.96, 0.5),
        frameon=True,
        facecolor="#F8FAFC",
        edgecolor="#E2E8F0",
        fontsize=6.8
    )
    ax.axis("equal")
    plt.tight_layout(pad=0.25)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=190)
    plt.close(fig)
    buf.seek(0)
    return buf

def buat_chart_tren_utbk_pdf(filtered_df: pd.DataFrame, urutan_to: list, utbk_labels: dict, is_single_student: bool) -> io.BytesIO:
    """Merender 2 grafik garis UTBK: (1) Tren Rata-rata UTBK dan (2) Tren 7 Sub-tes UTBK."""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.4, 5.2), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")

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

    plt.tight_layout(h_pad=1.5)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=180)
    plt.close(fig)
    buf.seek(0)
    return buf

class LaporanUTBKPDF(FPDF):
    def header(self):
        if self.page_no() > 1:
            self.set_font("Helvetica", "B", 8.5)
            self.set_text_color(100, 116, 139)
            self.cell(0, 5.5, pdf_text("Laporan Evaluasi & Analisis Nilai UTBK (Diagram, Sub-tes & Tabel Rekapitulasi)"), align="L")
            self.ln(4)
            self.set_draw_color(203, 223, 245)
            self.line(12, self.get_y(), 198, self.get_y())
            self.ln(3.5)

    def footer(self):
        self.set_y(-12)
        self.set_draw_color(203, 223, 245)
        self.line(12, self.get_y(), 198, self.get_y())
        self.set_font("Helvetica", "", 8)
        self.set_text_color(100, 116, 139)
        self.cell(95, 6.5, pdf_text(f"Laporan Evaluasi UTBK | Dicetak {date.today().strftime('%d-%m-%Y')}"), align="L")
        self.cell(91, 6.5, pdf_text(f"Halaman {self.page_no()} dari {{nb}}"), align="R")

def gambar_kartu_subtes_pdf(
    pdf: FPDF,
    x_card: float,
    y_card: float,
    w_card: float,
    h_card: float,
    nomor: int,
    label_sub: str,
    col_db: str,
    df_capai: pd.DataFrame
):
    """Menggambar 1 kartu sub-tes lengkap: Judul + Diagram Donut + Keterangan + Tabel Top 5."""
    pdf.set_fill_color(255, 255, 255)
    pdf.set_draw_color(203, 223, 245)
    pdf.rect(x_card, y_card, w_card, h_card, style="DF")

    pdf.set_fill_color(224, 242, 254)
    pdf.rect(x_card, y_card, w_card, 8.5, style="F")

    mean_sub = df_capai[col_db].mean()
    max_sub = df_capai[col_db].max()
    s_kat = df_capai[col_db].apply(kategorikan_skor)
    dom_kat = s_kat.value_counts().idxmax()

    pdf.set_xy(x_card + 2.5, y_card + 1.5)
    pdf.set_font("Helvetica", "B", 8.8)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(w_card - 26, 5.5, pdf_text(f"{nomor}. {label_sub}"))

    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(2, 132, 199)
    pdf.cell(21, 5.5, pdf_text(f"Mean: {mean_sub:.1f}"), align="R")

    img_sub = buat_chart_donut_subtes_tunggal_pdf(df_capai, col_db)
    pdf.image(img_sub, x=x_card + 2, y=y_card + 10, w=w_card - 4)

    y_ket = y_card + 55.5
    pdf.set_xy(x_card + 2.5, y_ket)
    pdf.set_font("Helvetica", "I", 7.3)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(
        w_card - 5,
        4.5,
        pdf_text(f"Dominan: {dom_kat}  |  Tertinggi: {max_sub:g}  |  Sorotan 5 Tertinggi:")
    )

    y_tbl = y_ket + 5.2
    x_tbl = x_card + 2.0
    cw = [8.0, 44.0, 21.0, 13.0]
    headers = ["No.", "Nama Siswa", "Seri TO", "Skor"]

    pdf.set_xy(x_tbl, y_tbl)
    pdf.set_fill_color(228, 240, 253)
    pdf.set_text_color(3, 105, 161)
    pdf.set_font("Helvetica", "B", 7.2)
    for h_txt, w_col in zip(headers, cw):
        pdf.cell(w_col, 5.5, pdf_text(h_txt), fill=True, align="R" if h_txt == "Skor" else "L")

    top5_sub = (
        df_capai[["nama", "nama_to", col_db]]
        .sort_values(by=col_db, ascending=False)
        .head(5)
        .reset_index(drop=True)
    )

    for idx_r, r in top5_sub.iterrows():
        ry = y_tbl + 5.5 + idx_r * 5.6
        pdf.set_xy(x_tbl, ry)
        fill_r = idx_r % 2 == 1
        pdf.set_fill_color(244, 248, 254)
        pdf.set_font("Helvetica", "", 7.2)
        pdf.set_text_color(30, 41, 59)

        pdf.cell(cw[0], 5.6, str(idx_r + 1), fill=fill_r)
        pdf.cell(cw[1], 5.6, pdf_text(r["nama"][:24]), fill=fill_r)
        pdf.cell(cw[2], 5.6, pdf_text(r["nama_to"][:12]), fill=fill_r)

        pdf.set_font("Helvetica", "B", 7.2)
        pdf.set_text_color(2, 132, 199)
        pdf.cell(cw[3], 5.6, f"{round(r[col_db], 2):g}", fill=fill_r, align="R")

def generate_laporan_utbk_pdf(
    filtered_df: pd.DataFrame,
    sel_kategori: str,
    sel_siswa: str,
    sel_nis: str,
    sel_to_fokus: str,
    utbk_labels: dict
) -> bytes:
    """Menyusun dokumen PDF UTBK berisi seluruh isi tab Diagram, 7 sub-tes, tabel & grafik tren."""
    df_capai = filtered_df.copy()
    if sel_to_fokus != "Semua TO":
        df_capai = df_capai[df_capai["nama_to"] == sel_to_fokus]
    if df_capai.empty:
        df_capai = filtered_df.copy()

    urutan_to = filtered_df.sort_values(["tanggal", "id"])["nama_to"].drop_duplicates().tolist()
    is_single_student = sel_siswa != "Semua Siswa"

    mean_utbk = df_capai["total_utbk"].mean()
    max_utbk = df_capai["total_utbk"].max()
    min_utbk = df_capai["total_utbk"].min()
    median_utbk = df_capai["total_utbk"].median()
    best_row = df_capai.loc[df_capai["total_utbk"].idxmax()]

    sub_means = {label: df_capai[col].mean() for col, label in utbk_labels.items()}
    sub_terkuat = max(sub_means.items(), key=lambda x: x[1])
    sub_terlemah = min(sub_means.items(), key=lambda x: x[1])

    s_kat_utama = df_capai["total_utbk"].apply(kategorikan_skor)
    kat_dominan = s_kat_utama.value_counts().idxmax()
    jml_dominan = int(s_kat_utama.value_counts().max())
    pct_dominan = (jml_dominan / len(df_capai) * 100) if len(df_capai) > 0 else 0

    img_donut_utama = buat_chart_donut_utbk_pdf(df_capai, sel_to_fokus)
    img_tren_utbk = buat_chart_tren_utbk_pdf(filtered_df, urutan_to, utbk_labels, is_single_student)

    pdf = LaporanUTBKPDF(orientation="P", unit="mm", format="A4")
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_margins(12, 12, 12)

    pdf.add_page()
    pdf.set_fill_color(224, 242, 254)
    pdf.set_draw_color(186, 230, 253)
    pdf.rect(12, 12, 186, 23, style="DF")

    pdf.set_xy(16, 14.5)
    pdf.set_font("Helvetica", "B", 14.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 7, pdf_text("LAPORAN EVALUASI & ANALISIS NILAI UTBK"), ln=True)

    pdf.set_x(16)
    pdf.set_font("Helvetica", "", 9.2)
    pdf.set_text_color(51, 65, 85)
    info_filter = (
        f"Kategori: {sel_kategori}  |  Siswa: {sel_siswa}  |  NIS: {sel_nis}  |  "
        f"Cakupan Seri TO: {sel_to_fokus} ({len(df_capai)} record)"
    )
    pdf.cell(0, 5.5, pdf_text(info_filter), ln=True)
    pdf.ln(6.5)

    kpi_items = [
        ("RATA-RATA UTBK", f"{mean_utbk:.2f}", "Skor Mean Sampel", (2, 132, 199)),
        ("SKOR TERTINGGI", f"{max_utbk:.2f}", f"{best_row['nama'][:18]} ({best_row['nama_to']})", (5, 150, 105)),
        ("NILAI TENGAH", f"{median_utbk:.2f}", "Median Sampel", (99, 102, 241)),
        ("SKOR TERENDAH", f"{min_utbk:.2f}", "Batas Bawah Sampel", (217, 119, 6))
    ]
    y_kpi = pdf.get_y()
    box_w = 44.25
    gap = 3.0
    for idx, (lbl, val, sub, rgb) in enumerate(kpi_items):
        bx = 12 + idx * (box_w + gap)
        pdf.set_fill_color(246, 250, 255)
        pdf.set_draw_color(210, 228, 248)
        pdf.rect(bx, y_kpi, box_w, 20.5, style="DF")

        pdf.set_xy(bx + 2.5, y_kpi + 2)
        pdf.set_font("Helvetica", "B", 7)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(box_w - 5, 3.8, pdf_text(lbl), ln=True)

        pdf.set_x(bx + 2.5)
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_text_color(*rgb)
        pdf.cell(box_w - 5, 6.2, pdf_text(val), ln=True)

        pdf.set_x(bx + 2.5)
        pdf.set_font("Helvetica", "", 7)
        pdf.set_text_color(71, 85, 105)
        pdf.cell(box_w - 5, 3.8, pdf_text(sub), ln=True)

    pdf.set_y(y_kpi + 24)

    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 6.5, pdf_text("1. Keterangan Ringkasan Capaian UTBK"), ln=True)

    ket_ringkasan = (
        f"Berdasarkan {len(df_capai)} data evaluasi UTBK pada cakupan '{sel_to_fokus}', rata-rata skor UTBK tercatat sebesar "
        f"{mean_utbk:.2f} dengan nilai tengah (median) {median_utbk:.2f}. Kelompok rentang skor terbanyak berada pada interval "
        f"{kat_dominan} sebanyak {jml_dominan} data ({pct_dominan:.1f}%). "
        f"Secara rata-rata antar bidang uji, sub-tes dengan capaian tertinggi adalah {sub_terkuat[0]} ({sub_terkuat[1]:.2f}), "
        f"sedangkan sub-tes yang memerlukan penguatan lebih lanjut adalah {sub_terlemah[0]} ({sub_terlemah[1]:.2f})."
    )
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(203, 213, 225)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(186, 5.0, pdf_text(ket_ringkasan), border=1, fill=True)
    pdf.ln(3.5)

    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 6.5, pdf_text("2. Sorotan Utama: Diagram Distribusi Rata-rata Skor UTBK (Skala 50)"), ln=True)

    y_img1 = pdf.get_y()
    pdf.image(img_donut_utama, x=14, y=y_img1, w=180)
    pdf.set_y(y_img1 + 79)

    pdf.set_font("Helvetica", "I", 8.5)
    pdf.set_text_color(71, 85, 105)
    pdf.multi_cell(
        186, 4.5,
        pdf_text(
            "Keterangan Diagram: Grafik donat mengelompokkan skor rata-rata UTBK siswa ke dalam interval skala 50. "
            "Angka di bagian tengah menunjukkan nilai rata-rata keseluruhan sampel aktif."
        )
    )
    pdf.ln(2.5)

    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 6, pdf_text("Sorotan Capaian Rata-rata UTBK (5 Tertinggi)"), ln=True)

    top5_df = (
        df_capai[["nama", "nis", "nama_to", "total_utbk"]]
        .sort_values(by="total_utbk", ascending=False)
        .head(5)
        .reset_index(drop=True)
    )
    pdf.set_fill_color(228, 240, 253)
    pdf.set_text_color(3, 105, 161)
    pdf.set_font("Helvetica", "B", 8.5)
    col_w_top = [12, 78, 34, 34, 28]
    headers_top = ["No.", "Nama Siswa", "NIS", "Seri TO", "Skor UTBK"]
    for h_txt, cw in zip(headers_top, col_w_top):
        pdf.cell(cw, 6.5, pdf_text(h_txt), fill=True, align="R" if h_txt == "Skor UTBK" else "L")
    pdf.ln()

    pdf.set_font("Helvetica", "", 8.5)
    for idx, r in top5_df.iterrows():
        fill_row = idx % 2 == 1
        pdf.set_fill_color(244, 248, 254)
        pdf.set_text_color(30, 41, 59)
        pdf.cell(col_w_top[0], 6.0, str(idx + 1), fill=fill_row)
        pdf.cell(col_w_top[1], 6.0, pdf_text(r["nama"]), fill=fill_row)
        pdf.cell(col_w_top[2], 6.0, pdf_text(r["nis"]), fill=fill_row)
        pdf.cell(col_w_top[3], 6.0, pdf_text(r["nama_to"]), fill=fill_row)
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.set_text_color(2, 132, 199)
        pdf.cell(col_w_top[4], 6.0, f"{r['total_utbk']:.2f}", fill=fill_row, align="R")
        pdf.set_font("Helvetica", "", 8.5)
        pdf.ln()

    subtest_items = list(utbk_labels.items())
    w_card = 90.0
    h_card = 96.0
    gap_x = 6.0
    gap_y = 5.0

    pdf.add_page()
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 6.5, pdf_text(f"3. Rincian Diagram & Tabel Sorotan 7 Sub-tes UTBK (Bagian 1/2) - {sel_to_fokus}"), ln=True)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(0, 5, pdf_text("Setiap kartu memuat diagram donat sebaran skor skala 50, nilai rata-rata sub-tes, serta 5 capaian tertinggi."), ln=True)
    pdf.ln(2)

    y_grid_start = pdf.get_y()
    for idx in range(4):
        col_db, label_sub = subtest_items[idx]
        row_i = idx // 2
        col_i = idx % 2
        xc = 12.0 + col_i * (w_card + gap_x)
        yc = y_grid_start + row_i * (h_card + gap_y)
        gambar_kartu_subtes_pdf(pdf, xc, yc, w_card, h_card, idx + 1, label_sub, col_db, df_capai)

    pdf.add_page()
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 6.5, pdf_text(f"3. Rincian Diagram & Tabel Sorotan 7 Sub-tes UTBK (Bagian 2/2) - {sel_to_fokus}"), ln=True)
    pdf.ln(1.5)

    y_grid_start2 = pdf.get_y()
    for idx in range(4, 7):
        local_idx = idx - 4
        col_db, label_sub = subtest_items[idx]
        row_i = local_idx // 2
        col_i = local_idx % 2
        xc = 12.0 + col_i * (w_card + gap_x)
        yc = y_grid_start2 + row_i * (h_card + gap_y)
        gambar_kartu_subtes_pdf(pdf, xc, yc, w_card, h_card, idx + 1, label_sub, col_db, df_capai)

    x_note = 12.0 + 1 * (w_card + gap_x)
    y_note = y_grid_start2 + 1 * (h_card + gap_y)
    pdf.set_fill_color(246, 250, 255)
    pdf.set_draw_color(186, 230, 253)
    pdf.rect(x_note, y_note, w_card, h_card, style="DF")

    pdf.set_xy(x_note + 3.5, y_note + 3.5)
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_text_color(3, 105, 161)
    pdf.cell(w_card - 7, 6, pdf_text("Keterangan Analisis 7 Sub-tes UTBK"), ln=True)

    selisih_sub = sub_terkuat[1] - sub_terlemah[1]
    narasi_sub = (
        f"1. Bidang Terkuat:\n"
        f"{sub_terkuat[0]} dengan rata-rata {sub_terkuat[1]:.2f}.\n\n"
        f"2. Bidang Perlu Penguatan:\n"
        f"{sub_terlemah[0]} dengan rata-rata {sub_terlemah[1]:.2f}.\n\n"
        f"3. Kesenjangan Antar Sub-tes:\n"
        f"Selisih antara sub-tes tertinggi dan terendah mencapai {selisih_sub:.2f} poin.\n\n"
        f"4. Rekomendasi Evaluasi:\n"
        f"Pertahankan konsistensi pada {sub_terkuat[0]} dan prioritaskan latihan soal bertingkat pada {sub_terlemah[0]} untuk mendongkrak skor rata-rata UTBK."
    )
    pdf.set_xy(x_note + 3.5, y_note + 11)
    pdf.set_font("Helvetica", "", 8.2)
    pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(w_card - 7, 4.6, pdf_text(narasi_sub))

    pdf.add_page()
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 6.5, pdf_text(f"4. Tabel Ringkasan Ketercapaian Skala 50 (Rata-rata & 7 Sub-tes) - {sel_to_fokus}"), ln=True)
    pdf.set_font("Helvetica", "", 8.2)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(0, 4.8, pdf_text("Format sel: Jumlah Data (Persentase dari total sampel)."), ln=True)
    pdf.ln(1.5)

    col_w_mat = [41.0] + [14.5] * len(URUTAN_KATEGORI)
    headers_mat = ["Sub-tes / Kategori"] + [k.replace("≥", ">=") for k in URUTAN_KATEGORI]

    pdf.set_fill_color(228, 240, 253)
    pdf.set_text_color(3, 105, 161)
    pdf.set_font("Helvetica", "B", 6.6)
    for idx_h, (h_txt, cw) in enumerate(zip(headers_mat, col_w_mat)):
        pdf.cell(cw, 6.2, pdf_text(h_txt), fill=True, align="L" if idx_h == 0 else "R")
    pdf.ln()

    ringkasan_items = [("total_utbk", "Rata-rata UTBK")] + list(utbk_labels.items())
    for idx_r, (col_db, label_sub) in enumerate(ringkasan_items):
        fill_r = idx_r % 2 == 1
        pdf.set_fill_color(244, 248, 254)
        s_kat = df_capai[col_db].apply(kategorikan_skor)
        vc = s_kat.value_counts()

        pdf.set_font("Helvetica", "B" if idx_r == 0 else "", 6.8)
        pdf.set_text_color(2, 132, 199) if idx_r == 0 else pdf.set_text_color(15, 23, 42)
        pdf.cell(col_w_mat[0], 5.8, pdf_text(label_sub[:24]), fill=fill_r)

        pdf.set_font("Helvetica", "", 6.4)
        pdf.set_text_color(30, 41, 59)
        for kat, cw in zip(URUTAN_KATEGORI, col_w_mat[1:]):
            jml = int(vc.get(kat, 0))
            pct = (jml / len(df_capai) * 100) if len(df_capai) > 0 else 0
            cell_txt = f"{jml} ({pct:.0f}%)" if jml > 0 else "0 (0%)"
            pdf.cell(cw, 5.8, cell_txt, fill=fill_r, align="R")
        pdf.ln()

    pdf.ln(5)

    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 6.5, pdf_text("5. Grafik Tren Perkembangan Skor UTBK Antar Seri TO"), ln=True)

    y_img_tren = pdf.get_y()
    pdf.image(img_tren_utbk, x=13, y=y_img_tren, w=182)
    pdf.set_y(y_img_tren + 114)

    if len(urutan_to) >= 2:
        to_awal, to_akhir = urutan_to[0], urutan_to[-1]
        skor_awal = filtered_df[filtered_df["nama_to"] == to_awal]["total_utbk"].mean()
        skor_akhir = filtered_df[filtered_df["nama_to"] == to_akhir]["total_utbk"].mean()
        delta = skor_akhir - skor_awal
        arah = "kenaikan" if delta > 0 else ("penurunan" if delta < 0 else "stabilitas")
        ket_tren = (
            f"Keterangan Tren UTBK: Dari pelaksanaan {to_awal} (rata-rata {skor_awal:.2f}) hingga {to_akhir} "
            f"(rata-rata {skor_akhir:.2f}), tercatat {arah} rata-rata skor UTBK sebesar {abs(delta):.2f} poin ({delta:+.2f}). "
            f"Grafik panel bawah memperlihatkan pergerakan masing-masing dari 7 sub-tes UTB
