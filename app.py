import streamlit as st
import sqlite3
import pandas as pd
import openpyxl
import plotly.express as px
import plotly.graph_objects as go
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fpdf import FPDF
import hashlib
import html
import io
import math
import re
import secrets
import time
import urllib.request
from datetime import date, datetime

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

    html, body, [class*="css"], .stApp {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        background: linear-gradient(180deg, #F3F9FF 0%, #EBF4FE 100%) !important;
        color: #1E293B !important;
    }

    [data-testid="stHeader"] {
        background-color: rgba(243, 249, 255, 0.85) !important;
        backdrop-filter: blur(6px);
    }

    .block-container {
        padding-top: 1.75rem !important;
        padding-bottom: 3rem !important;
        padding-left: 2.25rem !important;
        padding-right: 2.25rem !important;
        max-width: 1480px;
    }

    [data-testid="stSidebar"] {
        background-color: #E3EFFC !important;
        border-right: 1px solid #C8DDF5;
    }
    [data-testid="stSidebar"] * {
        color: #1E293B;
    }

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

    h1, h2, h3, h4, h5, h6 {
        color: #0F172A !important;
    }
    p, label, .stMarkdown {
        color: #334155;
    }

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

    .empty-state-box {
        background: linear-gradient(135deg, #FFFFFF 0%, #F0F9FF 100%);
        border: 1.5px dashed #7DD3FC;
        border-radius: 18px;
        padding: 2.5rem 2rem;
        text-align: center;
        margin-top: 0.5rem;
    }
    .empty-state-title {
        font-size: 1.3rem;
        font-weight: 700;
        color: #0F172A;
        margin-bottom: 0.45rem;
    }
    .empty-state-desc {
        font-size: 0.92rem;
        color: #475569;
        max-width: 640px;
        margin: 0 auto 1rem auto;
        line-height: 1.55;
    }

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

    [data-baseweb="select"] > div,
    [data-baseweb="input"] > div {
        background-color: #F8FBFF !important;
        border-color: #CBDFF5 !important;
        color: #0F172A !important;
    }

    .kpi-card {
        background: #F6FAFF;
        border: 1px solid #D6E7FA;
        border-radius: 12px;
        padding: 0.85rem 1rem;
        text-align: left;
        height: 100%;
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

    .target-progress-wrap {
        background: #F8FBFF;
        border: 1px solid #D2E4F8;
        border-radius: 12px;
        padding: 0.9rem 1.1rem;
        margin-top: 0.6rem;
        margin-bottom: 0.4rem;
    }
    .target-progress-track {
        width: 100%;
        height: 14px;
        background: #E2E8F0;
        border-radius: 999px;
        overflow: hidden;
        margin: 8px 0 6px 0;
    }
    .target-progress-fill {
        height: 100%;
        border-radius: 999px;
        transition: width 0.4s ease;
    }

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
    .sync-pill-active {
        display: inline-block;
        background: #DCFCE7;
        color: #166534;
        border: 1px solid #86EFAC;
        font-size: 0.78rem;
        font-weight: 700;
        padding: 3px 11px;
        border-radius: 999px;
    }

    .zone-legend-bar {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        align-items: center;
        background: #F8FBFF;
        border: 1px solid #D6E7FA;
        border-radius: 10px;
        padding: 8px 12px;
        margin-bottom: 10px;
    }
    .zone-chip {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        font-size: 0.73rem;
        font-weight: 600;
        color: #1E293B;
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 999px;
        padding: 2px 9px;
        font-variant-numeric: tabular-nums;
    }
    .zone-dot {
        width: 9px;
        height: 9px;
        border-radius: 50%;
        display: inline-block;
    }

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

    hr {
        border-color: #CFE2F7 !important;
        margin-top: 1.5rem !important;
        margin-bottom: 1.5rem !important;
    }
</style>
""", unsafe_allow_html=True)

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

ZONA_SKOR_GRAFIK = [
    ("< 400", 0, 400, WARNA_KATEGORI["< 400"]),
    ("400 - 449", 400, 450, WARNA_KATEGORI["400 - 449"]),
    ("450 - 499", 450, 500, WARNA_KATEGORI["450 - 499"]),
    ("500 - 549", 500, 550, WARNA_KATEGORI["500 - 549"]),
    ("550 - 599", 550, 600, WARNA_KATEGORI["550 - 599"]),
    ("600 - 649", 600, 650, WARNA_KATEGORI["600 - 649"]),
    ("650 - 699", 650, 700, WARNA_KATEGORI["650 - 699"]),
    ("700 - 749", 700, 750, WARNA_KATEGORI["700 - 749"]),
    ("750 - 799", 750, 800, WARNA_KATEGORI["750 - 799"]),
    ("≥ 800", 800, 1000, WARNA_KATEGORI["≥ 800"]),
]

PALET_GARIS_HARMONIS = [
    "#0F172A", "#0369A1", "#B45309", "#6D28D9",
    "#BE185D", "#0F766E", "#C2410C", "#1D4ED8"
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

def normalisasi_kunci(val: str) -> str:
    """Menyeragamkan huruf kecil dan spasi tunggal untuk pencocokan kunci anti-double."""
    return re.sub(r"\s+", " ", str(val or "").strip()).lower()

# ==========================================
# FUNGSI GENERATOR LAPORAN PDF EVALUASI UTBK
# ==========================================
def pdf_text(val) -> str:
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
    s_kat = df_sumber["total_utbk"].apply(kategorikan_skor)
    vc = s_kat.value_counts()

    labels = [k for k in URUTAN_KATEGORI if vc.get(k, 0) > 0]
    sizes = [int(vc[k]) for k in labels]
    colors = [WARNA_KATEGORI[k] for k in labels]
    total = sum(sizes)
    mean_val = df_sumber["total_utbk"].mean()

    fig, ax = plt.subplots(figsize=(7.6, 3.35), dpi=180)
    fig.patch.set_facecolor("#F5FAFF")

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
        facecolor="#FFFFFF",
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
    s_kat = df_sumber[col_db].apply(kategorikan_skor)
    vc = s_kat.value_counts()

    labels = [k for k in URUTAN_KATEGORI if vc.get(k, 0) > 0]
    sizes = [int(vc[k]) for k in labels]
    colors = [WARNA_KATEGORI[k] for k in labels]
    total = sum(sizes)
    mean_sub = df_sumber[col_db].mean()

    fig, ax = plt.subplots(figsize=(4.4, 2.2), dpi=190)
    fig.patch.set_facecolor("#F5FAFF")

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
        facecolor="#FFFFFF",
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

def _gambar_zona_matplotlib(ax, y_min: float, y_max: float):
    for label_z, z_low, z_high, warna_hex in ZONA_SKOR_GRAFIK:
        b0 = max(y_min, z_low)
        b1 = min(y_max, z_high)
        if b1 > b0:
            ax.axhspan(b0, b1, facecolor=warna_hex, alpha=0.14, zorder=0)
            if (b1 - b0) >= 25:
                ax.text(
                    0.995,
                    (b0 + b1) / 2.0,
                    label_z.replace("≥", ">="),
                    transform=ax.get_yaxis_transform(),
                    ha="right",
                    va="center",
                    fontsize=6.6,
                    fontweight="bold",
                    color=warna_hex,
                    bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor=warna_hex, alpha=0.78, lw=0.5),
                    zorder=1
                )

def buat_chart_tren_utbk_pdf(
    filtered_df: pd.DataFrame,
    urutan_to: list,
    utbk_labels: dict,
    is_single_student: bool,
    target_skor: float = 750.0
) -> io.BytesIO:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.4, 5.4), dpi=180)
    fig.patch.set_facecolor("#F5FAFF")
    ax1.set_facecolor("#FFFFFF")
    ax2.set_facecolor("#FFFFFF")

    agg_total = (
        filtered_df.groupby("nama_to", as_index=False)
        .agg(mean_val=("total_utbk", "mean"), max_val=("total_utbk", "max"), min_val=("total_utbk", "min"))
    )
    agg_total["nama_to"] = pd.Categorical(agg_total["nama_to"], categories=urutan_to, ordered=True)
    agg_total = agg_total.sort_values("nama_to")

    x_labels = agg_total["nama_to"].astype(str).tolist()
    y_mean = agg_total["mean_val"].tolist()

    if len(y_mean) > 0:
        min_ref = min(min(agg_total["min_val"]), target_skor - 50)
        max_ref = max(max(agg_total["max_val"]), target_skor + 20)
        y1_min = max(0, int((min_ref - 20) // 50) * 50)
        y1_max = min(1000, int(((max_ref + 30 + 49) // 50)) * 50)
        if y1_max - y1_min < 150:
            y1_max = min(1000, y1_min + 150)
        ax1.set_ylim(y1_min, y1_max)
        ax1.set_yticks(range(y1_min, y1_max + 1, 50))
        _gambar_zona_matplotlib(ax1, y1_min, y1_max)

    ax1.axhline(target_skor, color="#059669", linestyle="--", linewidth=1.5, label=f"Target UTBK ({target_skor:g})", zorder=2)
    ax1.plot(x_labels, y_mean, marker="o", linewidth=2.4, color="#0F172A", label="Rata-rata Skor UTBK", zorder=3)
    if not is_single_student and len(filtered_df["nama"].unique()) > 1:
        ax1.fill_between(
            x_labels,
            agg_total["min_val"].tolist(),
            agg_total["max_val"].tolist(),
            color="#0284C7",
            alpha=0.14,
            label="Rentang Min - Maks Siswa",
            zorder=2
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
            color="#0F172A",
            zorder=4
        )

    ax1.set_title("Tren Rata-rata Skor UTBK Antar Seri TO vs Garis Target", fontsize=10.2, fontweight="bold", color="#0F172A", pad=8)
    ax1.set_ylabel("Skor UTBK", fontsize=8.5, color="#334155")
    ax1.grid(axis="y", linestyle="--", alpha=0.55, color="#94A3B8", zorder=1)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.tick_params(labelsize=8)
    ax1.legend(loc="upper left", fontsize=7.6, frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1")

    sub_all_vals = [target_skor]
    sub_series = []
    for idx, (col_db, label_sub) in enumerate(utbk_labels.items()):
        agg_sub = filtered_df.groupby("nama_to", as_index=False)[col_db].mean()
        agg_sub["nama_to"] = pd.Categorical(agg_sub["nama_to"], categories=urutan_to, ordered=True)
        agg_sub = agg_sub.sort_values("nama_to")
        vals = agg_sub[col_db].tolist()
        sub_all_vals.extend(vals)
        sub_series.append((idx, label_sub, agg_sub["nama_to"].astype(str).tolist(), vals))

    if sub_all_vals:
        y2_min = max(0, int((min(sub_all_vals) - 25) // 50) * 50)
        y2_max = min(1000, int(((max(sub_all_vals) + 35 + 49) // 50)) * 50)
        if y2_max - y2_min < 150:
            y2_max = min(1000, y2_min + 150)
        ax2.set_ylim(y2_min, y2_max)
        ax2.set_yticks(range(y2_min, y2_max + 1, 50))
        _gambar_zona_matplotlib(ax2, y2_min, y2_max)

    ax2.axhline(target_skor, color="#059669", linestyle="--", linewidth=1.3, zorder=2)
    for idx, label_sub, xs, ys in sub_series:
        ax2.plot(
            xs,
            ys,
            marker="o",
            markersize=4.5,
            linewidth=1.9,
            color=PALET_GARIS_HARMONIS[idx % len(PALET_GARIS_HARMONIS)],
            label=label_sub,
            zorder=3
        )

    ax2.set_title("Tren Rata-rata per Sub-tes UTBK vs Target", fontsize=10.2, fontweight="bold", color="#0F172A", pad=8)
    ax2.set_ylabel("Skor Sub-tes", fontsize=8.5, color="#334155")
    ax2.grid(axis="y", linestyle="--", alpha=0.55, color="#94A3B8", zorder=1)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.tick_params(labelsize=8)
    ax2.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.18),
        ncol=4,
        fontsize=7.5,
        frameon=True,
        facecolor="#FFFFFF",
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
            self.cell(0, 5.5, pdf_text("Laporan Evaluasi & Analisis Nilai UTBK (Diagram, Perbandingan TO, Target & Rekap)"), align="L")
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
    utbk_labels: dict,
    target_skor: float = 750.0
) -> bytes:
    df_capai = filtered_df.copy()
    if sel_to_fokus not in ("Semua TO", "Semua TO Terpilih"):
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
    img_tren_utbk = buat_chart_tren_utbk_pdf(filtered_df, urutan_to, utbk_labels, is_single_student, target_skor=target_skor)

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
        f"Kategori: {sel_kategori}  |  Siswa: {sel_siswa}  |  Target UTBK: {target_skor:g}  |  "
        f"Cakupan TO: {sel_to_fokus} ({len(df_capai)} record)"
    )
    pdf.cell(0, 5.5, pdf_text(info_filter), ln=True)
    pdf.ln(6.5)

    kpi_items = [
        ("RATA-RATA UTBK", f"{mean_utbk:.2f}", f"Gap Target: {max(0.0, target_skor - mean_utbk):.2f} poin", (2, 132, 199)),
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
    pdf.cell(0, 6.5, pdf_text("1. Keterangan Ringkasan Capaian & Target UTBK"), ln=True)

    gap_target_pdf = target_skor - mean_utbk
    status_target_pdf = (
        f"masih memerlukan peningkatan sebesar {gap_target_pdf:.2f} poin untuk mencapai target {target_skor:g}."
        if gap_target_pdf > 0
        else f"telah melampaui target {target_skor:g} sebesar {abs(gap_target_pdf):.2f} poin."
    )
    ket_ringkasan = (
        f"Berdasarkan {len(df_capai)} data evaluasi UTBK pada cakupan '{sel_to_fokus}', rata-rata skor UTBK tercatat sebesar "
        f"{mean_utbk:.2f} (median {median_utbk:.2f}) dan {status_target_pdf} Kelompok rentang skor terbanyak berada pada interval "
        f"{kat_dominan} sebanyak {jml_dominan} data ({pct_dominan:.1f}%). "
        f"Sub-tes terkuat adalah {sub_terkuat[0]} ({sub_terkuat[1]:.2f}), sedangkan sub-tes yang memerlukan penguatan utama adalah "
        f"{sub_terlemah[0]} ({sub_terlemah[1]:.2f})."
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
        f"4. Target Skor UTBK ({target_skor:g}):\n"
        f"Rata-rata saat ini {mean_utbk:.2f} ({'kurang ' + f'{gap_target_pdf:.2f}' if gap_target_pdf > 0 else 'surplus ' + f'{abs(gap_target_pdf):.2f}'} poin dari target)."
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
    pdf.cell(0, 6.5, pdf_text("5. Grafik Tren Perkembangan Skor UTBK Antar Seri TO vs Target"), ln=True)

    y_img_tren = pdf.get_y()
    pdf.image(img_tren_utbk, x=13, y=y_img_tren, w=182)
    pdf.set_y(y_img_tren + 118)

    if len(urutan_to) >= 2:
        to_awal, to_akhir = urutan_to[0], urutan_to[-1]
        to_prev = urutan_to[-2]
        skor_awal = filtered_df[filtered_df["nama_to"] == to_awal]["total_utbk"].mean()
        skor_prev = filtered_df[filtered_df["nama_to"] == to_prev]["total_utbk"].mean()
        skor_akhir = filtered_df[filtered_df["nama_to"] == to_akhir]["total_utbk"].mean()
        delta_total = skor_akhir - skor_awal
        delta_prev = skor_akhir - skor_prev
        arah = "kenaikan" if delta_total > 0 else ("penurunan" if delta_total < 0 else "stabilitas")
        ket_tren = (
            f"Perbandingan TO: Dari {to_awal} ({skor_awal:.2f}) hingga {to_akhir} ({skor_akhir:.2f}) tercatat {arah} kumulatif "
            f"{abs(delta_total):.2f} poin ({delta_total:+.2f}), dan dibanding {to_prev} ({skor_prev:.2f}) berubah sebesar "
            f"{delta_prev:+.2f} poin. Garis hijau putus-putus menandai target UTBK ({target_skor:g})."
        )
    else:
        ket_tren = (
            f"Keterangan Tren UTBK: Saat ini data tersedia untuk 1 seri evaluasi ({urutan_to[0]}). "
            f"Garis hijau putus-putus menandai target UTBK ({target_skor:g})."
        )

    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(203, 213, 225)
    pdf.set_font("Helvetica", "", 8.6)
    pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(186, 4.7, pdf_text(ket_tren), border=1, fill=True)

    pdf.add_page()
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 6.5, pdf_text(f"6. Daftar Capaian Skor UTBK Lengkap (Rata-rata & 7 Sub-tes) - {sel_to_fokus}"), ln=True)
    pdf.set_font("Helvetica", "", 8.3)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(0, 4.8, pdf_text("Diurutkan berdasarkan Rata-rata Skor UTBK tertinggi ke terendah."), ln=True)
    pdf.ln(1.5)

    df_lampiran = df_capai.sort_values(by="total_utbk", ascending=False).reset_index(drop=True)
    col_w_lamp = [9, 44, 19, 22, 11.5, 11.5, 11.5, 11.5, 12.5, 12.5, 11.5, 19.0]
    headers_lamp = ["No", "Nama Siswa", "NIS", "Seri TO", "PU", "PK", "PPU", "PBM", "L.Ind", "L.Ing", "PM", "Rata2"]

    def cetak_header_lampiran():
        pdf.set_fill_color(228, 240, 253)
        pdf.set_text_color(3, 105, 161)
        pdf.set_font("Helvetica", "B", 7.4)
        for h_txt, cw in zip(headers_lamp, col_w_lamp):
            align_h = "R" if h_txt not in ("No", "Nama Siswa", "NIS", "Seri TO") else "L"
            pdf.cell(cw, 6.2, pdf_text(h_txt), fill=True, align=align_h)
        pdf.ln()

    cetak_header_lampiran()

    for idx, r in df_lampiran.iterrows():
        if pdf.get_y() > 272:
            pdf.add_page()
            cetak_header_lampiran()

        fill_row = idx % 2 == 1
        pdf.set_fill_color(244, 248, 254)
        pdf.set_font("Helvetica", "", 7.4)
        pdf.set_text_color(30, 41, 59)

        pdf.cell(col_w_lamp[0], 5.6, str(idx + 1), fill=fill_row)
        pdf.cell(col_w_lamp[1], 5.6, pdf_text(r["nama"][:24]), fill=fill_row)
        pdf.cell(col_w_lamp[2], 5.6, pdf_text(r["nis"][:10]), fill=fill_row)
        pdf.cell(col_w_lamp[3], 5.6, pdf_text(r["nama_to"][:12]), fill=fill_row)
        pdf.cell(col_w_lamp[4], 5.6, f"{r['utbk_pu']:g}", fill=fill_row, align="R")
        pdf.cell(col_w_lamp[5], 5.6, f"{r['utbk_pk']:g}", fill=fill_row, align="R")
        pdf.cell(col_w_lamp[6], 5.6, f"{r['utbk_ppu']:g}", fill=fill_row, align="R")
        pdf.cell(col_w_lamp[7], 5.6, f"{r['utbk_pbm']:g}", fill=fill_row, align="R")
        pdf.cell(col_w_lamp[8], 5.6, f"{r['utbk_lit_indo']:g}", fill=fill_row, align="R")
        pdf.cell(col_w_lamp[9], 5.6, f"{r['utbk_lit_ing']:g}", fill=fill_row, align="R")
        pdf.cell(col_w_lamp[10], 5.6, f"{r['utbk_pm']:g}", fill=fill_row, align="R")

        pdf.set_font("Helvetica", "B", 7.4)
        pdf.set_text_color(2, 132, 199)
        pdf.cell(col_w_lamp[11], 5.6, f"{r['total_utbk']:.2f}", fill=fill_row, align="R")
        pdf.ln()

    pdf.add_page()
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 6.5, pdf_text(f"7. Rekapitulasi Peringkat Lengkap per Sub-tes UTBK - {sel_to_fokus}"), ln=True)
    pdf.set_font("Helvetica", "", 8.3)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(0, 4.8, pdf_text("Daftar lengkap peringkat siswa pada masing-masing dari 7 sub-tes UTBK."), ln=True)
    pdf.ln(3)

    cw_pair = [8.5, 45.5, 22.0, 14.0]

    for pair_idx in range(0, len(subtest_items), 2):
        left_col_db, left_label = subtest_items[pair_idx]
        left_df = (
            df_capai[["nama", "nama_to", left_col_db]]
            .sort_values(by=left_col_db, ascending=False)
            .reset_index(drop=True)
        )

        has_right = (pair_idx + 1) < len(subtest_items)
        if has_right:
            right_col_db, right_label = subtest_items[pair_idx + 1]
            right_df = (
                df_capai[["nama", "nama_to", right_col_db]]
                .sort_values(by=right_col_db, ascending=False)
                .reset_index(drop=True)
            )
        else:
            right_label = ""
            right_df = pd.DataFrame()

        if pdf.get_y() > 245:
            pdf.add_page()

        def cetak_judul_dan_header_pasangan():
            y_hdr = pdf.get_y()
            pdf.set_xy(12.0, y_hdr)
            pdf.set_font("Helvetica", "B", 9.0)
            pdf.set_text_color(15, 23, 42)
            pdf.cell(90.0, 5.5, pdf_text(f"Rekap {left_label}"))

            if has_right:
                pdf.set_xy(108.0, y_hdr)
                pdf.cell(90.0, 5.5, pdf_text(f"Rekap {right_label}"))

            y_th = y_hdr + 5.8
            pdf.set_fill_color(228, 240, 253)
            pdf.set_text_color(3, 105, 161)
            pdf.set_font("Helvetica", "B", 7.2)

            pdf.set_xy(12.0, y_th)
            for h_txt, w_c in zip(["No.", "Nama Siswa", "Seri TO", "Skor"], cw_pair):
                pdf.cell(w_c, 5.8, h_txt, fill=True, align="R" if h_txt == "Skor" else "L")

            if has_right:
                pdf.set_xy(108.0, y_th)
                for h_txt, w_c in zip(["No.", "Nama Siswa", "Seri TO", "Skor"], cw_pair):
                    pdf.cell(w_c, 5.8, h_txt, fill=True, align="R" if h_txt == "Skor" else "L")

            pdf.set_y(y_th + 5.8)

        cetak_judul_dan_header_pasangan()

        max_rows = max(len(left_df), len(right_df))
        for r_i in range(max_rows):
            if pdf.get_y() > 272:
                pdf.add_page()
                cetak_judul_dan_header_pasangan()

            y_row = pdf.get_y()
            fill_r = r_i % 2 == 1
            pdf.set_fill_color(244, 248, 254)

            if r_i < len(left_df):
                rl = left_df.iloc[r_i]
                pdf.set_xy(12.0, y_row)
                pdf.set_font("Helvetica", "", 7.2)
                pdf.set_text_color(30, 41, 59)
                pdf.cell(cw_pair[0], 5.4, str(r_i + 1), fill=fill_r)
                pdf.cell(cw_pair[1], 5.4, pdf_text(rl["nama"][:25]), fill=fill_r)
                pdf.cell(cw_pair[2], 5.4, pdf_text(rl["nama_to"][:12]), fill=fill_r)
                pdf.set_font("Helvetica", "B", 7.2)
                pdf.set_text_color(2, 132, 199)
                pdf.cell(cw_pair[3], 5.4, f"{round(rl[left_col_db], 2):g}", fill=fill_r, align="R")

            if has_right and r_i < len(right_df):
                rr = right_df.iloc[r_i]
                pdf.set_xy(108.0, y_row)
                pdf.set_font("Helvetica", "", 7.2)
                pdf.set_text_color(30, 41, 59)
                pdf.cell(cw_pair[0], 5.4, str(r_i + 1), fill=fill_r)
                pdf.cell(cw_pair[1], 5.4, pdf_text(rr["nama"][:25]), fill=fill_r)
                pdf.cell(cw_pair[2], 5.4, pdf_text(rr["nama_to"][:12]), fill=fill_r)
                pdf.set_font("Helvetica", "B", 7.2)
                pdf.set_text_color(2, 132, 199)
                pdf.cell(cw_pair[3], 5.4, f"{round(rr[right_col_db], 2):g}", fill=fill_r, align="R")

            pdf.set_y(y_row + 5.4)

        pdf.ln(5)

    return bytes(pdf.output())

# ==========================================
# FUNGSI PARSER MULTI-SHEET, DETEKSI DOUBLE & SINKRONISASI GOOGLE SHEETS
# ==========================================
def konversi_url_google_xlsx(url: str) -> tuple[str | None, str | None]:
    u = url.strip()
    m_gsheet = re.search(r"docs\.google\.com/spreadsheets/d/([a-zA-Z0-9-_]+)", u)
    if m_gsheet:
        sheet_id = m_gsheet.group(1)
        return f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=xlsx", "gsheet"

    m_gdrive = re.search(r"drive\.google\.com/(?:file/d/|open\?id=|uc\?id=)([a-zA-Z0-9-_]+)", u)
    if m_gdrive:
        file_id = m_gdrive.group(1)
        return f"https://drive.google.com/uc?export=download&id={file_id}", "gdrive"

    return None, None

def unduh_bytes_dari_link(url: str) -> tuple[bytes | None, str | None]:
    export_url, jenis = konversi_url_google_xlsx(url)
    if not export_url:
        return None, (
            "Format tautan tidak dikenali. Gunakan tautan **Google Sheets** "
            "(`https://docs.google.com/spreadsheets/d/...`) atau **Google Drive** (`https://drive.google.com/file/d/...`)."
        )

    try:
        req = urllib.request.Request(
            export_url,
            headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            raw_bytes = resp.read()

        if raw_bytes[:15].lstrip().lower().startswith((b"<!doctype html", b"<html")):
            return None, (
                "Tautan tidak dapat diakses publik (Google mengembalikan halaman login HTML). "
                "Pastikan pengaturan **Bagikan (Share)** diatur ke **Siapa saja yang memiliki link dapat melihat (Viewer)**."
            )
        return raw_bytes, None
    except Exception as e:
        return None, f"Gagal mengunduh data dari Google ({jenis}): {e}"

def parse_workbook_per_siswa(
    wb: openpyxl.Workbook,
    existing_df: pd.DataFrame | None = None,
    default_kategori: str = "Eksternal"
) -> tuple[pd.DataFrame | None, list[str]]:
    nama_to_nis = {}
    nama_to_kat = {}
    key_to_tgl = {}
    to_norm_map = {
        "to 3 (reguler)": "TO 3 (REGULER)"
    }
    max_siswa_num = 0

    if existing_df is not None and not existing_df.empty:
        for _, r in existing_df.iterrows():
            nm_low = normalisasi_kunci(r["nama"])
            nis_str = str(r["nis"]).strip()
            nama_to_nis[nm_low] = nis_str
            nama_to_kat[nm_low] = str(r["kategori"]).strip()
            m_nis = re.search(r"(\d+)$", nis_str)
            if m_nis:
                max_siswa_num = max(max_siswa_num, int(m_nis.group(1)))
            to_str = str(r["nama_to"]).strip()
            to_norm_map[normalisasi_kunci(to_str)] = to_str
            key_to_tgl[(nm_low, normalisasi_kunci(to_str))] = str(r["tanggal"]).strip()

    default_to_dates = {
        "to 1": "2026-09-01",
        "to 2": "2026-10-01",
        "to 3 (reguler)": "2026-11-01",
        "to 3": "2026-11-01",
        "to 4": "2026-12-01",
    }

    records = []
    matched_sheet_count = 0
    seen_sheets_low = {}
    catatan_double = []

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        if ws.max_row < 2 or ws.max_column < 2:
            continue

        first_cell = normalisasi_kunci(ws.cell(1, 1).value)
        col_a_texts = [normalisasi_kunci(ws.cell(r, 1).value) for r in range(1, min(ws.max_row + 1, 15))]
        is_student_sheet = (
            "subtes" in first_cell
            or "komponen" in first_cell
            or any("(ppu)" in t or "(pk)" in t or "(pu)" in t or "(pbm)" in t for t in col_a_texts)
        )
        if not is_student_sheet:
            continue

        matched_sheet_count += 1
        nama_siswa = re.sub(r"\s+", " ", sheet_name.strip())
        nm_low = normalisasi_kunci(nama_siswa)

        if nm_low in seen_sheets_low:
            catatan_double.append(
                f"Tab sheet siswa double terdeteksi: '{sheet_name}' (sama dengan tab '{seen_sheets_low[nm_low]}')."
            )
        else:
            seen_sheets_low[nm_low] = sheet_name

        if nm_low in nama_to_nis:
            nis_val = nama_to_nis[nm_low]
            kat_val = nama_to_kat.get(nm_low, default_kategori)
        else:
            max_siswa_num += 1
            nis_val = f"SISWA-{max_siswa_num:02d}"
            nama_to_nis[nm_low] = nis_val
            kat_val = default_kategori

        to_cols = []
        seen_to_low = {}
        for c in range(2, ws.max_column + 1):
            raw_h = ws.cell(1, c).value
            if raw_h is None or str(raw_h).strip() == "":
                continue
            h_clean = re.sub(r"\s+", " ", str(raw_h).strip())
            h_low = normalisasi_kunci(h_clean)
            if h_low in seen_to_low:
                h_fixed = f"TO {c - 1}"
                catatan_double.append(
                    f"Header kolom double pada sheet '{nama_siswa}': kolom '{h_clean}' muncul 2x — otomatis dibaca sebagai '{h_fixed}'."
                )
                h_clean = h_fixed
                h_low = normalisasi_kunci(h_clean)
            seen_to_low[h_low] = c
            canonical_to = to_norm_map.get(h_low, h_clean)
            to_cols.append((c, canonical_to))

        for c_idx, nama_to_val in to_cols:
            scores = {
                "utbk_pu": None,
                "utbk_pk": None,
                "utbk_ppu": None,
                "utbk_pbm": None,
                "lbi_1": None,
                "lbi_2": None,
                "lbi_single": None,
                "utbk_lit_ing": None,
                "utbk_pm": None,
            }

            for r_idx in range(2, ws.max_row + 1):
                lbl = normalisasi_kunci(ws.cell(r_idx, 1).value)
                if not lbl or "total" in lbl or "rata" in lbl or "komposit" in lbl or "pembobotan" in lbl:
                    continue

                raw_val = ws.cell(r_idx, c_idx).value
                if raw_val is None or str(raw_val).strip() == "":
                    continue
                try:
                    num_val = float(str(raw_val).replace(",", "."))
                except ValueError:
                    continue

                if "(ppu)" in lbl or "pemahaman umum" in lbl:
                    scores["utbk_ppu"] = num_val
                elif "(pk)" in lbl or "kuantitatif" in lbl:
                    scores["utbk_pk"] = num_val
                elif "(pu)" in lbl or "penalaran umum" in lbl:
                    scores["utbk_pu"] = num_val
                elif "(pbm)" in lbl or "bacaan" in lbl:
                    scores["utbk_pbm"] = num_val
                elif "(pm)" in lbl or "penalaran matematika" in lbl:
                    scores["utbk_pm"] = num_val
                elif "(lbe)" in lbl or "inggris" in lbl:
                    scores["utbk_lit_ing"] = num_val
                elif "(lbi 1)" in lbl or "indonesia 1" in lbl:
                    scores["lbi_1"] = num_val
                elif "(lbi 2)" in lbl or "indonesia 2" in lbl:
                    scores["lbi_2"] = num_val
                elif "indonesia" in lbl or "(lbi)" in lbl:
                    scores["lbi_single"] = num_val

            sub_vals_raw = [
                scores["utbk_pu"], scores["utbk_pk"], scores["utbk_ppu"], scores["utbk_pbm"],
                scores["lbi_1"], scores["lbi_2"], scores["lbi_single"],
                scores["utbk_lit_ing"], scores["utbk_pm"]
            ]
            if all(v is None for v in sub_vals_raw):
                continue

            if scores["lbi_1"] is not None and scores["lbi_2"] is not None:
                lit_indo = round((scores["lbi_1"] + scores["lbi_2"]) / 2.0, 2)
            elif scores["lbi_1"] is not None:
                lit_indo = scores["lbi_1"]
            elif scores["lbi_2"] is not None:
                lit_indo = scores["lbi_2"]
            elif scores["lbi_single"] is not None:
                lit_indo = scores["lbi_single"]
            else:
                lit_indo = 0.0

            pu = scores["utbk_pu"] or 0.0
            pk = scores["utbk_pk"] or 0.0
            ppu = scores["utbk_ppu"] or 0.0
            pbm = scores["utbk_pbm"] or 0.0
            lit_ing = scores["utbk_lit_ing"] or 0.0
            pm = scores["utbk_pm"] or 0.0
            tot_utbk = round((pu + pk + ppu + pbm + lit_indo + lit_ing + pm) / 7.0, 2)

            tgl_val = key_to_tgl.get(
                (nm_low, normalisasi_kunci(nama_to_val)),
                default_to_dates.get(normalisasi_kunci(nama_to_val), str(date.today()))
            )

            records.append({
                "nis": nis_val,
                "nama": nama_siswa,
                "kategori": kat_val,
                "nama_to": nama_to_val,
                "tanggal": tgl_val,
                "utbk_pu": pu,
                "utbk_pk": pk,
                "utbk_ppu": ppu,
                "utbk_pbm": pbm,
                "utbk_lit_indo": lit_indo,
                "utbk_lit_ing": lit_ing,
                "utbk_pm": pm,
                "total_utbk": tot_utbk
            })

    if matched_sheet_count == 0 or not records:
        return None, catatan_double

    df_res = pd.DataFrame(records)
    df_res["_k_nama"] = df_res["nama"].apply(normalisasi_kunci)
    df_res["_k_to"] = df_res["nama_to"].apply(normalisasi_kunci)
    dup_mask = df_res.duplicated(subset=["_k_nama", "_k_to"], keep="last")
    if dup_mask.any():
        for _, r_dup in df_res[dup_mask].iterrows():
            catatan_double.append(
                f"Record double di dalam file untuk **{r_dup['nama']}** ({r_dup['nama_to']}) otomatis digabung (diambil data terakhir)."
            )
        df_res = df_res[~dup_mask].copy()
    df_res = df_res.drop(columns=["_k_nama", "_k_to"]).reset_index(drop=True)

    return df_res, catatan_double

def proses_dataframe_import(df_mentah: pd.DataFrame, pertahankan_id: bool = False) -> tuple[pd.DataFrame | None, str | None, list[str]]:
    catatan_double = []
    if df_mentah is None or df_mentah.empty:
        return None, "File atau sheet yang dimuat kosong.", catatan_double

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
        return None, (
            f"Format sheet tidak dikenali. Kolom wajib `{', '.join(kurang)}` tidak ditemukan "
            "dan struktur multi-sheet per siswa (`Subtes / Komponen` di kolom A) juga tidak terdeteksi."
        ), catatan_double

    has_id = pertahankan_id and ("id" in df_clean.columns)
    if has_id:
        df_clean["id"] = pd.to_numeric(df_clean["id"], errors="coerce").fillna(0).astype("int64")

    defaults = {
        "kategori": "Eksternal",
        "tanggal": str(date.today()),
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

    target_cols = (["id"] if has_id else []) + KOLOM_IMPORT_STANDAR
    df_clean = df_clean[target_cols].copy()

    for col in ["nis", "nama", "nama_to"]:
        df_clean[col] = df_clean[col].fillna("").astype(str).str.strip()
    df_clean = df_clean[(df_clean["nis"] != "") & (df_clean["nama"] != "") & (df_clean["nama_to"] != "")]

    if df_clean.empty:
        return None, "Tidak ada baris valid yang memiliki NIS, Nama Siswa, dan Seri TO.", catatan_double

    df_clean["kategori"] = (
        df_clean["kategori"]
        .fillna("Eksternal")
        .astype(str)
        .str.strip()
        .apply(lambda x: "Internal" if x.lower() == "internal" else "Eksternal")
    )

    tgl_parsed = pd.to_datetime(df_clean["tanggal"], errors="coerce")
    df_clean["tanggal"] = tgl_parsed.fillna(pd.Timestamp(date.today())).dt.strftime("%Y-%m-%d")

    kolom_angka = SUB_UTBK_COLS + ["total_utbk"]
    for col in kolom_angka:
        s_num = df_clean[col].astype(str).str.replace(",", ".", regex=False)
        df_clean[col] = pd.to_numeric(s_num, errors="coerce").fillna(0.0).astype("float64")

    df_clean["total_utbk"] = df_clean["total_utbk"].astype("float64")
    mask_auto = df_clean["total_utbk"] <= 0
    df_clean.loc[mask_auto, "total_utbk"] = (
        (df_clean.loc[mask_auto, SUB_UTBK_COLS].sum(axis=1) / 7.0)
        .round(2)
        .astype("float64")
    )

    df_clean["_k_nama"] = df_clean["nama"].apply(normalisasi_kunci)
    df_clean["_k_to"] = df_clean["nama_to"].apply(normalisasi_kunci)
    dup_mask = df_clean.duplicated(subset=["_k_nama", "_k_to"], keep="last")
    if dup_mask.any():
        for _, r_dup in df_clean[dup_mask].iterrows():
            catatan_double.append(
                f"Baris double di dalam file untuk **{r_dup['nama']}** ({r_dup['nama_to']}) otomatis digabung (diambil baris terakhir)."
            )
        df_clean = df_clean[~dup_mask].copy()
    df_clean = df_clean.drop(columns=["_k_nama", "_k_to"]).reset_index(drop=True)

    return df_clean, None, catatan_double

def parse_bytes_spreadsheet(
    raw_bytes: bytes,
    filename: str = "workbook.xlsx",
    existing_df: pd.DataFrame | None = None,
    pertahankan_id: bool = False,
    sheet_pilihan: str | None = None
) -> tuple[pd.DataFrame | None, str | None, str, list[str]]:
    fname_low = filename.lower()
    if fname_low.endswith(".csv"):
        try:
            df_csv = pd.read_csv(io.BytesIO(raw_bytes))
            df_siap, err, catatan_dbl = proses_dataframe_import(df_csv, pertahankan_id=pertahankan_id)
            return df_siap, err, "Tabel Datar (CSV)", catatan_dbl
        except Exception as e:
            return None, f"Gagal membaca CSV: {e}", "CSV", []

    try:
        wb = openpyxl.load_workbook(io.BytesIO(raw_bytes), data_only=True)
        df_per_siswa, catatan_dbl = parse_workbook_per_siswa(wb, existing_df=existing_df)
        if df_per_siswa is not None and not df_per_siswa.empty:
            return df_per_siswa, None, f"Multi-Sheet Per Siswa ({len(wb.sheetnames)} Sheet)", catatan_dbl
    except Exception:
        pass

    try:
        xl = pd.ExcelFile(io.BytesIO(raw_bytes))
        target_sheet = sheet_pilihan if (sheet_pilihan and sheet_pilihan in xl.sheet_names) else xl.sheet_names[0]
        df_flat = pd.read_excel(xl, sheet_name=target_sheet)
        df_siap, err, catatan_dbl = proses_dataframe_import(df_flat, pertahankan_id=pertahankan_id)
        return df_siap, err, f"Tabel Datar (Sheet: {target_sheet})", catatan_dbl
    except Exception as e:
        return None, f"Gagal membaca file Excel: {e}", "Excel", []

def deteksi_data_double_db(df_db: pd.DataFrame) -> tuple[pd.DataFrame, list[int]]:
    if df_db is None or df_db.empty or len(df_db) < 2:
        return pd.DataFrame(), []

    work = df_db.copy()
    work["_k_nama"] = work["nama"].apply(normalisasi_kunci)
    work["_k_nis"] = work["nis"].apply(normalisasi_kunci)
    work["_k_to"] = work["nama_to"].apply(normalisasi_kunci)

    grup_map = {}
    for idx, r in work.iterrows():
        key_utama = (r["_k_nama"], r["_k_to"])
        grup_map.setdefault(key_utama, []).append(idx)

    nis_to_map = {}
    for idx, r in work.iterrows():
        key_nis = (r["_k_nis"], r["_k_to"])
        nis_to_map.setdefault(key_nis, []).append(idx)

    double_groups = []
    visited_indices = set()

    for key_utama, idxs in grup_map.items():
        if len(idxs) > 1:
            double_groups.append(("Nama Siswa + Seri TO Sama", idxs))
            visited_indices.update(idxs)

    for key_nis, idxs in nis_to_map.items():
        unvisited = [i for i in idxs if i not in visited_indices]
        if len(idxs) > 1 and len(unvisited) > 0:
            double_groups.append(("NIS + Seri TO Sama", idxs))
            visited_indices.update(idxs)

    if not double_groups:
        return pd.DataFrame(), []

    report_rows = []
    ids_to_delete = []

    for grup_no, (alasan, idxs) in enumerate(double_groups, start=1):
        sub_df = work.loc[idxs].copy()
        sub_df["_non_zero"] = (sub_df[SUB_UTBK_COLS] > 0).sum(axis=1)
        sub_df = sub_df.sort_values(by=["_non_zero", "id"], ascending=[False, False])

        for pos, (_, r) in enumerate(sub_df.iterrows()):
            is_keep = (pos == 0)
            if not is_keep:
                ids_to_delete.append(int(r["id"]))

            report_rows.append({
                "Grup": f"Grup #{grup_no}",
                "Alasan Deteksi": alasan,
                "Status Rekomendasi": "✅ Pertahankan (Utama)" if is_keep else "🗑️ Hapus (Double)",
                "ID DB": int(r["id"]),
                "NIS": str(r["nis"]),
                "Nama Siswa": str(r["nama"]),
                "Kategori": str(r["kategori"]),
                "Seri TO": str(r["nama_to"]),
                "Tanggal": str(r["tanggal"]),
                "Rata2 UTBK": round(float(r["total_utbk"]), 2)
            })

    return pd.DataFrame(report_rows), ids_to_delete

def simpan_batch_nilai_to(df_siap: pd.DataFrame, mode_simpan: str) -> tuple[int, int, int]:
    jml_insert = 0
    jml_update = 0
    jml_skip = 0

    with get_connection() as conn:
        cursor = conn.cursor()
        for _, r in df_siap.iterrows():
            nm_low = normalisasi_kunci(r["nama"])
            nis_low = normalisasi_kunci(r["nis"])
            to_low = normalisasi_kunci(r["nama_to"])

            cursor.execute("SELECT * FROM nilai_to")
            all_rows = cursor.fetchall()
            col_names = [desc[0] for desc in cursor.description]

            matched_rows = []
            for db_r in all_rows:
                rec = dict(zip(col_names, db_r))
                if normalisasi_kunci(rec["nama_to"]) == to_low and (
                    normalisasi_kunci(rec["nama"]) == nm_low or normalisasi_kunci(rec["nis"]) == nis_low
                ):
                    matched_rows.append(rec)

            if matched_rows:
                if mode_simpan == "Lewati jika data double sudah ada (Skip Double)":
                    jml_skip += 1
                    continue
                elif mode_simpan == "Perbarui jika NIS / Nama + Seri TO sudah ada (Upsert)":
                    matched_rows.sort(key=lambda x: x["id"], reverse=True)
                    primary_rec = matched_rows[0]
                    if len(matched_rows) > 1:
                        extra_ids = [x["id"] for x in matched_rows[1:]]
                        ph = ",".join(["?"] * len(extra_ids))
                        cursor.execute(f"DELETE FROM nilai_to WHERE id IN ({ph})", extra_ids)

                    is_changed = (
                        primary_rec["nis"] != r["nis"]
                        or primary_rec["nama"] != r["nama"]
                        or primary_rec["kategori"] != r["kategori"]
                        or primary_rec["nama_to"] != r["nama_to"]
                        or primary_rec["tanggal"] != r["tanggal"]
                        or round(float(primary_rec["utbk_pu"]), 2) != round(float(r["utbk_pu"]), 2)
                        or round(float(primary_rec["utbk_pk"]), 2) != round(float(r["utbk_pk"]), 2)
                        or round(float(primary_rec["utbk_ppu"]), 2) != round(float(r["utbk_ppu"]), 2)
                        or round(float(primary_rec["utbk_pbm"]), 2) != round(float(r["utbk_pbm"]), 2)
                        or round(float(primary_rec["utbk_lit_indo"]), 2) != round(float(r["utbk_lit_indo"]), 2)
                        or round(float(primary_rec["utbk_lit_ing"]), 2) != round(float(r["utbk_lit_ing"]), 2)
                        or round(float(primary_rec["utbk_pm"]), 2) != round(float(r["utbk_pm"]), 2)
                        or round(float(primary_rec["total_utbk"]), 2) != round(float(r["total_utbk"]), 2)
                    )
                    if is_changed:
                        cursor.execute("""
                            UPDATE nilai_to SET
                                nis=?, nama=?, kategori=?, nama_to=?, tanggal=?,
                                utbk_pu=?, utbk_pk=?, utbk_ppu=?, utbk_pbm=?,
                                utbk_lit_indo=?, utbk_lit_ing=?, utbk_pm=?, total_utbk=?
                            WHERE id=?
                        """, (
                            r["nis"], r["nama"], r["kategori"], r["nama_to"], r["tanggal"],
                            float(r["utbk_pu"]), float(r["utbk_pk"]), float(r["utbk_ppu"]), float(r["utbk_pbm"]),
                            float(r["utbk_lit_indo"]), float(r["utbk_lit_ing"]), float(r["utbk_pm"]), float(r["total_utbk"]),
                            primary_rec["id"]
                        ))
                        jml_update += 1
                    else:
                        jml_skip += 1
                    continue

            cursor.execute("""
                INSERT INTO nilai_to (
                    nis, nama, kategori, nama_to, tanggal,
                    utbk_pu, utbk_pk, utbk_ppu, utbk_pbm, utbk_lit_indo, utbk_lit_ing, utbk_pm, total_utbk
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                r["nis"], r["nama"], r["kategori"], r["nama_to"], r["tanggal"],
                float(r["utbk_pu"]), float(r["utbk_pk"]), float(r["utbk_ppu"]), float(r["utbk_pbm"]),
                float(r["utbk_lit_indo"]), float(r["utbk_lit_ing"]), float(r["utbk_pm"]), float(r["total_utbk"])
            ))
            jml_insert += 1

        conn.commit()
    return jml_insert, jml_update, jml_skip

def analisis_perubahan_spreadsheet(
    df_siap: pd.DataFrame,
    df_db: pd.DataFrame,
    auto_recalc_utbk: bool = True
) -> tuple[pd.DataFrame, list[tuple], list[tuple]]:
    has_id_col = "id" in df_siap.columns
    by_id = {int(row["id"]): row for _, row in df_db.iterrows()} if not df_db.empty else {}
    by_nis_to = {(normalisasi_kunci(row["nis"]), normalisasi_kunci(row["nama_to"])): row for _, row in df_db.iterrows()} if not df_db.empty else {}
    by_nama_to = {(normalisasi_kunci(row["nama"]), normalisasi_kunci(row["nama_to"])): row for _, row in df_db.iterrows()} if not df_db.empty else {}

    label_kolom_ringkas = {
        "nis": "NIS",
        "nama": "Nama",
        "kategori": "Kategori",
        "nama_to": "Seri TO",
        "tanggal": "Tanggal",
        "utbk_pu": "PU",
        "utbk_pk": "PK",
        "utbk_ppu": "PPU",
        "utbk_pbm": "PBM",
        "utbk_lit_indo": "Lit.Indo",
        "utbk_lit_ing": "Lit.Ing",
        "utbk_pm": "PM",
        "total_utbk": "Rata2"
    }

    preview_rows = []
    update_tuples = []
    insert_tuples = []

    for _, r in df_siap.iterrows():
        existing_row = None
        if has_id_col and int(r["id"]) > 0 and int(r["id"]) in by_id:
            existing_row = by_id[int(r["id"])]
        else:
            k_nis = (normalisasi_kunci(r["nis"]), normalisasi_kunci(r["nama_to"]))
            k_nama = (normalisasi_kunci(r["nama"]), normalisasi_kunci(r["nama_to"]))
            if k_nama in by_nama_to:
                existing_row = by_nama_to[k_nama]
            elif k_nis in by_nis_to:
                existing_row = by_nis_to[k_nis]

        if existing_row is not None:
            perubahan_list = []
            subtes_berubah = False
            total_manual_berubah = False

            for col in KOLOM_IMPORT_STANDAR:
                if col in SUB_UTBK_COLS or col == "total_utbk":
                    v_baru = float(r[col])
                    v_lama = float(existing_row[col])
                    if round(v_baru, 2) != round(v_lama, 2):
                        if col in SUB_UTBK_COLS:
                            subtes_berubah = True
                            perubahan_list.append(f"{label_kolom_ringkas[col]}: {v_lama:g} -> {v_baru:g}")
                        elif col == "total_utbk":
                            total_manual_berubah = True
                else:
                    s_baru = str(r[col]).strip()
                    s_lama = str(existing_row[col]).strip()
                    if s_baru != s_lama:
                        perubahan_list.append(f"{label_kolom_ringkas[col]}: {s_lama} -> {s_baru}")

            final_tot = float(r["total_utbk"])
            if auto_recalc_utbk and ((subtes_berubah and not total_manual_berubah) or final_tot <= 0):
                final_tot = round(sum(float(r[c]) for c in SUB_UTBK_COLS) / 7.0, 2)

            v_tot_lama = float(existing_row["total_utbk"])
            if round(final_tot, 2) != round(v_tot_lama, 2):
                perubahan_list.append(f"Rata2: {v_tot_lama:g} -> {final_tot:g}")

            if len(perubahan_list) > 0:
                status_str = "Diperbarui"
                ket_ubah = ", ".join(perubahan_list)
                update_tuples.append((
                    str(r["nis"]).strip(),
                    str(r["nama"]).strip(),
                    "Internal" if str(r["kategori"]).strip() == "Internal" else "Eksternal",
                    str(r["nama_to"]).strip(),
                    str(r["tanggal"]).strip(),
                    float(r["utbk_pu"]),
                    float(r["utbk_pk"]),
                    float(r["utbk_ppu"]),
                    float(r["utbk_pbm"]),
                    float(r["utbk_lit_indo"]),
                    float(r["utbk_lit_ing"]),
                    float(r["utbk_pm"]),
                    final_tot,
                    int(existing_row["id"])
                ))
            else:
                status_str = "Tetap (Tidak Berubah)"
                ket_ubah = "-"

            preview_rows.append({
                "Status": status_str,
                "ID DB": int(existing_row["id"]),
                "NIS": str(r["nis"]).strip(),
                "Nama Siswa": str(r["nama"]).strip(),
                "Seri TO": str(r["nama_to"]).strip(),
                "Rata2 UTBK": final_tot,
                "Detail Perubahan": ket_ubah
            })
        else:
            final_tot = float(r["total_utbk"])
            if final_tot <= 0:
                final_tot = round(sum(float(r[c]) for c in SUB_UTBK_COLS) / 7.0, 2)

            insert_tuples.append((
                str(r["nis"]).strip(),
                str(r["nama"]).strip(),
                "Internal" if str(r["kategori"]).strip() == "Internal" else "Eksternal",
                str(r["nama_to"]).strip(),
                str(r["tanggal"]).strip(),
                float(r["utbk_pu"]),
                float(r["utbk_pk"]),
                float(r["utbk_ppu"]),
                float(r["utbk_pbm"]),
                float(r["utbk_lit_indo"]),
                float(r["utbk_lit_ing"]),
                float(r["utbk_pm"]),
                final_tot
            ))
            preview_rows.append({
                "Status": "Data Baru (Belum Ada di DB)",
                "ID DB": "-",
                "NIS": str(r["nis"]).strip(),
                "Nama Siswa": str(r["nama"]).strip(),
                "Seri TO": str(r["nama_to"]).strip(),
                "Rata2 UTBK": final_tot,
                "Detail Perubahan": "Record baru akan ditambahkan"
            })

    return pd.DataFrame(preview_rows), update_tuples, insert_tuples

# ==========================================
# HELPER PENGATURAN SINKRONISASI OTOMATIS & TARGET (PERSISTEN DI SQLITE)
# ==========================================
def get_setting(key: str, default: str = "") -> str:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM app_settings WHERE key=?", (key,))
        row = cursor.fetchone()
    return row[0] if row else default

def set_setting(key: str, value: str):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO app_settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value)
        )
        conn.commit()

def jalankan_sinkronisasi_link(force: bool = False) -> dict:
    sync_url = get_setting("gsheet_sync_url", "").strip()
    sync_enabled = get_setting("gsheet_sync_enabled", "0") == "1"

    if not sync_url or (not sync_enabled and not force):
        return {"ran": False, "ok": False, "msg": "Sinkronisasi tidak aktif."}

    cooldown_sec = int(get_setting("gsheet_sync_cooldown", "20") or "20")
    now_ts = time.time()
    last_check_ts = st.session_state.get("last_sync_check_ts", 0.0)

    if not force and (now_ts - last_check_ts) < cooldown_sec:
        return {"ran": False, "ok": True, "msg": "Menunggu interval cek berikutnya."}

    st.session_state["last_sync_check_ts"] = now_ts

    raw_bytes, err_dl = unduh_bytes_dari_link(sync_url)
    if err_dl:
        set_setting("gsheet_last_status", f"Gagal: {err_dl}")
        return {"ran": True, "ok": False, "msg": err_dl}

    with get_connection() as conn:
        df_db_now = pd.read_sql_query("SELECT * FROM nilai_to", conn)

    df_siap, err_parse, fmt_detected, _ = parse_bytes_spreadsheet(
        raw_bytes=raw_bytes,
        filename="google_sync.xlsx",
        existing_df=df_db_now,
        pertahankan_id=False
    )
    if err_parse or df_siap is None:
        msg_e = err_parse or "Gagal memproses data dari tautan."
        set_setting("gsheet_last_status", f"Gagal: {msg_e}")
        return {"ran": True, "ok": False, "msg": msg_e}

    payload_hash = hashlib.sha256(df_siap.to_csv(index=False).encode("utf-8")).hexdigest()
    prev_hash = get_setting("gsheet_last_hash", "")

    waktu_str = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    if not force and payload_hash == prev_hash and not df_db_now.empty:
        set_setting("gsheet_last_sync_time", waktu_str)
        set_setting("gsheet_last_status", f"Tersinkron ({fmt_detected}) — Data sudah mutakhir")
        return {"ran": True, "ok": True, "inserted": 0, "updated": 0, "msg": "Data sudah mutakhir."}

    jml_baru, jml_ubah, _ = simpan_batch_nilai_to(df_siap, "Perbarui jika NIS / Nama + Seri TO sudah ada (Upsert)")
    set_setting("gsheet_last_hash", payload_hash)
    set_setting("gsheet_last_sync_time", waktu_str)
    set_setting(
        "gsheet_last_status",
        f"Berhasil ({fmt_detected}): +{jml_baru} data baru, {jml_ubah} data diperbarui"
    )
    return {
        "ran": True,
        "ok": True,
        "inserted": jml_baru,
        "updated": jml_ubah,
        "format": fmt_detected,
        "msg": f"Sinkronisasi selesai: +{jml_baru} data baru, {jml_ubah} data diperbarui."
    }

# ==========================================
# HELPER VISUALISASI PLOTLY & ZONA WARNA SKOR
# ==========================================
def terapkan_gaya_plotly(fig, height: int = 340, is_pie: bool = False):
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="#F5FAFF",
        plot_bgcolor="#FFFFFF" if not is_pie else "#F5FAFF",
        font=dict(family="Inter, sans-serif", color="#1E293B", size=12),
        title_font=dict(size=15, color="#0F172A"),
        height=height,
        legend=dict(
            bgcolor="rgba(255, 255, 255, 0.92)",
            bordercolor="#CBE2F8",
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
        fig.update_layout(margin=dict(t=46, b=28, l=22, r=24))
        fig.update_xaxes(
            showgrid=True,
            gridcolor="rgba(148, 163, 184, 0.22)",
            linecolor="#94A3B8",
            linewidth=1,
            mirror=True,
            tickfont=dict(color="#334155")
        )
        fig.update_yaxes(
            showgrid=True,
            gridcolor="rgba(148, 163, 184, 0.30)",
            zerolinecolor="#94A3B8",
            linecolor="#94A3B8",
            linewidth=1,
            mirror=True,
            tickfont=dict(color="#334155")
        )
    return fig

def terapkan_zona_skor_grafik(fig, y_values, mode_skala: str = "dinamis"):
    """Mewarnai latar area grafik garis per rentang skor skala 50 (< 400 merah, 550-599 biru, dst.) seperti pie chart."""
    vals = [float(v) for v in y_values if pd.notna(v)]

    if mode_skala == "penuh":
        y_min, y_max = 0, 900
    else:
        if not vals:
            y_min, y_max = 0, 850
        else:
            raw_min = min(vals)
            raw_max = max(vals)
            y_min = max(0, int((raw_min - 30) // 50) * 50)
            y_max = min(1000, int(((raw_max + 40 + 49) // 50)) * 50)
            if y_max - y_min < 150:
                pad = (150 - (y_max - y_min)) // 2
                y_min = max(0, int((y_min - pad) // 50) * 50)
                y_max = min(1000, y_min + 150)

    for label_zona, z_low, z_high, warna_hex in ZONA_SKOR_GRAFIK:
        band_y0 = max(y_min, z_low)
        band_y1 = min(y_max, z_high)
        if band_y1 > band_y0:
            fig.add_hrect(
                y0=band_y0,
                y1=band_y1,
                fillcolor=warna_hex,
                opacity=0.14,
                line_width=0,
                layer="below"
            )
            if (band_y1 - band_y0) >= 25:
                fig.add_annotation(
                    x=0.996,
                    y=(band_y0 + band_y1) / 2.0,
                    xref="paper",
                    yref="y",
                    text=f"<b>{label_zona}</b>",
                    showarrow=False,
                    xanchor="right",
                    yanchor="middle",
                    font=dict(size=10, color=warna_hex),
                    bgcolor="rgba(255, 255, 255, 0.78)",
                    bordercolor=warna_hex,
                    borderwidth=0.6,
                    borderpad=2
                )

    fig.update_yaxes(range=[y_min, y_max], dtick=50)
    return fig

def render_legenda_zona_warna():
    chips = []
    for kat in reversed(URUTAN_KATEGORI):
        warna = WARNA_KATEGORI[kat]
        chips.append(
            f"<span class='zone-chip'>"
            f"<span class='zone-dot' style='background:{warna};'></span>"
            f"{html.escape(kat)}"
            f"</span>"
        )
    st.markdown(
        f"<div class='zone-legend-bar'>"
        f"<span style='font-size:0.76rem; font-weight:700; color:#0F172A; margin-right:4px;'>🎨 Zona Warna Skor:</span>"
        f"{''.join(chips)}"
        f"</div>",
        unsafe_allow_html=True
    )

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

# --- HELPER KEAMANAN, SESI PERSISTEN & DATABASE ---
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

def get_connection():
    return sqlite3.connect("database_to.db", timeout=15, check_same_thread=False)

def init_db():
    """Menginisialisasi tabel database dalam kondisi polosan (0 data nilai TO) siap diisi sendiri."""
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                email TEXT PRIMARY KEY,
                password TEXT NOT NULL,
                role TEXT CHECK(role IN ('admin', 'pelihat')) NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_sessions (
                token TEXT PRIMARY KEY,
                email TEXT NOT NULL,
                role TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS nilai_to (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nis TEXT NOT NULL,
                nama TEXT NOT NULL,
                kategori TEXT CHECK(kategori IN ('Internal', 'Eksternal')) NOT NULL,
                nama_to TEXT NOT NULL,
                tanggal DATE NOT NULL,
                utbk_pu REAL DEFAULT 0,
                utbk_pk REAL DEFAULT 0,
                utbk_ppu REAL DEFAULT 0,
                utbk_pbm REAL DEFAULT 0,
                utbk_lit_indo REAL DEFAULT 0,
                utbk_lit_ing REAL DEFAULT 0,
                utbk_pm REAL DEFAULT 0,
                total_utbk REAL DEFAULT 0
            )
        """)

        cursor.execute("INSERT OR IGNORE INTO users VALUES (?, ?, 'admin')", ('fawwaz.i.azzaka', hash_password('admin123')))
        cursor.execute("INSERT OR IGNORE INTO users VALUES (?, ?, 'pelihat')", ('pelihat@gmail.com', hash_password('user123')))

        conn.commit()

def create_session_token(email: str, role: str) -> str:
    token = secrets.token_urlsafe(24)
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO user_sessions (token, email, role, created_at) VALUES (?, ?, ?, ?)",
            (token, email, role, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        conn.commit()
    return token

def get_session_by_token(token: str) -> tuple[str, str] | None:
    if not token:
        return None
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT email, role FROM user_sessions WHERE token=?", (token,))
        row = cursor.fetchone()
    return (row[0], row[1]) if row else None

def delete_session_token(token: str):
    if not token:
        return
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM user_sessions WHERE token=?", (token,))
        conn.commit()

init_db()

# --- JALANKAN AUTO-SYNC OTOMATIS JIKA TAUTAN GOOGLE SHEETS / DRIVE TERHUBUNG ---
sync_result = jalankan_sinkronisasi_link(force=False)

# --- MANAJEMEN SESI (PEMULIHAN OTOMATIS SAAT RELOAD HALAMAN) ---
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.role = "pelihat"
    st.session_state.email = "Pelihat (Publik)"
    st.session_state.session_token = ""

    raw_q_token = st.query_params.get("session", "")
    if isinstance(raw_q_token, list):
        raw_q_token = raw_q_token[0] if raw_q_token else ""
    if raw_q_token:
        restored = get_session_by_token(raw_q_token)
        if restored:
            st.session_state.logged_in = True
            st.session_state.email = restored[0]
            st.session_state.role = restored[1]
            st.session_state.session_token = raw_q_token
        else:
            try:
                del st.query_params["session"]
            except Exception:
                pass

def login(email_input, password_input):
    email_clean = email_input.strip().lower()
    hashed_input = hash_password(password_input)

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT role, password FROM users WHERE LOWER(email)=?", (email_clean,))
        user = cursor.fetchone()

    if user and (user[1] == hashed_input or user[1] == password_input):
        token = create_session_token(email_clean, user[0])
        st.session_state.logged_in = True
        st.session_state.role = user[0]
        st.session_state.email = email_clean
        st.session_state.session_token = token
        st.query_params["session"] = token
        st.rerun()
    else:
        st.sidebar.error("❌ Email atau password salah!")

def logout():
    tok = st.session_state.get("session_token", "")
    if tok:
        delete_session_token(tok)
    try:
        if "session" in st.query_params:
            del st.query_params["session"]
    except Exception:
        pass
    st.session_state.logged_in = False
    st.session_state.role = "pelihat"
    st.session_state.email = "Pelihat (Publik)"
    st.session_state.session_token = ""
    st.rerun()

# --- SIDEBAR: STATUS AKSES, RELOAD INTERNAL & LOGIN ADMIN OPSIONAL ---
st.sidebar.markdown("## 🎓 Portal Evaluasi UTBK")
if st.session_state.logged_in:
    st.sidebar.success(f"👤 **{st.session_state.email}** (`{st.session_state.role.upper()}`)")
    sb_c1, sb_c2 = st.sidebar.columns(2)
    with sb_c1:
        if st.button("🔄 Reload", use_container_width=True, help="Muat ulang internal tanpa logout"):
            st.session_state["last_sync_check_ts"] = 0.0
            st.toast("Halaman dimuat ulang secara internal!", icon="🔄")
            st.rerun()
    with sb_c2:
        if st.button("Logout 🚪", use_container_width=True):
            logout()
else:
    st.sidebar.info("👁️ Mode: **Pelihat (Publik)**")
    if st.sidebar.button("🔄 Reload Internal", use_container_width=True, help="Muat ulang data terbaru"):
        st.session_state["last_sync_check_ts"] = 0.0
        st.toast("Data berhasil dimuat ulang!", icon="🔄")
        st.rerun()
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
            <h1 class="dashboard-title">📈 Dashboard Rekap & Analisis Nilai Try Out UTBK</h1>
            <p class="dashboard-subtitle">Visualisasi distribusi capaian skor skala 50, perbandingan antar TO, perhitungan menuju target UTBK, tren 7 sub-tes, serta unduh laporan PDF.</p>
        </div>
    """, unsafe_allow_html=True)

    saved_sync_url = get_setting("gsheet_sync_url", "")
    is_sync_active = get_setting("gsheet_sync_enabled", "0") == "1" and bool(saved_sync_url)

    if is_sync_active:
        with st.container(border=True):
            sc1, sc2 = st.columns([3.2, 1.0])
            with sc1:
                last_t = get_setting("gsheet_last_sync_time", "-")
                last_s = get_setting("gsheet_last_status", "Aktif")
                st.markdown(
                    f"<span class='sync-pill-active'>🟢 Auto-Sync Google Sheets Aktif</span> &nbsp; "
                    f"<span style='font-size:0.84rem; color:#475569;'>Terakhir cek: <b>{html.escape(last_t)}</b> &bull; {html.escape(last_s)}</span>",
                    unsafe_allow_html=True
                )
            with sc2:
                if st.button("🔄 Sinkronkan Sekarang", use_container_width=True, key="dash_manual_sync"):
                    with st.spinner("Mengambil perubahan terbaru dari Google Sheets..."):
                        res_now = jalankan_sinkronisasi_link(force=True)
                    if res_now.get("ok"):
                        st.toast(res_now.get("msg", "Sinkronisasi selesai!"), icon="✅")
                        st.rerun()
                    else:
                        st.error(res_now.get("msg", "Gagal sinkronisasi."))

    with get_connection() as conn:
        df = pd.read_sql_query("""
            SELECT
                id, nis, nama, kategori, nama_to, tanggal,
                utbk_pu, utbk_pk, utbk_ppu, utbk_pbm,
                utbk_lit_indo, utbk_lit_ing, utbk_pm, total_utbk
            FROM nilai_to
            ORDER BY tanggal ASC, id ASC
        """, conn)

    if not df.empty:
        df_dbl_check, ids_dbl_check = deteksi_data_double_db(df)
        if not df_dbl_check.empty:
            st.warning(
                f"⚠️ Terdeteksi **{len(ids_dbl_check)} baris data double (duplikat)** di dalam database! "
                "Buka menu **✏️ Edit / Hapus Data TO (Admin) → Tab 🔍 Deteksi & Bersihkan Data Double** untuk membersihkan dalam satu klik."
            )

    if df.empty:
        st.markdown("""
            <div class="empty-state-box">
                <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">📭</div>
                <div class="empty-state-title">Database Nilai TO Masih Kosong (Polosan)</div>
                <div class="empty-state-desc">
                    Sistem siap digunakan. Silakan login sebagai <b>Admin</b> melalui panel kiri (<b>🔐 Login Admin</b>),
                    lalu masuk ke menu <b>➕ Tambah Data TO (Admin)</b> untuk menghubungkan tautan <b>Google Sheets</b>,
                    mengunggah file <b>Excel (.xlsx)</b>, atau menginput data nilai secara manual.
                </div>
            </div>
        """, unsafe_allow_html=True)
    else:
        with st.container(border=True):
            f_row1_c1, f_row1_c2, f_row1_c3 = st.columns(3)
            with f_row1_c1:
                sel_jenis_to = st.selectbox(
                    "Filter Jenis TO (Reguler / Premium)",
                    ["Semua Jenis TO", "Reguler Saja", "Premium Saja"],
                    key="filter_jenis_to_reg_prem"
                )
            with f_row1_c2:
                kategori_opt = ["Semua"] + sorted(df['kategori'].unique().tolist())
                sel_kategori = st.selectbox("Filter Kategori TO", kategori_opt)
            with f_row1_c3:
                siswa_opt = ["Semua Siswa"] + sorted(df['nama'].unique().tolist())
                sel_siswa = st.selectbox("Filter Nama Siswa", siswa_opt)

            df_pre_to = df.copy()
            if sel_jenis_to == "Reguler Saja":
                df_pre_to = df_pre_to[
                    df_pre_to['nama_to'].str.lower().str.contains("reguler", na=False)
                    | df_pre_to['kategori'].str.lower().str.contains("reguler", na=False)
                ]
            elif sel_jenis_to == "Premium Saja":
                df_pre_to = df_pre_to[
                    df_pre_to['nama_to'].str.lower().str.contains("premium", na=False)
                    | df_pre_to['kategori'].str.lower().str.contains("premium", na=False)
                ]

            opsi_seri_to_tersedia = (
                df_pre_to.sort_values(['tanggal', 'id'])['nama_to'].drop_duplicates().tolist()
            )

            f_row2_c1, f_row2_c2 = st.columns([1, 2])
            with f_row2_c1:
                nis_opt = ["Semua NIS"] + sorted(df['nis'].unique().tolist())
                sel_nis = st.selectbox("Filter NIS", nis_opt)
            with f_row2_c2:
                sel_multi_to = st.multiselect(
                    "Filter Pilih 2 atau Beberapa Seri TO (Contoh: TO 1, TO 3, TO 4)",
                    options=opsi_seri_to_tersedia,
                    default=[],
                    placeholder="Semua Seri TO terpilih — klik di sini untuk memilih beberapa TO tertentu...",
                    key="filter_multi_seri_to"
                )

        filtered_df = df_pre_to.copy()
        if sel_multi_to:
            filtered_df = filtered_df[filtered_df['nama_to'].isin(sel_multi_to)]
        if sel_kategori != "Semua":
            filtered_df = filtered_df[filtered_df['kategori'] == sel_kategori]
        if sel_siswa != "Semua Siswa":
            filtered_df = filtered_df[filtered_df['nama'] == sel_siswa]
        if sel_nis != "Semua NIS":
            filtered_df = filtered_df[filtered_df['nis'] == sel_nis]

        if filtered_df.empty:
            st.info("Tidak ada data yang cocok dengan kombinasi filter yang dipilih.")
            st.stop()

        urutan_to = filtered_df.sort_values(['tanggal', 'id'])['nama_to'].drop_duplicates().tolist()
        show_labels = sel_siswa != "Semua Siswa"

        utbk_labels = {
            'utbk_pu': 'Penalaran Umum (PU)',
            'utbk_pk': 'Penget. Kuantitatif (PK)',
            'utbk_ppu': 'PPU',
            'utbk_pbm': 'PBM',
            'utbk_lit_indo': 'Literasi B. Indo',
            'utbk_lit_ing': 'Literasi B. Ing',
            'utbk_pm': 'Penalaran Math (PM)'
        }

        saved_target_default = float(get_setting("utbk_target_score", "750.0") or "750.0")

        st.write("")
        with st.container(border=True):
            pdf_c1, pdf_c2, pdf_c3 = st.columns([2.2, 1.3, 1.5])
            with pdf_c1:
                st.markdown("##### 📄 Export Laporan Evaluasi UTBK (PDF)")
                st.caption("Memuat diagram utama, rincian 7 sub-tes UTBK, perbandingan antar TO, target UTBK, grafik tren, serta rekap peringkat.")
            with pdf_c2:
                sel_to_pdf = st.selectbox(
                    "Cakupan Seri TO pada PDF",
                    ["Semua TO Terpilih"] + urutan_to,
                    key="pdf_to_scope"
                )
            with pdf_c3:
                st.write("")
                skor_checksum = round(float(filtered_df['total_utbk'].sum()), 2)
                current_target_for_pdf = float(st.session_state.get("input_target_utbk_val", saved_target_default))
                current_pdf_key = (
                    f"{sel_jenis_to}|{','.join(sel_multi_to)}|{sel_kategori}|"
                    f"{sel_siswa}|{sel_nis}|{sel_to_pdf}|{len(filtered_df)}|{skor_checksum}|{current_target_for_pdf}"
                )
                if st.button("🖨️ Susun Laporan PDF UTBK", use_container_width=True):
                    with st.spinner("Menyusun diagram UTBK, perbandingan TO, target, dan tabel..."):
                        pdf_bytes = generate_laporan_utbk_pdf(
                            filtered_df=filtered_df,
                            sel_kategori=f"{sel_kategori} ({sel_jenis_to})",
                            sel_siswa=sel_siswa,
                            sel_nis=sel_nis,
                            sel_to_fokus=sel_to_pdf,
                            utbk_labels=utbk_labels,
                            target_skor=current_target_for_pdf
                        )
                        slug_nama = re.sub(r"[^a-zA-Z0-9]+", "_", sel_siswa.lower()).strip("_")
                        st.session_state["ready_pdf_key"] = current_pdf_key
                        st.session_state["ready_pdf_bytes"] = pdf_bytes
                        st.session_state["ready_pdf_name"] = f"laporan_utbk_{slug_nama}_{date.today()}.pdf"

                if (
                    "ready_pdf_bytes" in st.session_state
                    and st.session_state.get("ready_pdf_key") == current_pdf_key
                ):
                    st.download_button(
                        label="⬇️ Unduh Laporan PDF UTBK (.pdf)",
                        data=st.session_state["ready_pdf_bytes"],
                        file_name=st.session_state["ready_pdf_name"],
                        mime="application/pdf",
                        type="primary",
                        use_container_width=True
                    )

        st.write("")
        tab_diagram, tab_evaluasi, tab_utbk, tab_data = st.tabs([
            "🎯 Diagram",
            "⚖️ Perbandingan TO & Target",
            "📊 Grafik Perkembangan UTBK",
            "📋 Tabel Data Lengkap"
        ])

        with tab_diagram:
            st.write("")
            opsi_subtes_pie = {
                "Total / Rata-rata UTBK": "total_utbk",
                **{v: k for k, v in utbk_labels.items()}
            }

            pc1, pc2 = st.columns(2)
            with pc1:
                sel_to_pie = st.selectbox("Fokus Seri TO pada Diagram", ["Semua TO Terpilih"] + urutan_to, key="pie_to_filter")
            with pc2:
                mode_tampilan_pie = st.selectbox(
                    "Pilih Sub-tes / Mode Tampilan",
                    ["Semua Sub-tes UTBK (Grid 7 Sub-tes)"] + list(opsi_subtes_pie.keys()),
                    key="pie_subtest_filter"
                )

            df_capai = filtered_df.copy()
            if sel_to_pie != "Semua TO Terpilih":
                df_capai = df_capai[df_capai['nama_to'] == sel_to_pie]

            label_seri_aktif = (
                ", ".join(urutan_to) if sel_to_pie == "Semua TO Terpilih" else sel_to_pie
            )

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
                                    Seri Aktif: <b style="color:#0F172A;">{html.escape(label_seri_aktif)}</b> &bull; Sampel: <b style="color:#0F172A;">{len(df_capai)} record</b> &bull; Interval Skala 50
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
                    st.markdown(f"#### 🧩 Rincian Diagram 7 Sub-tes UTBK (Skala 50) — `{label_seri_aktif}`")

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
                                title=f"Distribusi Skala 50: {mode_tampilan_pie} ({label_seri_aktif})"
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

        # ==========================================
        # TAB BARU: PERBANDINGAN TO SEBELUMNYA & PERHITUNGAN MENUJU TARGET
        # ==========================================
        with tab_evaluasi:
            st.write("")
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div style="
                        background: linear-gradient(90deg, #E0F2FE 0%, #EEF2FF 60%, #F8FAFC 100%);
                        border-left: 4px solid #0284C7;
                        padding: 12px 18px;
                        border-radius: 10px;
                        margin-bottom: 14px;
                    ">
                        <span style="font-size: 1.15rem; font-weight: 700; color: #0F172A;">⚖️ Evaluasi Perbandingan Antar TO & Perhitungan Menuju Target UTBK</span><br>
                        <span style="font-size: 0.86rem; color: #475569;">
                            Subjek Aktif: <b style="color:#0F172A;">{html.escape(sel_siswa)}</b> &bull; Total Seri TO Tersedia: <b style="color:#0F172A;">{len(urutan_to)} seri</b>
                        </span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                ev_c1, ev_c2, ev_c3, ev_c4 = st.columns([1.3, 1.4, 1.0, 1.0])
                with ev_c1:
                    idx_default_eval = len(urutan_to) - 1
                    sel_to_eval = st.selectbox(
                        "1. Seri TO Evaluasi (Utama)",
                        options=urutan_to,
                        index=idx_default_eval,
                        key="eval_to_utama"
                    )

                idx_eval_pos = urutan_to.index(sel_to_eval)
                to_sebelumnya_list = urutan_to[:idx_eval_pos]
                opsi_pembanding = []
                if len(to_sebelumnya_list) > 0:
                    opsi_pembanding.append("Rata-rata Semua TO Sebelumnya")
                    opsi_pembanding.extend(reversed(to_sebelumnya_list))
                lainnya_list = [t for t in urutan_to if t != sel_to_eval and t not in to_sebelumnya_list]
                opsi_pembanding.extend(lainnya_list)

                with ev_c2:
                    if opsi_pembanding:
                        # Default ke TO tepat sebelum sel_to_eval jika ada
                        default_idx_cmp = 1 if (len(to_sebelumnya_list) >= 1 and len(opsi_pembanding) > 1) else 0
                        sel_to_pembanding = st.selectbox(
                            "2. Seri TO Pembanding (Sebelumnya)",
                            options=opsi_pembanding,
                            index=default_idx_cmp,
                            key="eval_to_pembanding"
                        )
                    else:
                        sel_to_pembanding = None
                        st.selectbox(
                            "2. Seri TO Pembanding (Sebelumnya)",
                            options=["(Baru tersedia 1 seri TO)"],
                            disabled=True,
                            key="eval_to_pembanding_empty"
                        )

                with ev_c3:
                    target_utbk_val = st.number_input(
                        "3. Target Skor UTBK",
                        min_value=400.0,
                        max_value=1000.0,
                        value=saved_target_default,
                        step=5.0,
                        key="input_target_utbk_val"
                    )
                    if round(float(target_utbk_val), 2) != round(saved_target_default, 2):
                        set_setting("utbk_target_score", str(round(float(target_utbk_val), 2)))

                with ev_c4:
                    sisa_to_target = st.number_input(
                        "4. Sisa Seri TO",
                        min_value=1,
                        max_value=20,
                        value=3,
                        step=1,
                        help="Perkiraan jumlah Try Out tersisa sebelum hari-H UTBK",
                        key="input_sisa_to_target"
                    )

            df_eval_cur = filtered_df[filtered_df["nama_to"] == sel_to_eval].copy()
            skor_eval_mean = float(df_eval_cur["total_utbk"].mean())

            has_comparison = sel_to_pembanding is not None and len(urutan_to) >= 2
            if has_comparison:
                if sel_to_pembanding == "Rata-rata Semua TO Sebelumnya":
                    df_eval_base = filtered_df[filtered_df["nama_to"].isin(to_sebelumnya_list)].copy()
                    label_base = f"Rata-rata {len(to_sebelumnya_list)} TO Sebelumnya"
                else:
                    df_eval_base = filtered_df[filtered_df["nama_to"] == sel_to_pembanding].copy()
                    label_base = sel_to_pembanding
                skor_base_mean = float(df_eval_base["total_utbk"].mean())
                delta_utama = skor_eval_mean - skor_base_mean
                pct_utama = (delta_utama / skor_base_mean * 100.0) if skor_base_mean > 0 else 0.0
            else:
                df_eval_base = pd.DataFrame()
                label_base = "-"
                skor_base_mean = skor_eval_mean
                delta_utama = 0.0
                pct_utama = 0.0

            # Hitung laju pertumbuhan historis rata-rata per seri TO sampai sel_to_eval
            urutan_sampai_eval = urutan_to[:idx_eval_pos + 1]
            seri_means_hist = [
                float(filtered_df[filtered_df["nama_to"] == t]["total_utbk"].mean())
                for t in urutan_sampai_eval
            ]
            if len(seri_means_hist) >= 2:
                avg_growth_per_to = (seri_means_hist[-1] - seri_means_hist[0]) / (len(seri_means_hist) - 1)
            else:
                avg_growth_per_to = 0.0

            # Analisis per sub-tes (Evaluasi vs Pembanding vs Target)
            komparasi_rows = []
            sub_deltas = []
            for col_db, label_sub in utbk_labels.items():
                v_cur = float(df_eval_cur[col_db].mean())
                v_base = float(df_eval_base[col_db].mean()) if has_comparison and not df_eval_base.empty else v_cur
                d_sub = v_cur - v_base
                p_sub = (d_sub / v_base * 100.0) if (has_comparison and v_base > 0) else 0.0
                gap_sub = target_utbk_val - v_cur
                req_per_to_sub = max(0.0, gap_sub) / float(sisa_to_target)

                if not has_comparison:
                    st_eval = "📌 Baseline"
                elif d_sub >= 15:
                    st_eval = "🚀 Naik Signifikan"
                elif d_sub > 0.01:
                    st_eval = "📈 Meningkat"
                elif abs(d_sub) <= 0.01:
                    st_eval = "➖ Stagnan"
                else:
                    st_eval = "⚠️ Turun"

                sub_deltas.append((label_sub, col_db, v_cur, v_base, d_sub, gap_sub))
                komparasi_rows.append({
                    "Sub-tes / Komponen": label_sub,
                    f"Pembanding ({label_base})": round(v_base, 2) if has_comparison else "-",
                    f"Evaluasi ({sel_to_eval})": round(v_cur, 2),
                    "Selisih (Delta)": f"{d_sub:+.2f}" if has_comparison else "-",
                    "Perubahan (%)": f"{p_sub:+.1f}%" if has_comparison else "-",
                    "Target": round(float(target_utbk_val), 2),
                    "Gap Target": f"{gap_sub:+.2f}" if gap_sub <= 0 else f"-{gap_sub:.2f}",
                    "Wajib / Sisa TO": f"+{req_per_to_sub:.2f}" if gap_sub > 0 else "0 (Tercapai)",
                    "Status": st_eval
                })

            # Tambahkan baris total rata-rata UTBK di bagian atas tabel
            gap_utama = target_utbk_val - skor_eval_mean
            req_per_to_utama = max(0.0, gap_utama) / float(sisa_to_target)
            row_total_eval = {
                "Sub-tes / Komponen": "⭐ RATA-RATA SKOR UTBK",
                f"Pembanding ({label_base})": round(skor_base_mean, 2) if has_comparison else "-",
                f"Evaluasi ({sel_to_eval})": round(skor_eval_mean, 2),
                "Selisih (Delta)": f"{delta_utama:+.2f}" if has_comparison else "-",
                "Perubahan (%)": f"{pct_utama:+.1f}%" if has_comparison else "-",
                "Target": round(float(target_utbk_val), 2),
                "Gap Target": f"{abs(gap_utama):.2f} (Surplus)" if gap_utama <= 0 else f"-{gap_utama:.2f}",
                "Wajib / Sisa TO": f"+{req_per_to_utama:.2f}" if gap_utama > 0 else "0 (Tercapai)",
                "Status": (
                    "📌 Baseline" if not has_comparison
                    else ("📈 Meningkat" if delta_utama > 0 else ("⚠️ Turun" if delta_utama < 0 else "➖ Stagnan"))
                )
            }
            df_tabel_komparasi = pd.DataFrame([row_total_eval] + komparasi_rows)

            st.write("")
            # --- BAGIAN A: KARTU KPI PERBANDINGAN TO ---
            st.markdown(f"#### 1️⃣ Ringkasan Perbandingan: `{sel_to_eval}` vs `{label_base}`")
            ek1, ek2, ek3, ek4 = st.columns(4)

            with ek1:
                warna_delta = "#059669" if delta_utama > 0 else ("#E11D48" if delta_utama < 0 else "#64748B")
                sub_delta_txt = (
                    f"{delta_utama:+.2f} poin ({pct_utama:+.1f}%) dari {skor_base_mean:.2f}"
                    if has_comparison else "Belum ada TO pembanding"
                )
                st.markdown(f"""
                    <div class="kpi-card">
                        <div class="kpi-label">Skor {html.escape(sel_to_eval)}</div>
                        <div class="kpi-value" style="color:#0284C7;">{skor_eval_mean:.2f}</div>
                        <div class="kpi-sub" style="color:{warna_delta};">{html.escape(sub_delta_txt)}</div>
                    </div>
                """, unsafe_allow_html=True)

            with ek2:
                warna_growth = "#059669" if avg_growth_per_to > 0 else ("#E11D48" if avg_growth_per_to < 0 else "#64748B")
                st.markdown(f"""
                    <div class="kpi-card">
                        <div class="kpi-label">Laju Kenaikan Historis</div>
                        <div class="kpi-value" style="color:{warna_growth};">{avg_growth_per_to:+.2f} <span style="font-size:0.85rem; font-weight:600;">/ TO</span></div>
                        <div class="kpi-sub" style="color:#64748B;">Rata-rata lintas {len(urutan_sampai_eval)} seri TO</div>
                    </div>
                """, unsafe_allow_html=True)

            best_sub_item = max(sub_deltas, key=lambda x: x[4]) if has_comparison else max(sub_deltas, key=lambda x: x[2])
            worst_sub_item = min(sub_deltas, key=lambda x: x[4]) if has_comparison else min(sub_deltas, key=lambda x: x[2])

            with ek3:
                if has_comparison:
                    st.markdown(f"""
                        <div class="kpi-card">
                            <div class="kpi-label">Lonjakan Sub-tes Tertinggi</div>
                            <div class="kpi-value" style="color:#059669; font-size:1.15rem;">{html.escape(best_sub_item[0])}</div>
                            <div class="kpi-sub">{best_sub_item[4]:+.2f} poin ({best_sub_item[3]:.1f} → {best_sub_item[2]:.1f})</div>
                        </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown(f"""
                        <div class="kpi-card">
                            <div class="kpi-label">Sub-tes Terkuat</div>
                            <div class="kpi-value" style="color:#059669; font-size:1.15rem;">{html.escape(best_sub_item[0])}</div>
                            <div class="kpi-sub">Skor: {best_sub_item[2]:.2f}</div>
                        </div>
                    """, unsafe_allow_html=True)

            with ek4:
                if has_comparison:
                    w_col_4 = "#E11D48" if worst_sub_item[4] < 0 else "#D97706"
                    st.markdown(f"""
                        <div class="kpi-card">
                            <div class="kpi-label">Sub-tes Perlu Perhatian</div>
                            <div class="kpi-value" style="color:{w_col_4}; font-size:1.15rem;">{html.escape(worst_sub_item[0])}</div>
                            <div class="kpi-sub" style="color:{w_col_4};">{worst_sub_item[4]:+.2f} poin ({worst_sub_item[3]:.1f} → {worst_sub_item[2]:.1f})</div>
                        </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown(f"""
                        <div class="kpi-card">
                            <div class="kpi-label">Sub-tes Terendah</div>
                            <div class="kpi-value" style="color:#D97706; font-size:1.15rem;">{html.escape(worst_sub_item[0])}</div>
                            <div class="kpi-sub" style="color:#D97706;">Skor: {worst_sub_item[2]:.2f}</div>
                        </div>
                    """, unsafe_allow_html=True)

            st.write("")
            # --- BAGIAN B: PERHITUNGAN & PROYEKSI MENUJU TARGET ---
            st.markdown(f"#### 2️⃣ Perhitungan & Proyeksi Menuju Target UTBK (`{target_utbk_val:g}`)")
            with st.container(border=True):
                pct_pencapaian = min(100.0, max(0.0, (skor_eval_mean / target_utbk_val * 100.0) if target_utbk_val > 0 else 0.0))
                bar_color = "#059669" if gap_utama <= 0 else ("#0284C7" if pct_pencapaian >= 85 else "#F59E0B")

                if gap_utama <= 0:
                    status_banner_txt = f"🎉 Target {target_utbk_val:g} Sudah Tercapai! (Surplus +{abs(gap_utama):.2f} poin)"
                    estimasi_txt = "Target terlampaui pada seri evaluasi ini"
                else:
                    status_banner_txt = f"🎯 Kurang {gap_utama:.2f} poin lagi menuju Target {target_utbk_val:g} ({pct_pencapaian:.1f}% tercapai)"
                    if avg_growth_per_to > 0.05:
                        est_seri = math.ceil(gap_utama / avg_growth_per_to)
                        estimasi_txt = f"± {est_seri} seri TO lagi (dengan laju historis {avg_growth_per_to:+.2f} poin/TO)"
                    elif has_comparison:
                        estimasi_txt = "Laju historis belum positif — perlu akselerasi sub-tes prioritas"
                    else:
                        estimasi_txt = "Butuh minimal 2 seri TO untuk proyeksi laju otomatis"

                st.markdown(
                    f"""
                    <div class="target-progress-wrap">
                        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px;">
                            <span style="font-weight:700; font-size:0.95rem; color:#0F172A;">{html.escape(status_banner_txt)}</span>
                            <span style="font-weight:700; font-size:0.85rem; color:#0369A1;">Skor Saat Ini: {skor_eval_mean:.2f} / {target_utbk_val:g}</span>
                        </div>
                        <div class="target-progress-track">
                            <div class="target-progress-fill" style="width:{pct_pencapaian:.1f}%; background:{bar_color};"></div>
                        </div>
                        <div style="display:flex; justify-content:space-between; font-size:0.78rem; color:#475569; flex-wrap:wrap; gap:6px;">
                            <span>Progres Capaian: <b>{pct_pencapaian:.1f}%</b></span>
                            <span>Estimasi Waktu Tercapai: <b>{html.escape(estimasi_txt)}</b></span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                tk1, tk2, tk3, tk4 = st.columns(4)
                with tk1:
                    st.markdown(f"""
                        <div class="kpi-card">
                            <div class="kpi-label">Gap / Selisih ke Target</div>
                            <div class="kpi-value" style="color:{'#059669' if gap_utama <= 0 else '#E11D48'};">
                                {'0.00' if gap_utama <= 0 else f'-{gap_utama:.2f}'}
                            </div>
                            <div class="kpi-sub" style="color:#64748B;">
                                {'Surplus +' + f'{abs(gap_utama):.2f}' if gap_utama <= 0 else 'Poin yang harus dikejar'}
                            </div>
                        </div>
                    """, unsafe_allow_html=True)
                with tk2:
                    st.markdown(f"""
                        <div class="kpi-card">
                            <div class="kpi-label">Target Kenaikan / Sisa TO</div>
                            <div class="kpi-value" style="color:#0284C7;">+{req_per_to_utama:.2f}</div>
                            <div class="kpi-sub" style="color:#64748B;">Rata-rata wajib per TO ({sisa_to_target} TO)</div>
                        </div>
                    """, unsafe_allow_html=True)
                with tk3:
                    total_poin_subtes_kurang = sum(max(0.0, x[5]) for x in sub_deltas)
                    st.markdown(f"""
                        <div class="kpi-card">
                            <div class="kpi-label">Akumulasi Gap 7 Sub-tes</div>
                            <div class="kpi-value" style="color:#6366F1;">{total_poin_subtes_kurang:.1f}</div>
                            <div class="kpi-sub" style="color:#64748B;">Total defisit poin lintas 7 sub-tes</div>
                        </div>
                    """, unsafe_allow_html=True)
                with tk4:
                    sub_terjauh = max(sub_deltas, key=lambda x: x[5])
                    st.markdown(f"""
                        <div class="kpi-card">
                            <div class="kpi-label">Prioritas Utama Penguatan</div>
                            <div class="kpi-value" style="color:#D97706; font-size:1.15rem;">{html.escape(sub_terjauh[0])}</div>
                            <div class="kpi-sub" style="color:#D97706;">
                                {'Sudah di atas target' if sub_terjauh[5] <= 0 else f'Gap -{sub_terjauh[5]:.2f} poin dari {target_utbk_val:g}'}
                            </div>
                        </div>
                    """, unsafe_allow_html=True)

            st.write("")
            # --- GRAFIK KOMPARASI & TABEL DETAIL ---
            col_cmp_chart, col_cmp_tbl = st.columns([1.15, 1.35])
            with col_cmp_chart:
                with st.container(border=True):
                    st.markdown("##### 📊 Grafik Perbandingan Sub-tes vs Target")
                    fig_cmp = go.Figure()
                    sub_names_short = [utbk_labels[c] for c in SUB_UTBK_COLS]
                    vals_cur_list = [float(df_eval_cur[c].mean()) for c in SUB_UTBK_COLS]

                    if has_comparison and not df_eval_base.empty:
                        vals_base_list = [float(df_eval_base[c].mean()) for c in SUB_UTBK_COLS]
                        fig_cmp.add_trace(go.Bar(
                            name=label_base,
                            x=sub_names_short,
                            y=vals_base_list,
                            marker_color="#94A3B8",
                            text=[f"{v:.0f}" for v in vals_base_list],
                            textposition="outside"
                        ))

                    fig_cmp.add_trace(go.Bar(
                        name=sel_to_eval,
                        x=sub_names_short,
                        y=vals_cur_list,
                        marker_color="#0284C7",
                        text=[f"{v:.0f}" for v in vals_cur_list],
                        textposition="outside"
                    ))

                    fig_cmp.add_hline(
                        y=target_utbk_val,
                        line_dash="dash",
                        line_color="#059669",
                        line_width=2,
                        annotation_text=f"Target ({target_utbk_val:g})",
                        annotation_position="top left",
                        annotation_font=dict(color="#059669", size=11)
                    )

                    fig_cmp.update_layout(
                        barmode="group",
                        xaxis_title="Sub-tes UTBK",
                        yaxis_title="Skor",
                        yaxis=dict(range=[0, max(920, target_utbk_val + 80, max(vals_cur_list) + 80)]),
                        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
                    )
                    fig_cmp = terapkan_gaya_plotly(fig_cmp, height=415, is_pie=False)
                    st.plotly_chart(fig_cmp, use_container_width=True)

            with col_cmp_tbl:
                with st.container(border=True):
                    st.markdown("##### 📋 Tabel Evaluasi Perbandingan & Kebutuhan Poin Target")
                    render_tabel_tanpa_garis(
                        df_tabel_komparasi,
                        height=415,
                        right_cols=[
                            f"Pembanding ({label_base})",
                            f"Evaluasi ({sel_to_eval})",
                            "Selisih (Delta)",
                            "Perubahan (%)",
                            "Target",
                            "Gap Target",
                            "Wajib / Sisa TO"
                        ],
                        accent_cols=[f"Evaluasi ({sel_to_eval})", "Selisih (Delta)", "Wajib / Sisa TO"],
                        muted_cols=["Target"]
                    )

            # --- KALKULATOR SIMULASI TARGET ("WHAT-IF") ---
            st.write("")
            with st.container(border=True):
                st.markdown("##### 🧮 Simulasi Peningkatan Skor Sub-tes Menuju Target (*What-If Calculator*)")
                st.caption(
                    f"Geser target kenaikan poin tiap sub-tes dari skor **{sel_to_eval}** ({skor_eval_mean:.2f}) "
                    f"untuk mensimulasikan kombinasi nilai yang menembus target **{target_utbk_val:g}**."
                )

                sim_cols_1 = st.columns(4)
                sim_cols_2 = st.columns(4)
                all_sim_cols = sim_cols_1 + sim_cols_2[:3]
                sim_scores = {}

                for idx_s, (col_db, label_sub) in enumerate(utbk_labels.items()):
                    base_sub_val = round(float(df_eval_cur[col_db].mean()), 2)
                    with all_sim_cols[idx_s]:
                        sim_scores[col_db] = st.number_input(
                            f"{label_sub} (Saat ini: {base_sub_val:g})",
                            min_value=0.0,
                            max_value=1000.0,
                            value=base_sub_val,
                            step=5.0,
                            key=f"sim_input_{sel_to_eval}_{col_db}"
                        )

                sim_avg_new = round(sum(sim_scores.values()) / 7.0, 2)
                sim_diff_from_cur = sim_avg_new - skor_eval_mean
                sim_gap_target = target_utbk_val - sim_avg_new

                with sim_cols_2[3]:
                    st.markdown(f"""
                        <div class="kpi-card" style="background:#EFF6FF; border-color:#93C5FD;">
                            <div class="kpi-label">Hasil Simulasi UTBK</div>
                            <div class="kpi-value" style="color:{'#059669' if sim_gap_target <= 0 else '#0284C7'};">{sim_avg_new:.2f}</div>
                            <div class="kpi-sub" style="color:{'#059669' if sim_gap_target <= 0 else '#D97706'};">
                                {f'🎉 Target tercapai (+{abs(sim_gap_target):.2f})' if sim_gap_target <= 0 else f'Naik {sim_diff_from_cur:+.2f} | Kurang {sim_gap_target:.2f}'}
                            </div>
                        </div>
                    """, unsafe_allow_html=True)

            # --- TABEL PERBANDINGAN PER SISWA (JIKA FILTER = SEMUA SISWA) ---
            if sel_siswa == "Semua Siswa" and has_comparison and not df_eval_base.empty:
                st.write("")
                with st.container(border=True):
                    st.markdown(f"##### 🏆 Peringkat Perkembangan Siswa ({sel_to_eval} vs {sel_to_pembanding})")
                    st.caption("Menampilkan perbandingan skor tiap siswa yang mengikuti kedua seri TO tersebut.")

                    cur_stu = df_eval_cur.groupby(["nis", "nama"], as_index=False)["total_utbk"].mean().rename(
                        columns={"total_utbk": "Skor Evaluasi"}
                    )
                    base_stu = df_eval_base.groupby(["nis", "nama"], as_index=False)["total_utbk"].mean().rename(
                        columns={"total_utbk": "Skor Pembanding"}
                    )
                    merged_stu = pd.merge(cur_stu, base_stu, on=["nis", "nama"], how="inner")

                    if merged_stu.empty:
                        st.info("Tidak ada siswa yang memiliki record di kedua seri TO tersebut secara bersamaan.")
                    else:
                        merged_stu["Selisih (Delta)"] = merged_stu["Skor Evaluasi"] - merged_stu["Skor Pembanding"]
                        merged_stu["Gap ke Target"] = merged_stu["Skor Evaluasi"].apply(
                            lambda v: f"Tercapai (+{v - target_utbk_val:.2f})" if v >= target_utbk_val else f"-{target_utbk_val - v:.2f}"
                        )
                        merged_stu = merged_stu.sort_values(by="Selisih (Delta)", ascending=False).reset_index(drop=True)
                        merged_stu.insert(0, "No.", [str(i) for i in range(1, len(merged_stu) + 1)])
                        merged_stu["Skor Pembanding"] = merged_stu["Skor Pembanding"].apply(lambda x: f"{x:.2f}")
                        merged_stu["Skor Evaluasi"] = merged_stu["Skor Evaluasi"].apply(lambda x: f"{x:.2f}")
                        merged_stu["Selisih (Delta)"] = merged_stu["Selisih (Delta)"].apply(lambda x: f"{x:+.2f}")
                        merged_stu.columns = [
                            "No.", "NIS", "Nama Siswa",
                            f"Skor {sel_to_eval}", f"Skor {label_base}",
                            "Selisih (Delta)", f"Jarak Target ({target_utbk_val:g})"
                        ]
                        render_tabel_tanpa_garis(
                            merged_stu,
                            height=360,
                            right_cols=[f"Skor {sel_to_eval}", f"Skor {label_base}", "Selisih (Delta)", f"Jarak Target ({target_utbk_val:g})"],
                            accent_cols=[f"Skor {sel_to_eval}", "Selisih (Delta)"],
                            muted_cols=["No.", "NIS"]
                        )

        with tab_utbk:
            st.write("")
            label_to_grafik = ", ".join(urutan_to)
            active_target_line = float(st.session_state.get("input_target_utbk_val", saved_target_default))

            pilihan_skala_y = st.radio(
                "Tampilan Zona Warna Sumbu-Y:",
                [
                    "Rentang Dinamis (Fokus Area Skor Siswa)",
                    "Skala Penuh (Tampilkan Semua Zona < 400 s.d. ≥ 800)"
                ],
                horizontal=True,
                key="utbk_y_zone_mode"
            )
            mode_skala_y = "penuh" if pilihan_skala_y.startswith("Skala Penuh") else "dinamis"
            render_legenda_zona_warna()

            df_grafik_total = filtered_df.copy()
            df_grafik_total["Zona Skor"] = df_grafik_total["total_utbk"].apply(kategorikan_skor)

            with st.container(border=True):
                st.markdown(
                    f"""
                    <div style="
                        background: linear-gradient(90deg, #E0F2FE 0%, #ECFDF5 60%, #F8FAFC 100%);
                        border-left: 4px solid #0284C7;
                        padding: 10px 16px;
                        border-radius: 10px;
                        margin-bottom: 12px;
                    ">
                        <span style="font-size: 1.08rem; font-weight: 700; color: #0F172A;">📈 Tren Rata-Rata / Total Skor UTBK vs Target ({active_target_line:g})</span><br>
                        <span style="font-size: 0.84rem; color: #475569;">
                            Seri TO Ditampilkan: <b style="color:#0F172A;">{html.escape(label_to_grafik)}</b> &bull; Jenis: <b style="color:#0F172A;">{html.escape(sel_jenis_to)}</b>
                        </span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                fig_total = px.line(
                    df_grafik_total,
                    x='nama_to',
                    y='total_utbk',
                    color='nama' if sel_siswa == "Semua Siswa" else None,
                    color_discrete_sequence=PALET_GARIS_HARMONIS,
                    text='total_utbk' if show_labels else None,
                    markers=True,
                    hover_data=['tanggal', 'nama', 'nis', 'Zona Skor'],
                    category_orders={'nama_to': urutan_to}
                )
                if show_labels:
                    fig_total.update_traces(textposition="top center")
                fig_total.update_traces(
                    line=dict(width=2.8),
                    marker=dict(size=8.5, line=dict(width=1.6, color="#FFFFFF"))
                )
                fig_total.add_hline(
                    y=active_target_line,
                    line_dash="dash",
                    line_color="#059669",
                    line_width=2,
                    annotation_text=f"Target UTBK ({active_target_line:g})",
                    annotation_position="top left",
                    annotation_font=dict(color="#059669", size=11)
                )
                fig_total.update_layout(xaxis_title="Pelaksanaan TO", yaxis_title="Total Skor UTBK")
                fig_total = terapkan_gaya_plotly(fig_total, height=450, is_pie=False)
                fig_total = terapkan_zona_skor_grafik(
                    fig_total,
                    df_grafik_total['total_utbk'].tolist() + [active_target_line],
                    mode_skala=mode_skala_y
                )
                st.plotly_chart(fig_total, use_container_width=True)

            st.write("")
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div style="
                        background: linear-gradient(90deg, #E0F2FE 0%, #EFF6FF 60%, #F8FAFC 100%);
                        border-left: 4px solid #0D9488;
                        padding: 10px 16px;
                        border-radius: 10px;
                        margin-bottom: 12px;
                    ">
                        <span style="font-size: 1.08rem; font-weight: 700; color: #0F172A;">🧩 Breakdown Perkembangan per Sub-tes UTBK</span><br>
                        <span style="font-size: 0.84rem; color: #475569;">
                            Perbandingan 7 sub-tes UTBK pada seri: <b style="color:#0F172A;">{html.escape(label_to_grafik)}</b>
                        </span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                df_utbk_melted = filtered_df.melt(
                    id_vars=['tanggal', 'nama_to', 'nama', 'nis'],
                    value_vars=SUB_UTBK_COLS,
                    var_name='Subtest UTBK',
                    value_name='Skor'
                )
                df_utbk_melted['Subtest UTBK'] = df_utbk_melted['Subtest UTBK'].map(utbk_labels)
                df_utbk_melted['Zona Skor'] = df_utbk_melted['Skor'].apply(kategorikan_skor)

                fig_utbk_sub = px.line(
                    df_utbk_melted,
                    x='nama_to',
                    y='Skor',
                    color='Subtest UTBK',
                    color_discrete_sequence=PALET_GARIS_HARMONIS,
                    line_group='nama',
                    text='Skor' if show_labels else None,
                    markers=True,
                    hover_data=['tanggal', 'nama', 'Zona Skor'],
                    category_orders={'nama_to': urutan_to}
                )
                if show_labels:
                    fig_utbk_sub.update_traces(textposition="top center")
                fig_utbk_sub.update_traces(
                    line=dict(width=2.5),
                    marker=dict(size=7.5, line=dict(width=1.4, color="#FFFFFF"))
                )
                fig_utbk_sub.add_hline(
                    y=active_target_line,
                    line_dash="dash",
                    line_color="#059669",
                    line_width=1.8,
                    annotation_text=f"Target ({active_target_line:g})",
                    annotation_position="top left",
                    annotation_font=dict(color="#059669", size=11)
                )
                fig_utbk_sub.update_layout(xaxis_title="Pelaksanaan TO", yaxis_title="Skor Sub-tes", hovermode="x unified")
                fig_utbk_sub = terapkan_gaya_plotly(fig_utbk_sub, height=460, is_pie=False)
                fig_utbk_sub = terapkan_zona_skor_grafik(
                    fig_utbk_sub,
                    df_utbk_melted['Skor'].tolist(),
                    mode_skala=mode_skala_y
                )
                st.plotly_chart(fig_utbk_sub, use_container_width=True)

        with tab_data:
            st.write("")
            with st.container(border=True):
                st.subheader("📋 Data Mentah Rekapitulasi UTBK")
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
                    file_name=f"rekap_nilai_utbk_{date.today()}.csv",
                    mime='text/csv'
                )

# ==========================================
# 2. TAMBAH DATA & SINKRONISASI GOOGLE SHEETS (ADMIN ONLY)
# ==========================================
elif menu == "➕ Tambah Data TO (Admin)":
    st.title("➕ Input & Sinkronisasi Nilai Try Out UTBK (Admin)")

    with get_connection() as conn:
        df_db_existing = pd.read_sql_query("SELECT * FROM nilai_to", conn)

    tab_autosync, tab_import, tab_manual = st.tabs([
        "🔄 Sinkronisasi Otomatis Google Sheets / Drive",
        "📥 Import Sekali Jalan (Excel / CSV / Link)",
        "✍️ Input Manual (Satuan)"
    ])

    with tab_autosync:
        st.write("")
        with st.container(border=True):
            st.subheader("🔗 Hubungkan Tautan Google Sheets / Excel Google Drive (Auto-Sync)")
            st.caption(
                "Mendukung langsung format **Multi-Sheet Per Siswa** (1 tab = 1 siswa, baris = sub-tes `PPU`, `PK`, `LBI 1`, `PM`, `LBE`, `PU`, `PBM`, `LBI 2`, kolom = `TO 1`, `TO 2`, `TO 3`, `TO 4`, dst.) "
                "maupun format **Tabel Datar**. Otomatis mendeteksi dan mencegah data double saat sinkronisasi."
            )

            cur_url = get_setting("gsheet_sync_url", "")
            cur_enabled = get_setting("gsheet_sync_enabled", "0") == "1"
            cur_cooldown = int(get_setting("gsheet_sync_cooldown", "20") or "20")

            input_sync_url = st.text_input(
                "Tautan Google Sheets atau File Excel (.xlsx) di Google Drive",
                value=cur_url,
                placeholder="https://docs.google.com/spreadsheets/d/1ABCdEfGhIjKlMnOpQrStUvWxYz/edit?usp=sharing"
            )

            sc_opt1, sc_opt2 = st.columns(2)
            with sc_opt1:
                enable_auto = st.checkbox(
                    "Aktifkan Sinkronisasi Otomatis saat Dashboard dibuka / di-refresh",
                    value=cur_enabled if cur_url else True
                )
            with sc_opt2:
                cooldown_choice = st.selectbox(
                    "Interval Pengecekan Otomatis",
                    options=[10, 20, 60, 300],
                    index=[10, 20, 60, 300].index(cur_cooldown) if cur_cooldown in [10, 20, 60, 300] else 1,
                    format_func=lambda s: f"Setiap {s} detik saat halaman dibuka/refresh" if s < 60 else f"Setiap {s // 60} menit saat halaman dibuka/refresh"
                )

            btn_s1, btn_s2, btn_s3 = st.columns([1.6, 1.3, 1.1])
            with btn_s1:
                if st.button("💾 Simpan Tautan & Sinkronkan Sekarang", type="primary", use_container_width=True):
                    if not input_sync_url.strip():
                        st.error("Tempel tautan Google Sheets atau Google Drive terlebih dahulu.")
                    else:
                        set_setting("gsheet_sync_url", input_sync_url.strip())
                        set_setting("gsheet_sync_enabled", "1" if enable_auto else "0")
                        set_setting("gsheet_sync_cooldown", str(cooldown_choice))
                        with st.spinner("Membaca seluruh sheet dan menyinkronkan data..."):
                            res_sync = jalankan_sinkronisasi_link(force=True)
                        if res_sync.get("ok"):
                            st.success(f"✅ {res_sync.get('msg')} (Format terdeteksi: **{res_sync.get('format', '-')}**)")
                        else:
                            st.error(f"❌ {res_sync.get('msg')}")

            with btn_s2:
                if st.button("🔄 Cek Perubahan Sekarang", disabled=not bool(cur_url), use_container_width=True):
                    with st.spinner("Mengecek perubahan terbaru..."):
                        res_sync = jalankan_sinkronisasi_link(force=True)
                    if res_sync.get("ok"):
                        st.success(f"✅ {res_sync.get('msg')}")
                    else:
                        st.error(f"❌ {res_sync.get('msg')}")

            with btn_s3:
                if st.button("🔌 Putuskan Tautan", disabled=not bool(cur_url), use_container_width=True):
                    set_setting("gsheet_sync_url", "")
                    set_setting("gsheet_sync_enabled", "0")
                    set_setting("gsheet_last_hash", "")
                    set_setting("gsheet_last_status", "Tautan diputuskan")
                    st.info("Tautan sinkronisasi telah diputuskan.")
                    st.rerun()

            if cur_url:
                st.divider()
                st.markdown(
                    f"**Status Terakhir:** {get_setting('gsheet_last_status', '-')}  \n"
                    f"**Waktu Sinkronisasi Terakhir:** `{get_setting('gsheet_last_sync_time', '-')}`"
                )

    with tab_import:
        st.write("")
        with st.container(border=True):
            st.subheader("1️⃣ Pilih Sumber Data Spreadsheet")
            st.caption("Mendukung file Excel format **Multi-Sheet Per Siswa** maupun format **Tabel Datar**, dilengkapi deteksi otomatis data double.")
            sumber_import = st.radio(
                "Sumber File",
                ["📂 Upload File Excel (.xlsx / .xls) atau CSV", "🔗 Tautan Google Sheets / Google Drive"],
                horizontal=True,
                key="add_import_source"
            )

            raw_bytes_import = None
            nama_file_import = "upload.xlsx"

            if sumber_import == "📂 Upload File Excel (.xlsx / .xls) atau CSV":
                uploaded_file = st.file_uploader(
                    "Pilih file nilai siswa",
                    type=["xlsx", "xls", "csv"],
                    key="add_file_uploader"
                )
                if uploaded_file is not None:
                    raw_bytes_import = uploaded_file.getvalue()
                    nama_file_import = uploaded_file.name
            else:
                gsheet_url = st.text_input(
                    "Tempel Tautan Google Sheets / Drive",
                    placeholder="https://docs.google.com/spreadsheets/d/1ABCdEfGhIjKlMnOpQrStUvWxYz/edit",
                    key="add_gsheet_url"
                )
                if gsheet_url.strip():
                    with st.spinner("Mengunduh workbook dari Google..."):
                        raw_bytes_import, err_dl = unduh_bytes_dari_link(gsheet_url)
                    if err_dl:
                        st.error(f"❌ {err_dl}")

            if raw_bytes_import is not None:
                df_siap, err_msg, fmt_str, catatan_dbl = parse_bytes_spreadsheet(
                    raw_bytes=raw_bytes_import,
                    filename=nama_file_import,
                    existing_df=df_db_existing,
                    pertahankan_id=False
                )
                if err_msg or df_siap is None:
                    st.error(f"❌ {err_msg}")
                else:
                    if catatan_dbl:
                        with st.expander(f"⚠️ Deteksi Internal File: {len(catatan_dbl)} catatan duplikasi/header diperbaiki otomatis", expanded=True):
                            for item_cat in catatan_dbl:
                                st.markdown(f"- {item_cat}")

                    st.success(f"✅ Terdeteksi format **{fmt_str}** — berhasil memvalidasi **{len(df_siap)} baris data** siap disimpan.")
                    st.markdown("##### 👀 Pratinjau Data Sebelum Disimpan")
                    render_tabel_tanpa_garis(
                        df_siap,
                        height=340,
                        accent_cols=["total_utbk"],
                        muted_cols=["nis", "tanggal"]
                    )

                    st.write("")
                    mode_simpan = st.radio(
                        "Pengaturan Anti-Double (Duplikasi Data)",
                        [
                            "Perbarui jika NIS / Nama + Seri TO sudah ada (Upsert)",
                            "Lewati jika data double sudah ada (Skip Double)",
                            "Tambahkan semua baris sebagai record baru"
                        ],
                        horizontal=True,
                        key="add_dup_mode"
                    )

                    if st.button("💾 Simpan Semua Data ke Database", type="primary", use_container_width=True):
                        jml_baru, jml_ubah, jml_skip = simpan_batch_nilai_to(df_siap, mode_simpan)
                        st.success(
                            f"🎉 Proses selesai! **{jml_baru} data baru** ditambahkan, **{jml_ubah} data lama** diperbarui, dan **{jml_skip} data double/identik** dilewati."
                        )

    with tab_manual:
        st.write("")
        with st.container(border=True):
            with st.form("form_tambah_nilai"):
                st.subheader("📌 Informasi Siswa & TO")
                c1, c2, c3, c4 = st.columns(4)
                with c1:
                    nis = st.text_input("NIS Siswa", placeholder="Contoh: SISWA-01")
                with c2:
                    nama = st.text_input("Nama Siswa", placeholder="Contoh: Budi Santoso")
                with c3:
                    kategori = st.selectbox("Kategori TO", ["Internal", "Eksternal"])
                with c4:
                    nama_to = st.text_input("Nama/Seri TO", placeholder="Contoh: TO 1 atau TO 3 (REGULER)")

                tanggal = st.date_input("Tanggal Pelaksanaan", value=date.today())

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

                aksi_jika_double = st.radio(
                    "Jika data siswa + Seri TO yang sama sudah ada (Double):",
                    [
                        "Tolak & beri peringatan (Cegah Double)",
                        "Timpa / Perbarui data lama dengan nilai baru ini"
                    ],
                    horizontal=True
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

                        nm_low = normalisasi_kunci(nama)
                        nis_low = normalisasi_kunci(nis)
                        to_low = normalisasi_kunci(nama_to)

                        existing_id = None
                        if not df_db_existing.empty:
                            for _, er in df_db_existing.iterrows():
                                if normalisasi_kunci(er["nama_to"]) == to_low and (
                                    normalisasi_kunci(er["nama"]) == nm_low or normalisasi_kunci(er["nis"]) == nis_low
                                ):
                                    existing_id = int(er["id"])
                                    break

                        if existing_id is not None and aksi_jika_double == "Tolak & beri peringatan (Cegah Double)":
                            st.error(
                                f"⚠️ **Data Double Terdeteksi!** Nilai untuk **{nama.strip()}** pada **{nama_to.strip()}** "
                                f"sudah terdaftar di database (ID #{existing_id}). Pilih opsi **Timpa / Perbarui data lama** jika ingin menggantinya."
                            )
                        elif existing_id is not None:
                            with get_connection() as conn:
                                cursor = conn.cursor()
                                cursor.execute("""
                                    UPDATE nilai_to SET
                                        nis=?, nama=?, kategori=?, nama_to=?, tanggal=?,
                                        utbk_pu=?, utbk_pk=?, utbk_ppu=?, utbk_pbm=?,
                                        utbk_lit_indo=?, utbk_lit_ing=?, utbk_pm=?, total_utbk=?
                                    WHERE id=?
                                """, (
                                    nis.strip(), nama.strip(), kategori, nama_to.strip(), str(tanggal),
                                    utbk_pu, utbk_pk, utbk_ppu, utbk_pbm, utbk_lit_indo, utbk_lit_ing, utbk_pm, final_total_utbk,
                                    existing_id
                                ))
                                conn.commit()
                            st.success(f"🔄 Data lama diperbarui! Nilai TO '{nama_to}' untuk {nama} berhasil di-update (Skor UTBK: {final_total_utbk}).")
                        else:
                            with get_connection() as conn:
                                cursor = conn.cursor()
                                cursor.execute("""
                                    INSERT INTO nilai_to (
                                        nis, nama, kategori, nama_to, tanggal,
                                        utbk_pu, utbk_pk, utbk_ppu, utbk_pbm, utbk_lit_indo, utbk_lit_ing, utbk_pm, total_utbk
                                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                """, (
                                    nis.strip(), nama.strip(), kategori, nama_to.strip(), str(tanggal),
                                    utbk_pu, utbk_pk, utbk_ppu, utbk_pbm, utbk_lit_indo, utbk_lit_ing, utbk_pm, final_total_utbk
                                ))
                                conn.commit()
                            st.success(f"✅ Data nilai TO '{nama_to}' untuk {nama} berhasil disimpan! (Skor UTBK: {final_total_utbk})")

# ==========================================
# 3. EDIT, DETEKSI DOUBLE & HAPUS BANYAK DATA TO (ADMIN ONLY)
# ==========================================
elif menu == "✏️ Edit / Hapus Data TO (Admin)":
    st.title("✏️ Edit, Deteksi Double & Hapus Data TO (Admin)")

    with get_connection() as conn:
        df_edit = pd.read_sql_query("""
            SELECT
                id, nis, nama, kategori, nama_to, tanggal,
                utbk_pu, utbk_pk, utbk_ppu, utbk_pbm,
                utbk_lit_indo, utbk_lit_ing, utbk_pm, total_utbk
            FROM nilai_to
            ORDER BY id DESC
        """, conn)

    if df_edit.empty:
        st.info("Database masih kosong (polosan). Silakan tambahkan data terlebih dahulu di menu **➕ Tambah Data TO (Admin)**.")
    else:
        df_edit["id"] = df_edit["id"].astype("int64")
        for col_str in ["nis", "nama", "kategori", "nama_to", "tanggal"]:
            df_edit[col_str] = df_edit[col_str].fillna("-").astype(str)

        kolom_numerik_edit = SUB_UTBK_COLS + ["total_utbk"]
        for col_num in kolom_numerik_edit:
            df_edit[col_num] = pd.to_numeric(df_edit[col_num], errors="coerce").fillna(0.0).astype("float64")

        df_dbl_all, ids_dbl_rekom = deteksi_data_double_db(df_edit)
        label_tab_double = (
            f"🔍 Deteksi & Bersihkan Data Double ({len(ids_dbl_rekom)} Double)"
            if len(ids_dbl_rekom) > 0
            else "🔍 Deteksi & Bersihkan Data Double (0)"
        )

        tab_double, tab_edit_link, tab_bulk_edit, tab_bulk_delete = st.tabs([
            label_tab_double,
            "🔗 Update / Edit via Link Google Sheets, Excel, atau CSV",
            "✏️ Edit Langsung di Tabel (Interaktif)",
            "🗑️ Hapus Banyak Data Sekaligus (Bulk Delete)"
        ])

        with tab_double:
            st.write("")
            with st.container(border=True):
                st.subheader("🔍 Pemindai Data Double (Duplikat) di Database")
                st.caption(
                    "Sistem otomatis memeriksa record yang memiliki **Nama Siswa + Seri TO** sama (termasuk perbedaan huruf besar/kecil atau spasi) "
                    "maupun **NIS + Seri TO** yang ganda."
                )

                if df_dbl_all.empty:
                    st.success("✅ **Bersih! Tidak ditemukan data double (duplikat)** di dalam database saat ini.")
                else:
                    jml_grup = df_dbl_all["Grup"].nunique()
                    d1, d2, d3 = st.columns(3)
                    with d1:
                        st.markdown(f"""
                            <div class="kpi-card">
                                <div class="kpi-label">Grup Duplikat</div>
                                <div class="kpi-value" style="color:#D97706;">{jml_grup} grup</div>
                                <div class="kpi-sub" style="color:#64748B;">Pasangan Siswa + Seri TO ganda</div>
                            </div>
                        """, unsafe_allow_html=True)
                    with d2:
                        st.markdown(f"""
                            <div class="kpi-card">
                                <div class="kpi-label">Record Akan Dipertahankan</div>
                                <div class="kpi-value" style="color:#059669;">{jml_grup} baris</div>
                                <div class="kpi-sub">Skor terlengkap & ID terbaru</div>
                            </div>
                        """, unsafe_allow_html=True)
                    with d3:
                        st.markdown(f"""
                            <div class="kpi-card">
                                <div class="kpi-label">Record Double Siap Dihapus</div>
                                <div class="kpi-value" style="color:#E11D48;">{len(ids_dbl_rekom)} baris</div>
                                <div class="kpi-sub" style="color:#E11D48;">Kelebihan duplikasi</div>
                            </div>
                        """, unsafe_allow_html=True)

                    st.write("")
                    st.markdown("##### 📋 Daftar Rincian Data Double yang Terdeteksi")
                    render_tabel_tanpa_garis(
                        df_dbl_all,
                        height=380,
                        right_cols=["Rata2 UTBK"],
                        accent_cols=["Status Rekomendasi", "Rata2 UTBK"],
                        muted_cols=["ID DB", "NIS", "Tanggal"]
                    )

                    st.write("")
                    konfirm_auto_dbl = st.checkbox(
                        f"Saya yakin ingin menghapus {len(ids_dbl_rekom)} baris double dan menyisakan 1 data utama untuk setiap siswa & seri TO",
                        key="konfirm_bersihkan_double"
                    )
                    if st.button(
                        f"🧹 Bersihkan Semua Data Double Sekarang ({len(ids_dbl_rekom)} Baris)",
                        type="primary",
                        disabled=not konfirm_auto_dbl,
                        use_container_width=True
                    ):
                        placeholders = ",".join(["?"] * len(ids_dbl_rekom))
                        with get_connection() as conn:
                            cursor = conn.cursor()
                            cursor.execute(f"DELETE FROM nilai_to WHERE id IN ({placeholders})", ids_dbl_rekom)
                            conn.commit()
                        st.success(f"🎉 Berhasil menghapus **{len(ids_dbl_rekom)} data double**! Database sekarang bebas duplikasi.")
                        st.rerun()

        with tab_edit_link:
            st.write("")
            with st.container(border=True):
                st.subheader("1️⃣ Muat Perubahan dari Tautan Google Sheets / Drive / File")
                st.caption(
                    "Mendukung format **Multi-Sheet Per Siswa** (`1 tab = 1 siswa`) maupun **Tabel Datar**. "
                    "Otomatis mendeteksi perubahan baris maupun data double."
                )

                sumber_update = st.radio(
                    "Sumber Perubahan Data",
                    ["🔗 Tautan Google Sheets / Google Drive", "📂 Upload File Excel (.xlsx / .xls) atau CSV"],
                    horizontal=True,
                    key="edit_import_source"
                )

                raw_bytes_upd = None
                nama_file_upd = "update.xlsx"
                gsheet_edit_url = ""

                if sumber_update == "🔗 Tautan Google Sheets / Google Drive":
                    gsheet_edit_url = st.text_input(
                        "Tempel Tautan Google Sheets / Drive yang Sudah Diedit",
                        value=get_setting("gsheet_sync_url", ""),
                        placeholder="https://docs.google.com/spreadsheets/d/1ABCdEfGhIjKlMnOpQrStUvWxYz/edit",
                        key="edit_gsheet_url"
                    )
                    if gsheet_edit_url.strip():
                        with st.spinner("Mengunduh workbook dari Google..."):
                            raw_bytes_upd, err_dl_upd = unduh_bytes_dari_link(gsheet_edit_url)
                        if err_dl_upd:
                            st.error(f"❌ {err_dl_upd}")
                else:
                    uploaded_edit_file = st.file_uploader(
                        "Pilih file Excel / CSV yang sudah diedit",
                        type=["xlsx", "xls", "csv"],
                        key="edit_file_uploader"
                    )
                    if uploaded_edit_file is not None:
                        raw_bytes_upd = uploaded_edit_file.getvalue()
                        nama_file_upd = uploaded_edit_file.name

                if raw_bytes_upd is not None:
                    df_siap_upd, err_upd, fmt_upd, catatan_dbl_upd = parse_bytes_spreadsheet(
                        raw_bytes=raw_bytes_upd,
                        filename=nama_file_upd,
                        existing_df=df_edit,
                        pertahankan_id=True
                    )
                    if err_upd or df_siap_upd is None:
                        st.error(f"❌ {err_upd}")
                    else:
                        if catatan_dbl_upd:
                            with st.expander(f"⚠️ Deteksi Internal File: {len(catatan_dbl_upd)} duplikasi diperbaiki otomatis", expanded=True):
                                for item_c in catatan_dbl_upd:
                                    st.markdown(f"- {item_c}")

                        st.info(f"Format terdeteksi: **{fmt_upd}** ({len(df_siap_upd)} baris data terbaca).")
                        auto_recalc_link = st.checkbox(
                            "Hitung ulang `total_utbk` otomatis dari rata-rata 7 sub-tes jika skor sub-tes diubah",
                            value=True,
                            key="edit_link_auto_recalc"
                        )

                        df_diff, list_upd, list_ins = analisis_perubahan_spreadsheet(
                            df_siap=df_siap_upd,
                            df_db=df_edit,
                            auto_recalc_utbk=auto_recalc_link
                        )

                        jml_tetap = int((df_diff["Status"] == "Tetap (Tidak Berubah)").sum())

                        m1, m2, m3 = st.columns(3)
                        with m1:
                            st.markdown(f"""
                                <div class="kpi-card">
                                    <div class="kpi-label">Akan Diperbarui</div>
                                    <div class="kpi-value" style="color:#0284C7;">{len(list_upd)} baris</div>
                                    <div class="kpi-sub">Data cocok & mengalami perubahan</div>
                                </div>
                            """, unsafe_allow_html=True)
                        with m2:
                            st.markdown(f"""
                                <div class="kpi-card">
                                    <div class="kpi-label">Tidak Berubah</div>
                                    <div class="kpi-value" style="color:#64748B;">{jml_tetap} baris</div>
                                    <div class="kpi-sub" style="color:#64748B;">Identik dengan database</div>
                                </div>
                            """, unsafe_allow_html=True)
                        with m3:
                            st.markdown(f"""
                                <div class="kpi-card">
                                    <div class="kpi-label">Baris Baru</div>
                                    <div class="kpi-value" style="color:#059669;">{len(list_ins)} baris</div>
                                    <div class="kpi-sub" style="color:#64748B;">Belum ada di database</div>
                                </div>
                            """, unsafe_allow_html=True)

                        st.write("")
                        st.markdown("##### 👀 Pratinjau Deteksi Perubahan Data")
                        render_tabel_tanpa_garis(
                            df_diff,
                            height=360,
                            right_cols=["Rata2 UTBK"],
                            accent_cols=["Status", "Rata2 UTBK"],
                            muted_cols=["ID DB", "NIS"]
                        )

                        st.write("")
                        ikut_insert_baru = True
                        if len(list_ins) > 0:
                            ikut_insert_baru = st.checkbox(
                                f"Tambahkan juga {len(list_ins)} baris baru yang belum ada di database",
                                value=True,
                                key="edit_link_insert_new"
                            )

                        simpan_sebagai_autosync = False
                        if sumber_update == "🔗 Tautan Google Sheets / Google Drive" and gsheet_edit_url.strip():
                            simpan_sebagai_autosync = st.checkbox(
                                "Simpan tautan ini sebagai sumber Auto-Sync permanen (otomatis mengikuti perubahan berikutnya di Google Sheets)",
                                value=True,
                                key="edit_link_save_autosync"
                            )

                        total_eksekusi = len(list_upd) + (len(list_ins) if ikut_insert_baru else 0)
                        if st.button(
                            f"💾 Terapkan Perubahan ke Database ({total_eksekusi} Baris)",
                            type="primary",
                            disabled=(total_eksekusi == 0 and not simpan_sebagai_autosync),
                            use_container_width=True
                        ):
                            with get_connection() as conn:
                                cursor = conn.cursor()
                                if len(list_upd) > 0:
                                    cursor.executemany("""
                                        UPDATE nilai_to SET
                                            nis=?, nama=?, kategori=?, nama_to=?, tanggal=?,
                                            utbk_pu=?, utbk_pk=?, utbk_ppu=?, utbk_pbm=?,
                                            utbk_lit_indo=?, utbk_lit_ing=?, utbk_pm=?, total_utbk=?
                                        WHERE id=?
                                    """, list_upd)
                                if ikut_insert_baru and len(list_ins) > 0:
                                    cursor.executemany("""
                                        INSERT INTO nilai_to (
                                            nis, nama, kategori, nama_to, tanggal,
                                            utbk_pu, utbk_pk, utbk_ppu, utbk_pbm,
                                            utbk_lit_indo, utbk_lit_ing, utbk_pm, total_utbk
                                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                    """, list_ins)
                                conn.commit()

                            if simpan_sebagai_autosync and gsheet_edit_url.strip():
                                payload_hash = hashlib.sha256(df_siap_upd.to_csv(index=False).encode("utf-8")).hexdigest()
                                set_setting("gsheet_sync_url", gsheet_edit_url.strip())
                                set_setting("gsheet_sync_enabled", "1")
                                set_setting("gsheet_last_hash", payload_hash)
                                set_setting("gsheet_last_sync_time", datetime.now().strftime("%d-%m-%Y %H:%M:%S"))
                                set_setting(
                                    "gsheet_last_status",
                                    f"Aktif ({fmt_upd}): +{len(list_ins) if ikut_insert_baru else 0} baru, {len(list_upd)} diperbarui"
                                )

                            pesan_sukses = f"🎉 Berhasil memperbarui **{len(list_upd)} baris data**"
                            if ikut_insert_baru and len(list_ins) > 0:
                                pesan_sukses += f" dan menambahkan **{len(list_ins)} data baru**"
                            st.success(pesan_sukses + "!")
                            st.rerun()

        with tab_bulk_edit:
            st.write("")
            with st.container(border=True):
                st.markdown("##### 📝 Ubah Nilai Langsung pada Tabel (Banyak Baris & Kolom Sekaligus)")
                st.caption("Klik ganda pada sel yang ingin diubah seperti di Excel/Google Sheets. Kolom `id` dikunci otomatis.")

                fc1, fc2, fc3 = st.columns(3)
                with fc1:
                    opsi_to_edit = ["Semua Seri TO"] + sorted(df_edit["nama_to"].unique().tolist())
                    filter_to_edit = st.selectbox("Filter Seri TO", opsi_to_edit, key="bulk_filter_to")
                with fc2:
                    opsi_kat_edit = ["Semua Kategori"] + sorted(df_edit["kategori"].unique().tolist())
                    filter_kat_edit = st.selectbox("Filter Kategori TO", opsi_kat_edit, key="bulk_filter_kat")
                with fc3:
                    cari_siswa_edit = st.text_input(
                        "Cari Nama / NIS Siswa",
                        placeholder="Ketik sebagian nama atau NIS...",
                        key="bulk_search_siswa"
                    )

                df_filtered_edit = df_edit.copy()
                if filter_to_edit != "Semua Seri TO":
                    df_filtered_edit = df_filtered_edit[df_filtered_edit["nama_to"] == filter_to_edit]
                if filter_kat_edit != "Semua Kategori":
                    df_filtered_edit = df_filtered_edit[df_filtered_edit["kategori"] == filter_kat_edit]
                if cari_siswa_edit.strip():
                    kw = cari_siswa_edit.strip().lower()
                    mask_kw = (
                        df_filtered_edit["nama"].str.lower().str.contains(kw, na=False)
                        | df_filtered_edit["nis"].str.lower().str.contains(kw, na=False)
                    )
                    df_filtered_edit = df_filtered_edit[mask_kw]

                auto_recalc_utbk = st.checkbox(
                    "Hitung ulang `total_utbk` otomatis dari rata-rata 7 sub-tes UTBK jika ada skor sub-tes yang diubah",
                    value=True,
                    key="bulk_auto_recalc"
                )

                df_base_edit = df_filtered_edit.reset_index(drop=True)
                edited_df = st.data_editor(
                    df_base_edit,
                    use_container_width=True,
                    height=440,
                    num_rows="fixed",
                    hide_index=True,
                    key=f"bulk_data_editor_{filter_to_edit}_{filter_kat_edit}_{cari_siswa_edit}_{len(df_base_edit)}",
                    column_config={
                        "id": st.column_config.NumberColumn("ID", disabled=True, width="small"),
                        "nis": st.column_config.TextColumn("NIS", required=True),
                        "nama": st.column_config.TextColumn("Nama Siswa", required=True),
                        "kategori": st.column_config.SelectboxColumn("Kategori", options=["Internal", "Eksternal"], required=True),
                        "nama_to": st.column_config.TextColumn("Seri TO", required=True),
                        "tanggal": st.column_config.TextColumn("Tanggal (YYYY-MM-DD)", required=True),
                        "utbk_pu": st.column_config.NumberColumn("PU", min_value=0.0, max_value=1000.0, step=1.0),
                        "utbk_pk": st.column_config.NumberColumn("PK", min_value=0.0, max_value=1000.0, step=1.0),
                        "utbk_ppu": st.column_config.NumberColumn("PPU", min_value=0.0, max_value=1000.0, step=1.0),
                        "utbk_pbm": st.column_config.NumberColumn("PBM", min_value=0.0, max_value=1000.0, step=1.0),
                        "utbk_lit_indo": st.column_config.NumberColumn("Lit. Indo", min_value=0.0, max_value=1000.0, step=1.0),
                        "utbk_lit_ing": st.column_config.NumberColumn("Lit. Ing", min_value=0.0, max_value=1000.0, step=1.0),
                        "utbk_pm": st.column_config.NumberColumn("PM", min_value=0.0, max_value=1000.0, step=1.0),
                        "total_utbk": st.column_config.NumberColumn("Rata2 UTBK", min_value=0.0, max_value=1000.0, step=0.01),
                    }
                )

                semua_kolom_cek = [c for c in df_base_edit.columns if c != "id"]
                baris_berubah = []

                for idx_r in range(len(edited_df)):
                    row_baru = edited_df.iloc[idx_r]
                    row_lama = df_base_edit.iloc[idx_r]
                    ada_perubahan = False
                    subtes_berubah = False
                    total_manual_berubah = False

                    for col in semua_kolom_cek:
                        if col in kolom_numerik_edit:
                            v_baru = float(row_baru[col]) if pd.notna(row_baru[col]) else 0.0
                            v_lama = float(row_lama[col]) if pd.notna(row_lama[col]) else 0.0
                            if round(v_baru, 4) != round(v_lama, 4):
                                ada_perubahan = True
                                if col in SUB_UTBK_COLS:
                                    subtes_berubah = True
                                elif col == "total_utbk":
                                    total_manual_berubah = True
                        else:
                            s_baru = str(row_baru[col]).strip() if pd.notna(row_baru[col]) else ""
                            s_lama = str(row_lama[col]).strip() if pd.notna(row_lama[col]) else ""
                            if s_baru != s_lama:
                                ada_perubahan = True

                    if ada_perubahan:
                        final_tot = float(row_baru["total_utbk"]) if pd.notna(row_baru["total_utbk"]) else 0.0
                        if auto_recalc_utbk and ((subtes_berubah and not total_manual_berubah) or final_tot == 0.0):
                            final_tot = round(
                                sum(float(row_baru[c]) if pd.notna(row_baru[c]) else 0.0 for c in SUB_UTBK_COLS) / 7.0,
                                2
                            )

                        baris_berubah.append((
                            str(row_baru["nis"]).strip(),
                            str(row_baru["nama"]).strip(),
                            "Internal" if str(row_baru["kategori"]).strip() == "Internal" else "Eksternal",
                            str(row_baru["nama_to"]).strip(),
                            str(row_baru["tanggal"]).strip(),
                            float(row_baru["utbk_pu"]),
                            float(row_baru["utbk_pk"]),
                            float(row_baru["utbk_ppu"]),
                            float(row_baru["utbk_pbm"]),
                            float(row_baru["utbk_lit_indo"]),
                            float(row_baru["utbk_lit_ing"]),
                            float(row_baru["utbk_pm"]),
                            final_tot,
                            int(row_baru["id"])
                        ))

                st.write("")
                if len(baris_berubah) > 0:
                    st.info(f"Terdeteksi **{len(baris_berubah)} baris** yang dimodifikasi dan siap diperbarui.")
                else:
                    st.caption("Belum ada perubahan pada sel tabel di atas.")

                if st.button(
                    f"💾 Simpan Semua Perubahan ({len(baris_berubah)} Baris)",
                    type="primary",
                    disabled=(len(baris_berubah) == 0),
                    use_container_width=True
                ):
                    with get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.executemany("""
                            UPDATE nilai_to SET
                                nis=?, nama=?, kategori=?, nama_to=?, tanggal=?,
                                utbk_pu=?, utbk_pk=?, utbk_ppu=?, utbk_pbm=?,
                                utbk_lit_indo=?, utbk_lit_ing=?, utbk_pm=?, total_utbk=?
                            WHERE id=?
                        """, baris_berubah)
                        conn.commit()
                    st.success(f"✅ Berhasil memperbarui **{len(baris_berubah)} baris data** sekaligus!")
                    st.rerun()

        with tab_bulk_delete:
            st.write("")

            with st.container(border=True):
                st.markdown("##### ☑️ Metode 1: Centang Banyak Baris di Tabel")
                st.caption("Centang baris mana saja yang ingin dihapus, atau gunakan tombol pilih semua di bawah ini.")

                if "bulk_del_select_all" not in st.session_state:
                    st.session_state["bulk_del_select_all"] = False
                if "bulk_del_version" not in st.session_state:
                    st.session_state["bulk_del_version"] = 0

                b_sel1, b_sel2, _ = st.columns([1.2, 1.2, 2.6])
                with b_sel1:
                    if st.button(f"☑️ Centang Semua ({len(df_edit)} Baris)", use_container_width=True):
                        st.session_state["bulk_del_select_all"] = True
                        st.session_state["bulk_del_version"] += 1
                        st.rerun()
                with b_sel2:
                    if st.button("⬜ Kosongkan Centang", use_container_width=True):
                        st.session_state["bulk_del_select_all"] = False
                        st.session_state["bulk_del_version"] += 1
                        st.rerun()

                df_del_table = df_edit[
                    ["id", "nis", "nama", "kategori", "nama_to", "tanggal", "total_utbk"]
                ].reset_index(drop=True)
                df_del_table.insert(0, "Pilih", bool(st.session_state["bulk_del_select_all"]))

                edited_del_df = st.data_editor(
                    df_del_table,
                    use_container_width=True,
                    height=380,
                    hide_index=True,
                    num_rows="fixed",
                    key=f"bulk_del_editor_{st.session_state['bulk_del_version']}",
                    column_config={
                        "Pilih": st.column_config.CheckboxColumn("Pilih Hapus", default=False, width="small"),
                        "id": st.column_config.NumberColumn("ID", disabled=True, width="small"),
                        "nis": st.column_config.TextColumn("NIS", disabled=True),
                        "nama": st.column_config.TextColumn("Nama Siswa", disabled=True),
                        "kategori": st.column_config.TextColumn("Kategori", disabled=True),
                        "nama_to": st.column_config.TextColumn("Seri TO", disabled=True),
                        "tanggal": st.column_config.TextColumn("Tanggal", disabled=True),
                        "total_utbk": st.column_config.NumberColumn("Rata2 UTBK", disabled=True, format="%.2f"),
                    }
                )

                selected_del_rows = edited_del_df[edited_del_df["Pilih"] == True]
                selected_ids = selected_del_rows["id"].astype(int).tolist()

                if len(selected_ids) > 0:
                    contoh_nama = ", ".join(
                        f"{r['nama']} ({r['nama_to']})"
                        for _, r in selected_del_rows.head(5).iterrows()
                    )
                    if len(selected_ids) > 5:
                        contoh_nama += f", ... (+{len(selected_ids) - 5} data lainnya)"

                    st.warning(f"⚠️ **{len(selected_ids)} data dipilih untuk dihapus:** {contoh_nama}")
                    konfirm_centang = st.checkbox(
                        f"Saya yakin ingin menghapus permanen {len(selected_ids)} data tercentang di atas",
                        key="konfirm_hapus_centang"
                    )
                    if st.button(
                        f"🗑️ Hapus {len(selected_ids)} Data Tercentang",
                        type="primary",
                        disabled=not konfirm_centang,
                        use_container_width=True
                    ):
                        placeholders = ",".join(["?"] * len(selected_ids))
                        with get_connection() as conn:
                            cursor = conn.cursor()
                            cursor.execute(f"DELETE FROM nilai_to WHERE id IN ({placeholders})", selected_ids)
                            conn.commit()
                        st.session_state["bulk_del_select_all"] = False
                        st.session_state["bulk_del_version"] += 1
                        st.success(f"✅ Berhasil menghapus **{len(selected_ids)} data** dari database!")
                        st.rerun()
                else:
                    st.caption("Centang satu atau lebih baris pada kolom **Pilih Hapus** untuk menghapus.")

            st.write("")

            with st.container(border=True):
                st.markdown("##### ⚡ Metode 2: Hapus Massal / Kosongkan Seluruh Data (Polosan)")
                st.caption("Gunakan opsi paling kanan jika ingin mengosongkan seluruh isi database kembali menjadi 0 record.")

                kriteria_hapus = st.radio(
                    "Pilih Kriteria Penghapusan Massal",
                    [
                        "Berdasarkan Seri TO (Hapus 1 Seri TO penuh)",
                        "Berdasarkan Nama Siswa (Hapus semua TO milik 1 siswa)",
                        "Berdasarkan Kategori TO (Internal / Eksternal)",
                        "Kosongkan Semua Data Nilai TO (Reset Polosan / 0 Data)"
                    ],
                    horizontal=True
                )

                target_df = pd.DataFrame()
                query_del = ""
                params_del = ()

                if kriteria_hapus == "Berdasarkan Seri TO (Hapus 1 Seri TO penuh)":
                    pilih_to_del = st.selectbox("Pilih Seri TO yang Akan Dihapus", sorted(df_edit["nama_to"].unique().tolist()))
                    target_df = df_edit[df_edit["nama_to"] == pilih_to_del]
                    query_del = "DELETE FROM nilai_to WHERE nama_to=?"
                    params_del = (pilih_to_del,)

                elif kriteria_hapus == "Berdasarkan Nama Siswa (Hapus semua TO milik 1 siswa)":
                    pilih_siswa_del = st.selectbox("Pilih Nama Siswa", sorted(df_edit["nama"].unique().tolist()))
                    target_df = df_edit[df_edit["nama"] == pilih_siswa_del]
                    query_del = "DELETE FROM nilai_to WHERE nama=?"
                    params_del = (pilih_siswa_del,)

                elif kriteria_hapus == "Berdasarkan Kategori TO (Internal / Eksternal)":
                    pilih_kat_del = st.selectbox("Pilih Kategori TO", sorted(df_edit["kategori"].unique().tolist()))
                    target_df = df_edit[df_edit["kategori"] == pilih_kat_del]
                    query_del = "DELETE FROM nilai_to WHERE kategori=?"
                    params_del = (pilih_kat_del,)

                else:
                    target_df = df_edit.copy()
                    query_del = "DELETE FROM nilai_to"
                    params_del = ()

                st.info(f"Ditemukan **{len(target_df)} record** yang cocok dengan kriteria di atas.")
                konfirm_massal = st.checkbox(
                    f"Saya memahami tindakan ini akan menghapus {len(target_df)} record secara permanen",
                    key="konfirm_hapus_massal"
                )
                if st.button(
                    f"🔥 Eksekusi Hapus Massal ({len(target_df)} Record)",
                    type="primary",
                    disabled=(not konfirm_massal or len(target_df) == 0),
                    use_container_width=True
                ):
                    with get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.execute(query_del, params_del)
                        if kriteria_hapus == "Kosongkan Semua Data Nilai TO (Reset Polosan / 0 Data)":
                            cursor.execute("DELETE FROM sqlite_sequence WHERE name='nilai_to'")
                        conn.commit()
                    set_setting("gsheet_last_hash", "")
                    st.success(f"✅ Penghapusan massal berhasil dijalankan (**{len(target_df)} record** dihapus)!")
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
                        cursor.execute("DELETE FROM user_sessions WHERE email=?", (user_to_delete,))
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


buat agar ada perhitungan rumus matematis nya untuk mencapai target, dan bisa menghitung  seluruh to to sebelumnya . bagi 2 saja jawabannyawith tab_evaluasi:
            st.write("")
            with st.container(border=True):
                st.markdown("##### 🎯 Parameter Evaluasi Matematis & Proyeksi Target UTBK")
                ev_c1, ev_c2, ev_c3 = st.columns([1.4, 1.1, 1.1])
                with ev_c1:
                    sel_to_eval = st.selectbox(
                        "Titik Seri TO Evaluasi Aktif (TOₙ)",
                        options=urutan_to,
                        index=len(urutan_to) - 1,
                        key="sel_to_eval_math"
                    )
                with ev_c2:
                    target_skor = st.number_input(
                        "Target Skor UTBK (T)",
                        min_value=300.0,
                        max_value=1000.0,
                        value=float(saved_target_default),
                        step=5.0,
                        key="input_target_utbk_val"
                    )
                    if abs(float(target_skor) - float(saved_target_default)) > 1e-6:
                        set_setting("utbk_target_score", str(float(target_skor)))
                with ev_c3:
                    sisa_to = st.number_input(
                        "Sisa Seri TO Menuju UTBK (N_sisa)",
                        min_value=1,
                        max_value=30,
                        value=int(st.session_state.get("input_sisa_to_target", 3)),
                        step=1,
                        key="input_sisa_to_target"
                    )

            math_res = hitung_analisis_matematis_utbk(
                filtered_df=filtered_df,
                urutan_to=urutan_to,
                sel_to_eval=sel_to_eval,
                target_skor=float(target_skor),
                sisa_to=int(sisa_to),
                utbk_labels=utbk_labels
            )

            pct_tercapai = min(100.0, max(0.0, (math_res["s_aktif"] / float(target_skor)) * 100.0)) if target_skor > 0 else 0.0
            if math_res["gap_aktif"] <= 0:
                bar_color = "#059669"
                status_badge_txt = f"🎉 Target Tercapai (+{abs(math_res['gap_aktif']):.2f} poin di atas target {target_skor:g})"
            elif pct_tercapai >= 90.0:
                bar_color = "#0284C7"
                status_badge_txt = f"🔥 Sangat Dekat — Kurang {math_res['gap_aktif']:.2f} poin menuju target {target_skor:g}"
            else:
                bar_color = "#F59E0B"
                status_badge_txt = f"📈 Dalam Progres — Kurang {math_res['gap_aktif']:.2f} poin menuju target {target_skor:g}"

            st.markdown(f"""
                <div class="target-progress-wrap">
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px;">
                        <span style="font-size:0.86rem; font-weight:700; color:#0F172A;">
                            Progres Capaian ({html.escape(sel_to_eval)}) terhadap Target {target_skor:g}
                        </span>
                        <span style="font-size:0.84rem; font-weight:700; color:{bar_color};">
                            {pct_tercapai:.1f}% &bull; {html.escape(status_badge_txt)}
                        </span>
                    </div>
                    <div class="target-progress-track">
                        <div class="target-progress-fill" style="width:{pct_tercapai:.1f}%; background:{bar_color};"></div>
                    </div>
                    <div style="font-size:0.78rem; color:#64748B;">
                        Cakupan riwayat dihitung dari <b>{math_res['n_total']} seri TO</b> ({html.escape(' → '.join(math_res['seri_sampai_eval']))})
                    </div>
                </div>
            """, unsafe_allow_html=True)

            st.write("")
            mk1, mk2, mk3, mk4 = st.columns(4)
            with mk1:
                gap_sub_str = (
                    f"✅ Melampaui +{abs(math_res['gap_aktif']):.2f}"
                    if math_res["gap_aktif"] <= 0
                    else f"Gap G: -{math_res['gap_aktif']:.2f} poin"
                )
                st.markdown(f"""
                    <div class="kpi-card">
                        <div class="kpi-label">Skor Evaluasi (Sₙ)</div>
                        <div class="kpi-value" style="color:#0284C7;">{math_res['s_aktif']:.2f}</div>
                        <div class="kpi-sub">{gap_sub_str}</div>
                    </div>
                """, unsafe_allow_html=True)
            with mk2:
                st.markdown(f"""
                    <div class="kpi-card">
                        <div class="kpi-label">Rata2 Kumulatif (1..n)</div>
                        <div class="kpi-value" style="color:#0F172A;">{math_res['mean_all']:.2f}</div>
                        <div class="kpi-sub" style="color:#475569;">{math_res['n_total']} seri &bull; SD ±{math_res['std_all']:.2f}</div>
                    </div>
                """, unsafe_allow_html=True)
            with mk3:
                slope_color = "#059669" if math_res["ols_slope"] >= 0 else "#E11D48"
                st.markdown(f"""
                    <div class="kpi-card">
                        <div class="kpi-label">Laju Tren OLS (m)</div>
                        <div class="kpi-value" style="color:{slope_color};">{math_res['ols_slope']:+.2f}</div>
                        <div class="kpi-sub" style="color:#475569;">Prediksi TO+{1}: {math_res['ols_pred_next']:.2f}</div>
                    </div>
                """, unsafe_allow_html=True)
            with mk4:
                st.markdown(f"""
                    <div class="kpi-card">
                        <div class="kpi-label">Wajib Naik / Sisa TO</div>
                        <div class="kpi-value" style="color:#D97706;">+{math_res['kenaikan_wajib_per_to']:.2f}</div>
                        <div class="kpi-sub" style="color:#475569;">Rata2 sisa wajib: {math_res['skor_wajib_sisa_kumulatif']:.2f}</div>
                    </div>
                """, unsafe_allow_html=True)

            st.write("")
            st.markdown("##### 📐 Formulasi Matematis & Substitusi Angka Aktual")

            fc1, fc2 = st.columns(2)
            with fc1:
                st.markdown("""
                    <div class="formula-card">
                        <div class="formula-title">1. Defisit Skor Target (G) & Total Poin 7 Sub-tes (D₇)</div>
                    </div>
                """, unsafe_allow_html=True)
                st.latex(r"G = T - S_n \quad \text{dan} \quad D_7 = 7 \times G")
                st.markdown(
                    f"<div class='formula-subst'>"
                    f"<b>Substitusi:</b> G = {target_skor:g} - {math_res['s_aktif']:.2f} = <b>{math_res['gap_aktif']:.2f} poin</b> &nbsp;|&nbsp; "
                    f"D₇ = 7 × {math_res['gap_aktif']:.2f} = <b>{math_res['total_poin_subtes_wajib']:.2f} total poin sub-tes</b>"
                    f"</div>",
                    unsafe_allow_html=True
                )

            with fc2:
                st.markdown("""
                    <div class="formula-card">
                        <div class="formula-title">2. Kenaikan Wajib per Sisa TO & Rata-rata Kumulatif Target</div>
                    </div>
                """, unsafe_allow_html=True)
                st.latex(r"\Delta S_{\text{wajib}} = \frac{\max(0, T - S_n)}{N_{\text{sisa}}}, \quad \bar{S}_{\text{sisa}} = \frac{T(n + N_{\text{sisa}}) - \sum_{i=1}^{n} S_i}{N_{\text{sisa}}}")
                st.markdown(
                    f"<div class='formula-subst'>"
                    f"<b>Substitusi:</b> ΔS_wajib = {max(0.0, math_res['gap_aktif']):.2f} / {int(sisa_to)} = <b>+{math_res['kenaikan_wajib_per_to']:.2f} poin/TO</b> &nbsp;|&nbsp; "
                    f"S̄_sisa wajib = <b>{math_res['skor_wajib_sisa_kumulatif']:.2f}</b>"
                    f"</div>",
                    unsafe_allow_html=True
                )

            st.write("")
            fc3, fc4 = st.columns(2)
            with fc3:
                st.markdown("""
                    <div class="formula-card">
                        <div class="formula-title">3. Regresi Linear Kuadrat Terkecil (OLS) Seluruh n TO</div>
                    </div>
                """, unsafe_allow_html=True)
                st.latex(r"m = \frac{\sum_{i=1}^{n}(i - \bar{x})(S_i - \bar{S})}{\sum_{i=1}^{n}(i - \bar{x})^2}, \quad \hat{S}(k) = m \cdot k + c")
                st.markdown(
                    f"<div class='formula-subst'>"
                    f"<b>Substitusi:</b> m = <b>{math_res['ols_slope']:+.2f} poin/TO</b>, c = {math_res['ols_intercept']:.2f} &nbsp;|&nbsp; "
                    f"Proyeksi TO ke-{math_res['n_total'] + int(sisa_to)} = <b>{math_res['ols_pred_after_sisa']:.2f}</b>"
                    f"</div>",
                    unsafe_allow_html=True
                )

            with fc4:
                est_step_txt = (
                    "Tercapai (0 TO)" if math_res["est_to_step"] == 0
                    else (f"{math_res['est_to_step']} seri TO" if math_res["est_to_step"] is not None else "Tren belum naik")
                )
                est_ols_txt = (
                    "Tercapai (0 TO)" if math_res["est_to_ols"] == 0
                    else (f"{math_res['est_to_ols']} seri TO" if math_res["est_to_ols"] is not None else "Tren belum naik")
                )
                st.markdown("""
                    <div class="formula-card">
                        <div class="formula-title">4. Laju Pertumbuhan Bertahap & Estimasi Jumlah TO (k_est)</div>
                    </div>
                """, unsafe_allow_html=True)
                st.latex(r"\bar{\Delta} = \frac{1}{n-1}\sum_{i=2}^{n}(S_i - S_{i-1}), \quad k_{\text{est}} = \left\lceil \frac{T - S_n}{\text{laju}} \right\rceil")
                st.markdown(
                    f"<div class='formula-subst'>"
                    f"<b>Substitusi:</b> Δ̄ = <b>{math_res['mean_step_growth']:+.2f} poin/TO</b> &nbsp;|&nbsp; "
                    f"Est. via Δ̄: <b>{est_step_txt}</b> &nbsp;|&nbsp; Est. via OLS: <b>{est_ols_txt}</b>"
                    f"</div>",
                    unsafe_allow_html=True
                )

            st.divider()
            with st.container(border=True):
                st.markdown("##### 📜 Riwayat Matematis Seluruh Seri TO Sebelumnya (TO₁ s.d. TOₙ)")
                render_tabel_tanpa_garis(
                    math_res["df_riwayat_semua_to"],
                    right_cols=["Ke-", "Skor S_i", "Delta (S_i - S_{i-1})", "Perubahan (%)", "Rata2 Kumulatif", "Gap ke Target"],
                    accent_cols=["Skor S_i", "Rata2 Kumulatif"],
                    muted_cols=["Ke-", "Tanggal"]
                )

            st.write("")
            with st.container(border=True):
                st.markdown(f"##### 🧩 Alokasi Kenaikan Proporsional 7 Sub-tes UTBK Menuju Target {target_skor:g}")
                st.caption("Bobot prioritas dihitung proporsional terhadap besar defisit masing-masing sub-tes pada evaluasi aktif dibandingkan rata-rata seluruh TO sebelumnya.")
                col_skor_aktif_lbl = f"Skor {sel_to_eval}"
                render_tabel_tanpa_garis(
                    math_res["df_alokasi_subtes"],
                    right_cols=[
                        "Rata2 Semua TO Sblmnya", col_skor_aktif_lbl, "Selisih vs Semua TO Sblm",
                        "Gap ke Target", "Bobot Prioritas", "Target Tambahan Poin",
                        "Skor Rekomendasi", "Wajib / Sisa TO"
                    ],
                    accent_cols=[col_skor_aktif_lbl, "Skor Rekomendasi", "Wajib / Sisa TO"],
                    muted_cols=["Rata2 Semua TO Sblmnya"]
                )

        with tab_utbk:
            st.write("")
            with st.container(border=True):
                tr_c1, tr_c2 = st.columns([1.2, 2.2])
                with tr_c1:
                    pilihan_skala = st.radio(
                        "Skala Sumbu Y Grafik",
                        ["Dinamis (Fokus Rentang Skor)", "Penuh (0 - 900)"],
                        horizontal=True,
                        key="utbk_trend_scale_mode"
                    )
                    mode_skala_y = "penuh" if "Penuh" in pilihan_skala else "dinamis"
                with tr_c2:
                    sel_sub_tren = st.multiselect(
                        "Sub-tes yang Ditampilkan pada Grafik Rincian",
                        options=list(utbk_labels.values()),
                        default=list(utbk_labels.values()),
                        key="utbk_trend_sub_multi"
                    )

            render_legenda_zona_warna()
            target_garis_ref = float(st.session_state.get("input_target_utbk_val", saved_target_default))

            # 1. Grafik Tren Rata-rata Total UTBK
            agg_utbk_main = (
                filtered_df.groupby("nama_to", as_index=False)
                .agg(
                    mean_val=("total_utbk", "mean"),
                    max_val=("total_utbk", "max"),
                    min_val=("total_utbk", "min"),
                    jumlah_siswa=("nama", "nunique")
                )
            )
            agg_utbk_main["nama_to"] = pd.Categorical(agg_utbk_main["nama_to"], categories=urutan_to, ordered=True)
            agg_utbk_main = agg_utbk_main.sort_values("nama_to").reset_index(drop=True)

            with st.container(border=True):
                fig_utbk_main = go.Figure()

                if not show_labels and len(filtered_df["nama"].unique()) > 1:
                    fig_utbk_main.add_trace(go.Scatter(
                        x=agg_utbk_main["nama_to"].astype(str),
                        y=agg_utbk_main["max_val"],
                        mode="lines",
                        line=dict(width=0),
                        showlegend=False,
                        hoverinfo="skip"
                    ))
                    fig_utbk_main.add_trace(go.Scatter(
                        x=agg_utbk_main["nama_to"].astype(str),
                        y=agg_utbk_main["min_val"],
                        mode="lines",
                        line=dict(width=0),
                        fill="tonexty",
                        fillcolor="rgba(2, 132, 199, 0.14)",
                        name="Rentang Min - Maks Siswa",
                        hovertemplate="<b>%{x}</b><br>Skor Terendah: %{y:.2f}<extra></extra>"
                    ))

                fig_utbk_main.add_trace(go.Scatter(
                    x=agg_utbk_main["nama_to"].astype(str),
                    y=agg_utbk_main["mean_val"],
                    mode="lines+markers+text",
                    name="Rata-rata Skor UTBK",
                    line=dict(color="#0F172A", width=3),
                    marker=dict(size=9, color="#0284C7", line=dict(color="#FFFFFF", width=2)),
                    text=[f"{v:.1f}" for v in agg_utbk_main["mean_val"]],
                    textposition="top center",
                    textfont=dict(size=11, color="#0F172A"),
                    hovertemplate="<b>Seri TO:</b> %{x}<br><b>Rata-rata UTBK:</b> %{y:.2f}<extra></extra>"
                ))

                fig_utbk_main.add_hline(
                    y=target_garis_ref,
                    line_dash="dash",
                    line_color="#059669",
                    line_width=2,
                    annotation_text=f"Target UTBK ({target_garis_ref:g})",
                    annotation_position="top left",
                    annotation_font=dict(color="#059669", size=11)
                )

                fig_utbk_main.update_layout(title="📈 Tren Rata-rata Skor UTBK Antar Seri TO vs Target")
                y_refs_main = (
                    agg_utbk_main["mean_val"].tolist()
                    + agg_utbk_main["min_val"].tolist()
                    + agg_utbk_main["max_val"].tolist()
                    + [target_garis_ref]
                )
                fig_utbk_main = terapkan_gaya_plotly(fig_utbk_main, height=410)
                fig_utbk_main = terapkan_zona_skor_grafik(fig_utbk_main, y_refs_main, mode_skala=mode_skala_y)
                st.plotly_chart(fig_utbk_main, use_container_width=True)

            # 2. Grafik Tren 7 Sub-tes UTBK
            with st.container(border=True):
                fig_utbk_sub = go.Figure()
                sub_y_refs = [target_garis_ref]

                for idx, (col_db, label_sub) in enumerate(utbk_labels.items()):
                    if label_sub not in sel_sub_tren:
                        continue
                    agg_sub = filtered_df.groupby("nama_to", as_index=False)[col_db].mean()
                    agg_sub["nama_to"] = pd.Categorical(agg_sub["nama_to"], categories=urutan_to, ordered=True)
                    agg_sub = agg_sub.sort_values("nama_to")

                    vals_s = agg_sub[col_db].tolist()
                    sub_y_refs.extend(vals_s)
                    warna_g = PALET_GARIS_HARMONIS[idx % len(PALET_GARIS_HARMONIS)]

                    fig_utbk_sub.add_trace(go.Scatter(
                        x=agg_sub["nama_to"].astype(str),
                        y=vals_s,
                        mode="lines+markers+text" if show_labels else "lines+markers",
                        name=label_sub,
                        line=dict(color=warna_g, width=2.4),
                        marker=dict(size=7, color=warna_g),
                        text=[f"{v:.0f}" for v in vals_s] if show_labels else None,
                        textposition="top center",
                        textfont=dict(size=9.5, color=warna_g),
                        hovertemplate=f"<b>{label_sub}</b><br>Seri TO: %{{x}}<br>Skor: %{{y:.2f}}<extra></extra>"
                    ))

                fig_utbk_sub.add_hline(
                    y=target_garis_ref,
                    line_dash="dash",
                    line_color="#059669",
                    line_width=1.8,
                    annotation_text=f"Target ({target_garis_ref:g})",
                    annotation_position="top left",
                    annotation_font=dict(color="#059669", size=10.5)
                )

                fig_utbk_sub.update_layout(title="🧭 Perbandingan Tren Rata-rata per Sub-tes UTBK Antar Seri TO")
                fig_utbk_sub = terapkan_gaya_plotly(fig_utbk_sub, height=440)
                fig_utbk_sub = terapkan_zona_skor_grafik(fig_utbk_sub, sub_y_refs, mode_skala=mode_skala_y)
                st.plotly_chart(fig_utbk_sub, use_container_width=True)

            # 3. Ringkasan Tabel Rata-rata per Seri TO
            with st.container(border=True):
                st.markdown("##### 📊 Rekap Rata-rata Skor per Seri TO & Sub-tes")
                rekap_to_rows = []
                for s_to in urutan_to:
                    df_s = filtered_df[filtered_df["nama_to"] == s_to]
                    row_to = {
                        "Seri TO": s_to,
                        "Tanggal": str(df_s["tanggal"].iloc[0]),
                        "Jml Data": int(len(df_s)),
                        "PU": round(float(df_s["utbk_pu"].mean()), 2),
                        "PK": round(float(df_s["utbk_pk"].mean()), 2),
                        "PPU": round(float(df_s["utbk_ppu"].mean()), 2),
                        "PBM": round(float(df_s["utbk_pbm"].mean()), 2),
                        "Lit. Indo": round(float(df_s["utbk_lit_indo"].mean()), 2),
                        "Lit. Ing": round(float(df_s["utbk_lit_ing"].mean()), 2),
                        "PM": round(float(df_s["utbk_pm"].mean()), 2),
                        "Rata-rata UTBK": round(float(df_s["total_utbk"].mean()), 2)
                    }
                    rekap_to_rows.append(row_to)
                render_tabel_tanpa_garis(
                    pd.DataFrame(rekap_to_rows),
                    right_cols=["Jml Data", "PU", "PK", "PPU", "PBM", "Lit. Indo", "Lit. Ing", "PM", "Rata-rata UTBK"],
                    accent_cols=["Rata-rata UTBK"],
                    muted_cols=["Tanggal"]
                )

        with tab_data:
            st.write("")
            with st.container(border=True):
                td_c1, td_c2 = st.columns([2, 1.2])
                with td_c1:
                    cari_kata = st.text_input(
                        "🔍 Cari Nama Siswa, NIS, atau Seri TO",
                        placeholder="Ketik nama siswa, NIS, atau nama TO...",
                        key="search_tabel_lengkap"
                    ).strip().lower()
                with td_c2:
                    urut_opsi = st.selectbox(
                        "Urutkan Tabel",
                        [
                            "Rata-rata UTBK Tertinggi",
                            "Rata-rata UTBK Terendah",
                            "Tanggal Terbaru",
                            "Tanggal Terlama",
                            "Nama Siswa (A - Z)"
                        ],
                        key="sort_tabel_lengkap"
                    )

                df_tampil = filtered_df.copy()
                if cari_kata:
                    mask_cari = (
                        df_tampil["nama"].str.lower().str.contains(cari_kata, na=False)
                        | df_tampil["nis"].str.lower().str.contains(cari_kata, na=False)
                        | df_tampil["nama_to"].str.lower().str.contains(cari_kata, na=False)
                    )
                    df_tampil = df_tampil[mask_cari]

                if urut_opsi == "Rata-rata UTBK Tertinggi":
                    df_tampil = df_tampil.sort_values(by=["total_utbk", "tanggal"], ascending=[False, False])
                elif urut_opsi == "Rata-rata UTBK Terendah":
                    df_tampil = df_tampil.sort_values(by=["total_utbk", "tanggal"], ascending=[True, True])
                elif urut_opsi == "Tanggal Terbaru":
                    df_tampil = df_tampil.sort_values(by=["tanggal", "id"], ascending=[False, False])
                elif urut_opsi == "Tanggal Terlama":
                    df_tampil = df_tampil.sort_values(by=["tanggal", "id"], ascending=[True, True])
                else:
                    df_tampil = df_tampil.sort_values(by=["nama", "tanggal"], ascending=[True, True])

                df_view = df_tampil[[
                    "id", "nis", "nama", "kategori", "nama_to", "tanggal",
                    "utbk_pu", "utbk_pk", "utbk_ppu", "utbk_pbm",
                    "utbk_lit_indo", "utbk_lit_ing", "utbk_pm", "total_utbk"
                ]].copy()
                df_view.columns = [
                    "ID", "NIS", "Nama Siswa", "Kategori", "Seri TO", "Tanggal",
                    "PU", "PK", "PPU", "PBM", "Lit. Indo", "Lit. Ing", "PM", "Rata-rata UTBK"
                ]

                st.caption(f"Menampilkan **{len(df_view)}** dari **{len(filtered_df)}** record hasil filter.")
                render_tabel_tanpa_garis(
                    df_view,
                    height=480,
                    right_cols=["ID", "PU", "PK", "PPU", "PBM", "Lit. Indo", "Lit. Ing", "PM", "Rata-rata UTBK"],
                    accent_cols=["Rata-rata UTBK"],
                    muted_cols=["ID", "Tanggal"]
                )

                st.write("")
                dl_c1, dl_c2 = st.columns(2)
                with dl_c1:
                    buf_xlsx = io.BytesIO()
                    with pd.ExcelWriter(buf_xlsx, engine="openpyxl") as writer:
                        df_tampil.to_excel(writer, index=False, sheet_name="Data_UTBK")
                    buf_xlsx.seek(0)
                    st.download_button(
                        label="📥 Unduh Data Terfilter (.xlsx)",
                        data=buf_xlsx.getvalue(),
                        file_name=f"rekap_nilai_utbk_{date.today()}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
                with dl_c2:
                    csv_bytes = df_tampil.to_csv(index=False).encode("utf-8")
                    st.download_button(
                        label="📥 Unduh Data Terfilter (.csv)",
                        data=csv_bytes,
                        file_name=f"rekap_nilai_utbk_{date.today()}.csv",
                        mime="text/csv",
                        use_container_width=True
                    )

# ==========================================
# 2. TAMBAH DATA TO & AUTO-SYNC (ADMIN)
# ==========================================
elif menu == "➕ Tambah Data TO (Admin)":
    if not (st.session_state.logged_in and st.session_state.role == "admin"):
        st.error("⛔ Akses ditolak. Silakan login sebagai Admin terlebih dahulu.")
        st.stop()

    st.markdown("""
        <div class="dashboard-header">
            <h1 class="dashboard-title">➕ Tambah Data Try Out & Integrasi Google Sheets</h1>
            <p class="dashboard-subtitle">Hubungkan tautan Google Sheets / Drive untuk sinkronisasi otomatis, unggah file Excel/CSV multi-sheet, atau input manual satuan.</p>
        </div>
    """, unsafe_allow_html=True)

    tab_gsheet, tab_upload, tab_manual = st.tabs([
        "🔗 Sinkronisasi Google Sheets / Drive",
        "📤 Upload File Excel / CSV",
        "✍️ Input Manual Satuan"
    ])

    with tab_gsheet:
        with st.container(border=True):
            st.markdown("##### 🔗 Pengaturan Koneksi Google Sheets / Google Drive")
            st.info(
                "Pastikan akses file Google Sheets atau Excel di Google Drive telah diatur ke "
                "**Siapa saja yang memiliki link dapat melihat (Anyone with the link → Viewer)**. "
                "Mendukung format **Tabel Datar** maupun **Multi-Sheet Per Siswa** (`Subtes / Komponen` di kolom A)."
            )

            cur_url = get_setting("gsheet_sync_url", "")
            cur_enabled = get_setting("gsheet_sync_enabled", "0") == "1"
            cur_cooldown = int(get_setting("gsheet_sync_cooldown", "20") or "20")

            inp_url = st.text_input(
                "Tautan Google Sheets / Google Drive (.xlsx)",
                value=cur_url,
                placeholder="https://docs.google.com/spreadsheets/d/1AbCdEfGhIjKlMnOpQrStUvWxYz/edit?usp=sharing"
            )
            gs_c1, gs_c2 = st.columns([2, 1])
            with gs_c1:
                chk_auto_sync = st.checkbox(
                    "Aktifkan Auto-Sync Otomatis setiap Dashboard dibuka atau di-reload",
                    value=cur_enabled
                )
            with gs_c2:
                inp_cooldown = st.number_input(
                    "Jeda Cek Otomatis (detik)",
                    min_value=5,
                    max_value=3600,
                    value=cur_cooldown,
                    step=5
                )

            btn_g1, btn_g2 = st.columns([2, 1])
            with btn_g1:
                if st.button("💾 Simpan Tautan & Sinkronkan Sekarang", type="primary", use_container_width=True):
                    if not inp_url.strip():
                        st.warning("Masukkan tautan Google Sheets atau Google Drive terlebih dahulu.")
                    else:
                        set_setting("gsheet_sync_url", inp_url.strip())
                        set_setting("gsheet_sync_enabled", "1" if chk_auto_sync else "0")
                        set_setting("gsheet_sync_cooldown", str(int(inp_cooldown)))
                        with st.spinner("Mengunduh & memproses spreadsheet dari Google..."):
                            res_sync = jalankan_sinkronisasi_link(force=True)
                        if res_sync.get("ok"):
                            st.success(f"✅ {res_sync.get('msg', 'Sinkronisasi berhasil!')}")
                        else:
                            st.error(f"❌ {res_sync.get('msg', 'Sinkronisasi gagal.')}")
            with btn_g2:
                if st.button("🔌 Putuskan Tautan", use_container_width=True):
                    set_setting("gsheet_sync_enabled", "0")
                    set_setting("gsheet_sync_url", "")
                    set_setting("gsheet_last_hash", "")
                    set_setting("gsheet_last_status", "Diputuskan oleh Admin")
                    st.toast("Tautan Google Sheets berhasil diputuskan.", icon="🔌")
                    st.rerun()

            st.divider()
            last_sync_t = get_setting("gsheet_last_sync_time", "Belum pernah")
            last_sync_s = get_setting("gsheet_last_status", "Belum terhubung")
            st.markdown(f"**Status Terakhir:** `{last_sync_s}` &nbsp;•&nbsp; **Waktu Cek:** `{last_sync_t}`")

    with tab_upload:
        with st.container(border=True):
            st.markdown("##### 📤 Import File Excel (.xlsx) atau CSV (.csv)")
            st.caption("Sistem otomatis mengenali struktur **Multi-Sheet Per Siswa** maupun **Tabel Datar** serta mencegah duplikasi.")

            # Tombol unduh template Excel standar
            df_template = pd.DataFrame([
                {
                    "nis": "SISWA-01",
                    "nama": "Contoh Siswa",
                    "kategori": "Internal",
                    "nama_to": "TO 1",
                    "tanggal": str(date.today()),
                    "utbk_pu": 680,
                    "utbk_pk": 710,
                    "utbk_ppu": 665,
                    "utbk_pbm": 690,
                    "utbk_lit_indo": 720,
                    "utbk_lit_ing": 705,
                    "utbk_pm": 730,
                    "total_utbk": 700.0
                }
            ])
            buf_tpl = io.BytesIO()
            with pd.ExcelWriter(buf_tpl, engine="openpyxl") as writer:
                df_template.to_excel(writer, index=False, sheet_name="Template_TO")
            buf_tpl.seek(0)

            st.download_button(
                label="📄 Unduh Template Excel Standar (.xlsx)",
                data=buf_tpl.getvalue(),
                file_name="template_import_nilai_utbk.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

            st.write("")
            uploaded_file = st.file_uploader(
                "Pilih file Excel (.xlsx) atau CSV (.csv)",
                type=["xlsx", "xls", "csv"],
                key="admin_upload_to_file"
            )

            if uploaded_file is not None:
                raw_up = uploaded_file.read()
                sheet_pilihan_up = None

                if uploaded_file.name.lower().endswith((".xlsx", ".xls")):
                    try:
                        xl_meta = pd.ExcelFile(io.BytesIO(raw_up))
                        if len(xl_meta.sheet_names) > 1:
                            sheet_pilihan_up = st.selectbox(
                                "Pilih Sheet (jika file berupa Tabel Datar multi-tab; otomatis diabaikan jika terdeteksi Multi-Sheet Per Siswa)",
                                options=xl_meta.sheet_names,
                                key="admin_upload_sheet_select"
                            )
                    except Exception:
                        pass

                with get_connection() as conn:
                    df_db_existing = pd.read_sql_query("SELECT * FROM nilai_to", conn)

                df_parsed, err_up, fmt_up, catatan_dbl_up = parse_bytes_spreadsheet(
                    raw_bytes=raw_up,
                    filename=uploaded_file.name,
                    existing_df=df_db_existing,
                    pertahankan_id=False,
                    sheet_pilihan=sheet_pilihan_up
                )

                if err_up or df_parsed is None:
                    st.error(f"❌ {err_up}")
                else:
                    st.success(f"✅ Berhasil membaca **{len(df_parsed)} record** dengan format **{fmt_up}**.")
                    for note_d in catatan_dbl_up:
                        st.warning(f"⚠️ {note_d}")

                    mode_simpan_up = st.radio(
                        "Aturan Penanganan Data Double saat Simpan",
                        [
                            "Perbarui jika NIS / Nama + Seri TO sudah ada (Upsert)",
                            "Lewati jika data double sudah ada (Skip Double)",
                            "Tambahkan semua baris tanpa cek duplikat"
                        ],
                        key="mode_simpan_upload_radio"
                    )

                    render_tabel_tanpa_garis(
                        df_parsed.head(25),
                        height=320,
                        right_cols=SUB_UTBK_COLS + ["total_utbk"],
                        accent_cols=["total_utbk"]
                    )
                    if len(df_parsed) > 25:
                        st.caption(f"Menampilkan 25 baris pertama dari total {len(df_parsed)} record siap simpan.")

                    st.write("")
                    if st.button("💾 Simpan Semua Data ke Database", type="primary", use_container_width=True):
                        ins_n, upd_n, skp_n = simpan_batch_nilai_to(df_parsed, mode_simpan_up)
                        st.success(
                            f"✅ Proses import selesai! **+{ins_n}** data baru ditambahkan, "
                            f"**{upd_n}** data diperbarui, **{skp_n}** data dilewati."
                        )

    with tab_manual:
        with st.container(border=True):
            st.markdown("##### ✍️ Form Input Nilai Try Out Satuan")
            with st.form("form_input_manual_to"):
                m_c1, m_c2, m_c3 = st.columns([1, 1.6, 1])
                with m_c1:
                    in_nis = st.text_input("NIS / ID Siswa", placeholder="SISWA-01")
                with m_c2:
                    in_nama = st.text_input("Nama Lengkap Siswa", placeholder="Budi Santoso")
                with m_c3:
                    in_kategori = st.selectbox("Kategori TO", ["Internal", "Eksternal"])

                m_c4, m_c5 = st.columns([1.5, 1])
                with m_c4:
                    in_nama_to = st.text_input("Nama / Seri TO", placeholder="TO 1")
                with m_c5:
                    in_tanggal = st.date_input("Tanggal Pelaksanaan", value=date.today())

                st.markdown("**Skor 7 Sub-tes UTBK:**")
                s_c1, s_c2, s_c3, s_c4 = st.columns(4)
                with s_c1:
                    in_pu = st.number_input("Penalaran Umum (PU)", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                    in_lit_indo = st.number_input("Literasi B. Indonesia", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                with s_c2:
                    in_pk = st.number_input("Penget. Kuantitatif (PK)", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                    in_lit_ing = st.number_input("Literasi B. Inggris", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                with s_c3:
                    in_ppu = st.number_input("PPU", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                    in_pm = st.number_input("Penalaran Matematika (PM)", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                with s_c4:
                    in_pbm = st.number_input("PBM", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                    in_tot_override = st.number_input(
                        "Rata-rata UTBK (0 = Hitung Otomatis)",
                        min_value=0.0,
                        max_value=1000.0,
                        value=0.0,
                        step=0.01
                    )

                mode_manual = st.selectbox(
                    "Jika Siswa + Seri TO sudah ada:",
                    [
                        "Perbarui jika NIS / Nama + Seri TO sudah ada (Upsert)",
                        "Lewati jika data double sudah ada (Skip Double)"
                    ]
                )

                submitted_manual = st.form_submit_button("💾 Simpan Data Nilai TO", type="primary", use_container_width=True)
                if submitted_manual:
                    if not in_nis.strip() or not in_nama.strip() or not in_nama_to.strip():
                        st.error("❌ NIS, Nama Siswa, dan Seri TO wajib diisi.")
                    else:
                        tot_calc = (
                            round(float(in_tot_override), 2)
                            if float(in_tot_override) > 0
                            else round((in_pu + in_pk + in_ppu + in_pbm + in_lit_indo + in_lit_ing + in_pm) / 7.0, 2)
                        )
                        df_one = pd.DataFrame([{
                            "nis": in_nis.strip(),
                            "nama": in_nama.strip(),
                            "kategori": in_kategori,
                            "nama_to": in_nama_to.strip(),
                            "tanggal": str(in_tanggal),
                            "utbk_pu": float(in_pu),
                            "utbk_pk": float(in_pk),
                            "utbk_ppu": float(in_ppu),
                            "utbk_pbm": float(in_pbm),
                            "utbk_lit_indo": float(in_lit_indo),
                            "utbk_lit_ing": float(in_lit_ing),
                            "utbk_pm": float(in_pm),
                            "total_utbk": tot_calc
                        }])
                        ins_m, upd_m, skp_m = simpan_batch_nilai_to(df_one, mode_manual)
                        if ins_m > 0:
                            st.success(f"✅ Data **{in_nama.strip()}** ({in_nama_to.strip()}) berhasil ditambahkan (Rata-rata: **{tot_calc:.2f}**).")
                        elif upd_m > 0:
                            st.success(f"✅ Data **{in_nama.strip()}** ({in_nama_to.strip()}) berhasil diperbarui (Rata-rata: **{tot_calc:.2f}**).")
                        else:
                            st.info("ℹ️ Data dilewati karena record dengan siswa dan seri TO yang sama sudah ada.")

# ==========================================
# 3. EDIT / HAPUS & BERSIHKAN DATA DOUBLE (ADMIN)
# ==========================================
elif menu == "✏️ Edit / Hapus Data TO (Admin)":
    if not (st.session_state.logged_in and st.session_state.role == "admin"):
        st.error("⛔ Akses ditolak. Silakan login sebagai Admin terlebih dahulu.")
        st.stop()

    st.markdown("""
        <div class="dashboard-header">
            <h1 class="dashboard-title">✏️ Edit, Hapus & Pembersihan Data Double (Admin)</h1>
            <p class="dashboard-subtitle">Perbarui nilai satuan, lakukan sinkronisasi edit massal via Excel, atau bersihkan record duplikat secara otomatis.</p>
        </div>
    """, unsafe_allow_html=True)

    with get_connection() as conn:
        df_all_admin = pd.read_sql_query("SELECT * FROM nilai_to ORDER BY tanggal DESC, id DESC", conn)

    tab_edit_satuan, tab_edit_massal, tab_dedup, tab_reset = st.tabs([
        "📝 Edit / Hapus Satuan",
        "📊 Edit Massal via Excel",
        "🔍 Deteksi & Bersihkan Data Double",
        "⚠️ Reset / Hapus Massal"
    ])

    with tab_edit_satuan:
        if df_all_admin.empty:
            st.info("Belum ada data nilai TO di database.")
        else:
            with st.container(border=True):
                opsi_record = {
                    int(r["id"]): f"[ID #{r['id']}] {r['nama']} ({r['nis']}) — {r['nama_to']} | Tgl: {r['tanggal']} | Rata2: {r['total_utbk']:.2f}"
                    for _, r in df_all_admin.iterrows()
                }
                sel_id_edit = st.selectbox(
                    "Pilih Record Nilai TO yang Akan Diedit / Dihapus",
                    options=list(opsi_record.keys()),
                    format_func=lambda x: opsi_record[x],
                    key="admin_select_edit_id"
                )
                row_cur = df_all_admin[df_all_admin["id"] == sel_id_edit].iloc[0]

                with st.form("form_edit_satuan_to"):
                    ec1, ec2, ec3 = st.columns([1, 1.6, 1])
                    with ec1:
                        ed_nis = st.text_input("NIS", value=str(row_cur["nis"]))
                    with ec2:
                        ed_nama = st.text_input("Nama Siswa", value=str(row_cur["nama"]))
                    with ec3:
                        ed_kategori = st.selectbox(
                            "Kategori",
                            ["Internal", "Eksternal"],
                            index=0 if str(row_cur["kategori"]) == "Internal" else 1
                        )

                    ec4, ec5 = st.columns([1.5, 1])
                    with ec4:
                        ed_nama_to = st.text_input("Seri TO", value=str(row_cur["nama_to"]))
                    with ec5:
                        try:
                            tgl_def = pd.to_datetime(row_cur["tanggal"]).date()
                        except Exception:
                            tgl_def = date.today()
                        ed_tanggal = st.date_input("Tanggal", value=tgl_def)

                    es1, es2, es3, es4 = st.columns(4)
                    with es1:
                        ed_pu = st.number_input("PU", min_value=0.0, max_value=1000.0, value=float(row_cur["utbk_pu"]), step=0.5)
                        ed_lindo = st.number_input("Lit. Indo", min_value=0.0, max_value=1000.0, value=float(row_cur["utbk_lit_indo"]), step=0.5)
                    with es2:
                        ed_pk = st.number_input("PK", min_value=0.0, max_value=1000.0, value=float(row_cur["utbk_pk"]), step=0.5)
                        ed_ling = st.number_input("Lit. Ing", min_value=0.0, max_value=1000.0, value=float(row_cur["utbk_lit_ing"]), step=0.5)
                    with es3:
                        ed_ppu = st.number_input("PPU", min_value=0.0, max_value=1000.0, value=float(row_cur["utbk_ppu"]), step=0.5)
                        ed_pm = st.number_input("PM", min_value=0.0, max_value=1000.0, value=float(row_cur["utbk_pm"]), step=0.5)
                    with es4:
                        ed_pbm = st.number_input("PBM", min_value=0.0, max_value=1000.0, value=float(row_cur["utbk_pbm"]), step=0.5)
                        recalc_chk = st.checkbox("Hitung ulang Rata-rata otomatis dari 7 sub-tes", value=True)

                    btn_save_ed = st.form_submit_button("💾 Simpan Perubahan Record", type="primary", use_container_width=True)
                    if btn_save_ed:
                        new_tot = (
                            round((ed_pu + ed_pk + ed_ppu + ed_pbm + ed_lindo + ed_ling + ed_pm) / 7.0, 2)
                            if recalc_chk
                            else float(row_cur["total_utbk"])
                        )
                        with get_connection() as conn:
                            cur = conn.cursor()
                            cur.execute("""
                                UPDATE nilai_to SET
                                    nis=?, nama=?, kategori=?, nama_to=?, tanggal=?,
                                    utbk_pu=?, utbk_pk=?, utbk_ppu=?, utbk_pbm=?,
                                    utbk_lit_indo=?, utbk_lit_ing=?, utbk_pm=?, total_utbk=?
                                WHERE id=?
                            """, (
                                ed_nis.strip(), ed_nama.strip(), ed_kategori, ed_nama_to.strip(), str(ed_tanggal),
                                float(ed_pu), float(ed_pk), float(ed_ppu), float(ed_pbm),
                                float(ed_lindo), float(ed_ling), float(ed_pm), new_tot, int(sel_id_edit)
                            ))
                            conn.commit()
                        st.success(f"✅ Record ID #{sel_id_edit} berhasil diperbarui (Rata-rata baru: {new_tot:.2f}).")
                        st.rerun()

                st.divider()
                del_c1, del_c2 = st.columns([2, 1])
                with del_c1:
                    konfirm_hapus_satu = st.checkbox(f"Saya yakin ingin menghapus record ID #{sel_id_edit} ({row_cur['nama']} - {row_cur['nama_to']})")
                with del_c2:
                    if st.button("🗑️ Hapus Record Ini", disabled=not konfirm_hapus_satu, use_container_width=True):
                        with get_connection() as conn:
                            cur = conn.cursor()
                            cur.execute("DELETE FROM nilai_to WHERE id=?", (int(sel_id_edit),))
                            conn.commit()
                        st.toast(f"Record ID #{sel_id_edit} dihapus.", icon="🗑️")
                        st.rerun()

    with tab_edit_massal:
        with st.container(border=True):
            st.markdown("##### 📊 Sinkronisasi & Edit Massal via Excel")
            st.caption("Unduh seluruh data database saat ini (beserta kolom `id`), edit di Excel, lalu unggah kembali untuk memperbarui banyak baris sekaligus.")

            if not df_all_admin.empty:
                buf_massal = io.BytesIO()
                with pd.ExcelWriter(buf_massal, engine="openpyxl") as writer:
                    df_all_admin.sort_values(by=["id"], ascending=True).to_excel(writer, index=False, sheet_name="Edit_Massal")
                buf_massal.seek(0)
                st.download_button(
                    label="📥 Unduh Seluruh Database untuk Edit Massal (.xlsx)",
                    data=buf_massal.getvalue(),
                    file_name=f"database_utbk_massal_{date.today()}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

            st.write("")
            file_massal = st.file_uploader(
                "Unggah File Excel (.xlsx) Hasil Edit Massal",
                type=["xlsx", "xls", "csv"],
                key="upload_edit_massal"
            )
            if file_massal is not None:
                df_siap_m, err_m, fmt_m, _ = parse_bytes_spreadsheet(
                    raw_bytes=file_massal.read(),
                    filename=file_massal.name,
                    existing_df=df_all_admin,
                    pertahankan_id=True
                )
                if err_m or df_siap_m is None:
                    st.error(f"❌ {err_m}")
                else:
                    df_prev_m, upd_tuples, ins_tuples = analisis_perubahan_spreadsheet(
                        df_siap=df_siap_m,
                        df_db=df_all_admin,
                        auto_recalc_utbk=True
                    )
                    st.info(
                        f"Format terdeteksi: **{fmt_m}** — Ditemukan **{len(upd_tuples)}** baris diperbarui "
                        f"dan **{len(ins_tuples)}** baris data baru."
                    )
                    render_tabel_tanpa_garis(
                        df_prev_m,
                        height=340,
                        right_cols=["Rata2 UTBK"],
                        accent_cols=["Status", "Rata2 UTBK"]
                    )
                    if len(upd_tuples) > 0 or len(ins_tuples) > 0:
                        if st.button("✅ Terapkan Semua Perubahan & Data Baru", type="primary", use_container_width=True):
                            with get_connection() as conn:
                                cur = conn.cursor()
                                if upd_tuples:
                                    cur.executemany("""
                                        UPDATE nilai_to SET
                                            nis=?, nama=?, kategori=?, nama_to=?, tanggal=?,
                                            utbk_pu=?, utbk_pk=?, utbk_ppu=?, utbk_pbm=?,
                                            utbk_lit_indo=?, utbk_lit_ing=?, utbk_pm=?, total_utbk=?
                                        WHERE id=?
                                    """, upd_tuples)
                                if ins_tuples:
                                    cur.executemany("""
                                        INSERT INTO nilai_to (
                                            nis, nama, kategori, nama_to, tanggal,
                                            utbk_pu, utbk_pk, utbk_ppu, utbk_pbm,
                                            utbk_lit_indo, utbk_lit_ing, utbk_pm, total_utbk
                                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                    """, ins_tuples)
                                conn.commit()
                            st.success(f"✅ Berhasil memperbarui {len(upd_tuples)} baris dan menambahkan {len(ins_tuples)} baris baru!")
                            st.rerun()

    with tab_dedup:
        with st.container(border=True):
            st.markdown("##### 🔍 Deteksi & Bersihkan Data Double (Duplikat)")
            df_dbl_rep, ids_to_del = deteksi_data_double_db(df_all_admin)
            if df_dbl_rep.empty:
                st.success("✅ Tidak ditemukan data double (duplikat) di dalam database. Semua record unik!")
            else:
                st.warning(
                    f"⚠️ Ditemukan **{len(ids_to_del)} record duplikat** yang siap dibersihkan "
                    "(record dengan isian sub-tes paling lengkap dan ID terbaru otomatis dipertahankan)."
                )
                render_tabel_tanpa_garis(
                    df_dbl_rep,
                    height=360,
                    right_cols=["ID DB", "Rata2 UTBK"],
                    accent_cols=["Status Rekomendasi", "Rata2 UTBK"]
                )
                st.write("")
                if st.button("🧹 Bersihkan Semua Data Double Sekarang", type="primary", use_container_width=True):
                    with get_connection() as conn:
                        cur = conn.cursor()
                        ph = ",".join(["?"] * len(ids_to_del))
                        cur.execute(f"DELETE FROM nilai_to WHERE id IN ({ph})", ids_to_del)
                        conn.commit()
                    st.success(f"✅ Berhasil menghapus {len(ids_to_del)} baris data double!")
                    st.rerun()

    with tab_reset:
        with st.container(border=True):
            st.markdown("##### ⚠️ Hapus per Seri TO atau Reset Database")
            if df_all_admin.empty:
                st.info("Database sudah kosong (0 record).")
            else:
                seri_list_del = sorted(df_all_admin["nama_to"].unique().tolist())
                rc1, rc2 = st.columns([2, 1])
                with rc1:
                    sel_to_del = st.selectbox("Pilih Seri TO yang Ingin Dihapus", seri_list_del, key="del_by_to_select")
                with rc2:
                    st.write("")
                    if st.button("🗑️ Hapus Seri TO Terpilih", use_container_width=True):
                        with get_connection() as conn:
                            cur = conn.cursor()
                            cur.execute("DELETE FROM nilai_to WHERE nama_to=?", (sel_to_del,))
                            conn.commit()
                        st.toast(f"Semua data pada seri '{sel_to_del}' telah dihapus.", icon="🗑️")
                        st.rerun()

                st.divider()
                chk_reset_all = st.checkbox("Saya paham tindakan ini akan menghapus SELURUH data nilai TO (kembali ke mode polosan)")
                if st.button("🔥 Kosongkan Seluruh Tabel Nilai TO", disabled=not chk_reset_all, use_container_width=True):
                    with get_connection() as conn:
                        cur = conn.cursor()
                        cur.execute("DELETE FROM nilai_to")
                        conn.commit()
                    set_setting("gsheet_last_hash", "")
                    st.success("✅ Seluruh data nilai TO berhasil dikosongkan.")
                    st.rerun()

# ==========================================
# 4. KELOLA AKUN USER (ADMIN)
# ==========================================
elif menu == "👥 Kelola Akun User (Admin)":
    if not (st.session_state.logged_in and st.session_state.role == "admin"):
        st.error("⛔ Akses ditolak. Silakan login sebagai Admin terlebih dahulu.")
        st.stop()

    st.markdown("""
        <div class="dashboard-header">
            <h1 class="dashboard-title">👥 Manajemen Akun Pengguna & Hak Akses</h1>
            <p class="dashboard-subtitle">Kelola daftar akun Admin dan Pelihat beserta pengaturan kata sandi terenkripsi SHA-256.</p>
        </div>
    """, unsafe_allow_html=True)

    with get_connection() as conn:
        df_users = pd.read_sql_query("SELECT email, role FROM users ORDER BY role ASC, email ASC", conn)

    u_c1, u_c2 = st.columns([1.2, 1])
    with u_c1:
        with st.container(border=True):
            st.markdown("##### 📋 Daftar Akun Terdaftar")
            df_users_show = df_users.copy()
            df_users_show.columns = ["Email / ID Pengguna", "Hak Akses (Role)"]
            df_users_show["Hak Akses (Role)"] = df_users_show["Hak Akses (Role)"].str.upper()
            render_tabel_tanpa_garis(df_users_show, accent_cols=["Hak Akses (Role)"])

    with u_c2:
        with st.container(border=True):
            st.markdown("##### ➕ Tambah / Perbarui Akun")
            with st.form("form_manage_user"):
                u_email = st.text_input("Email / ID Pengguna", placeholder="admin.baru@sekolah.sch.id")
                u_role = st.selectbox("Hak Akses (Role)", ["admin", "pelihat"])
                u_pass = st.text_input("Password Baru", type="password")
                btn_u_save = st.form_submit_button("💾 Simpan Akun", type="primary", use_container_width=True)
                if btn_u_save:
                    if not u_email.strip() or not u_pass.strip():
                        st.error("❌ Email/ID dan Password wajib diisi.")
                    else:
                        with get_connection() as conn:
                            cur = conn.cursor()
                            cur.execute(
                                "INSERT INTO users (email, password, role) VALUES (?, ?, ?) "
                                "ON CONFLICT(email) DO UPDATE SET password=excluded.password, role=excluded.role",
                                (u_email.strip().lower(), hash_password(u_pass.strip()), u_role)
                            )
                            conn.commit()
                        st.success(f"✅ Akun **{u_email.strip().lower()}** ({u_role.upper()}) berhasil disimpan.")
                        st.rerun()

        st.write("")
        with st.container(border=True):
            st.markdown("##### 🗑️ Hapus Akun Pengguna")
            hapus_kandidat = [e for e in df_users["email"].tolist() if e.lower() != st.session_state.email.lower()]
            if not hapus_kandidat:
                st.caption("Tidak ada akun lain yang dapat dihapus.")
            else:
                sel_del_user = st.selectbox("Pilih Akun yang Akan Dihapus", hapus_kandidat, key="del_user_select")
                if st.button("🗑️ Hapus Akun Terpilih", use_container_width=True):
                    with get_connection() as conn:
                        cur = conn.cursor()
                        cur.execute("DELETE FROM users WHERE email=?", (sel_del_user,))
                        cur.execute("DELETE FROM user_sessions WHERE email=?", (sel_del_user,))
                        conn.commit()
                    st.toast(f"Akun {sel_del_user} berhasil dihapus.", icon="🗑️")
                    st.rerun()
