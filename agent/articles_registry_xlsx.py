"""Build the Persian articles registry Excel (.xlsx) for iPetro.

One row per tracked article. Sources (read-only; never writes audit-owned status files):
  data/articles_worklist.json
  data/articles_email_status.json
  data/articles_registration_status.json
  data/articles_revive_queue.json
  data/articles_repo.json
  data/articles_product_repo_map.json
  data/articles_reject_audit.json
  data/articles_export/article_registry.json
  data/articles_portal_snapshot.json (when present — audit portal pass)
  ARTICLES.md
  articles/ (articles-manuscripts submodule)
  optional portal overlay JSON (EM read-only pass)

Output (overwrite in place — never create dated/versioned copies):
  exports/articles/latest.xlsx
  data/articles_registry_rows.json  (machine-readable mirror of Excel rows)
"""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from .config import DATA_DIR, ROOT

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "openpyxl is required for the articles registry Excel. "
        "Install with: pip install openpyxl"
    ) from exc

EXPORT_DIR = ROOT / "exports" / "articles"
ROWS_JSON = DATA_DIR / "articles_registry_rows.json"
PORTAL_SNAPSHOT = DATA_DIR / "articles_portal_snapshot.json"
PRODUCT_MAP = DATA_DIR / "articles_product_repo_map.json"
WORKLIST = DATA_DIR / "articles_worklist.json"
EMAIL_STATUS = DATA_DIR / "articles_email_status.json"
REG_STATUS = DATA_DIR / "articles_registration_status.json"
REVIVE_QUEUE = DATA_DIR / "articles_revive_queue.json"
REJECT_AUDIT = DATA_DIR / "articles_reject_audit.json"
ARTICLE_REGISTRY = DATA_DIR / "articles_export" / "article_registry.json"
ARTICLES_MD = ROOT / "ARTICLES.md"
MANUSCRIPTS = ROOT / "articles"

STATUS_REGISTERED_REVIEW = "ثبت شده و در انتظار داوری"
STATUS_AWAITING_REG = "در انتظار ثبت"
STATUS_CHANGE_JOURNAL = "ثبت شده و باید ژورنال میزبان عوض شود"
STATUS_TECH_REJECT = "رد فنی / نوآوری / اعتبارسنجی ناکافی"
STATUS_RETURNED_AUTHOR = "بازگشت برای اصلاحات نویسنده (نه رد علمی)"
STATUS_DESK_REJECTED = "رد اداری؛ امکان ارسال پس از رفع الزامات"
STATUS_EDITORIAL_REJECT = "رد سردبیری / عدم تناسب یا اولویت ژورنال"
STATUS_REJECTED_UNSPECIFIED = "رد شده؛ علت اختصاصی نیازمند بررسی"
STATUS_TRANSFER_PENDING = "پیشنهاد انتقال؛ تصمیم نویسنده لازم است"
STATUS_TRANSFERRED = "انتقال انجام شد؛ ارسال جدید در ژورنال مقصد"
STATUS_POSTER = "چکیده پذیرفته‌شده برای ارائه پوستر"
STATUS_VALUES = (
    STATUS_POSTER,
    STATUS_REGISTERED_REVIEW,
    STATUS_AWAITING_REG,
    STATUS_CHANGE_JOURNAL,
    STATUS_TECH_REJECT,
    STATUS_RETURNED_AUTHOR,
    STATUS_DESK_REJECTED,
    STATUS_EDITORIAL_REJECT,
    STATUS_REJECTED_UNSPECIFIED,
    STATUS_TRANSFER_PENDING,
    STATUS_TRANSFERRED,
)

HEADERS = [
    "نام مقاله",
    "نام ژورنال",
    "ریپوی محصول مقاله (GitHub URL)",
    "بلوغ فناوری (TRL)",
    "وضعیت داده",
    "وضعیت مقاله",
    "لینک ژورنال",
    "نام انجام‌دهنده مقاله",
    "نتیجه اصلاح",
    "اقدام لازم",
    "مسئول / مرحله اقدام",
    "تاریخ آخرین تغییر وضعیت",
    "آخرین شواهد پورتال/ایمیل (شناسه)",
    "وضعیت رسیدگی",
    "مسئول اصلاح",
    "شناسه تسک",
    "وضعیت تسک",
    "مهلت اقدام",
]

CORRECTION_EXECUTOR = "AI agent (Cursor)"

HANDLED_YES = "انجام‌شده"
HANDLED_NO = "انجام‌نشده"

STATUS_FILLS = {
    STATUS_POSTER: PatternFill("solid", fgColor="D9EAD3"),
    STATUS_REGISTERED_REVIEW: PatternFill("solid", fgColor="C6EFCE"),
    STATUS_AWAITING_REG: PatternFill("solid", fgColor="FFF2CC"),
    STATUS_CHANGE_JOURNAL: PatternFill("solid", fgColor="FCE4D6"),
    STATUS_TECH_REJECT: PatternFill("solid", fgColor="F8CBAD"),
    STATUS_RETURNED_AUTHOR: PatternFill("solid", fgColor="FFF2CC"),
    STATUS_DESK_REJECTED: PatternFill("solid", fgColor="FCE4D6"),
    STATUS_EDITORIAL_REJECT: PatternFill("solid", fgColor="F8CBAD"),
    STATUS_REJECTED_UNSPECIFIED: PatternFill("solid", fgColor="E4DFEC"),
    STATUS_TRANSFER_PENDING: PatternFill("solid", fgColor="DDEBF7"),
    STATUS_TRANSFERRED: PatternFill("solid", fgColor="D9EAD3"),
}

DATA_SYNTHETIC = "سنتتیک"
DATA_REAL = "واقعی"
DATA_BOTH = "هر دو"

DEFAULT_AUTHOR = "Mohammad Parsa Sohrabi"

# Journal home / submission portal URLs (verified public EM/ScholarOne/MDPI pages).
JOURNAL_PORTALS: dict[str, str] = {
    "international journal of greenhouse gas control": "https://www.editorialmanager.com/jggc/",
    "gas science and engineering": "https://www.editorialmanager.com/jgse/",
    "measurement": "https://www.editorialmanager.com/meas/",
    "energy & buildings": "https://www.editorialmanager.com/enb/",
    "energy and buildings": "https://www.editorialmanager.com/enb/",
    "fuel": "https://www.editorialmanager.com/jfue/",
    "engineering applications of artificial intelligence": "https://www.editorialmanager.com/eaai/",
    "energy reports": "https://www.editorialmanager.com/egyr/",
    "computers and geosciences": "https://www.editorialmanager.com/cageo/",
    "applied soft computing": "https://www.editorialmanager.com/asoc/",
    "journal of hydrology": "https://www.editorialmanager.com/hydrol/",
    "materials & design": "https://www.editorialmanager.com/jmade/",
    "materials and design": "https://www.editorialmanager.com/jmade/",
    "nuclear engineering and technology": "https://www.editorialmanager.com/netjournal/",
    "nuclear engineering and design": "https://www.editorialmanager.com/ned/",
    "electric power systems research": "https://www.editorialmanager.com/epsr/",
    "journal of process control": "https://www.editorialmanager.com/jprocont/",
    "international journal of electrical power & energy systems": "https://www.editorialmanager.com/ijepes/",
    "journal of molecular graphics and modelling": "https://www.editorialmanager.com/jmgm/",
    "applied energy": "https://www.editorialmanager.com/apen/",
    "environmental modelling & software": "https://www.editorialmanager.com/envsoft/",
    "cell reports methods": "https://www.editorialmanager.com/crmethods/",
    "journal of proteome research": "https://pubs.acs.org/journal/jprobs",
    "ieee jstars": "https://mc.manuscriptcentral.com/jstars",
    "jamia": "https://mc.manuscriptcentral.com/jamia",
    "journal of water resources planning and management": "https://www.editorialmanager.com/jrnwreng/",
    "advanced engineering informatics": "https://www.editorialmanager.com/advei/",
    "geoenergy science and engineering": "https://www.editorialmanager.com/geoen/",
    "computers in biology and medicine": "https://www.editorialmanager.com/cibm/",
    "international journal of pharmaceutics": "https://www.editorialmanager.com/ijpharm/",
}

CHANGE_JOURNAL_PATHS = {
    "change_journal",
    "journal_change",
    "wrong_journal",
    "change_journal_plus_technical_upgrade",
    "technical_upgrade_then_change_journal",
}

REJECT_HINTS = (
    "reject",
    "rejected",
    "completed - reject",
    "completed-reject",
    "desk reject",
    "desk-reject",
    "declined",
    "decline",
    "not suitable",
    "out of interest",
    "outside scope",
)

# Email / worklist stages that mean the current manuscript was rejected / desk-declined.
# Do NOT include author_corrections or plain transfer — those are sent-back / in-progress.
REJECT_STAGES = frozenset({
    "fixing",
    "rejected",
    "rejected_revive",
    "desk_reject",
    "decline_transfer",
})

# Stages that need author action but are not technical rejections.
SENT_BACK_STAGES = frozenset({
    "author_corrections",
    "transfer",
})

AWAITING_HINTS = (
    "incomplete",
    "waiting",
    "approval",
    "sent back",
    "pending_register",
    "pending",
    "not_submitted",
    "awaiting_reg",
    "draft",
)

ACTIVE_HINTS = (
    "with editor",
    "submitted",
    "under review",
    "handling editor",
    "editor assigned",
    "being processed",
    "registered",
    "review",
)

TRL_RE = re.compile(r"\bTRL\s*([1-9])\b", re.I)
AUTHOR_LINE_RE = re.compile(
    r"(Mohammad\s+Parsa\s+Sohrabi|Parsa\s+Sohrabi|امیر\s*طاها|Amir\s*Taha)",
    re.I,
)


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="minutes")


def _load(path: Path, default: Any) -> Any:
    if not path or not Path(path).exists():
        return default
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _norm(text: Any) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _clean_reg(reg: Any) -> str:
    """Return a usable manuscript id, or '' for placeholders like '—' / 'N/A'."""
    value = _norm(reg)
    if not value:
        return ""
    if value.lower() in {"—", "–", "-", "−", "n/a", "na", "none", "null", "?", "؟"}:
        return ""
    if set(value) <= {"-", "—", "–", "_", ".", " "}:
        return ""
    return value


_MUTATE_REG_STOPWORDS = frozenset(
    {
        "sent",
        "back",
        "draft",
        "title",
        "page",
        "text",
        "incomplete",
        "duplicate",
        "transfer",
        "reminders",
        "reminder",
        "or",
        "and",
        "the",
        "from",
        "already",
        "exists",
        "approval",
        "waiting",
        "do",
        "not",
        "approve",
        "only",
        "if",
        "intentional",
        "edit",
        "submission",
        "build",
        "pdf",
        "withdraw",
        "unsubmit",
        "delete",
        "decline",
        "all",
        "cover",
        "letter",
        "erroneous",
        "resubmit",
        "after",
        "reject",
        "manuscript",
        "is",
        "of",
        "for",
        "with",
        "wrong",
        "journal",
    }
)


def _hyphen_tokens(value: str) -> set[str]:
    return {t for t in re.split(r"[\s_/\-]+", _norm(value).lower()) if t}


_MANUSCRIPT_ID_RE = re.compile(r"[A-Za-z]{2,}[A-Za-z0-9\-]*\d{3,}")


def _looks_like_manuscript_reg(reg: str) -> bool:
    """True for compact ids like JGGC-D-26-01308 — not prose like 'IJEPES Sent Back'."""
    value = _clean_reg(reg)
    if not value or " " in value or "(" in value or len(value) > 48:
        return False
    return bool(re.match(r"^[A-Za-z]{2,}[A-Za-z0-9\-]*\d{2,}", value))


def _embedded_manuscript_ids(reg: str) -> list[str]:
    return _MANUSCRIPT_ID_RE.findall(_clean_reg(reg) or "")


def portal_mutate_matches_row(
    *,
    article_id: str,
    reg: str,
    product: str = "",
    journal: str = "",
    mutate_article: str,
    mutate_reg: str,
) -> bool:
    """Attach a #118 mutate action to the intended row only.

    Compact manuscript regs (JGGC-D-26-01308) and prose regs that embed one
    (NETJOURNAL-D-26-02604 text) only attach by that id — never via a bare product
    slug like `npp-hmi` that later title-merges into a sibling paper.

    Descriptive product actions (LoadRecal / IJEPES Sent Back) match hyphenated
    article ids as whole tokens and require the longest journal hint on the row.
    """
    m_art = _norm(mutate_article).lower()
    m_reg = _clean_reg(mutate_reg)
    aid = _norm(article_id).lower()
    row_reg = _clean_reg(reg)
    product_l = _norm(product).lower()

    # Compact manuscript id → exact reg only (blocks product-orphan spill).
    if m_reg and _looks_like_manuscript_reg(m_reg):
        return bool(row_reg and row_reg.upper() == m_reg.upper())

    # Prose reg with embedded manuscript id(s) → exact id/reg only.
    embedded = _embedded_manuscript_ids(m_reg) if m_reg else []
    if embedded:
        targets = {row_reg.upper(), aid.upper()} - {""}
        return any(emb.upper() in targets for emb in embedded)

    if not m_art:
        return False
    art_tokens = _hyphen_tokens(m_art)
    id_tokens = _hyphen_tokens(aid)
    if not art_tokens:
        return False
    exact_hit = aid == m_art or bool(product_l and product_l == m_art)
    token_hit = (not exact_hit) and art_tokens <= id_tokens
    if not (exact_hit or token_hit):
        return False

    # Only "{JOURNAL} Sent Back" scopes the match (IJEPES/JMGM). Transfer-offer
    # prose like "ADVEI transfer reminders" is not a host hint — GridGuard must
    # still match — but JMGM Sent Back must not land on an unrelated HQCA product.
    scope = None
    if m_reg:
        m_scope = re.match(r"^([A-Za-z]{2,20})\s+Sent\s+Back\b", m_reg, flags=re.I)
        if m_scope:
            scope = m_scope.group(1).lower()
    if scope:
        blob = f"{aid} {row_reg} {_norm(journal)}".lower()
        if scope not in blob:
            return False
    return True


def _key_title(title: str) -> str:
    t = _norm(title).lower()
    t = re.sub(r"[^\w\s\-]", "", t)
    return t[:96]


def journal_portal(journal: str, explicit: str | None = None) -> str:
    if explicit and str(explicit).startswith("http"):
        return str(explicit).rstrip("/") + ("/" if "editorialmanager.com" in explicit else "")
    j = _norm(journal).lower()
    if not j:
        return ""
    if j in JOURNAL_PORTALS:
        return JOURNAL_PORTALS[j]
    # Prefer longest map key contained in the journal name (never match short names
    # like "Energy" into "Energy & Buildings").
    best_key = ""
    best_url = ""
    for key, url in JOURNAL_PORTALS.items():
        if key in j and len(key) > len(best_key):
            best_key, best_url = key, url
    if best_url:
        return best_url
    # Only allow reverse containment when the journal token itself is long/specific.
    if len(j) >= 16:
        for key, url in JOURNAL_PORTALS.items():
            if j in key:
                return url
    return ""


def _merge_row(dst: dict, src: dict, *, merge_portal_mutates: bool = True) -> dict:
    """Merge src into dst. Title-collapse passes merge_portal_mutates=False so a
    product orphan's mutate notes cannot spill onto a different-host sibling."""
    list_keys = {"notes", "evidence", "pending", "sources"}
    if merge_portal_mutates:
        list_keys = set(list_keys) | {"portal_mutates"}
    for k, v in src.items():
        if v in (None, "", [], {}):
            continue
        if k == "portal_mutates" and not merge_portal_mutates:
            continue
        if k in list_keys and isinstance(v, list):
            cur = dst.get(k)
            if not isinstance(cur, list):
                cur = [cur] if cur not in (None, "", [], {}) else []
            # When skipping portal mutate spill, also drop those labels from pending.
            if k == "pending" and not merge_portal_mutates:
                spill = {str(x) for x in (src.get("portal_mutates") or [])}
                v = [item for item in v if str(item) not in spill]
            dst[k] = list(dict.fromkeys([*cur, *v]))
            continue
        if k not in dst or dst[k] in (None, "", [], {}):
            dst[k] = v
    return dst


def index_portal_mss(portal_snapshot: dict, portal_overlay: dict | None = None) -> dict[str, dict]:
    """Map manuscript id / title → latest portal row."""
    by: dict[str, dict] = {}
    portals = []
    if portal_snapshot:
        portals.extend(portal_snapshot.get("portals") or [])
    if portal_overlay:
        portals.extend(portal_overlay.get("portals") or [])
    for portal in portals:
        url = portal.get("url") or ""
        for m in portal.get("manuscripts") or []:
            row = {
                "id": m.get("id"),
                "title": m.get("title"),
                "status": m.get("status"),
                "folder": m.get("folder"),
                "portal_url": url,
                "source": "portal",
            }
            if m.get("id"):
                by[str(m["id"]).upper()] = row
            tk = _key_title(m.get("title") or "")
            if tk:
                by.setdefault(f"T:{tk}", row)
    return by


def collect_author_cache(manuscripts_root: Path = MANUSCRIPTS) -> dict[str, str]:
    """Best-effort title-page author extraction from local manuscripts."""
    cache: dict[str, str] = {}
    if not manuscripts_root.exists():
        return cache
    try:
        from docx import Document  # type: ignore
    except ImportError:
        return cache

    for path in manuscripts_root.rglob("*.docx"):
        if path.name.startswith("~") or path.stat().st_size > 8_000_000:
            continue
        try:
            doc = Document(str(path))
        except Exception:
            continue
        authors: list[str] = []
        for para in doc.paragraphs[:30]:
            text = _norm(para.text)
            if not text:
                continue
            m = AUTHOR_LINE_RE.search(text)
            if m:
                authors.append(_norm(m.group(1)))
        if not authors:
            continue
        # Prefer unique ordered names
        uniq = list(dict.fromkeys(authors))
        author = " · ".join(uniq[:3])
        folder = path.relative_to(manuscripts_root).parts[0] if path.is_relative_to(manuscripts_root) else path.stem
        cache[folder] = author
        cache[path.stem.lower()] = author
        # also by parent product folder stem
        cache[path.parent.name] = author
    return cache


def collect_trl_evidence(manuscripts_root: Path = MANUSCRIPTS) -> dict[str, dict]:
    """TRL numbers found in manuscripts / paper-drafts — never guessed without a source tag."""
    found: dict[str, dict] = {}
    if not manuscripts_root.exists():
        return found
    roots = [manuscripts_root / "paper-drafts", manuscripts_root]
    for root in roots:
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.suffix.lower() not in {".md", ".txt", ".json"}:
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            matches = TRL_RE.findall(text)
            if not matches:
                continue
            # Prefer explicit "TRL فعلی N" / "proof of concept (TRL N)"
            level = int(matches[0])
            key_bits = [path.stem.lower(), path.parent.name]
            for bit in key_bits:
                found[bit] = {
                    "trl": level,
                    "trl_confidence": "verified",
                    "trl_evidence": str(path.relative_to(manuscripts_root)),
                }
    return found


def collect_data_status_evidence(manuscripts_root: Path = MANUSCRIPTS) -> dict[str, dict]:
    evidence: dict[str, dict] = {}
    if not manuscripts_root.exists():
        return evidence

    def put(key: str, status: str, note: str) -> None:
        if not key:
            return
        prev = evidence.get(key)
        if prev and prev.get("data_status") == DATA_BOTH:
            return
        if prev and prev["data_status"] != status and status != prev["data_status"]:
            evidence[key] = {"data_status": DATA_BOTH, "data_evidence": note}
        else:
            evidence[key] = {"data_status": status, "data_evidence": note}

    for path in manuscripts_root.rglob("*"):
        name = path.name.lower()
        folder = path.parent.name if path.parent != manuscripts_root else path.stem
        if "realdata" in name or "real-data" in name:
            put(folder, DATA_REAL, f"filename:{path.name}")
            put(path.stem.lower(), DATA_REAL, f"filename:{path.name}")
        if path.suffix.lower() in {".md", ".txt", ".json"} and path.stat().st_size < 2_000_000:
            try:
                text = path.read_text(encoding="utf-8", errors="ignore").lower()
            except Exception:
                continue
            real_hit = any(
                t in text
                for t in (
                    "real data",
                    "real experimental",
                    "usgs",
                    "chembl",
                    "eia ",
                    "open data",
                    "field data",
                    "nasa power",
                    "resopsus",
                    "force 2020",
                    "seg 2016",
                    "3w ",
                    "petrobras",
                )
            )
            synth_hit = any(
                t in text
                for t in (
                    "synthetic",
                    "simulation only",
                    "simulated inputs",
                    "سنتتیک",
                    "synthetic-only",
                    "synthetic honesty",
                )
            )
            if real_hit and synth_hit:
                put(folder, DATA_BOTH, str(path.relative_to(manuscripts_root)))
            elif real_hit:
                put(folder, DATA_REAL, str(path.relative_to(manuscripts_root)))
            elif synth_hit:
                put(folder, DATA_SYNTHETIC, str(path.relative_to(manuscripts_root)))
    return evidence


def classify_status(
    *,
    portal_status: str = "",
    portal_folder: str = "",
    email_stage: str = "",
    email_text: str = "",
    final_status: str = "",
    revive_path: str = "",
    worklist_status: str = "",
    active_ok: bool = False,
) -> str:
    """Map heterogeneous status signals onto exactly one Persian status label.

    Historical note text must not override a live active submission.
    """
    portal_blob = f"{_norm(portal_status)} {_norm(portal_folder)}".lower()
    final = _norm(final_status).lower()
    path = _norm(revive_path).lower()
    email = _norm(email_stage).lower()
    email_blob = _norm(email_text).lower()
    wl = _norm(worklist_status).lower()
    current_blob = " ".join([portal_blob, final, path, email, wl])

    # Live / current rejection only (portal folder/status, stage, final_status).
    stage_is_rejectish = email in REJECT_STAGES or any(
        tok in email for tok in ("decline_transfer", "desk_reject", "rejected")
    )
    current_rejected = (
        any(h in portal_blob or h in final for h in REJECT_HINTS)
        or "rejected" in final
        or stage_is_rejectish
        # Stage name itself may embed reject/decline (e.g. decline_transfer).
        or any(h in email for h in ("reject", "desk reject", "desk-reject", "declined"))
    )
    # Email subject/body may confirm a current reject when the stage is rejectish /
    # decline_transfer — never for author_corrections / plain transfer, and never
    # when the only signal is historical wording on an active_ok paper.
    subject_rejected = False
    if stage_is_rejectish or current_rejected:
        subject_rejected = (
            "declined" in email_blob
            or "desk reject" in email_blob
            or "desk-reject" in email_blob
            or ("decision" in email_blob and "reject" in email_blob)
            or any(h in email_blob for h in REJECT_HINTS)
        )
    rejected = current_rejected or subject_rejected

    sent_back = (
        email in SENT_BACK_STAGES
        or "sent_back" in wl
        or "sent back" in current_blob
        or "author correction" in current_blob
        or "author_corrections" in email
    )
    awaiting = (
        any(h in current_blob for h in AWAITING_HINTS)
        or sent_back
        or wl in {
            "pending_register",
            "reject_remediated_ready_for_portal",
            "jmgm_sent_back",
            "enb_registered_ijepes_sent_back",
            "wrong_journal_then_jpc",
        }
    )
    currently_active = any(h in portal_blob or h in final or h in email for h in ACTIVE_HINTS)
    # A bare registration default of "submitted" must not override decline_transfer /
    # desk-reject email stages. Only active_ok / live portal-active wins when not rejected.
    active = (
        (active_ok or currently_active)
        and not current_rejected
        and not rejected
        and not sent_back
    )

    # Still live at the wrong host journal (e.g. ControlTune at IJGGC).
    if "wrong_journal" in current_blob or (path == "change_journal" and active and not current_rejected):
        return STATUS_CHANGE_JOURNAL
    if path == "change_journal" and not current_rejected and not rejected:
        return STATUS_CHANGE_JOURNAL

    # Live active submissions win over historical reject wording in notes.
    if active:
        return STATUS_REGISTERED_REVIEW

    # Sent-back / author corrections / incomplete transfer → awaiting action, not tech-reject.
    if sent_back and not rejected:
        return STATUS_AWAITING_REG

    # Rejected for technical / novelty / scope / originality reasons.
    if rejected or path in {
        "technical_upgrade",
        "technical_upgrade_then_change_journal",
        "change_journal_plus_technical_upgrade",
        "scientific_upgrade_trl5",
    }:
        return STATUS_TECH_REJECT

    if awaiting:
        return STATUS_AWAITING_REG

    if path in CHANGE_JOURNAL_PATHS:
        return STATUS_CHANGE_JOURNAL

    return STATUS_AWAITING_REG


def _article_skeleton(article_id: str) -> dict:
    return {
        "id": article_id,
        "title": "",
        "journal": "",
        "repo_url": "",
        "trl": "",
        "trl_confidence": "estimate",
        "trl_evidence": "",
        "data_status": "",
        "data_evidence": "",
        "article_status": STATUS_AWAITING_REG,
        "journal_url": "",
        "performer": "",
        "reg": "",
        "product": "",
        "product_folder": "",
        "sources": [],
        "notes": [],
        "pending": [],
    }


def _link_product_research_evidence(rows: list[dict], coverage: dict) -> None:
    """Link explicitly mapped research evidence, without changing submission status."""
    links: dict[str, set[str]] = {}
    for product in coverage.get("products") or []:
        evidence = _norm(product.get("evidence_url"))
        if not evidence or not product.get("article_evidence_url"):
            continue
        for record_id in product.get("record_ids") or []:
            reg = _clean_reg(record_id).upper()
            if reg:
                links.setdefault(reg, set()).add(evidence)
    for row in rows:
        candidates = links.get(_clean_reg(row.get("reg")).upper(), set())
        if len(candidates) == 1:
            row["product_research_evidence_url"] = next(iter(candidates))


def build_rows(
    *,
    portal_snapshot_path: Optional[Path] = None,
    portal_overlay_path: Optional[Path] = None,
    revive_queue_path: Optional[Path] = None,
    email_status_path: Optional[Path] = None,
    registration_path: Optional[Path] = None,
    manuscripts_root: Path = MANUSCRIPTS,
) -> list[dict]:
    worklist = _load(WORKLIST, {"queue": []})
    email = _load(email_status_path or EMAIL_STATUS, {"evidence": []})
    registration = _load(registration_path or REG_STATUS, {"registered": []})
    revive = _load(revive_queue_path or REVIVE_QUEUE, {})
    reject_audit = _load(REJECT_AUDIT, {"ready": []})
    product_map = _load(PRODUCT_MAP, {"by_product_key": {}, "by_folder": {}})
    art_reg = _load(ARTICLE_REGISTRY, {"list": []})
    portal_snapshot = _load(portal_snapshot_path or PORTAL_SNAPSHOT, {})
    portal_overlay = _load(portal_overlay_path, {}) if portal_overlay_path else {}
    store_overlay = Path(
        "/cursor/stores/bc-e09a7ff0-2ccf-452f-8813-dc21cad06c08/internal/em-portal-readonly.json"
    )
    if not portal_overlay and store_overlay.exists():
        portal_overlay = _load(store_overlay, {})

    portal_idx = index_portal_mss(portal_snapshot, portal_overlay)
    authors = collect_author_cache(manuscripts_root)
    trl_ev = collect_trl_evidence(manuscripts_root)
    data_ev = collect_data_status_evidence(manuscripts_root)

    by_id: dict[str, dict] = {}

    def upsert(aid: str, **fields: Any) -> dict:
        aid = str(aid)
        row = by_id.setdefault(aid, _article_skeleton(aid))
        src = fields.pop("source", None)
        if src:
            row.setdefault("sources", [])
            if src not in row["sources"]:
                row["sources"].append(src)
        _merge_row(row, fields)
        return row

    active_ok_regs = {
        _clean_reg(x.get("reg")).upper()
        for x in revive.get("active_ok_do_not_resubmit") or []
        if _clean_reg(x.get("reg"))
    }
    active_ok_ids = {str(x.get("id")) for x in revive.get("active_ok_do_not_resubmit") or [] if x.get("id")}

    # 1) Revive queue (richest audit view)
    for item in revive.get("revive_queue") or []:
        reg_id = _clean_reg(item.get("reg"))
        aid = item.get("id") or reg_id or _key_title(item.get("title") or "unknown")
        journal = item.get("journal") or item.get("current_journal") or item.get("rejected_from")
        if not journal:
            # Fall back to suggested host only when no current journal is known.
            journal = item.get("suggested_journal")
        upsert(
            aid,
            source="revive_queue",
            title=item.get("title"),
            journal=journal,
            reg=reg_id or None,
            product=item.get("product"),
            product_folder=item.get("product_folder") or item.get("product"),
            journal_url=item.get("portal") or (item.get("portal_candidates") or [None])[0],
            notes=[item.get("reject_reason"), item.get("final_status"), item.get("user_must")],
        )
        row = by_id[aid]
        row["_revive_path"] = item.get("revive_path") or ""
        row["_final_status"] = item.get("final_status") or ""

    for item in revive.get("active_ok_do_not_resubmit") or []:
        reg_id = _clean_reg(item.get("reg"))
        aid = item.get("id") or reg_id
        if not aid:
            continue
        upsert(
            aid,
            source="active_ok",
            title=item.get("title"),
            journal=item.get("journal"),
            reg=reg_id or None,
            _final_status=item.get("status"),
        )

    # 2) Registration status
    for item in registration.get("registered") or []:
        reg_id = _clean_reg(item.get("id"))
        aid = reg_id or item.get("pack") or item.get("product") or _key_title(item.get("title") or "")
        if not aid:
            continue
        upsert(
            aid,
            source="registration",
            title=item.get("title"),
            journal=item.get("journal"),
            reg=reg_id or None,
            product=item.get("product") or item.get("pack"),
            journal_url=item.get("portal"),
            _final_status=item.get("status") or item.get("em_status") or "submitted",
        )

    # 3) Email evidence
    for item in email.get("evidence") or []:
        reg = _clean_reg(item.get("reg"))
        if not reg:
            continue
        title = item.get("title")
        if not title:
            # Recover a readable label from the subject when no title was stored.
            subj = _norm(item.get("subject"))
            for sep in (" - ", " – ", " — ", ": "):
                if sep in subj:
                    subj = subj.split(sep, 1)[-1].strip()
                    break
            title = subj or None
        upsert(
            reg,
            source="email",
            reg=reg,
            title=title,
            _email_stage=item.get("stage"),
            notes=[item.get("note"), item.get("subject")],
        )
        by_id[reg]["_email_stage"] = item.get("stage") or ""
        by_id[reg]["_email_date"] = item.get("date") or ""
        by_id[reg]["_email_text"] = " ".join(
            _norm(x) for x in (item.get("subject"), item.get("note"), item.get("stage")) if x
        )

    # 4) Worklist
    for item in worklist.get("queue") or []:
        reg_id = _clean_reg(item.get("reg"))
        aid = item.get("id") or reg_id or item.get("product")
        if not aid:
            continue
        upsert(
            aid,
            source="worklist",
            title=item.get("title"),
            journal=item.get("host") or item.get("rejected_from"),
            product=item.get("product"),
            product_folder=item.get("product"),
            reg=reg_id or None,
            performer=item.get("assignee"),
            _worklist_status=item.get("status"),
            notes=[item.get("note")],
        )
        by_id[aid]["_worklist_status"] = item.get("status") or ""

    # 5) Reject audit ready packs
    for item in reject_audit.get("ready") or []:
        folder = item.get("product_folder") or item.get("id")
        reg_id = _clean_reg(item.get("reg"))
        aid = reg_id or folder
        if not aid:
            continue
        upsert(
            aid,
            source="reject_audit",
            title=item.get("title"),
            journal=item.get("journal"),
            reg=reg_id or None,
            product_folder=folder,
            product=folder,
            notes=[item.get("verbatim"), item.get("remediation")],
            _final_status="rejected",
            _revive_path="technical_upgrade",
        )

    # 6) Article export registry (seed / product map)
    for item in art_reg.get("list") or []:
        aid = item.get("id") or item.get("product_key")
        upsert(
            aid,
            source="article_registry",
            title=item.get("title"),
            journal=item.get("venue"),
            repo_url=(item.get("repo_url") or "").split("/tree/")[0],
            product=item.get("product_key"),
            product_folder=item.get("product_key"),
            journal_url=item.get("url"),
            performer=DEFAULT_AUTHOR,
        )

    # 7) Product map folders
    for folder, info in (product_map.get("by_folder") or {}).items():
        reg_id = _clean_reg(info.get("reg"))
        aid = reg_id or info.get("worklist_id") or folder
        upsert(
            aid,
            source="product_repo_map",
            title=info.get("title"),
            journal=info.get("journal") or info.get("host"),
            repo_url=info.get("repo_url"),
            product=info.get("product_key") or folder,
            product_folder=folder,
            reg=reg_id or None,
        )
    for key, info in (product_map.get("by_product_key") or {}).items():
        # Attach repo to matching product rows
        for row in by_id.values():
            if row.get("product") == key or row.get("product_folder") == key or row.get("id") == key:
                if not row.get("repo_url"):
                    row["repo_url"] = info.get("repo_url")

    # Portal overlay enrichment + status classification
    pending_mutate_rows = list(revive.get("mutate_actions_awaiting_user_confirm") or [])

    rows: list[dict] = []
    for aid, row in by_id.items():
        reg = _norm(row.get("reg"))
        title = _norm(row.get("title"))
        portal = None
        if reg and reg.upper() in portal_idx:
            portal = portal_idx[reg.upper()]
        elif title and f"T:{_key_title(title)}" in portal_idx:
            portal = portal_idx[f"T:{_key_title(title)}"]
        if portal:
            row.setdefault("sources", []).append("portal")
            if portal.get("id") and not row.get("reg"):
                row["reg"] = portal["id"]
            if portal.get("title") and (
                not title or title.lower().startswith("title page") or "cover letter" in title.lower()
            ):
                # Keep better title if portal title is substantive
                pt = _norm(portal.get("title"))
                if pt and "cover letter" not in pt.lower():
                    row["title"] = pt
            if portal.get("portal_url") and not row.get("journal_url"):
                row["journal_url"] = portal["portal_url"]
            row["_portal_status"] = portal.get("status") or ""
            row["_portal_folder"] = portal.get("folder") or ""

        # Repo fallback via product key / folder
        if not row.get("repo_url"):
            pk = row.get("product") or row.get("product_folder")
            by_key = product_map.get("by_product_key") or {}
            by_folder = product_map.get("by_folder") or {}
            if pk in by_key:
                row["repo_url"] = by_key[pk].get("repo_url")
            elif pk in by_folder:
                row["repo_url"] = by_folder[pk].get("repo_url")

        # TRL
        folder = row.get("product_folder") or row.get("product") or ""
        trl_hit = trl_ev.get(str(folder).lower()) or trl_ev.get(str(row.get("id")).lower())
        if not trl_hit:
            for k, v in trl_ev.items():
                if folder and folder.lower() in k:
                    trl_hit = v
                    break
        if trl_hit:
            row["trl"] = trl_hit["trl"]
            row["trl_confidence"] = trl_hit["trl_confidence"]
            row["trl_evidence"] = trl_hit["trl_evidence"]
        else:
            # Honest unknown — do not invent a number
            row["trl"] = ""
            row["trl_confidence"] = "unverified"
            row["trl_evidence"] = "no TRL.md / paper-draft TRL statement found in local manuscripts"

        # Data status
        d_hit = data_ev.get(str(folder)) or data_ev.get(str(folder).lower())
        if not d_hit:
            for k, v in data_ev.items():
                if folder and str(folder).lower() in k.lower():
                    d_hit = v
                    break
        if d_hit:
            row["data_status"] = d_hit["data_status"]
            row["data_evidence"] = d_hit.get("data_evidence")
        else:
            # Infer lightly from known open-data titles without claiming certainty
            blob = f"{row.get('title')} {folder}".lower()
            if any(x in blob for x in ("usgs", "chembl", "eia", "force", "resops", "3w", "nasa")):
                row["data_status"] = DATA_REAL
                row["data_evidence"] = "title/product open-data marker (estimate)"
            elif any(x in blob for x in ("synthetic", "simulation only", "synthetic-only")):
                row["data_status"] = DATA_SYNTHETIC
                row["data_evidence"] = "title/product synthetic marker (estimate)"
            else:
                row["data_status"] = ""
                row["data_evidence"] = "insufficient local evidence"

        # Performer
        if not row.get("performer"):
            row["performer"] = (
                authors.get(str(folder))
                or authors.get(str(row.get("product") or ""))
                or authors.get(str(aid))
                or DEFAULT_AUTHOR
            )

        # Journal URL
        row["journal_url"] = journal_portal(row.get("journal") or "", row.get("journal_url"))

        # Status
        reg = _clean_reg(row.get("reg"))
        row["reg"] = reg
        is_active = bool(
            (reg and reg.upper() in active_ok_regs)
            or (aid in active_ok_ids)
        )
        row["article_status"] = classify_status(
            portal_status=row.get("_portal_status", ""),
            portal_folder=row.get("_portal_folder", ""),
            email_stage=row.get("_email_stage", ""),
            # Only the latest email subject/note — never merged historical revive notes.
            email_text=row.get("_email_text") or "",
            final_status=row.get("_final_status", ""),
            revive_path=row.get("_revive_path", ""),
            worklist_status=row.get("_worklist_status", ""),
            active_ok=is_active,
        )

        # Attach open mutate actions (#118): exact id/reg, or scoped product-label match.
        portal_mutates: list[str] = []
        for m in pending_mutate_rows:
            label = f"{m.get('article')}: {m.get('action')} ({m.get('reg')})"
            if portal_mutate_matches_row(
                article_id=aid,
                reg=reg,
                product=_norm(row.get("product")),
                journal=_norm(row.get("journal")),
                mutate_article=_norm(m.get("article")),
                mutate_reg=_norm(m.get("reg")),
            ):
                portal_mutates.append(label)
        row["portal_mutates"] = portal_mutates
        # Keep pending for Excel notes only when true portal mutates exist.
        if portal_mutates:
            row["pending"] = list(dict.fromkeys([*(row.get("pending") or []), *portal_mutates]))

        # Display title preference: prefer human title over bare id
        if not row.get("title"):
            row["title"] = aid

        # Tracking defaults (correction-task sync may refine these)
        row["last_status_change"] = (
            _norm(row.get("_email_date"))
            or _norm(row.get("_portal_status_date"))
            or ""
        )
        row["evidence_id"] = reg or aid
        wl = _norm(row.get("_worklist_status")).lower()
        email_stage = _norm(row.get("_email_stage")).lower()
        sent_back = (
            "sent_back" in wl
            or "sent back" in wl
            or email_stage in {"author_corrections", "transfer"}
            or "author_correction" in email_stage
        )
        if row.get("article_status") == STATUS_CHANGE_JOURNAL:
            row["next_action"] = "تغییر ژورنال میزبان و ثبت مجدد"
            row["handled"] = HANDLED_NO
        elif sent_back:
            row["next_action"] = "تکمیل Sent Back / اصلاح و ارسال مجدد"
            row["handled"] = HANDLED_NO
        elif row.get("article_status") == STATUS_TECH_REJECT:
            row["next_action"] = "ارتقای فنی تا TRL5 و ثبت مجدد"
            row["handled"] = HANDLED_NO
        elif portal_mutates:
            row["next_action"] = "اقدام پورتال (withdraw/delete/decline) سپس اصلاح و ثبت مجدد"
            row["handled"] = HANDLED_NO
        elif row.get("article_status") == STATUS_REGISTERED_REVIEW:
            row["next_action"] = "پایش پورتال / بدون اقدام اصلاحی"
            row["handled"] = HANDLED_YES
        else:
            row["next_action"] = "تکمیل ثبت / ارسال مجدد"
            row["handled"] = HANDLED_NO
        stage = (
            _norm(row.get("_portal_status"))
            or _norm(row.get("_email_stage"))
            or _norm(row.get("_worklist_status"))
            or _norm(row.get("_final_status"))
            or "—"
        )
        needs_corr = (
            row.get("article_status") in {STATUS_CHANGE_JOURNAL, STATUS_TECH_REJECT}
            or sent_back
            or bool(portal_mutates)
        )
        if needs_corr:
            row["action_owner_stage"] = f"{CORRECTION_EXECUTOR} / {stage}"
            row["correction_owner"] = CORRECTION_EXECUTOR
        else:
            row["action_owner_stage"] = f"{_norm(row.get('performer')) or DEFAULT_AUTHOR} / {stage}"
        row["original_performer"] = _norm(row.get("performer")) or DEFAULT_AUTHOR

        rows.append(row)

    # Deduplicate near-identical regs: prefer revive/portal-enriched rows
    by_reg: dict[str, dict] = {}
    orphans: list[dict] = []
    for row in rows:
        reg = _clean_reg(row.get("reg")).upper()
        row["reg"] = _clean_reg(row.get("reg"))
        if not reg:
            orphans.append(row)
            continue
        prev = by_reg.get(reg)
        if not prev:
            by_reg[reg] = row
            continue
        # Prefer row with more sources / revive path
        score = lambda r: len(r.get("sources") or []) + (2 if r.get("_revive_path") else 0) + (2 if r.get("_portal_status") else 0)
        if score(row) >= score(prev):
            _merge_row(row, prev)
            by_reg[reg] = row
        else:
            _merge_row(prev, row)

    # Also collapse duplicate titles without regs when title matches a reg row.
    # Do not spill portal_mutates across title merges (different host/manuscript).
    titled = {(_key_title(r.get("title") or ""), _norm(r.get("journal")).lower()): r for r in by_reg.values() if r.get("title")}
    kept_orphans = []
    for row in orphans:
        tk = (_key_title(row.get("title") or ""), _norm(row.get("journal")).lower())
        if tk[0] and tk in titled:
            _merge_row(titled[tk], row, merge_portal_mutates=False)
        else:
            kept_orphans.append(row)

    final_rows = list(by_reg.values()) + kept_orphans

    # Apply the dated, source-linked Gmail decision audit after normal registry
    # synthesis so a later Excel rebuild cannot silently roll verified decisions
    # back to an older portal/worklist status.
    manual_audit = _load(DATA_DIR / "articles_gmail_decision_audit_2026-12-17.json", {})
    audit_by_reg = {
        _clean_reg(item.get("reg")).upper(): item
        for item in (manual_audit.get("items") or [])
        if _clean_reg(item.get("reg"))
    }
    # Receipt/correction emails without an assigned manuscript number are tracked
    # by an explicit local record key, never by an invented submission ID.
    unassigned_by_id = {}
    for item in manual_audit.get("unassigned_records") or []:
        rid = item.get("record_id")
        if not rid:
            continue
        # A later publisher receipt can supply the genuine number while the
        # audit record keeps its stable local key. Reuse an existing numbered
        # row when present rather than creating a second submission row.
        verified_reg = _clean_reg(item.get("reg"))
        row = next((r for r in final_rows if verified_reg and
                    _clean_reg(r.get("reg")).upper() == verified_reg.upper()), None)
        if row is None:
            row = next((r for r in final_rows if r.get("id") == rid), None)
        if row is None:
            row = _article_skeleton(rid)
            row.update(title=item.get("title"), journal=item.get("journal"),
                       journal_url=item.get("portal"), performer=DEFAULT_AUTHOR,
                       original_performer=DEFAULT_AUTHOR, sources=["publisher_email_audit"])
            final_rows.append(row)
        if verified_reg and not _clean_reg(row.get("reg")):
            row["reg"] = verified_reg
        unassigned_by_id[row["id"]] = item
    for row in final_rows:
        key = _clean_reg(row.get("reg") or row.get("id")).upper()
        item = audit_by_reg.get(key) or unassigned_by_id.get(row.get("id"))
        if not item:
            continue
        decision_class = _norm(item.get("class"))
        reason = _norm(item.get("reason"))
        next_action = _norm(item.get("action"))
        row["decision_date"] = item.get("date")
        row["decision_class"] = decision_class
        row["decision_reason"] = reason
        row["gmail_decision_thread_id"] = item.get("gmail_decision_thread_id")
        row["gmail_transfer_thread_id"] = item.get("gmail_transfer_thread_id")
        row["transfer_recommended"] = bool(item.get("transfer") or item.get("transfer_recommendation_accepted"))
        row["transfer_invitation_url"] = item.get("transfer_invitation_url") or ""
        row["correction_outcome"] = f"{decision_class}: {reason}"
        row["remaining_gaps"] = reason
        row["last_status_change"] = item.get("date") or row.get("last_status_change")
        row["evidence_id"] = item.get("gmail_decision_thread_id") or item.get("reg") or row.get("evidence_id")
        row["handled"] = HANDLED_NO
        row.setdefault("sources", [])
        if "gmail_decision_audit_2026-12-17" not in row["sources"]:
            row["sources"].append("gmail_decision_audit_2026-12-17")

        row["transfer_recommendation_accepted"] = bool(item.get("transfer_recommendation_accepted"))
        row["followup_submission_id"] = item.get("followup_submission_id") or ""
        row["followup_status"] = item.get("followup_status") or ""
        row["followup_date"] = item.get("followup_date") or ""
        # Keep audit-only holds through task mirroring; a draft is not a filing.
        if item.get("review_only"):
            row["_review_only"] = item["review_only"]
        if item.get("covered_by"):
            row["_covered_by"] = item["covered_by"]
        if decision_class == "poster_abstract_accepted":
            # A poster decision supersedes draft-only / cross-journal portal hints.
            row.update(article_status=STATUS_POSTER, journal_url=item["portal"],
                       portal_mutates=[], pending=[], portal_action_exact="", next_action=next_action,
                       action_owner_stage="Poster abstract / author review")
        elif decision_class == "incomplete_submission":
            row["article_status"] = STATUS_AWAITING_REG
            row["action_owner_stage"] = "Incomplete Submission"
            row["next_action"] = next_action
        elif decision_class == "receipt_confirmed":
            row["article_status"] = STATUS_REGISTERED_REVIEW
            row["next_action"] = next_action
            row["action_owner_stage"] = f"{DEFAULT_AUTHOR} / receipt confirmed"
            row["handled"] = HANDLED_YES
        elif item.get("transfer_recommendation_accepted"):
            row["article_status"] = STATUS_TRANSFERRED
            row["linked_current_reg"] = item.get("followup_submission_id") or ""
            row["next_action"] = next_action
            row["action_owner_stage"] = f"{_norm(row.get('performer')) or DEFAULT_AUTHOR} / follow-up submission active"
        elif decision_class.startswith("returned"):
            row["article_status"] = STATUS_RETURNED_AUTHOR
            row["next_action"] = next_action
            row["action_owner_stage"] = f"{_norm(row.get('performer')) or DEFAULT_AUTHOR} / author corrections"
        elif decision_class == "desk_rejected_mandatory_requirements":
            row["article_status"] = STATUS_DESK_REJECTED
            row["next_action"] = next_action
            row["action_owner_stage"] = f"{_norm(row.get('performer')) or DEFAULT_AUTHOR} / mandatory submission requirements"
        elif decision_class == "transfer_offer":
            row["article_status"] = STATUS_TRANSFER_PENDING
            row["next_action"] = next_action
            row["action_owner_stage"] = f"{_norm(row.get('performer')) or DEFAULT_AUTHOR} / transfer decision pending"
        elif decision_class.startswith(("rejected_scope", "rejected_journal_fit", "rejected_priority", "rejected_competitiveness")):
            row["article_status"] = STATUS_EDITORIAL_REJECT
            row["next_action"] = next_action
            row["action_owner_stage"] = f"{CORRECTION_EXECUTOR} / journal fit and editorial remediation"
            row["correction_owner"] = CORRECTION_EXECUTOR
        elif decision_class == "rejected_unspecified":
            row["article_status"] = STATUS_REJECTED_UNSPECIFIED
            row["next_action"] = next_action
            row["action_owner_stage"] = f"{CORRECTION_EXECUTOR} / retrieve full editorial rationale"
        elif decision_class.startswith("rejected_") or decision_class.startswith("rejected"):
            row["article_status"] = STATUS_TECH_REJECT
            row["next_action"] = next_action
            row["action_owner_stage"] = f"{CORRECTION_EXECUTOR} / technical and editorial remediation"
            row["correction_owner"] = CORRECTION_EXECUTOR
        # Directly verified product evidence survives later registry rebuilds.
        for field in ("repo_url", "trl", "trl_confidence", "trl_evidence", "data_status", "data_evidence"):
            if item.get(field):
                row[field] = item[field]
        if item.get("deadline"):
            row["correction_due"] = item["deadline"]
        if item.get("title"):
            row["title"] = item["title"]
        if item.get("journal"):
            row["journal"] = item.get("journal")
        if item.get("followup_submission_id"):
            row["linked_current_reg"] = item.get("followup_submission_id")
        if item.get("transfer_recommendation_accepted"):
            row["handled"] = HANDLED_YES

    # Verified decisions may supersede legacy placeholder IDs; only explicit,
    # exact aliases supplied by the manual audit are removed.
    superseded_aliases = {
        _clean_reg(item.get("supersedes_alias")).upper()
        for item in audit_by_reg.values() if item.get("supersedes_alias")
    }
    final_rows = [r for r in final_rows if _clean_reg(r.get("reg")).upper() not in superseded_aliases]

    # Keep unresolved historical source discrepancies visible after regeneration.
    conflict_ids = {
        str(reg) for alert in manual_audit.get("operational_alerts", [])
        if alert.get("type") == "source_reconciliation" and alert.get("status") == "open"
        for reg in alert.get("records", [])
    }
    for row in final_rows:
        if str(row.get("reg") or row.get("id")) in conflict_ids:
            note = "تطبیق منابع قدیمی/پرتال لازم است؛ وضعیت قطعی جدید از بازسازی به تنهایی استنباط نشود."
            row["pending"] = list(dict.fromkeys([*(row.get("pending") or []), note]))
    _link_product_research_evidence(final_rows, _load(DATA_DIR / "product_article_coverage.json", {}))
    final_rows.sort(key=lambda r: (_norm(r.get("article_status")), _norm(r.get("title")).lower()))
    return final_rows


def row_to_excel_values(row: dict) -> list[str]:
    trl = row.get("trl")
    conf = row.get("trl_confidence") or "unverified"
    if trl in (None, ""):
        trl_cell = f"نامشخص ({conf})"
    else:
        tag = "verified" if conf == "verified" else "estimate"
        trl_cell = f"TRL {trl} ({tag})"
        if row.get("trl_evidence"):
            trl_cell += f" — {row['trl_evidence']}"

    data = row.get("data_status") or "نامشخص"
    outcome = _norm(row.get("correction_outcome"))
    portal_act = _norm(row.get("portal_action_exact"))
    if outcome and portal_act and portal_act not in outcome:
        outcome_cell = f"{outcome} · {portal_act}"
    else:
        outcome_cell = outcome
    corr_owner = _norm(row.get("correction_owner"))
    if corr_owner and corr_owner != CORRECTION_EXECUTOR and row.get("correction_task_id"):
        corr_owner = CORRECTION_EXECUTOR
    return [
        _norm(row.get("title")),
        _norm(row.get("journal")),
        _norm(row.get("repo_url")),
        trl_cell,
        data if data in {DATA_SYNTHETIC, DATA_REAL, DATA_BOTH} else "نامشخص",
        row.get("article_status") or STATUS_AWAITING_REG,
        _norm(row.get("journal_url")),
        _norm(row.get("original_performer") or row.get("performer") or DEFAULT_AUTHOR),
        outcome_cell,
        _norm(row.get("next_action")),
        _norm(row.get("action_owner_stage")),
        _norm(row.get("last_status_change")),
        _norm(row.get("evidence_id") or row.get("reg") or row.get("id")),
        _norm(row.get("handled") or HANDLED_NO),
        corr_owner,
        _norm(row.get("correction_task_id")),
        _norm(row.get("correction_task_status")),
        _norm(row.get("correction_due")),
    ]


def write_xlsx(
    rows: list[dict],
    path: Path,
    *,
    pending_notes: list[str] | None = None,
    task_summary: dict | None = None,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "رجیستری مقالات"
    ws.sheet_view.rightToLeft = True

    header_font = Font(name="Tahoma", bold=True, size=11, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="1F4E79")
    body_font = Font(name="Tahoma", size=10)
    wrap = Alignment(wrap_text=True, vertical="top", readingOrder=2)
    thin = Border(
        left=Side(style="thin", color="D9D9D9"),
        right=Side(style="thin", color="D9D9D9"),
        top=Side(style="thin", color="D9D9D9"),
        bottom=Side(style="thin", color="D9D9D9"),
    )
    status_col = HEADERS.index("وضعیت مقاله") + 1

    for col, header in enumerate(HEADERS, 1):
        cell = ws.cell(1, col, header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center", readingOrder=2)

    for r_idx, row in enumerate(rows, 2):
        values = row_to_excel_values(row)
        status = row.get("article_status") or STATUS_AWAITING_REG
        fill = STATUS_FILLS.get(status)
        for c_idx, value in enumerate(values, 1):
            cell = ws.cell(r_idx, c_idx, value)
            cell.font = body_font
            cell.alignment = wrap
            cell.border = thin
            if fill:
                cell.fill = fill
        if fill:
            ws.cell(r_idx, status_col).fill = fill

    last_col = get_column_letter(len(HEADERS))
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{last_col}{max(1, len(rows) + 1)}"

    widths = [42, 26, 36, 26, 12, 34, 32, 24, 36, 34, 28, 16, 22, 12, 22, 22, 12, 16]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.row_dimensions[1].height = 32
    for r in range(2, len(rows) + 2):
        ws.row_dimensions[r].height = 40

    meta = wb.create_sheet("خلاصه", 0)
    meta.sheet_view.rightToLeft = True
    meta["A1"] = "شمارش وضعیت مقاله"
    meta["A1"].font = Font(name="Tahoma", bold=True, size=12)
    counts = Counter(r.get("article_status") for r in rows)
    meta["A2"] = "وضعیت"
    meta["B2"] = "تعداد"
    meta["A2"].font = Font(name="Tahoma", bold=True)
    meta["B2"].font = Font(name="Tahoma", bold=True)
    for i, status in enumerate(STATUS_VALUES, 3):
        meta.cell(i, 1, status).font = body_font
        meta.cell(i, 2, counts.get(status, 0)).font = body_font
        fill = STATUS_FILLS.get(status)
        if fill:
            meta.cell(i, 1).fill = fill
            meta.cell(i, 2).fill = fill
    total_row = 3 + len(STATUS_VALUES)
    meta.cell(total_row, 1, "جمع").font = Font(name="Tahoma", bold=True)
    meta.cell(total_row, 2, len(rows)).font = Font(name="Tahoma", bold=True)

    journal_title_row = total_row + 2
    journal_header_row = journal_title_row + 1
    meta.cell(journal_title_row, 1, "شمارش بر اساس ژورنال").font = Font(name="Tahoma", bold=True, size=12)
    meta.cell(journal_header_row, 1, "ژورنال").font = Font(name="Tahoma", bold=True)
    meta.cell(journal_header_row, 2, "تعداد").font = Font(name="Tahoma", bold=True)
    journal_counts = Counter(_norm(r.get("journal")) or "—" for r in rows)
    first_journal_row = journal_header_row + 1
    for i, (journal, n) in enumerate(sorted(journal_counts.items(), key=lambda x: (-x[1], x[0].lower())), first_journal_row):
        meta.cell(i, 1, journal).font = body_font
        meta.cell(i, 2, n).font = body_font
    journal_end = journal_header_row + len(journal_counts)

    task_row = journal_end + 2
    meta.cell(task_row, 1, f"تسک‌های اصلاح (مسئول = {CORRECTION_EXECUTOR})").font = Font(
        name="Tahoma", bold=True, size=12
    )
    ts = task_summary or {}
    meta.cell(task_row + 1, 1, "باز")
    meta.cell(task_row + 1, 2, ts.get("open", 0))
    meta.cell(task_row + 2, 1, "بسته")
    meta.cell(task_row + 2, 2, ts.get("closed", 0))
    meta.cell(task_row + 3, 1, "ایجاد در این اجرا")
    meta.cell(task_row + 3, 2, ts.get("created_this_run", 0))
    meta.cell(task_row + 5, 1, "ایجاد به‌ازای مسئول اصلاح").font = Font(name="Tahoma", bold=True)
    meta.cell(task_row + 6, 1, "مسئول")
    meta.cell(task_row + 6, 2, "تعداد تسک جدید")
    cbp = ts.get("created_by_performer") or {}
    for i, (who, n) in enumerate(sorted(cbp.items(), key=lambda x: (-x[1], x[0])), task_row + 7):
        meta.cell(i, 1, who).font = body_font
        meta.cell(i, 2, n).font = body_font
    open_by = Counter(
        _norm(r.get("correction_owner")) or CORRECTION_EXECUTOR
        for r in rows
        if r.get("correction_task_status") == "باز"
    )
    open_start = task_row + 7 + max(len(cbp), 0) + 2
    meta.cell(open_start, 1, "تسک باز به‌ازای مسئول").font = Font(name="Tahoma", bold=True)
    for i, (who, n) in enumerate(sorted(open_by.items(), key=lambda x: (-x[1], x[0])), open_start + 1):
        meta.cell(i, 1, who).font = body_font
        meta.cell(i, 2, n).font = body_font

    notes_start = open_start + max(len(open_by), 1) + 3
    meta.cell(notes_start, 1, "به‌روزرسانی")
    meta.cell(notes_start, 2, _now())
    meta.cell(notes_start + 1, 1, "مسیر خروجی")
    meta.cell(notes_start + 1, 2, "exports/articles/latest.xlsx")
    meta.cell(notes_start + 3, 1, "موارد در انتظار / قفل ممیزی / پورتال (#118)")
    meta.cell(notes_start + 3, 1).font = Font(name="Tahoma", bold=True)
    for i, note in enumerate(pending_notes or [], notes_start + 4):
        meta.cell(i, 1, note).alignment = wrap
    meta.column_dimensions["A"].width = 72
    meta.column_dimensions["B"].width = 18

    wb.save(path)
    return path


def write_rows_json(rows: list[dict], path: Path | None = None) -> Path:
    path = path or ROWS_JSON
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "updated": _now(),
        "count": len(rows),
        "status_counts": dict(Counter(r.get("article_status") for r in rows)),
        "journal_counts": dict(Counter(_norm(r.get("journal")) or "—" for r in rows)),
        "headers": HEADERS,
        "rows": [
            {
                "id": r.get("id"),
                "reg": r.get("reg"),
                "title": r.get("title"),
                "journal": r.get("journal"),
                "repo_url": r.get("repo_url"),
                **({"product_research_evidence_url": r["product_research_evidence_url"]}
                   if r.get("product_research_evidence_url") else {}),
                "trl": r.get("trl"),
                "trl_confidence": r.get("trl_confidence"),
                "trl_evidence": r.get("trl_evidence"),
                "data_status": r.get("data_status"),
                "data_evidence": r.get("data_evidence"),
                "article_status": r.get("article_status"),
                "journal_url": r.get("journal_url"),
                "performer": r.get("performer"),
                "original_performer": r.get("original_performer") or r.get("performer"),
                "correction_outcome": r.get("correction_outcome"),
                "portal_action_exact": r.get("portal_action_exact"),
                "remaining_gaps": r.get("remaining_gaps"),
                "next_action": r.get("next_action"),
                "action_owner_stage": r.get("action_owner_stage"),
                "last_status_change": r.get("last_status_change"),
                "evidence_id": r.get("evidence_id"),
                "handled": r.get("handled"),
                "correction_owner": r.get("correction_owner"),
                "correction_task_id": r.get("correction_task_id"),
                "correction_task_status": r.get("correction_task_status"),
                "correction_due": r.get("correction_due"),
                "decision_date": r.get("decision_date"),
                "decision_class": r.get("decision_class"),
                "decision_reason": r.get("decision_reason"),
                "gmail_decision_thread_id": r.get("gmail_decision_thread_id"),
                "gmail_transfer_thread_id": r.get("gmail_transfer_thread_id"),
                "transfer_recommended": r.get("transfer_recommended"),
                "transfer_recommendation_accepted": r.get("transfer_recommendation_accepted"),
                "followup_submission_id": r.get("followup_submission_id"),
                "followup_status": r.get("followup_status"),
                "followup_date": r.get("followup_date"),
                "linked_current_reg": r.get("linked_current_reg"),
                "sources": r.get("sources"),
                "pending": r.get("pending"),
            }
            for r in rows
        ],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def export_registry(
    *,
    portal_snapshot_path: Optional[Path] = None,
    portal_overlay_path: Optional[Path] = None,
    revive_queue_path: Optional[Path] = None,
    email_status_path: Optional[Path] = None,
    registration_path: Optional[Path] = None,
    export_dir: Path = EXPORT_DIR,
    write_json: bool = True,
    pending_notes: list[str] | None = None,
    sync_tasks: bool = True,
    audit_lock: bool = True,
) -> dict:
    rows = build_rows(
        portal_snapshot_path=portal_snapshot_path,
        portal_overlay_path=portal_overlay_path,
        revive_queue_path=revive_queue_path,
        email_status_path=email_status_path,
        registration_path=registration_path,
    )
    task_info: dict = {}
    if sync_tasks:
        from . import articles_correction_tasks as corr

        task_info = corr.sync_correction_tasks(rows, audit_lock=audit_lock)
        corr.apply_tasks_to_rows(rows, task_info.get("tasks"))
    export_dir.mkdir(parents=True, exist_ok=True)
    latest = export_dir / "latest.xlsx"
    notes = list(pending_notes or [])
    write_xlsx(rows, latest, pending_notes=notes, task_summary=task_info)
    json_path = None
    if write_json:
        json_path = write_rows_json(rows)
    counts = Counter(r.get("article_status") for r in rows)
    return {
        "updated": _now(),
        "count": len(rows),
        "status_counts": {k: counts.get(k, 0) for k in STATUS_VALUES},
        "journal_counts": dict(Counter(_norm(r.get("journal")) or "—" for r in rows)),
        "latest_xlsx": str(latest.relative_to(ROOT)),
        "rows_json": str(json_path.relative_to(ROOT)) if json_path else None,
        "export_dir": str(export_dir.relative_to(ROOT)),
        "correction_tasks": {
            k: task_info.get(k)
            for k in (
                "path",
                "count",
                "open",
                "closed",
                "created_this_run",
                "updated_this_run",
                "closed_this_run",
                "reopened_this_run",
                "created_by_performer",
                "worklist_synced",
                "platform_exports",
            )
        } if task_info else {},
    }


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description="Export Persian articles registry Excel")
    p.add_argument("--portal-snapshot", type=Path, default=None)
    p.add_argument("--portal-overlay", type=Path, default=None)
    p.add_argument("--revive-queue", type=Path, default=None)
    p.add_argument("--export-dir", type=Path, default=EXPORT_DIR)
    p.add_argument("--no-audit-lock", action="store_true")
    args = p.parse_args()
    info = export_registry(
        portal_snapshot_path=args.portal_snapshot,
        portal_overlay_path=args.portal_overlay,
        revive_queue_path=args.revive_queue,
        export_dir=args.export_dir,
        audit_lock=not args.no_audit_lock,
        pending_notes=[
            "audit_lock may still be ON — status files owned by audit worker until mutate approvals finish",
            "PC folder C:\\Users\\asus\\Documents\\companies\\petro pala toos\\AI\\products\\clones\\articles-products-dev\\ is not reachable from cloud; use exports/articles/ in repo",
            "Correction tasks: executed by AI agent (Cursor); original performer is historical only",
        ],
    )
    print(json.dumps(info, ensure_ascii=False, indent=2))
