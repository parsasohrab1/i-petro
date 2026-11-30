"""Password hashing (scrypt from the standard library), session tokens and response security headers."""
import hashlib
import hmac
import secrets

N, R, P = 2 ** 14, 8, 1


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    h = hashlib.scrypt(password.encode(), salt=salt, n=N, r=R, p=P, dklen=32)
    return f"scrypt${N}${R}${P}${salt.hex()}${h.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, n, r, p, salt, h = stored.split("$")
        calc = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(calc.hex(), h)
    except Exception:
        return False


def new_token() -> str:
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


# the dashboard is one inline script; the only outside hosts it needs are the fonts and the Leaflet map (with its tiles)
CSP = ("default-src 'self'; "
       "script-src 'self' 'unsafe-inline' https://cdnjs.cloudflare.com; "
       "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdnjs.cloudflare.com; "
       "font-src 'self' data: https://fonts.gstatic.com; "
       "img-src 'self' data: blob: https:; media-src 'self' data: blob:; "
       "connect-src 'self' data: blob:; frame-src 'self' blob:; "
       "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'self'")


class SecurityHeaders:
    """Plain ASGI middleware (does not buffer, so the live-update stream keeps working)."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def wrapped(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                have = {k.lower(): v for k, v in headers}
                add = {b"x-content-type-options": b"nosniff", b"referrer-policy": b"same-origin",
                       b"x-frame-options": b"SAMEORIGIN"}
                if have.get(b"content-type", b"").startswith(b"text/html"):
                    add[b"content-security-policy"] = CSP.encode()
                if scope["path"].startswith("/api/") and b"cache-control" not in have:
                    add[b"cache-control"] = b"no-store"
                headers += [(k, v) for k, v in add.items() if k not in have]
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, wrapped)
