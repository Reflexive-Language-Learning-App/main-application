"""Hybrid session transport (doc §13, commit 87327ad): cookie default,
bearer fallback, opt-in "both".

Falsifiable question (AGENTS.md): *can a session be used through any
transport other than the one it was issued for — in particular, can a
"both" session be downgraded to cookie-only or bearer-only — and do
rotation, reuse detection and logout revocation still hold on the
cookie path?* Each test below is one way that could fail.

Same harness as the other identity tests: real ASGI app, real Postgres,
one rolled-back transaction per test (`conftest.py`). The client's base
URL is https, so httpx's jar stores and returns the `Secure` cookies the
way a browser on the same site would. It does NOT reproduce a real
cross-site browser (ITP, SameSite enforcement) — §13 "Known limits"
already names the Stage 2 E2E harness as the place for that.
"""

from uuid import uuid4

from fastapi import Depends

from app.main import app
from app.modules.identity.auth import (
    BOUND_PREFIX,
    PROBE_COOKIE_NAME,
    REFRESH_COOKIE_NAME,
    SESSION_COOKIE_NAME,
    bearer_proof,
)
from app.modules.identity.routes import fastapi_users

PASSWORD = "a-reasonably-long-passphrase-123"

_current_user = fastapi_users.current_user(active=True)


# Own debug route rather than importing stage 1's, so this module runs on
# its own. Attached to the shared app at import time, never to routes.py.
@app.get("/_debug/hybrid-whoami")
async def _hybrid_whoami(user=Depends(_current_user)) -> dict[str, str]:
    return {"email": user.email}


WHOAMI = "/_debug/hybrid-whoami"


# --- helpers ---------------------------------------------------------------


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _cookie(client, name: str) -> str | None:
    """Read a cookie from the jar by name, whatever path it was set on."""
    for c in client.cookies.jar:
        if c.name == name:
            return c.value
    return None


async def _register(client) -> str:
    email = f"hybrid-{uuid4().hex}@example.com"
    r = await client.post("/api/identity/register", json={"email": email, "password": PASSWORD})
    assert r.status_code == 201, r.text
    return email


async def _cookie_login(client) -> str:
    email = await _register(client)
    r = await client.post(
        "/api/identity/cookie/login", data={"username": email, "password": PASSWORD}
    )
    assert r.status_code == 204, r.text
    return email


async def _both_session(client) -> tuple[str, str]:
    """Cookie login, then switch to "both". Returns (email, bearer proof)."""
    email = await _cookie_login(client)
    r = await client.post("/api/identity/session/transport", json={"transport": "both"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["transport"] == "both"
    return email, body["access_token"]


# --- cookie probe ----------------------------------------------------------


async def test_cookie_probe_reports_true_when_cookie_comes_back(async_client) -> None:
    r = await async_client.post("/api/identity/session/cookie-probe")
    assert r.status_code == 204
    assert _cookie(async_client, PROBE_COOKIE_NAME)

    r = await async_client.get("/api/identity/session/cookie-probe")
    assert r.status_code == 200
    assert r.json() == {"cookies_work": True}
    # The check also deletes the throwaway cookie.
    assert _cookie(async_client, PROBE_COOKIE_NAME) is None


async def test_cookie_probe_reports_false_without_the_cookie(async_client) -> None:
    """Stands in for a browser that dropped the cookie (Safari/ITP)."""
    r = await async_client.get("/api/identity/session/cookie-probe")
    assert r.json() == {"cookies_work": False}


async def test_cookie_probe_creates_no_session(async_client) -> None:
    await async_client.post("/api/identity/session/cookie-probe")
    assert _cookie(async_client, SESSION_COOKIE_NAME) is None
    r = await async_client.get(WHOAMI)
    assert r.status_code == 401


# --- cookie mode -----------------------------------------------------------


async def test_cookie_login_sets_httponly_cookies_and_returns_no_token(async_client) -> None:
    email = await _register(async_client)
    r = await async_client.post(
        "/api/identity/cookie/login", data={"username": email, "password": PASSWORD}
    )
    assert r.status_code == 204, r.text
    assert r.content == b""  # nothing JS could read

    set_cookies = r.headers.get_list("set-cookie")
    session_hdr = next(h for h in set_cookies if h.startswith(SESSION_COOKIE_NAME + "="))
    refresh_hdr = next(h for h in set_cookies if h.startswith(REFRESH_COOKIE_NAME + "="))
    for hdr in (session_hdr, refresh_hdr):
        lowered = hdr.lower()
        assert "httponly" in lowered
        assert "secure" in lowered
        assert "samesite=none" in lowered
    # Refresh cookie is scoped to the cookie routes, not sent everywhere.
    assert "path=/api/identity/cookie" in refresh_hdr.lower()

    r = await async_client.get(WHOAMI)
    assert r.status_code == 200
    assert r.json()["email"] == email


async def test_cookie_login_rejects_bad_password_and_sets_no_cookie(async_client) -> None:
    email = await _register(async_client)
    r = await async_client.post(
        "/api/identity/cookie/login", data={"username": email, "password": "wrong-" + PASSWORD}
    )
    assert r.status_code == 400
    assert r.json()["detail"] == "LOGIN_BAD_CREDENTIALS"
    assert _cookie(async_client, SESSION_COOKIE_NAME) is None


async def test_session_endpoint_reports_cookie_transport(async_client) -> None:
    email = await _cookie_login(async_client)
    r = await async_client.get("/api/identity/session")
    assert r.status_code == 200
    assert r.json() == {"email": email, "transport": "cookie"}


async def test_session_endpoint_reports_bearer_transport(async_client) -> None:
    email = await _register(async_client)
    r = await async_client.post(
        "/api/identity/login", data={"username": email, "password": PASSWORD}
    )
    access = r.json()["access_token"]
    r = await async_client.get("/api/identity/session", headers=_bearer(access))
    assert r.json() == {"email": email, "transport": "bearer"}


async def test_cookie_refresh_rotates_both_cookies(async_client) -> None:
    await _cookie_login(async_client)
    old_access = _cookie(async_client, SESSION_COOKIE_NAME)
    old_refresh = _cookie(async_client, REFRESH_COOKIE_NAME)

    r = await async_client.post("/api/identity/cookie/refresh")
    assert r.status_code == 204, r.text

    assert _cookie(async_client, SESSION_COOKIE_NAME) != old_access
    assert _cookie(async_client, REFRESH_COOKIE_NAME) != old_refresh
    assert (await async_client.get(WHOAMI)).status_code == 200


async def test_cookie_refresh_without_cookie_is_rejected(async_client) -> None:
    r = await async_client.post("/api/identity/cookie/refresh")
    assert r.status_code == 401
    assert r.json()["detail"] == "REFRESH_TOKEN_INVALID"


async def test_cookie_refresh_reuse_revokes_family_and_clears_cookies(async_client) -> None:
    """RFC 9700 reuse detection, on the cookie path."""
    await _cookie_login(async_client)
    stolen = _cookie(async_client, REFRESH_COOKIE_NAME)

    r = await async_client.post("/api/identity/cookie/refresh")
    assert r.status_code == 204
    legit_refresh = _cookie(async_client, REFRESH_COOKIE_NAME)

    # Attacker replays the already-rotated refresh token.
    async_client.cookies.set(REFRESH_COOKIE_NAME, stolen, path="/api/identity/cookie")
    r = await async_client.post("/api/identity/cookie/refresh")
    assert r.status_code == 401
    assert r.json()["detail"] == "REFRESH_TOKEN_INVALID"
    assert _cookie(async_client, SESSION_COOKIE_NAME) is None  # cleared

    # The legitimate holder's newer refresh token is dead too.
    async_client.cookies.set(REFRESH_COOKIE_NAME, legit_refresh, path="/api/identity/cookie")
    r = await async_client.post("/api/identity/cookie/refresh")
    assert r.status_code == 401


async def test_cookie_logout_clears_cookies_and_revokes_everything(async_client) -> None:
    await _cookie_login(async_client)
    access = _cookie(async_client, SESSION_COOKIE_NAME)
    refresh = _cookie(async_client, REFRESH_COOKIE_NAME)

    r = await async_client.post("/api/identity/logout")
    assert r.status_code == 204, r.text
    assert _cookie(async_client, SESSION_COOKIE_NAME) is None
    assert _cookie(async_client, REFRESH_COOKIE_NAME) is None

    # Replaying the old values (as if the delete never reached the browser).
    async_client.cookies.set(SESSION_COOKIE_NAME, access, path="/")
    assert (await async_client.get(WHOAMI)).status_code == 401
    async_client.cookies.set(REFRESH_COOKIE_NAME, refresh, path="/api/identity/cookie")
    assert (await async_client.post("/api/identity/cookie/refresh")).status_code == 401


async def test_plain_cookie_token_also_works_as_bearer_header(async_client) -> None:
    """Plain tokens are the same kind on both plain backends, so this one
    is *expected* to work — documenting it so a reviewer can decide
    whether that's intended (it's the same opaque token, §13)."""
    await _cookie_login(async_client)
    access = _cookie(async_client, SESSION_COOKIE_NAME)
    async_client.cookies.clear()
    r = await async_client.get(WHOAMI, headers=_bearer(access))
    assert r.status_code == 200


# --- both mode: the downgrade guard ---------------------------------------


async def test_both_mode_works_with_cookie_and_bearer_together(async_client) -> None:
    email, proof = await _both_session(async_client)
    assert _cookie(async_client, SESSION_COOKIE_NAME).startswith(BOUND_PREFIX)
    assert _cookie(async_client, REFRESH_COOKIE_NAME).startswith(BOUND_PREFIX)

    r = await async_client.get(WHOAMI, headers=_bearer(proof))
    assert r.status_code == 200
    assert r.json()["email"] == email

    r = await async_client.get("/api/identity/session", headers=_bearer(proof))
    assert r.json()["transport"] == "both"


async def test_both_mode_rejects_cookie_alone(async_client) -> None:
    """Forged cross-site request / attacker with only the cookie."""
    await _both_session(async_client)
    r = await async_client.get(WHOAMI)
    assert r.status_code == 401


async def test_both_mode_rejects_bearer_proof_alone(async_client) -> None:
    """XSS lifted the in-memory bearer half but can't read the cookie."""
    _, proof = await _both_session(async_client)
    async_client.cookies.clear()
    r = await async_client.get(WHOAMI, headers=_bearer(proof))
    assert r.status_code == 401


async def test_both_mode_cookie_token_rejected_as_bearer_header(async_client) -> None:
    """Downgrade attempt: present the bound cookie token on the plain
    bearer backend. The `b.` prefix must make PlainStrategy refuse it."""
    await _both_session(async_client)
    bound_token = _cookie(async_client, SESSION_COOKIE_NAME)
    async_client.cookies.clear()
    r = await async_client.get(WHOAMI, headers=_bearer(bound_token))
    assert r.status_code == 401


async def test_both_mode_rejects_wrong_proof(async_client) -> None:
    _, proof = await _both_session(async_client)
    tampered = ("A" if proof[0] != "A" else "B") + proof[1:]
    r = await async_client.get(WHOAMI, headers=_bearer(tampered))
    assert r.status_code == 401


async def test_both_mode_rejects_cookie_with_prefix_stripped(async_client) -> None:
    """The prefix is part of the hashed value, so removing it (to slip
    past the plain backend's check) must not yield a valid token."""
    _, proof = await _both_session(async_client)
    bound_token = _cookie(async_client, SESSION_COOKIE_NAME)
    stripped = bound_token[len(BOUND_PREFIX):]
    async_client.cookies.clear()
    async_client.cookies.set(SESSION_COOKIE_NAME, stripped, path="/")
    assert (await async_client.get(WHOAMI)).status_code == 401
    assert (await async_client.get(WHOAMI, headers=_bearer(stripped))).status_code == 401
    assert (
        await async_client.get(WHOAMI, headers=_bearer(bearer_proof(stripped)))
    ).status_code == 401


async def test_plain_cookie_plus_forged_proof_does_not_become_both(async_client) -> None:
    """The bound strategy must refuse un-prefixed tokens even with a
    correct HMAC, so `/session` can't be tricked into reporting "both"."""
    await _cookie_login(async_client)
    plain = _cookie(async_client, SESSION_COOKIE_NAME)
    r = await async_client.get("/api/identity/session", headers=_bearer(bearer_proof(plain)))
    # Still authenticated — via the plain cookie backend — but as cookie.
    assert r.status_code == 200
    assert r.json()["transport"] != "both"


async def test_bearer_refresh_refuses_bound_token_without_consuming_it(async_client) -> None:
    await _both_session(async_client)
    bound_refresh = _cookie(async_client, REFRESH_COOKIE_NAME)

    r = await async_client.post("/api/identity/refresh", json={"refresh_token": bound_refresh})
    assert r.status_code == 401
    assert r.json()["detail"] == "REFRESH_TOKEN_INVALID"

    # Not burned: the cookie route can still redeem it.
    r = await async_client.post("/api/identity/cookie/refresh")
    assert r.status_code == 200, r.text


async def test_both_mode_cookie_refresh_returns_new_proof_bound_to_new_cookie(
    async_client,
) -> None:
    _, old_proof = await _both_session(async_client)

    r = await async_client.post("/api/identity/cookie/refresh")
    assert r.status_code == 200, r.text
    new_proof = r.json()["access_token"]
    assert new_proof != old_proof
    assert _cookie(async_client, SESSION_COOKIE_NAME).startswith(BOUND_PREFIX)
    assert _cookie(async_client, REFRESH_COOKIE_NAME).startswith(BOUND_PREFIX)

    assert (await async_client.get(WHOAMI, headers=_bearer(new_proof))).status_code == 200
    # Old proof doesn't match the new cookie.
    assert (await async_client.get(WHOAMI, headers=_bearer(old_proof))).status_code == 401


async def test_both_mode_logout_revokes_and_clears(async_client) -> None:
    _, proof = await _both_session(async_client)
    access = _cookie(async_client, SESSION_COOKIE_NAME)
    refresh = _cookie(async_client, REFRESH_COOKIE_NAME)

    r = await async_client.post("/api/identity/logout", headers=_bearer(proof))
    assert r.status_code == 204, r.text
    assert _cookie(async_client, SESSION_COOKIE_NAME) is None

    async_client.cookies.set(SESSION_COOKIE_NAME, access, path="/")
    assert (await async_client.get(WHOAMI, headers=_bearer(proof))).status_code == 401
    async_client.cookies.set(REFRESH_COOKIE_NAME, refresh, path="/api/identity/cookie")
    assert (await async_client.post("/api/identity/cookie/refresh")).status_code == 401


# --- switching transport ---------------------------------------------------


async def test_switch_from_bearer_to_cookie_revokes_old_bearer_session(async_client) -> None:
    email = await _register(async_client)
    r = await async_client.post(
        "/api/identity/login", data={"username": email, "password": PASSWORD}
    )
    pair = r.json()

    r = await async_client.post(
        "/api/identity/session/transport",
        json={"transport": "cookie"},
        headers=_bearer(pair["access_token"]),
    )
    assert r.status_code == 200, r.text
    assert r.json() == {"transport": "cookie"}

    # New cookie session works on its own…
    assert (await async_client.get(WHOAMI)).status_code == 200
    # …and the old bearer access + refresh are dead.
    async_client.cookies.clear()
    assert (
        await async_client.get(WHOAMI, headers=_bearer(pair["access_token"]))
    ).status_code == 401
    r = await async_client.post(
        "/api/identity/refresh", json={"refresh_token": pair["refresh_token"]}
    )
    assert r.status_code == 401


async def test_switch_from_both_back_to_cookie_revokes_bound_session(async_client) -> None:
    _, proof = await _both_session(async_client)
    old_bound = _cookie(async_client, SESSION_COOKIE_NAME)

    r = await async_client.post(
        "/api/identity/session/transport", json={"transport": "cookie"}, headers=_bearer(proof)
    )
    assert r.status_code == 200, r.text
    new_cookie = _cookie(async_client, SESSION_COOKIE_NAME)
    assert not new_cookie.startswith(BOUND_PREFIX)
    assert (await async_client.get(WHOAMI)).status_code == 200

    async_client.cookies.set(SESSION_COOKIE_NAME, old_bound, path="/")
    assert (await async_client.get(WHOAMI, headers=_bearer(proof))).status_code == 401


async def test_switch_rejects_bearer_as_target(async_client) -> None:
    await _cookie_login(async_client)
    r = await async_client.post("/api/identity/session/transport", json={"transport": "bearer"})
    assert r.status_code == 422


async def test_switch_requires_authentication(async_client) -> None:
    r = await async_client.post("/api/identity/session/transport", json={"transport": "both"})
    assert r.status_code == 401
