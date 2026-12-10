"""Hybrid session transport: cookie by default, bearer as the fallback,
and an opt-in "both" mode for extra security (2026-12-11, §13).

Three ways the *same* opaque, DB-backed, revocable session can reach the
server (`auth.py` has the backends):

- `cookie` (default where the browser allows it): access + refresh tokens
  live in `HttpOnly` cookies. Injected JS can use the session in-page but
  cannot read, copy or exfiltrate either token.
- `bearer` (fallback): the §12 header scheme. Used when the browser
  blocks third-party cookies (WebKit/Safari — no `SameSite`/`Secure`
  combination gets around that), detected by an actual round trip
  (`cookie-probe` below), not by sniffing the user agent.
- `both` (the Settings toggle): the cookie token **and** a bearer value
  derived from it (`auth.bearer_proof`) must be presented together. A
  bearer lifted by XSS is useless without the HttpOnly cookie, and a
  forged cross-site request that rides the cookie has no way to add the
  header. The refresh token stays in an HttpOnly cookie in this mode, so
  JS only ever holds the short-lived bearer half.

What none of this does: stop XSS from making requests *from inside the
victim's page* while it runs, or protect against a stolen password. It
narrows what an XSS can walk away with; it is not a substitute for
keeping scripts out (CSP, output encoding).

Everything here reuses `tokens.py` unchanged apart from an optional
prefix — rotation, reuse detection, family expiry and logout-revocation
behave identically in every mode.
"""

import secrets
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse, Response
from fastapi.security import OAuth2PasswordRequestForm
from fastapi_users import exceptions
from fastapi_users.router.common import ErrorCode
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_async_session
from app.modules.identity import tokens
from app.modules.identity.auth import (
    ACCESS_TOKEN_LIFETIME_SECONDS,
    BOUND_PREFIX,
    PROBE_COOKIE_NAME,
    REFRESH_COOKIE_NAME,
    REFRESH_COOKIE_PATH,
    SESSION_COOKIE_NAME,
    PlainStrategy,
    bearer_proof,
    get_bound_strategy,
    get_database_strategy,
    split_credential,
)
from app.modules.identity.manager import get_user_manager
from app.modules.identity.models import User

# One place for the attributes, so set and clear can never drift (a
# cookie is only deleted by a `Set-Cookie` whose attributes match).
_COOKIE_ATTRS = {"secure": True, "httponly": True, "samesite": "none"}
_PROBE_PATH = "/api/identity/session"

_REFRESH_INVALID = {"detail": "REFRESH_TOKEN_INVALID"}


def set_session_cookies(response: Response, access_raw: str, refresh_raw: str) -> None:
    response.set_cookie(
        SESSION_COOKIE_NAME,
        access_raw,
        max_age=ACCESS_TOKEN_LIFETIME_SECONDS,
        path="/",
        **_COOKIE_ATTRS,
    )
    response.set_cookie(
        REFRESH_COOKIE_NAME,
        refresh_raw,
        max_age=tokens.REFRESH_TOKEN_FAMILY_LIFETIME_SECONDS,
        path=REFRESH_COOKIE_PATH,
        **_COOKIE_ATTRS,
    )


def clear_session_cookies(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE_NAME, path="/", **_COOKIE_ATTRS)
    response.delete_cookie(REFRESH_COOKIE_NAME, path=REFRESH_COOKIE_PATH, **_COOKIE_ATTRS)


async def active_user_for(rotation: tokens.RotationResult, user_manager) -> User | None:
    """The user a just-consumed refresh token belongs to, or `None` if
    that account is gone or deactivated since it was issued (doc §9 #7).
    Shared by `/refresh` and `/cookie/refresh` so the rule cannot drift.
    """
    try:
        user = await user_manager.get(rotation.user_id)
    except exceptions.UserNotExists:
        return None
    return user if user.is_active else None


def transport_of(request: Request, presented: str) -> Literal["cookie", "both", "bearer"]:
    """Which transport `presented` (whatever `current_user_token` just
    authenticated) actually came in on. Public — `account.py`'s
    password-change route needs this too, to reissue the caller's
    session in the same transport rather than silently downgrading or
    upgrading it (§13's own hybrid design: a transport change is only
    ever the explicit `/session/transport` toggle, never a side effect
    of an unrelated action)."""
    if " " in presented:
        return "both"
    if request.cookies.get(SESSION_COOKIE_NAME) == presented:
        return "cookie"
    return "bearer"


async def mint_session(
    transport: Literal["cookie", "both", "bearer"],
    user: User,
    plain: PlainStrategy,
    bound,
    session: AsyncSession,
) -> Response:
    """Issue a brand-new, unrelated-to-anything-before-it session for
    `user`, in the given transport. Factored out of `cookie_login` /
    `switch_transport` above so `account.py`'s password-change route
    reissues a session in exactly the shape those two already use —
    one place decides what a fresh "bearer"/"cookie"/"both" session
    looks like on the wire, not three.
    """
    if transport == "bearer":
        access = await plain.write_token(user)
        refresh = await tokens.issue_refresh_family(session, user.id, access)
        return JSONResponse(
            {
                "access_token": access,
                "refresh_token": refresh,
                "token_type": "bearer",
                "transport": "bearer",
            }
        )

    is_bound = transport == "both"
    prefix = BOUND_PREFIX if is_bound else ""
    access = await (bound if is_bound else plain).write_token(user)
    refresh = await tokens.issue_refresh_family(session, user.id, access, prefix=prefix)

    if is_bound:
        response: Response = JSONResponse(
            {"transport": "both", "access_token": bearer_proof(access)}
        )
    else:
        response = JSONResponse({"transport": "cookie"})
    set_session_cookies(response, access, refresh)
    return response


class SwitchRequest(BaseModel):
    # `bearer` is deliberately not a target: a bearer session only comes
    # from a password login, never from converting another session.
    transport: Literal["cookie", "both"]


def build_session_router(current_user_token) -> APIRouter:
    """`current_user_token` is `routes.py`'s dependency (all three
    backends); passed in rather than imported to avoid a cycle."""
    router = APIRouter()

    # --- Capability probe ------------------------------------------------
    # Falsifiable, per AGENTS.md: "does a cross-site cookie actually
    # survive in *this* browser?" Answered by trying it, with a throwaway
    # cookie, before any session exists — so a browser that blocks
    # cookies is found out without minting (and orphaning) a session.

    @router.post("/session/cookie-probe", status_code=status.HTTP_204_NO_CONTENT)
    async def cookie_probe_set() -> Response:
        response = Response(status_code=status.HTTP_204_NO_CONTENT)
        response.set_cookie(
            PROBE_COOKIE_NAME,
            secrets.token_urlsafe(8),
            max_age=60,
            path=_PROBE_PATH,
            **_COOKIE_ATTRS,
        )
        return response

    @router.get("/session/cookie-probe")
    async def cookie_probe_check(request: Request) -> JSONResponse:
        response = JSONResponse({"cookies_work": PROBE_COOKIE_NAME in request.cookies})
        response.delete_cookie(PROBE_COOKIE_NAME, path=_PROBE_PATH, **_COOKIE_ATTRS)
        return response

    # --- Cookie login / refresh -----------------------------------------

    @router.post("/cookie/login", status_code=status.HTTP_204_NO_CONTENT)
    async def cookie_login(
        request: Request,
        credentials: OAuth2PasswordRequestForm = Depends(),
        user_manager=Depends(get_user_manager),
        strategy: PlainStrategy = Depends(get_database_strategy),
        session: AsyncSession = Depends(get_async_session),
    ) -> Response:
        # Same checks and same error code as the library's own login
        # route (`fastapi_users.router.auth`), which can't be reused here
        # because it has no hook for the second (refresh) cookie.
        user = await user_manager.authenticate(credentials)
        if user is None or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ErrorCode.LOGIN_BAD_CREDENTIALS,
            )
        access = await strategy.write_token(user)
        refresh = await tokens.issue_refresh_family(session, user.id, access)
        response = Response(status_code=status.HTTP_204_NO_CONTENT)
        set_session_cookies(response, access, refresh)
        await user_manager.on_after_login(user, request, response)
        return response

    @router.post("/cookie/refresh")
    async def cookie_refresh(
        request: Request,
        user_manager=Depends(get_user_manager),
        plain: PlainStrategy = Depends(get_database_strategy),
        bound=Depends(get_bound_strategy),
        session: AsyncSession = Depends(get_async_session),
    ) -> Response:
        def invalid() -> JSONResponse:
            response = JSONResponse(_REFRESH_INVALID, status_code=status.HTTP_401_UNAUTHORIZED)
            clear_session_cookies(response)
            return response

        raw = request.cookies.get(REFRESH_COOKIE_NAME)
        if not raw:
            return invalid()
        try:
            rotation = await tokens.consume_and_rotate(session, raw)
        except tokens.RefreshTokenInvalid:
            return invalid()
        user = await active_user_for(rotation, user_manager)
        if user is None:
            return invalid()

        # The refresh token itself says which kind of session this is.
        is_bound = raw.startswith(BOUND_PREFIX)
        prefix = BOUND_PREFIX if is_bound else ""
        access = await (bound if is_bound else plain).write_token(user)
        refresh = await tokens.issue_rotation(session, rotation, access, prefix=prefix)

        if is_bound:
            response: Response = JSONResponse({"access_token": bearer_proof(access)})
        else:
            response = Response(status_code=status.HTTP_204_NO_CONTENT)
        set_session_cookies(response, access, refresh)
        return response

    # --- Who am I / which transport -----------------------------------

    @router.get("/session")
    async def session_info(
        request: Request,
        user_token: tuple[User, str] = Depends(current_user_token),
    ) -> dict[str, str]:
        user, presented = user_token
        return {"email": user.email, "transport": transport_of(request, presented)}

    # --- Switch an existing session to cookie / both ---------------------

    @router.post("/session/transport")
    async def switch_transport(
        body: SwitchRequest,
        user_token: tuple[User, str] = Depends(current_user_token),
        plain: PlainStrategy = Depends(get_database_strategy),
        bound=Depends(get_bound_strategy),
        session: AsyncSession = Depends(get_async_session),
    ) -> Response:
        """Replace the caller's session with a fresh one of the requested
        kind: mint the new session first, then revoke the old one (token
        *and* refresh family), so there is never a moment with neither.
        Callers should have confirmed `cookie-probe` first — if the
        browser then drops the cookies anyway, the user is logged out
        (recoverable by logging in), not locked out.
        """
        user, presented = user_token
        old_access = split_credential(presented)
        is_bound = body.transport == "both"
        prefix = BOUND_PREFIX if is_bound else ""

        access = await (bound if is_bound else plain).write_token(user)
        refresh = await tokens.issue_refresh_family(session, user.id, access, prefix=prefix)

        await tokens.revoke_family_by_access_token(session, old_access)
        await plain.destroy_token(old_access, user)

        if is_bound:
            response: Response = JSONResponse(
                {"transport": "both", "access_token": bearer_proof(access)}
            )
        else:
            response = JSONResponse({"transport": "cookie"})
        set_session_cookies(response, access, refresh)
        return response

    return router
