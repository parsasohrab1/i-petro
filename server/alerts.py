"""Instant message to the owner when a scholarship application is registered (Telegram and/or e-mail).

Optional: a channel with missing settings is skipped. The dashboard shows the same reminder in the page itself.
"""
import logging
import os
import smtplib
import threading
import urllib.parse
import urllib.request
from email.message import EmailMessage

log = logging.getLogger("ipetro.alerts")


def registration_message(path, old, new):
    """Return (subject, text) when this write moves a scholarship to "applied", else None."""
    parts = path.split("/")
    if len(parts) != 2 or parts[0] != "scholarships":
        return None
    if new.get("status") != "applied" or (old or {}).get("status") == "applied":
        return None
    uni = str(new.get("uni") or parts[1])[:200]
    return (f"iPetro: درخواست بورسیه ثبت شد – {uni}",
            f"درخواست «{uni}» ثبت شد.\n"
            "با دو استاد ایرانی هماهنگی لازم برای پاسخ به استعلام همین دانشگاه را پیگیری کنید.")


def _telegram(text):
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not (token and chat):
        return
    body = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
    try:
        urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", body, timeout=30).close()
    except Exception as exc:  # the exception type only: its text can contain the bot token
        log.warning("Telegram alert failed: %s", type(exc).__name__)


def _email(subject, text):
    host, user, pwd, to = (os.environ.get(k) for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "NOTIFY_EMAIL"))
    if not (host and user and pwd and to):
        return
    try:
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = user, to, " ".join(subject.split())
        msg.set_content(text)
        with smtplib.SMTP_SSL(host, int(os.environ.get("SMTP_PORT") or 465), timeout=60) as s:
            s.login(user, pwd)
            s.send_message(msg)
    except Exception as exc:
        log.warning("E-mail alert failed: %s", exc)


def _send(subject, text):
    _telegram(text)
    _email(subject, text)


def on_write(path, old, new):
    """Called after a successful write; sends in a background thread so saving is never delayed."""
    found = registration_message(path, old, new)
    if found:
        threading.Thread(target=_send, args=found, daemon=True).start()
