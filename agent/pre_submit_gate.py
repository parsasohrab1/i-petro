"""Pre-submit rejection-prevention gate.

A pack is not ready to register until ``check`` writes PASS in both
``PRE-SUBMIT-GATE.json`` and the managed block of ``CHECKLIST.md``.

Rules live in ``docs/articles/pre-submit-gate.json``. The human checklist is
``docs/articles/pre-submit-gate.md``. ``lint`` keeps their ids aligned.
``append`` adds a rule from a decision letter without inventing policy.
"""

from __future__ import annotations

import argparse
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES_PATH = ROOT / "docs" / "articles" / "pre-submit-gate.json"
CHECKLIST_DOC = ROOT / "docs" / "articles" / "pre-submit-gate.md"

GATE_START = "<!-- PRE-SUBMIT-GATE:START -->"
GATE_END = "<!-- PRE-SUBMIT-GATE:END -->"
RULES_END = "<!-- GATE-RULES:END -->"

AUTHOR_EN = "Mohammad Parsa Sohrabi"
AUTHOR_FA = "محمد پارسا سهرابی"
ID_RE = re.compile(r"^PSG-\d{3}$")
HEADING_RE = re.compile(r"^### (PSG-\d{3})\b", re.M)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

SCOPE_HINTS = ("scope", "outside", "rebrand", "not aligned", "does not match")
APC_OK = {"subscription", "no-apc", "waiver"}
EMPTY_AFFILIATION = {"", "tbd", "todo", "unknown", "n/a", "none"}
TEXT_SUFFIXES = {".md", ".txt", ".json"}
DOC_SUFFIXES = TEXT_SUFFIXES | {".docx", ".pdf", ".tex"}
FIG_SUFFIXES = {".png", ".jpg", ".jpeg", ".svg", ".tif", ".tiff"}

UPLOAD_LINES = (
    "Cover letter is not the manuscript: yes",
    "Portal URL matches JOURNAL.md: yes",
    "ORCID: user-only",
    "Affiliation stated: yes",
    "Manuscript numbers match results file: yes",
    "Manuscript format matches journal guide: yes",
    "Figures come from the results file: yes",
)


def forbidden_maturity_tokens() -> tuple[str, ...]:
    """Technology-readiness labels this pipeline does not use."""
    base = "T" + "RL"
    return tuple(piece.casefold() for piece in (base + "4", base + " 4", base + "-4"))


def contains_forbidden_maturity(text: str) -> bool:
    folded = text.casefold()
    return any(token in folded for token in forbidden_maturity_tokens())


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sections(text: str) -> dict[str, str]:
    parts = re.split(r"(?m)^## ", text)
    found = {"_preamble": parts[0]}
    for part in parts[1:]:
        lines = part.splitlines()
        title = lines[0].strip()
        found[title] = "\n".join(lines[1:]).strip()
    return found


def field(text: str, name: str) -> str | None:
    match = re.search(rf"(?m)^{re.escape(name)}:\s*(.*)$", text)
    if not match:
        return None
    return match.group(1).strip()


def norm_journal(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", name.casefold()).strip()


def same_journal(left: str, right: str) -> bool:
    first, second = norm_journal(left), norm_journal(right)
    if not first or not second:
        return False
    if first == second:
        return True
    short, long = (first, second) if len(first) <= len(second) else (second, first)
    return len(short) >= 12 and short in long


def docx_text(path: Path) -> str:
    try:
        with zipfile.ZipFile(path) as archive:
            xml = archive.read("word/document.xml")
    except (OSError, zipfile.BadZipFile, KeyError):
        return ""
    return xml.decode("utf-8", errors="replace")


def file_text(path: Path) -> str:
    if path.suffix.casefold() == ".docx":
        return docx_text(path)
    if path.suffix.casefold() in TEXT_SUFFIXES | {".tex"}:
        return path.read_text(encoding="utf-8", errors="replace")
    return ""


class PackContext:
    def __init__(self, root: Path, rules_doc: dict):
        self.root = root
        self.rules_doc = rules_doc
        self.journal_path = root / "JOURNAL.md"
        self.checklist_path = root / "CHECKLIST.md"
        self.journal_text = (
            self.journal_path.read_text(encoding="utf-8") if self.journal_path.is_file() else ""
        )
        self.checklist_text = (
            self.checklist_path.read_text(encoding="utf-8") if self.checklist_path.is_file() else ""
        )
        self.journal = sections(self.journal_text) if self.journal_text else {"_preamble": ""}
        self.checklist = sections(self.checklist_text) if self.checklist_text else {"_preamble": ""}

    def section(self, title: str, where: str = "journal") -> str | None:
        table = self.journal if where == "journal" else self.checklist
        return table.get(title)

    def corpus(self) -> str:
        if not self.root.is_dir():
            return ""
        chunks: list[str] = []
        for path in self.root.rglob("*"):
            if path.is_file():
                chunks.append(file_text(path))
        return "\n".join(chunks)


def _need(ctx: PackContext, title: str, where: str = "journal") -> tuple[str | None, list[str]]:
    label = "JOURNAL.md" if where == "journal" else "CHECKLIST.md"
    path = ctx.journal_path if where == "journal" else ctx.checklist_path
    if not path.is_file():
        return None, [f"{label} is missing"]
    body = ctx.section(title, where)
    if body is None:
        return None, [f"{label} is missing section '## {title}'"]
    return body, []


def _files_named(root: Path, needle: str, banned: tuple[str, ...] = ()) -> list[Path]:
    if not root.is_dir():
        return []
    hits = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        name = path.name.casefold()
        if needle not in name or any(item in name for item in banned):
            continue
        if path.suffix.casefold() in DOC_SUFFIXES:
            hits.append(path)
    return hits


def _title_pages(root: Path) -> list[Path]:
    hits = []
    if not root.is_dir():
        return hits
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        name = path.name.casefold().replace("_", "-")
        if "title-page" not in name and "titlepage" not in name:
            continue
        if path.suffix.casefold() in DOC_SUFFIXES:
            hits.append(path)
    return hits


def _figures(root: Path) -> list[Path]:
    hits = []
    if not root.is_dir():
        return hits
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        name = path.name.casefold()
        if "manuscript" in name:
            continue
        suffix = path.suffix.casefold()
        if suffix in FIG_SUFFIXES or (suffix == ".pdf" and "fig" in name):
            hits.append(path)
    return hits


def _prior_rows(body: str) -> tuple[list[tuple[str, str, str]], list[str]]:
    rows: list[tuple[str, str, str]] = []
    errors: list[str] = []
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped.startswith("- "):
            continue
        item = stripped[2:].strip()
        if item.casefold() == "none":
            continue
        parts = [piece.strip() for piece in item.split("|")]
        if len(parts) < 3 or not parts[0] or not parts[1]:
            errors.append(
                "prior rejection line must look like `- MS-ID | Journal name | reason`"
            )
            continue
        rows.append((parts[0], parts[1], "|".join(parts[2:])))
    return rows, errors


def _is_scope(reason: str) -> bool:
    folded = reason.casefold()
    return any(hint in folded for hint in SCOPE_HINTS)


def check_aims_and_scope(ctx: PackContext) -> list[str]:
    body, errors = _need(ctx, "Aims and scope")
    if errors:
        return errors
    quote = field(body, "Quote") or ""
    source = field(body, "Source") or ""
    if len(quote) < 20:
        errors.append("Aims and scope needs Quote: with the journal's own aims sentence")
    if not source.startswith("http"):
        errors.append("Aims and scope needs Source: set to the aims page URL")
    return errors


def check_why_this_paper_fits(ctx: PackContext) -> list[str]:
    body, errors = _need(ctx, "Why this paper fits")
    if errors:
        return errors
    if len(body) < 80:
        errors.append("Why this paper fits must explain the fit in at least a short paragraph")
    return errors


def check_scope_journal_not_repeated(ctx: PackContext) -> list[str]:
    body, errors = _need(ctx, "Prior rejections")
    if errors:
        return errors
    target = field(ctx.journal.get("_preamble", ""), "Target journal")
    if not target:
        return ["JOURNAL.md needs `Target journal:` in the preamble"]
    rows, row_errors = _prior_rows(body)
    errors.extend(row_errors)
    for manuscript_id, journal, reason in rows:
        if not (_is_scope(reason) and same_journal(target, journal)):
            continue
        changed = (field(body, "Scope change since rejection") or "").casefold()
        note = field(body, "Scope change note") or ""
        if changed == "yes" and len(note) >= 40:
            continue
        errors.append(
            f"{manuscript_id} was rejected by {journal} for scope; "
            "choose a different journal, or record `Scope change since rejection: yes` "
            "and a `Scope change note:` of what in the paper now matches the aims"
        )
    return errors


def check_not_design_study_only(ctx: PackContext) -> list[str]:
    body, errors = _need(ctx, "Design framing")
    if errors:
        return errors
    framing = (field(body, "Framing") or "").casefold()
    if framing != "empirical":
        errors.append("Design framing must say `Framing: empirical` before registration")
    return errors


def check_maturity_level_5(ctx: PackContext) -> list[str]:
    body, errors = _need(ctx, "Maturity")
    if errors:
        return errors
    if (field(body, "Level") or "").casefold() != "maturity level 5":
        errors.append("Maturity Level: must be `maturity level 5`")
    return errors


def check_public_data(ctx: PackContext) -> list[str]:
    body, errors = _need(ctx, "Maturity")
    if errors:
        return errors
    raw = field(body, "Public data")
    if not raw:
        return ["Maturity needs `Public data: name | https://... | licence | accessed YYYY-MM-DD`"]
    parts = [piece.strip() for piece in raw.split("|")]
    if len(parts) != 4 or any(not piece for piece in parts):
        errors.append("Public data must have four |-separated fields: name, URL, licence, access date")
        return errors
    if not parts[2].startswith("http") and not parts[1].startswith("http"):
        errors.append("Public data URL must start with http")
    url = parts[1] if parts[1].startswith("http") else ""
    if not url:
        errors.append("Public data field 2 must be an http(s) URL")
    if not DATE_RE.match(parts[3].removeprefix("accessed ").strip()):
        errors.append("Public data access date must be YYYY-MM-DD")
    return errors


def check_reproduce_command(ctx: PackContext) -> list[str]:
    body, errors = _need(ctx, "Maturity")
    if errors:
        return errors
    match = re.search(r"`([^`]+)`", body)
    command = (match.group(1).strip() if match else "")
    if not command or command.casefold() in {"todo", "tbd"}:
        errors.append("Maturity needs a reproduce command inside backticks")
    return errors


def check_results_json(ctx: PackContext) -> list[str]:
    body, errors = _need(ctx, "Maturity")
    if errors:
        return errors
    raw = field(body, "Results file")
    if not raw or Path(raw).is_absolute() or raw.startswith("~"):
        return ["Maturity needs a pack-relative `Results file:` path"]
    path = (ctx.root / raw).resolve()
    if not path.is_file():
        return [f"Results file does not exist: {raw}"]
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return [f"Results file is not JSON: {raw}"]
    if not isinstance(payload, (dict, list)) or not payload:
        return ["Results file JSON must be a non-empty object or list"]
    return errors


def check_baselines(ctx: PackContext) -> list[str]:
    body, errors = _need(ctx, "Maturity")
    if errors:
        return errors
    raw = field(body, "Baselines") or ""
    items = [piece.strip() for piece in raw.split(";") if piece.strip()]
    if not items or any(len(piece) < 2 for piece in items):
        errors.append("Maturity needs `Baselines:` with at least one named baseline")
    return errors


def check_statistics(ctx: PackContext) -> list[str]:
    body, errors = _need(ctx, "Maturity")
    if errors:
        return errors
    raw = field(body, "Statistics") or ""
    if raw.casefold().startswith("not applicable"):
        reason = raw.split(":", 1)[1].strip() if ":" in raw else ""
        if len(reason) < 15:
            errors.append("Statistics `not applicable` needs a reason after the colon")
        return errors
    if len(raw) < 3:
        errors.append("Maturity needs `Statistics:` naming the test, or `not applicable: <reason>`")
    return errors


def check_figures(ctx: PackContext) -> list[str]:
    if not ctx.root.is_dir():
        return ["pack directory is missing"]
    if not _figures(ctx.root):
        return ["pack needs at least one figure file (png/jpg/svg/tif, or a pdf whose name contains fig)"]
    return []


def check_novelty_prior(ctx: PackContext) -> list[str]:
    body, errors = _need(ctx, "Novelty versus prior work")
    if errors:
        return errors
    named = field(body, "Named prior work") or ""
    items = [piece.strip() for piece in named.split(";") if piece.strip()]
    if len(items) < 2 or any(len(piece) < 8 for piece in items):
        errors.append("Named prior work needs at least two `;`-separated items naming what those papers already did")
    delta = field(body, "Delta") or ""
    if len(delta) < 40:
        errors.append("Delta: must state what this manuscript adds, in a full sentence")
    return errors


def check_no_forbidden_resubmission(ctx: PackContext) -> list[str]:
    body, errors = _need(ctx, "Prior rejections")
    if errors:
        return errors
    preamble = ctx.journal.get("_preamble", "")
    target = field(preamble, "Target journal")
    revision = field(preamble, "Revision of")
    if not target:
        errors.append("JOURNAL.md needs `Target journal:`")
    if not revision:
        errors.append("JOURNAL.md needs `Revision of:` (`none` or a manuscript id)")
    if errors:
        return errors
    rows, row_errors = _prior_rows(body)
    errors.extend(row_errors)
    banned = ctx.rules_doc.get("no_resubmission") or []
    banned_ids = {str(item["manuscript_id"]).casefold() for item in banned}
    mentioned = {revision.casefold()}
    mentioned.update(manuscript_id.casefold() for manuscript_id, _, _ in rows)
    for item in banned:
        if item["manuscript_id"].casefold() in mentioned and same_journal(target, item["journal"]):
            errors.append(
                f"{item['journal']} will not reconsider {item['manuscript_id']}: {item['quote']}"
            )
    invited = (field(body, "Revision invited") or "").casefold() == "yes"
    for manuscript_id, journal, reason in rows:
        if not same_journal(target, journal):
            continue
        if manuscript_id.casefold() in banned_ids:
            continue
        if invited:
            continue
        if _is_scope(reason):
            changed = (field(body, "Scope change since rejection") or "").casefold() == "yes"
            note = field(body, "Scope change note") or ""
            if changed and len(note) >= 40:
                continue
        errors.append(
            f"{manuscript_id} was already rejected by {journal}; "
            "pick a journal that has not rejected this manuscript, "
            "unless `Revision invited: yes` is recorded for a journal that still accepts revisions"
        )
    return errors


def check_apc_decision(ctx: PackContext) -> list[str]:
    body, errors = _need(ctx, "APC")
    if errors:
        return errors
    decision = (field(body, "APC decision") or "").casefold()
    if decision not in APC_OK:
        errors.append("APC decision must be `subscription`, `no-apc`, or `waiver`")
    if (field(body, "Open Choice") or "").casefold() != "decline":
        errors.append("Open Choice must be `decline`")
    if (field(body, "Payment before acceptance") or "").casefold() != "no":
        errors.append("Payment before acceptance must be `no`")
    if decision == "waiver" and "http" not in body.casefold():
        errors.append("A waiver needs the waiver URL inside the APC section")
    return errors


def check_pack_files(ctx: PackContext) -> list[str]:
    errors = []
    if not ctx.root.is_dir():
        return ["pack directory is missing"]
    if not _files_named(ctx.root, "manuscript", ("cover",)):
        errors.append("pack needs a manuscript file whose name contains 'manuscript' and not 'cover'")
    if not _files_named(ctx.root, "cover", ("manuscript",)):
        errors.append("pack needs a separate cover-letter file")
    if not _files_named(ctx.root, "declaration"):
        errors.append("pack needs a declaration file")
    if not _title_pages(ctx.root):
        errors.append("pack needs a title-page file")
    affiliation = field(ctx.journal.get("_preamble", ""), "Affiliation") or ""
    if affiliation.casefold() in EMPTY_AFFILIATION:
        errors.append("JOURNAL.md needs `Affiliation:` filled from the affiliation already used for this study")
    return errors


def check_author_name(ctx: PackContext) -> list[str]:
    pages = _title_pages(ctx.root)
    if not pages:
        return ["title page is missing, so the author name cannot be checked"]
    text = "\n".join(file_text(path) for path in pages)
    errors = []
    if AUTHOR_EN not in text:
        errors.append(f"title page must include {AUTHOR_EN}")
    if AUTHOR_FA not in text:
        errors.append(f"title page must include {AUTHOR_FA}")
    return errors


def check_upload_identity(ctx: PackContext) -> list[str]:
    body, errors = _need(ctx, "Upload identity", "checklist")
    if errors:
        return errors
    for line in UPLOAD_LINES:
        if line not in body:
            errors.append(f"CHECKLIST.md Upload identity must contain `{line}`")
    return errors


def check_dual_submission(ctx: PackContext) -> list[str]:
    body, errors = _need(ctx, "Dual submission", "checklist")
    if errors:
        return errors
    live = (field(body, "Live manuscripts") or "").casefold()
    twin = (field(body, "Design-study twin") or "").casefold()
    if live != "none" and not live.startswith("different study:"):
        errors.append(
            "Live manuscripts must be `none`, or `different study: <id>` when the other manuscript is not this study"
        )
    allowed_twin = twin == "none" or twin.startswith("not live:") or twin.startswith("different study:")
    if not allowed_twin:
        errors.append(
            "Design-study twin must be `none`, `not live: <id>`, or `different study: <id>`"
        )
    return errors


def check_open_portal_items(ctx: PackContext) -> list[str]:
    body, errors = _need(ctx, "Open portal items", "checklist")
    if errors:
        return errors
    value = (field(body, "Sent back / Incomplete / Waiting Approval") or "").casefold()
    if value != "none":
        errors.append(
            "Sent back / Incomplete / Waiting Approval must be `none` before a new registration; "
            "clearing an open item is user-only"
        )
    return errors


def check_manuscript_not_cover(ctx: PackContext) -> list[str]:
    errors = check_pack_files(ctx)
    body, identity_errors = _need(ctx, "Upload identity", "checklist")
    errors.extend(identity_errors)
    if body is not None and "Cover letter is not the manuscript: yes" not in body:
        errors.append("CHECKLIST must confirm the cover letter is not the manuscript file")
    return errors


def check_limits_and_attribution(ctx: PackContext) -> list[str]:
    maturity, errors = _need(ctx, "Maturity")
    claims, claim_errors = _need(ctx, "Claims")
    errors.extend(claim_errors)
    if maturity is None:
        return errors
    limits = field(maturity, "Limits") or ""
    folded = limits.casefold()
    if len(limits) < 40 or ("not" not in folded and "no " not in folded):
        errors.append("Maturity Limits: must state what the study does not show")
    if claims is None:
        return errors
    attributions = field(claims, "Attributions") or ""
    if len(attributions) < 10:
        errors.append("Claims needs `Attributions:` naming reused methods and datasets")
    labelled = (field(claims, "Simulation or synthetic labelled") or "").casefold()
    if labelled not in {"yes", "not applicable"}:
        errors.append("Claims needs `Simulation or synthetic labelled: yes` or `not applicable`")
    return errors


def check_significance(ctx: PackContext) -> list[str]:
    body, errors = _need(ctx, "Significance")
    if errors:
        return errors
    who = field(body, "Who acts") or ""
    comparison = field(body, "Measured comparison") or ""
    if len(who) < 20:
        errors.append("Significance needs `Who acts:` naming who would decide differently")
    if len(comparison) < 20:
        errors.append("Significance needs `Measured comparison:` naming the measured difference")
    return errors


def check_no_forbidden_maturity_token(ctx: PackContext) -> list[str]:
    if contains_forbidden_maturity(ctx.corpus()):
        return ["pack text uses a forbidden maturity label; say maturity level N"]
    return []


_DELAY_OPS = (
    "flight delay",
    "flight-delay",
    "on-time performance",
    "carrier-held-out",
    "carrier held-out",
    "carrier held out",
)
_DELAY_COVER = (
    "flight delay",
    "flight-delay",
    "airline delay",
    "aviation delay",
    "on-time performance",
    "airline operations",
    "aviation operations",
    "air transport operations",
)
_NTSB_RECORD = ("ntsb", "national transportation safety board")
_NTSB_COVER = ("ntsb", "national transportation safety board", "occurrence narrative")
_LLM_COVER = ("language model", "language-model", "large language", "claim match", "stated field")
_LLM_WORD = re.compile(r"\bllm\b", re.I)
_NON_IM = (
    "pharmacogenom",
    "pharmacogenetic",
    "imagingqc",
    "imaging quality",
    "media-imaging",
    "media imaging",
    "pgx-jimh",
)
_PGX_WORD = re.compile(r"\bpgx\b", re.I)
_IM_PRACTICE = (
    "acupuncture",
    "herbal medicine",
    "herbal formula",
    "traditional chinese medicine",
    "complementary medicine",
    "moxibustion",
    "ayurveda",
    "tai chi",
    "qigong",
    "integrative therapy",
    "integrative treatment",
    "integrative medical",
)
SAFETY_SCOPE_QUOTE = (
    "your manuscript does not fit within the scope of the journal, and I must therefore reject it"
)
JOIM_APPROPRIATENESS = (
    "In light of the appropriateness of your manuscript for our journal, "
    "your manuscript has been denied publication in the Journal of Integrative Medicine."
)
JOIM_SUITABLE = (
    "On this occasion Journal of Integrative Medicine is not the most suitable outlet for your manuscript."
)


def _topic_blob(ctx: PackContext) -> str:
    parts = [ctx.journal.get("_preamble", "")]
    for path in _files_named(ctx.root, "manuscript", ("cover",)):
        parts.append(file_text(path))
    for path in _title_pages(ctx.root):
        parts.append(file_text(path))
    return "\n".join(parts).casefold()


def _aims_quote(ctx: PackContext) -> str:
    body = ctx.section("Aims and scope") or ""
    return field(body, "Quote") or ""


def _is_delay_ops(blob: str) -> bool:
    return any(term in blob for term in _DELAY_OPS)


def _is_ntsb_llm(blob: str) -> bool:
    has_record = any(term in blob for term in _NTSB_RECORD)
    has_claim = (
        "language model" in blob
        or "language-model" in blob
        or "field values" in blob
        or bool(_LLM_WORD.search(blob))
    )
    return has_record and has_claim


def _quote_covers_delay(quote: str) -> bool:
    folded = quote.casefold()
    return any(term in folded for term in _DELAY_COVER)


def _quote_covers_ntsb_llm(quote: str) -> bool:
    folded = quote.casefold()
    record = any(term in folded for term in _NTSB_COVER)
    claim = any(term in folded for term in _LLM_COVER) or bool(_LLM_WORD.search(folded))
    return record and claim


def _study_text(ctx: PackContext) -> str:
    parts = []
    for path in _files_named(ctx.root, "manuscript", ("cover",)):
        parts.append(file_text(path))
    for path in _title_pages(ctx.root):
        parts.append(file_text(path))
    return "\n".join(parts)


def _has_non_im(text: str) -> bool:
    folded = text.casefold()
    return any(term in folded for term in _NON_IM) or bool(_PGX_WORD.search(text))


def _has_im_practice(text: str) -> bool:
    folded = re.sub(r"journal of integrative medicine", " ", text.casefold())
    if any(term in folded for term in _IM_PRACTICE):
        return True
    return "integrative medicine" in folded


def check_safety_science_topic_class(ctx: PackContext) -> list[str]:
    target = field(ctx.journal.get("_preamble", ""), "Target journal") or ""
    if not same_journal(target, "Safety Science"):
        return []
    blob = _topic_blob(ctx)
    quote = _aims_quote(ctx)
    errors = []
    if _is_delay_ops(blob) and not _quote_covers_delay(quote):
        errors.append(
            "Safety Science rejected an aviation delay-operations paper (SAFETY-D-26-05473): "
            f"\"{SAFETY_SCOPE_QUOTE}\". "
            "Do not target Safety Science unless Quote: covers flight-delay or airline operations."
        )
    if _is_ntsb_llm(blob) and not _quote_covers_ntsb_llm(quote):
        errors.append(
            "Safety Science rejected an NTSB language-model claim paper (SAFETY-D-26-05467): "
            f"\"{SAFETY_SCOPE_QUOTE}\". "
            "Do not target Safety Science unless Quote: names both the NTSB record and language-model claim matching."
        )
    return errors


def check_joim_integrative_medicine(ctx: PackContext) -> list[str]:
    target = field(ctx.journal.get("_preamble", ""), "Target journal") or ""
    if not same_journal(target, "Journal of Integrative Medicine"):
        return []
    errors = []
    if "integrative medicine" not in _aims_quote(ctx).casefold():
        errors.append(
            "Journal of Integrative Medicine aims Quote must contain \"integrative medicine\". "
            f"JOIM-D-26-01530 and JOIM-D-26-01531: \"{JOIM_SUITABLE}\""
        )
    study = _study_text(ctx)
    if _has_non_im(study):
        errors.append(
            "Journal of Integrative Medicine rejected non-integrative-medicine manuscripts "
            "(JOIM-D-26-01530 pgx-jimh; JOIM-D-26-01531 media-imagingqc): "
            f"\"{JOIM_APPROPRIATENESS}\" \"{JOIM_SUITABLE}\""
        )
    elif not _has_im_practice(study):
        errors.append(
            "Journal of Integrative Medicine is not a suitable outlet unless the manuscript describes "
            "an integrative, traditional, complementary, herbal, or acupuncture study. "
            f"\"{JOIM_SUITABLE}\""
        )
    return errors


CEJ_PRIORITY_QUOTE = (
    "your submission has not reached the required standards and sufficient priority for publication "
    "in Chemical Engineering Journal"
)
CEJ_NOVELTY_QUOTE = (
    "it is being declined due to lack of sufficient novelty"
)
JCLEPRO_DUPLICATE_QUOTE = "The duplicate submission (JCLEPRO-D-26-42794) is not allowed."
IJMEDI_IMAGE_SCOPE_QUOTE = "Note that Image is out of scope."
IJMEDI_SIMILARITY_QUOTE = "The article has over 50% of similarity with article #7809"
IJMEDI_SIBLING_SIMILARITY_QUOTE = (
    "the article has over 50% of similarity with 2 articles submitted by the same author"
)
IJMEDI_GUIDELINES_QUOTE = (
    "IJMEDI does not accept articles that are not in accordance with the submission guidelines"
)
POTE_NOT_FIT_QUOTE = "it is not the right fit for our journal"
ECN_SCOPE_QUOTE = (
    "the manuscripts do not appear to align sufficiently with the journal's scope and "
    "current editorial priorities"
)
ECN_ENCOURAGE_QUOTE = "we are unable to encourage their submission to ECN at this time"

_MS_ID_RE = re.compile(r"[A-Z]{2,8}-D-\d{2}-\d{5}|\bIJMEDI-D-\d{2}-\d{5}\b", re.I)
_DESIGN_ONLY_MARKERS = (
    "design study",
    "generic methods",
    "digital twin system",
    "maturity level 3",
    "maturity level 4",
    "technology readiness",
)
_IMAGING_TOPIC = (
    "mri-derived",
    "brain volumetric",
    "volumetrics",
    "radiology image",
    "medical image",
    "neuroimaging",
    "dementia screening",
)
_IJMEDI_IMAGING_OUT_OF_SCOPE = (
    "image is out of scope",
    "image out of scope",
    "images are out of scope",
    "note that image",
)
_IJMEDI_IMAGING_POSITIVE = (
    "medical imaging",
    "imaging informatics",
    "radiology informatics",
    "image processing",
    "neuroimaging",
)
_ECN_PROTOCOL_MARKERS = (
    "pre-registering",
    "pre-registration",
    "prospective locking",
    "computational framework",
    "protocol for pre-registration",
    "before single-cell measurement",
    "before measurement",
    "locking of pharmacological",
)
_ECN_EXPERIMENTAL_COVER = ("experimental", "assay", "trial", "measurement")


def _quote_covers_ijmedi_imaging(quote: str) -> bool:
    folded = quote.casefold()
    if any(term in folded for term in _IJMEDI_IMAGING_OUT_OF_SCOPE):
        return False
    return any(term in folded for term in _IJMEDI_IMAGING_POSITIVE)


def _quote_covers_ecn_protocol_work(quote: str) -> bool:
    folded = quote.casefold()
    return (
        "cytokine" in folded
        and "network" in folded
        and any(term in folded for term in _ECN_EXPERIMENTAL_COVER)
    )


def _has_design_only_markers(blob: str) -> bool:
    stripped = re.sub(r"\bnot a design study\b", " ", blob.casefold())
    stripped = re.sub(r"\bnot design study\b", " ", stripped)
    return any(marker in stripped for marker in _DESIGN_ONLY_MARKERS)


def check_cej_novelty_priority_class(ctx: PackContext) -> list[str]:
    target = field(ctx.journal.get("_preamble", ""), "Target journal") or ""
    if not same_journal(target, "Chemical Engineering Journal"):
        return []
    errors: list[str] = []
    maturity, maturity_errors = _need(ctx, "Maturity")
    design, design_errors = _need(ctx, "Design framing")
    errors.extend(maturity_errors)
    errors.extend(design_errors)
    level = (field(maturity or "", "Level") or "").casefold() if maturity is not None else ""
    framing = (field(design or "", "Framing") or "").casefold() if design is not None else ""
    if level != "maturity level 5" or framing != "empirical":
        errors.append(
            "CEJ-D-26-67548, eign-methanol desk-reject: "
            f"\"{CEJ_PRIORITY_QUOTE}\". "
            f"Editor comment: \"{CEJ_NOVELTY_QUOTE}\". "
            "Do not target Chemical Engineering Journal until the pack is empirical at maturity level 5."
        )
    if level == "maturity level 5" and framing == "empirical":
        return errors
    if _has_design_only_markers(_study_text(ctx)):
        errors.append(
            "CEJ-D-26-67548 rejected a design-only / low-maturity methanol digital-twin manuscript: "
            f"\"{CEJ_NOVELTY_QUOTE}\". "
            "Rebuild on real public measured data before Chemical Engineering Journal."
        )
    return errors


def check_same_journal_duplicate_submission(ctx: PackContext) -> list[str]:
    checklist_body, errors = _need(ctx, "Same-journal siblings", "checklist")
    dual_body, dual_errors = _need(ctx, "Dual submission", "checklist")
    errors.extend(dual_errors)
    if checklist_body is None or dual_body is None:
        return errors
    siblings = (field(checklist_body, "Other live manuscripts at this journal for this study") or "").casefold()
    live = (field(dual_body, "Live manuscripts") or "").casefold()
    if siblings != "none":
        errors.append(
            "JCLEPRO-D-26-42982 duplicate of JCLEPRO-D-26-42794: "
            f"\"{JCLEPRO_DUPLICATE_QUOTE}\". "
            "Withdraw or record `different study:` only when the other manuscript is not this study. "
            "Set `Other live manuscripts at this journal for this study: none` only when true."
        )
    if live != "none" and not live.startswith("different study:"):
        if _MS_ID_RE.search(live):
            errors.append(
                "JCLEPRO-D-26-42982 duplicate submission: "
                f"\"{JCLEPRO_DUPLICATE_QUOTE}\". "
                "Live manuscripts must be `none` before a second registration at the same journal."
            )
    return errors


def check_ijmedi_sibling_similarity(ctx: PackContext) -> list[str]:
    target = field(ctx.journal.get("_preamble", ""), "Target journal") or ""
    if not same_journal(target, "International Journal of Medical Informatics"):
        return []
    body, errors = _need(ctx, "Sibling manuscripts", "checklist")
    if errors:
        return errors
    attestation = (field(body, "Textual overlap attestation") or "").casefold()
    sibling_ids = field(body, "Same-journal sibling manuscript ids") or field(body, "Sibling manuscript ids reviewed") or ""
    sibling_folded = sibling_ids.casefold().strip()
    if sibling_folded in {"", "n/a", "none", "no siblings"}:
        return errors
    reviewed = field(body, "Sibling manuscript ids reviewed") or sibling_ids
    note = field(body, "Sibling distinctness note") or ""
    if attestation != "under 50%":
        errors.append(
            "IJMEDI-D-26-07827 and IJMEDI-D-26-07809: "
            f"\"{IJMEDI_SIMILARITY_QUOTE}\" and "
            f"\"{IJMEDI_SIBLING_SIMILARITY_QUOTE}\". "
            "Set `Textual overlap attestation: under 50%` only after rewriting away from sibling manuscripts."
        )
    if len(reviewed) < 8:
        errors.append(
            "List every sibling id reviewed in `Sibling manuscript ids reviewed:` "
            "(for example IJMEDI-D-26-07809; IJMEDI-D-26-07827)."
        )
    if len(note) < 40:
        errors.append(
            "Sibling distinctness note: must name what text was rewritten so overlap stays under 50%."
        )
    return errors


def check_ijmedi_imaging_and_guidelines(ctx: PackContext) -> list[str]:
    target = field(ctx.journal.get("_preamble", ""), "Target journal") or ""
    if not same_journal(target, "International Journal of Medical Informatics"):
        return []
    errors: list[str] = []
    study = _study_text(ctx).casefold()
    quote = _aims_quote(ctx).casefold()
    if any(term in study for term in _IMAGING_TOPIC):
        if not _quote_covers_ijmedi_imaging(_aims_quote(ctx)):
            errors.append(
                "IJMEDI-D-26-07827 MRI volumetrics rejection: "
                f"\"{IJMEDI_IMAGE_SCOPE_QUOTE}\". "
                "Do not send image/volumetrics work to IJMEDI unless the aims Quote positively covers "
                "medical imaging (not clinical informatics alone, and not a quote that says Image is out of scope)."
            )
    checklist_body, checklist_errors = _need(ctx, "IJMEDI author guide", "checklist")
    errors.extend(checklist_errors)
    if checklist_body is None:
        return errors
    for line in (
        "IJMEDI abstract within word limit: yes",
        "IJMEDI summary table per guide: yes",
        "IJMEDI one-column manuscript: yes",
    ):
        if line not in checklist_body:
            errors.append(
                f"IJMEDI-D-26-07809 author-guide rejection: \"{IJMEDI_GUIDELINES_QUOTE}\". "
                f"CHECKLIST.md IJMEDI author guide must contain `{line}`."
            )
    return errors


def check_elsevier_transfer_scope_fit(ctx: PackContext) -> list[str]:
    body, errors = _need(ctx, "Elsevier transfer", "checklist")
    if errors:
        return errors
    offer = (field(body, "Elsevier transfer offer") or "").casefold()
    if offer in {"none", "declined", "not applicable"}:
        return []
    if offer in {"accepted", "agreed", "agree to transfer"}:
        journal_blob = ctx.journal_text
        transfer_target = (
            field(journal_blob, "Transfer target journal")
            or field(body, "Transfer target journal")
            or ""
        )
        transfer_quote = (
            field(journal_blob, "Transfer target aims quote")
            or field(body, "Transfer target aims quote")
            or ""
        )
        transfer_fit = field(journal_blob, "Transfer target fit") or ""
        transfer_section = ctx.section("Why this transfer target fits") or ""
        if not transfer_fit and transfer_section:
            transfer_fit = transfer_section.strip()
        if not transfer_target or len(transfer_quote) < 20:
            errors.append(
                "POTE-D-26-01482 transfer offer: "
                f"\"{POTE_NOT_FIT_QUOTE}\". "
                "Do not click Agree to Transfer until JOURNAL.md names the transfer target and pastes "
                "`Transfer target aims quote:` for that journal."
            )
        if len(transfer_fit) < 40:
            errors.append(
                "A transfer acceptance needs `Transfer target fit:` or `## Why this transfer target fits` "
                "describing scope fit at the destination journal, not only the source journal aims."
            )
        return errors
    errors.append(
        "Elsevier transfer offer must be `none`, `declined`, or `not applicable` unless scope fit is documented "
        f"(POTE-D-26-01482: \"{POTE_NOT_FIT_QUOTE}\")."
    )
    return errors


def check_ecn_computational_protocol_class(ctx: PackContext) -> list[str]:
    target = field(ctx.journal.get("_preamble", ""), "Target journal") or ""
    if not same_journal(target, "European Cytokine Network"):
        return []
    blob = _study_text(ctx).casefold()
    if not any(marker in blob for marker in _ECN_PROTOCOL_MARKERS):
        return []
    if _quote_covers_ecn_protocol_work(_aims_quote(ctx)):
        return []
    return [
        "ECN editorial office, Linda Qu, 2026-12-17, six planned computational protocol manuscripts: "
        f"\"{ECN_SCOPE_QUOTE}. {ECN_ENCOURAGE_QUOTE}.\" "
        "Do not target European Cytokine Network with a computational pre-registration / protocol pack unless "
        "the aims Quote names cytokine-network experimental work the journal would publish."
    ]


CHECK_FNS = {
    "aims_and_scope": check_aims_and_scope,
    "why_this_paper_fits": check_why_this_paper_fits,
    "scope_journal_not_repeated": check_scope_journal_not_repeated,
    "not_design_study_only": check_not_design_study_only,
    "maturity_level_5": check_maturity_level_5,
    "public_data": check_public_data,
    "reproduce_command": check_reproduce_command,
    "results_json": check_results_json,
    "baselines": check_baselines,
    "statistics": check_statistics,
    "figures": check_figures,
    "novelty_prior": check_novelty_prior,
    "no_forbidden_resubmission": check_no_forbidden_resubmission,
    "apc_decision": check_apc_decision,
    "pack_files": check_pack_files,
    "author_name": check_author_name,
    "upload_identity": check_upload_identity,
    "dual_submission": check_dual_submission,
    "open_portal_items": check_open_portal_items,
    "manuscript_not_cover": check_manuscript_not_cover,
    "limits_and_attribution": check_limits_and_attribution,
    "significance": check_significance,
    "no_forbidden_maturity_token": check_no_forbidden_maturity_token,
    "safety_science_topic_class": check_safety_science_topic_class,
    "joim_integrative_medicine": check_joim_integrative_medicine,
    "cej_novelty_priority_class": check_cej_novelty_priority_class,
    "same_journal_duplicate_submission": check_same_journal_duplicate_submission,
    "ijmedi_sibling_similarity": check_ijmedi_sibling_similarity,
    "ijmedi_imaging_and_guidelines": check_ijmedi_imaging_and_guidelines,
    "elsevier_transfer_scope_fit": check_elsevier_transfer_scope_fit,
    "ecn_computational_protocol_class": check_ecn_computational_protocol_class,
}


def _dedupe(items: list[str]) -> list[str]:
    seen: list[str] = []
    for item in items:
        if item not in seen:
            seen.append(item)
    return seen


def check_pack(pack: Path, rules_path: Path = RULES_PATH) -> dict:
    rules_doc = load_json(rules_path)
    ctx = PackContext(pack, rules_doc)
    results = []
    for rule in rules_doc["rules"]:
        failures: list[str] = []
        for name in rule["checks"]:
            failures.extend(CHECK_FNS[name](ctx))
        failures = _dedupe(failures)
        results.append(
            {
                "id": rule["id"],
                "severity": rule["severity"],
                "status": "PASS" if not failures else "FAIL",
                "failures": failures,
            }
        )
    blocked = any(row["status"] == "FAIL" and row["severity"] == "block" for row in results)
    return {
        "status": "FAIL" if blocked else "PASS",
        "checked_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "rules_version": rules_doc["version"],
        "pack": pack.name,
        "results": results,
    }


def record_result(pack: Path, result: dict) -> None:
    (pack / "PRE-SUBMIT-GATE.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    checklist = pack / "CHECKLIST.md"
    if not checklist.is_file():
        return
    failed = [row["id"] for row in result["results"] if row["status"] == "FAIL"]
    block = (
        f"{GATE_START}\n"
        f"Pre-submit gate: {result['status']}\n"
        f"Checked: {result['checked_at']}\n"
        f"Rules: {', '.join(row['id'] for row in result['results'])}\n"
        f"Failed: {', '.join(failed) if failed else 'none'}\n"
        f"{GATE_END}\n"
    )
    text = checklist.read_text(encoding="utf-8")
    if GATE_START in text and GATE_END in text:
        pattern = re.compile(re.escape(GATE_START) + r".*?" + re.escape(GATE_END) + r"\n?", re.S)
        text = pattern.sub(block, text)
    else:
        if not text.endswith("\n"):
            text += "\n"
        text += "\n" + block
    checklist.write_text(text, encoding="utf-8")


def _source_errors(source: dict, where: str) -> list[str]:
    errors = []
    if not source.get("manuscript_id"):
        errors.append(f"{where} source needs manuscript_id")
    if not (source.get("quote") or source.get("recorded_reason")):
        errors.append(f"{where} source needs quote or recorded_reason")
    return errors


def _rule_errors(rule: dict, known: set[str] | None = None) -> list[str]:
    errors = []
    rule_id = str(rule.get("id") or "")
    if not ID_RE.match(rule_id):
        errors.append(f"bad rule id: {rule_id or '(missing)'}")
    if rule.get("severity") not in {"block", "warn"}:
        errors.append(f"{rule_id} severity must be block or warn")
    for key in ("title", "title_fa", "fail_mode", "how_to_fix"):
        if not str(rule.get(key) or "").strip():
            errors.append(f"{rule_id} needs {key}")
    evidence = rule.get("required_evidence")
    if not isinstance(evidence, list) or not evidence:
        errors.append(f"{rule_id} needs required_evidence")
    checks = rule.get("checks")
    if not isinstance(checks, list) or not checks:
        errors.append(f"{rule_id} needs checks")
    else:
        unknown = [name for name in checks if name not in CHECK_FNS]
        if unknown:
            errors.append(f"{rule_id} unknown checks: {', '.join(unknown)}")
    sources = rule.get("sources")
    if not isinstance(sources, list) or not sources:
        errors.append(f"{rule_id} needs sources")
    else:
        for source in sources:
            errors.extend(_source_errors(source, rule_id))
    if known is not None and rule_id in known:
        errors.append(f"{rule_id} already exists")
    return errors


def lint(rules_path: Path = RULES_PATH, checklist_path: Path = CHECKLIST_DOC) -> list[str]:
    errors: list[str] = []
    try:
        rules_doc = load_json(rules_path)
    except (OSError, json.JSONDecodeError) as exc:
        return [f"rules file: {exc}"]
    if not isinstance(rules_doc.get("version"), int):
        errors.append("version must be an integer")
    rules = rules_doc.get("rules")
    if not isinstance(rules, list) or not rules:
        return errors + ["rules must be a non-empty list"]
    ids = []
    for rule in rules:
        errors.extend(_rule_errors(rule))
        ids.append(rule.get("id"))
    if len(ids) != len(set(ids)):
        errors.append("rule ids must be unique")
    for item in rules_doc.get("no_resubmission") or []:
        for key in ("manuscript_id", "journal", "quote"):
            if not str(item.get(key) or "").strip():
                errors.append(f"no_resubmission entry needs {key}")
    try:
        text = checklist_path.read_text(encoding="utf-8")
    except OSError as exc:
        return errors + [f"checklist doc: {exc}"]
    if RULES_END not in text:
        errors.append("checklist doc needs <!-- GATE-RULES:END -->")
    headings = HEADING_RE.findall(text)
    json_ids = [rule_id for rule_id in ids if isinstance(rule_id, str)]
    missing = [rule_id for rule_id in json_ids if rule_id not in headings]
    extra = [rule_id for rule_id in headings if rule_id not in json_ids]
    if missing:
        errors.append("checklist doc missing headings: " + ", ".join(missing))
    if extra:
        errors.append("checklist doc has unknown headings: " + ", ".join(extra))
    blob = text + "\n" + json.dumps(rules_doc)
    if contains_forbidden_maturity(blob):
        errors.append("gate docs use a forbidden maturity label; say maturity level N")
    return errors


def render_rule(rule: dict) -> str:
    sources = []
    for source in rule["sources"]:
        detail = source.get("quote") or source.get("recorded_reason")
        journal = source.get("journal") or ""
        kind = source.get("kind") or ""
        suffix = f" [{kind}]" if kind else ""
        sources.append(f"- {source['manuscript_id']} ({journal}): {detail}{suffix}")
    evidence = "\n".join(f"- {item}" for item in rule["required_evidence"])
    source_block = "\n".join(sources)
    checks = ", ".join(rule["checks"])
    return (
        f"### {rule['id']} — {rule['title']}\n\n"
        f"**عنوان:** {rule['title_fa']}\n\n"
        f"**شدت / severity:** {rule['severity']}\n\n"
        f"**حالت شکست / fail mode:** {rule['fail_mode']}\n\n"
        f"**شاهد لازم / required evidence:**\n\n{evidence}\n\n"
        f"**منبع / sources:**\n\n{source_block}\n\n"
        f"**چگونه اصلاح شود / how to fix:** {rule['how_to_fix']}\n\n"
        f"**بررسی ماشینی / checks:** {checks}\n"
    )


def append_rule(payload_path: Path, rules_path: Path = RULES_PATH, checklist_path: Path = CHECKLIST_DOC) -> list[str]:
    payload = load_json(payload_path)
    extra_ban = None
    if "rule" in payload:
        rule = payload["rule"]
        extra_ban = payload.get("no_resubmission")
    else:
        rule = payload
    rules_doc = load_json(rules_path)
    known = {item["id"] for item in rules_doc["rules"]}
    errors = _rule_errors(rule, known)
    if extra_ban is not None:
        for key in ("manuscript_id", "journal", "quote"):
            if not str(extra_ban.get(key) or "").strip():
                errors.append(f"no_resubmission needs {key}")
    if errors:
        return errors
    checklist_text = checklist_path.read_text(encoding="utf-8")
    if RULES_END not in checklist_text:
        return ["checklist doc needs <!-- GATE-RULES:END -->"]
    rules_doc["rules"].append(rule)
    rules_doc["updated"] = datetime.now(timezone.utc).date().isoformat()
    if extra_ban is not None:
        bans = rules_doc.setdefault("no_resubmission", [])
        if not any(item["manuscript_id"].casefold() == extra_ban["manuscript_id"].casefold() for item in bans):
            bans.append(extra_ban)
    rules_path.write_text(json.dumps(rules_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    insertion = render_rule(rule) + "\n"
    checklist_path.write_text(
        checklist_text.replace(RULES_END, insertion + RULES_END, 1),
        encoding="utf-8",
    )
    return []


def main_cmd(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pre-submit-gate")
    sub = parser.add_subparsers(dest="gate_cmd", required=True)
    sub.add_parser("lint", help="check that the gate markdown and JSON still match")
    check = sub.add_parser("check", help="check one pack and write PRE-SUBMIT-GATE.json")
    check.add_argument("--pack", type=Path, required=True)
    check.add_argument("--rules", type=Path, default=RULES_PATH)
    append = sub.add_parser("append", help="append one rule taken from a decision letter")
    append.add_argument("--rule", type=Path, required=True)
    append.add_argument("--rules", type=Path, default=RULES_PATH)
    append.add_argument("--checklist", type=Path, default=CHECKLIST_DOC)
    args = parser.parse_args(argv)
    if args.gate_cmd == "lint":
        errors = lint()
        if errors:
            print("\n".join(errors))
            return 1
        print("pre-submit gate lint: ok")
        return 0
    if args.gate_cmd == "check":
        if not args.pack.is_dir():
            print(f"pack directory not found: {args.pack}")
            return 2
        result = check_pack(args.pack, args.rules)
        record_result(args.pack, result)
        print(f"pre-submit gate: {result['status']}")
        for row in result["results"]:
            if row["status"] == "FAIL":
                print(f"{row['id']}: " + "; ".join(row["failures"]))
        return 0 if result["status"] == "PASS" else 1
    errors = append_rule(args.rule, args.rules, args.checklist)
    if errors:
        print("\n".join(errors))
        return 1
    print("pre-submit gate: rule appended")
    return 0


if __name__ == "__main__":
    raise SystemExit(main_cmd())
