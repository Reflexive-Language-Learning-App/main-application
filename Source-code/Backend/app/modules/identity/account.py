"""Stage 6: account lifecycle (Implementation doc §5, §8, §10).

- `GET    /users/me`           — who am I (also what the frontend uses to
                                 rehydrate after a reload, together with
                                 `GET /session` for the transport).
- `PATCH  /users/me`           — change email. Needs the current password.
- `POST   /users/me/password`  — change password. Needs the current
                                 password; revokes every session, then
                                 reissues one for the caller in the same
                                 transport.
- `DELETE /users/me`           — deactivate (`is_active = false`, open
                                 decision #7), revoke every session. Needs
                                 the current password. No hard delete.
- `POST   /logout-all`         — revoke every session, the caller's too.

Not the library's `get_users_router()`: its `PATCH /me` changes email and
password with no current-password check, and its `DELETE /{id}` is
superuser-only (doc §5). The shape here follows the reference template
(§11): separate password route with `current_password`, `409` on a
duplicate email.

Why the current password is required for email change and deactivation
too: a stolen session (e.g. XSS, §13) could otherwise change the email
and then use Stage 5's reset to take the account over, or lock the
owner out. Re-entering the password is the one thing the session alone
can't supply. `logout-all` doesn't need it — it only ever reduces access.
"""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import Response
from fastapi_users import exceptions
from fastapi_users.router.common import ErrorCode
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_async_session
from app.modules.identity import tokens
from app.modules.identity.auth import PlainStrategy, get_bound_strategy, get_database_strategy
from app.modules.identity.manager import get_user_manager
from app.modules.identity.models import User
from app.modules.identity.schemas import UserRead, UserUpdate
from app.modules.identity.session import clear_session_cookies, mint_session, transport_of

CURRENT_PASSWORD_INCORRECT = "CURRENT_PASSWORD_INCORRECT"
NEW_PASSWORD_SAME_AS_CURRENT = "NEW_PASSWORD_SAME_AS_CURRENT"


class EmailChange(BaseModel):
    email: EmailStr
    current_password: str


class PasswordChange(BaseModel):
    current_password: str
    new_password: str


class Deactivate(BaseModel):
    current_password: str


def _check_current_password(user_manager, user: User, password: str) -> None:
    verified, _ = user_manager.password_helper.verify_and_update(password, user.hashed_password)
    if not verified:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=CURRENT_PASSWORD_INCORRECT)


def build_account_router(current_user_token) -> APIRouter:
    """`current_user_token` is `routes.py`'s dependency (all three
    backends, active users only); passed in to avoid an import cycle."""
    router = APIRouter()

    @router.get("/users/me", response_model=UserRead)
    async def me(user_token: tuple[User, str] = Depends(current_user_token)) -> User:
        return user_token[0]

    @router.patch("/users/me", response_model=UserRead)
    async def change_email(
        request: Request,
        body: EmailChange,
        user_token: tuple[User, str] = Depends(current_user_token),
        user_manager=Depends(get_user_manager),
    ) -> User:
        user, _ = user_token
        _check_current_password(user_manager, user, body.current_password)
        try:
            # `_update` resets `is_verified` when the email actually
            # changes; `on_after_update` then sends verification to the
            # new address.
            return await user_manager.update(UserUpdate(email=body.email), user, safe=True, request=request)
        except exceptions.UserAlreadyExists:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=ErrorCode.UPDATE_USER_EMAIL_ALREADY_EXISTS,
            )

    @router.post("/users/me/password")
    async def change_password(
        request: Request,
        body: PasswordChange,
        user_token: tuple[User, str] = Depends(current_user_token),
        user_manager=Depends(get_user_manager),
        plain: PlainStrategy = Depends(get_database_strategy),
        bound=Depends(get_bound_strategy),
        session: AsyncSession = Depends(get_async_session),
    ) -> Response:
        """Every session ends (`UserManager.on_after_update`, Stage 5's
        hook), including the one making this request; the caller then
        gets a *new* session in the transport they were using, so they
        stay signed in on this device and nowhere else. A fresh session
        rather than keeping the old one also means a token captured
        before the change is useless after it."""
        user, presented = user_token
        transport: Literal["cookie", "both", "bearer"] = transport_of(request, presented)
        _check_current_password(user_manager, user, body.current_password)
        if body.new_password == body.current_password:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=NEW_PASSWORD_SAME_AS_CURRENT)
        try:
            user = await user_manager.update(
                UserUpdate(password=body.new_password), user, safe=True, request=request
            )
        except exceptions.InvalidPasswordException as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": ErrorCode.UPDATE_USER_INVALID_PASSWORD, "reason": e.reason},
            )
        return await mint_session(transport, user, plain, bound, session)

    @router.delete("/users/me", status_code=status.HTTP_204_NO_CONTENT)
    async def deactivate(
        body: Deactivate,
        user_token: tuple[User, str] = Depends(current_user_token),
        user_manager=Depends(get_user_manager),
        session: AsyncSession = Depends(get_async_session),
    ) -> Response:
        """Open decision #7: deactivate, not delete. Login, refresh and
        every authenticated route already refuse inactive users; this
        also ends the sessions now rather than at their next check."""
        user, _ = user_token
        _check_current_password(user_manager, user, body.current_password)
        await user_manager.user_db.update(user, {"is_active": False})
        await tokens.revoke_all_sessions_for_user(session, user.id)
        response = Response(status_code=status.HTTP_204_NO_CONTENT)
        clear_session_cookies(response)
        return response

    @router.post("/logout-all", status_code=status.HTTP_204_NO_CONTENT)
    async def logout_all(
        user_token: tuple[User, str] = Depends(current_user_token),
        session: AsyncSession = Depends(get_async_session),
    ) -> Response:
        user, _ = user_token
        await tokens.revoke_all_sessions_for_user(session, user.id)
        response = Response(status_code=status.HTTP_204_NO_CONTENT)
        clear_session_cookies(response)
        return response

    return router
