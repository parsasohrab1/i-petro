#!/usr/bin/env python3
"""Daily cross-tab task digest and GitHub assignee notifications.

The repository is public: comments intentionally contain aggregate counts and task IDs only,
never manuscript titles, email addresses, private notes, phone numbers, or application details.
"""
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
OWNER, REPO = os.getenv("GITHUB_REPOSITORY", "parsasohrab1/i-petro").split("/", 1)
TOKEN = os.getenv("GITHUB_TOKEN", "")
ISSUE_NUMBER = int(os.getenv("TASK_MONITOR_ISSUE", "147"))
STATE_PATH = ROOT / "data" / "task_monitor_state.json"
OWNER_LOGIN = "parsasohrab1"
ASSIGNEE_MAP = {
    "u_3czIynzDj3Ni9EAS_R637g": "parsasohrab1",
    "u_narges_scholarship_01": "Parsel-Official",
}
NAME_MAP = {
    "پارسا بابایی": "parsasohrab1",
    "پارسا": "parsasohrab1",
    "نرگس": "Parsel-Official",
    "نرگس فراهانی": "Parsel-Official",
}
CLOSED_TASK_STATES = {"completed", "done", "closed", "cancelled", "canceled", "skipped", "withdrawn", "rejected", "not_proceeding"}
TODAY = date.today()


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def dict_values(value):
    if isinstance(value, dict):
        return list(value.values())
    if isinstance(value, list):
        return value
    return []


def read_tasks():
    payload = load_json(ROOT / "tasks_seed.json", {})
    return payload.get("tasks", []) if isinstance(payload, dict) else []


def task_category(task):
    typ = str(task.get("related_record_type") or "").lower()
    kind = str(task.get("kind") or "").lower()
    if typ == "paper" or kind in {"submit", "resubmit", "revision", "decision", "followup", "review"}:
        return "مقالات"
    if typ == "scholarship" or kind == "human_scholar":
        return "بورسیه"
    if typ in {"tender", "grant", "project"} or kind in {"project", "tender", "grant"}:
        return "پروژه‌ها"
    if typ == "investor":
        return "سرمایه‌گذاران"
    if typ == "event":
        return "رویدادها"
    if typ == "competition":
        return "مسابقات هوش مصنوعی"
    return "سایر وظایف"


def assignee_login(task):
    """Return a verified GitHub login; never silently assign unknown work to the owner."""
    uid = str(task.get("assignee") or "").strip()
    name = str(task.get("assignee_name") or "").strip()
    if uid in ASSIGNEE_MAP:
        return ASSIGNEE_MAP[uid]
    if name in NAME_MAP:
        return NAME_MAP[name]
    return "UNASSIGNED"


def owner_escalation_reason(task):
    """Explain why an item needs owner triage, without exposing its title or private data."""
    if assignee_login(task) != "UNASSIGNED":
        return ""
    category = task_category(task)
    if category == "مقالات":
        kind = str(task.get("kind") or "").lower()
        action = " ".join(str(task.get(k) or "") for k in ("title", "desc", "action", "required_action"))
        if any(word in action.lower() for word in ("اصلاح", "correction", "revision", "sent back", "sent_back")):
            return "مسئول اصلاح مقاله: مهرشاد؛ حساب/دسترسی قابل تطبیق نیست"
        if any(word in action.lower() for word in ("ثبت", "ارسال", "submission", "register")) or kind in {"submit", "resubmit", "registration"}:
            return "مسئول ثبت و پیگیری مقاله: امیر طاها؛ حساب/دسترسی قابل تطبیق نیست"
    return "مسئول یا شناسه دسترسی شناسایی نشد"


def due_date(task):
    raw = str(task.get("due") or task.get("deadline") or "").strip()[:10]
    try:
        return date.fromisoformat(raw)
    except ValueError:
        return None


def record_date(record, *keys):
    for key in keys:
        raw = str(record.get(key) or "").strip()[:10]
        if raw:
            try:
                return date.fromisoformat(raw)
            except ValueError:
                continue
    return None


def record_is_current(record, *date_keys):
    """Treat records with a passed deadline/end date as inactive even if status is stale."""
    relevant_date = record_date(record, *date_keys)
    return relevant_date is None or relevant_date >= TODAY


def record_is_expired(record, *date_keys, eligible_statuses=None):
    """Count only still-actionable records whose deadline/end date has passed."""
    status = str(record.get("status", "new")).lower()
    if status in CLOSED_TASK_STATES:
        return False
    if eligible_statuses is not None and status not in eligible_statuses:
        return False
    return status == "expired" or not record_is_current(record, *date_keys)


def article_report_age_hours(updated, now=None):
    if not updated:
        return None
    try:
        stamp = datetime.fromisoformat(str(updated).replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        now = now or datetime.now(timezone.utc)
        return max(0.0, round((now - stamp.astimezone(timezone.utc)).total_seconds() / 3600, 1))
    except (TypeError, ValueError):
        return None


def collect_report():
    tasks = read_tasks()
    open_tasks = [t for t in tasks if str(t.get("status", "pending")).lower() not in CLOSED_TASK_STATES]
    by_owner = Counter()
    by_tab = Counter()
    due_by_owner = defaultdict(list)
    overdue_by_owner = defaultdict(list)
    owner_escalations = []
    for task in open_tasks:
        login = assignee_login(task)
        tab = task_category(task)
        if login == "UNASSIGNED":
            login = OWNER_LOGIN
            owner_escalations.append({
                "id": str(task.get("id") or "task"),
                "category": tab,
                "reason": owner_escalation_reason(task),
            })
            by_owner[OWNER_LOGIN] += 1
        else:
            by_owner[login] += 1
        by_tab[tab] += 1
        due = due_date(task)
        if due:
            row = (due.isoformat(), str(task.get("id") or "task"))
            if due < TODAY:
                overdue_by_owner[login].append(row)
            elif due <= TODAY + timedelta(days=7):
                due_by_owner[login].append(row)

    tenders = load_json(ROOT / "data" / "tenders.json", {}).get("tenders", {})
    tender_rows = dict_values(tenders)
    active_statuses = {"new", "analysed", "partner_search", "bid_prep", "mou_negotiation", "proposal_drafting", "submitted"}
    domestic_all = [x for x in tender_rows if x.get("market") == "domestic"]
    international_all = [x for x in tender_rows if x.get("market", "international") == "international"]
    domestic = [x for x in domestic_all if x.get("status", "new") in active_statuses and record_is_current(x, "deadline")]
    international = [x for x in international_all if x.get("status", "new") in active_statuses and record_is_current(x, "deadline")]
    tenders_expired = sum(1 for x in tender_rows if record_is_expired(x, "deadline"))

    papers = load_json(ROOT / "papers_seed.json", [])
    if isinstance(papers, dict):
        papers = papers.get("papers", papers.get("submissions", []))
    paper_status = Counter(str(x.get("status") or "unset") for x in papers)
    scholarships = load_json(ROOT / "scholarships_seed.json", {}).get("scholarships", [])
    scholarship_due = []
    scholarships_expired = 0
    for item in scholarships:
        d = due_date(item)
        if d and d < TODAY:
            scholarships_expired += 1
        elif d and TODAY <= d <= TODAY + timedelta(days=30):
            scholarship_due.append((d.isoformat(), str(item.get("id") or "scholarship")))

    events = load_json(ROOT / "data" / "events.json", {}).get("events", {})
    event_rows = dict_values(events)
    active_events = [x for x in event_rows if x.get("status", "new") not in CLOSED_TASK_STATES and record_is_current(x, "end", "deadline", "start")]
    events_expired = sum(1 for x in event_rows if record_is_expired(x, "end", "deadline", "start"))
    ai_comps = load_json(ROOT / "data" / "ai_competitions_seed.json", {}).get("competitions", [])
    patent_payload = load_json(ROOT / "data" / "patent_competitions_seed.json", [])
    patent_comps = patent_payload.get("competitions", []) if isinstance(patent_payload, dict) else patent_payload
    all_comps = ai_comps + patent_comps
    open_comps = [x for x in all_comps if x.get("status") in {"open", "upcoming", "rolling"} and record_is_current(x, "deadline", "end")]
    competitions_expired = sum(
        1 for x in all_comps
        if record_is_expired(x, "deadline", "end", eligible_statuses={"open", "upcoming", "rolling"})
    )

    investors = load_json(ROOT / "data" / "investors.json", {}).get("investors", {})
    investor_rows = dict_values(investors)
    active_investors = [x for x in investor_rows if x.get("status", "new") not in CLOSED_TASK_STATES]
    leads = load_json(ROOT / "data" / "leads.json", {}).get("leads", {})
    lead_rows = dict_values(leads)
    active_leads = [x for x in lead_rows if x.get("status", "new") not in CLOSED_TASK_STATES]

    article_worklist = load_json(ROOT / "data" / "articles_worklist.json", [])
    if isinstance(article_worklist, dict):
        article_worklist = dict_values(article_worklist)
    article_report = load_json(ROOT / "data" / "articles_daily_report.json", {})
    article_public_status = load_json(ROOT / "data" / "articles_public_status.json", {})
    article_open = len([x for x in article_worklist if isinstance(x, dict) and str(x.get("status", "todo")).lower() not in CLOSED_TASK_STATES])
    article_updated = article_public_status.get("report_updated_at") or article_report.get("updated", "")
    article_tracker_run_at = article_public_status.get("tracker_run_at", "")
    article_report_age = article_report_age_hours(article_updated)
    article_tracker_age = article_report_age_hours(article_tracker_run_at)
    article_stale = (
        article_tracker_age is None or article_tracker_age > 36
        or article_report_age is None or article_report_age > 36
    )

    return {
        "task_total": len(tasks), "task_open": len(open_tasks),
        "tasks_due_7d": sum(len(rows) for rows in due_by_owner.values()),
        "tasks_overdue": sum(len(rows) for rows in overdue_by_owner.values()),
        "by_owner": dict(by_owner), "by_tab": dict(by_tab),
        "due_by_owner": dict(due_by_owner), "overdue_by_owner": dict(overdue_by_owner),
        "owner_escalations": owner_escalations,
        "tenders_total": len(tender_rows), "domestic_projects": len(domestic), "international_projects": len(international),
        "tenders_expired": tenders_expired,
        "papers_total": len(papers), "papers_status": dict(paper_status),
        "scholarships_total": len(scholarships), "scholarships_active": len(scholarships) - scholarships_expired, "scholarships_due_30d": len(scholarship_due),
        "scholarships_expired": scholarships_expired,
        "events_total": len(event_rows), "events_active": len(active_events), "events_expired": events_expired,
        "competitions_total": len(all_comps), "competitions_active": len(open_comps), "competitions_expired": competitions_expired,
        "investors_total": len(investor_rows), "investors_active": len(active_investors),
        "web_leads_total": len(lead_rows), "web_leads_active": len(active_leads),
        "articles_worklist_open": article_open,
        "article_report_updated": article_updated,
        "article_report_age_hours": article_report_age,
        "article_tracker_run_at": article_tracker_run_at,
        "article_tracker_age_hours": article_tracker_age,
        "article_report_stale": article_stale,
    }


def api(method, path, payload=None):
    if not TOKEN:
        raise RuntimeError("GITHUB_TOKEN is required for assignee notifications.")
    url = f"https://api.github.com/repos/{OWNER}/{REPO}{path}"
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = Request(url, data=body, method=method, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {TOKEN}",
        "X-GitHub-Api-Version": "2022-11-28",
        "Content-Type": "application/json",
        "User-Agent": "i-petro-daily-task-monitor",
    })
    try:
        with urlopen(req, timeout=30) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"GitHub API {method} {path}: HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"GitHub API connection failed: {exc}") from exc


OWNER_TRIAGE_MARKER = "<!-- ipetro-owner-triage:v1 -->"
TRUSTED_MONITOR_AUTHORS = {OWNER_LOGIN, "github-actions[bot]"}


def paginated(path):
    """Read all pages so an older canonical issue or digest is not missed."""
    page = 1
    delimiter = "&" if "?" in path else "?"
    while True:
        items = api("GET", f"{path}{delimiter}per_page=100&page={page}")
        if not isinstance(items, list):
            raise RuntimeError("Unexpected GitHub list response")
        yield from items
        if len(items) < 100:
            break
        page += 1


def digest_marker(day):
    return f"<!-- ipetro-daily-digest:v1:{day} -->"


def find_daily_digest(comments, day):
    """Trust the exact generated marker, or the legacy generated heading, from known authors."""
    legacy = f"## گزارش پایش روزانه i-Petro — {day}"
    for item in comments:
        if (item.get("user") or {}).get("login") not in TRUSTED_MONITOR_AUTHORS:
            continue
        first = (item.get("body") or "").splitlines()[:1]
        if first in ([digest_marker(day)], [legacy]):
            return item
    return None


def find_owner_escalation_issue(issues, title):
    """Reuse the newest verified owner/bot issue; public titles alone are not trusted."""
    matches = []
    for item in issues or []:
        if item.get("title") != title or item.get("pull_request"):
            continue
        author = (item.get("user") or {}).get("login")
        assignees = {x.get("login") for x in item.get("assignees", []) if isinstance(x, dict)}
        body = item.get("body") or ""
        if author in TRUSTED_MONITOR_AUTHORS and OWNER_LOGIN in assignees and body.startswith(OWNER_TRIAGE_MARKER + "\n"):
            matches.append(item)
    return max(matches, key=lambda x: x.get("number", 0), default=None)


def ensure_owner_escalation_issue(report):
    """Create/update one owner-assigned GitHub task for unresolved task routing."""
    escalations = report.get("owner_escalations", [])
    if not escalations:
        return None
    title = "[i-Petro Owner Triage] Unresolved task assignments"
    open_issues = paginated("/issues?state=open")
    existing = find_owner_escalation_issue(open_issues, title)
    rows = [
        OWNER_TRIAGE_MARKER,
        "موارد زیر مسئول یا شناسه دسترسی قابل تطبیق ندارند و نیازمند تعیین تکلیف مالک هستند.",
        "",
        "| شناسه تسک | بخش | اقدام پیشنهادی |",
        "|---|---|---|",
    ]
    for item in sorted(escalations[:100], key=lambda x: x["id"]):
        rows.append(f"| {item['id']} | {item['category']} | {item['reason']} |")
    rows += ["", "قاعده مقالات: اصلاح با مهرشاد؛ ثبت و پیگیری با امیر طاها. اگر حساب/دسترسی قابل تطبیق نیست، مالک باید مسئول را تعیین یا دسترسی را اصلاح کند."]
    body = "\n".join(rows)
    if existing:
        old_lines = (existing.get("body") or "").splitlines()
        new_rows = rows[5:-2]
        old_rows = [line for line in old_lines[5:] if line.startswith("| ")]
        if sorted(old_rows) != sorted(new_rows):
            # Replace only the generated table, leaving any other owner notes intact.
            if old_lines[:5] != rows[:5] or old_lines[5:5 + len(old_rows)] != old_rows:
                raise RuntimeError("Unexpected owner triage body layout; manual review required")
            revised = "\n".join(old_lines[:5] + new_rows + old_lines[5 + len(old_rows):])
            api("PATCH", f"/issues/{existing['number']}", {"body": revised})
        return existing["number"]
    created = api("POST", "/issues", {
        "title": title,
        "body": body,
        "assignees": [OWNER_LOGIN],
    })
    return created.get("number")


def write_automation_status(report):
    """Persist a public-safe, aggregate-only health snapshot (no titles, emails, or task IDs)."""
    status = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "timezone": "UTC",
        "overall": "warning" if (report.get("article_report_stale") or report.get("tenders_expired", 0) or report.get("scholarships_expired", 0) or report.get("events_expired", 0) or report.get("competitions_expired", 0)) else "ok",
        "tasks": {
            "total": report["task_total"],
            "open": report["task_open"],
            "due_7d": report.get("tasks_due_7d", 0),
            "overdue": report.get("tasks_overdue", 0),
            "by_tab": report["by_tab"],
            "by_owner": report["by_owner"],
        },
        "coverage": {
            "articles": {"records": report["papers_total"], "worklist_open": report["articles_worklist_open"], "report_updated": report["article_report_updated"], "report_age_hours": report["article_report_age_hours"], "tracker_run_at": report["article_tracker_run_at"], "tracker_age_hours": report["article_tracker_age_hours"], "stale": report["article_report_stale"]},
            "scholarships": {"records": report["scholarships_total"], "active_or_rolling": report["scholarships_active"], "due_30d": report["scholarships_due_30d"], "expired": report["scholarships_expired"]},
            "iran_projects": {"records": report["tenders_total"], "active": report["domestic_projects"], "expired_or_overdue": report["tenders_expired"]},
            "international_projects": {"active": report["international_projects"]},
            "events": {"records": report["events_total"], "active": report["events_active"], "expired_or_ended": report["events_expired"]},
            "competitions": {"records": report["competitions_total"], "active": report["competitions_active"], "expired_or_closed_deadline": report["competitions_expired"]},
            "investors": {"records": report["investors_total"], "active": report["investors_active"]},
            "web_design_seo": {"records": report["web_leads_total"], "active": report["web_leads_active"]},
        },
        "notes": [
            "Counts are derived from repository seed/data files; they do not prove external websites or portals were freshly crawled.",
            "Raw article report and private application details are intentionally excluded from this public snapshot.",
            "Warning status also flags expired seed records that were excluded from active opportunity counts.",
        ],
    }
    target = ROOT / "data" / "automation_status.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return status


def render_comment(report):
    mentions = []
    if report["by_owner"].get("Parsel-Official", 0):
        mentions.append("@Parsel-Official")
    if report["by_owner"].get(OWNER_LOGIN, 0) or not mentions:
        mentions.append("@parsasohrab1")
    lines = [
        digest_marker(TODAY.isoformat()),
        f"## گزارش پایش روزانه i-Petro — {TODAY.isoformat()}",
        "",
        "**مسئولان پیگیری:** " + " · ".join(mentions),
        "",
        "### وضعیت وظایف ثبت‌شده",
        f"- کل تسک‌ها: **{report['task_total']}**",
        f"- تسک‌های باز: **{report['task_open']}**",
    ]
    for tab in ("مقالات", "بورسیه", "پروژه‌ها", "رویدادها", "سرمایه‌گذاران", "سایر وظایف"):
        if report["by_tab"].get(tab):
            lines.append(f"- {tab}: {report['by_tab'][tab]} تسک باز")
    lines += [
        "",
        "### پایش همه تب‌ها",
        f"- ثبت/ارسال مقاله: {report['papers_total']} رکورد مقاله؛ {report['articles_worklist_open']} مورد باز در worklist",
        f"- آخرین اجرای ردیاب مقالات: {report['article_tracker_run_at'] or 'ثبت‌نشده'}؛ آخرین داده گزارش: {report['article_report_updated'] or 'بدون تاریخ'} — " + ("هشدار: قدیمی/ناموجود" if report["article_report_stale"] else f"{report['article_tracker_age_hours']} ساعت از اجرا"),
        f"- بورسیه: {report['scholarships_total']} فرصت؛ {report['scholarships_active']} فعال/بدون مهلت منقضی؛ {report['scholarships_due_30d']} مهلت در ۳۰ روز آینده؛ {report['scholarships_expired']} منقضی",
        f"- پروژه‌های ایرانی: {report['domestic_projects']} فرصت فعال؛ {report['tenders_expired']} منقضی",
        f"- پروژه‌های بین‌المللی: {report['international_projects']} فرصت فعال",
        f"- رویدادها: {report['events_active']} از {report['events_total']} فعال؛ {report['events_expired']} پایان‌یافته؛ مسابقات/هکاتون‌ها: {report['competitions_active']} از {report['competitions_total']} فعال/آتی",
        f"- سرمایه‌گذاران/شتاب‌دهنده‌ها: {report['investors_active']} رکورد فعال",
        f"- طراحی سایت و SEO: {report['web_leads_active']} سرنخ فعال",
        "",
        "### موارد ارجاع‌شده به مالک برای تعیین تکلیف",
    ]
    escalations = report.get("owner_escalations", [])
    if escalations:
        lines.append(f"- **{len(escalations)}** تسک فاقد شناسه مسئول قابل تطبیق؛ پیگیری مالک: @parsasohrab1")
        for item in escalations[:30]:
            lines.append(f"  - {item['id']} ({item['category']}): {item['reason']}")
    else:
        lines.append("- مورد بدون مسئول شناسایی نشد.")
    lines += ["", "### سررسید و تأخیر"]
    found_due = False
    for login in sorted(set(report["by_owner"]) | set(report["due_by_owner"]) | set(report["overdue_by_owner"])):
        overdue = report["overdue_by_owner"].get(login, [])
        due = report["due_by_owner"].get(login, [])
        if overdue or due:
            found_due = True
            lines.append(f"- @{login}: {len(overdue)} معوق، {len(due)} سررسید طی ۷ روز آینده")
            for when, task_id in sorted(overdue + due)[:8]:
                lines.append(f"  - {task_id} — {when}")
    if not found_due:
        lines.append("- در تسک‌های دارای تاریخ، سررسید/تأخیر ثبت‌شده‌ای برای ۷ روز آینده پیدا نشد.")
    lines += [
        "",
        "> این گزارش فقط پایش و اعلان است. ارسال مقاله/درخواست بورسیه، ثبت‌نام، پرداخت یا تعهد قراردادی بدون تأیید انسانی انجام نمی‌شود.",
        "> در مخزن عمومی، عنوان و جزئیات خصوصی تسک‌ها عمداً در اعلان تکرار نمی‌شود.",
    ]
    return "\n".join(lines)


def restore_notification_state(saved_path):
    """Preserve the newest successful watermark across generated snapshot retry resets."""
    saved = load_json(Path(saved_path), {})
    current = load_json(STATE_PATH, {})
    if saved.get("last_notification_date", "") > current.get("last_notification_date", ""):
        STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        STATE_PATH.write_text(json.dumps({**current, **saved}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        # A recovered comment carries no report snapshot; do not retain an older report.
        if "last_report" not in saved and "last_report" in current:
            current.update(saved)
            current.pop("last_report", None)
            STATE_PATH.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    report = collect_report()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if os.getenv("TASK_MONITOR_DRY_RUN") == "1":
        print(render_comment(report))
        return
    if os.getenv("TASK_MONITOR_STATUS_ONLY") == "1":
        saved = os.getenv("TASK_MONITOR_SAVED_STATE")
        if saved:
            restore_notification_state(saved)
        write_automation_status(report)
        print("Status-only mode: snapshot refreshed; no notifications or issues were changed.")
        return
    write_automation_status(report)
    state = load_json(STATE_PATH, {})
    today = TODAY.isoformat()
    owner_issue = ensure_owner_escalation_issue(report)
    if owner_issue:
        print(f"Owner triage task is open/updated: issue #{owner_issue}")
    if state.get("last_notification_date", "") >= today:
        print("Notification already sent today; skipping duplicate GitHub comment.")
        return
    existing = find_daily_digest(paginated(f"/issues/{ISSUE_NUMBER}/comments"), today)
    if existing:
        print("Verified existing daily digest; recovering notification watermark.")
        state.pop("last_report", None)  # today's report is not necessarily the posted report
        posted = existing
    else:
        posted = api("POST", f"/issues/{ISSUE_NUMBER}/comments", {"body": render_comment(report)})
        state["last_report"] = {
            "task_open": report["task_open"],
            "by_owner": report["by_owner"],
            "by_tab": report["by_tab"],
            "article_report_stale": report["article_report_stale"],
            "article_report_updated": report["article_report_updated"],
            "events_expired": report["events_expired"],
            "tenders_expired": report["tenders_expired"],
        }
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    state.update({
        "last_notification_date": today,
        "last_notification_at": posted.get("created_at") or datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Daily digest verified on issue #{ISSUE_NUMBER}.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"::error::{exc}", file=sys.stderr)
        raise
