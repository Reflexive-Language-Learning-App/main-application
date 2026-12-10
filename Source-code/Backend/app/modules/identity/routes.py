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

`/logout`'s own behavior changed, not just its transport: the library's
built-in logout route (`fastapi_users.get_auth_router`) only destroys
the access token; it has no way to also revoke this app's own
refresh-token family, since fastapi-users doesn't know that table
exists. The library's logout route is therefore filtered out of the
router it ships (by name, below) and replaced with the version in this
file, which does both in one request.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi_users import FastAPIUsers, exceptions
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_async_session
from app.modules.identity import tokens
from app.modules.identity.auth import auth_backend, get_database_strategy
from app.modules.identity.manager import get_user_manager
from app.modules.identity.models import User
from app.modules.identity.schemas import UserCreate, UserRead

fastapi_users = FastAPIUsers[User, uuid.UUID](get_user_manager, [auth_backend])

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
    _, access_token = user_token
    await tokens.revoke_family_by_access_token(session, access_token)
    return await auth_backend.logout(strategy, *user_token)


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

    try:
        user = await user_manager.get(rotation.user_id)
    except exceptions.UserNotExists:
        # The account this refresh token was issued for no longer
        # exists — same wire-level answer as any other dead token;
        # nothing left to revoke that `consume_and_rotate` hasn't
        # already accounted for (the row itself is still marked
        # `rotated_at`, correctly, regardless of this).
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="REFRESH_TOKEN_INVALID",
        )

    if not user.is_active:
        # Deactivated since this refresh token was issued (doc §9 #7):
        # the account-level check `fastapi_users.current_user(active=
        # True)` already does on every bearer request, done here too so
        # a deactivated account can't keep minting fresh access tokens
        # through `/refresh` alone.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="REFRESH_TOKEN_INVALID",
        )

    new_access_token = await strategy.write_token(user)
    new_refresh_token = await tokens.issue_rotation(session, rotation, new_access_token)

    return TokenPairResponse(access_token=new_access_token, refresh_token=new_refresh_token)
