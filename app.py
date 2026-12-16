import hashlib
import html
import io
import json
import math
import os
import re
import secrets
import sqlite3
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import openpyxl
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from fpdf import FPDF
from google import genai

# ==============================================================================
# 1. KONFIGURASI HALAMAN & KONSTANTA GLOBAL
# ==============================================================================
st.set_page_config(
    page_title="Sistem Informasi Nilai TO & UTBK",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = "database_to.db"
MAX_PARALLEL_APIS = 3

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
    "< 400",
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
    "< 400": "#E11D48",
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
    "#0F172A",
    "#0369A1",
    "#B45309",
    "#6D28D9",
    "#BE185D",
    "#0F766E",
    "#C2410C",
    "#1D4ED8",
]

SUB_UTBK_COLS = [
    "utbk_pu",
    "utbk_pk",
    "utbk_ppu",
    "utbk_pbm",
    "utbk_lit_indo",
    "utbk_lit_ing",
    "utbk_pm",
]

UTBK_LABELS = {
    "utbk_pu": "Penalaran Umum (PU)",
    "utbk_pk": "Pengetahuan Kuantitatif (PK)",
    "utbk_ppu": "Pengetahuan & Pemahaman Umum (PPU)",
    "utbk_pbm": "Pemahaman Bacaan & Menulis (PBM)",
    "utbk_lit_indo": "Literasi Bahasa Indonesia",
    "utbk_lit_ing": "Literasi Bahasa Inggris",
    "utbk_pm": "Penalaran Matematika (PM)",
}

KOLOM_IMPORT_STANDAR = [
    "nis",
    "nama",
    "kategori",
    "nama_to",
    "tanggal",
    *SUB_UTBK_COLS,
    "total_utbk",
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
    "skor utbk": "total_utbk",
}

# Urutan model berkuota aktif berdasarkan Rate Limits akun Google AI Studio
GEMINI_MODEL_OPTIONS = [
    "gemini-4-hydrogen",
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.6-flash",
    "gemini-3-flash",
    "gemini-2.5-flash-lite",
    "gemma-4-31b-it",
]

# Daftar model yang kuotanya 0 / 0 atau deprecated pada Free Tier
MODEL_KUOTA_NOL = {
    "gemini-4-carbon",
    "gemini-4-neon",
    "gemini-4-argon",
    "gemini-3.1-pro",
    "gemini-3.1-pro-preview",
    "gemini-3.1-pro-preview-customtools",
    "gemini-2-flash",
    "gemini-2.0-flash",
    "gemini-2.0-flash-001",
    "gemini-2-flash-lite",
    "gemini-2.0-flash-lite",
    "gemini-2.0-flash-lite-001",
    "gemini-2.5-pro",
    "gemini-2.5-flash",
    "gemini-pro-latest",
    "gemini-flash-latest",
}


# ==============================================================================
# 2. INJEKSI CSS TEMA BIRU TENANG & TABEL TANPA GARIS
# ==============================================================================
def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

            :root { color-scheme: light; }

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
                padding: 1.75rem 2.25rem 3rem 2.25rem !important;
                max-width: 1480px;
            }

            [data-testid="stSidebar"] {
                background-color: #E3EFFC !important;
                border-right: 1px solid #C8DDF5;
            }
            [data-testid="stSidebar"] * { color: #1E293B; }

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

            h1, h2, h3, h4, h5, h6 { color: #0F172A !important; }
            p, label, .stMarkdown { color: #334155; }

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
            .stTabs [data-baseweb="tab-highlight"] { display: none; }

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
            .ai-speed-badge {
                display: inline-flex;
                align-items: center;
                gap: 6px;
                background: #EFF6FF;
                color: #1D4ED8;
                border: 1px solid #BFDBFE;
                font-size: 0.78rem;
                font-weight: 700;
                padding: 4px 12px;
                border-radius: 999px;
                margin-bottom: 8px;
            }
            .ai-memory-badge {
                display: inline-flex;
                align-items: center;
                gap: 6px;
                background: #FEF3C7;
                color: #92400E;
                border: 1px solid #FDE68A;
                font-size: 0.78rem;
                font-weight: 700;
                padding: 4px 12px;
                border-radius: 999px;
                margin-bottom: 8px;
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

            [data-testid="stDataFrame"], [data-testid="stTable"] { border: none !important; }
            .clean-table-scroll {
                width: 100%;
                overflow-x: auto;
                overflow-y: auto;
                border: none !important;
                background: transparent !important;
                padding-right: 2px;
            }
            .clean-table-scroll::-webkit-scrollbar { width: 5px; height: 5px; }
            .clean-table-scroll::-webkit-scrollbar-thumb { background: #CBDFF5; border-radius: 999px; }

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
            table.clean-borderless thead th:first-child { border-radius: 8px 0 0 8px; }
            table.clean-borderless thead th:last-child { border-radius: 0 8px 8px 0; }
            table.clean-borderless tbody tr { transition: background-color 0.18s ease; }
            table.clean-borderless tbody tr:nth-child(even) { background-color: rgba(241, 247, 254, 0.65); }
            table.clean-borderless tbody tr:hover { background-color: rgba(224, 242, 254, 0.75); }
            table.clean-borderless tbody td {
                padding: 8px 12px;
                color: #1E293B;
                vertical-align: middle;
                white-space: nowrap;
            }
            table.clean-borderless .align-right { text-align: right; font-variant-numeric: tabular-nums; }
            table.clean-borderless .cell-muted { color: #64748B; font-size: 0.80rem; font-variant-numeric: tabular-nums; }
            table.clean-borderless .cell-accent { font-weight: 700; color: #0284C7; font-variant-numeric: tabular-nums; }
            table.clean-borderless .cell-primary { font-weight: 500; color: #0F172A; }

            hr {
                border-color: #CFE2F7 !important;
                margin-top: 1.5rem !important;
                margin-bottom: 1.5rem !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# 3. DATABASE, KEAMANAN, MEMORI CACHE DATA & MEMORI JAWABAN AI
# ==============================================================================
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def get_connection() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH, timeout=15, check_same_thread=False)


def init_db() -> None:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                email TEXT PRIMARY KEY,
                password TEXT NOT NULL,
                role TEXT CHECK(role IN ('admin', 'pelihat')) NOT NULL
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS user_sessions (
                token TEXT PRIMARY KEY,
                email TEXT NOT NULL,
                role TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
            """
        )
        cursor.execute(
            """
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
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS ai_response_cache (
                cache_key TEXT PRIMARY KEY,
                data_fingerprint TEXT NOT NULL,
                subjek TEXT NOT NULL,
                target_skor REAL NOT NULL,
                pertanyaan TEXT NOT NULL,
                is_formal INTEGER NOT NULL DEFAULT 0,
                results_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        cursor.execute(
            "INSERT OR IGNORE INTO users VALUES (?, ?, 'admin')",
            ("fawwaz.i.azzaka", hash_password("admin123")),
        )
        cursor.execute(
            "INSERT OR IGNORE INTO users VALUES (?, ?, 'pelihat')",
            ("pelihat@gmail.com", hash_password("user123")),
        )
        cursor.execute(
            "INSERT OR IGNORE INTO app_settings (key, value) VALUES ('data_cache_version', '1')"
        )
        conn.commit()


def get_setting(key: str, default: str = "") -> str:
    with get_connection() as conn:
        row = conn.execute("SELECT value FROM app_settings WHERE key=?", (key,)).fetchone()
    return row[0] if row else default


def set_setting(key: str, value: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO app_settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value),
        )
        conn.commit()


def get_all_gemini_api_keys() -> list[tuple[str, str]]:
    """Mengambil hingga 3 konfigurasi API Key Gemini untuk eksekusi paralel."""
    kandidat_keys: list[tuple[str, str]] = []
    seen_vals: set[str] = set()

    sumber_opsi = [
        ("API #1 (Utama)", get_setting("gemini_api_key", "").strip()),
        ("API #2 (Paralel)", get_setting("gemini_api_key_2", "").strip()),
        ("API #3 (Paralel)", get_setting("gemini_api_key_3", "").strip()),
    ]
    try:
        for idx_s, sec_name in enumerate(["GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3"], start=1):
            val_sec = str(st.secrets.get(sec_name, "")).strip()
            if val_sec:
                sumber_opsi.append((f"Secrets #{idx_s}", val_sec))
    except Exception:
        pass

    for idx_e, env_name in enumerate(["GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3"], start=1):
        val_env = os.environ.get(env_name, "").strip()
        if val_env:
            sumber_opsi.append((f"Env #{idx_e}", val_env))

    for label, key_val in sumber_opsi:
        if key_val and key_val not in seen_vals:
            seen_vals.add(key_val)
            kandidat_keys.append((label, key_val))
        if len(kandidat_keys) >= MAX_PARALLEL_APIS:
            break

    return kandidat_keys


def get_gemini_api_key() -> str:
    keys = get_all_gemini_api_keys()
    return keys[0][1] if keys else ""


@st.cache_data(ttl=180, show_spinner=False)
def _load_all_nilai_cached(cache_version: str) -> pd.DataFrame:
    with get_connection() as conn:
        df = pd.read_sql_query("SELECT * FROM nilai_to ORDER BY tanggal ASC, id ASC", conn)
    if not df.empty:
        for col in [*SUB_UTBK_COLS, "total_utbk"]:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
        for col_str in ["nis", "nama", "kategori", "nama_to", "tanggal"]:
            if col_str in df.columns:
                df[col_str] = df[col_str].fillna("").astype(str)
    return df


def load_all_nilai() -> pd.DataFrame:
    ver = get_setting("data_cache_version", "1")
    return _load_all_nilai_cached(ver).copy()


def invalidate_data_cache() -> None:
    """Membersihkan cache data RAM saat terjadi perubahan isi tabel nilai_to."""
    new_ver = f"{time.time():.6f}"
    set_setting("data_cache_version", new_ver)
    _load_all_nilai_cached.clear()


def buat_fingerprint_dataset(df_subset: pd.DataFrame) -> str:
    if df_subset is None or df_subset.empty:
        return "empty_dataset"
    cols_fp = [c for c in ["nis", "nama", "kategori", "nama_to", *SUB_UTBK_COLS, "total_utbk"] if c in df_subset.columns]
    df_sorted = df_subset[cols_fp].sort_values(by=["nis", "nama_to"]).reset_index(drop=True)
    raw_csv = df_sorted.to_csv(index=False)
    return hashlib.sha256(raw_csv.encode("utf-8")).hexdigest()[:24]


def buat_cache_key_ai(
    data_fp: str,
    sel_siswa: str,
    sel_kategori: str,
    target_skor: float,
    pertanyaan: str,
    is_formal: bool,
) -> str:
    q_norm = re.sub(r"\s+", " ", pertanyaan.strip().lower())
    raw_key = f"{data_fp}|{sel_siswa}|{sel_kategori}|{round(float(target_skor), 2)}|{int(is_formal)}|{q_norm}"
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def simpan_cache_ai(
    cache_key: str,
    data_fp: str,
    subjek: str,
    target_skor: float,
    pertanyaan: str,
    is_formal: bool,
    responses: list[dict],
) -> None:
    if not responses:
        return
    created_str = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    payload = {
        "responses": responses,
        "created_at": created_str,
        "subjek": subjek,
        "target_skor": float(target_skor),
        "pertanyaan": pertanyaan,
        "is_formal": bool(is_formal),
    }
    ram_cache = st.session_state.setdefault("ai_ram_cache", {})
    ram_cache[cache_key] = payload

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO ai_response_cache (
                cache_key, data_fingerprint, subjek, target_skor,
                pertanyaan, is_formal, results_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(cache_key) DO UPDATE SET
                results_json=excluded.results_json,
                created_at=excluded.created_at
            """,
            (
                cache_key,
                data_fp,
                subjek,
                float(target_skor),
                pertanyaan,
                1 if is_formal else 0,
                json.dumps(responses, ensure_ascii=False),
                created_str,
            ),
        )
        conn.commit()


def ambil_cache_ai(cache_key: str) -> tuple[dict | None, str]:
    ram_cache = st.session_state.get("ai_ram_cache", {})
    if cache_key in ram_cache:
        return ram_cache[cache_key], "memory_ram"

    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT subjek, target_skor, pertanyaan, is_formal, results_json, created_at
            FROM ai_response_cache
            WHERE cache_key=?
            """,
            (cache_key,),
        ).fetchone()

    if not row:
        return None, ""

    try:
        parsed_responses = json.loads(row[4])
    except Exception:
        return None, ""

    payload = {
        "subjek": row[0],
        "target_skor": float(row[1]),
        "pertanyaan": row[2],
        "is_formal": bool(row[3]),
        "responses": parsed_responses,
        "created_at": row[5],
    }
    st.session_state.setdefault("ai_ram_cache", {})[cache_key] = payload
    return payload, "memory_db"


def ambil_riwayat_memori_ai(limit: int = 25) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT cache_key, subjek, target_skor, pertanyaan, is_formal, results_json, created_at
            FROM ai_response_cache
            ORDER BY rowid DESC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()

    riwayat: list[dict] = []
    for r in rows:
        try:
            res_list = json.loads(r[5])
        except Exception:
            continue
        if not res_list:
            continue
        riwayat.append(
            {
                "cache_key": r[0],
                "subjek": r[1],
                "target_skor": float(r[2]),
                "pertanyaan": r[3],
                "is_formal": bool(r[4]),
                "responses": res_list,
                "created_at": r[6],
            }
        )
    return riwayat


def hapus_semua_memori_ai() -> None:
    st.session_state["ai_ram_cache"] = {}
    with get_connection() as conn:
        conn.execute("DELETE FROM ai_response_cache")
        conn.commit()


def create_session_token(email: str, role: str) -> str:
    token = secrets.token_urlsafe(24)
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO user_sessions (token, email, role, created_at) VALUES (?, ?, ?, ?)",
            (token, email, role, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()
    return token


def get_session_by_token(token: str) -> tuple[str, str] | None:
    if not token:
        return None
    with get_connection() as conn:
        row = conn.execute(
            "SELECT email, role FROM user_sessions WHERE token=?", (token,)
        ).fetchone()
    return (row[0], row[1]) if row else None


def delete_session_token(token: str) -> None:
    if not token:
        return
    with get_connection() as conn:
        conn.execute("DELETE FROM user_sessions WHERE token=?", (token,))
        conn.commit()


def init_session_state() -> None:
    if "logged_in" in st.session_state:
        return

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
            st.session_state.email, st.session_state.role = restored
            st.session_state.session_token = raw_q_token
        else:
            try:
                del st.query_params["session"]
            except Exception:
                pass


def login_user(email_input: str, password_input: str) -> None:
    email_clean = email_input.strip().lower()
    hashed_input = hash_password(password_input)

    with get_connection() as conn:
        user = conn.execute(
            "SELECT role, password FROM users WHERE LOWER(email)=?", (email_clean,)
        ).fetchone()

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


def logout_user() -> None:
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


# ==============================================================================
# 4. HELPER KATEGORISASI, PENGURUTAN & PARSER SPREADSHEET
# ==============================================================================
def normalisasi_kunci(val: object) -> str:
    return re.sub(r"\s+", " ", str(val or "").strip()).lower()


def _natural_key(text: object) -> tuple:
    return tuple(
        (0, int(part)) if part.isdigit() else (1, part.lower())
        for part in re.split(r"(\d+)", str(text or ""))
    )


def urutkan_seri_to(df: pd.DataFrame) -> list[str]:
    if df.empty or "nama_to" not in df.columns:
        return []

    work = df.copy()
    work["nama_to_str"] = work["nama_to"].fillna("").astype(str)
    work["tanggal_str"] = work["tanggal"].fillna("9999-12-31").astype(str)
    work["id_num"] = pd.to_numeric(work.get("id", 0), errors="coerce").fillna(0)

    records_meta: list[tuple[str, str, float]] = []
    for nama_to_val, grp in work.groupby("nama_to_str", sort=False):
        min_tgl = str(grp["tanggal_str"].min())
        min_id = float(grp["id_num"].min())
        records_meta.append((str(nama_to_val), min_tgl, min_id))

    records_meta.sort(key=lambda item: (item[1], _natural_key(item[0]), item[2]))
    return [item[0] for item in records_meta]


def kategorikan_skor(nilai: float) -> str:
    if nilai >= 800:
        return "≥ 800"
    if nilai >= 750:
        return "750 - 799"
    if nilai >= 700:
        return "700 - 749"
    if nilai >= 650:
        return "650 - 699"
    if nilai >= 600:
        return "600 - 649"
    if nilai >= 550:
        return "550 - 599"
    if nilai >= 500:
        return "500 - 549"
    if nilai >= 450:
        return "450 - 499"
    if nilai >= 400:
        return "400 - 449"
    return "< 400"


def generate_template_excel_bytes() -> bytes:
    df_tpl = pd.DataFrame(columns=KOLOM_IMPORT_STANDAR)
    df_tpl.loc[0] = [
        "SISWA-01",
        "Contoh Nama Siswa",
        "Internal",
        "TO 1",
        str(date.today()),
        650.0,
        640.0,
        630.0,
        660.0,
        670.0,
        680.0,
        620.0,
        650.0,
    ]
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df_tpl.to_excel(writer, index=False, sheet_name="Data_Nilai_TO")
    buf.seek(0)
    return buf.getvalue()


def parse_workbook_per_siswa(
    wb: openpyxl.Workbook,
    existing_df: pd.DataFrame | None = None,
    default_kategori: str = "Eksternal",
) -> tuple[pd.DataFrame | None, list[str]]:
    nama_to_nis: dict[str, str] = {}
    nama_to_kat: dict[str, str] = {}
    key_to_tgl: dict[tuple[str, str], str] = {}
    to_norm_map: dict[str, str] = {"to 3 (reguler)": "TO 3 (REGULER)"}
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
    seen_sheets_low: dict[str, str] = {}
    catatan_double: list[str] = []

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        if ws.max_row < 2 or ws.max_column < 2:
            continue

        first_cell = normalisasi_kunci(ws.cell(1, 1).value)
        col_a_texts = [
            normalisasi_kunci(ws.cell(r, 1).value)
            for r in range(1, min(ws.max_row + 1, 15))
        ]
        is_student_sheet = (
            "subtes" in first_cell
            or "komponen" in first_cell
            or any(
                tag in t
                for t in col_a_texts
                for tag in ("(ppu)", "(pk)", "(pu)", "(pbm)")
            )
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

        to_cols: list[tuple[int, str]] = []
        seen_to_low: dict[str, int] = {}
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
            to_cols.append((c, to_norm_map.get(h_low, h_clean)))

        for c_idx, nama_to_val in to_cols:
            scores: dict[str, float | None] = {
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
                if not lbl or any(
                    skip in lbl for skip in ("total", "rata", "komposit", "pembobotan")
                ):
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

            if all(v is None for v in scores.values()):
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
                default_to_dates.get(normalisasi_kunci(nama_to_val), str(date.today())),
            )

            records.append(
                {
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
                    "total_utbk": tot_utbk,
                }
            )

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


def proses_dataframe_import(
    df_mentah: pd.DataFrame, pertahankan_id: bool = False
) -> tuple[pd.DataFrame | None, str | None, list[str]]:
    catatan_double: list[str] = []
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
        return (
            None,
            f"Format sheet tidak dikenali. Kolom wajib `{', '.join(kurang)}` tidak ditemukan "
            "dan struktur multi-sheet per siswa (`Subtes / Komponen` di kolom A) juga tidak terdeteksi.",
            catatan_double,
        )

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
        "total_utbk": 0.0,
    }
    for col, val in defaults.items():
        if col not in df_clean.columns:
            df_clean[col] = val

    target_cols = (["id"] if has_id else []) + KOLOM_IMPORT_STANDAR
    df_clean = df_clean[target_cols].copy()

    for col in ["nis", "nama", "nama_to"]:
        df_clean[col] = df_clean[col].fillna("").astype(str).str.strip()
    df_clean = df_clean[
        (df_clean["nis"] != "") & (df_clean["nama"] != "") & (df_clean["nama_to"] != "")
    ]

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

    for col in [*SUB_UTBK_COLS, "total_utbk"]:
        s_num = df_clean[col].astype(str).str.replace(",", ".", regex=False)
        df_clean[col] = pd.to_numeric(s_num, errors="coerce").fillna(0.0).astype("float64")

    mask_auto = df_clean["total_utbk"] <= 0
    df_clean.loc[mask_auto, "total_utbk"] = (
        (df_clean.loc[mask_auto, SUB_UTBK_COLS].sum(axis=1) / 7.0).round(2).astype("float64")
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
    sheet_pilihan: str | None = None,
) -> tuple[pd.DataFrame | None, str | None, str, list[str]]:
    if filename.lower().endswith(".csv"):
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
        target_sheet = (
            sheet_pilihan if (sheet_pilihan and sheet_pilihan in xl.sheet_names) else xl.sheet_names[0]
        )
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

    grup_map: dict[tuple[str, str], list[int]] = {}
    nis_to_map: dict[tuple[str, str], list[int]] = {}
    for idx, r in work.iterrows():
        grup_map.setdefault((r["_k_nama"], r["_k_to"]), []).append(idx)
        nis_to_map.setdefault((r["_k_nis"], r["_k_to"]), []).append(idx)

    double_groups: list[tuple[str, list[int]]] = []
    visited_indices: set[int] = set()

    for _, idxs in grup_map.items():
        if len(idxs) > 1:
            double_groups.append(("Nama Siswa + Seri TO Sama", idxs))
            visited_indices.update(idxs)

    for _, idxs in nis_to_map.items():
        unvisited = [i for i in idxs if i not in visited_indices]
        if len(idxs) > 1 and unvisited:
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
            is_keep = pos == 0
            if not is_keep:
                ids_to_delete.append(int(r["id"]))

            report_rows.append(
                {
                    "Grup": f"Grup #{grup_no}",
                    "Alasan Deteksi": alasan,
                    "Status Rekomendasi": "✅ Pertahankan (Utama)" if is_keep else "🗑️ Hapus (Double)",
                    "ID DB": int(r["id"]),
                    "NIS": str(r["nis"]),
                    "Nama Siswa": str(r["nama"]),
                    "Kategori": str(r["kategori"]),
                    "Seri TO": str(r["nama_to"]),
                    "Tanggal": str(r["tanggal"]),
                    "Rata2 UTBK": round(float(r["total_utbk"]), 2),
                }
            )

    return pd.DataFrame(report_rows), ids_to_delete


def simpan_batch_nilai_to(df_siap: pd.DataFrame, mode_simpan: str) -> tuple[int, int, int]:
    jml_insert = 0
    jml_update = 0
    jml_skip = 0

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM nilai_to")
        all_rows = cursor.fetchall()
        col_names = [desc[0] for desc in cursor.description]
        existing_records = [dict(zip(col_names, row)) for row in all_rows]

        for _, r in df_siap.iterrows():
            nm_low = normalisasi_kunci(r["nama"])
            nis_low = normalisasi_kunci(r["nis"])
            to_low = normalisasi_kunci(r["nama_to"])

            matched_rows = [
                rec
                for rec in existing_records
                if normalisasi_kunci(rec["nama_to"]) == to_low
                and (
                    normalisasi_kunci(rec["nama"]) == nm_low
                    or normalisasi_kunci(rec["nis"]) == nis_low
                )
            ]

            if matched_rows:
                if mode_simpan == "Lewati jika data double sudah ada (Skip Double)":
                    jml_skip += 1
                    continue

                if mode_simpan == "Perbarui jika NIS / Nama + Seri TO sudah ada (Upsert)":
                    matched_rows.sort(key=lambda x: x["id"], reverse=True)
                    primary_rec = matched_rows[0]
                    if len(matched_rows) > 1:
                        extra_ids = [x["id"] for x in matched_rows[1:]]
                        ph = ",".join(["?"] * len(extra_ids))
                        cursor.execute(f"DELETE FROM nilai_to WHERE id IN ({ph})", extra_ids)
                        existing_records = [
                            rec for rec in existing_records if rec["id"] not in extra_ids
                        ]

                    is_changed = any(
                        [
                            primary_rec["nis"] != r["nis"],
                            primary_rec["nama"] != r["nama"],
                            primary_rec["kategori"] != r["kategori"],
                            primary_rec["nama_to"] != r["nama_to"],
                            primary_rec["tanggal"] != r["tanggal"],
                            *[
                                round(float(primary_rec[col]), 2) != round(float(r[col]), 2)
                                for col in [*SUB_UTBK_COLS, "total_utbk"]
                            ],
                        ]
                    )

                    if is_changed:
                        cursor.execute(
                            """
                            UPDATE nilai_to SET
                                nis=?, nama=?, kategori=?, nama_to=?, tanggal=?,
                                utbk_pu=?, utbk_pk=?, utbk_ppu=?, utbk_pbm=?,
                                utbk_lit_indo=?, utbk_lit_ing=?, utbk_pm=?, total_utbk=?
                            WHERE id=?
                            """,
                            (
                                r["nis"],
                                r["nama"],
                                r["kategori"],
                                r["nama_to"],
                                r["tanggal"],
                                float(r["utbk_pu"]),
                                float(r["utbk_pk"]),
                                float(r["utbk_ppu"]),
                                float(r["utbk_pbm"]),
                                float(r["utbk_lit_indo"]),
                                float(r["utbk_lit_ing"]),
                                float(r["utbk_pm"]),
                                float(r["total_utbk"]),
                                primary_rec["id"],
                            ),
                        )
                        jml_update += 1
                    else:
                        jml_skip += 1
                    continue

            cursor.execute(
                """
                INSERT INTO nilai_to (
                    nis, nama, kategori, nama_to, tanggal,
                    utbk_pu, utbk_pk, utbk_ppu, utbk_pbm,
                    utbk_lit_indo, utbk_lit_ing, utbk_pm, total_utbk
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    r["nis"],
                    r["nama"],
                    r["kategori"],
                    r["nama_to"],
                    r["tanggal"],
                    float(r["utbk_pu"]),
                    float(r["utbk_pk"]),
                    float(r["utbk_ppu"]),
                    float(r["utbk_pbm"]),
                    float(r["utbk_lit_indo"]),
                    float(r["utbk_lit_ing"]),
                    float(r["utbk_pm"]),
                    float(r["total_utbk"]),
                ),
            )
            new_row_dict = r.to_dict()
            new_row_dict["id"] = cursor.lastrowid
            existing_records.append(new_row_dict)
            jml_insert += 1

        conn.commit()

    if jml_insert > 0 or jml_update > 0:
        invalidate_data_cache()
    return jml_insert, jml_update, jml_skip


def analisis_perubahan_spreadsheet(
    df_siap: pd.DataFrame,
    df_db: pd.DataFrame,
    auto_recalc_utbk: bool = True,
) -> tuple[pd.DataFrame, list[tuple], list[tuple]]:
    has_id_col = "id" in df_siap.columns
    by_id = {int(row["id"]): row for _, row in df_db.iterrows()} if not df_db.empty else {}
    by_nis_to = (
        {
            (normalisasi_kunci(row["nis"]), normalisasi_kunci(row["nama_to"])): row
            for _, row in df_db.iterrows()
        }
        if not df_db.empty
        else {}
    )
    by_nama_to = (
        {
            (normalisasi_kunci(row["nama"]), normalisasi_kunci(row["nama_to"])): row
            for _, row in df_db.iterrows()
        }
        if not df_db.empty
        else {}
    )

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
        "total_utbk": "Rata2",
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
                            perubahan_list.append(
                                f"{label_kolom_ringkas[col]}: {v_lama:g} -> {v_baru:g}"
                            )
                        elif col == "total_utbk":
                            total_manual_berubah = True
                else:
                    s_baru = str(r[col]).strip()
                    s_lama = str(existing_row[col]).strip()
                    if s_baru != s_lama:
                        perubahan_list.append(
                            f"{label_kolom_ringkas[col]}: {s_lama} -> {s_baru}"
                        )

            final_tot = float(r["total_utbk"])
            if auto_recalc_utbk and ((subtes_berubah and not total_manual_berubah) or final_tot <= 0):
                final_tot = round(sum(float(r[c]) for c in SUB_UTBK_COLS) / 7.0, 2)

            v_tot_lama = float(existing_row["total_utbk"])
            if round(final_tot, 2) != round(v_tot_lama, 2):
                perubahan_list.append(f"Rata2: {v_tot_lama:g} -> {final_tot:g}")

            if perubahan_list:
                status_str = "Diperbarui"
                ket_ubah = ", ".join(perubahan_list)
                update_tuples.append(
                    (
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
                        int(existing_row["id"]),
                    )
                )
            else:
                status_str = "Tetap (Tidak Berubah)"
                ket_ubah = "-"

            preview_rows.append(
                {
                    "Status": status_str,
                    "ID DB": int(existing_row["id"]),
                    "NIS": str(r["nis"]).strip(),
                    "Nama Siswa": str(r["nama"]).strip(),
                    "Seri TO": str(r["nama_to"]).strip(),
                    "Rata2 UTBK": final_tot,
                    "Detail Perubahan": ket_ubah,
                }
            )
        else:
            final_tot = float(r["total_utbk"])
            if final_tot <= 0:
                final_tot = round(sum(float(r[c]) for c in SUB_UTBK_COLS) / 7.0, 2)

            insert_tuples.append(
                (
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
                )
            )
            preview_rows.append(
                {
                    "Status": "Data Baru (Belum Ada di DB)",
                    "ID DB": "-",
                    "NIS": str(r["nis"]).strip(),
                    "Nama Siswa": str(r["nama"]).strip(),
                    "Seri TO": str(r["nama_to"]).strip(),
                    "Rata2 UTBK": final_tot,
                    "Detail Perubahan": "Record baru akan ditambahkan",
                }
            )

    return pd.DataFrame(preview_rows), update_tuples, insert_tuples


# ==============================================================================
# 5. SINKRONISASI GOOGLE SHEETS / DRIVE OTOMATIS
# ==============================================================================
def konversi_url_google_xlsx(url: str) -> tuple[str | None, str | None]:
    u = url.strip()
    m_gsheet = re.search(r"docs\.google\.com/spreadsheets/d/([a-zA-Z0-9-_]+)", u)
    if m_gsheet:
        return (
            f"https://docs.google.com/spreadsheets/d/{m_gsheet.group(1)}/export?format=xlsx",
            "gsheet",
        )

    m_gdrive = re.search(r"drive\.google\.com/(?:file/d/|open\?id=|uc\?id=)([a-zA-Z0-9-_]+)", u)
    if m_gdrive:
        return (
            f"https://drive.google.com/uc?export=download&id={m_gdrive.group(1)}",
            "gdrive",
        )

    return None, None


def unduh_bytes_dari_link(url: str) -> tuple[bytes | None, str | None]:
    export_url, jenis = konversi_url_google_xlsx(url)
    if not export_url:
        return None, (
            "Format tautan tidak dikenali. Gunakan tautan **Google Sheets** "
            "(`https://docs.google.com/spreadsheets/d/...`) atau **Google Drive** (`https://drive.google.com/file/d/...`)."
        )

    try:
        req = urllib.request.Request(export_url, headers={"User-Agent": "Mozilla/5.0"})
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

    df_db_now = load_all_nilai()
    df_siap, err_parse, fmt_detected, _ = parse_bytes_spreadsheet(
        raw_bytes=raw_bytes,
        filename="google_sync.xlsx",
        existing_df=df_db_now,
        pertahankan_id=False,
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

    jml_baru, jml_ubah, _ = simpan_batch_nilai_to(
        df_siap, "Perbarui jika NIS / Nama + Seri TO sudah ada (Upsert)"
    )
    set_setting("gsheet_last_hash", payload_hash)
    set_setting("gsheet_last_sync_time", waktu_str)
    set_setting(
        "gsheet_last_status",
        f"Berhasil ({fmt_detected}): +{jml_baru} data baru, {jml_ubah} data diperbarui",
    )
    return {
        "ran": True,
        "ok": True,
        "inserted": jml_baru,
        "updated": jml_ubah,
        "format": fmt_detected,
        "msg": f"Sinkronisasi selesai: +{jml_baru} data baru, {jml_ubah} data diperbarui.",
    }


# ==============================================================================
# 9. RENDER HALAMAN & NAVIGASI UTAMA
# ==============================================================================
def _terapkan_hasil_parallel_ke_state(res_dict: dict, selected_idx: int = 0) -> None:
    """Menyimpan hasil parallel racing / memori ke session_state & memilih jawaban utama."""
    responses = res_dict.get("responses", [])
    if not responses:
        return
    idx_valid = max(0, min(selected_idx, len(responses) - 1))
    utama = responses[idx_valid]

    st.session_state["ai_parallel_result"] = res_dict
    st.session_state["ai_selected_idx"] = idx_valid
    st.session_state["hasil_analisis_ai"] = utama.get("text", "")
    st.session_state["ai_used_model"] = f"{utama.get('slot_label', 'API')} • {utama.get('model', '')}"

    is_formal = bool(res_dict.get("is_formal", False))
    pertanyaan = str(res_dict.get("pertanyaan", "")).strip()
    if is_formal:
        st.session_state["ai_is_formal"] = True
        st.session_state["pertanyaan_qa_kustom_ai"] = ""
        st.session_state["hasil_qa_kustom_ai"] = ""
    else:
        st.session_state["ai_is_formal"] = False
        st.session_state["pertanyaan_qa_kustom_ai"] = pertanyaan
        st.session_state["hasil_qa_kustom_ai"] = utama.get("text", "")


def render_sidebar() -> str:
    st.sidebar.markdown("## 🎓 Portal Evaluasi UTBK")
    if st.session_state.logged_in:
        st.sidebar.success(f"👤 **{st.session_state.email}** (`{st.session_state.role.upper()}`)")
        sb_c1, sb_c2 = st.sidebar.columns(2)
        with sb_c1:
            if st.button("🔄 Reload", use_container_width=True, help="Muat ulang data & memori internal"):
                st.session_state["last_sync_check_ts"] = 0.0
                invalidate_data_cache()
                st.toast("Data & memori dimuat ulang secara internal!", icon="🔄")
                st.rerun()
        with sb_c2:
            if st.button("Logout 🚪", use_container_width=True):
                logout_user()
    else:
        st.sidebar.info("👁️ Mode: **Pelihat (Publik)**")
        if st.sidebar.button("🔄 Reload Internal", use_container_width=True, help="Muat ulang data terbaru"):
            st.session_state["last_sync_check_ts"] = 0.0
            invalidate_data_cache()
            st.toast("Data berhasil dimuat ulang!", icon="🔄")
            st.rerun()
        with st.sidebar.expander("🔐 Login Admin"):
            with st.form("sidebar_login_form"):
                email_input = st.text_input("Email / ID Admin", placeholder="fawwaz.i.azzaka")
                pass_input = st.text_input("Password", type="password")
                if st.form_submit_button("Masuk", use_container_width=True):
                    if not email_input or not pass_input:
                        st.warning("Isi Email dan Password.")
                    else:
                        login_user(email_input, pass_input)

    st.sidebar.divider()

    if st.session_state.logged_in and st.session_state.role == "admin":
        menu_options = [
            "📊 Dashboard & Grafik Nilai",
            "➕ Tambah Data TO (Admin)",
            "✏️ Edit / Hapus Data TO (Admin)",
            "👥 Kelola Akun User (Admin)",
        ]
    else:
        menu_options = ["📊 Dashboard & Grafik Nilai"]

    return st.sidebar.radio("Navigasi Utama", menu_options)


def render_dashboard_page() -> None:
    sync_enabled_now = get_setting("gsheet_sync_enabled", "0") == "1"
    sync_last_time = get_setting("gsheet_last_sync_time", "")
    badge_sync_html = ""
    if sync_enabled_now:
        waktu_info = f" • Terakhir cek: {html.escape(sync_last_time)}" if sync_last_time else ""
        badge_sync_html = (
            f"<div style='margin-top:8px;'>"
            f"<span class='sync-pill-active'>🔄 Auto-Sync Google Sheets Aktif{waktu_info}</span>"
            f"</div>"
        )

    st.markdown(
        f"""
        <div class="dashboard-header">
            <h1 class="dashboard-title">📊 Dashboard Analisis & Evaluasi Nilai UTBK</h1>
            <p class="dashboard-subtitle">Pemantauan capaian skala 50, tren perkembangan antar Try Out, simulasi target skor, evaluasi paralel 3 API Gemini AI, dan laporan PDF.</p>
            {badge_sync_html}
        </div>
        """,
        unsafe_allow_html=True,
    )

    df_all = load_all_nilai()
    if df_all.empty:
        st.markdown(
            """
            <div class="empty-state-box">
                <div class="empty-state-title">📭 Belum Ada Data Nilai Try Out Tersimpan</div>
                <div class="empty-state-desc">
                    Database saat ini masih kosong. Login sebagai <b>Admin</b> melalui bilah samping kiri, lalu masuk ke menu
                    <b>➕ Tambah Data TO (Admin)</b> untuk menginput nilai manual, mengunggah file Excel/CSV (mendukung format multi-sheet per siswa),
                    atau menghubungkan tautan <b>Google Sheets</b> agar data tersinkronisasi otomatis.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.stop()

    # --- PANEL FILTER & TARGET ---
    with st.container(border=True):
        f_col1, f_col2, f_col3, f_col4, f_col5 = st.columns([1.15, 1.45, 1.15, 1.05, 1.1])

        with f_col1:
            opsi_kat = ["Semua Kategori"] + sorted(df_all["kategori"].dropna().unique().tolist())
            sel_kategori = st.selectbox("Kategori Peserta", opsi_kat)

        df_step1 = df_all if sel_kategori == "Semua Kategori" else df_all[df_all["kategori"] == sel_kategori]

        with f_col2:
            opsi_siswa = ["Semua Siswa"] + sorted(df_step1["nama"].dropna().unique().tolist())
            sel_siswa = st.selectbox("Nama Siswa", opsi_siswa)

        df_step2 = df_step1 if sel_siswa == "Semua Siswa" else df_step1[df_step1["nama"] == sel_siswa]

        with f_col3:
            opsi_nis = ["Semua NIS"] + sorted(df_step2["nis"].dropna().unique().tolist())
            sel_nis = st.selectbox("NIS / ID Siswa", opsi_nis)

        with f_col4:
            saved_target = float(get_setting("target_skor_utbk", "750") or "750")
            target_skor = st.number_input(
                "Target Skor UTBK",
                min_value=300.0,
                max_value=1000.0,
                value=saved_target,
                step=10.0,
                format="%.0f",
            )
            if round(target_skor, 2) != round(saved_target, 2):
                set_setting("target_skor_utbk", str(target_skor))

        with f_col5:
            mode_skala_label = st.selectbox(
                "Skala Sumbu Y Grafik", ["Dinamis (Fokus Rentang)", "Penuh (0 - 900)"]
            )
            mode_skala = "dinamis" if "Dinamis" in mode_skala_label else "penuh"

    filtered_df = df_step2 if sel_nis == "Semua NIS" else df_step2[df_step2["nis"] == sel_nis]
    if filtered_df.empty:
        st.warning("⚠️ Tidak ada data yang cocok dengan kombinasi filter yang dipilih.")
        st.stop()

    # --- KARTU KPI & PROGRESS TARGET ---
    mean_utbk = float(filtered_df["total_utbk"].mean())
    max_utbk = float(filtered_df["total_utbk"].max())
    median_utbk = float(filtered_df["total_utbk"].median())
    min_utbk = float(filtered_df["total_utbk"].min())
    best_row = filtered_df.loc[filtered_df["total_utbk"].idxmax()]
    gap_target = target_skor - mean_utbk
    pct_target = min(100.0, max(0.0, (mean_utbk / target_skor * 100.0))) if target_skor > 0 else 0.0
    bar_color = "#059669" if gap_target <= 0 else ("#0284C7" if pct_target >= 80 else "#F59E0B")

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        sub_gap = (
            f"Surplus +{abs(gap_target):.2f} dari target"
            if gap_target <= 0
            else f"Kurang {gap_target:.2f} ke target {target_skor:g}"
        )
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Rata-rata Skor UTBK</div>
                <div class="kpi-value">{mean_utbk:.2f}</div>
                <div class="kpi-sub" style="color:{bar_color};">{sub_gap}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Skor Tertinggi</div>
                <div class="kpi-value">{max_utbk:.2f}</div>
                <div class="kpi-sub">{html.escape(str(best_row['nama']))} ({html.escape(str(best_row['nama_to']))})</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Nilai Tengah (Median)</div>
                <div class="kpi-value">{median_utbk:.2f}</div>
                <div class="kpi-sub">{len(filtered_df)} record • {filtered_df['nama'].nunique()} siswa</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Skor Terendah</div>
                <div class="kpi-value">{min_utbk:.2f}</div>
                <div class="kpi-sub">Kategori dominan: {kategorikan_skor(mean_utbk)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    status_prog_txt = (
        f"🎉 Target <b>{target_skor:g}</b> telah tercapai (<b>{pct_target:.1f}%</b>)"
        if gap_target <= 0
        else f"Progress menuju target <b>{target_skor:g}</b>: <b>{pct_target:.1f}%</b> (butuh <b>+{gap_target:.2f}</b> poin lagi)"
    )
    st.markdown(
        f"""
        <div class="target-progress-wrap">
            <div style="display:flex; justify-content:space-between; align-items:center; font-size:0.84rem; color:#1E293B;">
                <span>🎯 {status_prog_txt}</span>
                <span style="font-weight:700; color:{bar_color};">{mean_utbk:.2f} / {target_skor:g}</span>
            </div>
            <div class="target-progress-track">
                <div class="target-progress-fill" style="width:{pct_target:.1f}%; background:{bar_color};"></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_dist, tab_tren, tab_cmp, tab_ai, tab_rekap = st.tabs(
        [
            "🍩 Distribusi Capaian & 7 Sub-tes",
            "📈 Tren Perkembangan Antar TO",
            "⚖️ Perbandingan Antar TO & Proyeksi Target",
            "🤖 Analisis Cerdas & Strategi Belajar (3-API Parallel + Memori)",
            "📋 Data Lengkap & Rekap Sub-tes",
        ]
    )

    urutan_to_aktif = urutkan_seri_to(filtered_df)
    eval_to_utama: str | None = urutan_to_aktif[-1] if urutan_to_aktif else None
    eval_to_pembanding: str | None = None
    sisa_to_target: int = 3

    # --- TAB 1: DISTRIBUSI CAPAIAN & 7 SUB-TES ---
    with tab_dist:
        c_fokus1, _ = st.columns([1.4, 2.6])
        with c_fokus1:
            opsi_to_fokus = ["Semua TO Terpilih"] + urutan_to_aktif
            sel_to_fokus = st.selectbox(
                "Cakupan Seri TO (Distribusi & PDF)", opsi_to_fokus, key="sel_to_fokus_dash"
            )

        df_capai = (
            filtered_df
            if sel_to_fokus == "Semua TO Terpilih"
            else filtered_df[filtered_df["nama_to"] == sel_to_fokus]
        )
        if df_capai.empty:
            df_capai = filtered_df.copy()

        with st.container(border=True):
            col_donut_main, col_top_main = st.columns([1.35, 1.0])
            with col_donut_main:
                df_pie_main = susun_data_pie_dengan_siswa(df_capai, "total_utbk")
                df_pie_nonzero = df_pie_main[df_pie_main["Jumlah"] > 0].reset_index(drop=True)
                fig_donut = px.pie(
                    df_pie_nonzero,
                    names="Kategori Skor",
                    values="Jumlah",
                    hole=0.52,
                    color="Kategori Skor",
                    color_discrete_map=WARNA_KATEGORI,
                    category_orders={"Kategori Skor": URUTAN_KATEGORI},
                    custom_data=["Daftar Siswa"],
                    title=f"Distribusi Rata-rata Skor UTBK ({sel_to_fokus})",
                )
                fig_donut.update_traces(
                    sort=False,
                    direction="clockwise",
                    textposition="inside",
                    textinfo="percent+value",
                    hovertemplate="<b>Rentang %{label}</b><br>Jumlah: %{value} (%{percent})<br><b>Daftar:</b>%{customdata[0]}<extra></extra>",
                )
                fig_donut.add_annotation(
                    text=f"<b>Rata-rata</b><br><span style='font-size:18px;color:#0284C7;'>{df_capai['total_utbk'].mean():.2f}</span>",
                    x=0.5,
                    y=0.5,
                    showarrow=False,
                    font=dict(size=12, color="#334155"),
                )
                st.plotly_chart(
                    terapkan_gaya_plotly(fig_donut, height=360, is_pie=True), use_container_width=True
                )

            with col_top_main:
                st.markdown("#### 🏆 Sorotan 5 Capaian Tertinggi")
                st.caption(f"Peringkat tertinggi pada cakupan **{sel_to_fokus}** berdasarkan rata-rata UTBK.")
                render_tabel_tanpa_garis(
                    buat_tabel_sorotan(df_capai, "total_utbk"), accent_cols=["Skor"], muted_cols=["No."]
                )

        with st.container(border=True):
            st.markdown("#### 📊 Matriks Ketercapaian Skala 50 (Rata-rata & 7 Sub-tes)")
            matriks_rows = []
            for col_db, lbl_sub in [("total_utbk", "RATA-RATA UTBK")] + list(UTBK_LABELS.items()):
                vc_sub = df_capai[col_db].apply(kategorikan_skor).value_counts()
                row_m = {
                    "Komponen / Sub-tes": lbl_sub,
                    "Mean": round(float(df_capai[col_db].mean()), 2),
                }
                for kat in URUTAN_KATEGORI:
                    jml_k = int(vc_sub.get(kat, 0))
                    pct_k = (jml_k / len(df_capai) * 100.0) if len(df_capai) > 0 else 0.0
                    row_m[kat] = f"{jml_k} ({pct_k:.0f}%)" if jml_k > 0 else "-"
                matriks_rows.append(row_m)

            render_tabel_tanpa_garis(
                pd.DataFrame(matriks_rows),
                right_cols=["Mean"] + URUTAN_KATEGORI,
                accent_cols=["Mean"],
            )

        st.markdown("### 🧩 Rincian Diagram & Sorotan per Sub-tes UTBK")
        sub_items = list(UTBK_LABELS.items())
        for idx_pair in range(0, len(sub_items), 2):
            cols_pair = st.columns(2)
            for offset in range(2):
                if idx_pair + offset >= len(sub_items):
                    break
                col_db, label_sub = sub_items[idx_pair + offset]
                with cols_pair[offset]:
                    with st.container(border=True):
                        mean_s = float(df_capai[col_db].mean())
                        max_s = float(df_capai[col_db].max())
                        st.markdown(
                            f"<span class='subtest-badge'>Sub-tes {idx_pair + offset + 1}/7</span>",
                            unsafe_allow_html=True,
                        )
                        st.markdown(
                            f"**{label_sub}** — Rata-rata: **`{mean_s:.2f}`** | Tertinggi: **`{max_s:g}`**"
                        )

                        df_pie_s = susun_data_pie_dengan_siswa(df_capai, col_db)
                        df_pie_s_nz = df_pie_s[df_pie_s["Jumlah"] > 0].reset_index(drop=True)
                        fig_sub = px.pie(
                            df_pie_s_nz,
                            names="Kategori Skor",
                            values="Jumlah",
                            hole=0.50,
                            color="Kategori Skor",
                            color_discrete_map=WARNA_KATEGORI,
                            category_orders={"Kategori Skor": URUTAN_KATEGORI},
                            custom_data=["Daftar Siswa"],
                        )
                        fig_sub.update_traces(
                            sort=False,
                            direction="clockwise",
                            textposition="inside",
                            textinfo="percent+value",
                            hovertemplate="<b>%{label}</b><br>Jumlah: %{value} (%{percent})<br><b>Daftar:</b>%{customdata[0]}<extra></extra>",
                        )
                        fig_sub.update_layout(margin=dict(t=16, b=16, l=10, r=10))
                        st.plotly_chart(
                            terapkan_gaya_plotly(fig_sub, height=255, is_pie=True),
                            use_container_width=True,
                        )
                        render_tabel_tanpa_garis(
                            buat_tabel_sorotan(df_capai, col_db),
                            accent_cols=["Skor"],
                            muted_cols=["No."],
                        )

    # --- TAB 2: TREN PERKEMBANGAN ANTAR TO ---
    with tab_tren:
        render_legenda_zona_warna()

        agg_tren = filtered_df.groupby("nama_to", as_index=False).agg(
            rata2=("total_utbk", "mean"),
            maks=("total_utbk", "max"),
            minim=("total_utbk", "min"),
            jumlah_data=("total_utbk", "count"),
        )
        agg_tren = urutkan_df_by_to(agg_tren, urutan_to_aktif)

        with st.container(border=True):
            fig_tren_tot = go.Figure()
            if filtered_df["nama"].nunique() > 1:
                fig_tren_tot.add_trace(
                    go.Scatter(
                        x=agg_tren["nama_to"].astype(str),
                        y=agg_tren["maks"],
                        mode="lines",
                        line=dict(width=0),
                        showlegend=False,
                        hoverinfo="skip",
                    )
                )
                fig_tren_tot.add_trace(
                    go.Scatter(
                        x=agg_tren["nama_to"].astype(str),
                        y=agg_tren["minim"],
                        mode="lines",
                        line=dict(width=0),
                        fill="tonexty",
                        fillcolor="rgba(2, 132, 199, 0.14)",
                        name="Rentang Min - Maks Siswa",
                    )
                )

            fig_tren_tot.add_trace(
                go.Scatter(
                    x=agg_tren["nama_to"].astype(str),
                    y=agg_tren["rata2"].round(2),
                    mode="lines+markers+text",
                    text=[f"<b>{v:.1f}</b>" for v in agg_tren["rata2"]],
                    textposition="top center",
                    line=dict(color="#0F172A", width=3),
                    marker=dict(size=9, color="#0284C7", line=dict(color="#FFFFFF", width=2)),
                    name="Rata-rata Skor UTBK",
                )
            )
            fig_tren_tot.add_hline(
                y=target_skor,
                line_dash="dash",
                line_color="#059669",
                line_width=2,
                annotation_text=f"Target UTBK ({target_skor:g})",
                annotation_position="top left",
                annotation_font=dict(color="#059669", size=11),
            )
            fig_tren_tot.update_layout(
                title="Tren Rata-rata Skor UTBK Antar Seri TO vs Garis Target", yaxis_title="Skor UTBK"
            )
            y_all_tot = (
                agg_tren["rata2"].tolist()
                + agg_tren["maks"].tolist()
                + agg_tren["minim"].tolist()
                + [target_skor]
            )
            terapkan_zona_skor_grafik(fig_tren_tot, y_all_tot, mode_skala=mode_skala)
            st.plotly_chart(terapkan_gaya_plotly(fig_tren_tot, height=370), use_container_width=True)

        with st.container(border=True):
            fig_tren_sub = go.Figure()
            all_sub_y = [target_skor]
            for idx_s, (col_db, label_sub) in enumerate(UTBK_LABELS.items()):
                agg_s = filtered_df.groupby("nama_to", as_index=False)[col_db].mean()
                agg_s = urutkan_df_by_to(agg_s, urutan_to_aktif)
                ys = agg_s[col_db].round(2).tolist()
                all_sub_y.extend(ys)
                fig_tren_sub.add_trace(
                    go.Scatter(
                        x=agg_s["nama_to"].astype(str),
                        y=ys,
                        mode="lines+markers",
                        line=dict(width=2.3, color=PALET_GARIS_HARMONIS[idx_s % len(PALET_GARIS_HARMONIS)]),
                        marker=dict(size=6),
                        name=label_sub,
                    )
                )

            fig_tren_sub.add_hline(
                y=target_skor,
                line_dash="dash",
                line_color="#059669",
                line_width=2,
                annotation_text=f"Target ({target_skor:g})",
                annotation_position="top left",
                annotation_font=dict(color="#059669", size=11),
            )
            fig_tren_sub.update_layout(
                title="Tren Perkembangan 7 Sub-tes UTBK Antar Seri TO", yaxis_title="Skor Sub-tes"
            )
            terapkan_zona_skor_grafik(fig_tren_sub, all_sub_y, mode_skala=mode_skala)
            st.plotly_chart(terapkan_gaya_plotly(fig_tren_sub, height=400), use_container_width=True)

    # --- TAB 3: PERBANDINGAN ANTAR TO & PROYEKSI TARGET ---
    with tab_cmp:
        with st.container(border=True):
            c_eval1, c_eval2, c_eval3 = st.columns([1.3, 1.5, 1.0])
            with c_eval1:
                eval_to_utama = st.selectbox(
                    "Seri TO Evaluasi Utama",
                    urutan_to_aktif,
                    index=len(urutan_to_aktif) - 1,
                    key="eval_to_utama_sel",
                )
            idx_utama = urutan_to_aktif.index(eval_to_utama)
            to_sebelumnya = urutan_to_aktif[:idx_utama]
            opsi_pembanding = (["Rata-rata Semua TO Sebelumnya"] if to_sebelumnya else []) + [
                t for t in urutan_to_aktif if t != eval_to_utama
            ]

            with c_eval2:
                if opsi_pembanding:
                    default_idx_cmp = 1 if (to_sebelumnya and len(opsi_pembanding) > 1) else 0
                    eval_to_pembanding = st.selectbox(
                        "Bandingkan Dengan",
                        opsi_pembanding,
                        index=default_idx_cmp,
                        key="eval_to_pembanding_sel",
                    )
                else:
                    eval_to_pembanding = "-"
                    st.selectbox("Bandingkan Dengan", ["- (Baru tersedia 1 seri TO)"], disabled=True)

            with c_eval3:
                sisa_to_target = int(
                    st.number_input(
                        "Sisa Seri TO Menuju UTBK",
                        min_value=1,
                        max_value=20,
                        value=3,
                        step=1,
                        key="sisa_to_target_num",
                    )
                )

        df_cur = filtered_df[filtered_df["nama_to"] == eval_to_utama]
        has_cmp = False
        df_base = pd.DataFrame()
        label_base = "-"

        if len(urutan_to_aktif) >= 2 and eval_to_pembanding != "-":
            if eval_to_pembanding == "Rata-rata Semua TO Sebelumnya" and to_sebelumnya:
                df_base = filtered_df[filtered_df["nama_to"].isin(to_sebelumnya)]
                label_base = f"Rata-rata {len(to_sebelumnya)} TO Sebelumnya"
            elif eval_to_pembanding in urutan_to_aktif:
                df_base = filtered_df[filtered_df["nama_to"] == eval_to_pembanding]
                label_base = eval_to_pembanding
            has_cmp = not df_base.empty

        skor_cur = float(df_cur["total_utbk"].mean())
        skor_base = float(df_base["total_utbk"].mean()) if has_cmp else skor_cur
        delta_utbk = skor_cur - skor_base
        pct_utbk = (delta_utbk / skor_base * 100.0) if (has_cmp and skor_base > 0) else 0.0
        gap_eval = target_skor - skor_cur
        wajib_per_to = max(0.0, gap_eval) / float(sisa_to_target)

        m1, m2, m3 = st.columns(3)
        with m1:
            delta_str = (
                f"{delta_utbk:+.2f} poin ({pct_utbk:+.1f}%) vs {label_base}"
                if has_cmp
                else "Belum ada TO pembanding"
            )
            delta_clr = "#059669" if delta_utbk >= 0 else "#E11D48"
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">Skor {html.escape(eval_to_utama)}</div>
                    <div class="kpi-value">{skor_cur:.2f}</div>
                    <div class="kpi-sub" style="color:{delta_clr};">{html.escape(delta_str)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with m2:
            gap_lbl = f"Surplus +{abs(gap_eval):.2f} poin" if gap_eval <= 0 else f"Kurang {gap_eval:.2f} poin"
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">Jarak ke Target ({target_skor:g})</div>
                    <div class="kpi-value">{gap_lbl}</div>
                    <div class="kpi-sub">Target akhir: {target_skor:g}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with m3:
            wajib_txt = "Target Tercapai!" if gap_eval <= 0 else f"+{wajib_per_to:.2f} poin / TO"
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">Kebutuhan Kenaikan ({sisa_to_target} Sisa TO)</div>
                    <div class="kpi-value">{wajib_txt}</div>
                    <div class="kpi-sub">Kecepatan rata-rata agar tembus target</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with st.container(border=True):
            short_sub_labels = ["PU", "PK", "PPU", "PBM", "Lit. Indo", "Lit. Ing", "PM"]
            sub_cols_list = list(UTBK_LABELS.keys())
            fig_bar_cmp = go.Figure()

            if has_cmp:
                fig_bar_cmp.add_trace(
                    go.Bar(
                        x=short_sub_labels,
                        y=[round(float(df_base[c].mean()), 2) for c in sub_cols_list],
                        name=label_base,
                        marker_color="#94A3B8",
                        text=[f"{df_base[c].mean():.0f}" for c in sub_cols_list],
                        textposition="outside",
                    )
                )

            fig_bar_cmp.add_trace(
                go.Bar(
                    x=short_sub_labels,
                    y=[round(float(df_cur[c].mean()), 2) for c in sub_cols_list],
                    name=eval_to_utama,
                    marker_color="#0284C7",
                    text=[f"{df_cur[c].mean():.0f}" for c in sub_cols_list],
                    textposition="outside",
                )
            )
            fig_bar_cmp.add_hline(
                y=target_skor,
                line_dash="dash",
                line_color="#059669",
                line_width=2,
                annotation_text=f"Target ({target_skor:g})",
                annotation_position="top right",
            )
            fig_bar_cmp.update_layout(
                barmode="group",
                title=f"Perbandingan 7 Sub-tes: {eval_to_utama}" + (f" vs {label_base}" if has_cmp else ""),
                yaxis_title="Skor Sub-tes",
            )
            st.plotly_chart(terapkan_gaya_plotly(fig_bar_cmp, height=350), use_container_width=True)

            cmp_rows = []
            for col_db, lbl_sub in [("total_utbk", "RATA-RATA SKOR UTBK")] + list(UTBK_LABELS.items()):
                vc = float(df_cur[col_db].mean())
                vb = float(df_base[col_db].mean()) if has_cmp else vc
                ds = vc - vb
                ps = (ds / vb * 100.0) if (has_cmp and vb > 0) else 0.0
                gs = target_skor - vc
                ws = max(0.0, gs) / float(sisa_to_target)
                cmp_rows.append(
                    {
                        "Komponen / Sub-tes": lbl_sub,
                        "Pembanding": f"{vb:.2f}" if has_cmp else "-",
                        "Evaluasi Utama": f"{vc:.2f}",
                        "Delta": f"{ds:+.2f}" if has_cmp else "-",
                        "Ubah %": f"{ps:+.1f}%" if has_cmp else "-",
                        "Gap Target": f"+{abs(gs):.2f}" if gs <= 0 else f"-{gs:.2f}",
                        f"Wajib / TO ({sisa_to_target}x)": "Tercapai" if gs <= 0 else f"+{ws:.2f}",
                    }
                )
            render_tabel_tanpa_garis(
                pd.DataFrame(cmp_rows),
                right_cols=[
                    "Pembanding",
                    "Evaluasi Utama",
                    "Delta",
                    "Ubah %",
                    "Gap Target",
                    f"Wajib / TO ({sisa_to_target}x)",
                ],
                accent_cols=["Evaluasi Utama"],
            )

    # --- TAB 4: ANALISIS CERDAS & STRATEGI BELAJAR (3-API PARALLEL + MEMORI) ---
    with tab_ai:
        with st.container(border=True):
            jml_keys_aktif = len(get_all_gemini_api_keys())
            st.markdown("#### 🤖 Asisten Cerdas UTBK (Memori Data Instan + 3-API Parallel Racing)")
            st.caption(
                f"Sistem memeriksa **Memori Data (RAM & Database)** terlebih dahulu agar hasil muncul instan. "
                f"Jika belum ada di memori, sistem memanggil **3 jalur API secara paralel bersamaan** ({jml_keys_aktif} API Key terdeteksi), "
                f"menampilkan **jawaban yang paling cepat selesai di layar utama**, dan menyediakan **jawaban lainnya sebagai alternatif**."
            )

            ai_c1, ai_c2 = st.columns([2.4, 1.0])
            with ai_c1:
                catatan_ai = st.text_input(
                    "Tanya Apa Saja / Fokus Analisis (Kosongkan = Laporan Evaluasi Lengkap)",
                    placeholder="Contoh: Siapa saja yang berpeluang lolos UI dan jurusan apa yang cocok?",
                )
            with ai_c2:
                opsi_model_ai, _ = get_daftar_model_gemini_tersedia()
                model_ai = st.selectbox("Model Gemini Prioritas", opsi_model_ai, key="sel_model_ai_dash")

            btn_col1, btn_col2, btn_col3 = st.columns([1.45, 1.15, 0.95])
            with btn_col1:
                label_tombol_ai = (
                    "⚡ Jawab Cepat (Memori / 3 API Paralel)"
                    if catatan_ai.strip()
                    else "⚡ Generate Evaluasi Lengkap (Memori / 3 API)"
                )
                klik_gen_ai = st.button(
                    label_tombol_ai, type="primary", use_container_width=True
                )
            with btn_col2:
                klik_force_3api = st.button(
                    "🚀 Paksa Panggil 3 API Baru",
                    use_container_width=True,
                    help="Abaikan memori cache dan jalankan balapan 3 API paralel baru",
                )
            with btn_col3:
                if st.session_state.get("hasil_analisis_ai"):
                    if st.button("🗑️ Bersihkan", use_container_width=True):
                        for k_del in [
                            "ai_parallel_result",
                            "ai_selected_idx",
                            "hasil_analisis_ai",
                            "hasil_qa_kustom_ai",
                            "pertanyaan_qa_kustom_ai",
                            "ai_used_model",
                            "ai_is_formal",
                        ]:
                            st.session_state.pop(k_del, None)
                        st.rerun()

            if klik_gen_ai or klik_force_3api:
                spinner_txt = (
                    "Memanggil 3 jalur Gemini API secara paralel (jawaban tercepat akan langsung tampil)..."
                    if klik_force_3api
                    else "Mengecek memori data & menjalankan balapan 3 API paralel jika diperlukan..."
                )
                with st.spinner(spinner_txt):
                    res_parallel = generate_analisis_gemini_parallel(
                        filtered_df=filtered_df,
                        utbk_labels=UTBK_LABELS,
                        sel_siswa=sel_siswa,
                        sel_kategori=sel_kategori,
                        target_skor=target_skor,
                        catatan_tambahan=catatan_ai,
                        model_name=model_ai,
                        paksa_laporan_formal=False,
                        bypass_cache=klik_force_3api,
                    )

                if not res_parallel.get("ok"):
                    st.error(f"❌ {res_parallel.get('error')}")
                else:
                    _terapkan_hasil_parallel_ke_state(res_parallel, selected_idx=0)
                    fastest = res_parallel["responses"][0]
                    if res_parallel.get("from_cache"):
                        sumber_mem = "Memori RAM" if res_parallel.get("cache_source") == "memory_ram" else "Memori Database"
                        st.success(
                            f"⚡ Dimuat instan dari **{sumber_mem}** dalam **{res_parallel.get('total_elapsed_sec', 0):.3f} detik** "
                            f"({len(res_parallel['responses'])} variasi jawaban tersedia)!"
                        )
                    else:
                        st.success(
                            f"🏁 Selesai! **{len(res_parallel['responses'])}/{res_parallel.get('total_workers', 3)}** jalur API merespons. "
                            f"Tercepat: **`{fastest.get('slot_label')}`** (`{fastest.get('model')}`) dalam **{fastest.get('elapsed_sec')} detik**!"
                        )

            res_aktif = st.session_state.get("ai_parallel_result")
            if res_aktif and res_aktif.get("responses"):
                responses_list = res_aktif["responses"]
                sel_idx_now = max(0, min(st.session_state.get("ai_selected_idx", 0), len(responses_list) - 1))
                utama_item = responses_list[sel_idx_now]

                st.divider()
                if res_aktif.get("from_cache"):
                    sumber_lbl = "Memori RAM" if res_aktif.get("cache_source") == "memory_ram" else "Memori Database"
                    st.markdown(
                        f"<span class='ai-memory-badge'>🧠 Sumber: {html.escape(sumber_lbl)} • "
                        f"Tersimpan: {html.escape(str(res_aktif.get('created_at', '-')))} • "
                        f"Waktu Muat: {res_aktif.get('total_elapsed_sec', 0):.3f}s</span>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f"<span class='ai-speed-badge'>⚡ Jawaban Tercepat #{utama_item.get('rank', 1)} • "
                        f"{html.escape(str(utama_item.get('slot_label', 'API')))} "
                        f"({html.escape(str(utama_item.get('model', '')))}) • "
                        f"Latensi: {utama_item.get('elapsed_sec', 0)} detik</span>",
                        unsafe_allow_html=True,
                    )

                if res_aktif.get("pertanyaan"):
                    st.markdown(f"**💬 Pertanyaan:** *{res_aktif['pertanyaan']}*")

                # TAMPILKAN JAWABAN TERCEPAT (UTAMA) LANGSUNG DI LAYAR
                st.markdown(utama_item.get("text", ""))

                # TAMPILKAN JAWABAN LAINNYA SEBAGAI ALTERNATIF
                if len(responses_list) > 1:
                    st.divider()
                    st.markdown(
                        f"#### 🔀 Jawaban Alternatif dari Jalur API Paralel Lainnya ({len(responses_list) - 1} Alternatif)"
                    )
                    alt_indices = [i for i in range(len(responses_list)) if i != sel_idx_now]
                    alt_tab_labels = [
                        f"Alternatif #{responses_list[i].get('rank', i + 1)} • "
                        f"{responses_list[i].get('slot_label', 'API')} ({responses_list[i].get('model', '')} • "
                        f"{responses_list[i].get('elapsed_sec', 0)}s)"
                        for i in alt_indices
                    ]
                    alt_tabs = st.tabs(alt_tab_labels)
                    for tab_obj, alt_i in zip(alt_tabs, alt_indices):
                        with tab_obj:
                            alt_item = responses_list[alt_i]
                            ac1, ac2 = st.columns([2.5, 1.0])
                            with ac1:
                                st.caption(
                                    f"Jalur: **{alt_item.get('slot_label')}** | Model: `{alt_item.get('model')}` | "
                                    f"Waktu Respons: **{alt_item.get('elapsed_sec')} detik**"
                                )
                            with ac2:
                                if st.button(
                                    "📌 Jadikan Jawaban Utama & PDF",
                                    key=f"promote_alt_btn_{alt_i}",
                                    use_container_width=True,
                                ):
                                    _terapkan_hasil_parallel_ke_state(res_aktif, selected_idx=alt_i)
                                    st.toast("Jawaban alternatif dipromosikan menjadi jawaban utama!", icon="📌")
                                    st.rerun()
                            st.markdown(alt_item.get("text", ""))
            else:
                st.info(
                    "💡 Ketik pertanyaan bebas di atas atau klik tombol untuk menjalankan analisis. "
                    "Setiap hasil otomatis tersimpan di memori agar akses berikutnya langsung terbuka dalam sekejap."
                )

            # --- MEMORI DATA JAWABAN TERSIMPAN (RIWAYAT INSTAN) ---
            riwayat_memori = ambil_riwayat_memori_ai(limit=20)
            if riwayat_memori:
                st.divider()
                with st.expander(
                    f"🧠 Memori Jawaban Tersimpan ({len(riwayat_memori)} Analisis Siap Pakai Tanpa Panggil API)",
                    expanded=False,
                ):
                    opsi_mem_labels = [
                        f"[{item['created_at']}] {item['subjek']} (Target {item['target_skor']:g}) — "
                        f"{('Laporan Evaluasi Lengkap' if item['is_formal'] else item['pertanyaan'][:65])} "
                        f"({len(item['responses'])} respons)"
                        for item in riwayat_memori
                    ]
                    pilih_mem_lbl = st.selectbox(
                        "Pilih analisis dari memori untuk ditampilkan langsung:",
                        opsi_mem_labels,
                        key="sel_memori_riwayat_ai",
                    )
                    idx_mem = opsi_mem_labels.index(pilih_mem_lbl)
                    if st.button(
                        "⚡ Muat Analisis Ini dari Memori Sekarang",
                        key="btn_load_memori_ai",
                        use_container_width=True,
                    ):
                        item_pilih = riwayat_memori[idx_mem]
                        restored_dict = {
                            "ok": True,
                            "from_cache": True,
                            "cache_source": "memory_db",
                            "cache_key": item_pilih["cache_key"],
                            "created_at": item_pilih["created_at"],
                            "responses": item_pilih["responses"],
                            "total_elapsed_sec": 0.001,
                            "is_formal": item_pilih["is_formal"],
                            "pertanyaan": item_pilih["pertanyaan"],
                            "error": None,
                        }
                        _terapkan_hasil_parallel_ke_state(restored_dict, selected_idx=0)
                        st.toast("Berhasil dimuat instan dari memori!", icon="⚡")
                        st.rerun()

    # --- TAB 5: DATA LENGKAP & REKAP SUB-TES ---
    with tab_rekap:
        with st.container(border=True):
            st.markdown("#### 📋 Tabel Lengkap Capaian Nilai UTBK")
            df_tampil = filtered_df.sort_values(by=["total_utbk", "tanggal"], ascending=[False, False]).copy()
            df_tampil_disp = df_tampil[
                ["nis", "nama", "kategori", "nama_to", "tanggal", *SUB_UTBK_COLS, "total_utbk"]
            ].copy()
            df_tampil_disp.columns = [
                "NIS",
                "Nama Siswa",
                "Kategori",
                "Seri TO",
                "Tanggal",
                "PU",
                "PK",
                "PPU",
                "PBM",
                "Lit. Indo",
                "Lit. Ing",
                "PM",
                "Rata-rata UTBK",
            ]
            render_tabel_tanpa_garis(
                df_tampil_disp,
                height=420,
                accent_cols=["Rata-rata UTBK"],
                muted_cols=["NIS", "Tanggal"],
            )

        st.markdown("### 🏅 Rekapitulasi Peringkat per Sub-tes")
        rekap_items = list(UTBK_LABELS.items())
        for r_idx in range(0, len(rekap_items), 2):
            r_cols = st.columns(2)
            for off in range(2):
                if r_idx + off >= len(rekap_items):
                    break
                c_db, l_sub = rekap_items[r_idx + off]
                with r_cols[off]:
                    with st.container(border=True):
                        st.markdown(f"**{l_sub}**")
                        render_tabel_tanpa_garis(
                            buat_tabel_rekap_subtes(filtered_df, c_db),
                            height=250,
                            accent_cols=["Skor"],
                            muted_cols=["No."],
                        )

    # --- EXPORT LAPORAN PDF LENGKAP ---
    st.divider()
    with st.container(border=True):
        st.markdown("### 📄 Export Laporan Evaluasi Lengkap (PDF)")
        st.caption(
            "Menghasilkan laporan PDF multi-halaman berisi KPI, diagram donat skala 50, rincian 7 sub-tes, grafik tren vs target, "
            "lampiran tabel lengkap, Bab Evaluasi Perbandingan Antar TO, serta Bab Analisis Gemini AI (dari memori / 3 API paralel)."
        )

        pdf_c1, pdf_c2, pdf_c3 = st.columns([1.2, 1.3, 1.2])
        with pdf_c1:
            sertakan_cmp_pdf = st.checkbox(
                "Sertakan Bab Evaluasi Perbandingan TO", value=True, key="chk_sertakan_cmp_pdf"
            )
        with pdf_c2:
            ada_ai_formal = bool(
                st.session_state.get("ai_is_formal")
                and st.session_state.get("hasil_analisis_ai", "").strip()
            )
            ada_qa_kustom = bool(st.session_state.get("hasil_qa_kustom_ai", "").strip())
            status_lbl_pdf = (
                "(Tersedia)"
                if ada_ai_formal
                else ("(Auto + Lampiran Q&A)" if ada_qa_kustom else "(Memori / 3 API Paralel)")
            )
            sertakan_ai_pdf = st.checkbox(
                f"Sertakan Bab Analisis Gemini AI {status_lbl_pdf}",
                value=ada_ai_formal or ada_qa_kustom,
                key="chk_sertakan_ai_pdf",
            )
        with pdf_c3:
            siapkan_pdf = st.button("🖨️ Buat & Siapkan File PDF", type="primary", use_container_width=True)

        if siapkan_pdf:
            with st.spinner("Menyusun grafik resolusi tinggi & merakit dokumen PDF..."):
                teks_ai_untuk_pdf = ""
                if sertakan_ai_pdf:
                    if st.session_state.get("ai_is_formal") and st.session_state.get("hasil_analisis_ai"):
                        teks_ai_untuk_pdf = st.session_state["hasil_analisis_ai"].strip()
                    else:
                        res_pdf_ai = generate_analisis_gemini_parallel(
                            filtered_df=filtered_df,
                            utbk_labels=UTBK_LABELS,
                            sel_siswa=sel_siswa,
                            sel_kategori=sel_kategori,
                            target_skor=target_skor,
                            model_name=st.session_state.get("sel_model_ai_dash", ""),
                            paksa_laporan_formal=True,
                            bypass_cache=False,
                        )
                        if res_pdf_ai.get("ok") and res_pdf_ai.get("responses"):
                            teks_ai_untuk_pdf = res_pdf_ai["responses"][0].get("text", "")
                            qa_tanya = st.session_state.get("pertanyaan_qa_kustom_ai", "").strip()
                            qa_jawab = st.session_state.get("hasil_qa_kustom_ai", "").strip()
                            if qa_tanya and qa_jawab:
                                teks_ai_untuk_pdf += (
                                    f"\n\n---\n\n"
                                    f"### Catatan Konsultasi Tambahan ({qa_tanya})\n\n"
                                    f"{qa_jawab}"
                                )
                        elif res_pdf_ai.get("error"):
                            st.warning(f"⚠️ Analisis AI dilewati pada PDF: {res_pdf_ai['error']}")

                pdf_bytes = generate_laporan_utbk_pdf(
                    filtered_df=filtered_df,
                    sel_kategori=sel_kategori,
                    sel_siswa=sel_siswa,
                    sel_nis=sel_nis,
                    sel_to_fokus=sel_to_fokus,
                    utbk_labels=UTBK_LABELS,
                    target_skor=target_skor,
                    sertakan_perbandingan=sertakan_cmp_pdf,
                    eval_to_utama=eval_to_utama,
                    eval_to_pembanding=eval_to_pembanding,
                    sisa_to_target=sisa_to_target,
                    hasil_analisis_ai=teks_ai_untuk_pdf if sertakan_ai_pdf else "",
                )
                nama_file_safe = re.sub(r"[^a-zA-Z0-9_-]+", "_", sel_siswa)
                st.session_state["ready_pdf_bytes"] = pdf_bytes
                st.session_state["ready_pdf_name"] = (
                    f"Laporan_Evaluasi_UTBK_{nama_file_safe}_{date.today().strftime('%Y%m%d')}.pdf"
                )
                st.success("✅ Dokumen PDF berhasil dirakit! Klik tombol unduh di bawah ini.")

        if st.session_state.get("ready_pdf_bytes"):
            st.download_button(
                label=f"⬇️ Unduh {st.session_state.get('ready_pdf_name', 'Laporan_UTBK.pdf')}",
                data=st.session_state["ready_pdf_bytes"],
                file_name=st.session_state.get("ready_pdf_name", "Laporan_UTBK.pdf"),
                mime="application/pdf",
                use_container_width=True,
            )


def render_tambah_data_page() -> None:
    if not (st.session_state.logged_in and st.session_state.role == "admin"):
        st.error("⛔ Akses ditolak. Halaman ini khusus Admin.")
        st.stop()

    st.markdown(
        """
        <div class="dashboard-header">
            <h1 class="dashboard-title">➕ Tambah & Sinkronisasi Data Try Out</h1>
            <p class="dashboard-subtitle">Input nilai manual satuan, unggah Excel/CSV (multi-sheet per siswa atau tabel datar), atau hubungkan Google Sheets otomatis.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_man, tab_imp, tab_gsheet = st.tabs(
        [
            "📝 Input Manual Satuan",
            "📂 Import Excel / CSV",
            "🔗 Sinkronisasi Otomatis Google Sheets / Drive",
        ]
    )

    with tab_man:
        with st.container(border=True):
            with st.form("form_input_manual_to"):
                m_c1, m_c2, m_c3 = st.columns(3)
                with m_c1:
                    in_nis = st.text_input("NIS / ID Siswa *", placeholder="Contoh: SISWA-01")
                    in_nama_to = st.text_input("Seri TO *", placeholder="Contoh: TO 1")
                with m_c2:
                    in_nama = st.text_input("Nama Lengkap Siswa *", placeholder="Contoh: Fawwaz I. Azzaka")
                    in_tanggal = st.date_input("Tanggal Pelaksanaan", value=date.today())
                with m_c3:
                    in_kategori = st.selectbox("Kategori Peserta", ["Internal", "Eksternal"])

                st.markdown("**Skor 7 Sub-tes UTBK (Rata-rata UTBK dihitung otomatis)**")
                s_c1, s_c2, s_c3, s_c4 = st.columns(4)
                with s_c1:
                    v_pu = st.number_input("Penalaran Umum (PU)", 0.0, 1000.0, 0.0, step=1.0)
                    v_lit_indo = st.number_input("Literasi B. Indonesia", 0.0, 1000.0, 0.0, step=1.0)
                with s_c2:
                    v_pk = st.number_input("Pengetahuan Kuantitatif (PK)", 0.0, 1000.0, 0.0, step=1.0)
                    v_lit_ing = st.number_input("Literasi B. Inggris", 0.0, 1000.0, 0.0, step=1.0)
                with s_c3:
                    v_ppu = st.number_input("Pengetahuan & Pemahaman Umum", 0.0, 1000.0, 0.0, step=1.0)
                    v_pm = st.number_input("Penalaran Matematika (PM)", 0.0, 1000.0, 0.0, step=1.0)
                with s_c4:
                    v_pbm = st.number_input("Pemahaman Bacaan & Menulis", 0.0, 1000.0, 0.0, step=1.0)
                    mode_dup_man = st.selectbox(
                        "Jika Data Sudah Ada",
                        [
                            "Perbarui jika NIS / Nama + Seri TO sudah ada (Upsert)",
                            "Lewati jika data double sudah ada (Skip Double)",
                        ],
                    )

                submit_man = st.form_submit_button(
                    "💾 Simpan Nilai Try Out", type="primary", use_container_width=True
                )

            if submit_man:
                if not in_nis.strip() or not in_nama.strip() or not in_nama_to.strip():
                    st.error("❌ NIS, Nama Siswa, dan Seri TO wajib diisi.")
                else:
                    tot_auto = round(
                        (v_pu + v_pk + v_ppu + v_pbm + v_lit_indo + v_lit_ing + v_pm) / 7.0, 2
                    )
                    df_one = pd.DataFrame(
                        [
                            {
                                "nis": in_nis.strip(),
                                "nama": in_nama.strip(),
                                "kategori": in_kategori,
                                "nama_to": in_nama_to.strip(),
                                "tanggal": in_tanggal.strftime("%Y-%m-%d"),
                                "utbk_pu": v_pu,
                                "utbk_pk": v_pk,
                                "utbk_ppu": v_ppu,
                                "utbk_pbm": v_pbm,
                                "utbk_lit_indo": v_lit_indo,
                                "utbk_lit_ing": v_lit_ing,
                                "utbk_pm": v_pm,
                                "total_utbk": tot_auto,
                            }
                        ]
                    )
                    ins, upd, _ = simpan_batch_nilai_to(df_one, mode_dup_man)
                    if ins > 0:
                        st.success(
                            f"✅ Data baru untuk **{in_nama.strip()}** ({in_nama_to.strip()}) berhasil disimpan dengan Rata-rata UTBK **{tot_auto:.2f}**!"
                        )
                    elif upd > 0:
                        st.success(
                            f"🔄 Data **{in_nama.strip()}** ({in_nama_to.strip()}) diperbarui menjadi Rata-rata UTBK **{tot_auto:.2f}**!"
                        )
                    else:
                        st.info("ℹ️ Data dilewati karena sudah ada di database (atau nilainya sama persis).")

    with tab_imp:
        with st.container(border=True):
            st.markdown("#### 📥 Unggah File Excel (`.xlsx`) atau CSV (`.csv`)")
            st.caption(
                "Mendukung otomatis dua format sekaligus: **(1) Multi-Sheet per Siswa** (nama tab = nama siswa, kolom A = Subtes, kolom B dst. = TO 1, TO 2, ...) "
                "maupun **(2) Tabel Datar Standar**."
            )
            st.download_button(
                label="📄 Unduh Template Excel Standar (.xlsx)",
                data=generate_template_excel_bytes(),
                file_name="Template_Import_Nilai_UTBK.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

            uploaded_file = st.file_uploader(
                "Pilih file Excel atau CSV", type=["xlsx", "xls", "csv"], key="uploader_import_to"
            )
            if uploaded_file is not None:
                df_existing = load_all_nilai()
                df_parsed, err_p, fmt_p, catatan_dbl = parse_bytes_spreadsheet(
                    raw_bytes=uploaded_file.getvalue(),
                    filename=uploaded_file.name,
                    existing_df=df_existing,
                    pertahankan_id=False,
                )
                if err_p or df_parsed is None:
                    st.error(f"❌ {err_p}")
                else:
                    st.success(
                        f"✅ Format terdeteksi: **{fmt_p}** — Ditemukan **{len(df_parsed)}** baris data valid."
                    )
                    if catatan_dbl:
                        with st.expander(
                            f"⚠️ Catatan Otomatisasi Data Double dalam File ({len(catatan_dbl)})",
                            expanded=True,
                        ):
                            for c_msg in catatan_dbl:
                                st.write(f"- {c_msg}")

                    render_tabel_tanpa_garis(df_parsed, height=300, accent_cols=["total_utbk"])

                    mode_imp = st.radio(
                        "Penanganan Jika Data Sudah Ada di Database:",
                        [
                            "Perbarui jika NIS / Nama + Seri TO sudah ada (Upsert)",
                            "Lewati jika data double sudah ada (Skip Double)",
                        ],
                        key="mode_imp_radio",
                    )
                    if st.button(
                        "🚀 Simpan Semua Data Import ke Database", type="primary", use_container_width=True
                    ):
                        ins, upd, skp = simpan_batch_nilai_to(df_parsed, mode_imp)
                        st.success(
                            f"✅ Proses selesai! Ditambahkan: **{ins}** baru | Diperbarui: **{upd}** | Dilewati: **{skp}**."
                        )

    with tab_gsheet:
        with st.container(border=True):
            st.markdown("#### 🔗 Tautan Google Sheets / Google Drive Live Sync")
            st.caption(
                "Pastikan akses berbagi Google Sheets diatur ke **Siapa saja yang memiliki link dapat melihat (Viewer)**. "
                "Mendukung format Multi-Sheet per Siswa maupun Tabel Datar."
            )

            cur_url = get_setting("gsheet_sync_url", "")
            cur_en = get_setting("gsheet_sync_enabled", "0") == "1"
            cur_cd = int(get_setting("gsheet_sync_cooldown", "20") or "20")
            last_st = get_setting("gsheet_last_status", "Belum pernah disinkronkan.")
            last_tm = get_setting("gsheet_last_sync_time", "-")

            in_url = st.text_input(
                "URL Google Sheets / Google Drive",
                value=cur_url,
                placeholder="https://docs.google.com/spreadsheets/d/...",
            )
            gs_c1, gs_c2 = st.columns([1.4, 1.0])
            with gs_c1:
                in_en = st.checkbox(
                    "Aktifkan Auto-Sync Otomatis Saat Dashboard Dibuka / Di-reload", value=cur_en
                )
            with gs_c2:
                in_cd = st.number_input(
                    "Interval Cek Minimum (detik)", min_value=5, max_value=3600, value=cur_cd, step=5
                )

            st.info(f"📡 **Status Terakhir:** {last_st} | **Waktu:** {last_tm}")

            b_gs1, b_gs2 = st.columns(2)
            with b_gs1:
                if st.button(
                    "💾 Simpan Pengaturan & Sinkronkan Sekarang", type="primary", use_container_width=True
                ):
                    set_setting("gsheet_sync_url", in_url.strip())
                    set_setting("gsheet_sync_enabled", "1" if in_en else "0")
                    set_setting("gsheet_sync_cooldown", str(int(in_cd)))
                    st.session_state["last_sync_check_ts"] = 0.0
                    if in_url.strip():
                        with st.spinner("Mengunduh dan menyinkronkan data dari Google Sheets..."):
                            res_sync = jalankan_sinkronisasi_link(force=True)
                        if res_sync.get("ok"):
                            st.success(f"✅ {res_sync.get('msg')}")
                        else:
                            st.error(f"❌ {res_sync.get('msg')}")
                    else:
                        st.warning("⚠️ URL dikosongkan. Pengaturan auto-sync dinonaktifkan.")
            with b_gs2:
                if st.button("🔌 Putuskan Tautan Google Sheets", use_container_width=True):
                    set_setting("gsheet_sync_url", "")
                    set_setting("gsheet_sync_enabled", "0")
                    set_setting("gsheet_last_hash", "")
                    set_setting("gsheet_last_status", "Tautan diputuskan oleh Admin.")
                    st.success("✅ Tautan Google Sheets berhasil diputuskan.")
                    st.rerun()


def render_edit_hapus_page() -> None:
    if not (st.session_state.logged_in and st.session_state.role == "admin"):
        st.error("⛔ Akses ditolak. Halaman ini khusus Admin.")
        st.stop()

    st.markdown(
        """
        <div class="dashboard-header">
            <h1 class="dashboard-title">✏️ Kelola, Edit, Deteksi Double & Hapus Data TO</h1>
            <p class="dashboard-subtitle">Perbarui nilai per record, bersihkan data duplikat otomatis, sinkronisasi massal via spreadsheet, atau ekspor database.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    df_manage = load_all_nilai()
    tab_ed, tab_dbl, tab_bulk = st.tabs(
        [
            "✏️ Edit / Hapus Record Satuan",
            "🧹 Deteksi & Bersihkan Data Double",
            "🔄 Bulk Update Spreadsheet & Export DB",
        ]
    )

    with tab_ed:
        if df_manage.empty:
            st.info("📭 Belum ada data nilai TO di database.")
        else:
            with st.container(border=True):
                df_manage["label_opsi"] = df_manage.apply(
                    lambda r: f"[ID #{r['id']}] {r['nama']} ({r['nis']}) — {r['nama_to']} | Rata2: {r['total_utbk']:.2f}",
                    axis=1,
                )
                pilihan_label = st.selectbox(
                    "Pilih Record yang Akan Diedit / Dihapus:", df_manage["label_opsi"].tolist()
                )
                rec_sel = df_manage[df_manage["label_opsi"] == pilihan_label].iloc[0]

                with st.form("form_edit_satuan"):
                    ec1, ec2, ec3 = st.columns(3)
                    with ec1:
                        ed_nis = st.text_input("NIS", value=str(rec_sel["nis"]))
                        ed_nama_to = st.text_input("Seri TO", value=str(rec_sel["nama_to"]))
                    with ec2:
                        ed_nama = st.text_input("Nama Siswa", value=str(rec_sel["nama"]))
                        try:
                            default_tgl = datetime.strptime(str(rec_sel["tanggal"]), "%Y-%m-%d").date()
                        except ValueError:
                            default_tgl = date.today()
                        ed_tgl = st.date_input("Tanggal", value=default_tgl)
                    with ec3:
                        ed_kat = st.selectbox(
                            "Kategori",
                            ["Internal", "Eksternal"],
                            index=0 if str(rec_sel["kategori"]) == "Internal" else 1,
                        )

                    sc1, sc2, sc3, sc4 = st.columns(4)
                    with sc1:
                        ed_pu = st.number_input("PU", 0.0, 1000.0, float(rec_sel["utbk_pu"]), step=1.0)
                        ed_lindo = st.number_input(
                            "Lit. Indo", 0.0, 1000.0, float(rec_sel["utbk_lit_indo"]), step=1.0
                        )
                    with sc2:
                        ed_pk = st.number_input("PK", 0.0, 1000.0, float(rec_sel["utbk_pk"]), step=1.0)
                        ed_ling = st.number_input(
                            "Lit. Ing", 0.0, 1000.0, float(rec_sel["utbk_lit_ing"]), step=1.0
                        )
                    with sc3:
                        ed_ppu = st.number_input("PPU", 0.0, 1000.0, float(rec_sel["utbk_ppu"]), step=1.0)
                        ed_pm = st.number_input("PM", 0.0, 1000.0, float(rec_sel["utbk_pm"]), step=1.0)
                    with sc4:
                        ed_pbm = st.number_input("PBM", 0.0, 1000.0, float(rec_sel["utbk_pbm"]), step=1.0)
                        st.metric(
                            "Rata-rata Baru (Otomatis)",
                            f"{(ed_pu + ed_pk + ed_ppu + ed_pbm + ed_lindo + ed_ling + ed_pm) / 7.0:.2f}",
                        )

                    btn_save_ed = st.form_submit_button(
                        "💾 Simpan Perubahan Record", type="primary", use_container_width=True
                    )

                if btn_save_ed:
                    new_tot = round(
                        (ed_pu + ed_pk + ed_ppu + ed_pbm + ed_lindo + ed_ling + ed_pm) / 7.0, 2
                    )
                    with get_connection() as conn:
                        conn.execute(
                            """
                            UPDATE nilai_to SET
                                nis=?, nama=?, kategori=?, nama_to=?, tanggal=?,
                                utbk_pu=?, utbk_pk=?, utbk_ppu=?, utbk_pbm=?,
                                utbk_lit_indo=?, utbk_lit_ing=?, utbk_pm=?, total_utbk=?
                            WHERE id=?
                            """,
                            (
                                ed_nis.strip(),
                                ed_nama.strip(),
                                ed_kat,
                                ed_nama_to.strip(),
                                ed_tgl.strftime("%Y-%m-%d"),
                                ed_pu,
                                ed_pk,
                                ed_ppu,
                                ed_pbm,
                                ed_lindo,
                                ed_ling,
                                ed_pm,
                                new_tot,
                                int(rec_sel["id"]),
                            ),
                        )
                        conn.commit()
                    invalidate_data_cache()
                    st.success(f"✅ Record ID #{rec_sel['id']} berhasil diperbarui!")
                    st.rerun()

                st.divider()
                if st.button(
                    f"🗑️ Hapus Permanen Record ID #{rec_sel['id']} ({rec_sel['nama']} - {rec_sel['nama_to']})",
                    use_container_width=True,
                ):
                    with get_connection() as conn:
                        conn.execute("DELETE FROM nilai_to WHERE id=?", (int(rec_sel["id"]),))
                        conn.commit()
                    invalidate_data_cache()
                    st.success("✅ Record berhasil dihapus.")
                    st.rerun()

    with tab_dbl:
        with st.container(border=True):
            st.markdown("#### 🧹 Pemindai Record Duplikat (NIS / Nama Siswa + Seri TO Sama)")
            df_dup_rep, ids_del = deteksi_data_double_db(df_manage)
            if df_dup_rep.empty:
                st.success("✅ Tidak ditemukan data duplikat di dalam database. Semua record unik!")
            else:
                st.warning(f"⚠️ Ditemukan **{len(ids_del)}** record duplikat yang dapat dibersihkan.")
                render_tabel_tanpa_garis(df_dup_rep, height=340, accent_cols=["Rata2 UTBK"])
                if st.button(
                    f"🧹 Hapus {len(ids_del)} Record Double Secara Otomatis",
                    type="primary",
                    use_container_width=True,
                ):
                    with get_connection() as conn:
                        ph = ",".join(["?"] * len(ids_del))
                        conn.execute(f"DELETE FROM nilai_to WHERE id IN ({ph})", ids_del)
                        conn.commit()
                    invalidate_data_cache()
                    st.success(f"✅ {len(ids_del)} record duplikat berhasil dibersihkan!")
                    st.rerun()

    with tab_bulk:
        with st.container(border=True):
            st.markdown("#### 📤 Ekspor Seluruh Database ke Excel")
            if not df_manage.empty:
                buf_exp = io.BytesIO()
                df_exp_clean = df_manage.drop(columns=["label_opsi"], errors="ignore")
                with pd.ExcelWriter(buf_exp, engine="openpyxl") as writer:
                    df_exp_clean.to_excel(writer, index=False, sheet_name="Database_Nilai_TO")
                buf_exp.seek(0)
                st.download_button(
                    label="⬇️ Unduh Backup Lengkap Database (.xlsx)",
                    data=buf_exp.getvalue(),
                    file_name=f"Backup_Database_UTBK_{date.today().strftime('%Y%m%d')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )

            st.divider()
            st.markdown("#### 🔄 Pratinjau Perubahan (Diff) & Sinkronisasi Massal dari File")
            up_bulk = st.file_uploader(
                "Unggah file spreadsheet untuk membandingkan & memperbarui database",
                type=["xlsx", "xls", "csv"],
                key="up_bulk_diff",
            )
            if up_bulk is not None:
                df_clean_ref = df_manage.drop(columns=["label_opsi"], errors="ignore")
                df_b_parsed, err_b, fmt_b, _ = parse_bytes_spreadsheet(
                    raw_bytes=up_bulk.getvalue(),
                    filename=up_bulk.name,
                    existing_df=df_clean_ref,
                    pertahankan_id=True,
                )
                if err_b or df_b_parsed is None:
                    st.error(f"❌ {err_b}")
                else:
                    df_prev, upd_list, ins_list = analisis_perubahan_spreadsheet(
                        df_siap=df_b_parsed,
                        df_db=df_clean_ref,
                        auto_recalc_utbk=True,
                    )
                    st.info(
                        f"📊 Ringkasan Diff ({fmt_b}): **{len(upd_list)}** diperbarui | **{len(ins_list)}** data baru."
                    )
                    render_tabel_tanpa_garis(df_prev, height=300, accent_cols=["Rata2 UTBK"])

                    if (len(upd_list) + len(ins_list)) > 0:
                        if st.button(
                            "✅ Terapkan Semua Pembaruan & Data Baru",
                            type="primary",
                            use_container_width=True,
                        ):
                            with get_connection() as conn:
                                cur = conn.cursor()
                                if upd_list:
                                    cur.executemany(
                                        """
                                        UPDATE nilai_to SET
                                            nis=?, nama=?, kategori=?, nama_to=?, tanggal=?,
                                            utbk_pu=?, utbk_pk=?, utbk_ppu=?, utbk_pbm=?,
                                            utbk_lit_indo=?, utbk_lit_ing=?, utbk_pm=?, total_utbk=?
                                        WHERE id=?
                                        """,
                                        upd_list,
                                    )
                                if ins_list:
                                    cur.executemany(
                                        """
                                        INSERT INTO nilai_to (
                                            nis, nama, kategori, nama_to, tanggal,
                                            utbk_pu, utbk_pk, utbk_ppu, utbk_pbm,
                                            utbk_lit_indo, utbk_lit_ing, utbk_pm, total_utbk
                                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                        """,
                                        ins_list,
                                    )
                                conn.commit()
                            invalidate_data_cache()
                            st.success(
                                f"✅ Berhasil menerapkan {len(upd_list)} pembaruan dan {len(ins_list)} data baru!"
                            )
                            st.rerun()

            st.divider()
            with st.expander("⚠️ Zona Berbahaya: Kosongkan Seluruh Data Nilai TO"):
                konf_reset = st.text_input(
                    "Ketik HAPUS SEMUA untuk mengonfirmasi penghapusan seluruh data nilai TO:"
                )
                if st.button("🗑️ Kosongkan Tabel Nilai TO", use_container_width=True):
                    if konf_reset.strip() == "HAPUS SEMUA":
                        with get_connection() as conn:
                            conn.execute("DELETE FROM nilai_to")
                            conn.commit()
                        set_setting("gsheet_last_hash", "")
                        invalidate_data_cache()
                        st.success("✅ Seluruh data nilai TO berhasil dikosongkan.")
                        st.rerun()
                    else:
                        st.error("❌ Konfirmasi tidak sesuai. Ketik persis: HAPUS SEMUA")


def render_kelola_user_page() -> None:
    if not (st.session_state.logged_in and st.session_state.role == "admin"):
        st.error("⛔ Akses ditolak. Halaman ini khusus Admin.")
        st.stop()

    st.markdown(
        """
        <div class="dashboard-header">
            <h1 class="dashboard-title">👥 Kelola Akun Pengguna, 3 Slot Gemini API & Memori Cache</h1>
            <p class="dashboard-subtitle">Atur hak akses Admin/Pelihat, konfigurasi hingga 3 API Key Gemini paralel, serta kelola memori cache jawaban AI.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_u1, col_u2 = st.columns([1.15, 1.05])

    with col_u1:
        with st.container(border=True):
            st.markdown("#### 🔐 Daftar Akun Terdaftar")
            with get_connection() as conn:
                df_users = pd.read_sql_query(
                    "SELECT email AS 'Email / ID', role AS 'Hak Akses' FROM users ORDER BY role ASC, email ASC",
                    conn,
                )
            render_tabel_tanpa_garis(df_users, accent_cols=["Hak Akses"])

            st.divider()
            st.markdown("#### ➕ Tambah / Ubah Akun")
            with st.form("form_tambah_user"):
                u_email = st.text_input("Email / ID Pengguna", placeholder="nama@domain.com")
                u_pass = st.text_input("Password Baru", type="password")
                u_role = st.selectbox("Hak Akses", ["admin", "pelihat"])
                btn_save_u = st.form_submit_button("💾 Simpan Akun", type="primary", use_container_width=True)

            if btn_save_u:
                if not u_email.strip() or not u_pass:
                    st.error("❌ Email/ID dan password wajib diisi.")
                else:
                    em_clean = u_email.strip().lower()
                    with get_connection() as conn:
                        conn.execute(
                            "INSERT INTO users (email, password, role) VALUES (?, ?, ?) "
                            "ON CONFLICT(email) DO UPDATE SET password=excluded.password, role=excluded.role",
                            (em_clean, hash_password(u_pass), u_role),
                        )
                        conn.commit()
                    st.success(f"✅ Akun **{em_clean}** (`{u_role}`) berhasil disimpan!")
                    st.rerun()

            if len(df_users) > 1:
                st.divider()
                opsi_hapus_u = [
                    e
                    for e in df_users["Email / ID"].tolist()
                    if e.lower() != st.session_state.email.lower()
                ]
                if opsi_hapus_u:
                    del_u = st.selectbox("Hapus Akun Pengguna:", opsi_hapus_u)
                    if st.button("🗑️ Hapus Akun Terpilih", use_container_width=True):
                        with get_connection() as conn:
                            conn.execute("DELETE FROM users WHERE LOWER(email)=?", (del_u.lower(),))
                            conn.execute("DELETE FROM user_sessions WHERE LOWER(email)=?", (del_u.lower(),))
                            conn.commit()
                        st.success(f"✅ Akun **{del_u}** berhasil dihapus.")
                        st.rerun()

    with col_u2:
        with st.container(border=True):
            st.markdown("#### 🚀 Konfigurasi 3 Slot Gemini API Key (Parallel Racing)")
            st.caption(
                "Isi hingga **3 API Key Gemini berbeda** (misalnya dari 3 proyek Google AI Studio) untuk menjalankan balapan 3 API sekaligus. "
                "Jika hanya 1 API Key yang diisi, sistem tetap memparalelkan 3 model tercepat sekaligus."
            )
            existing_k1 = get_setting("gemini_api_key", "")
            existing_k2 = get_setting("gemini_api_key_2", "")
            existing_k3 = get_setting("gemini_api_key_3", "")

            aktif_keys = get_all_gemini_api_keys()
            st.info(f"📡 Jumlah jalur API Key aktif terdeteksi: **{len(aktif_keys)} / 3 slot**")

            new_k1 = st.text_input(
                "Gemini API Key #1 (Utama)",
                value=existing_k1,
                type="password",
                placeholder="AIzaSy...",
            )
            new_k2 = st.text_input(
                "Gemini API Key #2 (Paralel - Opsional)",
                value=existing_k2,
                type="password",
                placeholder="AIzaSy...",
            )
            new_k3 = st.text_input(
                "Gemini API Key #3 (Paralel - Opsional)",
                value=existing_k3,
                type="password",
                placeholder="AIzaSy...",
            )
            if st.button("💾 Simpan Semua API Key Gemini", type="primary", use_container_width=True):
                set_setting("gemini_api_key", new_k1.strip())
                set_setting("gemini_api_key_2", new_k2.strip())
                set_setting("gemini_api_key_3", new_k3.strip())
                _fetch_daftar_model_cached.clear()
                st.success("✅ Konfigurasi 3 slot Gemini API Key berhasil diperbarui!")
                st.rerun()

            st.divider()
            st.markdown("#### 🧠 Manajemen Memori Cache Data & AI")
            riwayat_cnt = len(ambil_riwayat_memori_ai(limit=200))
            st.caption(f"Tersimpan **{riwayat_cnt}** entri jawaban analisis di memori database lokal.")
            if st.button("🧹 Bersihkan Seluruh Memori Cache Jawaban AI", use_container_width=True):
                hapus_semua_memori_ai()
                for k_del in [
                    "ai_parallel_result",
                    "ai_selected_idx",
                    "hasil_analisis_ai",
                    "hasil_qa_kustom_ai",
                    "pertanyaan_qa_kustom_ai",
                    "ai_used_model",
                    "ai_is_formal",
                ]:
                    st.session_state.pop(k_del, None)
                st.success("✅ Seluruh memori cache jawaban AI berhasil dibersihkan!")
                st.rerun()


# ==============================================================================
# 10. ENTRY POINT UTAMA APLIKASI
# ==============================================================================
def main() -> None:
    inject_custom_css()
    init_db()
    jalankan_sinkronisasi_link(force=False)
    init_session_state()

    menu = render_sidebar()

    if menu == "📊 Dashboard & Grafik Nilai":
        render_dashboard_page()
    elif menu == "➕ Tambah Data TO (Admin)":
        render_tambah_data_page()
    elif menu == "✏️ Edit / Hapus Data TO (Admin)":
        render_edit_hapus_page()
    elif menu == "👥 Kelola Akun User (Admin)":
        render_kelola_user_page()


if __name__ == "__main__":
    main()
