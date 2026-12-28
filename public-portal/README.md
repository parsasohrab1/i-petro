# i-Petro public member portal

A small, RTL, mobile-friendly public entry point for the existing authenticated i-Petro application. It contains no staff records, database snapshots, login form, credentials, or registration tokens. Authentication takes place on the existing FastAPI application's own HTTPS origin, so its HttpOnly Secure session cookie and role checks remain same-origin. Users do not need GitHub or ChatGPT accounts.

## Publish from GitHub

1. In repository Settings → Pages, select **GitHub Actions** as the source.
2. In Settings → Secrets and variables → Actions → Variables, set the optional repository variable `IPETRO_PUBLIC_ORIGIN` to the verified public HTTPS application origin. The default intended address is `https://ipetro.petropala.com`; the default does not establish a DNS record, certificate or running service.
3. Run **Publish i-Petro member portal** or push a change in this directory. The workflow uploads only the generated `index.html` and `.nojekyll`, not the rest of the repository. The intended Pages URL is `https://parsasohrab1.github.io/i-petro/` after GitHub confirms deployment.

## Operate the real application

GitHub Pages is static hosting; it cannot run FastAPI or PostgreSQL. Deploy the application using [deploy/README.md](../deploy/README.md) to a public HTTPS-capable host, or configure a persistent authorized HTTPS reverse proxy to a continuously running host. Set `PUBLIC_BASE_URL` to that exact origin, `OPEN_ACCESS=0`, `COOKIE_SECURE=1`. Existing accounts and permissions remain in the database; securely migrate the existing database if moving hosts, rather than creating duplicate accounts.

Do not expose PostgreSQL, the unencrypted LAN port or open name-picker mode to the internet. Use the same HTTPS origin for invite links and dashboard API requests. Verify certificate validity, a successful GET /healthz and /login, and an authenticated owner and member login from an independent network. Reissue invitations only after the public URL works; local links cannot be reached from other networks.

## Local build

```sh
python -m unittest discover -s public-portal -p 'test_*.py'
python public-portal/build.py --origin https://ipetro.petropala.com --output /tmp/ipetro-portal
python -m http.server 8080 --directory /tmp/ipetro-portal
```
