import pytest

pytest.importorskip("fastapi")
pytest.importorskip("psycopg_pool")
from server import agents


def test_prefixes_match_whole_segments():
    assert agents.covered("tasks/t1", ["tasks"])
    assert agents.covered("market/data/tenders/x", ["market/data/tenders"])
    assert not agents.covered("market/data/leads/x", ["market/data/tenders"])
    assert not agents.covered("tasksdeleted/t1", ["tasks"])
    assert agents.covered("settings/investors_ir", ["settings/investors_ir"])


@pytest.mark.parametrize("path", ["finance/_portal/items/a", "members/u1", "scholarships/s1", "settings/scholar",
                                  "settings/article_access", "reports/u1/items/d", "clients/c"])
def test_private_areas_are_never_covered_or_grantable(path):
    assert not agents.grantable(path)
    assert not agents.covered(path, [path, "settings", path.split("/")[0]])


def test_whole_settings_cannot_be_granted():
    assert not agents.grantable("settings") and agents.grantable("settings/investors_ir")


def test_agents_cannot_approve_or_reassign_tasks():
    held = {"assignee": "u1", "created_by": "a", "status": "doing"}
    assert agents.task_change_allowed(held, {**held, "status": "done"})
    assert not agents.task_change_allowed(held, {**held, "status": "approved"})
    assert not agents.task_change_allowed(held, {**held, "assignee": "u2"})
    assert not agents.task_change_allowed({**held, "status": "approved"}, held)
    assert not agents.task_change_allowed(None, {"status": "approved"})
    assert agents.task_change_allowed(None, {"status": "todo"})
