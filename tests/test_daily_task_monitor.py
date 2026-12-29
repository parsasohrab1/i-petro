from datetime import date, datetime, timezone

from scripts import daily_task_monitor as monitor


def test_record_is_current_excludes_expired_deadline(monkeypatch):
    monkeypatch.setattr(monitor, "TODAY", date(2026, 12, 23))
    assert monitor.record_is_current({"deadline": "2026-12-24"}, "deadline")
    assert not monitor.record_is_current({"deadline": "2026-12-22"}, "deadline")
    assert monitor.record_is_current({"status": "new"}, "deadline")


def test_event_end_date_takes_precedence_over_future_start(monkeypatch):
    monkeypatch.setattr(monitor, "TODAY", date(2026, 12, 23))
    assert not monitor.record_is_current(
        {"start": "2026-12-20", "end": "2026-12-21"}, "end", "deadline", "start"
    )


def test_article_report_age_handles_timezone_and_missing_values():
    now = datetime(2026, 12, 23, 12, 0, tzinfo=timezone.utc)
    assert monitor.article_report_age_hours("2026-12-23T00:00:00+00:00", now) == 12.0
    assert monitor.article_report_age_hours("", now) is None
    assert monitor.article_report_age_hours("not-a-date", now) is None


def test_automation_status_is_aggregate_only(tmp_path, monkeypatch):
    monkeypatch.setattr(monitor, "ROOT", tmp_path)
    report = {
        "task_total": 3, "task_open": 2, "tasks_due_7d": 1, "tasks_overdue": 1,
        "by_tab": {"مقالات": 2}, "by_owner": {"parsasohrab1": 2}, "papers_total": 1,
        "articles_worklist_open": 1, "article_report_updated": "2026-12-12",
        "article_report_age_hours": 264.0, "article_tracker_run_at": "", "article_tracker_age_hours": None, "article_report_stale": True,
        "scholarships_total": 1, "scholarships_active": 0, "scholarships_due_30d": 0, "scholarships_expired": 1,
        "tenders_total": 2, "domestic_projects": 0, "tenders_expired": 2, "international_projects": 0,
        "events_total": 1, "events_active": 0, "events_expired": 1,
        "competitions_total": 1, "competitions_active": 0, "competitions_expired": 1,
        "investors_total": 0, "investors_active": 0, "web_leads_total": 0, "web_leads_active": 0,
    }
    status = monitor.write_automation_status(report)
    saved = (tmp_path / "data" / "automation_status.json").read_text(encoding="utf-8")
    assert status["overall"] == "warning"
    assert status["tasks"]["due_7d"] == 1
    assert status["tasks"]["overdue"] == 1
    assert "private manuscript title" not in saved
    assert status["coverage"]["articles"]["stale"] is True


def test_public_article_status_contains_only_aggregates(tmp_path, monkeypatch):
    from scripts import write_articles_public_status as public_status

    report_path = tmp_path / "articles_daily_report.json"
    output_path = tmp_path / "articles_public_status.json"
    report_path.write_text(
        '{"updated":"2026-12-23T08:00:00+00:00","reconciled_count":7,'
        '"needs_remediation":2,"articles_needing_attention":[{"id":"private-id","title":"private title"}]}',
        encoding="utf-8",
    )
    monkeypatch.setattr(public_status, "REPORT", report_path)
    monkeypatch.setattr(public_status, "OUTPUT", output_path)
    public_status.main()
    saved = output_path.read_text(encoding="utf-8")
    assert '"reconciled_count": 7' in saved
    assert "private-id" not in saved
    assert "private title" not in saved



def test_closed_or_skipped_opportunities_are_not_counted_as_expired(monkeypatch):
    monkeypatch.setattr(monitor, "TODAY", date(2026, 12, 23))
    assert not monitor.record_is_expired(
        {"status": "skipped", "deadline": "2026-10-01"}, "deadline"
    )
    assert not monitor.record_is_expired(
        {"status": "completed", "end": "2026-10-01"}, "end"
    )
    assert monitor.record_is_expired(
        {"status": "new", "deadline": "2026-10-01"}, "deadline"
    )
    assert not monitor.record_is_expired(
        {"status": "new", "deadline": "2026-12-24"}, "deadline"
    )
    assert not monitor.record_is_expired(
        {"status": "new", "deadline": "2026-10-01"},
        "deadline",
        eligible_statuses={"open", "upcoming"},
    )


def test_triage_reuses_newest_trusted_bot_and_updates_only_changed_rows(monkeypatch):
    title = "[i-Petro Owner Triage] Unresolved task assignments"
    report = {"owner_escalations": [{"id": "a", "category": "c", "reason": "r"}]}
    calls = []
    issues = []
    def api(method, path, payload=None):
        calls.append((method, path, payload))
        if method == "GET":
            return issues
        if method == "POST":
            return {"number": 7}
        return {}
    monkeypatch.setattr(monitor, "api", api)
    assert monitor.ensure_owner_escalation_issue(report) == 7
    body = calls[-1][2]["body"]
    bot = {"title": title, "user": {"login": "github-actions[bot]"},
           "assignees": [{"login": monitor.OWNER_LOGIN}], "body": body, "number": 7}
    issues.extend([dict(bot, number=6), bot, dict(bot, number=9, user={"login": "spoof"})])
    calls.clear()
    assert monitor.ensure_owner_escalation_issue(report) == 7
    assert [c[0] for c in calls] == ["GET"]
    report["owner_escalations"].append({"id": "b", "category": "c", "reason": "r"})
    assert monitor.ensure_owner_escalation_issue(report) == 7
    assert calls[-1][0:2] == ("PATCH", "/issues/7")
    assert "| b | c | r |" in calls[-1][2]["body"]


def test_digest_marker_and_legacy_match_only_trusted_author():
    day = "2026-12-29"
    marker = monitor.digest_marker(day)
    spoof = {"user": {"login": "untrusted"}, "body": marker}
    valid = {"user": {"login": "github-actions[bot]"}, "body": marker + "\nsummary"}
    legacy = dict(valid, body=f"## گزارش پایش روزانه i-Petro — {day}\nsummary")
    assert monitor.find_daily_digest([spoof], day) is None
    assert monitor.find_daily_digest([spoof, valid], day) == valid
    assert monitor.find_daily_digest([legacy], day) == legacy


def test_watermark_survives_reset_and_does_not_replace_newer_state(tmp_path, monkeypatch):
    import json
    state = tmp_path / "state.json"
    saved = tmp_path / "saved.json"
    monkeypatch.setattr(monitor, "STATE_PATH", state)
    state.write_text(json.dumps({"last_notification_date": "2026-12-23", "last_report": {"old": True}}))
    saved.write_text(json.dumps({"last_notification_date": "2026-12-29", "last_notification_at": "2026-12-29T03:00:00Z"}))
    monitor.restore_notification_state(saved)
    recovered = json.loads(state.read_text())
    assert recovered["last_notification_date"] == "2026-12-29"
    assert "last_report" not in recovered
    state.write_text(json.dumps({"last_notification_date": "2026-12-30"}))
    monitor.restore_notification_state(saved)
    assert json.loads(state.read_text())["last_notification_date"] == "2026-12-30"
