"""Identity & Auth Stage 4 — email verification (#13).

Falsifiable question (AGENTS.md): does a real register -> verify-email/
send -> verify-email/confirm round trip actually flip `is_verified` to
`True` on the real user row via the real ASGI app + real Postgres —
with an *unverified* account still able to fully register, log in and
reach a protected route (the soft gate, doc §9 #1: full login allowed,
only specific actions are meant to require verification) — and does the
`current_verified_user` dependency actually return the structured `403
{"error": "email_not_verified"}` the open-item decision promises for an
unverified caller, and `200` for a verified one? Not just "the routes
mount and /docs renders".

Layout mirrors `test_identity_stage1.py` / `test_identity_stage3.py`:
the handful of cases that only mean something against the real ASGI app
and a real Postgres, using the same `async_client` fixture. Like
stage 1's `/_debug/whoami`, a throwaway `/_debug/verified-only` route is
attached directly to the shared `app` object at import time to exercise
`current_verified_user` — it isn't wired to any real route yet because
no ranked-leaderboard (or other gated) endpoint exists in this stage
(`reflex_arena/routes.py` is still a routing stub).
"""

import logging
import re
from uuid import uuid4

from fastapi import Depends

from app.main import app
from app.modules.identity.routes import current_verified_user

_VERIFY_TOKEN_RE = re.compile(r"token=(\S+)")


@app.get("/_debug/verified-only")
async def _verified_only(user=Depends(current_verified_user)) -> dict[str, str]:
    return {"id": str(user.id), "email": user.email}


def _auth(access_token: str) -> dict[str, str]:
    """Updated 2026-12-11: `/login` has been the bearer route since §12
    (`200` + JSON token pair, no cookie), so the two soft-gate tests
    below now attach the access token explicitly. They still expected
    the pre-§12 cookie `204` and had failed since `8d356c8`."""
    return {"Authorization": f"Bearer {access_token}"}


def _extract_token(caplog) -> str:
    """Pull the verification token out of the console-log stand-in
    (`UserManager.on_after_request_verify`) rather than hard-coding or
    guessing it — the token is a real signed JWT the running app
    generated, so this is the only way a test can get a valid one."""
    for record in caplog.records:
        match = _VERIFY_TOKEN_RE.search(record.getMessage())
        if match:
            return match.group(1)
    raise AssertionError(
        "no verification token found in logs — on_after_register did not "
        "trigger request_verify, or the log format changed"
    )


async def _register(async_client, caplog, *, email: str, password: str) -> str:
    with caplog.at_level(logging.INFO, logger="app.identity.email"):
        response = await async_client.post(
            "/api/identity/register", json={"email": email, "password": password}
        )
    assert response.status_code == 201, response.text
    assert response.json()["is_verified"] is False
    return _extract_token(caplog)


async def test_register_triggers_verification_send_automatically(
    async_client, caplog
) -> None:
    """`on_after_register` must call `request_verify()` itself —
    `fastapi-users`' base register router never does, so without the
    override a new account would never get an initial token at all."""
    email = f"stage4-autosend-{uuid4().hex}@example.com"
    token = await _register(
        async_client, caplog, email=email, password="a-reasonably-long-passphrase-123"
    )
    assert token


async def test_verify_email_confirm_round_trip_sets_is_verified(
    async_client, caplog
) -> None:
    email = f"stage4-confirm-{uuid4().hex}@example.com"
    token = await _register(
        async_client, caplog, email=email, password="a-reasonably-long-passphrase-123"
    )

    response = await async_client.post(
        "/api/identity/verify-email/confirm", json={"token": token}
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["email"] == email
    assert body["is_verified"] is True


async def test_verify_email_confirm_rejects_bad_token(async_client) -> None:
    response = await async_client.post(
        "/api/identity/verify-email/confirm", json={"token": "not-a-real-jwt"}
    )
    assert response.status_code == 400, response.text
    assert "VERIFY_USER_BAD_TOKEN" in response.text


async def test_verify_email_confirm_token_is_single_use(async_client, caplog) -> None:
    """Confirms the stateless-JWT mechanism (doc §7's accepted
    deviation) is still single-use *in effect*: the second confirm with
    the identical token must be rejected, not silently re-accepted."""
    email = f"stage4-reuse-{uuid4().hex}@example.com"
    token = await _register(
        async_client, caplog, email=email, password="a-reasonably-long-passphrase-123"
    )

    first = await async_client.post(
        "/api/identity/verify-email/confirm", json={"token": token}
    )
    assert first.status_code == 200, first.text

    second = await async_client.post(
        "/api/identity/verify-email/confirm", json={"token": token}
    )
    assert second.status_code == 400, second.text
    assert "VERIFY_USER_ALREADY_VERIFIED" in second.text


async def test_verify_email_send_is_idempotent_for_unknown_email(async_client) -> None:
    """Enumeration stance (`email-verification.md` §6): a `send` for an
    email that isn't registered must 202 exactly like a real one, not
    leak existence via a different status code."""
    response = await async_client.post(
        "/api/identity/verify-email/send",
        json={"email": f"nobody-{uuid4().hex}@example.com"},
    )
    assert response.status_code == 202, response.text


async def test_verify_email_send_is_idempotent_for_already_verified_user(
    async_client, caplog
) -> None:
    email = f"stage4-resend-{uuid4().hex}@example.com"
    token = await _register(
        async_client, caplog, email=email, password="a-reasonably-long-passphrase-123"
    )
    confirmed = await async_client.post(
        "/api/identity/verify-email/confirm", json={"token": token}
    )
    assert confirmed.status_code == 200, confirmed.text

    response = await async_client.post(
        "/api/identity/verify-email/send", json={"email": email}
    )
    assert response.status_code == 202, response.text


async def test_soft_gate_unverified_user_can_still_fully_register_and_login(
    async_client, caplog
) -> None:
    """The actual falsifiable claim behind "soft gate": an unverified
    account is not blocked at registration or login — only a
    verification-required *action* (exercised separately below via
    `current_verified_user`) is."""
    email = f"stage4-softgate-{uuid4().hex}@example.com"
    password = "a-reasonably-long-passphrase-123"
    await _register(async_client, caplog, email=email, password=password)

    login = await async_client.post(
        "/api/identity/login", data={"username": email, "password": password}
    )
    assert login.status_code == 200, login.text

    whoami = await async_client.get(
        "/_debug/verified-only", headers=_auth(login.json()["access_token"])
    )
    assert whoami.status_code == 403, whoami.text
    assert whoami.json()["detail"] == {"error": "email_not_verified"}


async def test_current_verified_user_allows_a_verified_user_through(
    async_client, caplog
) -> None:
    email = f"stage4-verified-ok-{uuid4().hex}@example.com"
    password = "a-reasonably-long-passphrase-123"
    token = await _register(async_client, caplog, email=email, password=password)

    confirmed = await async_client.post(
        "/api/identity/verify-email/confirm", json={"token": token}
    )
    assert confirmed.status_code == 200, confirmed.text

    login = await async_client.post(
        "/api/identity/login", data={"username": email, "password": password}
    )
    assert login.status_code == 200, login.text

    response = await async_client.get(
        "/_debug/verified-only", headers=_auth(login.json()["access_token"])
    )
    assert response.status_code == 200, response.text
    assert response.json()["email"] == email
