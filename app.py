import concurrent.futures
import hashlib
import html
import io
import json
import os
import re
import secrets
import sqlite3
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime
from email.utils import parsedate_to_datetime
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
st.set_page_config(page_title="Portal Evaluasi Akademik Try Out & UTBK", layout="wide", initial_sidebar_state="collapsed")

DB_PATH = "database_to.db"

URUTAN_KATEGORI = ["≥ 800", "750 - 799", "700 - 749", "650 - 699", "600 - 649", "550 - 599", "500 - 549", "450 - 499", "400 - 449", "< 400"]
URUTAN_KATEGORI_100 = ["≥ 80", "75 - 79.9", "70 - 74.9", "65 - 69.9", "60 - 64.9", "55 - 59.9", "50 - 54.9", "45 - 49.9", "40 - 44.9", "< 40"]

WARNA_PALET_10 = ["#059669", "#10B981", "#14B8A6", "#0284C7", "#3B82F6", "#6366F1", "#8B5CF6", "#F59E0B", "#F97316", "#E11D48"]
WARNA_KATEGORI = dict(zip(URUTAN_KATEGORI, WARNA_PALET_10))
WARNA_KATEGORI_100 = dict(zip(URUTAN_KATEGORI_100, WARNA_PALET_10))

ZONA_SKOR_GRAFIK = list(zip(reversed(URUTAN_KATEGORI), [0, 400, 450, 500, 550, 600, 650, 700, 750, 800], [400, 450, 500, 550, 600, 650, 700, 750, 800, 1000], reversed(WARNA_PALET_10)))
ZONA_SKOR_GRAFIK_100 = list(zip(reversed(URUTAN_KATEGORI_100), [0, 40, 45, 50, 55, 60, 65, 70, 75, 80], [40, 45, 50, 55, 60, 65, 70, 75, 80, 100], reversed(WARNA_PALET_10)))

PALET_GARIS_HARMONIS = ["#111827", "#1473E6", "#D97706", "#7C3AED", "#DB2777", "#0D9488", "#EA580C", "#2563EB"]
SUB_UTBK_COLS = ["utbk_pu", "utbk_pk", "utbk_ppu", "utbk_pbm", "utbk_lit_indo_1", "utbk_lit_indo_2", "utbk_lit_ing", "utbk_pm"]

UTBK_LABELS = {
    "utbk_pu": "Penalaran Umum (PU)", "utbk_pk": "Pengetahuan Kuantitatif (PK)",
    "utbk_ppu": "Pengetahuan & Pemahaman Umum (PPU)", "utbk_pbm": "Pemahaman Bacaan & Menulis (PBM)",
    "utbk_lit_indo_1": "Literasi Bahasa Indonesia 1 (LBI 1)", "utbk_lit_indo_2": "Literasi Bahasa Indonesia 2 (LBI 2)",
    "utbk_lit_ing": "Literasi Bahasa Inggris (LBE)", "utbk_pm": "Penalaran Matematika (PM)",
}
UTBK_LABELS_TO_COL = {v: k for k, v in UTBK_LABELS.items()}
UTBK_SHORT_LABELS = {"utbk_pu": "PU", "utbk_pk": "PK", "utbk_ppu": "PPU", "utbk_pbm": "PBM", "utbk_lit_indo_1": "LBI 1", "utbk_lit_indo_2": "LBI 2", "utbk_lit_ing": "LBE", "utbk_pm": "PM"}

UTBK_MONOGRAM_BG = {
    "utbk_pu": "linear-gradient(135deg,#001E36 0%,#0B4F8A 100%)", "utbk_pk": "linear-gradient(135deg,#330000 0%,#992B00 100%)",
    "utbk_ppu": "linear-gradient(135deg,#2D001C 0%,#9D174D 100%)", "utbk_pbm": "linear-gradient(135deg,#1E1B4B 0%,#4F46E5 100%)",
    "utbk_lit_indo_1": "linear-gradient(135deg,#064E3B 0%,#059669 100%)", "utbk_lit_indo_2": "linear-gradient(135deg,#0F3D3E 0%,#0D9488 100%)",
    "utbk_lit_ing": "linear-gradient(135deg,#3B0764 0%,#7E22CE 100%)", "utbk_pm": "linear-gradient(135deg,#450A0A 0%,#DC2626 100%)",
}

UTBK_PLAIN_DESCRIPTIONS = {
    "utbk_pu": "Penalaran logis, deduktif, dan analisis pola masalah umum.",
    "utbk_pk": "Penguasaan konsep matematika dasar serta komputasi cepat.",
    "utbk_ppu": "Pemahaman kosakata, makna kontekstual, dan gagasan bacaan.",
    "utbk_pbm": "Ketepatan ejaan, tata bahasa, dan struktur kalimat efektif.",
    "utbk_lit_indo_1": "Evaluasi pemahaman teks Bahasa Indonesia bagian pertama.",
    "utbk_lit_indo_2": "Evaluasi pemahaman teks Bahasa Indonesia bagian kedua.",
    "utbk_lit_ing": "Pemahaman komprehensif wacana akademik Bahasa Inggris.",
    "utbk_pm": "Aplikasi penalaran matematis pada konteks permasalahan nyata.",
}

DEFAULT_TOP_10_PTN = [
    {"rank": 1, "singkatan": "UI", "nama": "Universitas Indonesia", "kota": "Depok, Jawa Barat", "acuan_skor": 735, "url": "https://www.ui.ac.id", "img": "https://upload.wikimedia.org/wikipedia/commons/b/b1/Danau_Kenanga_Universitas_Indonesia.jpg"},
    {"rank": 2, "singkatan": "UGM", "nama": "Universitas Gadjah Mada", "kota": "Yogyakarta", "acuan_skor": 725, "url": "https://ugm.ac.id", "img": "https://upload.wikimedia.org/wikipedia/commons/6/6a/Balairung_Universitas_Gadjah_Mada.jpg"},
    {"rank": 3, "singkatan": "UNAIR", "nama": "Universitas Airlangga", "kota": "Surabaya, Jawa Timur", "acuan_skor": 695, "url": "https://unair.ac.id", "img": "https://commons.wikimedia.org/wiki/Special:FilePath/UNAIR_Kampus_C_Surabaya.jpg?width=900"},
    {"rank": 4, "singkatan": "ITB", "nama": "Institut Teknologi Bandung", "kota": "Bandung, Jawa Barat", "acuan_skor": 740, "url": "https://www.itb.ac.id", "img": "https://commons.wikimedia.org/wiki/Special:FilePath/A2613-ITB-Gerbang_depan.jpg?width=900"},
    {"rank": 5, "singkatan": "IPB", "nama": "IPB University", "kota": "Bogor, Jawa Barat", "acuan_skor": 685, "url": "https://www.ipb.ac.id", "img": "https://commons.wikimedia.org/wiki/Special:FilePath/Andi_Hakim_Nasution_building.jpg?width=900"},
    {"rank": 6, "singkatan": "UNPAD", "nama": "Universitas Padjadjaran", "kota": "Sumedang, Jawa Barat", "acuan_skor": 680, "url": "https://www.unpad.ac.id", "img": "https://upload.wikimedia.org/wikipedia/commons/4/49/Rectorate_of_University_of_Padjadjaran.jpg"},
    {"rank": 7, "singkatan": "ITS", "nama": "Institut Teknologi Sepuluh Nopember", "kota": "Surabaya, Jawa Timur", "acuan_skor": 700, "url": "https://www.its.ac.id", "img": "https://upload.wikimedia.org/wikipedia/commons/1/15/Institut_Teknologi_Sepuluh_Nopember_library.jpg"},
    {"rank": 8, "singkatan": "UB", "nama": "Universitas Brawijaya", "kota": "Malang, Jawa Timur", "acuan_skor": 670, "url": "https://ub.ac.id", "img": "https://upload.wikimedia.org/wikipedia/commons/4/41/MonumenTuguUB.jpg"},
    {"rank": 9, "singkatan": "UNDIP", "nama": "Universitas Diponegoro", "kota": "Semarang, Jawa Tengah", "acuan_skor": 680, "url": "https://www.undip.ac.id", "img": "https://upload.wikimedia.org/wikipedia/commons/e/e6/Widya_puraya_undip.jpg"},
    {"rank": 10, "singkatan": "UNHAS", "nama": "Universitas Hasanuddin", "kota": "Makassar, Sulawesi Selatan", "acuan_skor": 655, "url": "https://www.unhas.ac.id", "img": "https://upload.wikimedia.org/wikipedia/commons/1/1d/Rektorat_Universitas_Hasanuddin.jpg"},
]

FOTO_BERITA_CADANGAN = [
    "https://snpmb.id/user/pages/image-slider/bg03.png",
    "https://upload.wikimedia.org/wikipedia/commons/b/b1/Danau_Kenanga_Universitas_Indonesia.jpg",
    "https://upload.wikimedia.org/wikipedia/commons/6/6a/Balairung_Universitas_Gadjah_Mada.jpg",
    "https://commons.wikimedia.org/wiki/Special:FilePath/A2613-ITB-Gerbang_depan.jpg?width=900",
]

KOLOM_IMPORT_STANDAR = ["nis", "nama", "kategori", "nama_to", "tanggal", *SUB_UTBK_COLS, "total_utbk"]

ALIAS_KOLOM_IMPORT = {
    "id": "id", "id data": "id", "no id": "id", "nis": "nis", "nis siswa": "nis", "id siswa": "nis",
    "nama": "nama", "nama siswa": "nama", "nama lengkap": "nama",
    "kategori": "kategori", "kategori to": "kategori", "jenis to": "kategori", "kelas": "kategori",
    "nama_to": "nama_to", "nama to": "nama_to", "seri to": "nama_to", "try out": "nama_to", "to": "nama_to",
    "tanggal": "tanggal", "tgl": "tanggal", "tanggal pelaksanaan": "tanggal",
    "utbk_pu": "utbk_pu", "pu": "utbk_pu", "penalaran umum": "utbk_pu",
    "utbk_pk": "utbk_pk", "pk": "utbk_pk", "pengetahuan kuantitatif": "utbk_pk",
    "utbk_ppu": "utbk_ppu", "ppu": "utbk_ppu", "pengetahuan dan pemahaman umum": "utbk_ppu",
    "utbk_pbm": "utbk_pbm", "pbm": "utbk_pbm", "pemahaman bacaan dan menulis": "utbk_pbm",
    "utbk_lit_indo_1": "utbk_lit_indo_1", "lbi 1": "utbk_lit_indo_1", "lbi1": "utbk_lit_indo_1",
    "lit indo 1": "utbk_lit_indo_1", "literasi b indo 1": "utbk_lit_indo_1", "literasi bahasa indonesia 1": "utbk_lit_indo_1",
    "utbk_lit_indo": "utbk_lit_indo_1", "lit indo": "utbk_lit_indo_1", "literasi bahasa indonesia": "utbk_lit_indo_1",
    "utbk_lit_indo_2": "utbk_lit_indo_2", "lbi 2": "utbk_lit_indo_2", "lbi2": "utbk_lit_indo_2",
    "lit indo 2": "utbk_lit_indo_2", "literasi b indo 2": "utbk_lit_indo_2", "literasi bahasa indonesia 2": "utbk_lit_indo_2",
    "utbk_lit_ing": "utbk_lit_ing", "lbe": "utbk_lit_ing", "lit ing": "utbk_lit_ing", "literasi b ing": "utbk_lit_ing", "literasi bahasa inggris": "utbk_lit_ing",
    "utbk_pm": "utbk_pm", "pm": "utbk_pm", "penalaran matematika": "utbk_pm",
    "total_utbk": "total_utbk", "total utbk": "total_utbk", "komposit": "total_utbk", "rata-rata komposit": "total_utbk",
    "rata rata komposit": "total_utbk", "rata-rata utbk": "total_utbk", "rata rata utbk": "total_utbk", "rata2 utbk": "total_utbk", "skor utbk": "total_utbk",
}

MODEL_TERBAIK_ANALISIS = ["gemini-4-argon", "gemini-4-carbon", "gemini-4-neon", "gemini-3.1-pro-preview", "gemini-3.1-pro", "gemini-2.5-pro", "gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.6-flash", "gemini-3-flash", "gemini-2.5-flash", "gemma-4-31b-it", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash-lite", "gemini-2.0-flash"]
MODEL_TERCEPAT_POOL = ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-2.5-flash-lite", "gemini-3-flash", "gemini-2.5-flash", "gemini-2.0-flash", "gemini-3.8-flash", "gemini-4-hydrogen", "gemma-4-31b-it"]
KATA_KUNCI_MODEL_ABAIKAN = ("embedding", "imagen", "veo", "lyria", "aqa", "tts", "bisociative", "robotics", "live", "transcribe", "native-audio", "image", "computer-use", "deep-research", "antigravity", "exp-", "nano-banana", "banana")


def clean_html(raw: str) -> str:
    return "\n".join(line.lstrip() for line in raw.splitlines())


# ==============================================================================
# 2. INJEKSI CSS GAYA ADOBE CREATIVE CLOUD & TOMBOL BIRU MUDA TIPIS
# ==============================================================================
def inject_custom_css() -> None:
    st.markdown(clean_html("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
        :root{color-scheme:light;}
        html,body,[class*="css"],.stApp{font-family:'Plus Jakarta Sans',-apple-system,BlinkMacSystemFont,sans-serif;background-color:#FFFFFF!important;color:#1F2937!important;}
        [data-testid="stHeader"]{background-color:rgba(255,255,255,0.96)!important;backdrop-filter:blur(8px);border-bottom:1px solid #F1F5F9;height:3.1rem;}
        .block-container{padding:3.85rem 2.5rem 2.75rem 2.5rem!important;max-width:1360px;}
        [data-testid="stSidebar"]{background-color:#F8FAFC!important;border-right:1px solid #E2E8F0;}
        [data-testid="stSidebar"] *{color:#1E293B;}
        .adobe-brand-row{display:flex;align-items:center;gap:12px;min-height:44px;flex-wrap:wrap;}
        .adobe-brand-mark{width:32px;height:32px;border-radius:7px;background:linear-gradient(135deg,#EB1000 0%,#D70E00 100%);color:#FFF!important;display:inline-flex;align-items:center;justify-content:center;font-weight:800;font-size:1rem;flex-shrink:0;}
        .adobe-brand-title{font-weight:800;font-size:1.08rem;color:#111827!important;letter-spacing:-0.02em;white-space:nowrap;}
        .adobe-nav-divider{color:#D1D5DB;font-weight:400;}
        .adobe-nav-sub{font-size:0.85rem;font-weight:600;color:#4B5563!important;white-space:nowrap;}
        .adobe-brand-tag{background:#EFF6FF;border:1px solid #DBEAFE;color:#1D4ED8!important;font-size:0.74rem;font-weight:700;padding:3px 10px;border-radius:999px;white-space:nowrap;}
        .adobe-breadcrumb-strip{border-top:1px solid #F1F5F9;border-bottom:1px solid #E5E7EB;padding:0.5rem 0;margin:0.45rem 0 1.25rem 0;font-size:0.78rem;color:#6B7280;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;}
        .adobe-breadcrumb-strip strong{color:#111827;font-weight:700;}
        .adobe-hero{position:relative;background:radial-gradient(ellipse at 76% 18%,rgba(45,212,191,0.44) 0%,rgba(16,185,129,0) 46%),radial-gradient(ellipse at 52% 26%,rgba(56,189,248,0.30) 0%,rgba(14,165,233,0) 52%),linear-gradient(135deg,#040B18 0%,#091B34 45%,#0D3354 78%,#10496A 100%);border-radius:16px;padding:2.5rem 2.75rem 2.6rem 2.75rem;margin-bottom:1.5rem;color:#FFF!important;overflow:hidden;box-shadow:0 20px 42px -16px rgba(4,11,24,0.42);}
        .hero-mountain-back{position:absolute;right:0;bottom:0;width:68%;height:62%;background:linear-gradient(180deg,rgba(15,39,68,0.72) 0%,rgba(6,16,33,0.94) 100%);clip-path:polygon(0% 100%,18% 58%,35% 74%,56% 24%,74% 56%,88% 36%,100% 60%,100% 100%);pointer-events:none;}
        .hero-mountain-front{position:absolute;right:0;bottom:0;width:52%;height:44%;background:linear-gradient(180deg,rgba(8,22,42,0.85) 0%,rgba(4,11,24,0.98) 100%);clip-path:polygon(0% 100%,24% 48%,46% 78%,68% 18%,89% 62%,100% 42%,100% 100%);pointer-events:none;}
        .hero-content{position:relative;z-index:2;max-width:720px;}
        .adobe-hero-eyebrow{display:inline-block;background:rgba(255,255,255,0.13);border:1px solid rgba(255,255,255,0.25);color:#E0F2FE!important;font-size:0.72rem;font-weight:700;letter-spacing:0.06em;text-transform:uppercase;padding:4px 12px;border-radius:999px;margin-bottom:0.85rem;}
        .adobe-hero-title{font-size:2.2rem;font-weight:800;letter-spacing:-0.03em;line-height:1.14;color:#FFF!important;margin:0 0 0.7rem 0;}
        .adobe-hero-sub{font-size:1.0rem;line-height:1.6;color:#E2E8F0!important;margin:0 0 1.2rem 0;}
        .adobe-hero-pills{display:flex;flex-wrap:wrap;gap:8px;align-items:center;}
        .hero-info-chip{background:rgba(255,255,255,0.12);border:1px solid rgba(255,255,255,0.24);color:#FFF!important;font-weight:600;font-size:0.80rem;padding:5px 13px;border-radius:999px;}
        div[data-testid="stButton"]>button,div[data-testid="stDownloadButton"]>button{border-radius:999px!important;padding:0.54rem 1.15rem!important;font-weight:700!important;font-size:0.85rem!important;cursor:pointer!important;border:1.5px solid #BFDBFE!important;background:linear-gradient(180deg,#F5FAFF 0%,#E8F2FF 100%)!important;color:#1E3A8A!important;box-shadow:0 2px 0 #BFDBFE,0 4px 10px rgba(30,58,138,0.06)!important;transition:all 0.14s ease!important;min-height:43px!important;}
        div[data-testid="stButton"]>button *,div[data-testid="stDownloadButton"]>button *{color:#1E3A8A!important;}
        div[data-testid="stButton"]>button:hover,div[data-testid="stDownloadButton"]>button:hover{border-color:#60A5FA!important;background:linear-gradient(180deg,#EBF4FF 0%,#DBEAFE 100%)!important;transform:translateY(-1px)!important;box-shadow:0 3px 0 #93C5FD,0 6px 14px rgba(20,115,230,0.14)!important;}
        div[data-testid="stButton"]>button:hover *,div[data-testid="stDownloadButton"]>button:hover *{color:#0F3B82!important;}
        div[data-testid="stButton"]>button:active,div[data-testid="stDownloadButton"]>button:active{transform:translateY(1px)!important;box-shadow:0 1px 0 #BFDBFE!important;}
        div[data-testid="stButton"]>button[kind="primary"],div[data-testid="stButton"]>button[data-testid="baseButton-primary"],div[data-testid="stButton"]>button[data-testid="stBaseButton-primary"],div[data-testid="stDownloadButton"]>button[kind="primary"],div[data-testid="stDownloadButton"]>button[data-testid="baseButton-primary"],div[data-testid="stDownloadButton"]>button[data-testid="stBaseButton-primary"]{background:linear-gradient(180deg,#1E82F5 0%,#1473E6 100%)!important;border:1.5px solid #0E5EC2!important;color:#FFF!important;box-shadow:0 3px 0 #0B4B9C,0 6px 16px rgba(20,115,230,0.28)!important;}
        div[data-testid="stButton"]>button[kind="primary"] *,div[data-testid="stButton"]>button[data-testid="baseButton-primary"] *,div[data-testid="stButton"]>button[data-testid="stBaseButton-primary"] *,div[data-testid="stDownloadButton"]>button[kind="primary"] *,div[data-testid="stDownloadButton"]>button[data-testid="baseButton-primary"] *,div[data-testid="stDownloadButton"]>button[data-testid="stBaseButton-primary"] *{color:#FFF!important;}
        div[data-testid="stButton"]>button[kind="primary"]:hover,div[data-testid="stButton"]>button[data-testid="baseButton-primary"]:hover,div[data-testid="stButton"]>button[data-testid="stBaseButton-primary"]:hover,div[data-testid="stDownloadButton"]>button[kind="primary"]:hover,div[data-testid="stDownloadButton"]>button[data-testid="baseButton-primary"]:hover,div[data-testid="stDownloadButton"]>button[data-testid="stBaseButton-primary"]:hover{background:linear-gradient(180deg,#1473E6 0%,#0D62CA 100%)!important;border-color:#09499B!important;transform:translateY(-1px)!important;box-shadow:0 4px 0 #084088,0 8px 18px rgba(20,115,230,0.36)!important;}
        .adobe-section-center{text-align:center;margin:1.65rem 0 1.0rem 0;}
        .adobe-section-title{font-size:1.7rem;font-weight:800;letter-spacing:-0.025em;color:#111827!important;margin-bottom:0.3rem;}
        .adobe-section-sub{font-size:0.93rem;color:#6B7280!important;}
        a.clickable-card-link{text-decoration:none!important;color:inherit!important;display:block;height:100%;}
        .adobe-photo-card{background:#FFF;border:1px solid #E5E7EB;border-radius:16px;overflow:hidden;box-shadow:0 8px 24px -10px rgba(15,23,42,0.08);height:100%;display:flex;flex-direction:column;transition:transform 0.18s ease,border-color 0.18s ease,box-shadow 0.18s ease;}
        a.clickable-card-link:hover .adobe-photo-card{transform:translateY(-3px);border-color:#60A5FA;box-shadow:0 16px 32px -12px rgba(20,115,230,0.20);}
        .adobe-photo-media{width:100%;height:220px;background:linear-gradient(135deg,#0F172A 0%,#1E3A8A 100%);position:relative;overflow:hidden;}
        .adobe-photo-media img{width:100%;height:100%;object-fit:cover;display:block;}
        .adobe-photo-badge{position:absolute;top:14px;left:14px;background:rgba(15,23,42,0.82);backdrop-filter:blur(6px);color:#FFF!important;font-size:0.72rem;font-weight:700;padding:4px 11px;border-radius:999px;}
        .adobe-photo-body{padding:1.2rem 1.35rem;flex:1;display:flex;flex-direction:column;justify-content:space-between;}
        .adobe-photo-title{font-size:1.08rem;font-weight:800;color:#111827!important;margin-bottom:0.4rem;line-height:1.32;}
        .adobe-photo-desc{font-size:0.84rem;color:#4B5563!important;line-height:1.5;margin-bottom:0.7rem;}
        .adobe-photo-cta{font-size:0.80rem;font-weight:700;color:#1473E6!important;}
        .news-strip-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px;margin-top:10px;margin-bottom:10px;}
        a.news-mini-item{display:block;text-decoration:none!important;background:#F8FAFC;border:1px solid #E5E7EB;border-radius:12px;padding:0.75rem 1rem;transition:border-color 0.15s ease,background-color 0.15s ease;}
        a.news-mini-item:hover{border-color:#60A5FA;background:#EFF6FF;}
        .news-mini-meta{font-size:0.71rem;font-weight:700;color:#1473E6;margin-bottom:3px;}
        .news-mini-title{font-size:0.83rem;font-weight:700;color:#111827;line-height:1.35;}
        .adobe-app-card{background:#FFF;border:1px solid #E5E7EB;border-radius:14px;padding:1.05rem 1.15rem;height:100%;transition:border-color 0.2s ease,box-shadow 0.2s ease;}
        .adobe-app-card-active{border:2px solid #1473E6!important;background:#F5FAFF!important;box-shadow:0 8px 20px -8px rgba(20,115,230,0.22);}
        .adobe-app-card:hover{border-color:#93C5FD;box-shadow:0 8px 20px -8px rgba(20,115,230,0.14);}
        .adobe-app-head{display:flex;align-items:center;gap:11px;margin-bottom:0.55rem;}
        .adobe-monogram{width:40px;height:40px;border-radius:10px;color:#FFF!important;font-weight:800;font-size:0.86rem;display:inline-flex;align-items:center;justify-content:center;flex-shrink:0;}
        .adobe-app-name{font-size:0.90rem;font-weight:800;color:#111827!important;line-height:1.25;}
        .adobe-app-score{font-size:0.78rem;font-weight:700;color:#1473E6!important;margin-top:2px;}
        .adobe-app-desc{font-size:0.80rem;color:#4B5563!important;line-height:1.45;}
        .ptn-card{background:#FFF;border:1px solid #E5E7EB;border-radius:14px;overflow:hidden;box-shadow:0 4px 14px -6px rgba(15,23,42,0.08);height:100%;margin-bottom:12px;transition:transform 0.16s ease,border-color 0.16s ease,box-shadow 0.16s ease;}
        a.clickable-card-link:hover .ptn-card{transform:translateY(-3px);border-color:#60A5FA;box-shadow:0 12px 24px -10px rgba(20,115,230,0.22);}
        .ptn-img-wrap{width:100%;height:122px;background:linear-gradient(135deg,#0F172A 0%,#1E40AF 100%);position:relative;overflow:hidden;}
        .ptn-img-wrap img{width:100%;height:100%;object-fit:cover;display:block;}
        .ptn-rank-pill{position:absolute;top:8px;left:8px;background:rgba(17,24,39,0.84);color:#FFF!important;font-size:0.70rem;font-weight:800;padding:2px 8px;border-radius:999px;}
        .ptn-body{padding:0.78rem 0.9rem;}
        .ptn-title{font-size:0.88rem;font-weight:800;color:#111827!important;line-height:1.25;}
        .ptn-loc{font-size:0.73rem;color:#6B7280!important;margin:2px 0 6px 0;}
        .ptn-status{display:inline-block;font-size:0.71rem;font-weight:700;padding:2px 8px;border-radius:999px;}
        .ptn-visit-cue{font-size:0.71rem;font-weight:700;color:#1473E6!important;margin-top:6px;}
        .adobe-card-yellow{background:linear-gradient(125deg,#FDE047 0%,#FB923C 100%);border-radius:14px;padding:1.3rem 1.4rem;color:#18181B!important;min-height:148px;display:flex;flex-direction:column;justify-content:space-between;box-shadow:0 10px 24px -10px rgba(251,146,60,0.40);margin-bottom:10px;}
        .adobe-card-coral{background:linear-gradient(125deg,#FDA4AF 0%,#FDBA74 100%);border-radius:14px;padding:1.3rem 1.4rem;color:#18181B!important;min-height:148px;display:flex;flex-direction:column;justify-content:space-between;box-shadow:0 10px 24px -10px rgba(251,113,133,0.36);margin-bottom:10px;}
        .adobe-card-purple{background:linear-gradient(125deg,#C026D3 0%,#6D28D9 100%);border-radius:14px;padding:1.3rem 1.4rem;color:#FFF!important;min-height:148px;display:flex;flex-direction:column;justify-content:space-between;box-shadow:0 10px 24px -10px rgba(109,40,217,0.42);margin-bottom:10px;}
        .adobe-card-purple *{color:#FFF!important;}
        .acard-kicker{font-size:0.74rem;font-weight:800;text-transform:uppercase;letter-spacing:0.06em;opacity:0.85;}
        .acard-big{font-size:1.65rem;font-weight:800;letter-spacing:-0.02em;line-height:1.15;margin:0.3rem 0;}
        .acard-desc{font-size:0.84rem;font-weight:500;line-height:1.45;opacity:0.94;}
        .why-pillar-box{text-align:center;padding:1.25rem 1.1rem;background:#FAFAFA;border:1px solid #E5E7EB;border-radius:14px;height:100%;}
        .why-pillar-badge{display:inline-flex;align-items:center;justify-content:center;width:38px;height:38px;border-radius:10px;background:#EFF6FF;border:1px solid #BFDBFE;color:#1473E6;font-weight:800;font-size:0.95rem;margin-bottom:0.65rem;}
        .why-pillar-title{font-size:0.96rem;font-weight:800;color:#111827!important;margin-bottom:0.35rem;}
        .why-pillar-desc{font-size:0.82rem;color:#4B5563!important;line-height:1.5;}
        [data-testid="stVerticalBlockBorderWrapper"]{background-color:#FFF!important;border:1px solid #E5E7EB!important;border-radius:14px!important;padding:1.15rem 1.3rem!important;box-shadow:0 4px 16px -6px rgba(15,23,42,0.05);overflow:hidden;}
        h1,h2,h3,h4,h5,h6{color:#111827!important;letter-spacing:-0.015em;} p,label,.stMarkdown{color:#374151;}
        .stTabs [data-baseweb="tab-list"]{gap:8px;background-color:#F8FAFC;padding:6px;border-radius:999px;border:1px solid #E2E8F0;flex-wrap:wrap;}
        .stTabs [data-baseweb="tab"]{height:38px;border-radius:999px!important;padding:0 18px!important;font-weight:700!important;font-size:0.84rem!important;color:#1E3A8A!important;border:1px solid #BFDBFE!important;background-color:#EFF6FF!important;margin:0!important;}
        .stTabs [data-baseweb="tab"] *{color:#1E3A8A!important;}
        .stTabs [data-baseweb="tab"]:hover{background-color:#DBEAFE!important;border-color:#60A5FA!important;}
        .stTabs [aria-selected="true"]{background-color:#1473E6!important;border-color:#0E5EC2!important;color:#FFF!important;box-shadow:0 2px 8px rgba(20,115,230,0.25)!important;}
        .stTabs [aria-selected="true"] *{color:#FFF!important;}
        .stTabs [data-baseweb="tab-highlight"],.stTabs [data-baseweb="tab-border"]{display:none!important;height:0!important;background:transparent!important;}
        [data-testid="stMarkdownContainer"] table{display:block;width:100%;max-width:100%;overflow-x:auto;border-collapse:collapse;margin:0.75rem 0;font-size:0.84rem;}
        [data-testid="stMarkdownContainer"] th{background-color:#F3F4F6;color:#111827;font-weight:700;text-align:left;padding:8px 12px;border:1px solid #E5E7EB;white-space:nowrap;}
        [data-testid="stMarkdownContainer"] td{padding:7px 12px;border:1px solid #E5E7EB;color:#1F2937;}
        [data-testid="stMarkdownContainer"] pre{max-width:100%;overflow-x:auto!important;border-radius:10px;}
        [data-baseweb="select"]>div,[data-baseweb="input"]>div{background-color:#F9FAFB!important;border-color:#D1D5DB!important;border-radius:10px!important;color:#111827!important;}
        .stat-strip{background:#F9FAFB;border:1px solid #E5E7EB;border-radius:12px;padding:0.9rem 1.1rem;height:100%;}
        .stat-strip-label{font-size:0.73rem;font-weight:700;text-transform:uppercase;letter-spacing:0.05em;color:#6B7280;margin-bottom:0.25rem;}
        .stat-strip-val{font-size:1.42rem;font-weight:800;color:#111827;font-variant-numeric:tabular-nums;}
        .stat-strip-sub{font-size:0.78rem;color:#4B5563;margin-top:0.18rem;}
        .plain-verdict-box{background:#F8FAFC;border-left:4px solid #1473E6;border-radius:0 12px 12px 0;padding:0.9rem 1.2rem;margin:0.65rem 0 1rem 0;font-size:0.91rem;color:#1E293B;line-height:1.55;}
        .plain-verdict-good{background:#ECFDF5;border-left-color:#059669;}
        .plain-verdict-warn{background:#FFFBEB;border-left-color:#D97706;}
        .target-progress-wrap{background:#FFF;border:1px solid #E5E7EB;border-radius:12px;padding:0.95rem 1.2rem;margin:0.85rem 0;}
        .target-progress-track{width:100%;height:12px;background:#E5E7EB;border-radius:999px;overflow:hidden;margin:8px 0 4px 0;}
        .target-progress-fill{height:100%;border-radius:999px;transition:width 0.4s ease;}
        .subtest-badge{display:inline-block;background:#EFF6FF;border:1px solid #DBEAFE;color:#1D4ED8;font-size:0.72rem;font-weight:700;letter-spacing:0.04em;text-transform:uppercase;padding:3px 10px;border-radius:999px;margin-bottom:0.35rem;}
        .sync-pill-active{display:inline-block;background:#DCFCE7;color:#166534!important;font-size:0.74rem;font-weight:700;padding:3px 10px;border-radius:999px;}
        .ai-memory-badge{display:inline-block;background:#EFF6FF;color:#1D4ED8;border:1px solid #BFDBFE;font-size:0.80rem;font-weight:700;padding:5px 13px;border-radius:999px;margin-bottom:0.65rem;}
        .ai-speed-badge{display:inline-block;background:#ECFDF5;color:#047857;border:1px solid #A7F3D0;font-size:0.80rem;font-weight:700;padding:5px 13px;border-radius:999px;margin-bottom:0.65rem;}
        .zone-legend-bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;background:#FAFAFA;border:1px solid #E5E7EB;border-radius:12px;padding:8px 12px;margin-bottom:12px;}
        .zone-chip{display:inline-flex;align-items:center;gap:5px;font-size:0.73rem;font-weight:600;color:#1F2937;background:#FFF;border:1px solid #E5E7EB;border-radius:999px;padding:2px 9px;font-variant-numeric:tabular-nums;}
        .zone-dot{width:9px;height:9px;border-radius:50%;display:inline-block;}
        [data-testid="stDataFrame"],[data-testid="stTable"]{border:none!important;}
        .clean-table-scroll{width:100%;overflow-x:auto;overflow-y:auto;border:none!important;background:transparent!important;}
        .clean-table-scroll::-webkit-scrollbar{width:5px;height:5px;}
        .clean-table-scroll::-webkit-scrollbar-thumb{background:#CBD5E1;border-radius:999px;}
        table.clean-borderless{width:100%;border-collapse:collapse;border-spacing:0;border:none!important;background:transparent!important;font-size:0.84rem;}
        table.clean-borderless thead,table.clean-borderless tbody,table.clean-borderless tr,table.clean-borderless th,table.clean-borderless td{border:none!important;outline:none!important;}
        table.clean-borderless thead th{position:sticky;top:0;background-color:#EFF6FF;color:#1E3A8A;font-weight:700;font-size:0.73rem;text-transform:uppercase;letter-spacing:0.04em;padding:9px 12px;text-align:left;white-space:nowrap;z-index:1;}
        table.clean-borderless thead th:first-child{border-radius:8px 0 0 8px;} table.clean-borderless thead th:last-child{border-radius:0 8px 8px 0;}
        table.clean-borderless tbody tr{transition:background-color 0.15s ease;} table.clean-borderless tbody tr:nth-child(even){background-color:#F8FAFC;} table.clean-borderless tbody tr:hover{background-color:#EFF6FF;}
        table.clean-borderless tbody td{padding:8px 12px;color:#1F2937;vertical-align:middle;white-space:nowrap;}
        table.clean-borderless .align-right{text-align:right;font-variant-numeric:tabular-nums;} table.clean-borderless .cell-muted{color:#6B7280;font-size:0.79rem;font-variant-numeric:tabular-nums;}
        table.clean-borderless .cell-accent{font-weight:700;color:#1473E6;font-variant-numeric:tabular-nums;} table.clean-borderless .cell-primary{font-weight:600;color:#111827;}
        .adobe-footer{margin-top:2.75rem;background:#FAFAFA;border-top:1px solid #E5E7EB;border-radius:16px;padding:2.1rem 2.3rem;}
        .footer-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:1.5rem;}
        .footer-col-title{font-size:0.86rem;font-weight:800;color:#111827;margin-bottom:0.7rem;}
        .footer-item{font-size:0.80rem;color:#4B5563;margin-bottom:0.44rem;line-height:1.48;}
        .footer-bottom{margin-top:1.5rem;padding-top:1rem;border-top:1px solid #E5E7EB;display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;font-size:0.78rem;color:#6B7280;}
        hr{border-color:#E5E7EB!important;margin-top:1.4rem!important;margin-bottom:1.4rem!important;}
        </style>
    """), unsafe_allow_html=True)


# ==============================================================================
# 3. DATABASE, KEAMANAN & MANAJEMEN SESI PERSISTEN
# ==============================================================================
def hash_password(password: str) -> str: return hashlib.sha256(password.encode("utf-8")).hexdigest()
def get_connection() -> sqlite3.Connection: return sqlite3.connect(DB_PATH, timeout=15, check_same_thread=False)


def init_db() -> None:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS users (email TEXT PRIMARY KEY, password TEXT NOT NULL, role TEXT CHECK(role IN ('admin', 'pelihat')) NOT NULL)")
        cursor.execute("CREATE TABLE IF NOT EXISTS user_sessions (token TEXT PRIMARY KEY, email TEXT NOT NULL, role TEXT NOT NULL, created_at TEXT NOT NULL)")
        cursor.execute("CREATE TABLE IF NOT EXISTS app_settings (key TEXT PRIMARY KEY, value TEXT)")
        cursor.execute("CREATE TABLE IF NOT EXISTS ai_memory_cache (cache_key TEXT PRIMARY KEY, subjek TEXT NOT NULL, pertanyaan TEXT NOT NULL, responses_json TEXT NOT NULL, created_at TEXT NOT NULL)")
        cursor.execute("CREATE TABLE IF NOT EXISTS nilai_to (id INTEGER PRIMARY KEY AUTOINCREMENT, nis TEXT NOT NULL, nama TEXT NOT NULL, kategori TEXT NOT NULL, nama_to TEXT NOT NULL, tanggal DATE NOT NULL, utbk_pu REAL DEFAULT 0, utbk_pk REAL DEFAULT 0, utbk_ppu REAL DEFAULT 0, utbk_pbm REAL DEFAULT 0, utbk_lit_indo_1 REAL DEFAULT 0, utbk_lit_indo_2 REAL DEFAULT 0, utbk_lit_ing REAL DEFAULT 0, utbk_pm REAL DEFAULT 0, total_utbk REAL DEFAULT 0)")
        existing_cols = {row[1] for row in cursor.execute("PRAGMA table_info(nilai_to)").fetchall()}
        if "utbk_lit_indo_1" not in existing_cols:
            cursor.execute("ALTER TABLE nilai_to ADD COLUMN utbk_lit_indo_1 REAL DEFAULT 0")
            if "utbk_lit_indo" in existing_cols: cursor.execute("UPDATE nilai_to SET utbk_lit_indo_1 = COALESCE(utbk_lit_indo, 0)")
        if "utbk_lit_indo_2" not in existing_cols: cursor.execute("ALTER TABLE nilai_to ADD COLUMN utbk_lit_indo_2 REAL DEFAULT 0")
        cursor.execute("INSERT OR IGNORE INTO users VALUES (?, ?, 'admin')", ("fawwaz.i.azzaka", hash_password("admin123")))
        cursor.execute("INSERT OR IGNORE INTO users VALUES (?, ?, 'pelihat')", ("pelihat@gmail.com", hash_password("user123")))
        conn.commit()


def get_setting(key: str, default: str = "") -> str:
    with get_connection() as conn: row = conn.execute("SELECT value FROM app_settings WHERE key=?", (key,)).fetchone()
    return row[0] if row else default


def set_setting(key: str, value: str) -> None:
    with get_connection() as conn: conn.execute("INSERT INTO app_settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value)); conn.commit()


def create_session_token(email: str, role: str) -> str:
    token = secrets.token_urlsafe(24)
    with get_connection() as conn: conn.execute("INSERT INTO user_sessions (token, email, role, created_at) VALUES (?, ?, ?, ?)", (token, email, role, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))); conn.commit()
    return token


def get_session_by_token(token: str) -> tuple[str, str] | None:
    if not token: return None
    with get_connection() as conn: row = conn.execute("SELECT email, role FROM user_sessions WHERE token=?", (token,)).fetchone()
    return (row[0], row[1]) if row else None


def delete_session_token(token: str) -> None:
    if not token: return
    with get_connection() as conn: conn.execute("DELETE FROM user_sessions WHERE token=?", (token,)); conn.commit()


@st.cache_data(ttl=60, show_spinner=False)
def _load_all_nilai_cached() -> pd.DataFrame:
    with get_connection() as conn: df = pd.read_sql_query("SELECT * FROM nilai_to ORDER BY tanggal ASC, id ASC", conn)
    if not df.empty:
        for col in [*SUB_UTBK_COLS, "total_utbk"]: df[col] = pd.to_numeric(df[col] if col in df.columns else 0.0, errors="coerce").fillna(0.0)
        for col_str in ["nis", "nama", "kategori", "nama_to", "tanggal"]:
            if col_str in df.columns: df[col_str] = df[col_str].fillna("").astype(str)
    return df


def load_all_nilai() -> pd.DataFrame: return _load_all_nilai_cached().copy()
def invalidate_data_cache() -> None: _load_all_nilai_cached.clear()


def init_session_state() -> None:
    for k, v in [("active_nav", "ringkasan"), ("active_page_mode", "dashboard"), ("show_login_inline", False), ("_prev_scale_val", "Skala UTBK Asli (0 - 1000)")]:
        if k not in st.session_state: st.session_state[k] = v
    if "logged_in" in st.session_state: return
    st.session_state.logged_in, st.session_state.role, st.session_state.email, st.session_state.session_token = False, "pelihat", "Pengunjung Umum", ""
    raw_q_token = st.query_params.get("session", "")
    if isinstance(raw_q_token, list): raw_q_token = raw_q_token[0] if raw_q_token else ""
    if raw_q_token:
        restored = get_session_by_token(raw_q_token)
        if restored: st.session_state.logged_in, (st.session_state.email, st.session_state.role), st.session_state.session_token = True, restored, raw_q_token
        else:
            try: del st.query_params["session"]
            except Exception: pass


def login_user(email_input: str, password_input: str) -> bool:
    email_clean, hashed_input = email_input.strip().lower(), hash_password(password_input)
    with get_connection() as conn: user = conn.execute("SELECT role, password FROM users WHERE LOWER(email)=?", (email_clean,)).fetchone()
    if user and (user[1] == hashed_input or user[1] == password_input):
        token = create_session_token(email_clean, user[0])
        st.session_state.logged_in, st.session_state.role, st.session_state.email, st.session_state.session_token, st.session_state.show_login_inline = True, user[0], email_clean, token, False
        st.query_params["session"] = token; st.rerun()
        return True
    return False


def logout_user() -> None:
    delete_session_token(st.session_state.get("session_token", ""))
    try:
        if "session" in st.query_params: del st.query_params["session"]
    except Exception: pass
    st.session_state.logged_in, st.session_state.role, st.session_state.email, st.session_state.session_token, st.session_state.active_page_mode = False, "pelihat", "Pengunjung Umum", "", "dashboard"
    st.rerun()


# ==============================================================================
# 4. BERITA SNBP/UTBK LIVE & REFERENSI TOP 10 PTN DINAMIS
# ==============================================================================
def _tarik_rss_google_news(query_str: str, limit: int = 5) -> tuple[list[dict], str | None]:
    rss_url = f"https://news.google.com/rss/search?q={urllib.parse.quote(query_str)}&hl=id&gl=ID&ceid=ID:id"
    try:
        req = urllib.request.Request(rss_url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36", "Accept": "application/rss+xml, application/xml, text/xml;q=0.9, */*;q=0.8"})
        with urllib.request.urlopen(req, timeout=10) as resp: xml_bytes = resp.read()
        root = ET.fromstring(xml_bytes)
        parsed_items = []
        for it in root.findall(".//item"):
            raw_title, link, pub_raw = (it.findtext("title") or "").strip(), (it.findtext("link") or "https://snpmb.id").strip(), (it.findtext("pubDate") or "").strip()
            src_el = it.find("source")
            src_name = src_el.text.strip() if (src_el is not None and src_el.text) else "Media Nasional"
            clean_title = re.sub(r"\s+-\s+[^-]+$", "", raw_title).strip() or raw_title
            if not clean_title: continue
            dt_obj, tgl_ringkas = datetime(1970, 1, 1), "Terkini"
            if pub_raw:
                try: dt_obj = parsedate_to_datetime(pub_raw).replace(tzinfo=None); tgl_ringkas = dt_obj.strftime("%d %b %Y %H:%M")
                except Exception: tgl_ringkas = pub_raw[:16]
            parsed_items.append({"dt": dt_obj, "title": clean_title, "source": src_name, "date": tgl_ringkas, "url": link, "desc": f"Berita terbaru seputar seleksi masuk PTN, SNBP, dan UTBK-SNBT diterbitkan oleh {src_name}."})
        parsed_items.sort(key=lambda x: x["dt"], reverse=True)
        hasil = []
        for idx, item in enumerate(parsed_items[:limit]): item.pop("dt", None); item["img"] = FOTO_BERITA_CADANGAN[idx % len(FOTO_BERITA_CADANGAN)]; hasil.append(item)
        return hasil, None
    except Exception as exc: return [], str(exc)


def fetch_berita_snbp_utbk_live(limit: int = 5, force_refresh: bool = False) -> tuple[list[dict], bool, str]:
    fallback_news = [
        {"title": "Peluncuran Resmi SNPMB 2027: Jadwal Lengkap Seleksi Jalur SNBP & UTBK-SNBT", "source": "Portal Resmi SNPMB", "date": "15 Des 2026", "url": "https://snpmb.id", "desc": "Informasi jadwal resmi registrasi akun sekolah, pengisian PDSS, pendaftaran SNBP (2-16 Feb 2027), dan pelaksanaan UTBK-SNBT (20-29 Apr 2027).", "img": FOTO_BERITA_CADANGAN[0]},
        {"title": "Ketentuan Terbaru Seleksi Masuk PTN 2027 Mengacu Permendiktisaintek No. 3 Tahun 2026", "source": "Kemdiktisaintek / SNPMB", "date": "16 Des 2026", "url": "https://snpmb.id/informasi-umum", "desc": "Penyesuaian ketentuan kuota akreditasi sekolah pada SNBP, persyaratan nilai Tes Kemampuan Akademik (TKA), serta mekanisme seleksi UTBK-SNBT.", "img": FOTO_BERITA_CADANGAN[1]},
        {"title": "Jadwal Penting UTBK-SNBT 2027: Pendaftaran 29 Maret dan Pelaksanaan April 2027", "source": "Jadwal Resmi SNPMB", "date": "15 Des 2026", "url": "https://snpmb.id/jadwal", "desc": "Persiapkan kesiapan 8 sub-tes sejak dini menghadapi pendaftaran UTBK-SNBT 29 Maret - 5 April 2027 dan pengumuman hasil 1 Juni 2027.", "img": FOTO_BERITA_CADANGAN[2]},
        {"title": "Panduan Persiapan Akun SNPMB Sekolah dan Siswa Tahun Ajaran 2027", "source": "Portal SNPMB", "date": "Des 2026", "url": "https://portal.snpmb.id", "desc": "Registrasi akun SNPMB sekolah dibuka 4 Januari 2027 dan registrasi akun SNPMB siswa dimulai 13 Januari 2027.", "img": FOTO_BERITA_CADANGAN[3]},
    ]
    now_ts, cached = time.time(), st.session_state.get("live_news_cache")
    if not force_refresh and cached and (now_ts - cached.get("ts", 0)) < 900: return cached["items"], True, f"Feed Berita Live (Diperbarui {cached['time_str']})"
    items, err = _tarik_rss_google_news("(SNBP OR UTBK OR SNBT OR SNPMB) when:14d", limit=limit)
    if not items: items, err2 = _tarik_rss_google_news("SNBP OR UTBK OR SNBT OR SNPMB", limit=limit); err = err or err2
    if items:
        waktu_str = datetime.now().strftime("%d-%m-%Y %H:%M")
        st.session_state["live_news_cache"] = {"items": items, "ts": now_ts, "time_str": waktu_str}
        return items, True, f"Feed Berita Live (Diperbarui {waktu_str})"
    return fallback_news[:limit], False, f"Arsip Cadangan (Koneksi RSS tertunda: {err or 'timeout'})"


@st.cache_data(ttl=1800, show_spinner=False)
def _fetch_ptn_from_url_cached(ptn_url: str) -> list[dict] | None:
    if not ptn_url.strip(): return None
    try:
        with urllib.request.urlopen(urllib.request.Request(ptn_url.strip(), headers={"User-Agent": "Mozilla/5.0"}), timeout=10) as resp: raw = resp.read()
        txt = raw.decode("utf-8", errors="ignore").strip()
        data = json.loads(txt) if txt.startswith("[") else pd.read_csv(io.BytesIO(raw)).to_dict(orient="records")
        cleaned = [{"rank": int(it.get("rank", i)), "singkatan": str(it.get("singkatan", f"PTN-{i}")), "nama": str(it.get("nama", "")), "kota": str(it.get("kota", "Indonesia")), "acuan_skor": int(float(it.get("acuan_skor", 680))), "url": str(it.get("url", "https://snpmb.id")), "img": str(it.get("img", FOTO_BERITA_CADANGAN[i % len(FOTO_BERITA_CADANGAN)]))} for i, it in enumerate(data[:10], start=1)]
        return [c for c in cleaned if c["nama"]] or None
    except Exception: return None


def get_top10_ptn_dinamis() -> tuple[list[dict], str]:
    sync_ptn_url = get_setting("ptn_sync_url", "").strip()
    if sync_ptn_url:
        remote_ptn = _fetch_ptn_from_url_cached(sync_ptn_url)
        if remote_ptn: return remote_ptn, "Tersinkron Otomatis dari Tautan Eksternal"
    custom_json = get_setting("ptn_custom_json", "").strip()
    if custom_json:
        try:
            parsed = json.loads(custom_json)
            if isinstance(parsed, list) and parsed: return parsed, "Daftar Kustom Pengelola (Panel Admin)"
        except Exception: pass
    return DEFAULT_TOP_10_PTN, "QS World University Rankings 2027 (Edisi Terbaru 2026)"


# ==============================================================================
# 5. HELPER SKALA (0-1000 vs 1-100), KATEGORISASI & PARSER SPREADSHEET
# ==============================================================================
def normalisasi_kunci(val: object) -> str: return re.sub(r"\s+", " ", str(val or "").strip()).lower()
def _natural_key(text: object) -> tuple: return tuple((0, int(p)) if p.isdigit() else (1, p.lower()) for p in re.split(r"(\d+)", str(text or "")))
def _hitung_rata_utbk_akurat(vals_sub: list[float], tot_raw: float = 0.0) -> float: return round(float(tot_raw), 2) if (tot_raw and float(tot_raw) > 0) else (round(sum(float(v) for v in vals_sub) / len(vals_sub), 2) if vals_sub else 0.0)


def konversi_nilai_skala(nilai: float, is_skala_100: bool) -> float:
    val = float(nilai)
    return round(val, 2) if not is_skala_100 else (0.0 if val <= 0 else round(max(1.0, min(100.0, val / 10.0)), 2))


def konversi_df_ke_skala(df: pd.DataFrame, is_skala_100: bool) -> pd.DataFrame:
    if not is_skala_100 or df.empty: return df.copy()
    out = df.copy()
    for col in [*SUB_UTBK_COLS, "total_utbk"]:
        if col in out.columns: out[col] = out[col].apply(lambda v: konversi_nilai_skala(v, True))
    return out


def get_skala_meta(is_skala_100: bool) -> dict:
    if is_skala_100: return {"urutan": URUTAN_KATEGORI_100, "warna": WARNA_KATEGORI_100, "zona": ZONA_SKOR_GRAFIK_100, "max_axis": 100, "dtick": 5, "step_pad": 3, "band_step": 5, "min_span": 15, "min_label_h": 2.5}
    return {"urutan": URUTAN_KATEGORI, "warna": WARNA_KATEGORI, "zona": ZONA_SKOR_GRAFIK, "max_axis": 1000, "dtick": 50, "step_pad": 30, "band_step": 50, "min_span": 150, "min_label_h": 25}


def urutkan_seri_to(df: pd.DataFrame) -> list[str]:
    if df.empty or "nama_to" not in df.columns: return []
    work = df.assign(nama_to_str=df["nama_to"].fillna("").astype(str), tanggal_str=df["tanggal"].fillna("9999-12-31").astype(str), id_num=pd.to_numeric(df.get("id", 0), errors="coerce").fillna(0))
    meta = [(str(k), str(g["tanggal_str"].min()), float(g["id_num"].min())) for k, g in work.groupby("nama_to_str", sort=False)]
    meta.sort(key=lambda item: (item[1], _natural_key(item[0]), item[2]))
    return [item[0] for item in meta]


def urutkan_df_by_to(df_agg: pd.DataFrame, urutan_to: list[str]) -> pd.DataFrame:
    if df_agg.empty: return df_agg
    order_map = {str(val): idx for idx, val in enumerate(urutan_to)}
    out = df_agg.copy(); out["nama_to"] = out["nama_to"].astype(str)
    return out.assign(_ord=out["nama_to"].map(lambda x: order_map.get(x, len(order_map)))).sort_values("_ord", kind="mergesort").drop(columns=["_ord"]).reset_index(drop=True)


def kategorikan_skor(nilai: float, is_skala_100: bool = False) -> str:
    if is_skala_100:
        for batas, label in zip([80, 75, 70, 65, 60, 55, 50, 45, 40], URUTAN_KATEGORI_100[:-1]):
            if nilai >= batas: return label
        return "< 40"
    for batas, label in zip([800, 750, 700, 650, 600, 550, 500, 450, 400], URUTAN_KATEGORI[:-1]):
        if nilai >= batas: return label
    return "< 400"


def predikat_akademik_skor(nilai: float, is_skala_100: bool = False) -> tuple[str, str]:
    n_ref = nilai * 10.0 if is_skala_100 else nilai
    if n_ref >= 750: return "Sangat Kompetitif (Unggul)", "#059669"
    if n_ref >= 650: return "Kompetitif (Baik)", "#0284C7"
    if n_ref >= 550: return "Cukup (Perlu Penguatan Terarah)", "#D97706"
    return "Perlu Penguatan Konsep Fundamental", "#E11D48"


def generate_template_excel_bytes() -> bytes:
    df_tpl = pd.DataFrame(columns=KOLOM_IMPORT_STANDAR)
    df_tpl.loc[0] = ["SISWA-01", "Contoh Nama Peserta", "Internal", "TO 1", str(date.today()), 650.0, 640.0, 630.0, 660.0, 670.0, 665.0, 680.0, 620.0, 651.88]
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer: df_tpl.to_excel(writer, index=False, sheet_name="Data_Nilai_TO_8Subtes")
    buf.seek(0); return buf.getvalue()


def parse_workbook_per_siswa(wb: openpyxl.Workbook, existing_df: pd.DataFrame | None = None, default_kategori: str = "Eksternal") -> tuple[pd.DataFrame | None, list[str]]:
    nama_to_nis, nama_to_kat, key_to_tgl, to_norm_map, max_siswa_num = {}, {}, {}, {"to 3 (reguler)": "TO 3 (REGULER)"}, 0
    if existing_df is not None and not existing_df.empty:
        for _, r in existing_df.iterrows():
            nm_low, nis_str, to_str = normalisasi_kunci(r["nama"]), str(r["nis"]).strip(), str(r["nama_to"]).strip()
            nama_to_nis[nm_low], nama_to_kat[nm_low] = nis_str, str(r["kategori"]).strip()
            m_nis = re.search(r"(\d+)$", nis_str)
            if m_nis: max_siswa_num = max(max_siswa_num, int(m_nis.group(1)))
            to_norm_map[normalisasi_kunci(to_str)] = to_str; key_to_tgl[(nm_low, normalisasi_kunci(to_str))] = str(r["tanggal"]).strip()
    default_to_dates = {"to 1": "2026-09-01", "to 2": "2026-10-01", "to 3 (reguler)": "2026-11-01", "to 3": "2026-11-01", "to 4": "2026-12-01"}
    records, matched_sheet_count, seen_sheets_low, catatan_double = [], 0, {}, []
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        if ws.max_row < 2 or ws.max_column < 2: continue
        first_cell = normalisasi_kunci(ws.cell(1, 1).value)
        col_a_texts = [normalisasi_kunci(ws.cell(r, 1).value) for r in range(1, min(ws.max_row + 1, 16))]
        if not ("subtes" in first_cell or "komponen" in first_cell or any(tag in t for t in col_a_texts for tag in ("(ppu)", "(pk)", "(pu)", "(pbm)", "(lbi 1)", "(lbi 2)"))): continue
        matched_sheet_count += 1; nama_siswa = re.sub(r"\s+", " ", sheet_name.strip()); nm_low = normalisasi_kunci(nama_siswa)
        if nm_low in seen_sheets_low: catatan_double.append(f"Lembar kerja peserta ganda terdeteksi: '{sheet_name}' (identik dengan '{seen_sheets_low[nm_low]}').")
        else: seen_sheets_low[nm_low] = sheet_name
        if nm_low in nama_to_nis: nis_val, kat_val = nama_to_nis[nm_low], nama_to_kat.get(nm_low, default_kategori)
        else: max_siswa_num += 1; nis_val, kat_val = f"SISWA-{max_siswa_num:02d}", default_kategori; nama_to_nis[nm_low] = nis_val
        to_cols, seen_to_low = [], {}
        for c in range(2, ws.max_column + 1):
            raw_h = ws.cell(1, c).value
            if raw_h is None or str(raw_h).strip() == "": continue
            h_clean = re.sub(r"\s+", " ", str(raw_h).strip()); h_low = normalisasi_kunci(h_clean)
            if h_low in seen_to_low:
                h_fixed = f"TO {c - 1}"; catatan_double.append(f"Tajuk kolom ganda pada lembar '{nama_siswa}': '{h_clean}' disesuaikan menjadi '{h_fixed}'."); h_clean, h_low = h_fixed, normalisasi_kunci(h_fixed)
            seen_to_low[h_low] = c; to_cols.append((c, to_norm_map.get(h_low, h_clean)))
        for c_idx, nama_to_val in to_cols:
            scores: dict[str, float | None] = {c: None for c in [*SUB_UTBK_COLS, "komposit_sheet"]}
            for r_idx in range(2, ws.max_row + 1):
                lbl, raw_val = normalisasi_kunci(ws.cell(r_idx, 1).value), ws.cell(r_idx, c_idx).value
                if not lbl or raw_val is None or str(raw_val).strip() == "": continue
                try: num_val = float(str(raw_val).replace(",", "."))
                except ValueError: continue
                if any(tag in lbl for tag in ("rata", "komposit", "total")): scores["komposit_sheet"] = num_val
                elif "(ppu)" in lbl or "pemahaman umum" in lbl: scores["utbk_ppu"] = num_val
                elif "(pk)" in lbl or "kuantitatif" in lbl: scores["utbk_pk"] = num_val
                elif "(pu)" in lbl or "penalaran umum" in lbl: scores["utbk_pu"] = num_val
                elif "(pbm)" in lbl or "bacaan" in lbl: scores["utbk_pbm"] = num_val
                elif "(pm)" in lbl or "penalaran matematika" in lbl: scores["utbk_pm"] = num_val
                elif "(lbe)" in lbl or "inggris" in lbl: scores["utbk_lit_ing"] = num_val
                elif "(lbi 1)" in lbl or "lbi1" in lbl or "indonesia 1" in lbl: scores["utbk_lit_indo_1"] = num_val
                elif "(lbi 2)" in lbl or "lbi2" in lbl or "indonesia 2" in lbl: scores["utbk_lit_indo_2"] = num_val
                elif "indonesia" in lbl or "(lbi)" in lbl: scores["utbk_lit_indo_1"] = num_val
            if all(scores[c] is None for c in SUB_UTBK_COLS): continue
            vals_8 = [scores[c] or 0.0 for c in SUB_UTBK_COLS]
            tot_utbk = _hitung_rata_utbk_akurat(vals_8, scores["komposit_sheet"] or 0.0)
            tgl_val = key_to_tgl.get((nm_low, normalisasi_kunci(nama_to_val)), default_to_dates.get(normalisasi_kunci(nama_to_val), str(date.today())))
            records.append({"nis": nis_val, "nama": nama_siswa, "kategori": kat_val, "nama_to": nama_to_val, "tanggal": tgl_val, **{c: vals_8[i] for i, c in enumerate(SUB_UTBK_COLS)}, "total_utbk": tot_utbk})
    if matched_sheet_count == 0 or not records: return None, catatan_double
    df_res = pd.DataFrame(records); df_res["_k_nama"], df_res["_k_to"] = df_res["nama"].apply(normalisasi_kunci), df_res["nama_to"].apply(normalisasi_kunci)
    dup_mask = df_res.duplicated(subset=["_k_nama", "_k_to"], keep="last")
    if dup_mask.any():
        for _, r_dup in df_res[dup_mask].iterrows(): catatan_double.append(f"Entri ganda pada berkas untuk **{r_dup['nama']}** ({r_dup['nama_to']}) telah digabungkan.")
        df_res = df_res[~dup_mask].copy()
    return df_res.drop(columns=["_k_nama", "_k_to"]).reset_index(drop=True), catatan_double


def proses_dataframe_import(df_mentah: pd.DataFrame, pertahankan_id: bool = False) -> tuple[pd.DataFrame | None, str | None, list[str]]:
    catatan_double: list[str] = []
    if df_mentah is None or df_mentah.empty: return None, "Berkas atau lembar kerja yang dimuat kosong.", catatan_double
    df_clean = df_mentah.copy()
    df_clean.columns = [ALIAS_KOLOM_IMPORT.get(re.sub(r"\s+", " ", str(c).strip().lower().replace(".", "")), str(c).strip().lower()) for c in df_clean.columns]
    df_clean = df_clean.loc[:, ~df_clean.columns.duplicated()]
    kurang = [k for k in ["nis", "nama", "nama_to"] if k not in df_clean.columns]
    if kurang: return None, f"Struktur berkas tidak sesuai. Kolom wajib `{', '.join(kurang)}` tidak ditemukan.", catatan_double
    has_id = pertahankan_id and ("id" in df_clean.columns)
    if has_id: df_clean["id"] = pd.to_numeric(df_clean["id"], errors="coerce").fillna(0).astype("int64")
    for col, val in {"kategori": "Eksternal", "tanggal": str(date.today()), **{c: 0.0 for c in SUB_UTBK_COLS}, "total_utbk": 0.0}.items():
        if col not in df_clean.columns: df_clean[col] = val
    df_clean = df_clean[(["id"] if has_id else []) + KOLOM_IMPORT_STANDAR].copy()
    for col in ["nis", "nama", "nama_to"]: df_clean[col] = df_clean[col].fillna("").astype(str).str.strip()
    df_clean = df_clean[(df_clean["nis"] != "") & (df_clean["nama"] != "") & (df_clean["nama_to"] != "")]
    if df_clean.empty: return None, "Tidak ditemukan baris data valid yang memuat NIS, Nama Peserta, dan Seri TO.", catatan_double
    df_clean["kategori"] = df_clean["kategori"].fillna("Eksternal").astype(str).str.strip().apply(lambda x: x or "Eksternal")
    df_clean["tanggal"] = pd.to_datetime(df_clean["tanggal"], errors="coerce").fillna(pd.Timestamp(date.today())).dt.strftime("%Y-%m-%d")
    for col in [*SUB_UTBK_COLS, "total_utbk"]: df_clean[col] = pd.to_numeric(df_clean[col].astype(str).str.replace(",", ".", regex=False), errors="coerce").fillna(0.0).astype("float64")
    mask_auto = df_clean["total_utbk"] <= 0
    df_clean.loc[mask_auto, "total_utbk"] = (df_clean.loc[mask_auto, SUB_UTBK_COLS].sum(axis=1) / 8.0).round(2).astype("float64")
    df_clean["_k_nama"], df_clean["_k_to"] = df_clean["nama"].apply(normalisasi_kunci), df_clean["nama_to"].apply(normalisasi_kunci)
    dup_mask = df_clean.duplicated(subset=["_k_nama", "_k_to"], keep="last")
    if dup_mask.any():
        for _, r_dup in df_clean[dup_mask].iterrows(): catatan_double.append(f"Baris ganda pada berkas untuk **{r_dup['nama']}** ({r_dup['nama_to']}) telah digabungkan.")
        df_clean = df_clean[~dup_mask].copy()
    return df_clean.drop(columns=["_k_nama", "_k_to"]).reset_index(drop=True), None, catatan_double


def parse_bytes_spreadsheet(raw_bytes: bytes, filename: str = "workbook.xlsx", existing_df: pd.DataFrame | None = None, pertahankan_id: bool = False, sheet_pilihan: str | None = None) -> tuple[pd.DataFrame | None, str | None, str, list[str]]:
    if filename.lower().endswith(".csv"):
        try: df_siap, err, catatan_dbl = proses_dataframe_import(pd.read_csv(io.BytesIO(raw_bytes)), pertahankan_id=pertahankan_id); return df_siap, err, "Tabel Datar (CSV)", catatan_dbl
        except Exception as e: return None, f"Gagal memproses berkas CSV: {e}", "CSV", []
    try:
        wb = openpyxl.load_workbook(io.BytesIO(raw_bytes), data_only=True)
        df_per_siswa, catatan_dbl = parse_workbook_per_siswa(wb, existing_df=existing_df)
        if df_per_siswa is not None and not df_per_siswa.empty: return df_per_siswa, None, f"Multi-Sheet Per Peserta ({len(wb.sheetnames)} Lembar)", catatan_dbl
    except Exception: pass
    try:
        xl = pd.ExcelFile(io.BytesIO(raw_bytes))
        target_sheet = sheet_pilihan if (sheet_pilihan and sheet_pilihan in xl.sheet_names) else xl.sheet_names[0]
        df_siap, err, catatan_dbl = proses_dataframe_import(pd.read_excel(xl, sheet_name=target_sheet), pertahankan_id=pertahankan_id)
        return df_siap, err, f"Tabel Datar (Lembar: {target_sheet})", catatan_dbl
    except Exception as e: return None, f"Gagal memproses berkas Excel: {e}", "Excel", []


def deteksi_data_double_db(df_db: pd.DataFrame) -> tuple[pd.DataFrame, list[int]]:
    if df_db is None or df_db.empty or len(df_db) < 2: return pd.DataFrame(), []
    work = df_db.assign(_k_nama=df_db["nama"].apply(normalisasi_kunci), _k_nis=df_db["nis"].apply(normalisasi_kunci), _k_to=df_db["nama_to"].apply(normalisasi_kunci))
    grup_map, nis_to_map = {}, {}
    for idx, r in work.iterrows(): grup_map.setdefault((r["_k_nama"], r["_k_to"]), []).append(idx); nis_to_map.setdefault((r["_k_nis"], r["_k_to"]), []).append(idx)
    double_groups, visited = [], set()
    for idxs in grup_map.values():
        if len(idxs) > 1: double_groups.append(("Nama Peserta dan Seri TO Identik", idxs)); visited.update(idxs)
    for idxs in nis_to_map.values():
        if len(idxs) > 1 and any(i not in visited for i in idxs): double_groups.append(("NIS dan Seri TO Identik", idxs)); visited.update(idxs)
    if not double_groups: return pd.DataFrame(), []
    report_rows, ids_to_delete = [], []
    for grup_no, (alasan, idxs) in enumerate(double_groups, start=1):
        sub_df = work.loc[idxs].assign(_non_zero=(work.loc[idxs, SUB_UTBK_COLS] > 0).sum(axis=1)).sort_values(by=["_non_zero", "id"], ascending=[False, False])
        for pos, (_, r) in enumerate(sub_df.iterrows()):
            if pos > 0: ids_to_delete.append(int(r["id"]))
            report_rows.append({"Grup": f"Grup #{grup_no}", "Kriteria Deteksi": alasan, "Rekomendasi": "Pertahankan (Utama)" if pos == 0 else "Hapus (Duplikat)", "ID DB": int(r["id"]), "NIS": str(r["nis"]), "Nama Peserta": str(r["nama"]), "Kelompok": str(r["kategori"]), "Seri TO": str(r["nama_to"]), "Tanggal": str(r["tanggal"]), "Komposit": round(float(r["total_utbk"]), 2)})
    return pd.DataFrame(report_rows), ids_to_delete


def simpan_batch_nilai_to(df_siap: pd.DataFrame, mode_simpan: str) -> tuple[int, int, int]:
    jml_insert = jml_update = jml_skip = 0
    with get_connection() as conn:
        cursor = conn.cursor(); cursor.execute("SELECT * FROM nilai_to"); col_names = [desc[0] for desc in cursor.description]
        existing_records = [dict(zip(col_names, row)) for row in cursor.fetchall()]
        for _, r in df_siap.iterrows():
            nm_low, nis_low, to_low = normalisasi_kunci(r["nama"]), normalisasi_kunci(r["nis"]), normalisasi_kunci(r["nama_to"])
            matched_rows = [rec for rec in existing_records if normalisasi_kunci(rec["nama_to"]) == to_low and (normalisasi_kunci(rec["nama"]) == nm_low or normalisasi_kunci(rec["nis"]) == nis_low)]
            if matched_rows:
                if "Skip" in mode_simpan or "Lewati" in mode_simpan: jml_skip += 1; continue
                if "Upsert" in mode_simpan or "Perbarui" in mode_simpan:
                    matched_rows.sort(key=lambda x: x["id"], reverse=True); primary_rec = matched_rows[0]
                    if len(matched_rows) > 1:
                        extra_ids = [x["id"] for x in matched_rows[1:]]
                        cursor.execute(f"DELETE FROM nilai_to WHERE id IN ({','.join(['?']*len(extra_ids))})", extra_ids)
                        existing_records = [rec for rec in existing_records if rec["id"] not in extra_ids]
                    is_changed = any([primary_rec["nis"] != r["nis"], primary_rec["nama"] != r["nama"], primary_rec["kategori"] != r["kategori"], primary_rec["nama_to"] != r["nama_to"], primary_rec["tanggal"] != r["tanggal"], *[round(float(primary_rec.get(c, 0.0)), 2) != round(float(r[c]), 2) for c in [*SUB_UTBK_COLS, "total_utbk"]]])
                    if is_changed:
                        cursor.execute("UPDATE nilai_to SET nis=?, nama=?, kategori=?, nama_to=?, tanggal=?, utbk_pu=?, utbk_pk=?, utbk_ppu=?, utbk_pbm=?, utbk_lit_indo_1=?, utbk_lit_indo_2=?, utbk_lit_ing=?, utbk_pm=?, total_utbk=? WHERE id=?", (r["nis"], r["nama"], r["kategori"], r["nama_to"], r["tanggal"], *[float(r[c]) for c in SUB_UTBK_COLS], float(r["total_utbk"]), primary_rec["id"]))
                        jml_update += 1
                    else: jml_skip += 1
                    continue
            cursor.execute("INSERT INTO nilai_to (nis, nama, kategori, nama_to, tanggal, utbk_pu, utbk_pk, utbk_ppu, utbk_pbm, utbk_lit_indo_1, utbk_lit_indo_2, utbk_lit_ing, utbk_pm, total_utbk) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (r["nis"], r["nama"], r["kategori"], r["nama_to"], r["tanggal"], *[float(r[c]) for c in SUB_UTBK_COLS], float(r["total_utbk"])))
            new_row = r.to_dict(); new_row["id"] = cursor.lastrowid; existing_records.append(new_row); jml_insert += 1
        conn.commit()
    invalidate_data_cache()
    return jml_insert, jml_update, jml_skip


# ==============================================================================
# 6. SINKRONISASI GOOGLE SHEETS / DRIVE OTOMATIS
# ==============================================================================
def konversi_url_google_xlsx(url: str) -> tuple[str | None, str | None]:
    u = url.strip()
    m_gsheet = re.search(r"docs\.google\.com/spreadsheets/d/([a-zA-Z0-9-_]+)", u)
    if m_gsheet: return f"https://docs.google.com/spreadsheets/d/{m_gsheet.group(1)}/export?format=xlsx", "gsheet"
    m_gdrive = re.search(r"drive\.google\.com/(?:file/d/|open\?id=|uc\?id=)([a-zA-Z0-9-_]+)", u)
    if m_gdrive: return f"https://drive.google.com/uc?export=download&id={m_gdrive.group(1)}", "gdrive"
    return None, None


def unduh_bytes_dari_link(url: str) -> tuple[bytes | None, str | None]:
    export_url, jenis = konversi_url_google_xlsx(url)
    if not export_url: return None, "Format tautan tidak dikenali. Gunakan tautan Google Sheets atau Google Drive."
    try:
        with urllib.request.urlopen(urllib.request.Request(export_url, headers={"User-Agent": "Mozilla/5.0"}), timeout=25) as resp: raw_bytes = resp.read()
        if raw_bytes[:15].lstrip().lower().startswith((b"<!doctype html", b"<html")): return None, "Tautan tidak dapat diakses publik. Pastikan izin berbagi diatur ke Viewer untuk siapa saja yang memiliki tautan."
        return raw_bytes, None
    except Exception as e: return None, f"Gagal mengunduh berkas dari Google ({jenis}): {e}"


def jalankan_sinkronisasi_link(force: bool = False) -> dict:
    sync_url, sync_enabled = get_setting("gsheet_sync_url", "").strip(), get_setting("gsheet_sync_enabled", "0") == "1"
    if not sync_url or (not sync_enabled and not force): return {"ran": False, "ok": False, "msg": "Sinkronisasi tidak aktif."}
    cooldown_sec, now_ts = int(get_setting("gsheet_sync_cooldown", "20") or "20"), time.time()
    if not force and (now_ts - st.session_state.get("last_sync_check_ts", 0.0)) < cooldown_sec: return {"ran": False, "ok": True, "msg": "Menunggu interval pemeriksaan berikutnya."}
    st.session_state["last_sync_check_ts"] = now_ts
    raw_bytes, err_dl = unduh_bytes_dari_link(sync_url)
    if err_dl: set_setting("gsheet_last_status", f"Gagal: {err_dl}"); return {"ran": True, "ok": False, "msg": err_dl}
    df_db_now = load_all_nilai()
    df_siap, err_parse, fmt_detected, _ = parse_bytes_spreadsheet(raw_bytes, "google_sync.xlsx", existing_df=df_db_now)
    if err_parse or df_siap is None: msg_e = err_parse or "Gagal memproses data dari tautan."; set_setting("gsheet_last_status", f"Gagal: {msg_e}"); return {"ran": True, "ok": False, "msg": msg_e}
    payload_hash, waktu_str = hashlib.sha256(df_siap.to_csv(index=False).encode("utf-8")).hexdigest(), datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    if not force and payload_hash == get_setting("gsheet_last_hash", "") and not df_db_now.empty:
        set_setting("gsheet_last_sync_time", waktu_str); set_setting("gsheet_last_status", f"Tersinkronisasi ({fmt_detected}) - Data telah mutakhir")
        return {"ran": True, "ok": True, "inserted": 0, "updated": 0, "msg": "Data telah mutakhir."}
    jml_baru, jml_ubah, _ = simpan_batch_nilai_to(df_siap, "Perbarui jika NIS / Nama + Seri TO sudah ada (Upsert)")
    set_setting("gsheet_last_hash", payload_hash); set_setting("gsheet_last_sync_time", waktu_str); set_setting("gsheet_last_status", f"Berhasil ({fmt_detected}): +{jml_baru} data baru, {jml_ubah} diperbarui")
    return {"ran": True, "ok": True, "inserted": jml_baru, "updated": jml_ubah, "msg": f"Sinkronisasi selesai: +{jml_baru} entri baru, {jml_ubah} diperbarui."}


# ==============================================================================
# 7. HELPER VISUALISASI PLOTLY (MENDUKUNG FILTER SUB-TES & SKALA 1-100) & TABEL
# ==============================================================================
def terapkan_gaya_plotly(fig: go.Figure, height: int = 340, is_pie: bool = False) -> go.Figure:
    fig.update_layout(template="plotly_white", paper_bgcolor="#FFFFFF", plot_bgcolor="#FAFAFC" if not is_pie else "#FFFFFF", font=dict(family="Plus Jakarta Sans, Inter, sans-serif", color="#1F2937", size=12), title_font=dict(size=15, color="#111827"), height=height, legend=dict(traceorder="normal", bgcolor="rgba(255,255,255,0.95)", bordercolor="#E5E7EB", borderwidth=1, font=dict(size=11, color="#374151")), hoverlabel=dict(bgcolor="#111827", bordercolor="#111827", font=dict(family="Plus Jakarta Sans, sans-serif", size=12, color="#FFFFFF")))
    if is_pie: fig.update_traces(marker=dict(line=dict(color="#FFFFFF", width=2.2)))
    else:
        fig.update_layout(margin=dict(t=42, b=28, l=22, r=24))
        fig.update_xaxes(showgrid=True, gridcolor="rgba(209,213,219,0.4)", linecolor="#D1D5DB", linewidth=1, tickfont=dict(color="#374151"))
        fig.update_yaxes(showgrid=True, gridcolor="rgba(209,213,219,0.45)", zerolinecolor="#D1D5DB", linecolor="#D1D5DB", linewidth=1, tickfont=dict(color="#374151"))
    return fig


def terapkan_zona_skor_grafik(fig: go.Figure, y_values: list[float], mode_skala: str = "dinamis", is_skala_100: bool = False) -> go.Figure:
    meta, vals = get_skala_meta(is_skala_100), [float(v) for v in y_values if pd.notna(v)]
    max_ax, step, pad, min_sp = meta["max_axis"], meta["band_step"], meta["step_pad"], meta["min_span"]
    if "penuh" in str(mode_skala).lower(): y_min, y_max = 0, max_ax
    elif not vals: y_min, y_max = 0, max_ax * 0.85
    else:
        y_min = max(0, int((min(vals) - pad) // step) * step)
        y_max = min(max_ax, int(((max(vals) + pad + (step - 1)) // step)) * step)
        if y_max - y_min < min_sp:
            p = (min_sp - (y_max - y_min)) / 2; y_min = max(0, int((y_min - p) // step) * step); y_max = min(max_ax, y_min + min_sp)
    for label_zona, z_low, z_high, warna_hex in meta["zona"]:
        b0, b1 = max(y_min, z_low), min(y_max, z_high)
        if b1 > b0:
            fig.add_hrect(y0=b0, y1=b1, fillcolor=warna_hex, opacity=0.10, line_width=0, layer="below")
            if (b1 - b0) >= meta["min_label_h"]:
                fig.add_annotation(x=0.996, y=(b0 + b1) / 2.0, xref="paper", yref="y", text=f"<b>{label_zona}</b>", showarrow=False, xanchor="right", yanchor="middle", font=dict(size=10, color=warna_hex), bgcolor="rgba(255,255,255,0.85)", bordercolor=warna_hex, borderwidth=0.6, borderpad=2)
    fig.update_yaxes(range=[y_min, y_max], dtick=meta["dtick"])
    return fig


def render_zone_legend_bar(is_skala_100: bool = False) -> None:
    meta = get_skala_meta(is_skala_100)
    chips = [f"<span class='zone-chip'><span class='zone-dot' style='background:{meta['warna'][k]};'></span>{html.escape(k)}</span>" for k in reversed(meta["urutan"])]
    st.markdown(f"<div class='zone-legend-bar'><span style='font-size:0.77rem;font-weight:700;color:#111827;margin-right:6px;'>Zona Skor ({'Skala 1-100' if is_skala_100 else 'Skala UTBK 0-1000'} • Merah: Dasar | Biru: Kompetitif | Hijau: Unggul):</span>{''.join(chips)}</div>", unsafe_allow_html=True)


def susun_data_pie_dengan_siswa(df_sumber: pd.DataFrame, col_db: str, is_skala_100: bool = False) -> pd.DataFrame:
    meta = get_skala_meta(is_skala_100)
    temp = df_sumber[["nama", "nama_to", col_db]].assign(**{"Kategori Skor": df_sumber[col_db].apply(lambda v: kategorikan_skor(v, is_skala_100))})
    rows = []
    for kat in meta["urutan"]:
        sub = temp[temp["Kategori Skor"] == kat].sort_values(by=col_db, ascending=False)
        jml = len(sub)
        if jml > 0:
            daftar_item = [f"- {r['nama']} ({r['nama_to']}: {round(float(r[col_db]), 2):g})" for _, r in sub.head(10).iterrows()]
            if jml > 10: daftar_item.append(f"- ...dan {jml - 10} peserta lainnya")
            daftar_str = "<br>" + "<br>".join(daftar_item)
        else: daftar_str = "-"
        rows.append({"Kategori Skor": str(kat), "Jumlah": int(jml), "Daftar Peserta": str(daftar_str)})
    return pd.DataFrame(rows)


def buat_tabel_sorotan(df_sumber: pd.DataFrame, col_db: str, top_n: int | None = 5) -> pd.DataFrame:
    sorted_df = df_sumber[["nama", "nama_to", col_db]].sort_values(by=col_db, ascending=False)
    if top_n is not None: sorted_df = sorted_df.head(top_n)
    sorotan_df = sorted_df.reset_index(drop=True)
    sorotan_df.insert(0, "No.", [str(i) for i in range(1, len(sorotan_df) + 1)])
    sorotan_df.columns = ["No.", "Nama Peserta", "Seri TO", "Skor"]
    sorotan_df["Skor"] = sorotan_df["Skor"].apply(lambda x: f"{round(float(x), 2):g}")
    return sorotan_df


def buat_grafik_tren_to(filtered_df: pd.DataFrame, col_aktif: str = "total_utbk", label_aktif: str = "Skor Komposit", target_skor: float = 750.0, mode_skala: str = "dinamis", is_individu: bool = False, is_skala_100: bool = False) -> go.Figure:
    agg_tren = urutkan_df_by_to(filtered_df.groupby("nama_to", as_index=False).agg(rata2=(col_aktif, "mean"), maks=(col_aktif, "max"), minim=(col_aktif, "min")), urutkan_seri_to(filtered_df))
    fig = go.Figure()
    if not is_individu and filtered_df["nama"].nunique() > 1:
        fig.add_trace(go.Scatter(x=agg_tren["nama_to"].astype(str), y=agg_tren["maks"], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=agg_tren["nama_to"].astype(str), y=agg_tren["minim"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(20,115,230,0.12)", name="Rentang Skor Minimum - Maksimum"))
    fig.add_trace(go.Scatter(x=agg_tren["nama_to"].astype(str), y=agg_tren["rata2"].round(2), mode="lines+markers+text", text=[f"<b>{v:.1f}</b>" for v in agg_tren["rata2"]], textposition="top center", line=dict(color="#111827", width=3.2), marker=dict(size=10, color="#1473E6", line=dict(color="#FFFFFF", width=2.2)), name=f"Rerata {label_aktif}"))
    fig.add_hline(y=target_skor, line_dash="dash", line_color="#059669", line_width=2, annotation_text=f"Target ({target_skor:g})", annotation_position="top left", annotation_font=dict(color="#059669", size=11))
    fig.update_layout(yaxis_title=f"Skor ({'1-100' if is_skala_100 else 'UTBK'})")
    terapkan_zona_skor_grafik(fig, agg_tren["rata2"].tolist() + agg_tren["maks"].tolist() + agg_tren["minim"].tolist() + [target_skor], mode_skala=mode_skala, is_skala_100=is_skala_100)
    return terapkan_gaya_plotly(fig, height=360)


def buat_grafik_tren_8_subtes(filtered_df: pd.DataFrame, col_fokus: str = "total_utbk", mode_skala: str = "dinamis", is_skala_100: bool = False) -> go.Figure:
    urutan_to, fig, all_y = urutkan_seri_to(filtered_df), go.Figure(), []
    for idx_s, (col_db, label_sub) in enumerate(UTBK_LABELS.items()):
        agg_s = urutkan_df_by_to(filtered_df.groupby("nama_to", as_index=False)[col_db].mean(), urutan_to)
        ys = agg_s[col_db].round(2).tolist(); all_y.extend(ys)
        is_focused = (col_fokus == "total_utbk") or (col_db == col_fokus)
        fig.add_trace(go.Scatter(x=agg_s["nama_to"].astype(str), y=ys, mode="lines+markers", opacity=1.0 if is_focused else 0.30, line=dict(width=3.8 if (col_db == col_fokus) else (2.4 if is_focused else 1.4), color=PALET_GARIS_HARMONIS[idx_s % len(PALET_GARIS_HARMONIS)]), marker=dict(size=8 if (col_db == col_fokus) else 5), name=UTBK_SHORT_LABELS.get(col_db, label_sub), hovertemplate=f"<b>{label_sub}</b><br>%{{x}}: %{{y:.2f}}<extra></extra>"))
    fig.update_layout(yaxis_title=f"Skor Sub-tes ({'1-100' if is_skala_100 else 'UTBK'})"); terapkan_zona_skor_grafik(fig, all_y, mode_skala=mode_skala, is_skala_100=is_skala_100)
    return terapkan_gaya_plotly(fig, height=390)


def buat_grafik_radar_subtes(filtered_df: pd.DataFrame, target_skor: float = 750.0, is_skala_100: bool = False) -> go.Figure:
    urutan_to = urutkan_seri_to(filtered_df); to_akhir = urutan_to[-1] if urutan_to else ""
    df_last = filtered_df[filtered_df["nama_to"] == to_akhir] if to_akhir else filtered_df
    cats, vals_all, vals_last, vals_target = [UTBK_SHORT_LABELS[c] for c in SUB_UTBK_COLS], [round(float(filtered_df[c].mean()), 2) for c in SUB_UTBK_COLS], [round(float(df_last[c].mean()), 2) for c in SUB_UTBK_COLS], [float(target_skor)] * len(SUB_UTBK_COLS)
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(r=vals_target + [vals_target[0]], theta=cats + [cats[0]], mode="lines", line=dict(color="#059669", dash="dash", width=1.8), name=f"Garis Target ({target_skor:g})"))
    fig.add_trace(go.Scatterpolar(r=vals_all + [vals_all[0]], theta=cats + [cats[0]], fill="toself", fillcolor="rgba(148,163,184,0.18)", line=dict(color="#64748B", width=2), name="Rerata Keseluruhan TO"))
    fig.add_trace(go.Scatterpolar(r=vals_last + [vals_last[0]], theta=cats + [cats[0]], fill="toself", fillcolor="rgba(20,115,230,0.24)", line=dict(color="#1473E6", width=2.6), name=f"TO Terakhir ({to_akhir})"))
    fig.update_layout(polar=dict(bgcolor="#FAFAFC", radialaxis=dict(visible=True, range=[0, 100 if is_skala_100 else 1000], tickfont=dict(size=9))), margin=dict(t=32, b=28, l=36, r=36))
    return terapkan_gaya_plotly(fig, height=340, is_pie=True)


def buat_grafik_bar_subtes(filtered_df: pd.DataFrame, col_fokus: str = "total_utbk", target_skor: float = 750.0, is_skala_100: bool = False) -> go.Figure:
    urutan_to = urutkan_seri_to(filtered_df); to_akhir = urutan_to[-1] if urutan_to else ""
    df_last = filtered_df[filtered_df["nama_to"] == to_akhir] if to_akhir else filtered_df
    cats, vals_all, vals_last = [UTBK_SHORT_LABELS[c] for c in SUB_UTBK_COLS], [round(float(filtered_df[c].mean()), 2) for c in SUB_UTBK_COLS], [round(float(df_last[c].mean()), 2) for c in SUB_UTBK_COLS]
    bar_colors = ["#059669" if c == col_fokus else ("#1473E6" if col_fokus == "total_utbk" else "#93C5FD") for c in SUB_UTBK_COLS]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=cats, y=vals_all, name="Rerata Keseluruhan TO", marker_color="#CBD5E1", text=[f"{v:.1f}" if is_skala_100 else f"{v:.0f}" for v in vals_all], textposition="outside"))
    fig.add_trace(go.Bar(x=cats, y=vals_last, name=f"TO Terakhir ({to_akhir})", marker_color=bar_colors, text=[f"{v:.1f}" if is_skala_100 else f"{v:.0f}" for v in vals_last], textposition="outside"))
    fig.add_hline(y=target_skor, line_dash="dash", line_color="#059669", line_width=2, annotation_text=f"Target ({target_skor:g})", annotation_position="top right")
    fig.update_layout(barmode="group", yaxis_title=f"Skor ({'1-100' if is_skala_100 else 'UTBK'})", yaxis=dict(range=[0, 100 if is_skala_100 else 1000]))
    return terapkan_gaya_plotly(fig, height=340)


def buat_grafik_distribusi_kategori(filtered_df: pd.DataFrame, col_aktif: str = "total_utbk", is_skala_100: bool = False) -> go.Figure:
    meta = get_skala_meta(is_skala_100)
    df_pie = susun_data_pie_dengan_siswa(filtered_df, col_aktif, is_skala_100)
    fig = px.pie(df_pie[df_pie["Jumlah"] > 0].reset_index(drop=True), names="Kategori Skor", values="Jumlah", hole=0.52, color="Kategori Skor", color_discrete_map=meta["warna"], category_orders={"Kategori Skor": meta["urutan"]}, custom_data=["Daftar Peserta"])
    fig.update_traces(sort=False, direction="clockwise", textposition="inside", textinfo="percent+value", hovertemplate="<b>Rentang %{label}</b><br>Jumlah: %{value} (%{percent})<br><b>Daftar:</b>%{customdata[0]}<extra></extra>")
    fig.update_layout(margin=dict(t=20, b=20, l=12, r=12))
    return terapkan_gaya_plotly(fig, height=320, is_pie=True)


def buat_grafik_pie_subtes(filtered_df: pd.DataFrame) -> go.Figure:
    df_sub_pie = pd.DataFrame([{"Sub-tes": UTBK_SHORT_LABELS[col], "Nama Lengkap": UTBK_LABELS[col], "Rerata": round(float(filtered_df[col].mean()), 2)} for col in SUB_UTBK_COLS])
    fig = px.pie(df_sub_pie, names="Sub-tes", values="Rerata", hole=0.48, color_discrete_sequence=PALET_GARIS_HARMONIS, custom_data=["Nama Lengkap"])
    fig.update_traces(textposition="inside", textinfo="label+percent", hovertemplate="<b>%{customdata[0]}</b><br>Rerata: %{value:.2f} (%{percent})<extra></extra>")
    fig.update_layout(margin=dict(t=20, b=20, l=12, r=12))
    return terapkan_gaya_plotly(fig, height=320, is_pie=True)


def render_tabel_tanpa_garis(df_tabel: pd.DataFrame, height: int | None = None, max_height_px: int | None = None, right_cols: list[str] | None = None, accent_cols: list[str] | None = None, muted_cols: list[str] | None = None) -> None:
    eff_h = max_height_px if max_height_px is not None else height
    right_set, accent_set, muted_set = set(right_cols or []), set(accent_cols or []), set(muted_cols or [])
    for col in df_tabel.columns:
        if pd.api.types.is_numeric_dtype(df_tabel[col]): right_set.add(col)
    headers_html = [f"<th{' class=\"align-right\"' if col in right_set else ''}>{html.escape(str(col))}</th>" for col in df_tabel.columns]
    rows_html = []
    for _, row in df_tabel.iterrows():
        cells_html = []
        for col in df_tabel.columns:
            val = row[col]
            val_str = "-" if pd.isna(val) else (f"{round(val, 2):g}" if isinstance(val, float) else str(val))
            cls = (["align-right"] if col in right_set else []) + (["cell-accent"] if col in accent_set else (["cell-muted"] if col in muted_set else ([] if col in right_set else ["cell-primary"])))
            cells_html.append(f"<td{' class=\"' + ' '.join(cls) + '\"' if cls else ''}>{html.escape(val_str)}</td>")
        rows_html.append(f"<tr>{''.join(cells_html)}</tr>")
    st.markdown(f"<div class='clean-table-scroll'{' style=\"max-height:' + str(eff_h) + 'px;\"' if eff_h else ''}><table class='clean-borderless'><thead><tr>{''.join(headers_html)}</tr></thead><tbody>{''.join(rows_html)}</tbody></table></div>", unsafe_allow_html=True)


# ==============================================================================
# 8. GENERATOR LAPORAN PDF MULTI-HALAMAN (MENDUKUNG FILTER SUB-TES & SKALA 1-100)
# ==============================================================================
def pdf_text(val: object) -> str:
    s = str(val)
    for k, v in {"≥": ">=", "≤": "<=", "—": "-", "–": "-", "•": "-", "“": '"', "”": '"', "‘": "'", "’": "'", "…": "..."}.items(): s = s.replace(k, v)
    return s.encode("latin-1", errors="replace").decode("latin-1")


def buat_chart_donut_utbk_pdf(df_sumber: pd.DataFrame, label_to: str, col_aktif: str = "total_utbk", label_aktif: str = "Komposit UTBK", is_skala_100: bool = False) -> io.BytesIO:
    meta = get_skala_meta(is_skala_100)
    vc = df_sumber[col_aktif].apply(lambda v: kategorikan_skor(v, is_skala_100)).value_counts()
    labels = [k for k in meta["urutan"] if vc.get(k, 0) > 0]
    sizes, total = [int(vc[k]) for k in labels], sum(int(vc[k]) for k in labels)
    fig, ax = plt.subplots(figsize=(7.6, 3.35), dpi=180); fig.patch.set_facecolor("#F8FAFC")
    wedges, _ = ax.pie(sizes, colors=[meta["warna"][k] for k in labels], startangle=90, counterclock=False, wedgeprops=dict(width=0.43, edgecolor="white", linewidth=2))
    ax.text(0, 0.09, "Rerata", ha="center", va="center", fontsize=8.8, color="#64748B", fontweight="bold")
    ax.text(0, -0.14, f"{float(df_sumber[col_aktif].mean()):.2f}", ha="center", va="center", fontsize=13.5, color="#0F172A", fontweight="bold")
    ax.legend(wedges, [f"{k.replace('≥', '>=')} : {v} data ({(v/total*100):.1f}%)" for k, v in zip(labels, sizes)], title=f"Rentang ({'Skala 1-100' if is_skala_100 else 'Skala 50'})", loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1", fontsize=8.2, title_fontsize=8.8)
    ax.set_title(f"Proporsi Capaian {label_aktif} ({label_to})", fontsize=10.8, fontweight="bold", color="#0F172A", pad=8); ax.axis("equal"); plt.tight_layout()
    buf = io.BytesIO(); fig.savefig(buf, format="png", bbox_inches="tight", dpi=180); plt.close(fig); buf.seek(0)
    return buf


def buat_chart_donut_subtes_tunggal_pdf(df_sumber: pd.DataFrame, col_db: str, is_skala_100: bool = False) -> io.BytesIO:
    meta = get_skala_meta(is_skala_100)
    vc = df_sumber[col_db].apply(lambda v: kategorikan_skor(v, is_skala_100)).value_counts()
    labels = [k for k in meta["urutan"] if vc.get(k, 0) > 0]
    sizes, total = [int(vc[k]) for k in labels], sum(int(vc[k]) for k in labels)
    fig, ax = plt.subplots(figsize=(4.4, 2.2), dpi=190); fig.patch.set_facecolor("#F8FAFC")
    wedges, _ = ax.pie(sizes, colors=[meta["warna"][k] for k in labels], startangle=90, counterclock=False, wedgeprops=dict(width=0.45, edgecolor="white", linewidth=1.5))
    ax.text(0, 0.11, "Rerata", ha="center", va="center", fontsize=7.5, color="#64748B", fontweight="bold")
    ax.text(0, -0.15, f"{float(df_sumber[col_db].mean()):.1f}", ha="center", va="center", fontsize=11, color="#0F172A", fontweight="bold")
    ax.legend(wedges, [f"{k.replace('≥', '>=')}: {v} ({(v/total*100):.0f}%)" for k, v in zip(labels, sizes)], loc="center left", bbox_to_anchor=(0.96, 0.5), frameon=True, facecolor="#FFFFFF", edgecolor="#E2E8F0", fontsize=6.8)
    ax.axis("equal"); plt.tight_layout(pad=0.25)
    buf = io.BytesIO(); fig.savefig(buf, format="png", bbox_inches="tight", dpi=190); plt.close(fig); buf.seek(0)
    return buf


def tulis_markdown_ke_pdf(pdf: FPDF, md_text: str) -> None:
    for raw_line in md_text.splitlines():
        line = raw_line.strip()
        if not line: pdf.ln(2.5); continue
        if pdf.get_y() > 270: pdf.add_page()
        if line in ("---", "***", "___"): pdf.set_draw_color(203, 213, 225); pdf.line(12, pdf.get_y() + 1, 198, pdf.get_y() + 1); pdf.ln(3.5); continue
        m_head = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m_head: pdf.ln(1.5); pdf.set_font("Helvetica", "B", 10.2); pdf.set_text_color(3, 105, 161); pdf.set_x(12); pdf.multi_cell(186, 5.5, pdf_text(m_head.group(2).replace("**", ""))); pdf.ln(0.8); continue
        if re.match(r"^[-*•]\s+", line): line = re.sub(r"^[-*•]\s+", "", line); pdf.set_left_margin(17); pdf.set_x(13); pdf.set_font("Helvetica", "B", 8.8); pdf.set_text_color(2, 132, 199); pdf.write(4.8, "- ")
        else: pdf.set_left_margin(12); pdf.set_x(12)
        pdf.set_text_color(30, 41, 59)
        for part in re.split(r"(\*\*.*?\*\*)", line):
            if not part: continue
            if part.startswith("**") and part.endswith("**") and len(part) > 4: pdf.set_font("Helvetica", "B", 8.8); pdf.write(4.8, pdf_text(part[2:-2]))
            else: pdf.set_font("Helvetica", "", 8.8); pdf.write(4.8, pdf_text(part))
        pdf.ln(5.2); pdf.set_left_margin(12)


class LaporanUTBKPDF(FPDF):
    def header(self) -> None:
        if self.page_no() > 1:
            self.set_font("Helvetica", "B", 8.5); self.set_text_color(100, 116, 139)
            self.cell(0, 5.5, pdf_text("Laporan Evaluasi & Analisis Capaian UTBK (8 Sub-tes: LBI 1 & LBI 2 Terpisah)"), align="L")
            self.ln(4); self.set_draw_color(203, 223, 245); self.line(12, self.get_y(), 198, self.get_y()); self.ln(3.5)

    def footer(self) -> None:
        self.set_y(-12); self.set_draw_color(203, 223, 245); self.line(12, self.get_y(), 198, self.get_y())
        self.set_font("Helvetica", "", 8); self.set_text_color(100, 116, 139)
        self.cell(95, 6.5, pdf_text(f"Laporan Evaluasi Akademik UTBK | Dicetak {date.today().strftime('%d-%m-%Y')}"), align="L")
        self.cell(91, 6.5, pdf_text(f"Halaman {self.page_no()} dari {{nb}}"), align="R")


def gambar_kartu_subtes_pdf(pdf: FPDF, x_card: float, y_card: float, w_card: float, h_card: float, nomor: int, label_sub: str, col_db: str, df_capai: pd.DataFrame, is_skala_100: bool = False) -> None:
    pdf.set_fill_color(255, 255, 255); pdf.set_draw_color(203, 223, 245); pdf.rect(x_card, y_card, w_card, h_card, style="DF")
    pdf.set_fill_color(224, 242, 254); pdf.rect(x_card, y_card, w_card, 8.5, style="F")
    mean_sub, max_sub, dom_kat = float(df_capai[col_db].mean()), float(df_capai[col_db].max()), df_capai[col_db].apply(lambda v: kategorikan_skor(v, is_skala_100)).value_counts().idxmax()
    pdf.set_xy(x_card + 2.5, y_card + 1.5); pdf.set_font("Helvetica", "B", 8.6); pdf.set_text_color(15, 23, 42); pdf.cell(w_card - 26, 5.5, pdf_text(f"{nomor}. {label_sub[:30]}"))
    pdf.set_font("Helvetica", "B", 8); pdf.set_text_color(2, 132, 199); pdf.cell(21, 5.5, pdf_text(f"Rerata: {mean_sub:.1f}"), align="R")
    pdf.image(buat_chart_donut_subtes_tunggal_pdf(df_capai, col_db, is_skala_100), x=x_card + 2, y=y_card + 10, w=w_card - 4)
    y_ket = y_card + 55.5
    pdf.set_xy(x_card + 2.5, y_ket); pdf.set_font("Helvetica", "I", 7.3); pdf.set_text_color(71, 85, 105); pdf.cell(w_card - 5, 4.5, pdf_text(f"Dominan: {dom_kat}  |  Tertinggi: {max_sub:g}  |  5 Tertinggi:"))
    y_tbl, x_tbl, cw = y_ket + 5.2, x_card + 2.0, [8.0, 44.0, 21.0, 13.0]
    pdf.set_xy(x_tbl, y_tbl); pdf.set_fill_color(228, 240, 253); pdf.set_text_color(3, 105, 161); pdf.set_font("Helvetica", "B", 7.2)
    for h_txt, w_col in zip(["No.", "Nama Peserta", "Seri TO", "Skor"], cw): pdf.cell(w_col, 5.5, pdf_text(h_txt), fill=True, align="R" if h_txt == "Skor" else "L")
    for idx_r, r in df_capai[["nama", "nama_to", col_db]].sort_values(by=col_db, ascending=False).head(5).reset_index(drop=True).iterrows():
        pdf.set_xy(x_tbl, y_tbl + 5.5 + idx_r * 5.6); fill_r = idx_r % 2 == 1
        pdf.set_fill_color(244, 248, 254); pdf.set_font("Helvetica", "", 7.2); pdf.set_text_color(30, 41, 59)
        pdf.cell(cw[0], 5.6, str(idx_r + 1), fill=fill_r); pdf.cell(cw[1], 5.6, pdf_text(str(r["nama"])[:24]), fill=fill_r); pdf.cell(cw[2], 5.6, pdf_text(str(r["nama_to"])[:12]), fill=fill_r)
        pdf.set_font("Helvetica", "B", 7.2); pdf.set_text_color(2, 132, 199); pdf.cell(cw[3], 5.6, f"{round(float(r[col_db]), 2):g}", fill=fill_r, align="R")


def generate_laporan_utbk_pdf(filtered_df: pd.DataFrame, sel_siswa: str = "Semua Peserta", sel_kategori: str = "Semua Kelompok", target_skor: float = 750.0, ringkasan_ai: str = "", sel_to_fokus: str = "Semua Seri TO", col_aktif: str = "total_utbk", label_aktif: str = "Komposit 8 Sub-tes", is_skala_100: bool = False) -> bytes:
    df_capai = filtered_df[filtered_df["nama_to"] == sel_to_fokus] if sel_to_fokus not in ("Semua TO", "Semua TO Terpilih", "Semua Seri TO") else filtered_df.copy()
    if df_capai.empty: df_capai = filtered_df.copy()
    mean_utbk, max_utbk, min_utbk, median_utbk = float(df_capai[col_aktif].mean()), float(df_capai[col_aktif].max()), float(df_capai[col_aktif].min()), float(df_capai[col_aktif].median())
    best_row = df_capai.loc[df_capai[col_aktif].idxmax()]
    sub_means = {label: float(df_capai[col].mean()) for col, label in UTBK_LABELS.items()}
    sub_terkuat, sub_terlemah = max(sub_means.items(), key=lambda x: x[1]), min(sub_means.items(), key=lambda x: x[1])
    vc_ut = df_capai[col_aktif].apply(lambda v: kategorikan_skor(v, is_skala_100)).value_counts()
    kat_dominan, jml_dominan, pct_dominan = vc_ut.idxmax(), int(vc_ut.max()), (int(vc_ut.max()) / len(df_capai) * 100.0) if len(df_capai) > 0 else 0.0
    skala_tag = "Skala 1-100" if is_skala_100 else "Skala UTBK 0-1000"

    pdf = LaporanUTBKPDF(orientation="P", unit="mm", format="A4"); pdf.alias_nb_pages(); pdf.set_auto_page_break(auto=True, margin=15); pdf.set_margins(12, 12, 12); pdf.add_page()
    pdf.set_fill_color(224, 242, 254); pdf.set_draw_color(186, 230, 253); pdf.rect(12, 12, 186, 23, style="DF")
    pdf.set_xy(16, 14.5); pdf.set_font("Helvetica", "B", 13.8); pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 7, pdf_text(f"LAPORAN EVALUASI UTBK - {label_aktif.upper()} ({skala_tag})"), ln=True)
    pdf.set_x(16); pdf.set_font("Helvetica", "", 8.8); pdf.set_text_color(51, 65, 85)
    pdf.cell(0, 5.5, pdf_text(f"Kelompok: {sel_kategori} | Peserta: {sel_siswa} | Target: {target_skor:g} | Cakupan TO: {sel_to_fokus} ({len(df_capai)} entri)"), ln=True); pdf.ln(6.5)

    kpi_items = [("RERATA SKOR AKTIF", f"{mean_utbk:.2f}", f"Defisit Target: {max(0.0, target_skor - mean_utbk):.2f} poin", (2, 132, 199)), ("SKOR TERTINGGI", f"{max_utbk:.2f}", f"{str(best_row['nama'])[:18]} ({best_row['nama_to']})", (5, 150, 105)), ("NILAI TENGAH", f"{median_utbk:.2f}", "Median Sampel", (99, 102, 241)), ("SKOR TERENDAH", f"{min_utbk:.2f}", "Batas Bawah Sampel", (217, 119, 6))]
    y_kpi, box_w, gap = pdf.get_y(), 44.25, 3.0
    for idx, (lbl, val, sub, rgb) in enumerate(kpi_items):
        bx = 12 + idx * (box_w + gap)
        pdf.set_fill_color(246, 250, 255); pdf.set_draw_color(210, 228, 248); pdf.rect(bx, y_kpi, box_w, 20.5, style="DF")
        pdf.set_xy(bx + 2.5, y_kpi + 2); pdf.set_font("Helvetica", "B", 7); pdf.set_text_color(100, 116, 139); pdf.cell(box_w - 5, 3.8, pdf_text(lbl), ln=True)
        pdf.set_x(bx + 2.5); pdf.set_font("Helvetica", "B", 13); pdf.set_text_color(*rgb); pdf.cell(box_w - 5, 6.2, pdf_text(val), ln=True)
        pdf.set_x(bx + 2.5); pdf.set_font("Helvetica", "", 7); pdf.set_text_color(71, 85, 105); pdf.cell(box_w - 5, 3.8, pdf_text(sub), ln=True)

    pdf.set_y(y_kpi + 24); pdf.set_font("Helvetica", "B", 11); pdf.set_text_color(15, 23, 42); pdf.cell(0, 6.5, pdf_text(f"1. Ringkasan Capaian ({label_aktif})"), ln=True)
    gap_pdf = target_skor - mean_utbk
    status_pdf = f"memerlukan peningkatan sebesar {gap_pdf:.2f} poin untuk mencapai target {target_skor:g}." if gap_pdf > 0 else f"telah melampaui target {target_skor:g} sebesar {abs(gap_pdf):.2f} poin."
    pdf.set_fill_color(248, 250, 252); pdf.set_draw_color(203, 213, 225); pdf.set_font("Helvetica", "", 9); pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(186, 5.0, pdf_text(f"Pada fokus '{label_aktif}' ({skala_tag}, {len(df_capai)} data, cakupan '{sel_to_fokus}'), rerata skor tercatat sebesar {mean_utbk:.2f} (median {median_utbk:.2f}) dan {status_pdf} Sebaran terbanyak berada pada interval {kat_dominan} sebanyak {jml_dominan} entri ({pct_dominan:.1f}%). Sub-tes terkuat keseluruhan adalah {sub_terkuat[0]} ({sub_terkuat[1]:.2f}), sedangkan prioritas peningkatan adalah {sub_terlemah[0]} ({sub_terlemah[1]:.2f})."), border=1, fill=True); pdf.ln(3.5)

    pdf.set_font("Helvetica", "B", 11); pdf.set_text_color(15, 23, 42); pdf.cell(0, 6.5, pdf_text(f"2. Diagram Distribusi Skor ({label_aktif})"), ln=True)
    y_img1 = pdf.get_y(); pdf.image(buat_chart_donut_utbk_pdf(df_capai, sel_to_fokus, col_aktif, label_aktif, is_skala_100), x=14, y=y_img1, w=180); pdf.set_y(y_img1 + 81)
    pdf.set_font("Helvetica", "B", 10); pdf.set_text_color(15, 23, 42); pdf.cell(0, 6, pdf_text(f"Sorotan 5 Peringkat Teratas ({label_aktif})"), ln=True)
    pdf.set_fill_color(228, 240, 253); pdf.set_text_color(3, 105, 161); pdf.set_font("Helvetica", "B", 8.5); col_w_top = [12, 78, 34, 34, 28]
    for h_txt, cw in zip(["No.", "Nama Peserta", "NIS", "Seri TO", "Skor"], col_w_top): pdf.cell(cw, 6.5, pdf_text(h_txt), fill=True, align="R" if h_txt == "Skor" else "L")
    pdf.ln(); pdf.set_font("Helvetica", "", 8.5)
    for idx, r in df_capai[["nama", "nis", "nama_to", col_aktif]].sort_values(by=col_aktif, ascending=False).head(5).reset_index(drop=True).iterrows():
        fill_row = idx % 2 == 1; pdf.set_fill_color(244, 248, 254); pdf.set_text_color(30, 41, 59)
        pdf.cell(col_w_top[0], 6.0, str(idx + 1), fill=fill_row); pdf.cell(col_w_top[1], 6.0, pdf_text(r["nama"]), fill=fill_row); pdf.cell(col_w_top[2], 6.0, pdf_text(r["nis"]), fill=fill_row); pdf.cell(col_w_top[3], 6.0, pdf_text(r["nama_to"]), fill=fill_row)
        pdf.set_font("Helvetica", "B", 8.5); pdf.set_text_color(2, 132, 199); pdf.cell(col_w_top[4], 6.0, f"{float(r[col_aktif]):.2f}", fill=fill_row, align="R"); pdf.set_font("Helvetica", "", 8.5); pdf.ln()

    subtest_items = list(UTBK_LABELS.items())
    for page_half in range(2):
        pdf.add_page(); pdf.set_font("Helvetica", "B", 11.5); pdf.set_text_color(15, 23, 42)
        pdf.cell(0, 6.5, pdf_text(f"3. Rincian Diagram & Sorotan 8 Sub-tes ({skala_tag}, Bagian {page_half + 1}/2)"), ln=True); pdf.ln(1.5); y_grid_start = pdf.get_y()
        for local_idx in range(4):
            idx = page_half * 4 + local_idx
            if idx >= len(subtest_items): break
            col_db, label_sub = subtest_items[idx]
            gambar_kartu_subtes_pdf(pdf, 12.0 + (local_idx % 2) * 96.0, y_grid_start + (local_idx // 2) * 101.0, 90.0, 96.0, idx + 1, label_sub, col_db, df_capai, is_skala_100)

    pdf.add_page(); pdf.set_font("Helvetica", "B", 11.5); pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 6.5, pdf_text(f"4. Daftar Capaian Skor Lengkap ({skala_tag})"), ln=True); pdf.ln(1.5)
    col_w_lamp, headers_lamp = [8, 40, 18, 20, 10.5, 10.5, 10.5, 10.5, 11.0, 11.0, 10.5, 10.5, 15.0], ["No", "Nama Peserta", "NIS", "Seri TO", "PU", "PK", "PPU", "PBM", "LBI1", "LBI2", "LBE", "PM", "Rerata"]

    def cetak_header_lampiran() -> None:
        pdf.set_fill_color(228, 240, 253); pdf.set_text_color(3, 105, 161); pdf.set_font("Helvetica", "B", 7.0)
        for h_txt, cw in zip(headers_lamp, col_w_lamp): pdf.cell(cw, 6.2, pdf_text(h_txt), fill=True, align="R" if h_txt not in ("No", "Nama Peserta", "NIS", "Seri TO") else "L")
        pdf.ln()

    cetak_header_lampiran()
    for idx, r in df_capai.sort_values(by=col_aktif, ascending=False).reset_index(drop=True).iterrows():
        if pdf.get_y() > 272: pdf.add_page(); cetak_header_lampiran()
        fill_row = idx % 2 == 1; pdf.set_fill_color(244, 248, 254); pdf.set_font("Helvetica", "", 7.0); pdf.set_text_color(30, 41, 59)
        pdf.cell(col_w_lamp[0], 5.6, str(idx + 1), fill=fill_row); pdf.cell(col_w_lamp[1], 5.6, pdf_text(str(r["nama"])[:22]), fill=fill_row); pdf.cell(col_w_lamp[2], 5.6, pdf_text(str(r["nis"])[:9]), fill=fill_row); pdf.cell(col_w_lamp[3], 5.6, pdf_text(str(r["nama_to"])[:11]), fill=fill_row)
        for idx_c, col_sub in enumerate(SUB_UTBK_COLS, start=4): pdf.cell(col_w_lamp[idx_c], 5.6, f"{float(r[col_sub]):g}", fill=fill_row, align="R")
        pdf.set_font("Helvetica", "B", 7.0); pdf.set_text_color(2, 132, 199); pdf.cell(col_w_lamp[12], 5.6, f"{float(r['total_utbk']):.2f}", fill=fill_row, align="R"); pdf.ln()

    if ringkasan_ai and ringkasan_ai.strip():
        pdf.add_page(); pdf.set_font("Helvetica", "B", 11.5); pdf.set_text_color(15, 23, 42)
        pdf.cell(0, 6.5, pdf_text("5. Analisis Mendalam & Rekomendasi Strategi Belajar (Gemini AI)"), ln=True); pdf.ln(2.0); tulis_markdown_ke_pdf(pdf, ringkasan_ai)
    return bytes(pdf.output())


# ==============================================================================
# 9. INTEGRASI 5-MODEL GEMINI AI PARALEL (MENDUKUNG FILTER SUB-TES & SKALA 1-100)
# ==============================================================================
def ringkas_data_untuk_gemini(filtered_df: pd.DataFrame, utbk_labels: dict[str, str], sel_siswa: str, sel_kategori: str, target_skor: float, col_aktif: str = "total_utbk", label_aktif: str = "Komposit 8 Sub-tes", is_skala_100: bool = False) -> str:
    urutan_to = urutkan_seri_to(filtered_df)
    skala_str = "Penyetaraan Skala 1 - 100 (Nilai UTBK / 10)" if is_skala_100 else "Skala Asli UTBK (0 - 1000)"
    lines = [
        f"Skala Penilaian Aktif: {skala_str} | Fokus Analisis: {label_aktif}",
        f"Filter Kelompok: {sel_kategori} | Filter Peserta: {sel_siswa} | Target Skor: {target_skor:g}",
        f"Total Entri: {len(filtered_df)} | Jumlah Peserta Unik: {filtered_df['nama'].nunique()}",
        f"Rerata Skor ({label_aktif}): {filtered_df[col_aktif].mean():.2f} | Median: {filtered_df[col_aktif].median():.2f} | Tertinggi: {filtered_df[col_aktif].max():.2f} | Terendah: {filtered_df[col_aktif].min():.2f}",
        "\n--- RERATA 8 SUB-TES (KESELURUHAN FILTER) ---",
        *[f"- {lbl}: Rerata={filtered_df[col_db].mean():.2f}, Maks={filtered_df[col_db].max():.2f}, Min={filtered_df[col_db].min():.2f}" for col_db, lbl in utbk_labels.items()],
        "\n--- PERKEMBANGAN PER SERI TRY OUT ---",
    ]
    for seri in urutan_to:
        sub = filtered_df[filtered_df["nama_to"] == seri]
        lines.append(f"- {seri} (n={len(sub)}): {label_aktif}={sub[col_aktif].mean():.2f} ({', '.join(f'{UTBK_SHORT_LABELS[c]}={sub[c].mean():.1f}' for c in SUB_UTBK_COLS)})")
    if filtered_df["nama"].nunique() > 1:
        lines.append(f"\n--- RINGKASAN PER PESERTA BERDASARKAN {label_aktif.upper()} (15 TERATAS) ---")
        for _, r in filtered_df.groupby(["nis", "nama"], as_index=False)[col_aktif].agg(rata2="mean", maks="max", jml_to="count").sort_values("rata2", ascending=False).head(15).iterrows():
            lines.append(f"- {r['nama']} ({r['nis']}): Rerata={r['rata2']:.2f}, Maks={r['maks']:.2f}, TO={int(r['jml_to'])}")
    else:
        lines.append("\n--- DETAIL RIWAYAT TRY OUT PESERTA ---")
        for _, r in urutkan_df_by_to(filtered_df, urutan_to).iterrows():
            lines.append(f"- {r['nama_to']} ({r['tanggal']}): {label_aktif}={float(r[col_aktif]):.2f} | {', '.join(f'{UTBK_SHORT_LABELS[c]}={float(r[c]):g}' for c in SUB_UTBK_COLS)}")
    return "\n".join(lines)


def _init_ai_memory_table() -> None:
    with get_connection() as conn: conn.execute("CREATE TABLE IF NOT EXISTS ai_memory_cache (cache_key TEXT PRIMARY KEY, subjek TEXT NOT NULL, pertanyaan TEXT NOT NULL, responses_json TEXT NOT NULL, created_at TEXT NOT NULL)"); conn.commit()


def get_all_gemini_api_keys() -> list[str]:
    keys: list[str] = []
    for s in ("gemini_api_key", "gemini_api_key_2", "gemini_api_key_3"):
        val = get_setting(s, "").strip()
        if val and val not in keys: keys.append(val)
    try:
        for s in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3"):
            val = str(st.secrets.get(s, "")).strip()
            if val and val not in keys: keys.append(val)
    except Exception: pass
    for s in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3"):
        val = os.environ.get(s, "").strip()
        if val and val not in keys: keys.append(val)
    return keys


def _ekstrak_model_valid_dari_client(client: genai.Client) -> list[str]:
    hasil = []
    for m in client.models.list():
        clean_name = (getattr(m, "name", "") or "").replace("models/", "", 1).strip()
        if not clean_name or any(b in clean_name.lower() for b in KATA_KUNCI_MODEL_ABAIKAN): continue
        actions = getattr(m, "supported_actions", None) or getattr(m, "supported_generation_methods", None)
        if actions is not None and "generateContent" not in actions: continue
        if clean_name not in hasil: hasil.append(clean_name)
    return hasil


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_daftar_model_cached(keys_sig: str, api_keys_tuple: tuple[str, ...]) -> tuple[list[str], tuple[str, ...], str | None]:
    if not api_keys_tuple: return list(MODEL_TERBAIK_ANALISIS), tuple(), "Kunci API Gemini belum dikonfigurasi oleh Administrator."
    api_valid_set, last_err = [], None
    for key_item in api_keys_tuple:
        try:
            client = genai.Client(api_key=key_item); extracted = _ekstrak_model_valid_dari_client(client)
            if extracted:
                for nama_m in extracted:
                    if nama_m not in api_valid_set: api_valid_set.append(nama_m)
                last_err = None; break
        except Exception as e: last_err = str(e)
    if api_valid_set:
        return [m for m in MODEL_TERBAIK_ANALISIS if m in api_valid_set] + [m for m in api_valid_set if m not in MODEL_TERBAIK_ANALISIS], tuple(api_valid_set), None
    return list(MODEL_TERBAIK_ANALISIS), tuple(), last_err


def get_daftar_model_gemini_tersedia() -> tuple[list[str], str | None]:
    keys = get_all_gemini_api_keys()
    models, _, err = _fetch_daftar_model_cached(hashlib.sha256("|".join(keys).encode("utf-8")).hexdigest()[:16], tuple(keys))
    return models, err


def _dedup_model_list(models: list[str]) -> list[str]:
    out = []
    for m in models:
        mc = (m or "").strip()
        if mc and not any(b in mc.lower() for b in KATA_KUNCI_MODEL_ABAIKAN) and mc not in out: out.append(mc)
    return out


def _filter_verified_first(candidates: list[str], verified_set: set[str], daftar_aktif: list[str]) -> list[str]:
    deduped = _dedup_model_list(candidates + daftar_aktif)
    if not verified_set: return deduped
    verified_only = [m for m in deduped if m in verified_set]
    return verified_only if verified_only else deduped


def _susun_konfigurasi_5_worker(model_prioritas: str, daftar_aktif: list[str], verified_set: set[str]) -> list[dict]:
    prio_clean = (model_prioritas or "").strip()
    if any(b in prio_clean.lower() for b in KATA_KUNCI_MODEL_ABAIKAN): prio_clean = ""
    return [
        {"worker_idx": 0, "slot_type": "fast", "slot_label": "Ringkasan Eksekutif (Cepat)", "models": _filter_verified_first(MODEL_TERCEPAT_POOL, verified_set, daftar_aktif), "style_instruction": "Gaya: RINGKASAN EKSEKUTIF PROFESIONAL & RINGKAS. Bahasa Indonesia baku akademik tanpa emoji. Poin inti capaian, status target, dan 3 rekomendasi prioritas maksimal 200 kata."},
        {"worker_idx": 1, "slot_type": "deep", "slot_label": "Analisis Akademik Komprehensif", "models": _filter_verified_first(([prio_clean] if prio_clean else []) + MODEL_TERBAIK_ANALISIS, verified_set, daftar_aktif), "style_instruction": "Gaya: ANALISIS AKADEMIK MENDALAM & TERSTRUKTUR. Bahasa Indonesia baku profesional tanpa emoji. Evaluasi lintas seri TO dan 8 sub-tes (PU, PK, PPU, PBM, LBI 1, LBI 2, LBE, PM), identifikasi sub-tes penghambat utama, serta rencana pembelajaran terukur."},
        {"worker_idx": 2, "slot_type": "compare", "slot_label": "Perspektif 1: Proyeksi & Strategi Target", "models": _filter_verified_first(["gemini-3.8-flash", "gemini-4-hydrogen", "gemini-3.6-flash", "gemini-3-flash", "gemini-2.5-flash"] + MODEL_TERBAIK_ANALISIS, verified_set, daftar_aktif), "style_instruction": "Gaya: PERSPEKTIF 1 (STRATEGI & PROYEKSI SKOR). Bahasa akademik baku tanpa emoji. Fokus perbandingan antarpaket TO, defisit poin terhadap target, dan alokasi latihan harian."},
        {"worker_idx": 3, "slot_type": "compare", "slot_label": "Perspektif 2: Pemetaan Keunggulan", "models": _filter_verified_first(["gemma-4-31b-it", "gemini-3.6-flash", "gemini-3-flash", "gemini-2.5-flash", "gemini-3.8-flash"] + MODEL_TERBAIK_ANALISIS, verified_set, daftar_aktif), "style_instruction": "Gaya: PERSPEKTIF 2 (PROFIL KOMPETENSI UNGGUL). Bahasa akademik baku tanpa emoji. Soroti sub-tes dengan performa terkuat dan strategi menjaga stabilitas skor."},
        {"worker_idx": 4, "slot_type": "compare", "slot_label": "Perspektif 3: Mitigasi Kelemahan", "models": _filter_verified_first(["gemini-3.5-flash-lite", "gemini-2.5-flash-lite", "gemini-3-flash", "gemini-3.1-flash-lite", "gemini-2.0-flash"] + MODEL_TERBAIK_ANALISIS, verified_set, daftar_aktif), "style_instruction": "Gaya: PERSPEKTIF 3 (MITIGASI KELEMAHAN & PERCEPATAN SKOR). Bahasa akademik baku tanpa emoji. Identifikasi sub-tes terlemah dan rumuskan langkah taktis peningkatan skor tercepat."},
    ]


def _jalankan_satu_worker_ai(worker_cfg: dict, base_prompt: str, api_keys: list[str], stagger_sec: float) -> tuple[dict | None, str | None]:
    if stagger_sec > 0: time.sleep(stagger_sec)
    t0, worker_idx, prompt_slot = time.perf_counter(), worker_cfg["worker_idx"], f"{base_prompt}\n\nInstruksi Khusus Jalur Ini:\n{worker_cfg['style_instruction']}"
    ordered_keys, last_err = [api_keys[(worker_idx + o) % len(api_keys)] for o in range(len(api_keys))], None
    for model_try in worker_cfg["models"][:14]:
        prompt_kirim = prompt_slot[:34000] if model_try.lower().startswith("gemma-") else prompt_slot
        for key_try in ordered_keys:
            for attempt in range(2):
                try:
                    client = genai.Client(api_key=key_try)
                    resp = client.models.generate_content(model=model_try, contents=prompt_kirim)
                    txt_out = resp.text.strip() if (resp and resp.text) else ""
                    if txt_out: return {"worker_idx": worker_idx, "slot_type": worker_cfg["slot_type"], "slot_label": worker_cfg["slot_label"], "model": model_try, "elapsed_sec": round(time.perf_counter() - t0, 2), "text": txt_out}, None
                    break
                except Exception as exc:
                    err_str = str(exc); last_err = f"[{model_try}] {err_str[:160]}"
                    if attempt == 0 and any(k in err_str.upper() for k in ("429", "RESOURCE_EXHAUSTED", "503", "UNAVAILABLE")): time.sleep(1.3); continue
                    break
    return None, last_err


def simpan_memori_ai(cache_key: str, subjek: str, pertanyaan: str, responses: list[dict], created_at: str) -> None:
    _init_ai_memory_table()
    with get_connection() as conn:
        conn.execute("INSERT INTO ai_memory_cache (cache_key, subjek, pertanyaan, responses_json, created_at) VALUES (?, ?, ?, ?, ?) ON CONFLICT(cache_key) DO UPDATE SET responses_json=excluded.responses_json, created_at=excluded.created_at", (cache_key, subjek, pertanyaan, json.dumps(responses, ensure_ascii=False), created_at)); conn.commit()


def ambil_memori_ai(cache_key: str) -> dict | None:
    _init_ai_memory_table()
    with get_connection() as conn: row = conn.execute("SELECT responses_json, created_at FROM ai_memory_cache WHERE cache_key=?", (cache_key,)).fetchone()
    if row:
        try:
            resps = json.loads(row[0])
            if isinstance(resps, list) and len(resps) >= 5: return {"responses": resps, "created_at": row[1]}
        except Exception: pass
    return None


def ambil_riwayat_memori_ai(limit: int = 12) -> list[dict]:
    _init_ai_memory_table()
    with get_connection() as conn: rows = conn.execute("SELECT subjek, pertanyaan, responses_json, created_at FROM ai_memory_cache ORDER BY rowid DESC LIMIT ?", (limit,)).fetchall()
    hasil = []
    for subj, q_txt, r_json, c_at in rows:
        try:
            resps = json.loads(r_json)
            if resps: hasil.append({"subjek": subj, "pertanyaan": q_txt, "responses": resps, "created_at": c_at})
        except Exception: continue
    return hasil


def hapus_semua_memori_ai() -> None:
    _init_ai_memory_table()
    with get_connection() as conn: conn.execute("DELETE FROM ai_memory_cache"); conn.commit()
    st.session_state.pop("ram_ai_cache", None)


def generate_analisis_gemini_parallel(filtered_df: pd.DataFrame, utbk_labels: dict[str, str], sel_siswa: str, sel_kategori: str, target_skor: float, catatan_tambahan: str = "", model_name: str = "", paksa_laporan_formal: bool = False, bypass_cache: bool = False, on_progress: Callable[[list[dict], int, float], None] | None = None, col_aktif: str = "total_utbk", label_aktif: str = "Komposit 8 Sub-tes", is_skala_100: bool = False) -> dict:
    api_keys = get_all_gemini_api_keys()
    if not api_keys: return {"ok": False, "error": "Kunci API Gemini belum dikonfigurasi. Silakan masuk sebagai Administrator dan lengkapi pengaturan API."}
    pertanyaan_clean = "" if paksa_laporan_formal else catatan_tambahan.strip()
    ringkasan_stat = ringkas_data_untuk_gemini(filtered_df, utbk_labels, sel_siswa, sel_kategori, target_skor, col_aktif, label_aktif, is_skala_100)
    cache_key = hashlib.sha256(f"{sel_kategori}|{sel_siswa}|{col_aktif}|{is_skala_100}|{target_skor:g}|{pertanyaan_clean}|{hashlib.sha256(ringkasan_stat.encode('utf-8')).hexdigest()[:16]}".encode("utf-8")).hexdigest()

    if not bypass_cache:
        ram_store = st.session_state.setdefault("ram_ai_cache", {})
        if cache_key in ram_store and len(ram_store[cache_key].get("responses", [])) >= 5:
            c = ram_store[cache_key]; return {"ok": True, "from_cache": True, "cache_source": "memory_ram", "created_at": c["created_at"], "total_elapsed_sec": 0.01, "total_workers": 5, "responses": c["responses"]}
        db_cached = ambil_memori_ai(cache_key)
        if db_cached:
            st.session_state.setdefault("ram_ai_cache", {})[cache_key] = db_cached
            return {"ok": True, "from_cache": True, "cache_source": "memory_db", "created_at": db_cached["created_at"], "total_elapsed_sec": 0.02, "total_workers": 5, "responses": db_cached["responses"]}

    subjek_konteks = f"peserta **{sel_siswa}**" if sel_siswa not in ("Semua Siswa", "Semua Peserta") else "kelompok peserta sesuai filter aktif"
    skala_info = "skala 1-100" if is_skala_100 else "skala UTBK 0-1000"
    if pertanyaan_clean:
        base_prompt = f"Anda adalah Konsultan Evaluasi Akademik UTBK SNBT profesional.\nSubjek evaluasi: {subjek_konteks} pada fokus **{label_aktif}** ({skala_info}) dengan target skor **{target_skor:g}**.\n\nPertanyaan / Fokus Kajian:\n\"{pertanyaan_clean}\"\n\nData Nilai Aktual:\n{ringkasan_stat}\n\nKaidah Penulisan Wajib: Bahasa Indonesia baku, profesional, akademik, tanpa emoji. Gunakan angka presisi sesuai skala aktif ({skala_info}), pisahkan LBI 1 dan LBI 2, format Markdown ringkas (maksimal 4 kolom tabel), langsung ke pokok analisis."
    else:
        base_prompt = f"Anda adalah Konsultan Evaluasi Akademik UTBK SNBT profesional. Fokus: **{label_aktif}** ({skala_info}), Target skor: **{target_skor:g}**.\n\nData Nilai Aktual:\n{ringkasan_stat}\n\nSusun laporan evaluasi akademik Bahasa Indonesia baku tanpa emoji: (1) Status Capaian terhadap Target {target_skor:g}, (2) Analisis Komparatif 8 Sub-tes (pisahkan LBI 1 & LBI 2), (3) Sub-tes Prioritas Peningkatan, (4) Rencana Pembelajaran 2 Pekan ke Depan (tabel maks 4 kolom)."

    daftar_aktif, verified_tuple, _ = _fetch_daftar_model_cached(hashlib.sha256("|".join(api_keys).encode("utf-8")).hexdigest()[:16], tuple(api_keys))
    workers_cfg = _susun_konfigurasi_5_worker(model_name, daftar_aktif, set(verified_tuple))
    stagger_step = 0.65 if len(api_keys) == 1 else (0.20 if len(api_keys) == 2 else 0.0)
    t_start, hasil_terkumpul, error_terakhir = time.perf_counter(), [], None
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        future_map = {executor.submit(_jalankan_satu_worker_ai, w, base_prompt, api_keys, idx * stagger_step): w for idx, w in enumerate(workers_cfg)}
        for fut in concurrent.futures.as_completed(future_map):
            res_w, err_w = fut.result()
            if res_w is not None:
                hasil_terkumpul.append(res_w); hasil_terkumpul.sort(key=lambda item: item["worker_idx"])
                if on_progress is not None: on_progress(list(hasil_terkumpul), 5, round(time.perf_counter() - t_start, 2))
            elif err_w: error_terakhir = err_w

    done_idxs = {r["worker_idx"] for r in hasil_terkumpul}
    missing_cfgs = [w for w in workers_cfg if w["worker_idx"] not in done_idxs]
    if missing_cfgs:
        working_models = [r["model"] for r in hasil_terkumpul]
        for w_miss in missing_cfgs:
            if working_models: w_miss = dict(w_miss, models=_dedup_model_list(working_models + w_miss["models"]))
            res_r, err_r = _jalankan_satu_worker_ai(w_miss, base_prompt, api_keys, 1.0)
            if res_r is not None:
                hasil_terkumpul.append(res_r); hasil_terkumpul.sort(key=lambda item: item["worker_idx"])
                if on_progress is not None: on_progress(list(hasil_terkumpul), 5, round(time.perf_counter() - t_start, 2))
            elif err_r: error_terakhir = err_r

    total_elapsed = round(time.perf_counter() - t_start, 2)
    if not hasil_terkumpul:
        return {"ok": False, "error": f"Seluruh jalur layanan AI sedang sibuk atau mencapai batas kuota sementara. Silakan periksa Kunci API atau coba kembali beberapa saat lagi.{f' Detail teknis: {error_terakhir}' if error_terakhir else ''}"}
    created_str = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    simpan_memori_ai(cache_key, f"{sel_siswa} ({label_aktif})", pertanyaan_clean, hasil_terkumpul, created_str)
    st.session_state.setdefault("ram_ai_cache", {})[cache_key] = {"responses": hasil_terkumpul, "created_at": created_str}
    return {"ok": True, "from_cache": False, "created_at": created_str, "total_elapsed_sec": total_elapsed, "total_workers": 5, "responses": hasil_terkumpul}


# ==============================================================================
# 10. RENDER ANTARMUKA ALA ADOBE + BERITA LIVE + TOP 10 PTN + FILTER GLOBAL
# ==============================================================================
def _on_scale_mode_change() -> None:
    new_mode, old_mode = st.session_state.get("filter_scale_val", "Skala UTBK Asli (0 - 1000)"), st.session_state.get("_prev_scale_val", "Skala UTBK Asli (0 - 1000)")
    if new_mode == old_mode: return
    cur_t = float(st.session_state.get("filter_tgt_val", 750.0))
    if "1 - 100" in new_mode and "1 - 100" not in old_mode: st.session_state["filter_tgt_val"] = round(max(1.0, min(100.0, cur_t / 10.0)), 1)
    elif "1 - 100" not in new_mode and "1 - 100" in old_mode: st.session_state["filter_tgt_val"] = round(max(100.0, min(1000.0, cur_t * 10.0)), 1)
    st.session_state["_prev_scale_val"] = new_mode


def render_sidebar(df_all: pd.DataFrame) -> None:
    with st.sidebar:
        st.markdown("### Portal Evaluasi UTBK"); st.caption("Panel Navigasi Sekunder"); st.markdown("---")
        is_admin = st.session_state.get("logged_in", False) and st.session_state.get("role") == "admin"
        if is_admin:
            st.success(f"Pengguna: **{st.session_state.get('email', 'Admin')}**\n\nHak Akses: **Administrator**")
            if st.button("Halaman Utama Evaluasi", use_container_width=True): st.session_state.active_page_mode = "dashboard"; st.rerun()
            if st.button("Panel Pengelola Data", use_container_width=True): st.session_state.active_page_mode = "admin"; st.rerun()
            if st.button("Keluar Sesi Administrator", use_container_width=True): logout_user()
            st.markdown("---")
            st.caption(f"- Total entri basis data: **{len(df_all)}** baris")
            st.caption(f"- Slot Kunci API Gemini: **{len(get_all_gemini_api_keys())}/3** aktif")
            st.caption(f"- Sinkronisasi Sheets: **{'Aktif' if get_setting('gsheet_sync_enabled', '0') == '1' else 'Nonaktif'}**")
        else:
            st.info("**Akses Publik (Baca Saja)**\n\nSeluruh grafik analisis, ringkasan capaian, dan unduhan laporan tersedia langsung pada halaman utama.")
            with st.expander("Masuk Administrator", expanded=False):
                with st.form("form_login_sidebar"):
                    in_user, in_pass = st.text_input("Nama Pengguna / Email", placeholder="fawwaz.i.azzaka"), st.text_input("Kata Sandi", type="password", placeholder="••••••••")
                    if st.form_submit_button("Masuk", type="primary", use_container_width=True):
                        if not login_user(in_user, in_pass): st.error("Nama pengguna atau kata sandi tidak sesuai.")


def render_adobe_topbar(df_all: pd.DataFrame) -> None:
    is_admin = st.session_state.get("logged_in", False) and st.session_state.get("role") == "admin"
    sync_aktif, active_nav = get_setting("gsheet_sync_enabled", "0") == "1", st.session_state.get("active_nav", "ringkasan")
    nav_map = {"ringkasan": "Ringkasan Capaian", "tren": "Tren Perkembangan", "kuat_lemah": "Pemetaan Sub-tes", "ai": "Konsultan AI", "unduh": "Rekapitulasi & PDF"}
    nav_aktif_txt = "Panel Pengelola Sistem" if (is_admin and st.session_state.get("active_page_mode") == "admin") else nav_map.get(active_nav, "Ringkasan Capaian")

    if is_admin:
        c_brand, c_btn1, c_btn2, c_btn3 = st.columns([2.9, 1.15, 1.15, 0.85])
        with c_brand:
            sync_html = '<span class="sync-pill-active">Sinkronisasi Aktif</span>' if sync_aktif else ""
            st.markdown(clean_html(f"""<div class="adobe-brand-row"><span class="adobe-brand-mark">U</span><span class="adobe-brand-title">Portal Evaluasi UTBK</span><span class="adobe-nav-divider">|</span><span class="adobe-nav-sub">8 Sub-tes SNBT</span><span class="adobe-brand-tag">Admin: {html.escape(str(st.session_state.get('email', 'Admin')))}</span>{sync_html}</div>"""), unsafe_allow_html=True)
        with c_btn1:
            if st.button("Halaman Evaluasi", type="primary" if st.session_state.get("active_page_mode", "dashboard") == "dashboard" else "secondary", use_container_width=True, key="top_go_dash"): st.session_state.active_page_mode = "dashboard"; st.rerun()
        with c_btn2:
            if st.button("Panel Pengelola", type="primary" if st.session_state.get("active_page_mode", "dashboard") == "admin" else "secondary", use_container_width=True, key="top_go_admin"): st.session_state.active_page_mode = "admin"; st.rerun()
        with c_btn3:
            if st.button("Keluar", use_container_width=True, key="top_logout"): logout_user()
    else:
        c_brand, c_login = st.columns([4.2, 1.2])
        with c_brand:
            jml_s = df_all["nama"].nunique() if not df_all.empty else 0
            sync_html = '<span class="sync-pill-active">Data Terkini</span>' if sync_aktif else ""
            st.markdown(clean_html(f"""<div class="adobe-brand-row"><span class="adobe-brand-mark">U</span><span class="adobe-brand-title">Portal Evaluasi UTBK</span><span class="adobe-nav-divider">|</span><span class="adobe-nav-sub">Pemantauan Try Out &amp; Kesiapan PTN</span><span class="adobe-brand-tag">{jml_s} Peserta Terdaftar</span>{sync_html}</div>"""), unsafe_allow_html=True)
        with c_login:
            if st.button("Tutup Panel Masuk" if st.session_state.get("show_login_inline") else "Masuk Administrator", use_container_width=True, key="top_toggle_login"): st.session_state.show_login_inline = not st.session_state.get("show_login_inline", False); st.rerun()

    st.markdown(clean_html(f"""<div class="adobe-breadcrumb-strip"><span>Beranda &nbsp;/&nbsp; Evaluasi Akademik UTBK &nbsp;/&nbsp; <strong>{html.escape(nav_aktif_txt)}</strong></span><span>Cakupan Basis Data: <strong>{len(df_all)} entri</strong> dari <strong>{df_all['nama_to'].nunique() if not df_all.empty else 0} seri Try Out</strong></span></div>"""), unsafe_allow_html=True)

    if not is_admin and st.session_state.get("show_login_inline"):
        with st.container(border=True):
            st.markdown("#### Otentikasi Pengelola Sistem"); st.caption("Akses ini dikhususkan bagi administrator untuk mengunggah atau menyunting basis data. Pengunjung umum dapat mengakses seluruh laporan secara langsung.")
            with st.form("form_login_inline"):
                l1, l2, l3 = st.columns([1.4, 1.4, 0.9])
                in_u, in_p = l1.text_input("Nama Pengguna / Email", placeholder="fawwaz.i.azzaka"), l2.text_input("Kata Sandi", type="password", placeholder="••••••••")
                l3.markdown("<div style='height:27px;'></div>", unsafe_allow_html=True)
                if l3.form_submit_button("Masuk Sekarang", type="primary", use_container_width=True):
                    if not login_user(in_u, in_p): st.error("Nama pengguna atau kata sandi tidak sesuai.")


def render_adobe_footer(df_all: pd.DataFrame) -> None:
    jml_siswa, jml_to = (df_all["nama"].nunique(), df_all["nama_to"].nunique()) if not df_all.empty else (0, 0)
    kamus_left = "".join(f"<div class='footer-item'><strong>{html.escape(UTBK_SHORT_LABELS[c])}</strong> — {html.escape(UTBK_PLAIN_DESCRIPTIONS[c])}</div>" for c in SUB_UTBK_COLS[:4])
    kamus_right = "".join(f"<div class='footer-item'><strong>{html.escape(UTBK_SHORT_LABELS[c])}</strong> — {html.escape(UTBK_PLAIN_DESCRIPTIONS[c])}</div>" for c in SUB_UTBK_COLS[4:])
    st.markdown(clean_html(f"""
        <div class="adobe-footer"><div class="footer-grid">
            <div><div class="footer-col-title">Kamus Sub-tes Potensi Skolastik (TPS)</div>{kamus_left}</div>
            <div><div class="footer-col-title">Kamus Sub-tes Literasi &amp; Matematika</div>{kamus_right}</div>
            <div><div class="footer-col-title">Panduan Interpretasi Zona Skor</div>
                <div class='footer-item'>- <strong>≥ 700 / ≥ 70 (Hijau)</strong>: Capaian unggul, daya saing sangat kuat untuk PTN papan atas.</div>
                <div class='footer-item'>- <strong>550 - 699 / 55 - 69.9 (Biru)</strong>: Capaian baik, memerlukan optimalisasi pada sub-tes tertentu.</div>
                <div class='footer-item'>- <strong>&lt; 550 / &lt; 55 (Kuning/Merah)</strong>: Memerlukan penguatan konsep fundamental secara intensif.</div>
            </div>
            <div><div class="footer-col-title">Metadata Sistem Evaluasi</div>
                <div class='footer-item'>- Jumlah peserta tercatat: <strong>{jml_siswa} peserta</strong></div>
                <div class='footer-item'>- Jumlah seri Try Out: <strong>{jml_to} seri evaluasi</strong></div>
                <div class='footer-item'>- Penyetaraan Skala 1-100: <strong>Skor UTBK / 10</strong> (rentang setara nilai rapor)</div>
            </div>
        </div><div class="footer-bottom"><span>Portal Evaluasi Akademik Try Out &amp; UTBK SNBT</span><span>Sistem Pelaporan Terpadu untuk Peserta, Tenaga Pendidik, dan Orang Tua</span></div></div>
    """), unsafe_allow_html=True)


def render_berita_snbp_utbk() -> None:
    force_btn = st.session_state.pop("force_refresh_news_flag", False)
    berita_list, _, status_txt = fetch_berita_snbp_utbk_live(limit=5, force_refresh=force_btn)
    st.markdown(clean_html("""<div class="adobe-section-center" style="margin-top:0.25rem;margin-bottom:0.5rem;"><div class="adobe-section-title" style="font-size:1.45rem;">Berita &amp; Pembaruan Terkini SNBP, UTBK-SNBT, dan SNPMB</div><div class="adobe-section-sub">Klik foto atau tautan berita di bawah ini untuk membaca informasi seleksi nasional masuk PTN selengkapnya.</div></div>"""), unsafe_allow_html=True)
    c_st, c_rf = st.columns([3.8, 1.1])
    c_st.caption(f"Status Sumber Berita: **{status_txt}**")
    if c_rf.button("Muat Berita Terbaru", use_container_width=True, key="btn_refresh_live_news"): st.session_state["force_refresh_news_flag"] = True; st.rerun()

    b_col1, b_col2 = st.columns(2)
    for col_ui, item in zip([b_col1, b_col2], berita_list[:2]):
        with col_ui:
            st.markdown(clean_html(f"""<a class="clickable-card-link" href="{html.escape(item['url'])}" target="_blank" rel="noopener noreferrer"><div class="adobe-photo-card"><div class="adobe-photo-media"><img src="{html.escape(item['img'])}" alt="{html.escape(item['title'])}" loading="lazy" onerror="this.style.display='none';" /><span class="adobe-photo-badge">{html.escape(item['source'])} • {html.escape(item['date'])}</span></div><div class="adobe-photo-body"><div><div class="adobe-photo-title">{html.escape(item['title'])}</div><div class="adobe-photo-desc">{html.escape(item['desc'])}</div></div><div class="adobe-photo-cta">Baca berita selengkapnya -></div></div></div></a>"""), unsafe_allow_html=True)
    if len(berita_list) > 2:
        mini_html = "".join(f"<a class='news-mini-item' href='{html.escape(it['url'])}' target='_blank' rel='noopener noreferrer'><div class='news-mini-meta'>{html.escape(it['source'])} • {html.escape(it['date'])}</div><div class='news-mini-title'>{html.escape(it['title'])}</div></a>" for it in berita_list[2:5])
        st.markdown(f"<div class='news-strip-row'>{mini_html}</div>", unsafe_allow_html=True)


def render_galeri_top10_ptn(mean_skor: float, is_skala_100: bool = False) -> None:
    ptn_list, sumber_ptn = get_top10_ptn_dinamis()
    st.markdown(clean_html(f"""<div class="adobe-section-center"><div class="adobe-section-title">Referensi 10 Perguruan Tinggi Negeri Terbaik Indonesia</div><div class="adobe-section-sub">Sumber pemeringkatan: <strong>{html.escape(sumber_ptn)}</strong>. Klik gambar kampus untuk mengunjungi website resmi masing-masing PTN.</div></div>"""), unsafe_allow_html=True)
    for row_start in (0, 5):
        cols_ptn = st.columns(5)
        for offset in range(5):
            idx = row_start + offset
            if idx >= len(ptn_list): break
            ptn = ptn_list[idx]
            acuan_raw = float(ptn.get("acuan_skor", 680))
            acuan = round(acuan_raw / 10.0, 1) if is_skala_100 else round(acuan_raw, 0)
            selisih, near_tol = mean_skor - acuan, (6.0 if is_skala_100 else 60.0)
            badge_bg, badge_fg, status_txt = ("#DCFCE7", "#166534", f"Memenuhi Acuan (+{selisih:.1f})") if selisih >= 0 else (("#DBEAFE", "#1E40AF", f"Mendekati ({selisih:.1f} poin)") if selisih >= -near_tol else ("#FEF3C7", "#92400E", f"Acuan >= {acuan:g} ({selisih:.1f})"))
            ptn_url = ptn.get("url") or "https://snpmb.id"
            with cols_ptn[offset]:
                st.markdown(clean_html(f"""<a class="clickable-card-link" href="{html.escape(ptn_url)}" target="_blank" rel="noopener noreferrer" title="Kunjungi website resmi {html.escape(ptn['nama'])}"><div class="ptn-card"><div class="ptn-img-wrap"><img src="{html.escape(ptn['img'])}" alt="{html.escape(ptn['nama'])}" loading="lazy" onerror="this.style.display='none';" /><span class="ptn-rank-pill">Peringkat #{ptn['rank']} • {html.escape(ptn['singkatan'])}</span></div><div class="ptn-body"><div class="ptn-title">{html.escape(ptn['nama'])}</div><div class="ptn-loc">{html.escape(ptn['kota'])}</div><span class="ptn-status" style="background:{badge_bg};color:{badge_fg};">{status_txt}</span><div class="ptn-visit-cue">Kunjungi Web Resmi -></div></div></div></a>"""), unsafe_allow_html=True)


def render_bagian_peringkat_semua_to(df_all_view: pd.DataFrame, filtered_df_view: pd.DataFrame, col_aktif: str, label_aktif: str) -> None:
    st.markdown("---")
    st.markdown(clean_html(f"""<div class="adobe-section-center" style="margin-top:0.5rem;"><div class="adobe-section-title">Daftar Peringkat Lengkap Seluruh Peserta (Semua Seri TO)</div><div class="adobe-section-sub">Rekapitulasi menyeluruh seluruh peserta dari seluruh paket Try Out (Fokus Utama: <strong>{html.escape(label_aktif)}</strong>).</div></div>"""), unsafe_allow_html=True)
    cakupan_tbl = st.radio("Sumber Data Peringkat Lengkap", ["Seluruh Peserta & Seluruh Seri Try Out (Basis Data Lengkap)", "Mengikuti Filter Kelompok / Peserta yang Sedang Dipilih"], horizontal=True, key="radio_cakupan_semua_to")
    df_sumber_full = df_all_view if "Basis Data Lengkap" in cakupan_tbl else filtered_df_view
    with st.container(border=True):
        st.markdown(f"#### Rekap Utama: {html.escape(label_aktif)} Semua Peserta ({len(df_sumber_full)} Entri dari Semua Seri TO)"); st.caption("Diurutkan dari skor tertinggi hingga terendah di seluruh paket Try Out.")
        render_tabel_tanpa_garis(buat_tabel_sorotan(df_sumber_full, col_aktif, top_n=None), accent_cols=["Skor"], muted_cols=["No."], max_height_px=380)
    st.markdown("#### Rekapitulasi Lengkap per Sub-tes UTBK (Semua Peserta & Semua Seri TO)"); st.caption("Daftar lengkap seluruh peserta dari semua seri Try Out pada masing-masing dari 8 sub-tes.")
    sub_items = list(UTBK_LABELS.items())
    for idx_row in range(0, len(sub_items), 3):
        cols_3 = st.columns(3)
        for offset in range(3):
            if idx_row + offset >= len(sub_items): break
            col_db, lbl_sub = sub_items[idx_row + offset]
            with cols_3[offset]:
                with st.container(border=True):
                    st.markdown(f"**Rekap {lbl_sub}**")
                    render_tabel_tanpa_garis(buat_tabel_sorotan(df_sumber_full, col_db, top_n=None), accent_cols=["Skor"], muted_cols=["No."], max_height_px=300)


def render_dashboard_page(df_all_raw: pd.DataFrame) -> None:
    if df_all_raw.empty:
        st.markdown(clean_html("""<div class="adobe-hero"><div class="hero-mountain-back"></div><div class="hero-mountain-front"></div><div class="hero-content"><div class="adobe-hero-eyebrow">Portal Evaluasi Akademik • 8 Sub-tes SNBT</div><div class="adobe-hero-title">Evaluasi Capaian UTBK Secara Terukur.</div><div class="adobe-hero-sub">Basis data saat ini belum memuat rekaman hasil Try Out. Pengelola dapat menekan tombol <b>Masuk Administrator</b> pada bilah kanan atas untuk mengimpor berkas Excel atau CSV.</div></div></div>"""), unsafe_allow_html=True)
        render_berita_snbp_utbk(); render_galeri_top10_ptn(0.0, False)
        return

    cur_scale_saved = st.session_state.get("filter_scale_val", "Skala UTBK Asli (0 - 1000)")
    is_skala_100_pre = "1 - 100" in cur_scale_saved
    df_all_pre = konversi_df_ke_skala(df_all_raw, is_skala_100_pre)

    f_kat_saved, f_sis_saved, f_sub_saved = st.session_state.get("filter_kat_val", "Semua Kelompok"), st.session_state.get("filter_sis_val", "Semua Peserta"), st.session_state.get("filter_sub_val", "Semua Sub-tes (Komposit 8 Materi)")
    col_pre = UTBK_LABELS_TO_COL.get(f_sub_saved, "total_utbk")
    lbl_pre = UTBK_LABELS[col_pre] if col_pre != "total_utbk" else "Komposit 8 Sub-tes"
    f_tgt_saved = float(st.session_state.get("filter_tgt_val", 75.0 if is_skala_100_pre else 750.0))

    df_h1 = df_all_pre if f_kat_saved == "Semua Kelompok" or f_kat_saved not in df_all_pre["kategori"].values else df_all_pre[df_all_pre["kategori"] == f_kat_saved]
    df_h2 = df_h1 if f_sis_saved == "Semua Peserta" or f_sis_saved not in df_h1["nama"].values else df_h1[df_h1["nama"] == f_sis_saved]
    hero_mean = float(df_h2[col_pre].mean()); hero_gap, (hero_pred, _) = hero_mean - f_tgt_saved, predikat_akademik_skor(hero_mean, is_skala_100_pre)
    hero_sub_means = {col: float(df_h2[col].mean()) for col in SUB_UTBK_COLS}; hero_best_col = max(hero_sub_means, key=hero_sub_means.get)

    judul_hero = f"Evaluasi {html.escape(lbl_pre)}: {html.escape(f_sis_saved)}." if (f_sis_saved != "Semua Peserta" and f_sis_saved in df_h1["nama"].values) else (f"Evaluasi Kinerja & Kesiapan PTN ({html.escape(lbl_pre)})." if col_pre != "total_utbk" else "Evaluasi Kinerja & Kesiapan PTN Terbaik.")
    sub_hero = f"Rerata skor <b>{html.escape(lbl_pre)}</b> ({'Skala 1-100' if is_skala_100_pre else 'Skala UTBK'}) tercatat sebesar <b>{hero_mean:.2f}</b> ({hero_pred}). " + (f"Melampaui target {f_tgt_saved:g} sebesar +{hero_gap:.2f} poin." if hero_gap >= 0 else f"Diperlukan peningkatan <b>{abs(hero_gap):.2f} poin</b> menuju target {f_tgt_saved:g}.")
    st.markdown(clean_html(f"""<div class="adobe-hero"><div class="hero-mountain-back"></div><div class="hero-mountain-front"></div><div class="hero-content"><div class="adobe-hero-eyebrow">Sistem Evaluasi Akademik • {'Penyetaraan Skala 1-100' if is_skala_100_pre else 'Skala UTBK 0-1000'}</div><div class="adobe-hero-title">{judul_hero}</div><div class="adobe-hero-sub">{sub_hero}</div><div class="adobe-hero-pills"><span class="hero-info-chip">Fokus: {html.escape(lbl_pre)}</span><span class="hero-info-chip">Target: {f_tgt_saved:g}</span><span class="hero-info-chip">Peserta: {df_h2['nama'].nunique()} Orang</span><span class="hero-info-chip">Terkuat: {html.escape(UTBK_SHORT_LABELS[hero_best_col])} ({hero_sub_means[hero_best_col]:.1f})</span></div></div></div>"""), unsafe_allow_html=True)

    st.markdown(clean_html("""<div class="adobe-section-center" style="margin-top:0.25rem;margin-bottom:0.85rem;"><div class="adobe-section-title" style="font-size:1.45rem;">Eksplorasi Modul Evaluasi Capaian UTBK</div><div class="adobe-section-sub">Pilih modul analisis di bawah ini untuk meninjau ringkasan, grafik perkembangan, pemetaan sub-tes, atau konsultasi AI.</div></div>"""), unsafe_allow_html=True)
    nav_items = [("ringkasan", "Ringkasan Capaian"), ("tren", "Tren Perkembangan"), ("kuat_lemah", "Pemetaan Sub-tes"), ("ai", "Konsultan AI"), ("unduh", "Rekapitulasi & PDF")]
    nav_cols, active_nav = st.columns(len(nav_items)), st.session_state.get("active_nav", "ringkasan")
    for col_ui, (nav_key, nav_label) in zip(nav_cols, nav_items):
        if col_ui.button(nav_label, type="primary" if active_nav == nav_key else "secondary", use_container_width=True, key=f"nav_btn_{nav_key}"): st.session_state.active_nav = nav_key; st.rerun()

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        r1_c1, r1_c2, r1_c3, r1_c4 = st.columns([1.15, 1.35, 1.45, 1.25])
        with r1_c1:
            sel_kategori_ui = st.selectbox("1. Kelompok Peserta", ["Semua Kelompok"] + sorted(df_all_raw["kategori"].dropna().unique().tolist()), key="filter_kat_val")
            sel_kategori = "Semua Kategori" if sel_kategori_ui == "Semua Kelompok" else sel_kategori_ui
        df_step1_raw = df_all_raw if sel_kategori == "Semua Kategori" else df_all_raw[df_all_raw["kategori"] == sel_kategori]
        with r1_c2:
            opsi_siswa_raw = ["Semua Peserta"] + sorted(df_step1_raw["nama"].dropna().unique().tolist())
            if st.session_state.get("filter_sis_val") not in opsi_siswa_raw: st.session_state["filter_sis_val"] = "Semua Peserta"
            sel_siswa_ui = st.selectbox("2. Nama Peserta", opsi_siswa_raw, key="filter_sis_val")
            sel_siswa = "Semua Siswa" if sel_siswa_ui == "Semua Peserta" else sel_siswa_ui
        df_step2_raw = df_step1_raw if sel_siswa == "Semua Siswa" else df_step1_raw[df_step1_raw["nama"] == sel_siswa]
        with r1_c3:
            sel_sub_ui = st.selectbox("3. Fokus Sub-tes (Filter Global)", ["Semua Sub-tes (Komposit 8 Materi)", *UTBK_LABELS.values()], key="filter_sub_val")
            col_aktif = UTBK_LABELS_TO_COL.get(sel_sub_ui, "total_utbk")
            label_aktif = UTBK_LABELS[col_aktif] if col_aktif != "total_utbk" else "Skor Komposit (8 Sub-tes)"
        with r1_c4:
            sel_scale_ui = st.selectbox("4. Skala Penilaian", ["Skala UTBK Asli (0 - 1000)", "Penyetaraan Skala 1 - 100"], key="filter_scale_val", on_change=_on_scale_mode_change)
            is_skala_100 = "1 - 100" in sel_scale_ui

        r2_c1, r2_c2, r2_c3 = st.columns([1.15, 1.35, 1.45])
        min_t, max_t, step_t, def_t = (1.0, 100.0, 1.0, 75.0) if is_skala_100 else (100.0, 1000.0, 10.0, 750.0)
        if "filter_tgt_val" not in st.session_state or float(st.session_state["filter_tgt_val"]) < min_t or float(st.session_state["filter_tgt_val"]) > max_t:
            st.session_state["filter_tgt_val"] = def_t
        target_skor = float(r2_c1.number_input(f"5. Target Skor ({'1-100' if is_skala_100 else 'UTBK'})", min_value=min_t, max_value=max_t, step=step_t, key="filter_tgt_val"))
        sel_nis = r2_c2.selectbox("Nomor Induk Siswa (NIS)", ["Semua NIS"] + sorted(df_step2_raw["nis"].dropna().unique().tolist()))
        mode_skala = r2_c3.selectbox("Skala Sumbu Vertikal Grafik", ["Otomatis (Fokus Rentang Nilai)", f"Penuh (Skala 0 hingga {100 if is_skala_100 else 1000})"])
        if is_skala_100: st.caption("Mode Penyetaraan Aktif: Seluruh skor UTBK disetarakan ke rentang **1 - 100** menggunakan konversi linear standar (`Skor UTBK ÷ 10`).")

    filtered_raw = df_step2_raw if sel_nis == "Semua NIS" else df_step2_raw[df_step2_raw["nis"] == sel_nis]
    if filtered_raw.empty: st.warning("Tidak terdapat rekaman data yang sesuai dengan kriteria filter tersebut."); return

    df_all = konversi_df_ke_skala(df_all_raw, is_skala_100)
    filtered_df = konversi_df_ke_skala(filtered_raw, is_skala_100)
    mean_skor, median_skor = float(filtered_df[col_aktif].mean()), float(filtered_df[col_aktif].median())
    rec_max, rec_min = filtered_df.loc[filtered_df[col_aktif].idxmax()], filtered_df.loc[filtered_df[col_aktif].idxmin()]
    gap_target, kat_dom = mean_skor - target_skor, filtered_df[col_aktif].apply(lambda v: kategorikan_skor(v, is_skala_100)).mode().iloc[0]
    sub_means = {col: float(filtered_df[col].mean()) for col in SUB_UTBK_COLS}
    col_terkuat, col_terlemah = max(sub_means, key=sub_means.get), min(sub_means, key=sub_means.get)
    predikat_txt, _ = predikat_akademik_skor(mean_skor, is_skala_100)
    active_nav = st.session_state.get("active_nav", "ringkasan")

    if active_nav == "ringkasan":
        render_berita_snbp_utbk()
        st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
        ac1, ac2, ac3 = st.columns(3)
        with ac1:
            st.markdown(clean_html(f"""<div class="adobe-card-yellow"><div class="acard-kicker">1. Rerata {html.escape(label_aktif)}</div><div class="acard-big">{mean_skor:.2f}</div><div class="acard-desc">{"Melampaui target sebesar +" + f"{gap_target:.2f} poin." if gap_target >= 0 else f"Memerlukan tambahan {abs(gap_target):.2f} poin untuk mencapai target {target_skor:g}."}</div></div>"""), unsafe_allow_html=True)
            if st.button("Analisis Tren Perkembangan ->", use_container_width=True, key="card_btn_tren"): st.session_state.active_nav = "tren"; st.rerun()
        with ac2:
            c2_kicker, c2_big, c2_desc = ("2. Kompetensi Tertinggi", f"{UTBK_SHORT_LABELS[col_terkuat]} ({sub_means[col_terkuat]:.2f})", f"{UTBK_LABELS[col_terkuat]} — {UTBK_PLAIN_DESCRIPTIONS[col_terkuat]}") if col_aktif == "total_utbk" else (f"2. Rekor Tertinggi ({UTBK_SHORT_LABELS[col_aktif]})", f"{float(rec_max[col_aktif]):.2f}", f"Diraih oleh {rec_max['nama']} pada {rec_max['nama_to']}.")
            st.markdown(clean_html(f"""<div class="adobe-card-coral"><div class="acard-kicker">{html.escape(c2_kicker)}</div><div class="acard-big">{html.escape(c2_big)}</div><div class="acard-desc">{html.escape(c2_desc)}</div></div>"""), unsafe_allow_html=True)
            if st.button("Bandingkan 8 Sub-tes ->", use_container_width=True, key="card_btn_kuat"): st.session_state.active_nav = "kuat_lemah"; st.rerun()
        with ac3:
            c3_kicker, c3_big, c3_desc = ("3. Prioritas Peningkatan", f"{UTBK_SHORT_LABELS[col_terlemah]} ({sub_means[col_terlemah]:.2f})", f"{UTBK_LABELS[col_terlemah]} — fokus pendalaman materi untuk optimalisasi skor komposit.") if col_aktif == "total_utbk" else (f"3. Batas Bawah ({UTBK_SHORT_LABELS[col_aktif]})", f"{float(rec_min[col_aktif]):.2f}", f"Tercatat pada {rec_min['nama']} ({rec_min['nama_to']}).")
            st.markdown(clean_html(f"""<div class="adobe-card-purple"><div class="acard-kicker">{html.escape(c3_kicker)}</div><div class="acard-big">{html.escape(c3_big)}</div><div class="acard-desc">{html.escape(c3_desc)}</div></div>"""), unsafe_allow_html=True)
            if st.button("Konsultasi Strategi AI ->", use_container_width=True, key="card_btn_ai"): st.session_state.active_nav = "ai"; st.rerun()

        st.markdown(clean_html("""<div class="adobe-section-center"><div class="adobe-section-title">Delapan Komponen Evaluasi UTBK SNBT</div><div class="adobe-section-sub">Rerata skor aktual pada setiap sub-tes (komponen yang sedang difilter ditandai dengan bingkai biru).</div></div>"""), unsafe_allow_html=True)
        for r_idx in (0, 4):
            app_cols = st.columns(4)
            for off in range(4):
                c_db = SUB_UTBK_COLS[r_idx + off]
                extra_cls = " adobe-app-card-active" if c_db == col_aktif else ""
                with app_cols[off]: st.markdown(clean_html(f"""<div class="adobe-app-card{extra_cls}"><div class="adobe-app-head"><span class="adobe-monogram" style="background:{UTBK_MONOGRAM_BG[c_db]};">{html.escape(UTBK_SHORT_LABELS[c_db])}</span><div><div class="adobe-app-name">{html.escape(UTBK_LABELS[c_db])}</div><div class="adobe-app-score">Rerata: {sub_means[c_db]:.2f}</div></div></div><div class="adobe-app-desc">{html.escape(UTBK_PLAIN_DESCRIPTIONS[c_db])}</div></div>"""), unsafe_allow_html=True)
            st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)

        render_galeri_top10_ptn(mean_skor, is_skala_100)

        s1, s2, s3, s4 = st.columns(4)
        s1.markdown(f"<div class='stat-strip'><div class='stat-strip-label'>Skor Tertinggi ({html.escape(label_aktif)})</div><div class='stat-strip-val'>{float(rec_max[col_aktif]):.2f}</div><div class='stat-strip-sub'>{html.escape(str(rec_max['nama']))} ({html.escape(str(rec_max['nama_to']))})</div></div>", unsafe_allow_html=True)
        s2.markdown(f"<div class='stat-strip'><div class='stat-strip-label'>Nilai Tengah (Median)</div><div class='stat-strip-val'>{median_skor:.2f}</div><div class='stat-strip-sub'>Berdasarkan {len(filtered_df)} rekaman ujian</div></div>", unsafe_allow_html=True)
        s3.markdown(f"<div class='stat-strip'><div class='stat-strip-label'>Skor Terendah</div><div class='stat-strip-val'>{float(rec_min[col_aktif]):.2f}</div><div class='stat-strip-sub'>{html.escape(str(rec_min['nama']))} ({html.escape(str(rec_min['nama_to']))})</div></div>", unsafe_allow_html=True)
        s4.markdown(f"<div class='stat-strip'><div class='stat-strip-label'>Interval Dominan</div><div class='stat-strip-val'>{html.escape(str(kat_dom))}</div><div class='stat-strip-sub'>{html.escape(predikat_txt)}</div></div>", unsafe_allow_html=True)

        pct_target = min(100.0, max(0.0, (mean_skor / target_skor) * 100.0)) if target_skor > 0 else 0.0
        fill_color = "#059669" if pct_target >= 100.0 else ("#1473E6" if pct_target >= 80.0 else "#F59E0B")
        st.markdown(clean_html(f"""<div class="target-progress-wrap"><div style="display:flex;justify-content:space-between;font-size:0.84rem;font-weight:700;color:#111827;"><span>Persentase Ketercapaian Target {html.escape(label_aktif)} ({target_skor:g}): {pct_target:.1f}%</span><span style="color:{fill_color};">{mean_skor:.2f} / {target_skor:g}</span></div><div class="target-progress-track"><div class="target-progress-fill" style="width:{pct_target:.1f}%;background:{fill_color};"></div></div></div>"""), unsafe_allow_html=True)
        render_zone_legend_bar(is_skala_100)

        urutan_to_aktif = urutkan_seri_to(filtered_df); c_fokus1, _ = st.columns([1.5, 2.5])
        sel_to_fokus = c_fokus1.selectbox("Cakupan Seri Try Out (Diagram & Matriks)", ["Semua Seri TO"] + urutan_to_aktif, key="sel_to_fokus_dash")
        df_capai = filtered_df if sel_to_fokus == "Semua Seri TO" else filtered_df[filtered_df["nama_to"] == sel_to_fokus]
        if df_capai.empty: df_capai = filtered_df.copy()
        dom_capai = df_capai[col_aktif].apply(lambda v: kategorikan_skor(v, is_skala_100)).value_counts().idxmax()
        st.markdown(f"<div class='plain-verdict-box'><strong>Catatan Interpretasi:</strong> Pada fokus <strong>{html.escape(label_aktif)}</strong> (cakupan <strong>{html.escape(sel_to_fokus)}</strong>), rerata tercatat sebesar <strong>{df_capai[col_aktif].mean():.2f}</strong> dengan distribusi terbanyak pada rentang <strong>{html.escape(str(dom_capai))}</strong>.</div>", unsafe_allow_html=True)

        meta_skala = get_skala_meta(is_skala_100)
        with st.container(border=True):
            col_donut_main, col_top_main = st.columns([1.35, 1.0])
            with col_donut_main:
                df_pie_main = susun_data_pie_dengan_siswa(df_capai, col_aktif, is_skala_100)
                fig_donut = px.pie(df_pie_main[df_pie_main["Jumlah"] > 0].reset_index(drop=True), names="Kategori Skor", values="Jumlah", hole=0.54, color="Kategori Skor", color_discrete_map=meta_skala["warna"], category_orders={"Kategori Skor": meta_skala["urutan"]}, custom_data=["Daftar Peserta"], title=f"Distribusi Skor {label_aktif} ({sel_to_fokus})")
                fig_donut.update_traces(sort=False, direction="clockwise", textposition="inside", textinfo="percent+value", hovertemplate="<b>Rentang %{label}</b><br>Jumlah: %{value} (%{percent})<br><b>Daftar:</b>%{customdata[0]}<extra></extra>")
                fig_donut.add_annotation(text=f"<b>Rerata</b><br><span style='font-size:18px;color:#1473E6;'>{df_capai[col_aktif].mean():.2f}</span>", x=0.5, y=0.5, showarrow=False, font=dict(size=12, color="#374151"))
                st.plotly_chart(terapkan_gaya_plotly(fig_donut, height=360, is_pie=True), use_container_width=True)
            with col_top_main:
                st.markdown(f"#### Lima Capaian Skor Tertinggi ({html.escape(label_aktif)})"); st.caption(f"Peringkat tertinggi pada cakupan **{sel_to_fokus}**.")
                render_tabel_tanpa_garis(buat_tabel_sorotan(df_capai, col_aktif, top_n=5), accent_cols=["Skor"], muted_cols=["No."])

        with st.container(border=True):
            st.markdown(f"#### Matriks Sebaran Skor ({'Skala 1-100' if is_skala_100 else 'Skala 50 UTBK'})"); matriks_rows = []
            daftar_matriks = [("total_utbk", "RATA-RATA KOMPOSIT")] + list(UTBK_LABELS.items()) if col_aktif == "total_utbk" else [(col_aktif, f"FOKUS AKTIF: {UTBK_LABELS[col_aktif]}")] + [(c, lbl) for c, lbl in UTBK_LABELS.items() if c != col_aktif]
            for col_db, lbl_sub in daftar_matriks:
                vc_sub = df_capai[col_db].apply(lambda v: kategorikan_skor(v, is_skala_100)).value_counts()
                row_m = {"Komponen Sub-tes": lbl_sub, "Rerata": round(float(df_capai[col_db].mean()), 2)}
                for kat in meta_skala["urutan"]:
                    jml_k = int(vc_sub.get(kat, 0))
                    row_m[kat] = f"{jml_k} ({(jml_k / len(df_capai) * 100.0):.0f}%)" if (jml_k > 0 and len(df_capai) > 0) else "-"
                matriks_rows.append(row_m)
            render_tabel_tanpa_garis(pd.DataFrame(matriks_rows), right_cols=["Rerata"] + meta_skala["urutan"], accent_cols=["Rerata"])

        st.markdown("### Rincian Evaluasi Per Sub-tes (8 Komponen UTBK)"); st.caption("Distribusi kategori skor beserta lima peserta dengan capaian tertinggi pada masing-masing sub-tes.")
        sub_items = list(UTBK_LABELS.items()) if col_aktif == "total_utbk" else [(col_aktif, UTBK_LABELS[col_aktif])] + [(c, lbl) for c, lbl in UTBK_LABELS.items() if c != col_aktif]
        for idx_pair in range(0, len(sub_items), 2):
            cols_pair = st.columns(2)
            for offset in range(2):
                if idx_pair + offset >= len(sub_items): break
                col_db, label_sub = sub_items[idx_pair + offset]
                with cols_pair[offset]:
                    with st.container(border=True):
                        badge_txt = f"FOKUS DIPILIH: {UTBK_SHORT_LABELS[col_db]}" if col_db == col_aktif else f"Sub-tes {idx_pair + offset + 1} dari {len(sub_items)}"
                        st.markdown(f"<span class='subtest-badge'>{html.escape(badge_txt)}</span>", unsafe_allow_html=True)
                        st.markdown(f"**{label_sub}**"); st.caption(f"{UTBK_PLAIN_DESCRIPTIONS[col_db]} | Rerata: **{float(df_capai[col_db].mean()):.2f}** | Tertinggi: **{float(df_capai[col_db].max()):g}**")
                        df_pie_s = susun_data_pie_dengan_siswa(df_capai, col_db, is_skala_100)
                        fig_sub = px.pie(df_pie_s[df_pie_s["Jumlah"] > 0].reset_index(drop=True), names="Kategori Skor", values="Jumlah", hole=0.52, color="Kategori Skor", color_discrete_map=meta_skala["warna"], category_orders={"Kategori Skor": meta_skala["urutan"]}, custom_data=["Daftar Peserta"])
                        fig_sub.update_traces(sort=False, direction="clockwise", textposition="inside", textinfo="percent+value", hovertemplate="<b>%{label}</b><br>Jumlah: %{value} (%{percent})<br><b>Daftar:</b>%{customdata[0]}<extra></extra>")
                        fig_sub.update_layout(margin=dict(t=12, b=12, l=10, r=10))
                        st.plotly_chart(terapkan_gaya_plotly(fig_sub, height=245, is_pie=True), use_container_width=True)
                        render_tabel_tanpa_garis(buat_tabel_sorotan(df_capai, col_db, top_n=5), accent_cols=["Skor"], muted_cols=["No."])

        render_bagian_peringkat_semua_to(df_all, filtered_df, col_aktif, label_aktif)

        st.markdown(clean_html("""<div class="adobe-section-center"><div class="adobe-section-title" style="font-size:1.45rem;">Mengapa Evaluasi Berbasis 8 Sub-tes Terintegrasi</div><div class="adobe-section-sub">Pendekatan pelaporan presisi untuk mengawal kesiapan seleksi masuk perguruan tinggi negeri.</div></div>"""), unsafe_allow_html=True)
        w1, w2, w3 = st.columns(3)
        for col_w, num_w, title_w, desc_w in [(w1, "01", "Filter Sub-tes Menyeluruh", "Setiap grafik, peringkat, PDF, dan analisis AI dapat difokuskan langsung pada salah satu dari delapan sub-tes."), (w2, "02", "Penyetaraan Skala 1-100", "Mendukung konversi instan skor UTBK (0-1000) ke skala nilai 1-100 agar mudah dibandingkan dengan standar rapor sekolah."), (w3, "03", "Rekomendasi Berbasis AI", "Menggabungkan lima model analisis paralel untuk menyusun strategi perbaikan skor yang terukur dan siap diunduh dalam format PDF.")]:
            with col_w: st.markdown(clean_html(f"""<div class="why-pillar-box"><div class="why-pillar-badge">{num_w}</div><div class="why-pillar-title">{title_w}</div><div class="why-pillar-desc">{desc_w}</div></div>"""), unsafe_allow_html=True)

    elif active_nav == "tren":
        render_zone_legend_bar(is_skala_100); urutan_to = urutkan_seri_to(filtered_df)
        if len(urutan_to) >= 2:
            m_awal, m_akhir = float(filtered_df[filtered_df["nama_to"] == urutan_to[0]][col_aktif].mean()), float(filtered_df[filtered_df["nama_to"] == urutan_to[-1]][col_aktif].mean()); delta_tot = m_akhir - m_awal
            if delta_tot > 0: st.markdown(f"<div class='plain-verdict-box plain-verdict-good'><strong>Progres Positif ({html.escape(label_aktif)}):</strong> Rerata skor meningkat sebesar <strong>+{delta_tot:.2f} poin</strong> dari <strong>{html.escape(urutan_to[0])}</strong> ({m_awal:.2f}) menuju <strong>{html.escape(urutan_to[-1])}</strong> ({m_akhir:.2f}).</div>", unsafe_allow_html=True)
            elif delta_tot < 0: st.markdown(f"<div class='plain-verdict-box plain-verdict-warn'><strong>Evaluasi Penurunan ({html.escape(label_aktif)}):</strong> Rerata skor turun sebesar <strong>{delta_tot:.2f} poin</strong> dari <strong>{html.escape(urutan_to[0])}</strong> ({m_awal:.2f}) ke <strong>{html.escape(urutan_to[-1])}</strong> ({m_akhir:.2f}).</div>", unsafe_allow_html=True)
            else: st.markdown(f"<div class='plain-verdict-box'>Rerata skor {html.escape(label_aktif)} cenderung stabil pada angka <strong>{m_akhir:.2f}</strong> antara {html.escape(urutan_to[0])} hingga {html.escape(urutan_to[-1])}.</div>", unsafe_allow_html=True)
        else: st.markdown("<div class='plain-verdict-box'>Saat ini baru tersedia satu seri Try Out pada pilihan filter aktif. Tren longitudinal akan tampil apabila terdapat minimal dua seri Try Out.</div>", unsafe_allow_html=True)
        is_individu = sel_siswa != "Semua Siswa" or filtered_df["nama"].nunique() == 1
        with st.container(border=True): st.markdown(f"#### Grafik Tren Rerata: {html.escape(label_aktif)}"); st.caption("Garis putus-putus hijau merepresentasikan target skor yang ditetapkan."); st.plotly_chart(buat_grafik_tren_to(filtered_df, col_aktif, label_aktif, target_skor, mode_skala, is_individu, is_skala_100), use_container_width=True)
        with st.container(border=True): st.markdown("#### Dinamika Perkembangan 8 Sub-tes (Termasuk LBI 1 dan LBI 2)"); st.caption("Garis sub-tes yang sedang difilter ditampilkan paling tebal."); st.plotly_chart(buat_grafik_tren_8_subtes(filtered_df, col_aktif, mode_skala, is_skala_100), use_container_width=True)
        with st.container(border=True):
            st.markdown("#### Rekapitulasi Statistik per Seri Try Out"); rows_seri, prev_mean = [], None
            col_rerata_lbl = f"Rerata ({UTBK_SHORT_LABELS.get(col_aktif, 'Komposit')})"
            for seri in urutan_to:
                sub_s = filtered_df[filtered_df["nama_to"] == seri]; m_val = float(sub_s[col_aktif].mean()); delta_str = "Dasar" if prev_mean is None else f"{(m_val - prev_mean):+.2f}"; prev_mean = m_val
                rows_seri.append({"Seri TO": seri, "Peserta": int(sub_s["nama"].nunique()), col_rerata_lbl: round(m_val, 2), "Selisih": delta_str, **{UTBK_SHORT_LABELS[c]: round(float(sub_s[c].mean()), 2 if is_skala_100 else 1) for c in SUB_UTBK_COLS}})
            render_tabel_tanpa_garis(pd.DataFrame(rows_seri), accent_cols=["Seri TO", col_rerata_lbl], right_cols=["Peserta", col_rerata_lbl, "Selisih", *[UTBK_SHORT_LABELS[c] for c in SUB_UTBK_COLS]])

    elif active_nav == "kuat_lemah":
        st.markdown(f"<div class='plain-verdict-box'><strong>Ringkasan Pemetaan Kompetensi ({'Skala 1-100' if is_skala_100 else 'Skala UTBK'}):</strong> Sub-tes tertinggi adalah <strong>{html.escape(UTBK_LABELS[col_terkuat])} ({sub_means[col_terkuat]:.2f})</strong>, sedangkan prioritas peningkatan adalah <strong>{html.escape(UTBK_LABELS[col_terlemah])} ({sub_means[col_terlemah]:.2f})</strong>. Fokus aktif: <strong>{html.escape(label_aktif)}</strong>.</div>", unsafe_allow_html=True)
        c_rad, c_bar = st.columns([1.0, 1.35])
        with c_rad:
            with st.container(border=True): st.markdown("#### Diagram Radar Keseimbangan 8 Sub-tes"); st.caption("Semakin luas cakupan area biru mendekati garis hijau, semakin merata penguasaan sub-tes."); st.plotly_chart(buat_grafik_radar_subtes(filtered_df, target_skor, is_skala_100), use_container_width=True)
        with c_bar:
            with st.container(border=True): st.markdown("#### Komparasi Rerata Keseluruhan vs TO Terakhir"); st.caption("Sub-tes yang difilter disorot hijau; garis hijau putus-putus menandai target skor."); st.plotly_chart(buat_grafik_bar_subtes(filtered_df, col_aktif, target_skor, is_skala_100), use_container_width=True)
        with st.container(border=True):
            st.markdown("#### Analisis Defisit dan Jarak Skor Sub-tes Terhadap Target"); urutan_to = urutkan_seri_to(filtered_df); to_awal, to_akhir = (urutan_to[0], urutan_to[-1]) if urutan_to else ("", ""); df_first, df_last = filtered_df[filtered_df["nama_to"] == to_awal], filtered_df[filtered_df["nama_to"] == to_akhir]; rows_gap = []
            items_gap = [(col_aktif, f"FOKUS: {UTBK_LABELS[col_aktif]}")] + [(c, l) for c, l in UTBK_LABELS.items() if c != col_aktif] if col_aktif != "total_utbk" else list(UTBK_LABELS.items())
            for col_db, lbl_sub in items_gap:
                v_aw, v_ak, v_al = float(df_first[col_db].mean()), float(df_last[col_db].mean()), float(filtered_df[col_db].mean()); gap_v = v_ak - target_skor
                rows_gap.append({"Komponen Sub-tes": lbl_sub, f"TO Awal ({to_awal})": round(v_aw, 2), f"TO Akhir ({to_akhir})": round(v_ak, 2), "Selisih Tren": f"{(v_ak - v_aw):+.2f}", "Rerata Total": round(v_al, 2), "Status Target": "Memenuhi Target" if gap_v >= 0 else f"Defisit {abs(gap_v):.2f} poin"})
            render_tabel_tanpa_garis(pd.DataFrame(rows_gap), accent_cols=["Komponen Sub-tes", f"TO Akhir ({to_akhir})"], right_cols=[f"TO Awal ({to_awal})", f"TO Akhir ({to_akhir})", "Selisih Tren", "Rerata Total"])
        c_dist, c_rank = st.columns([1.0, 1.3])
        with c_dist:
            with st.container(border=True):
                mode_pie = st.selectbox("Kategori Diagram Lingkaran", [f"Distribusi Interval Skor ({label_aktif})", "Proporsi Kontribusi 8 Sub-tes"])
                st.plotly_chart(buat_grafik_distribusi_kategori(filtered_df, col_aktif, is_skala_100) if "Distribusi" in mode_pie else buat_grafik_pie_subtes(filtered_df), use_container_width=True)
        with c_rank:
            with st.container(border=True):
                st.markdown(f"#### Peringkat dan Progres Peserta ({html.escape(label_aktif)})"); order_map, rank_rows = {str(s): i for i, s in enumerate(urutan_to)}, []
                for (_, nama_v), grp_s in filtered_df.groupby(["nis", "nama"]):
                    gs = grp_s.assign(_o=grp_s["nama_to"].astype(str).map(lambda x: order_map.get(x, 999))).sort_values("_o"); v_s, v_e = float(gs.iloc[0][col_aktif]), float(gs.iloc[-1][col_aktif])
                    rank_rows.append({"Nama Peserta": nama_v, "Jumlah TO": int(len(gs)), "Rerata": round(float(gs[col_aktif].mean()), 2), "Tertinggi": round(float(gs[col_aktif].max()), 2), "TO Terakhir": round(v_e, 2), "Progres": f"{(v_e - v_s):+.2f}"})
                df_rank = pd.DataFrame(rank_rows).sort_values("Rerata", ascending=False).reset_index(drop=True); df_rank.insert(0, "Peringkat", range(1, len(df_rank) + 1))
                render_tabel_tanpa_garis(df_rank, accent_cols=["Nama Peserta", "Rerata"], right_cols=["Peringkat", "Jumlah TO", "Rerata", "Tertinggi", "TO Terakhir", "Progres"])

    elif active_nav == "ai":
        all_keys = get_all_gemini_api_keys()
        st.markdown(f"### Konsultan Analisis Akademik AI — Fokus: {html.escape(label_aktif)}")
        st.caption(f"Skala aktif: **{'Penyetaraan 1-100' if is_skala_100 else 'Skala UTBK 0-1000'}**. Sistem menjalankan 5 jalur analisis kecerdasan buatan secara paralel.")
        if "pending_ai_prompt" in st.session_state: st.session_state["input_pertanyaan_ai"] = st.session_state.pop("pending_ai_prompt"); st.session_state["trigger_ai_now"] = True
        daftar_model, err_model = get_daftar_model_gemini_tersedia()
        if err_model and not all_keys: st.warning(err_model)

        st.markdown("**Topik Kajian Cepat (Satu Klik):**")
        qp1, qp2, qp3 = st.columns(3)
        if qp1.button("Prioritas Materi Belajar Pekan Ini", use_container_width=True): st.session_state["pending_ai_prompt"] = f"Berdasarkan data skor fokus {label_aktif}, rumuskan tiga prioritas pembelajaran paling berdampak untuk pekan ini beserta alasan kuantitatifnya."; st.rerun()
        if qp2.button("Evaluasi Menyeluruh bagi Orang Tua & Peserta", use_container_width=True): st.session_state["pending_ai_prompt"] = f"Sajikan evaluasi capaian fokus {label_aktif} ini secara objektif, runtut, dan komunikatif bagi orang tua serta peserta, mencakup posisi terhadap target."; st.rerun()
        if qp3.button("Identifikasi Sub-tes Pengungkit Skor Tercepat", use_container_width=True): st.session_state["pending_ai_prompt"] = "Dari delapan sub-tes UTBK yang diujikan, identifikasikan komponen mana yang paling potensial ditingkatkan dalam jangka pendek untuk mendongkrak rerata komposit."; st.rerun()

        col_q, col_m = st.columns([2.2, 1.0])
        pertanyaan_ai = col_q.text_input("Fokus Pertanyaan Kajian (Kosongkan untuk Laporan Evaluasi Standar)", placeholder="Contoh: Analisis kelayakan skor terhadap target beserta strategi peningkatannya", key="input_pertanyaan_ai")
        model_pilihan = col_m.selectbox("Model Prioritas Analisis Mendalam", options=daftar_model, index=0)

        b1, b2, _ = st.columns([1.3, 1.2, 1.1])
        klik_cepat, klik_paksa = b1.button("Jalankan Analisis 5 Model AI", type="primary", use_container_width=True), b2.button("Perbarui Analisis Baru", use_container_width=True)
        auto_triggered = bool(st.session_state.pop("trigger_ai_now", False))
        status_box, box_fast, box_deep, box_slides = st.empty(), st.empty(), st.empty(), st.empty()

        def _render_5_model_cards(resps: list[dict], is_running: bool = False) -> None:
            resp_fast, resp_deep, resp_compares = next((r for r in resps if r.get("slot_type") == "fast"), None), next((r for r in resps if r.get("slot_type") == "deep"), None), [r for r in resps if r.get("slot_type") == "compare"]
            with box_fast.container(border=True):
                if resp_fast: st.markdown(f"#### 1. Ringkasan Eksekutif (Respons Tercepat) <span style='font-size:0.78rem;color:#1473E6;font-weight:600;'>({html.escape(str(resp_fast.get('model', '-')))} | {resp_fast.get('elapsed_sec')} detik)</span>", unsafe_allow_html=True); st.markdown(resp_fast.get("text", ""))
                elif is_running: st.info("Menyusun Ringkasan Eksekutif...")
            with box_deep.container(border=True):
                if resp_deep: st.markdown(f"#### 2. Analisis Akademik Komprehensif & Rencana Belajar <span style='font-size:0.78rem;color:#059669;font-weight:600;'>({html.escape(str(resp_deep.get('model', '-')))} | {resp_deep.get('elapsed_sec')} detik)</span>", unsafe_allow_html=True); st.markdown(resp_deep.get("text", ""))
                elif is_running: st.info("Menyusun Analisis Akademik Komprehensif dengan model terbaik...")
            with box_slides.container(border=True):
                st.markdown(f"#### 3. Perbandingan Perspektif Tambahan ({len(resp_compares)}/3 Model)")
                if not resp_compares: st.info("Menyiapkan tiga perspektif pembanding tambahan..." if is_running else "Tidak terdapat perspektif pembanding tambahan pada sesi ini.")
                else:
                    slide_tabs = st.tabs([f"Perspektif {i + 1} - {r.get('model')} ({r.get('elapsed_sec')}s)" for i, r in enumerate(resp_compares)])
                    for i, s_tab in enumerate(slide_tabs):
                        with s_tab: st.caption(f"Fokus Kajian: **{resp_compares[i].get('slot_label', '-')}** | Durasi Proses: **{resp_compares[i].get('elapsed_sec')} detik**"); st.markdown(resp_compares[i].get("text", ""))

        if klik_cepat or klik_paksa or auto_triggered:
            status_box.info("Memproses analisis paralel menggunakan 5 model AI (0/5 selesai)..."); _render_5_model_cards([], is_running=True)

            def _on_worker_done(partial_resps: list[dict], total_w: int, elapsed_now: float) -> None:
                done_cnt = len(partial_resps)
                if done_cnt < total_w: status_box.info(f"Progres pemrosesan paralel: **{done_cnt}/{total_w}** model selesai ({elapsed_now} detik)...")
                _render_5_model_cards(partial_resps, is_running=(done_cnt < total_w))

            st.session_state["last_ai_result"] = generate_analisis_gemini_parallel(filtered_df, UTBK_LABELS, sel_siswa, sel_kategori, target_skor, pertanyaan_ai, model_pilihan, not bool(pertanyaan_ai.strip()), bool(klik_paksa), _on_worker_done, col_aktif, label_aktif, is_skala_100)

        hasil_tampil = st.session_state.get("last_ai_result")
        if hasil_tampil:
            if not hasil_tampil.get("ok"): box_fast.empty(); box_deep.empty(); box_slides.empty(); status_box.error(hasil_tampil.get("error", "Terjadi kendala saat memanggil layanan Gemini AI."))
            else:
                resps, dur_tot = hasil_tampil.get("responses", []), hasil_tampil.get("total_elapsed_sec", 0.0)
                if hasil_tampil.get("from_cache"): status_box.markdown(f'<div class="ai-memory-badge">Dimuat Instan dari Memori ({dur_tot} detik) | Diarsipkan: {html.escape(str(hasil_tampil.get("created_at", "-")))}</div>', unsafe_allow_html=True)
                else: status_box.markdown(f'<div class="ai-speed-badge">Selesai menyusun {len(resps)}/{hasil_tampil.get("total_workers", 5)} analisis dalam {dur_tot} detik.</div>', unsafe_allow_html=True)
                _render_5_model_cards(resps, is_running=False)

        with st.expander("Arsip Riwayat Analisis AI Tersimpan", expanded=False):
            riwayat_list = ambil_riwayat_memori_ai(limit=12)
            if not riwayat_list: st.caption("Belum terdapat arsip analisis AI yang tersimpan.")
            else:
                for idx_h, item_h in enumerate(riwayat_list):
                    st.markdown(f"**{idx_h + 1}. {html.escape(item_h['subjek'])}** — _{html.escape(item_h['pertanyaan'] or '[Laporan Evaluasi Standar]')}_ (`{item_h['created_at']}`)")
                    st.markdown(next((r for r in item_h["responses"] if r.get("slot_type") == "deep"), item_h["responses"][0]).get("text", ""))
                    if idx_h < len(riwayat_list) - 1: st.divider()

    elif active_nav == "unduh":
        st.markdown(f"#### Rekapitulasi Data Nilai & Ekspor Dokumen Resmi ({html.escape(label_aktif)})")
        st.caption(f"Skala aktif: **{'Penyetaraan 1-100' if is_skala_100 else 'Skala UTBK 0-1000'}**. Unduh rincian dalam format Excel (.xlsx) atau Laporan Resmi PDF.")
        urutan_to = urutkan_seri_to(filtered_df); opsi_pdf_to, saved_fokus = ["Semua Seri TO"] + urutan_to, st.session_state.get("sel_to_fokus_dash", "Semua Seri TO")
        sel_to_pdf = st.selectbox("Cakupan Seri TO untuk Laporan PDF", opsi_pdf_to, index=opsi_pdf_to.index(saved_fokus) if saved_fokus in opsi_pdf_to else 0)
        df_disp = filtered_df.sort_values([col_aktif, "nama"], ascending=[False, True]).reset_index(drop=True)
        df_tabel = df_disp[["nis", "nama", "kategori", "nama_to", *SUB_UTBK_COLS, "total_utbk"]].copy()
        df_tabel.columns = ["NIS", "Nama Peserta", "Kelompok", "Seri TO", *[UTBK_SHORT_LABELS[c] for c in SUB_UTBK_COLS], "Komposit"]
        col_accent_tbl = UTBK_SHORT_LABELS[col_aktif] if col_aktif != "total_utbk" else "Komposit"

        c_dl1, c_dl2 = st.columns(2)
        with c_dl1:
            buf_xlsx = io.BytesIO()
            with pd.ExcelWriter(buf_xlsx, engine="openpyxl") as writer: df_tabel.to_excel(writer, index=False, sheet_name="Rekap_Nilai_UTBK")
            buf_xlsx.seek(0)
            st.download_button("Unduh Data Rekap Excel (.xlsx)", buf_xlsx.getvalue(), f"Rekap_UTBK_{sel_siswa.replace(' ', '_')}_{date.today()}.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
        with c_dl2:
            last_ai = st.session_state.get("last_ai_result")
            ringkasan_ai_pdf = str(next((r for r in last_ai["responses"] if r.get("slot_type") == "deep"), last_ai["responses"][0]).get("text", "")) if (last_ai and last_ai.get("ok") and last_ai.get("responses")) else ""
            st.download_button("Unduh Laporan Evaluasi Resmi (.pdf)", generate_laporan_utbk_pdf(filtered_df, sel_siswa, sel_kategori, target_skor, ringkasan_ai_pdf, sel_to_pdf, col_aktif, label_aktif, is_skala_100), f"Laporan_UTBK_{sel_siswa.replace(' ', '_')}_{date.today()}.pdf", "application/pdf", type="primary", use_container_width=True)

        st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
        with st.container(border=True): render_tabel_tanpa_garis(df_tabel, accent_cols=["Nama Peserta", col_accent_tbl], muted_cols=["NIS"], right_cols=[*[UTBK_SHORT_LABELS[c] for c in SUB_UTBK_COLS], "Komposit"], max_height_px=460)

    render_adobe_footer(df_all)


def render_admin_page(df_all: pd.DataFrame) -> None:
    st.markdown(clean_html("""<div class="adobe-hero" style="padding:2rem 2.4rem;"><div class="hero-mountain-back"></div><div class="hero-mountain-front"></div><div class="hero-content"><div class="adobe-hero-eyebrow">Panel Pengelola Sistem</div><div class="adobe-hero-title" style="font-size:1.85rem;">Administrasi Basis Data &amp; Konfigurasi</div><div class="adobe-hero-sub" style="margin-bottom:0;">Impor berkas Excel/CSV, sinkronisasi Google Sheets, pembaruan Top 10 PTN &amp; berita, serta manajemen API Gemini dan akun pengguna.</div></div></div>"""), unsafe_allow_html=True)
    adm_t1, adm_t2, adm_t3, adm_t4, adm_t5, adm_t6 = st.tabs(["Impor Data (Excel / CSV)", "Sinkronisasi Google Sheets", "Input & Audit Data (8 Sub-tes)", "Referensi PTN & Berita", "Konfigurasi API & Memori AI", "Manajemen Pengguna"])

    with adm_t1:
        st.markdown("#### Unggah Berkas Nilai Try Out (.xlsx / .csv)"); st.caption("Mendukung format **Multi-Sheet per Peserta** maupun **Tabel Datar** dengan 8 sub-tes (`PU, PK, PPU, PBM, LBI 1, LBI 2, LBE, PM`).")
        st.download_button("Unduh Templat Excel Standar (8 Sub-tes)", generate_template_excel_bytes(), "Template_Nilai_UTBK_8Subtes.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        uploaded_file = st.file_uploader("Pilih berkas Excel atau CSV", type=["xlsx", "xls", "csv"])
        if uploaded_file is not None:
            raw_b, sheet_pilihan = uploaded_file.getvalue(), None
            if not uploaded_file.name.lower().endswith(".csv"):
                try:
                    xl_tmp = pd.ExcelFile(io.BytesIO(raw_b))
                    if len(xl_tmp.sheet_names) > 1: sheet_pilihan = st.selectbox("Pilih Lembar Kerja (Apabila format Tabel Datar)", xl_tmp.sheet_names)
                except Exception: pass
            df_parsed, err_p, fmt_p, catatan_dbl = parse_bytes_spreadsheet(raw_b, uploaded_file.name, existing_df=df_all, sheet_pilihan=sheet_pilihan)
            if err_p or df_parsed is None: st.error(err_p)
            else:
                st.success(f"Terdeteksi format **{fmt_p}** — siap mengimpor **{len(df_parsed)}** baris data.")
                for note_d in catatan_dbl: st.warning(note_d)
                st.dataframe(df_parsed.head(20), use_container_width=True)
                mode_imp = st.radio("Metode Penyimpanan", ["Perbarui jika NIS / Nama + Seri TO sudah ada (Upsert)", "Lewati jika sudah ada (Skip)"])
                if st.button("Simpan ke Basis Data", type="primary"):
                    ins, upd, skp = simpan_batch_nilai_to(df_parsed, mode_imp)
                    st.success(f"Proses selesai: **{ins}** entri baru, **{upd}** diperbarui, **{skp}** dilewati."); st.rerun()

    with adm_t2:
        st.markdown("#### Sinkronisasi Otomatis Google Sheets / Google Drive")
        with st.form("form_gsheet_sync"):
            in_url = st.text_input("Tautan Google Sheets / Drive (Akses Publik Viewer)", value=get_setting("gsheet_sync_url", ""), placeholder="https://docs.google.com/spreadsheets/d/...")
            c_s1, c_s2 = st.columns(2)
            in_en, in_cd = c_s1.checkbox("Aktifkan Sinkronisasi Otomatis", value=get_setting("gsheet_sync_enabled", "0") == "1"), c_s2.number_input("Interval Pemeriksaan (detik)", 5, 3600, int(get_setting("gsheet_sync_cooldown", "20") or "20"))
            if st.form_submit_button("Simpan Pengaturan Sinkronisasi", type="primary"): set_setting("gsheet_sync_url", in_url.strip()); set_setting("gsheet_sync_enabled", "1" if in_en else "0"); set_setting("gsheet_sync_cooldown", str(int(in_cd))); st.success("Pengaturan sinkronisasi berhasil disimpan.")
        if st.button("Sinkronkan Sekarang (Tarik Data Manual)", use_container_width=True):
            with st.spinner("Mengunduh pembaruan data dari Google Sheets..."): res_sync = jalankan_sinkronisasi_link(force=True)
            if res_sync.get("ok"): st.success(res_sync.get("msg", "Berhasil.")); st.rerun()
            else: st.error(res_sync.get("msg", "Gagal melakukan sinkronisasi."))
        st.caption(f"Waktu sinkronisasi terakhir: **{get_setting('gsheet_last_sync_time', '-')}** | Status: **{get_setting('gsheet_last_status', '-')}**")

    with adm_t3:
        st.markdown("#### Input Rekaman Nilai Try Out Baru (8 Sub-tes)")
        with st.form("form_input_manual"):
            m1, m2, m3, m4, m5 = st.columns([1, 1.4, 1, 1, 1])
            in_nis, in_nama, in_kat, in_to, in_tgl = m1.text_input("NIS / ID", placeholder="SISWA-01"), m2.text_input("Nama Peserta", placeholder="Nama Lengkap"), m3.text_input("Kelompok", value="Internal"), m4.text_input("Seri TO", placeholder="TO 1"), m5.date_input("Tanggal", value=date.today())
            sc1, sc2 = st.columns(4), st.columns(4)
            vals_in = [sc1[0].number_input("PU", 0.0, 1000.0, 0.0, 1.0), sc1[1].number_input("PK", 0.0, 1000.0, 0.0, 1.0), sc1[2].number_input("PPU", 0.0, 1000.0, 0.0, 1.0), sc1[3].number_input("PBM", 0.0, 1000.0, 0.0, 1.0), sc2[0].number_input("LBI 1", 0.0, 1000.0, 0.0, 1.0), sc2[1].number_input("LBI 2", 0.0, 1000.0, 0.0, 1.0), sc2[2].number_input("LBE", 0.0, 1000.0, 0.0, 1.0), sc2[3].number_input("PM", 0.0, 1000.0, 0.0, 1.0)]
            if st.form_submit_button("Simpan Rekaman Nilai", type="primary"):
                if not in_nis.strip() or not in_nama.strip() or not in_to.strip(): st.error("NIS, Nama Peserta, dan Seri TO wajib diisi.")
                else:
                    tot_8 = _hitung_rata_utbk_akurat(vals_in, 0.0)
                    simpan_batch_nilai_to(pd.DataFrame([{"nis": in_nis.strip(), "nama": in_nama.strip(), "kategori": in_kat.strip() or "Internal", "nama_to": in_to.strip(), "tanggal": str(in_tgl), **{c: vals_in[i] for i, c in enumerate(SUB_UTBK_COLS)}, "total_utbk": tot_8}]), "Perbarui jika NIS / Nama + Seri TO sudah ada (Upsert)")
                    st.success(f"Data **{in_nama}** ({in_to}) berhasil disimpan dengan skor komposit **{tot_8:.2f}**."); st.rerun()

        st.markdown("---"); st.markdown("#### Audit & Pembersihan Entri Ganda pada Basis Data")
        df_dbl, ids_del = deteksi_data_double_db(df_all)
        if df_dbl.empty: st.success("Integritas basis data terjaga: tidak ditemukan entri ganda.")
        else:
            st.warning(f"Terdeteksi **{len(ids_del)}** baris data duplikat."); st.dataframe(df_dbl, use_container_width=True)
            if st.button("Hapus Seluruh Entri Duplikat Secara Otomatis", type="primary"):
                with get_connection() as conn: conn.execute(f"DELETE FROM nilai_to WHERE id IN ({','.join(['?']*len(ids_del))})", ids_del); conn.commit()
                invalidate_data_cache(); st.success(f"Berhasil menghapus {len(ids_del)} entri duplikat."); st.rerun()

        st.markdown("---"); st.markdown("#### Penghapusan Rekaman Tertentu")
        if not df_all.empty:
            pilihan_del = st.multiselect("Pilih rekaman data yang akan dihapus", [f"ID {r['id']} | {r['nama']} ({r['nis']}) - {r['nama_to']} [{r['total_utbk']:.2f}]" for _, r in df_all.iterrows()])
            if pilihan_del and st.button("Hapus Rekaman Terpilih"):
                del_ids = [int(item.split("|")[0].replace("ID", "").strip()) for item in pilihan_del]
                with get_connection() as conn: conn.execute(f"DELETE FROM nilai_to WHERE id IN ({','.join(['?']*len(del_ids))})", del_ids); conn.commit()
                invalidate_data_cache(); st.success(f"{len(del_ids)} rekaman berhasil dihapus."); st.rerun()

    with adm_t4:
        st.markdown("#### Pembaruan Dinamis Top 10 PTN Indonesia & Cache Berita SNBP/UTBK"); st.caption("Sunting daftar Top 10 PTN di sini atau hubungkan tautan URL CSV/JSON eksternal agar terbarui otomatis.")
        ptn_now, sumber_now = get_top10_ptn_dinamis(); st.info(f"Sumber aktif saat ini: **{sumber_now}**")
        with st.form("form_ptn_sync_url"):
            in_ptn_url = st.text_input("Tautan Sinkronisasi Otomatis Top 10 PTN (Opsional - URL JSON atau CSV Publik)", value=get_setting("ptn_sync_url", ""), placeholder="https://.../top10_ptn.csv")
            if st.form_submit_button("Simpan Tautan Sinkronisasi PTN", type="primary"): set_setting("ptn_sync_url", in_ptn_url.strip()); _fetch_ptn_from_url_cached.clear(); st.success("Tautan sinkronisasi PTN berhasil disimpan."); st.rerun()
        df_ptn_edit = st.data_editor(pd.DataFrame(ptn_now), use_container_width=True, num_rows="dynamic", key="editor_top10_ptn")
        c_p1, c_p2, c_p3 = st.columns(3)
        if c_p1.button("Simpan Perubahan Tabel PTN", type="primary", use_container_width=True): set_setting("ptn_custom_json", json.dumps(df_ptn_edit.to_dict(orient="records"), ensure_ascii=False)); st.success("Daftar Top 10 PTN berhasil diperbarui."); st.rerun()
        if c_p2.button("Reset ke Daftar Default (QS WUR 2027)", use_container_width=True): set_setting("ptn_custom_json", ""); set_setting("ptn_sync_url", ""); _fetch_ptn_from_url_cached.clear(); st.success("Dikembalikan ke acuan QS WUR 2027 terbaru."); st.rerun()
        if c_p3.button("Segarkan Berita SNBP/UTBK Live", use_container_width=True): st.session_state.pop("live_news_cache", None); st.success("Cache berita SNBP/UTBK telah disegarkan.")

    with adm_t5:
        st.markdown("#### Konfigurasi 3 Slot Kunci API Gemini (Rotasi Paralel)")
        with st.form("form_api_keys"):
            k1, k2, k3 = st.text_input("Kunci API Utama (Slot 1)", value=get_setting("gemini_api_key", ""), type="password"), st.text_input("Kunci API Cadangan 1 (Slot 2 - Opsional)", value=get_setting("gemini_api_key_2", ""), type="password"), st.text_input("Kunci API Cadangan 2 (Slot 3 - Opsional)", value=get_setting("gemini_api_key_3", ""), type="password")
            if st.form_submit_button("Simpan Konfigurasi API", type="primary"): set_setting("gemini_api_key", k1.strip()); set_setting("gemini_api_key_2", k2.strip()); set_setting("gemini_api_key_3", k3.strip()); _fetch_daftar_model_cached.clear(); st.success("Konfigurasi Kunci API berhasil diperbarui."); st.rerun()
        if st.button("Kosongkan Seluruh Memori Cache AI"): hapus_semua_memori_ai(); st.success("Seluruh cache memori analisis AI telah dikosongkan.")

    with adm_t6:
        st.markdown("#### Daftar Pengguna & Pengelolaan Hak Akses")
        with get_connection() as conn: st.dataframe(pd.read_sql_query("SELECT email, role FROM users ORDER BY role ASC, email ASC", conn), use_container_width=True)
        with st.form("form_kelola_user"):
            u_email, u_pass, u_role = st.text_input("Nama Pengguna / Email"), st.text_input("Kata Sandi Baru", type="password"), st.selectbox("Peran Akses", ["admin", "pelihat"])
            if st.form_submit_button("Simpan Akun Pengguna", type="primary"):
                if not u_email.strip() or not u_pass.strip(): st.error("Nama pengguna dan kata sandi wajib diisi.")
                else:
                    with get_connection() as conn: conn.execute("INSERT INTO users (email, password, role) VALUES (?, ?, ?) ON CONFLICT(email) DO UPDATE SET password=excluded.password, role=excluded.role", (u_email.strip().lower(), hash_password(u_pass), u_role)); conn.commit()
                    st.success(f"Akun **{u_email.strip().lower()}** berhasil disimpan."); st.rerun()


# ==============================================================================
# 11. ENTRY POINT APLIKASI UTAMA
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
    if is_admin and st.session_state.get("active_page_mode") == "admin": render_admin_page(df_all)
    else: render_dashboard_page(df_all)


if __name__ == "__main__":
    main()
