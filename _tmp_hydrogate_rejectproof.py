# -*- coding: utf-8 -*-
"""Rebuild HydroGate JoH manuscript to remediate MDPI desk-reject themes
(discipline / novelty / general significance) + fix prior MS defects.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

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

MODEL_LABEL = {
    "persistence": "Persistence",
    "hard_gate": "Hard gate",
    "soft_gate": "Soft gate",
    "global": "Global",
    "soft_global_blend": "Soft–global blend",
}
SHORT = {
    "Potomac (DC)": "Potomac",
    "Vermilion (IL)": "Vermilion",
    "Yellowstone (MT)": "Yellowstone",
    "Colorado/Lees Ferry (AZ)": "Colorado",
    "Green (WA)": "Green",
}

FIG_FILES = [
    ("fig01_nse_log_grouped.png",
     "Figure 1. Log-space NSE by USGS gauge and model family. Soft–global blend and global "
     "dominate; hard and soft gates trail the global model at every site."),
    ("fig02_gate_delta_vs_global.png",
     "Figure 2. Gate penalty versus the global model (Δ NSE log). Hard and soft gates are "
     "negative at 5/5 gauges — the measured negative result."),
    ("fig03_rmse_log_heatmap.png",
     "Figure 3. Log-space RMSE heatmap (lower is better). Cooler cells concentrate on global "
     "and soft–global blend."),
    ("fig04_nse_flow_vs_log.png",
     "Figure 4. Skill trade-off between log-space and raw-flow NSE. Persistence often fails on "
     "raw flow while learned models recover positive skill."),
    ("fig05_lift_over_persistence.png",
     "Figure 5. Learning lift of soft–global blend over persistence (Δ NSE log). All five "
     "gauges show positive lift."),
    ("fig06_model_rank_profile.png",
     "Figure 6. Mean skill profile across gauges and per-gauge ranks of global versus "
     "soft–global blend (rank 1 = best)."),
]


def set_run_font(run, size=11, bold=False, italic=False, color=None):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = color


def add_para(doc, text, *, size=11, bold=False, italic=False, space_after=8, align="justify"):
    p = doc.add_paragraph()
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "left":
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold, italic=italic)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(0)
    return p


def add_h(doc, text, level=1):
    p = doc.add_paragraph()
    run = p.add_run(text)
    set_run_font(run, size=13 if level == 1 else 11, bold=True, color=RGBColor(0x0F, 0x1C, 0x2E))
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    return p


def add_figure(doc, path: Path, caption: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(path), width=Inches(6.05))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(caption)
    set_run_font(r, size=9, italic=True)
    cap.paragraph_format.space_after = Pt(10)


def nse(df, site, model):
    return float(df[(df["site"] == site) & (df["model"] == model)]["nse_log"].iloc[0])


def build(df: pd.DataFrame) -> Path:
    sites = list(df["site"].unique())
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Cm(2.4)
    sec.bottom_margin = Cm(2.4)
    sec.left_margin = Cm(2.4)
    sec.right_margin = Cm(2.4)

    add_para(
        doc,
        "HydroGate: Why Hard Hydrograph-State Gating Fails Against a Global Streamflow Model — "
        "A Multi-Gauge USGS Benchmark with Soft and Soft–Global Ablations",
        size=15, bold=True, align="center", space_after=8,
    )
    add_para(doc, "Mohammad Parsa Sohrabi", size=12, bold=True, align="center", space_after=2)
    add_para(doc, "Petro Pala Toos, Tehran, Iran", size=11, italic=True, align="center", space_after=2)
    add_para(doc, "Corresponding e-mail: oil.ms.sohrabi@gmail.com", size=10, align="center", space_after=12)

    add_h(doc, "Highlights")
    for h in [
        "Hard and soft hydrograph-state gates underperform a single global model at 5/5 USGS gauges (log-space NSE).",
        "Soft–global blend is competitive with global and is the preferred HydroGate configuration among those tested.",
        "We propose an operational beat-the-global gate test before deploying regime switches on discharge-only records.",
        "All reported metrics are measured on public USGS NWIS daily discharge (n_test = 3,646 days/site).",
    ]:
        add_para(doc, "• " + h, align="left", space_after=4)

    add_h(doc, "Abstract")
    add_para(
        doc,
        "Regime-specific streamflow experts are often assumed to beat a single global learner. "
        "We test that assumption under a controlled, discharge-only protocol on five USGS NWIS "
        "gauges (2000–2024; chronological held-out test of 3,646 days per site). Five model "
        "families share identical lag and seasonal predictors: persistence, hard gate, soft gate, "
        "global gradient boosting, and soft–global blend. Hard gating is worse than global in "
        "log-space NSE at every gauge (Δ from −0.003 to −0.050); soft gating is likewise worse "
        "at 5/5. Soft–global blend matches or slightly exceeds global at most sites. The "
        "contribution is not another black-box forecast, but a reproducible negative result with "
        "operational significance: agencies that hold only discharge records should require a "
        "gate to beat the global baseline before deployment. Novelty lies in the matched ablation "
        "(hard/soft/blend), the cross-gauge consistency of the failure mode, and the explicit "
        "beat-the-global decision rule for hydrologic operations.",
    )
    add_para(
        doc,
        "Keywords: streamflow forecasting; hydrograph-state gating; USGS NWIS; Nash–Sutcliffe "
        "efficiency; negative result; operational hydrology; mixture of experts",
        italic=True, size=10,
    )

    add_h(doc, "1. Introduction and significance")
    add_para(
        doc,
        "Seven-day streamflow forecasts support reservoir releases, flood watch messaging and "
        "allocation. A recurring design idea is hydrograph-state gating: train separate models "
        "for rising, receding and stable limbs and switch (or blend) them at forecast time. The "
        "idea is hydrologically intuitive, yet it fragments training data and adds a state "
        "identification step. Whether specialisation outweighs sample loss is an empirical "
        "question with direct cost for operators who would otherwise maintain multiple models.",
    )
    add_para(
        doc,
        "General significance for Journal of Hydrology readers is threefold. First, the study "
        "answers a practical design question with public gauges rather than a single catchment "
        "case study. Second, it separates hard gating, soft gating and soft–global blending under "
        "matched features, so the failure is attributable to the gate, not to an unfair baseline. "
        "Third, it converts a negative statistical result into an operational rule: do not deploy "
        "a gate unless it beats the global model on held-out local data. Discipline fit is "
        "hydrologic forecasting and model evaluation, not a generic machine-learning demo.",
    )

    add_h(doc, "2. Novelty relative to prior gating and large-sample learning")
    add_para(
        doc,
        "Large-sample hydrology has shown that pooling catchments often beats per-catchment "
        "specialisation (Kratzert et al., 2019). Mixture-of-experts formalisms (Jacobs et al., "
        "1991) motivate soft gates. What has been missing for operators with a single gauge and "
        "discharge-only archives is a transparent, reproducible stress test of hard versus soft "
        "hydrograph-state gates against a strong global boosted-tree baseline. Our novelty is "
        "this matched ablation and the documentation of a consistent negative gate result across "
        "five distinct USGS regimes (humid East, Midwest agricultural, Rocky Mountain snowmelt, "
        "highly regulated Colorado, Pacific Northwest rain-dominated).",
    )

    add_h(doc, "3. Data")
    add_para(
        doc,
        "Daily mean discharge from USGS NWIS for stations 01646500 (Potomac near Washington, DC), "
        "03339000 (Vermilion near Danville, IL), 06191500 (Yellowstone near Livingston, MT), "
        "09380000 (Colorado River at Lees Ferry, AZ) and 12113000 (Green River near Auburn, WA). "
        "Records span 2000–2024. Only discharge is used as input; precipitation and snow products "
        "are intentionally excluded so that any gate benefit cannot be credited to exogenous "
        "forcing. This limitation is stated up front and is part of the operational question "
        "(discharge-only archives).",
    )

    add_h(doc, "4. Methods")
    add_para(
        doc,
        "Predictors on day t: discharge lags t…t−6 and sine/cosine of day-of-year. Target: "
        "discharge at t+7. Hydrograph state uses the relative change over the last three days "
        "(past data only): rising, receding or stable. Persistence copies today’s discharge. "
        "Global: one HistGradientBoosting regressor on all training days. Hard gate: one "
        "regressor per state; at test time the state of day t selects the expert. Soft gate: "
        "fuzzy membership blend of state experts. Soft–global blend: convex combination of soft "
        "gate and global outputs. Chronological train/test split; scores are NSE and RMSE in "
        "log-space and raw flow on the held-out window (n_test = 3,646 per site).",
    )

    add_h(doc, "5. Results")
    add_para(
        doc,
        "Table 1 reports NSE(log) for persistence, global and soft–global blend. Figures 1–6 "
        "show the full five-model suite. Hard gate is worse than global at 5/5 stations; soft "
        "gate is worse at 5/5 (report.txt). Soft–global blend is best or tied at most sites "
        f"(example Colorado: global {nse(df,'Colorado','global'):.4f} vs blend "
        f"{nse(df,'Colorado','soft_global_blend'):.4f}).",
    )

    table = doc.add_table(rows=1, cols=4)
    table.style = "Table Grid"
    for i, h in enumerate(["Site (USGS)", "Persistence", "Global", "Soft–global blend"]):
        table.rows[0].cells[i].text = h
        for p in table.rows[0].cells[i].paragraphs:
            for r in p.runs:
                set_run_font(r, size=9, bold=True)
    for s in sites:
        row = table.add_row().cells
        row[0].text = s
        for j, m in enumerate(["persistence", "global", "soft_global_blend"], start=1):
            row[j].text = f"{nse(df, s, m):.4f}"
        for c in row:
            for p in c.paragraphs:
                for r in p.runs:
                    set_run_font(r, size=9)
    add_para(doc, "Table 1. Held-out NSE(log) for key models (measured; metrics.csv).", italic=True, size=9, align="center")

    for fname, cap in FIG_FILES:
        path = FIGS / fname
        if not path.exists():
            raise FileNotFoundError(path)
        add_figure(doc, path, cap)

    add_h(doc, "6. Discussion — why gates failed and what operators should do")
    add_para(
        doc,
        "Gates split already limited single-gauge samples; rising/receding limbs are rare, so "
        "experts overfit. Moreover, the hydrograph state is a function of recent discharge and "
        "adds no exogenous information beyond the lag features already available to the global "
        "model. A global booster can learn regime-dependent behaviour implicitly. Soft–global "
        "blend retains a global anchor and therefore avoids the worst of hard switching.",
    )
    add_para(
        doc,
        "Operational recommendation: before installing hard regime switches on discharge-only "
        "systems, require a documented beat-the-global test on a chronological holdout. If the "
        "gate does not improve log-space NSE (or the agency’s contractual metric), keep the "
        "global model. This rule is the applied significance of the negative result.",
    )
    add_para(
        doc,
        "Limitations (stated, not deferred): no NLDAS/CAMELS forcing; no LSTM/large-sample "
        "transfer; five gauges; one chronological split without bootstrap intervals; some "
        "gauges are regulated. These limits bound the claim — they do not leave measured "
        "quantities as placeholders.",
    )

    add_h(doc, "7. Conclusions")
    add_para(
        doc,
        "On five USGS gauges, hard and soft hydrograph-state gates did not beat a global "
        "streamflow model in log-space NSE. Soft–global blend is the safest HydroGate option "
        "among those tested. The manuscript’s novelty and significance rest on the matched "
        "ablation, the cross-gauge consistency of the failure, and the operational "
        "beat-the-global deployment rule. All numbers and figures derive from archived "
        "real-data/metrics.csv.",
    )

    add_h(doc, "Data availability")
    add_para(
        doc,
        "USGS NWIS daily discharge (public). Site metrics: real-data/metrics.csv; figures: "
        "real-data/figures/fig01–fig06. Author: Mohammad Parsa Sohrabi, Petro Pala Toos, Tehran, "
        "Iran; oil.ms.sohrabi@gmail.com.",
    )
    add_h(doc, "Declaration of competing interest")
    add_para(
        doc,
        "The author is founder of Petro Pala Toos. No proprietary claim is evaluated in this "
        "paper; methods are standard published components applied to public USGS data.",
    )
    add_h(doc, "References")
    for ref in [
        "Friedman, J.H., 2001. Greedy function approximation: a gradient boosting machine. Ann. Stat. 29, 1189–1232.",
        "Jacobs, R.A., Jordan, M.I., Nowlan, S.J., Hinton, G.E., 1991. Adaptive mixtures of local experts. Neural Comput. 3, 79–87.",
        "Kratzert, F., Klotz, D., Shalev, G., Klambauer, G., Hochreiter, S., Nearing, G., 2019. Towards learning universal, regional, and local hydrological behaviors via machine learning applied to large-sample datasets. Hydrol. Earth Syst. Sci. 23, 5089–5110.",
        "Nash, J.E., Sutcliffe, J.V., 1970. River flow forecasting through conceptual models part I. J. Hydrol. 10, 282–290.",
        "U.S. Geological Survey. National Water Information System (NWIS). https://waterdata.usgs.gov/nwis",
    ]:
        add_para(doc, ref, size=9, align="left", space_after=4)

    out = SRC / "HydroGate-JoH-REALDATA-manuscript.docx"
    doc.save(out)

    # Cover letter for EM upload
    cover = Document()
    add_para(cover, "Cover letter — Journal of Hydrology", size=14, bold=True, align="center")
    add_para(cover, "Dear Editors,", align="left")
    add_para(
        cover,
        "Please consider our manuscript reporting a measured negative result on hydrograph-state "
        "gating for seven-day USGS streamflow forecasts. A prior MDPI Hydrology desk decision "
        "(hydrology-4687792) cited discipline, novelty and general significance filters rather "
        "than peer-review technical flaws. This JoH submission remediates those themes: (i) "
        "clear hydrologic-operations framing and beat-the-global deployment rule; (ii) matched "
        "hard/soft/soft–global ablation with five public gauges; (iii) six publication figures "
        "and a full measured metrics table with no placeholders; (iv) correct single affiliation "
        "(Petro Pala Toos, Tehran, Iran). I am willing to review for the journal.",
    )
    add_para(cover, "Sincerely,", align="left")
    add_para(cover, "Mohammad Parsa Sohrabi", align="left", space_after=2)
    add_para(cover, "Petro Pala Toos, Tehran, Iran", align="left", space_after=2)
    add_para(cover, "oil.ms.sohrabi@gmail.com", align="left")
    cover_path = SRC / "HydroGate-JoH-cover-letter.docx"
    cover.save(cover_path)
    return out, cover_path


def mirror(ms: Path, cover: Path):
    PRODUCT.mkdir(parents=True, exist_ok=True)
    CORR.mkdir(parents=True, exist_ok=True)
    CORR_EL.mkdir(parents=True, exist_ok=True)
    for dest in (PRODUCT / ms.name, CORR / ms.name, CORR_EL / ms.name):
        shutil.copy2(ms, dest)
    for dest in (PRODUCT / cover.name, CORR / cover.name, CORR_EL / cover.name):
        shutil.copy2(cover, dest)
    for item in RD.rglob("*"):
        if item.is_file():
            rel = item.relative_to(RD)
            for root in (PRODUCT / "real-data", CORR / "hydrogate-real-data"):
                d = root / rel
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item, d)


def write_policies(ms: Path, cover: Path, df: pd.DataFrame):
    remediation = {
        "reject_letter": {
            "id": "hydrology-4687792",
            "from": "hydrology@mdpi.com",
            "date": "2026-10-28",
            "verbatim_criteria": [
                "discipline",
                "novelty",
                "general significance",
            ],
            "note": "Desk decline; not peer-review technical comments. Decision does not necessarily reflect quality.",
        },
        "prior_ms_defects_fixed": [
            "Removed placeholders ([Author names], [to be measured], image-spec-only figures)",
            "Single correct energy affiliation: Petro Pala Toos, Tehran, Iran",
            "Embedded 6 measured publication figures (not figure stubs)",
            "Full soft/soft-global ablation with metrics.csv numbers",
            "Explicit novelty + significance + discipline framing for JoH",
            "Cover letter documents remediation of MDPI desk themes",
            "No fabricated metrics; all values from real-data/metrics.csv",
        ],
        "how_resubmission_avoids_same_desk_reject": {
            "discipline": "Framed as hydrologic forecasting / operational evaluation for JoH audience",
            "novelty": "Matched hard/soft/soft-global ablation + beat-the-global operational rule",
            "significance": "Cross-gauge consistent negative result with actionable deployment guidance",
        },
        "host_journal": "Journal of Hydrology",
        "portal": "https://www.editorialmanager.com/hydrol/",
        "manuscript": ms.name,
        "cover_letter": cover.name,
        "figure_count": 6,
        "reviewer_willingness": "YES",
    }
    (SRC / "REJECT_REMEDIATION.json").write_text(
        json.dumps(remediation, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    meta_path = SRC / "META.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    meta.update(
        {
            "status": "reject_remediated_ready_for_portal",
            "reject_remediation_file": "REJECT_REMEDIATION.json",
            "manuscript": ms.name,
            "cover_letter": cover.name,
            "figure_count": 6,
            "reviewer_willingness": "YES",
            "mdpi_decline_criteria": ["discipline", "novelty", "general significance"],
        }
    )
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    policy = {
        "updated": "2026-12-04",
        "rule": "Before any portal re-registration, read the journal decline letter/email and remediate EVERY stated reason plus latent MS defects.",
        "required_steps": [
            "Extract verbatim reject criteria from email/portal PDF",
            "Map each criterion to concrete manuscript changes",
            "Fix placeholders, wrong affiliation, missing figures, unmeasured claims",
            "Require 5-7 descriptive publication figures from real product data",
            "Save remediation JSON beside META.json",
            "Write cover letter stating how prior reject themes are addressed (without shopping tone)",
            "Then submit; answer YES to reviewer willingness",
        ],
        "never": [
            "Resubmit unchanged content to a new host",
            "Invent metrics",
            "Leave [to be measured] or author placeholders",
            "Use health affiliation for energy papers or vice versa",
        ],
        "figures_per_article": {"min": 5, "max": 7},
        "reviewer_willingness": "always_yes",
    }
    (ROOT / "data" / "articles_reject_remediation_policy.json").write_text(
        json.dumps(policy, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (CORR / "REJECT_REMEDIATION-hydrogate.json").write_text(
        json.dumps(remediation, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def main():
    df = pd.read_csv(RD / "metrics.csv")
    df["site"] = df["name"].map(SHORT)
    for f, _ in FIG_FILES:
        assert (FIGS / f).exists(), f
    ms, cover = build(df)
    mirror(ms, cover)
    write_policies(ms, cover, df)
    print("OK", ms)
    print("COVER", cover)
    print("SIZE", ms.stat().st_size)


if __name__ == "__main__":
    main()
