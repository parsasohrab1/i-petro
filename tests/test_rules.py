from server import rules


def _u(role, uid="u1"):
    return {"id": uid, "role": role}


def test_market_and_patentops_are_admin_write():
    for top in ("market", "patentops", "settings"):
        p = f"{top}/data"
        assert rules.can_write(_u("admin"), p) and rules.can_write(_u("owner"), p)
        assert not rules.can_write(_u("member"), p)
        assert rules.can_read(_u("member"), p)


def test_member_collections_stay_open():
    for p in ("tracking/tn_1", "tasksdeleted/t1", "artedits/a"):
        assert rules.can_write(_u("member"), p)
    # mailreq: member may only write their own draft/submitted payload
    draft = {"by": "u1", "status": "draft"}
    assert rules.can_write(_u("member", "u1"), "mailreq/t__en", None, draft)
    assert not rules.can_write(_u("member", "u1"), "mailreq/t__en")
    assert not rules.can_write(_u("member", "u2"), "mailreq/t__en", None, draft)


def test_activity_log_is_private_to_member_and_owner():
    p = "activity/u1/days/2026-01-01"
    assert rules.can_write(_u("member", "u1"), p) and not rules.can_write(_u("member", "u2"), p)
    assert not rules.can_write(_u("owner", "o"), p)
    assert rules.can_read(_u("member", "u1"), p) and rules.can_read(_u("owner", "o"), p)
    assert not rules.can_read(_u("member", "u2"), p)
    # admins may read activity logs (with owner)
    assert rules.can_read(_u("admin", "a"), p)


def test_access_lists_are_owner_write():
    for d in ("article_access", "task_assigners", "notice_access"):
        p = f"settings/{d}"
        assert rules.can_write(_u("owner"), p)
        assert not rules.can_write(_u("admin"), p) and not rules.can_write(_u("member"), p)
        assert rules.can_read(_u("member"), p)


def test_task_claims_only_owner_decides():
    p = "taskclaims/c1"
    pend = {"by": "u1", "status": "pending"}
    assert rules.can_write(_u("member", "u1"), p, None, pend)
    assert not rules.can_write(_u("member", "u2"), p, None, pend)
    assert not rules.can_write(_u("member", "u1"), p, pend, {**pend, "status": "approved"})
    assert rules.can_write(_u("owner", "o"), p, pend, {**pend, "status": "approved"})


def test_owner_may_delete_but_not_edit_a_removed_members_records():
    for p in ("reports/u1/items/a", "mindtest/u1/items/result", "iqtest/u1/items/result", "activity/u1/days/d"):
        assert rules.can_write(_u("owner", "o"), p, {"x": 1}, None)
        assert not rules.can_write(_u("owner", "o"), p, {"x": 1}, {"x": 2})
        assert not rules.can_write(_u("admin", "a"), p, {"x": 1}, None)
        assert not rules.can_write(_u("member", "u2"), p, {"x": 1}, None)



def test_iqtest_is_private_to_person_and_owner():
    p = "iqtest/u1/items/result"
    assert rules.can_read(_u("member", "u1"), p) and rules.can_read(_u("owner", "o"), p)
    assert not rules.can_read(_u("member", "u2"), p) and not rules.can_read(_u("admin", "a"), p)
    assert rules.can_write(_u("member", "u1"), p, None, {"score": 8})
    assert not rules.can_write(_u("owner", "o"), p, None, {"score": 8})
    assert rules.can_write(_u("owner", "o"), p, {"score": 8}, None)
    assert not rules.can_write(_u("admin", "a"), p, {"score": 8}, None)


def test_member_cannot_take_over_a_colleagues_task():
    bobs = {"assignee": "u2", "created_by": "a"}
    mine = {"assignee": "u1", "created_by": "a"}
    free = {"assignee": "", "created_by": "a"}
    m = _u("member", "u1")
    assert not rules.can_write(m, "tasks/t", bobs, {**bobs, "assignee": "u1"})
    assert not rules.can_write(m, "tasks/t", bobs, None)
    assert rules.can_write(m, "tasks/t", free, {**free, "assignee": "u1"})
    assert rules.can_write(m, "tasks/t", mine, {**mine, "status": "done"})
    assert rules.can_write(m, "tasks/t", None, {"assignee": "u2", "created_by": "u1"})
    assert rules.can_write(_u("admin", "a"), "tasks/t", bobs, mine)


def test_member_cannot_raise_own_access():
    m, p = _u("member", "u1"), "members/u1"
    assert rules.can_write(m, p, None, {"full_name": "A", "role": "member", "team": "ai"})
    assert not rules.can_write(m, p, None, {"role": "ceo"})
    assert not rules.can_write(m, p, {"role": "member"}, {"role": "office_manager"})
    assert not rules.can_write(m, p, {}, {"letters_access": True})
    assert rules.can_write(m, p, {"role": "manager"}, {"role": "manager", "phone": "1"})
    assert rules.can_write(_u("admin", "a"), p, {"role": "member"}, {"role": "manager"})


def test_phonebook_requires_explicit_access_for_non_admin_members():
    p = "phonebook/contact-1"
    member = _u("member", "u1")
    assert not rules.can_read(member, p)
    assert not rules.can_write(member, p, None, {"company": "A"})
    granted = {**member, "phonebook_ids": ["u1"]}
    assert rules.can_read(granted, p)
    assert rules.can_write(granted, p, None, {"company": "A"})
    assert rules.can_read(_u("admin"), p) and rules.can_write(_u("admin"), p)
    assert rules.can_read(_u("owner"), p) and rules.can_write(_u("owner"), p)


def test_phonebook_member_can_delete_only_own_records():
    member = {**_u("member", "u1"), "phonebook_ids": ["u1"]}
    own = {"created_by": "u1", "company": "A"}
    other = {"created_by": "u2", "company": "B"}
    assert rules.can_write(member, "phonebook/own", own, None)
    assert not rules.can_write(member, "phonebook/other", other, None)
    assert rules.can_write(member, "phonebook/other", other, {"created_by": "u2", "company": "B2"})


def test_tab_access_lists_restrict_reads_and_writes_per_workspace():
    user = {**_u("member", "u1"), "tab_access": {"market": ["u1"], "events": ["u2"]}}
    assert rules.can_read(user, "market/data/tenders/t1")
    assert not rules.can_read(user, "market/data/events/e1")
    assert not rules.can_write(user, "market/data/events/e1", None, {"name": "x"})
    assert rules.can_read(_u("owner"), "market/data/events/e1")
    assert rules.can_write(_u("owner"), "market/data/events/e1", None, {"name": "x"})


def test_tab_access_missing_doc_preserves_legacy_default():
    user = _u("member", "u1")
    assert rules.can_read(user, "market/data/tenders/t1")
    # Market writes remain admin-only under the pre-existing rules; Events writes remain open.
    assert not rules.can_write(user, "market/data/tenders/t1", None, {"title": "x"})
    assert rules.can_write(user, "events/e1", None, {"name": "x"})


def test_erp_tab_access_is_additional_to_phonebook_allow_list():
    user = {**_u("member", "u1"), "tab_access": {"erp": ["u1"]}, "phonebook_ids": ["u1"]}
    assert rules.can_read(user, "phonebook/c1")
    denied = {**user, "tab_access": {"erp": ["u2"]}}
    assert not rules.can_read(denied, "phonebook/c1")
    assert not rules.can_write(denied, "phonebook/c1", None, {"created_by": "u1"})


def test_all_main_workspace_access_docs_are_owner_managed():
    expected = {
        "content_access", "market_access", "events_access",
        "erp_access", "bpms_access", "investors_access",
    }
    assert expected.issubset(rules.ACCESS_DOCS)
    assert rules.tab_for_path(["market", "data", "events", "e1"]) == "events"
    assert rules.tab_for_path(["market", "data", "investors", "i1"]) == "investors"
    assert rules.tab_for_path(["market", "data", "tenders", "t1"]) == "market"


def test_letters_access_legacy_office_grants_are_preserved():
    denied = {**_u("member", "u1"), "tab_access": {"letters": []}}
    office = {**denied, "member_role": "office_manager"}
    explicit = {**denied, "letters_access": True}
    assert not rules.can_read(denied, "letters_archive/l1")
    assert rules.can_read(office, "letters_archive/l1")
    assert rules.can_read(explicit, "letters_archive/l1")


def test_personal_mailreq_drafts_remain_available_without_letters_tab():
    user = {**_u("member", "u1"), "tab_access": {"letters": []}}
    assert rules.can_read(user, "mailreq/draft-1", {"by": "u1"})
    assert not rules.can_read(user, "letters_archive/letter-1")


def test_own_tasks_remain_available_when_bpms_tab_is_restricted():
    user = {**_u("member", "u1"), "tab_access": {"bpms": []}}
    own = {"assignee": "u1", "created_by": "u2", "title": "Article task"}
    other = {"assignee": "u2", "created_by": "u2", "title": "Other task"}
    assert rules.can_read(user, "tasks/t1", own)
    assert not rules.can_read(user, "tasks/t2", other)
    assert rules.can_write(user, "tasks/t1", own, {**own, "status": "doing"})
