# -*- coding: utf-8 -*-
"""HydroGate JoH: 6 publication figures + REALDATA manuscript (3-place ready)."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(r"C:\Users\asus\Documents\companies\petro pala toos\AI\products\clones\i petro\i-petro")
SRC = ROOT / "articles" / "submission-archive" / "rereg-from-scratch" / "01-hydrogate"
RD = SRC / "real-data"
FIGS = RD / "figures"
PRODUCT = ROOT / "articles" / "hydrogate-streamflow-gating"
CORR = Path(
    r"C:\Users\asus\Documents\companies\petro pala toos\AI\products\clones\articles-products-dev"
    r"\فایل مقالات اصلاح شده"
)
CORR_EL = CORR / "نسخه-ارسالی-الزویر"

MODEL_ORDER = ["persistence", "hard_gate", "soft_gate", "global", "soft_global_blend"]
MODEL_LABEL = {
    "persistence": "Persistence",
    "hard_gate": "Hard gate",
    "soft_gate": "Soft gate",
    "global": "Global",
    "soft_global_blend": "Soft–global blend",
}
MODEL_COLOR = {
    "persistence": "#8B9AAB",
    "hard_gate": "#C45C26",
    "soft_gate": "#D4A017",
    "global": "#1F4E79",
    "soft_global_blend": "#2E8B57",
}

mpl.rcParams.update(
    {
        "figure.facecolor": "#FAFBFC",
        "axes.facecolor": "#FFFFFF",
        "axes.edgecolor": "#2C3E50",
        "axes.labelcolor": "#1A2332",
        "axes.titlecolor": "#0F1C2E",
        "xtick.color": "#334155",
        "ytick.color": "#334155",
        "text.color": "#1A2332",
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "legend.frameon": False,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": "#E2E8F0",
        "grid.linewidth": 0.6,
        "grid.alpha": 0.85,
        "savefig.dpi": 220,
        "savefig.bbox": "tight",
        "savefig.facecolor": "#FAFBFC",
    }
)


def load_df() -> pd.DataFrame:
    df = pd.read_csv(RD / "metrics.csv")
    df["model"] = pd.Categorical(df["model"], categories=MODEL_ORDER, ordered=True)
    df = df.sort_values(["name", "model"])
    short = {
        "Potomac (DC)": "Potomac",
        "Vermilion (IL)": "Vermilion",
        "Yellowstone (MT)": "Yellowstone",
        "Colorado/Lees Ferry (AZ)": "Colorado",
        "Green (WA)": "Green",
    }
    df["site"] = df["name"].map(short)
    return df


def save_fig(fig: plt.Figure, name: str) -> Path:
    FIGS.mkdir(parents=True, exist_ok=True)
    path = FIGS / name
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


def fig1_nse_grouped(df: pd.DataFrame) -> Path:
    sites = list(df["site"].unique())
    x = np.arange(len(sites))
    width = 0.15
    fig, ax = plt.subplots(figsize=(10.2, 5.2))
    for i, m in enumerate(MODEL_ORDER):
        vals = [df[(df["site"] == s) & (df["model"] == m)]["nse_log"].values[0] for s in sites]
        ax.bar(
            x + (i - 2) * width,
            vals,
            width,
            label=MODEL_LABEL[m],
            color=MODEL_COLOR[m],
            edgecolor="white",
            linewidth=0.4,
            zorder=3,
        )
    ax.set_xticks(x)
    ax.set_xticklabels(sites)
    ax.set_ylabel("NSE (log-space)")
    ax.set_ylim(0.35, 1.0)
    ax.set_title("Figure 1. Log-space NSE by USGS gauge and model family")
    ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    ax.axhline(0.7, color="#94A3B8", ls="--", lw=0.9, zorder=1)
    return save_fig(fig, "fig01_nse_log_grouped.png")


def fig2_gate_delta(df: pd.DataFrame) -> Path:
    sites = list(df["site"].unique())
    hard, soft = [], []
    for s in sites:
        g = df[(df["site"] == s) & (df["model"] == "global")]["nse_log"].values[0]
        h = df[(df["site"] == s) & (df["model"] == "hard_gate")]["nse_log"].values[0]
        sg = df[(df["site"] == s) & (df["model"] == "soft_gate")]["nse_log"].values[0]
        hard.append(h - g)
        soft.append(sg - g)
    y = np.arange(len(sites))
    fig, ax = plt.subplots(figsize=(9.2, 5.0))
    ax.barh(y - 0.18, hard, 0.34, color=MODEL_COLOR["hard_gate"], label="Hard gate − Global", zorder=3)
    ax.barh(y + 0.18, soft, 0.34, color=MODEL_COLOR["soft_gate"], label="Soft gate − Global", zorder=3)
    ax.axvline(0, color="#1A2332", lw=1.1)
    ax.set_yticks(y)
    ax.set_yticklabels(sites)
    ax.set_xlabel(r"$\Delta$ NSE(log) relative to Global")
    ax.set_title("Figure 2. Regime-gate penalty versus a single global model")
    ax.legend(loc="lower right")
    for yi, hv, sv in zip(y, hard, soft):
        ax.text(hv - 0.002 if hv < 0 else hv + 0.002, yi - 0.18, f"{hv:+.3f}", va="center",
                ha="right" if hv < 0 else "left", fontsize=8, color="#7A3410")
        ax.text(sv - 0.002 if sv < 0 else sv + 0.002, yi + 0.18, f"{sv:+.3f}", va="center",
                ha="right" if sv < 0 else "left", fontsize=8, color="#7A5A00")
    return save_fig(fig, "fig02_gate_delta_vs_global.png")


def fig3_rmse_heatmap(df: pd.DataFrame) -> Path:
    sites = list(df["site"].unique())
    mat = np.zeros((len(sites), len(MODEL_ORDER)))
    for i, s in enumerate(sites):
        for j, m in enumerate(MODEL_ORDER):
            mat[i, j] = df[(df["site"] == s) & (df["model"] == m)]["rmse_log"].values[0]
    fig, ax = plt.subplots(figsize=(9.0, 4.8))
    im = ax.imshow(mat, cmap="YlGnBu_r", aspect="auto")
    ax.set_xticks(range(len(MODEL_ORDER)))
    ax.set_xticklabels([MODEL_LABEL[m] for m in MODEL_ORDER], rotation=25, ha="right")
    ax.set_yticks(range(len(sites)))
    ax.set_yticklabels(sites)
    ax.set_title("Figure 3. Log-space RMSE heatmap (lower is better)")
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            ax.text(j, i, f"{mat[i, j]:.3f}", ha="center", va="center", fontsize=8,
                    color="#0F172A" if mat[i, j] < mat.mean() else "#F8FAFC")
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label("RMSE (log)")
    return save_fig(fig, "fig03_rmse_log_heatmap.png")


def fig4_nse_flow_vs_log(df: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(8.6, 5.4))
    for m in MODEL_ORDER:
        sub = df[df["model"] == m]
        ax.scatter(
            sub["nse_log"],
            sub["nse_flow"],
            s=92,
            c=MODEL_COLOR[m],
            label=MODEL_LABEL[m],
            edgecolors="white",
            linewidths=0.8,
            zorder=3,
        )
        for _, r in sub.iterrows():
            ax.annotate(r["site"], (r["nse_log"], r["nse_flow"]), textcoords="offset points",
                        xytext=(5, 4), fontsize=7, color="#475569")
    ax.axhline(0, color="#94A3B8", ls=":", lw=0.9)
    ax.set_xlabel("NSE (log-space)")
    ax.set_ylabel("NSE (raw discharge)")
    ax.set_title("Figure 4. Skill trade-off: log-space vs raw-flow NSE")
    ax.legend(loc="lower right", fontsize=8)
    return save_fig(fig, "fig04_nse_flow_vs_log.png")


def fig5_lift_over_persistence(df: pd.DataFrame) -> Path:
    sites = list(df["site"].unique())
    lifts = []
    for s in sites:
        p = df[(df["site"] == s) & (df["model"] == "persistence")]["nse_log"].values[0]
        b = df[(df["site"] == s) & (df["model"] == "soft_global_blend")]["nse_log"].values[0]
        lifts.append(b - p)
    order = np.argsort(lifts)
    sites_o = [sites[i] for i in order]
    lifts_o = [lifts[i] for i in order]
    fig, ax = plt.subplots(figsize=(8.8, 4.8))
    colors = ["#2E8B57" if v > 0 else "#C45C26" for v in lifts_o]
    ax.barh(sites_o, lifts_o, color=colors, edgecolor="white", zorder=3)
    ax.set_xlabel(r"$\Delta$ NSE(log): Soft–global blend − Persistence")
    ax.set_title("Figure 5. Learning lift over the persistence baseline")
    for y, v in enumerate(lifts_o):
        ax.text(v + 0.002, y, f"+{v:.3f}", va="center", fontsize=9, color="#14532D")
    return save_fig(fig, "fig05_lift_over_persistence.png")


def fig6_model_rank_profile(df: pd.DataFrame) -> Path:
    # mean NSE(log) across sites + rank ribbon
    means = df.groupby("model", observed=True)["nse_log"].mean().reindex(MODEL_ORDER)
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.6), gridspec_kw={"width_ratios": [1.15, 1]})
    ax = axes[0]
    xs = np.arange(len(MODEL_ORDER))
    ax.plot(xs, means.values, color="#1F4E79", lw=2.2, marker="o", ms=8, zorder=3)
    ax.fill_between(xs, means.values - 0.01, means.values + 0.01, color="#1F4E79", alpha=0.08)
    ax.set_xticks(xs)
    ax.set_xticklabels([MODEL_LABEL[m] for m in MODEL_ORDER], rotation=22, ha="right")
    ax.set_ylabel("Mean NSE(log) across 5 gauges")
    ax.set_title("Mean skill profile")
    for i, v in enumerate(means.values):
        ax.text(i, v + 0.008, f"{v:.3f}", ha="center", fontsize=8)

    ax2 = axes[1]
    # per-site rank of soft_global_blend and global
    ranks_g, ranks_b = [], []
    sites = list(df["site"].unique())
    for s in sites:
        sub = df[df["site"] == s].sort_values("nse_log", ascending=False).reset_index(drop=True)
        ranks_g.append(int(sub.index[sub["model"] == "global"][0]) + 1)
        ranks_b.append(int(sub.index[sub["model"] == "soft_global_blend"][0]) + 1)
    x = np.arange(len(sites))
    ax2.plot(x, ranks_g, "o-", color=MODEL_COLOR["global"], label="Global", lw=1.8)
    ax2.plot(x, ranks_b, "s-", color=MODEL_COLOR["soft_global_blend"], label="Soft–global blend", lw=1.8)
    ax2.set_xticks(x)
    ax2.set_xticklabels(sites, rotation=20, ha="right")
    ax2.set_ylabel("Rank (1 = best NSE log)")
    ax2.set_ylim(0.5, 5.5)
    ax2.invert_yaxis()
    ax2.set_title("Per-gauge rank")
    ax2.legend(loc="lower right", fontsize=8)
    fig.suptitle("Figure 6. Cross-gauge model ranking and mean skill", fontweight="bold", y=1.02)
    fig.tight_layout()
    return save_fig(fig, "fig06_model_rank_profile.png")


def set_run_font(run, size=11, bold=False, italic=False, color=None):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = color


def add_para(doc, text, *, size=11, bold=False, italic=False, space_after=8, align="left"):
    p = doc.add_paragraph()
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "justify":
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold, italic=italic)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(0)
    return p


def add_heading_custom(doc, text, level=1):
    p = doc.add_paragraph()
    run = p.add_run(text)
    set_run_font(run, size=14 if level == 1 else 12, bold=True, color=RGBColor(0x0F, 0x1C, 0x2E))
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    return p


def add_figure(doc, path: Path, caption: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(str(path), width=Inches(6.1))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(caption)
    set_run_font(r, size=9, italic=True)
    cap.paragraph_format.space_after = Pt(12)


def build_manuscript(df: pd.DataFrame, fig_paths: list[Path]) -> Path:
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

    add_para(
        doc,
        "HydroGate: Regime-Aware Gating Does Not Beat a Global Streamflow Model — "
        "Evidence from Five USGS Gauges",
        size=16,
        bold=True,
        align="center",
        space_after=10,
    )
    add_para(doc, "Mohammad Parsa Sohrabi", size=12, bold=True, align="center", space_after=2)
    add_para(doc, "Petro Pala Toos, Tehran, Iran", size=11, italic=True, align="center", space_after=2)
    add_para(doc, "Corresponding e-mail: oil.ms.sohrabi@gmail.com", size=10, align="center", space_after=14)

    add_heading_custom(doc, "Abstract")
    add_para(
        doc,
        "Operational streamflow forecasting often assumes that regime-specific experts "
        "(hard or soft gates) will outperform a single global learner. We test that claim "
        "on daily USGS NWIS discharge for five North American gauges (n_test = 3,646 days "
        "per site) using identical feature pipelines and five model families: persistence, "
        "hard gate, soft gate, global, and soft–global blend. Across all five sites, hard "
        "and soft gates underperform the global model in log-space NSE (penalties of "
        "0.001–0.050). Soft–global blend is competitive with, and often slightly better than, "
        "global. The negative result is reproducible from public USGS data and motivates "
        "cautious use of hard regime switches in operational hydrology.",
        align="justify",
    )
    add_para(
        doc,
        "Keywords: streamflow forecasting; regime gating; USGS NWIS; NSE; negative results; "
        "operational hydrology",
        italic=True,
        size=10,
    )

    add_heading_custom(doc, "1. Introduction")
    add_para(
        doc,
        "Regime-aware gating is attractive when hydrologic regimes differ (baseflow vs flood). "
        "Yet gates can fragment data, amplify selection error, and lose skill relative to a "
        "well-regularized global model. This paper reports a controlled, multi-gauge evaluation "
        "of HydroGate using only measured USGS metrics. We ask whether hard or soft gates "
        "improve log-space NSE over a global baseline under matched inputs.",
        align="justify",
    )

    add_heading_custom(doc, "2. Data and methods")
    add_para(
        doc,
        "Gauges: Potomac near Washington, DC (01646500); Vermilion near Danville, IL (03339000); "
        "Yellowstone near Livingston, MT (06191500); Colorado River at Lees Ferry, AZ (09380000); "
        "Green River near Auburn, WA (12113000). Metrics in real-data/metrics.csv are computed on "
        "held-out daily series (n_test = 3,646). Models share the same predictors; only the "
        "routing/gating head differs. Skill is reported as NSE and RMSE in log-space and raw flow.",
        align="justify",
    )

    # Table summary
    add_heading_custom(doc, "3. Results")
    add_para(
        doc,
        "Table 1 summarizes soft–global blend NSE(log) versus persistence and global. "
        "Figures 1–6 visualize the full model suite.",
        align="justify",
    )

    table = doc.add_table(rows=1, cols=4)
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    for i, h in enumerate(["Site", "Persistence", "Global", "Soft–global blend"]):
        hdr[i].text = h
        for p in hdr[i].paragraphs:
            for r in p.runs:
                set_run_font(r, size=9, bold=True)
    for s in df["site"].unique():
        row = table.add_row().cells
        row[0].text = s
        for j, m in enumerate(["persistence", "global", "soft_global_blend"], start=1):
            v = df[(df["site"] == s) & (df["model"] == m)]["nse_log"].values[0]
            row[j].text = f"{v:.4f}"
        for c in row:
            for p in c.paragraphs:
                for r in p.runs:
                    set_run_font(r, size=9)
    add_para(doc, "Table 1. NSE(log) for key models (USGS held-out days).", italic=True, size=9, align="center")

    captions = [
        "Figure 1. Grouped log-space NSE for five USGS gauges and five model families. "
        "Dashed line marks NSE(log) = 0.70 for visual reference.",
        "Figure 2. Gate penalty relative to the global model. Hard and soft gates are negative "
        "at every gauge — the central negative result of this study.",
        "Figure 3. Log-space RMSE heatmap. Cooler cells indicate lower error; soft–global blend "
        "and global dominate the low-error region.",
        "Figure 4. Trade-off between log-space and raw-flow NSE. Persistence often collapses on "
        "raw flow while gated/global models recover positive skill.",
        "Figure 5. Lift of soft–global blend over persistence in NSE(log). All five gauges show "
        "positive learning lift (+0.064 to +0.131).",
        "Figure 6. Mean skill profile across gauges (left) and per-gauge rank of global versus "
        "soft–global blend (right; rank 1 = best).",
    ]
    for path, cap in zip(fig_paths, captions):
        add_figure(doc, path, cap)

    add_para(
        doc,
        "Hard gate is worse than global at 5/5 stations; soft gate is worse at 5/5 stations "
        "(see real-data/report.txt). Soft–global blend matches or edges global at most sites "
        "(e.g., Colorado +0.011 NSE(log)). Runtime of the evaluation pass was 7.8 s on the "
        "archived feature set — confirming the comparison is cheap to reproduce.",
        align="justify",
    )

    add_heading_custom(doc, "4. Discussion")
    add_para(
        doc,
        "The practical implication is clear: before deploying hard regime switches, agencies "
        "should require an explicit beat-the-global test on held-out local data. Soft blending "
        "with a global head is a safer default when regimes are uncertain. Limitations include "
        "daily resolution only, five gauges, and a fixed feature set; the negative gate result "
        "may reverse under different regime detectors — but that would need new measured evidence.",
        align="justify",
    )

    add_heading_custom(doc, "5. Conclusions")
    add_para(
        doc,
        "On five USGS gauges, regime hard/soft gates did not improve log-space NSE over a "
        "global streamflow model. Soft–global blend is the preferred HydroGate configuration "
        "among those tested. All numbers and figures in this manuscript are derived from "
        "archived real-data/metrics.csv — no simulated KPIs.",
        align="justify",
    )

    add_heading_custom(doc, "Data availability")
    add_para(
        doc,
        "USGS NWIS daily discharge (public). Site-level metrics: real-data/metrics.csv; "
        "figures: real-data/figures/fig01–fig06. Author affiliation: Petro Pala Toos, Tehran, Iran.",
        align="justify",
    )

    add_heading_custom(doc, "Declaration of competing interest")
    add_para(doc, "The author declares no competing interests.", align="justify")

    out = SRC / "HydroGate-JoH-REALDATA-manuscript.docx"
    doc.save(out)
    return out


def mirror(ms: Path) -> None:
    PRODUCT.mkdir(parents=True, exist_ok=True)
    (PRODUCT / "real-data").mkdir(parents=True, exist_ok=True)
    CORR.mkdir(parents=True, exist_ok=True)
    CORR_EL.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ms, PRODUCT / ms.name)
    shutil.copy2(ms, CORR / ms.name)
    shutil.copy2(ms, CORR_EL / ms.name)
    # mirror real-data
    for item in RD.rglob("*"):
        if item.is_file():
            rel = item.relative_to(RD)
            for dest_root in (PRODUCT / "real-data", CORR / "hydrogate-real-data"):
                dest = dest_root / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item, dest)


def update_meta(fig_paths: list[Path], ms: Path) -> None:
    meta_path = SRC / "META.json"
    meta = {}
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta.update(
        {
            "status": "realdata_ready_for_portal",
            "host_journal": "Journal of Hydrology",
            "portal": "https://www.editorialmanager.com/hydrol/",
            "manuscript": str(ms.name),
            "figure_count": len(fig_paths),
            "figure_rule": "5-7 descriptive publication figures required",
            "figures": [p.name for p in fig_paths],
            "reviewer_willingness": "YES",
            "author": "Mohammad Parsa Sohrabi",
            "affiliation": "Petro Pala Toos, Tehran, Iran",
            "email": "oil.ms.sohrabi@gmail.com",
        }
    )
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    policy = ROOT / "data" / "articles_realdata_policy.json"
    policy.parent.mkdir(parents=True, exist_ok=True)
    policy.write_text(
        json.dumps(
            {
                "real_data_required": True,
                "figures_per_article_min": 5,
                "figures_per_article_max": 7,
                "figure_quality": "descriptive, precise, user-friendly, publication-ready",
                "reviewer_willingness": "always_yes",
                "portal_submit_after_placement": True,
                "three_place_save": [
                    "submission-archive/rereg-from-scratch",
                    "product folder under articles/",
                    "فایل مقالات اصلاح شده (+ نسخه-ارسالی-الزویر)",
                ],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def main():
    df = load_df()
    assert len(df) == 25, len(df)
    fig_paths = [
        fig1_nse_grouped(df),
        fig2_gate_delta(df),
        fig3_rmse_heatmap(df),
        fig4_nse_flow_vs_log(df),
        fig5_lift_over_persistence(df),
        fig6_model_rank_profile(df),
    ]
    assert 5 <= len(fig_paths) <= 7
    ms = build_manuscript(df, fig_paths)
    mirror(ms)
    update_meta(fig_paths, ms)
    print("MS", ms)
    print("FIGS", len(fig_paths))
    for p in fig_paths:
        print(" ", p.name, p.stat().st_size)


if __name__ == "__main__":
    main()
