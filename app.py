import concurrent.futures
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
from datetime import date, datetime
from typing import Callable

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
# 1. KONFIGURASI HALAMAN & KONSTANTA GLOBAL (8 SUB-TES UTBK)
# ==============================================================================
st.set_page_config(
    page_title="Portal Evaluasi Akademik Try Out & UTBK",
    layout="wide",
    initial_sidebar_state="collapsed",
)

DB_PATH = "database_to.db"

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
    "#111827",
    "#1473E6",
    "#D97706",
    "#7C3AED",
    "#DB2777",
    "#0D9488",
    "#EA580C",
    "#2563EB",
]

SUB_UTBK_COLS = [
    "utbk_pu",
    "utbk_pk",
    "utbk_ppu",
    "utbk_pbm",
    "utbk_lit_indo_1",
    "utbk_lit_indo_2",
    "utbk_lit_ing",
    "utbk_pm",
]

UTBK_LABELS = {
    "utbk_pu": "Penalaran Umum (PU)",
    "utbk_pk": "Pengetahuan Kuantitatif (PK)",
    "utbk_ppu": "Pengetahuan & Pemahaman Umum (PPU)",
    "utbk_pbm": "Pemahaman Bacaan & Menulis (PBM)",
    "utbk_lit_indo_1": "Literasi Bahasa Indonesia 1 (LBI 1)",
    "utbk_lit_indo_2": "Literasi Bahasa Indonesia 2 (LBI 2)",
    "utbk_lit_ing": "Literasi Bahasa Inggris (LBE)",
    "utbk_pm": "Penalaran Matematika (PM)",
}

UTBK_SHORT_LABELS = {
    "utbk_pu": "PU",
    "utbk_pk": "PK",
    "utbk_ppu": "PPU",
    "utbk_pbm": "PBM",
    "utbk_lit_indo_1": "LBI 1",
    "utbk_lit_indo_2": "LBI 2",
    "utbk_lit_ing": "LBE",
    "utbk_pm": "PM",
}

UTBK_PLAIN_DESCRIPTIONS = {
    "utbk_pu": "Penalaran logis, deduktif, dan analisis pola masalah",
    "utbk_pk": "Penguasaan konsep matematika dasar dan komputasi",
    "utbk_ppu": "Pemahaman kosakata, makna kontekstual, dan gagasan teks",
    "utbk_pbm": "Ketepatan ejaan, tata bahasa, dan struktur kalimat efektif",
    "utbk_lit_indo_1": "Evaluasi pemahaman bacaan Bahasa Indonesia (Sesi 1)",
    "utbk_lit_indo_2": "Evaluasi pemahaman bacaan Bahasa Indonesia (Sesi 2)",
    "utbk_lit_ing": "Pemahaman komprehensif wacana Bahasa Inggris",
    "utbk_pm": "Aplikasi penalaran matematis pada konteks permasalahan",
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
    "kelas": "kategori",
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
    "pengetahuan dan pemahaman umum": "utbk_ppu",
    "utbk_pbm": "utbk_pbm",
    "pbm": "utbk_pbm",
    "pemahaman bacaan dan menulis": "utbk_pbm",
    "utbk_lit_indo_1": "utbk_lit_indo_1",
    "lbi 1": "utbk_lit_indo_1",
    "lbi1": "utbk_lit_indo_1",
    "lit indo 1": "utbk_lit_indo_1",
    "literasi b indo 1": "utbk_lit_indo_1",
    "literasi bahasa indonesia 1": "utbk_lit_indo_1",
    "utbk_lit_indo": "utbk_lit_indo_1",
    "lit indo": "utbk_lit_indo_1",
    "literasi bahasa indonesia": "utbk_lit_indo_1",
    "utbk_lit_indo_2": "utbk_lit_indo_2",
    "lbi 2": "utbk_lit_indo_2",
    "lbi2": "utbk_lit_indo_2",
    "lit indo 2": "utbk_lit_indo_2",
    "literasi b indo 2": "utbk_lit_indo_2",
    "literasi bahasa indonesia 2": "utbk_lit_indo_2",
    "utbk_lit_ing": "utbk_lit_ing",
    "lbe": "utbk_lit_ing",
    "lit ing": "utbk_lit_ing",
    "literasi b ing": "utbk_lit_ing",
    "literasi bahasa inggris": "utbk_lit_ing",
    "utbk_pm": "utbk_pm",
    "pm": "utbk_pm",
    "penalaran matematika": "utbk_pm",
    "total_utbk": "total_utbk",
    "total utbk": "total_utbk",
    "komposit": "total_utbk",
    "rata-rata komposit": "total_utbk",
    "rata rata komposit": "total_utbk",
    "rata-rata utbk": "total_utbk",
    "rata rata utbk": "total_utbk",
    "rata2 utbk": "total_utbk",
    "skor utbk": "total_utbk",
}

MODEL_TERBAIK_ANALISIS = [
    "gemini-4-argon",
    "gemini-4-carbon",
    "gemini-4-neon",
    "gemini-3.1-pro-preview",
    "gemini-3.1-pro",
    "gemini-2.5-pro",
    "gemini-4-hydrogen",
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-3-flash",
    "gemma-4-31b-it",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash-lite",
]

MODEL_TERCEPAT_POOL = [
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash-lite",
    "gemini-3-flash",
    "gemini-3.8-flash",
    "gemini-4-hydrogen",
    "gemma-4-31b-it",
]

KATA_KUNCI_MODEL_ABAIKAN = (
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
    "antigravity",
    "exp-",
)


# ==============================================================================
# 2. INJEKSI CSS GAYA ADOBE (BERSIH, PRESISI, BEBAS CLIPPING, KONTRASTING)
# ==============================================================================
def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

            :root { color-scheme: light; }

            html, body, [class*="css"], .stApp {
                font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
                background-color: #FFFFFF !important;
                color: #1F2937 !important;
            }

            /* Header bawaan Streamlit transparan dan bersih */
            [data-testid="stHeader"] {
                background-color: rgba(255, 255, 255, 0.96) !important;
                backdrop-filter: blur(8px);
                border-bottom: 1px solid #F1F5F9;
                height: 3.2rem;
            }

            /* Ruang atas memadai agar topbar aplikasi tidak terpotong */
            .block-container {
                padding: 3.85rem 2.5rem 2.75rem 2.5rem !important;
                max-width: 1360px;
            }

            [data-testid="stSidebar"] {
                background-color: #F8FAFC !important;
                border-right: 1px solid #E2E8F0;
            }
            [data-testid="stSidebar"] * { color: #1E293B; }

            /* Top Navigation Bar ala Adobe */
            .adobe-brand-row {
                display: flex;
                align-items: center;
                gap: 12px;
                min-height: 44px;
            }
            .adobe-brand-mark {
                width: 34px;
                height: 34px;
                border-radius: 7px;
                background: linear-gradient(135deg, #EB1000 0%, #D70E00 100%);
                color: #FFFFFF !important;
                display: inline-flex;
                align-items: center;
                justify-content: center;
                font-weight: 800;
                font-size: 1.05rem;
                flex-shrink: 0;
                box-shadow: 0 2px 6px rgba(235, 16, 0, 0.25);
            }
            .adobe-brand-title {
                font-weight: 800;
                font-size: 1.14rem;
                color: #111827 !important;
                letter-spacing: -0.02em;
                white-space: nowrap;
            }
            .adobe-brand-tag {
                background: #F3F4F6;
                color: #4B5563 !important;
                font-size: 0.75rem;
                font-weight: 700;
                padding: 4px 11px;
                border-radius: 999px;
                white-space: nowrap;
            }
            .topbar-divider {
                border-bottom: 1px solid #E5E7EB;
                margin: 0.55rem 0 1.25rem 0;
            }

            /* Hero Banner Bergaya Adobe (Langit Malam Aurora + Siluet Pegunungan) */
            .adobe-hero {
                position: relative;
                background:
                    radial-gradient(ellipse at 76% 18%, rgba(45, 212, 191, 0.44) 0%, rgba(16, 185, 129, 0.0) 46%),
                    radial-gradient(ellipse at 52% 26%, rgba(56, 189, 248, 0.30) 0%, rgba(14, 165, 233, 0.0) 52%),
                    linear-gradient(135deg, #040B18 0%, #091B34 45%, #0D3354 78%, #10496A 100%);
                border-radius: 14px;
                padding: 2.6rem 2.75rem 2.8rem 2.75rem;
                margin-bottom: 1.35rem;
                color: #FFFFFF !important;
                overflow: hidden;
                box-shadow: 0 20px 42px -16px rgba(4, 11, 24, 0.45);
            }
            .hero-mountain-back {
                position: absolute;
                right: 0;
                bottom: 0;
                width: 68%;
                height: 62%;
                background: linear-gradient(180deg, rgba(15, 39, 68, 0.72) 0%, rgba(6, 16, 33, 0.94) 100%);
                clip-path: polygon(0% 100%, 18% 58%, 35% 74%, 56% 24%, 74% 56%, 88% 36%, 100% 60%, 100% 100%);
                pointer-events: none;
            }
            .hero-mountain-front {
                position: absolute;
                right: 0;
                bottom: 0;
                width: 52%;
                height: 44%;
                background: linear-gradient(180deg, rgba(8, 22, 42, 0.85) 0%, rgba(4, 11, 24, 0.98) 100%);
                clip-path: polygon(0% 100%, 24% 48%, 46% 78%, 68% 18%, 89% 62%, 100% 42%, 100% 100%);
                pointer-events: none;
            }
            .hero-content {
                position: relative;
                z-index: 2;
                max-width: 680px;
            }
            .adobe-hero-eyebrow {
                display: inline-block;
                background: rgba(255, 255, 255, 0.13);
                border: 1px solid rgba(255, 255, 255, 0.25);
                color: #E0F2FE !important;
                font-size: 0.72rem;
                font-weight: 700;
                letter-spacing: 0.06em;
                text-transform: uppercase;
                padding: 4px 12px;
                border-radius: 999px;
                margin-bottom: 0.9rem;
            }
            .adobe-hero-title {
                font-size: 2.35rem;
                font-weight: 800;
                letter-spacing: -0.03em;
                line-height: 1.12;
                color: #FFFFFF !important;
                margin: 0 0 0.75rem 0;
            }
            .adobe-hero-sub {
                font-size: 1.02rem;
                line-height: 1.6;
                color: #E2E8F0 !important;
                margin: 0 0 1.25rem 0;
            }
            .adobe-hero-pills {
                display: flex;
                flex-wrap: wrap;
                gap: 8px;
                align-items: center;
            }
            .hero-info-chip {
                background: rgba(255, 255, 255, 0.12);
                border: 1px solid rgba(255, 255, 255, 0.24);
                color: #FFFFFF !important;
                font-weight: 600;
                font-size: 0.81rem;
                padding: 6px 14px;
                border-radius: 999px;
            }

            /* TOMBOL TIMBUL TACTILE — KONTRAS TINGGI & TERLIHAT JELAS BISA DIPENCET */
            div[data-testid="stButton"] > button,
            div[data-testid="stDownloadButton"] > button {
                border-radius: 999px !important;
                padding: 0.54rem 1.15rem !important;
                font-weight: 700 !important;
                font-size: 0.86rem !important;
                cursor: pointer !important;
                border: 1.5px solid #CBD5E1 !important;
                background-color: #FFFFFF !important;
                color: #111827 !important;
                box-shadow: 0 2px 0 #CBD5E1, 0 4px 10px rgba(15, 23, 42, 0.06) !important;
                transition: all 0.14s ease !important;
                min-height: 43px !important;
            }
            div[data-testid="stButton"] > button *,
            div[data-testid="stDownloadButton"] > button * {
                color: #111827 !important;
            }
            div[data-testid="stButton"] > button:hover,
            div[data-testid="stDownloadButton"] > button:hover {
                border-color: #1473E6 !important;
                background-color: #F0F7FF !important;
                transform: translateY(-1px) !important;
                box-shadow: 0 3px 0 #93C5FD, 0 6px 14px rgba(20, 115, 230, 0.14) !important;
            }
            div[data-testid="stButton"] > button:hover *,
            div[data-testid="stDownloadButton"] > button:hover * {
                color: #1473E6 !important;
            }
            div[data-testid="stButton"] > button:active,
            div[data-testid="stDownloadButton"] > button:active {
                transform: translateY(1px) !important;
                box-shadow: 0 1px 0 #CBD5E1 !important;
            }

            /* TOMBOL PRIMARY (ADOBE BLUE) — TEKS PUTIH BERSIH SECARA MUTLAK */
            div[data-testid="stButton"] > button[kind="primary"],
            div[data-testid="stButton"] > button[data-testid="baseButton-primary"],
            div[data-testid="stButton"] > button[data-testid="stBaseButton-primary"],
            div[data-testid="stDownloadButton"] > button[kind="primary"],
            div[data-testid="stDownloadButton"] > button[data-testid="baseButton-primary"],
            div[data-testid="stDownloadButton"] > button[data-testid="stBaseButton-primary"] {
                background: linear-gradient(180deg, #1A7FF0 0%, #1473E6 100%) !important;
                border: 1.5px solid #0E5EC2 !important;
                color: #FFFFFF !important;
                box-shadow: 0 3px 0 #0B4B9C, 0 6px 16px rgba(20, 115, 230, 0.28) !important;
            }
            div[data-testid="stButton"] > button[kind="primary"] *,
            div[data-testid="stButton"] > button[data-testid="baseButton-primary"] *,
            div[data-testid="stButton"] > button[data-testid="stBaseButton-primary"] *,
            div[data-testid="stDownloadButton"] > button[kind="primary"] *,
            div[data-testid="stDownloadButton"] > button[data-testid="baseButton-primary"] *,
            div[data-testid="stDownloadButton"] > button[data-testid="stBaseButton-primary"] * {
                color: #FFFFFF !important;
            }
            div[data-testid="stButton"] > button[kind="primary"]:hover,
            div[data-testid="stButton"] > button[data-testid="baseButton-primary"]:hover,
            div[data-testid="stButton"] > button[data-testid="stBaseButton-primary"]:hover,
            div[data-testid="stDownloadButton"] > button[kind="primary"]:hover,
            div[data-testid="stDownloadButton"] > button[data-testid="baseButton-primary"]:hover,
            div[data-testid="stDownloadButton"] > button[data-testid="stBaseButton-primary"]:hover {
                background: linear-gradient(180deg, #1473E6 0%, #0D62CA 100%) !important;
                border-color: #09499B !important;
                transform: translateY(-1px) !important;
                box-shadow: 0 4px 0 #084088, 0 8px 18px rgba(20, 115, 230, 0.36) !important;
            }

            /* Seksi Navigasi Cepat ala "Get started fast..." */
            .nav-strip-heading {
                text-align: center;
                font-size: 0.94rem;
                font-weight: 700;
                color: #111827 !important;
                margin: 0.25rem 0 0.65rem 0;
            }
            .nav-strip-sub {
                color: #6B7280 !important;
                font-weight: 500;
                font-size: 0.85rem;
            }

            /* 3 Kartu Gradien Khas Adobe */
            .adobe-card-yellow {
                background: linear-gradient(125deg, #FDE047 0%, #FB923C 100%);
                border-radius: 12px;
                padding: 1.35rem 1.45rem;
                color: #18181B !important;
                min-height: 152px;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
                box-shadow: 0 10px 24px -10px rgba(251, 146, 60, 0.42);
                margin-bottom: 10px;
            }
            .adobe-card-coral {
                background: linear-gradient(125deg, #FDA4AF 0%, #FDBA74 100%);
                border-radius: 12px;
                padding: 1.35rem 1.45rem;
                color: #18181B !important;
                min-height: 152px;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
                box-shadow: 0 10px 24px -10px rgba(251, 113, 133, 0.38);
                margin-bottom: 10px;
            }
            .adobe-card-purple {
                background: linear-gradient(125deg, #C026D3 0%, #6D28D9 100%);
                border-radius: 12px;
                padding: 1.35rem 1.45rem;
                color: #FFFFFF !important;
                min-height: 152px;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
                box-shadow: 0 10px 24px -10px rgba(109, 40, 217, 0.44);
                margin-bottom: 10px;
            }
            .adobe-card-purple * {
                color: #FFFFFF !important;
            }
            .acard-kicker {
                font-size: 0.74rem;
                font-weight: 800;
                text-transform: uppercase;
                letter-spacing: 0.06em;
                opacity: 0.85;
            }
            .acard-big {
                font-size: 1.72rem;
                font-weight: 800;
                letter-spacing: -0.02em;
                line-height: 1.15;
                margin: 0.35rem 0;
            }
            .acard-desc {
                font-size: 0.85rem;
                font-weight: 500;
                line-height: 1.45;
                opacity: 0.94;
            }

            /* Container Card Minimalis */
            [data-testid="stVerticalBlockBorderWrapper"] {
                background-color: #FFFFFF !important;
                border: 1px solid #E5E7EB !important;
                border-radius: 14px !important;
                padding: 1.2rem 1.35rem !important;
                box-shadow: 0 4px 16px -6px rgba(15, 23, 42, 0.05);
                overflow: hidden;
            }

            h1, h2, h3, h4, h5, h6 { color: #111827 !important; letter-spacing: -0.015em; }
            p, label, .stMarkdown { color: #374151; }

            /* Tabs untuk Admin / Slide AI — Teks Tab Aktif DIJAMIN PUTIH */
            .stTabs [data-baseweb="tab-list"] {
                gap: 8px;
                background-color: #F3F4F6;
                padding: 6px;
                border-radius: 999px;
                border: 1px solid #E5E7EB;
                flex-wrap: wrap;
            }
            .stTabs [data-baseweb="tab"] {
                height: 38px;
                border-radius: 999px;
                padding: 0 18px;
                font-weight: 600;
                font-size: 0.85rem;
                color: #4B5563 !important;
                border: none !important;
                background-color: transparent;
            }
            .stTabs [data-baseweb="tab"] * {
                color: #4B5563 !important;
            }
            .stTabs [aria-selected="true"] {
                background-color: #111827 !important;
                color: #FFFFFF !important;
                box-shadow: 0 2px 8px rgba(17, 24, 39, 0.18);
            }
            .stTabs [aria-selected="true"] * {
                color: #FFFFFF !important;
            }
            .stTabs [data-baseweb="tab-highlight"] { display: none; }

            /* Pengaman Tabel & Codeblock di dalam Markdown AI agar TIDAK PERNAH TERPOTONG */
            [data-testid="stMarkdownContainer"] table {
                display: block;
                width: 100%;
                max-width: 100%;
                overflow-x: auto;
                border-collapse: collapse;
                margin: 0.75rem 0;
                font-size: 0.84rem;
            }
            [data-testid="stMarkdownContainer"] th {
                background-color: #F3F4F6;
                color: #111827;
                font-weight: 700;
                text-align: left;
                padding: 8px 12px;
                border: 1px solid #E5E7EB;
                white-space: nowrap;
            }
            [data-testid="stMarkdownContainer"] td {
                padding: 7px 12px;
                border: 1px solid #E5E7EB;
                color: #1F2937;
            }
            [data-testid="stMarkdownContainer"] pre {
                max-width: 100%;
                overflow-x: auto !important;
                border-radius: 10px;
            }

            [data-baseweb="select"] > div,
            [data-baseweb="input"] > div {
                background-color: #F9FAFB !important;
                border-color: #D1D5DB !important;
                border-radius: 10px !important;
                color: #111827 !important;
            }

            /* Kotak Statistik Ringkas */
            .stat-strip {
                background: #F9FAFB;
                border: 1px solid #E5E7EB;
                border-radius: 12px;
                padding: 0.9rem 1.1rem;
                height: 100%;
            }
            .stat-strip-label {
                font-size: 0.73rem;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 0.05em;
                color: #6B7280;
                margin-bottom: 0.25rem;
            }
            .stat-strip-val {
                font-size: 1.42rem;
                font-weight: 800;
                color: #111827;
                font-variant-numeric: tabular-nums;
            }
            .stat-strip-sub {
                font-size: 0.78rem;
                color: #4B5563;
                margin-top: 0.18rem;
            }

            /* Kotak Analisis Ringkas Akademik */
            .plain-verdict-box {
                background: #F8FAFC;
                border-left: 4px solid #1473E6;
                border-radius: 0 12px 12px 0;
                padding: 0.9rem 1.2rem;
                margin: 0.65rem 0 1rem 0;
                font-size: 0.91rem;
                color: #1E293B;
                line-height: 1.55;
            }
            .plain-verdict-good {
                background: #ECFDF5;
                border-left-color: #059669;
            }
            .plain-verdict-warn {
                background: #FFFBEB;
                border-left-color: #D97706;
            }

            .target-progress-wrap {
                background: #FFFFFF;
                border: 1px solid #E5E7EB;
                border-radius: 12px;
                padding: 0.95rem 1.2rem;
                margin: 0.85rem 0;
            }
            .target-progress-track {
                width: 100%;
                height: 12px;
                background: #E5E7EB;
                border-radius: 999px;
                overflow: hidden;
                margin: 8px 0 4px 0;
            }
            .target-progress-fill {
                height: 100%;
                border-radius: 999px;
                transition: width 0.4s ease;
            }

            .subtest-badge {
                display: inline-block;
                background: #EEF2FF;
                color: #3730A3;
                font-size: 0.72rem;
                font-weight: 700;
                letter-spacing: 0.04em;
                text-transform: uppercase;
                padding: 3px 10px;
                border-radius: 999px;
                margin-bottom: 0.35rem;
            }
            .sync-pill-active {
                display: inline-block;
                background: #DCFCE7;
                color: #166534 !important;
                font-size: 0.75rem;
                font-weight: 700;
                padding: 4px 11px;
                border-radius: 999px;
            }
            .ai-memory-badge {
                display: inline-block;
                background: #EFF6FF;
                color: #1D4ED8;
                border: 1px solid #BFDBFE;
                font-size: 0.80rem;
                font-weight: 700;
                padding: 5px 13px;
                border-radius: 999px;
                margin-bottom: 0.65rem;
            }
            .ai-speed-badge {
                display: inline-block;
                background: #ECFDF5;
                color: #047857;
                border: 1px solid #A7F3D0;
                font-size: 0.80rem;
                font-weight: 700;
                padding: 5px 13px;
                border-radius: 999px;
                margin-bottom: 0.65rem;
            }

            .zone-legend-bar {
                display: flex;
                flex-wrap: wrap;
                gap: 6px;
                align-items: center;
                background: #FAFAFA;
                border: 1px solid #E5E7EB;
                border-radius: 12px;
                padding: 8px 12px;
                margin-bottom: 12px;
            }
            .zone-chip {
                display: inline-flex;
                align-items: center;
                gap: 5px;
                font-size: 0.73rem;
                font-weight: 600;
                color: #1F2937;
                background: #FFFFFF;
                border: 1px solid #E5E7EB;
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

            .empty-state-box {
                background: #FAFAFA;
                border: 1.5px dashed #D1D5DB;
                border-radius: 16px;
                padding: 3rem 2rem;
                text-align: center;
                margin-top: 1rem;
            }
            .empty-state-title {
                font-size: 1.35rem;
                font-weight: 800;
                color: #111827;
                margin-bottom: 0.5rem;
            }
            .empty-state-desc {
                font-size: 0.94rem;
                color: #4B5563;
                max-width: 600px;
                margin: 0 auto;
                line-height: 1.6;
            }

            /* Tabel Tanpa Garis Minimalis */
            [data-testid="stDataFrame"], [data-testid="stTable"] { border: none !important; }
            .clean-table-scroll {
                width: 100%;
                overflow-x: auto;
                overflow-y: auto;
                border: none !important;
                background: transparent !important;
            }
            .clean-table-scroll::-webkit-scrollbar { width: 5px; height: 5px; }
            .clean-table-scroll::-webkit-scrollbar-thumb { background: #D1D5DB; border-radius: 999px; }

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
                background-color: #F3F4F6;
                color: #374151;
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
            table.clean-borderless tbody tr { transition: background-color 0.15s ease; }
            table.clean-borderless tbody tr:nth-child(even) { background-color: #FAFAFA; }
            table.clean-borderless tbody tr:hover { background-color: #EFF6FF; }
            table.clean-borderless tbody td {
                padding: 8px 12px;
                color: #1F2937;
                vertical-align: middle;
                white-space: nowrap;
            }
            table.clean-borderless .align-right { text-align: right; font-variant-numeric: tabular-nums; }
            table.clean-borderless .cell-muted { color: #6B7280; font-size: 0.80rem; font-variant-numeric: tabular-nums; }
            table.clean-borderless .cell-accent { font-weight: 700; color: #1473E6; font-variant-numeric: tabular-nums; }
            table.clean-borderless .cell-primary { font-weight: 600; color: #111827; }

            /* Footer Luas ala Adobe */
            .adobe-footer {
                margin-top: 2.75rem;
                background: #FAFAFA;
                border-top: 1px solid #E5E7EB;
                border-radius: 16px;
                padding: 2.1rem 2.3rem;
            }
            .footer-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
                gap: 1.5rem;
            }
            .footer-col-title {
                font-size: 0.86rem;
                font-weight: 800;
                color: #111827;
                margin-bottom: 0.7rem;
            }
            .footer-item {
                font-size: 0.80rem;
                color: #4B5563;
                margin-bottom: 0.44rem;
                line-height: 1.48;
            }
            .footer-bottom {
                margin-top: 1.5rem;
                padding-top: 1rem;
                border-top: 1px solid #E5E7EB;
                display: flex;
                justify-content: space-between;
                flex-wrap: wrap;
                gap: 8px;
                font-size: 0.78rem;
                color: #6B7280;
            }

            hr {
                border-color: #E5E7EB !important;
                margin-top: 1.4rem !important;
                margin-bottom: 1.4rem !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# 3. DATABASE (AUTO-MIGRASI 8 SUB-TES), KEAMANAN & MANAJEMEN SESI PERSISTEN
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
            CREATE TABLE IF NOT EXISTS ai_memory_cache (
                cache_key TEXT PRIMARY KEY,
                subjek TEXT NOT NULL,
                pertanyaan TEXT NOT NULL,
                responses_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS nilai_to (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nis TEXT NOT NULL,
                nama TEXT NOT NULL,
                kategori TEXT NOT NULL,
                nama_to TEXT NOT NULL,
                tanggal DATE NOT NULL,
                utbk_pu REAL DEFAULT 0,
                utbk_pk REAL DEFAULT 0,
                utbk_ppu REAL DEFAULT 0,
                utbk_pbm REAL DEFAULT 0,
                utbk_lit_indo_1 REAL DEFAULT 0,
                utbk_lit_indo_2 REAL DEFAULT 0,
                utbk_lit_ing REAL DEFAULT 0,
                utbk_pm REAL DEFAULT 0,
                total_utbk REAL DEFAULT 0
            )
            """
        )

        cols_info = cursor.execute("PRAGMA table_info(nilai_to)").fetchall()
        existing_cols = {row[1] for row in cols_info}
        if "utbk_lit_indo_1" not in existing_cols:
            cursor.execute("ALTER TABLE nilai_to ADD COLUMN utbk_lit_indo_1 REAL DEFAULT 0")
            if "utbk_lit_indo" in existing_cols:
                cursor.execute(
                    "UPDATE nilai_to SET utbk_lit_indo_1 = COALESCE(utbk_lit_indo, 0)"
                )
        if "utbk_lit_indo_2" not in existing_cols:
            cursor.execute("ALTER TABLE nilai_to ADD COLUMN utbk_lit_indo_2 REAL DEFAULT 0")

        cursor.execute(
            "INSERT OR IGNORE INTO users VALUES (?, ?, 'admin')",
            ("fawwaz.i.azzaka", hash_password("admin123")),
        )
        cursor.execute(
            "INSERT OR IGNORE INTO users VALUES (?, ?, 'pelihat')",
            ("pelihat@gmail.com", hash_password("user123")),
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


@st.cache_data(ttl=60, show_spinner=False)
def _load_all_nilai_cached() -> pd.DataFrame:
    with get_connection() as conn:
        df = pd.read_sql_query("SELECT * FROM nilai_to ORDER BY tanggal ASC, id ASC", conn)
    if not df.empty:
        for col in [*SUB_UTBK_COLS, "total_utbk"]:
            if col not in df.columns:
                df[col] = 0.0
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
        for col_str in ["nis", "nama", "kategori", "nama_to", "tanggal"]:
            if col_str in df.columns:
                df[col_str] = df[col_str].fillna("").astype(str)
    return df


def load_all_nilai() -> pd.DataFrame:
    return _load_all_nilai_cached().copy()


def invalidate_data_cache() -> None:
    _load_all_nilai_cached.clear()


def init_session_state() -> None:
    if "active_nav" not in st.session_state:
        st.session_state.active_nav = "ringkasan"
    if "active_page_mode" not in st.session_state:
        st.session_state.active_page_mode = "dashboard"
    if "show_login_inline" not in st.session_state:
        st.session_state.show_login_inline = False

    if "logged_in" in st.session_state:
        return

    st.session_state.logged_in = False
    st.session_state.role = "pelihat"
    st.session_state.email = "Pengunjung Umum"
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


def login_user(email_input: str, password_input: str) -> bool:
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
        st.session_state.show_login_inline = False
        st.query_params["session"] = token
        st.rerun()
        return True
    return False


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
    st.session_state.email = "Pengunjung Umum"
    st.session_state.session_token = ""
    st.session_state.active_page_mode = "dashboard"
    st.rerun()


# ==============================================================================
# 4. HELPER KATEGORISASI, PENGURUTAN & PARSER SPREADSHEET (8 SUB-TES)
# ==============================================================================
def normalisasi_kunci(val: object) -> str:
    return re.sub(r"\s+", " ", str(val or "").strip()).lower()


def _natural_key(text: object) -> tuple:
    return tuple(
        (0, int(part)) if part.isdigit() else (1, part.lower())
        for part in re.split(r"(\d+)", str(text or ""))
    )


def _hitung_rata_utbk_akurat(vals_sub: list[float], tot_raw: float = 0.0) -> float:
    if tot_raw and float(tot_raw) > 0:
        return round(float(tot_raw), 2)
    if not vals_sub:
        return 0.0
    return round(sum(float(v) for v in vals_sub) / float(len(vals_sub)), 2)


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


def urutkan_df_by_to(df_agg: pd.DataFrame, urutan_to: list[str]) -> pd.DataFrame:
    if df_agg.empty:
        return df_agg
    order_map = {str(val): idx for idx, val in enumerate(urutan_to)}
    out = df_agg.copy()
    out["nama_to"] = out["nama_to"].astype(str)
    out["_ord"] = out["nama_to"].map(lambda x: order_map.get(x, len(order_map)))
    out = out.sort_values("_ord", kind="mergesort").drop(columns=["_ord"]).reset_index(drop=True)
    return out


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


def predikat_akademik_skor(nilai: float) -> tuple[str, str]:
    if nilai >= 750:
        return "Sangat Kompetitif (Unggul)", "#059669"
    if nilai >= 650:
        return "Kompetitif (Baik)", "#0284C7"
    if nilai >= 550:
        return "Cukup (Perlu Penguatan Terarah)", "#D97706"
    return "Perlu Penguatan Konsep Fundamental", "#E11D48"


def generate_template_excel_bytes() -> bytes:
    df_tpl = pd.DataFrame(columns=KOLOM_IMPORT_STANDAR)
    df_tpl.loc[0] = [
        "SISWA-01",
        "Contoh Nama Peserta",
        "Internal",
        "TO 1",
        str(date.today()),
        650.0,
        640.0,
        630.0,
        660.0,
        670.0,
        665.0,
        680.0,
        620.0,
        651.88,
    ]
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df_tpl.to_excel(writer, index=False, sheet_name="Data_Nilai_TO_8Subtes")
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
            for r in range(1, min(ws.max_row + 1, 16))
        ]
        is_student_sheet = (
            "subtes" in first_cell
            or "komponen" in first_cell
            or any(
                tag in t
                for t in col_a_texts
                for tag in ("(ppu)", "(pk)", "(pu)", "(pbm)", "(lbi 1)", "(lbi 2)")
            )
        )
        if not is_student_sheet:
            continue

        matched_sheet_count += 1
        nama_siswa = re.sub(r"\s+", " ", sheet_name.strip())
        nm_low = normalisasi_kunci(nama_siswa)

        if nm_low in seen_sheets_low:
            catatan_double.append(
                f"Lembar kerja peserta ganda terdeteksi: '{sheet_name}' (identik dengan '{seen_sheets_low[nm_low]}')."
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
                    f"Tajuk kolom ganda pada lembar '{nama_siswa}': kolom '{h_clean}' tercatat dua kali dan disesuaikan menjadi '{h_fixed}'."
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
                "utbk_lit_indo_1": None,
                "utbk_lit_indo_2": None,
                "utbk_lit_ing": None,
                "utbk_pm": None,
                "komposit_sheet": None,
            }

            for r_idx in range(2, ws.max_row + 1):
                lbl = normalisasi_kunci(ws.cell(r_idx, 1).value)
                if not lbl:
                    continue

                raw_val = ws.cell(r_idx, c_idx).value
                if raw_val is None or str(raw_val).strip() == "":
                    continue
                try:
                    num_val = float(str(raw_val).replace(",", "."))
                except ValueError:
                    continue

                if any(tag in lbl for tag in ("rata", "komposit", "total")):
                    scores["komposit_sheet"] = num_val
                elif "(ppu)" in lbl or "pemahaman umum" in lbl:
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
                elif "(lbi 1)" in lbl or "lbi1" in lbl or "indonesia 1" in lbl:
                    scores["utbk_lit_indo_1"] = num_val
                elif "(lbi 2)" in lbl or "lbi2" in lbl or "indonesia 2" in lbl:
                    scores["utbk_lit_indo_2"] = num_val
                elif "indonesia" in lbl or "(lbi)" in lbl:
                    scores["utbk_lit_indo_1"] = num_val

            sub_only = [scores[c] for c in SUB_UTBK_COLS]
            if all(v is None for v in sub_only):
                continue

            pu = scores["utbk_pu"] or 0.0
            pk = scores["utbk_pk"] or 0.0
            ppu = scores["utbk_ppu"] or 0.0
            pbm = scores["utbk_pbm"] or 0.0
            lbi_1 = scores["utbk_lit_indo_1"] or 0.0
            lbi_2 = scores["utbk_lit_indo_2"] or 0.0
            lit_ing = scores["utbk_lit_ing"] or 0.0
            pm = scores["utbk_pm"] or 0.0

            vals_8 = [pu, pk, ppu, pbm, lbi_1, lbi_2, lit_ing, pm]
            tot_utbk = _hitung_rata_utbk_akurat(vals_8, scores["komposit_sheet"] or 0.0)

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
                    "utbk_lit_indo_1": lbi_1,
                    "utbk_lit_indo_2": lbi_2,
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
                f"Entri ganda pada berkas untuk **{r_dup['nama']}** ({r_dup['nama_to']}) telah digabungkan secara otomatis."
            )
        df_res = df_res[~dup_mask].copy()

    df_res = df_res.drop(columns=["_k_nama", "_k_to"]).reset_index(drop=True)
    return df_res, catatan_double


def proses_dataframe_import(
    df_mentah: pd.DataFrame, pertahankan_id: bool = False
) -> tuple[pd.DataFrame | None, str | None, list[str]]:
    catatan_double: list[str] = []
    if df_mentah is None or df_mentah.empty:
        return None, "Berkas atau lembar kerja yang dimuat kosong.", catatan_double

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
            f"Struktur berkas tidak sesuai. Kolom wajib `{', '.join(kurang)}` tidak ditemukan "
            "dan format multi-lembar per peserta tidak terdeteksi.",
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
        "utbk_lit_indo_1": 0.0,
        "utbk_lit_indo_2": 0.0,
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
        return None, "Tidak ditemukan baris data valid yang memuat NIS, Nama Peserta, dan Seri TO.", catatan_double

    df_clean["kategori"] = (
        df_clean["kategori"]
        .fillna("Eksternal")
        .astype(str)
        .str.strip()
        .apply(lambda x: x if x else "Eksternal")
    )

    tgl_parsed = pd.to_datetime(df_clean["tanggal"], errors="coerce")
    df_clean["tanggal"] = tgl_parsed.fillna(pd.Timestamp(date.today())).dt.strftime("%Y-%m-%d")

    for col in [*SUB_UTBK_COLS, "total_utbk"]:
        s_num = df_clean[col].astype(str).str.replace(",", ".", regex=False)
        df_clean[col] = pd.to_numeric(s_num, errors="coerce").fillna(0.0).astype("float64")

    mask_auto = df_clean["total_utbk"] <= 0
    df_clean.loc[mask_auto, "total_utbk"] = (
        (df_clean.loc[mask_auto, SUB_UTBK_COLS].sum(axis=1) / 8.0).round(2).astype("float64")
    )

    df_clean["_k_nama"] = df_clean["nama"].apply(normalisasi_kunci)
    df_clean["_k_to"] = df_clean["nama_to"].apply(normalisasi_kunci)
    dup_mask = df_clean.duplicated(subset=["_k_nama", "_k_to"], keep="last")
    if dup_mask.any():
        for _, r_dup in df_clean[dup_mask].iterrows():
            catatan_double.append(
                f"Baris ganda pada berkas untuk **{r_dup['nama']}** ({r_dup['nama_to']}) telah digabungkan secara otomatis."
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
            return None, f"Gagal memproses berkas CSV: {e}", "CSV", []

    try:
        wb = openpyxl.load_workbook(io.BytesIO(raw_bytes), data_only=True)
        df_per_siswa, catatan_dbl = parse_workbook_per_siswa(wb, existing_df=existing_df)
        if df_per_siswa is not None and not df_per_siswa.empty:
            return df_per_siswa, None, f"Multi-Sheet Per Peserta ({len(wb.sheetnames)} Lembar)", catatan_dbl
    except Exception:
        pass

    try:
        xl = pd.ExcelFile(io.BytesIO(raw_bytes))
        target_sheet = (
            sheet_pilihan if (sheet_pilihan and sheet_pilihan in xl.sheet_names) else xl.sheet_names[0]
        )
        df_flat = pd.read_excel(xl, sheet_name=target_sheet)
        df_siap, err, catatan_dbl = proses_dataframe_import(df_flat, pertahankan_id=pertahankan_id)
        return df_siap, err, f"Tabel Datar (Lembar: {target_sheet})", catatan_dbl
    except Exception as e:
        return None, f"Gagal memproses berkas Excel: {e}", "Excel", []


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
            double_groups.append(("Nama Peserta dan Seri TO Identik", idxs))
            visited_indices.update(idxs)

    for _, idxs in nis_to_map.items():
        unvisited = [i for i in idxs if i not in visited_indices]
        if len(idxs) > 1 and unvisited:
            double_groups.append(("NIS dan Seri TO Identik", idxs))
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
                    "Kriteria Deteksi": alasan,
                    "Rekomendasi": "Pertahankan (Utama)" if is_keep else "Hapus (Duplikat)",
                    "ID DB": int(r["id"]),
                    "NIS": str(r["nis"]),
                    "Nama Peserta": str(r["nama"]),
                    "Kelompok": str(r["kategori"]),
                    "Seri TO": str(r["nama_to"]),
                    "Tanggal": str(r["tanggal"]),
                    "Komposit": round(float(r["total_utbk"]), 2),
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
                if "Skip" in mode_simpan or "Lewati" in mode_simpan:
                    jml_skip += 1
                    continue

                if "Upsert" in mode_simpan or "Perbarui" in mode_simpan:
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
                                round(float(primary_rec.get(col, 0.0)), 2) != round(float(r[col]), 2)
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
                                utbk_lit_indo_1=?, utbk_lit_indo_2=?, utbk_lit_ing=?, utbk_pm=?, total_utbk=?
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
                                float(r["utbk_lit_indo_1"]),
                                float(r["utbk_lit_indo_2"]),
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
                    utbk_lit_indo_1, utbk_lit_indo_2, utbk_lit_ing, utbk_pm, total_utbk
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                    float(r["utbk_lit_indo_1"]),
                    float(r["utbk_lit_indo_2"]),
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

    invalidate_data_cache()
    return jml_insert, jml_update, jml_skip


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
                "Tautan tidak dapat diakses publik karena Google mengembalikan halaman otentikasi. "
                "Pastikan izin berbagi diatur ke **Siapa saja yang memiliki tautan dapat melihat (Viewer)**."
            )
        return raw_bytes, None
    except Exception as e:
        return None, f"Gagal mengunduh berkas dari Google ({jenis}): {e}"


def jalankan_sinkronisasi_link(force: bool = False) -> dict:
    sync_url = get_setting("gsheet_sync_url", "").strip()
    sync_enabled = get_setting("gsheet_sync_enabled", "0") == "1"

    if not sync_url or (not sync_enabled and not force):
        return {"ran": False, "ok": False, "msg": "Sinkronisasi tidak aktif."}

    cooldown_sec = int(get_setting("gsheet_sync_cooldown", "20") or "20")
    now_ts = time.time()
    last_check_ts = st.session_state.get("last_sync_check_ts", 0.0)

    if not force and (now_ts - last_check_ts) < cooldown_sec:
        return {"ran": False, "ok": True, "msg": "Menunggu interval pemeriksaan berikutnya."}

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
        set_setting("gsheet_last_status", f"Tersinkronisasi ({fmt_detected}) - Data telah mutakhir")
        return {"ran": True, "ok": True, "inserted": 0, "updated": 0, "msg": "Data telah mutakhir."}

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
        "msg": f"Sinkronisasi selesai: +{jml_baru} entri baru, {jml_ubah} entri diperbarui.",
    }


# ==============================================================================
# 6. HELPER VISUALISASI PLOTLY (BERSIH ALA ADOBE) & TABEL TANPA GARIS
# ==============================================================================
def terapkan_gaya_plotly(fig: go.Figure, height: int = 340, is_pie: bool = False) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FAFAFC" if not is_pie else "#FFFFFF",
        font=dict(family="Plus Jakarta Sans, Inter, sans-serif", color="#1F2937", size=12),
        title_font=dict(size=15, color="#111827"),
        height=height,
        legend=dict(
            traceorder="normal",
            bgcolor="rgba(255, 255, 255, 0.95)",
            bordercolor="#E5E7EB",
            borderwidth=1,
            font=dict(size=11, color="#374151"),
        ),
        hoverlabel=dict(
            bgcolor="#111827",
            bordercolor="#111827",
            font=dict(family="Plus Jakarta Sans, sans-serif", size=12, color="#FFFFFF"),
        ),
    )
    if is_pie:
        fig.update_traces(marker=dict(line=dict(color="#FFFFFF", width=2.2)))
    else:
        fig.update_layout(margin=dict(t=42, b=28, l=22, r=24))
        fig.update_xaxes(
            showgrid=True,
            gridcolor="rgba(209, 213, 219, 0.4)",
            linecolor="#D1D5DB",
            linewidth=1,
            tickfont=dict(color="#374151"),
        )
        fig.update_yaxes(
            showgrid=True,
            gridcolor="rgba(209, 213, 219, 0.45)",
            zerolinecolor="#D1D5DB",
            linecolor="#D1D5DB",
            linewidth=1,
            tickfont=dict(color="#374151"),
        )
    return fig


def terapkan_zona_skor_grafik(
    fig: go.Figure, y_values: list[float], mode_skala: str = "dinamis"
) -> go.Figure:
    vals = [float(v) for v in y_values if pd.notna(v)]
    is_penuh = "penuh" in str(mode_skala).lower()

    if is_penuh:
        y_min, y_max = 0, 1000
    elif not vals:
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
                opacity=0.10,
                line_width=0,
                layer="below",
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
                    bgcolor="rgba(255, 255, 255, 0.85)",
                    bordercolor=warna_hex,
                    borderwidth=0.6,
                    borderpad=2,
                )

    fig.update_yaxes(range=[y_min, y_max], dtick=50)
    return fig


def render_zone_legend_bar() -> None:
    chips = [
        f"<span class='zone-chip'>"
        f"<span class='zone-dot' style='background:{WARNA_KATEGORI[kat]};'></span>"
        f"{html.escape(kat)}"
        f"</span>"
        for kat in reversed(URUTAN_KATEGORI)
    ]
    st.markdown(
        f"<div class='zone-legend-bar'>"
        f"<span style='font-size:0.77rem; font-weight:700; color:#111827; margin-right:6px;'>"
        f"Klasifikasi Zona Skor (Merah: Dasar | Biru: Kompetitif | Hijau: Unggul):"
        f"</span>"
        f"{''.join(chips)}"
        f"</div>",
        unsafe_allow_html=True,
    )


def susun_data_pie_dengan_siswa(df_sumber: pd.DataFrame, col_db: str) -> pd.DataFrame:
    temp = df_sumber[["nama", "nama_to", col_db]].copy()
    temp["Kategori Skor"] = temp[col_db].apply(kategorikan_skor)

    rows = []
    for kat in URUTAN_KATEGORI:
        sub = temp[temp["Kategori Skor"] == kat].sort_values(by=col_db, ascending=False)
        jml = len(sub)
        if jml > 0:
            daftar_item = [
                f"- {r['nama']} ({r['nama_to']}: {round(float(r[col_db]), 2):g})"
                for _, r in sub.head(10).iterrows()
            ]
            if jml > 10:
                daftar_item.append(f"- ...dan {jml - 10} peserta lainnya")
            daftar_str = "<br>" + "<br>".join(daftar_item)
        else:
            daftar_str = "-"

        rows.append({"Kategori Skor": str(kat), "Jumlah": int(jml), "Daftar Peserta": str(daftar_str)})
    return pd.DataFrame(rows)


def buat_tabel_sorotan(df_sumber: pd.DataFrame, col_db: str) -> pd.DataFrame:
    sorotan_df = (
        df_sumber[["nama", "nama_to", col_db]]
        .sort_values(by=col_db, ascending=False)
        .head(5)
        .reset_index(drop=True)
    )
    sorotan_df.insert(0, "No.", [str(i) for i in range(1, len(sorotan_df) + 1)])
    sorotan_df.columns = ["No.", "Nama Peserta", "Seri TO", "Skor"]
    sorotan_df["Skor"] = sorotan_df["Skor"].apply(lambda x: f"{round(float(x), 2):g}")
    return sorotan_df


def buat_grafik_tren_to(
    filtered_df: pd.DataFrame,
    target_skor: float = 750.0,
    mode_skala: str = "dinamis",
    is_individu: bool = False,
) -> go.Figure:
    urutan_to = urutkan_seri_to(filtered_df)
    agg_tren = filtered_df.groupby("nama_to", as_index=False).agg(
        rata2=("total_utbk", "mean"),
        maks=("total_utbk", "max"),
        minim=("total_utbk", "min"),
    )
    agg_tren = urutkan_df_by_to(agg_tren, urutan_to)

    fig = go.Figure()
    if not is_individu and filtered_df["nama"].nunique() > 1:
        fig.add_trace(
            go.Scatter(
                x=agg_tren["nama_to"].astype(str),
                y=agg_tren["maks"],
                mode="lines",
                line=dict(width=0),
                showlegend=False,
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=agg_tren["nama_to"].astype(str),
                y=agg_tren["minim"],
                mode="lines",
                line=dict(width=0),
                fill="tonexty",
                fillcolor="rgba(20, 115, 230, 0.12)",
                name="Rentang Skor Minimum - Maksimum",
            )
        )

    fig.add_trace(
        go.Scatter(
            x=agg_tren["nama_to"].astype(str),
            y=agg_tren["rata2"].round(2),
            mode="lines+markers+text",
            text=[f"<b>{v:.1f}</b>" for v in agg_tren["rata2"]],
            textposition="top center",
            line=dict(color="#111827", width=3.2),
            marker=dict(size=10, color="#1473E6", line=dict(color="#FFFFFF", width=2.2)),
            name="Rerata Skor Komposit",
        )
    )
    fig.add_hline(
        y=target_skor,
        line_dash="dash",
        line_color="#059669",
        line_width=2,
        annotation_text=f"Target Akademik ({target_skor:g})",
        annotation_position="top left",
        annotation_font=dict(color="#059669", size=11),
    )
    fig.update_layout(yaxis_title="Skor Komposit")
    y_vals = (
        agg_tren["rata2"].tolist()
        + agg_tren["maks"].tolist()
        + agg_tren["minim"].tolist()
        + [target_skor]
    )
    terapkan_zona_skor_grafik(fig, y_vals, mode_skala=mode_skala)
    return terapkan_gaya_plotly(fig, height=360)


def buat_grafik_tren_8_subtes(
    filtered_df: pd.DataFrame, mode_skala: str = "dinamis"
) -> go.Figure:
    urutan_to = urutkan_seri_to(filtered_df)
    fig = go.Figure()
    all_y: list[float] = []

    for idx_s, (col_db, label_sub) in enumerate(UTBK_LABELS.items()):
        agg_s = filtered_df.groupby("nama_to", as_index=False)[col_db].mean()
        agg_s = urutkan_df_by_to(agg_s, urutan_to)
        ys = agg_s[col_db].round(2).tolist()
        all_y.extend(ys)
        fig.add_trace(
            go.Scatter(
                x=agg_s["nama_to"].astype(str),
                y=ys,
                mode="lines+markers",
                line=dict(width=2.4, color=PALET_GARIS_HARMONIS[idx_s % len(PALET_GARIS_HARMONIS)]),
                marker=dict(size=6),
                name=UTBK_SHORT_LABELS.get(col_db, label_sub),
                hovertemplate=f"<b>{label_sub}</b><br>%{{x}}: %{{y:.2f}}<extra></extra>",
            )
        )

    fig.update_layout(yaxis_title="Skor Sub-tes")
    terapkan_zona_skor_grafik(fig, all_y, mode_skala=mode_skala)
    return terapkan_gaya_plotly(fig, height=390)


def buat_grafik_radar_subtes(filtered_df: pd.DataFrame, target_skor: float = 750.0) -> go.Figure:
    urutan_to = urutkan_seri_to(filtered_df)
    to_akhir = urutan_to[-1] if urutan_to else ""
    df_last = filtered_df[filtered_df["nama_to"] == to_akhir] if to_akhir else filtered_df

    cats = [UTBK_SHORT_LABELS[c] for c in SUB_UTBK_COLS]
    vals_all = [round(float(filtered_df[c].mean()), 2) for c in SUB_UTBK_COLS]
    vals_last = [round(float(df_last[c].mean()), 2) for c in SUB_UTBK_COLS]
    vals_target = [float(target_skor)] * len(SUB_UTBK_COLS)

    fig = go.Figure()
    fig.add_trace(
        go.Scatterpolar(
            r=vals_target + [vals_target[0]],
            theta=cats + [cats[0]],
            mode="lines",
            line=dict(color="#059669", dash="dash", width=1.8),
            name=f"Garis Target ({target_skor:g})",
        )
    )
    fig.add_trace(
        go.Scatterpolar(
            r=vals_all + [vals_all[0]],
            theta=cats + [cats[0]],
            fill="toself",
            fillcolor="rgba(148, 163, 184, 0.18)",
            line=dict(color="#64748B", width=2),
            name="Rerata Keseluruhan TO",
        )
    )
    fig.add_trace(
        go.Scatterpolar(
            r=vals_last + [vals_last[0]],
            theta=cats + [cats[0]],
            fill="toself",
            fillcolor="rgba(20, 115, 230, 0.24)",
            line=dict(color="#1473E6", width=2.6),
            name=f"TO Terakhir ({to_akhir})",
        )
    )
    fig.update_layout(
        polar=dict(
            bgcolor="#FAFAFC",
            radialaxis=dict(visible=True, range=[0, 1000], tickfont=dict(size=9)),
        ),
        margin=dict(t=32, b=28, l=36, r=36),
    )
    return terapkan_gaya_plotly(fig, height=340, is_pie=True)


def buat_grafik_bar_subtes(filtered_df: pd.DataFrame, target_skor: float = 750.0) -> go.Figure:
    urutan_to = urutkan_seri_to(filtered_df)
    to_akhir = urutan_to[-1] if urutan_to else ""
    df_last = filtered_df[filtered_df["nama_to"] == to_akhir] if to_akhir else filtered_df

    cats = [UTBK_SHORT_LABELS[c] for c in SUB_UTBK_COLS]
    vals_all = [round(float(filtered_df[c].mean()), 2) for c in SUB_UTBK_COLS]
    vals_last = [round(float(df_last[c].mean()), 2) for c in SUB_UTBK_COLS]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=cats,
            y=vals_all,
            name="Rerata Keseluruhan TO",
            marker_color="#CBD5E1",
            text=[f"{v:.0f}" for v in vals_all],
            textposition="outside",
        )
    )
    fig.add_trace(
        go.Bar(
            x=cats,
            y=vals_last,
            name=f"TO Terakhir ({to_akhir})",
            marker_color="#1473E6",
            text=[f"{v:.0f}" for v in vals_last],
            textposition="outside",
        )
    )
    fig.add_hline(
        y=target_skor,
        line_dash="dash",
        line_color="#059669",
        line_width=2,
        annotation_text=f"Target ({target_skor:g})",
        annotation_position="top right",
    )
    fig.update_layout(barmode="group", yaxis_title="Skor", yaxis=dict(range=[0, 1000]))
    return terapkan_gaya_plotly(fig, height=340)


def buat_grafik_distribusi_kategori(filtered_df: pd.DataFrame) -> go.Figure:
    df_pie = susun_data_pie_dengan_siswa(filtered_df, "total_utbk")
    df_nz = df_pie[df_pie["Jumlah"] > 0].reset_index(drop=True)
    fig = px.pie(
        df_nz,
        names="Kategori Skor",
        values="Jumlah",
        hole=0.52,
        color="Kategori Skor",
        color_discrete_map=WARNA_KATEGORI,
        category_orders={"Kategori Skor": URUTAN_KATEGORI},
        custom_data=["Daftar Peserta"],
    )
    fig.update_traces(
        sort=False,
        direction="clockwise",
        textposition="inside",
        textinfo="percent+value",
        hovertemplate="<b>Rentang %{label}</b><br>Jumlah: %{value} (%{percent})<br><b>Daftar:</b>%{customdata[0]}<extra></extra>",
    )
    fig.update_layout(margin=dict(t=20, b=20, l=12, r=12))
    return terapkan_gaya_plotly(fig, height=320, is_pie=True)


def buat_grafik_pie_subtes(filtered_df: pd.DataFrame) -> go.Figure:
    rows = [
        {
            "Sub-tes": UTBK_SHORT_LABELS[col],
            "Nama Lengkap": UTBK_LABELS[col],
            "Rerata": round(float(filtered_df[col].mean()), 2),
        }
        for col in SUB_UTBK_COLS
    ]
    df_sub_pie = pd.DataFrame(rows)
    fig = px.pie(
        df_sub_pie,
        names="Sub-tes",
        values="Rerata",
        hole=0.48,
        color_discrete_sequence=PALET_GARIS_HARMONIS,
        custom_data=["Nama Lengkap"],
    )
    fig.update_traces(
        textposition="inside",
        textinfo="label+percent",
        hovertemplate="<b>%{customdata[0]}</b><br>Rerata: %{value:.2f} (%{percent})<extra></extra>",
    )
    fig.update_layout(margin=dict(t=20, b=20, l=12, r=12))
    return terapkan_gaya_plotly(fig, height=320, is_pie=True)


def render_tabel_tanpa_garis(
    df_tabel: pd.DataFrame,
    height: int | None = None,
    max_height_px: int | None = None,
    right_cols: list[str] | None = None,
    accent_cols: list[str] | None = None,
    muted_cols: list[str] | None = None,
) -> None:
    effective_height = max_height_px if max_height_px is not None else height
    right_set = set(right_cols or [])
    accent_set = set(accent_cols or [])
    muted_set = set(muted_cols or [])

    for col in df_tabel.columns:
        if pd.api.types.is_numeric_dtype(df_tabel[col]):
            right_set.add(col)

    headers_html = [
        f"<th{' class=\"align-right\"' if col in right_set else ''}>{html.escape(str(col))}</th>"
        for col in df_tabel.columns
    ]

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

    style_attr = f" style='max-height: {effective_height}px;'" if effective_height else ""
    table_html = (
        f"<div class='clean-table-scroll'{style_attr}>"
        f"<table class='clean-borderless'>"
        f"<thead><tr>{''.join(headers_html)}</tr></thead>"
        f"<tbody>{''.join(rows_html)}</tbody>"
        f"</table>"
        f"</div>"
    )
    st.markdown(table_html, unsafe_allow_html=True)


# ==============================================================================
# 7. GENERATOR LAPORAN PDF MULTI-HALAMAN (MATPLOTLIB + FPDF - 8 SUB-TES)
# ==============================================================================
def pdf_text(val: object) -> str:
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
        "…": "...",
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
    mean_val = float(df_sumber["total_utbk"].mean())

    fig, ax = plt.subplots(figsize=(7.6, 3.35), dpi=180)
    fig.patch.set_facecolor("#F8FAFC")

    wedges, _ = ax.pie(
        sizes,
        colors=colors,
        startangle=90,
        counterclock=False,
        wedgeprops=dict(width=0.43, edgecolor="white", linewidth=2),
    )
    ax.text(0, 0.09, "Rerata", ha="center", va="center", fontsize=8.8, color="#64748B", fontweight="bold")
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
        title_fontsize=8.8,
    )
    ax.set_title(
        f"Proporsi Capaian Komposit UTBK ({label_to})",
        fontsize=10.8,
        fontweight="bold",
        color="#0F172A",
        pad=8,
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
    mean_sub = float(df_sumber[col_db].mean())

    fig, ax = plt.subplots(figsize=(4.4, 2.2), dpi=190)
    fig.patch.set_facecolor("#F8FAFC")

    wedges, _ = ax.pie(
        sizes,
        colors=colors,
        startangle=90,
        counterclock=False,
        wedgeprops=dict(width=0.45, edgecolor="white", linewidth=1.5),
    )
    ax.text(0, 0.11, "Rerata", ha="center", va="center", fontsize=7.5, color="#64748B", fontweight="bold")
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
        fontsize=6.8,
    )
    ax.axis("equal")
    plt.tight_layout(pad=0.25)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=190)
    plt.close(fig)
    buf.seek(0)
    return buf


def tulis_markdown_ke_pdf(pdf: FPDF, md_text: str) -> None:
    for raw_line in md_text.splitlines():
        line = raw_line.strip()
        if not line:
            pdf.ln(2.5)
            continue

        if pdf.get_y() > 270:
            pdf.add_page()

        if line in ("---", "***", "___"):
            pdf.set_draw_color(203, 213, 225)
            pdf.line(12, pdf.get_y() + 1, 198, pdf.get_y() + 1)
            pdf.ln(3.5)
            continue

        m_head = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m_head:
            judul = m_head.group(2).replace("**", "")
            pdf.ln(1.5)
            pdf.set_font("Helvetica", "B", 10.2)
            pdf.set_text_color(3, 105, 161)
            pdf.set_x(12)
            pdf.multi_cell(186, 5.5, pdf_text(judul))
            pdf.ln(0.8)
            continue

        is_bullet = bool(re.match(r"^[-*•]\s+", line))
        if is_bullet:
            line = re.sub(r"^[-*•]\s+", "", line)
            pdf.set_left_margin(17)
            pdf.set_x(13)
            pdf.set_font("Helvetica", "B", 8.8)
            pdf.set_text_color(2, 132, 199)
            pdf.write(4.8, "- ")
        else:
            pdf.set_left_margin(12)
            pdf.set_x(12)

        parts = re.split(r"(\*\*.*?\*\*)", line)
        pdf.set_text_color(30, 41, 59)
        for part in parts:
            if not part:
                continue
            if part.startswith("**") and part.endswith("**") and len(part) > 4:
                pdf.set_font("Helvetica", "B", 8.8)
                pdf.write(4.8, pdf_text(part[2:-2]))
            else:
                pdf.set_font("Helvetica", "", 8.8)
                pdf.write(4.8, pdf_text(part))

        pdf.ln(5.2)
        pdf.set_left_margin(12)


class LaporanUTBKPDF(FPDF):
    def header(self) -> None:
        if self.page_no() > 1:
            self.set_font("Helvetica", "B", 8.5)
            self.set_text_color(100, 116, 139)
            self.cell(
                0,
                5.5,
                pdf_text("Laporan Evaluasi & Analisis Capaian UTBK (8 Sub-tes: LBI 1 & LBI 2 Terpisah)"),
                align="L",
            )
            self.ln(4)
            self.set_draw_color(203, 223, 245)
            self.line(12, self.get_y(), 198, self.get_y())
            self.ln(3.5)

    def footer(self) -> None:
        self.set_y(-12)
        self.set_draw_color(203, 223, 245)
        self.line(12, self.get_y(), 198, self.get_y())
        self.set_font("Helvetica", "", 8)
        self.set_text_color(100, 116, 139)
        self.cell(
            95,
            6.5,
            pdf_text(f"Laporan Evaluasi Akademik UTBK | Dicetak {date.today().strftime('%d-%m-%Y')}"),
            align="L",
        )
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
    df_capai: pd.DataFrame,
) -> None:
    pdf.set_fill_color(255, 255, 255)
    pdf.set_draw_color(203, 223, 245)
    pdf.rect(x_card, y_card, w_card, h_card, style="DF")

    pdf.set_fill_color(224, 242, 254)
    pdf.rect(x_card, y_card, w_card, 8.5, style="F")

    mean_sub = float(df_capai[col_db].mean())
    max_sub = float(df_capai[col_db].max())
    dom_kat = df_capai[col_db].apply(kategorikan_skor).value_counts().idxmax()

    pdf.set_xy(x_card + 2.5, y_card + 1.5)
    pdf.set_font("Helvetica", "B", 8.6)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(w_card - 26, 5.5, pdf_text(f"{nomor}. {label_sub[:30]}"))

    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(2, 132, 199)
    pdf.cell(21, 5.5, pdf_text(f"Rerata: {mean_sub:.1f}"), align="R")

    img_sub = buat_chart_donut_subtes_tunggal_pdf(df_capai, col_db)
    pdf.image(img_sub, x=x_card + 2, y=y_card + 10, w=w_card - 4)

    y_ket = y_card + 55.5
    pdf.set_xy(x_card + 2.5, y_ket)
    pdf.set_font("Helvetica", "I", 7.3)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(
        w_card - 5,
        4.5,
        pdf_text(f"Dominan: {dom_kat}  |  Tertinggi: {max_sub:g}  |  5 Tertinggi:"),
    )

    y_tbl = y_ket + 5.2
    x_tbl = x_card + 2.0
    cw = [8.0, 44.0, 21.0, 13.0]
    headers = ["No.", "Nama Peserta", "Seri TO", "Skor"]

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
        pdf.cell(cw[1], 5.6, pdf_text(str(r["nama"])[:24]), fill=fill_r)
        pdf.cell(cw[2], 5.6, pdf_text(str(r["nama_to"])[:12]), fill=fill_r)

        pdf.set_font("Helvetica", "B", 7.2)
        pdf.set_text_color(2, 132, 199)
        pdf.cell(cw[3], 5.6, f"{round(float(r[col_db]), 2):g}", fill=fill_r, align="R")


def generate_laporan_utbk_pdf(
    filtered_df: pd.DataFrame,
    sel_siswa: str = "Semua Peserta",
    sel_kategori: str = "Semua Kelompok",
    target_skor: float = 750.0,
    ringkasan_ai: str = "",
    sel_to_fokus: str = "Semua Seri TO",
) -> bytes:
    df_capai = filtered_df.copy()
    if sel_to_fokus not in ("Semua TO", "Semua TO Terpilih", "Semua Seri TO"):
        df_capai = df_capai[df_capai["nama_to"] == sel_to_fokus]
    if df_capai.empty:
        df_capai = filtered_df.copy()

    mean_utbk = float(df_capai["total_utbk"].mean())
    max_utbk = float(df_capai["total_utbk"].max())
    min_utbk = float(df_capai["total_utbk"].min())
    median_utbk = float(df_capai["total_utbk"].median())
    best_row = df_capai.loc[df_capai["total_utbk"].idxmax()]

    sub_means = {label: float(df_capai[col].mean()) for col, label in UTBK_LABELS.items()}
    sub_terkuat = max(sub_means.items(), key=lambda x: x[1])
    sub_terlemah = min(sub_means.items(), key=lambda x: x[1])

    s_kat_utama = df_capai["total_utbk"].apply(kategorikan_skor)
    kat_dominan = s_kat_utama.value_counts().idxmax()
    jml_dominan = int(s_kat_utama.value_counts().max())
    pct_dominan = (jml_dominan / len(df_capai) * 100.0) if len(df_capai) > 0 else 0.0

    img_donut_utama = buat_chart_donut_utbk_pdf(df_capai, sel_to_fokus)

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
    pdf.cell(0, 7, pdf_text("LAPORAN EVALUASI & ANALISIS CAPAIAN UTBK (8 SUB-TES)"), ln=True)

    pdf.set_x(16)
    pdf.set_font("Helvetica", "", 9.2)
    pdf.set_text_color(51, 65, 85)
    info_filter = (
        f"Kelompok: {sel_kategori}  |  Peserta: {sel_siswa}  |  Target Skor: {target_skor:g}  |  "
        f"Cakupan TO: {sel_to_fokus} ({len(df_capai)} entri)"
    )
    pdf.cell(0, 5.5, pdf_text(info_filter), ln=True)
    pdf.ln(6.5)

    kpi_items = [
        ("RERATA KOMPOSIT", f"{mean_utbk:.2f}", f"Defisit Target: {max(0.0, target_skor - mean_utbk):.2f} poin", (2, 132, 199)),
        ("SKOR TERTINGGI", f"{max_utbk:.2f}", f"{str(best_row['nama'])[:18]} ({best_row['nama_to']})", (5, 150, 105)),
        ("NILAI TENGAH", f"{median_utbk:.2f}", "Median Sampel", (99, 102, 241)),
        ("SKOR TERENDAH", f"{min_utbk:.2f}", "Batas Bawah Sampel", (217, 119, 6)),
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
    pdf.cell(0, 6.5, pdf_text("1. Ringkasan Capaian & Target Skor UTBK"), ln=True)

    gap_target_pdf = target_skor - mean_utbk
    status_target_pdf = (
        f"masih memerlukan peningkatan sebesar {gap_target_pdf:.2f} poin untuk mencapai target {target_skor:g}."
        if gap_target_pdf > 0
        else f"telah melampaui target {target_skor:g} sebesar {abs(gap_target_pdf):.2f} poin."
    )
    ket_ringkasan = (
        f"Berdasarkan {len(df_capai)} data evaluasi UTBK pada cakupan '{sel_to_fokus}', rerata skor komposit tercatat sebesar "
        f"{mean_utbk:.2f} (median {median_utbk:.2f}) dan {status_target_pdf} Sebaran rentang skor terbanyak berada pada interval "
        f"{kat_dominan} sebanyak {jml_dominan} entri ({pct_dominan:.1f}%). "
        f"Sub-tes terkuat adalah {sub_terkuat[0]} ({sub_terkuat[1]:.2f}), sedangkan sub-tes prioritas peningkatan adalah "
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
    pdf.cell(0, 6.5, pdf_text("2. Diagram Distribusi Skor Komposit UTBK (Skala 50)"), ln=True)

    y_img1 = pdf.get_y()
    pdf.image(img_donut_utama, x=14, y=y_img1, w=180)
    pdf.set_y(y_img1 + 81)

    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 6, pdf_text("Sorotan Capaian Komposit UTBK (5 Peringkat Teratas)"), ln=True)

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
    headers_top = ["No.", "Nama Peserta", "NIS", "Seri TO", "Komposit"]
    for h_txt, cw in zip(headers_top, col_w_top):
        pdf.cell(cw, 6.5, pdf_text(h_txt), fill=True, align="R" if h_txt == "Komposit" else "L")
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
        pdf.cell(col_w_top[4], 6.0, f"{float(r['total_utbk']):.2f}", fill=fill_row, align="R")
        pdf.set_font("Helvetica", "", 8.5)
        pdf.ln()

    subtest_items = list(UTBK_LABELS.items())
    w_card, h_card, gap_x, gap_y = 90.0, 96.0, 6.0, 5.0

    for page_half in range(2):
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 11.5)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(
            0,
            6.5,
            pdf_text(f"3. Rincian Diagram & Sorotan 8 Sub-tes UTBK (Bagian {page_half + 1}/2) - {sel_to_fokus}"),
            ln=True,
        )
        pdf.ln(1.5)
        y_grid_start = pdf.get_y()
        start_idx = page_half * 4
        for local_idx in range(4):
            idx = start_idx + local_idx
            if idx >= len(subtest_items):
                break
            col_db, label_sub = subtest_items[idx]
            xc = 12.0 + (local_idx % 2) * (w_card + gap_x)
            yc = y_grid_start + (local_idx // 2) * (h_card + gap_y)
            gambar_kartu_subtes_pdf(pdf, xc, yc, w_card, h_card, idx + 1, label_sub, col_db, df_capai)

    pdf.add_page()
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        0,
        6.5,
        pdf_text("4. Daftar Capaian Skor UTBK Lengkap (8 Sub-tes: PU, PK, PPU, PBM, LBI 1, LBI 2, LBE, PM)"),
        ln=True,
    )
    pdf.ln(1.5)

    df_lampiran = df_capai.sort_values(by="total_utbk", ascending=False).reset_index(drop=True)
    col_w_lamp = [8, 40, 18, 20, 10.5, 10.5, 10.5, 10.5, 11.0, 11.0, 10.5, 10.5, 15.0]
    headers_lamp = ["No", "Nama Peserta", "NIS", "Seri TO", "PU", "PK", "PPU", "PBM", "LBI1", "LBI2", "LBE", "PM", "Rerata"]

    def cetak_header_lampiran() -> None:
        pdf.set_fill_color(228, 240, 253)
        pdf.set_text_color(3, 105, 161)
        pdf.set_font("Helvetica", "B", 7.0)
        for h_txt, cw in zip(headers_lamp, col_w_lamp):
            align_h = "R" if h_txt not in ("No", "Nama Peserta", "NIS", "Seri TO") else "L"
            pdf.cell(cw, 6.2, pdf_text(h_txt), fill=True, align=align_h)
        pdf.ln()

    cetak_header_lampiran()

    for idx, r in df_lampiran.iterrows():
        if pdf.get_y() > 272:
            pdf.add_page()
            cetak_header_lampiran()

        fill_row = idx % 2 == 1
        pdf.set_fill_color(244, 248, 254)
        pdf.set_font("Helvetica", "", 7.0)
        pdf.set_text_color(30, 41, 59)

        pdf.cell(col_w_lamp[0], 5.6, str(idx + 1), fill=fill_row)
        pdf.cell(col_w_lamp[1], 5.6, pdf_text(str(r["nama"])[:22]), fill=fill_row)
        pdf.cell(col_w_lamp[2], 5.6, pdf_text(str(r["nis"])[:9]), fill=fill_row)
        pdf.cell(col_w_lamp[3], 5.6, pdf_text(str(r["nama_to"])[:11]), fill=fill_row)
        for idx_c, col_sub in enumerate(SUB_UTBK_COLS, start=4):
            pdf.cell(col_w_lamp[idx_c], 5.6, f"{float(r[col_sub]):g}", fill=fill_row, align="R")

        pdf.set_font("Helvetica", "B", 7.0)
        pdf.set_text_color(2, 132, 199)
        pdf.cell(col_w_lamp[12], 5.6, f"{float(r['total_utbk']):.2f}", fill=fill_row, align="R")
        pdf.ln()

    if ringkasan_ai and ringkasan_ai.strip():
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 11.5)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(
            0,
            6.5,
            pdf_text("5. Analisis Mendalam & Rekomendasi Strategi Belajar (Gemini AI)"),
            ln=True,
        )
        pdf.ln(2.0)
        tulis_markdown_ke_pdf(pdf, ringkasan_ai)

    return bytes(pdf.output())


# ==============================================================================
# 8. INTEGRASI 5-MODEL GEMINI AI PARALEL, FALLBACK MODEL TERBAIK & MEMORI CACHE
# ==============================================================================
def ringkas_data_untuk_gemini(
    filtered_df: pd.DataFrame,
    utbk_labels: dict[str, str],
    sel_siswa: str,
    sel_kategori: str,
    target_skor: float,
) -> str:
    urutan_to = urutkan_seri_to(filtered_df)
    lines = [
        f"Filter Kelompok: {sel_kategori} | Filter Peserta: {sel_siswa} | Target Skor: {target_skor:g}",
        f"Total Entri: {len(filtered_df)} | Jumlah Peserta Unik: {filtered_df['nama'].nunique()}",
        f"Rerata Komposit Keseluruhan: {filtered_df['total_utbk'].mean():.2f} | "
        f"Median: {filtered_df['total_utbk'].median():.2f} | "
        f"Tertinggi: {filtered_df['total_utbk'].max():.2f} | "
        f"Terendah: {filtered_df['total_utbk'].min():.2f}",
        "\n--- RERATA 8 SUB-TES (KESELURUHAN FILTER) ---",
    ]
    for col_db, lbl in utbk_labels.items():
        lines.append(
            f"- {lbl}: Rerata={filtered_df[col_db].mean():.2f}, "
            f"Maks={filtered_df[col_db].max():.2f}, Min={filtered_df[col_db].min():.2f}"
        )

    lines.append("\n--- PERKEMBANGAN PER SERI TRY OUT ---")
    for seri in urutan_to:
        sub = filtered_df[filtered_df["nama_to"] == seri]
        sub_str = ", ".join(
            f"{UTBK_SHORT_LABELS[c]}={sub[c].mean():.1f}" for c in SUB_UTBK_COLS
        )
        lines.append(
            f"- {seri} (n={len(sub)}): Komposit={sub['total_utbk'].mean():.2f} ({sub_str})"
        )

    if filtered_df["nama"].nunique() > 1:
        lines.append("\n--- RINGKASAN PER PESERTA (15 TERATAS) ---")
        grp_siswa = (
            filtered_df.groupby(["nis", "nama"], as_index=False)["total_utbk"]
            .agg(rata2="mean", maks="max", jml_to="count")
            .sort_values("rata2", ascending=False)
            .head(15)
        )
        for _, r in grp_siswa.iterrows():
            lines.append(
                f"- {r['nama']} ({r['nis']}): Rerata={r['rata2']:.2f}, Maks={r['maks']:.2f}, TO={int(r['jml_to'])}"
            )
    else:
        lines.append("\n--- DETAIL RIWAYAT TRY OUT PESERTA ---")
        df_s = urutkan_df_by_to(filtered_df, urutan_to)
        for _, r in df_s.iterrows():
            det = ", ".join(f"{UTBK_SHORT_LABELS[c]}={float(r[c]):g}" for c in SUB_UTBK_COLS)
            lines.append(
                f"- {r['nama_to']} ({r['tanggal']}): Komposit={float(r['total_utbk']):.2f} | {det}"
            )

    return "\n".join(lines)


def _init_ai_memory_table() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ai_memory_cache (
                cache_key TEXT PRIMARY KEY,
                subjek TEXT NOT NULL,
                pertanyaan TEXT NOT NULL,
                responses_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def get_all_gemini_api_keys() -> list[str]:
    keys: list[str] = []
    for setting_name in ("gemini_api_key", "gemini_api_key_2", "gemini_api_key_3"):
        val = get_setting(setting_name, "").strip()
        if val and val not in keys:
            keys.append(val)

    try:
        for sec_name in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3"):
            s_val = str(st.secrets.get(sec_name, "")).strip()
            if s_val and s_val not in keys:
                keys.append(s_val)
    except Exception:
        pass

    for env_name in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3"):
        e_val = os.environ.get(env_name, "").strip()
        if e_val and e_val not in keys:
            keys.append(e_val)

    return keys


def _ekstrak_model_valid_dari_client(client: genai.Client) -> list[str]:
    hasil: list[str] = []
    for m in client.models.list():
        raw_name = getattr(m, "name", "") or ""
        clean_name = raw_name.replace("models/", "", 1).strip()
        if not clean_name:
            continue
        low = clean_name.lower()
        if any(bad in low for bad in KATA_KUNCI_MODEL_ABAIKAN):
            continue
        actions = getattr(m, "supported_actions", None) or getattr(
            m, "supported_generation_methods", None
        )
        if actions is not None and "generateContent" not in actions:
            continue
        if clean_name not in hasil:
            hasil.append(clean_name)
    return hasil


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_daftar_model_cached(keys_sig: str, api_keys_tuple: tuple[str, ...]) -> tuple[list[str], str | None]:
    terurut: list[str] = list(MODEL_TERBAIK_ANALISIS)
    if not api_keys_tuple:
        return terurut, "Kunci API Gemini belum dikonfigurasi oleh Administrator."

    last_err: str | None = None
    for key_item in api_keys_tuple:
        try:
            client = genai.Client(api_key=key_item)
            for nama_m in _ekstrak_model_valid_dari_client(client):
                if nama_m not in terurut:
                    terurut.append(nama_m)
            if len(terurut) > len(MODEL_TERBAIK_ANALISIS):
                last_err = None
                break
        except Exception as e:
            last_err = str(e)

    return terurut, last_err


def get_daftar_model_gemini_tersedia() -> tuple[list[str], str | None]:
    keys = get_all_gemini_api_keys()
    sig = hashlib.sha256("|".join(keys).encode("utf-8")).hexdigest()[:16]
    return _fetch_daftar_model_cached(sig, tuple(keys))


def _dedup_model_list(models: list[str]) -> list[str]:
    out: list[str] = []
    for m in models:
        m_clean = (m or "").strip()
        if not m_clean:
            continue
        low = m_clean.lower()
        if any(bad in low for bad in KATA_KUNCI_MODEL_ABAIKAN):
            continue
        if m_clean not in out:
            out.append(m_clean)
    return out


def _susun_konfigurasi_5_worker(model_prioritas: str, daftar_aktif: list[str]) -> list[dict]:
    prio_clean = (model_prioritas or "").strip()
    if any(bad in prio_clean.lower() for bad in KATA_KUNCI_MODEL_ABAIKAN):
        prio_clean = ""

    chain_fast = _dedup_model_list(MODEL_TERCEPAT_POOL + daftar_aktif)
    chain_deep = _dedup_model_list(
        ([prio_clean] if prio_clean else []) + MODEL_TERBAIK_ANALISIS + daftar_aktif
    )
    chain_cmp1 = _dedup_model_list(
        ["gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.6-flash", "gemini-3-flash"]
        + MODEL_TERBAIK_ANALISIS
        + daftar_aktif
    )
    chain_cmp2 = _dedup_model_list(
        ["gemma-4-31b-it", "gemini-3.6-flash", "gemini-3-flash", "gemini-3.8-flash"]
        + MODEL_TERBAIK_ANALISIS
        + daftar_aktif
    )
    chain_cmp3 = _dedup_model_list(
        ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite", "gemini-3-flash", "gemini-3.1-flash-lite"]
        + MODEL_TERBAIK_ANALISIS
        + daftar_aktif
    )

    return [
        {
            "worker_idx": 0,
            "slot_type": "fast",
            "slot_label": "Ringkasan Eksekutif (Cepat)",
            "models": chain_fast,
            "style_instruction": (
                "Gaya: RINGKASAN EKSEKUTIF PROFESIONAL & RINGKAS. Gunakan Bahasa Indonesia baku dan akademik "
                "tanpa emoji. Sajikan poin inti angka capaian, status kesiapan terhadap target, serta 3 rekomendasi "
                "prioritas dalam maksimal 200 kata."
            ),
        },
        {
            "worker_idx": 1,
            "slot_type": "deep",
            "slot_label": "Analisis Akademik Komprehensif",
            "models": chain_deep,
            "style_instruction": (
                "Gaya: ANALISIS AKADEMIK MENDALAM & TERSTRUKTUR. Gunakan Bahasa Indonesia baku dan profesional tanpa emoji. "
                "Lakukan evaluasi menyeluruh lintas seri Try Out dan 8 sub-tes (PU, PK, PPU, PBM, LBI 1, LBI 2, LBE, PM), "
                "jelaskan implikasi capaian secara objektif dan komunikatif, identifikasi sub-tes penghambat utama, "
                "serta susun rencana pembelajaran terukur."
            ),
        },
        {
            "worker_idx": 2,
            "slot_type": "compare",
            "slot_label": "Perspektif 1: Proyeksi & Strategi Target",
            "models": chain_cmp1,
            "style_instruction": (
                "Gaya: PERSPEKTIF 1 (STRATEGI & PROYEKSI SKOR). Gunakan bahasa akademik baku tanpa emoji. "
                "Fokus pada perbandingan antarpaket Try Out, defisit poin terhadap target, dan alokasi porsi latihan harian."
            ),
        },
        {
            "worker_idx": 3,
            "slot_type": "compare",
            "slot_label": "Perspektif 2: Pemetaan Keunggulan",
            "models": chain_cmp2,
            "style_instruction": (
                "Gaya: PERSPEKTIF 2 (PROFIL KOMPETENSI UNGGUL). Gunakan bahasa akademik baku tanpa emoji. "
                "Soroti sub-tes dengan performa terkuat, konsistensi skor, serta strategi mempertahankan stabilitas capaian."
            ),
        },
        {
            "worker_idx": 4,
            "slot_type": "compare",
            "slot_label": "Perspektif 3: Mitigasi Kelemahan",
            "models": chain_cmp3,
            "style_instruction": (
                "Gaya: PERSPEKTIF 3 (MITIGASI KELEMAHAN & PERCEPATAN SKOR). Gunakan bahasa akademik baku tanpa emoji. "
                "Identifikasi sub-tes dengan kontribusi terendah dan rumuskan langkah taktis peningkatan skor tercepat."
            ),
        },
    ]


def _jalankan_satu_worker_ai(
    worker_cfg: dict,
    base_prompt: str,
    api_keys: list[str],
    stagger_sec: float,
) -> dict | None:
    if stagger_sec > 0:
        time.sleep(stagger_sec)

    t0 = time.perf_counter()
    worker_idx = worker_cfg["worker_idx"]
    prompt_slot = f"{base_prompt}\n\nInstruksi Khusus Jalur Ini:\n{worker_cfg['style_instruction']}"

    n_keys = len(api_keys)
    ordered_keys = [api_keys[(worker_idx + offset) % n_keys] for offset in range(n_keys)]

    kandidat_models = worker_cfg["models"][:10]
    for model_try in kandidat_models:
        prompt_kirim = prompt_slot[:34000] if model_try.lower().startswith("gemma-") else prompt_slot
        for key_try in ordered_keys:
            try:
                client = genai.Client(api_key=key_try)
                resp = client.models.generate_content(model=model_try, contents=prompt_kirim)
                if resp and resp.text and resp.text.strip():
                    elapsed = round(time.perf_counter() - t0, 2)
                    return {
                        "worker_idx": worker_idx,
                        "slot_type": worker_cfg["slot_type"],
                        "slot_label": worker_cfg["slot_label"],
                        "model": model_try,
                        "elapsed_sec": elapsed,
                        "text": resp.text.strip(),
                    }
            except Exception as exc:
                err_up = str(exc).upper()
                if any(k in err_up for k in ("429", "RESOURCE_EXHAUSTED", "503", "UNAVAILABLE")):
                    time.sleep(0.6)
                continue

    return None


def simpan_memori_ai(cache_key: str, subjek: str, pertanyaan: str, responses: list[dict], created_at: str) -> None:
    _init_ai_memory_table()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO ai_memory_cache (cache_key, subjek, pertanyaan, responses_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(cache_key) DO UPDATE SET
                responses_json=excluded.responses_json,
                created_at=excluded.created_at
            """,
            (cache_key, subjek, pertanyaan, json.dumps(responses, ensure_ascii=False), created_at),
        )
        conn.commit()


def ambil_memori_ai(cache_key: str) -> dict | None:
    _init_ai_memory_table()
    with get_connection() as conn:
        row = conn.execute(
            "SELECT responses_json, created_at FROM ai_memory_cache WHERE cache_key=?",
            (cache_key,),
        ).fetchone()
    if not row:
        return None
    try:
        resps = json.loads(row[0])
        if isinstance(resps, list) and len(resps) >= 5:
            return {"responses": resps, "created_at": row[1]}
    except Exception:
        pass
    return None


def ambil_riwayat_memori_ai(limit: int = 12) -> list[dict]:
    _init_ai_memory_table()
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT subjek, pertanyaan, responses_json, created_at FROM ai_memory_cache ORDER BY rowid DESC LIMIT ?",
            (limit,),
        ).fetchall()
    hasil: list[dict] = []
    for subj, q_txt, r_json, c_at in rows:
        try:
            resps = json.loads(r_json)
            if resps:
                hasil.append(
                    {
                        "subjek": subj,
                        "pertanyaan": q_txt,
                        "responses": resps,
                        "created_at": c_at,
                    }
                )
        except Exception:
            continue
    return hasil


def hapus_semua_memori_ai() -> None:
    _init_ai_memory_table()
    with get_connection() as conn:
        conn.execute("DELETE FROM ai_memory_cache")
        conn.commit()
    st.session_state.pop("ram_ai_cache", None)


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
    on_progress: Callable[[list[dict], int, float], None] | None = None,
) -> dict:
    api_keys = get_all_gemini_api_keys()
    if not api_keys:
        return {
            "ok": False,
            "error": "Kunci API Gemini belum dikonfigurasi. Silakan masuk sebagai Administrator dan lengkapi pengaturan API.",
        }

    pertanyaan_clean = "" if paksa_laporan_formal else catatan_tambahan.strip()
    ringkasan_stat = ringkas_data_untuk_gemini(
        filtered_df=filtered_df,
        utbk_labels=utbk_labels,
        sel_siswa=sel_siswa,
        sel_kategori=sel_kategori,
        target_skor=target_skor,
    )

    raw_sig = (
        f"{sel_kategori}|{sel_siswa}|{target_skor:g}|{pertanyaan_clean}|"
        f"{hashlib.sha256(ringkasan_stat.encode('utf-8')).hexdigest()[:16]}"
    )
    cache_key = hashlib.sha256(raw_sig.encode("utf-8")).hexdigest()

    if not bypass_cache:
        ram_store = st.session_state.setdefault("ram_ai_cache", {})
        if cache_key in ram_store and len(ram_store[cache_key].get("responses", [])) >= 5:
            cached_ram = ram_store[cache_key]
            return {
                "ok": True,
                "from_cache": True,
                "cache_source": "memory_ram",
                "created_at": cached_ram["created_at"],
                "total_elapsed_sec": 0.01,
                "total_workers": 5,
                "responses": cached_ram["responses"],
            }

        db_cached = ambil_memori_ai(cache_key)
        if db_cached:
            st.session_state.setdefault("ram_ai_cache", {})[cache_key] = db_cached
            return {
                "ok": True,
                "from_cache": True,
                "cache_source": "memory_db",
                "created_at": db_cached["created_at"],
                "total_elapsed_sec": 0.02,
                "total_workers": 5,
                "responses": db_cached["responses"],
            }

    if pertanyaan_clean:
        subjek_konteks = (
            f"peserta **{sel_siswa}**"
            if sel_siswa not in ("Semua Siswa", "Semua Peserta")
            else "kelompok peserta sesuai filter aktif"
        )
        base_prompt = (
            f"Anda adalah Konsultan Evaluasi Akademik UTBK SNBT profesional.\n"
            f"Subjek evaluasi: {subjek_konteks} dengan target skor **{target_skor:g}**.\n\n"
            f"Pertanyaan / Fokus Kajian:\n\"{pertanyaan_clean}\"\n\n"
            f"Data Nilai Aktual (8 Sub-tes: PU, PK, PPU, PBM, LBI 1, LBI 2, LBE, PM):\n{ringkasan_stat}\n\n"
            f"Kaidah Penulisan Wajib: Gunakan Bahasa Indonesia baku, profesional, objektif, dan akademik. "
            f"Dilarang keras menggunakan emoji. Gunakan angka presisi dari dataset (pisahkan LBI 1 dan LBI 2), "
            f"sajikan dalam format Markdown yang ringkas dan terstruktur (maksimal 4 kolom jika membuat tabel), "
            f"dan langsung mulai pada pokok analisis tanpa kalimat pembuka."
        )
    else:
        base_prompt = (
            f"Anda adalah Konsultan Evaluasi Akademik UTBK SNBT profesional.\n"
            f"Target skor UTBK: **{target_skor:g}**.\n\n"
            f"Data Nilai Aktual (8 Sub-tes: PU, PK, PPU, PBM, LBI 1, LBI 2, LBE, PM):\n{ringkasan_stat}\n\n"
            f"Susun laporan evaluasi akademik dalam Bahasa Indonesia baku tanpa emoji, mencakup: "
            f"(1) Status Capaian terhadap Target {target_skor:g}, "
            f"(2) Analisis Komparatif 8 Sub-tes (termasuk perbandingan LBI 1 dan LBI 2), "
            f"(3) Identifikasi Sub-tes Prioritas Peningkatan, dan "
            f"(4) Rencana Pembelajaran Terstruktur Dua Pekan ke Depan. Gunakan tabel maksimal 4 kolom jika diperlukan."
        )

    daftar_aktif, _ = get_daftar_model_gemini_tersedia()
    workers_cfg = _susun_konfigurasi_5_worker(model_name, daftar_aktif)
    stagger_step = 0.30 if len(api_keys) == 1 else (0.12 if len(api_keys) == 2 else 0.0)

    t_start = time.perf_counter()
    hasil_terkumpul: list[dict] = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        future_map = {
            executor.submit(
                _jalankan_satu_worker_ai,
                w_cfg,
                base_prompt,
                api_keys,
                idx * stagger_step,
            ): w_cfg
            for idx, w_cfg in enumerate(workers_cfg)
        }

        for fut in concurrent.futures.as_completed(future_map):
            res_w = fut.result()
            if res_w is not None:
                hasil_terkumpul.append(res_w)
                hasil_terkumpul.sort(key=lambda item: item["worker_idx"])
                if on_progress is not None:
                    on_progress(list(hasil_terkumpul), 5, round(time.perf_counter() - t_start, 2))

    total_elapsed = round(time.perf_counter() - t_start, 2)
    if not hasil_terkumpul:
        return {
            "ok": False,
            "error": "Seluruh jalur layanan AI sedang sibuk atau mencapai batas kuota sementara. Silakan coba kembali beberapa saat lagi.",
        }

    created_str = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    simpan_memori_ai(
        cache_key=cache_key,
        subjek=sel_siswa,
        pertanyaan=pertanyaan_clean,
        responses=hasil_terkumpul,
        created_at=created_str,
    )
    st.session_state.setdefault("ram_ai_cache", {})[cache_key] = {
        "responses": hasil_terkumpul,
        "created_at": created_str,
    }

    return {
        "ok": True,
        "from_cache": False,
        "created_at": created_str,
        "total_elapsed_sec": total_elapsed,
        "total_workers": 5,
        "responses": hasil_terkumpul,
    }


# ==============================================================================
# 9. RENDER ANTARMUKA ALA ADOBE (PROFESIONAL, AKADEMIK, TANPA EMOJI)
# ==============================================================================
def render_sidebar(df_all: pd.DataFrame) -> None:
    with st.sidebar:
        st.markdown("### Portal Evaluasi UTBK")
        st.caption("Panel Navigasi Sekunder")
        st.markdown("---")

        role_aktif = st.session_state.get("role", "pelihat")
        email_aktif = st.session_state.get("email", "Pengunjung Umum")
        is_admin = st.session_state.get("logged_in", False) and role_aktif == "admin"

        if is_admin:
            st.success(f"Pengguna: **{email_aktif}**\n\nHak Akses: **Administrator**")
            if st.button("Halaman Utama Evaluasi", use_container_width=True):
                st.session_state.active_page_mode = "dashboard"
                st.rerun()
            if st.button("Panel Pengelola Data", use_container_width=True):
                st.session_state.active_page_mode = "admin"
                st.rerun()
            if st.button("Keluar Sesi Administrator", use_container_width=True):
                logout_user()

            st.markdown("---")
            n_keys = len(get_all_gemini_api_keys())
            sync_on = get_setting("gsheet_sync_enabled", "0") == "1"
            st.caption(f"- Total entri basis data: **{len(df_all)}** baris")
            st.caption(f"- Slot Kunci API Gemini: **{n_keys}/3** aktif")
            st.caption(f"- Sinkronisasi Sheets: **{'Aktif' if sync_on else 'Nonaktif'}**")
        else:
            st.info(
                "**Akses Publik (Baca Saja)**\n\n"
                "Seluruh grafik analisis, ringkasan capaian, dan unduhan laporan tersedia langsung pada halaman utama."
            )
            with st.expander("Masuk Administrator", expanded=False):
                with st.form("form_login_sidebar"):
                    in_user = st.text_input("Nama Pengguna / Email", placeholder="fawwaz.i.azzaka")
                    in_pass = st.text_input("Kata Sandi", type="password", placeholder="••••••••")
                    if st.form_submit_button("Masuk", type="primary", use_container_width=True):
                        if not login_user(in_user, in_pass):
                            st.error("Nama pengguna atau kata sandi tidak sesuai.")


def render_adobe_topbar(df_all: pd.DataFrame) -> None:
    is_admin = st.session_state.get("logged_in", False) and st.session_state.get("role") == "admin"
    sync_aktif = get_setting("gsheet_sync_enabled", "0") == "1"

    if is_admin:
        c_brand, c_btn1, c_btn2, c_btn3 = st.columns([2.9, 1.15, 1.15, 0.85])
        with c_brand:
            sync_html = '<span class="sync-pill-active">Sinkronisasi Aktif</span>' if sync_aktif else ""
            st.markdown(
                f"""
                <div class="adobe-brand-row">
                    <span class="adobe-brand-mark">U</span>
                    <span class="adobe-brand-title">Portal Evaluasi Akademik UTBK</span>
                    <span class="adobe-brand-tag">Admin: {html.escape(str(st.session_state.get('email', 'Admin')))}</span>
                    {sync_html}
                </div>
                """,
                unsafe_allow_html=True,
            )
        with c_btn1:
            is_dash = st.session_state.get("active_page_mode", "dashboard") == "dashboard"
            if st.button(
                "Halaman Evaluasi",
                type="primary" if is_dash else "secondary",
                use_container_width=True,
                key="top_go_dash",
            ):
                st.session_state.active_page_mode = "dashboard"
                st.rerun()
        with c_btn2:
            is_adm_pg = st.session_state.get("active_page_mode", "dashboard") == "admin"
            if st.button(
                "Panel Pengelola",
                type="primary" if is_adm_pg else "secondary",
                use_container_width=True,
                key="top_go_admin",
            ):
                st.session_state.active_page_mode = "admin"
                st.rerun()
        with c_btn3:
            if st.button("Keluar", use_container_width=True, key="top_logout"):
                logout_user()
    else:
        c_brand, c_login = st.columns([4.2, 1.2])
        with c_brand:
            jml_s = df_all["nama"].nunique() if not df_all.empty else 0
            sync_html = '<span class="sync-pill-active">Data Terkini</span>' if sync_aktif else ""
            st.markdown(
                f"""
                <div class="adobe-brand-row">
                    <span class="adobe-brand-mark">U</span>
                    <span class="adobe-brand-title">Portal Evaluasi Akademik UTBK</span>
                    <span class="adobe-brand-tag">{jml_s} Peserta Terdaftar</span>
                    {sync_html}
                </div>
                """,
                unsafe_allow_html=True,
            )
        with c_login:
            lbl_btn = "Tutup Panel Masuk" if st.session_state.get("show_login_inline") else "Masuk Administrator"
            if st.button(lbl_btn, use_container_width=True, key="top_toggle_login"):
                st.session_state.show_login_inline = not st.session_state.get("show_login_inline", False)
                st.rerun()

    st.markdown("<div class='topbar-divider'></div>", unsafe_allow_html=True)

    if not is_admin and st.session_state.get("show_login_inline"):
        with st.container(border=True):
            st.markdown("#### Otentikasi Pengelola Sistem")
            st.caption("Akses ini dikhususkan bagi administrator untuk mengunggah atau menyunting basis data. Pengunjung umum dapat mengakses seluruh laporan secara langsung.")
            with st.form("form_login_inline"):
                l1, l2, l3 = st.columns([1.4, 1.4, 0.9])
                in_u = l1.text_input("Nama Pengguna / Email", placeholder="fawwaz.i.azzaka")
                in_p = l2.text_input("Kata Sandi", type="password", placeholder="••••••••")
                l3.markdown("<div style='height:27px;'></div>", unsafe_allow_html=True)
                if l3.form_submit_button("Masuk Sekarang", type="primary", use_container_width=True):
                    if not login_user(in_u, in_p):
                        st.error("Nama pengguna atau kata sandi tidak sesuai.")


def render_adobe_footer(df_all: pd.DataFrame) -> None:
    jml_siswa = df_all["nama"].nunique() if not df_all.empty else 0
    jml_to = df_all["nama_to"].nunique() if not df_all.empty else 0

    kamus_left = "".join(
        f"<div class='footer-item'><strong>{html.escape(UTBK_SHORT_LABELS[c])}</strong> — {html.escape(UTBK_PLAIN_DESCRIPTIONS[c])}</div>"
        for c in SUB_UTBK_COLS[:4]
    )
    kamus_right = "".join(
        f"<div class='footer-item'><strong>{html.escape(UTBK_SHORT_LABELS[c])}</strong> — {html.escape(UTBK_PLAIN_DESCRIPTIONS[c])}</div>"
        for c in SUB_UTBK_COLS[4:]
    )

    st.markdown(
        f"""
        <div class="adobe-footer">
            <div class="footer-grid">
                <div>
                    <div class="footer-col-title">Kamus Sub-tes Potensi Skolastik (TPS)</div>
                    {kamus_left}
                </div>
                <div>
                    <div class="footer-col-title">Kamus Sub-tes Literasi &amp; Matematika</div>
                    {kamus_right}
                </div>
                <div>
                    <div class="footer-col-title">Panduan Interpretasi Zona Skor</div>
                    <div class='footer-item'>- <strong>700 ke atas (Hijau)</strong>: Capaian unggul, daya saing sangat kuat.</div>
                    <div class='footer-item'>- <strong>550 - 699 (Biru)</strong>: Capaian baik, memerlukan optimalisasi pada sub-tes tertentu.</div>
                    <div class='footer-item'>- <strong>Di bawah 550 (Kuning/Merah)</strong>: Memerlukan penguatan konsep fundamental secara intensif.</div>
                </div>
                <div>
                    <div class="footer-col-title">Metadata Sistem Evaluasi</div>
                    <div class='footer-item'>- Jumlah peserta tercatat: <strong>{jml_siswa} peserta</strong></div>
                    <div class='footer-item'>- Jumlah seri Try Out: <strong>{jml_to} seri evaluasi</strong></div>
                    <div class='footer-item'>- Struktur asesmen: <strong>8 Sub-tes UTBK SNBT</strong> (LBI 1 dan LBI 2 dievaluasi terpisah)</div>
                </div>
            </div>
            <div class="footer-bottom">
                <span>Portal Evaluasi Akademik Try Out &amp; UTBK SNBT</span>
                <span>Sistem Pelaporan Terpadu untuk Peserta, Tenaga Pendidik, dan Orang Tua</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_dashboard_page(df_all: pd.DataFrame) -> None:
    if df_all.empty:
        st.markdown(
            """
            <div class="adobe-hero">
                <div class="hero-mountain-back"></div>
                <div class="hero-mountain-front"></div>
                <div class="hero-content">
                    <div class="adobe-hero-eyebrow">Portal Evaluasi Akademik • 8 Sub-tes SNBT</div>
                    <div class="adobe-hero-title">Evaluasi Capaian UTBK Secara Terukur.</div>
                    <div class="adobe-hero-sub">
                        Basis data saat ini belum memuat rekaman hasil Try Out. Pengelola dapat menekan tombol
                        <b>Masuk Administrator</b> pada bilah kanan atas untuk mengimpor berkas Excel atau CSV.
                    </div>
                </div>
            </div>
            <div class="empty-state-box">
                <div class="empty-state-title">Basis Data Masih Kosong</div>
                <div class="empty-state-desc">
                    Setelah administrator mengunggah data evaluasi atau mengaktifkan sinkronisasi Google Sheets,
                    seluruh visualisasi statistik, tren perkembangan, dan laporan PDF akan tersedia secara otomatis.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    # Hitung statistik awal untuk Hero (atau gunakan data terfilter setelah filter)
    # 1. HERO BANNER ALA ADOBE DI PALING ATAS (LANGSUNG DI BAWAH TOPBAR)
    f_kat_saved = st.session_state.get("filter_kat_val", "Semua Kelompok")
    f_sis_saved = st.session_state.get("filter_sis_val", "Semua Peserta")
    f_tgt_saved = float(st.session_state.get("filter_tgt_val", 750.0))

    df_hero_s1 = (
        df_all
        if f_kat_saved == "Semua Kelompok" or f_kat_saved not in df_all["kategori"].values
        else df_all[df_all["kategori"] == f_kat_saved]
    )
    df_hero_s2 = (
        df_hero_s1
        if f_sis_saved == "Semua Peserta" or f_sis_saved not in df_hero_s1["nama"].values
        else df_hero_s1[df_hero_s1["nama"] == f_sis_saved]
    )

    hero_mean = float(df_hero_s2["total_utbk"].mean())
    hero_gap = hero_mean - f_tgt_saved
    hero_pred, _ = predikat_akademik_skor(hero_mean)
    hero_sub_means = {col: float(df_hero_s2[col].mean()) for col in SUB_UTBK_COLS}
    hero_best_col = max(hero_sub_means, key=hero_sub_means.get)

    judul_hero = (
        f"Laporan Kinerja Akademik: {html.escape(f_sis_saved)}."
        if f_sis_saved != "Semua Peserta" and f_sis_saved in df_hero_s1["nama"].values
        else "Evaluasi Kinerja & Kesiapan UTBK."
    )
    sub_hero = (
        f"Rerata skor komposit tercatat sebesar <b>{hero_mean:.1f}</b> ({hero_pred}). "
        + (
            f"Capaian telah melampaui target akademik {f_tgt_saved:g} sebesar +{hero_gap:.1f} poin."
            if hero_gap >= 0
            else f"Diperlukan peningkatan sebesar <b>{abs(hero_gap):.1f} poin</b> untuk mencapai target {f_tgt_saved:g}."
        )
    )

    st.markdown(
        f"""
        <div class="adobe-hero">
            <div class="hero-mountain-back"></div>
            <div class="hero-mountain-front"></div>
            <div class="hero-content">
                <div class="adobe-hero-eyebrow">Sistem Evaluasi Akademik • 8 Sub-tes UTBK SNBT</div>
                <div class="adobe-hero-title">{judul_hero}</div>
                <div class="adobe-hero-sub">{sub_hero}</div>
                <div class="adobe-hero-pills">
                    <span class="hero-info-chip">Target Akademik: {f_tgt_saved:g}</span>
                    <span class="hero-info-chip">Peserta: {df_hero_s2['nama'].nunique()} Orang</span>
                    <span class="hero-info-chip">Cakupan: {df_hero_s2['nama_to'].nunique()} Seri Try Out</span>
                    <span class="hero-info-chip">Kompetensi Tertinggi: {html.escape(UTBK_SHORT_LABELS[hero_best_col])} ({hero_sub_means[hero_best_col]:.0f})</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 2. BARIS NAVIGASI UTAMA ALA "GET STARTED FAST WITH FREE TOOLS" (5 TOMBOL TIMBUL)
    st.markdown(
        "<div class='nav-strip-heading'>Navigasi Modul Evaluasi "
        "<span class='nav-strip-sub'>(pilih salah satu tombol di bawah ini untuk berpindah tampilan):</span></div>",
        unsafe_allow_html=True,
    )

    nav_items = [
        ("ringkasan", "Ringkasan Capaian"),
        ("tren", "Tren Perkembangan"),
        ("kuat_lemah", "Pemetaan Sub-tes"),
        ("ai", "Konsultan AI"),
        ("unduh", "Rekapitulasi & PDF"),
    ]
    nav_cols = st.columns(len(nav_items))
    active_nav = st.session_state.get("active_nav", "ringkasan")

    for col_ui, (nav_key, nav_label) in zip(nav_cols, nav_items):
        is_selected = active_nav == nav_key
        if col_ui.button(
            nav_label,
            type="primary" if is_selected else "secondary",
            use_container_width=True,
            key=f"nav_btn_{nav_key}",
        ):
            st.session_state.active_nav = nav_key
            st.rerun()

    # 3. TOOLBAR FILTER MINIMALIS DI BAWAH NAVIGASI
    with st.container(border=True):
        f1, f2, f3, f4 = st.columns([1.2, 1.55, 0.95, 0.85])
        with f1:
            opsi_kat = ["Semua Kelompok"] + sorted(df_all["kategori"].dropna().unique().tolist())
            sel_kategori_ui = st.selectbox("Kelompok Peserta", opsi_kat, key="filter_kat_val")
            sel_kategori = "Semua Kategori" if sel_kategori_ui == "Semua Kelompok" else sel_kategori_ui
        df_step1 = df_all if sel_kategori == "Semua Kategori" else df_all[df_all["kategori"] == sel_kategori]

        with f2:
            opsi_siswa_raw = ["Semua Peserta"] + sorted(df_step1["nama"].dropna().unique().tolist())
            if st.session_state.get("filter_sis_val") not in opsi_siswa_raw:
                st.session_state["filter_sis_val"] = "Semua Peserta"
            sel_siswa_ui = st.selectbox("Nama Peserta", opsi_siswa_raw, key="filter_sis_val")
            sel_siswa = "Semua Siswa" if sel_siswa_ui == "Semua Peserta" else sel_siswa_ui
        df_step2 = df_step1 if sel_siswa == "Semua Siswa" else df_step1[df_step1["nama"] == sel_siswa]

        with f3:
            target_skor = float(
                st.number_input("Target Skor UTBK", min_value=300.0, max_value=1000.0, value=750.0, step=10.0, key="filter_tgt_val")
            )
        with f4:
            st.markdown("<div style='height:27px;'></div>", unsafe_allow_html=True)
            show_adv = st.checkbox("Opsi Lanjutan", value=False)

        sel_nis = "Semua NIS"
        mode_skala = "Otomatis (Fokus Rentang Nilai)"
        if show_adv:
            adv1, adv2 = st.columns(2)
            with adv1:
                opsi_nis = ["Semua NIS"] + sorted(df_step2["nis"].dropna().unique().tolist())
                sel_nis = st.selectbox("Nomor Induk Siswa (NIS)", opsi_nis)
            with adv2:
                mode_skala = st.selectbox(
                    "Skala Sumbu Vertikal Grafik",
                    ["Otomatis (Fokus Rentang Nilai)", "Penuh (Skala 0 hingga 1000)"],
                )

    filtered_df = df_step2 if sel_nis == "Semua NIS" else df_step2[df_step2["nis"] == sel_nis]
    if filtered_df.empty:
        st.warning("Tidak terdapat rekaman data yang sesuai dengan kriteria filter tersebut.")
        return

    # Hitung Metrik Utama Data Terfilter
    mean_skor = float(filtered_df["total_utbk"].mean())
    median_skor = float(filtered_df["total_utbk"].median())
    idx_max = filtered_df["total_utbk"].idxmax()
    idx_min = filtered_df["total_utbk"].idxmin()
    rec_max = filtered_df.loc[idx_max]
    rec_min = filtered_df.loc[idx_min]
    gap_target = mean_skor - target_skor
    kat_dom = filtered_df["total_utbk"].apply(kategorikan_skor).mode().iloc[0]

    sub_means = {col: float(filtered_df[col].mean()) for col in SUB_UTBK_COLS}
    col_terkuat = max(sub_means, key=sub_means.get)
    col_terlemah = min(sub_means, key=sub_means.get)
    predikat_txt, _ = predikat_akademik_skor(mean_skor)

    active_nav = st.session_state.get("active_nav", "ringkasan")

    # ==========================================================================
    # TAMPILAN 1: RINGKASAN CAPAIAN (3 KARTU GRADIEN ADOBE + SEBARAN 8 SUB-TES)
    # ==========================================================================
    if active_nav == "ringkasan":
        ac1, ac2, ac3 = st.columns(3)
        with ac1:
            status_kartu1 = (
                f"Melampaui target akademik sebesar +{gap_target:.1f} poin."
                if gap_target >= 0
                else f"Memerlukan tambahan {abs(gap_target):.1f} poin untuk mencapai target {target_skor:g}."
            )
            st.markdown(
                f"""
                <div class="adobe-card-yellow">
                    <div class="acard-kicker">1. Indeks Capaian Komposit</div>
                    <div class="acard-big">{mean_skor:.2f}</div>
                    <div class="acard-desc">{status_kartu1}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Analisis Tren Perkembangan ->", use_container_width=True, key="card_btn_tren"):
                st.session_state.active_nav = "tren"
                st.rerun()

        with ac2:
            st.markdown(
                f"""
                <div class="adobe-card-coral">
                    <div class="acard-kicker">2. Kompetensi Tertinggi</div>
                    <div class="acard-big">{html.escape(UTBK_SHORT_LABELS[col_terkuat])} ({sub_means[col_terkuat]:.1f})</div>
                    <div class="acard-desc">{html.escape(UTBK_LABELS[col_terkuat])} — {html.escape(UTBK_PLAIN_DESCRIPTIONS[col_terkuat])}.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Bandingkan 8 Sub-tes ->", use_container_width=True, key="card_btn_kuat"):
                st.session_state.active_nav = "kuat_lemah"
                st.rerun()

        with ac3:
            st.markdown(
                f"""
                <div class="adobe-card-purple">
                    <div class="acard-kicker">3. Prioritas Peningkatan</div>
                    <div class="acard-big">{html.escape(UTBK_SHORT_LABELS[col_terlemah])} ({sub_means[col_terlemah]:.1f})</div>
                    <div class="acard-desc">{html.escape(UTBK_LABELS[col_terlemah])} — fokus pendalaman materi untuk optimalisasi skor komposit.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Konsultasi Strategi AI ->", use_container_width=True, key="card_btn_ai"):
                st.session_state.active_nav = "ai"
                st.rerun()

        st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

        # Strip 4 Statistik Deskriptif
        s1, s2, s3, s4 = st.columns(4)
        with s1:
            st.markdown(
                f"<div class='stat-strip'><div class='stat-strip-label'>Skor Tertinggi</div>"
                f"<div class='stat-strip-val'>{float(rec_max['total_utbk']):.2f}</div>"
                f"<div class='stat-strip-sub'>{html.escape(str(rec_max['nama']))} ({html.escape(str(rec_max['nama_to']))})</div></div>",
                unsafe_allow_html=True,
            )
        with s2:
            st.markdown(
                f"<div class='stat-strip'><div class='stat-strip-label'>Nilai Tengah (Median)</div>"
                f"<div class='stat-strip-val'>{median_skor:.2f}</div>"
                f"<div class='stat-strip-sub'>Berdasarkan {len(filtered_df)} rekaman ujian</div></div>",
                unsafe_allow_html=True,
            )
        with s3:
            st.markdown(
                f"<div class='stat-strip'><div class='stat-strip-label'>Skor Terendah</div>"
                f"<div class='stat-strip-val'>{float(rec_min['total_utbk']):.2f}</div>"
                f"<div class='stat-strip-sub'>{html.escape(str(rec_min['nama']))} ({html.escape(str(rec_min['nama_to']))})</div></div>",
                unsafe_allow_html=True,
            )
        with s4:
            st.markdown(
                f"<div class='stat-strip'><div class='stat-strip-label'>Interval Dominan</div>"
                f"<div class='stat-strip-val'>{html.escape(str(kat_dom))}</div>"
                f"<div class='stat-strip-sub'>{html.escape(predikat_txt)}</div></div>",
                unsafe_allow_html=True,
            )

        pct_target = min(100.0, max(0.0, (mean_skor / target_skor) * 100.0)) if target_skor > 0 else 0.0
        fill_color = "#059669" if pct_target >= 100.0 else ("#1473E6" if pct_target >= 80.0 else "#F59E0B")
        st.markdown(
            f"""
            <div class="target-progress-wrap">
                <div style="display:flex;justify-content:space-between;font-size:0.84rem;font-weight:700;color:#111827;">
                    <span>Persentase Ketercapaian Target ({target_skor:g}): {pct_target:.1f}%</span>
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

        urutan_to_aktif = urutkan_seri_to(filtered_df)
        c_fokus1, _ = st.columns([1.5, 2.5])
        with c_fokus1:
            opsi_to_fokus = ["Semua Seri TO"] + urutan_to_aktif
            sel_to_fokus = st.selectbox(
                "Cakupan Seri Try Out", opsi_to_fokus, key="sel_to_fokus_dash"
            )

        df_capai = (
            filtered_df
            if sel_to_fokus == "Semua Seri TO"
            else filtered_df[filtered_df["nama_to"] == sel_to_fokus]
        )
        if df_capai.empty:
            df_capai = filtered_df.copy()

        dom_capai = df_capai["total_utbk"].apply(kategorikan_skor).value_counts().idxmax()
        st.markdown(
            f"<div class='plain-verdict-box'>"
            f"<strong>Catatan Interpretasi:</strong> Pada cakupan <strong>{html.escape(sel_to_fokus)}</strong>, "
            f"rerata komposit tercatat sebesar <strong>{df_capai['total_utbk'].mean():.2f}</strong> dengan distribusi terbanyak "
            f"pada rentang <strong>{html.escape(str(dom_capai))}</strong>. Arahkan kursor pada segmen diagram lingkaran "
            f"untuk meninjau rincian daftar peserta per kategori skor."
            f"</div>",
            unsafe_allow_html=True,
        )

        with st.container(border=True):
            col_donut_main, col_top_main = st.columns([1.35, 1.0])
            with col_donut_main:
                df_pie_main = susun_data_pie_dengan_siswa(df_capai, "total_utbk")
                df_pie_nonzero = df_pie_main[df_pie_main["Jumlah"] > 0].reset_index(drop=True)
                fig_donut = px.pie(
                    df_pie_nonzero,
                    names="Kategori Skor",
                    values="Jumlah",
                    hole=0.54,
                    color="Kategori Skor",
                    color_discrete_map=WARNA_KATEGORI,
                    category_orders={"Kategori Skor": URUTAN_KATEGORI},
                    custom_data=["Daftar Peserta"],
                    title=f"Distribusi Skor Komposit ({sel_to_fokus})",
                )
                fig_donut.update_traces(
                    sort=False,
                    direction="clockwise",
                    textposition="inside",
                    textinfo="percent+value",
                    hovertemplate="<b>Rentang %{label}</b><br>Jumlah: %{value} (%{percent})<br><b>Daftar:</b>%{customdata[0]}<extra></extra>",
                )
                fig_donut.add_annotation(
                    text=f"<b>Rerata</b><br><span style='font-size:18px;color:#1473E6;'>{df_capai['total_utbk'].mean():.2f}</span>",
                    x=0.5,
                    y=0.5,
                    showarrow=False,
                    font=dict(size=12, color="#374151"),
                )
                st.plotly_chart(
                    terapkan_gaya_plotly(fig_donut, height=360, is_pie=True), use_container_width=True
                )

            with col_top_main:
                st.markdown("#### Lima Capaian Skor Tertinggi")
                st.caption(f"Peringkat skor komposit tertinggi pada cakupan **{sel_to_fokus}**.")
                render_tabel_tanpa_garis(
                    buat_tabel_sorotan(df_capai, "total_utbk"),
                    accent_cols=["Skor"],
                    muted_cols=["No."],
                )

        with st.container(border=True):
            st.markdown("#### Matriks Sebaran Skor (Komposit dan 8 Sub-tes)")
            matriks_rows = []
            for col_db, lbl_sub in [("total_utbk", "RATA-RATA KOMPOSIT")] + list(UTBK_LABELS.items()):
                vc_sub = df_capai[col_db].apply(kategorikan_skor).value_counts()
                row_m = {
                    "Komponen Sub-tes": lbl_sub,
                    "Rerata": round(float(df_capai[col_db].mean()), 2),
                }
                for kat in URUTAN_KATEGORI:
                    jml_k = int(vc_sub.get(kat, 0))
                    pct_k = (jml_k / len(df_capai) * 100.0) if len(df_capai) > 0 else 0.0
                    row_m[kat] = f"{jml_k} ({pct_k:.0f}%)" if jml_k > 0 else "-"
                matriks_rows.append(row_m)

            render_tabel_tanpa_garis(
                pd.DataFrame(matriks_rows),
                right_cols=["Rerata"] + URUTAN_KATEGORI,
                accent_cols=["Rerata"],
            )

        st.markdown("### Rincian Evaluasi Per Sub-tes (8 Komponen UTBK)")
        st.caption("Distribusi kategori skor beserta lima peserta dengan capaian tertinggi pada masing-masing sub-tes.")
        sub_items = list(UTBK_LABELS.items())
        total_sub = len(sub_items)
        for idx_pair in range(0, total_sub, 2):
            cols_pair = st.columns(2)
            for offset in range(2):
                if idx_pair + offset >= total_sub:
                    break
                col_db, label_sub = sub_items[idx_pair + offset]
                with cols_pair[offset]:
                    with st.container(border=True):
                        mean_s = float(df_capai[col_db].mean())
                        max_s = float(df_capai[col_db].max())
                        st.markdown(
                            f"<span class='subtest-badge'>Sub-tes {idx_pair + offset + 1} dari {total_sub}</span>",
                            unsafe_allow_html=True,
                        )
                        st.markdown(f"**{label_sub}**")
                        st.caption(
                            f"{UTBK_PLAIN_DESCRIPTIONS[col_db]} | Rerata: **{mean_s:.2f}** | Tertinggi: **{max_s:g}**"
                        )

                        df_pie_s = susun_data_pie_dengan_siswa(df_capai, col_db)
                        df_pie_s_nz = df_pie_s[df_pie_s["Jumlah"] > 0].reset_index(drop=True)
                        fig_sub = px.pie(
                            df_pie_s_nz,
                            names="Kategori Skor",
                            values="Jumlah",
                            hole=0.52,
                            color="Kategori Skor",
                            color_discrete_map=WARNA_KATEGORI,
                            category_orders={"Kategori Skor": URUTAN_KATEGORI},
                            custom_data=["Daftar Peserta"],
                        )
                        fig_sub.update_traces(
                            sort=False,
                            direction="clockwise",
                            textposition="inside",
                            textinfo="percent+value",
                            hovertemplate="<b>%{label}</b><br>Jumlah: %{value} (%{percent})<br><b>Daftar:</b>%{customdata[0]}<extra></extra>",
                        )
                        fig_sub.update_layout(margin=dict(t=12, b=12, l=10, r=10))
                        st.plotly_chart(
                            terapkan_gaya_plotly(fig_sub, height=245, is_pie=True),
                            use_container_width=True,
                        )
                        render_tabel_tanpa_garis(
                            buat_tabel_sorotan(df_capai, col_db),
                            accent_cols=["Skor"],
                            muted_cols=["No."],
                        )

    # ==========================================================================
    # TAMPILAN 2: TREN PERKEMBANGAN ANTAR TRY OUT
    # ==========================================================================
    elif active_nav == "tren":
        render_zone_legend_bar()
        urutan_to = urutkan_seri_to(filtered_df)
        if len(urutan_to) >= 2:
            m_awal = float(filtered_df[filtered_df["nama_to"] == urutan_to[0]]["total_utbk"].mean())
            m_akhir = float(filtered_df[filtered_df["nama_to"] == urutan_to[-1]]["total_utbk"].mean())
            delta_tot = m_akhir - m_awal
            if delta_tot > 0:
                st.markdown(
                    f"<div class='plain-verdict-box plain-verdict-good'>"
                    f"<strong>Progres Positif:</strong> Rerata skor komposit meningkat sebesar <strong>+{delta_tot:.2f} poin</strong> "
                    f"dari <strong>{html.escape(urutan_to[0])}</strong> ({m_awal:.1f}) menuju <strong>{html.escape(urutan_to[-1])}</strong> ({m_akhir:.1f})."
                    f"</div>",
                    unsafe_allow_html=True,
                )
            elif delta_tot < 0:
                st.markdown(
                    f"<div class='plain-verdict-box plain-verdict-warn'>"
                    f"<strong>Evaluasi Penurunan:</strong> Rerata skor komposit mengalami penurunan sebesar <strong>{delta_tot:.2f} poin</strong> "
                    f"dari <strong>{html.escape(urutan_to[0])}</strong> ({m_awal:.1f}) ke <strong>{html.escape(urutan_to[-1])}</strong> ({m_akhir:.1f}). "
                    f"Tinjau grafik perkembangan per sub-tes di bawah untuk mengidentifikasi komponen yang menurun.</div>",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f"<div class='plain-verdict-box'>"
                    f"Rerata skor cenderung stabil pada angka <strong>{m_akhir:.1f}</strong> antara {html.escape(urutan_to[0])} hingga {html.escape(urutan_to[-1])}.</div>",
                    unsafe_allow_html=True,
                )
        else:
            st.markdown(
                "<div class='plain-verdict-box'>Saat ini baru tersedia satu seri Try Out pada pilihan filter aktif. Tren longitudinal akan tampil apabila terdapat minimal dua seri Try Out.</div>",
                unsafe_allow_html=True,
            )

        is_individu = sel_siswa != "Semua Siswa" or filtered_df["nama"].nunique() == 1
        with st.container(border=True):
            st.markdown("#### Grafik Tren Rerata Skor Komposit")
            st.caption("Garis putus-putus hijau merepresentasikan target skor akademik yang ditetapkan.")
            fig_tren = buat_grafik_tren_to(
                filtered_df, target_skor=target_skor, mode_skala=mode_skala, is_individu=is_individu
            )
            st.plotly_chart(fig_tren, use_container_width=True)

        with st.container(border=True):
            st.markdown("#### Dinamika Perkembangan 8 Sub-tes (Termasuk LBI 1 dan LBI 2)")
            st.caption("Klik label sub-tes pada legenda grafik untuk mengisolasi atau menyembunyikan garis tertentu.")
            fig_sub = buat_grafik_tren_8_subtes(filtered_df, mode_skala=mode_skala)
            st.plotly_chart(fig_sub, use_container_width=True)

        with st.container(border=True):
            st.markdown("#### Rekapitulasi Statistik per Seri Try Out")
            rows_seri = []
            prev_mean: float | None = None
            for seri in urutan_to:
                sub_s = filtered_df[filtered_df["nama_to"] == seri]
                m_val = float(sub_s["total_utbk"].mean())
                delta_str = "Dasar" if prev_mean is None else f"{(m_val - prev_mean):+.2f}"
                prev_mean = m_val
                rows_seri.append(
                    {
                        "Seri TO": seri,
                        "Peserta": int(sub_s["nama"].nunique()),
                        "Rerata Komposit": round(m_val, 2),
                        "Selisih": delta_str,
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
                accent_cols=["Seri TO", "Rerata Komposit"],
                right_cols=["Peserta", "Rerata Komposit", "Selisih", "PU", "PK", "PPU", "PBM", "LBI 1", "LBI 2", "LBE", "PM"],
            )

    # ==========================================================================
    # TAMPILAN 3: PEMETAAN SUB-TES (KEKUATAN & KELEMAHAN)
    # ==========================================================================
    elif active_nav == "kuat_lemah":
        st.markdown(
            f"<div class='plain-verdict-box'>"
            f"<strong>Ringkasan Pemetaan Kompetensi:</strong> Sub-tes dengan capaian tertinggi adalah <strong>{html.escape(UTBK_LABELS[col_terkuat])} ({sub_means[col_terkuat]:.1f})</strong>, "
            f"sedangkan sub-tes prioritas peningkatan adalah <strong>{html.escape(UTBK_LABELS[col_terlemah])} ({sub_means[col_terlemah]:.1f})</strong>."
            f"</div>",
            unsafe_allow_html=True,
        )

        c_rad, c_bar = st.columns([1.0, 1.35])
        with c_rad:
            with st.container(border=True):
                st.markdown("#### Diagram Radar Keseimbangan 8 Sub-tes")
                st.caption("Semakin luas cakupan area biru mendekati garis putus-putus hijau, semakin merata penguasaan sub-tes.")
                st.plotly_chart(buat_grafik_radar_subtes(filtered_df, target_skor), use_container_width=True)
        with c_bar:
            with st.container(border=True):
                st.markdown("#### Komparasi Rerata Keseluruhan vs TO Terakhir")
                st.caption("Batang biru merepresentasikan skor seri Try Out terkini; garis hijau menandai target skor.")
                st.plotly_chart(buat_grafik_bar_subtes(filtered_df, target_skor), use_container_width=True)

        with st.container(border=True):
            st.markdown("#### Analisis Defisit dan Jarak Skor Sub-tes Terhadap Target")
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
                status_gap = "Memenuhi Target" if gap_v >= 0 else f"Defisit {abs(gap_v):.0f} poin"
                rows_gap.append(
                    {
                        "Komponen Sub-tes": lbl_sub,
                        f"TO Awal ({to_awal})": round(v_awal, 2),
                        f"TO Akhir ({to_akhir})": round(v_akhir, 2),
                        "Selisih Tren": f"{(v_akhir - v_awal):+.2f}",
                        "Rerata Total": round(v_all, 2),
                        "Status Target": status_gap,
                    }
                )
            render_tabel_tanpa_garis(
                pd.DataFrame(rows_gap),
                accent_cols=["Komponen Sub-tes", f"TO Akhir ({to_akhir})"],
                right_cols=[
                    f"TO Awal ({to_awal})",
                    f"TO Akhir ({to_akhir})",
                    "Selisih Tren",
                    "Rerata Total",
                ],
            )

        c_dist, c_rank = st.columns([1.0, 1.3])
        with c_dist:
            with st.container(border=True):
                mode_pie = st.selectbox(
                    "Kategori Diagram Lingkaran",
                    ["Distribusi Interval Skor Komposit", "Proporsi Kontribusi 8 Sub-tes"],
                )
                if mode_pie == "Distribusi Interval Skor Komposit":
                    st.plotly_chart(buat_grafik_distribusi_kategori(filtered_df), use_container_width=True)
                else:
                    st.plotly_chart(buat_grafik_pie_subtes(filtered_df), use_container_width=True)

        with c_rank:
            with st.container(border=True):
                st.markdown("#### Peringkat dan Progres Akademik per Peserta")
                order_map = {str(s): i for i, s in enumerate(urutan_to)}
                rank_rows = []
                for (_, nama_v), grp_s in filtered_df.groupby(["nis", "nama"]):
                    gs = grp_s.copy()
                    gs["_o"] = gs["nama_to"].astype(str).map(lambda x: order_map.get(x, 999))
                    gs = gs.sort_values("_o")
                    v_start = float(gs.iloc[0]["total_utbk"])
                    v_end = float(gs.iloc[-1]["total_utbk"])
                    rank_rows.append(
                        {
                            "Nama Peserta": nama_v,
                            "Jumlah TO": int(len(gs)),
                            "Rerata": round(float(gs["total_utbk"].mean()), 2),
                            "Tertinggi": round(float(gs["total_utbk"].max()), 2),
                            "TO Terakhir": round(v_end, 2),
                            "Progres": f"{(v_end - v_start):+.2f}",
                        }
                    )
                df_rank = pd.DataFrame(rank_rows).sort_values("Rerata", ascending=False).reset_index(drop=True)
                df_rank.insert(0, "Peringkat", range(1, len(df_rank) + 1))
                render_tabel_tanpa_garis(
                    df_rank,
                    accent_cols=["Nama Peserta", "Rerata"],
                    right_cols=["Peringkat", "Jumlah TO", "Rerata", "Tertinggi", "TO Terakhir", "Progres"],
                )

    # ==========================================================================
    # TAMPILAN 4: KONSULTAN AI (TATA LETAK LEBAR PENUH ANTI-CLIPPING)
    # ==========================================================================
    elif active_nav == "ai":
        all_keys = get_all_gemini_api_keys()
        st.markdown("### Konsultan Analisis Akademik AI (5 Model Paralel)")
        st.caption(
            "Pilih salah satu topik kajian cepat di bawah ini atau ajukan pertanyaan spesifik. "
            "Sistem menjalankan 5 jalur analisis kecerdasan buatan secara paralel untuk memberikan ringkasan eksekutif, kajian mendalam, dan tiga perspektif pembanding."
        )

        if "pending_ai_prompt" in st.session_state:
            st.session_state["input_pertanyaan_ai"] = st.session_state.pop("pending_ai_prompt")
            st.session_state["trigger_ai_now"] = True

        daftar_model, err_model = get_daftar_model_gemini_tersedia()
        if err_model and not all_keys:
            st.warning(err_model)

        st.markdown("**Topik Kajian Cepat (Satu Klik):**")
        qp1, qp2, qp3 = st.columns(3)
        if qp1.button("Prioritas Materi Belajar Pekan Ini", use_container_width=True):
            st.session_state["pending_ai_prompt"] = (
                "Berdasarkan data skor ini, rumuskan tiga prioritas pembelajaran paling berdampak untuk pekan ini beserta alasan kuantitatifnya."
            )
            st.rerun()
        if qp2.button("Evaluasi Menyeluruh bagi Orang Tua & Peserta", use_container_width=True):
            st.session_state["pending_ai_prompt"] = (
                "Sajikan evaluasi capaian Try Out ini secara objektif, runtut, dan komunikatif bagi orang tua serta peserta, mencakup posisi terhadap target."
            )
            st.rerun()
        if qp3.button("Identifikasi Sub-tes Pengungkit Skor Tercepat", use_container_width=True):
            st.session_state["pending_ai_prompt"] = (
                "Dari delapan sub-tes UTBK yang diujikan, identifikasikan komponen mana yang paling potensial ditingkatkan dalam jangka pendek untuk mendongkrak rerata komposit."
            )
            st.rerun()

        col_q, col_m = st.columns([2.2, 1.0])
        with col_q:
            pertanyaan_ai = st.text_input(
                "Fokus Pertanyaan Kajian (Kosongkan untuk Laporan Evaluasi Standar)",
                placeholder="Contoh: Analisis kelayakan skor terhadap target 750 beserta strategi peningkatannya",
                key="input_pertanyaan_ai",
            )
        with col_m:
            model_pilihan = st.selectbox("Model Prioritas Analisis Mendalam", options=daftar_model, index=0)

        b1, b2, _ = st.columns([1.3, 1.2, 1.1])
        klik_cepat = b1.button("Jalankan Analisis 5 Model AI", type="primary", use_container_width=True)
        klik_paksa = b2.button("Perbarui Analisis Baru", use_container_width=True)

        auto_triggered = bool(st.session_state.pop("trigger_ai_now", False))

        status_box = st.empty()
        box_fast = st.empty()
        box_deep = st.empty()
        box_slides = st.empty()

        def _render_5_model_cards(resps: list[dict], is_running: bool = False) -> None:
            resp_fast = next((r for r in resps if r.get("slot_type") == "fast"), None)
            resp_deep = next((r for r in resps if r.get("slot_type") == "deep"), None)
            resp_compares = [r for r in resps if r.get("slot_type") == "compare"]

            with box_fast.container(border=True):
                if resp_fast:
                    st.markdown(
                        f"#### 1. Ringkasan Eksekutif (Respons Tercepat) "
                        f"<span style='font-size:0.78rem;color:#1473E6;font-weight:600;'>"
                        f"({html.escape(str(resp_fast.get('model', '-')))} | {resp_fast.get('elapsed_sec')} detik)</span>",
                        unsafe_allow_html=True,
                    )
                    st.markdown(resp_fast.get("text", ""))
                elif is_running:
                    st.info("Menyusun Ringkasan Eksekutif...")

            with box_deep.container(border=True):
                if resp_deep:
                    st.markdown(
                        f"#### 2. Analisis Akademik Komprehensif & Rencana Belajar "
                        f"<span style='font-size:0.78rem;color:#059669;font-weight:600;'>"
                        f"({html.escape(str(resp_deep.get('model', '-')))} | {resp_deep.get('elapsed_sec')} detik)</span>",
                        unsafe_allow_html=True,
                    )
                    st.markdown(resp_deep.get("text", ""))
                elif is_running:
                    st.info("Menyusun Analisis Akademik Komprehensif dengan model terbaik...")

            with box_slides.container(border=True):
                st.markdown(f"#### 3. Perbandingan Perspektif Tambahan ({len(resp_compares)}/3 Model)")
                if not resp_compares:
                    if is_running:
                        st.info("Menyiapkan tiga perspektif pembanding tambahan...")
                    else:
                        st.info("Tidak terdapat perspektif pembanding tambahan pada sesi ini.")
                else:
                    slide_titles = [
                        f"Perspektif {i + 1} - {r.get('model')} ({r.get('elapsed_sec')}s)"
                        for i, r in enumerate(resp_compares)
                    ]
                    slide_tabs = st.tabs(slide_titles)
                    for i, s_tab in enumerate(slide_tabs):
                        with s_tab:
                            r_cmp = resp_compares[i]
                            st.caption(
                                f"Fokus Kajian: **{r_cmp.get('slot_label', '-')}** | "
                                f"Durasi Proses: **{r_cmp.get('elapsed_sec')} detik**"
                            )
                            st.markdown(r_cmp.get("text", ""))

        if klik_cepat or klik_paksa or auto_triggered:
            status_box.info("Memproses analisis paralel menggunakan 5 model AI (0/5 selesai)...")
            _render_5_model_cards([], is_running=True)

            def _on_worker_done(partial_resps: list[dict], total_w: int, elapsed_now: float) -> None:
                done_cnt = len(partial_resps)
                if done_cnt < total_w:
                    status_box.info(
                        f"Progres pemrosesan paralel: **{done_cnt}/{total_w}** model selesai ({elapsed_now} detik)..."
                    )
                _render_5_model_cards(partial_resps, is_running=(done_cnt < total_w))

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
                on_progress=_on_worker_done,
            )
            st.session_state["last_ai_result"] = hasil_ai

        hasil_tampil = st.session_state.get("last_ai_result")
        if hasil_tampil:
            if not hasil_tampil.get("ok"):
                status_box.error(hasil_tampil.get("error", "Terjadi kendala saat memanggil layanan Gemini AI."))
            else:
                resps = hasil_tampil.get("responses", [])
                dur_tot = hasil_tampil.get("total_elapsed_sec", 0.0)
                if hasil_tampil.get("from_cache"):
                    status_box.markdown(
                        f'<div class="ai-memory-badge">Dimuat Instan dari Memori ({dur_tot} detik) | '
                        f'Diarsipkan: {html.escape(str(hasil_tampil.get("created_at", "-")))}</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    status_box.markdown(
                        f'<div class="ai-speed-badge">Selesai menyusun {len(resps)}/{hasil_tampil.get("total_workers", 5)} '
                        f'analisis dalam {dur_tot} detik.</div>',
                        unsafe_allow_html=True,
                    )
                _render_5_model_cards(resps, is_running=False)

        with st.expander("Arsip Riwayat Analisis AI Tersimpan", expanded=False):
            riwayat_list = ambil_riwayat_memori_ai(limit=12)
            if not riwayat_list:
                st.caption("Belum terdapat arsip analisis AI yang tersimpan.")
            else:
                for idx_h, item_h in enumerate(riwayat_list):
                    judul_q = item_h["pertanyaan"] if item_h["pertanyaan"] else "[Laporan Evaluasi Standar]"
                    st.markdown(
                        f"**{idx_h + 1}. {html.escape(item_h['subjek'])}** — _{html.escape(judul_q)}_ "
                        f"(`{item_h['created_at']}`)"
                    )
                    deep_hist = next((r for r in item_h["responses"] if r.get("slot_type") == "deep"), item_h["responses"][0])
                    st.markdown(deep_hist.get("text", ""))
                    if idx_h < len(riwayat_list) - 1:
                        st.divider()

    # ==========================================================================
    # TAMPILAN 5: REKAPITULASI DATA & EKSPOR LAPORAN PDF
    # ==========================================================================
    elif active_nav == "unduh":
        st.markdown("#### Rekapitulasi Data Nilai & Ekspor Dokumen Resmi")
        st.caption("Unduh rincian skor 8 sub-tes dalam format lembar kerja Excel (.xlsx) atau Laporan Evaluasi PDF siap cetak.")

        urutan_to = urutkan_seri_to(filtered_df)
        opsi_pdf_to = ["Semua Seri TO"] + urutan_to
        saved_fokus = st.session_state.get("sel_to_fokus_dash", "Semua Seri TO")
        default_idx_pdf = opsi_pdf_to.index(saved_fokus) if saved_fokus in opsi_pdf_to else 0
        sel_to_pdf = st.selectbox(
            "Cakupan Seri TO untuk Laporan PDF", opsi_pdf_to, index=default_idx_pdf
        )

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
            "Nama Peserta",
            "Kelompok",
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

        c_dl1, c_dl2 = st.columns(2)
        with c_dl1:
            buf_xlsx = io.BytesIO()
            with pd.ExcelWriter(buf_xlsx, engine="openpyxl") as writer:
                df_tabel.to_excel(writer, index=False, sheet_name="Rekap_Nilai_UTBK_8Subtes")
            buf_xlsx.seek(0)
            st.download_button(
                label="Unduh Data Rekap Excel (.xlsx)",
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
                sel_to_fokus=sel_to_pdf,
            )
            st.download_button(
                label="Unduh Laporan Evaluasi Resmi (.pdf)",
                data=pdf_bytes,
                file_name=f"Laporan_UTBK_{sel_siswa.replace(' ', '_')}_{date.today()}.pdf",
                mime="application/pdf",
                type="primary",
                use_container_width=True,
            )

        st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            render_tabel_tanpa_garis(
                df_tabel,
                accent_cols=["Nama Peserta", "Komposit"],
                muted_cols=["NIS"],
                right_cols=["PU", "PK", "PPU", "PBM", "LBI 1", "LBI 2", "LBE", "PM", "Komposit"],
                max_height_px=460,
            )

    render_adobe_footer(df_all)


def render_admin_page(df_all: pd.DataFrame) -> None:
    st.markdown(
        """
        <div class="adobe-hero" style="padding:2rem 2.4rem;">
            <div class="hero-mountain-back"></div>
            <div class="hero-mountain-front"></div>
            <div class="hero-content">
                <div class="adobe-hero-eyebrow">Panel Pengelola Sistem</div>
                <div class="adobe-hero-title" style="font-size:1.85rem;">Administrasi Basis Data &amp; Konfigurasi</div>
                <div class="adobe-hero-sub" style="margin-bottom:0;">
                    Impor berkas Excel/CSV, sinkronisasi Google Sheets otomatis, audit integritas data ganda, serta manajemen API Gemini dan akun pengguna.
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    adm_t1, adm_t2, adm_t3, adm_t4, adm_t5 = st.tabs(
        [
            "Impor Data (Excel / CSV)",
            "Sinkronisasi Google Sheets",
            "Input & Audit Data (8 Sub-tes)",
            "Konfigurasi API & Memori AI",
            "Manajemen Pengguna",
        ]
    )

    with adm_t1:
        st.markdown("#### Unggah Berkas Nilai Try Out (.xlsx / .csv)")
        st.caption(
            "Sistem mendukung format **Multi-Sheet per Peserta** maupun **Tabel Datar** dengan 8 sub-tes "
            "(`PU, PK, PPU, PBM, LBI 1, LBI 2, LBE, PM`)."
        )
        st.download_button(
            label="Unduh Templat Excel Standar (8 Sub-tes)",
            data=generate_template_excel_bytes(),
            file_name="Template_Nilai_UTBK_8Subtes.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

        uploaded_file = st.file_uploader("Pilih berkas Excel atau CSV", type=["xlsx", "xls", "csv"])
        if uploaded_file is not None:
            raw_b = uploaded_file.getvalue()
            sheet_pilihan = None
            if not uploaded_file.name.lower().endswith(".csv"):
                try:
                    xl_tmp = pd.ExcelFile(io.BytesIO(raw_b))
                    if len(xl_tmp.sheet_names) > 1:
                        sheet_pilihan = st.selectbox(
                            "Pilih Lembar Kerja (Apabila format Tabel Datar)", xl_tmp.sheet_names
                        )
                except Exception:
                    pass

            df_parsed, err_p, fmt_p, catatan_dbl = parse_bytes_spreadsheet(
                raw_bytes=raw_b,
                filename=uploaded_file.name,
                existing_df=df_all,
                sheet_pilihan=sheet_pilihan,
            )
            if err_p or df_parsed is None:
                st.error(err_p)
            else:
                st.success(f"Terdeteksi format **{fmt_p}** — siap mengimpor **{len(df_parsed)}** baris data.")
                for note_d in catatan_dbl:
                    st.warning(note_d)

                st.dataframe(df_parsed.head(20), use_container_width=True)
                mode_imp = st.radio(
                    "Metode Penyimpanan",
                    [
                        "Perbarui jika NIS / Nama + Seri TO sudah ada (Upsert)",
                        "Lewati jika sudah ada (Skip)",
                    ],
                )
                if st.button("Simpan ke Basis Data", type="primary"):
                    ins, upd, skp = simpan_batch_nilai_to(df_parsed, mode_imp)
                    st.success(f"Proses selesai: **{ins}** entri baru, **{upd}** diperbarui, **{skp}** dilewati.")
                    st.rerun()

    with adm_t2:
        st.markdown("#### Sinkronisasi Otomatis Google Sheets / Google Drive")
        cur_url = get_setting("gsheet_sync_url", "")
        cur_en = get_setting("gsheet_sync_enabled", "0") == "1"
        cur_cd = int(get_setting("gsheet_sync_cooldown", "20") or "20")

        with st.form("form_gsheet_sync"):
            in_url = st.text_input(
                "Tautan Google Sheets / Drive (Akses Publik Viewer)",
                value=cur_url,
                placeholder="https://docs.google.com/spreadsheets/d/...",
            )
            c_s1, c_s2 = st.columns(2)
            with c_s1:
                in_en = st.checkbox("Aktifkan Sinkronisasi Otomatis", value=cur_en)
            with c_s2:
                in_cd = st.number_input("Interval Pemeriksaan (detik)", min_value=5, max_value=3600, value=cur_cd)

            if st.form_submit_button("Simpan Pengaturan Sinkronisasi", type="primary"):
                set_setting("gsheet_sync_url", in_url.strip())
                set_setting("gsheet_sync_enabled", "1" if in_en else "0")
                set_setting("gsheet_sync_cooldown", str(int(in_cd)))
                st.success("Pengaturan sinkronisasi berhasil disimpan.")

        if st.button("Sinkronkan Sekarang (Tarik Data Manual)", use_container_width=True):
            with st.spinner("Mengunduh pembaruan data dari Google Sheets..."):
                res_sync = jalankan_sinkronisasi_link(force=True)
            if res_sync.get("ok"):
                st.success(res_sync.get("msg", "Berhasil."))
                st.rerun()
            else:
                st.error(res_sync.get("msg", "Gagal melakukan sinkronisasi."))

        st.caption(f"Waktu sinkronisasi terakhir: **{get_setting('gsheet_last_sync_time', '-')}**")
        st.caption(f"Status terakhir: **{get_setting('gsheet_last_status', '-')}**")

    with adm_t3:
        st.markdown("#### Input Rekaman Nilai Try Out Baru (8 Sub-tes)")
        with st.form("form_input_manual"):
            m1, m2, m3, m4, m5 = st.columns([1, 1.4, 1, 1, 1])
            in_nis = m1.text_input("NIS / ID", placeholder="SISWA-01")
            in_nama = m2.text_input("Nama Peserta", placeholder="Nama Lengkap")
            in_kat = m3.text_input("Kelompok", value="Internal")
            in_to = m4.text_input("Seri TO", placeholder="TO 1")
            in_tgl = m5.date_input("Tanggal", value=date.today())

            s_cols1 = st.columns(4)
            v_pu = s_cols1[0].number_input("PU", 0.0, 1000.0, 0.0, 1.0)
            v_pk = s_cols1[1].number_input("PK", 0.0, 1000.0, 0.0, 1.0)
            v_ppu = s_cols1[2].number_input("PPU", 0.0, 1000.0, 0.0, 1.0)
            v_pbm = s_cols1[3].number_input("PBM", 0.0, 1000.0, 0.0, 1.0)

            s_cols2 = st.columns(4)
            v_lbi1 = s_cols2[0].number_input("LBI 1", 0.0, 1000.0, 0.0, 1.0)
            v_lbi2 = s_cols2[1].number_input("LBI 2", 0.0, 1000.0, 0.0, 1.0)
            v_lbe = s_cols2[2].number_input("LBE", 0.0, 1000.0, 0.0, 1.0)
            v_pm = s_cols2[3].number_input("PM", 0.0, 1000.0, 0.0, 1.0)

            if st.form_submit_button("Simpan Rekaman Nilai", type="primary"):
                if not in_nis.strip() or not in_nama.strip() or not in_to.strip():
                    st.error("NIS, Nama Peserta, dan Seri TO wajib diisi.")
                else:
                    vals_8 = [v_pu, v_pk, v_ppu, v_pbm, v_lbi1, v_lbi2, v_lbe, v_pm]
                    tot_8 = _hitung_rata_utbk_akurat(vals_8, 0.0)
                    df_one = pd.DataFrame(
                        [
                            {
                                "nis": in_nis.strip(),
                                "nama": in_nama.strip(),
                                "kategori": in_kat.strip() or "Internal",
                                "nama_to": in_to.strip(),
                                "tanggal": str(in_tgl),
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
                    st.success(f"Data **{in_nama}** ({in_to}) berhasil disimpan dengan skor komposit **{tot_8:.2f}**.")
                    st.rerun()

        st.markdown("---")
        st.markdown("#### Audit & Pembersihan Entri Ganda pada Basis Data")
        df_dbl, ids_del = deteksi_data_double_db(df_all)
        if df_dbl.empty:
            st.success("Integritas basis data terjaga: tidak ditemukan entri ganda.")
        else:
            st.warning(f"Terdeteksi **{len(ids_del)}** baris data duplikat.")
            st.dataframe(df_dbl, use_container_width=True)
            if st.button("Hapus Seluruh Entri Duplikat Secara Otomatis", type="primary"):
                with get_connection() as conn:
                    ph = ",".join(["?"] * len(ids_del))
                    conn.execute(f"DELETE FROM nilai_to WHERE id IN ({ph})", ids_del)
                    conn.commit()
                invalidate_data_cache()
                st.success(f"Berhasil menghapus {len(ids_del)} entri duplikat.")
                st.rerun()

        st.markdown("---")
        st.markdown("#### Penghapusan Rekaman Tertentu")
        if not df_all.empty:
            opsi_del = [
                f"ID {r['id']} | {r['nama']} ({r['nis']}) - {r['nama_to']} [{r['total_utbk']:.2f}]"
                for _, r in df_all.iterrows()
            ]
            pilihan_del = st.multiselect("Pilih rekaman data yang akan dihapus", opsi_del)
            if pilihan_del and st.button("Hapus Rekaman Terpilih"):
                del_ids = [int(item.split("|")[0].replace("ID", "").strip()) for item in pilihan_del]
                with get_connection() as conn:
                    ph = ",".join(["?"] * len(del_ids))
                    conn.execute(f"DELETE FROM nilai_to WHERE id IN ({ph})", del_ids)
                    conn.commit()
                invalidate_data_cache()
                st.success(f"{len(del_ids)} rekaman berhasil dihapus.")
                st.rerun()

    with adm_t4:
        st.markdown("#### Konfigurasi 3 Slot Kunci API Gemini (Rotasi Paralel)")
        with st.form("form_api_keys"):
            k1_val = st.text_input("Kunci API Utama (Slot 1)", value=get_setting("gemini_api_key", ""), type="password")
            k2_val = st.text_input("Kunci API Cadangan 1 (Slot 2 - Opsional)", value=get_setting("gemini_api_key_2", ""), type="password")
            k3_val = st.text_input("Kunci API Cadangan 2 (Slot 3 - Opsional)", value=get_setting("gemini_api_key_3", ""), type="password")
            if st.form_submit_button("Simpan Konfigurasi API", type="primary"):
                set_setting("gemini_api_key", k1_val.strip())
                set_setting("gemini_api_key_2", k2_val.strip())
                set_setting("gemini_api_key_3", k3_val.strip())
                _fetch_daftar_model_cached.clear()
                st.success("Konfigurasi Kunci API berhasil diperbarui.")
                st.rerun()

        if st.button("Kosongkan Seluruh Memori Cache AI"):
            hapus_semua_memori_ai()
            st.success("Seluruh cache memori analisis AI telah dikosongkan.")

    with adm_t5:
        st.markdown("#### Daftar Pengguna & Pengelolaan Hak Akses")
        with get_connection() as conn:
            df_users = pd.read_sql_query("SELECT email, role FROM users ORDER BY role ASC, email ASC", conn)
        st.dataframe(df_users, use_container_width=True)

        with st.form("form_kelola_user"):
            u_email = st.text_input("Nama Pengguna / Email")
            u_pass = st.text_input("Kata Sandi Baru", type="password")
            u_role = st.selectbox("Peran Akses", ["admin", "pelihat"])
            if st.form_submit_button("Simpan Akun Pengguna", type="primary"):
                if not u_email.strip() or not u_pass.strip():
                    st.error("Nama pengguna dan kata sandi wajib diisi.")
                else:
                    with get_connection() as conn:
                        conn.execute(
                            """
                            INSERT INTO users (email, password, role) VALUES (?, ?, ?)
                            ON CONFLICT(email) DO UPDATE SET password=excluded.password, role=excluded.role
                            """,
                            (u_email.strip().lower(), hash_password(u_pass), u_role),
                        )
                        conn.commit()
                    st.success(f"Akun **{u_email.strip().lower()}** berhasil disimpan.")
                    st.rerun()


# ==============================================================================
# 10. ENTRY POINT APLIKASI UTAMA
# ==============================================================================
def main() -> None:
    init_db()
    init_session_state()
    inject_custom_css()

    jalankan_sinkronisasi_link(force=False)

    df_all = load_all_nilai()
    render_sidebar(df_all)
    render_adobe_topbar(df_all)

    is_admin = st.session_state.get("logged_in", False) and st.session_state.get("role") == "admin"
    if is_admin and st.session_state.get("active_page_mode") == "admin":
        render_admin_page(df_all)
    else:
        render_dashboard_page(df_all)


if __name__ == "__main__":
    main()
