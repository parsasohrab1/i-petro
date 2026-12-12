"""Idempotent correction tasks for rejected / journal-change / sent-back articles."""
import json
from pathlib import Path

from agent import articles_correction_tasks as corr
from agent import articles_registry_xlsx as reg


def test_same_performer_task_idempotent(tmp_path, monkeypatch):
    tasks_path = tmp_path / "articles_correction_tasks.json"
    wl_path = tmp_path / "articles_worklist.json"
    wl_path.write_text(json.dumps({"queue": []}), encoding="utf-8")
    export_dir = tmp_path / "platform_export" / "tasks"
    monkeypatch.setattr(corr, "CORRECTION_TASKS", tasks_path)
    monkeypatch.setattr(corr, "WORKLIST", wl_path)
    monkeypatch.setattr(corr, "PLATFORM_EXPORT", export_dir)

    rows = [
        {
            "id": "controltune",
            "title": "ControlTune PI",
            "journal": "IJGGC",
            "reg": "JGGC-D-26-01308",
            "performer": "امیر طاها",
            "article_status": reg.STATUS_CHANGE_JOURNAL,
            "_revive_path": "change_journal",
            "pending": [],
        },
        {
            "id": "damops",
            "title": "DamOps",
            "journal": "JoH",
            "reg": "HYDROL90741",
            "performer": "Mohammad Parsa Sohrabi",
            "article_status": reg.STATUS_TECH_REJECT,
            "_revive_path": "technical_upgrade_then_change_journal",
            "pending": [],
        },
    ]
    first = corr.sync_correction_tasks(rows, path=tasks_path, worklist_path=wl_path, audit_lock=True)
    assert first["created_this_run"] == 2
    assert first["created_by_performer"]["امیر طاها"] == 1
    assert first["created_by_performer"]["Mohammad Parsa Sohrabi"] == 1
    assert first["open"] == 2

    # Second run: no duplicates; never reassign away from original performer
    rows[0]["performer"] = "شخص دیگر"
    second = corr.sync_correction_tasks(rows, path=tasks_path, worklist_path=wl_path, audit_lock=True)
    assert second["created_this_run"] == 0
    assert second["open"] == 2
    tasks = json.loads(tasks_path.read_text(encoding="utf-8"))["tasks"]
    by_id = {t["article_id"]: t for t in tasks}
    assert by_id["controltune"]["assignee_name"] == "امیر طاها"
    assert by_id["controltune"]["id"] == "art_corr_controltune"

    # Registered → task closes
    rows[0]["article_status"] = reg.STATUS_REGISTERED_REVIEW
    rows[0]["pending"] = []
    third = corr.sync_correction_tasks(rows, path=tasks_path, worklist_path=wl_path, audit_lock=True)
    assert third["closed_this_run"] >= 1
    tasks = json.loads(tasks_path.read_text(encoding="utf-8"))["tasks"]
    by_id = {t["article_id"]: t for t in tasks}
    assert by_id["controltune"]["status"] == corr.TASK_DONE


def test_worklist_mirror_when_unlocked(tmp_path, monkeypatch):
    tasks_path = tmp_path / "articles_correction_tasks.json"
    wl_path = tmp_path / "articles_worklist.json"
    wl_path.write_text(
        json.dumps({"queue": [{"id": "hqca-cibm", "status": "jmgm_sent_back", "reg": ""}]}),
        encoding="utf-8",
    )
    monkeypatch.setattr(corr, "PLATFORM_EXPORT", tmp_path / "pex")
    rows = [
        {
            "id": "hqca-cibm",
            "title": "HQCA",
            "performer": "Mohammad Parsa Sohrabi",
            "article_status": reg.STATUS_AWAITING_REG,
            "_worklist_status": "jmgm_sent_back",
            "pending": [],
        }
    ]
    info = corr.sync_correction_tasks(
        rows, path=tasks_path, worklist_path=wl_path, audit_lock=False, write_platform_export=False
    )
    assert info["worklist_synced"] is True
    wl = json.loads(wl_path.read_text(encoding="utf-8"))
    assert wl["correction_tasks"]
    assert wl["queue"][0]["correction_task_id"].startswith("art_corr_")
    assert wl["queue"][0]["assignee"] == "Mohammad Parsa Sohrabi"


def test_pending_user_must_does_not_force_portal_task(tmp_path, monkeypatch):
    tasks_path = tmp_path / "t.json"
    monkeypatch.setattr(corr, "PLATFORM_EXPORT", tmp_path / "pex")
    rows = [
        {
            "id": "ok-paper",
            "title": "OK",
            "reg": "JGGC-D-26-01307",
            "performer": "Mohammad Parsa Sohrabi",
            "article_status": reg.STATUS_REGISTERED_REVIEW,
            "pending": ["Confirm cover letter wording"],
            "portal_mutates": [],
        }
    ]
    info = corr.sync_correction_tasks(
        rows, path=tasks_path, worklist_path=tmp_path / "wl.json", audit_lock=True, write_platform_export=False
    )
    assert info["created_this_run"] == 0
    assert info["open"] == 0


def test_sent_back_registered_still_needs_task(tmp_path, monkeypatch):
    tasks_path = tmp_path / "t.json"
    monkeypatch.setattr(corr, "PLATFORM_EXPORT", tmp_path / "pex")
    rows = [
        {
            "id": "jamia",
            "title": "JAMIA",
            "reg": "amiajnl-2026-021633",
            "performer": "Mohammad Parsa Sohrabi",
            "article_status": reg.STATUS_REGISTERED_REVIEW,
            "_email_stage": "author_corrections",
            "portal_mutates": [],
        }
    ]
    assert corr.needs_correction_task(rows[0]) is True
    info = corr.sync_correction_tasks(
        rows, path=tasks_path, worklist_path=tmp_path / "wl.json", audit_lock=True, write_platform_export=False
    )
    assert info["created_this_run"] == 1
    assert info["open"] == 1
    assert corr.required_action_for(rows[0]) == corr.ACTION_SENT_BACK


def test_awaiting_keeps_existing_open_task(tmp_path, monkeypatch):
    tasks_path = tmp_path / "t.json"
    monkeypatch.setattr(corr, "PLATFORM_EXPORT", tmp_path / "pex")
    reject_row = {
        "id": "damops",
        "title": "DamOps",
        "reg": "HYDROL90741",
        "performer": "Mohammad Parsa Sohrabi",
        "article_status": reg.STATUS_TECH_REJECT,
        "portal_mutates": [],
    }
    corr.sync_correction_tasks(
        [reject_row], path=tasks_path, worklist_path=tmp_path / "wl.json", audit_lock=True, write_platform_export=False
    )
    awaiting = {
        **reject_row,
        "article_status": reg.STATUS_AWAITING_REG,
        "_worklist_status": "pending_register",
    }
    second = corr.sync_correction_tasks(
        [awaiting], path=tasks_path, worklist_path=tmp_path / "wl.json", audit_lock=True, write_platform_export=False
    )
    assert second["open"] == 1
    assert second["closed_this_run"] == 0


def test_duplicate_reg_tasks_collapsed(tmp_path, monkeypatch):
    tasks_path = tmp_path / "t.json"
    monkeypatch.setattr(corr, "PLATFORM_EXPORT", tmp_path / "pex")
    # Seed two open tasks for the same manuscript identity.
    tasks_path.write_text(
        json.dumps(
            {
                "tasks": [
                    {
                        "id": "art_corr_old",
                        "article_id": "old-id",
                        "reg": "JGGC-D-26-01308",
                        "evidence_id": "JGGC-D-26-01308",
                        "assignee_name": "Mohammad Parsa Sohrabi",
                        "status": "باز",
                        "required_action": corr.ACTION_JOURNAL,
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    rows = [
        {
            "id": "controltune",
            "title": "ControlTune",
            "reg": "JGGC-D-26-01308",
            "performer": "Mohammad Parsa Sohrabi",
            "article_status": reg.STATUS_CHANGE_JOURNAL,
            "portal_mutates": [],
        }
    ]
    info = corr.sync_correction_tasks(
        rows, path=tasks_path, worklist_path=tmp_path / "wl.json", audit_lock=True, write_platform_export=False
    )
    open_tasks = [t for t in json.loads(tasks_path.read_text(encoding="utf-8"))["tasks"] if t["status"] == "باز"]
    assert len(open_tasks) == 1
    assert info["open"] == 1
