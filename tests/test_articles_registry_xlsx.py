"""Tests for Persian articles registry Excel builder."""
import json
from pathlib import Path

from openpyxl import load_workbook

from agent import articles_registry_xlsx as reg


def test_classify_status_buckets():
    assert (
        reg.classify_status(final_status="wrong_journal_active", revive_path="change_journal", active_ok=True)
        == reg.STATUS_CHANGE_JOURNAL
    )
    assert (
        reg.classify_status(portal_status="Completed - Reject", revive_path="change_journal_plus_technical_upgrade")
        == reg.STATUS_TECH_REJECT
    )
    assert (
        reg.classify_status(final_status="submitted_handling_editor", active_ok=True)
        == reg.STATUS_REGISTERED_REVIEW
    )
    assert (
        reg.classify_status(worklist_status="pending_register", final_status="incomplete")
        == reg.STATUS_AWAITING_REG
    )
    assert (
        reg.classify_status(email_stage="fixing", email_text="Decision letter Declined manuscript")
        == reg.STATUS_TECH_REJECT
    )
    # Historical reject wording must not override an active_ok / with-editor paper.
    assert (
        reg.classify_status(
            final_status="submitted_handling_editor",
            email_stage="review",
            email_text="Earlier reject then transfer; now with editor",
            active_ok=True,
        )
        == reg.STATUS_REGISTERED_REVIEW
    )
    # Desk-reject + decline_transfer must not be labeled under review just because
    # registration defaults to "submitted" and portal snapshot is missing.
    assert (
        reg.classify_status(
            email_stage="decline_transfer",
            email_text="APEN desk reject + Transfer Reminder still open",
            final_status="submitted",
        )
        == reg.STATUS_TECH_REJECT
    )
    # Author corrections / plain transfer are awaiting action, not tech-reject.
    assert (
        reg.classify_status(
            email_stage="author_corrections",
            email_text="Returned for author attention – JAMIA",
            final_status="submitted",
        )
        == reg.STATUS_AWAITING_REG
    )
    assert (
        reg.classify_status(
            email_stage="transfer",
            email_text="Transfer confirmation still open",
            final_status="submitted",
        )
        == reg.STATUS_AWAITING_REG
    )


def test_journal_portal_lookup():
    assert "jggc" in reg.journal_portal("International Journal of Greenhouse Gas Control")
    assert reg.journal_portal("", "https://www.editorialmanager.com/meas/").endswith("/")
    # Short names must not hijack longer journal keys.
    assert reg.journal_portal("Energy") == ""
    assert "enb" in reg.journal_portal("Energy & Buildings")


def test_portal_mutate_product_label_scoped_match():
    # Product label + journal hint reaches IJEPES-LoadRecal, not an unrelated ENB id.
    assert reg.portal_mutate_matches_row(
        article_id="IJEPES-LoadRecal",
        reg="IJEPES-LoadRecal",
        mutate_article="LoadRecal",
        mutate_reg="IJEPES Sent Back",
    )
    assert not reg.portal_mutate_matches_row(
        article_id="ENB-D-26-10856",
        reg="ENB-D-26-10856",
        mutate_article="LoadRecal",
        mutate_reg="IJEPES Sent Back",
    )
    assert not reg.portal_mutate_matches_row(
        article_id="loadrecal-enb",
        reg="",
        mutate_article="LoadRecal",
        mutate_reg="IJEPES Sent Back",
    )
    # Transfer-offer prose is not a Sent Back host hint (GridGuard / ADVEI).
    assert reg.portal_mutate_matches_row(
        article_id="gridguard",
        reg="EPSR-D-26-12747",
        mutate_article="GridGuard",
        mutate_reg="ADVEI transfer reminders",
    )
    # JMGM Sent Back must not attach to an unrelated HQCA-product conference row.
    assert not reg.portal_mutate_matches_row(
        article_id="s_iqim",
        reg="",
        product="hqca",
        journal="IQIM 2027",
        mutate_article="HQCA",
        mutate_reg="JMGM Sent Back",
    )
    # HQCA + JMGM hint → hqca-jmgm / JMGM-HQCA, not hqca-cibm.
    assert reg.portal_mutate_matches_row(
        article_id="hqca-jmgm",
        reg="",
        journal="Journal of Molecular Graphics and Modelling",
        mutate_article="HQCA",
        mutate_reg="JMGM Sent Back",
    )
    assert reg.portal_mutate_matches_row(
        article_id="JMGM-HQCA",
        reg="JMGM-HQCA",
        mutate_article="HQCA",
        mutate_reg="JMGM Sent Back",
    )
    assert not reg.portal_mutate_matches_row(
        article_id="hqca-cibm",
        reg="",
        journal="biomedical informatics host",
        mutate_article="HQCA",
        mutate_reg="JMGM Sent Back",
    )
    # Exact manuscript reg still wins for NPP withdraw — not a bare product slug.
    assert reg.portal_mutate_matches_row(
        article_id="NETJOURNAL-D-26-02660",
        reg="NETJOURNAL-D-26-02660",
        mutate_article="NPP-HMI",
        mutate_reg="NETJOURNAL-D-26-02660",
    )
    assert not reg.portal_mutate_matches_row(
        article_id="npp-hmi",
        reg="",
        mutate_article="NPP-HMI",
        mutate_reg="NETJOURNAL-D-26-02660",
    )
    assert not reg.portal_mutate_matches_row(
        article_id="npp-anucene-prior",
        reg="ANUCENE-D-26-01912",
        product="npp-hmi-upload",
        journal="Nuclear Engineering and Design (not current NED title-page draft)",
        mutate_article="NPP-HMI",
        mutate_reg="NETJOURNAL-D-26-02660",
    )
    # Prose mutate regs with an embedded manuscript id only attach to that id.
    assert reg.portal_mutate_matches_row(
        article_id="NETJOURNAL-D-26-02604",
        reg="NETJOURNAL-D-26-02604",
        mutate_article="NPP-HMI",
        mutate_reg="NED draft (title-page / NETJOURNAL-D-26-02604 text)",
    )
    assert not reg.portal_mutate_matches_row(
        article_id="npp-anucene-prior",
        reg="ANUCENE-D-26-01912",
        product="npp-hmi-upload",
        journal="Nuclear Engineering and Design (not current NED title-page draft)",
        mutate_article="NPP-HMI",
        mutate_reg="NED draft (title-page / NETJOURNAL-D-26-02604 text)",
    )


def test_clean_reg_ignores_placeholders():
    assert reg._clean_reg("—") == ""
    assert reg._clean_reg("-") == ""
    assert reg._clean_reg("N/A") == ""
    assert reg._clean_reg("JGGC-D-26-01307") == "JGGC-D-26-01307"


def test_export_registry_writes_xlsx(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    arts = tmp_path / "articles"
    arts.mkdir()
    (arts / "paper-drafts").mkdir()
    (arts / "paper-drafts" / "demo.md").write_text(
        "Status: proof of concept (TRL 3). Uses real USGS gauges and synthetic baselines.\n",
        encoding="utf-8",
    )
    export_dir = tmp_path / "exports" / "articles"

    (data / "articles_worklist.json").write_text(
        '{"queue":[{"id":"demo","product":"demo","title":"Demo Streamflow Paper","host":"Journal of Hydrology","status":"pending_register","assignee":"امیر طاها"}]}',
        encoding="utf-8",
    )
    (data / "articles_email_status.json").write_text('{"evidence":[]}', encoding="utf-8")
    (data / "articles_registration_status.json").write_text(
        '{"registered":[{"id":"JGGC-D-26-01307","title":"CO2 storage intervals","journal":"International Journal of Greenhouse Gas Control","status":"submitted_handling_editor","portal":"https://www.editorialmanager.com/jggc/"}]}',
        encoding="utf-8",
    )
    (data / "articles_revive_queue.json").write_text(
        '{"active_ok_do_not_resubmit":[{"id":"co2","reg":"JGGC-D-26-01307","journal":"International Journal of Greenhouse Gas Control","status":"submitted_handling_editor"}],'
        '"revive_queue":[{"id":"controltune","title":"ControlTune PI","reg":"JGGC-D-26-01308","final_status":"wrong_journal_active","revive_path":"change_journal","portal":"https://www.editorialmanager.com/jprocont/"}],'
        '"mutate_actions_awaiting_user_confirm":[]}',
        encoding="utf-8",
    )
    (data / "articles_reject_audit.json").write_text('{"ready":[]}', encoding="utf-8")
    (data / "articles_product_repo_map.json").write_text(
        '{"by_product_key":{"demo":{"repo_url":"https://github.com/parsasohrab1/articles-hydrogate-streamflow"}},"by_folder":{}}',
        encoding="utf-8",
    )
    (data / "articles_export").mkdir()
    (data / "articles_export" / "article_registry.json").write_text('{"list":[]}', encoding="utf-8")

    monkeypatch.setattr(reg, "DATA_DIR", data)
    monkeypatch.setattr(reg, "WORKLIST", data / "articles_worklist.json")
    monkeypatch.setattr(reg, "EMAIL_STATUS", data / "articles_email_status.json")
    monkeypatch.setattr(reg, "REG_STATUS", data / "articles_registration_status.json")
    monkeypatch.setattr(reg, "REVIVE_QUEUE", data / "articles_revive_queue.json")
    monkeypatch.setattr(reg, "REJECT_AUDIT", data / "articles_reject_audit.json")
    monkeypatch.setattr(reg, "PRODUCT_MAP", data / "articles_product_repo_map.json")
    monkeypatch.setattr(reg, "ARTICLE_REGISTRY", data / "articles_export" / "article_registry.json")
    monkeypatch.setattr(reg, "PORTAL_SNAPSHOT", data / "missing-portal.json")
    monkeypatch.setattr(reg, "ROWS_JSON", data / "articles_registry_rows.json")
    monkeypatch.setattr(reg, "MANUSCRIPTS", arts)
    monkeypatch.setattr(reg, "EXPORT_DIR", export_dir)
    monkeypatch.setattr(reg, "ROOT", tmp_path)

    # A formerly unnumbered audit record may receive a confirmed number.
    # Rebuild once with no other source and again with a numbered source.
    audit = {"unassigned_records": [
        {"record_id": "audit-confirmed", "reg": "JHI-D-26-01708",
         "title": "Confirmed Receipt Example", "journal": "Journal of Hospital Infection",
         "class": "receipt_confirmed", "date": "2026-12-30", "reason": "Publisher assigned number"},
        {"record_id": "audit-existing", "reg": "JGGC-D-26-01307",
         "title": "CO2 storage intervals", "journal": "International Journal of Greenhouse Gas Control",
         "class": "receipt_confirmed", "date": "2026-12-30", "reason": "Publisher assigned number"}
    ]}
    (data / "articles_gmail_decision_audit_2026-12-17.json").write_text(json.dumps(audit))
    # Historical correction receipt must not revive a later numbered removal.
    audit["items"] = [
        {"reg": "JGGC-D-26-01307", "class": "rejected_journal_fit",
         "reason": "Publisher removed numbered record", "supersedes_alias": "LEGACY-RETURN-1"}
    ]
    # Use distinct source row to demonstrate explicit alias filtering after synthesis.
    (data / "articles_email_status.json").write_text(json.dumps({"evidence":[
        {"reg":"LEGACY-RETURN-1","title":"Old correction receipt","stage":"returned_for_author_corrections"},
        {"reg":"LEGACY-RETURN-2","title":"Unrelated receipt","stage":"returned_for_author_corrections"}
    ]}))
    (data / "articles_gmail_decision_audit_2026-12-17.json").write_text(json.dumps(audit))
    filtered = reg.build_rows(manuscripts_root=arts)
    assert not any(r.get("reg") == "LEGACY-RETURN-1" for r in filtered)
    assert any(r.get("reg") == "LEGACY-RETURN-2" for r in filtered)
    assert any(r.get("reg") == "JGGC-D-26-01307" for r in filtered)
    audit.pop("items")
    (data / "articles_gmail_decision_audit_2026-12-17.json").write_text(json.dumps(audit))
    (data / "articles_email_status.json").write_text('{"evidence":[]}')
    rebuilt = reg.build_rows(manuscripts_root=arts)
    jhi = [r for r in rebuilt if r.get("reg") == "JHI-D-26-01708"]
    assert len(jhi) == 1 and jhi[0]["id"] == "audit-confirmed"
    existing = [r for r in rebuilt if r.get("reg") == "JGGC-D-26-01307"]
    assert len(existing) == 1 and existing[0]["decision_class"] == "receipt_confirmed"
    assert not any(r["id"] == "audit-existing" for r in rebuilt)

    from agent import articles_correction_tasks as corr

    monkeypatch.setattr(corr, "CORRECTION_TASKS", data / "articles_correction_tasks.json")
    monkeypatch.setattr(corr, "WORKLIST", data / "articles_worklist.json")
    monkeypatch.setattr(corr, "PLATFORM_EXPORT", data / "platform_export" / "tasks")
    monkeypatch.setattr(corr, "ROOT", tmp_path)

    info = reg.export_registry(
        export_dir=export_dir, pending_notes=["test pending"], sync_tasks=True, audit_lock=True
    )
    assert info["count"] >= 2
    latest = tmp_path / info["latest_xlsx"]
    assert latest.exists()
    wb = load_workbook(latest)
    # خلاصه is first sheet
    assert "خلاصه" in wb.sheetnames
    ws = wb["رجیستری مقالات"]
    assert ws.sheet_view.rightToLeft is True
    assert ws["A1"].value == "نام مقاله"
    assert "اقدام لازم" in [ws.cell(1, c).value for c in range(1, ws.max_column + 1)]
    headers = [ws.cell(1, c).value for c in range(1, ws.max_column + 1)]
    assert "مسئول اصلاح" in headers
    assert "نتیجه اصلاح" in headers
    assert "نام انجام‌دهنده مقاله" in headers
    assert ws.auto_filter.ref
    assert ws.freeze_panes == "A2"
    status_col = [ws.cell(1, c).value for c in range(1, ws.max_column + 1)].index("وضعیت مقاله") + 1
    statuses = {ws.cell(r, status_col).value for r in range(2, ws.max_row + 1)}
    assert reg.STATUS_REGISTERED_REVIEW in statuses
    assert reg.STATUS_CHANGE_JOURNAL in statuses
    # Conditional fill on a status cell
    assert ws.cell(2, status_col).fill.fgColor is not None
    rows_json = data / "articles_registry_rows.json"
    assert rows_json.exists()
    assert (data / "articles_correction_tasks.json").exists()
    assert info.get("correction_tasks", {}).get("created_this_run", 0) >= 1


def test_waste_management_number_keeps_only_existing_correction_task(tmp_path):
    """The author PDF identifies WM; historical JCP decline must not revive."""
    from agent import articles_correction_tasks as corr

    task_path = tmp_path / "corrections.json"
    baseline = reg.DATA_DIR / "articles_correction_tasks.json"
    task_path.write_bytes(baseline.read_bytes())
    for _ in range(2):
        rows = [r for r in reg.build_rows() if r.get("id") in
                {"audit-journal-title-10", "JCLEPRO-D-26-43484"}
                or r.get("reg") == "WM-26-5926"]
        assert len(rows) == 2
        wm = next(r for r in rows if r["reg"] == "WM-26-5926")
        assert wm["id"] == "audit-journal-title-10"
        assert wm["article_status"] == reg.STATUS_RETURNED_AUTHOR
        assert wm["correction_due"] == "2027-01-13"
        jcp = next(r for r in rows if r["reg"] == "JCLEPRO-D-26-43484")
        assert jcp["article_status"] == reg.STATUS_EDITORIAL_REJECT
        result = corr.sync_correction_tasks(rows, path=task_path,
                                            audit_lock=True, write_platform_export=False)
        active = [t for t in result["tasks"] if t.get("reg") == "WM-26-5926"]
        assert len(active) == 1
        assert active[0]["id"] == "art_corr_audit-journal-title-10"
        assert active[0]["status_en"] == "open"
        assert active[0]["due"] == "2027-01-13"
        historical = [t for t in result["tasks"] if t.get("reg") == "JCLEPRO-D-26-43484"]
        assert len(historical) == 1 and historical[0]["status_en"] == "done"
        corr.apply_tasks_to_rows(rows, result["tasks"])
        assert jcp["article_status"] == reg.STATUS_EDITORIAL_REJECT
        assert wm["article_status"] == reg.STATUS_RETURNED_AUTHOR


def test_energy_reports_numbered_returns_and_historical_venue_hold(tmp_path):
    """Dec 30 returns concern 05441/05442 only; preserve existing corrections."""
    from agent import articles_correction_tasks as corr

    task_path = tmp_path / "corrections.json"
    task_path.write_bytes((reg.DATA_DIR / "articles_correction_tasks.json").read_bytes())
    ids = {"EGYR-D-26-05441", "EGYR-D-26-05442", "EGYR-D-26-05440", "ENB-D-26-10504"}
    for _ in range(2):
        rows = [r for r in reg.build_rows() if r.get("reg") in ids]
        assert len(rows) == 4
        byreg = {r["reg"]: r for r in rows}
        for key in ("EGYR-D-26-05441", "EGYR-D-26-05442"):
            assert byreg[key]["decision_date"] == "2026-12-30"
            assert byreg[key]["article_status"] == reg.STATUS_RETURNED_AUTHOR
        assert byreg["EGYR-D-26-05440"]["decision_date"] == "2026-12-16"
        assert byreg["ENB-D-26-10504"]["article_status"] == reg.STATUS_TECH_REJECT
        result = corr.sync_correction_tasks(rows, path=task_path,
                                            audit_lock=True, write_platform_export=False)
        corr.apply_tasks_to_rows(rows, result["tasks"])
        for key in ("EGYR-D-26-05441", "EGYR-D-26-05442"):
            tasks = [t for t in result["tasks"] if t.get("reg") == key]
            assert len(tasks) == 1 and tasks[0]["id"] == "art_corr_" + key
            assert tasks[0]["status_en"] == "open" and tasks[0]["due"] == "2026-12-24"
            assert byreg[key]["article_status"] == reg.STATUS_RETURNED_AUTHOR
        enb = [t for t in result["tasks"] if t.get("reg") == "ENB-D-26-10504"]
        assert len(enb) == 1 and enb[0]["status_en"] == "open"
        assert enb[0]["required_action"] == "بررسی علمی مستقل (بدون ارسال مجدد)"
        assert byreg["ENB-D-26-10504"]["article_status"] == reg.STATUS_TECH_REJECT


def test_omicsguard_historical_aliases_stay_closed(tmp_path):
    from agent import articles_correction_tasks as corr

    task_path = tmp_path / "corrections.json"
    task_path.write_bytes((reg.DATA_DIR / "articles_correction_tasks.json").read_bytes())
    ids = {"omicsguard", "pr-2026-011017", "CMPB-D-26-10841", "CIBM-D-26-08575"}
    for _ in range(2):
        rows = [r for r in reg.build_rows() if r.get("id") in ids]
        assert len(rows) == 4
        result = corr.sync_correction_tasks(rows, path=task_path, audit_lock=True, write_platform_export=False)
        corr.apply_tasks_to_rows(rows, result["tasks"])
        byid = {r["id"]: r for r in rows}
        tasks = {t["article_id"]: t for t in result["tasks"] if t["article_id"] in ids}
        for key in ("omicsguard", "pr-2026-011017"):
            assert tasks[key]["status_en"] == "done"
            assert tasks[key]["closed_reason"] == "historical_rejected_do_not_resubmit"
            assert byid[key]["article_status"] != reg.STATUS_REGISTERED_REVIEW
        assert tasks["CMPB-D-26-10841"]["status_en"] == "open"
        assert tasks["CMPB-D-26-10841"]["due"] == "2027-01-04"
        assert tasks["CIBM-D-26-08575"]["status_en"] == "open"
