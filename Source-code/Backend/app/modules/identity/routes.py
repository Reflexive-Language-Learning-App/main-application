"""Identity module — accounts, auth, guest-mode, user profiles.

See `Documentation/Foundational/architecture.md` for the module's scope.

Stage 1 of `Documentation/Implementation/Identity & Auth — Initial
Implementation on fastapi-users.md` (§5 wire contract, §10): register,
login, logout only. Everything else in that table — password reset,
email verification, `users/me`, guest mode, OAuth — is a later stage and
is deliberately not mounted here yet (Axiom 4: finish a stage, then test
it, before starting the next).

`auth_backend` is now the `bearer` backend (§12, updated 2026-12-10):
`POST /api/identity/login` returns `{"access_token", "refresh_token",
"token_type"}` in the response body instead of setting a cookie (the
refresh token is spliced in by `UserManager.on_after_login`, not built
here — see `manager.py`). `POST /api/identity/logout` and the new
`POST /api/identity/refresh` both require the request to carry a live
token (`Authorization: Bearer <access_token>` for logout, the refresh
token in the body for refresh) — see `tokens.py` for what "live" means
(rotation + reuse detection). No existing route path or name changed —
only the transport underneath them, plus one new route.

**Hybrid (2026-12-11, §13):** the pre-bearer cookie backend is back
alongside the bearer one, plus a third `both` backend (cookie *and*
bearer must be presented). Cookie is the default; bearer is the
fallback for browsers that block cross-site cookies; `both` is the
Settings "extra security" toggle. `session.py` holds the cookie-specific
routes; `auth.py` explains why the backends cannot accept each other's
tokens. `POST /login` (bearer) and `POST /refresh` keep their exact §12
contracts. The Stage 4 `verify-email/*` routes and `current_verified_user`
below are restored verbatim from `8d92e62` — the §12 bearer commit
(`8d356c8`) deleted them by accident, which left the Stage 4 test module
unable to import.

`/logout`'s own behavior changed, not just its transport: the library's
built-in logout route (`fastapi_users.get_auth_router`) only destroys
the access token; it has no way to also revoke this app's own
refresh-token family, since fastapi-users doesn't know that table
exists. The library's logout route is therefore filtered out of the
router it ships (by name, below) and replaced with the version in this
file, which does both in one request.
"""

import uuid

from fastapi import APIRouter, Body, Depends, HTTPException, Request, status
from fastapi_users import FastAPIUsers, exceptions
from fastapi_users.router.common import ErrorCode
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_async_session
from app.modules.identity import tokens
from app.modules.identity.account import build_account_router
from app.modules.identity.auth import (
    BOUND_PREFIX,
    auth_backend,
    bound_backend,
    cookie_backend,
    get_database_strategy,
    split_credential,
)
from app.modules.identity.manager import get_user_manager
from app.modules.identity.models import User
from app.modules.identity.schemas import UserCreate, UserRead
from app.modules.identity.session import (
    active_user_for,
    build_session_router,
    clear_session_cookies,
)

# Order is lookup order. All three read the same `AccessToken` table, but
# each strategy refuses the other kinds' tokens (`auth._TokenKindStrategy`),
# so which backend matches is decided by the credential's shape, never by
# who happens to be listed first.
fastapi_users = FastAPIUsers[User, uuid.UUID](
    get_user_manager, [auth_backend, cookie_backend, bound_backend]
)

router = APIRouter()

# POST /api/identity/register
router.include_router(fastapi_users.get_register_router(UserRead, UserCreate))

# POST /api/identity/login — kept from the library as-is; the refresh
# token it now also returns is added by `UserManager.on_after_login`,
# not anything in this router.
_bearer_router = fastapi_users.get_auth_router(auth_backend)
_bearer_router.routes = [
    route
    for route in _bearer_router.routes
    if getattr(route, "name", "") != f"auth:{auth_backend.name}.logout"
]
router.include_router(_bearer_router)


class TokenPairResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


_current_user_token = fastapi_users.authenticator.current_user_token(active=True)

# Cookie login/refresh, cookie-capability probe, `GET /session`, and
# `POST /session/transport` (the Settings toggle) — see `session.py`.
router.include_router(build_session_router(_current_user_token))

# Stage 6: `GET/PATCH/DELETE /users/me`, `POST /users/me/password`,
# `POST /logout-all` — account lifecycle (`account.py`). Same
# `_current_user_token` dependency as everything else above (all three
# backends, active users only), passed in rather than imported there to
# avoid a cycle (`account.py` needs `routes.py`'s dependency; `routes.py`
# needs `account.py`'s router).
router.include_router(build_account_router(_current_user_token))


# POST /api/identity/logout — replaces the library's own (filtered out
# above): destroys the access token exactly as the library's did
# (`auth_backend.logout`), and additionally revokes whichever refresh
# family this session minted (`tokens.revoke_family_by_access_token`),
# so a stolen refresh token from a session the user explicitly logged
# out of is dead too, not merely missing its most recent access token.
@router.post("/logout", name=f"auth:{auth_backend.name}.logout")
async def logout(
    user_token: tuple[User, str] = Depends(_current_user_token),
    strategy=Depends(get_database_strategy),
    session: AsyncSession = Depends(get_async_session),
):
    user, presented = user_token
    # `presented` is the raw access token for bearer/cookie sessions and
    # `"<token> <proof>"` for "both" — `split_credential` handles both.
    access_token = split_credential(presented)
    await tokens.revoke_family_by_access_token(session, access_token)
    response = await auth_backend.logout(strategy, user, access_token)
    # Always clear the cookies: a no-op for a bearer session, required for
    # the other two, and it means one logout URL for every transport.
    clear_session_cookies(response)
    return response


# POST /api/identity/refresh — new (§12). No library route to extend
# (`tokens.py`'s own docstring: fastapi-users has no refresh concept at
# all), so this is this app's own route end to end. `tokens.
# consume_and_rotate` does the actual validation/reuse-detection; this
# route's only job is translating its outcomes into the wire contract
# and minting the paired access token once the refresh token's own
# validity is established.
@router.post("/refresh", response_model=TokenPairResponse)
async def refresh(
    body: RefreshRequest,
    strategy=Depends(get_database_strategy),
    user_manager=Depends(get_user_manager),
    session: AsyncSession = Depends(get_async_session),
):
    if body.refresh_token.startswith(BOUND_PREFIX):
        # A "both" session's refresh token only redeems via the cookie
        # route; trading it here would mint a plain bearer session and
        # sidestep the cookie half. Checked *before* consuming, so a
        # mistaken call doesn't burn a valid token.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="REFRESH_TOKEN_INVALID",
        )

    try:
        rotation = await tokens.consume_and_rotate(session, body.refresh_token)
    except tokens.RefreshTokenInvalid:
        # Deliberately one error, one status, for both "never valid"
        # and "valid once, now reused" — `tokens.RefreshTokenReused`'s
        # own docstring explains why distinguishing them to the caller
        # would be a small oracle.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="REFRESH_TOKEN_INVALID",
        )

    user = await active_user_for(rotation, user_manager)
    if user is None:
        # Account gone, or deactivated since this token was issued (doc
        # §9 #7) — same wire-level answer as any other dead token.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="REFRESH_TOKEN_INVALID",
        )

    new_access_token = await strategy.write_token(user)
    new_refresh_token = await tokens.issue_rotation(session, rotation, new_access_token)

    return TokenPairResponse(access_token=new_access_token, refresh_token=new_refresh_token)


@router.post(
    "/verify-email/send",
    status_code=status.HTTP_202_ACCEPTED,
    name="verify:request-token",
)
async def verify_email_send(
    request: Request,
    email: EmailStr = Body(..., embed=True),
    user_manager=Depends(get_user_manager),
) -> None:
    try:
        user = await user_manager.get_by_email(email)
        await user_manager.request_verify(user, request)
    except (
        exceptions.UserNotExists,
        exceptions.UserInactive,
        exceptions.UserAlreadyVerified,
    ):
        # Same response regardless of why — matches the library's own
        # `/request-verify-token` and the proposal's own enumeration
        # stance (`email-verification.md` §6: 200 "sent regardless of
        # current verification state").
        pass


@router.post(
    "/verify-email/confirm",
    response_model=UserRead,
    name="verify:verify",
)
async def verify_email_confirm(
    request: Request,
    token: str = Body(..., embed=True),
    user_manager=Depends(get_user_manager),
) -> User:
    try:
        return await user_manager.verify(token, request)
    except (exceptions.InvalidVerifyToken, exceptions.UserNotExists):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorCode.VERIFY_USER_BAD_TOKEN,
        )
    except exceptions.UserAlreadyVerified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorCode.VERIFY_USER_ALREADY_VERIFIED,
        )


async def current_verified_user(
    user: User = Depends(fastapi_users.current_user(active=True)),
) -> User:
    """Soft-gate dependency (doc §9 #1) — not wired to any route yet.

    `active=True` reuses the library's own check (still 401s an
    inactive/unauthenticated caller exactly as before); the
    verification check is done here, separately, so the 403 carries the
    structured body the open-item decision specifies instead of the
    library's bare one.
    """
    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": "email_not_verified"},
        )
    return user


# --- Stage 5: password reset (doc §5 wire contract, §7) --------------------
# Same pattern as `verify-email/*` above: the library's
# `get_reset_password_router()` logic, re-mounted under the proposal's
# paths (`/forgot-password` → `/password-reset/request`,
# `/reset-password` → `/password-reset/confirm`). Error codes are the
# library's own, which `ResetPasswordView.vue` already switches on.


@router.post(
    "/password-reset/request",
    status_code=status.HTTP_202_ACCEPTED,
    name="reset:forgot_password",
)
async def password_reset_request(
    request: Request,
    email: EmailStr = Body(..., embed=True),
    user_manager=Depends(get_user_manager),
) -> None:
    try:
        user = await user_manager.get_by_email(email)
        await user_manager.forgot_password(user, request)
    except (exceptions.UserNotExists, exceptions.UserInactive):
        # Same 202 either way — no enumeration (`password-reset.md` §3).
        pass


@router.post(
    "/password-reset/confirm",
    status_code=status.HTTP_204_NO_CONTENT,
    name="reset:reset_password",
)
async def password_reset_confirm(
    request: Request,
    token: str = Body(...),
    password: str = Body(...),
    user_manager=Depends(get_user_manager),
) -> None:
    try:
        await user_manager.reset_password(token, password, request)
    except (
        exceptions.InvalidResetPasswordToken,
        exceptions.UserNotExists,
        exceptions.UserInactive,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorCode.RESET_PASSWORD_BAD_TOKEN,
        )
    except exceptions.InvalidPasswordException as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": ErrorCode.RESET_PASSWORD_INVALID_PASSWORD, "reason": e.reason},
        )
