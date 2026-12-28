"""Render only the public entry page; never copy dashboard data or credentials."""
import argparse
import ipaddress
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent


def validate_origin(value: str) -> str:
    try:
        url = urlsplit(value.strip())
        host = url.hostname or ""
        if (url.scheme != "https" or not host or url.username or url.password
                or url.path not in ("", "/") or url.query or url.fragment
                or url.port is not None or not re.fullmatch(r"[a-z0-9.-]+", host)
                or "." not in host or host.endswith((".local", ".localhost", ".internal", ".test"))):
            raise ValueError
        try:
            ipaddress.ip_address(host)
        except ValueError:
            pass
        else:
            raise ValueError
    except ValueError:
        raise ValueError("IPETRO_PUBLIC_ORIGIN must be a public HTTPS DNS origin without a path") from None
    return "https://" + host


def build(origin: str, dest: Path) -> None:
    origin = validate_origin(origin)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "index.html").write_text(
        (ROOT / "index.html").read_text(encoding="utf-8").replace("__IPETRO_ORIGIN__", origin),
        encoding="utf-8",
    )
    (dest / ".nojekyll").touch()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--origin", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    build(args.origin, args.output)
