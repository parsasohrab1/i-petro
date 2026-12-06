"""Ensure the shared LAN guest exists. The password is random and is not printed."""
import os
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from server import db, security


def main():
    if not os.environ.get("DATABASE_URL"):
        raise SystemExit("DATABASE_URL is required")
    db.init_schema()
    pw = security.hash_password(secrets.token_urlsafe(24))
    with db.pool().connection() as c:
        c.execute(
            "INSERT INTO users (id, email, name, pw_hash, role, active) "
            "VALUES ('u_guest', 'guest@local', %s, %s, 'member', true) "
            "ON CONFLICT (id) DO UPDATE SET active = true, name = EXCLUDED.name, role = 'member'",
            ("مهمان شبکه", pw),
        )
    print("guest-ready")


if __name__ == "__main__":
    main()
