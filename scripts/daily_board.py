"""Run the standing dashboard refreshes and record them in settings/daily_board.

The BPMS tab «تسک روزانه» reads that one document. Listing fields of new or changed
tenders and upcoming events are merged into PostgreSQL; team-owned fields (status
history, analysis, assignment) are left in place. Expiry is the one pipeline status
that overrides an open tender.
"""
import os
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from psycopg.types.json import Jsonb

from agent import events, investors, leads, papers, partners, scholarships, store
from agent.analyst import llm_available
from agent.pipeline import run
from server import db, rules

LISTING = ("title", "description", "deadline", "deadline_fa", "url", "buyer", "country", "days_left",
           "keyword_score", "domains", "facts", "market", "sector", "line", "source", "notice_type", "setad_number")
EVENT_FIELDS = ("name", "name_fa", "region", "country", "city", "start", "end", "date_fa", "date_status",
                "usual_period_fa", "categories", "type", "why_fa", "participation_fa", "url", "source")


def doc_id(raw):
    s = re.sub(r"[^A-Za-z0-9_.:\-]", "_", str(raw))[:200]
    return s or "x"


def put(c, path, data):
    rules.split(path)
    c.execute(
        "INSERT INTO docs (path, parent, id, data, updated_by) VALUES (%s, %s, %s, %s, %s) "
        "ON CONFLICT (path) DO UPDATE SET data = EXCLUDED.data, updated = now(), updated_by = EXCLUDED.updated_by",
        (path, rules.parent_of(path), path.split("/")[-1], Jsonb(data), "daily"),
    )


def load_doc(c, path):
    row = c.execute("SELECT data FROM docs WHERE path = %s", (path,)).fetchone()
    return dict(row[0]) if row and row[0] else None


def sync_tenders(c, state):
    inserted = updated = expired = 0
    for t in state["tenders"].values():
        path = f"market/data/tenders/{doc_id(t['id'])}"
        old = load_doc(c, path)
        if old is None:
            if t.get("status") not in store.ACTIVE:
                continue
            data = {k: t.get(k) for k in LISTING if t.get(k) not in (None, "")}
            data["status"] = t.get("status") or "new"
            put(c, path, data)
            inserted += 1
            continue
        changed = False
        for k in LISTING:
            v = t.get(k)
            if v not in (None, "") and old.get(k) != v:
                old[k] = v
                changed = True
        if t.get("status") == "expired" and old.get("status") in store.ACTIVE:
            old["status"] = "expired"
            changed = True
            expired += 1
        if changed:
            put(c, path, old)
            updated += 1
    return inserted, updated, expired


def sync_events(c, ev_state):
    inserted = updated = 0
    for e in ev_state["events"].values():
        if not events.is_upcoming(e):
            continue
        path = f"market/data/events/{doc_id(e.get('id') or e.get('name'))}"
        old = load_doc(c, path)
        if old is None:
            data = {k: e.get(k) for k in EVENT_FIELDS if e.get(k) not in (None, "")}
            data["status"] = e.get("status") or "new"
            put(c, path, data)
            inserted += 1
            continue
        changed = False
        for k in ("start", "end", "date_fa", "date_status", "url", "name_fa"):
            v = e.get(k)
            if v not in (None, "") and old.get(k) != v:
                old[k] = v
                changed = True
        if changed:
            put(c, path, old)
            updated += 1
    return inserted, updated


def job(jid, title, period, status, detail):
    return {"id": jid, "title": title, "period": period, "status": status, "detail": detail, "at": store.now()}


def build_jobs(state, info, llm, tender_sync, event_sync):
    tenders = list(state["tenders"].values())
    active = [t for t in tenders if t.get("status") in store.ACTIVE]
    new_ids = set(info.get("new_ids") or [])
    def bucket(pred):
        rows = [t for t in active if pred(t)]
        fresh = sum(1 for t in rows if t.get("id") in new_ids)
        return len(rows), fresh
    ir_n, ir_new = bucket(lambda t: t.get("market") == "domestic" and t.get("line") != "web")
    os_n, os_new = bucket(lambda t: (t.get("market") or "international") == "international" and t.get("line") != "web")
    web_n, web_new = bucket(lambda t: t.get("line") == "web")
    ins, upd, exp = tender_sync
    base = f"در پایگاه: {ins} مورد تازه، {upd} مورد به‌روز، {exp} مورد منقضی."
    ev = ev_state_counts()
    ein, eup = event_sync
    ev_detail = f"{ev} رویداد پیشِ رو. در پایگاه: {ein} تازه، {eup} تاریخ به‌روز."
    if not llm:
        ev_detail += " جست‌وجوی وب انجام نشد؛ کلید Claude روی این رایانه نیست."
    elif info.get("events_added"):
        ev_detail += f" {info['events_added']} رویداد از جست‌وجو اضافه شد."
    sch_n = len(scholarships.load().get("scholarships", {}))
    sch_detail = f"{sch_n} بورسیه در فهرست."
    if llm and info.get("scholarships_added"):
        sch_detail += f" {info['scholarships_added']} مورد تازه."
    elif not llm:
        sch_detail += " جست‌وجوی وب انجام نشد؛ فهرست موجود حفظ شد."
    inv_n = len(investors.load().get("investors", {}))
    inv_detail = f"{inv_n} سرمایه‌گذار در فهرست."
    if llm and info.get("investors_added"):
        inv_detail += f" {info['investors_added']} مورد تازه."
    elif not llm:
        inv_detail += " به‌روزرسانی وب هفتگی است و این دور بدون Claude ماند."
    pt_n = len(partners.load().get("companies", {}))
    drafts = len(info.get("partner_drafts") or [])
    pt_detail = f"{pt_n} شرکت شریک در فهرست."
    if drafts:
        pt_detail += f" {drafts} پیش‌نویس این دور ساخته شد."
    elif not llm:
        pt_detail += " جست‌وجوی شریک این دور انجام نشد."
    lead_n = sum(1 for x in leads.load().get("leads", {}).values() if x.get("status") != "do_not_call")
    lead_detail = f"{lead_n} سرنخ قابل تماس."
    if info.get("leads_added"):
        lead_detail += f" {info['leads_added']} مورد تازه."
    return [
        job("iran", "پروژه‌های هوش مصنوعی ایران", "روزانه", "ok", f"{ir_n} فرصت باز، {ir_new} تازه‌ی امروز. {base}"),
        job("overseas", "پروژه‌های بین‌المللی", "روزانه", "ok", f"{os_n} فرصت باز، {os_new} تازه‌ی امروز. {base}"),
        job("web", "طراحی سایت و سئو", "روزانه", "ok", f"{web_n} درخواست باز، {web_new} تازه‌ی امروز. {base}"),
        job("events", "رویدادهای هوش مصنوعی", "روزانه", "ok" if llm else "partial", ev_detail),
        job("scholar", "بورسیه‌ی فول‌فاند", "روزانه", "ok" if llm else "partial", sch_detail),
        job("investors", "سرمایه‌گذاران و شتاب‌دهنده‌ها", "هفتگی", "ok" if llm else "skipped", inv_detail),
        job("partners", "شرکای کشورهای ستاره‌دار", "هفتگی", "ok" if llm else "skipped", pt_detail),
        job("leads", "تولیدکنندگان بدون سایت", "هفتگی", "ok", lead_detail),
        job("articles", "به‌روزرسانی وضعیت مقالات از ایمیل", "روزانه", "ok",
            "ایمیل ژورنال خوانده شود. هر رد یا پیشنهاد جابه‌جایی که هنوز در ژورنال تازه ثبت نشده، به‌صورت تسک برای پارسا بابایی باز شود و همان فهرست برای او ایمیل شود."),
    ]


def ev_state_counts():
    ev = events.load()
    return sum(1 for e in ev["events"].values() if events.is_upcoming(e))


def main():
    if not os.environ.get("DATABASE_URL"):
        sys.exit("DATABASE_URL is not set")
    llm = llm_available()
    log_note = "جست‌وجوی وب Claude روشن بود." if llm else "کلید Claude نیست؛ جمع‌آوری مناقصه و سرنخ انجام شد و فهرست‌های موجود حفظ شدند. اگر ستاد یا Find a Tender از این شبکه پاسخ ندهد، همان منبع صفر می‌ماند و بقیه نوشته می‌شود."
    info = {}
    error = ""
    try:
        info = run(use_llm=llm, use_mail=False, send_notification=False) or {}
    except Exception as exc:
        error = str(exc)
        print(f"daily run failed: {exc}")
    state = store.load()
    db.init_schema()
    with db.pool().connection() as c:
        tender_sync = sync_tenders(c, state)
        event_sync = sync_events(c, events.load())
        if error:
            jobs = [job(i, t, p, "failed", error) for i, t, p in (
                ("iran", "پروژه‌های هوش مصنوعی ایران", "روزانه"),
                ("overseas", "پروژه‌های بین‌المللی", "روزانه"),
                ("web", "طراحی سایت و سئو", "روزانه"),
                ("events", "رویدادهای هوش مصنوعی", "روزانه"),
                ("scholar", "بورسیه‌ی فول‌فاند", "روزانه"),
                ("investors", "سرمایه‌گذاران و شتاب‌دهنده‌ها", "هفتگی"),
                ("partners", "شرکای کشورهای ستاره‌دار", "هفتگی"),
                ("leads", "تولیدکنندگان بدون سایت", "هفتگی"),
                ("articles", "به‌روزرسانی وضعیت مقالات از ایمیل", "روزانه"),
            )]
        else:
            jobs = build_jobs(state, info, llm, tender_sync, event_sync)
        papers_n = len(papers.load().get("calls") or [])
        board = {
            "at": store.now(),
            "day": date.today().isoformat(),
            "llm": llm,
            "note": log_note + (f" فراخوان مقاله در فهرست: {papers_n}." if papers_n else ""),
            "jobs": jobs,
        }
        put(c, "settings/daily_board", board)
    db.close()
    ok = sum(1 for j in jobs if j["status"] == "ok")
    print(f"daily board written: {ok} ok / {len(jobs)} jobs")


if __name__ == "__main__":
    main()
