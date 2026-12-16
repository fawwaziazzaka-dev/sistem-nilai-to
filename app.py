# ==============================================================================
# 1. IMPORT & KONFIGURASI UTAMA APLIKASI (8 SUB-TES: LBI 1 & LBI 2 TERPISAH)
# ==============================================================================
import hashlib
import html
import io
import json
import math
import os
import re
import sqlite3
import time
import uuid
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, as_completed, wait
from datetime import date, datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st
from fpdf import FPDF
from google import genai
from google.genai import types

st.set_page_config(
    page_title="Dashboard Analisis & Evaluasi Nilai UTBK",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = "utbk_evaluasi.db"
MAX_PARALLEL_APIS = 3

UTBK_LABELS: dict[str, str] = {
    "utbk_pu": "Penalaran Umum (PU)",
    "utbk_pk": "Pengetahuan Kuantitatif (PK)",
    "utbk_ppu": "Pengetahuan & Pemahaman Umum (PPU)",
    "utbk_pbm": "Pemahaman Bacaan & Menulis (PBM)",
    "utbk_lit_indo_1": "Literasi Bahasa Indonesia 1 (LBI 1)",
    "utbk_lit_indo_2": "Literasi Bahasa Indonesia 2 (LBI 2)",
    "utbk_lit_ing": "Literasi Bahasa Inggris (LBE)",
    "utbk_pm": "Penalaran Matematika (PM)",
}
SUB_UTBK_COLS: list[str] = list(UTBK_LABELS.keys())

URUTAN_KATEGORI: list[str] = [
    "< 450",
    "450 - 499",
    "500 - 549",
    "550 - 599",
    "600 - 649",
    "650 - 699",
    "700 - 749",
    "≥ 750",
]

WARNA_KATEGORI: dict[str, str] = {
    "< 450": "#EF4444",
    "450 - 499": "#F97316",
    "500 - 549": "#F59E0B",
    "550 - 599": "#EAB308",
    "600 - 649": "#06B6D4",
    "650 - 699": "#0284C7",
    "700 - 749": "#2563EB",
    "≥ 750": "#059669",
}

ZONA_SKOR_GRAFIK: list[tuple[str, float, float, str]] = [
    ("< 450", 0, 450, "#EF4444"),
    ("450 - 499", 450, 500, "#F97316"),
    ("500 - 549", 500, 550, "#F59E0B"),
    ("550 - 599", 550, 600, "#EAB308"),
    ("600 - 649", 600, 650, "#06B6D4"),
    ("650 - 699", 650, 700, "#0284C7"),
    ("700 - 749", 700, 750, "#2563EB"),
    ("≥ 750", 750, 1000, "#059669"),
]

PALET_GARIS_HARMONIS: list[str] = [
    "#0284C7",
    "#059669",
    "#D97706",
    "#7C3AED",
    "#E11D48",
    "#0D9488",
    "#0891B2",
    "#4F46E5",
]

GEMINI_MODEL_OPTIONS: list[str] = [
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-2.5-pro",
    "gemma-3-27b-it",
]

MODEL_KUOTA_NOL: set[str] = {
    "gemini-2.0-pro-exp",
    "gemini-exp-1206",
    "learnlm-1.5-pro-experimental",
}


def kategorikan_skor(skor: float) -> str:
    val = float(skor) if pd.notna(skor) else 0.0
    if val < 450:
        return "< 450"
    if val < 500:
        return "450 - 499"
    if val < 550:
        return "500 - 549"
    if val < 600:
        return "550 - 599"
    if val < 650:
        return "600 - 649"
    if val < 700:
        return "650 - 699"
    if val < 750:
        return "700 - 749"
    return "≥ 750"


# ==============================================================================
# 2. TEMA & CUSTOM CSS ANTARMUKA
# ==============================================================================
def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #F4F8FD;
            color: #0F172A;
        }
        .dashboard-header {
            background: linear-gradient(135deg, #E0F2FE 0%, #F0F9FF 100%);
            border: 1px solid #BAE6FD;
            border-radius: 14px;
            padding: 18px 22px;
            margin-bottom: 16px;
        }
        .dashboard-title {
            font-size: 1.55rem;
            font-weight: 800;
            color: #0F172A;
            margin: 0 0 4px 0;
        }
        .dashboard-subtitle {
            font-size: 0.90rem;
            color: #475569;
            margin: 0;
        }
        .sync-pill-active {
            display: inline-block;
            background: #DCFCE7;
            color: #166534;
            border: 1px solid #86EFAC;
            border-radius: 999px;
            padding: 3px 11px;
            font-size: 0.76rem;
            font-weight: 600;
        }
        .empty-state-box {
            background: #FFFFFF;
            border: 1px dashed #93C5FD;
            border-radius: 14px;
            padding: 28px 24px;
            text-align: center;
            margin-top: 12px;
        }
        .empty-state-title {
            font-size: 1.15rem;
            font-weight: 700;
            color: #0F172A;
            margin-bottom: 6px;
        }
        .empty-state-desc {
            font-size: 0.90rem;
            color: #475569;
            line-height: 1.55;
        }
        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #DBEAFE;
            border-radius: 12px;
            padding: 14px 16px;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
            margin-bottom: 8px;
        }
        .kpi-label {
            font-size: 0.74rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #64748B;
            margin-bottom: 4px;
        }
        .kpi-value {
            font-size: 1.55rem;
            font-weight: 800;
            color: #0F172A;
            line-height: 1.2;
        }
        .kpi-sub {
            font-size: 0.78rem;
            font-weight: 600;
            color: #475569;
            margin-top: 4px;
        }
        .target-progress-wrap {
            background: #FFFFFF;
            border: 1px solid #DBEAFE;
            border-radius: 12px;
            padding: 11px 16px;
            margin: 4px 0 14px 0;
        }
        .target-progress-track {
            width: 100%;
            height: 9px;
            background: #E2E8F0;
            border-radius: 999px;
            overflow: hidden;
            margin-top: 7px;
        }
        .target-progress-fill {
            height: 100%;
            border-radius: 999px;
            transition: width 0.35s ease;
        }
        .subtest-badge {
            display: inline-block;
            background: #E0F2FE;
            color: #0369A1;
            font-size: 0.72rem;
            font-weight: 700;
            padding: 2px 9px;
            border-radius: 999px;
            margin-bottom: 4px;
        }
        .zone-legend-bar {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 6px;
            background: #FFFFFF;
            border: 1px solid #DBEAFE;
            border-radius: 10px;
            padding: 8px 12px;
            margin-bottom: 10px;
        }
        .zone-chip {
            display: inline-flex;
            align-items: center;
            gap: 5px;
            background: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-radius: 999px;
            padding: 2px 9px;
            font-size: 0.74rem;
            font-weight: 600;
            color: #334155;
        }
        .zone-dot {
            width: 9px;
            height: 9px;
            border-radius: 50%;
            display: inline-block;
        }
        .clean-table-scroll {
            width: 100%;
            overflow-x: auto;
            overflow-y: auto;
            border-radius: 10px;
            background: #FFFFFF;
        }
        table.clean-borderless {
            width: 100%;
            border-collapse: collapse;
            font-size: 0.83rem;
        }
        table.clean-borderless thead th {
            position: sticky;
            top: 0;
            background: #E8F2FE;
            color: #0369A1;
            font-weight: 700;
            text-align: left;
            padding: 8px 10px;
            border: none;
            z-index: 1;
        }
        table.clean-borderless thead th.align-right,
        table.clean-borderless tbody td.align-right {
            text-align: right;
        }
        table.clean-borderless tbody tr:nth-child(even) {
            background: #F6FAFF;
        }
        table.clean-borderless tbody tr:hover {
            background: #EAF4FF;
        }
        table.clean-borderless tbody td {
            padding: 7px 10px;
            border: none;
            color: #1E293B;
        }
        table.clean-borderless tbody td.cell-accent {
            font-weight: 700;
            color: #0284C7;
        }
        table.clean-borderless tbody td.cell-muted {
            color: #64748B;
        }
        .ai-memory-badge {
            display: inline-block;
            background: #EDE9FE;
            color: #5B21B6;
            border: 1px solid #C4B5FD;
            border-radius: 999px;
            padding: 4px 12px;
            font-size: 0.78rem;
            font-weight: 700;
            margin-bottom: 10px;
        }
        .ai-speed-badge {
            display: inline-block;
            background: #DCFCE7;
            color: #166534;
            border: 1px solid #86EFAC;
            border-radius: 999px;
            padding: 4px 12px;
            font-size: 0.78rem;
            font-weight: 700;
            margin-bottom: 10px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# 3. DATABASE SQLITE, MIGRASI OTOMATIS 8 SUB-TES & PENGATURAN 3 SLOT GEMINI API
# ==============================================================================
def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=30, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                email TEXT PRIMARY KEY,
                password TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'pelihat'
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS user_sessions (
                token TEXT PRIMARY KEY,
                email TEXT NOT NULL,
                role TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS nilai_to (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nis TEXT,
                nama TEXT,
                kategori TEXT,
                nama_to TEXT,
                tanggal TEXT,
                utbk_pu REAL,
                utbk_pk REAL,
                utbk_ppu REAL,
                utbk_pbm REAL,
                utbk_lit_indo_1 REAL,
                utbk_lit_indo_2 REAL,
                utbk_lit_ing REAL,
                utbk_pm REAL,
                total_utbk REAL
            )
            """
        )

        # Migrasi otomatis jika tabel nilai_to versi lama masih menggunakan kolom utbk_lit_indo
        cols_info = conn.execute("PRAGMA table_info(nilai_to)").fetchall()
        existing_cols = {str(r[1]) for r in cols_info}
        if "utbk_lit_indo_1" not in existing_cols:
            conn.execute("ALTER TABLE nilai_to ADD COLUMN utbk_lit_indo_1 REAL DEFAULT 0.0")
        if "utbk_lit_indo_2" not in existing_cols:
            conn.execute("ALTER TABLE nilai_to ADD COLUMN utbk_lit_indo_2 REAL DEFAULT 0.0")
        if "utbk_lit_indo" in existing_cols:
            conn.execute(
                """
                UPDATE nilai_to
                SET utbk_lit_indo_1 = COALESCE(utbk_lit_indo, 0.0)
                WHERE COALESCE(utbk_lit_indo_1, 0.0) = 0.0
                  AND COALESCE(utbk_lit_indo, 0.0) > 0.0
                """
            )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ai_memory_cache (
                cache_key TEXT PRIMARY KEY,
                data_fp TEXT,
                subjek TEXT,
                target_skor REAL,
                pertanyaan TEXT,
                is_formal INTEGER,
                responses_json TEXT,
                created_at TEXT
            )
            """
        )

        cur = conn.execute("SELECT COUNT(*) FROM users WHERE role='admin'")
        if cur.fetchone()[0] == 0:
            conn.execute(
                "INSERT OR IGNORE INTO users (email, password, role) VALUES (?, ?, ?)",
                ("fawwaz.i.azzaka", hash_password("admin123"), "admin"),
            )
        conn.commit()


def get_setting(key: str, default: str = "") -> str:
    with get_connection() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    if row and row[0] is not None:
        return str(row[0])
    return default


def set_setting(key: str, value: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, str(value)),
        )
        conn.commit()


def _baca_secret_atau_env(nama_kunci: str) -> str:
    val = os.environ.get(nama_kunci, "").strip()
    if val:
        return val
    try:
        if nama_kunci in st.secrets:
            return str(st.secrets[nama_kunci]).strip()
    except Exception:
        pass
    return ""


def get_gemini_api_key() -> str:
    keys = get_all_gemini_api_keys()
    return keys[0][1] if keys else ""


def get_all_gemini_api_keys() -> list[tuple[str, str]]:
    kandidat = [
        ("API Key #1", get_setting("gemini_api_key", "").strip() or _baca_secret_atau_env("GEMINI_API_KEY")),
        ("API Key #2", get_setting("gemini_api_key_2", "").strip() or _baca_secret_atau_env("GEMINI_API_KEY_2")),
        ("API Key #3", get_setting("gemini_api_key_3", "").strip() or _baca_secret_atau_env("GEMINI_API_KEY_3")),
    ]
    hasil: list[tuple[str, str]] = []
    sudah_ada: set[str] = set()
    for lbl, val in kandidat:
        if val and val not in sudah_ada:
            sudah_ada.add(val)
            hasil.append((lbl, val))
    return hasil


def init_session_state() -> None:
    if "logged_in" not in st.session_state:
        st.session_state["logged_in"] = False
    if "email" not in st.session_state:
        st.session_state["email"] = ""
    if "role" not in st.session_state:
        st.session_state["role"] = "pelihat"

    if not st.session_state["logged_in"]:
        tok = st.query_params.get("auth_token", "")
        if tok:
            with get_connection() as conn:
                row = conn.execute(
                    "SELECT email, role FROM user_sessions WHERE token=?", (str(tok),)
                ).fetchone()
            if row:
                st.session_state["logged_in"] = True
                st.session_state["email"] = str(row[0])
                st.session_state["role"] = str(row[1])


def login_user(email: str, password: str) -> None:
    em = email.strip().lower()
    pw_hash = hash_password(password)
    with get_connection() as conn:
        row = conn.execute(
            "SELECT email, role FROM users WHERE LOWER(email)=? AND password=?",
            (em, pw_hash),
        ).fetchone()
        if not row:
            st.sidebar.error("❌ Email/ID atau password salah.")
            return

        tok = uuid.uuid4().hex
        conn.execute(
            "INSERT INTO user_sessions (token, email, role, created_at) VALUES (?, ?, ?, ?)",
            (tok, row[0], row[1], datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()

    st.session_state["logged_in"] = True
    st.session_state["email"] = str(row[0])
    st.session_state["role"] = str(row[1])
    st.query_params["auth_token"] = tok
    st.rerun()


def logout_user() -> None:
    tok = st.query_params.get("auth_token", "")
    if tok:
        with get_connection() as conn:
            conn.execute("DELETE FROM user_sessions WHERE token=?", (str(tok),))
            conn.commit()
    st.query_params.clear()
    st.session_state["logged_in"] = False
    st.session_state["email"] = ""
    st.session_state["role"] = "pelihat"
    st.rerun()


# ==============================================================================
# 4. MEMORI DATA CACHE (RAM + SQLITE) UNTUK DATA NILAI & JAWABAN GEMINI AI
# ==============================================================================
@st.cache_data(ttl=120, show_spinner=False)
def load_all_nilai() -> pd.DataFrame:
    with get_connection() as conn:
        df = pd.read_sql_query("SELECT * FROM nilai_to ORDER BY id ASC", conn)
    if df.empty:
        return pd.DataFrame(
            columns=[
                "id",
                "nis",
                "nama",
                "kategori",
                "nama_to",
                "tanggal",
                *SUB_UTBK_COLS,
                "total_utbk",
            ]
        )
    for col in [*SUB_UTBK_COLS, "total_utbk"]:
        if col not in df.columns:
            df[col] = 0.0
        else:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    df["nis"] = df["nis"].fillna("-").astype(str)
    df["nama"] = df["nama"].fillna("Tanpa Nama").astype(str)
    df["kategori"] = df["kategori"].fillna("Internal").astype(str)
    df["nama_to"] = df["nama_to"].fillna("TO 1").astype(str)
    df["tanggal"] = df["tanggal"].fillna("").astype(str)
    return df


def invalidate_data_cache() -> None:
    load_all_nilai.clear()
    st.session_state.pop("ai_ram_cache", None)


def buat_fingerprint_dataset(df: pd.DataFrame) -> str:
    if df.empty:
        return "empty"
    cols_fp = ["nis", "nama", "kategori", "nama_to", *SUB_UTBK_COLS, "total_utbk"]
    sub = df[cols_fp].copy().sort_values(by=["nis", "nama", "nama_to"]).reset_index(drop=True)
    records_str = sub.to_json(orient="records", force_ascii=False)
    return hashlib.sha256(records_str.encode("utf-8")).hexdigest()[:24]


def buat_cache_key_ai(
    data_fp: str,
    sel_siswa: str,
    sel_kategori: str,
    target_skor: float,
    pertanyaan: str,
    is_formal: bool,
) -> str:
    payload = json.dumps(
        {
            "fp": data_fp,
            "siswa": sel_siswa.strip().lower(),
            "kat": sel_kategori.strip().lower(),
            "target": round(float(target_skor), 2),
            "q": pertanyaan.strip().lower(),
            "formal": bool(is_formal),
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:32]


def ambil_cache_ai(cache_key: str) -> tuple[dict | None, str]:
    ram_cache: dict = st.session_state.setdefault("ai_ram_cache", {})
    if cache_key in ram_cache:
        return ram_cache[cache_key], "memory_ram"

    with get_connection() as conn:
        row = conn.execute(
            "SELECT responses_json, created_at FROM ai_memory_cache WHERE cache_key=?",
            (cache_key,),
        ).fetchone()
    if row and row[0]:
        try:
            responses = json.loads(row[0])
            if isinstance(responses, list) and responses:
                payload = {"responses": responses, "created_at": str(row[1] or "-")}
                ram_cache[cache_key] = payload
                return payload, "memory_db"
        except Exception:
            pass
    return None, ""


def simpan_cache_ai(
    cache_key: str,
    data_fp: str,
    subjek: str,
    target_skor: float,
    pertanyaan: str,
    is_formal: bool,
    responses: list[dict],
) -> None:
    now_str = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    ram_cache: dict = st.session_state.setdefault("ai_ram_cache", {})
    ram_cache[cache_key] = {"responses": responses, "created_at": now_str}

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO ai_memory_cache (
                cache_key, data_fp, subjek, target_skor, pertanyaan, is_formal, responses_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(cache_key) DO UPDATE SET
                data_fp=excluded.data_fp,
                subjek=excluded.subjek,
                target_skor=excluded.target_skor,
                pertanyaan=excluded.pertanyaan,
                is_formal=excluded.is_formal,
                responses_json=excluded.responses_json,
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
                now_str,
            ),
        )
        conn.commit()


def ambil_riwayat_memori_ai(limit: int = 20) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT cache_key, data_fp, subjek, target_skor, pertanyaan, is_formal, responses_json, created_at
            FROM ai_memory_cache
            ORDER BY rowid DESC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
    hasil: list[dict] = []
    for r in rows:
        try:
            resp_list = json.loads(r[6]) if r[6] else []
        except Exception:
            resp_list = []
        if resp_list:
            hasil.append(
                {
                    "cache_key": str(r[0]),
                    "data_fp": str(r[1] or ""),
                    "subjek": str(r[2] or "-"),
                    "target_skor": float(r[3] or 750.0),
                    "pertanyaan": str(r[4] or ""),
                    "is_formal": bool(r[5]),
                    "responses": resp_list,
                    "created_at": str(r[7] or "-"),
                }
            )
    return hasil


def hapus_semua_memori_ai() -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM ai_memory_cache")
        conn.commit()
    st.session_state.pop("ai_ram_cache", None)


# ==============================================================================
# 5. PARSER SPREADSHEET (8 SUB-TES: LBI 1 & LBI 2) + AUTO-SYNC GOOGLE SHEETS
# ==============================================================================
def urutkan_seri_to(df: pd.DataFrame) -> list[str]:
    if df.empty or "nama_to" not in df.columns:
        return []
    unik = [str(x).strip() for x in df["nama_to"].dropna().unique().tolist() if str(x).strip()]

    def _kunci_natural(s: str) -> tuple:
        parts = re.split(r"(\d+)", s.lower())
        return tuple(int(p) if p.isdigit() else p for p in parts)

    return sorted(unik, key=_kunci_natural)


def _petakan_kode_subtes(teks: str) -> str | None:
    low = re.sub(r"[^a-z0-9\s]", " ", str(teks).lower()).strip()
    low = re.sub(r"\s+", " ", low)
    if not low:
        return None
    if low in ("pu", "kpu", "utbk pu") or "penalaran umum" in low:
        return "utbk_pu"
    if (
        low in ("pk", "kpk", "utbk pk")
        or "pengetahuan kuantitatif" in low
        or "penalaran kuantitatif" in low
        or "kuantitatif" in low
    ):
        return "utbk_pk"
    if low in ("ppu", "kppu", "utbk ppu") or "pemahaman umum" in low:
        return "utbk_ppu"
    if (
        low in ("pbm", "kpbm", "utbk pbm")
        or "pemahaman bacaan" in low
        or "bacaan dan menulis" in low
        or "bacaan menulis" in low
        or "memahami bacaan" in low
    ):
        return "utbk_pbm"

    # Deteksi spesifik LBI 2 sebelum LBI 1
    if (
        "indonesia 2" in low
        or "lbi 2" in low
        or "lbi2" in low
        or "lit indo 2" in low
        or "utbk lit indo 2" in low
    ):
        return "utbk_lit_indo_2"
    if (
        "indonesia 1" in low
        or "lbi 1" in low
        or "lbi1" in low
        or "lit indo 1" in low
        or "utbk lit indo 1" in low
        or "indonesia" in low
        or low in ("lit indo", "l indo", "lbi", "utbk lit indo", "indo")
    ):
        return "utbk_lit_indo_1"

    if "inggris" in low or low in ("lit ing", "l ing", "lbe", "utbk lit ing", "ing"):
        return "utbk_lit_ing"
    if low in ("pm", "kpm", "utbk pm") or "penalaran matematika" in low or "penalaran mat" in low:
        return "utbk_pm"
    return None


def _is_baris_rata_rata(teks: str) -> bool:
    low = re.sub(r"[^a-z0-9\s]", " ", str(teks).lower()).strip()
    if not low or "pembobotan" in low or "bobot" in low:
        return False
    kata_kunci = (
        "rata rata komposit",
        "total benar",
        "rata rata",
        "rata2",
        "mean",
        "average",
        "skor utbk",
        "nilai akhir",
        "skor akhir",
        "total utbk",
    )
    return any(k in low for k in kata_kunci)


def _ke_angka(val: object) -> float:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip()
    if not s or s in ("-", "—", "–", "nan", "None", "#DIV/0!", "#N/A", "#VALUE!"):
        return 0.0
    if "," in s and "." not in s:
        s = s.replace(",", ".")
    elif "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    s = re.sub(r"[^0-9.\-]", "", s)
    try:
        return float(s) if s else 0.0
    except ValueError:
        return 0.0


def _hitung_rata_utbk_akurat(vals_sub: list[float], skor_sheet: float = 0.0) -> float:
    """Gunakan nilai Rata-rata Komposit asli dari spreadsheet jika ada; jika tidak, rata-ratakan sub-tes yang terisi (>0)."""
    if skor_sheet and 0.0 < float(skor_sheet) <= 1000.0:
        return round(float(skor_sheet), 2)
    terisi = [float(v) for v in vals_sub if float(v) > 0.0]
    if not terisi:
        return 0.0
    return round(sum(terisi) / float(len(terisi)), 2)


def generate_template_excel_bytes() -> bytes:
    contoh = pd.DataFrame(
        [
            {
                "nis": "SISWA-01",
                "nama": "Fawwaz Izzuddin Az Zaka",
                "kategori": "Internal",
                "nama_to": "TO 1",
                "tanggal": date.today().strftime("%Y-%m-%d"),
                "utbk_pu": 595,
                "utbk_pk": 537,
                "utbk_ppu": 569,
                "utbk_pbm": 539,
                "utbk_lit_indo_1": 567,
                "utbk_lit_indo_2": 490,
                "utbk_lit_ing": 483,
                "utbk_pm": 521,
            }
        ]
    )
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        contoh.to_excel(writer, index=False, sheet_name="Template_Nilai_UTBK")
    buf.seek(0)
    return buf.getvalue()


def _parse_single_flat_df(df_raw: pd.DataFrame, pertahankan_id: bool = False) -> pd.DataFrame:
    if df_raw.empty:
        return pd.DataFrame()
    df = df_raw.copy()
    col_map: dict[str, str] = {}
    for c in df.columns:
        cl = str(c).strip().lower()
        if cl == "id" and pertahankan_id:
            col_map[c] = "id"
        elif cl in ("nis", "id siswa", "no induk", "nomor induk"):
            col_map[c] = "nis"
        elif cl in ("nama", "nama siswa", "siswa", "peserta"):
            col_map[c] = "nama"
        elif cl in ("kategori", "kelas", "kelompok", "jenis"):
            col_map[c] = "kategori"
        elif cl in ("nama_to", "seri to", "to", "tryout", "try out", "nama to"):
            col_map[c] = "nama_to"
        elif cl in ("tanggal", "tgl", "date"):
            col_map[c] = "tanggal"
        elif _is_baris_rata_rata(cl):
            col_map[c] = "total_utbk_sheet"
        else:
            mapped_sub = _petakan_kode_subtes(cl)
            if mapped_sub:
                col_map[c] = mapped_sub

    df = df.rename(columns=col_map)
    if "nama" not in df.columns or "nama_to" not in df.columns:
        return pd.DataFrame()

    if "nis" not in df.columns:
        df["nis"] = df["nama"].apply(
            lambda n: "SIS-" + hashlib.md5(str(n).strip().lower().encode("utf-8")).hexdigest()[:6].upper()
        )
    if "kategori" not in df.columns:
        df["kategori"] = "Internal"
    if "tanggal" not in df.columns:
        df["tanggal"] = date.today().strftime("%Y-%m-%d")

    for sub_c in SUB_UTBK_COLS:
        if sub_c not in df.columns:
            df[sub_c] = 0.0
        else:
            df[sub_c] = df[sub_c].apply(_ke_angka)

    if "total_utbk_sheet" in df.columns:
        df["total_utbk_sheet"] = df["total_utbk_sheet"].apply(_ke_angka)
    else:
        df["total_utbk_sheet"] = 0.0

    df["nis"] = df["nis"].fillna("-").astype(str).str.strip()
    df["nama"] = df["nama"].fillna("").astype(str).str.strip()
    df["kategori"] = df["kategori"].fillna("Internal").astype(str).str.strip()
    df["nama_to"] = df["nama_to"].fillna("").astype(str).str.strip()
    df["tanggal"] = df["tanggal"].fillna(date.today().strftime("%Y-%m-%d")).astype(str).str.strip()

    df = df[(df["nama"] != "") & (df["nama_to"] != "")].copy()
    if df.empty:
        return pd.DataFrame()

    df["total_utbk"] = df.apply(
        lambda r: _hitung_rata_utbk_akurat([float(r[c]) for c in SUB_UTBK_COLS], float(r["total_utbk_sheet"])),
        axis=1,
    )
    keep_cols = (["id"] if ("id" in df.columns and pertahankan_id) else []) + [
        "nis",
        "nama",
        "kategori",
        "nama_to",
        "tanggal",
        *SUB_UTBK_COLS,
        "total_utbk",
    ]
    return df[keep_cols].reset_index(drop=True)


def _parse_sheet_per_siswa(sheet_name: str, df_sheet: pd.DataFrame) -> pd.DataFrame:
    if df_sheet.empty or df_sheet.shape[1] < 2:
        return pd.DataFrame()
    nama_siswa = str(sheet_name).strip()
    if nama_siswa.lower() in ("sheet1", "template", "rekap", "summary", "ringkasan", "petunjuk"):
        return pd.DataFrame()

    label_col_idx = 0
    best_match_cnt = 0
    for c_try in range(min(3, df_sheet.shape[1])):
        cnt_m = sum(1 for r_i in range(len(df_sheet)) if _petakan_kode_subtes(df_sheet.iloc[r_i, c_try]) is not None)
        if cnt_m > best_match_cnt:
            best_match_cnt = cnt_m
            label_col_idx = c_try

    if best_match_cnt < 3:
        return pd.DataFrame()

    sub_row_map: dict[str, int] = {}
    mean_row_idx: int | None = None
    for r_idx in range(len(df_sheet)):
        cell_txt = df_sheet.iloc[r_idx, label_col_idx]
        kode = _petakan_kode_subtes(cell_txt)
        if kode:
            # Jika ada 2 baris LBI tanpa nomor eksplisit, baris kedua otomatis masuk ke utbk_lit_indo_2
            if kode == "utbk_lit_indo_1" and "utbk_lit_indo_1" in sub_row_map and "utbk_lit_indo_2" not in sub_row_map:
                sub_row_map["utbk_lit_indo_2"] = r_idx
            elif kode not in sub_row_map:
                sub_row_map[kode] = r_idx
        elif mean_row_idx is None and _is_baris_rata_rata(cell_txt):
            mean_row_idx = r_idx

    header_row_idx: int | None = None
    unnamed_ratio = sum(1 for c in df_sheet.columns[label_col_idx + 1 :] if str(c).lower().startswith("unnamed"))
    if unnamed_ratio >= max(1, (df_sheet.shape[1] - label_col_idx - 1) // 2):
        for r_idx in range(min(5, len(df_sheet))):
            if r_idx in sub_row_map.values():
                continue
            row_vals = [str(df_sheet.iloc[r_idx, c]).strip() for c in range(label_col_idx + 1, df_sheet.shape[1])]
            valid_hdrs = [v for v in row_vals if v and v.lower() not in ("nan", "none", "-")]
            if len(valid_hdrs) >= 1:
                header_row_idx = r_idx
                break

    nis_auto = "SIS-" + hashlib.md5(nama_siswa.lower().encode("utf-8")).hexdigest()[:6].upper()
    rows_out: list[dict] = []

    for c_idx in range(label_col_idx + 1, df_sheet.shape[1]):
        if header_row_idx is not None:
            nama_to_val = str(df_sheet.iloc[header_row_idx, c_idx]).strip()
        else:
            nama_to_val = str(df_sheet.columns[c_idx]).strip()

        if not nama_to_val or nama_to_val.lower() in ("nan", "none") or nama_to_val.lower().startswith("unnamed"):
            continue
        if any(k in nama_to_val.lower() for k in ("rata", "mean", "target", "total", "selisih", "jumlah")):
            continue

        skor_dict = {sub_c: 0.0 for sub_c in SUB_UTBK_COLS}
        ada_nilai = False
        for sub_c, r_idx in sub_row_map.items():
            val_num = _ke_angka(df_sheet.iloc[r_idx, c_idx])
            skor_dict[sub_c] = val_num
            if val_num > 0:
                ada_nilai = True

        skor_sheet_mean = _ke_angka(df_sheet.iloc[mean_row_idx, c_idx]) if mean_row_idx is not None else 0.0
        if not ada_nilai and skor_sheet_mean <= 0:
            continue

        tot_val = _hitung_rata_utbk_akurat(list(skor_dict.values()), skor_sheet=skor_sheet_mean)
        rows_out.append(
            {
                "nis": nis_auto,
                "nama": nama_siswa,
                "kategori": "Internal",
                "nama_to": nama_to_val,
                "tanggal": date.today().strftime("%Y-%m-%d"),
                **skor_dict,
                "total_utbk": tot_val,
            }
        )

    return pd.DataFrame(rows_out)


def parse_bytes_spreadsheet(
    raw_bytes: bytes,
    filename: str,
    existing_df: pd.DataFrame | None = None,
    pertahankan_id: bool = False,
) -> tuple[pd.DataFrame | None, str | None, str, list[str]]:
    ext = os.path.splitext(filename.lower())[1]
    catatan_dbl: list[str] = []

    try:
        if ext == ".csv":
            df_csv = pd.read_csv(io.BytesIO(raw_bytes))
            df_res = _parse_single_flat_df(df_csv, pertahankan_id=pertahankan_id)
            fmt_label = "CSV Tabel Datar"
        else:
            xls = pd.ExcelFile(io.BytesIO(raw_bytes))
            kumpulan_flat: list[pd.DataFrame] = []
            kumpulan_multisheet: list[pd.DataFrame] = []

            for sh in xls.sheet_names:
                df_sh = pd.read_excel(xls, sheet_name=sh)
                df_flat_try = _parse_single_flat_df(df_sh, pertahankan_id=pertahankan_id)
                if not df_flat_try.empty:
                    kumpulan_flat.append(df_flat_try)
                else:
                    df_ms_try = _parse_sheet_per_siswa(sh, df_sh)
                    if not df_ms_try.empty:
                        kumpulan_multisheet.append(df_ms_try)

            if kumpulan_multisheet and len(kumpulan_multisheet) >= len(kumpulan_flat):
                df_res = pd.concat(kumpulan_multisheet, ignore_index=True)
                fmt_label = f"Excel Multi-Sheet ({len(kumpulan_multisheet)} sheet siswa)"
            elif kumpulan_flat:
                df_res = pd.concat(kumpulan_flat, ignore_index=True)
                fmt_label = "Excel Tabel Datar"
            else:
                return (
                    None,
                    "Struktur kolom/sheet tidak dikenali. Gunakan template standar atau format multi-sheet per siswa.",
                    "",
                    [],
                )
    except Exception as e:
        return None, f"Gagal membaca file spreadsheet: {e}", "", []

    if df_res.empty:
        return None, "File tidak memiliki baris data nilai yang valid.", "", []

    if existing_df is not None and not existing_df.empty:
        ref_map = (
            existing_df.drop_duplicates(subset=["nama"])
            .set_index(existing_df.drop_duplicates(subset=["nama"])["nama"].str.lower().str.strip())
        )
        for idx_r, r in df_res.iterrows():
            key_nm = str(r["nama"]).lower().strip()
            if key_nm in ref_map.index:
                if str(r["nis"]).startswith("SIS-"):
                    df_res.at[idx_r, "nis"] = str(ref_map.loc[key_nm, "nis"])
                if str(r["kategori"]) == "Internal":
                    df_res.at[idx_r, "kategori"] = str(ref_map.loc[key_nm, "kategori"])

    df_res["_kunci_unik"] = (
        df_res["nama"].str.lower().str.strip() + "||" + df_res["nama_to"].str.lower().str.strip()
    )
    dup_mask = df_res.duplicated(subset=["_kunci_unik"], keep="last")
    if dup_mask.any():
        for _, dr in df_res[dup_mask].iterrows():
            catatan_dbl.append(
                f"Duplikat internal untuk **{dr['nama']}** ({dr['nama_to']}) digabungkan otomatis (diambil entri terakhir)."
            )
        df_res = df_res[~dup_mask].copy()

    df_res = df_res.drop(columns=["_kunci_unik"]).reset_index(drop=True)
    return df_res, None, fmt_label, catatan_dbl


def simpan_batch_nilai_to(df_new: pd.DataFrame, mode: str) -> tuple[int, int, int]:
    skip_mode = "Skip" in mode or "Lewati" in mode
    ins_cnt, upd_cnt, skp_cnt = 0, 0, 0

    with get_connection() as conn:
        cur = conn.cursor()
        for _, r in df_new.iterrows():
            nis_v = str(r["nis"]).strip()
            nama_v = str(r["nama"]).strip()
            kat_v = str(r["kategori"]).strip()
            to_v = str(r["nama_to"]).strip()
            tgl_v = str(r["tanggal"]).strip()
            vals_sub = [float(r[c]) for c in SUB_UTBK_COLS]
            tot_v = _hitung_rata_utbk_akurat(vals_sub, skor_sheet=float(r.get("total_utbk", 0.0)))

            existing = cur.execute(
                """
                SELECT id, utbk_pu, utbk_pk, utbk_ppu, utbk_pbm,
                       utbk_lit_indo_1, utbk_lit_indo_2, utbk_lit_ing, utbk_pm, total_utbk
                FROM nilai_to
                WHERE (LOWER(TRIM(nis))=LOWER(TRIM(?)) OR LOWER(TRIM(nama))=LOWER(TRIM(?)))
                  AND LOWER(TRIM(nama_to))=LOWER(TRIM(?))
                ORDER BY id DESC LIMIT 1
                """,
                (nis_v, nama_v, to_v),
            ).fetchone()

            if existing:
                if skip_mode:
                    skp_cnt += 1
                    continue
                old_vals = [round(float(x or 0.0), 2) for x in existing[1:]]
                new_vals = [round(x, 2) for x in [*vals_sub, tot_v]]
                if old_vals == new_vals:
                    skp_cnt += 1
                    continue
                cur.execute(
                    """
                    UPDATE nilai_to SET
                        nis=?, nama=?, kategori=?, nama_to=?, tanggal=?,
                        utbk_pu=?, utbk_pk=?, utbk_ppu=?, utbk_pbm=?,
                        utbk_lit_indo_1=?, utbk_lit_indo_2=?, utbk_lit_ing=?, utbk_pm=?, total_utbk=?
                    WHERE id=?
                    """,
                    (nis_v, nama_v, kat_v, to_v, tgl_v, *vals_sub, tot_v, int(existing[0])),
                )
                upd_cnt += 1
            else:
                cur.execute(
                    """
                    INSERT INTO nilai_to (
                        nis, nama, kategori, nama_to, tanggal,
                        utbk_pu, utbk_pk, utbk_ppu, utbk_pbm,
                        utbk_lit_indo_1, utbk_lit_indo_2, utbk_lit_ing, utbk_pm, total_utbk
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (nis_v, nama_v, kat_v, to_v, tgl_v, *vals_sub, tot_v),
                )
                ins_cnt += 1
        conn.commit()

    if (ins_cnt + upd_cnt) > 0:
        invalidate_data_cache()
    return ins_cnt, upd_cnt, skp_cnt


def deteksi_data_double_db(df: pd.DataFrame) -> tuple[pd.DataFrame, list[int]]:
    if df.empty:
        return pd.DataFrame(), []
    temp = df.copy()
    temp["_key"] = temp["nama"].str.lower().str.strip() + "||" + temp["nama_to"].str.lower().str.strip()
    dup_rows = temp[temp.duplicated(subset=["_key"], keep="last")].copy()
    if dup_rows.empty:
        return pd.DataFrame(), []
    ids_del = [int(x) for x in dup_rows["id"].tolist()]
    disp = dup_rows[["id", "nis", "nama", "kategori", "nama_to", "total_utbk"]].copy()
    disp.columns = ["ID Record", "NIS", "Nama Siswa", "Kategori", "Seri TO", "Rata2 UTBK"]
    return disp, ids_del


def analisis_perubahan_spreadsheet(
    df_siap: pd.DataFrame,
    df_db: pd.DataFrame,
    auto_recalc_utbk: bool = False,
) -> tuple[pd.DataFrame, list[tuple], list[tuple]]:
    upd_list: list[tuple] = []
    ins_list: list[tuple] = []
    preview_rows: list[dict] = []

    db_lookup: dict[tuple[str, str], pd.Series] = {}
    if not df_db.empty:
        for _, r_db in df_db.iterrows():
            k = (str(r_db["nama"]).lower().strip(), str(r_db["nama_to"]).lower().strip())
            db_lookup[k] = r_db

    for _, r in df_siap.iterrows():
        nis_v = str(r["nis"]).strip()
        nama_v = str(r["nama"]).strip()
        kat_v = str(r["kategori"]).strip()
        to_v = str(r["nama_to"]).strip()
        tgl_v = str(r["tanggal"]).strip()
        vals_sub = [float(r[c]) for c in SUB_UTBK_COLS]
        tot_v = (
            _hitung_rata_utbk_akurat(vals_sub, 0.0)
            if auto_recalc_utbk
            else _hitung_rata_utbk_akurat(vals_sub, float(r.get("total_utbk", 0.0)))
        )

        k_match = (nama_v.lower(), to_v.lower())
        if k_match in db_lookup:
            rec_old = db_lookup[k_match]
            rec_id = int(rec_old["id"])
            upd_list.append((nis_v, nama_v, kat_v, to_v, tgl_v, *vals_sub, tot_v, rec_id))
            status_lbl = f"Update (ID #{rec_id})"
        else:
            ins_list.append((nis_v, nama_v, kat_v, to_v, tgl_v, *vals_sub, tot_v))
            status_lbl = "Data Baru"

        preview_rows.append(
            {
                "Status": status_lbl,
                "NIS": nis_v,
                "Nama Siswa": nama_v,
                "Seri TO": to_v,
                "Rata2 UTBK": tot_v,
            }
        )

    return pd.DataFrame(preview_rows), upd_list, ins_list


def _ubah_link_ke_export_xlsx(url: str) -> str:
    u = url.strip()
    m_gsheet = re.search(r"docs\.google\.com/spreadsheets/d/([a-zA-Z0-9_-]+)", u)
    if m_gsheet:
        return f"https://docs.google.com/spreadsheets/d/{m_gsheet.group(1)}/export?format=xlsx"
    m_drive = re.search(r"drive\.google\.com/(?:file/d/|open\?id=)([a-zA-Z0-9_-]+)", u)
    if m_drive:
        return f"https://drive.google.com/uc?export=download&id={m_drive.group(1)}"
    return u


def jalankan_sinkronisasi_link(force: bool = False) -> dict:
    enabled = get_setting("gsheet_sync_enabled", "0") == "1"
    url_raw = get_setting("gsheet_sync_url", "").strip()
    if not url_raw or (not enabled and not force):
        return {"ok": False, "msg": "Auto-sync tidak aktif."}

    cooldown = int(get_setting("gsheet_sync_cooldown", "20") or "20")
    now_ts = time.time()
    last_ts = float(st.session_state.get("last_sync_check_ts", 0.0))
    if not force and (now_ts - last_ts) < cooldown:
        return {"ok": True, "msg": "Menunggu interval cooldown."}

    st.session_state["last_sync_check_ts"] = now_ts
    export_url = _ubah_link_ke_export_xlsx(url_raw)

    try:
        resp = requests.get(export_url, timeout=20)
        if resp.status_code != 200:
            msg_err = f"HTTP {resp.status_code} saat mengunduh Google Sheets (pastikan akses link publik Viewer)."
            set_setting("gsheet_last_status", msg_err)
            return {"ok": False, "msg": msg_err}

        raw_bytes = resp.content
        new_hash = hashlib.sha256(b"v4_unified_8sub_pie:" + raw_bytes).hexdigest()
        old_hash = get_setting("gsheet_last_hash", "")
        now_str = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
        set_setting("gsheet_last_sync_time", now_str)

        if not force and new_hash == old_hash:
            set_setting("gsheet_last_status", "Tersinkron (tidak ada perubahan baru).")
            return {"ok": True, "msg": "Tidak ada perubahan pada spreadsheet."}

        df_existing = load_all_nilai()
        df_parsed, err_p, fmt_p, _ = parse_bytes_spreadsheet(
            raw_bytes=raw_bytes,
            filename="google_sheets_sync.xlsx",
            existing_df=df_existing,
            pertahankan_id=False,
        )
        if err_p or df_parsed is None:
            set_setting("gsheet_last_status", f"Gagal parsing: {err_p}")
            return {"ok": False, "msg": str(err_p)}

        ins, upd, skp = simpan_batch_nilai_to(
            df_parsed, "Perbarui jika NIS / Nama + Seri TO sudah ada (Upsert)"
        )
        set_setting("gsheet_last_hash", new_hash)
        msg_ok = f"Berhasil ({fmt_p}): +{ins} baru, {upd} diperbarui, {skp} tetap."
        set_setting("gsheet_last_status", msg_ok)
        return {"ok": True, "msg": msg_ok}
    except Exception as e:
        msg_ex = f"Kesalahan koneksi sync: {e}"
        set_setting("gsheet_last_status", msg_ex)
        return {"ok": False, "msg": msg_ex}

# ==============================================================================
# 6. HELPER VISUALISASI PLOTLY, PIE CHART & TABEL HTML TANPA GARIS (8 SUB-TES)
# ==============================================================================
def render_tabel_tanpa_garis(
    df: pd.DataFrame,
    accent_cols: list[str] | None = None,
    muted_cols: list[str] | None = None,
    right_cols: list[str] | None = None,
    max_height_px: int = 380,
) -> None:
    if df.empty:
        st.info("Belum ada data untuk ditampilkan pada tabel ini.")
        return

    accent_set = set(accent_cols or [])
    muted_set = set(muted_cols or [])
    right_set = set(right_cols or [])

    ths: list[str] = []
    for col in df.columns:
        cls_th = ' class="align-right"' if col in right_set else ""
        ths.append(f"<th{cls_th}>{html.escape(str(col))}</th>")

    trs: list[str] = []
    for _, row in df.iterrows():
        tds: list[str] = []
        for col in df.columns:
            val = row[col]
            if isinstance(val, float):
                txt = f"{val:.2f}" if not val.is_integer() else f"{int(val)}"
            else:
                txt = str(val)

            classes: list[str] = []
            if col in right_set or isinstance(val, (int, float)):
                classes.append("align-right")
            if col in accent_set:
                classes.append("cell-accent")
            elif col in muted_set:
                classes.append("cell-muted")

            cls_attr = f' class="{" ".join(classes)}"' if classes else ""
            tds.append(f"<td{cls_attr}>{html.escape(txt)}</td>")
        trs.append(f"<tr>{''.join(tds)}</tr>")

    table_html = (
        f'<div class="clean-table-scroll" style="max-height:{int(max_height_px)}px;">'
        f'<table class="clean-borderless">'
        f"<thead><tr>{''.join(ths)}</tr></thead>"
        f"<tbody>{''.join(trs)}</tbody>"
        f"</table></div>"
    )
    st.markdown(table_html, unsafe_allow_html=True)


def render_zone_legend_bar() -> None:
    chips = "".join(
        f'<span class="zone-chip"><span class="zone-dot" style="background:{warna};"></span>{lbl}</span>'
        for (lbl, _, _, warna) in ZONA_SKOR_GRAFIK
    )
    st.markdown(
        f'<div class="zone-legend-bar"><strong style="font-size:0.75rem;color:#475569;margin-right:4px;">Zona Skor:</strong>{chips}</div>',
        unsafe_allow_html=True,
    )


def hitung_rentang_y(
    values: list[float] | pd.Series,
    mode_skala: str = "Dinamis (Fokus Rentang Nilai)",
    target_skor: float | None = None,
) -> tuple[float, float]:
    if "Penuh" in mode_skala:
        return (0.0, 1000.0)
    nums = [float(v) for v in values if pd.notna(v) and float(v) > 0]
    if target_skor is not None and target_skor > 0:
        nums.append(float(target_skor))
    if not nums:
        return (350.0, 850.0)
    lo = max(0.0, math.floor((min(nums) - 35.0) / 25.0) * 25.0)
    hi = min(1000.0, math.ceil((max(nums) + 35.0) / 25.0) * 25.0)
    if hi - lo < 100.0:
        lo = max(0.0, lo - 50.0)
        hi = min(1000.0, hi + 50.0)
    return (lo, hi)


def terapkan_zona_latar_plotly(
    fig: go.Figure,
    y_min: float,
    y_max: float,
    target_skor: float | None = None,
) -> go.Figure:
    for _, z_lo, z_hi, z_col in ZONA_SKOR_GRAFIK:
        ov_lo = max(y_min, float(z_lo))
        ov_hi = min(y_max, float(z_hi))
        if ov_hi > ov_lo:
            fig.add_hrect(
                y0=ov_lo,
                y1=ov_hi,
                fillcolor=z_col,
                opacity=0.06,
                line_width=0,
                layer="below",
            )
    if target_skor is not None and y_min <= target_skor <= y_max:
        fig.add_hline(
            y=float(target_skor),
            line_dash="dash",
            line_color="#059669",
            line_width=2,
            annotation_text=f"Target {target_skor:g}",
            annotation_position="top right",
            annotation_font=dict(color="#059669", size=11),
        )
    return fig


def buat_grafik_tren_to(
    df: pd.DataFrame,
    target_skor: float,
    mode_skala: str = "Dinamis (Fokus Rentang Nilai)",
    is_individu: bool = False,
) -> go.Figure:
    urutan_to = urutkan_seri_to(df)
    grp = (
        df.groupby("nama_to", as_index=False)
        .agg(
            rata2=("total_utbk", "mean"),
            maks=("total_utbk", "max"),
            mins=("total_utbk", "min"),
            jumlah=("total_utbk", "count"),
        )
    )
    grp["nama_to"] = pd.Categorical(grp["nama_to"], categories=urutan_to, ordered=True)
    grp = grp.sort_values("nama_to").reset_index(drop=True)

    y_vals_all = grp["rata2"].tolist()
    if not is_individu and len(df) > len(grp):
        y_vals_all += grp["maks"].tolist() + grp["mins"].tolist()
    y_min, y_max = hitung_rentang_y(y_vals_all, mode_skala=mode_skala, target_skor=target_skor)

    fig = go.Figure()
    if not is_individu and df["nama"].nunique() > 1:
        fig.add_trace(
            go.Scatter(
                x=grp["nama_to"].astype(str),
                y=grp["maks"].round(2),
                mode="lines+markers",
                name="Skor Tertinggi",
                line=dict(color="#10B981", width=1.8, dash="dot"),
                marker=dict(size=6),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=grp["nama_to"].astype(str),
                y=grp["mins"].round(2),
                mode="lines+markers",
                name="Skor Terendah",
                line=dict(color="#F97316", width=1.8, dash="dot"),
                marker=dict(size=6),
            )
        )

    marker_colors = [WARNA_KATEGORI[kategorikan_skor(v)] for v in grp["rata2"]]
    fig.add_trace(
        go.Scatter(
            x=grp["nama_to"].astype(str),
            y=grp["rata2"].round(2),
            mode="lines+markers+text",
            name="Skor Komposit" if is_individu else "Rata-rata Kelas",
            text=[f"{v:.2f}" for v in grp["rata2"]],
            textposition="top center",
            textfont=dict(size=11, color="#0F172A"),
            line=dict(color="#0284C7", width=3.2),
            marker=dict(size=10, color=marker_colors, line=dict(color="#FFFFFF", width=2)),
        )
    )

    terapkan_zona_latar_plotly(fig, y_min, y_max, target_skor=target_skor)
    fig.update_layout(
        height=370,
        margin=dict(l=20, r=20, t=30, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#FFFFFF",
        yaxis=dict(range=[y_min, y_max], title="Skor UTBK", gridcolor="#E2E8F0"),
        xaxis=dict(title="Seri Try Out", gridcolor="#F1F5F9"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        hovermode="x unified",
    )
    return fig


def buat_grafik_tren_8_subtes(
    df: pd.DataFrame,
    mode_skala: str = "Dinamis (Fokus Rentang Nilai)",
) -> go.Figure:
    urutan_to = urutkan_seri_to(df)
    fig = go.Figure()
    all_vals: list[float] = []

    for idx, (col_db, label_sub) in enumerate(UTBK_LABELS.items()):
        sub_grp = df.groupby("nama_to", as_index=False)[col_db].mean()
        sub_grp["nama_to"] = pd.Categorical(sub_grp["nama_to"], categories=urutan_to, ordered=True)
        sub_grp = sub_grp.sort_values("nama_to")
        vals = sub_grp[col_db].round(2).tolist()
        all_vals.extend(vals)

        short_lbl = label_sub.split("(")[-1].replace(")", "") if "(" in label_sub else label_sub
        fig.add_trace(
            go.Scatter(
                x=sub_grp["nama_to"].astype(str),
                y=vals,
                mode="lines+markers",
                name=f"{short_lbl} - {label_sub.split('(')[0].strip()}",
                line=dict(color=PALET_GARIS_HARMONIS[idx % len(PALET_GARIS_HARMONIS)], width=2.3),
                marker=dict(size=7),
            )
        )

    y_min, y_max = hitung_rentang_y(all_vals, mode_skala=mode_skala)
    terapkan_zona_latar_plotly(fig, y_min, y_max, target_skor=None)
    fig.update_layout(
        height=400,
        margin=dict(l=20, r=20, t=30, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#FFFFFF",
        yaxis=dict(range=[y_min, y_max], title="Skor Sub-tes", gridcolor="#E2E8F0"),
        xaxis=dict(title="Seri Try Out", gridcolor="#F1F5F9"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(size=11)),
        hovermode="x unified",
    )
    return fig


def buat_grafik_radar_subtes(df: pd.DataFrame, target_skor: float) -> go.Figure:
    urutan_to = urutkan_seri_to(df)
    to_akhir = urutan_to[-1] if urutan_to else ""
    df_last = df[df["nama_to"] == to_akhir] if to_akhir else df

    labels_short = [
        lbl.split("(")[-1].replace(")", "") if "(" in lbl else lbl for lbl in UTBK_LABELS.values()
    ]
    mean_all = [round(float(df[c].mean()), 2) for c in SUB_UTBK_COLS]
    mean_last = [round(float(df_last[c].mean()), 2) for c in SUB_UTBK_COLS]
    target_ring = [float(target_skor)] * len(SUB_UTBK_COLS)

    fig = go.Figure()
    fig.add_trace(
        go.Scatterpolar(
            r=target_ring + [target_ring[0]],
            theta=labels_short + [labels_short[0]],
            mode="lines",
            name=f"Target ({target_skor:g})",
            line=dict(color="#059669", width=1.8, dash="dash"),
        )
    )
    fig.add_trace(
        go.Scatterpolar(
            r=mean_all + [mean_all[0]],
            theta=labels_short + [labels_short[0]],
            fill="toself",
            name="Rata-rata Semua TO",
            line=dict(color="#64748B", width=2),
            fillcolor="rgba(100, 116, 139, 0.14)",
        )
    )
    fig.add_trace(
        go.Scatterpolar(
            r=mean_last + [mean_last[0]],
            theta=labels_short + [labels_short[0]],
            fill="toself",
            name=f"TO Terakhir ({to_akhir})",
            line=dict(color="#0284C7", width=2.6),
            fillcolor="rgba(2, 132, 199, 0.22)",
        )
    )
    fig.update_layout(
        height=370,
        margin=dict(l=35, r=35, t=35, b=25),
        paper_bgcolor="rgba(0,0,0,0)",
        polar=dict(
            bgcolor="#FFFFFF",
            radialaxis=dict(visible=True, range=[300, max(850, float(target_skor) + 50)], gridcolor="#E2E8F0"),
            angularaxis=dict(gridcolor="#E2E8F0"),
        ),
        legend=dict(orientation="h", yanchor="bottom", y=-0.18, xanchor="center", x=0.5),
    )
    return fig


def buat_grafik_bar_subtes(df: pd.DataFrame, target_skor: float) -> go.Figure:
    urutan_to = urutkan_seri_to(df)
    to_akhir = urutan_to[-1] if urutan_to else ""
    df_last = df[df["nama_to"] == to_akhir] if to_akhir else df

    rows_bar = []
    for col_db, lbl in UTBK_LABELS.items():
        v_all = round(float(df[col_db].mean()), 2)
        v_last = round(float(df_last[col_db].mean()), 2)
        rows_bar.append({"Subtes": lbl, "Rata2 Semua TO": v_all, "TO Terakhir": v_last})
    df_b = pd.DataFrame(rows_bar)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df_b["Subtes"],
            y=df_b["Rata2 Semua TO"],
            name="Rata-rata Semua TO",
            marker_color="#93C5FD",
            text=df_b["Rata2 Semua TO"].apply(lambda x: f"{x:.1f}"),
            textposition="outside",
        )
    )
    fig.add_trace(
        go.Bar(
            x=df_b["Subtes"],
            y=df_b["TO Terakhir"],
            name=f"TO Terakhir ({to_akhir})",
            marker_color="#0284C7",
            text=df_b["TO Terakhir"].apply(lambda x: f"{x:.1f}"),
            textposition="outside",
        )
    )
    if target_skor > 0:
        fig.add_hline(
            y=float(target_skor),
            line_dash="dash",
            line_color="#059669",
            annotation_text=f"Target {target_skor:g}",
            annotation_position="top right",
        )
    fig.update_layout(
        barmode="group",
        height=380,
        margin=dict(l=20, r=20, t=30, b=40),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#FFFFFF",
        yaxis=dict(range=[0, max(900, float(target_skor) + 80)], title="Skor", gridcolor="#E2E8F0"),
        xaxis=dict(title="", tickangle=-18),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    return fig


def buat_grafik_distribusi_kategori(df: pd.DataFrame) -> go.Figure:
    kat_series = df["total_utbk"].apply(kategorikan_skor)
    counts = kat_series.value_counts().reindex(URUTAN_KATEGORI, fill_value=0).reset_index()
    counts.columns = ["Kategori", "Jumlah"]
    counts = counts[counts["Jumlah"] > 0].reset_index(drop=True)

    colors = [WARNA_KATEGORI.get(k, "#0284C7") for k in counts["Kategori"]]
    fig = go.Figure(
        data=[
            go.Pie(
                labels=counts["Kategori"],
                values=counts["Jumlah"],
                hole=0.38,
                marker=dict(colors=colors, line=dict(color="#FFFFFF", width=2)),
                textinfo="label+percent",
                textposition="inside",
                insidetextorientation="radial",
                hovertemplate="<b>Rentang %{label}</b><br>Jumlah: %{value} record (%{percent})<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        height=350,
        margin=dict(l=15, r=15, t=20, b=35),
        paper_bgcolor="rgba(0,0,0,0)",
        showlegend=True,
        legend=dict(orientation="h", yanchor="top", y=-0.05, xanchor="center", x=0.5, font=dict(size=11)),
    )
    return fig


def buat_grafik_pie_subtes(df: pd.DataFrame) -> go.Figure:
    labels = [lbl.split("(")[-1].replace(")", "") if "(" in lbl else lbl for lbl in UTBK_LABELS.values()]
    values = [round(float(df[c].mean()), 2) for c in SUB_UTBK_COLS]
    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values,
                hole=0.38,
                marker=dict(colors=PALET_GARIS_HARMONIS, line=dict(color="#FFFFFF", width=2)),
                textinfo="label+percent",
                textposition="inside",
                hovertemplate="<b>%{label}</b><br>Rata-rata Skor: %{value:.2f} (%{percent})<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        height=350,
        margin=dict(l=15, r=15, t=20, b=35),
        paper_bgcolor="rgba(0,0,0,0)",
        showlegend=True,
        legend=dict(orientation="h", yanchor="top", y=-0.05, xanchor="center", x=0.5, font=dict(size=11)),
    )
    return fig


# ==============================================================================
# 7. GENERATOR LAPORAN PDF RESMI (8 SUB-TES: LBI 1 & LBI 2)
# ==============================================================================
def _sanitasi_teks_pdf(teks: str) -> str:
    if not teks:
        return ""
    ganti = {
        "≥": ">=",
        "≤": "<=",
        "•": "-",
        "→": "->",
        "—": "-",
        "–": "-",
        "“": '"',
        "”": '"',
        "‘": "'",
        "’": "'",
        "**": "",
        "###": "",
        "##": "",
        "#": "",
    }
    out = str(teks)
    for k, v in ganti.items():
        out = out.replace(k, v)
    return out.encode("latin-1", errors="ignore").decode("latin-1")


class LaporanUTBKPDF(FPDF):
    def header(self) -> None:
        self.set_fill_color(2, 132, 199)
        self.rect(0, 0, 210, 18, "F")
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 12)
        self.set_xy(12, 5)
        self.cell(0, 8, "LAPORAN EVALUASI & ANALISIS HASIL TRY OUT UTBK SNBT", ln=1)
        self.ln(6)

    def footer(self) -> None:
        self.set_y(-13)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(100, 116, 139)
        tgl_cetak = datetime.now().strftime("%d-%m-%Y %H:%M")
        self.cell(0, 8, f"Dicetak otomatis dari Dashboard Evaluasi UTBK | {tgl_cetak} | Halaman {self.page_no()}", align="C")


def _buat_chart_png_pdf(df: pd.DataFrame, target_skor: float) -> bytes:
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8), dpi=150)
    urutan_to = urutkan_seri_to(df)

    ax1 = axes[0]
    grp = df.groupby("nama_to", as_index=False)["total_utbk"].mean()
    grp["nama_to"] = pd.Categorical(grp["nama_to"], categories=urutan_to, ordered=True)
    grp = grp.sort_values("nama_to")
    x_lbl = grp["nama_to"].astype(str).tolist()
    y_val = grp["total_utbk"].round(2).tolist()
    ax1.plot(x_lbl, y_val, marker="o", color="#0284C7", linewidth=2.2, label="Rata-rata Komposit")
    ax1.axhline(float(target_skor), color="#059669", linestyle="--", linewidth=1.3, label=f"Target ({target_skor:g})")
    for i, v in enumerate(y_val):
        ax1.annotate(f"{v:.1f}", (i, v), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8)
    ax1.set_title("Perkembangan Skor Komposit Antar TO", fontsize=10, fontweight="bold")
    ax1.grid(True, linestyle=":", alpha=0.5)
    ax1.legend(fontsize=8)
    ax1.tick_params(axis="x", rotation=20, labelsize=8)

    ax2 = axes[1]
    short_names = [lbl.split("(")[-1].replace(")", "") for lbl in UTBK_LABELS.values()]
    sub_means = [round(float(df[c].mean()), 1) for c in SUB_UTBK_COLS]
    bars = ax2.bar(short_names, sub_means, color="#0EA5E9", width=0.58)
    ax2.axhline(float(target_skor), color="#059669", linestyle="--", linewidth=1.3)
    for b, v in zip(bars, sub_means):
        ax2.text(b.get_x() + b.get_width() / 2, v + 6, f"{v:.1f}", ha="center", fontsize=7.5)
    ax2.set_title("Profil Rata-rata 8 Sub-tes (Termasuk LBI 1 & LBI 2)", fontsize=10, fontweight="bold")
    ax2.set_ylim(0, max(900, float(target_skor) + 80))
    ax2.grid(True, axis="y", linestyle=":", alpha=0.5)
    ax2.tick_params(axis="x", labelsize=8)

    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def generate_laporan_utbk_pdf(
    filtered_df: pd.DataFrame,
    sel_siswa: str,
    sel_kategori: str,
    target_skor: float,
    ringkasan_ai: str = "",
) -> bytes:
    pdf = LaporanUTBKPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, _sanitasi_teks_pdf(f"Subjek Laporan: {sel_siswa} | Kategori: {sel_kategori}"), ln=1)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(
        0,
        6,
        _sanitasi_teks_pdf(
            f"Jumlah Siswa: {filtered_df['nama'].nunique()} | Total Record TO: {len(filtered_df)} | Target Skor: {target_skor:g}"
        ),
        ln=1,
    )
    pdf.ln(3)

    mean_tot = float(filtered_df["total_utbk"].mean())
    max_tot = float(filtered_df["total_utbk"].max())
    min_tot = float(filtered_df["total_utbk"].min())
    gap_tot = mean_tot - float(target_skor)

    kpi_items = [
        ("RATA-RATA KOMPOSIT", f"{mean_tot:.2f}"),
        ("SKOR TERTINGGI", f"{max_tot:.2f}"),
        ("SKOR TERENDAH", f"{min_tot:.2f}"),
        ("SELISIH KE TARGET", f"{gap_tot:+.2f}"),
    ]
    x_start = 12
    w_box = 44.5
    y_box = pdf.get_y()
    for idx_k, (k_lbl, k_val) in enumerate(kpi_items):
        bx = x_start + idx_k * (w_box + 2.5)
        pdf.set_fill_color(240, 249, 255)
        pdf.set_draw_color(186, 230, 253)
        pdf.rect(bx, y_box, w_box, 16, "FD")
        pdf.set_xy(bx + 2, y_box + 2)
        pdf.set_font("Helvetica", "B", 7)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(w_box - 4, 4, k_lbl, ln=1)
        pdf.set_x(bx + 2)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(w_box - 4, 7, k_val, ln=1)
    pdf.set_y(y_box + 20)

    chart_bytes = _buat_chart_png_pdf(filtered_df, target_skor)
    chart_stream = io.BytesIO(chart_bytes)
    pdf.image(chart_stream, x=12, w=186)
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 10.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 7, "Rincian Rata-rata 8 Komponen Sub-tes UTBK", ln=1)

    urutan_to = urutkan_seri_to(filtered_df)
    to_akhir = urutan_to[-1] if urutan_to else ""
    df_last = filtered_df[filtered_df["nama_to"] == to_akhir] if to_akhir else filtered_df

    pdf.set_fill_color(224, 242, 254)
    pdf.set_text_color(3, 105, 161)
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.cell(92, 7, "Komponen Sub-tes", border=0, fill=True)
    pdf.cell(32, 7, "Rata2 Semua TO", border=0, fill=True, align="R")
    pdf.cell(32, 7, _sanitasi_teks_pdf(f"TO Akhir ({to_akhir})"[:18]), border=0, fill=True, align="R")
    pdf.cell(30, 7, "Kategori", border=0, fill=True, align="R", ln=1)

    pdf.set_font("Helvetica", "", 8.5)
    for r_i, (col_db, lbl_sub) in enumerate(UTBK_LABELS.items()):
        v_all = float(filtered_df[col_db].mean())
        v_lst = float(df_last[col_db].mean())
        kat_s = _sanitasi_teks_pdf(kategorikan_skor(v_lst))
        if r_i % 2 == 1:
            pdf.set_fill_color(248, 250, 252)
        else:
            pdf.set_fill_color(255, 255, 255)
        pdf.set_text_color(30, 41, 59)
        pdf.cell(92, 6.5, _sanitasi_teks_pdf(lbl_sub), border=0, fill=True)
        pdf.cell(32, 6.5, f"{v_all:.2f}", border=0, fill=True, align="R")
        pdf.cell(32, 6.5, f"{v_lst:.2f}", border=0, fill=True, align="R")
        pdf.cell(30, 6.5, kat_s, border=0, fill=True, align="R", ln=1)

    if ringkasan_ai.strip():
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(0, 7, "Catatan Analisis & Rekomendasi Strategi AI", ln=1)
        pdf.ln(2)
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(30, 41, 59)
        pdf.multi_cell(0, 5.2, _sanitasi_teks_pdf(ringkasan_ai))

    out_bytes = pdf.output()
    return bytes(out_bytes)


# ==============================================================================
# 8. INTEGRASI GEMINI AI: 5 MODEL PARALEL (1 TERCEPAT + 1 MENDALAM + 3 PEMBANDING)
# ==============================================================================
MAX_PARALLEL_MODELS = 5


def _prioritas_urut_model(nama_model: str) -> tuple:
    low = nama_model.lower()
    if "flash-lite" in low or ("flash" in low and "lite" in low):
        grup = 0
    elif "gemini-2.5" in low and "flash" in low:
        grup = 1
    elif "gemini-3" in low and "flash" in low:
        grup = 2
    elif "flash" in low:
        grup = 3
    elif "pro" in low:
        grup = 4
    elif low.startswith("gemini-"):
        grup = 5
    else:
        grup = 6
    penalti_preview = 1 if ("preview" in low or "exp" in low) else 0
    return (grup, penalti_preview, low)


def _ekstrak_model_dari_client(client: genai.Client) -> list[str]:
    model_valid: list[str] = []
    kata_kunci_non_teks = (
        "embedding",
        "imagen",
        "veo",
        "lyria",
        "aqa",
        "tts",
        "bisociative",
        "robotics",
        "live",
        "transcribe",
        "native-audio",
        "image",
        "computer-use",
        "deep-research",
    )
    for m in client.models.list():
        raw_name = getattr(m, "name", "") or ""
        clean_name = raw_name.replace("models/", "", 1).strip()
        if not clean_name:
            continue

        low_name = clean_name.lower()
        if low_name in MODEL_KUOTA_NOL:
            continue
        if any(k in low_name for k in kata_kunci_non_teks):
            continue

        actions = getattr(m, "supported_actions", None) or getattr(
            m, "supported_generation_methods", None
        )
        if actions is not None and "generateContent" not in actions:
            continue

        if clean_name not in model_valid:
            model_valid.append(clean_name)
    return model_valid


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_daftar_model_cached(key_hash: str, api_key: str) -> tuple[list[str], str | None]:
    if not api_key:
        return GEMINI_MODEL_OPTIONS.copy(), "API Key belum diisi."

    hasil_gabungan: list[str] = []
    last_err: str | None = None

    klien_opsi = [
        lambda: genai.Client(api_key=api_key),
        lambda: genai.Client(api_key=api_key, http_options={"api_version": "v1beta"}),
    ]
    for buat_client in klien_opsi:
        try:
            client = buat_client()
            for nama_m in _ekstrak_model_dari_client(client):
                if nama_m not in hasil_gabungan:
                    hasil_gabungan.append(nama_m)
        except Exception as e:
            last_err = str(e)

    if hasil_gabungan:
        terurut = sorted(hasil_gabungan, key=_prioritas_urut_model)
        return terurut, None

    return GEMINI_MODEL_OPTIONS.copy(), last_err


def get_daftar_model_gemini_tersedia() -> tuple[list[str], str | None]:
    api_key = get_gemini_api_key()
    if not api_key:
        return GEMINI_MODEL_OPTIONS.copy(), None
    key_hash = hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:16]
    return _fetch_daftar_model_cached(key_hash, api_key)


def ringkas_data_untuk_gemini(
    filtered_df: pd.DataFrame,
    utbk_labels: dict[str, str],
    sel_siswa: str,
    sel_kategori: str,
    target_skor: float,
) -> str:
    if filtered_df.empty:
        return "Tidak ada data tersedia."

    urutan_to = urutkan_seri_to(filtered_df)
    order_map = {str(s): idx for idx, s in enumerate(urutan_to)}

    mean_total = float(filtered_df["total_utbk"].mean())
    max_total = float(filtered_df["total_utbk"].max())
    min_total = float(filtered_df["total_utbk"].min())
    gap_target = target_skor - mean_total

    best_rec = filtered_df.loc[filtered_df["total_utbk"].idxmax()]
    worst_rec = filtered_df.loc[filtered_df["total_utbk"].idxmin()]

    baris_tren = [
        f"- {seri}: Mean={filtered_df[filtered_df['nama_to'] == seri]['total_utbk'].mean():.2f} "
        f"({len(filtered_df[filtered_df['nama_to'] == seri])} data)"
        for seri in urutan_to
    ]

    baris_kategori = [
        f"- {kat_val} ({grp_kat['nama'].nunique()} siswa): Mean={grp_kat['total_utbk'].mean():.2f}"
        for kat_val, grp_kat in filtered_df.groupby("kategori")
    ]

    to_terakhir = urutan_to[-1]
    df_last = filtered_df[filtered_df["nama_to"] == to_terakhir]
    baris_subtes = [
        f"- {label_sub}: TO Akhir ({to_terakhir})={df_last[col_db].mean():.2f} | Semua TO={filtered_df[col_db].mean():.2f}"
        for col_db, label_sub in utbk_labels.items()
        if col_db in filtered_df.columns
    ]

    baris_progres_siswa = []
    for (_, nama_val), grp_s in filtered_df.groupby(["nis", "nama"]):
        grp_sorted = grp_s.copy()
        grp_sorted["_ord"] = grp_sorted["nama_to"].astype(str).map(lambda x: order_map.get(x, 999))
        grp_sorted = grp_sorted.sort_values("_ord")
        jejak = ", ".join(f"{r['nama_to']}={float(r['total_utbk']):.2f}" for _, r in grp_sorted.iterrows())
        baris_progres_siswa.append(f"- {nama_val} (Mean {grp_sorted['total_utbk'].mean():.2f}): {jejak}")

    df_raw_sorted = filtered_df.copy()
    df_raw_sorted["_ord"] = df_raw_sorted["nama_to"].astype(str).map(lambda x: order_map.get(x, 999))
    df_raw_sorted = df_raw_sorted.sort_values(["_ord", "total_utbk"], ascending=[True, False]).head(100)

    baris_mentah = [
        f"{r['nama']}|{r['nama_to']}|PU:{r['utbk_pu']:g},PK:{r['utbk_pk']:g},PPU:{r['utbk_ppu']:g},"
        f"PBM:{r['utbk_pbm']:g},LBI1:{r['utbk_lit_indo_1']:g},LBI2:{r['utbk_lit_indo_2']:g},"
        f"LBE:{r['utbk_lit_ing']:g},PM:{r['utbk_pm']:g}|Komposit:{float(r['total_utbk']):.2f}"
        for _, r in df_raw_sorted.iterrows()
    ]

    konteks_subjek = (
        f"Siswa: {sel_siswa}"
        if sel_siswa != "Semua Siswa"
        else f"Kelas/Kelompok ({filtered_df['nama'].nunique()} siswa, {len(filtered_df)} record)"
    )

    return (
        f"Subjek: {konteks_subjek} | Filter: {sel_kategori} | Target: {target_skor:g}\n"
        f"Statistik (8 Sub-tes): Mean={mean_total:.2f}, Max={max_total:.2f} ({best_rec['nama']} - {best_rec['nama_to']}), "
        f"Min={min_total:.2f} ({worst_rec['nama']} - {worst_rec['nama_to']}), Gap Target={gap_target:+.2f}\n"
        f"Tren TO:\n{chr(10).join(baris_tren)}\n"
        f"Kategori:\n{chr(10).join(baris_kategori)}\n"
        f"Sub-tes (8 Komponen):\n{chr(10).join(baris_subtes)}\n"
        f"Progres Siswa:\n{chr(10).join(baris_progres_siswa)}\n"
        f"Data Record:\n{chr(10).join(baris_mentah)}"
    ).strip()


def _is_fatal_auth_error(err_str: str) -> bool:
    up = err_str.upper()
    return any(
        k in up
        for k in ("API_KEY_INVALID", "API KEY NOT VALID", "PERMISSION_DENIED", "INVALID_ARGUMENT", "401", "403")
    )


def _is_transient_or_fallback_error(err_str: str) -> bool:
    up = err_str.upper()
    return any(
        k in up
        for k in (
            "503",
            "UNAVAILABLE",
            "HIGH DEMAND",
            "OVERLOADED",
            "429",
            "RESOURCE_EXHAUSTED",
            "QUOTA",
            "500",
            "502",
            "504",
            "DEADLINE_EXCEEDED",
            "TIMEOUT",
            "NOT_FOUND",
            "404",
            "NO LONGER AVAILABLE",
            "NOT SUPPORTED",
        )
    )


def _ringkas_kode_error(err_str: str) -> str:
    up = err_str.upper()
    if "503" in up or "UNAVAILABLE" in up or "HIGH DEMAND" in up:
        return "503 Sibuk"
    if "429" in up or "RESOURCE_EXHAUSTED" in up or "QUOTA" in up:
        return "429 Kuota"
    if "404" in up or "NOT_FOUND" in up:
        return "404 Tidak Ada"
    if "504" in up or "TIMEOUT" in up:
        return "504 Timeout"
    return err_str[:80]


def _bangun_prompt_gemini(
    ringkasan_statistik: str,
    sel_siswa: str,
    target_skor: float,
    catatan_tambahan: str = "",
    paksa_laporan_formal: bool = False,
    mode_analisis: str = "fast",
) -> tuple[str, bool]:
    pertanyaan_user = "" if paksa_laporan_formal else catatan_tambahan.strip()
    is_deep = mode_analisis == "deep"

    if pertanyaan_user:
        subjek_konteks = (
            f"siswa **{sel_siswa}**" if sel_siswa != "Semua Siswa" else "kelompok/kelas di dashboard"
        )
        if is_deep:
            prompt = (
                f"Anda adalah Kepala Analis Psikometri UTBK SNBT & Konsultan Strategi Penerimaan PTN ({subjek_konteks}, target **{target_skor:g}**, 8 sub-tes: PU, PK, PPU, PBM, LBI 1, LBI 2, LBE, PM).\n"
                f"Pertanyaan Pengguna: \"{pertanyaan_user}\"\n\n"
                f"Dataset Aktual:\n{ringkasan_statistik}\n\n"
                f"Instruksi Analisis Mendalam:\n"
                f"- Bedah pertanyaan secara komprehensif, mendalam, dan berbasis bukti angka eksak dari dataset.\n"
                f"- Sertakan analisis pola antar seri TO, korelasi kekuatan/kelemahan lintas 8 sub-tes (termasuk perbandingan LBI 1 vs LBI 2 serta kuantitatif PK/PM), identifikasi anomali/fluktuasi, simulasi skenario poin menuju {target_skor:g}, dan rekomendasi taktis terukur.\n"
                f"- Gunakan struktur Markdown yang rapi dengan sub-poin jelas tanpa basa-basi pembuka."
            ).strip()
        else:
            prompt = (
                f"Anda adalah Analis Data UTBK SNBT pada Dashboard Evaluasi UTBK ({subjek_konteks}, target **{target_skor:g}**, 8 komponen sub-tes termasuk LBI 1 & LBI 2).\n"
                f"Pertanyaan Pengguna: \"{pertanyaan_user}\"\n\n"
                f"Dataset Aktual:\n{ringkasan_statistik}\n\n"
                f"Aturan Jawaban:\n"
                f"- Jawab langsung ke inti pertanyaan secara akurat, ringkas, dan terstruktur (Markdown) tanpa basa-basi.\n"
                f"- Gunakan angka dan nama persis dari dataset di atas."
            ).strip()
        return prompt, False

    gaya_bahasa = (
        f"Evaluasi personal untuk **{sel_siswa}**."
        if sel_siswa != "Semua Siswa"
        else "Evaluasi kelas/kelompok untuk pengajar."
    )
    if is_deep:
        prompt = (
            f"Anda adalah Kepala Analis Psikometri UTBK SNBT & Konsultan Akademik Senior (8 komponen sub-tes: PU, PK, PPU, PBM, LBI 1, LBI 2, LBE, PM). {gaya_bahasa}\n\n"
            f"Dataset Aktual:\n{ringkasan_statistik}\n\n"
            f"Susun **Laporan Analisis Mendalam** (Markdown) dengan struktur komprehensif berikut:\n"
            f"1. **Audit Posisi & Stabilitas Skor Terhadap Target ({target_skor:g})**: Analisis gap absolut, tren kenaikan/penurunan antar TO, serta tingkat konsistensi skor.\n"
            f"2. **Diagnostik Mendalam 8 Komponen Sub-tes**: Bedah klaster Kuantitatif (PK, PM), Penalaran & Bacaan (PU, PPU, PBM), dan Literasi Bahasa (LBI 1, LBI 2, LBE)—identifikasi penopang utama dan penghambat terbesar.\n"
            f"3. **Matriks Simulasi Pengejaran Target {target_skor:g}**: Hitung alokasi kenaikan poin per sub-tes yang paling realistis beserta bobot prioritas pengerjaan.\n"
            f"4. **Peta Jalan Strategi Belajar 4 Minggu & Mitigasi Risiko**: Langkah taktis terukur, manajemen waktu sub-tes, dan indikator evaluasi TO berikutnya."
        ).strip()
    else:
        prompt = (
            f"Anda adalah Analis Data UTBK SNBT (8 komponen sub-tes: PU, PK, PPU, PBM, LBI 1, LBI 2, LBE, PM). {gaya_bahasa}\n\n"
            f"Dataset Aktual:\n{ringkasan_statistik}\n\n"
            f"Susun laporan ringkas & tajam (Markdown) berisi:\n"
            f"1. **Ringkasan & Status Target ({target_skor:g})**\n"
            f"2. **Sub-tes Terkuat & Terlemah (dari 8 komponen)**\n"
            f"3. **Simulasi Kenaikan Poin ke {target_skor:g}**\n"
            f"4. **3 Langkah Aksi 2 Minggu ke Depan**"
        ).strip()
    return prompt, True


def _eksekusi_satu_worker_api(
    worker_idx: int,
    slot_type: str,
    slot_label: str,
    api_key: str,
    kandidat_model_worker: list[str],
    prompt: str,
) -> dict:
    """Menjalankan 1 jalur model paralel sesuai perannya (fast / deep / compare)."""
    t_mulai = time.perf_counter()
    log_err: list[str] = []
    last_err = ""

    try:
        client_default = genai.Client(api_key=api_key)
        client_v1beta = genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})
        clients_to_try = [client_default, client_v1beta]
    except Exception as e_cli:
        return {
            "ok": False,
            "worker_idx": worker_idx,
            "slot_type": slot_type,
            "slot_label": slot_label,
            "error": f"Gagal inisialisasi klien: {e_cli}",
            "elapsed_sec": round(time.perf_counter() - t_mulai, 2),
        }

    for m_try in kandidat_model_worker[:8]:
        low_m = m_try.lower()
        prompt_kirim = prompt[:36000] if low_m.startswith("gemma-") else prompt

        if slot_type == "deep":
            if "gemma" in low_m:
                cfg_run = types.GenerateContentConfig(temperature=0.35, max_output_tokens=2600)
            else:
                cfg_run = types.GenerateContentConfig(
                    temperature=0.35,
                    max_output_tokens=2800,
                    thinking_config=types.ThinkingConfig(thinking_budget=2048),
                )
        elif slot_type == "fast":
            if "gemma" in low_m:
                cfg_run = types.GenerateContentConfig(temperature=0.3, max_output_tokens=1100)
            elif "pro" in low_m:
                cfg_run = types.GenerateContentConfig(
                    temperature=0.3,
                    max_output_tokens=1100,
                    thinking_config=types.ThinkingConfig(thinking_budget=128),
                )
            else:
                cfg_run = types.GenerateContentConfig(
                    temperature=0.3,
                    max_output_tokens=1100,
                    thinking_config=types.ThinkingConfig(thinking_budget=0),
                )
        else:
            if "gemma" in low_m:
                cfg_run = types.GenerateContentConfig(temperature=0.45, max_output_tokens=1500)
            elif "pro" in low_m:
                cfg_run = types.GenerateContentConfig(
                    temperature=0.45,
                    max_output_tokens=1500,
                    thinking_config=types.ThinkingConfig(thinking_budget=256),
                )
            else:
                cfg_run = types.GenerateContentConfig(
                    temperature=0.45,
                    max_output_tokens=1500,
                    thinking_config=types.ThinkingConfig(thinking_budget=0),
                )

        for cli in clients_to_try:
            try:
                response = cli.models.generate_content(
                    model=m_try, contents=prompt_kirim, config=cfg_run
                )
                if response and response.text:
                    durasi = round(time.perf_counter() - t_mulai, 2)
                    return {
                        "ok": True,
                        "worker_idx": worker_idx,
                        "slot_type": slot_type,
                        "slot_label": slot_label,
                        "model": m_try,
                        "text": response.text.strip(),
                        "elapsed_sec": durasi,
                    }
            except Exception as err_m:
                last_err = str(err_m)
                if _is_fatal_auth_error(last_err):
                    return {
                        "ok": False,
                        "worker_idx": worker_idx,
                        "slot_type": slot_type,
                        "slot_label": slot_label,
                        "error": f"Autentikasi bermasalah: {last_err}",
                        "elapsed_sec": round(time.perf_counter() - t_mulai, 2),
                    }
                if "thinking" in last_err.lower() or "budget" in last_err.lower():
                    try:
                        max_tok_fb = 2600 if slot_type == "deep" else 1400
                        cfg_plain = types.GenerateContentConfig(temperature=0.4, max_output_tokens=max_tok_fb)
                        response = cli.models.generate_content(
                            model=m_try, contents=prompt_kirim, config=cfg_plain
                        )
                        if response and response.text:
                            durasi = round(time.perf_counter() - t_mulai, 2)
                            return {
                                "ok": True,
                                "worker_idx": worker_idx,
                                "slot_type": slot_type,
                                "slot_label": slot_label,
                                "model": m_try,
                                "text": response.text.strip(),
                                "elapsed_sec": durasi,
                            }
                    except Exception as err_plain:
                        last_err = str(err_plain)

                if "404" in last_err.upper() or "NOT_FOUND" in last_err.upper():
                    continue
                break

        if _is_transient_or_fallback_error(last_err):
            log_err.append(f"{m_try} ({_ringkas_kode_error(last_err)})")
            continue
        return {
            "ok": False,
            "worker_idx": worker_idx,
            "slot_type": slot_type,
            "slot_label": slot_label,
            "error": f"{m_try}: {last_err}",
            "elapsed_sec": round(time.perf_counter() - t_mulai, 2),
        }

    ringkas = ", ".join(log_err) if log_err else last_err
    return {
        "ok": False,
        "worker_idx": worker_idx,
        "slot_type": slot_type,
        "slot_label": slot_label,
        "error": f"Gagal menemukan model aktif ({ringkas})",
        "elapsed_sec": round(time.perf_counter() - t_mulai, 2),
    }


def generate_analisis_gemini_parallel(
    filtered_df: pd.DataFrame,
    utbk_labels: dict[str, str],
    sel_siswa: str,
    sel_kategori: str,
    target_skor: float,
    catatan_tambahan: str = "",
    model_name: str = "",
    paksa_laporan_formal: bool = False,
    bypass_cache: bool = False,
) -> dict:
    """
    Menjalankan 5 jalur model sekaligus secara paralel:
    - Jalur #1 (fast): Jawaban Tercepat (thinking_budget=0)
    - Jalur #2 (deep): Analisis Mendalam (deep reasoning + prompt komprehensif)
    - Jalur #3, #4, #5 (compare_1..3): 3 model berbeda untuk slide perbandingan di samping
    """
    t0_total = time.perf_counter()
    pertanyaan_bersih = "" if paksa_laporan_formal else catatan_tambahan.strip()
    is_formal = not bool(pertanyaan_bersih)

    data_fp = buat_fingerprint_dataset(filtered_df)
    cache_key = buat_cache_key_ai(
        data_fp=data_fp + "_v5_5models",
        sel_siswa=sel_siswa,
        sel_kategori=sel_kategori,
        target_skor=target_skor,
        pertanyaan=pertanyaan_bersih,
        is_formal=is_formal,
    )

    if not bypass_cache:
        cached_payload, cache_source = ambil_cache_ai(cache_key)
        if cached_payload and cached_payload.get("responses"):
            return {
                "ok": True,
                "from_cache": True,
                "cache_source": cache_source,
                "cache_key": cache_key,
                "created_at": cached_payload.get("created_at", "-"),
                "responses": cached_payload["responses"],
                "total_elapsed_sec": round(time.perf_counter() - t0_total, 3),
                "is_formal": is_formal,
                "pertanyaan": pertanyaan_bersih,
                "error": None,
            }

    all_keys = get_all_gemini_api_keys()
    if not all_keys:
        return {
            "ok": False,
            "from_cache": False,
            "error": "API Key Gemini belum diatur. Silakan isi minimal 1 (atau hingga 3) API Key di menu Admin (Kelola Akun User).",
            "responses": [],
        }

    ringkasan_stat = ringkas_data_untuk_gemini(
        filtered_df=filtered_df,
        utbk_labels=utbk_labels,
        sel_siswa=sel_siswa,
        sel_kategori=sel_kategori,
        target_skor=target_skor,
    )
    prompt_cepat, is_formal = _bangun_prompt_gemini(
        ringkasan_statistik=ringkasan_stat,
        sel_siswa=sel_siswa,
        target_skor=target_skor,
        catatan_tambahan=catatan_tambahan,
        paksa_laporan_formal=paksa_laporan_formal,
        mode_analisis="fast",
    )
    prompt_mendalam, _ = _bangun_prompt_gemini(
        ringkasan_statistik=ringkasan_stat,
        sel_siswa=sel_siswa,
        target_skor=target_skor,
        catatan_tambahan=catatan_tambahan,
        paksa_laporan_formal=paksa_laporan_formal,
        mode_analisis="deep",
    )

    daftar_aktif, _ = get_daftar_model_gemini_tersedia()
    pool_semua: list[str] = []
    for m in ([model_name.strip()] if model_name and model_name.strip() else []) + daftar_aktif + GEMINI_MODEL_OPTIONS:
        if m and m.lower() not in MODEL_KUOTA_NOL and m not in pool_semua:
            pool_semua.append(m)
    if not pool_semua:
        pool_semua = GEMINI_MODEL_OPTIONS.copy()

    model_cepat_pool = [m for m in pool_semua if "pro" not in m.lower()] or pool_semua
    model_pro_pool = [m for m in pool_semua if "pro" in m.lower()]
    model_deep_pool = model_pro_pool + [m for m in pool_semua if m not in model_pro_pool]

    # Susun 5 jalur kerja paralel dengan model utama yang bervariasi
    def _ambil_key_ke(i: int) -> tuple[str, str]:
        lbl_k, val_k = all_keys[i % len(all_keys)]
        return lbl_k, val_k

    # 1. Jalur Tercepat
    k_lbl_1, k_val_1 = _ambil_key_ke(0)
    m_fast_list = model_cepat_pool

    # 2. Jalur Analisis Mendalam
    k_lbl_2, k_val_2 = _ambil_key_ke(1)
    m_deep_list = model_deep_pool

    # 3-5. Tiga Jalur Pembanding (rotasi model berbeda agar perbandingan kaya)
    compare_specs: list[tuple[int, str, str, str, list[str]]] = []
    for c_idx in range(3):
        w_num = c_idx + 3
        k_lbl_c, k_val_c = _ambil_key_ke(c_idx + 2)
        shift = (c_idx + 1) % len(pool_semua)
        m_comp_list = pool_semua[shift:] + pool_semua[:shift]
        compare_specs.append(
            (w_num, f"compare_{c_idx + 1}", f"Pembanding #{c_idx + 1} ({k_lbl_c})", k_val_c, m_comp_list)
        )

    worker_jobs = [
        (1, "fast", f"⚡ Tercepat ({k_lbl_1})", k_val_1, m_fast_list, prompt_cepat),
        (2, "deep", f"🧠 Analisis Mendalam ({k_lbl_2})", k_val_2, m_deep_list, prompt_mendalam),
        *[
            (w_i, s_t, s_l, k_v, m_l, prompt_cepat)
            for (w_i, s_t, s_l, k_v, m_l) in compare_specs
        ],
    ]

    hasil_sukses: list[dict] = []
    gagal_list: list[dict] = []

    with ThreadPoolExecutor(max_workers=MAX_PARALLEL_MODELS) as executor:
        futures = [
            executor.submit(
                _eksekusi_satu_worker_api,
                w_idx,
                s_type,
                s_lbl,
                k_val,
                m_list,
                p_txt,
            )
            for (w_idx, s_type, s_lbl, k_val, m_list, p_txt) in worker_jobs
        ]
        for fut in as_completed(futures, timeout=45):
            try:
                res = fut.result()
                if res.get("ok"):
                    hasil_sukses.append(res)
                else:
                    gagal_list.append(res)
            except Exception as e_fut:
                gagal_list.append({"slot_label": "Worker", "error": str(e_fut)})

    if not hasil_sukses:
        err_msgs = "; ".join(f"[{g['slot_label']}] {g['error']}" for g in gagal_list)
        return {
            "ok": False,
            "from_cache": False,
            "error": f"Seluruh {len(worker_jobs)} model paralel gagal merespons: {err_msgs}",
            "responses": [],
        }

    # Urutkan konsisten: fast -> deep -> compare_1 -> compare_2 -> compare_3
    urutan_slot = {"fast": 0, "deep": 1, "compare_1": 2, "compare_2": 3, "compare_3": 4}
    hasil_sukses.sort(key=lambda x: (urutan_slot.get(x.get("slot_type", ""), 9), x.get("elapsed_sec", 99.0)))

    # Pastikan selalu ada slot 'fast' dan 'deep' bahkan jika worker aslinya gagal (fallback dari hasil tercepat/terpanjang)
    ada_fast = any(r.get("slot_type") == "fast" for r in hasil_sukses)
    if not ada_fast and hasil_sukses:
        tercepat_fb = min(hasil_sukses, key=lambda x: x.get("elapsed_sec", 99.0))
        tercepat_fb["slot_type"] = "fast"

    ada_deep = any(r.get("slot_type") == "deep" for r in hasil_sukses)
    if not ada_deep and len(hasil_sukses) >= 2:
        kandidat_non_fast = [r for r in hasil_sukses if r.get("slot_type") != "fast"]
        terpanjang_fb = max(kandidat_non_fast, key=lambda x: len(x.get("text", "")))
        terpanjang_fb["slot_type"] = "deep"

    for idx_r, item_r in enumerate(hasil_sukses, start=1):
        item_r["rank"] = idx_r

    subjek_simpan = (
        f"{sel_siswa} ({sel_kategori})" if sel_siswa != "Semua Siswa" else f"Semua Siswa ({sel_kategori})"
    )
    simpan_cache_ai(
        cache_key=cache_key,
        data_fp=data_fp,
        subjek=subjek_simpan,
        target_skor=target_skor,
        pertanyaan=pertanyaan_bersih,
        is_formal=is_formal,
        responses=hasil_sukses,
    )

    return {
        "ok": True,
        "from_cache": False,
        "cache_source": "live_parallel_5",
        "cache_key": cache_key,
        "created_at": datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
        "responses": hasil_sukses,
        "failed_workers": gagal_list,
        "total_workers": len(worker_jobs),
        "total_elapsed_sec": round(time.perf_counter() - t0_total, 2),
        "is_formal": is_formal,
        "pertanyaan": pertanyaan_bersih,
        "error": None,
    }

# ==============================================================================
# 9. RENDER HALAMAN ANTARMUKA (8 SUB-TES, PIE CHART & 5-MODEL AI SLIDE)
# ==============================================================================
def render_sidebar(df_all: pd.DataFrame) -> str:
    with st.sidebar:
        st.markdown("### 📊 Evaluasi UTBK SNBT")
        st.caption("8 Komponen Sub-tes (LBI 1 & LBI 2 Terpisah)")

        is_logged = bool(st.session_state.get("logged_in", False))
        role = str(st.session_state.get("role", "pelihat"))
        email_user = str(st.session_state.get("email", ""))

        if is_logged:
            badge_role = "🛡️ Admin" if role == "admin" else "👁️ Pelihat"
            st.success(f"**{email_user}** ({badge_role})")
            if st.button("🚪 Keluar (Logout)", use_container_width=True):
                logout_user()
        else:
            with st.expander("🔐 Login Admin / Pengelola", expanded=False):
                with st.form("form_login_sidebar", clear_on_submit=False):
                    in_email = st.text_input("Email / ID Pengguna", placeholder="fawwaz.i.azzaka")
                    in_pw = st.text_input("Password", type="password", placeholder="••••••••")
                    sub_login = st.form_submit_button("Masuk", use_container_width=True)
                    if sub_login:
                        login_user(in_email, in_pw)

        st.divider()

        menu_opsi = ["📊 Dashboard Analisis UTBK"]
        if is_logged and role == "admin":
            menu_opsi.extend(
                [
                    "➕ Tambah & Sync Data TO (Admin)",
                    "✏️ Edit & Kelola Data (Admin)",
                    "👥 Kelola Akun & 3 API Slot (Admin)",
                ]
            )

        halaman_aktif = st.radio("Navigasi Menu", options=menu_opsi, label_visibility="collapsed")

        st.divider()

        sync_aktif = get_setting("gsheet_sync_enabled", "0") == "1"
        if sync_aktif:
            last_sync = get_setting("gsheet_last_sync_time", "-")
            st.markdown('<span class="sync-pill-active">● Auto-Sync Google Sheets Aktif</span>', unsafe_allow_html=True)
            st.caption(f"Sync terakhir: {last_sync}")
            if st.button("🔄 Sinkronkan Sekarang", use_container_width=True):
                with st.spinner("Menyinkronkan Google Sheets..."):
                    res_s = jalankan_sinkronisasi_link(force=True)
                if res_s.get("ok"):
                    st.success(res_s.get("msg", "Tersinkron!"))
                    st.rerun()
                else:
                    st.error(res_s.get("msg", "Gagal sinkron."))

        jml_siswa = int(df_all["nama"].nunique()) if not df_all.empty else 0
        jml_rec = int(len(df_all))
        jml_keys = len(get_all_gemini_api_keys())
        st.caption(f"📁 **{jml_siswa}** Siswa • **{jml_rec}** Record TO • **{jml_keys}/3** API Key")

    return halaman_aktif


def render_dashboard_page(df_all: pd.DataFrame) -> None:
    sync_aktif = get_setting("gsheet_sync_enabled", "0") == "1"
    pill_html = (
        '<span class="sync-pill-active" style="margin-left:8px;">● Auto-Sync Aktif</span>'
        if sync_aktif
        else ""
    )
    st.markdown(
        f"""
        <div class="dashboard-header">
            <div class="dashboard-title">📊 Dashboard Analisis & Evaluasi Nilai UTBK {pill_html}</div>
            <p class="dashboard-subtitle">
                Pemantauan komprehensif 8 sub-tes UTBK (PU, PK, PPU, PBM, LBI 1, LBI 2, LBE, PM), proyeksi target, dan 5-model AI paralel.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if df_all.empty:
        st.markdown(
            """
            <div class="empty-state-box">
                <div class="empty-state-title">Belum Ada Data Nilai Try Out UTBK</div>
                <div class="empty-state-desc">
                    Silakan login sebagai <strong>Admin</strong> melalui panel kiri, lalu unggah file Excel/CSV,
                    hubungkan tautan Google Sheets, atau input data secara manual.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    # Baris Filter Utama
    f1, f2, f3, f4, f5 = st.columns([1.15, 1.35, 1.05, 0.95, 1.25])
    with f1:
        opsi_kat = ["Semua Kategori"] + sorted(df_all["kategori"].dropna().unique().tolist())
        sel_kategori = st.selectbox("Kategori Peserta", opsi_kat)
    df_step1 = df_all if sel_kategori == "Semua Kategori" else df_all[df_all["kategori"] == sel_kategori]

    with f2:
        opsi_siswa = ["Semua Siswa"] + sorted(df_step1["nama"].dropna().unique().tolist())
        sel_siswa = st.selectbox("Nama Siswa", opsi_siswa)
    df_step2 = df_step1 if sel_siswa == "Semua Siswa" else df_step1[df_step1["nama"] == sel_siswa]

    with f3:
        opsi_nis = ["Semua NIS"] + sorted(df_step2["nis"].dropna().unique().tolist())
        sel_nis = st.selectbox("NIS / ID Siswa", opsi_nis)
    filtered_df = df_step2 if sel_nis == "Semua NIS" else df_step2[df_step2["nis"] == sel_nis]

    with f4:
        target_skor = float(
            st.number_input("Target Skor UTBK", min_value=300.0, max_value=1000.0, value=750.0, step=10.0)
        )
    with f5:
        mode_skala = st.selectbox(
            "Skala Sumbu Y Grafik",
            ["Dinamis (Fokus Rentang Nilai)", "Penuh (0 - 1000)"],
        )

    if filtered_df.empty:
        st.warning("Tidak ada data yang cocok dengan kombinasi filter saat ini.")
        return

    # Hitung Metrik Utama
    mean_skor = float(filtered_df["total_utbk"].mean())
    median_skor = float(filtered_df["total_utbk"].median())
    idx_max = filtered_df["total_utbk"].idxmax()
    idx_min = filtered_df["total_utbk"].idxmin()
    rec_max = filtered_df.loc[idx_max]
    rec_min = filtered_df.loc[idx_min]
    gap_target = mean_skor - target_skor
    kat_dom = filtered_df["total_utbk"].apply(kategorikan_skor).mode().iloc[0]

    # 4 Kartu KPI
    k1, k2, k3, k4 = st.columns(4)
    warna_gap = "#059669" if gap_target >= 0 else "#D97706"
    teks_gap = (
        f"Melampaui target +{gap_target:.2f} poin"
        if gap_target >= 0
        else f"Kurang {abs(gap_target):.2f} ke target {target_skor:g}"
    )
    with k1:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">RATA-RATA SKOR UTBK</div>
                <div class="kpi-value">{mean_skor:.2f}</div>
                <div class="kpi-sub" style="color:{warna_gap};">{teks_gap}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">SKOR TERTINGGI</div>
                <div class="kpi-value">{float(rec_max['total_utbk']):.2f}</div>
                <div class="kpi-sub">{html.escape(str(rec_max['nama']))} ({html.escape(str(rec_max['nama_to']))})</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">NILAI TENGAH (MEDIAN)</div>
                <div class="kpi-value">{median_skor:.2f}</div>
                <div class="kpi-sub">{len(filtered_df)} record • {filtered_df['nama'].nunique()} siswa</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">SKOR TERENDAH</div>
                <div class="kpi-value">{float(rec_min['total_utbk']):.2f}</div>
                <div class="kpi-sub">Kategori dominan: {html.escape(str(kat_dom))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Progress Bar Menuju Target
    pct_target = min(100.0, max(0.0, (mean_skor / target_skor) * 100.0)) if target_skor > 0 else 0.0
    fill_color = "#059669" if pct_target >= 100.0 else ("#0284C7" if pct_target >= 80.0 else "#F59E0B")
    st.markdown(
        f"""
        <div class="target-progress-wrap">
            <div style="display:flex;justify-content:space-between;font-size:0.82rem;font-weight:700;color:#1E293B;">
                <span>🎯 Progress menuju target {target_skor:g}: {pct_target:.1f}%</span>
                <span style="color:{fill_color};">{mean_skor:.2f} / {target_skor:g}</span>
            </div>
            <div class="target-progress-track">
                <div class="target-progress-fill" style="width:{pct_target:.1f}%;background:{fill_color};"></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_zone_legend_bar()

    # Tab Utama Dashboard
    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "📈 Perkembangan Antar TO",
            "⚖️ Perbandingan Antar TO & Proyeksi Target",
            "🤖 Analisis Cerdas 5-Model AI (Cepat, Mendalam & Pembanding)",
            "📋 Data Lengkap & Ekspor PDF",
        ]
    )

    # --------------------------------------------------------------------------
    # TAB 1: PERKEMBANGAN ANTAR TO
    # --------------------------------------------------------------------------
    with tab1:
        is_individu = sel_siswa != "Semua Siswa" or filtered_df["nama"].nunique() == 1
        st.markdown("#### Tren Skor Komposit Antar Seri Try Out")
        fig_tren = buat_grafik_tren_to(
            filtered_df, target_skor=target_skor, mode_skala=mode_skala, is_individu=is_individu
        )
        st.plotly_chart(fig_tren, use_container_width=True)

        st.markdown("#### Dinamika Perkembangan 8 Sub-tes (Termasuk LBI 1 & LBI 2)")
        fig_sub = buat_grafik_tren_8_subtes(filtered_df, mode_skala=mode_skala)
        st.plotly_chart(fig_sub, use_container_width=True)

        st.markdown("#### Ringkasan Statistik per Seri Try Out")
        urutan_to = urutkan_seri_to(filtered_df)
        rows_seri = []
        prev_mean: float | None = None
        for seri in urutan_to:
            sub_s = filtered_df[filtered_df["nama_to"] == seri]
            m_val = float(sub_s["total_utbk"].mean())
            delta_str = "-" if prev_mean is None else f"{(m_val - prev_mean):+.2f}"
            prev_mean = m_val
            rows_seri.append(
                {
                    "Seri TO": seri,
                    "Peserta": int(sub_s["nama"].nunique()),
                    "Rata2 Komposit": round(m_val, 2),
                    "Perubahan": delta_str,
                    "PU": round(float(sub_s["utbk_pu"].mean()), 1),
                    "PK": round(float(sub_s["utbk_pk"].mean()), 1),
                    "PPU": round(float(sub_s["utbk_ppu"].mean()), 1),
                    "PBM": round(float(sub_s["utbk_pbm"].mean()), 1),
                    "LBI 1": round(float(sub_s["utbk_lit_indo_1"].mean()), 1),
                    "LBI 2": round(float(sub_s["utbk_lit_indo_2"].mean()), 1),
                    "LBE": round(float(sub_s["utbk_lit_ing"].mean()), 1),
                    "PM": round(float(sub_s["utbk_pm"].mean()), 1),
                }
            )
        render_tabel_tanpa_garis(
            pd.DataFrame(rows_seri),
            accent_cols=["Seri TO", "Rata2 Komposit"],
            right_cols=["Peserta", "Rata2 Komposit", "Perubahan", "PU", "PK", "PPU", "PBM", "LBI 1", "LBI 2", "LBE", "PM"],
        )

    # --------------------------------------------------------------------------
    # TAB 2: PERBANDINGAN ANTAR TO, PIE CHART & PROYEKSI TARGET
    # --------------------------------------------------------------------------
    with tab2:
        c_rad, c_bar = st.columns([1.0, 1.35])
        with c_rad:
            st.markdown("#### Peta Keseimbangan 8 Sub-tes (Radar)")
            st.plotly_chart(buat_grafik_radar_subtes(filtered_df, target_skor), use_container_width=True)
        with c_bar:
            st.markdown("#### Perbandingan Rata-rata Semua TO vs TO Terakhir")
            st.plotly_chart(buat_grafik_bar_subtes(filtered_df, target_skor), use_container_width=True)

        st.markdown("#### Analisis Gap & Prioritas Peningkatan 8 Sub-tes Menuju Target")
        urutan_to = urutkan_seri_to(filtered_df)
        to_awal = urutan_to[0] if urutan_to else ""
        to_akhir = urutan_to[-1] if urutan_to else ""
        df_first = filtered_df[filtered_df["nama_to"] == to_awal]
        df_last = filtered_df[filtered_df["nama_to"] == to_akhir]

        rows_gap = []
        for col_db, lbl_sub in UTBK_LABELS.items():
            v_awal = float(df_first[col_db].mean())
            v_akhir = float(df_last[col_db].mean())
            v_all = float(filtered_df[col_db].mean())
            gap_v = v_akhir - target_skor
            rows_gap.append(
                {
                    "Komponen Sub-tes": lbl_sub,
                    f"TO Awal ({to_awal})": round(v_awal, 2),
                    f"TO Akhir ({to_akhir})": round(v_akhir, 2),
                    "Tren Awal->Akhir": f"{(v_akhir - v_awal):+.2f}",
                    "Rata2 Semua TO": round(v_all, 2),
                    "Selisih ke Target": f"{gap_v:+.2f}",
                    "Kategori Terakhir": kategorikan_skor(v_akhir),
                }
            )
        render_tabel_tanpa_garis(
            pd.DataFrame(rows_gap),
            accent_cols=["Komponen Sub-tes", f"TO Akhir ({to_akhir})"],
            right_cols=[
                f"TO Awal ({to_awal})",
                f"TO Akhir ({to_akhir})",
                "Tren Awal->Akhir",
                "Rata2 Semua TO",
                "Selisih ke Target",
            ],
        )

        st.markdown("---")
        c_dist, c_rank = st.columns([1.0, 1.3])
        with c_dist:
            mode_pie = st.selectbox(
                "Jenis Pie Chart",
                ["Distribusi Kategori Skor Komposit", "Proporsi Kontribusi 8 Sub-tes"],
                label_visibility="collapsed",
            )
            st.markdown(f"#### {mode_pie}")
            if mode_pie == "Distribusi Kategori Skor Komposit":
                st.plotly_chart(buat_grafik_distribusi_kategori(filtered_df), use_container_width=True)
            else:
                st.plotly_chart(buat_grafik_pie_subtes(filtered_df), use_container_width=True)

        with c_rank:
            st.markdown("#### Peringkat & Rata-rata Komposit per Siswa")
            order_map = {str(s): i for i, s in enumerate(urutan_to)}
            rank_rows = []
            for (nis_v, nama_v), grp_s in filtered_df.groupby(["nis", "nama"]):
                gs = grp_s.copy()
                gs["_o"] = gs["nama_to"].astype(str).map(lambda x: order_map.get(x, 999))
                gs = gs.sort_values("_o")
                v_start = float(gs.iloc[0]["total_utbk"])
                v_end = float(gs.iloc[-1]["total_utbk"])
                rank_rows.append(
                    {
                        "Nama Siswa": nama_v,
                        "Jumlah TO": int(len(gs)),
                        "Rata2 Komposit": round(float(gs["total_utbk"].mean()), 2),
                        "Skor Tertinggi": round(float(gs["total_utbk"].max()), 2),
                        "TO Terakhir": round(v_end, 2),
                        "Progres": f"{(v_end - v_start):+.2f}",
                    }
                )
            df_rank = pd.DataFrame(rank_rows).sort_values("Rata2 Komposit", ascending=False).reset_index(drop=True)
            df_rank.insert(0, "Peringkat", range(1, len(df_rank) + 1))
            render_tabel_tanpa_garis(
                df_rank,
                accent_cols=["Nama Siswa", "Rata2 Komposit"],
                right_cols=["Peringkat", "Jumlah TO", "Rata2 Komposit", "Skor Tertinggi", "TO Terakhir", "Progres"],
            )

    # --------------------------------------------------------------------------
    # TAB 3: ANALISIS CERDAS 5-MODEL PARALEL (1 TERCEPAT + 1 MENDALAM + 3 SLIDE)
    # --------------------------------------------------------------------------
    with tab3:
        all_keys = get_all_gemini_api_keys()
        st.markdown("### 🤖 Asisten Cerdas UTBK (5 Model Paralel: Tercepat, Mendalam & 3 Slide Pembanding)")
        st.caption(
            f"Menjalankan **5 jalur model AI sekaligus** ({len(all_keys)} API Key aktif) dengan penyimpanan **Memori Instan**: "
            f"**1 Jawaban Tercepat** (ringkas), **1 Analisis Mendalam** (deep reasoning komprehensif), dan **3 Model Pembanding** di slide samping."
        )

        daftar_model, err_model = get_daftar_model_gemini_tersedia()
        if err_model and not all_keys:
            st.warning(f"⚠️ {err_model}")

        col_q, col_m = st.columns([2.2, 1.0])
        with col_q:
            pertanyaan_ai = st.text_input(
                "Tanya Apa Saja / Fokus Analisis (Kosongkan = Laporan Evaluasi Lengkap)",
                placeholder="Contoh: bedah perbandingan LBI 1, LBI 2, dan strategi menaikkan skor ke 750",
                key="input_pertanyaan_ai",
            )
        with col_m:
            model_pilihan = st.selectbox("Model Gemini Prioritas", options=daftar_model, index=0)

        b1, b2, _ = st.columns([1.3, 1.2, 1.1])
        klik_cepat = b1.button("⚡ Jalankan 5 Model AI (Memori / Paralel)", type="primary", use_container_width=True)
        klik_paksa = b2.button("🚀 Paksa Generate 5 Model Baru", use_container_width=True)

        if klik_cepat or klik_paksa:
            with st.spinner("Menjalankan 5 model AI secara paralel (Tercepat + Analisis Mendalam + 3 Pembanding)..."):
                hasil_ai = generate_analisis_gemini_parallel(
                    filtered_df=filtered_df,
                    utbk_labels=UTBK_LABELS,
                    sel_siswa=sel_siswa,
                    sel_kategori=sel_kategori,
                    target_skor=target_skor,
                    catatan_tambahan=pertanyaan_ai,
                    model_name=model_pilihan,
                    paksa_laporan_formal=(not bool(pertanyaan_ai.strip())),
                    bypass_cache=bool(klik_paksa),
                )
            st.session_state["last_ai_result"] = hasil_ai

        hasil_tampil = st.session_state.get("last_ai_result")
        if hasil_tampil:
            if not hasil_tampil.get("ok"):
                st.error(f"❌ {hasil_tampil.get('error', 'Terjadi kesalahan saat memanggil Gemini AI.')}")
            else:
                resps = hasil_tampil.get("responses", [])
                dur_tot = hasil_tampil.get("total_elapsed_sec", 0.0)

                if hasil_tampil.get("from_cache"):
                    src_lbl = "Memori RAM" if hasil_tampil.get("cache_source") == "memory_ram" else "Memori Database"
                    st.markdown(
                        f'<div class="ai-memory-badge">⚡ Instan dari {src_lbl} ({dur_tot} detik) • '
                        f'Disimpan: {html.escape(str(hasil_tampil.get("created_at", "-")))} • '
                        f'{len(resps)} Model Tersedia</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f'<div class="ai-speed-badge">🏁 Selesai menjalankan {len(resps)}/{hasil_tampil.get("total_workers", 5)} '
                        f'model paralel dalam {dur_tot} detik!</div>',
                        unsafe_allow_html=True,
                    )

                # Pisahkan slot: 1 Tercepat, 1 Analisis Mendalam, dan 3 Pembanding untuk slide samping
                resp_fast = next((r for r in resps if r.get("slot_type") == "fast"), resps[0] if resps else None)
                resp_deep = next(
                    (r for r in resps if r.get("slot_type") == "deep" and r is not resp_fast),
                    next((r for r in resps if r is not resp_fast), None),
                )
                resp_compares = [r for r in resps if r is not resp_fast and r is not resp_deep]

                col_utama, col_slide = st.columns([1.55, 1.05], gap="medium")

                # PANEL UTAMA KIRI: 1 Tercepat + 1 Analisis Mendalam
                with col_utama:
                    if resp_fast:
                        with st.container(border=True):
                            st.markdown(
                                f"#### ⚡ 1. Jawaban Tercepat "
                                f"<span style='font-size:0.78rem;color:#0284C7;font-weight:600;'>"
                                f"({html.escape(str(resp_fast.get('model', '-')))} • {resp_fast.get('elapsed_sec')}s)</span>",
                                unsafe_allow_html=True,
                            )
                            st.markdown(resp_fast.get("text", ""))

                    if resp_deep:
                        with st.container(border=True):
                            st.markdown(
                                f"#### 🧠 2. Analisis Mendalam (Deep Reasoning) "
                                f"<span style='font-size:0.78rem;color:#059669;font-weight:600;'>"
                                f"({html.escape(str(resp_deep.get('model', '-')))} • {resp_deep.get('elapsed_sec')}s)</span>",
                                unsafe_allow_html=True,
                            )
                            st.markdown(resp_deep.get("text", ""))

                # SLIDE SAMPING KANAN: 3 Jawaban Pembanding Lainnya
                with col_slide:
                    with st.container(border=True):
                        st.markdown("#### 🗂️ Slide Perbandingan (3 Model Lain)")
                        if not resp_compares:
                            st.info("Tidak ada respons model pembanding tambahan pada sesi ini.")
                        else:
                            slide_titles = [
                                f"Slide {i + 1} • {r.get('model')} ({r.get('elapsed_sec')}s)"
                                for i, r in enumerate(resp_compares)
                            ]
                            slide_tabs = st.tabs(slide_titles)
                            for i, s_tab in enumerate(slide_tabs):
                                with s_tab:
                                    r_cmp = resp_compares[i]
                                    st.caption(
                                        f"Jalur: **{r_cmp.get('slot_label', '-')}** • "
                                        f"Model: `{r_cmp.get('model', '-')}` • "
                                        f"Waktu: **{r_cmp.get('elapsed_sec')} detik**"
                                    )
                                    st.markdown(r_cmp.get("text", ""))

        with st.expander("🧠 Riwayat Memori Jawaban AI Tersimpan", expanded=False):
            riwayat_list = ambil_riwayat_memori_ai(limit=12)
            if not riwayat_list:
                st.caption("Belum ada jawaban AI yang tersimpan di memori.")
            else:
                for idx_h, item_h in enumerate(riwayat_list):
                    judul_q = item_h["pertanyaan"] if item_h["pertanyaan"] else "[Laporan Evaluasi Lengkap]"
                    st.markdown(
                        f"**{idx_h + 1}. {html.escape(item_h['subjek'])}** — _{html.escape(judul_q)}_ "
                        f"(`{item_h['created_at']}` • {len(item_h['responses'])} model)"
                    )
                    st.markdown(item_h["responses"][0].get("text", ""))
                    if idx_h < len(riwayat_list) - 1:
                        st.divider()

    # --------------------------------------------------------------------------
    # TAB 4: DATA LENGKAP & EKSPOR PDF
    # --------------------------------------------------------------------------
    with tab4:
        st.markdown("#### Tabel Rincian Nilai Lengkap (8 Komponen Sub-tes)")
        urutan_to = urutkan_seri_to(filtered_df)
        order_map = {str(s): i for i, s in enumerate(urutan_to)}
        df_disp = filtered_df.copy()
        df_disp["_o"] = df_disp["nama_to"].astype(str).map(lambda x: order_map.get(x, 999))
        df_disp = df_disp.sort_values(["nama", "_o"]).reset_index(drop=True)

        df_tabel = df_disp[
            [
                "nis",
                "nama",
                "kategori",
                "nama_to",
                "utbk_pu",
                "utbk_pk",
                "utbk_ppu",
                "utbk_pbm",
                "utbk_lit_indo_1",
                "utbk_lit_indo_2",
                "utbk_lit_ing",
                "utbk_pm",
                "total_utbk",
            ]
        ].copy()
        df_tabel.columns = [
            "NIS",
            "Nama Siswa",
            "Kategori",
            "Seri TO",
            "PU",
            "PK",
            "PPU",
            "PBM",
            "LBI 1",
            "LBI 2",
            "LBE",
            "PM",
            "Komposit",
        ]
        render_tabel_tanpa_garis(
            df_tabel,
            accent_cols=["Nama Siswa", "Komposit"],
            muted_cols=["NIS"],
            right_cols=["PU", "PK", "PPU", "PBM", "LBI 1", "LBI 2", "LBE", "PM", "Komposit"],
            max_height_px=440,
        )

        st.markdown("---")
        c_dl1, c_dl2 = st.columns(2)
        with c_dl1:
            buf_xlsx = io.BytesIO()
            with pd.ExcelWriter(buf_xlsx, engine="openpyxl") as writer:
                df_tabel.to_excel(writer, index=False, sheet_name="Rekap_Nilai_UTBK_8Subtes")
            buf_xlsx.seek(0)
            st.download_button(
                label="📥 Unduh Data Excel (.xlsx)",
                data=buf_xlsx.getvalue(),
                file_name=f"Rekap_UTBK_{sel_siswa.replace(' ', '_')}_{date.today()}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )

        with c_dl2:
            ringkasan_ai_pdf = ""
            last_ai = st.session_state.get("last_ai_result")
            if last_ai and last_ai.get("ok") and last_ai.get("responses"):
                resps_pdf = last_ai["responses"]
                deep_pdf = next((r for r in resps_pdf if r.get("slot_type") == "deep"), resps_pdf[0])
                ringkasan_ai_pdf = str(deep_pdf.get("text", ""))
            pdf_bytes = generate_laporan_utbk_pdf(
                filtered_df=filtered_df,
                sel_siswa=sel_siswa,
                sel_kategori=sel_kategori,
                target_skor=target_skor,
                ringkasan_ai=ringkasan_ai_pdf,
            )
            st.download_button(
                label="📄 Unduh Laporan Evaluasi Resmi (.pdf)",
                data=pdf_bytes,
                file_name=f"Laporan_UTBK_{sel_siswa.replace(' ', '_')}_{date.today()}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )


def render_tambah_data_page(df_all: pd.DataFrame) -> None:
    if not st.session_state.get("logged_in") or st.session_state.get("role") != "admin":
        st.error("⛔ Halaman ini khusus untuk Administrator.")
        return

    st.markdown(
        """
        <div class="dashboard-header">
            <div class="dashboard-title">➕ Tambah & Sinkronisasi Data Try Out UTBK</div>
            <p class="dashboard-subtitle">
                Mendukung struktur 8 sub-tes (PU, PK, PPU, PBM, LBI 1, LBI 2, LBE, PM) baik format multi-sheet per siswa maupun tabel datar.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_sync, tab_upload, tab_manual = st.tabs(
        [
            "🔗 Auto-Sync Google Sheets (Real-Time)",
            "📤 Upload Excel / CSV (Batch)",
            "✍️ Input Manual Satuan (8 Sub-tes)",
        ]
    )

    with tab_sync:
        st.markdown("#### Hubungkan Tautan Google Sheets / Google Drive")
        st.info(
            "Pastikan pengaturan berbagi Google Sheets disetel ke **Siapa saja yang memiliki link (Pelihat / Viewer)**. "
            "Sistem otomatis membaca 8 sub-tes termasuk **LBI 1 & LBI 2** serta baris **Rata-Rata Komposit**."
        )
        cur_url = get_setting("gsheet_sync_url", "")
        cur_en = get_setting("gsheet_sync_enabled", "0") == "1"
        cur_cd = int(get_setting("gsheet_sync_cooldown", "20") or "20")

        with st.form("form_gsheet_sync"):
            in_url = st.text_input(
                "Tautan Google Sheets",
                value=cur_url,
                placeholder="https://docs.google.com/spreadsheets/d/...",
            )
            c_s1, c_s2 = st.columns(2)
            in_en = c_s1.checkbox("Aktifkan Auto-Sync Otomatis", value=cur_en)
            in_cd = c_s2.number_input("Interval Cek Otomatis (detik)", min_value=5, max_value=300, value=cur_cd)
            simpan_sync = st.form_submit_button("💾 Simpan Pengaturan & Sinkronkan Sekarang", type="primary")

        if simpan_sync:
            set_setting("gsheet_sync_url", in_url.strip())
            set_setting("gsheet_sync_enabled", "1" if in_en else "0")
            set_setting("gsheet_sync_cooldown", str(int(in_cd)))
            with st.spinner("Mengunduh & memproses Google Sheets (8 sub-tes)..."):
                res_sync = jalankan_sinkronisasi_link(force=True)
            if res_sync.get("ok"):
                st.success(f"✅ {res_sync.get('msg')}")
                st.rerun()
            else:
                st.error(f"❌ {res_sync.get('msg')}")

        st.caption(
            f"Status terakhir: **{get_setting('gsheet_last_status', 'Belum pernah disinkronkan')}** "
            f"(Waktu: {get_setting('gsheet_last_sync_time', '-')})"
        )

    with tab_upload:
        st.download_button(
            label="📥 Unduh Template Excel Standar (8 Sub-tes: LBI 1 & LBI 2)",
            data=generate_template_excel_bytes(),
            file_name="Template_Input_UTBK_8Subtes.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        uploaded = st.file_uploader("Pilih file Excel (.xlsx/.xls) atau CSV (.csv)", type=["xlsx", "xls", "csv"])
        mode_dup = st.radio(
            "Penanganan Data yang Sudah Ada (NIS / Nama + Seri TO sama):",
            [
                "Perbarui jika NIS / Nama + Seri TO sudah ada (Upsert)",
                "Lewati jika sudah ada (Skip)",
            ],
        )
        if uploaded is not None:
            df_parsed, err_p, fmt_p, notes_dbl = parse_bytes_spreadsheet(
                raw_bytes=uploaded.getvalue(),
                filename=uploaded.name,
                existing_df=df_all,
                pertahankan_id=False,
            )
            if err_p or df_parsed is None:
                st.error(f"❌ {err_p}")
            else:
                st.success(f"✅ Terdeteksi format: **{fmt_p}** ({len(df_parsed)} baris valid)")
                for n_dbl in notes_dbl:
                    st.warning(n_dbl)
                render_tabel_tanpa_garis(df_parsed, accent_cols=["nama", "total_utbk"], max_height_px=320)
                if st.button("✅ Simpan Semua Data ke Database", type="primary"):
                    ins_c, upd_c, skp_c = simpan_batch_nilai_to(df_parsed, mode_dup)
                    st.success(f"Selesai! +{ins_c} data baru, {upd_c} diperbarui, {skp_c} dilewati.")
                    st.rerun()

    with tab_manual:
        with st.form("form_input_manual_8sub", clear_on_submit=True):
            m1, m2, m3 = st.columns(3)
            in_nis = m1.text_input("NIS / ID Siswa", placeholder="SISWA-01")
            in_nama = m2.text_input("Nama Lengkap Siswa*", placeholder="Fawwaz Izzuddin Az Zaka")
            in_kat = m3.text_input("Kategori / Kelas", value="Internal")

            m4, m5 = st.columns(2)
            in_to = m4.text_input("Nama Seri TO*", placeholder="TO 1")
            in_tgl = m5.date_input("Tanggal Pelaksanaan", value=date.today())

            st.markdown("**Skor 8 Komponen Sub-tes UTBK:**")
            s1, s2, s3, s4 = st.columns(4)
            v_pu = s1.number_input("Penalaran Umum (PU)", 0.0, 1000.0, 0.0, step=1.0)
            v_pk = s2.number_input("Pengetahuan Kuantitatif (PK)", 0.0, 1000.0, 0.0, step=1.0)
            v_ppu = s3.number_input("Pemahaman Umum (PPU)", 0.0, 1000.0, 0.0, step=1.0)
            v_pbm = s4.number_input("Bacaan & Menulis (PBM)", 0.0, 1000.0, 0.0, step=1.0)

            s5, s6, s7, s8 = st.columns(4)
            v_lbi1 = s5.number_input("Literasi B. Indonesia 1 (LBI 1)", 0.0, 1000.0, 0.0, step=1.0)
            v_lbi2 = s6.number_input("Literasi B. Indonesia 2 (LBI 2)", 0.0, 1000.0, 0.0, step=1.0)
            v_lbe = s7.number_input("Literasi B. Inggris (LBE)", 0.0, 1000.0, 0.0, step=1.0)
            v_pm = s8.number_input("Penalaran Matematika (PM)", 0.0, 1000.0, 0.0, step=1.0)

            btn_simpan_m = st.form_submit_button("💾 Simpan Nilai TO", type="primary")

        if btn_simpan_m:
            if not in_nama.strip() or not in_to.strip():
                st.error("❌ Nama Siswa dan Seri TO wajib diisi.")
            else:
                nis_final = (
                    in_nis.strip()
                    if in_nis.strip()
                    else "SIS-" + hashlib.md5(in_nama.strip().lower().encode("utf-8")).hexdigest()[:6].upper()
                )
                vals_8 = [v_pu, v_pk, v_ppu, v_pbm, v_lbi1, v_lbi2, v_lbe, v_pm]
                tot_8 = _hitung_rata_utbk_akurat(vals_8, 0.0)
                df_one = pd.DataFrame(
                    [
                        {
                            "nis": nis_final,
                            "nama": in_nama.strip(),
                            "kategori": in_kat.strip() or "Internal",
                            "nama_to": in_to.strip(),
                            "tanggal": in_tgl.strftime("%Y-%m-%d"),
                            "utbk_pu": v_pu,
                            "utbk_pk": v_pk,
                            "utbk_ppu": v_ppu,
                            "utbk_pbm": v_pbm,
                            "utbk_lit_indo_1": v_lbi1,
                            "utbk_lit_indo_2": v_lbi2,
                            "utbk_lit_ing": v_lbe,
                            "utbk_pm": v_pm,
                            "total_utbk": tot_8,
                        }
                    ]
                )
                simpan_batch_nilai_to(df_one, "Perbarui jika NIS / Nama + Seri TO sudah ada (Upsert)")
                st.success(f"✅ Data berhasil disimpan (Komposit 8 sub-tes: **{tot_8:.2f}**).")
                st.rerun()


def render_edit_data_page(df_all: pd.DataFrame) -> None:
    if not st.session_state.get("logged_in") or st.session_state.get("role") != "admin":
        st.error("⛔ Halaman ini khusus untuk Administrator.")
        return

    st.markdown(
        """
        <div class="dashboard-header">
            <div class="dashboard-title">✏️ Edit & Kelola Database Nilai UTBK (8 Sub-tes)</div>
            <p class="dashboard-subtitle">
                Ubah nilai sub-tes (PU, PK, PPU, PBM, LBI 1, LBI 2, LBE, PM) langsung di tabel, hapus baris, atau bersihkan data duplikat.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if df_all.empty:
        st.info("Database masih kosong.")
        return

    df_dup_disp, ids_dup = deteksi_data_double_db(df_all)
    if ids_dup:
        st.warning(f"⚠️ Ditemukan **{len(ids_dup)}** record duplikat (Nama Siswa + Seri TO sama).")
        render_tabel_tanpa_garis(df_dup_disp, max_height_px=200)
        if st.button("🧹 Bersihkan Semua Record Duplikat Otomatis"):
            with get_connection() as conn:
                conn.executemany("DELETE FROM nilai_to WHERE id=?", [(i,) for i in ids_dup])
                conn.commit()
            invalidate_data_cache()
            st.success("Record duplikat berhasil dibersihkan!")
            st.rerun()

    c_ef1, c_ef2 = st.columns(2)
    f_nama = c_ef1.selectbox("Filter Siswa", ["Semua Siswa"] + sorted(df_all["nama"].unique().tolist()))
    f_to = c_ef2.selectbox("Filter Seri TO", ["Semua Seri TO"] + urutkan_seri_to(df_all))

    df_edit = df_all.copy()
    if f_nama != "Semua Siswa":
        df_edit = df_edit[df_edit["nama"] == f_nama]
    if f_to != "Semua Seri TO":
        df_edit = df_edit[df_edit["nama_to"] == f_to]

    st.caption("Edit angka langsung pada sel tabel di bawah (Komposit dihitung otomatis saat disimpan). Centang **Hapus** untuk menghapus baris.")
    df_editor_in = df_edit.copy()
    df_editor_in.insert(0, "Hapus", False)

    edited_df = st.data_editor(
        df_editor_in,
        hide_index=True,
        use_container_width=True,
        disabled=["id", "total_utbk"],
        column_config={
            "Hapus": st.column_config.CheckboxColumn("Hapus", default=False),
            "id": st.column_config.NumberColumn("ID", width="small"),
            "nis": st.column_config.TextColumn("NIS"),
            "nama": st.column_config.TextColumn("Nama Siswa"),
            "kategori": st.column_config.TextColumn("Kategori"),
            "nama_to": st.column_config.TextColumn("Seri TO"),
            "tanggal": st.column_config.TextColumn("Tanggal"),
            "utbk_pu": st.column_config.NumberColumn("PU", min_value=0.0, max_value=1000.0),
            "utbk_pk": st.column_config.NumberColumn("PK", min_value=0.0, max_value=1000.0),
            "utbk_ppu": st.column_config.NumberColumn("PPU", min_value=0.0, max_value=1000.0),
            "utbk_pbm": st.column_config.NumberColumn("PBM", min_value=0.0, max_value=1000.0),
            "utbk_lit_indo_1": st.column_config.NumberColumn("LBI 1", min_value=0.0, max_value=1000.0),
            "utbk_lit_indo_2": st.column_config.NumberColumn("LBI 2", min_value=0.0, max_value=1000.0),
            "utbk_lit_ing": st.column_config.NumberColumn("LBE", min_value=0.0, max_value=1000.0),
            "utbk_pm": st.column_config.NumberColumn("PM", min_value=0.0, max_value=1000.0),
            "total_utbk": st.column_config.NumberColumn("Komposit", format="%.2f"),
        },
    )

    if st.button("💾 Simpan Perubahan ke Database", type="primary"):
        del_ids: list[int] = []
        upd_rows: list[tuple] = []
        for _, r in edited_df.iterrows():
            rec_id = int(r["id"])
            if bool(r["Hapus"]):
                del_ids.append(rec_id)
                continue
            vals_sub = [float(r[c] or 0.0) for c in SUB_UTBK_COLS]
            tot_new = _hitung_rata_utbk_akurat(vals_sub, 0.0)
            upd_rows.append(
                (
                    str(r["nis"]).strip(),
                    str(r["nama"]).strip(),
                    str(r["kategori"]).strip(),
                    str(r["nama_to"]).strip(),
                    str(r["tanggal"]).strip(),
                    *vals_sub,
                    tot_new,
                    rec_id,
                )
            )

        with get_connection() as conn:
            if del_ids:
                conn.executemany("DELETE FROM nilai_to WHERE id=?", [(i,) for i in del_ids])
            if upd_rows:
                conn.executemany(
                    """
                    UPDATE nilai_to SET
                        nis=?, nama=?, kategori=?, nama_to=?, tanggal=?,
                        utbk_pu=?, utbk_pk=?, utbk_ppu=?, utbk_pbm=?,
                        utbk_lit_indo_1=?, utbk_lit_indo_2=?, utbk_lit_ing=?, utbk_pm=?, total_utbk=?
                    WHERE id=?
                    """,
                    upd_rows,
                )
            conn.commit()
        invalidate_data_cache()
        st.success(f"✅ Berhasil memperbarui {len(upd_rows)} baris dan menghapus {len(del_ids)} baris.")
        st.rerun()

    with st.expander("⚠️ Zona Reset Database", expanded=False):
        st.warning("Tindakan di bawah ini akan menghapus seluruh data nilai Try Out secara permanen.")
        konfirmasi_reset = st.checkbox("Saya yakin ingin menghapus seluruh data nilai TO di database.")
        if st.button("🗑️ Kosongkan Seluruh Data Nilai TO", disabled=not konfirmasi_reset):
            with get_connection() as conn:
                conn.execute("DELETE FROM nilai_to")
                conn.commit()
            set_setting("gsheet_last_hash", "")
            invalidate_data_cache()
            st.success("Seluruh data nilai TO telah dikosongkan.")
            st.rerun()


def render_kelola_user_page() -> None:
    if not st.session_state.get("logged_in") or st.session_state.get("role") != "admin":
        st.error("⛔ Halaman ini khusus untuk Administrator.")
        return

    st.markdown(
        """
        <div class="dashboard-header">
            <div class="dashboard-title">👥 Kelola Akun Pengguna, 3 Slot Gemini API & Memori Cache</div>
            <p class="dashboard-subtitle">
                Atur hak akses Admin/Pelihat, konfigurasi hingga 3 API Key Gemini paralel (untuk 5 model serentak), serta kelola memori cache jawaban AI.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("#### 🔑 Konfigurasi 3 Slot Gemini API Key (5-Model Parallel Racing)")
    k1_cur = get_setting("gemini_api_key", "")
    k2_cur = get_setting("gemini_api_key_2", "")
    k3_cur = get_setting("gemini_api_key_3", "")

    with st.form("form_3_api_keys"):
        in_k1 = st.text_input("Slot API Key #1 (Utama)", value=k1_cur, type="password", placeholder="AIzaSy...")
        in_k2 = st.text_input("Slot API Key #2 (Paralel / Cadangan)", value=k2_cur, type="password", placeholder="AIzaSy...")
        in_k3 = st.text_input("Slot API Key #3 (Paralel / Cadangan)", value=k3_cur, type="password", placeholder="AIzaSy...")
        save_keys = st.form_submit_button("💾 Simpan Konfigurasi 3 API Key", type="primary")

    if save_keys:
        set_setting("gemini_api_key", in_k1.strip())
        set_setting("gemini_api_key_2", in_k2.strip())
        set_setting("gemini_api_key_3", in_k3.strip())
        _fetch_daftar_model_cached.clear()
        st.success("✅ Konfigurasi 3 Slot API Key berhasil disimpan & daftar model diperbarui!")
        st.rerun()

    st.markdown("---")

    st.markdown("#### 🧠 Manajemen Memori Cache Jawaban AI")
    riwayat_cache = ambil_riwayat_memori_ai(limit=100)
    st.write(f"Jumlah entri analisis tersimpan di Memori Database: **{len(riwayat_cache)}** entri.")
    if st.button("🗑️ Bersihkan Seluruh Memori Cache AI"):
        hapus_semua_memori_ai()
        st.session_state.pop("last_ai_result", None)
        st.success("✅ Memori cache jawaban AI berhasil dibersihkan.")
        st.rerun()

    st.markdown("---")

    st.markdown("#### 🛡️ Daftar Akun Terdaftar")
    with get_connection() as conn:
        df_users = pd.read_sql_query("SELECT email AS 'Email / ID', role AS 'Hak Akses' FROM users ORDER BY role, email", conn)
    render_tabel_tanpa_garis(df_users, accent_cols=["Hak Akses"], max_height_px=260)

    c_u1, c_u2 = st.columns(2)
    with c_u1:
        st.markdown("##### Tambah / Perbarui Akun")
        with st.form("form_add_user", clear_on_submit=True):
            u_email = st.text_input("Email / ID Pengguna")
            u_pw = st.text_input("Password Baru", type="password")
            u_role = st.selectbox("Hak Akses", ["admin", "pelihat"])
            btn_u = st.form_submit_button("💾 Simpan Akun", type="primary")
        if btn_u:
            if not u_email.strip() or not u_pw.strip():
                st.error("Email/ID dan password wajib diisi.")
            else:
                with get_connection() as conn:
                    conn.execute(
                        "INSERT INTO users (email, password, role) VALUES (?, ?, ?) "
                        "ON CONFLICT(email) DO UPDATE SET password=excluded.password, role=excluded.role",
                        (u_email.strip().lower(), hash_password(u_pw), u_role),
                    )
                    conn.commit()
                st.success(f"✅ Akun **{u_email.strip().lower()}** berhasil disimpan.")
                st.rerun()

    with c_u2:
        st.markdown("##### Hapus Akun")
        if not df_users.empty:
            del_email = st.selectbox("Pilih Akun untuk Dihapus", df_users["Email / ID"].tolist())
            if st.button("🗑️ Hapus Akun Terpilih"):
                with get_connection() as conn:
                    cnt_admin = conn.execute("SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0]
                    target_role = conn.execute("SELECT role FROM users WHERE email=?", (del_email,)).fetchone()
                    if target_role and target_role[0] == "admin" and cnt_admin <= 1:
                        st.error("❌ Tidak dapat menghapus satu-satunya akun Admin yang tersisa.")
                    else:
                        conn.execute("DELETE FROM users WHERE email=?", (del_email,))
                        conn.commit()
                        st.success(f"✅ Akun **{del_email}** dihapus.")
                        st.rerun()


# ==============================================================================
# 10. ENTRY POINT UTAMA APLIKASI
# ==============================================================================
def main() -> None:
    inject_custom_css()
    init_db()
    init_session_state()

    if get_setting("gsheet_sync_enabled", "0") == "1":
        jalankan_sinkronisasi_link(force=False)

    df_all = load_all_nilai()
    halaman = render_sidebar(df_all)

    if halaman == "📊 Dashboard Analisis UTBK":
        render_dashboard_page(df_all)
    elif halaman == "➕ Tambah & Sync Data TO (Admin)":
        render_tambah_data_page(df_all)
    elif halaman == "✏️ Edit & Kelola Data (Admin)":
        render_edit_data_page(df_all)
    elif halaman == "👥 Kelola Akun & 3 API Slot (Admin)":
        render_kelola_user_page()


if __name__ == "__main__":
    main()
