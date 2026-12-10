"""Identity module — accounts, auth, guest-mode, user profiles.

See `Documentation/Foundational/architecture.md` for the module's scope.

Stage 1 of `Documentation/Implementation/Identity & Auth — Initial
Implementation on fastapi-users.md` (§5 wire contract, §10): register,
login, logout only. Everything else in that table — password reset,
email verification, `users/me`, guest mode, OAuth — is a later stage and
is deliberately not mounted here yet (Axiom 4: finish a stage, then test
it, before starting the next).

Stage 4 (doc §5 wire contract, §9 #1; `email-verification.md`) adds
email verification:

- `verify-email/send` / `verify-email/confirm` below are *not*
  `fastapi_users.get_verify_router()` mounted as-is. That router's own
  paths are `/request-verify-token` and `/verify` — doc §5 calls
  renaming "a one-line prefix/route-rename concern, not architectural",
  but a path is part of a route's identity in FastAPI, so there's no
  single-line way to rename one post-hoc; the two handlers below are a
  thin, deliberately line-for-line port of `fastapi_users.router.
  verify.get_verify_router`'s bodies (same calls into `UserManager`,
  same exception mapping) under the proposal's actual path names, so
  the Vue frontend keeps targeting `email-verification.md` §6's wire
  contract instead of the library's example routes.
- `send` takes `email` in the body and is unauthenticated, matching the
  library's real `request_verify()` call shape (and, same as
  `forgot-password`, always 200s to avoid leaking which emails are
  registered) — not `email-verification.md` §6's original
  "(authenticated; no body)" sketch, written before `fastapi-users` was
  chosen as the implementation vehicle. This is the same kind of
  accepted mechanism gap the Implementation doc's §7 table already
  calls out for the sibling password-reset flow.
- `current_verified_user` is the soft-gate dependency (doc §9 #1): it
  reuses the library's own `active=True` check and then separately
  checks `is_verified`, returning the structured `403
  {"error": "email_not_verified"}` the open-item decision promises —
  the library's own built-in `current_user(verified=True)` raises a
  bare `403` with no body, which doesn't match that contract. Nothing
  in this module calls it yet: no ranked-leaderboard route exists in
  `reflex_arena/routes.py` as of this stage (it's still a routing stub),
  so there is nothing real to gate. It's exported here so Stage 9 (or
  whenever ranked-leaderboard submission is actually built) can import
  it as `Depends(current_verified_user)` rather than re-deriving the
  same check.
"""

import uuid

from fastapi import APIRouter, Body, Depends, HTTPException, Request, status
from fastapi_users import FastAPIUsers, exceptions
from fastapi_users.router.common import ErrorCode
from pydantic import EmailStr

from app.modules.identity.auth import auth_backend
from app.modules.identity.manager import get_user_manager
from app.modules.identity.models import User
from app.modules.identity.schemas import UserCreate, UserRead

fastapi_users = FastAPIUsers[User, uuid.UUID](get_user_manager, [auth_backend])

router = APIRouter()

# POST /api/identity/register
router.include_router(fastapi_users.get_register_router(UserRead, UserCreate))

# POST /api/identity/login, POST /api/identity/logout
router.include_router(fastapi_users.get_auth_router(auth_backend))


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
