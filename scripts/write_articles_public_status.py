#!/usr/bin/env python3
"""Write a privacy-safe public freshness summary after the private article tracker succeeds."""
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "data" / "articles_daily_report.json"
OUTPUT = ROOT / "data" / "articles_public_status.json"


def read_json(path):
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def main():
    report = read_json(REPORT)
    updated = str(report.get("updated") or "")
    payload = {
        "schema_version": 1,
        "tracker_run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "report_updated_at": updated,
        "audit_lock": bool(report.get("audit_lock", True)),
        "reconciled_count": int(report.get("reconciled_count") or 0),
        "needs_remediation": int(report.get("needs_remediation") or 0),
        "do_not_resubmit": int(report.get("do_not_resubmit") or 0),
        "credential_requests_open": int(report.get("credential_requests_open") or 0),
        "articles_needing_attention_count": len(report.get("articles_needing_attention") or []),
        "source": "daily-articles GitHub Actions workflow",
        "privacy": "Aggregate counts only; no manuscript IDs, titles, email addresses, portal details, or private notes.",
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
