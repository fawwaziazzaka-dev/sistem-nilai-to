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

    df = df_raw.rename(columns=col_rename).copy()

    if "nama" not in df.columns or "nama_to" not in df.columns:
        return (
            None,
            "Kolom wajib 'nama' dan 'nama_to' (Seri TO) tidak ditemukan pada spreadsheet.",
            fmt_label,
            catatan_dbl
        )

    if "nis" not in df.columns:
        df["nis"] = df["nama"].apply(lambda x: f"SISWA-{re.sub(r'[^A-Z0-9]', '', str(x).upper())[:10]}")
    if "kategori" not in df.columns:
        df["kategori"] = "Internal"
    if "tanggal" not in df.columns:
        df["tanggal"] = str(date.today())

    for sc in SUB_UTBK_COLS:
        if sc not in df.columns:
            df[sc] = 0.0
        else:
            df[sc] = df[sc].apply(_to_float_safe)

    if "total_utbk" not in df.columns:
        df["total_utbk"] = df[SUB_UTBK_COLS].mean(axis=1).round(2)
    else:
        df["total_utbk"] = df["total_utbk"].apply(_to_float_safe)
        zero_mask = df["total_utbk"] <= 0
        df.loc[zero_mask, "total_utbk"] = df.loc[zero_mask, SUB_UTBK_COLS].mean(axis=1).round(2)

    df["nis"] = df["nis"].fillna("").astype(str).str.strip()
    df["nama"] = df["nama"].fillna("").astype(str).str.strip()
    df["kategori"] = df["kategori"].fillna("Internal").astype(str).str.strip()
    df["nama_to"] = df["nama_to"].fillna("").astype(str).str.strip()
    df["tanggal"] = df["tanggal"].fillna(str(date.today())).astype(str).str.slice(0, 10)

    df = df[(df["nama"] != "") & (df["nama_to"] != "")].reset_index(drop=True)
    if df.empty:
        return None, "Tidak ada baris valid setelah pembersihan kolom Nama dan Seri TO.", fmt_label, catatan_dbl

    dup_mask = df.duplicated(subset=["nama", "nama_to"], keep="last")
    if dup_mask.any():
        jml_dup_file = int(dup_mask.sum())
        catatan_dbl.append(
            f"Terdeteksi {jml_dup_file} baris duplikat (Nama + Seri TO sama) di dalam file; baris terakhir dipertahankan."
        )
        df = df[~dup_mask].reset_index(drop=True)

    keep_cols = (["id"] if (pertahankan_id and "id" in df.columns) else []) + [
        "nis", "nama", "kategori", "nama_to", "tanggal", *SUB_UTBK_COLS, "total_utbk"
    ]
    return df[keep_cols], None, fmt_label, catatan_dbl

def simpan_batch_nilai_to(df_parsed: pd.DataFrame, mode_simpan: str):
    inserted = 0
    updated = 0
    skipped = 0

    with get_connection() as conn:
        cur = conn.cursor()
        for _, r in df_parsed.iterrows():
            nis_v = str(r["nis"]).strip()
            nama_v = str(r["nama"]).strip()
            kat_v = str(r["kategori"]).strip() or "Internal"
            to_v = str(r["nama_to"]).strip()
            tgl_v = str(r["tanggal"]).strip()[:10]
            vals_sub = [float(r[c]) for c in SUB_UTBK_COLS]
            tot_v = float(r["total_utbk"])

            cur.execute(
                "SELECT id FROM nilai_to WHERE LOWER(TRIM(nama_to))=LOWER(TRIM(?)) "
                "AND (LOWER(TRIM(nis))=LOWER(TRIM(?)) OR LOWER(TRIM(nama))=LOWER(TRIM(?))) "
                "ORDER BY id DESC LIMIT 1",
                (to_v, nis_v, nama_v)
            )
            found = cur.fetchone()

            if found and "Tambahkan semua" not in mode_simpan:
                if "Lewati" in mode_simpan:
                    skipped += 1
                    continue
                cur.execute("""
                    UPDATE nilai_to SET
                        nis=?, nama=?, kategori=?, nama_to=?, tanggal=?,
                        utbk_pu=?, utbk_pk=?, utbk_ppu=?, utbk_pbm=?,
                        utbk_lit_indo=?, utbk_lit_ing=?, utbk_pm=?, total_utbk=?
                    WHERE id=?
                """, (nis_v, nama_v, kat_v, to_v, tgl_v, *vals_sub, tot_v, int(found[0])))
                updated += 1
            else:
                cur.execute("""
                    INSERT INTO nilai_to (
                        nis, nama, kategori, nama_to, tanggal,
                        utbk_pu, utbk_pk, utbk_ppu, utbk_pbm,
                        utbk_lit_indo, utbk_lit_ing, utbk_pm, total_utbk
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (nis_v, nama_v, kat_v, to_v, tgl_v, *vals_sub, tot_v))
                inserted += 1
        conn.commit()

    return inserted, updated, skipped

def analisis_perubahan_spreadsheet(df_siap: pd.DataFrame, df_db: pd.DataFrame, auto_recalc_utbk: bool = True):
    db_by_id = {}
    if df_db is not None and not df_db.empty and "id" in df_db.columns:
        for _, r in df_db.iterrows():
            db_by_id[int(r["id"])] = r

    preview_rows = []
    upd_tuples = []
    ins_tuples = []

    for _, r in df_siap.iterrows():
        vals_sub = [float(r[c]) for c in SUB_UTBK_COLS]
        tot_v = round(sum(vals_sub) / 7.0, 2) if auto_recalc_utbk else float(r["total_utbk"])
        nis_v = str(r["nis"]).strip()
        nama_v = str(r["nama"]).strip()
        kat_v = str(r["kategori"]).strip() or "Internal"
        to_v = str(r["nama_to"]).strip()
        tgl_v = str(r["tanggal"]).strip()[:10]

        rec_id = None
        if "id" in df_siap.columns and pd.notna(r.get("id")):
            try:
                cand_id = int(float(r["id"]))
                if cand_id in db_by_id:
                    rec_id = cand_id
            except Exception:
                rec_id = None

        if rec_id is not None:
            old_r = db_by_id[rec_id]
            changed = (
                str(old_r["nis"]).strip() != nis_v
                or str(old_r["nama"]).strip() != nama_v
                or str(old_r["kategori"]).strip() != kat_v
                or str(old_r["nama_to"]).strip() != to_v
                or str(old_r["tanggal"]).strip()[:10] != tgl_v
                or any(abs(float(old_r[c]) - float(r[c])) > 1e-4 for c in SUB_UTBK_COLS)
                or abs(float(old_r["total_utbk"]) - tot_v) > 1e-4
            )
            if changed:
                upd_tuples.append((
                    nis_v, nama_v, kat_v, to_v, tgl_v,
                    *vals_sub, tot_v, rec_id
                ))
                status_lbl = f"Update (ID #{rec_id})"
            else:
                status_lbl = f"Tidak Berubah (ID #{rec_id})"
        else:
            ins_tuples.append((
                nis_v, nama_v, kat_v, to_v, tgl_v,
                *vals_sub, tot_v
            ))
            status_lbl = "Data Baru"

        preview_rows.append({
            "Status": status_lbl,
            "NIS": nis_v,
            "Nama Siswa": nama_v,
            "Seri TO": to_v,
            "Tanggal": tgl_v,
            "Rata2 UTBK": tot_v
        })

    return pd.DataFrame(preview_rows), upd_tuples, ins_tuples

def deteksi_data_double_db(df_all_admin: pd.DataFrame):
    if df_all_admin is None or df_all_admin.empty:
        return pd.DataFrame(), []

    df_work = df_all_admin.copy()
    df_work["_k_nama"] = df_work["nama"].fillna("").astype(str).str.strip().str.lower()
    df_work["_k_to"] = df_work["nama_to"].fillna("").astype(str).str.strip().str.lower()
    df_work["_filled_cnt"] = (df_work[SUB_UTBK_COLS] > 0).sum(axis=1)

    report_rows = []
    ids_to_del = []

    for (_, _), grp in df_work.groupby(["_k_nama", "_k_to"]):
        if len(grp) <= 1:
            continue
        grp_sorted = grp.sort_values(by=["_filled_cnt", "total_utbk", "id"], ascending=[False, False, False])
        keep_id = int(grp_sorted.iloc[0]["id"])
        for _, r in grp_sorted.iterrows():
            rid = int(r["id"])
            is_keep = rid == keep_id
            if not is_keep:
                ids_to_del.append(rid)
            report_rows.append({
                "ID DB": rid,
                "NIS": r["nis"],
                "Nama Siswa": r["nama"],
                "Seri TO": r["nama_to"],
                "Tanggal": r["tanggal"],
                "Rata2 UTBK": round(float(r["total_utbk"]), 2),
                "Status Rekomendasi": "✅ Dipertahankan" if is_keep else "🗑️ Duplikat (Akan Dihapus)"
            })

    return pd.DataFrame(report_rows), ids_to_del

def _normalisasi_url_google(url: str) -> str:
    u = url.strip()
    m_sheet = re.search(r"docs\.google\.com/spreadsheets/d/([a-zA-Z0-9\-_]+)", u)
    if m_sheet:
        file_id = m_sheet.group(1)
        return f"https://docs.google.com/spreadsheets/d/{file_id}/export?format=xlsx"
    m_drive = re.search(r"drive\.google\.com/file/d/([a-zA-Z0-9\-_]+)", u)
    if m_drive:
        file_id = m_drive.group(1)
        return f"https://drive.google.com/uc?export=download&id={file_id}"
    return u

def jalankan_sinkronisasi_link(force: bool = False) -> dict:
    raw_url = get_setting("gsheet_sync_url", "").strip()
    if not raw_url:
        return {"ok": False, "msg": "Tautan Google Sheets belum diatur."}

    dl_url = _normalisasi_url_google(raw_url)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        resp = requests.get(dl_url, timeout=20)
        if resp.status_code != 200:
            msg = f"Gagal mengunduh file (HTTP {resp.status_code}). Pastikan izin akses publik (Viewer)."
            set_setting("gsheet_last_status", msg)
            set_setting("gsheet_last_sync_time", now_str)
            return {"ok": False, "msg": msg}

        content_bytes = resp.content
        if content_bytes[:15].lstrip().lower().startswith(b"<!doctype html") or b"<html" in content_bytes[:400].lower():
            msg = "Tautan mengembalikan halaman login HTML. Pastikan akses Google Sheets diatur ke 'Anyone with the link'."
            set_setting("gsheet_last_status", msg)
            set_setting("gsheet_last_sync_time", now_str)
            return {"ok": False, "msg": msg}

        new_hash = hashlib.sha256(content_bytes).hexdigest()
        old_hash = get_setting("gsheet_last_hash", "")

        if not force and new_hash == old_hash:
            set_setting("gsheet_last_sync_time", now_str)
            return {"ok": True, "msg": "Tidak ada perubahan pada spreadsheet.", "changed": False}

        df_parsed, err_msg, fmt_lbl, _ = parse_bytes_spreadsheet(
            raw_bytes=content_bytes,
            filename="google_sync.xlsx",
            pertahankan_id=False
        )
        if err_msg or df_parsed is None:
            msg = err_msg or "Format spreadsheet tidak dikenali."
            set_setting("gsheet_last_status", msg)
            set_setting("gsheet_last_sync_time", now_str)
            return {"ok": False, "msg": msg}

        ins_n, upd_n, skp_n = simpan_batch_nilai_to(
            df_parsed,
            "Perbarui jika NIS / Nama + Seri TO sudah ada (Upsert)"
        )
        status_ok = f"Tersinkron ({fmt_lbl}): +{ins_n} baru, {upd_n} diperbarui, {skp_n} dilewati"
        set_setting("gsheet_last_hash", new_hash)
        set_setting("gsheet_last_status", status_ok)
        set_setting("gsheet_last_sync_time", now_str)
        return {"ok": True, "msg": status_ok, "changed": True}

    except Exception as e:
        msg = f"Kesalahan koneksi sinkronisasi: {e}"
        set_setting("gsheet_last_status", msg)
        set_setting("gsheet_last_sync_time", now_str)
        return {"ok": False, "msg": msg}

def buat_laporan_pdf_utbk(filtered_df: pd.DataFrame, math_res: dict, target_skor: float) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    y = h - 48

    c.setFont("Helvetica-Bold", 15)
    c.drawString(42, y, "LAPORAN EVALUASI & PROYEKSI SKOR TRY OUT UTBK")
    y -= 18
    c.setFont("Helvetica", 9.5)
    c.drawString(42, y, f"Dicetak pada: {datetime.now().strftime('%d-%m-%Y %H:%M')} | Target Skor UTBK: {target_skor:g}")
    y -= 24

    c.setFont("Helvetica-Bold", 11)
    c.drawString(42, y, "1. Ringkasan Matematis Capaian & Proyeksi")
    y -= 16
    c.setFont("Helvetica", 10)
    lines = [
        f"- Skor Evaluasi Terakhir (Sn): {math_res['s_aktif']:.2f} (Gap ke Target: {math_res['gap_aktif']:+.2f} poin)",
        f"- Rata-rata Kumulatif ({math_res['n_total']} Seri TO): {math_res['mean_all']:.2f} (SD: +/- {math_res['std_all']:.2f})",
        f"- Laju Tren OLS (m): {math_res['ols_slope']:+.2f} poin/TO | Prediksi TO Berikutnya: {math_res['ols_pred_next']:.2f}",
        f"- Kenaikan Wajib per Sisa TO: +{math_res['kenaikan_wajib_per_to']:.2f} poin/TO"
    ]
    for ln in lines:
        c.drawString(52, y, ln)
        y -= 15

    y -= 10
    c.setFont("Helvetica-Bold", 11)
    c.drawString(42, y, "2. Alokasi Kenaikan Proporsional 7 Sub-tes UTBK")
    y -= 16
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(42, y, "Sub-tes UTBK")
    c.drawString(245, y, "Rata2 Sblm")
    c.drawString(310, y, "Skor Aktif")
    c.drawString(375, y, "Bobot")
    c.drawString(425, y, "Tambahan")
    c.drawString(490, y, "Rekomendasi")
    y -= 13

    c.setFont("Helvetica", 8.5)
    df_alok = math_res["df_alokasi_subtes"]
    col_aktif = [col for col in df_alok.columns if col.startswith("Skor ") and col != "Skor Rekomendasi"][0]
    for _, r in df_alok.iterrows():
        c.drawString(42, y, str(r["Sub-tes UTBK"])[:36])
        c.drawString(245, y, f"{r['Rata2 Semua TO Sblmnya']:.2f}")
        c.drawString(310, y, f"{r[col_aktif]:.2f}")
        c.drawString(375, y, str(r["Bobot Prioritas"]))
        c.drawString(425, y, str(r["Target Tambahan Poin"]))
        c.drawString(490, y, f"{r['Skor Rekomendasi']:.2f}")
        y -= 13

    y -= 14
    c.setFont("Helvetica-Bold", 11)
    c.drawString(42, y, "3. Riwayat Seluruh Seri TO")
    y -= 16
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(42, y, "Ke-")
    c.drawString(75, y, "Seri TO")
    c.drawString(185, y, "Tanggal")
    c.drawString(265, y, "Skor S_i")
    c.drawString(335, y, "Delta")
    c.drawString(405, y, "Rata2 Kumulatif")
    c.drawString(495, y, "Gap")
    y -= 13

    c.setFont("Helvetica", 8.5)
    for _, r in math_res["df_riwayat_semua_to"].iterrows():
        if y < 60:
            c.showPage()
            y = h - 48
            c.setFont("Helvetica", 8.5)
        c.drawString(42, y, str(r["Ke-"]))
        c.drawString(75, y, str(r["Seri TO"])[:20])
        c.drawString(185, y, str(r["Tanggal"]))
        c.drawString(265, y, f"{r['Skor S_i']:.2f}")
        c.drawString(335, y, str(r["Delta (S_i - S_{i-1})"]))
        c.drawString(405, y, f"{r['Rata2 Kumulatif']:.2f}")
        c.drawString(495, y, f"{r['Gap ke Target']:.2f}")
        y -= 13

    c.save()
    buf.seek(0)
    return buf.getvalue()

# ==========================================
# INISIALISASI DATABASE & SESI LOGIN
# ==========================================
init_db()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.email = ""
    st.session_state.role = ""

q_token = st.query_params.get("token", "")
if not st.session_state.logged_in and q_token:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT email, role FROM user_sessions WHERE token=?", (q_token,))
        s_row = cur.fetchone()
        if s_row:
            st.session_state.logged_in = True
            st.session_state.email = s_row[0]
            st.session_state.role = s_row[1]

# ==========================================
# HALAMAN LOGIN
# ==========================================
if not st.session_state.logged_in:
    _, col_login, _ = st.columns([1, 1.3, 1])
    with col_login:
        st.markdown("""
            <div class="dashboard-header" style="text-align:center;">
                <h1 class="dashboard-title">🎓 Sistem Nilai Try Out UTBK</h1>
                <p class="dashboard-subtitle">Masuk untuk memantau perkembangan skor, proyeksi matematis target, dan evaluasi sub-tes.</p>
            </div>
        """, unsafe_allow_html=True)
        with st.container(border=True):
            with st.form("form_login_utbk"):
                inp_email = st.text_input("Email / ID Pengguna", placeholder="admin@utbk.id")
                inp_pass = st.text_input("Kata Sandi", type="password", placeholder="••••••••")
                btn_login = st.form_submit_button("🔐 Masuk ke Dashboard", type="primary", use_container_width=True)
                if btn_login:
                    with get_connection() as conn:
                        cur = conn.cursor()
                        cur.execute(
                            "SELECT email, role FROM users WHERE LOWER(email)=? AND password=?",
                            (inp_email.strip().lower(), hash_password(inp_pass.strip()))
                        )
                        u_row = cur.fetchone()
                        if u_row:
                            tok = str(uuid.uuid4())
                            cur.execute(
                                "INSERT INTO user_sessions (token, email, role, created_at) VALUES (?, ?, ?, ?)",
                                (tok, u_row[0], u_row[1], datetime.now().isoformat())
                            )
                            conn.commit()
                            st.session_state.logged_in = True
                            st.session_state.email = u_row[0]
                            st.session_state.role = u_row[1]
                            st.query_params["token"] = tok
                            st.rerun()
                        else:
                            st.error("❌ Email/ID atau kata sandi tidak sesuai.")
            st.caption("Akun bawaan: `admin@utbk.id` / `admin123` (Admin) atau `pelihat@utbk.id` / `pelihat123` (Pelihat).")
    st.stop()

# ==========================================
# AUTO-SYNC GOOGLE SHEETS (JIKA DIAKTIFKAN)
# ==========================================
if get_setting("gsheet_sync_enabled", "0") == "1":
    cooldown_sec = int(get_setting("gsheet_sync_cooldown", "20") or "20")
    last_check_ts = float(st.session_state.get("last_autosync_epoch", 0.0))
    if time.time() - last_check_ts >= cooldown_sec:
        st.session_state["last_autosync_epoch"] = time.time()
        jalankan_sinkronisasi_link(force=False)

# ==========================================
# SIDEBAR NAVIGASI
# ==========================================
with st.sidebar:
    st.markdown("### 🎓 Monitoring UTBK")
    st.caption(f"Masuk sebagai: **{st.session_state.email}** (`{st.session_state.role.upper()}`)")
    st.divider()

    menu_options = ["📊 Dashboard & Analisis UTBK"]
    if st.session_state.role == "admin":
        menu_options.extend([
            "➕ Tambah Data TO (Admin)",
            "✏️ Edit / Hapus Data TO (Admin)",
            "👥 Kelola Akun User (Admin)"
        ])

    menu = st.radio("Navigasi Utama", options=menu_options, key="sidebar_nav_menu")
    st.divider()

    if st.button("🚪 Keluar (Logout)", use_container_width=True):
        tok_out = st.query_params.get("token", "")
        if tok_out:
            with get_connection() as conn:
                cur = conn.cursor()
                cur.execute("DELETE FROM user_sessions WHERE token=?", (tok_out,))
                conn.commit()
        st.query_params.clear()
        st.session_state.logged_in = False
        st.session_state.email = ""
        st.session_state.role = ""
        st.rerun()

# ==========================================
# 1. DASHBOARD & ANALISIS UTBK
# ==========================================
if menu == "📊 Dashboard & Analisis UTBK":
    st.markdown("""
        <div class="dashboard-header">
            <h1 class="dashboard-title">📊 Dashboard Analisis & Proyeksi Nilai Try Out UTBK</h1>
            <p class="dashboard-subtitle">Evaluasi capaian 7 sub-tes UTBK, tren kumulatif seluruh TO sebelumnya, dan rumus kebutuhan kenaikan skor menuju target.</p>
        </div>
    """, unsafe_allow_html=True)

    with get_connection() as conn:
        df_all = pd.read_sql_query("SELECT * FROM nilai_to ORDER BY tanggal ASC, id ASC", conn)

    if df_all.empty:
        st.info("📭 Belum ada data nilai Try Out di database. Silakan login sebagai **Admin** dan buka menu **➕ Tambah Data TO (Admin)** untuk menghubungkan Google Sheets atau mengunggah file Excel.")
        st.stop()

    saved_target_default = float(get_setting("utbk_target_score", "750.0") or "750.0")

    with st.container(border=True):
        f_c1, f_c2, f_c3, f_c4 = st.columns([1.1, 1.3, 1.4, 1.1])
        with f_c1:
            kat_opsi = ["Semua Kategori"] + sorted(df_all["kategori"].dropna().unique().tolist())
            sel_kat = st.selectbox("Kategori TO", kat_opsi, key="filter_kat_utbk")
        df_step1 = df_all if sel_kat == "Semua Kategori" else df_all[df_all["kategori"] == sel_kat]

        with f_c2:
            siswa_opsi = ["Semua Siswa"] + sorted(df_step1["nama"].dropna().unique().tolist())
            sel_siswa = st.selectbox("Peserta / Siswa", siswa_opsi, key="filter_siswa_utbk")
        df_step2 = df_step1 if sel_siswa == "Semua Siswa" else df_step1[df_step1["nama"] == sel_siswa]

        all_urutan_to = urutkan_seri_to(df_step2)
        with f_c3:
            sel_seri_multi = st.multiselect(
                "Filter Seri TO",
                options=all_urutan_to,
                default=all_urutan_to,
                key="filter_seri_to_multi"
            )
        with f_c4:
            st.write("")
            show_labels = st.checkbox("Label Angka Grafik", value=True, key="chk_show_labels_utbk")

    filtered_df = df_step2[df_step2["nama_to"].isin(sel_seri_multi)].copy() if sel_seri_multi else df_step2.iloc[0:0].copy()
    if filtered_df.empty:
        st.warning("⚠️ Tidak ada data yang sesuai dengan kombinasi filter saat ini.")
        st.stop()

    urutan_to = urutkan_seri_to(filtered_df)
    latest_to_name = urutan_to[-1]
    prev_to_name = urutan_to[-2] if len(urutan_to) >= 2 else None

    mean_latest = float(filtered_df[filtered_df["nama_to"] == latest_to_name]["total_utbk"].mean())
    mean_prev = float(filtered_df[filtered_df["nama_to"] == prev_to_name]["total_utbk"].mean()) if prev_to_name else mean_latest
    delta_latest = mean_latest - mean_prev
    max_score_all = float(filtered_df["total_utbk"].max())
    max_to_row = filtered_df.loc[filtered_df["total_utbk"].idxmax()]
    jml_siswa_unik = int(filtered_df["nama"].nunique())

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        delta_txt = f"{delta_latest:+.2f} vs {prev_to_name}" if prev_to_name else "Seri TO pertama"
        delta_col = "#059669" if delta_latest >= 0 else "#E11D48"
        st.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-label">Skor Terbaru ({html.escape(latest_to_name)})</div>
                <div class="kpi-value" style="color:#0F172A;">{mean_latest:.2f}</div>
                <div class="kpi-sub" style="color:{delta_col};">{html.escape(delta_txt)}</div>
            </div>
        """, unsafe_allow_html=True)
    with k2:
        st.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-label">Rekor Skor Tertinggi</div>
                <div class="kpi-value" style="color:#059669;">{max_score_all:.2f}</div>
                <div class="kpi-sub">{html.escape(str(max_to_row['nama']))} ({html.escape(str(max_to_row['nama_to']))})</div>
            </div>
        """, unsafe_allow_html=True)
    with k3:
        gap_top = float(saved_target_default) - mean_latest
        gap_top_txt = f"Melampaui +{abs(gap_top):.2f}" if gap_top <= 0 else f"Kurang {gap_top:.2f} poin"
        st.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-label">Target UTBK Aktif</div>
                <div class="kpi-value" style="color:#0284C7;">{saved_target_default:g}</div>
                <div class="kpi-sub">{gap_top_txt}</div>
            </div>
        """, unsafe_allow_html=True)
    with k4:
        st.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-label">Cakupan Data Terfilter</div>
                <div class="kpi-value" style="color:#7C3AED;">{len(urutan_to)} Seri TO</div>
                <div class="kpi-sub">{jml_siswa_unik} Siswa &bull; {len(filtered_df)} Record</div>
            </div>
        """, unsafe_allow_html=True)

    st.write("")
    pdf_col_l, pdf_col_r = st.columns([2.6, 1])
    with pdf_col_r:
        math_pdf_preview = hitung_analisis_matematis_utbk(
            filtered_df=filtered_df,
            urutan_to=urutan_to,
            sel_to_eval=st.session_state.get("sel_to_eval_math", latest_to_name),
            target_skor=float(st.session_state.get("input_target_utbk_val", saved_target_default)),
            sisa_to=int(st.session_state.get("input_sisa_to_target", 3)),
            utbk_labels=utbk_labels
        )
        try:
            pdf_bytes = buat_laporan_pdf_utbk(
                filtered_df=filtered_df,
                math_res=math_pdf_preview,
                target_skor=float(st.session_state.get("input_target_utbk_val", saved_target_default))
            )
            st.download_button(
                label="📄 Susun & Unduh Laporan PDF UTBK",
                data=pdf_bytes,
                file_name=f"laporan_evaluasi_utbk_{date.today()}.pdf",
                mime="application/pdf",
                use_container_width=True
            )
        except Exception:
            pass

    tab_diagram, tab_evaluasi, tab_utbk, tab_data = st.tabs([
        "📊 Ringkasan & Perbandingan Sub-tes",
        "🎯 Rumus Target & Seluruh TO",
        "📈 Grafik Perkembangan UTBK",
        "📋 Tabel Data Lengkap"
    ])

    with tab_diagram:
        st.write("")
        with st.container(border=True):
            sel_to_diag = st.selectbox(
                "Pilih Seri TO untuk Rincian 7 Sub-tes",
                options=urutan_to,
                index=len(urutan_to) - 1,
                key="sel_to_diagram_subtes"
            )
            df_diag_cur = filtered_df[filtered_df["nama_to"] == sel_to_diag]
            idx_d = urutan_to.index(sel_to_diag)
            seri_sebelumnya_d = urutan_to[:idx_d] if idx_d > 0 else []

            sub_names_short = [utbk_short_labels[c] for c in SUB_UTBK_COLS]
            sub_names_full = [utbk_labels[c] for c in SUB_UTBK_COLS]
            cur_means = [float(df_diag_cur[c].mean()) for c in SUB_UTBK_COLS]

            if seri_sebelumnya_d:
                df_diag_prev = filtered_df[filtered_df["nama_to"].isin(seri_sebelumnya_d)]
                prev_means = [float(df_diag_prev.groupby("nama_to")[c].mean().mean()) for c in SUB_UTBK_COLS]
            else:
                prev_means = list(cur_means)

            fig_bar_sub = go.Figure()
            if seri_sebelumnya_d:
                fig_bar_sub.add_trace(go.Bar(
                    x=sub_names_short,
                    y=prev_means,
                    name=f"Rata-rata {len(seri_sebelumnya_d)} TO Sebelumnya",
                    marker_color="#94A3B8",
                    text=[f"{v:.1f}" for v in prev_means] if show_labels else None,
                    textposition="outside"
                ))
            fig_bar_sub.add_trace(go.Bar(
                x=sub_names_short,
                y=cur_means,
                name=f"Skor {sel_to_diag}",
                marker_color="#0284C7",
                text=[f"{v:.1f}" for v in cur_means] if show_labels else None,
                textposition="outside"
            ))
            fig_bar_sub.add_hline(
                y=saved_target_default,
                line_dash="dash",
                line_color="#059669",
                line_width=1.8,
                annotation_text=f"Target ({saved_target_default:g})",
                annotation_position="top left"
            )
            fig_bar_sub.update_layout(
                title=f"📊 Perbandingan Skor 7 Sub-tes UTBK pada {sel_to_diag}",
                barmode="group"
            )
            fig_bar_sub = terapkan_gaya_plotly(fig_bar_sub, height=410)
            fig_bar_sub = terapkan_zona_skor_grafik(
                fig_bar_sub,
                cur_means + prev_means + [saved_target_default],
                mode_skala="dinamis"
            )
            st.plotly_chart(fig_bar_sub, use_container_width=True)

            best_i = int(np.argmax(cur_means))
            worst_i = int(np.argmin(cur_means))
            sc_l, sc_r = st.columns(2)
            with sc_l:
                st.success(f"🏆 **Sub-tes Terkuat ({sel_to_diag}):** {sub_names_full[best_i]} — **{cur_means[best_i]:.2f}**")
            with sc_r:
                st.warning(f"🎯 **Prioritas Peningkatan ({sel_to_diag}):** {sub_names_full[worst_i]} — **{cur_means[worst_i]:.2f}**")

        with tab_evaluasi:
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
