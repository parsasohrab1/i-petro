"""Journal-portal credential gate.

Hard rules (enforced by this module):
- Never write usernames/passwords into the repository or into data/*.json.
- Ask the user when login is blocked; continue only after credentials are supplied
  via environment variables or an interactive prompt (in-memory only).
- Never submit, withdraw, or approve a manuscript in a portal without an explicit
  user confirmation flag for that action.
"""
from __future__ import annotations

import getpass
import os
import re
from dataclasses import dataclass
from typing import Optional


FORBIDDEN_ACTIONS = frozenset({
    "submit",
    "withdraw",
    "approve",
    "confirm_pdf",
    "transfer_accept",
    "delete_submission",
})


_ENV_SAFE = re.compile(r"[^A-Z0-9]+")


def env_prefix(portal_id: str) -> str:
    slug = _ENV_SAFE.sub("_", (portal_id or "portal").upper()).strip("_") or "PORTAL"
    return f"JOURNAL_PORTAL_{slug}"


@dataclass
class CredentialRequest:
    portal_id: str
    portal_url: str
    reason: str
    username_hint: str = ""

    def instruction_fa(self) -> str:
        p = env_prefix(self.portal_id)
        hint = f" (نام کاربری قبلی: {self.username_hint})" if self.username_hint else ""
        return (
            f"ورود به پورتال «{self.portal_id}» مسدود است{hint}.\n"
            f"آدرس: {self.portal_url}\n"
            f"دلیل: {self.reason}\n"
            f"نام کاربری و رمز را فقط در محیط اجرا وارد کنید؛ در فایل/ریپو ذخیره نمی‌شود.\n"
            f"  export {p}_USER='...'\n"
            f"  export {p}_PASSWORD='...'\n"
            f"سپس دوباره: python -m agent articles-daily --continue-portal {self.portal_id}"
        )

    def to_public_dict(self) -> dict:
        """Safe to persist: no password, optional username hint only."""
        return {
            "portal_id": self.portal_id,
            "portal_url": self.portal_url,
            "reason": self.reason,
            "username_hint": self.username_hint,
            "env_user": f"{env_prefix(self.portal_id)}_USER",
            "env_password": f"{env_prefix(self.portal_id)}_PASSWORD",
            "status": "awaiting_user",
        }


@dataclass
class RuntimeCredentials:
    portal_id: str
    username: str
    password: str


def load_runtime_credentials(portal_id: str, *, prompt: bool = False) -> Optional[RuntimeCredentials]:
    """Load credentials from env (preferred) or optional interactive prompt.

    Values are never written to disk by this function.
    """
    p = env_prefix(portal_id)
    user = os.environ.get(f"{p}_USER") or os.environ.get("JOURNAL_PORTAL_USER")
    password = os.environ.get(f"{p}_PASSWORD") or os.environ.get("JOURNAL_PORTAL_PASSWORD")
    if user and password:
        return RuntimeCredentials(portal_id=portal_id, username=user, password=password)
    if not prompt:
        return None
    print(CredentialRequest(portal_id, "", "interactive login").instruction_fa())
    user = input("portal username: ").strip()
    password = getpass.getpass("portal password (not stored): ")
    if not user or not password:
        return None
    # Keep only in process env for this run; still never written to files.
    os.environ[f"{p}_USER"] = user
    os.environ[f"{p}_PASSWORD"] = password
    return RuntimeCredentials(portal_id=portal_id, username=user, password=password)


def assert_action_allowed(action: str, *, user_confirmed: bool) -> None:
    action = (action or "").strip().lower()
    if action in FORBIDDEN_ACTIONS and not user_confirmed:
        raise PermissionError(
            f"Refusing portal action '{action}' without explicit user confirmation. "
            "Pass --user-confirm-action only after the user approved this exact action."
        )


def scrub_secrets(text: str) -> str:
    """Redact common secret patterns before writing logs/reports."""
    if not text:
        return text
    out = text
    for key in ("PASSWORD", "PASSWD", "SECRET", "TOKEN", "API_KEY"):
        out = re.sub(rf"({key}\s*[=:]\s*)(\S+)", r"\1***", out, flags=re.I)
    return out
