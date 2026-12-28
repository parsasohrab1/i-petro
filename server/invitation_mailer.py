"""Owner-authorized operational queue for delivery by a separate Gmail connector.

Run only on the trusted i-Petro host with DATABASE_URL set. No plaintext token
is persisted; claiming a pending invite replaces its token explicitly.
A claimed message is never silently retried after an uncertain send.
"""
import argparse
import json
import re
from ipaddress import ip_address, ip_network
from urllib.parse import urlsplit
from urllib.request import build_opener, ProxyHandler
from . import db, security

READY = ("pending", "not_configured", "public_url_required", "failed")


def check_lan(base):
    url = urlsplit(base.rstrip("/"))
    ip = ip_address(url.hostname or "")
    allowed = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    if (url.scheme not in ("http", "https") or ip.version != 4
            or not any(ip in ip_network(n) for n in allowed)
            or url.username or url.password or url.path or url.query or url.fragment):
        raise ValueError("explicit private LAN origin required")
    opener = build_opener(ProxyHandler({}))
    with opener.open(base.rstrip("/") + "/invite", timeout=5) as response:
        if response.status != 200 or "iPetro" not in response.read().decode("utf-8"):
            raise ValueError("i-Petro invitation page unavailable")
    return base.rstrip("/")


def list_pending():
    with db.pool().connection() as c:
        rows=c.execute("SELECT i.email, i.delivery_status, i.expires FROM user_invitations i "
                       "JOIN users u ON u.id=i.created_by WHERE u.role='owner' AND u.active "
                       "AND i.expires>now() AND i.delivery_status=ANY(%s) ORDER BY i.expires",
                       (list(READY),)).fetchall()
    return [{"email":e, "delivery":s, "expires":x.isoformat()} for e,s,x in rows]


def claim(email, base):
    base=check_lan(base)
    token=security.new_token()
    digest=security.token_hash(token)
    with db.pool().connection() as c:
        row=c.execute("UPDATE user_invitations i SET token_hash=%s, expires=now()+interval '72 hours', "
                      "delivery_status='gmail_prepared', delivery_channel='gmail', delivered_at=NULL, provider_message_id=NULL "
                      "FROM users u WHERE i.created_by=u.id AND u.role='owner' AND u.active AND i.email=%s "
                      "AND i.expires>now() AND i.delivery_status=ANY(%s) RETURNING i.email",
                      (digest,email,list(READY))).fetchone()
        if not row: raise ValueError("No eligible pending invitation")
    return {"email":email,"link":base+"/invite#"+token, "claim_id":digest}


def mark_sent(email, claim_id, message_id):
    if not re.fullmatch(r"[0-9a-f]{64}", claim_id) or not message_id or len(message_id)>256:
        raise ValueError("Invalid delivery confirmation")
    with db.pool().connection() as c:
        row=c.execute("UPDATE user_invitations SET delivery_status='sent', delivered_at=now(), "
                      "delivery_channel='gmail', provider_message_id=%s WHERE email=%s AND token_hash=%s "
                      "AND delivery_status='gmail_prepared' RETURNING email",
                      (message_id,email,claim_id)).fetchone()
        return bool(row)


def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="cmd",required=True)
    sub.add_parser("list")
    a=sub.add_parser("claim"); a.add_argument("--email",required=True); a.add_argument("--lan-base",required=True)
    a=sub.add_parser("mark-sent"); a.add_argument("--email",required=True); a.add_argument("--claim-id",required=True); a.add_argument("--message-id",required=True)
    args=p.parse_args()
    try:
        if args.cmd=="list": out=list_pending()
        elif args.cmd=="claim": out=claim(args.email.strip().lower(),args.lan_base)
        else: out={"recorded":mark_sent(args.email.strip().lower(),args.claim_id,args.message_id)}
        print(json.dumps(out,ensure_ascii=False))
    finally: db.close()

if __name__=="__main__": main()
