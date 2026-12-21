"""Unit tests for the daily rejected-article tracker (no network, no secrets)."""
import json
from pathlib import Path

import pytest

from agent import articles_credentials as creds
from agent import articles_daily as daily
from agent import articles_remediate as remediate


def test_guess_reg_patterns():
    assert daily._guess_reg("EGYR-D-26-05441 confirmation") == "EGYR-D-26-05441"
    assert daily._guess_reg("Receipt HYDROL90741") == "HYDROL90741"
    assert daily._guess_reg("ID amiajnl-2026-021633 returned") == "amiajnl-2026-021633"


def test_gmail_query_has_no_date_window():
    q = daily.gmail_query_for_reg("JMADE-D-26-08860")
    assert "JMADE-D-26-08860" in q
    assert "newer_than" not in q
    assert "after:" not in q
    assert "before:" not in q


def test_rfc2822_dates_sort_after_iso():
    older = daily._date_key("Fri, 01 Dec 2023 10:00:00 +0000")
    newer = daily._date_key("2024-06-15")
    assert older < newer
    assert daily._msg_date({"date": "Mon, 12 Dec 2026 08:00:00 +0000"}) == "2026-12-12"


def test_reason_map_queues_empty_status_rejects():
    jobs = remediate.collect_jobs(
        {"queue": []},
        {
            "items": [
                {
                    "product_folder": "leakgraph-battledim-alarms",
                    "reg": "ESWA-D-26-47625",
                    "verbatim": "insufficient novelty",
                    "remediation_themes": ["novelty"],
                },
                {
                    "product_folder": "hydrogate-streamflow-gating",
                    "status": "remediated_ms_ready",
                    "verbatim": "done already",
                },
            ]
        },
    )
    ids = {j["article_id"] for j in jobs}
    assert "leakgraph-battledim-alarms" in ids
    assert "hydrogate-streamflow-gating" not in ids


def test_normalize_audit_revive_queue():
    items = daily.normalize_audit_revive_items({
        "revive_queue": [
            {
                "id": "controltune",
                "revive_path": "change_journal",
                "suggested_journal": "Journal of Process Control",
                "reject_reason": "wrong venue",
            },
            {
                "id": "ipind",
                "revive_path": "technical_upgrade_then_change_journal",
                "suggested_journal": "International Journal of Pharmaceutics",
                "reject_reason": "originality / incremental",
                "product": "ipind-upload",
            },
            {
                "id": "gridguard",
                "revive_path": "change_journal_plus_technical_upgrade",
                "suggested_journal": "IJEPES",
                "reject_reason": "EPSR out-of-interest",
            },
            {
                "id": "uavguard",
                "revive_path": "none_monitor",
            },
            {
                "id": "hqca-jmgm",
                "revive_path": "complete_portal_then_monitor",
            },
            {
                "id": "fuel-incomplete-duplicate",
                "revive_path": "portal_cleanup",
            },
            {
                "id": "npp-anucene-prior",
                "revive_path": "merged_into_npp-hmi",
            },
        ]
    })
    by_id = {i["id"]: i for i in items}
    assert by_id["controltune"]["revival_path"] == "journal_change"
    assert by_id["controltune"]["track_mode"] == "revive"
    assert by_id["ipind"]["revival_path"] == "journal_change"  # then IJP after TRL5
    assert by_id["gridguard"]["revival_path"] == "journal_change"
    assert by_id["uavguard"]["track_mode"] == "monitor"
    assert by_id["npp-anucene-prior"]["track_mode"] == "monitor"
    assert by_id["hqca-jmgm"]["track_mode"] == "portal_action"
    assert by_id["fuel-incomplete-duplicate"]["track_mode"] == "portal_action"
    force = daily.active_revive_force_items(items)
    assert {i["id"] for i in force} == {"controltune", "ipind", "gridguard"}
    job = remediate.build_job(by_id["ipind"], reason="force_trl5")
    assert job["revival_path"]["suggested_journal"]
    assert job["revival_path"]["also_trl5"] is True
    assert "TRL5" in job["revival_path"]["label_fa"] or "دانش فنی" in job["revival_path"]["label_fa"]


def test_classify_email_reject_and_receipt():
    stage, bucket, _ = daily.classify_email({"subject": "Decision on submission – rejected"})
    assert stage == "rejected" and bucket == "todo"
    stage, bucket, _ = daily.classify_email({"subject": "Your manuscript has not been accepted for review"})
    assert stage == "rejected" and bucket == "todo"
    stage, bucket, _ = daily.classify_email({"subject": "Confirming your submission to Energy Reports"})
    assert stage == "review" and bucket == "done"


def test_classify_revival_paths():
    sci = remediate.classify_revival_path(
        {"reject_reason": "insufficient novelty and originality", "host": "IJ Pharmaceutics"}
    )
    assert sci["kind"] == "scientific_upgrade_trl5"
    assert "TRL5" in sci["label_fa"] or "trl5" in sci["label_fa"].lower() or "دانش فنی" in sci["label_fa"]

    jc = remediate.classify_revival_path(
        {"reject_reason": "does not fit journal scope", "suggested_journal": "Electric Power Systems Research"}
    )
    assert jc["kind"] == "journal_change"
    assert jc["suggested_journal"]


def test_credential_request_never_includes_password():
    req = creds.CredentialRequest("egyr", "https://www.editorialmanager.com/egyr/", "blocked").to_public_dict()
    assert "password" not in req
    assert "PASSWORD" in req["env_password"]


def test_forbidden_action_requires_confirmation():
    with pytest.raises(PermissionError):
        creds.assert_action_allowed("submit", user_confirmed=False)
    creds.assert_action_allowed("submit", user_confirmed=True)


def test_refuses_audit_owned_writes(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    email = data / "articles_email_status.json"
    monkeypatch.setattr(daily, "EMAIL_STATUS", email)
    monkeypatch.setattr(daily, "AUDIT_OWNED_PATHS", frozenset({email.resolve()}))
    with pytest.raises(PermissionError):
        daily._save(email, {"evidence": []})


def test_ingest_goes_to_overlay_not_email_status(tmp_path, monkeypatch):
    export = tmp_path / "gmail.json"
    export.write_text(json.dumps({
        "messages": [
            {
                "id": "m1",
                "subject": "EGYR-D-26-05499 - Confirming your submission to Energy Reports",
                "from": "em@editorialmanager.com",
                "date": "2026-12-11",
                "snippet": "Thank you for your submission",
            },
            {
                "id": "m2",
                "subject": "Decision on submission XYZ-D-26-00001 – rejected",
                "from": "em@editorialmanager.com",
                "date": "2026-12-11",
                "reg": "XYZ-D-26-00001",
                "snippet": "We regret insufficient novelty for this journal",
                "body": "Reason for this decision: insufficient novelty and originality for the specialist audience.",
            },
        ]
    }), encoding="utf-8")

    data = tmp_path / "data"
    data.mkdir()
    worklist = {
        "queue": [
            {
                "id": "sample",
                "reg": "XYZ-D-26-00001",
                "status": "registered",
                "action": "already_submitted_do_not_resubmit",
                "product": "demo",
                "portal": "https://example.com/portal",
            },
            {
                "id": "need-fix",
                "status": "pending_register",
                "action": "update_content_from_product_repo_then_new_submission",
                "product": "pgx-panel-equity",
            },
        ]
    }
    email_path = data / "articles_email_status.json"
    work_path = data / "articles_worklist.json"
    email_path.write_text(json.dumps({"email": daily.GMAIL_ACCOUNT, "evidence": []}), encoding="utf-8")
    work_path.write_text(json.dumps(worklist), encoding="utf-8")
    (data / "articles_registration_status.json").write_text(json.dumps({"registered": []}), encoding="utf-8")
    (data / "articles_reject_audit.json").write_text(json.dumps({"ready": []}), encoding="utf-8")
    (data / "articles_reject_reason_map.json").write_text(json.dumps({"items": []}), encoding="utf-8")
    (data / "articles_daily_state.json").write_text(json.dumps({"credential_requests": []}), encoding="utf-8")
    (data / "articles_product_repo_map.json").write_text(json.dumps({
        "by_product_key": {},
        "by_folder": {"pgx-panel-equity": {"repo_url": "https://github.com/parsasohrab1/barekat-Genomics"}},
        "manuscripts_repo": "https://github.com/parsasohrab1/articles-manuscripts",
    }), encoding="utf-8")
    (data / "articles_reject_remediation_policy.json").write_text(json.dumps({"required_steps": [], "never": []}), encoding="utf-8")

    articles_md = tmp_path / "ARTICLES.md"
    articles_md.write_text("# Articles\n", encoding="utf-8")

    monkeypatch.setattr(daily, "DATA_DIR", data)
    monkeypatch.setattr(daily, "WORKLIST", work_path)
    monkeypatch.setattr(daily, "EMAIL_STATUS", email_path)
    monkeypatch.setattr(daily, "REG_STATUS", data / "articles_registration_status.json")
    monkeypatch.setattr(daily, "REJECT_AUDIT", data / "articles_reject_audit.json")
    monkeypatch.setattr(daily, "REASON_MAP", data / "articles_reject_reason_map.json")
    monkeypatch.setattr(daily, "DAILY_STATE", data / "articles_daily_state.json")
    monkeypatch.setattr(daily, "DAILY_REPORT", data / "articles_daily_report.json")
    monkeypatch.setattr(daily, "FORCE_QUEUE", data / "articles_tracker_force_queue.json")
    monkeypatch.setattr(daily, "GMAIL_OVERLAY", data / "articles_tracker_gmail_overlay.json")
    monkeypatch.setattr(daily, "REVIVAL_QUEUE", data / "articles_tracker_revival_queue.json")
    monkeypatch.setattr(daily, "ARTICLES_MD", articles_md)
    monkeypatch.setattr(daily, "AUDIT_OWNED_PATHS", frozenset({
        work_path.resolve(), email_path.resolve(),
        (data / "articles_registration_status.json").resolve(), articles_md.resolve(),
    }))
    monkeypatch.setattr(remediate, "DATA_DIR", data)
    monkeypatch.setattr(remediate, "PRODUCT_MAP", data / "articles_product_repo_map.json")
    monkeypatch.setattr(remediate, "POLICY", data / "articles_reject_remediation_policy.json")
    monkeypatch.setattr(remediate, "QUEUE_OUT", data / "articles_remediation_queue.json")

    email_before = email_path.read_text(encoding="utf-8")
    work_before = work_path.read_text(encoding="utf-8")
    md_before = articles_md.read_text(encoding="utf-8")

    report = daily.run(gmail_export=export, write=True, audit_lock=True, write_pack_stubs=False)
    assert report["gmail_new_messages"] >= 1
    assert report["gmail_history_policy"] == "full_mailbox_per_reg_no_fixed_window"
    assert report["audit_lock"] is True

    # Audit-owned files untouched
    assert email_path.read_text(encoding="utf-8") == email_before
    assert work_path.read_text(encoding="utf-8") == work_before
    assert articles_md.read_text(encoding="utf-8") == md_before

    overlay = json.loads((data / "articles_tracker_gmail_overlay.json").read_text(encoding="utf-8"))
    regs = {e["reg"] for e in overlay["evidence"]}
    assert "EGYR-D-26-05499" in regs
    assert "XYZ-D-26-00001" in regs
    xyz = next(e for e in overlay["evidence"] if e["reg"] == "XYZ-D-26-00001")
    assert xyz["stage"] == "rejected"
    assert "novelty" in (xyz.get("reject_reason") or "").lower()

    # Incremental: second run with same ids adds 0
    report2 = daily.run(gmail_export=export, write=True, audit_lock=True)
    assert report2["gmail_new_messages"] == 0


def test_status_count_deltas_and_full_summary():
    prev = {
        "excel_registry": {
            "status_counts": {
                "در انتظار ثبت": 10,
                "به دلیل فقدان بعد فنی رد شده است": 5,
            }
        }
    }
    cur_counts = {
        "در انتظار ثبت": 12,
        "به دلیل فقدان بعد فنی رد شده است": 4,
        "ثبت شده و در انتظار داوری": 1,
    }
    deltas = daily.status_count_deltas(prev, cur_counts)
    assert deltas["در انتظار ثبت"] == 2
    assert deltas["به دلیل فقدان بعد فنی رد شده است"] == -1
    assert deltas["ثبت شده و در انتظار داوری"] == 1

    summary = daily.build_full_daily_summary(
        {
            "updated": "2026-12-12T12:00+03:30",
            "excel_registry": {"status_counts": cur_counts, "latest_xlsx": "exports/articles/latest.xlsx"},
            "mutate_actions_awaiting_user_confirm": [
                {"article": "GridGuard", "action": "Decline transfer", "reg": "EPSR-D-26-12747"}
            ],
            "portal_login_blocker": {"need": "ASCE password"},
            "gmail_new_messages": 3,
            "audit_lock": True,
        },
        previous_report=prev,
        google_sheet={"title": "iPetro Articles Registry (daily)", "url": None, "spreadsheet_id": None},
    )
    assert summary["status_counts"]["در انتظار ثبت"] == 12
    assert summary["status_count_deltas_vs_previous"]["در انتظار ثبت"] == 2
    assert any("GridGuard" in x for x in summary["needs_user_input"])
    assert summary["google_sheet"]["title"].startswith("iPetro")
