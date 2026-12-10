"""CSRF origin-allowlist middleware.

Identity & Auth Implementation doc §8 ("What No Library Gives You Here")
originally called this out by name as `CookieTransport`'s `SameSite=None`
(auth.py) throwing away the browser's own SameSite CSRF protection, which
was load-bearing while the session transport was a cookie (required for
the real Vercel/Render split). **Updated 2026-12-10 (§12):** the session
transport is now `BearerTransport` — a header the frontend attaches
explicitly, not an ambient credential the browser auto-sends — so the
original forged-cross-site-cookie attack this middleware was built for no
longer applies to `/api/identity/*`. The middleware is left in place
unchanged anyway, as defense-in-depth for every other mutating route
(and for any future cookie-based credential this app adds), and because
`Tests/Backend/test_cors_csrf.py` already relies on it independent of
which auth transport is in use. `CORSMiddleware` (wired alongside this in
`app/main.py`) does not fill that gap on its own — it only controls
whether the *browser* is allowed to read a cross-origin *response*; it
does not stop a cross-site page from sending the mutating request in the
first place (a "simple" POST reaches this server and runs, whether or not
CORS would have let the attacker's page see the result).

This middleware is Stage 2's actual CSRF defense: reject any unsafe-method
request whose origin isn't on the same allowlist CORS uses. GET/HEAD are
left alone (not expected to mutate state); OPTIONS is left alone because
it's the CORS preflight itself, answered by CORSMiddleware before this
check would ever help.

Checks `Origin` first, falling back to the `Referer` header's origin —
some browser-generated requests (notably a plain HTML form POST, as
opposed to `fetch`) omit `Origin` on same-origin navigations but still
send `Referer`. A request with neither header is rejected: every real
browser request this API expects to receive (fetch with
`credentials: "include"`, per `lib/api/client.ts`) sends at least one.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from urllib.parse import urlparse

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp

_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


def _origin_of(url: str) -> str | None:
    """`scheme://host[:port]` of a URL, or None if it doesn't parse as one."""
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return None
    return f"{parsed.scheme}://{parsed.netloc}"


class OriginAllowlistMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, allowed_origins: list[str]) -> None:
        super().__init__(app)
        # Set membership, not list scanning — this runs on every mutating
        # request, and the allowlist can grow (multiple Vercel preview
        # origins, say) without this check getting slower.
        self._allowed_origins = frozenset(allowed_origins)

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        if request.method in _SAFE_METHODS:
            return await call_next(request)

        origin = request.headers.get("origin")
        if origin is None:
            referer = request.headers.get("referer")
            origin = _origin_of(referer) if referer else None

        if origin is None or origin not in self._allowed_origins:
            return JSONResponse(
                {"detail": "csrf_origin_rejected"},
                status_code=403,
            )

        return await call_next(request)
