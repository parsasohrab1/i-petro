"""Rebuilding the workbook must not erase the Dec 31 decisions."""
import json
from shutil import copyfile

from agent import articles_correction_tasks as corr
from agent import articles_registry_xlsx as reg


def test_dec31_evidence_survives_task_mirroring(tmp_path):
    path = tmp_path / "tasks.json"
    copyfile(corr.CORRECTION_TASKS, path)
    for _ in range(2):
        rows = reg.build_rows()
        corr.sync_correction_tasks(rows, path=path, write_platform_export=False)
        by_id = {row["id"]: row for row in rows}
        tasks = [t for t in json.loads(path.read_text())["tasks"] if t["status"] == corr.TASK_OPEN]
        for key, number in (("s_mie", "600"), ("mie-2027-574", "574")):
            assert by_id[key]["reg"] == number
            assert by_id[key]["article_status"] == reg.STATUS_TECH_REJECT
        mie = [t for t in tasks if t["article_id"] in {"s_mie", "mie-2027-574"}]
        assert len(mie) == 1 and mie[0]["article_id"] == "s_mie"
        assert "research/s_mie_readmitcal" in mie[0]["next_step"]
        assert by_id["HYDROL91215"]["article_status"] == reg.STATUS_TECH_REJECT
        assert by_id["HYDROL91221"]["article_status"] == reg.STATUS_REJECTED_UNSPECIFIED
        for key in ("adwr-streamflow", "WRENG-8097"):
            assert by_id[key]["article_status"] == reg.STATUS_RETURNED_AUTHOR
            assert "Hold all submissions" in by_id[key]["next_action"]
        for key in ("CIBM-D-26-08629", "CIBM-D-26-08742"):
            assert by_id[key]["article_status"] == reg.STATUS_TECH_REJECT
            assert by_id[key]["followup_status"] == "transferred_destination_incomplete"
            assert not by_id[key]["followup_submission_id"]
        for key in ("audit-clwas-healthcare-waste-2026-12-30", "audit-ceja-reformer-2026-12-30"):
            assert not by_id[key]["reg"]
            assert by_id[key]["article_status"] == reg.STATUS_AWAITING_REG
            assert by_id[key]["decision_class"] == "incomplete_submission"


def test_poster_is_not_a_paper_or_duplicate_filing(tmp_path):
    path = tmp_path / "tasks.json"
    copyfile(corr.CORRECTION_TASKS, path)
    for _ in range(2):
        rows = reg.build_rows()
        result = corr.sync_correction_tasks(rows, path=path, write_platform_export=False)
        corr.apply_tasks_to_rows(rows, result["tasks"])
        poster, = [r for r in rows if r.get("reg") == "DK0011-A"]
        assert poster["id"] == "s_icmhi" and poster["article_status"] == reg.STATUS_POSTER
        assert "Whole Lipid Components" in poster["title"]
        task, = [t for t in result["tasks"] if t["article_id"] == "s_icmhi"]
        assert task["id"] == "art_corr_s_icmhi" and task["due"] == "2027-01-17"
        assert "JMADE" not in str(task) and "Delete Incomplete" not in str(task)
        assert "۲۵ ژانویه" in task["next_step"] and not poster["portal_mutates"] and not poster["pending"]
        journal, = [r for r in rows if r.get("reg") == "CBAC-D-26-10266"]
        assert journal["article_status"] == reg.STATUS_TECH_REJECT
        assert "2027-03-26" in journal["next_action"]
