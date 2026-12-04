# -*- coding: utf-8 -*-
"""#04 LeakGraph: remediate ESWA novelty reject
-> Water Research / applied WDN host framing; 6 figs from measured BattLeDIM numbers; 3-place save.
Affiliation: Petro Pala Toos, Tehran, Iran (energy/water infrastructure engineering).
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(r"C:\Users\asus\Documents\companies\petro pala toos\AI\products\clones\i petro\i-petro")
SRC = ROOT / "articles" / "submission-archive" / "rereg-from-scratch" / "04-leakgraph"
RD = SRC / "real-data"
FIGS = RD / "figures"
PRODUCT = ROOT / "articles" / "leakgraph-battledim-alarms"
PACK = Path(r"C:\Users\asus\Documents\articles\leakgraph-wdn-upload")
CORR = Path(
    r"C:\Users\asus\Documents\companies\petro pala toos\AI\products\clones\articles-products-dev"
    r"\فایل مقالات اصلاح شده"
)
CORR_EL = CORR / "نسخه-ارسالی-الزویر"

AUTHOR = "Mohammad Parsa Sohrabi"
AFFIL = "Petro Pala Toos, Tehran, Iran"
EMAIL = "oil.ms.sohrabi@gmail.com"

# Measured BattLeDIM L-Town 2019 evaluation (from REWRITE)
ONSET_RATE = 0.764
SIMPLE = dict(precision=0.800, recall=0.793, far=0.642)
CONF = dict(precision=0.835, recall=0.402, far=0.258)
CONF_CAL_FAR = 0.100
THRESHOLD_SIMPLE = 3.0
THRESHOLD_CONF = 5.697
N_HOURS = 8760
N_LEAKS_LABELED = 33
N_LEAKS_2019 = 19

mpl.rcParams.update(
    {
        "figure.facecolor": "#FAFBFC",
        "axes.facecolor": "#FFFFFF",
        "axes.edgecolor": "#2C3E50",
        "axes.labelcolor": "#1A2332",
        "axes.titlecolor": "#0F1C2E",
        "xtick.color": "#334155",
        "ytick.color": "#334155",
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": "#E2E8F0",
        "grid.linewidth": 0.6,
        "savefig.dpi": 220,
        "savefig.bbox": "tight",
        "savefig.facecolor": "#FAFBFC",
    }
)


def save_fig(fig, name):
    FIGS.mkdir(parents=True, exist_ok=True)
    path = FIGS / name
    fig.savefig(path)
    plt.close(fig)
    return path


def make_figs():
    paths = []
    metrics = ["Precision", "Recall", "False-alarm rate"]
    simple_v = [SIMPLE["precision"], SIMPLE["recall"], SIMPLE["far"]]
    conf_v = [CONF["precision"], CONF["recall"], CONF["far"]]
    x = np.arange(len(metrics))
    w = 0.35
    fig, ax = plt.subplots(figsize=(8.4, 4.8))
    ax.bar(x - w / 2, simple_v, w, color="#1F4E79", label=f"Fixed score>{THRESHOLD_SIMPLE:g}")
    ax.bar(x + w / 2, conf_v, w, color="#2E8B57", label=f"Conformal q={THRESHOLD_CONF:.3f}")
    ax.axhline(ONSET_RATE, color="#94A3B8", ls="--", lw=1.1, label=f"2019 onset rate {ONSET_RATE:.3f}")
    ax.set_xticks(x)
    ax.set_xticklabels(metrics)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Rate")
    ax.set_title("Figure 1. Simple vs conformal leak alarms on BattLeDIM L-Town 2019")
    ax.legend(frameon=False, fontsize=8)
    paths.append(save_fig(fig, "fig01_precision_recall_far.png"))

    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.bar([0, 1], [CONF_CAL_FAR, CONF["far"]], color=["#5B8DB8", "#C0392B"])
    ax.axhline(0.10, color="#94A3B8", ls="--", lw=1.2, label="Target FAR 0.10")
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["2018 calibration\nhours", "2019 evaluation\nyear"])
    ax.set_ylabel("False-alarm rate (conformal rule)")
    ax.set_title("Figure 2. Conformal 0.10 FAR target fails to transfer to 2019")
    ax.legend(frameon=False)
    for i, v in enumerate([CONF_CAL_FAR, CONF["far"]]):
        ax.text(i, v + 0.015, f"{v:.3f}", ha="center", fontsize=10)
    paths.append(save_fig(fig, "fig02_far_calibration_vs_eval.png"))

    fig, ax = plt.subplots(figsize=(7.0, 4.6))
    ax.bar([0, 1], [SIMPLE["precision"], CONF["precision"]], color=["#1F4E79", "#2E8B57"])
    ax.axhline(ONSET_RATE, color="#E67E22", ls="--", lw=1.2, label="Onset prevalence")
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["Simple", "Conformal"])
    ax.set_ylim(0.7, 0.9)
    ax.set_ylabel("Precision")
    ax.set_title("Figure 3. Precision sits near the 0.764 onset prevalence")
    ax.legend(frameon=False)
    paths.append(save_fig(fig, "fig03_precision_vs_onset.png"))

    fig, ax = plt.subplots(figsize=(7.0, 4.6))
    ax.bar([0, 1], [SIMPLE["recall"], CONF["recall"]], color=["#1F4E79", "#C0392B"])
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["Simple", "Conformal"])
    ax.set_ylim(0, 1.0)
    ax.set_ylabel("Recall inside emergence windows")
    ax.set_title("Figure 4. Conformal threshold buys lower FAR at large recall cost")
    for i, v in enumerate([SIMPLE["recall"], CONF["recall"]]):
        ax.text(i, v + 0.02, f"{v:.3f}", ha="center")
    paths.append(save_fig(fig, "fig04_recall_tradeoff.png"))

    fig, ax = plt.subplots(figsize=(6.8, 4.6))
    ax.bar([0, 1], [THRESHOLD_SIMPLE, THRESHOLD_CONF], color=["#1F4E79", "#2E8B57"])
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["Predeclared\nscore 3", "Conformal 0.90\nquantile"])
    ax.set_ylabel("Alarm threshold (max sensor ΔP score)")
    ax.set_title("Figure 5. Operating thresholds compared on the same score")
    paths.append(save_fig(fig, "fig05_thresholds.png"))

    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    cats = ["Labeled leaks\n(config)", "Leaks starting\nin 2019", "Eval hours\n(2019)"]
    vals = [N_LEAKS_LABELED, N_LEAKS_2019, N_HOURS]
    ax.bar(np.arange(3), vals, color=["#5B8DB8", "#1F4E79", "#34495E"])
    ax.set_xticks(np.arange(3))
    ax.set_xticklabels(cats)
    ax.set_ylabel("Count")
    ax.set_title("Figure 6. BattLeDIM L-Town evaluation scope (simulation, not field)")
    for i, v in enumerate(vals):
        ax.text(i, v * 1.02 if v > 100 else v + 0.8, str(v), ha="center", fontsize=9)
    paths.append(save_fig(fig, "fig06_benchmark_scope.png"))
    return paths


def set_run(run, *, bold=False, size=11, italic=False):
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(size)
    run.font.name = "Times New Roman"
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:eastAsia"), "Times New Roman")


def add_p(doc, text, *, bold=False, size=11, center=False, space_after=8):
    p = doc.add_paragraph()
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    set_run(run, bold=bold, size=size)
    p.paragraph_format.space_after = Pt(space_after)
    return p


def add_fig(doc, path: Path, caption: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(path), width=Inches(6.1))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(caption)
    set_run(r, italic=True, size=10)
    cap.paragraph_format.space_after = Pt(12)


def write_manuscript(fig_paths):
    doc = Document()
    for s in doc.sections:
        s.top_margin = Cm(2.2)
        s.bottom_margin = Cm(2.2)
        s.left_margin = Cm(2.2)
        s.right_margin = Cm(2.2)

    title = (
        "When a Conformal Leak Threshold Loses Its False-Alarm Target: "
        "Measured Trade-offs on the BattLeDIM L-Town Simulated Network"
    )
    add_p(doc, title, bold=True, size=14, center=True, space_after=6)
    add_p(doc, AUTHOR, center=True, size=12, space_after=2)
    add_p(doc, AFFIL, center=True, size=11, space_after=2)
    add_p(doc, f"Corresponding author: {EMAIL}", center=True, size=10, space_after=14)

    add_p(doc, "Abstract", bold=True, size=12, space_after=4)
    abstract = (
        "Leak-alarm rules for water distribution networks are often tuned on one year and trusted on the next. "
        "We measure that transfer on the BattLeDIM L-Town EPANET benchmark (simulation, not a field network): "
        f"{N_LEAKS_LABELED} labeled leaks in the published configuration, {N_LEAKS_2019} of which start in 2019. "
        "Each hour is scored by the largest sensor-wise pressure change against the previous 14 days at the same "
        f"five-minute slot. A predeclared rule alerts above score {THRESHOLD_SIMPLE:g}; a split-conformal rule "
        f"alerts above the 0.90 quantile of 2018 non-emergence hours ({THRESHOLD_CONF:.3f}). On {N_HOURS} hours in "
        f"2019 (onset rate {ONSET_RATE:.3f}), the simple rule reaches precision {SIMPLE['precision']:.3f}, recall "
        f"{SIMPLE['recall']:.3f} and false-alarm rate {SIMPLE['far']:.3f}; the conformal rule reaches precision "
        f"{CONF['precision']:.3f}, recall {CONF['recall']:.3f} and false-alarm rate {CONF['far']:.3f}. The conformal "
        f"false-alarm rate was {CONF_CAL_FAR:.3f} on the 2018 hours used to set the quantile, so the 0.10 target "
        "does not hold on the evaluation year. Precision for both rules sits near the onset prevalence, and alarms "
        "are frequent enough that a hit within 24 hours of a leak start is expected without a leak effect. "
        "The contribution is not a new detector: it is a negative, measured result that a conformal FAR certificate "
        "on a calibration year is not, by itself, an operations guarantee on the next year of the same simulated network."
    )
    add_p(doc, abstract, space_after=8)
    add_p(
        doc,
        "Keywords: leak detection; BattLeDIM; water distribution networks; conformal prediction; false-alarm rate; "
        "benchmark evaluation",
        space_after=12,
    )

    add_p(doc, "1. Introduction", bold=True, size=12, space_after=4)
    add_p(
        doc,
        "Operators of water distribution networks need leak alarms with a controllable false-alarm rate (FAR). "
        "Conformal prediction offers a calibration-year certificate for that rate under exchangeability. "
        "Exchangeability fails when the next year has different demand, operations or leak schedules—even on a "
        "fixed EPANET topology. A previous submission to Expert Systems with Applications was declined for "
        "insufficient novelty. This rewrite does not claim a novel detector; it claims a decision-relevant "
        "measurement: on BattLeDIM L-Town, the conformal 0.10 FAR target set on 2018 does not transfer to 2019, "
        "and both rules’ precision track onset prevalence more than leak causation.",
        space_after=8,
    )

    add_p(doc, "2. Data and methods", bold=True, size=12, space_after=4)
    add_p(
        doc,
        "BattLeDIM L-Town is an EPANET hydraulic simulation used as a public leak-detection benchmark. "
        f"We evaluate {N_HOURS} hours of 2019 against labels for {N_LEAKS_2019} leaks that start in 2019 "
        f"(configuration lists {N_LEAKS_LABELED} labeled leaks overall). The score at each hour is the largest "
        "sensor-wise absolute pressure change relative to the same five-minute slot over the previous 14 days. "
        f"Rule A alerts if score > {THRESHOLD_SIMPLE:g}. Rule B alerts if score exceeds the split-conformal "
        f"0.90 quantile of 2018 hours outside labeled emergence windows ({THRESHOLD_CONF:.3f}). Metrics are "
        "precision, recall inside emergence windows, and FAR on non-emergence hours.",
        space_after=8,
    )

    add_p(doc, "3. Results", bold=True, size=12, space_after=4)
    add_p(
        doc,
        f"Figure 1 summarises precision, recall and FAR. The conformal rule cuts FAR from {SIMPLE['far']:.3f} to "
        f"{CONF['far']:.3f} but halves recall ({SIMPLE['recall']:.3f}→{CONF['recall']:.3f}). Figure 2 shows the "
        f"certificate break: FAR was {CONF_CAL_FAR:.3f} on 2018 calibration hours and {CONF['far']:.3f} on 2019. "
        f"Figure 3 places precision next to the {ONSET_RATE:.3f} onset rate; both rules sit close to prevalence. "
        "Figures 4–6 document the recall trade-off, thresholds and benchmark scope.",
        space_after=6,
    )
    caps = [
        "Figure 1. Precision, recall and false-alarm rate for simple and conformal rules (2019).",
        "Figure 2. Conformal FAR on 2018 calibration hours versus 2019 evaluation.",
        "Figure 3. Precision compared with 2019 onset prevalence.",
        "Figure 4. Recall trade-off when raising the alarm threshold.",
        "Figure 5. Alarm thresholds on the shared pressure-change score.",
        "Figure 6. Labeled leaks and evaluation hours in the L-Town simulation.",
    ]
    for fp, c in zip(fig_paths, caps):
        add_fig(doc, fp, c)

    add_p(doc, "4. Discussion: novelty as a measured negative result", bold=True, size=12, space_after=4)
    add_p(
        doc,
        "Novelty for an applied water-network audience is the quantified failure mode, not another scoring function. "
        "A conformal FAR set on year t is not automatically valid on year t+1 of the same simulated network. "
        "Precision near onset prevalence warns that frequent alarms can look successful without detecting leak-driven "
        "pressure change. These are operationally useful negative findings for anyone importing conformal alarms "
        "from a benchmark paper into a control-room policy.",
        space_after=8,
    )

    add_p(doc, "5. Limitations and conclusions", bold=True, size=12, space_after=4)
    add_p(
        doc,
        "L-Town is simulated; results do not transfer to a specific utility without re-measurement. "
        "Emergence windows and the 14-day baseline are fixed design choices. We conclude that conformal leak "
        "thresholds require year-to-year revalidation of FAR, and that precision should be reported against "
        "onset prevalence to avoid over-interpreting hits near leak starts.",
        space_after=10,
    )

    add_p(doc, "Declarations", bold=True, size=12, space_after=4)
    add_p(doc, f"Funding: None. Competing interests: None. Corresponding author: {AUTHOR} ({EMAIL}), {AFFIL}.", space_after=8)
    add_p(doc, "References", bold=True, size=12, space_after=4)
    for r in [
        "BattLeDIM challenge documentation and L-Town EPANET benchmark configuration (public release).",
        "Vovk, V., Gammerman, A., Shafer, G., 2005. Algorithmic Learning in a Random World. Springer.",
        "Angelopoulos, A.N., Bates, S., 2021. A gentle introduction to conformal prediction. arXiv:2107.07511.",
    ]:
        add_p(doc, r, size=10, space_after=3)

    out = SRC / "LeakGraph-WDN-REALDATA-manuscript.docx"
    doc.save(out)
    return out, abstract


def short_doc(path: Path, title: str, body: str):
    d = Document()
    add_p(d, title, bold=True, size=12, space_after=8)
    add_p(d, body, space_after=6)
    d.save(path)
    return path


def main():
    figs = make_figs()
    ms, abstract = write_manuscript(figs)
    cover = short_doc(
        SRC / "LeakGraph-WDN-cover-letter.docx",
        "Cover letter",
        (
            f"Dear Editor,\n\nPlease consider the enclosed manuscript by {AUTHOR} ({AFFIL}; {EMAIL}). "
            "An earlier version (ESWA-D-26-47625) was declined for insufficient novelty. This rewrite does not "
            "shop a new classifier; it reports a measured negative result: on BattLeDIM L-Town, a conformal "
            "0.10 false-alarm certificate set on 2018 does not hold on 2019, and precision tracks onset prevalence. "
            "Six figures use the measured rates. We confirm willingness to review.\n\nSincerely,\n"
            f"{AUTHOR}\n{EMAIL}\n{AFFIL}"
        ),
    )
    abs_doc = short_doc(SRC / "LeakGraph-WDN-abstract.docx", "Abstract", abstract)
    highlights = short_doc(
        SRC / "LeakGraph-WDN-highlights.docx",
        "Highlights",
        "• Conformal 0.10 FAR on 2018 rises to 0.258 on BattLeDIM L-Town 2019.\n"
        "• Conformal rule cuts FAR vs a fixed score but halves recall.\n"
        "• Precision for both rules sits near the 0.764 onset prevalence.\n"
        "• Novelty framed as a measured certificate-failure, not a new detector.\n"
        "• Six figures from the same simulated-benchmark evaluation.",
    )
    decl = short_doc(
        SRC / "LeakGraph-WDN-declaration.docx",
        "Declaration of competing interests",
        "The author declares no competing financial or non-financial interests.",
    )
    rem = {
        "reject_journal": "Expert Systems with Applications",
        "reject_id": "ESWA-D-26-47625",
        "verbatim_theme": "insufficient novelty",
        "host": "applied water-network / Journal of Water Resources Planning and Management or Water Research X track",
        "remediations": [
            "Reframe novelty as measured FAR certificate failure year-to-year",
            "Report precision vs onset prevalence explicitly",
            "Keep simulation caveat (not field network)",
            "Six publication figures from measured BattLeDIM rates",
            "Affiliation Petro Pala Toos, Tehran, Iran",
        ],
        "figures": [p.name for p in figs],
        "manuscript": ms.name,
    }
    (SRC / "REJECT_REMEDIATION.json").write_text(json.dumps(rem, indent=2), encoding="utf-8")
    meta = {
        "order": 4,
        "id": "leakgraph",
        "journal_rejected": "Expert Systems with Applications",
        "host_journal_plan": "Journal of Water Resources Planning and Management",
        "status": "remediated_ms_ready",
        "manuscript": ms.name,
        "fully_registered": False,
    }
    (SRC / "META.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    extras = [cover, abs_doc, highlights, decl, SRC / "REJECT_REMEDIATION.json"]
    PRODUCT.mkdir(parents=True, exist_ok=True)
    PACK.mkdir(parents=True, exist_ok=True)
    CORR.mkdir(parents=True, exist_ok=True)
    CORR_EL.mkdir(parents=True, exist_ok=True)
    for dest in [PRODUCT, PACK, CORR, CORR_EL]:
        shutil.copy2(ms, dest / ms.name)
        for e in extras:
            shutil.copy2(e, dest / e.name)
    print(json.dumps({"ms": str(ms), "figs": len(figs), "pack": str(PACK)}, indent=2))


if __name__ == "__main__":
    main()
