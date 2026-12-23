[Reading 26 lines from start (total: 26 lines, 0 remaining)]

from pathlib import Path

HTML = (Path(__file__).parents[1] / "platform" / "index.html").read_text(encoding="utf-8")


def test_overdue_module_is_registered_in_main_navigation():
    assert '["overdue","سررسیدهای گذشته و انجام‌نشده"]' in HTML
    assert 'overdue:[["list","سررسیدهای گذشته و انجام‌نشده"]]' in HTML
    assert 'VIEWS["overdue.list"]=overdueDeadlineView' in HTML


def test_open_tasks_stay_in_overdue_view_until_final_approval():
    assert 't.status!=="approved"&&t.status!=="cancelled"' in HTML
    assert 't&&!t.archived' in HTML
    assert '"done" stays visible until final approval' in HTML


def test_project_and_cross_module_deadlines_are_included():
    for token in ("S.tracking", "S.m&&S.m.tenders", "S.m&&S.m.requests", "S.schol", "S.arts", "S.patents", "TURKEY_DATA"):
        assert token in HTML


def test_official_deadline_and_team_followup_are_separate_sources():
    assert "tr.next_date" in HTML
    assert "x.deadline||x.due||x.task_due" in HTML
    assert "مهلت رسمی برنامه و مهلت داخلی انجام کار" in HTML