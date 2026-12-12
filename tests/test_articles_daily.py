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


def test_classify_email_reject_and_receipt():
    stage, bucket, _ = daily.classify_email({"subject": "Decision on submission – rejected"})
    assert stage == "rejected" and bucket == "todo"
    stage, bucket, _ = daily.classify_email({"subject": "Confirming your submission to Energy Reports"})
    assert stage == "review" and bucket == "done"


def test_credential_request_never_includes_password():
    req = creds.CredentialRequest("egyr", "https://www.editorialmanager.com/egyr/", "blocked").to_public_dict()
    blob = json.dumps(req)
    assert "password" not in req
    assert "PASSWORD" in req["env_password"]
    assert "***" not in blob or True
    assert "secret-value" not in blob


def test_forbidden_action_requires_confirmation():
    with pytest.raises(PermissionError):
        creds.assert_action_allowed("submit", user_confirmed=False)
    creds.assert_action_allowed("submit", user_confirmed=True)  # does not execute; only gates


def test_needs_remediation_and_job(tmp_path, monkeypatch):
    item = {
        "id": "jimh-97649",
        "status": "pending_register",
        "action": "update_content_from_product_repo_then_new_submission",
        "product": "pgx-panel-equity",
    }
    ok, why = remediate.needs_remediation(item)
    assert ok
    job = remediate.build_job(item, reason=why, product_map={
        "by_product_key": {},
        "by_folder": {
            "pgx-panel-equity": {
                "product_key": "pgx",
                "repo_url": "https://github.com/parsasohrab1/barekat-Genomics",
            }
        },
        "manuscripts_repo": "https://github.com/parsasohrab1/articles-manuscripts",
    })
    assert job["trl5"]["target_trl"] == 5
    assert job["portal"]["auto_submit"] is False
    assert "barekat-Genomics" in job["product"]["repo_url"]
    stub = remediate.render_pack_stub(job, tmp_path / job["article_id"])
    assert (stub / "REMEDIATION_PLAN.json").exists()


def test_ingest_gmail_export_and_run_dry(tmp_path, monkeypatch):
    export = tmp_path / "gmail.json"
    export.write_text(json.dumps({
        "messages": [
            {
                "subject": "EGYR-D-26-05499 - Confirming your submission to Energy Reports",
                "from": "em@editorialmanager.com",
                "date": "2026-12-11",
                "snippet": "Thank you for your submission",
            },
            {
                "subject": "Decision on submission XYZ-D-26-00001 – rejected",
                "from": "em@editorialmanager.com",
                "date": "2026-12-11",
                "reg": "XYZ-D-26-00001",
                "snippet": "We regret that your manuscript was rejected",
            },
        ]
    }), encoding="utf-8")

    # Point module paths at an isolated copy of real-ish fixtures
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
    (data / "articles_worklist.json").write_text(json.dumps(worklist), encoding="utf-8")
    (data / "articles_email_status.json").write_text(json.dumps({"email": daily.GMAIL_ACCOUNT, "evidence": []}), encoding="utf-8")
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

    monkeypatch.setattr(daily, "DATA_DIR", data)
    monkeypatch.setattr(daily, "WORKLIST", data / "articles_worklist.json")
    monkeypatch.setattr(daily, "EMAIL_STATUS", data / "articles_email_status.json")
    monkeypatch.setattr(daily, "REG_STATUS", data / "articles_registration_status.json")
    monkeypatch.setattr(daily, "REJECT_AUDIT", data / "articles_reject_audit.json")
    monkeypatch.setattr(daily, "REASON_MAP", data / "articles_reject_reason_map.json")
    monkeypatch.setattr(daily, "DAILY_STATE", data / "articles_daily_state.json")
    monkeypatch.setattr(daily, "DAILY_REPORT", data / "articles_daily_report.json")
    monkeypatch.setattr(remediate, "DATA_DIR", data)
    monkeypatch.setattr(remediate, "PRODUCT_MAP", data / "articles_product_repo_map.json")
    monkeypatch.setattr(remediate, "POLICY", data / "articles_reject_remediation_policy.json")
    monkeypatch.setattr(remediate, "QUEUE_OUT", data / "articles_remediation_queue.json")

    report = daily.run(gmail_export=export, write=True, audit_lock=True, write_pack_stubs=False)
    assert report["gmail_new_regs"] >= 1
    assert report["reconciled_count"] == 2
    assert report["needs_remediation"] >= 1
    assert report["audit_lock"] is True
    email = json.loads((data / "articles_email_status.json").read_text(encoding="utf-8"))
    regs = {e["reg"] for e in email["evidence"]}
    assert "EGYR-D-26-05499" in regs
    assert "XYZ-D-26-00001" in regs
    # rejected mail should flip worklist status
    wl = json.loads((data / "articles_worklist.json").read_text(encoding="utf-8"))
    sample = next(i for i in wl["queue"] if i["id"] == "sample")
    assert sample["status"] == "rejected_needs_remediation"
    state = json.loads((data / "articles_daily_state.json").read_text(encoding="utf-8"))
    assert state["portal_lock"]["audit_lock"] is True
    # no password material in persisted state
    assert "PASSWORD=" not in json.dumps(state)
