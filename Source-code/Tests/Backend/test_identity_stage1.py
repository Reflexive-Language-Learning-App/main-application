"""Stage 1 identity round trip: register -> login -> whoami -> logout ->
revoked-token rejection, against the real ASGI app and a real local
Postgres instance (see `conftest.py`'s `async_client` / `db_session`).

Promoted from the author's own `verify_stage1_scratch.py` manual check
— same throwaway `/_debug/whoami` route. That script's own docstring
explains why the route is attached here instead of mounted for real:
no protected route exists yet at Stage 1, and this is the same
`fastapi_users.current_user` dependency Stage 6 will mount for the
real `users/me` endpoint. It's added once, at import time, directly
to the shared `app` object — never written to routes.py.

**Updated 2026-12-10 (§12):** the transport is `Authorization: Bearer`,
not a cookie — see `auth.py`'s own docstring for why (WebKit ITP). The
wire contract changed with it: `login` now returns `200` with
`{"access_token", "refresh_token", "token_type"}` in the body instead
of an empty `204` with `Set-Cookie`, and every subsequent request has
to carry the access token explicitly (`httpx`'s `AsyncClient` doesn't
do this automatically the way it does for cookies — see the `_auth`
helper below). This file's main round trip is updated in place rather
than left to fail, and the refresh-rotation behavior `tokens.py` added
alongside the transport swap gets its own tests below, promoted from
the same manual check (`verify_refresh_scratch.py`) that stood in for
them before this increment.
"""

from uuid import uuid4

from fastapi import Depends

from app.main import app
from app.modules.identity.routes import fastapi_users

_current_user = fastapi_users.current_user(active=True)


@app.get("/_debug/whoami")
async def _whoami(user=Depends(_current_user)) -> dict[str, str]:
    return {"id": str(user.id), "email": user.email}


def _auth(access_token: str) -> dict[str, str]:
    """`httpx.AsyncClient` carries cookies across requests on its own;
    a bearer token has no such ambient behavior (by design — see
    `auth.py`), so every request past login has to attach this
    explicitly. A tiny helper beats repeating the header literal at
    every call site below."""
    return {"Authorization": f"Bearer {access_token}"}


async def _register_and_login(async_client) -> tuple[str, dict]:
    """Shared first two steps for the tests below that only care about
    what happens *after* a successful login — cuts the repetition of
    register+login boilerplate every refresh/reuse test would
    otherwise need on its own. Returns the registered email and the
    login response's token pair (`{"access_token", "refresh_token",
    "token_type"}`)."""
    # Random per run rather than the scratch script's fixed address:
    # `db_session`'s rollback already isolates this test from others,
    # but a random email also means a re-run against a DB an earlier
    # failed run didn't get to roll back won't collide on `UNIQUE(email)`.
    email = f"stage1-{uuid4().hex}@example.com"
    password = "a-reasonably-long-passphrase-123"

    response = await async_client.post(
        "/api/identity/register", json={"email": email, "password": password}
    )
    assert response.status_code == 201, response.text
    assert response.json()["email"] == email

    response = await async_client.post(
        "/api/identity/login", data={"username": email, "password": password}
    )
    assert response.status_code == 200, response.text
    return email, response.json()


async def test_register_login_whoami_logout_revokes_session(async_client) -> None:
    email, pair = await _register_and_login(async_client)

    assert pair["token_type"] == "bearer"
    assert isinstance(pair["access_token"], str) and pair["access_token"]
    assert isinstance(pair["refresh_token"], str) and pair["refresh_token"]
    # No cookie at all now — §12's whole point was moving off one. An
    # empty jar is the direct check; the old assertion here inspected
    # `Set-Cookie`/flag values that no longer exist to inspect.
    assert not async_client.cookies

    response = await async_client.get("/_debug/whoami", headers=_auth(pair["access_token"]))
    assert response.status_code == 200
    assert response.json()["email"] == email

    response = await async_client.post("/api/identity/logout", headers=_auth(pair["access_token"]))
    assert response.status_code == 204, response.text

    # The access token is now revoked server-side — same 401 the old
    # cookie-based assertion checked for, just presented via the header
    # instead of an (absent) cookie jar.
    response = await async_client.get("/_debug/whoami", headers=_auth(pair["access_token"]))
    assert response.status_code == 401, response.text


async def test_logout_revokes_the_refresh_family_too(async_client) -> None:
    """`/logout`'s whole reason for being its own route instead of the
    library's (see `routes.py`'s module docstring) — a refresh token
    from a session the user explicitly logged out of must not still
    be redeemable."""
    _, pair = await _register_and_login(async_client)

    response = await async_client.post("/api/identity/logout", headers=_auth(pair["access_token"]))
    assert response.status_code == 204, response.text

    response = await async_client.post(
        "/api/identity/refresh", json={"refresh_token": pair["refresh_token"]}
    )
    assert response.status_code == 401, response.text
    assert response.json()["detail"] == "REFRESH_TOKEN_INVALID"


async def test_refresh_rotates_both_tokens(async_client) -> None:
    _, pair = await _register_and_login(async_client)

    response = await async_client.post(
        "/api/identity/refresh", json={"refresh_token": pair["refresh_token"]}
    )
    assert response.status_code == 200, response.text
    rotated = response.json()

    # A genuine rotation, not the same pair echoed back.
    assert rotated["access_token"] != pair["access_token"]
    assert rotated["refresh_token"] != pair["refresh_token"]

    # The new access token actually works.
    response = await async_client.get("/_debug/whoami", headers=_auth(rotated["access_token"]))
    assert response.status_code == 200, response.text


async def test_reusing_a_rotated_refresh_token_revokes_the_whole_family(async_client) -> None:
    """RFC 9700 §4.14.2: presenting a refresh token that's already been
    exchanged for the next one in its chain is treated as evidence of
    theft, not a race to tolerate — the entire family dies immediately,
    including the token that *correctly* replaced it."""
    _, pair = await _register_and_login(async_client)

    response = await async_client.post(
        "/api/identity/refresh", json={"refresh_token": pair["refresh_token"]}
    )
    assert response.status_code == 200, response.text
    rotated = response.json()

    # Reusing the stale (already-rotated-away) token: rejected...
    response = await async_client.post(
        "/api/identity/refresh", json={"refresh_token": pair["refresh_token"]}
    )
    assert response.status_code == 401, response.text
    assert response.json()["detail"] == "REFRESH_TOKEN_INVALID"

    # ...and the legitimate, never-reused token it was rotated into is
    # dead too — the reuse revoked the whole family, not just the one
    # stale row.
    response = await async_client.post(
        "/api/identity/refresh", json={"refresh_token": rotated["refresh_token"]}
    )
    assert response.status_code == 401, response.text
    assert response.json()["detail"] == "REFRESH_TOKEN_INVALID"


async def test_refresh_with_an_unknown_token_is_rejected(async_client) -> None:
    # Never issued by this app at all — distinct code path from "once
    # valid, now reused" (`tokens.RefreshTokenInvalid` vs.
    # `RefreshTokenReused`), same wire-level answer either way
    # (`routes.py`'s own comment on why those aren't distinguished to
    # the caller).
    response = await async_client.post(
        "/api/identity/refresh", json={"refresh_token": "not-a-real-token"}
    )
    assert response.status_code == 401, response.text
    assert response.json()["detail"] == "REFRESH_TOKEN_INVALID"
