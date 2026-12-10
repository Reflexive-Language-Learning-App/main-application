"""Identity module — accounts, auth, guest-mode, user profiles.

See `Documentation/Foundational/architecture.md` for the module's scope.

Stage 1 of `Documentation/Implementation/Identity & Auth — Initial
Implementation on fastapi-users.md` (§5 wire contract, §10): register,
login, logout only. Everything else in that table — password reset,
email verification, `users/me`, guest mode, OAuth — is a later stage and
is deliberately not mounted here yet (Axiom 4: finish a stage, then test
it, before starting the next).

`auth_backend` is now the `bearer` backend (§12, updated 2026-12-10):
`POST /api/identity/login` returns `{"access_token", "token_type"}` in
the response body instead of setting a cookie, and
`POST /api/identity/logout` requires `Authorization: Bearer <token>`.
No route paths or names changed — only the transport underneath them.
"""

import uuid

from fastapi import APIRouter
from fastapi_users import FastAPIUsers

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
