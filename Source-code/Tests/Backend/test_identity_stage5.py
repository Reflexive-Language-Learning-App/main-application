"""Stage 5: password reset (Implementation doc §5, §7, §10).

Falsifiable question (AGENTS.md): *after a reset, does every session the
user had stop working — in all three transports (§13), refresh families
included — is the reset token single-use, and does `request` answer the
same for a registered and an unregistered email?*

The reset token is a real JWT the running app signed, read back out of
the console-log stand-in (open item #8) the same way
`test_identity_stage4.py` reads verification tokens.
"""

import logging
import re
from uuid import uuid4

from fastapi import Depends

from app.main import app
from app.modules.identity.auth import REFRESH_COOKIE_NAME, SESSION_COOKIE_NAME
from app.modules.identity.routes import fastapi_users

OLD_PASSWORD = "a-reasonably-long-passphrase-123"
NEW_PASSWORD = "another-entirely-different-passphrase-456"

_RESET_TOKEN_RE = re.compile(r"password reset email .* token=(\S+)")

_current_user = fastapi_users.current_user(active=True)


@app.get("/_debug/stage5-whoami")
async def _stage5_whoami(user=Depends(_current_user)) -> dict[str, str]:
    return {"email": user.email}


WHOAMI = "/_debug/stage5-whoami"


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _cookie(client, name: str) -> str | None:
    for c in client.cookies.jar:
        if c.name == name:
            return c.value
    return None


async def _register(client) -> str:
    email = f"stage5-{uuid4().hex}@example.com"
    r = await client.post("/api/identity/register", json={"email": email, "password": OLD_PASSWORD})
    assert r.status_code == 201, r.text
    return email


async def _request_reset(client, caplog, email: str) -> str:
    caplog.clear()
    with caplog.at_level(logging.INFO, logger="app.identity.email"):
        r = await client.post("/api/identity/password-reset/request", json={"email": email})
    assert r.status_code == 202, r.text
    for record in caplog.records:
        match = _RESET_TOKEN_RE.search(record.getMessage())
        if match:
            return match.group(1)
    raise AssertionError("no reset token logged — on_after_forgot_password not called?")


async def _confirm(client, token: str, password: str = NEW_PASSWORD):
    return await client.post(
        "/api/identity/password-reset/confirm", json={"token": token, "password": password}
    )


async def _bearer_login(client, email: str, password: str):
    return await client.post(
        "/api/identity/login", data={"username": email, "password": password}
    )


# --- the round trip ---------------------------------------------------------


async def test_reset_round_trip_changes_the_password(async_client, caplog) -> None:
    email = await _register(async_client)
    token = await _request_reset(async_client, caplog, email)

    r = await _confirm(async_client, token)
    assert r.status_code == 204, r.text

    assert (await _bearer_login(async_client, email, OLD_PASSWORD)).status_code == 400
    r = await _bearer_login(async_client, email, NEW_PASSWORD)
    assert r.status_code == 200, r.text


async def test_reset_token_is_single_use(async_client, caplog) -> None:
    """The token carries a fingerprint of the old password hash (§7), so
    once the password changes the same token must stop working."""
    email = await _register(async_client)
    token = await _request_reset(async_client, caplog, email)

    assert (await _confirm(async_client, token)).status_code == 204
    r = await _confirm(async_client, token, password="yet-another-unrelated-passphrase-789")
    assert r.status_code == 400
    assert r.json()["detail"] == "RESET_PASSWORD_BAD_TOKEN"
    # And the second attempt really didn't change anything.
    assert (await _bearer_login(async_client, email, NEW_PASSWORD)).status_code == 200


async def test_older_reset_token_dies_once_a_newer_one_is_used(async_client, caplog) -> None:
    email = await _register(async_client)
    first = await _request_reset(async_client, caplog, email)
    second = await _request_reset(async_client, caplog, email)

    assert (await _confirm(async_client, second)).status_code == 204
    assert (await _confirm(async_client, first)).status_code == 400


async def test_bad_token_is_rejected(async_client) -> None:
    r = await _confirm(async_client, "not-a-real-token")
    assert r.status_code == 400
    assert r.json()["detail"] == "RESET_PASSWORD_BAD_TOKEN"


async def test_verification_token_is_not_accepted_as_reset_token(async_client, caplog) -> None:
    """Same secret signs both (§9 #8 stand-in); the JWT audience must keep
    a verification token from resetting a password."""
    caplog.clear()
    with caplog.at_level(logging.INFO, logger="app.identity.email"):
        email = await _register(async_client)
    verify_token = next(
        re.search(r"token=(\S+)", r.getMessage()).group(1)
        for r in caplog.records
        if "verification email" in r.getMessage()
    )
    r = await _confirm(async_client, verify_token)
    assert r.status_code == 400
    assert r.json()["detail"] == "RESET_PASSWORD_BAD_TOKEN"
    assert (await _bearer_login(async_client, email, OLD_PASSWORD)).status_code == 200


async def test_weak_new_password_is_rejected_and_token_still_usable(async_client, caplog) -> None:
    email = await _register(async_client)
    token = await _request_reset(async_client, caplog, email)

    r = await _confirm(async_client, token, password="password123")
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "RESET_PASSWORD_INVALID_PASSWORD"

    # Password unchanged, so the fingerprint still matches — token not burned.
    assert (await _confirm(async_client, token)).status_code == 204


# --- no enumeration ---------------------------------------------------------


async def test_request_answers_the_same_for_unknown_email(async_client, caplog) -> None:
    known = await _register(async_client)
    unknown = f"nobody-{uuid4().hex}@example.com"

    caplog.clear()
    with caplog.at_level(logging.INFO, logger="app.identity.email"):
        r_unknown = await async_client.post(
            "/api/identity/password-reset/request", json={"email": unknown}
        )
    assert not any("password reset email" in r.getMessage() for r in caplog.records)

    r_known = await async_client.post("/api/identity/password-reset/request", json={"email": known})

    assert r_unknown.status_code == r_known.status_code == 202
    assert r_unknown.content == r_known.content


# --- session revocation: the part the library doesn't do --------------------


async def test_reset_revokes_existing_bearer_sessions_and_refresh_tokens(
    async_client, caplog
) -> None:
    email = await _register(async_client)
    a = (await _bearer_login(async_client, email, OLD_PASSWORD)).json()
    b = (await _bearer_login(async_client, email, OLD_PASSWORD)).json()  # second device
    assert (await async_client.get(WHOAMI, headers=_bearer(a["access_token"]))).status_code == 200

    token = await _request_reset(async_client, caplog, email)
    assert (await _confirm(async_client, token)).status_code == 204

    for pair in (a, b):
        r = await async_client.get(WHOAMI, headers=_bearer(pair["access_token"]))
        assert r.status_code == 401
        r = await async_client.post(
            "/api/identity/refresh", json={"refresh_token": pair["refresh_token"]}
        )
        assert r.status_code == 401
        assert r.json()["detail"] == "REFRESH_TOKEN_INVALID"


async def test_reset_revokes_cookie_session(async_client, caplog) -> None:
    email = await _register(async_client)
    r = await async_client.post(
        "/api/identity/cookie/login", data={"username": email, "password": OLD_PASSWORD}
    )
    assert r.status_code == 204
    assert (await async_client.get(WHOAMI)).status_code == 200

    token = await _request_reset(async_client, caplog, email)
    assert (await _confirm(async_client, token)).status_code == 204

    # The jar still holds the cookies — the server must refuse them.
    assert _cookie(async_client, SESSION_COOKIE_NAME)
    assert (await async_client.get(WHOAMI)).status_code == 401
    assert (await async_client.post("/api/identity/cookie/refresh")).status_code == 401


async def test_reset_revokes_both_mode_session(async_client, caplog) -> None:
    email = await _register(async_client)
    await async_client.post(
        "/api/identity/cookie/login", data={"username": email, "password": OLD_PASSWORD}
    )
    r = await async_client.post("/api/identity/session/transport", json={"transport": "both"})
    proof = r.json()["access_token"]
    bound_refresh = _cookie(async_client, REFRESH_COOKIE_NAME)
    assert (await async_client.get(WHOAMI, headers=_bearer(proof))).status_code == 200

    token = await _request_reset(async_client, caplog, email)
    assert (await _confirm(async_client, token)).status_code == 204

    assert (await async_client.get(WHOAMI, headers=_bearer(proof))).status_code == 401
    async_client.cookies.set(REFRESH_COOKIE_NAME, bound_refresh, path="/api/identity/cookie")
    assert (await async_client.post("/api/identity/cookie/refresh")).status_code == 401


async def test_reset_does_not_touch_other_users_sessions(async_client, caplog) -> None:
    victim = await _register(async_client)
    bystander = await _register(async_client)
    pair = (await _bearer_login(async_client, bystander, OLD_PASSWORD)).json()

    token = await _request_reset(async_client, caplog, victim)
    assert (await _confirm(async_client, token)).status_code == 204

    assert (await async_client.get(WHOAMI, headers=_bearer(pair["access_token"]))).status_code == 200
    r = await async_client.post("/api/identity/refresh", json={"refresh_token": pair["refresh_token"]})
    assert r.status_code == 200


async def test_a_failed_reset_revokes_nothing(async_client) -> None:
    email = await _register(async_client)
    pair = (await _bearer_login(async_client, email, OLD_PASSWORD)).json()

    assert (await _confirm(async_client, "not-a-real-token")).status_code == 400
    assert (await async_client.get(WHOAMI, headers=_bearer(pair["access_token"]))).status_code == 200


async def test_login_after_reset_gets_a_working_session(async_client, caplog) -> None:
    email = await _register(async_client)
    token = await _request_reset(async_client, caplog, email)
    await _confirm(async_client, token)

    pair = (await _bearer_login(async_client, email, NEW_PASSWORD)).json()
    assert (await async_client.get(WHOAMI, headers=_bearer(pair["access_token"]))).status_code == 200
