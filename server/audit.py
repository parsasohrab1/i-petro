"""Audit trail: who logged in and who changed what. Read it with  python -m server.manage audit"""
from . import db


def client_ip(request) -> str:
    return request.client.host if request.client else "?"


def record(c, actor, action, path=None, ip=None):
    """Writes inside the caller's transaction, so a change and its trail are saved together."""
    c.execute("INSERT INTO audit (actor, action, path, ip) VALUES (%s, %s, %s, %s)", (actor, action, path, ip))


def log(actor, action, path=None, ip=None):
    with db.pool().connection() as c:
        record(c, actor, action, path, ip)
