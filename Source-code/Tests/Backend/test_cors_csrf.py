"""Identity & Auth Stage 2 — CORS + CSRF origin-allowlist.

Falsifiable question this stage exists to answer (AGENTS.md): does the
session cookie survive a real cross-site round trip, not just "the server
starts"? The actual cross-site proof lives in `Tests/E2E/` (real browsers,
two distinct hostnames, a real cookie). This file is the narrower,
fast-running check that sits underneath that: given the allowlist
`app/main.py` wires up, does CORS answer preflight correctly, and does the
CSRF middleware (`app/core/csrf.py`) actually gate mutating requests by
origin — in isolation from a real browser?

`test_login_allowed_origin_clears_csrf_and_reaches_the_real_route` is the
one test here that needs the real app and a real Postgres (same
`conftest.py` fixtures as `test_identity_stage1.py`), because the only way
to prove the CSRF middleware isn't *also* rejecting legitimate
same-allowlist traffic is to let a request all the way through it — a
mock would just prove the mock behaves as written. Everything else here
needs no DB: a CSRF rejection, by design, never reaches a DB-dependent
route.
"""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Backend"))

from app.main import app  # noqa: E402

ALLOWED_ORIGIN = "http://localhost:5173"  # app/core/config.py's dev default
DISALLOWED_ORIGIN = "https://evil.example.com"

sync_client = TestClient(app)


def test_cors_preflight_allowed_origin_gets_credentialed_headers() -> None:
    """A real Vite dev origin's preflight must get both headers `fetch`'s
    `credentials: "include"` (lib/api/client.ts) depends on — missing
    either one and the browser discards the cookie-bearing response even
    though the server behaved correctly."""
    response = sync_client.options(
        "/api/identity/login",
        headers={
            "Origin": ALLOWED_ORIGIN,
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    assert response.headers["access-control-allow-credentials"] == "true"


def test_cors_preflight_disallowed_origin_gets_no_credentialed_headers() -> None:
    """CORSMiddleware doesn't *error* on a disallowed origin's preflight —
    it just omits the headers that would let the browser trust the
    response, which is what actually blocks it client-side."""
    response = sync_client.options(
        "/api/identity/login",
        headers={
            "Origin": DISALLOWED_ORIGIN,
            "Access-Control-Request-Method": "POST",
        },
    )
    assert "access-control-allow-origin" not in response.headers


@pytest.mark.parametrize(
    "headers",
    [
        pytest.param({"Origin": DISALLOWED_ORIGIN}, id="mismatched-origin"),
        pytest.param(
            {"Referer": f"{DISALLOWED_ORIGIN}/some-page"},
            id="mismatched-referer-no-origin",
        ),
        pytest.param({}, id="no-origin-or-referer-at-all"),
    ],
)
def test_login_post_rejected_by_csrf_middleware(headers: dict[str, str]) -> None:
    """The actual CSRF defense (Implementation doc §8): none of these
    should reach fastapi-users' login logic at all — they should be
    stopped by `OriginAllowlistMiddleware` before anything DB-related
    runs, which is why this test needs no DB fixture to pass."""
    response = sync_client.post(
        "/api/identity/login",
        headers=headers,
        data={"username": "a@b.example", "password": "whatever"},
    )
    assert response.status_code == 403
    assert response.json() == {"detail": "csrf_origin_rejected"}


async def test_login_post_falls_back_to_referer_when_origin_missing(async_client) -> None:
    """Some browser-originated requests omit `Origin` but keep `Referer`
    (a plain HTML form submission, not a `fetch` call) — the middleware
    should accept that as proof of same-allowlist origin too.

    Takes the `async_client` fixture only for its side effect (the
    DB-dependency override + rolled-back transaction) — it can't be used
    directly to send the request because it always attaches a default
    `Origin` header (see `conftest.py`), and this test needs that header
    genuinely absent, not just overridden, to prove the `Referer`
    fallback path specifically.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="https://testserver") as client:
        response = await client.post(
            "/api/identity/login",
            headers={"Referer": f"{ALLOWED_ORIGIN}/login"},
            data={"username": "a@b.example", "password": "whatever"},
        )

    # Not a CSRF rejection — bad credentials (no such user) is the real,
    # expected failure here, proving CSRF wasn't what stopped it.
    assert response.status_code == 400
    assert response.json()["detail"] == "LOGIN_BAD_CREDENTIALS"


async def test_login_allowed_origin_clears_csrf_and_reaches_the_real_route(async_client) -> None:
    """End-to-end through the middleware stack *and* the real route: an
    allowed-origin POST with bad credentials must fail for fastapi-users'
    own reason (400 invalid credentials), never for the CSRF 403 — proving
    the allowlist doesn't collaterally block its own allowed traffic."""
    response = await async_client.post(
        "/api/identity/login",
        headers={"Origin": ALLOWED_ORIGIN},
        data={"username": "nobody@example.com", "password": "wrong-password"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "LOGIN_BAD_CREDENTIALS"
