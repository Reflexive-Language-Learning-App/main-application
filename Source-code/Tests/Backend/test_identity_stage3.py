"""Identity & Auth Stage 3 — zxcvbn password-strength validation (#12).

Falsifiable question (AGENTS.md): does `UserManager.validate_password`
actually reject weak/common and email-derived passwords and accept
strong long passphrases at the real `/api/identity/register` endpoint —
not just "the code reads correctly" — and does the explicit
`max_length=128` guard really prevent the unhandled `ValueError` (->
500) that `zxcvbn.zxcvbn()`'s own default (`max_length=72`) would raise
on a 73-128 character password?

Layout mirrors `test_cors_csrf.py`: fast unit-level checks against
`UserManager.validate_password` directly (no DB — the method never
touches `self.user_db`), plus the handful of cases that only mean
something against the real ASGI app and a real Postgres, exactly as
`test_identity_stage1.py` already does for the base register/login
flow.

One finding from writing these (flagging, not silently fixing): the
`# penalize passwords built from the account's own email (e.g. the
local part)` comment in `manager.py` overstates what passing
`user_inputs=[user.email]` actually buys you. zxcvbn treats each
`user_inputs` entry as one literal dictionary token (lower-cased,
never split on `@`/`.`) — see `zxcvbn/__init__.py`'s
`sanitized_inputs` loop. So a password has to contain the *entire*
email address as a substring to be penalized
(`test_validate_password_penalizes_password_containing_the_full_email`
below demonstrates this actually working); a password built from just
the local part (e.g. email `jordancastellano@example.com`, password
`jordancastellano2026`) scores identically with or without
`user_inputs`
(`test_validate_password_does_not_penalize_local_part_reuse` pins this
down as current, not intended, behavior) and is accepted as long as it
clears the score threshold on its own.
"""

from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi_users import exceptions

from app.modules.identity.manager import (
    _MAX_PASSWORD_LENGTH,
    _MIN_ZXCVBN_SCORE,
    UserManager,
)

# `validate_password` never reads `self.user_db` (it only calls
# `zxcvbn.zxcvbn` and raises), so `None` is safe here — constructing a
# real `SQLAlchemyUserDatabase` would need a DB session for no reason.
manager = UserManager(user_db=None)


def _user(email: str) -> SimpleNamespace:
    # Stand-in for `schemas.UC | models.UP`: `validate_password` only
    # ever reads `.email` off whichever one it's called with.
    return SimpleNamespace(email=email)


# --- Unit-level: no DB, no HTTP, real zxcvbn ------------------------------


async def test_validate_password_rejects_password_over_max_length() -> None:
    """The explicit `len(password) > 128` check must fire *before*
    `zxcvbn.zxcvbn()` is ever called, so this has to raise regardless of
    how strong the (deliberately high-entropy) password would otherwise
    score — if this instead raised a bare `ValueError`, it would mean
    the length check got skipped and zxcvbn's own internal guard (which
    only trips above *its* default of 72, not 128) was left to handle
    it, which Stage 1's error-model expectations are not written for.
    """
    password = "Tr0ub4dor&3-" * 11  # 132 chars: unique, no short cycle
    assert len(password) > _MAX_PASSWORD_LENGTH

    with pytest.raises(exceptions.InvalidPasswordException) as exc_info:
        await manager.validate_password(password, _user("someone@example.com"))

    assert str(_MAX_PASSWORD_LENGTH) in exc_info.value.reason


async def test_validate_password_accepts_long_passphrase_in_the_73_to_128_gap() -> None:
    """This is the actual DoS-guard claim in the code comment: a
    password strictly between 73 and 128 characters must reach
    `zxcvbn.zxcvbn()` at all (not get turned away by the 128 check
    above) *and* not blow up inside zxcvbn, which it would if
    `max_length` weren't passed through explicitly (zxcvbn's own
    default is 72). A crash here would surface as this test erroring
    with `ValueError`, not as an assertion failure.
    """
    password = (
        "velvet-harbor-quantum-orchid-bicycle-glacier-7749-marmalade-tundra"
        "-nimbus-echo"
    )
    assert _MAX_PASSWORD_LENGTH > len(password) > 72

    # Must not raise.
    await manager.validate_password(password, _user("someone@example.com"))


async def test_validate_password_rejects_common_weak_password() -> None:
    password = "password123"  # zxcvbn scores this 0/4 unconditionally

    with pytest.raises(exceptions.InvalidPasswordException) as exc_info:
        await manager.validate_password(password, _user("someone@example.com"))

    assert "guess" in exc_info.value.reason.lower()


async def test_validate_password_accepts_strong_long_passphrase() -> None:
    password = "correct horse battery staple"  # zxcvbn's own canonical score-4 example

    # Must not raise.
    await manager.validate_password(password, _user("someone@example.com"))


async def test_validate_password_penalizes_password_containing_the_full_email() -> None:
    """Demonstrates the `user_inputs=[user.email]` wiring actually does
    something: this exact password scores 4/4 (accepted) with no user
    context, and 1/4 (rejected) once the account's own email is passed
    as a dictionary entry — because the password contains that email
    verbatim as a substring.
    """
    email = "jordancastellano@example.com"
    password = email + "99"

    without_context = await _score(password, user_inputs=None)
    assert without_context >= _MIN_ZXCVBN_SCORE, (
        "test vector assumption broken: this password should score high "
        "with no user context, so the drop below is attributable to "
        "user_inputs"
    )

    with pytest.raises(exceptions.InvalidPasswordException):
        await manager.validate_password(password, _user(email))


async def test_validate_password_does_not_penalize_local_part_reuse() -> None:
    """Pins down the gap described in this module's docstring: zxcvbn
    treats `user_inputs=[user.email]` as one literal token and never
    splits it on `@`/`.`, so a password built from just the email's
    local part (not the full address) gets no penalty at all — it
    scores identically with and without `user_inputs`. This is
    currently *allowed* to register, which the `manager.py` comment
    ("penalize passwords built from the account's own email (e.g. the
    local part)") implies should not happen.

    If `manager.py` is ever changed to also pass the local part as its
    own `user_inputs` entry, this test should start failing (the
    password below should then be rejected) and should be flipped over
    to a `pytest.raises` case rather than deleted.
    """
    email = "jordancastellano@example.com"
    password = "jordancastellano2026"  # local part + a suffix, no "@"/domain

    score_with_email_context = await _score(password, user_inputs=[email])
    score_without_context = await _score(password, user_inputs=None)
    assert score_with_email_context == score_without_context

    # Confirms it's not rejected for some other reason (e.g. falling
    # below threshold on its own) — the whole point is that it's
    # currently accepted.
    assert score_with_email_context >= _MIN_ZXCVBN_SCORE

    # Must not raise.
    await manager.validate_password(password, _user(email))


async def _score(password: str, *, user_inputs) -> int:
    """Local helper so the two email-penalty tests above can inspect
    the actual zxcvbn score instead of only observing pass/raise — the
    same `zxcvbn.zxcvbn` entry point `manager.py` calls, same
    `max_length`, so this never drifts from what production actually
    runs.
    """
    import zxcvbn

    result = zxcvbn.zxcvbn(
        password, user_inputs=user_inputs, max_length=_MAX_PASSWORD_LENGTH
    )
    return result["score"]


# --- Integration: real ASGI app + real Postgres (test_identity_stage1.py's fixtures) --


async def test_register_rejects_weak_password_with_400(async_client) -> None:
    email = f"stage3-weak-{uuid4().hex}@example.com"

    response = await async_client.post(
        "/api/identity/register",
        json={"email": email, "password": "password123"},
    )

    assert response.status_code == 400, response.text
    assert "REGISTER_INVALID_PASSWORD" in response.text


async def test_register_accepts_strong_long_passphrase(async_client) -> None:
    email = f"stage3-strong-{uuid4().hex}@example.com"

    response = await async_client.post(
        "/api/identity/register",
        json={"email": email, "password": "correct horse battery staple"},
    )

    assert response.status_code == 201, response.text
    assert response.json()["email"] == email


async def test_register_rejects_password_containing_the_account_email(
    async_client,
) -> None:
    email = f"jordancastellano-{uuid4().hex}@example.com"

    response = await async_client.post(
        "/api/identity/register",
        json={"email": email, "password": email + "99"},
    )

    assert response.status_code == 400, response.text
    assert "REGISTER_INVALID_PASSWORD" in response.text
