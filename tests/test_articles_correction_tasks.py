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
    assert first["created_by_performer"][corr.CORRECTION_EXECUTOR] == 2
    assert first["open"] == 2

    # Second run: no duplicates; correction owner stays AI agent; original performer preserved
    rows[0]["performer"] = "شخص دیگر"
    second = corr.sync_correction_tasks(rows, path=tasks_path, worklist_path=wl_path, audit_lock=True)
    assert second["created_this_run"] == 0
    assert second["open"] == 2
    tasks = json.loads(tasks_path.read_text(encoding="utf-8"))["tasks"]
    by_id = {t["article_id"]: t for t in tasks}
    assert by_id["controltune"]["assignee_name"] == corr.CORRECTION_EXECUTOR
    assert by_id["controltune"]["assignee"] == ""
    assert by_id["controltune"]["original_performer"] == "امیر طاها"
    assert by_id["controltune"]["id"] == "art_corr_controltune"
    assert by_id["damops"]["original_performer"] == "Mohammad Parsa Sohrabi"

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
    assert wl["correction_tasks"][0]["assignee_name"] == corr.CORRECTION_EXECUTOR
    assert wl["queue"][0].get("correction_executor") == corr.CORRECTION_EXECUTOR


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


def test_sent_back_awaiting_needs_task(tmp_path, monkeypatch):
    """After classify_status, sent-back / author_corrections map to awaiting — not registered."""
    tasks_path = tmp_path / "t.json"
    monkeypatch.setattr(corr, "PLATFORM_EXPORT", tmp_path / "pex")
    rows = [
        {
            "id": "jamia",
            "title": "JAMIA",
            "reg": "amiajnl-2026-021633",
            "performer": "Mohammad Parsa Sohrabi",
            "article_status": reg.STATUS_AWAITING_REG,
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


def test_transfer_awaiting_needs_task(tmp_path, monkeypatch):
    tasks_path = tmp_path / "t.json"
    monkeypatch.setattr(corr, "PLATFORM_EXPORT", tmp_path / "pex")
    row = {
        "id": "xfer-paper",
        "title": "Transfer",
        "reg": "XFER-001",
        "performer": "پارسا بابایی",
        "article_status": reg.STATUS_AWAITING_REG,
        "_email_stage": "transfer",
        "portal_mutates": [],
    }
    assert corr.needs_correction_task(row) is True
    info = corr.sync_correction_tasks(
        [row], path=tasks_path, worklist_path=tmp_path / "wl.json", audit_lock=True, write_platform_export=False
    )
    assert info["created_this_run"] == 1
    assert info["created_by_performer"][corr.CORRECTION_EXECUTOR] == 1
    task = json.loads(tasks_path.read_text(encoding="utf-8"))["tasks"][0]
    assert task["assignee_name"] == corr.CORRECTION_EXECUTOR
    assert task["original_performer"] == "پارسا بابایی"
    assert corr.required_action_for(row) == corr.ACTION_SENT_BACK


def test_live_registered_ignores_inherited_sent_back_noise(tmp_path, monkeypatch):
    """Trust classified registered/review — do not open tasks from merge noise."""
    tasks_path = tmp_path / "t.json"
    monkeypatch.setattr(corr, "PLATFORM_EXPORT", tmp_path / "pex")
    row = {
        "id": "live-ok",
        "title": "Live OK",
        "reg": "LIVE-001",
        "performer": "Mohammad Parsa Sohrabi",
        "article_status": reg.STATUS_REGISTERED_REVIEW,
        "_email_stage": "author_corrections",  # inherited noise; classify would not leave this as registered
        "portal_mutates": [],
    }
    assert corr.needs_correction_task(row) is False
    info = corr.sync_correction_tasks(
        [row], path=tasks_path, worklist_path=tmp_path / "wl.json", audit_lock=True, write_platform_export=False
    )
    assert info["created_this_run"] == 0
    assert info["open"] == 0


def test_registered_with_portal_mutate_keeps_open_task(tmp_path, monkeypatch):
    """Erroneous cover-letter submissions still need withdraw even if status looks registered."""
    tasks_path = tmp_path / "t.json"
    monkeypatch.setattr(corr, "PLATFORM_EXPORT", tmp_path / "pex")
    row = {
        "id": "NETJOURNAL-D-26-02660",
        "title": "Cover letter",
        "reg": "NETJOURNAL-D-26-02660",
        "performer": "Mohammad Parsa Sohrabi",
        "article_status": reg.STATUS_REGISTERED_REVIEW,
        "portal_mutates": [
            "NPP-HMI: Withdraw — manuscript title is Cover letter (NETJOURNAL-D-26-02660)"
        ],
    }
    assert corr.needs_correction_task(row) is True
    assert corr.is_registered_clean(row) is False
    info = corr.sync_correction_tasks(
        [row], path=tasks_path, worklist_path=tmp_path / "wl.json", audit_lock=True, write_platform_export=False
    )
    assert info["created_this_run"] == 1
    assert info["open"] == 1
    assert corr.required_action_for(row) == corr.ACTION_PORTAL


def test_apply_tasks_prefers_open_over_closed_duplicate():
    rows = [{"id": "controltune", "article_status": reg.STATUS_CHANGE_JOURNAL, "performer": "X"}]
    tasks = [
        {
            "id": "art_corr_controltune",
            "article_id": "controltune",
            "status": "باز",
            "assignee_name": "امیر طاها",
            "required_action": corr.ACTION_JOURNAL,
            "evidence_id": "JGGC-D-26-01308",
            "stage": "open",
        },
        {
            "id": "art_corr_old_closed",
            "article_id": "controltune",
            "status": "بسته",
            "assignee_name": "امیر طاها",
            "required_action": corr.ACTION_JOURNAL,
            "evidence_id": "JGGC-D-26-01308",
            "stage": "closed",
        },
    ]
    corr.apply_tasks_to_rows(rows, tasks)
    assert rows[0]["correction_task_id"] == "art_corr_controltune"
    assert rows[0]["correction_task_status"] == "باز"
    assert rows[0]["handled"] == "انجام‌نشده"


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
    # Still open on a third awaiting pass (opened_for preserved).
    third = corr.sync_correction_tasks(
        [awaiting], path=tasks_path, worklist_path=tmp_path / "wl.json", audit_lock=True, write_platform_export=False
    )
    assert third["open"] == 1


def test_plain_awaiting_closes_stale_task(tmp_path, monkeypatch):
    tasks_path = tmp_path / "t.json"
    monkeypatch.setattr(corr, "PLATFORM_EXPORT", tmp_path / "pex")
    tasks_path.write_text(
        json.dumps(
            {
                "tasks": [
                    {
                        "id": "art_corr_s_iqim",
                        "article_id": "s_iqim",
                        "assignee_name": "Mohammad Parsa Sohrabi",
                        "status": "باز",
                        "required_action": corr.ACTION_RESUBMIT,
                        "article_status": reg.STATUS_AWAITING_REG,
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    row = {
        "id": "s_iqim",
        "title": "IQIM",
        "performer": "Mohammad Parsa Sohrabi",
        "article_status": reg.STATUS_AWAITING_REG,
        "portal_mutates": [],
    }
    info = corr.sync_correction_tasks(
        [row], path=tasks_path, worklist_path=tmp_path / "wl.json", audit_lock=True, write_platform_export=False
    )
    assert info["open"] == 0
    assert info["closed_this_run"] >= 1
    task = json.loads(tasks_path.read_text(encoding="utf-8"))["tasks"][0]
    assert task["status"] == "بسته"
    assert task["closed_reason"] == "no_longer_needs_correction"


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


def test_closed_duplicate_tasks_are_preserved(tmp_path, monkeypatch):
    tasks_path = tmp_path / "t.json"
    monkeypatch.setattr(corr, "PLATFORM_EXPORT", tmp_path / "pex")
    tasks_path.write_text(
        json.dumps(
            {
                "tasks": [
                    {
                        "id": "art_corr_controltune",
                        "article_id": "controltune",
                        "reg": "JGGC-D-26-01308",
                        "assignee_name": "Mohammad Parsa Sohrabi",
                        "status": "باز",
                        "required_action": corr.ACTION_JOURNAL,
                    },
                    {
                        "id": "art_corr_old_closed",
                        "article_id": "controltune",
                        "reg": "JGGC-D-26-01308",
                        "assignee_name": "Mohammad Parsa Sohrabi",
                        "status": "بسته",
                        "closed_reason": "duplicate_reg",
                        "required_action": corr.ACTION_JOURNAL,
                    },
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
    corr.sync_correction_tasks(
        rows, path=tasks_path, worklist_path=tmp_path / "wl.json", audit_lock=True, write_platform_export=False
    )
    ids = {t["id"] for t in json.loads(tasks_path.read_text(encoding="utf-8"))["tasks"]}
    assert "art_corr_old_closed" in ids
    assert "art_corr_controltune" in ids


def test_reg_match_does_not_use_article_id_fallback(tmp_path, monkeypatch):
    tasks_path = tmp_path / "t.json"
    monkeypatch.setattr(corr, "PLATFORM_EXPORT", tmp_path / "pex")
    # Existing task keyed only by evidence_id/article-id style value — must NOT attach via reg_key.
    tasks_path.write_text(
        json.dumps(
            {
                "tasks": [
                    {
                        "id": "art_corr_other",
                        "article_id": "other-paper",
                        "reg": "",
                        "evidence_id": "lonely-paper",
                        "assignee_name": "امیر طاها",
                        "status": "باز",
                        "required_action": corr.ACTION_RESUBMIT,
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    rows = [
        {
            "id": "lonely-paper",
            "title": "Lonely",
            "reg": "",
            "performer": "Mohammad Parsa Sohrabi",
            "article_status": reg.STATUS_TECH_REJECT,
            "portal_mutates": [],
            "pending": [],
        }
    ]
    info = corr.sync_correction_tasks(
        rows, path=tasks_path, worklist_path=tmp_path / "wl.json", audit_lock=True, write_platform_export=False
    )
    tasks = json.loads(tasks_path.read_text(encoding="utf-8"))["tasks"]
    by_aid = {t["article_id"]: t for t in tasks}
    assert by_aid["lonely-paper"]["id"] == "art_corr_lonely-paper"
    assert by_aid["lonely-paper"]["assignee_name"] == corr.CORRECTION_EXECUTOR
    assert by_aid["lonely-paper"]["original_performer"] == "Mohammad Parsa Sohrabi"
    # Pre-existing other-paper task is rewritten to AI agent on sync attach only when
    # covered by a row; preserved tasks keep historical assignee until touched.
    assert by_aid["other-paper"]["assignee_name"] in {corr.CORRECTION_EXECUTOR, "امیر طاها"}
    assert info["created_this_run"] == 1


def test_accepted_transfer_closes_legacy_task_with_followup():
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        tasks_path = root / "tasks.json"
        wl_path = root / "worklist.json"
        tasks_path.write_text(
            json.dumps({
                "tasks": [{
                    "id": "art_corr_GEOEN47559",
                    "article_id": "GEOEN47559",
                    "reg": "GEOEN47559",
                    "status": corr.TASK_OPEN,
                    "required_action": corr.ACTION_TECH,
                    "next_step": "ارتقای فنی تا TRL5 و ثبت مجدد",
                    "assignee_name": corr.CORRECTION_EXECUTOR,
                }]
            }, ensure_ascii=False),
            encoding="utf-8",
        )
        row = {
            "id": "GEOEN47559",
            "reg": "GEOEN47559",
            "title": "Field-grouped sets for historical enhanced-oil-recovery families",
            "journal": "Geoenergy Science and Engineering",
            "performer": "Mohammad Parsa Sohrabi",
            "article_status": reg.STATUS_TRANSFERRED,
            "correction_outcome": "rejected_scope_rebranding_transferred",
            "transfer_recommendation_accepted": True,
            "linked_current_reg": "EGYR-D-26-05440",
            "followup_status": "returned_for_author_corrections_not_rejected",
            "pending": [],
        }

        corr.sync_correction_tasks(
            [row],
            path=tasks_path,
            worklist_path=wl_path,
            audit_lock=True,
            write_platform_export=False,
        )

        task = json.loads(tasks_path.read_text(encoding="utf-8"))["tasks"][0]
        assert task["status"] == corr.TASK_DONE
        assert task["required_action"] == corr.ACTION_TRANSFERRED
        assert task["closed_reason"] == "transfer_completed"
        assert "EGYR-D-26-05440" in task["next_step"]
        assert "ارتقای فنی تا TRL5" not in task["next_step"]
