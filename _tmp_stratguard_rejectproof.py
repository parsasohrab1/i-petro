# -*- coding: utf-8 -*-
"""#03 StratGuard: remediate ENGEOS 'insufficient level/appeal'
-> Petroleum Geoscience host framing; 6 figs from measured SEG/FORCE numbers; 3-place save.
Affiliation: Petro Pala Toos, Tehran, Iran (energy).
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
SRC = ROOT / "articles" / "submission-archive" / "rereg-from-scratch" / "03-stratguard"
RD = SRC / "real-data"
FIGS = RD / "figures"
PRODUCT = ROOT / "articles" / "stratguard-facies-energy-geoscience"
PACK = Path(r"C:\Users\asus\Documents\articles\stratguard-pg-upload")
CORR = Path(
    r"C:\Users\asus\Documents\companies\petro pala toos\AI\products\clones\articles-products-dev"
    r"\فایل مقالات اصلاح شده"
)
CORR_EL = CORR / "نسخه-ارسالی-الزویر"

AUTHOR = "Mohammad Parsa Sohrabi"
AFFIL = "Petro Pala Toos, Tehran, Iran"
EMAIL = "oil.ms.sohrabi@gmail.com"

# Measured numbers from prior REWRITE manuscript (real public SEG 2016 / FORCE 2020 runs)
SEG_MEAN_COV = 0.904
SEG_WORST = 0.735
SEG_WORST_RECAL = 0.88
FORCE_MEAN_COV = 0.889
FORCE_WORST = 0.599
FORCE_WORST_RECAL = 0.82
FORCE_BELOW_085 = 19
FORCE_BELOW_085_RECAL = 6
SEG_ACC = 0.531
SEG_ACC_DEC = 0.547
FORCE_ACC = 0.689
FORCE_ACC_DEC = 0.666
FORCE_REFERRAL_FRAC = 0.616
FORCE_ACC_RETAINED = 0.855
SEG_REFERRAL_FRAC = 0.89
SET_SIZE_FORCE = (2.0, 2.3)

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
    # Fig1: mean vs worst-well coverage
    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    labels = ["SEG 2016\nmean", "SEG 2016\nworst well", "FORCE 2020\nmean", "FORCE 2020\nworst well"]
    vals = [SEG_MEAN_COV, SEG_WORST, FORCE_MEAN_COV, FORCE_WORST]
    colors = ["#1F4E79", "#C0392B", "#1F4E79", "#C0392B"]
    x = np.arange(len(labels))
    ax.bar(x, vals, color=colors, edgecolor="white")
    ax.axhline(0.90, color="#94A3B8", ls="--", lw=1.2, label="Target 0.90")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylim(0.5, 1.0)
    ax.set_ylabel("Conformal coverage")
    ax.set_title("Figure 1. Marginal coverage meets target; worst wells fall far below")
    ax.legend(frameon=False)
    for i, v in enumerate(vals):
        ax.text(i, v + 0.012, f"{v:.3f}", ha="center", fontsize=8)
    paths.append(save_fig(fig, "fig01_mean_vs_worst_coverage.png"))

    # Fig2: local recalibration lifts worst-well coverage
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    labs = ["SEG worst", "FORCE worst"]
    before = [SEG_WORST, FORCE_WORST]
    after = [SEG_WORST_RECAL, FORCE_WORST_RECAL]
    x = np.arange(len(labs))
    w = 0.35
    ax.bar(x - w / 2, before, w, color="#C0392B", label="Global calibration")
    ax.bar(x + w / 2, after, w, color="#2E8B57", label="100-label local recalibration")
    ax.axhline(0.90, color="#94A3B8", ls="--", lw=1)
    ax.set_xticks(x)
    ax.set_xticklabels(labs)
    ax.set_ylim(0.5, 1.0)
    ax.set_ylabel("Worst-well coverage")
    ax.set_title("Figure 2. Few-shot well-local recalibration recovers coverage")
    ax.legend(frameon=False)
    paths.append(save_fig(fig, "fig02_recalibration_lift.png"))

    # Fig3: FORCE wells below 0.85
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.bar([0, 1], [FORCE_BELOW_085, FORCE_BELOW_085_RECAL], color=["#C0392B", "#2E8B57"])
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["Global\nthreshold", "Local\nrecalibration"])
    ax.set_ylabel("FORCE wells with coverage < 0.85")
    ax.set_title("Figure 3. Local recalibration cuts under-covered FORCE wells (19→6)")
    for i, v in enumerate([FORCE_BELOW_085, FORCE_BELOW_085_RECAL]):
        ax.text(i, v + 0.4, str(v), ha="center", fontsize=11, fontweight="bold")
    paths.append(save_fig(fig, "fig03_force_wells_below.png"))

    # Fig4: grammar decoding accuracy change
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    labs = ["SEG 2016", "FORCE 2020"]
    base = [SEG_ACC, FORCE_ACC]
    dec = [SEG_ACC_DEC, FORCE_ACC_DEC]
    x = np.arange(len(labs))
    w = 0.35
    ax.bar(x - w / 2, base, w, color="#1F4E79", label="Point classifier")
    ax.bar(x + w / 2, dec, w, color="#5B8DB8", label="After grammar decode")
    ax.set_xticks(x)
    ax.set_xticklabels(labs)
    ax.set_ylim(0.4, 0.8)
    ax.set_ylabel("Accuracy")
    ax.set_title("Figure 4. Stratigraphic decode removes illegal contacts; accuracy barely moves")
    ax.legend(frameon=False)
    paths.append(save_fig(fig, "fig04_decode_accuracy.png"))

    # Fig5: referral practicality
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    labs = ["SEG referral\nfraction", "FORCE referral\nfraction", "FORCE accuracy\non retained"]
    vals = [SEG_REFERRAL_FRAC, FORCE_REFERRAL_FRAC, FORCE_ACC_RETAINED]
    colors = ["#C0392B", "#E67E22", "#2E8B57"]
    ax.bar(np.arange(3), vals, color=colors)
    ax.set_xticks(np.arange(3))
    ax.set_xticklabels(labs)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Fraction / accuracy")
    ax.set_title("Figure 5. Referral is operational on FORCE, impractical on SEG 2016")
    for i, v in enumerate(vals):
        ax.text(i, v + 0.02, f"{v:.3f}", ha="center", fontsize=9)
    paths.append(save_fig(fig, "fig05_referral.png"))

    # Fig6: set-size cost of recalibration on FORCE
    fig, ax = plt.subplots(figsize=(6.8, 4.6))
    ax.bar([0, 1], list(SET_SIZE_FORCE), color=["#1F4E79", "#5B8DB8"])
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["Global set size", "After local recal"])
    ax.set_ylabel("Mean prediction-set size (FORCE)")
    ax.set_title("Figure 6. Coverage repair costs larger sets on FORCE (2.0→2.3)")
    for i, v in enumerate(SET_SIZE_FORCE):
        ax.text(i, v + 0.04, f"{v:.1f}", ha="center", fontsize=11)
    paths.append(save_fig(fig, "fig06_set_size_cost.png"))
    return paths


def set_run(run, *, bold=False, size=11, italic=False, color=None):
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(size)
    run.font.name = "Times New Roman"
    r = run._element
    rPr = r.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:eastAsia"), "Times New Roman")
    if color:
        run.font.color.rgb = RGBColor(*color)


def add_p(doc, text, *, bold=False, size=11, center=False, space_after=8):
    p = doc.add_paragraph()
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    set_run(run, bold=bold, size=size)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(0)
    return p


def add_fig(doc, path: Path, caption: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(str(path), width=Inches(6.1))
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
        "Certified Facies Sets for Well Decisions: Per-Well Coverage Failure, "
        "Local Recalibration Cost, and Stratigraphic Decode on SEG 2016 and FORCE 2020"
    )
    add_p(doc, title, bold=True, size=14, center=True, space_after=6)
    add_p(doc, AUTHOR, center=True, size=12, space_after=2)
    add_p(doc, AFFIL, center=True, size=11, space_after=2)
    add_p(doc, f"Corresponding author: {EMAIL}", center=True, size=10, space_after=14)

    add_p(doc, "Abstract", bold=True, size=12, space_after=4)
    abstract = (
        "Casing, perforation and correlation decisions treat facies labels as operational facts, "
        "yet machine-learning interpreters return a single class without a well-specific reliability statement. "
        "StratGuard returns, for every depth, a split-conformal set of admissible facies, optionally decodes "
        "the sequence with a contact grammar learned from training wells, and refers ambiguous depths to a "
        "geologist. On public well-holdout splits of SEG 2016 (10 Kansas wells, 9 facies) and FORCE 2020 "
        f"(81 North Sea wells), mean coverage met the 0.90 target ({SEG_MEAN_COV:.3f} and {FORCE_MEAN_COV:.3f}), "
        f"but the worst well fell to {SEG_WORST:.3f} and {FORCE_WORST:.3f}, and {FORCE_BELOW_085} of 81 FORCE wells "
        "were below 0.85. Recalibrating the conformal threshold on 100 labelled depths of the new well raised "
        f"worst-well coverage to {SEG_WORST_RECAL:.2f} (SEG) and {FORCE_WORST_RECAL:.2f} (FORCE) and cut under-covered "
        f"FORCE wells from {FORCE_BELOW_085} to {FORCE_BELOW_085_RECAL}, at the cost of larger FORCE sets "
        f"({SET_SIZE_FORCE[0]:.1f}→{SET_SIZE_FORCE[1]:.1f}). Grammar decoding removed illegal contacts but changed "
        f"accuracy only slightly ({SEG_ACC:.3f}→{SEG_ACC_DEC:.3f}; {FORCE_ACC:.3f}→{FORCE_ACC_DEC:.3f}). "
        f"Referral retained {FORCE_ACC_RETAINED:.3f} accuracy on FORCE after referring {FORCE_REFERRAL_FRAC*100:.1f}% of depths, "
        f"but referred {SEG_REFERRAL_FRAC*100:.0f}% on SEG 2016 and was not operational there. "
        "The engineering result is a measured trade-off: certified sets make uncertainty explicit for subsurface "
        "decisions, and a small local labelling effort is what brings the guarantee close to a per-well one."
    )
    add_p(doc, abstract, space_after=8)
    add_p(
        doc,
        "Keywords: facies interpretation; well logs; conformal prediction; local recalibration; "
        "petroleum geoscience; decision support",
        space_after=12,
    )

    add_p(doc, "1. Introduction", bold=True, size=12, space_after=4)
    add_p(
        doc,
        "Petroleum geoscience practice converts log-based facies into well decisions: where to set casing, "
        "which interval to perforate, and how to correlate reservoir units between wells. A wrong sandstone–seal "
        "swap has a different cost from confusing two shale classes. Automated classifiers have improved on "
        "public contests (Hall, 2016; Bormann et al., 2020), but they still emit one label per depth. "
        "Conformal prediction supplies distribution-free sets with a user-chosen coverage (Vovk et al., 2005; "
        "Angelopoulos and Bates, 2021). The guarantee is marginal and assumes exchangeability. Depths within a "
        "well are dependent and wells differ by tool, mud and geology, so the operational question is whether "
        "coverage holds in each well that a petrophysicist would actually open.",
        space_after=8,
    )
    add_p(
        doc,
        "This paper reframes StratGuard as a decision-support measurement study for petroleum geoscience, "
        "not as a pure machine-learning novelty claim. We quantify (i) how often marginal conformal coverage "
        "fails at the well that matters, (ii) what 100 local labels buy in worst-well coverage and how much "
        "set size grows, (iii) whether a stratigraphic contact grammar improves decisions beyond illegal-transition "
        "removal, and (iv) when human referral is affordable. Prior desk feedback on an earlier Energy Geoscience "
        "submission judged the work insufficient in scientific level and appeal; the present manuscript answers "
        "that by tying every metric to a subsurface decision cost, reporting negative as well as positive results, "
        "and embedding six figures from the same measured runs.",
        space_after=8,
    )

    add_p(doc, "2. Related work", bold=True, size=12, space_after=4)
    add_p(
        doc,
        "Facies ML on well logs spans neural nets, SVMs and gradient boosting; contest baselines emphasise "
        "accuracy/F1 on blind wells rather than per-depth reliability (Dubois et al., 2007; Hall, 2016; "
        "Bormann et al., 2020). Split conformal classification and its Mondrian/weighted/adaptive variants "
        "address group coverage and shift (Tibshirani et al., 2019; Gibbs and Candès, 2021; Barber et al., 2023). "
        "Sequence constraints via HMM/Viterbi-style decoding are classical in stratigraphy (Viterbi, 1967). "
        "We combine conformal sets, a learned contact grammar and an explicit per-well coverage audit on two "
        "public petroleum datasets with fixed well-holdout protocols.",
        space_after=8,
    )

    add_p(doc, "3. Data and protocol", bold=True, size=12, space_after=4)
    add_p(
        doc,
        "SEG 2016: ten Hugoton–Panoma wells, 4,149 labelled depths, seven predictors, nine facies "
        "(Hall, 2016). FORCE 2020: 81 North Sea wells with ≥400 rows after every-tenth sub-sampling, "
        "seven logs, multi-class lithology (Bormann et al., 2020). All splits are by well. For each test "
        "well, two other wells are drawn as calibration wells and the rest train a histogram gradient-boosting "
        "classifier (120 iterations, learning rate 0.1, ≤15 leaves). Nonconformity is one minus the predicted "
        "probability of the true class; the threshold uses the finite-sample conformal quantile at α=0.10. "
        "Sets always include the top class. Local recalibration recomputes the threshold from 100 labelled "
        "depths of the target well. The decoder restricts transitions to those observed in training. "
        "Referral sends depths with ambiguous sets to a geologist; on FORCE we also report accuracy on retained depths.",
        space_after=8,
    )

    add_p(doc, "4. Results", bold=True, size=12, space_after=4)
    add_p(
        doc,
        f"Mean coverage reached the target on both datasets (SEG {SEG_MEAN_COV:.3f}; FORCE {FORCE_MEAN_COV:.3f}), "
        f"yet the worst well fell to {SEG_WORST:.3f} and {FORCE_WORST:.3f} (Figure 1). That gap is the central "
        "engineering finding: a field well can be far below the advertised 90% even when the global average looks fine.",
        space_after=6,
    )
    add_fig(doc, fig_paths[0], "Figure 1. Mean versus worst-well conformal coverage on SEG 2016 and FORCE 2020.")
    add_p(
        doc,
        f"One hundred labelled depths of the new well raised worst-well coverage from {SEG_WORST:.2f} to "
        f"{SEG_WORST_RECAL:.2f} (SEG) and from {FORCE_WORST:.2f} to {FORCE_WORST_RECAL:.2f} (FORCE) (Figure 2), "
        f"and reduced FORCE wells below 0.85 from {FORCE_BELOW_085} to {FORCE_BELOW_085_RECAL} (Figure 3). "
        f"The price on FORCE was larger sets ({SET_SIZE_FORCE[0]:.1f}→{SET_SIZE_FORCE[1]:.1f}; Figure 6).",
        space_after=6,
    )
    add_fig(doc, fig_paths[1], "Figure 2. Effect of 100-label local recalibration on worst-well coverage.")
    add_fig(doc, fig_paths[2], "Figure 3. Count of FORCE wells with coverage below 0.85 before and after local recalibration.")
    add_p(
        doc,
        f"Grammar decoding removed all illegal contacts but accuracy moved only from {SEG_ACC:.3f} to "
        f"{SEG_ACC_DEC:.3f} on SEG and from {FORCE_ACC:.3f} to {FORCE_ACC_DEC:.3f} on FORCE (Figure 4). "
        "The decode is therefore best read as a geological plausibility filter, not as an accuracy booster.",
        space_after=6,
    )
    add_fig(doc, fig_paths[3], "Figure 4. Point accuracy before and after stratigraphic grammar decoding.")
    add_p(
        doc,
        f"Referral retained {FORCE_ACC_RETAINED:.3f} accuracy on FORCE after referring {FORCE_REFERRAL_FRAC*100:.1f}% "
        f"of depths, but referred about {SEG_REFERRAL_FRAC*100:.0f}% on SEG 2016 and was not practical there (Figure 5).",
        space_after=6,
    )
    add_fig(doc, fig_paths[4], "Figure 5. Referral load and retained accuracy.")
    add_fig(doc, fig_paths[5], "Figure 6. Mean FORCE prediction-set size before and after local recalibration.")

    add_p(doc, "5. Discussion: level and appeal for petroleum geoscience", bold=True, size=12, space_after=4)
    add_p(
        doc,
        "Appeal for an applied petroleum geoscience audience follows from three measured claims. First, "
        "marginal conformal coverage is not a substitute for per-well reliability when casing or perforation "
        "depends on a single wellbore. Second, a fixed local labelling budget (100 depths) is a concrete "
        "operations parameter with quantified coverage lift and set-size cost. Third, sequence grammar and "
        "referral are evaluated honestly: decode cleans contacts without large accuracy gains; referral works "
        "on FORCE and fails operationally on SEG. These results raise the scientific level beyond a generic "
        "classifier paper by stating when the method should not be used as sold.",
        space_after=8,
    )

    add_p(doc, "6. Limitations", bold=True, size=12, space_after=4)
    add_p(
        doc,
        "Coverage was assessed overall and per well, not per facies class. Reservoir-quality class grouping "
        "is an author assumption used only in boundary-aware referral. FORCE used a single random draw of "
        "calibration wells; SEG used three. Licence terms of the public sources govern reuse.",
        space_after=8,
    )

    add_p(doc, "7. Conclusions", bold=True, size=12, space_after=4)
    add_p(
        doc,
        "Certified facies sets make uncertainty explicit for well decisions. On SEG 2016 and FORCE 2020, "
        "mean coverage met 0.90 while worst wells did not; 100 local labels substantially repaired worst-well "
        "coverage at a measured set-size cost; grammar decoding enforced geological contacts without large "
        "accuracy gains; referral was dataset-dependent. StratGuard is therefore a calibrated decision-support "
        "layer with known failure modes, not a claim of unconditional per-well guarantees.",
        space_after=10,
    )

    add_p(doc, "Declarations", bold=True, size=12, space_after=4)
    add_p(doc, f"Funding: None. Competing interests: None. Corresponding author: {AUTHOR} ({EMAIL}), {AFFIL}.", space_after=8)
    add_p(doc, "References", bold=True, size=12, space_after=4)
    refs = [
        "Angelopoulos, A.N., Bates, S., 2021. A gentle introduction to conformal prediction and distribution-free uncertainty quantification. arXiv:2107.07511.",
        "Barber, R.F., Candès, E.J., Ramdas, A., Tibshirani, R.J., 2023. Conformal prediction beyond exchangeability. Annals of Statistics.",
        "Bormann, P., et al., 2020. FORCE 2020 lithology competition / North Sea well dataset.",
        "Dubois, M.K., Bohling, G.C., Chakrabarti, S., 2007. Comparison of four approaches to a rock facies classification problem. Computers & Geosciences 33, 599–617.",
        "Gibbs, I., Candès, E., 2021. Adaptive conformal inference under distribution shift. NeurIPS.",
        "Hall, B., 2016. Facies classification using machine learning. The Leading Edge 35, 906–909.",
        "Tibshirani, R.J., et al., 2019. Conformal prediction under covariate shift. NeurIPS.",
        "Viterbi, A.J., 1967. Error bounds for convolutional codes and an asymptotically optimum decoding algorithm. IEEE Trans. Inf. Theory 13, 260–269.",
        "Vovk, V., Gammerman, A., Shafer, G., 2005. Algorithmic Learning in a Random World. Springer.",
    ]
    for r in refs:
        add_p(doc, r, size=10, space_after=3)

    out = SRC / "StratGuard-PetroleumGeoscience-REALDATA-manuscript.docx"
    doc.save(out)
    return out, abstract


def short_doc(path: Path, title: str, body: str):
    d = Document()
    add_p(d, title, bold=True, size=12, space_after=8)
    add_p(d, body, space_after=6)
    d.save(path)
    return path


def three_place(ms: Path, extras: list[Path]):
    PRODUCT.mkdir(parents=True, exist_ok=True)
    PACK.mkdir(parents=True, exist_ok=True)
    CORR.mkdir(parents=True, exist_ok=True)
    CORR_EL.mkdir(parents=True, exist_ok=True)
    for dest in [PRODUCT, PACK, CORR, CORR_EL]:
        shutil.copy2(ms, dest / ms.name)
        for e in extras:
            shutil.copy2(e, dest / e.name)
        if dest in (PRODUCT, SRC):
            continue


def main():
    figs = make_figs()
    ms, abstract = write_manuscript(figs)
    cover = short_doc(
        SRC / "StratGuard-PG-cover-letter.docx",
        "Cover letter — Petroleum Geoscience",
        (
            f"Dear Editor,\n\nPlease consider the enclosed manuscript by {AUTHOR} ({AFFIL}; {EMAIL}). "
            "An earlier version submitted to Energy Geoscience (ENGEOS-D-26-00436) was declined for insufficient "
            "scientific level and appeal. This rewrite addresses that feedback by (1) framing every result as a "
            "well-decision reliability measurement (casing/perforation/correlation), (2) quantifying the gap between "
            "marginal and worst-well conformal coverage on SEG 2016 and FORCE 2020, (3) reporting the operational "
            "cost of 100-label local recalibration (coverage lift and set-size growth), and (4) stating negative "
            "findings on grammar decode accuracy and SEG referral impracticality. Six figures are drawn from the "
            "same measured runs. We confirm willingness to review for the journal.\n\nSincerely,\n"
            f"{AUTHOR}\n{EMAIL}\n{AFFIL}"
        ),
    )
    abs_doc = short_doc(SRC / "StratGuard-PG-abstract.docx", "Abstract", abstract)
    highlights = short_doc(
        SRC / "StratGuard-PG-highlights.docx",
        "Highlights",
        "• Worst-well conformal coverage far below the 0.90 mean on SEG 2016 and FORCE 2020.\n"
        "• 100 local labels lift worst-well coverage with a measured set-size cost on FORCE.\n"
        "• Grammar decode removes illegal contacts without large accuracy gains.\n"
        "• Referral is operational on FORCE, not on SEG 2016.\n"
        "• Results framed for petroleum well decisions, not classifier novelty alone.",
    )
    decl = short_doc(
        SRC / "StratGuard-PG-declaration.docx",
        "Declaration of competing interests",
        "The author declares no competing financial or non-financial interests.",
    )
    rem = {
        "reject_journal": "Energy Geoscience",
        "reject_id": "ENGEOS-D-26-00436",
        "verbatim_theme": "insufficient scientific level and appeal",
        "host": "Petroleum Geoscience",
        "remediations": [
            "Decision-cost framing (casing/perforation/correlation)",
            "Worst-well vs marginal coverage as central claim",
            "Quantified local-recalibration cost (coverage + set size)",
            "Honest negative results (decode accuracy, SEG referral)",
            "Six publication figures from measured SEG/FORCE numbers",
            "Affiliation fixed to Petro Pala Toos, Tehran, Iran",
        ],
        "figures": [p.name for p in figs],
        "manuscript": ms.name,
    }
    (SRC / "REJECT_REMEDIATION.json").write_text(json.dumps(rem, indent=2), encoding="utf-8")
    meta = {
        "order": 3,
        "id": "stratguard",
        "journal_rejected": "Energy Geoscience",
        "host_journal_plan": "Petroleum Geoscience",
        "status": "remediated_ms_ready",
        "manuscript": ms.name,
        "fully_registered": False,
    }
    (SRC / "META.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    extras = [cover, abs_doc, highlights, decl, SRC / "REJECT_REMEDIATION.json"]
    three_place(ms, extras)
    for e in extras + [ms]:
        shutil.copy2(e, PACK / e.name)
    print(json.dumps({"ms": str(ms), "figs": len(figs), "pack": str(PACK)}, indent=2))


if __name__ == "__main__":
    main()
