"""Access rules, the server-side counterpart of the Firestore rules the dashboard had on claude.ai.

Roles: owner (everything), admin (the dashboard's `canEdit`), member. Paths are Firestore-style:
a document has an even number of segments, a collection an odd number.

Default: every signed-in user reads and writes, except where listed below. Collection reads are filtered
document by document with `can_read`, so a collection query never leaks rows the user may not open.
"""
import re

SEG = re.compile(r"^[A-Za-z0-9_.:\-]{1,200}$")
MAX_DOC_BYTES = 1_000_000


def split(path: str):
    segs = [s for s in path.split("/") if s != ""]
    if not segs or not all(SEG.match(s) and set(s) != {"."} for s in segs):
        raise ValueError("bad path")
    return segs


def is_doc(path: str) -> bool:
    return len(split(path)) % 2 == 0


def parent_of(path: str) -> str:
    return "/".join(split(path)[:-1])


def _admin(u):
    return u["role"] in ("owner", "admin")


def _mine(data, uid):
    return bool(data) and (data.get("assignee") == uid or data.get("created_by") == uid)


# who may use each module is chosen by the owner: those lists are written by the owner only (everyone reads them to know their own access)
ACCESS_DOCS = {"article_access", "basket_access", "letters_access", "news_access", "notice_access", "patent_access",
               "phonebook_access", "scholar_access", "task_assigners"}


# values in a member's own record that grant access: only the owner or an admin may raise them
PRIVILEGED_ROLES = {"office_manager", "manager", "ceo"}


def _escalates(old, new) -> bool:
    if new is None:
        return False
    old = old or {}
    if new.get("role") in PRIVILEGED_ROLES and new.get("role") != old.get("role"):
        return True
    return bool(new.get("letters_access")) and not old.get("letters_access")


def can_read(u, path: str, data=None) -> bool:
    s, uid = split(path), u["id"]
    top = s[0]
    if top in ("scholarships",) or (top == "settings" and len(s) > 1 and s[1] == "scholar"):
        return u["role"] == "owner"                                   # the owner's personal applications
    if top in ("finance", "clients"):
        return _admin(u)                                               # includes finance/_portal (submission-portal logins)
    if top in ("reports", "mindtest", "iqtest"):                       # /<member>/items/*: the person and the owner only
        return len(s) < 2 or s[1] == uid or u["role"] == "owner"
    if top == "attendance":
        return len(s) < 2 or s[1] == uid or _admin(u)
    if top == "activity":                                              # activity/<member>/days/<date>: the person, admins and the owner
        return len(s) < 2 or s[1] == uid or _admin(u)
    if top == "members":
        return _admin(u) or (len(s) > 1 and s[1] == uid)
    if top == "tasks":
        return _admin(u) or (len(s) > 1 and _mine(data, uid))
    if top == "product_dev":                                           # maturity pipelines hold partner contact PII
        return len(s) < 2 or _admin(u) or uid in ((data or {}).get("editors") or [])
    if top == "mailreq":                                               # partner-email drafts: the author and admins
        return len(s) < 2 or _admin(u) or (data or {}).get("by") == uid
    return True


def can_write(u, path: str, old=None, new=None) -> bool:
    s, uid = split(path), u["id"]
    top = s[0]
    if top in ("scholarships",) or (top == "settings" and len(s) > 1 and s[1] == "scholar"):
        return u["role"] == "owner"
    if top in ("finance", "clients"):
        return _admin(u)
    # removing a person: the owner may delete (never edit) the records kept under that member
    if top in ("reports", "mindtest", "iqtest", "activity") and u["role"] == "owner" and old is not None and new is None:
        return len(s) > 1
    if top in ("reports", "mindtest", "iqtest"):
        return len(s) > 1 and s[1] == uid                              # nobody edits another person's report or test
    if top == "attendance":
        return len(s) > 1 and (s[1] == uid or _admin(u))
    if top == "activity":
        return len(s) > 1 and s[1] == uid                              # a member writes only their own day log
    if top == "members":
        return _admin(u) or (len(s) > 1 and s[1] == uid and not _escalates(old, new))
    if top == "tasks":
        if _admin(u):
            return True
        if old is None:
            return _mine(new, uid)
        # an existing task: your own one, or taking one nobody holds; never taking over a colleague's task
        return _mine(old, uid) or (not old.get("assignee") and _mine(new, uid))
    if top == "product_dev":                                           # create/delete: admin; update: listed editors; ACL frozen
        if _admin(u):
            return True
        if new is None or old is None:                                 # members may not create or delete pipelines
            return False
        eds_old = set(old.get("editors") or [])
        if uid not in eds_old:
            return False
        eds_new = set(new.get("editors") or [])
        if eds_new != eds_old:                                         # cannot add, remove, or clear co-editors
            return False
        return True
    if top == "settings" and len(s) > 1 and s[1] in ACCESS_DOCS:
        return u["role"] == "owner"
    if top == "mailreq":                                               # a member saves their own draft; only an admin approves or sends
        if _admin(u):
            return True
        new = new or {}
        if new.get("by") != uid:
            return False
        if old and old.get("status") in ("approved", "sent", "submitted"):
            return False
        return new.get("status") in ("draft", "submitted") and (old is None or old.get("by") == uid)
    if top == "taskclaims":                                            # a member proposes (pending); only the owner approves or rejects
        if u["role"] == "owner":
            return True
        return (new or {}).get("status") == "pending" and (new or {}).get("by") == uid and (old is None or old.get("by") == uid and old.get("status") == "pending")
    if top in ("settings", "market", "patentops"):                     # same as the claude.ai rules: members read, admins write
        return _admin(u)
    return True
