# ==============================================================================
# 6. HELPER VISUALISASI PLOTLY & TABEL HTML TANPA GARIS
# ==============================================================================
def terapkan_gaya_plotly(fig: go.Figure, height: int = 340, is_pie: bool = False) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="#F5FAFF",
        plot_bgcolor="#FFFFFF" if not is_pie else "#F5FAFF",
        font=dict(family="Inter, sans-serif", color="#1E293B", size=12),
        title_font=dict(size=15, color="#0F172A"),
        height=height,
        legend=dict(
            traceorder="normal",
            bgcolor="rgba(255, 255, 255, 0.92)",
            bordercolor="#CBE2F8",
            borderwidth=1,
            font=dict(size=11, color="#334155"),
        ),
        hoverlabel=dict(
            bgcolor="#FFFFFF",
            bordercolor="#0284C7",
            font=dict(family="Inter, sans-serif", size=12, color="#0F172A"),
        ),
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
            tickfont=dict(color="#334155"),
        )
        fig.update_yaxes(
            showgrid=True,
            gridcolor="rgba(148, 163, 184, 0.30)",
            zerolinecolor="#94A3B8",
            linecolor="#94A3B8",
            linewidth=1,
            mirror=True,
            tickfont=dict(color="#334155"),
        )
    return fig


def terapkan_zona_skor_grafik(
    fig: go.Figure, y_values: list[float], mode_skala: str = "dinamis"
) -> go.Figure:
    vals = [float(v) for v in y_values if pd.notna(v)]

    if mode_skala == "penuh":
        y_min, y_max = 0, 900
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
                opacity=0.14,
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
                    bgcolor="rgba(255, 255, 255, 0.78)",
                    bordercolor=warna_hex,
                    borderwidth=0.6,
                    borderpad=2,
                )

    fig.update_yaxes(range=[y_min, y_max], dtick=50)
    return fig


def render_legenda_zona_warna() -> None:
    chips = [
        f"<span class='zone-chip'>"
        f"<span class='zone-dot' style='background:{WARNA_KATEGORI[kat]};'></span>"
        f"{html.escape(kat)}"
        f"</span>"
        for kat in reversed(URUTAN_KATEGORI)
    ]
    st.markdown(
        f"<div class='zone-legend-bar'>"
        f"<span style='font-size:0.76rem; font-weight:700; color:#0F172A; margin-right:4px;'>🎨 Zona Warna Skor:</span>"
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
                f"• {r['nama']} ({r['nama_to']}: {round(r[col_db], 2):g})"
                for _, r in sub.head(10).iterrows()
            ]
            if jml > 10:
                daftar_item.append(f"• ...dan {jml - 10} lainnya")
            daftar_str = "<br>" + "<br>".join(daftar_item)
        else:
            daftar_str = "-"

        rows.append({"Kategori Skor": str(kat), "Jumlah": int(jml), "Daftar Siswa": str(daftar_str)})
    return pd.DataFrame(rows)


def buat_tabel_sorotan(df_sumber: pd.DataFrame, col_db: str) -> pd.DataFrame:
    sorotan_df = (
        df_sumber[["nama", "nama_to", col_db]]
        .sort_values(by=col_db, ascending=False)
        .head(5)
        .reset_index(drop=True)
    )
    sorotan_df.insert(0, "No.", [str(i) for i in range(1, len(sorotan_df) + 1)])
    sorotan_df.columns = ["No.", "Nama Siswa", "Seri TO", "Skor"]
    sorotan_df["Skor"] = sorotan_df["Skor"].apply(lambda x: f"{round(x, 2):g}")
    return sorotan_df


def buat_tabel_rekap_subtes(df_sumber: pd.DataFrame, col_db: str) -> pd.DataFrame:
    rekap_df = (
        df_sumber[["nama", "nama_to", col_db]]
        .sort_values(by=col_db, ascending=False)
        .reset_index(drop=True)
    )
    rekap_df.insert(0, "No.", [str(i) for i in range(1, len(rekap_df) + 1)])
    rekap_df.columns = ["No.", "Nama Siswa", "Seri TO", "Skor"]
    rekap_df["Skor"] = rekap_df["Skor"].apply(lambda x: f"{round(x, 2):g}")
    return rekap_df


def render_tabel_tanpa_garis(
    df_tabel: pd.DataFrame,
    height: int | None = None,
    right_cols: list[str] | None = None,
    accent_cols: list[str] | None = None,
    muted_cols: list[str] | None = None,
) -> None:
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


def urutkan_df_by_to(df_agg: pd.DataFrame, urutan_to: list[str]) -> pd.DataFrame:
    if df_agg.empty:
        return df_agg
    order_map = {str(val): idx for idx, val in enumerate(urutan_to)}
    out = df_agg.copy()
    out["nama_to"] = out["nama_to"].astype(str)
    out["_ord"] = out["nama_to"].map(lambda x: order_map.get(x, len(order_map)))
    out = out.sort_values("_ord", kind="mergesort").drop(columns=["_ord"]).reset_index(drop=True)
    return out


# ==============================================================================
# 7. GENERATOR LAPORAN PDF MULTI-HALAMAN (MATPLOTLIB + FPDF)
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
    mean_val = df_sumber["total_utbk"].mean()

    fig, ax = plt.subplots(figsize=(7.6, 3.35), dpi=180)
    fig.patch.set_facecolor("#F5FAFF")

    wedges, _ = ax.pie(
        sizes,
        colors=colors,
        startangle=90,
        counterclock=False,
        wedgeprops=dict(width=0.43, edgecolor="white", linewidth=2),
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
        title_fontsize=8.8,
    )
    ax.set_title(
        f"Proporsi Capaian Rata-rata Skor UTBK ({label_to})",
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
    mean_sub = df_sumber[col_db].mean()

    fig, ax = plt.subplots(figsize=(4.4, 2.2), dpi=190)
    fig.patch.set_facecolor("#F5FAFF")

    wedges, _ = ax.pie(
        sizes,
        colors=colors,
        startangle=90,
        counterclock=False,
        wedgeprops=dict(width=0.45, edgecolor="white", linewidth=1.5),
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
        fontsize=6.8,
    )
    ax.axis("equal")
    plt.tight_layout(pad=0.25)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=190)
    plt.close(fig)
    buf.seek(0)
    return buf


def _gambar_zona_matplotlib(ax, y_min: float, y_max: float) -> None:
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
                    bbox=dict(
                        boxstyle="round,pad=0.15",
                        facecolor="white",
                        edgecolor=warna_hex,
                        alpha=0.78,
                        lw=0.5,
                    ),
                    zorder=1,
                )


def buat_chart_tren_utbk_pdf(
    filtered_df: pd.DataFrame,
    urutan_to: list[str],
    utbk_labels: dict[str, str],
    is_single_student: bool,
    target_skor: float = 750.0,
) -> io.BytesIO:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.4, 5.4), dpi=180)
    fig.patch.set_facecolor("#F5FAFF")
    ax1.set_facecolor("#FFFFFF")
    ax2.set_facecolor("#FFFFFF")

    agg_total = filtered_df.groupby("nama_to", as_index=False).agg(
        mean_val=("total_utbk", "mean"),
        max_val=("total_utbk", "max"),
        min_val=("total_utbk", "min"),
    )
    agg_total = urutkan_df_by_to(agg_total, urutan_to)

    x_labels = agg_total["nama_to"].astype(str).tolist()
    y_mean = agg_total["mean_val"].tolist()

    if y_mean:
        min_ref = min(min(agg_total["min_val"]), target_skor - 50)
        max_ref = max(max(agg_total["max_val"]), target_skor + 20)
        y1_min = max(0, int((min_ref - 20) // 50) * 50)
        y1_max = min(1000, int(((max_ref + 30 + 49) // 50)) * 50)
        if y1_max - y1_min < 150:
            y1_max = min(1000, y1_min + 150)
        ax1.set_ylim(y1_min, y1_max)
        ax1.set_yticks(range(y1_min, y1_max + 1, 50))
        _gambar_zona_matplotlib(ax1, y1_min, y1_max)

    ax1.axhline(
        target_skor,
        color="#059669",
        linestyle="--",
        linewidth=1.5,
        label=f"Target UTBK ({target_skor:g})",
        zorder=2,
    )
    ax1.plot(
        x_labels,
        y_mean,
        marker="o",
        linewidth=2.4,
        color="#0F172A",
        label="Rata-rata Skor UTBK",
        zorder=3,
    )
    if not is_single_student and filtered_df["nama"].nunique() > 1:
        ax1.fill_between(
            x_labels,
            agg_total["min_val"].tolist(),
            agg_total["max_val"].tolist(),
            color="#0284C7",
            alpha=0.14,
            label="Rentang Min - Maks Siswa",
            zorder=2,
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
            zorder=4,
        )

    ax1.set_title(
        "Tren Rata-rata Skor UTBK Antar Seri TO vs Garis Target",
        fontsize=10.2,
        fontweight="bold",
        color="#0F172A",
        pad=8,
    )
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
        agg_sub = urutkan_df_by_to(agg_sub, urutan_to)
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
            zorder=3,
        )

    ax2.set_title(
        "Tren Rata-rata per Sub-tes UTBK vs Target",
        fontsize=10.2,
        fontweight="bold",
        color="#0F172A",
        pad=8,
    )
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
        edgecolor="#CBD5E1",
    )

    plt.tight_layout(h_pad=1.5)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=180)
    plt.close(fig)
    buf.seek(0)
    return buf


def buat_chart_perbandingan_to_pdf(
    df_cur: pd.DataFrame,
    df_base: pd.DataFrame,
    label_cur: str,
    label_base: str,
    has_cmp: bool,
    utbk_labels: dict[str, str],
    target_skor: float,
) -> io.BytesIO:
    sub_cols = list(utbk_labels.keys())
    short_names = ["PU", "PK", "PPU", "PBM", "Lit.Indo", "Lit.Ing", "PM"]
    vals_cur = [float(df_cur[c].mean()) for c in sub_cols]

    fig, ax = plt.subplots(figsize=(8.2, 3.1), dpi=180)
    fig.patch.set_facecolor("#F5FAFF")
    ax.set_facecolor("#FFFFFF")

    x = list(range(len(short_names)))
    if has_cmp and not df_base.empty:
        vals_base = [float(df_base[c].mean()) for c in sub_cols]
        w = 0.36
        bars1 = ax.bar([i - w / 2 for i in x], vals_base, width=w, color="#94A3B8", label=label_base, zorder=3)
        bars2 = ax.bar([i + w / 2 for i in x], vals_cur, width=w, color="#0284C7", label=label_cur, zorder=3)
        for b in bars1:
            ax.text(
                b.get_x() + b.get_width() / 2,
                b.get_height() + 8,
                f"{b.get_height():.0f}",
                ha="center",
                va="bottom",
                fontsize=7,
                color="#475569",
            )
        for b in bars2:
            ax.text(
                b.get_x() + b.get_width() / 2,
                b.get_height() + 8,
                f"{b.get_height():.0f}",
                ha="center",
                va="bottom",
                fontsize=7.2,
                fontweight="bold",
                color="#0369A1",
            )
        max_bar = max(max(vals_base), max(vals_cur), target_skor)
    else:
        bars2 = ax.bar(x, vals_cur, width=0.46, color="#0284C7", label=label_cur, zorder=3)
        for b in bars2:
            ax.text(
                b.get_x() + b.get_width() / 2,
                b.get_height() + 8,
                f"{b.get_height():.0f}",
                ha="center",
                va="bottom",
                fontsize=7.5,
                fontweight="bold",
                color="#0369A1",
            )
        max_bar = max(max(vals_cur), target_skor)

    ax.axhline(
        target_skor,
        color="#059669",
        linestyle="--",
        linewidth=1.5,
        label=f"Target UTBK ({target_skor:g})",
        zorder=4,
    )
    ax.set_xticks(x)
    ax.set_xticklabels(short_names, fontsize=8.5, fontweight="bold", color="#1E293B")
    ax.set_ylim(0, min(1000, max_bar + 85))
    ax.set_ylabel("Skor Sub-tes", fontsize=8.5, color="#334155")
    ax.set_title(
        f"Perbandingan Skor Sub-tes: {label_cur}" + (f" vs {label_base}" if has_cmp else ""),
        fontsize=10,
        fontweight="bold",
        color="#0F172A",
        pad=8,
    )
    ax.grid(axis="y", linestyle="--", alpha=0.5, color="#CBD5E1", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper right", fontsize=7.6, frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1")

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=180)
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
                pdf_text(
                    "Laporan Evaluasi & Analisis Nilai UTBK (Diagram, Perbandingan TO, Analisis AI & Rekap)"
                ),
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
            pdf_text(f"Laporan Evaluasi UTBK | Dicetak {date.today().strftime('%d-%m-%Y')}"),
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

    mean_sub = df_capai[col_db].mean()
    max_sub = df_capai[col_db].max()
    dom_kat = df_capai[col_db].apply(kategorikan_skor).value_counts().idxmax()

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
        pdf_text(f"Dominan: {dom_kat}  |  Tertinggi: {max_sub:g}  |  Sorotan 5 Tertinggi:"),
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
    utbk_labels: dict[str, str],
    target_skor: float = 750.0,
    sertakan_perbandingan: bool = True,
    eval_to_utama: str | None = None,
    eval_to_pembanding: str | None = None,
    sisa_to_target: int = 3,
    hasil_analisis_ai: str = "",
) -> bytes:
    df_capai = filtered_df.copy()
    if sel_to_fokus not in ("Semua TO", "Semua TO Terpilih"):
        df_capai = df_capai[df_capai["nama_to"] == sel_to_fokus]
    if df_capai.empty:
        df_capai = filtered_df.copy()

    urutan_to = urutkan_seri_to(filtered_df)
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
    img_tren_utbk = buat_chart_tren_utbk_pdf(
        filtered_df, urutan_to, utbk_labels, is_single_student, target_skor=target_skor
    )

    pdf = LaporanUTBKPDF(orientation="P", unit="mm", format="A4")
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_margins(12, 12, 12)

    # --- HALAMAN 1: HEADER & RINGKASAN ---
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
        186,
        4.5,
        pdf_text(
            "Keterangan Diagram: Grafik donat mengelompokkan skor rata-rata UTBK siswa ke dalam interval skala 50. "
            "Angka di bagian tengah menunjukkan nilai rata-rata keseluruhan sampel aktif."
        ),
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

    # --- HALAMAN 2 & 3: RINCIAN 7 SUB-TES ---
    subtest_items = list(utbk_labels.items())
    w_card, h_card, gap_x, gap_y = 90.0, 96.0, 6.0, 5.0

    pdf.add_page()
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        0,
        6.5,
        pdf_text(f"3. Rincian Diagram & Tabel Sorotan 7 Sub-tes UTBK (Bagian 1/2) - {sel_to_fokus}"),
        ln=True,
    )
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(
        0,
        5,
        pdf_text("Setiap kartu memuat diagram donat sebaran skor skala 50, nilai rata-rata sub-tes, serta 5 capaian tertinggi."),
        ln=True,
    )
    pdf.ln(2)

    y_grid_start = pdf.get_y()
    for idx in range(4):
        col_db, label_sub = subtest_items[idx]
        xc = 12.0 + (idx % 2) * (w_card + gap_x)
        yc = y_grid_start + (idx // 2) * (h_card + gap_y)
        gambar_kartu_subtes_pdf(pdf, xc, yc, w_card, h_card, idx + 1, label_sub, col_db, df_capai)

    pdf.add_page()
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        0,
        6.5,
        pdf_text(f"3. Rincian Diagram & Tabel Sorotan 7 Sub-tes UTBK (Bagian 2/2) - {sel_to_fokus}"),
        ln=True,
    )
    pdf.ln(1.5)

    y_grid_start2 = pdf.get_y()
    for idx in range(4, 7):
        local_idx = idx - 4
        col_db, label_sub = subtest_items[idx]
        xc = 12.0 + (local_idx % 2) * (w_card + gap_x)
        yc = y_grid_start2 + (local_idx // 2) * (h_card + gap_y)
        gambar_kartu_subtes_pdf(pdf, xc, yc, w_card, h_card, idx + 1, label_sub, col_db, df_capai)

    x_note = 12.0 + (w_card + gap_x)
    y_note = y_grid_start2 + (h_card + gap_y)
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
        f"Rata-rata saat ini {mean_utbk:.2f} "
        f"({'kurang ' + f'{gap_target_pdf:.2f}' if gap_target_pdf > 0 else 'surplus ' + f'{abs(gap_target_pdf):.2f}'} poin dari target)."
    )
    pdf.set_xy(x_note + 3.5, y_note + 11)
    pdf.set_font("Helvetica", "", 8.2)
    pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(w_card - 7, 4.6, pdf_text(narasi_sub))

    # --- HALAMAN 4: TABEL SKALA 50 & GRAFIK TREN ---
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        0,
        6.5,
        pdf_text(f"4. Tabel Ringkasan Ketercapaian Skala 50 (Rata-rata & 7 Sub-tes) - {sel_to_fokus}"),
        ln=True,
    )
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
        vc = df_capai[col_db].apply(kategorikan_skor).value_counts()

        pdf.set_font("Helvetica", "B" if idx_r == 0 else "", 6.8)
        pdf.set_text_color(2, 132, 199) if idx_r == 0 else pdf.set_text_color(15, 23, 42)
        pdf.cell(col_w_mat[0], 5.8, pdf_text(label_sub[:24]), fill=fill_r)

        pdf.set_font("Helvetica", "", 6.4)
        pdf.set_text_color(30, 41, 59)
        for kat, cw in zip(URUTAN_KATEGORI, col_w_mat[1:]):
            jml = int(vc.get(kat, 0))
            pct = (jml / len(df_capai) * 100) if len(df_capai) > 0 else 0
            pdf.cell(cw, 5.8, f"{jml} ({pct:.0f}%)" if jml > 0 else "0 (0%)", fill=fill_r, align="R")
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

    # --- HALAMAN 5: DAFTAR CAPAIAN LENGKAP ---
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        0,
        6.5,
        pdf_text(f"6. Daftar Capaian Skor UTBK Lengkap (Rata-rata & 7 Sub-tes) - {sel_to_fokus}"),
        ln=True,
    )
    pdf.set_font("Helvetica", "", 8.3)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(0, 4.8, pdf_text("Diurutkan berdasarkan Rata-rata Skor UTBK tertinggi ke terendah."), ln=True)
    pdf.ln(1.5)

    df_lampiran = df_capai.sort_values(by="total_utbk", ascending=False).reset_index(drop=True)
    col_w_lamp = [9, 44, 19, 22, 11.5, 11.5, 11.5, 11.5, 12.5, 12.5, 11.5, 19.0]
    headers_lamp = ["No", "Nama Siswa", "NIS", "Seri TO", "PU", "PK", "PPU", "PBM", "L.Ind", "L.Ing", "PM", "Rata2"]

    def cetak_header_lampiran() -> None:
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
        for idx_c, col_sub in enumerate(SUB_UTBK_COLS, start=4):
            pdf.cell(col_w_lamp[idx_c], 5.6, f"{r[col_sub]:g}", fill=fill_row, align="R")

        pdf.set_font("Helvetica", "B", 7.4)
        pdf.set_text_color(2, 132, 199)
        pdf.cell(col_w_lamp[11], 5.6, f"{r['total_utbk']:.2f}", fill=fill_row, align="R")
        pdf.ln()

    # --- HALAMAN 6: REKAP PERINGKAT PER SUB-TES ---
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
            right_col_db, right_label, right_df = "", "", pd.DataFrame()

        if pdf.get_y() > 245:
            pdf.add_page()

        def cetak_judul_dan_header_pasangan() -> None:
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

    # --- BAB 8: EVALUASI PERBANDINGAN ANTAR TO & PROYEKSI TARGET ---
    if sertakan_perbandingan and urutan_to:
        pdf.add_page()
        to_utama = eval_to_utama if (eval_to_utama in urutan_to) else urutan_to[-1]
        idx_u = urutan_to.index(to_utama)
        to_sebelumnya = urutan_to[:idx_u]

        if len(urutan_to) >= 2:
            if eval_to_pembanding == "Rata-rata Semua TO Sebelumnya" and to_sebelumnya:
                df_base = filtered_df[filtered_df["nama_to"].isin(to_sebelumnya)]
                label_base = f"Rata-rata {len(to_sebelumnya)} TO Sebelumnya"
            elif eval_to_pembanding in urutan_to and eval_to_pembanding != to_utama:
                df_base = filtered_df[filtered_df["nama_to"] == eval_to_pembanding]
                label_base = eval_to_pembanding
            else:
                fallback_cmp = (
                    to_sebelumnya[-1]
                    if to_sebelumnya
                    else [t for t in urutan_to if t != to_utama][-1]
                )
                df_base = filtered_df[filtered_df["nama_to"] == fallback_cmp]
                label_base = fallback_cmp
            has_cmp = not df_base.empty
        else:
            df_base = pd.DataFrame()
            label_base = "-"
            has_cmp = False

        df_cur = filtered_df[filtered_df["nama_to"] == to_utama]
        skor_cur = float(df_cur["total_utbk"].mean())
        skor_base = float(df_base["total_utbk"].mean()) if has_cmp else skor_cur
        delta_u = skor_cur - skor_base
        pct_u = (delta_u / skor_base * 100.0) if (has_cmp and skor_base > 0) else 0.0

        seri_hist = [
            float(filtered_df[filtered_df["nama_to"] == t]["total_utbk"].mean())
            for t in urutan_to[: idx_u + 1]
        ]
        avg_growth = (seri_hist[-1] - seri_hist[0]) / (len(seri_hist) - 1) if len(seri_hist) >= 2 else 0.0

        sisa_to_valid = max(1, int(sisa_to_target))
        gap_u = target_skor - skor_cur
        req_per_to = max(0.0, gap_u) / float(sisa_to_valid)

        pdf.set_font("Helvetica", "B", 11.5)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(0, 6.5, pdf_text(f"8. Evaluasi Perbandingan Antar TO & Proyeksi Target ({to_utama})"), ln=True)

        if gap_u <= 0:
            ket_target = f"Target {target_skor:g} telah tercapai (surplus +{abs(gap_u):.2f} poin)."
        else:
            est_seri = (
                f"+/- {math.ceil(gap_u / avg_growth)} seri TO lagi"
                if avg_growth > 0.05
                else "perlu akselerasi sub-tes prioritas"
            )
            ket_target = (
                f"Masih memerlukan +{gap_u:.2f} poin untuk mencapai target {target_skor:g}, "
                f"atau rata-rata +{req_per_to:.2f} poin per seri dalam {sisa_to_valid} sisa TO ({est_seri})."
            )

        ket_cmp = (
            f"Evaluasi Utama: {to_utama} (Rata-rata {skor_cur:.2f})"
            + (
                f" dibandingkan dengan {label_base} ({skor_base:.2f}) mengalami perubahan {delta_u:+.2f} poin ({pct_u:+.1f}%). "
                if has_cmp
                else ". "
            )
            + f"Laju historis lintas {len(seri_hist)} TO: {avg_growth:+.2f} poin/TO. {ket_target}"
        )
        pdf.set_fill_color(248, 250, 252)
        pdf.set_draw_color(203, 213, 225)
        pdf.set_font("Helvetica", "", 8.6)
        pdf.set_text_color(30, 41, 59)
        pdf.multi_cell(186, 4.8, pdf_text(ket_cmp), border=1, fill=True)
        pdf.ln(3)

        img_cmp_pdf = buat_chart_perbandingan_to_pdf(
            df_cur, df_base, to_utama, label_base, has_cmp, utbk_labels, target_skor
        )
        y_img_cmp = pdf.get_y()
        pdf.image(img_cmp_pdf, x=13, y=y_img_cmp, w=182)
        pdf.set_y(y_img_cmp + 72)

        pdf.set_font("Helvetica", "B", 9.5)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(0, 6, pdf_text("Tabel Detail Perbandingan Sub-tes & Kebutuhan Poin Target"), ln=True)

        cw_cmp = [48.0, 21.0, 21.0, 19.0, 17.0, 17.0, 21.0, 22.0]
        hdr_cmp = ["Komponen / Sub-tes", "Pembanding", "Evaluasi", "Delta", "Ubah %", "Target", "Gap Target", "Wajib/TO"]

        pdf.set_fill_color(228, 240, 253)
        pdf.set_text_color(3, 105, 161)
        pdf.set_font("Helvetica", "B", 7.2)
        for idx_h, (h_txt, cw) in enumerate(zip(hdr_cmp, cw_cmp)):
            pdf.cell(cw, 6.0, pdf_text(h_txt), fill=True, align="L" if idx_h == 0 else "R")
        pdf.ln()

        baris_cmp_pdf = [("total_utbk", "RATA-RATA SKOR UTBK")] + list(utbk_labels.items())
        for idx_r, (col_db, label_sub) in enumerate(baris_cmp_pdf):
            fill_r = idx_r % 2 == 1
            pdf.set_fill_color(244, 248, 254)
            v_c = float(df_cur[col_db].mean())
            v_b = float(df_base[col_db].mean()) if has_cmp else v_c
            d_s = v_c - v_b
            p_s = (d_s / v_b * 100.0) if (has_cmp and v_b > 0) else 0.0
            g_s = target_skor - v_c
            w_s = max(0.0, g_s) / float(sisa_to_valid)

            is_tot = idx_r == 0
            pdf.set_font("Helvetica", "B" if is_tot else "", 7.3)
            pdf.set_text_color(2, 132, 199) if is_tot else pdf.set_text_color(30, 41, 59)
            pdf.cell(cw_cmp[0], 5.8, pdf_text(label_sub[:28]), fill=fill_r)

            pdf.set_font("Helvetica", "B" if is_tot else "", 7.3)
            pdf.set_text_color(30, 41, 59)
            pdf.cell(cw_cmp[1], 5.8, f"{v_b:.2f}" if has_cmp else "-", fill=fill_r, align="R")
            pdf.cell(cw_cmp[2], 5.8, f"{v_c:.2f}", fill=fill_r, align="R")
            pdf.cell(cw_cmp[3], 5.8, f"{d_s:+.2f}" if has_cmp else "-", fill=fill_r, align="R")
            pdf.cell(cw_cmp[4], 5.8, f"{p_s:+.1f}%" if has_cmp else "-", fill=fill_r, align="R")
            pdf.cell(cw_cmp[5], 5.8, f"{target_skor:g}", fill=fill_r, align="R")
            pdf.cell(cw_cmp[6], 5.8, f"+{abs(g_s):.2f}" if g_s <= 0 else f"-{g_s:.2f}", fill=fill_r, align="R")
            pdf.cell(cw_cmp[7], 5.8, f"+{w_s:.2f}" if g_s > 0 else "Tercapai", fill=fill_r, align="R")
            pdf.ln()

    # --- BAB 9: HASIL ANALISIS & STRATEGI BELAJAR GEMINI AI ---
    if hasil_analisis_ai and hasil_analisis_ai.strip():
        pdf.add_page()
        nomor_bab_ai = "9" if (sertakan_perbandingan and urutan_to) else "8"
        pdf.set_font("Helvetica", "B", 11.5)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(
            0,
            6.5,
            pdf_text(f"{nomor_bab_ai}. Analisis Cerdas & Rekomendasi Strategi Belajar (Gemini AI)"),
            ln=True,
        )
        pdf.set_font("Helvetica", "I", 8.3)
        pdf.set_text_color(71, 85, 105)
        pdf.cell(
            0,
            4.8,
            pdf_text("Evaluasi strategis berdasarkan tren capaian skor, sub-tes prioritas, dan target UTBK."),
            ln=True,
        )
        pdf.ln(2.5)
        tulis_markdown_ke_pdf(pdf, hasil_analisis_ai)

    return bytes(pdf.output())


# ==============================================================================
# 8. INTEGRASI GEMINI AI: MEMORI DATA CACHE + PARALLEL 3-API RACING
# ==============================================================================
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
        return GEMINI_MODEL_OPTIONS.copy(), None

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
            if hasil_gabungan:
                break
        except Exception as e:
            last_err = str(e)

    terurut: list[str] = list(GEMINI_MODEL_OPTIONS)
    for m in hasil_gabungan:
        if m.lower() not in MODEL_KUOTA_NOL and m not in terurut:
            terurut.append(m)

    return terurut, last_err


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
        f"- {seri}: Rata-rata {filtered_df[filtered_df['nama_to'] == seri]['total_utbk'].mean():.2f} "
        f"({len(filtered_df[filtered_df['nama_to'] == seri])} data)"
        for seri in urutan_to
    ]

    baris_kategori = []
    for kat_val, grp_kat in filtered_df.groupby("kategori"):
        baris_kategori.append(
            f"- {kat_val} ({grp_kat['nama'].nunique()} siswa, {len(grp_kat)} record): "
            f"Rata2 Total={grp_kat['total_utbk'].mean():.2f} | "
            f"PU={grp_kat['utbk_pu'].mean():.1f}, PK={grp_kat['utbk_pk'].mean():.1f}, "
            f"PPU={grp_kat['utbk_ppu'].mean():.1f}, PBM={grp_kat['utbk_pbm'].mean():.1f}, "
            f"Lit.Indo={grp_kat['utbk_lit_indo'].mean():.1f}, Lit.Ing={grp_kat['utbk_lit_ing'].mean():.1f}, "
            f"PM={grp_kat['utbk_pm'].mean():.1f}"
        )

    to_terakhir = urutan_to[-1]
    df_last = filtered_df[filtered_df["nama_to"] == to_terakhir]
    baris_subtes = []
    baris_top_subtes = []

    for col_db, label_sub in utbk_labels.items():
        if col_db not in filtered_df.columns:
            continue
        mean_last = float(df_last[col_db].mean())
        mean_all = float(filtered_df[col_db].mean())
        baris_subtes.append(
            f"- {label_sub}: TO Terakhir ({to_terakhir}) = {mean_last:.2f} | Rata-rata Semua TO = {mean_all:.2f}"
        )

        top5_rekor = filtered_df.sort_values(by=col_db, ascending=False).head(5)
        list_rekor = [
            f"{i}. {r['nama']} ({r['nama_to']}: {round(float(r[col_db]), 2):g})"
            for i, (_, r) in enumerate(top5_rekor.iterrows(), start=1)
        ]

        top3_avg = (
            filtered_df.groupby("nama", as_index=False)[col_db]
            .mean()
            .sort_values(by=col_db, ascending=False)
            .head(3)
        )
        list_avg = [
            f"{r['nama']} (rata2 {float(r[col_db]):.2f})"
            for _, r in top3_avg.iterrows()
        ]

        baris_top_subtes.append(
            f"- {label_sub}:\n"
            f"  * Rekor Tertinggi: {', '.join(list_rekor)}\n"
            f"  * Rata-rata Siswa Tertinggi: {', '.join(list_avg)}"
        )

    baris_progres_siswa = []
    for (nis_val, nama_val), grp_s in filtered_df.groupby(["nis", "nama"]):
        grp_sorted = grp_s.copy()
        grp_sorted["_ord"] = grp_sorted["nama_to"].astype(str).map(lambda x: order_map.get(x, 999))
        grp_sorted = grp_sorted.sort_values("_ord")

        skor_awal = float(grp_sorted.iloc[0]["total_utbk"])
        skor_akhir = float(grp_sorted.iloc[-1]["total_utbk"])
        delta_s = skor_akhir - skor_awal
        jejak = " -> ".join(
            f"{r['nama_to']}:{float(r['total_utbk']):.1f}" for _, r in grp_sorted.iterrows()
        )
        baris_progres_siswa.append(
            f"- {nama_val} ({nis_val}): Rata2={grp_sorted['total_utbk'].mean():.2f}, "
            f"Perubahan Awal->Akhir={delta_s:+.2f} [{jejak}]"
        )

    df_raw_sorted = filtered_df.copy()
    df_raw_sorted["_ord"] = df_raw_sorted["nama_to"].astype(str).map(lambda x: order_map.get(x, 999))
    df_raw_sorted = df_raw_sorted.sort_values(["_ord", "total_utbk"], ascending=[True, False])

    batas_record = 120
    df_kirim = df_raw_sorted.head(batas_record)
    baris_mentah = [
        f"{r['nama']} | {r['nis']} | {r['kategori']} | {r['nama_to']} | "
        f"PU={r['utbk_pu']:g}, PK={r['utbk_pk']:g}, PPU={r['utbk_ppu']:g}, PBM={r['utbk_pbm']:g}, "
        f"L.Ind={r['utbk_lit_indo']:g}, L.Ing={r['utbk_lit_ing']:g}, PM={r['utbk_pm']:g} | "
        f"Rata2={float(r['total_utbk']):.2f}"
        for _, r in df_kirim.iterrows()
    ]
    catatan_potong = (
        f" (ditampilkan {batas_record} teratas dari {len(df_raw_sorted)} record)"
        if len(df_raw_sorted) > batas_record
        else f" (total {len(df_raw_sorted)} record lengkap)"
    )

    konteks_subjek = (
        f"Individu Siswa: {sel_siswa}"
        if sel_siswa != "Semua Siswa"
        else f"Kelompok / Kelas ({filtered_df['nama'].nunique()} siswa, total {len(filtered_df)} record)"
    )

    return (
        f"Subjek Evaluasi: {konteks_subjek}\n"
        f"Kategori Filter: {sel_kategori}\n"
        f"Target Skor UTBK: {target_skor:g}\n"
        f"Statistik Keseluruhan: Rata-rata = {mean_total:.2f}, "
        f"Tertinggi = {max_total:.2f} ({best_rec['nama']} - {best_rec['nama_to']}), "
        f"Terendah = {min_total:.2f} ({worst_rec['nama']} - {worst_rec['nama_to']}), "
        f"Selisih ke Target = {gap_target:+.2f} poin\n\n"
        f"Perkembangan Antar Seri TO:\n{chr(10).join(baris_tren)}\n\n"
        f"Perbandingan per Kategori Peserta:\n{chr(10).join(baris_kategori)}\n\n"
        f"Rata-rata Skor Sub-tes UTBK:\n{chr(10).join(baris_subtes)}\n\n"
        f"Sorotan Peraih Skor Tertinggi per Sub-tes (Data Diagram):\n{chr(10).join(baris_top_subtes)}\n\n"
        f"Jejak Perkembangan & Konsistensi Tiap Siswa:\n{chr(10).join(baris_progres_siswa)}\n\n"
        f"Dataset Mentah Lengkap Per Record{catatan_potong}:\n{chr(10).join(baris_mentah)}"
    ).strip()


def _is_fatal_auth_error(err_str: str) -> bool:
    up = err_str.upper()
    kata_fatal = (
        "API_KEY_INVALID",
        "API KEY NOT VALID",
        "PERMISSION_DENIED",
        "INVALID_ARGUMENT",
        "401",
        "403",
    )
    return any(k in up for k in kata_fatal)


def _is_transient_or_fallback_error(err_str: str) -> bool:
    up = err_str.upper()
    kata_lanjut = (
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
    return any(k in up for k in kata_lanjut)


def _ringkas_kode_error(err_str: str) -> str:
    up = err_str.upper()
    if "503" in up or "UNAVAILABLE" in up or "HIGH DEMAND" in up:
        return "503 Server Sibuk"
    if "429" in up or "RESOURCE_EXHAUSTED" in up or "QUOTA" in up:
        return "429 Batas Kuota"
    if "404" in up or "NOT_FOUND" in up or "NO LONGER AVAILABLE" in up:
        return "404 Tidak Tersedia"
    if "504" in up or "TIMEOUT" in up or "DEADLINE_EXCEEDED" in up:
        return "504 Timeout"
    return err_str[:90]


def _bangun_prompt_gemini(
    ringkasan_statistik: str,
    sel_siswa: str,
    target_skor: float,
    catatan_tambahan: str = "",
    paksa_laporan_formal: bool = False,
) -> tuple[str, bool]:
    pertanyaan_user = "" if paksa_laporan_formal else catatan_tambahan.strip()

    if pertanyaan_user:
        subjek_konteks = (
            f"siswa **{sel_siswa}**"
            if sel_siswa != "Semua Siswa"
            else "kelompok/kelas sesuai filter aktif di dashboard"
        )
        prompt = (
            f"Anda adalah Konsultan Akademik, Analis Data UTBK SNBT, dan Mentor Pendidikan cerdas yang terintegrasi di dalam Dashboard Evaluasi Nilai UTBK.\n"
            f"Subjek yang sedang dilihat pengguna di dashboard adalah {subjek_konteks} dengan target skor **{target_skor:g}**.\n\n"
            f"Pertanyaan / Permintaan Pengguna:\n"
            f"\"{pertanyaan_user}\"\n\n"
            f"Referensi Dataset Aktual dari Dashboard:\n"
            f"{ringkasan_statistik}\n\n"
            f"Instruksi Kerja:\n"
            f"- Sesuaikan gaya, struktur, dan kedalaman jawaban sepenuhnya dengan apa yang ditanyakan pengguna.\n"
            f"- Gabungkan fakta & angka aktual dari dataset di atas dengan pengetahuan umum Anda (seperti peta persaingan PTN/SNBT, kecocokan jurusan berdasarkan keunggulan sub-tes, strategi belajar, maupun analisis data).\n"
            f"- Jika pengguna menanyakan peluang lolos PTN tertentu (misalnya UI, ITB, UGM, IPB, dll.) atau rekomendasi kampus/jurusan, evaluasi seluruh siswa atau siswa terpilih berdasarkan rata-rata skor, tren kenaikan, dan keunggulan sub-tes aktual dalam dataset, lalu kelompokkan ke dalam tingkat peluang (peluang kuat, kompetitif/rasional, dan butuh akselerasi) beserta catatan bahwa ambang skor SNBT bersifat estimasi.\n"
            f"- Gunakan bahasa Indonesia yang natural, tajam, dan terstruktur rapi (Markdown), tanpa basa-basi pembuka."
        ).strip()
        return prompt, False

    gaya_bahasa = (
        f"Berikan evaluasi personal langsung untuk siswa **{sel_siswa}** dengan gaya mentor UTBK yang objektif, tajam, dan memotivasi."
        if sel_siswa != "Semua Siswa"
        else "Berikan evaluasi tingkat kelas/kelompok untuk pengajar/admin dengan gaya analis akademik yang sistematis."
    )
    prompt = (
        f"Anda adalah Konsultan & Analis Data Evaluasi UTBK SNBT profesional.\n"
        f"{gaya_bahasa}\n\n"
        f"Berikut adalah dataset lengkap hasil Try Out UTBK aktual:\n"
        f"{ringkasan_statistik}\n\n"
        f"Susun analisis dalam bahasa Indonesia menggunakan format Markdown yang rapi dengan struktur berikut:\n"
        f"1. **Ringkasan Eksekutif & Status Target ({target_skor:g})**: Evaluasi posisi skor saat ini terhadap target, peraih skor tertinggi/terendah, dan konsistensi tren antar TO.\n"
        f"2. **Diagnosis Kekuatan & Kelemahan Sub-tes**: Identifikasi 2 sub-tes penopang skor utama dan 2 sub-tes penghambat (bottleneck) beserta dampak poinnya.\n"
        f"3. **Simulasi Strategi Pengejaran Target**: Hitung pembagian kenaikan poin yang paling realistis pada tiap sub-tes agar rata-rata menembus {target_skor:g}.\n"
        f"4. **Rencana Aksi Belajar Konkret (2 Minggu ke Depan)**: Berikan 3-4 langkah latihan spesifik berdasarkan sub-tes terlemah tersebut.\n\n"
        f"Gunakan nama siswa dan angka presisi yang ada pada dataset di atas, serta hindari basa-basi pembuka/penutup."
    ).strip()
    return prompt, True


def _eksekusi_satu_worker_api(
    worker_idx: int,
    slot_label: str,
    api_key: str,
    kandidat_model_worker: list[str],
    prompt: str,
) -> dict:
    """Menjalankan 1 jalur API secara paralel dan mencatat durasi respons."""
    t_mulai = time.perf_counter()
    log_err: list[str] = []
    last_err = ""

    try:
        client = genai.Client(api_key=api_key)
    except Exception as e_cli:
        return {
            "ok": False,
            "worker_idx": worker_idx,
            "slot_label": slot_label,
            "error": f"Gagal inisialisasi klien: {e_cli}",
            "elapsed_sec": round(time.perf_counter() - t_mulai, 2),
        }

    for m_try in kandidat_model_worker[:5]:
        prompt_kirim = prompt[:36000] if m_try.lower().startswith("gemma-") else prompt
        try:
            response = client.models.generate_content(model=m_try, contents=prompt_kirim)
            if response and response.text:
                durasi = round(time.perf_counter() - t_mulai, 2)
                return {
                    "ok": True,
                    "worker_idx": worker_idx,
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
                    "slot_label": slot_label,
                    "error": f"Autentikasi bermasalah: {last_err}",
                    "elapsed_sec": round(time.perf_counter() - t_mulai, 2),
                }
            if _is_transient_or_fallback_error(last_err):
                log_err.append(f"{m_try} ({_ringkas_kode_error(last_err)})")
                continue
            return {
                "ok": False,
                "worker_idx": worker_idx,
                "slot_label": slot_label,
                "error": f"{m_try}: {last_err}",
                "elapsed_sec": round(time.perf_counter() - t_mulai, 2),
            }

    ringkas = ", ".join(log_err) if log_err else last_err
    return {
        "ok": False,
        "worker_idx": worker_idx,
        "slot_label": slot_label,
        "error": f"Padat / kuota sementara habis ({ringkas})",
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
    1. Mengecek Memori Data & Memori Jawaban AI (RAM + SQLite) terlebih dahulu agar instan.
    2. Jika belum ada di memori (atau bypass_cache=True), memanggil hingga 3 API/jalur sekaligus
       secara paralel (ThreadPoolExecutor), mengurutkan hasil dari yang paling cepat selesai
       sebagai jawaban utama, dan menyimpan sisanya sebagai jawaban alternatif.
    """
    t0_total = time.perf_counter()
    pertanyaan_bersih = "" if paksa_laporan_formal else catatan_tambahan.strip()
    is_formal = not bool(pertanyaan_bersih)

    data_fp = buat_fingerprint_dataset(filtered_df)
    cache_key = buat_cache_key_ai(
        data_fp=data_fp,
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
    prompt, is_formal = _bangun_prompt_gemini(
        ringkasan_statistik=ringkasan_stat,
        sel_siswa=sel_siswa,
        target_skor=target_skor,
        catatan_tambahan=catatan_tambahan,
        paksa_laporan_formal=paksa_laporan_formal,
    )

    daftar_aktif, _ = get_daftar_model_gemini_tersedia()
    pool_model: list[str] = []
    for m in ([model_name.strip()] if model_name and model_name.strip() else []) + GEMINI_MODEL_OPTIONS + daftar_aktif:
        if m and m.lower() not in MODEL_KUOTA_NOL and m not in pool_model:
            pool_model.append(m)
    if not pool_model:
        pool_model = GEMINI_MODEL_OPTIONS.copy()

    # Susun 3 tugas paralel:
    # - Jika tersedia 2 atau 3 API Key berbeda -> masing-masing slot API berlomba secara paralel.
    # - Jika hanya 1 API Key tersedia -> 3 jalur paralel berlomba menggunakan 3 model teratas berbeda.
    worker_tasks: list[tuple[int, str, str, list[str]]] = []
    if len(all_keys) >= 2:
        for idx_k, (lbl_k, val_k) in enumerate(all_keys[:MAX_PARALLEL_APIS], start=1):
            # Rotasi urutan fallback tiap key agar tidak bertabrakan pada model yang sama jika sibuk
            if idx_k == 1:
                kand_m = pool_model
            else:
                shift = (idx_k - 1) % len(pool_model)
                kand_m = [pool_model[0]] + pool_model[shift:] + pool_model[1:shift]
            worker_tasks.append((idx_k, lbl_k, val_k, kand_m))
    else:
        lbl_single, val_single = all_keys[0]
        jumlah_jalur = min(MAX_PARALLEL_APIS, max(1, len(pool_model)))
        for idx_w in range(jumlah_jalur):
            m_utama_w = pool_model[idx_w]
            sisa_m = [m for m in pool_model if m != m_utama_w]
            kand_m = [m_utama_w] + sisa_m
            worker_tasks.append((idx_w + 1, f"{lbl_single} • Jalur #{idx_w + 1}", val_single, kand_m))

    sukses_terurut: list[dict] = []
    gagal_list: list[dict] = []

    with ThreadPoolExecutor(max_workers=len(worker_tasks)) as executor:
        futures = [
            executor.submit(
                _eksekusi_satu_worker_api,
                w_idx,
                w_lbl,
                w_key,
                w_models,
                prompt,
            )
            for (w_idx, w_lbl, w_key, w_models) in worker_tasks
        ]
        # as_completed() menangkap hasil sesuai urutan siapa yang PALING CEPAT selesai
        for fut in as_completed(futures):
            res = fut.result()
            if res.get("ok"):
                res["rank"] = len(sukses_terurut) + 1
                sukses_terurut.append(res)
            else:
                gagal_list.append(res)

    if not sukses_terurut:
        err_msgs = "; ".join(f"[{g['slot_label']}] {g['error']}" for g in gagal_list)
        return {
            "ok": False,
            "from_cache": False,
            "error": f"Seluruh {len(worker_tasks)} jalur API paralel gagal merespons: {err_msgs}",
            "responses": [],
        }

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
        responses=sukses_terurut,
    )

    return {
        "ok": True,
        "from_cache": False,
        "cache_source": "live_parallel",
        "cache_key": cache_key,
        "created_at": datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
        "responses": sukses_terurut,
        "failed_workers": gagal_list,
        "total_workers": len(worker_tasks),
        "total_elapsed_sec": round(time.perf_counter() - t0_total, 2),
        "is_formal": is_formal,
        "pertanyaan": pertanyaan_bersih,
        "error": None,
    }
    # ==============================================================================
# 6. HELPER VISUALISASI PLOTLY & TABEL HTML TANPA GARIS
# ==============================================================================
def terapkan_gaya_plotly(fig: go.Figure, height: int = 340, is_pie: bool = False) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="#F5FAFF",
        plot_bgcolor="#FFFFFF" if not is_pie else "#F5FAFF",
        font=dict(family="Inter, sans-serif", color="#1E293B", size=12),
        title_font=dict(size=15, color="#0F172A"),
        height=height,
        legend=dict(
            traceorder="normal",
            bgcolor="rgba(255, 255, 255, 0.92)",
            bordercolor="#CBE2F8",
            borderwidth=1,
            font=dict(size=11, color="#334155"),
        ),
        hoverlabel=dict(
            bgcolor="#FFFFFF",
            bordercolor="#0284C7",
            font=dict(family="Inter, sans-serif", size=12, color="#0F172A"),
        ),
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
            tickfont=dict(color="#334155"),
        )
        fig.update_yaxes(
            showgrid=True,
            gridcolor="rgba(148, 163, 184, 0.30)",
            zerolinecolor="#94A3B8",
            linecolor="#94A3B8",
            linewidth=1,
            mirror=True,
            tickfont=dict(color="#334155"),
        )
    return fig


def terapkan_zona_skor_grafik(
    fig: go.Figure, y_values: list[float], mode_skala: str = "dinamis"
) -> go.Figure:
    vals = [float(v) for v in y_values if pd.notna(v)]

    if mode_skala == "penuh":
        y_min, y_max = 0, 900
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
                opacity=0.14,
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
                    bgcolor="rgba(255, 255, 255, 0.78)",
                    bordercolor=warna_hex,
                    borderwidth=0.6,
                    borderpad=2,
                )

    fig.update_yaxes(range=[y_min, y_max], dtick=50)
    return fig


def render_legenda_zona_warna() -> None:
    chips = [
        f"<span class='zone-chip'>"
        f"<span class='zone-dot' style='background:{WARNA_KATEGORI[kat]};'></span>"
        f"{html.escape(kat)}"
        f"</span>"
        for kat in reversed(URUTAN_KATEGORI)
    ]
    st.markdown(
        f"<div class='zone-legend-bar'>"
        f"<span style='font-size:0.76rem; font-weight:700; color:#0F172A; margin-right:4px;'>🎨 Zona Warna Skor:</span>"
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
                f"• {r['nama']} ({r['nama_to']}: {round(r[col_db], 2):g})"
                for _, r in sub.head(10).iterrows()
            ]
            if jml > 10:
                daftar_item.append(f"• ...dan {jml - 10} lainnya")
            daftar_str = "<br>" + "<br>".join(daftar_item)
        else:
            daftar_str = "-"

        rows.append({"Kategori Skor": str(kat), "Jumlah": int(jml), "Daftar Siswa": str(daftar_str)})
    return pd.DataFrame(rows)


def buat_tabel_sorotan(df_sumber: pd.DataFrame, col_db: str) -> pd.DataFrame:
    sorotan_df = (
        df_sumber[["nama", "nama_to", col_db]]
        .sort_values(by=col_db, ascending=False)
        .head(5)
        .reset_index(drop=True)
    )
    sorotan_df.insert(0, "No.", [str(i) for i in range(1, len(sorotan_df) + 1)])
    sorotan_df.columns = ["No.", "Nama Siswa", "Seri TO", "Skor"]
    sorotan_df["Skor"] = sorotan_df["Skor"].apply(lambda x: f"{round(x, 2):g}")
    return sorotan_df


def buat_tabel_rekap_subtes(df_sumber: pd.DataFrame, col_db: str) -> pd.DataFrame:
    rekap_df = (
        df_sumber[["nama", "nama_to", col_db]]
        .sort_values(by=col_db, ascending=False)
        .reset_index(drop=True)
    )
    rekap_df.insert(0, "No.", [str(i) for i in range(1, len(rekap_df) + 1)])
    rekap_df.columns = ["No.", "Nama Siswa", "Seri TO", "Skor"]
    rekap_df["Skor"] = rekap_df["Skor"].apply(lambda x: f"{round(x, 2):g}")
    return rekap_df


def render_tabel_tanpa_garis(
    df_tabel: pd.DataFrame,
    height: int | None = None,
    right_cols: list[str] | None = None,
    accent_cols: list[str] | None = None,
    muted_cols: list[str] | None = None,
) -> None:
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


def urutkan_df_by_to(df_agg: pd.DataFrame, urutan_to: list[str]) -> pd.DataFrame:
    if df_agg.empty:
        return df_agg
    order_map = {str(val): idx for idx, val in enumerate(urutan_to)}
    out = df_agg.copy()
    out["nama_to"] = out["nama_to"].astype(str)
    out["_ord"] = out["nama_to"].map(lambda x: order_map.get(x, len(order_map)))
    out = out.sort_values("_ord", kind="mergesort").drop(columns=["_ord"]).reset_index(drop=True)
    return out


# ==============================================================================
# 7. GENERATOR LAPORAN PDF MULTI-HALAMAN (MATPLOTLIB + FPDF)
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
    mean_val = df_sumber["total_utbk"].mean()

    fig, ax = plt.subplots(figsize=(7.6, 3.35), dpi=180)
    fig.patch.set_facecolor("#F5FAFF")

    wedges, _ = ax.pie(
        sizes,
        colors=colors,
        startangle=90,
        counterclock=False,
        wedgeprops=dict(width=0.43, edgecolor="white", linewidth=2),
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
        title_fontsize=8.8,
    )
    ax.set_title(
        f"Proporsi Capaian Rata-rata Skor UTBK ({label_to})",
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
    mean_sub = df_sumber[col_db].mean()

    fig, ax = plt.subplots(figsize=(4.4, 2.2), dpi=190)
    fig.patch.set_facecolor("#F5FAFF")

    wedges, _ = ax.pie(
        sizes,
        colors=colors,
        startangle=90,
        counterclock=False,
        wedgeprops=dict(width=0.45, edgecolor="white", linewidth=1.5),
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
        fontsize=6.8,
    )
    ax.axis("equal")
    plt.tight_layout(pad=0.25)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=190)
    plt.close(fig)
    buf.seek(0)
    return buf


def _gambar_zona_matplotlib(ax, y_min: float, y_max: float) -> None:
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
                    bbox=dict(
                        boxstyle="round,pad=0.15",
                        facecolor="white",
                        edgecolor=warna_hex,
                        alpha=0.78,
                        lw=0.5,
                    ),
                    zorder=1,
                )


def buat_chart_tren_utbk_pdf(
    filtered_df: pd.DataFrame,
    urutan_to: list[str],
    utbk_labels: dict[str, str],
    is_single_student: bool,
    target_skor: float = 750.0,
) -> io.BytesIO:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.4, 5.4), dpi=180)
    fig.patch.set_facecolor("#F5FAFF")
    ax1.set_facecolor("#FFFFFF")
    ax2.set_facecolor("#FFFFFF")

    agg_total = filtered_df.groupby("nama_to", as_index=False).agg(
        mean_val=("total_utbk", "mean"),
        max_val=("total_utbk", "max"),
        min_val=("total_utbk", "min"),
    )
    agg_total = urutkan_df_by_to(agg_total, urutan_to)

    x_labels = agg_total["nama_to"].astype(str).tolist()
    y_mean = agg_total["mean_val"].tolist()

    if y_mean:
        min_ref = min(min(agg_total["min_val"]), target_skor - 50)
        max_ref = max(max(agg_total["max_val"]), target_skor + 20)
        y1_min = max(0, int((min_ref - 20) // 50) * 50)
        y1_max = min(1000, int(((max_ref + 30 + 49) // 50)) * 50)
        if y1_max - y1_min < 150:
            y1_max = min(1000, y1_min + 150)
        ax1.set_ylim(y1_min, y1_max)
        ax1.set_yticks(range(y1_min, y1_max + 1, 50))
        _gambar_zona_matplotlib(ax1, y1_min, y1_max)

    ax1.axhline(
        target_skor,
        color="#059669",
        linestyle="--",
        linewidth=1.5,
        label=f"Target UTBK ({target_skor:g})",
        zorder=2,
    )
    ax1.plot(
        x_labels,
        y_mean,
        marker="o",
        linewidth=2.4,
        color="#0F172A",
        label="Rata-rata Skor UTBK",
        zorder=3,
    )
    if not is_single_student and filtered_df["nama"].nunique() > 1:
        ax1.fill_between(
            x_labels,
            agg_total["min_val"].tolist(),
            agg_total["max_val"].tolist(),
            color="#0284C7",
            alpha=0.14,
            label="Rentang Min - Maks Siswa",
            zorder=2,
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
            zorder=4,
        )

    ax1.set_title(
        "Tren Rata-rata Skor UTBK Antar Seri TO vs Garis Target",
        fontsize=10.2,
        fontweight="bold",
        color="#0F172A",
        pad=8,
    )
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
        agg_sub = urutkan_df_by_to(agg_sub, urutan_to)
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
            zorder=3,
        )

    ax2.set_title(
        "Tren Rata-rata per Sub-tes UTBK vs Target",
        fontsize=10.2,
        fontweight="bold",
        color="#0F172A",
        pad=8,
    )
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
        edgecolor="#CBD5E1",
    )

    plt.tight_layout(h_pad=1.5)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=180)
    plt.close(fig)
    buf.seek(0)
    return buf


def buat_chart_perbandingan_to_pdf(
    df_cur: pd.DataFrame,
    df_base: pd.DataFrame,
    label_cur: str,
    label_base: str,
    has_cmp: bool,
    utbk_labels: dict[str, str],
    target_skor: float,
) -> io.BytesIO:
    sub_cols = list(utbk_labels.keys())
    short_names = ["PU", "PK", "PPU", "PBM", "Lit.Indo", "Lit.Ing", "PM"]
    vals_cur = [float(df_cur[c].mean()) for c in sub_cols]

    fig, ax = plt.subplots(figsize=(8.2, 3.1), dpi=180)
    fig.patch.set_facecolor("#F5FAFF")
    ax.set_facecolor("#FFFFFF")

    x = list(range(len(short_names)))
    if has_cmp and not df_base.empty:
        vals_base = [float(df_base[c].mean()) for c in sub_cols]
        w = 0.36
        bars1 = ax.bar([i - w / 2 for i in x], vals_base, width=w, color="#94A3B8", label=label_base, zorder=3)
        bars2 = ax.bar([i + w / 2 for i in x], vals_cur, width=w, color="#0284C7", label=label_cur, zorder=3)
        for b in bars1:
            ax.text(
                b.get_x() + b.get_width() / 2,
                b.get_height() + 8,
                f"{b.get_height():.0f}",
                ha="center",
                va="bottom",
                fontsize=7,
                color="#475569",
            )
        for b in bars2:
            ax.text(
                b.get_x() + b.get_width() / 2,
                b.get_height() + 8,
                f"{b.get_height():.0f}",
                ha="center",
                va="bottom",
                fontsize=7.2,
                fontweight="bold",
                color="#0369A1",
            )
        max_bar = max(max(vals_base), max(vals_cur), target_skor)
    else:
        bars2 = ax.bar(x, vals_cur, width=0.46, color="#0284C7", label=label_cur, zorder=3)
        for b in bars2:
            ax.text(
                b.get_x() + b.get_width() / 2,
                b.get_height() + 8,
                f"{b.get_height():.0f}",
                ha="center",
                va="bottom",
                fontsize=7.5,
                fontweight="bold",
                color="#0369A1",
            )
        max_bar = max(max(vals_cur), target_skor)

    ax.axhline(
        target_skor,
        color="#059669",
        linestyle="--",
        linewidth=1.5,
        label=f"Target UTBK ({target_skor:g})",
        zorder=4,
    )
    ax.set_xticks(x)
    ax.set_xticklabels(short_names, fontsize=8.5, fontweight="bold", color="#1E293B")
    ax.set_ylim(0, min(1000, max_bar + 85))
    ax.set_ylabel("Skor Sub-tes", fontsize=8.5, color="#334155")
    ax.set_title(
        f"Perbandingan Skor Sub-tes: {label_cur}" + (f" vs {label_base}" if has_cmp else ""),
        fontsize=10,
        fontweight="bold",
        color="#0F172A",
        pad=8,
    )
    ax.grid(axis="y", linestyle="--", alpha=0.5, color="#CBD5E1", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper right", fontsize=7.6, frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1")

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=180)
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
                pdf_text(
                    "Laporan Evaluasi & Analisis Nilai UTBK (Diagram, Perbandingan TO, Analisis AI & Rekap)"
                ),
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
            pdf_text(f"Laporan Evaluasi UTBK | Dicetak {date.today().strftime('%d-%m-%Y')}"),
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

    mean_sub = df_capai[col_db].mean()
    max_sub = df_capai[col_db].max()
    dom_kat = df_capai[col_db].apply(kategorikan_skor).value_counts().idxmax()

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
        pdf_text(f"Dominan: {dom_kat}  |  Tertinggi: {max_sub:g}  |  Sorotan 5 Tertinggi:"),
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
    utbk_labels: dict[str, str],
    target_skor: float = 750.0,
    sertakan_perbandingan: bool = True,
    eval_to_utama: str | None = None,
    eval_to_pembanding: str | None = None,
    sisa_to_target: int = 3,
    hasil_analisis_ai: str = "",
) -> bytes:
    df_capai = filtered_df.copy()
    if sel_to_fokus not in ("Semua TO", "Semua TO Terpilih"):
        df_capai = df_capai[df_capai["nama_to"] == sel_to_fokus]
    if df_capai.empty:
        df_capai = filtered_df.copy()

    urutan_to = urutkan_seri_to(filtered_df)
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
    img_tren_utbk = buat_chart_tren_utbk_pdf(
        filtered_df, urutan_to, utbk_labels, is_single_student, target_skor=target_skor
    )

    pdf = LaporanUTBKPDF(orientation="P", unit="mm", format="A4")
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_margins(12, 12, 12)

    # --- HALAMAN 1: HEADER & RINGKASAN ---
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
        186,
        4.5,
        pdf_text(
            "Keterangan Diagram: Grafik donat mengelompokkan skor rata-rata UTBK siswa ke dalam interval skala 50. "
            "Angka di bagian tengah menunjukkan nilai rata-rata keseluruhan sampel aktif."
        ),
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

    # --- HALAMAN 2 & 3: RINCIAN 7 SUB-TES ---
    subtest_items = list(utbk_labels.items())
    w_card, h_card, gap_x, gap_y = 90.0, 96.0, 6.0, 5.0

    pdf.add_page()
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        0,
        6.5,
        pdf_text(f"3. Rincian Diagram & Tabel Sorotan 7 Sub-tes UTBK (Bagian 1/2) - {sel_to_fokus}"),
        ln=True,
    )
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(
        0,
        5,
        pdf_text("Setiap kartu memuat diagram donat sebaran skor skala 50, nilai rata-rata sub-tes, serta 5 capaian tertinggi."),
        ln=True,
    )
    pdf.ln(2)

    y_grid_start = pdf.get_y()
    for idx in range(4):
        col_db, label_sub = subtest_items[idx]
        xc = 12.0 + (idx % 2) * (w_card + gap_x)
        yc = y_grid_start + (idx // 2) * (h_card + gap_y)
        gambar_kartu_subtes_pdf(pdf, xc, yc, w_card, h_card, idx + 1, label_sub, col_db, df_capai)

    pdf.add_page()
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        0,
        6.5,
        pdf_text(f"3. Rincian Diagram & Tabel Sorotan 7 Sub-tes UTBK (Bagian 2/2) - {sel_to_fokus}"),
        ln=True,
    )
    pdf.ln(1.5)

    y_grid_start2 = pdf.get_y()
    for idx in range(4, 7):
        local_idx = idx - 4
        col_db, label_sub = subtest_items[idx]
        xc = 12.0 + (local_idx % 2) * (w_card + gap_x)
        yc = y_grid_start2 + (local_idx // 2) * (h_card + gap_y)
        gambar_kartu_subtes_pdf(pdf, xc, yc, w_card, h_card, idx + 1, label_sub, col_db, df_capai)

    x_note = 12.0 + (w_card + gap_x)
    y_note = y_grid_start2 + (h_card + gap_y)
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
        f"Rata-rata saat ini {mean_utbk:.2f} "
        f"({'kurang ' + f'{gap_target_pdf:.2f}' if gap_target_pdf > 0 else 'surplus ' + f'{abs(gap_target_pdf):.2f}'} poin dari target)."
    )
    pdf.set_xy(x_note + 3.5, y_note + 11)
    pdf.set_font("Helvetica", "", 8.2)
    pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(w_card - 7, 4.6, pdf_text(narasi_sub))

    # --- HALAMAN 4: TABEL SKALA 50 & GRAFIK TREN ---
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        0,
        6.5,
        pdf_text(f"4. Tabel Ringkasan Ketercapaian Skala 50 (Rata-rata & 7 Sub-tes) - {sel_to_fokus}"),
        ln=True,
    )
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
        vc = df_capai[col_db].apply(kategorikan_skor).value_counts()

        pdf.set_font("Helvetica", "B" if idx_r == 0 else "", 6.8)
        pdf.set_text_color(2, 132, 199) if idx_r == 0 else pdf.set_text_color(15, 23, 42)
        pdf.cell(col_w_mat[0], 5.8, pdf_text(label_sub[:24]), fill=fill_r)

        pdf.set_font("Helvetica", "", 6.4)
        pdf.set_text_color(30, 41, 59)
        for kat, cw in zip(URUTAN_KATEGORI, col_w_mat[1:]):
            jml = int(vc.get(kat, 0))
            pct = (jml / len(df_capai) * 100) if len(df_capai) > 0 else 0
            pdf.cell(cw, 5.8, f"{jml} ({pct:.0f}%)" if jml > 0 else "0 (0%)", fill=fill_r, align="R")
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

    # --- HALAMAN 5: DAFTAR CAPAIAN LENGKAP ---
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        0,
        6.5,
        pdf_text(f"6. Daftar Capaian Skor UTBK Lengkap (Rata-rata & 7 Sub-tes) - {sel_to_fokus}"),
        ln=True,
    )
    pdf.set_font("Helvetica", "", 8.3)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(0, 4.8, pdf_text("Diurutkan berdasarkan Rata-rata Skor UTBK tertinggi ke terendah."), ln=True)
    pdf.ln(1.5)

    df_lampiran = df_capai.sort_values(by="total_utbk", ascending=False).reset_index(drop=True)
    col_w_lamp = [9, 44, 19, 22, 11.5, 11.5, 11.5, 11.5, 12.5, 12.5, 11.5, 19.0]
    headers_lamp = ["No", "Nama Siswa", "NIS", "Seri TO", "PU", "PK", "PPU", "PBM", "L.Ind", "L.Ing", "PM", "Rata2"]

    def cetak_header_lampiran() -> None:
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
        for idx_c, col_sub in enumerate(SUB_UTBK_COLS, start=4):
            pdf.cell(col_w_lamp[idx_c], 5.6, f"{r[col_sub]:g}", fill=fill_row, align="R")

        pdf.set_font("Helvetica", "B", 7.4)
        pdf.set_text_color(2, 132, 199)
        pdf.cell(col_w_lamp[11], 5.6, f"{r['total_utbk']:.2f}", fill=fill_row, align="R")
        pdf.ln()

    # --- HALAMAN 6: REKAP PERINGKAT PER SUB-TES ---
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
            right_col_db, right_label, right_df = "", "", pd.DataFrame()

        if pdf.get_y() > 245:
            pdf.add_page()

        def cetak_judul_dan_header_pasangan() -> None:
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

    # --- BAB 8: EVALUASI PERBANDINGAN ANTAR TO & PROYEKSI TARGET ---
    if sertakan_perbandingan and urutan_to:
        pdf.add_page()
        to_utama = eval_to_utama if (eval_to_utama in urutan_to) else urutan_to[-1]
        idx_u = urutan_to.index(to_utama)
        to_sebelumnya = urutan_to[:idx_u]

        if len(urutan_to) >= 2:
            if eval_to_pembanding == "Rata-rata Semua TO Sebelumnya" and to_sebelumnya:
                df_base = filtered_df[filtered_df["nama_to"].isin(to_sebelumnya)]
                label_base = f"Rata-rata {len(to_sebelumnya)} TO Sebelumnya"
            elif eval_to_pembanding in urutan_to and eval_to_pembanding != to_utama:
                df_base = filtered_df[filtered_df["nama_to"] == eval_to_pembanding]
                label_base = eval_to_pembanding
            else:
                fallback_cmp = (
                    to_sebelumnya[-1]
                    if to_sebelumnya
                    else [t for t in urutan_to if t != to_utama][-1]
                )
                df_base = filtered_df[filtered_df["nama_to"] == fallback_cmp]
                label_base = fallback_cmp
            has_cmp = not df_base.empty
        else:
            df_base = pd.DataFrame()
            label_base = "-"
            has_cmp = False

        df_cur = filtered_df[filtered_df["nama_to"] == to_utama]
        skor_cur = float(df_cur["total_utbk"].mean())
        skor_base = float(df_base["total_utbk"].mean()) if has_cmp else skor_cur
        delta_u = skor_cur - skor_base
        pct_u = (delta_u / skor_base * 100.0) if (has_cmp and skor_base > 0) else 0.0

        seri_hist = [
            float(filtered_df[filtered_df["nama_to"] == t]["total_utbk"].mean())
            for t in urutan_to[: idx_u + 1]
        ]
        avg_growth = (seri_hist[-1] - seri_hist[0]) / (len(seri_hist) - 1) if len(seri_hist) >= 2 else 0.0

        sisa_to_valid = max(1, int(sisa_to_target))
        gap_u = target_skor - skor_cur
        req_per_to = max(0.0, gap_u) / float(sisa_to_valid)

        pdf.set_font("Helvetica", "B", 11.5)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(0, 6.5, pdf_text(f"8. Evaluasi Perbandingan Antar TO & Proyeksi Target ({to_utama})"), ln=True)

        if gap_u <= 0:
            ket_target = f"Target {target_skor:g} telah tercapai (surplus +{abs(gap_u):.2f} poin)."
        else:
            est_seri = (
                f"+/- {math.ceil(gap_u / avg_growth)} seri TO lagi"
                if avg_growth > 0.05
                else "perlu akselerasi sub-tes prioritas"
            )
            ket_target = (
                f"Masih memerlukan +{gap_u:.2f} poin untuk mencapai target {target_skor:g}, "
                f"atau rata-rata +{req_per_to:.2f} poin per seri dalam {sisa_to_valid} sisa TO ({est_seri})."
            )

        ket_cmp = (
            f"Evaluasi Utama: {to_utama} (Rata-rata {skor_cur:.2f})"
            + (
                f" dibandingkan dengan {label_base} ({skor_base:.2f}) mengalami perubahan {delta_u:+.2f} poin ({pct_u:+.1f}%). "
                if has_cmp
                else ". "
            )
            + f"Laju historis lintas {len(seri_hist)} TO: {avg_growth:+.2f} poin/TO. {ket_target}"
        )
        pdf.set_fill_color(248, 250, 252)
        pdf.set_draw_color(203, 213, 225)
        pdf.set_font("Helvetica", "", 8.6)
        pdf.set_text_color(30, 41, 59)
        pdf.multi_cell(186, 4.8, pdf_text(ket_cmp), border=1, fill=True)
        pdf.ln(3)

        img_cmp_pdf = buat_chart_perbandingan_to_pdf(
            df_cur, df_base, to_utama, label_base, has_cmp, utbk_labels, target_skor
        )
        y_img_cmp = pdf.get_y()
        pdf.image(img_cmp_pdf, x=13, y=y_img_cmp, w=182)
        pdf.set_y(y_img_cmp + 72)

        pdf.set_font("Helvetica", "B", 9.5)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(0, 6, pdf_text("Tabel Detail Perbandingan Sub-tes & Kebutuhan Poin Target"), ln=True)

        cw_cmp = [48.0, 21.0, 21.0, 19.0, 17.0, 17.0, 21.0, 22.0]
        hdr_cmp = ["Komponen / Sub-tes", "Pembanding", "Evaluasi", "Delta", "Ubah %", "Target", "Gap Target", "Wajib/TO"]

        pdf.set_fill_color(228, 240, 253)
        pdf.set_text_color(3, 105, 161)
        pdf.set_font("Helvetica", "B", 7.2)
        for idx_h, (h_txt, cw) in enumerate(zip(hdr_cmp, cw_cmp)):
            pdf.cell(cw, 6.0, pdf_text(h_txt), fill=True, align="L" if idx_h == 0 else "R")
        pdf.ln()

        baris_cmp_pdf = [("total_utbk", "RATA-RATA SKOR UTBK")] + list(utbk_labels.items())
        for idx_r, (col_db, label_sub) in enumerate(baris_cmp_pdf):
            fill_r = idx_r % 2 == 1
            pdf.set_fill_color(244, 248, 254)
            v_c = float(df_cur[col_db].mean())
            v_b = float(df_base[col_db].mean()) if has_cmp else v_c
            d_s = v_c - v_b
            p_s = (d_s / v_b * 100.0) if (has_cmp and v_b > 0) else 0.0
            g_s = target_skor - v_c
            w_s = max(0.0, g_s) / float(sisa_to_valid)

            is_tot = idx_r == 0
            pdf.set_font("Helvetica", "B" if is_tot else "", 7.3)
            pdf.set_text_color(2, 132, 199) if is_tot else pdf.set_text_color(30, 41, 59)
            pdf.cell(cw_cmp[0], 5.8, pdf_text(label_sub[:28]), fill=fill_r)

            pdf.set_font("Helvetica", "B" if is_tot else "", 7.3)
            pdf.set_text_color(30, 41, 59)
            pdf.cell(cw_cmp[1], 5.8, f"{v_b:.2f}" if has_cmp else "-", fill=fill_r, align="R")
            pdf.cell(cw_cmp[2], 5.8, f"{v_c:.2f}", fill=fill_r, align="R")
            pdf.cell(cw_cmp[3], 5.8, f"{d_s:+.2f}" if has_cmp else "-", fill=fill_r, align="R")
            pdf.cell(cw_cmp[4], 5.8, f"{p_s:+.1f}%" if has_cmp else "-", fill=fill_r, align="R")
            pdf.cell(cw_cmp[5], 5.8, f"{target_skor:g}", fill=fill_r, align="R")
            pdf.cell(cw_cmp[6], 5.8, f"+{abs(g_s):.2f}" if g_s <= 0 else f"-{g_s:.2f}", fill=fill_r, align="R")
            pdf.cell(cw_cmp[7], 5.8, f"+{w_s:.2f}" if g_s > 0 else "Tercapai", fill=fill_r, align="R")
            pdf.ln()

    # --- BAB 9: HASIL ANALISIS & STRATEGI BELAJAR GEMINI AI ---
    if hasil_analisis_ai and hasil_analisis_ai.strip():
        pdf.add_page()
        nomor_bab_ai = "9" if (sertakan_perbandingan and urutan_to) else "8"
        pdf.set_font("Helvetica", "B", 11.5)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(
            0,
            6.5,
            pdf_text(f"{nomor_bab_ai}. Analisis Cerdas & Rekomendasi Strategi Belajar (Gemini AI)"),
            ln=True,
        )
        pdf.set_font("Helvetica", "I", 8.3)
        pdf.set_text_color(71, 85, 105)
        pdf.cell(
            0,
            4.8,
            pdf_text("Evaluasi strategis berdasarkan tren capaian skor, sub-tes prioritas, dan target UTBK."),
            ln=True,
        )
        pdf.ln(2.5)
        tulis_markdown_ke_pdf(pdf, hasil_analisis_ai)

    return bytes(pdf.output())


# ==============================================================================
# 8. INTEGRASI GEMINI AI: MEMORI DATA CACHE + PARALLEL 3-API RACING
# ==============================================================================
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
        return GEMINI_MODEL_OPTIONS.copy(), None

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
            if hasil_gabungan:
                break
        except Exception as e:
            last_err = str(e)

    terurut: list[str] = list(GEMINI_MODEL_OPTIONS)
    for m in hasil_gabungan:
        if m.lower() not in MODEL_KUOTA_NOL and m not in terurut:
            terurut.append(m)

    return terurut, last_err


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
        f"- {seri}: Rata-rata {filtered_df[filtered_df['nama_to'] == seri]['total_utbk'].mean():.2f} "
        f"({len(filtered_df[filtered_df['nama_to'] == seri])} data)"
        for seri in urutan_to
    ]

    baris_kategori = []
    for kat_val, grp_kat in filtered_df.groupby("kategori"):
        baris_kategori.append(
            f"- {kat_val} ({grp_kat['nama'].nunique()} siswa, {len(grp_kat)} record): "
            f"Rata2 Total={grp_kat['total_utbk'].mean():.2f} | "
            f"PU={grp_kat['utbk_pu'].mean():.1f}, PK={grp_kat['utbk_pk'].mean():.1f}, "
            f"PPU={grp_kat['utbk_ppu'].mean():.1f}, PBM={grp_kat['utbk_pbm'].mean():.1f}, "
            f"Lit.Indo={grp_kat['utbk_lit_indo'].mean():.1f}, Lit.Ing={grp_kat['utbk_lit_ing'].mean():.1f}, "
            f"PM={grp_kat['utbk_pm'].mean():.1f}"
        )

    to_terakhir = urutan_to[-1]
    df_last = filtered_df[filtered_df["nama_to"] == to_terakhir]
    baris_subtes = []
    baris_top_subtes = []

    for col_db, label_sub in utbk_labels.items():
        if col_db not in filtered_df.columns:
            continue
        mean_last = float(df_last[col_db].mean())
        mean_all = float(filtered_df[col_db].mean())
        baris_subtes.append(
            f"- {label_sub}: TO Terakhir ({to_terakhir}) = {mean_last:.2f} | Rata-rata Semua TO = {mean_all:.2f}"
        )

        top5_rekor = filtered_df.sort_values(by=col_db, ascending=False).head(5)
        list_rekor = [
            f"{i}. {r['nama']} ({r['nama_to']}: {round(float(r[col_db]), 2):g})"
            for i, (_, r) in enumerate(top5_rekor.iterrows(), start=1)
        ]

        top3_avg = (
            filtered_df.groupby("nama", as_index=False)[col_db]
            .mean()
            .sort_values(by=col_db, ascending=False)
            .head(3)
        )
        list_avg = [
            f"{r['nama']} (rata2 {float(r[col_db]):.2f})"
            for _, r in top3_avg.iterrows()
        ]

        baris_top_subtes.append(
            f"- {label_sub}:\n"
            f"  * Rekor Tertinggi: {', '.join(list_rekor)}\n"
            f"  * Rata-rata Siswa Tertinggi: {', '.join(list_avg)}"
        )

    baris_progres_siswa = []
    for (nis_val, nama_val), grp_s in filtered_df.groupby(["nis", "nama"]):
        grp_sorted = grp_s.copy()
        grp_sorted["_ord"] = grp_sorted["nama_to"].astype(str).map(lambda x: order_map.get(x, 999))
        grp_sorted = grp_sorted.sort_values("_ord")

        skor_awal = float(grp_sorted.iloc[0]["total_utbk"])
        skor_akhir = float(grp_sorted.iloc[-1]["total_utbk"])
        delta_s = skor_akhir - skor_awal
        jejak = " -> ".join(
            f"{r['nama_to']}:{float(r['total_utbk']):.1f}" for _, r in grp_sorted.iterrows()
        )
        baris_progres_siswa.append(
            f"- {nama_val} ({nis_val}): Rata2={grp_sorted['total_utbk'].mean():.2f}, "
            f"Perubahan Awal->Akhir={delta_s:+.2f} [{jejak}]"
        )

    df_raw_sorted = filtered_df.copy()
    df_raw_sorted["_ord"] = df_raw_sorted["nama_to"].astype(str).map(lambda x: order_map.get(x, 999))
    df_raw_sorted = df_raw_sorted.sort_values(["_ord", "total_utbk"], ascending=[True, False])

    batas_record = 120
    df_kirim = df_raw_sorted.head(batas_record)
    baris_mentah = [
        f"{r['nama']} | {r['nis']} | {r['kategori']} | {r['nama_to']} | "
        f"PU={r['utbk_pu']:g}, PK={r['utbk_pk']:g}, PPU={r['utbk_ppu']:g}, PBM={r['utbk_pbm']:g}, "
        f"L.Ind={r['utbk_lit_indo']:g}, L.Ing={r['utbk_lit_ing']:g}, PM={r['utbk_pm']:g} | "
        f"Rata2={float(r['total_utbk']):.2f}"
        for _, r in df_kirim.iterrows()
    ]
    catatan_potong = (
        f" (ditampilkan {batas_record} teratas dari {len(df_raw_sorted)} record)"
        if len(df_raw_sorted) > batas_record
        else f" (total {len(df_raw_sorted)} record lengkap)"
    )

    konteks_subjek = (
        f"Individu Siswa: {sel_siswa}"
        if sel_siswa != "Semua Siswa"
        else f"Kelompok / Kelas ({filtered_df['nama'].nunique()} siswa, total {len(filtered_df)} record)"
    )

    return (
        f"Subjek Evaluasi: {konteks_subjek}\n"
        f"Kategori Filter: {sel_kategori}\n"
        f"Target Skor UTBK: {target_skor:g}\n"
        f"Statistik Keseluruhan: Rata-rata = {mean_total:.2f}, "
        f"Tertinggi = {max_total:.2f} ({best_rec['nama']} - {best_rec['nama_to']}), "
        f"Terendah = {min_total:.2f} ({worst_rec['nama']} - {worst_rec['nama_to']}), "
        f"Selisih ke Target = {gap_target:+.2f} poin\n\n"
        f"Perkembangan Antar Seri TO:\n{chr(10).join(baris_tren)}\n\n"
        f"Perbandingan per Kategori Peserta:\n{chr(10).join(baris_kategori)}\n\n"
        f"Rata-rata Skor Sub-tes UTBK:\n{chr(10).join(baris_subtes)}\n\n"
        f"Sorotan Peraih Skor Tertinggi per Sub-tes (Data Diagram):\n{chr(10).join(baris_top_subtes)}\n\n"
        f"Jejak Perkembangan & Konsistensi Tiap Siswa:\n{chr(10).join(baris_progres_siswa)}\n\n"
        f"Dataset Mentah Lengkap Per Record{catatan_potong}:\n{chr(10).join(baris_mentah)}"
    ).strip()


def _is_fatal_auth_error(err_str: str) -> bool:
    up = err_str.upper()
    kata_fatal = (
        "API_KEY_INVALID",
        "API KEY NOT VALID",
        "PERMISSION_DENIED",
        "INVALID_ARGUMENT",
        "401",
        "403",
    )
    return any(k in up for k in kata_fatal)


def _is_transient_or_fallback_error(err_str: str) -> bool:
    up = err_str.upper()
    kata_lanjut = (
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
    return any(k in up for k in kata_lanjut)


def _ringkas_kode_error(err_str: str) -> str:
    up = err_str.upper()
    if "503" in up or "UNAVAILABLE" in up or "HIGH DEMAND" in up:
        return "503 Server Sibuk"
    if "429" in up or "RESOURCE_EXHAUSTED" in up or "QUOTA" in up:
        return "429 Batas Kuota"
    if "404" in up or "NOT_FOUND" in up or "NO LONGER AVAILABLE" in up:
        return "404 Tidak Tersedia"
    if "504" in up or "TIMEOUT" in up or "DEADLINE_EXCEEDED" in up:
        return "504 Timeout"
    return err_str[:90]


def _bangun_prompt_gemini(
    ringkasan_statistik: str,
    sel_siswa: str,
    target_skor: float,
    catatan_tambahan: str = "",
    paksa_laporan_formal: bool = False,
) -> tuple[str, bool]:
    pertanyaan_user = "" if paksa_laporan_formal else catatan_tambahan.strip()

    if pertanyaan_user:
        subjek_konteks = (
            f"siswa **{sel_siswa}**"
            if sel_siswa != "Semua Siswa"
            else "kelompok/kelas sesuai filter aktif di dashboard"
        )
        prompt = (
            f"Anda adalah Konsultan Akademik, Analis Data UTBK SNBT, dan Mentor Pendidikan cerdas yang terintegrasi di dalam Dashboard Evaluasi Nilai UTBK.\n"
            f"Subjek yang sedang dilihat pengguna di dashboard adalah {subjek_konteks} dengan target skor **{target_skor:g}**.\n\n"
            f"Pertanyaan / Permintaan Pengguna:\n"
            f"\"{pertanyaan_user}\"\n\n"
            f"Referensi Dataset Aktual dari Dashboard:\n"
            f"{ringkasan_statistik}\n\n"
            f"Instruksi Kerja:\n"
            f"- Sesuaikan gaya, struktur, dan kedalaman jawaban sepenuhnya dengan apa yang ditanyakan pengguna.\n"
            f"- Gabungkan fakta & angka aktual dari dataset di atas dengan pengetahuan umum Anda (seperti peta persaingan PTN/SNBT, kecocokan jurusan berdasarkan keunggulan sub-tes, strategi belajar, maupun analisis data).\n"
            f"- Jika pengguna menanyakan peluang lolos PTN tertentu (misalnya UI, ITB, UGM, IPB, dll.) atau rekomendasi kampus/jurusan, evaluasi seluruh siswa atau siswa terpilih berdasarkan rata-rata skor, tren kenaikan, dan keunggulan sub-tes aktual dalam dataset, lalu kelompokkan ke dalam tingkat peluang (peluang kuat, kompetitif/rasional, dan butuh akselerasi) beserta catatan bahwa ambang skor SNBT bersifat estimasi.\n"
            f"- Gunakan bahasa Indonesia yang natural, tajam, dan terstruktur rapi (Markdown), tanpa basa-basi pembuka."
        ).strip()
        return prompt, False

    gaya_bahasa = (
        f"Berikan evaluasi personal langsung untuk siswa **{sel_siswa}** dengan gaya mentor UTBK yang objektif, tajam, dan memotivasi."
        if sel_siswa != "Semua Siswa"
        else "Berikan evaluasi tingkat kelas/kelompok untuk pengajar/admin dengan gaya analis akademik yang sistematis."
    )
    prompt = (
        f"Anda adalah Konsultan & Analis Data Evaluasi UTBK SNBT profesional.\n"
        f"{gaya_bahasa}\n\n"
        f"Berikut adalah dataset lengkap hasil Try Out UTBK aktual:\n"
        f"{ringkasan_statistik}\n\n"
        f"Susun analisis dalam bahasa Indonesia menggunakan format Markdown yang rapi dengan struktur berikut:\n"
        f"1. **Ringkasan Eksekutif & Status Target ({target_skor:g})**: Evaluasi posisi skor saat ini terhadap target, peraih skor tertinggi/terendah, dan konsistensi tren antar TO.\n"
        f"2. **Diagnosis Kekuatan & Kelemahan Sub-tes**: Identifikasi 2 sub-tes penopang skor utama dan 2 sub-tes penghambat (bottleneck) beserta dampak poinnya.\n"
        f"3. **Simulasi Strategi Pengejaran Target**: Hitung pembagian kenaikan poin yang paling realistis pada tiap sub-tes agar rata-rata menembus {target_skor:g}.\n"
        f"4. **Rencana Aksi Belajar Konkret (2 Minggu ke Depan)**: Berikan 3-4 langkah latihan spesifik berdasarkan sub-tes terlemah tersebut.\n\n"
        f"Gunakan nama siswa dan angka presisi yang ada pada dataset di atas, serta hindari basa-basi pembuka/penutup."
    ).strip()
    return prompt, True


def _eksekusi_satu_worker_api(
    worker_idx: int,
    slot_label: str,
    api_key: str,
    kandidat_model_worker: list[str],
    prompt: str,
) -> dict:
    """Menjalankan 1 jalur API secara paralel dan mencatat durasi respons."""
    t_mulai = time.perf_counter()
    log_err: list[str] = []
    last_err = ""

    try:
        client = genai.Client(api_key=api_key)
    except Exception as e_cli:
        return {
            "ok": False,
            "worker_idx": worker_idx,
            "slot_label": slot_label,
            "error": f"Gagal inisialisasi klien: {e_cli}",
            "elapsed_sec": round(time.perf_counter() - t_mulai, 2),
        }

    for m_try in kandidat_model_worker[:5]:
        prompt_kirim = prompt[:36000] if m_try.lower().startswith("gemma-") else prompt
        try:
            response = client.models.generate_content(model=m_try, contents=prompt_kirim)
            if response and response.text:
                durasi = round(time.perf_counter() - t_mulai, 2)
                return {
                    "ok": True,
                    "worker_idx": worker_idx,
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
                    "slot_label": slot_label,
                    "error": f"Autentikasi bermasalah: {last_err}",
                    "elapsed_sec": round(time.perf_counter() - t_mulai, 2),
                }
            if _is_transient_or_fallback_error(last_err):
                log_err.append(f"{m_try} ({_ringkas_kode_error(last_err)})")
                continue
            return {
                "ok": False,
                "worker_idx": worker_idx,
                "slot_label": slot_label,
                "error": f"{m_try}: {last_err}",
                "elapsed_sec": round(time.perf_counter() - t_mulai, 2),
            }

    ringkas = ", ".join(log_err) if log_err else last_err
    return {
        "ok": False,
        "worker_idx": worker_idx,
        "slot_label": slot_label,
        "error": f"Padat / kuota sementara habis ({ringkas})",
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
    1. Mengecek Memori Data & Memori Jawaban AI (RAM + SQLite) terlebih dahulu agar instan.
    2. Jika belum ada di memori (atau bypass_cache=True), memanggil hingga 3 API/jalur sekaligus
       secara paralel (ThreadPoolExecutor), mengurutkan hasil dari yang paling cepat selesai
       sebagai jawaban utama, dan menyimpan sisanya sebagai jawaban alternatif.
    """
    t0_total = time.perf_counter()
    pertanyaan_bersih = "" if paksa_laporan_formal else catatan_tambahan.strip()
    is_formal = not bool(pertanyaan_bersih)

    data_fp = buat_fingerprint_dataset(filtered_df)
    cache_key = buat_cache_key_ai(
        data_fp=data_fp,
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
    prompt, is_formal = _bangun_prompt_gemini(
        ringkasan_statistik=ringkasan_stat,
        sel_siswa=sel_siswa,
        target_skor=target_skor,
        catatan_tambahan=catatan_tambahan,
        paksa_laporan_formal=paksa_laporan_formal,
    )

    daftar_aktif, _ = get_daftar_model_gemini_tersedia()
    pool_model: list[str] = []
    for m in ([model_name.strip()] if model_name and model_name.strip() else []) + GEMINI_MODEL_OPTIONS + daftar_aktif:
        if m and m.lower() not in MODEL_KUOTA_NOL and m not in pool_model:
            pool_model.append(m)
    if not pool_model:
        pool_model = GEMINI_MODEL_OPTIONS.copy()

    # Susun 3 tugas paralel:
    # - Jika tersedia 2 atau 3 API Key berbeda -> masing-masing slot API berlomba secara paralel.
    # - Jika hanya 1 API Key tersedia -> 3 jalur paralel berlomba menggunakan 3 model teratas berbeda.
    worker_tasks: list[tuple[int, str, str, list[str]]] = []
    if len(all_keys) >= 2:
        for idx_k, (lbl_k, val_k) in enumerate(all_keys[:MAX_PARALLEL_APIS], start=1):
            # Rotasi urutan fallback tiap key agar tidak bertabrakan pada model yang sama jika sibuk
            if idx_k == 1:
                kand_m = pool_model
            else:
                shift = (idx_k - 1) % len(pool_model)
                kand_m = [pool_model[0]] + pool_model[shift:] + pool_model[1:shift]
            worker_tasks.append((idx_k, lbl_k, val_k, kand_m))
    else:
        lbl_single, val_single = all_keys[0]
        jumlah_jalur = min(MAX_PARALLEL_APIS, max(1, len(pool_model)))
        for idx_w in range(jumlah_jalur):
            m_utama_w = pool_model[idx_w]
            sisa_m = [m for m in pool_model if m != m_utama_w]
            kand_m = [m_utama_w] + sisa_m
            worker_tasks.append((idx_w + 1, f"{lbl_single} • Jalur #{idx_w + 1}", val_single, kand_m))

    sukses_terurut: list[dict] = []
    gagal_list: list[dict] = []

    with ThreadPoolExecutor(max_workers=len(worker_tasks)) as executor:
        futures = [
            executor.submit(
                _eksekusi_satu_worker_api,
                w_idx,
                w_lbl,
                w_key,
                w_models,
                prompt,
            )
            for (w_idx, w_lbl, w_key, w_models) in worker_tasks
        ]
        # as_completed() menangkap hasil sesuai urutan siapa yang PALING CEPAT selesai
        for fut in as_completed(futures):
            res = fut.result()
            if res.get("ok"):
                res["rank"] = len(sukses_terurut) + 1
                sukses_terurut.append(res)
            else:
                gagal_list.append(res)

    if not sukses_terurut:
        err_msgs = "; ".join(f"[{g['slot_label']}] {g['error']}" for g in gagal_list)
        return {
            "ok": False,
            "from_cache": False,
            "error": f"Seluruh {len(worker_tasks)} jalur API paralel gagal merespons: {err_msgs}",
            "responses": [],
        }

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
        responses=sukses_terurut,
    )

    return {
        "ok": True,
        "from_cache": False,
        "cache_source": "live_parallel",
        "cache_key": cache_key,
        "created_at": datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
        "responses": sukses_terurut,
        "failed_workers": gagal_list,
        "total_workers": len(worker_tasks),
        "total_elapsed_sec": round(time.perf_counter() - t0_total, 2),
        "is_formal": is_formal,
        "pertanyaan": pertanyaan_bersih,
        "error": None,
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
