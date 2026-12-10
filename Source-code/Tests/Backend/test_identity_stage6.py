"""Stage 6: account lifecycle (Implementation doc §5, §8, §10).

Falsifiable question (AGENTS.md): *does each lifecycle action do exactly
what it claims to the user's sessions — a password change leaves only
the caller signed in (in the transport they were using), `logout-all`
and deactivation leave nobody signed in — and does none of the
protected actions (email change, password change, deactivate) work
without the current password?*
"""

import logging
import re
from uuid import uuid4

from app.modules.identity.auth import BOUND_PREFIX, REFRESH_COOKIE_NAME, SESSION_COOKIE_NAME

PASSWORD = "a-reasonably-long-passphrase-123"
NEW_PASSWORD = "another-entirely-different-passphrase-456"
ME = "/api/identity/users/me"


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _cookie(client, name: str) -> str | None:
    for c in client.cookies.jar:
        if c.name == name:
            return c.value
    return None


async def _register(client) -> str:
    email = f"stage6-{uuid4().hex}@example.com"
    r = await client.post("/api/identity/register", json={"email": email, "password": PASSWORD})
    assert r.status_code == 201, r.text
    return email


async def _bearer_login(client, email: str, password: str = PASSWORD):
    return await client.post("/api/identity/login", data={"username": email, "password": password})


async def _pair(client, email: str) -> dict:
    r = await _bearer_login(client, email)
    assert r.status_code == 200, r.text
    return r.json()


async def _cookie_login(client, email: str) -> None:
    r = await client.post("/api/identity/cookie/login", data={"username": email, "password": PASSWORD})
    assert r.status_code == 204, r.text


async def _delete_me(client, password: str, headers=None):
    return await client.request("DELETE", ME, json={"current_password": password}, headers=headers)


# --- GET /users/me ----------------------------------------------------------


async def test_me_returns_the_caller_over_bearer_and_cookie(async_client) -> None:
    email = await _register(async_client)
    pair = await _pair(async_client, email)
    r = await async_client.get(ME, headers=_bearer(pair["access_token"]))
    assert r.status_code == 200
    assert r.json()["email"] == email
    assert r.json()["is_verified"] is False
    assert "hashed_password" not in r.json()

    await _cookie_login(async_client, email)
    r = await async_client.get(ME)
    assert r.status_code == 200 and r.json()["email"] == email


async def test_me_requires_a_session(async_client) -> None:
    assert (await async_client.get(ME)).status_code == 401


# --- PATCH /users/me (email) ------------------------------------------------


async def test_email_change_needs_the_current_password(async_client) -> None:
    email = await _register(async_client)
    pair = await _pair(async_client, email)
    new = f"changed-{uuid4().hex}@example.com"

    r = await async_client.patch(
        ME, json={"email": new, "current_password": "wrong-" + PASSWORD}, headers=_bearer(pair["access_token"])
    )
    assert r.status_code == 400
    assert r.json()["detail"] == "CURRENT_PASSWORD_INCORRECT"
    r = await async_client.get(ME, headers=_bearer(pair["access_token"]))
    assert r.json()["email"] == email


async def test_email_change_resets_verification_and_sends_to_new_address(async_client, caplog) -> None:
    email = await _register(async_client)
    pair = await _pair(async_client, email)
    new = f"changed-{uuid4().hex}@example.com"

    caplog.clear()
    with caplog.at_level(logging.INFO, logger="app.identity.email"):
        r = await async_client.patch(
            ME, json={"email": new, "current_password": PASSWORD}, headers=_bearer(pair["access_token"])
        )
    assert r.status_code == 200, r.text
    assert r.json()["email"] == new
    assert r.json()["is_verified"] is False
    token = next(
        re.search(r"token=(\S+)", rec.getMessage()).group(1)
        for rec in caplog.records
        if "verification email" in rec.getMessage() and f"to={new}" in rec.getMessage()
    )
    # The token really verifies the new address.
    r = await async_client.post("/api/identity/verify-email/confirm", json={"token": token})
    assert r.status_code == 200 and r.json()["email"] == new and r.json()["is_verified"] is True

    # Login follows the email; the session itself was not ended.
    assert (await _bearer_login(async_client, email)).status_code == 400
    assert (await _bearer_login(async_client, new)).status_code == 200
    assert (await async_client.get(ME, headers=_bearer(pair["access_token"]))).status_code == 200


async def test_email_change_to_a_taken_address_is_409(async_client) -> None:
    email = await _register(async_client)
    taken = await _register(async_client)
    pair = await _pair(async_client, email)

    r = await async_client.patch(
        ME, json={"email": taken, "current_password": PASSWORD}, headers=_bearer(pair["access_token"])
    )
    assert r.status_code == 409
    assert r.json()["detail"] == "UPDATE_USER_EMAIL_ALREADY_EXISTS"


# --- POST /users/me/password ------------------------------------------------


async def test_password_change_rejects_wrong_current_password(async_client) -> None:
    email = await _register(async_client)
    pair = await _pair(async_client, email)
    r = await async_client.post(
        f"{ME}/password",
        json={"current_password": "wrong-" + PASSWORD, "new_password": NEW_PASSWORD},
        headers=_bearer(pair["access_token"]),
    )
    assert r.status_code == 400 and r.json()["detail"] == "CURRENT_PASSWORD_INCORRECT"
    # Nothing changed, nothing revoked.
    assert (await async_client.get(ME, headers=_bearer(pair["access_token"]))).status_code == 200
    assert (await _bearer_login(async_client, email)).status_code == 200


async def test_password_change_rejects_same_and_weak_passwords(async_client) -> None:
    email = await _register(async_client)
    pair = await _pair(async_client, email)
    h = _bearer(pair["access_token"])

    r = await async_client.post(f"{ME}/password", json={"current_password": PASSWORD, "new_password": PASSWORD}, headers=h)
    assert r.status_code == 400 and r.json()["detail"] == "NEW_PASSWORD_SAME_AS_CURRENT"

    r = await async_client.post(f"{ME}/password", json={"current_password": PASSWORD, "new_password": "password123"}, headers=h)
    assert r.status_code == 400 and r.json()["detail"]["code"] == "UPDATE_USER_INVALID_PASSWORD"

    # Neither attempt ended the session.
    assert (await async_client.get(ME, headers=h)).status_code == 200


async def test_bearer_password_change_keeps_only_the_caller_signed_in(async_client) -> None:
    email = await _register(async_client)
    me = await _pair(async_client, email)
    other_device = await _pair(async_client, email)

    r = await async_client.post(
        f"{ME}/password",
        json={"current_password": PASSWORD, "new_password": NEW_PASSWORD},
        headers=_bearer(me["access_token"]),
    )
    assert r.status_code == 200, r.text
    fresh = r.json()
    assert fresh["transport"] == "bearer"
    assert fresh["access_token"] != me["access_token"]

    # Every old token is dead — the caller's own included…
    for pair in (me, other_device):
        assert (await async_client.get(ME, headers=_bearer(pair["access_token"]))).status_code == 401
        r = await async_client.post("/api/identity/refresh", json={"refresh_token": pair["refresh_token"]})
        assert r.status_code == 401
    # …and the reissued pair works, refresh included.
    assert (await async_client.get(ME, headers=_bearer(fresh["access_token"]))).status_code == 200
    r = await async_client.post("/api/identity/refresh", json={"refresh_token": fresh["refresh_token"]})
    assert r.status_code == 200

    assert (await _bearer_login(async_client, email, PASSWORD)).status_code == 400
    assert (await _bearer_login(async_client, email, NEW_PASSWORD)).status_code == 200


async def test_cookie_password_change_reissues_cookies(async_client) -> None:
    email = await _register(async_client)
    await _cookie_login(async_client, email)
    old_access = _cookie(async_client, SESSION_COOKIE_NAME)

    r = await async_client.post(f"{ME}/password", json={"current_password": PASSWORD, "new_password": NEW_PASSWORD})
    assert r.status_code == 200, r.text
    assert r.json() == {"transport": "cookie"}
    new_access = _cookie(async_client, SESSION_COOKIE_NAME)
    assert new_access != old_access
    assert (await async_client.get(ME)).status_code == 200

    async_client.cookies.set(SESSION_COOKIE_NAME, old_access, path="/")
    assert (await async_client.get(ME)).status_code == 401


async def test_both_password_change_reissues_a_bound_session(async_client) -> None:
    email = await _register(async_client)
    await _cookie_login(async_client, email)
    proof = (await async_client.post("/api/identity/session/transport", json={"transport": "both"})).json()["access_token"]

    r = await async_client.post(
        f"{ME}/password",
        json={"current_password": PASSWORD, "new_password": NEW_PASSWORD},
        headers=_bearer(proof),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["transport"] == "both"
    assert _cookie(async_client, SESSION_COOKIE_NAME).startswith(BOUND_PREFIX)
    assert (await async_client.get(ME, headers=_bearer(body["access_token"]))).status_code == 200
    assert (await async_client.get(ME, headers=_bearer(proof))).status_code == 401


# --- DELETE /users/me (deactivate) ------------------------------------------


async def test_deactivate_needs_the_current_password(async_client) -> None:
    email = await _register(async_client)
    pair = await _pair(async_client, email)
    r = await _delete_me(async_client, "wrong-" + PASSWORD, headers=_bearer(pair["access_token"]))
    assert r.status_code == 400 and r.json()["detail"] == "CURRENT_PASSWORD_INCORRECT"
    assert (await async_client.get(ME, headers=_bearer(pair["access_token"]))).status_code == 200


async def test_deactivate_ends_every_session_and_blocks_login(async_client, caplog) -> None:
    email = await _register(async_client)
    other_device = await _pair(async_client, email)
    await _cookie_login(async_client, email)

    r = await _delete_me(async_client, PASSWORD)
    assert r.status_code == 204, r.text
    assert _cookie(async_client, SESSION_COOKIE_NAME) is None
    assert _cookie(async_client, REFRESH_COOKIE_NAME) is None

    assert (await async_client.get(ME, headers=_bearer(other_device["access_token"]))).status_code == 401
    r = await async_client.post("/api/identity/refresh", json={"refresh_token": other_device["refresh_token"]})
    assert r.status_code == 401

    assert (await _bearer_login(async_client, email)).status_code == 400
    r = await async_client.post("/api/identity/cookie/login", data={"username": email, "password": PASSWORD})
    assert r.status_code == 400

    # Reset still answers 202 (no enumeration) but sends nothing.
    caplog.clear()
    with caplog.at_level(logging.INFO, logger="app.identity.email"):
        r = await async_client.post("/api/identity/password-reset/request", json={"email": email})
    assert r.status_code == 202
    assert not any("password reset email" in rec.getMessage() for rec in caplog.records)


# --- POST /logout-all ---------------------------------------------------------


async def test_logout_all_ends_every_session_including_the_callers(async_client) -> None:
    email = await _register(async_client)
    a = await _pair(async_client, email)
    b = await _pair(async_client, email)
    await _cookie_login(async_client, email)

    r = await async_client.post("/api/identity/logout-all", headers=_bearer(a["access_token"]))
    assert r.status_code == 204, r.text
    assert _cookie(async_client, SESSION_COOKIE_NAME) is None

    for pair in (a, b):
        assert (await async_client.get(ME, headers=_bearer(pair["access_token"]))).status_code == 401
        r = await async_client.post("/api/identity/refresh", json={"refresh_token": pair["refresh_token"]})
        assert r.status_code == 401
    # Still able to sign back in — logout-all is not deactivation.
    assert (await _bearer_login(async_client, email)).status_code == 200


async def test_logout_all_leaves_other_users_alone(async_client) -> None:
    email = await _register(async_client)
    bystander = await _register(async_client)
    mine = await _pair(async_client, email)
    theirs = await _pair(async_client, bystander)

    await async_client.post("/api/identity/logout-all", headers=_bearer(mine["access_token"]))

    assert (await async_client.get(ME, headers=_bearer(theirs["access_token"]))).status_code == 200


async def test_logout_all_requires_a_session(async_client) -> None:
    assert (await async_client.post("/api/identity/logout-all")).status_code == 401


async def test_reactivating_an_account_does_not_revive_its_old_sessions(async_client, db_session) -> None:
    """Inactive users are already refused everywhere, so deactivation's
    own revocation is only observable if the account comes back (an
    admin re-enabling it, say): old sessions must stay dead."""
    from sqlalchemy import update

    from app.modules.identity.models import User

    email = await _register(async_client)
    pair = await _pair(async_client, email)
    assert (await _delete_me(async_client, PASSWORD, headers=_bearer(pair["access_token"]))).status_code == 204

    await db_session.execute(update(User).where(User.email == email).values(is_active=True))
    await db_session.commit()

    assert (await async_client.get(ME, headers=_bearer(pair["access_token"]))).status_code == 401
    r = await async_client.post("/api/identity/refresh", json={"refresh_token": pair["refresh_token"]})
    assert r.status_code == 401
    # The account itself works again.
    assert (await _bearer_login(async_client, email)).status_code == 200
