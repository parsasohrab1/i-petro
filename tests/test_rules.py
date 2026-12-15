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
    for p in ("tracking/tn_1", "phonebook/x", "tasksdeleted/t1", "artedits/a"):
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


def test_product_dev_is_editor_gated():
    p = "product_dev/neuropredict"
    doc = {"product_id": "neuropredict", "editors": ["u1", "u3"], "partners": []}
    assert rules.can_read(_u("admin", "a"), p, doc)
    assert rules.can_read(_u("member", "u1"), p, doc)
    assert not rules.can_read(_u("member", "u2"), p, doc)
    assert rules.can_write(_u("admin", "a"), p, None, doc)
    assert not rules.can_write(_u("member", "u1"), p, None, doc)  # only admin creates
    assert rules.can_write(_u("member", "u1"), p, doc, {**doc, "stage": "tech"})
    assert not rules.can_write(_u("member", "u2"), p, doc, {**doc, "stage": "tech"})
    # editor may not add, remove, or clear co-editors, and may not delete
    assert not rules.can_write(
        _u("member", "u1"), p, doc, {**doc, "editors": ["u1", "u2"]}
    )
    assert not rules.can_write(
        _u("member", "u1"), p, doc, {**doc, "editors": ["u1"]}
    )
    assert not rules.can_write(_u("member", "u1"), p, doc, {**doc, "editors": []})
    assert not rules.can_write(_u("member", "u1"), p, doc, None)
    assert rules.can_write(_u("admin", "a"), p, doc, None)


def test_member_cannot_raise_own_access():
    m, p = _u("member", "u1"), "members/u1"
    assert rules.can_write(m, p, None, {"full_name": "A", "role": "member", "team": "ai"})
    assert not rules.can_write(m, p, None, {"role": "ceo"})
    assert not rules.can_write(m, p, {"role": "member"}, {"role": "office_manager"})
    assert not rules.can_write(m, p, {}, {"letters_access": True})
    assert rules.can_write(m, p, {"role": "manager"}, {"role": "manager", "phone": "1"})
    assert rules.can_write(_u("admin", "a"), p, {"role": "member"}, {"role": "manager"})
