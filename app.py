import streamlit as st
import sqlite3
import hashlib
import uuid
import re
import io
import html
import math
import time
import requests
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, date

# ==========================================
# KONFIGURASI HALAMAN & GAYA VISUAL
# ==========================================
st.set_page_config(
    page_title="Sistem Monitoring & Evaluasi Nilai Try Out UTBK",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

DB_PATH = "nilai_to.db"

SUB_UTBK_COLS = [
    "utbk_pu", "utbk_pk", "utbk_ppu", "utbk_pbm",
    "utbk_lit_indo", "utbk_lit_ing", "utbk_pm"
]

utbk_labels = {
    "utbk_pu": "Penalaran Umum (PU)",
    "utbk_pk": "Pengetahuan Kuantitatif (PK)",
    "utbk_ppu": "Pengetahuan & Pemahaman Umum (PPU)",
    "utbk_pbm": "Pemahaman Bacaan & Menulis (PBM)",
    "utbk_lit_indo": "Literasi Bahasa Indonesia",
    "utbk_lit_ing": "Literasi Bahasa Inggris",
    "utbk_pm": "Penalaran Matematika (PM)"
}

utbk_short_labels = {
    "utbk_pu": "PU",
    "utbk_pk": "PK",
    "utbk_ppu": "PPU",
    "utbk_pbm": "PBM",
    "utbk_lit_indo": "Lit. Indo",
    "utbk_lit_ing": "Lit. Ing",
    "utbk_pm": "PM"
}

PALET_GARIS_HARMONIS = [
    "#0284C7", "#059669", "#D97706", "#7C3AED",
    "#E11D48", "#0D9488", "#2563EB"
]

st.markdown("""
<style>
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.5rem;
        max-width: 1380px;
    }
    .dashboard-header {
        background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
        padding: 1.35rem 1.65rem;
        border-radius: 14px;
        margin-bottom: 1.25rem;
        color: #FFFFFF;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.08);
    }
    .dashboard-title {
        font-size: 1.48rem;
        font-weight: 800;
        margin: 0;
        color: #FFFFFF;
        letter-spacing: -0.01em;
    }
    .dashboard-subtitle {
        font-size: 0.9rem;
        color: #CBD5E1;
        margin: 0.35rem 0 0 0;
    }
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 1rem 1.15rem;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.03);
        height: 100%;
    }
    .kpi-label {
        font-size: 0.78rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #64748B;
        margin-bottom: 0.35rem;
    }
    .kpi-value {
        font-size: 1.68rem;
        font-weight: 800;
        line-height: 1.15;
        margin-bottom: 0.3rem;
    }
    .kpi-sub {
        font-size: 0.8rem;
        font-weight: 600;
        color: #475569;
    }
    .target-progress-wrap {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 1rem 1.2rem;
    }
    .target-progress-track {
        width: 100%;
        height: 12px;
        background: #F1F5F9;
        border-radius: 999px;
        overflow: hidden;
        margin: 0.55rem 0 0.45rem 0;
    }
    .target-progress-fill {
        height: 100%;
        border-radius: 999px;
        transition: width 0.35s ease;
    }
    .formula-card {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #0284C7;
        border-radius: 10px;
        padding: 0.75rem 1rem 0.35rem 1rem;
        margin-bottom: 0.35rem;
    }
    .formula-title {
        font-size: 0.88rem;
        font-weight: 700;
        color: #0F172A;
    }
    .formula-subst {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 0.55rem 0.85rem;
        font-size: 0.82rem;
        color: #334155;
        margin-bottom: 0.5rem;
    }
    .clean-table-wrap {
        width: 100%;
        overflow-x: auto;
        border-radius: 10px;
        background: #FFFFFF;
    }
    table.clean-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.84rem;
        color: #1E293B;
    }
    table.clean-table thead th {
        background: #F8FAFC;
        color: #475569;
        font-weight: 700;
        text-transform: uppercase;
        font-size: 0.74rem;
        letter-spacing: 0.03em;
        padding: 0.68rem 0.8rem;
        border-bottom: 1px solid #E2E8F0;
        white-space: nowrap;
    }
    table.clean-table tbody td {
        padding: 0.62rem 0.8rem;
        border-bottom: 1px solid #F1F5F9;
        white-space: nowrap;
    }
    table.clean-table tbody tr:hover {
        background: #F8FAFC;
    }
    .zona-legend {
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
        align-items: center;
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 0.6rem 1rem;
        margin-bottom: 0.8rem;
        font-size: 0.8rem;
        color: #334155;
    }
    .zona-dot {
        display: inline-block;
        width: 11px;
        height: 11px;
        border-radius: 3px;
        margin-right: 5px;
        vertical-align: middle;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# FUNGSI DATABASE & AUTENTIKASI
# ==========================================
def get_connection():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def init_db():
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                email TEXT PRIMARY KEY,
                password TEXT NOT NULL,
                role TEXT NOT NULL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS user_sessions (
                token TEXT PRIMARY KEY,
                email TEXT NOT NULL,
                role TEXT NOT NULL,
                created_at TEXT
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS nilai_to (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nis TEXT,
                nama TEXT,
                kategori TEXT,
                nama_to TEXT,
                tanggal TEXT,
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
        cur.execute("SELECT COUNT(*) FROM users")
        if cur.fetchone()[0] == 0:
            cur.executemany(
                "INSERT INTO users (email, password, role) VALUES (?, ?, ?)",
                [
                    ("admin@utbk.id", hash_password("admin123"), "admin"),
                    ("pelihat@utbk.id", hash_password("pelihat123"), "pelihat"),
                ]
            )
        conn.commit()

def get_setting(key: str, default: str = "") -> str:
    try:
        with get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT value FROM app_settings WHERE key=?", (key,))
            row = cur.fetchone()
            return row[0] if row and row[0] is not None else default
    except Exception:
        return default

def set_setting(key: str, value: str):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO app_settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, str(value))
        )
        conn.commit()

# ==========================================
# FUNGSI TAMPILAN TABEL & GRAFIK
# ==========================================
def render_tabel_tanpa_garis(df: pd.DataFrame, height=None, right_cols=None, accent_cols=None, muted_cols=None):
    if df is None or df.empty:
        st.info("Tidak ada data untuk ditampilkan.")
        return
    right_set = set(right_cols or [])
    accent_set = set(accent_cols or [])
    muted_set = set(muted_cols or [])

    ths = []
    for col in df.columns:
        align = "right" if col in right_set else "left"
        ths.append(f"<th style='text-align:{align};'>{html.escape(str(col))}</th>")

    trs = []
    for _, row in df.iterrows():
        tds = []
        for col in df.columns:
            val = row[col]
            if pd.isna(val):
                disp = "-"
            elif isinstance(val, float):
                disp = f"{val:.2f}"
            else:
                disp = str(val)
            align = "right" if col in right_set else "left"
            weight = "700" if col in accent_set else "400"
            color = "#0284C7" if col in accent_set else ("#64748B" if col in muted_set else "#1E293B")
            tds.append(
                f"<td style='text-align:{align}; font-weight:{weight}; color:{color};'>"
                f"{html.escape(disp)}</td>"
            )
        trs.append(f"<tr>{''.join(tds)}</tr>")

    max_h_style = f"max-height:{int(height)}px; overflow-y:auto;" if height else ""
    html_table = f"""
    <div class="clean-table-wrap" style="{max_h_style}">
        <table class="clean-table">
            <thead><tr>{''.join(ths)}</tr></thead>
            <tbody>{''.join(trs)}</tbody>
        </table>
    </div>
    """
    st.markdown(html_table, unsafe_allow_html=True)

def render_legenda_zona_warna():
    st.markdown("""
        <div class="zona-legend">
            <span style="font-weight:700; color:#0F172A;">Zona Skor UTBK:</span>
            <span><span class="zona-dot" style="background:rgba(244,63,94,0.22); border:1px solid #F43F5E;"></span>&lt; 550 (Perlu Penguatan Dasar)</span>
            <span><span class="zona-dot" style="background:rgba(245,158,11,0.22); border:1px solid #F59E0B;"></span>550 – 649 (Kompetitif Menengah)</span>
            <span><span class="zona-dot" style="background:rgba(14,165,233,0.20); border:1px solid #0284C7;"></span>650 – 749 (Sangat Kompetitif)</span>
            <span><span class="zona-dot" style="background:rgba(16,185,129,0.22); border:1px solid #059669;"></span>&ge; 750 (Zona Elit / Target Utama)</span>
        </div>
    """, unsafe_allow_html=True)

def terapkan_gaya_plotly(fig: go.Figure, height: int = 400) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, system-ui, sans-serif", size=12, color="#1E293B"),
        title=dict(font=dict(size=15, color="#0F172A")),
        margin=dict(l=42, r=24, t=54, b=42),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            bgcolor="rgba(255,255,255,0.85)"
        ),
        xaxis=dict(
            showgrid=False,
            linecolor="#CBD5E1",
            tickfont=dict(color="#334155")
        ),
        yaxis=dict(
            gridcolor="#F1F5F9",
            zeroline=False,
            linecolor="#CBD5E1",
            tickfont=dict(color="#334155")
        ),
        hovermode="x unified"
    )
    return fig

def terapkan_zona_skor_grafik(fig: go.Figure, y_refs, mode_skala: str = "dinamis") -> go.Figure:
    valid_vals = [float(v) for v in y_refs if v is not None and not pd.isna(v)]
    if not valid_vals:
        valid_vals = [500.0, 750.0]

    if mode_skala == "penuh":
        y_min, y_max = 0.0, 900.0
    else:
        raw_min = min(valid_vals)
        raw_max = max(valid_vals)
        pad = max(25.0, (raw_max - raw_min) * 0.22)
        y_min = max(0.0, math.floor((raw_min - pad) / 10.0) * 10.0)
        y_max = min(1000.0, math.ceil((raw_max + pad) / 10.0) * 10.0)
        if y_max - y_min < 60.0:
            y_min = max(0.0, y_min - 30.0)
            y_max = min(1000.0, y_max + 30.0)

    zonas = [
        (0.0, 550.0, "rgba(244, 63, 94, 0.06)"),
        (550.0, 650.0, "rgba(245, 158, 11, 0.06)"),
        (650.0, 750.0, "rgba(14, 165, 233, 0.06)"),
        (750.0, 1000.0, "rgba(16, 185, 129, 0.07)"),
    ]
    for z0, z1, fill_c in zonas:
        ov0 = max(y_min, z0)
        ov1 = min(y_max, z1)
        if ov1 > ov0:
            fig.add_hrect(
                y0=ov0,
                y1=ov1,
                fillcolor=fill_c,
                line_width=0,
                layer="below"
            )

    fig.update_yaxes(range=[y_min, y_max])
    return fig

# ==========================================
# MESIN ANALISIS MATEMATIS SELURUH TO & TARGET
# ==========================================
def urutkan_seri_to(df: pd.DataFrame) -> list:
    if df is None or df.empty:
        return []
    meta = []
    for nama_to, grp in df.groupby("nama_to"):
        tgl_min = str(grp["tanggal"].min())
        id_min = int(grp["id"].min()) if "id" in grp.columns else 0
        nums = re.findall(r"\d+", str(nama_to))
        num_val = int(nums[-1]) if nums else 999999
        meta.append((tgl_min, num_val, id_min, str(nama_to)))
    meta.sort(key=lambda x: (x[0], x[1], x[2], x[3]))
    return [m[3] for m in meta]

def hitung_analisis_matematis_utbk(
    filtered_df: pd.DataFrame,
    urutan_to: list,
    sel_to_eval: str,
    target_skor: float,
    sisa_to: int,
    utbk_labels: dict
) -> dict:
    if sel_to_eval in urutan_to:
        idx_eval = urutan_to.index(sel_to_eval)
        seri_sampai_eval = urutan_to[:idx_eval + 1]
    else:
        seri_sampai_eval = list(urutan_to)

    n_total = len(seri_sampai_eval)
    sisa_to = max(1, int(sisa_to))
    target_skor = float(target_skor)

    scores_seq = []
    riwayat_rows = []
    running_sum = 0.0

    for idx, s_name in enumerate(seri_sampai_eval, start=1):
        df_s = filtered_df[filtered_df["nama_to"] == s_name]
        s_val = float(df_s["total_utbk"].mean()) if not df_s.empty else 0.0
        tgl_val = str(df_s["tanggal"].iloc[0]) if not df_s.empty else "-"
        scores_seq.append(s_val)
        running_sum += s_val
        cum_mean = running_sum / idx
        gap_t = target_skor - s_val

        if idx == 1:
            delta_str = "-"
            pct_str = "-"
        else:
            prev_s = scores_seq[idx - 2]
            d_val = s_val - prev_s
            pct_val = (d_val / prev_s * 100.0) if prev_s > 0 else 0.0
            delta_str = f"{d_val:+.2f}"
            pct_str = f"{pct_val:+.2f}%"

        riwayat_rows.append({
            "Ke-": idx,
            "Seri TO": s_name,
            "Tanggal": tgl_val,
            "Skor S_i": round(s_val, 2),
            "Delta (S_i - S_{i-1})": delta_str,
            "Perubahan (%)": pct_str,
            "Rata2 Kumulatif": round(cum_mean, 2),
            "Gap ke Target": round(gap_t, 2)
        })

    s_aktif = scores_seq[-1] if scores_seq else 0.0
    gap_aktif = target_skor - s_aktif
    total_poin_subtes_wajib = 7.0 * gap_aktif

    mean_all = float(np.mean(scores_seq)) if scores_seq else 0.0
    std_all = float(np.std(scores_seq, ddof=1)) if n_total >= 2 else 0.0

    # Kenaikan wajib per sisa TO & rata-rata wajib pada sisa TO agar kumulatif mencapai target
    kenaikan_wajib_per_to = max(0.0, gap_aktif) / sisa_to
    skor_wajib_sisa_kumulatif = ((target_skor * (n_total + sisa_to)) - running_sum) / sisa_to

    # Regresi Linear OLS seluruh n TO sebelumnya
    if n_total >= 2:
        x_arr = np.arange(1, n_total + 1, dtype=float)
        y_arr = np.array(scores_seq, dtype=float)
        x_mean = float(np.mean(x_arr))
        y_mean = float(np.mean(y_arr))
        denom = float(np.sum((x_arr - x_mean) ** 2))
        ols_slope = float(np.sum((x_arr - x_mean) * (y_arr - y_mean)) / denom) if denom > 0 else 0.0
        ols_intercept = y_mean - ols_slope * x_mean
    else:
        ols_slope = 0.0
        ols_intercept = s_aktif

    ols_pred_next = ols_slope * (n_total + 1) + ols_intercept
    ols_pred_after_sisa = ols_slope * (n_total + sisa_to) + ols_intercept

    # Laju pertumbuhan bertahap rata-rata (Delta bar)
    if n_total >= 2:
        diffs = [scores_seq[i] - scores_seq[i - 1] for i in range(1, n_total)]
        mean_step_growth = float(np.mean(diffs))
    else:
        mean_step_growth = 0.0

    if gap_aktif <= 0:
        est_to_step = 0
        est_to_ols = 0
    else:
        est_to_step = int(math.ceil(gap_aktif / mean_step_growth)) if mean_step_growth > 1e-6 else None
        est_to_ols = int(math.ceil(gap_aktif / ols_slope)) if ols_slope > 1e-6 else None

    # Alokasi kenaikan proporsional per 7 sub-tes
    df_riwayat_subset = filtered_df[filtered_df["nama_to"].isin(seri_sampai_eval)]
    df_aktif_subset = filtered_df[filtered_df["nama_to"] == sel_to_eval]

    sub_stats = []
    total_defisit_positif = 0.0
    for col_db, label_sub in utbk_labels.items():
        per_to_means = df_riwayat_subset.groupby("nama_to")[col_db].mean()
        avg_prev_sub = float(per_to_means.mean()) if not per_to_means.empty else 0.0
        cur_sub = float(df_aktif_subset[col_db].mean()) if not df_aktif_subset.empty else 0.0
        gap_sub = target_skor - cur_sub
        def_pos = max(0.0, gap_sub)
        total_defisit_positif += def_pos
        sub_stats.append({
            "col": col_db,
            "label": label_sub,
            "avg_prev": avg_prev_sub,
            "cur": cur_sub,
            "diff_prev": cur_sub - avg_prev_sub,
            "gap_sub": gap_sub,
            "def_pos": def_pos
        })

    total_tambahan_wajib = max(0.0, total_poin_subtes_wajib)
    alokasi_rows = []
    col_skor_aktif_lbl = f"Skor {sel_to_eval}"

    for item in sub_stats:
        if total_defisit_positif > 1e-6 and total_tambahan_wajib > 0:
            bobot = item["def_pos"] / total_defisit_positif
            tambahan = total_tambahan_wajib * bobot
        else:
            bobot = (1.0 / 7.0) if total_tambahan_wajib > 0 else 0.0
            tambahan = total_tambahan_wajib * bobot

        skor_rek = item["cur"] + tambahan
        wajib_per_sisa = tambahan / sisa_to

        alokasi_rows.append({
            "Sub-tes UTBK": item["label"],
            "Rata2 Semua TO Sblmnya": round(item["avg_prev"], 2),
            col_skor_aktif_lbl: round(item["cur"], 2),
            "Selisih vs Semua TO Sblm": f"{item['diff_prev']:+.2f}",
            "Gap ke Target": round(item["gap_sub"], 2),
            "Bobot Prioritas": f"{bobot * 100.0:.1f}%",
            "Target Tambahan Poin": f"+{tambahan:.2f}",
            "Skor Rekomendasi": round(skor_rek, 2),
            "Wajib / Sisa TO": f"+{wajib_per_sisa:.2f}"
        })

    return {
        "s_aktif": s_aktif,
        "gap_aktif": gap_aktif,
        "n_total": n_total,
        "seri_sampai_eval": seri_sampai_eval,
        "mean_all": mean_all,
        "std_all": std_all,
        "ols_slope": ols_slope,
        "ols_intercept": ols_intercept,
        "ols_pred_next": ols_pred_next,
        "ols_pred_after_sisa": ols_pred_after_sisa,
        "kenaikan_wajib_per_to": kenaikan_wajib_per_to,
        "skor_wajib_sisa_kumulatif": skor_wajib_sisa_kumulatif,
        "total_poin_subtes_wajib": total_poin_subtes_wajib,
        "mean_step_growth": mean_step_growth,
        "est_to_step": est_to_step,
        "est_to_ols": est_to_ols,
        "df_riwayat_semua_to": pd.DataFrame(riwayat_rows),
        "df_alokasi_subtes": pd.DataFrame(alokasi_rows)
    }

# ==========================================
# PARSER EXCEL / CSV & SINKRONISASI GOOGLE SHEETS
# ==========================================
def _to_float_safe(val) -> float:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip()
    if not s or s.lower() in ("nan", "none", "-", "null"):
        return 0.0
    s = s.replace(",", ".")
    s = re.sub(r"[^0-9.\-]", "", s)
    try:
        return float(s) if s else 0.0
    except ValueError:
        return 0.0

def _map_subtes_name(raw_name: str):
    s = re.sub(r"[^a-z0-9]", "", str(raw_name).lower())
    if not s:
        return None
    if s in ("pu", "penalaranumum") or "penalaranumum" in s:
        return "utbk_pu"
    if s in ("pk", "pengetahuankuantitatif") or "kuantitatif" in s:
        return "utbk_pk"
    if s in ("ppu", "pengetahuanpemahamanumum") or "pemahamanumum" in s:
        return "utbk_ppu"
    if s in ("pbm", "pemahamanbacaandanmenulis", "pemahamanbacaanmenulis") or "bacaan" in s or "menulis" in s:
        return "utbk_pbm"
    if "indonesia" in s or s in ("litindo", "lbi", "literasibahasaindonesia"):
        return "utbk_lit_indo"
    if "inggris" in s or s in ("liting", "lbe", "literasibahasainggris"):
        return "utbk_lit_ing"
    if s in ("pm", "penalaranmatematika") or "penalaranmatematika" in s:
        return "utbk_pm"
    if "rata" in s or "total" in s or "skorutbk" in s or s == "utbk":
        return "total_utbk"
    return None

def _parse_multisheet_per_siswa(xl: pd.ExcelFile):
    records = []
    for sheet in xl.sheet_names:
        try:
            raw_df = xl.parse(sheet, header=None)
        except Exception:
            continue
        if raw_df.empty or raw_df.shape[1] < 2:
            continue

        header_row_idx = None
        for r_idx in range(min(15, len(raw_df))):
            first_cell = str(raw_df.iloc[r_idx, 0]).strip().lower()
            if "subtes" in first_cell or "komponen" in first_cell or "mata uji" in first_cell:
                header_row_idx = r_idx
                break

        if header_row_idx is None:
            continue

        nis_val = f"SISWA-{sheet.strip()[:12].upper()}"
        nama_val = sheet.strip()
        kategori_val = "Internal"
        tgl_default = str(date.today())

        for r_idx in range(header_row_idx):
            row_vals = [str(v).strip() for v in raw_df.iloc[r_idx].tolist() if pd.notna(v) and str(v).strip()]
            for c_i, cell_txt in enumerate(row_vals):
                low = cell_txt.lower()
                if low.startswith("nis") and c_i + 1 < len(row_vals):
                    nis_val = row_vals[c_i + 1]
                elif low.startswith("nama") and c_i + 1 < len(row_vals):
                    nama_val = row_vals[c_i + 1]
                elif low.startswith("kategori") and c_i + 1 < len(row_vals):
                    kategori_val = row_vals[c_i + 1]
                elif low.startswith("tanggal") and c_i + 1 < len(row_vals):
                    tgl_default = row_vals[c_i + 1][:10]

        headers = raw_df.iloc[header_row_idx].tolist()
        to_cols = []
        for c_idx in range(1, len(headers)):
            h_txt = str(headers[c_idx]).strip() if pd.notna(headers[c_idx]) else ""
            if h_txt and h_txt.lower() not in ("nan", "none", "rata-rata", "rata2", "average", "target"):
                to_cols.append((c_idx, h_txt))

        if not to_cols:
            continue

        for c_idx, nama_to_lbl in to_cols:
            scores = {col: 0.0 for col in SUB_UTBK_COLS}
            explicit_total = None
            tgl_to = tgl_default

            for r_idx in range(header_row_idx + 1, len(raw_df)):
                label_cell = str(raw_df.iloc[r_idx, 0]).strip() if pd.notna(raw_df.iloc[r_idx, 0]) else ""
                if not label_cell:
                    continue
                if "tanggal" in label_cell.lower():
                    v_tgl = raw_df.iloc[r_idx, c_idx]
                    if pd.notna(v_tgl) and str(v_tgl).strip():
                        try:
                            tgl_to = str(pd.to_datetime(v_tgl).date())
                        except Exception:
                            tgl_to = str(v_tgl).strip()[:10]
                    continue

                mapped_col = _map_subtes_name(label_cell)
                if mapped_col in SUB_UTBK_COLS:
                    scores[mapped_col] = _to_float_safe(raw_df.iloc[r_idx, c_idx])
                elif mapped_col == "total_utbk":
                    explicit_total = _to_float_safe(raw_df.iloc[r_idx, c_idx])

            if any(v > 0 for v in scores.values()) or (explicit_total is not None and explicit_total > 0):
                avg_7 = round(sum(scores.values()) / 7.0, 2)
                tot_val = round(explicit_total, 2) if (explicit_total is not None and explicit_total > 0) else avg_7
                rec = {
                    "nis": nis_val,
                    "nama": nama_val,
                    "kategori": kategori_val,
                    "nama_to": nama_to_lbl,
                    "tanggal": tgl_to,
                    **scores,
                    "total_utbk": tot_val
                }
                records.append(rec)

    if not records:
        return None
    return pd.DataFrame(records)

def parse_bytes_spreadsheet(
    raw_bytes: bytes,
    filename: str,
    existing_df=None,
    pertahankan_id: bool = False,
    sheet_pilihan=None
):
    fname = (filename or "data.xlsx").lower()
    catatan_dbl = []
    fmt_label = "Tabel Datar"

    try:
        if fname.endswith(".csv"):
            df_raw = pd.read_csv(io.BytesIO(raw_bytes))
        else:
            xl = pd.ExcelFile(io.BytesIO(raw_bytes))
            df_multi = _parse_multisheet_per_siswa(xl)
            if df_multi is not None and not df_multi.empty:
                df_raw = df_multi
                fmt_label = "Multi-Sheet Per Siswa"
            else:
                target_sheet = sheet_pilihan if (sheet_pilihan and sheet_pilihan in xl.sheet_names) else xl.sheet_names[0]
                df_raw = xl.parse(target_sheet)
    except Exception as e:
        return None, f"Gagal membaca file spreadsheet: {e}", fmt_label, catatan_dbl

    if df_raw is None or df_raw.empty:
        return None, "File spreadsheet kosong atau tidak memiliki baris data.", fmt_label, catatan_dbl

    col_rename = {}
    for col in df_raw.columns:
        c_clean = re.sub(r"[^a-z0-9]", "", str(col).lower())
        if c_clean == "id" and pertahankan_id:
            col_rename[col] = "id"
        elif c_clean in ("nis", "idsiswa", "nomorinduk"):
            col_rename[col] = "nis"
        elif c_clean in ("nama", "namasiswa", "siswa", "peserta"):
            col_rename[col] = "nama"
        elif c_clean in ("kategori", "jenisto", "tipe"):
            col_rename[col] = "kategori"
        elif c_clean in ("namato", "serito", "to", "tryout", "sesi"):
            col_rename[col] = "nama_to"
        elif c_clean in ("tanggal", "tgl", "date", "waktu"):
            col_rename[col] = "tanggal"
        else:
            mapped = _map_subtes_name(col)
            if mapped:
                col_rename[col] = mapped

    df = df_raw.rename(columns=col_rename
