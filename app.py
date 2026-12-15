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
import os
import time
import urllib.request
from datetime import date, datetime
from google import genai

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

# ==========================================
# HELPER INTEGRASI GEMINI AI UNTUK ANALISIS UTBK
# ==========================================
def get_gemini_api_key() -> str:
    key_db = get_setting("gemini_api_key", "").strip()
    if key_db:
        return key_db
    try:
        key_secret = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
        if key_secret:
            return key_secret
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY", "").strip()

def ringkas_data_untuk_gemini(
    filtered_df: pd.DataFrame,
    utbk_labels: dict,
    sel_siswa: str,
    sel_kategori: str,
    target_skor: float
) -> str:
    urutan_to = filtered_df.sort_values(["tanggal", "id"])["nama_to"].drop_duplicates().tolist()
    mean_total = float(filtered_df["total_utbk"].mean())
    max_total = float(filtered_df["total_utbk"].max())
    min_total = float(filtered_df["total_utbk"].min())
    gap_target = target_skor - mean_total

    baris_tren = []
    for seri in urutan_to:
        sub_to = filtered_df[filtered_df["nama_to"] == seri]
        baris_tren.append(f"- {seri}: Rata-rata {sub_to['total_utbk'].mean():.2f} ({len(sub_to)} data)")

    to_terakhir = urutan_to[-1]
    df_last = filtered_df[filtered_df["nama_to"] == to_terakhir]
    baris_subtes = []
    for col_db, label_sub in utbk_labels.items():
        if col_db in filtered_df.columns:
            m_all = float(filtered_df[col_db].mean())
            m_last = float(df_last[col_db].mean())
            baris_subtes.append(
                f"- {label_sub}: TO Terakhir ({to_terakhir}) = {m_last:.2f} | Rata-rata Semua TO = {m_all:.2f}"
            )

    konteks_subjek = (
        f"Individu Siswa: {sel_siswa}"
        if sel_siswa != "Semua Siswa"
        else f"Kelompok / Kelas ({filtered_df['nama'].nunique()} siswa, total {len(filtered_df)} record)"
    )

    return f"""
Subjek Evaluasi: {konteks_subjek}
Kategori Filter: {sel_kategori}
Target Skor UTBK: {target_skor:g}
Statistik Keseluruhan: Rata-rata = {mean_total:.2f}, Tertinggi = {max_total:.2f}, Terendah = {min_total:.2f}, Selisih ke Target = {gap_target:+.2f} poin

Perkembangan Antar Seri TO:
{chr(10).join(baris_tren)}

Rincian Skor Sub-tes UTBK:
{chr(10).join(baris_subtes)}
""".strip()

def generate_analisis_gemini(
    ringkasan_statistik: str,
    sel_siswa: str,
    target_skor: float,
    catatan_tambahan: str = "",
    model_name: str = "gemini-2.5-flash"
) -> tuple[str | None, str | None]:
    api_key = get_gemini_api_key()
    if not api_key:
        return None, "API Key Gemini belum diatur. Silakan isi di menu Admin (Kelola Akun User) atau Streamlit Secrets."

    gaya_bahasa = (
        f"Berikan evaluasi personal langsung untuk siswa **{sel_siswa}** dengan gaya mentor UTBK yang objektif, tajam, dan memotivasi."
        if sel_siswa != "Semua Siswa"
        else "Berikan evaluasi tingkat kelas/kelompok untuk pengajar/admin dengan gaya analis akademik yang sistematis."
    )

    prompt = f"""
Anda adalah Konsultan & Analis Data Evaluasi UTBK SNBT profesional.
{gaya_bahasa}

Berikut adalah data hasil Try Out UTBK aktual:
{ringkasan_statistik}

Instruksi Tambahan Pengguna: {catatan_tambahan if catatan_tambahan.strip() else "Tidak ada."}

Susun analisis dalam bahasa Indonesia menggunakan format Markdown yang rapi dengan struktur berikut:
1. **Ringkasan Eksekutif & Status Target ({target_skor:g})**: Evaluasi posisi skor saat ini terhadap target dan konsistensi tren antar TO.
2. **Diagnosis Kekuatan & Kelemahan Sub-tes**: Identifikasi 2 sub-tes penopang skor utama dan 2 sub-tes penghambat (bottleneck) beserta dampak poinnya.
3. **Simulasi Strategi Pengejaran Target**: Hitung pembagian kenaikan poin yang paling realistis pada tiap sub-tes agar rata-rata menembus {target_skor:g}.
4. **Rencana Aksi Belajar Konkret (2 Minggu ke Depan)**: Berikan 3-4 langkah latihan spesifik berdasarkan sub-tes terlemah tersebut.

Gunakan angka yang presisi sesuai data di atas dan hindari basa-basi pembuka/penutup.
""".strip()

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model_name,
            contents=prompt
        )
        return response.text, None
    except Exception as e:
        return None, f"Gagal terhubung ke Gemini API: {e}"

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
        tab_diagram, tab_evaluasi, tab_ai, tab_utbk, tab_data = st.tabs([
            "🎯 Diagram",
            "⚖️ Perbandingan TO & Target",
            "🤖 Analisis AI (Gemini)",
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

        with tab_ai:
            st.write("")
            target_aktif_ai = float(st.session_state.get("input_target_utbk_val", saved_target_default))
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div style="
                        background: linear-gradient(90deg, #E0F2FE 0%, #F3E8FF 60%, #F8FAFC 100%);
                        border-left: 4px solid #7C3AED;
                        padding: 12px 18px;
                        border-radius: 10px;
                        margin-bottom: 14px;
                    ">
                        <span style="font-size: 1.15rem; font-weight: 700; color: #0F172A;">🤖 Analisis Cerdas & Strategi UTBK (Gemini AI)</span><br>
                        <span style="font-size: 0.86rem; color: #475569;">
                            Subjek Aktif: <b style="color:#0F172A;">{html.escape(sel_siswa)}</b> &bull;
                            Sampel: <b style="color:#0F172A;">{len(filtered_df)} record</b> &bull;
                            Target Skor: <b style="color:#0F172A;">{target_aktif_ai:g}</b>
                        </span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                ai_c1, ai_c2 = st.columns([2.2, 1.0])
                with ai_c1:
                    catatan_prompt_ai = st.text_input(
                        "Fokus Pertanyaan / Jurusan Tujuan (Opsional)",
                        placeholder="Contoh: Target lolos Ilmu Komputer / Kedokteran, fokus strategi naikkan PK dan PM dalam 3 minggu...",
                        key="input_catatan_ai"
                    )
                with ai_c2:
                    pilihan_model_ai = st.selectbox(
                        "Model Gemini",
                        ["gemini-2.5-flash", "gemini-2.5-pro"],
                        help="Flash lebih cepat & hemat kuota; Pro untuk penalaran lebih mendalam.",
                        key="select_model_gemini"
                    )

                ringkasan_stat = ringkas_data_untuk_gemini(
                    filtered_df=filtered_df,
                    utbk_labels=utbk_labels,
                    sel_siswa=sel_siswa,
                    sel_kategori=f"{sel_kategori} ({sel_jenis_to})",
                    target_skor=target_aktif_ai
                )

                state_ai_key = (
                    f"{sel_siswa}|{sel_kategori}|{sel_jenis_to}|{','.join(sel_multi_to)}|"
                    f"{len(filtered_df)}|{round(float(filtered_df['total_utbk'].sum()), 2)}|"
                    f"{target_aktif_ai}|{pilihan_model_ai}|{catatan_prompt_ai.strip()}"
                )

                if st.button("✨ Generate Analisis & Strategi Belajar", type="primary", use_container_width=True):
                    with st.spinner("Gemini sedang menganalisis tren skor, sub-tes terlemah, dan simulasi target..."):
                        hasil_ai, err_ai = generate_analisis_gemini(
                            ringkasan_statistik=ringkasan_stat,
                            sel_siswa=sel_siswa,
                            target_skor=target_aktif_ai,
                            catatan_tambahan=catatan_prompt_ai,
                            model_name=pilihan_model_ai
                        )
                    if err_ai:
                        st.error(f"❌ {err_ai}")
                    else:
                        st.session_state["gemini_last_key"] = state_ai_key
                        st.session_state["gemini_last_output"] = hasil_ai

                if "gemini_last_output" in st.session_state and st.session_state["gemini_last_output"]:
                    if st.session_state.get("gemini_last_key") != state_ai_key:
                        st.info("ℹ️ Filter data berubah. Klik tombol di atas jika ingin memperbarui analisis sesuai filter terbaru.")

                    st.divider()
                    st.markdown(st.session_state["gemini_last_output"])

                    st.write("")
                    st.download_button(
                        label="📥 Unduh Hasil Analisis AI (.md)",
                        data=st.session_state["gemini_last_output"].encode("utf-8"),
                        file_name=f"analisis_gemini_{re.sub(r'[^a-zA-Z0-9]+', '_', sel_siswa.lower())}_{date.today()}.md",
                        mime="text/markdown"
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
                        padding: 12px 16px;
                        border-radius: 10px;
                        margin-bottom: 12px;
                    ">
                        <span style="font-size: 1.1rem; font-weight: 700; color: #0F172A;">📈 Grafik Perkembangan Rata-rata Skor UTBK Antar Seri TO</span><br>
                        <span style="font-size: 0.85rem; color: #475569;">
                            Cakupan Seri: <b style="color:#0F172A;">{html.escape(label_to_grafik)}</b> &bull;
                            Garis Target: <b style="color:#059669;">{active_target_line:g}</b>
                        </span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                if sel_siswa != "Semua Siswa":
                    df_line_tot = df_grafik_total.sort_values(["tanggal", "id"]).copy()
                    fig_tot = px.line(
                        df_line_tot,
                        x="nama_to",
                        y="total_utbk",
                        markers=True,
                        text=df_line_tot["total_utbk"].apply(lambda v: f"{v:.1f}") if show_labels else None,
                        custom_data=["tanggal", "Zona Skor"],
                        labels={"nama_to": "Seri Try Out", "total_utbk": "Rata-rata Skor UTBK"},
                        title=f"Tren Skor UTBK — {sel_siswa}"
                    )
                    fig_tot.update_traces(
                        line=dict(color="#0F172A", width=3),
                        marker=dict(size=9, color="#0284C7", line=dict(width=2, color="#FFFFFF")),
                        textposition="top center",
                        hovertemplate=(
                            "<b>%{x}</b> (%{customdata[0]})<br>"
                            "<b>Rata-rata UTBK:</b> %{y:.2f}<br>"
                            "<b>Zona Skor:</b> %{customdata[1]}<extra></extra>"
                        )
                    )
                    y_ref_tot = df_line_tot["total_utbk"].tolist() + [active_target_line]
                else:
                    df_agg_tot = (
                        df_grafik_total.groupby("nama_to", as_index=False)
                        .agg(
                            mean_utbk=("total_utbk", "mean"),
                            max_utbk=("total_utbk", "max"),
                            min_utbk=("total_utbk", "min"),
                            jml_siswa=("nama", "count")
                        )
                    )
                    df_agg_tot["nama_to"] = pd.Categorical(df_agg_tot["nama_to"], categories=urutan_to, ordered=True)
                    df_agg_tot = df_agg_tot.sort_values("nama_to")

                    fig_tot = go.Figure()
                    fig_tot.add_trace(go.Scatter(
                        x=df_agg_tot["nama_to"],
                        y=df_agg_tot["max_utbk"],
                        mode="lines",
                        line=dict(width=0),
                        showlegend=False,
                        hoverinfo="skip"
                    ))
                    fig_tot.add_trace(go.Scatter(
                        x=df_agg_tot["nama_to"],
                        y=df_agg_tot["min_utbk"],
                        mode="lines",
                        line=dict(width=0),
                        fill="tonexty",
                        fillcolor="rgba(2, 132, 199, 0.14)",
                        name="Rentang Min - Maks",
                        hovertemplate="<b>%{x}</b><br>Skor Terendah: %{y:.2f}<extra></extra>"
                    ))
                    fig_tot.add_trace(go.Scatter(
                        x=df_agg_tot["nama_to"],
                        y=df_agg_tot["mean_utbk"],
                        mode="lines+markers+text",
                        name="Rata-rata UTBK",
                        text=df_agg_tot["mean_utbk"].apply(lambda v: f"{v:.1f}"),
                        textposition="top center",
                        line=dict(color="#0F172A", width=3),
                        marker=dict(size=9, color="#0284C7", line=dict(width=2, color="#FFFFFF")),
                        customdata=df_agg_tot[["max_utbk", "min_utbk", "jml_siswa"]],
                        hovertemplate=(
                            "<b>%{x}</b> (%{customdata[2]} data)<br>"
                            "<b>Rata-rata:</b> %{y:.2f}<br>"
                            "<b>Tertinggi:</b> %{customdata[0]:.2f} | <b>Terendah:</b> %{customdata[1]:.2f}<extra></extra>"
                        )
                    ))
                    fig_tot.update_layout(
                        title="Tren Rata-rata Skor UTBK Semua Siswa Terfilter",
                        xaxis_title="Seri Try Out",
                        yaxis_title="Skor UTBK"
                    )
                    y_ref_tot = (
                        df_agg_tot["mean_utbk"].tolist()
                        + df_agg_tot["max_utbk"].tolist()
                        + df_agg_tot["min_utbk"].tolist()
                        + [active_target_line]
                    )

                fig_tot.add_hline(
                    y=active_target_line,
                    line_dash="dash",
                    line_color="#059669",
                    line_width=2,
                    annotation_text=f"Target UTBK ({active_target_line:g})",
                    annotation_position="top left",
                    annotation_font=dict(color="#059669", size=11)
                )
                fig_tot = terapkan_gaya_plotly(fig_tot, height=400, is_pie=False)
                fig_tot = terapkan_zona_skor_grafik(fig_tot, y_ref_tot, mode_skala=mode_skala_y)
                st.plotly_chart(fig_tot, use_container_width=True)

            st.write("")
            with st.container(border=True):
                st.markdown("##### 🧩 Perbandingan Tren 7 Sub-tes UTBK dalam Satu Grafik")
                df_sub_all_series = []
                y_all_sub_refs = [active_target_line]
                for idx_c, (col_db, label_sub) in enumerate(utbk_labels.items()):
                    agg_s = filtered_df.groupby("nama_to", as_index=False)[col_db].mean()
                    agg_s["nama_to"] = pd.Categorical(agg_s["nama_to"], categories=urutan_to, ordered=True)
                    agg_s = agg_s.sort_values("nama_to")
                    agg_s["Sub-tes"] = label_sub
                    agg_s = agg_s.rename(columns={col_db: "Skor"})
                    df_sub_all_series.append(agg_s)
                    y_all_sub_refs.extend(agg_s["Skor"].tolist())

                df_gabung_sub = pd.concat(df_sub_all_series, ignore_index=True)
                fig_multi_sub = px.line(
                    df_gabung_sub,
                    x="nama_to",
                    y="Skor",
                    color="Sub-tes",
                    markers=True,
                    color_discrete_sequence=PALET_GARIS_HARMONIS,
                    labels={"nama_to": "Seri Try Out", "Skor": "Skor Rata-rata Sub-tes"},
                    title="Dinamika Skor 7 Sub-tes UTBK Antar Seri TO"
                )
                fig_multi_sub.update_traces(line=dict(width=2.3), marker=dict(size=7))
                fig_multi_sub.add_hline(
                    y=active_target_line,
                    line_dash="dash",
                    line_color="#059669",
                    line_width=1.8,
                    annotation_text=f"Target ({active_target_line:g})",
                    annotation_position="top left",
                    annotation_font=dict(color="#059669", size=11)
                )
                fig_multi_sub = terapkan_gaya_plotly(fig_multi_sub, height=430, is_pie=False)
                fig_multi_sub = terapkan_zona_skor_grafik(fig_multi_sub, y_all_sub_refs, mode_skala=mode_skala_y)
                st.plotly_chart(fig_multi_sub, use_container_width=True)

            st.write("")
            st.markdown("#### 🔍 Grafik Rincian Masing-masing Sub-tes UTBK")
            subtest_list_grafik = list(utbk_labels.items())
            for i in range(0, len(subtest_list_grafik), 2):
                cols_g = st.columns(2)
                for j in range(2):
                    if i + j < len(subtest_list_grafik):
                        col_db, label_sub = subtest_list_grafik[i + j]
                        warna_garis = PALET_GARIS_HARMONIS[(i + j) % len(PALET_GARIS_HARMONIS)]
                        with cols_g[j]:
                            with st.container(border=True):
                                st.markdown("<span class='subtest-badge'>Tren Sub-tes</span>", unsafe_allow_html=True)
                                agg_single = filtered_df.groupby("nama_to", as_index=False)[col_db].mean()
                                agg_single["nama_to"] = pd.Categorical(agg_single["nama_to"], categories=urutan_to, ordered=True)
                                agg_single = agg_single.sort_values("nama_to")

                                fig_s = px.line(
                                    agg_single,
                                    x="nama_to",
                                    y=col_db,
                                    markers=True,
                                    text=agg_single[col_db].apply(lambda v: f"{v:.1f}"),
                                    labels={"nama_to": "Seri TO", col_db: "Skor"},
                                    title=label_sub
                                )
                                fig_s.update_traces(
                                    line=dict(color=warna_garis, width=2.6),
                                    marker=dict(size=8, color=warna_garis),
                                    textposition="top center"
                                )
                                fig_s.add_hline(
                                    y=active_target_line,
                                    line_dash="dot",
                                    line_color="#059669",
                                    line_width=1.4
                                )
                                fig_s = terapkan_gaya_plotly(fig_s, height=310, is_pie=False)
                                fig_s = terapkan_zona_skor_grafik(
                                    fig_s,
                                    agg_single[col_db].tolist() + [active_target_line],
                                    mode_skala=mode_skala_y
                                )
                                st.plotly_chart(fig_s, use_container_width=True)

        with tab_data:
            st.write("")
            with st.container(border=True):
                st.markdown("##### 📋 Tabel Rekapitulasi Data Nilai UTBK Lengkap")
                st.caption(f"Menampilkan {len(filtered_df)} record nilai sesuai filter aktif.")

                df_tampil = filtered_df[[
                    "id", "nis", "nama", "kategori", "nama_to", "tanggal",
                    "utbk_pu", "utbk_pk", "utbk_ppu", "utbk_pbm",
                    "utbk_lit_indo", "utbk_lit_ing", "utbk_pm", "total_utbk"
                ]].sort_values(by=["tanggal", "nama", "id"], ascending=[False, True, False]).copy()

                df_tampil["Kategori Skor"] = df_tampil["total_utbk"].apply(kategorikan_skor)
                df_tampil.columns = [
                    "ID", "NIS", "Nama Siswa", "Kategori", "Seri TO", "Tanggal",
                    "PU", "PK", "PPU", "PBM", "Lit. Indo", "Lit. Ing", "PM", "Rata-rata UTBK", "Rentang Skor"
                ]

                render_tabel_tanpa_garis(
                    df_tampil,
                    height=520,
                    right_cols=["ID", "PU", "PK", "PPU", "PBM", "Lit. Indo", "Lit. Ing", "PM", "Rata-rata UTBK"],
                    accent_cols=["Rata-rata UTBK"],
                    muted_cols=["ID", "NIS", "Tanggal"]
                )

                st.write("")
                dl_c1, dl_c2 = st.columns(2)
                with dl_c1:
                    csv_export = df_tampil.to_csv(index=False).encode("utf-8")
                    st.download_button(
                        label="📥 Unduh Data Terfilter (.csv)",
                        data=csv_export,
                        file_name=f"rekap_nilai_utbk_{date.today()}.csv",
                        mime="text/csv",
                        use_container_width=True
                    )
                with dl_c2:
                    xlsx_buf = io.BytesIO()
                    with pd.ExcelWriter(xlsx_buf, engine="openpyxl") as writer:
                        filtered_df[KOLOM_IMPORT_STANDAR].to_excel(writer, index=False, sheet_name="Data_UTBK")
                    st.download_button(
                        label="📊 Unduh Data Terfilter (.xlsx)",
                        data=xlsx_buf.getvalue(),
                        file_name=f"rekap_nilai_utbk_{date.today()}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )

# ==========================================
# 2. TAMBAH DATA TO & AUTO-SYNC GOOGLE SHEETS (ADMIN)
# ==========================================
elif menu == "➕ Tambah Data TO (Admin)":
    st.markdown("""
        <div class="dashboard-header">
            <h1 class="dashboard-title">➕ Tambah & Impor Data Nilai Try Out (Admin)</h1>
            <p class="dashboard-subtitle">Input manual satuan, impor massal dari file Excel/CSV (mendukung format multi-sheet per siswa), atau hubungkan Auto-Sync Google Sheets.</p>
        </div>
    """, unsafe_allow_html=True)

    tab_manual, tab_upload, tab_gsheet = st.tabs([
        "✍️ Input Manual Satuan",
        "📤 Upload Excel / CSV",
        "🔗 Auto-Sync Google Sheets / Drive"
    ])

    with tab_manual:
        with st.container(border=True):
            st.subheader("Form Input Nilai UTBK Siswa")
            with st.form("form_tambah_nilai_manual", clear_on_submit=True):
                c1, c2, c3 = st.columns(3)
                with c1:
                    in_nis = st.text_input("NIS / ID Siswa *", placeholder="Contoh: SISWA-01")
                    in_nama = st.text_input("Nama Lengkap Siswa *", placeholder="Contoh: Ahmad Fauzan")
                with c2:
                    in_kategori = st.selectbox("Kategori TO", ["Internal", "Eksternal"])
                    in_nama_to = st.text_input("Nama / Seri TO *", placeholder="Contoh: TO 1, TO 2, TO 3 (REGULER)")
                with c3:
                    in_tanggal = st.date_input("Tanggal Pelaksanaan", value=date.today())

                st.markdown("**Skor 7 Sub-tes UTBK:**")
                s1, s2, s3, s4 = st.columns(4)
                with s1:
                    in_pu = st.number_input("Penalaran Umum (PU)", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                    in_lit_indo = st.number_input("Literasi B. Indonesia", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                with s2:
                    in_pk = st.number_input("Penget. Kuantitatif (PK)", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                    in_lit_ing = st.number_input("Literasi B. Inggris", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                with s3:
                    in_ppu = st.number_input("Penget. & Pemahaman Umum (PPU)", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                    in_pm = st.number_input("Penalaran Matematika (PM)", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                with s4:
                    in_pbm = st.number_input("Pemahaman Bacaan & Menulis (PBM)", min_value=0.0, max_value=1000.0, value=0.0, step=1.0)
                    in_tot_manual = st.number_input(
                        "Rata-rata UTBK (0 = Hitung Otomatis)",
                        min_value=0.0, max_value=1000.0, value=0.0, step=0.5
                    )

                mode_dup_manual = st.selectbox(
                    "Jika data Siswa + Seri TO sudah ada di database:",
                    [
                        "Perbarui jika NIS / Nama + Seri TO sudah ada (Upsert)",
                        "Lewati jika data double sudah ada (Skip Double)",
                        "Tetap tambahkan sebagai baris baru"
                    ]
                )

                submit_manual = st.form_submit_button("💾 Simpan Nilai TO", type="primary", use_container_width=True)
                if submit_manual:
                    if not in_nis.strip() or not in_nama.strip() or not in_nama_to.strip():
                        st.error("❌ NIS, Nama Siswa, dan Nama/Seri TO wajib diisi!")
                    else:
                        tot_hitung = (
                            round(float(in_tot_manual), 2)
                            if in_tot_manual > 0
                            else round((in_pu + in_pk + in_ppu + in_pbm + in_lit_indo + in_lit_ing + in_pm) / 7.0, 2)
                        )
                        df_single_in = pd.DataFrame([{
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
                            "total_utbk": tot_hitung
                        }])
                        ins, upd, skp = simpan_batch_nilai_to(df_single_in, mode_dup_manual)
                        if ins > 0:
                            st.success(f"✅ Data berhasil ditambahkan! (Rata-rata UTBK: **{tot_hitung:.2f}**)")
                        elif upd > 0:
                            st.success(f"✅ Data yang sudah ada berhasil diperbarui! (Rata-rata UTBK: **{tot_hitung:.2f}**)")
                        else:
                            st.info("ℹ️ Data dilewati karena sudah tercatat di database.")

    with tab_upload:
        with st.container(border=True):
            st.subheader("📤 Impor Massal dari Excel (.xlsx) atau CSV")
            st.caption(
                "Mendukung **2 format otomatis**: (1) Workbook Multi-Sheet dengan nama tab per siswa & komponen UTBK di Kolom A, "
                "atau (2) Tabel datar dengan kolom standar (`nis, nama, kategori, nama_to, tanggal, utbk_pu, ...`)."
            )

            tpl_df = pd.DataFrame([{
                "nis": "SISWA-01",
                "nama": "Contoh Siswa",
                "kategori": "Internal",
                "nama_to": "TO 1",
                "tanggal": str(date.today()),
                "utbk_pu": 650,
                "utbk_pk": 620,
                "utbk_ppu": 640,
                "utbk_pbm": 660,
                "utbk_lit_indo": 680,
                "utbk_lit_ing": 670,
                "utbk_pm": 630,
                "total_utbk": 650
            }])
            tpl_buf = io.BytesIO()
            with pd.ExcelWriter(tpl_buf, engine="openpyxl") as writer:
                tpl_df.to_excel(writer, index=False, sheet_name="Template_UTBK")
            st.download_button(
                label="📄 Unduh Template Excel Standar (.xlsx)",
                data=tpl_buf.getvalue(),
                file_name="template_impor_utbk.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

            uploaded_file = st.file_uploader("Pilih file Excel (.xlsx) atau CSV (.csv)", type=["xlsx", "csv"], key="upload_impor_to")
            if uploaded_file is not None:
                raw_bytes = uploaded_file.getvalue()
                sheet_dipilih = None
                if uploaded_file.name.lower().endswith(".xlsx"):
                    try:
                        xl_tmp = pd.ExcelFile(io.BytesIO(raw_bytes))
                        if len(xl_tmp.sheet_names) > 1:
                            sheet_dipilih = st.selectbox(
                                "Pilih Sheet (jika format tabel datar):",
                                xl_tmp.sheet_names,
                                key="select_sheet_impor"
                            )
                    except Exception:
                        pass

                with get_connection() as conn:
                    df_db_existing = pd.read_sql_query("SELECT * FROM nilai_to", conn)

                df_parsed, err_msg, fmt_info, catatan_dbl = parse_bytes_spreadsheet(
                    raw_bytes=raw_bytes,
                    filename=uploaded_file.name,
                    existing_df=df_db_existing,
                    pertahankan_id=False,
                    sheet_pilihan=sheet_dipilih
                )

                if err_msg or df_parsed is None:
                    st.error(f"❌ {err_msg}")
                else:
                    st.success(f"✅ File terbaca dengan format: **{fmt_info}** ({len(df_parsed)} baris valid siap diproses).")
                    if catatan_dbl:
                        with st.expander(f"⚠️ Catatan Otomatis Pembersihan Duplikat Internal ({len(catatan_dbl)})"):
                            for c_txt in catatan_dbl:
                                st.write(f"- {c_txt}")

                    render_tabel_tanpa_garis(df_parsed.head(20), height=300)

                    mode_impor = st.selectbox(
                        "Mode Penyimpanan ke Database:",
                        [
                            "Perbarui jika NIS / Nama + Seri TO sudah ada (Upsert)",
                            "Lewati jika data double sudah ada (Skip Double)",
                            "Tetap tambahkan semua sebagai baris baru"
                        ],
                        key="mode_simpan_impor_excel"
                    )

                    if st.button("🚀 Proses & Simpan ke Database", type="primary", use_container_width=True):
                        ins, upd, skp = simpan_batch_nilai_to(df_parsed, mode_impor)
                        st.success(
                            f"🎉 Impor selesai! **{ins}** data baru ditambahkan, **{upd}** data diperbarui, **{skp}** data dilewati."
                        )

    with tab_gsheet:
        with st.container(border=True):
            st.subheader("🔗 Konfigurasi Sinkronisasi Otomatis Google Sheets / Drive")
            st.caption(
                "Tempelkan tautan **Google Sheets** atau **Google Drive** (pastikan izin akses diatur ke **Siapa saja yang memiliki link dapat melihat / Viewer**). "
                "Sistem akan memeriksa pembaruan secara otomatis saat Dashboard dibuka."
            )

            cur_url = get_setting("gsheet_sync_url", "")
            cur_enabled = get_setting("gsheet_sync_enabled", "0") == "1"
            cur_cooldown = int(get_setting("gsheet_sync_cooldown", "20") or "20")

            with st.form("form_gsheet_sync_cfg"):
                in_gsheet_url = st.text_input(
                    "URL Google Sheets / Google Drive",
                    value=cur_url,
                    placeholder="https://docs.google.com/spreadsheets/d/..."
                )
                gs_c1, gs_c2 = st.columns(2)
                with gs_c1:
                    in_gsheet_enabled = st.checkbox("Aktifkan Auto-Sync Otomatis", value=cur_enabled)
                with gs_c2:
                    in_gsheet_cooldown = st.number_input(
                        "Interval Pengecekan Minimal (detik)",
                        min_value=5,
                        max_value=3600,
                        value=cur_cooldown,
                        step=5
                    )

                btn_save_gs = st.form_submit_button("💾 Simpan Pengaturan Auto-Sync", type="primary", use_container_width=True)
                if btn_save_gs:
                    set_setting("gsheet_sync_url", in_gsheet_url.strip())
                    set_setting("gsheet_sync_enabled", "1" if in_gsheet_enabled else "0")
                    set_setting("gsheet_sync_cooldown", str(int(in_gsheet_cooldown)))
                    st.success("✅ Pengaturan sinkronisasi berhasil disimpan!")

            st.write("")
            if st.button("🔄 Uji & Tarik Data dari Google Sekarang", use_container_width=True):
                with st.spinner("Mengunduh & menyinkronkan data dari tautan Google..."):
                    res_sync = jalankan_sinkronisasi_link(force=True)
                if res_sync.get("ok"):
                    st.success(f"✅ {res_sync.get('msg')}")
                else:
                    st.error(f"❌ {res_sync.get('msg')}")

            st.info(
                f"**Status Terakhir:** {get_setting('gsheet_last_status', 'Belum pernah dijalankan')} | "
                f"**Waktu:** {get_setting('gsheet_last_sync_time', '-')}"
            )

# ==========================================
# 3. EDIT / HAPUS DATA TO & BERSIHKAN DOUBLE (ADMIN)
# ==========================================
elif menu == "✏️ Edit / Hapus Data TO (Admin)":
    st.markdown("""
        <div class="dashboard-header">
            <h1 class="dashboard-title">✏️ Edit, Hapus & Pemeliharaan Database Nilai TO</h1>
            <p class="dashboard-subtitle">Ubah data nilai satuan, lakukan pembaruan massal via spreadsheet, atau deteksi & bersihkan data double otomatis.</p>
        </div>
    """, unsafe_allow_html=True)

    with get_connection() as conn:
        df_all_edit = pd.read_sql_query("SELECT * FROM nilai_to ORDER BY tanggal DESC, id DESC", conn)

    if df_all_edit.empty:
        st.info("Database masih kosong. Silakan tambahkan data terlebih dahulu di menu **➕ Tambah Data TO (Admin)**.")
    else:
        tab_edit_satuan, tab_bulk_update, tab_bersih_double = st.tabs([
            "📝 Edit / Hapus Satuan",
            "📊 Edit Massal via Excel / CSV",
            "🔍 Deteksi & Bersihkan Data Double"
        ])

        with tab_edit_satuan:
            with st.container(border=True):
                df_all_edit["label_pilih"] = df_all_edit.apply(
                    lambda r: f"[ID #{r['id']}] {r['nama']} ({r['nis']}) — {r['nama_to']} | Rata2: {r['total_utbk']:.2f}",
                    axis=1
                )
                pilihan_rec = st.selectbox("Pilih Record Data yang Akan Diedit / Dihapus:", df_all_edit["label_pilih"].tolist())
                rec_row = df_all_edit[df_all_edit["label_pilih"] == pilihan_rec].iloc[0]
                rec_id = int(rec_row["id"])

                with st.form("form_edit_satuan_utbk"):
                    ec1, ec2, ec3 = st.columns(3)
                    with ec1:
                        ed_nis = st.text_input("NIS", value=str(rec_row["nis"]))
                        ed_nama = st.text_input("Nama Siswa", value=str(rec_row["nama"]))
                    with ec2:
                        ed_kat = st.selectbox(
                            "Kategori",
                            ["Internal", "Eksternal"],
                            index=0 if str(rec_row["kategori"]) == "Internal" else 1
                        )
                        ed_nama_to = st.text_input("Seri TO", value=str(rec_row["nama_to"]))
                    with ec3:
                        try:
                            default_tgl = datetime.strptime(str(rec_row["tanggal"])[:10], "%Y-%m-%d").date()
                        except Exception:
                            default_tgl = date.today()
                        ed_tgl = st.date_input("Tanggal", value=default_tgl)

                    es1, es2, es3, es4 = st.columns(4)
                    with es1:
                        ed_pu = st.number_input("PU", min_value=0.0, max_value=1000.0, value=float(rec_row["utbk_pu"]), step=1.0)
                        ed_lit_indo = st.number_input("Lit. Indo", min_value=0.0, max_value=1000.0, value=float(rec_row["utbk_lit_indo"]), step=1.0)
                    with es2:
                        ed_pk = st.number_input("PK", min_value=0.0, max_value=1000.0, value=float(rec_row["utbk_pk"]), step=1.0)
                        ed_lit_ing = st.number_input("Lit. Ing", min_value=0.0, max_value=1000.0, value=float(rec_row["utbk_lit_ing"]), step=1.0)
                    with es3:
                        ed_ppu = st.number_input("PPU", min_value=0.0, max_value=1000.0, value=float(rec_row["utbk_ppu"]), step=1.0)
                        ed_pm = st.number_input("PM", min_value=0.0, max_value=1000.0, value=float(rec_row["utbk_pm"]), step=1.0)
                    with es4:
                        ed_pbm = st.number_input("PBM", min_value=0.0, max_value=1000.0, value=float(rec_row["utbk_pbm"]), step=1.0)
                        auto_calc_edit = st.checkbox("Hitung ulang rata-rata otomatis", value=True)

                    b_upd, b_del = st.columns(2)
                    with b_upd:
                        btn_simpan_edit = st.form_submit_button("💾 Simpan Perubahan", type="primary", use_container_width=True)
                    with b_del:
                        btn_hapus_rec = st.form_submit_button("🗑️ Hapus Record Ini", use_container_width=True)

                    if btn_simpan_edit:
                        tot_baru = (
                            round((ed_pu + ed_pk + ed_ppu + ed_pbm + ed_lit_indo + ed_lit_ing + ed_pm) / 7.0, 2)
                            if auto_calc_edit
                            else float(rec_row["total_utbk"])
                        )
                        with get_connection() as conn:
                            cursor = conn.cursor()
                            cursor.execute("""
                                UPDATE nilai_to SET
                                    nis=?, nama=?, kategori=?, nama_to=?, tanggal=?,
                                    utbk_pu=?, utbk_pk=?, utbk_ppu=?, utbk_pbm=?,
                                    utbk_lit_indo=?, utbk_lit_ing=?, utbk_pm=?, total_utbk=?
                                WHERE id=?
                            """, (
                                ed_nis.strip(), ed_nama.strip(), ed_kat, ed_nama_to.strip(), str(ed_tgl),
                                float(ed_pu), float(ed_pk), float(ed_ppu), float(ed_pbm),
                                float(ed_lit_indo), float(ed_lit_ing), float(ed_pm), tot_baru,
                                rec_id
                            ))
                            conn.commit()
                        st.success("✅ Data berhasil diperbarui!")
                        st.rerun()

                    if btn_hapus_rec:
                        with get_connection() as conn:
                            cursor = conn.cursor()
                            cursor.execute("DELETE FROM nilai_to WHERE id=?", (rec_id,))
                            conn.commit()
                        st.warning(f"🗑️ Record ID #{rec_id} telah dihapus.")
                        st.rerun()

        with tab_bulk_update:
            with st.container(border=True):
                st.subheader("📊 Pembaruan Massal via File Spreadsheet")
                st.caption("Unduh seluruh isi database beserta kolom `id`, edit di Excel, lalu unggah kembali untuk memperbarui sekaligus.")

                export_cols = ["id"] + KOLOM_IMPORT_STANDAR
                buf_all = io.BytesIO()
                with pd.ExcelWriter(buf_all, engine="openpyxl") as writer:
                    df_all_edit[export_cols].to_excel(writer, index=False, sheet_name="Database_UTBK")
                st.download_button(
                    label="📥 Unduh Seluruh Database untuk Diedit (.xlsx)",
                    data=buf_all.getvalue(),
                    file_name=f"database_utbk_edit_{date.today()}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

                file_bulk = st.file_uploader("Unggah File Hasil Edit (.xlsx / .csv)", type=["xlsx", "csv"], key="upload_bulk_edit")
                if file_bulk is not None:
                    df_bulk_parsed, err_b, fmt_b, _ = parse_bytes_spreadsheet(
                        raw_bytes=file_bulk.getvalue(),
                        filename=file_bulk.name,
                        existing_df=df_all_edit,
                        pertahankan_id=True
                    )
                    if err_b or df_bulk_parsed is None:
                        st.error(f"❌ {err_b}")
                    else:
                        df_prev_b, upd_tuples, ins_tuples = analisis_perubahan_spreadsheet(df_bulk_parsed, df_all_edit)
                        st.info(
                            f"Hasil Analisis ({fmt_b}): **{len(upd_tuples)}** baris akan diperbarui, "
                            f"**{len(ins_tuples)}** baris baru ditambahkan."
                        )
                        render_tabel_tanpa_garis(df_prev_b, height=320)

                        if (len(upd_tuples) > 0 or len(ins_tuples) > 0) and st.button(
                            "✅ Terapkan Semua Perubahan ke Database", type="primary", use_container_width=True
                        ):
                            with get_connection() as conn:
                                cursor = conn.cursor()
                                if upd_tuples:
                                    cursor.executemany("""
                                        UPDATE nilai_to SET
                                            nis=?, nama=?, kategori=?, nama_to=?, tanggal=?,
                                            utbk_pu=?, utbk_pk=?, utbk_ppu=?, utbk_pbm=?,
                                            utbk_lit_indo=?, utbk_lit_ing=?, utbk_pm=?, total_utbk=?
                                        WHERE id=?
                                    """, upd_tuples)
                                if ins_tuples:
                                    cursor.executemany("""
                                        INSERT INTO nilai_to (
                                            nis, nama, kategori, nama_to, tanggal,
                                            utbk_pu, utbk_pk, utbk_ppu, utbk_pbm,
                                            utbk_lit_indo, utbk_lit_ing, utbk_pm, total_utbk
                                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                    """, ins_tuples)
                                conn.commit()
                            st.success("🎉 Pembaruan massal berhasil diterapkan!")
                            st.rerun()

        with tab_bersih_double:
            with st.container(border=True):
                st.subheader("🔍 Deteksi & Pembersihan Data Double (Duplikat)")
                df_dbl_rep, ids_hapus = deteksi_data_double_db(df_all_edit)
                if df_dbl_rep.empty:
                    st.success("✅ Tidak ditemukan data double di dalam database. Semua record bersih dan unik!")
                else:
                    st.warning(f"⚠️ Ditemukan **{len(ids_hapus)} baris duplikat** yang dapat dibersihkan otomatis.")
                    render_tabel_tanpa_garis(df_dbl_rep, height=360)
                    st.write("")
                    if st.button(f"🧹 Hapus {len(ids_hapus)} Baris Duplikat Sekarang", type="primary", use_container_width=True):
                        with get_connection() as conn:
                            cursor = conn.cursor()
                            ph = ",".join(["?"] * len(ids_hapus))
                            cursor.execute(f"DELETE FROM nilai_to WHERE id IN ({ph})", ids_hapus)
                            conn.commit()
                        st.success(f"✅ Berhasil menghapus {len(ids_hapus)} baris duplikat!")
                        st.rerun()

# ==========================================
# 4. KELOLA AKUN USER & KONFIGURASI API KEY GEMINI (ADMIN)
# ==========================================
elif menu == "👥 Kelola Akun User (Admin)":
    st.markdown("""
        <div class="dashboard-header">
            <h1 class="dashboard-title">👥 Manajemen Akun Pengguna & Konfigurasi AI (Admin)</h1>
            <p class="dashboard-subtitle">Kelola hak akses login Admin/Pelihat serta atur kunci integrasi Gemini AI untuk fitur analisis otomatis.</p>
        </div>
    """, unsafe_allow_html=True)

    with get_connection() as conn:
        df_users = pd.read_sql_query("SELECT email, role FROM users ORDER BY role ASC, email ASC", conn)

    col_u1, col_u2 = st.columns([1.2, 1])
    with col_u1:
        with st.container(border=True):
            st.subheader("📋 Daftar Akun Terdaftar")
            render_tabel_tanpa_garis(df_users)

            st.write("")
            st.markdown("**Hapus Akun User:**")
            hapus_email = st.selectbox("Pilih Email / ID Akun", df_users["email"].tolist(), key="del_user_sel")
            if st.button("🗑️ Hapus Akun Terpilih", use_container_width=True):
                if hapus_email == st.session_state.email:
                    st.error("❌ Tidak dapat menghapus akun yang sedang Anda gunakan untuk login.")
                else:
                    with get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.execute("DELETE FROM users WHERE email=?", (hapus_email,))
                        conn.commit()
                    st.success(f"✅ Akun `{hapus_email}` berhasil dihapus.")
                    st.rerun()

    with col_u2:
        with st.container(border=True):
            st.subheader("➕ Tambah Akun Baru")
            with st.form("form_tambah_user_baru", clear_on_submit=True):
                new_email = st.text_input("Email / ID Login *", placeholder="contoh@gmail.com")
                new_pass = st.text_input("Password *", type="password")
                new_role = st.selectbox("Peran (Role)", ["pelihat", "admin"])
                btn_add_user = st.form_submit_button("💾 Simpan Akun", type="primary", use_container_width=True)
                if btn_add_user:
                    em_clean = new_email.strip().lower()
                    if not em_clean or not new_pass:
                        st.error("❌ Email dan password wajib diisi!")
                    elif em_clean in df_users["email"].str.lower().tolist():
                        st.error("Email tersebut sudah terdaftar!")
                    else:
                        with get_connection() as conn:
                            cursor = conn.cursor()
                            cursor.execute(
                                "INSERT INTO users (email, password, role) VALUES (?, ?, ?)",
                                (em_clean, hash_password(new_pass), new_role)
                            )
                            conn.commit()
                        st.success(f"✅ Akun `{em_clean}` ({new_role}) berhasil ditambahkan!")
                        st.rerun()

    st.write("")
    with st.container(border=True):
        st.subheader("🤖 Konfigurasi API Key Gemini AI")
        st.caption("Digunakan untuk fitur analisis otomatis & rekomendasi strategi belajar pada Dashboard.")
        current_key = get_setting("gemini_api_key", "")
        with st.form("form_gemini_api_key"):
            input_api_key = st.text_input(
                "Gemini API Key (dari Google AI Studio)",
                value=current_key,
                type="password",
                placeholder="AIzaSy..."
            )
            c_key1, c_key2 = st.columns([2, 1])
            with c_key1:
                save_key_btn = st.form_submit_button("💾 Simpan API Key Gemini", type="primary", use_container_width=True)
            with c_key2:
                clear_key_btn = st.form_submit_button("🗑️ Hapus Key", use_container_width=True)

            if save_key_btn:
                set_setting("gemini_api_key", input_api_key.strip())
                st.success("✅ Gemini API Key berhasil disimpan ke database!")
            elif clear_key_btn:
                set_setting("gemini_api_key", "")
                st.info("API Key dihapus dari database.")
