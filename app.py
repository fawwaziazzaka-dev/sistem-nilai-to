import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import hashlib
from datetime import date

# --- KONFIGURASI HALAMAN STREAMLIT ---
st.set_page_config(
    page_title="Sistem Informasi Nilai TO, TKA & UTBK",
    page_icon="📊",
    layout="wide"
)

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

# KONFIGURASI RENTANG KETERCAPAIAN SKOR SKALA 50 (PIE / DONUT CHART)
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
    "≥ 800": "#059669",      # Hijau Tua
    "750 - 799": "#10B981",  # Hijau Emerald
    "700 - 749": "#0284C7",  # Biru Cerah
    "650 - 699": "#3B82F6",  # Biru
    "600 - 649": "#6366F1",  # Indigo
    "550 - 599": "#8B5CF6",  # Ungu
    "500 - 549": "#F59E0B",  # Kuning Emas
    "450 - 499": "#F97316",  # Oranye
    "400 - 449": "#EF4444",  # Merah
    "< 400": "#991B1B"       # Merah Tua
}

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

def buat_tabel_top5(df_sumber: pd.DataFrame, col_db: str) -> pd.DataFrame:
    """Mengambil peringkat Top 1-5 siswa berdasarkan skor pada kolom sub-tes tertentu."""
    top_df = (
        df_sumber[['nama', 'nama_to', col_db]]
        .sort_values(by=col_db, ascending=False)
        .head(5)
        .reset_index(drop=True)
    )
    top_df.insert(0, 'Rank', [f"#{i}" for i in range(1, len(top_df) + 1)])
    top_df.columns = ['Rank', 'Nama Siswa', 'Seri TO', 'Skor']
    top_df['Skor'] = top_df['Skor'].apply(lambda x: f"{round(x, 2):g}")
    return top_df

def buat_tabel_klasemen_subtes(df_sumber: pd.DataFrame, col_db: str) -> pd.DataFrame:
    """Menyusun tabel klasemen peringkat ke bawah untuk satu sub-tes / kategori tertentu."""
    klasemen_df = (
        df_sumber[['nama', 'nama_to', col_db]]
        .sort_values(by=col_db, ascending=False)
        .reset_index(drop=True)
    )

    rank_labels = []
    for i in range(1, len(klasemen_df) + 1):
        if i == 1:
            rank_labels.append("🥇 1")
        elif i == 2:
            rank_labels.append("🥈 2")
        elif i == 3:
            rank_labels.append("🥉 3")
        else:
            rank_labels.append(str(i))

    klasemen_df.insert(0, 'Rank', rank_labels)
    klasemen_df.columns = ['Rank', 'Nama Siswa', 'Seri TO', 'Skor']
    klasemen_df['Skor'] = klasemen_df['Skor'].apply(lambda x: f"{round(x, 2):g}")
    return klasemen_df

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
if st.session_state.logged_in:
    st.sidebar.markdown(f"### 👤 Akun: **{st.session_state.email}**")
    st.sidebar.markdown(f"**Hak Akses:** `{st.session_state.role.upper()}`")
    if st.sidebar.button("Logout 🚪", use_container_width=True):
        logout()
else:
    st.sidebar.markdown("### 👁️ Mode: **Pelihat (Publik)**")
    st.sidebar.caption("Akses lihat grafik terbuka tanpa login.")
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
    st.title("📈 Dashboard Rekap & Perkembangan Nilai TO")

    with get_connection() as conn:
        df = pd.read_sql_query("SELECT * FROM nilai_to ORDER BY tanggal ASC, id ASC", conn)

    if df.empty:
        st.warning("Belum ada data nilai TO yang tersimpan.")
    else:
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

        st.divider()
        tab_diagram, tab_utbk, tab_tka, tab_data = st.tabs([
            "🎯 Diagram",
            "📊 Grafik Perkembangan UTBK",
            "📉 Grafik Perkembangan TKA",
            "📋 Tabel Data Lengkap"
        ])

        # --- TAB 1: DIAGRAM (HERO DONUT RATA-RATA, PIE SUB-TES, RINGKASAN & KLASEMEN) ---
        with tab_diagram:
            st.subheader("🎯 Diagram Distribusi & Ketercapaian Skor (Skala 50)")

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
                    # ============================================================
                    # HERO SPOTLIGHT: DIAGRAM BESAR RATA-RATA UTBK (EYE-CATCHING)
                    # Menggunakan F-Pattern Top Anchor + Von Restorff Isolation +
                    # Gestalt Donut Center Focal Point + Rule of Thirds (1.35 : 1)
                    # ============================================================
                    with st.container(border=True):
                        st.markdown(
                            f"""
                            <div style="
                                background: linear-gradient(90deg, rgba(16,185,129,0.18) 0%, rgba(59,130,246,0.14) 55%, rgba(99,102,241,0.06) 100%);
                                border-left: 5px solid #10B981;
                                padding: 12px 18px;
                                border-radius: 8px;
                                margin-bottom: 12px;
                            ">
                                <span style="font-size: 1.25rem; font-weight: 700;">🌟 SOROTAN UTAMA: Diagram Besar Rata-rata Skor UTBK</span><br>
                                <span style="font-size: 0.9rem; opacity: 0.85;">
                                    Filter Aktif: <b>{sel_to_pie}</b> &bull; Total Data: <b>{len(df_capai)} record</b> &bull; Skala Interval 50 Poin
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
                                hole=0.48,
                                color='Kategori Skor',
                                color_discrete_map=WARNA_KATEGORI,
                                category_orders={'Kategori Skor': URUTAN_KATEGORI},
                                custom_data=['Daftar Siswa'],
                                title=f"Proporsi Ketercapaian Rata-rata UTBK ({sel_to_pie})"
                            )
                            fig_hero_avg.update_traces(
                                textposition='inside',
                                textinfo='percent+value',
                                pull=[0.04 if i == 0 else 0 for i in range(len(active_avg))],
                                hovertemplate=(
                                    "<b>Rentang Rata-rata:</b> %{label}<br>"
                                    "<b>Jumlah:</b> %{value} data (%{percent})<br>"
                                    "<b>Siswa:</b>%{customdata[0]}<extra></extra>"
                                )
                            )
                            fig_hero_avg.update_layout(
                                height=460,
                                margin=dict(t=50, b=20, l=15, r=15),
                                annotations=[
                                    dict(
                                        text=f"Rata-rata<br><b>{mean_utbk:.2f}</b>",
                                        x=0.5,
                                        y=0.5,
                                        font_size=19,
                                        showarrow=False
                                    )
                                ]
                            )
                            st.plotly_chart(fig_hero_avg, use_container_width=True)

                        with col_hero_side:
                            st.markdown("##### 📌 Ringkasan Statistik Rata-rata")
                            m1, m2, m3 = st.columns(3)
                            m1.metric("Rata-rata", f"{mean_utbk:.2f}")
                            m2.metric("Tertinggi", f"{max_utbk:.2f}", delta=best_row['nama'].split()[0])
                            m3.metric("Median", f"{median_utbk:.2f}")

                            st.markdown("##### 🏆 Top 1–5 Rata-rata UTBK")
                            top5_avg_df = buat_tabel_top5(df_capai, 'total_utbk')
                            st.dataframe(top5_avg_df, use_container_width=True, hide_index=True, height=215)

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

                                with cols[j]:
                                    fig_pie = px.pie(
                                        active_counts,
                                        names='Kategori Skor',
                                        values='Jumlah',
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
                                    fig_pie.update_layout(margin=dict(t=45, b=10, l=10, r=10), height=340)
                                    st.plotly_chart(fig_pie, use_container_width=True)

                                    st.markdown(f"**🏆 Top 1–5 {label_sub}**")
                                    top5_df = buat_tabel_top5(df_capai, col_db)
                                    st.dataframe(top5_df, use_container_width=True, hide_index=True, height=212)

                    # Tabel Ringkasan Skala 50 (Rata-rata + 7 Sub-tes UTBK)
                    st.divider()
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
                    st.dataframe(pd.DataFrame(rekap_rows), use_container_width=True, hide_index=True)

                    # Klasemen Peringkat Siswa Terpisah (Rata-rata & per Sub-tes)
                    st.divider()
                    st.subheader("🏆 Klasemen Peringkat Siswa (Rata-rata & per Sub-tes)")

                    st.markdown("**🌟 Klasemen Utama: Rata-rata / Total Skor UTBK**")
                    df_rank_avg = buat_tabel_klasemen_subtes(df_capai, 'total_utbk')
                    st.dataframe(df_rank_avg, use_container_width=True, hide_index=True, height=340)

                    st.markdown("##### 📋 Klasemen per Sub-tes UTBK")
                    for i in range(0, len(subtest_items), 3):
                        cols_rank = st.columns(3)
                        for j in range(3):
                            if i + j < len(subtest_items):
                                col_db, label_sub = subtest_items[i + j]
                                with cols_rank[j]:
                                    st.markdown(f"**📋 Klasemen {label_sub}**")
                                    df_rank_sub = buat_tabel_klasemen_subtes(df_capai, col_db)
                                    st.dataframe(df_rank_sub, use_container_width=True, hide_index=True, height=380)

                else:
                    col_db = opsi_subtes_pie[mode_tampilan_pie]
                    counts_df = susun_data_pie_dengan_siswa(df_capai, col_db)
                    total_n = counts_df['Jumlah'].sum()
                    counts_df['Persentase (%)'] = (counts_df['Jumlah'] / total_n * 100).round(2) if total_n > 0 else 0.0
                    mean_single = df_capai[col_db].mean()

                    col_p1, col_p2 = st.columns([3, 2])
                    with col_p1:
                        fig_pie_single = px.pie(
                            counts_df[counts_df['Jumlah'] > 0],
                            names='Kategori Skor',
                            values='Jumlah',
                            hole=0.45,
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
                            height=480,
                            annotations=[
                                dict(
                                    text=f"Rata-rata<br><b>{mean_single:.2f}</b>",
                                    x=0.5,
                                    y=0.5,
                                    font_size=18,
                                    showarrow=False
                                )
                            ]
                        )
                        st.plotly_chart(fig_pie_single, use_container_width=True)

                    with col_p2:
                        st.markdown(f"##### Rincian Skala 50 ({mode_tampilan_pie})")
                        st.dataframe(
                            counts_df[['Kategori Skor', 'Jumlah', 'Persentase (%)']],
                            use_container_width=True,
                            hide_index=True
                        )

                        st.markdown(f"##### 🏆 Top 1–5 {mode_tampilan_pie}")
                        top_df = buat_tabel_top5(df_capai, col_db)
                        st.dataframe(top_df, use_container_width=True, hide_index=True)

                    # Klasemen Peringkat Lengkap untuk Sub-tes yang Dipilih
                    st.divider()
                    st.subheader(f"🏆 Klasemen Peringkat Siswa — {mode_tampilan_pie}")
                    df_rank_single = buat_tabel_klasemen_subtes(df_capai, col_db)
                    st.dataframe(df_rank_single, use_container_width=True, hide_index=True, height=420)

        # --- TAB 2: GRAFIK UTBK ---
        with tab_utbk:
            st.subheader("Grafik Garis Perkembangan Nilai UTBK")

            fig_total = px.line(
                filtered_df,
                x='nama_to',
                y='total_utbk',
                color='nama' if sel_siswa == "Semua Siswa" else None,
                text='total_utbk' if show_labels else None,
                markers=True,
                hover_data=['tanggal', 'nama', 'nis'],
                category_orders={'nama_to': urutan_to},
                title="📈 Tren Rata-Rata / Total Skor UTBK"
            )
            if show_labels:
                fig_total.update_traces(textposition="top center")
            fig_total.update_layout(xaxis_title="Pelaksanaan TO", yaxis_title="Total Skor UTBK")
            st.plotly_chart(fig_total, use_container_width=True)

            st.markdown("##### Breakdown Per Sub-tes UTBK")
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
                line_group='nama',
                text='Skor' if show_labels else None,
                markers=True,
                hover_data=['tanggal', 'nama'],
                category_orders={'nama_to': urutan_to},
                title="Rincian Sub-tes UTBK"
            )
            if show_labels:
                fig_utbk_sub.update_traces(textposition="top center")
            fig_utbk_sub.update_layout(xaxis_title="Pelaksanaan TO", yaxis_title="Skor Sub-tes", hovermode="x unified")
            st.plotly_chart(fig_utbk_sub, use_container_width=True)

        # --- TAB 3: GRAFIK TKA ---
        with tab_tka:
            st.subheader("Grafik Garis Perkembangan Nilai TKA")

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
                line_group='nama',
                text='Nilai' if show_labels else None,
                markers=True,
                hover_data=['tanggal', 'nama'],
                category_orders={'nama_to': urutan_to},
                title=f"Tren Nilai TKA - {sel_siswa if show_labels else 'Seluruh Siswa'}"
            )
            if show_labels:
                fig_tka.update_traces(textposition="top center")
            fig_tka.update_layout(xaxis_title="Pelaksanaan TO", yaxis_title="Skor TKA", hovermode="x unified")
            st.plotly_chart(fig_tka, use_container_width=True)

        # --- TAB 4: TABEL DATA LENGKAP ---
        with tab_data:
            st.subheader("Data Mentah Rekapitulasi TO")
            st.dataframe(filtered_df, use_container_width=True)

            csv = filtered_df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download Rekap Data (CSV)",
                data=csv,
                file_name=f"rekap_nilai_to_{date.today()}.csv",
                mime='text/csv'
            )

# ==========================================
# 2. TAMBAH DATA (CREATE - ADMIN ONLY)
# ==========================================
elif menu == "➕ Tambah Data TO (Admin)":
    st.title("➕ Input Nilai Try Out Baru")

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
        st.dataframe(df_edit, use_container_width=True)
        st.divider()

        col_act1, col_act2 = st.columns([1, 2])

        with col_act1:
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
        st.subheader("📋 Daftar Akun Terdaftar")
        with get_connection() as conn:
            df_users = pd.read_sql_query("SELECT email AS 'Email / ID User', role AS 'Role / Hak Akses' FROM users", conn)
        st.dataframe(df_users, use_container_width=True)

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
