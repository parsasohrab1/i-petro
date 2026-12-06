"""Give every existing member profile a login, without asking them to register again."""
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
    added = 0
    with db.pool().connection() as c:
        rows = c.execute(
            "SELECT id, COALESCE(NULLIF(data->>'full_name',''), 'عضو') FROM docs WHERE parent = 'members'"
        ).fetchall()
        for uid, name in rows:
            if c.execute("SELECT 1 FROM users WHERE id = %s", (uid,)).fetchone():
                continue
            c.execute(
                "INSERT INTO users (id, email, name, pw_hash, role, active) VALUES (%s, %s, %s, %s, 'member', true)",
                (uid, uid.lower() + "@members.local", name, security.hash_password(secrets.token_urlsafe(24))),
            )
            added += 1
    print(f"member-logins-added {added}")


if __name__ == "__main__":
    main()
