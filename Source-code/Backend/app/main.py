"""FastAPI entrypoint for the modular monolith.

Deployment topology, module boundaries, and vertical-slice code
organization are settled in `Documentation/Foundational/architecture.md`.
Each module below owns its own routes; this file only wires them together.

Identity & Auth Stage 2 (Implementation doc, Build Ladder) lives here as
two middlewares, not a module: both govern every route, not just
`/api/identity/*`, so they don't belong inside that module.

Note (§12, updated 2026-12-10): session auth moved from a `SameSite=None`
cookie to a `Bearer` token in the `Authorization` header (see
`app/modules/identity/auth.py`). `OriginAllowlistMiddleware` is kept
unchanged — it still guards every mutating request by `Origin`
regardless of how that request authenticates, which remains useful
defense-in-depth even though a forged cross-site request can no longer
ride an ambient session cookie the way the original CSRF threat model
assumed.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.csrf import OriginAllowlistMiddleware
from app.modules.content.routes import router as content_router
from app.modules.identity.profiles import router as profile_router
from app.modules.identity.routes import router as identity_router
from app.modules.immersion.routes import router as immersion_router
from app.modules.reflex_arena.routes import router as reflex_arena_router
from app.modules.social.routes import router as social_router

settings = get_settings()

app = FastAPI(title=settings.app_name)

# Order matters: the middleware added *last* ends up outermost (Starlette
# builds the stack from the end of `user_middleware` inward), so it runs
# first on the way in. CSRF rejection should happen before CORS's own
# header dance, not after — so CORSMiddleware goes first, the allowlist
# check second.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(
    OriginAllowlistMiddleware,
    allowed_origins=settings.cors_allowed_origins,
)

app.include_router(identity_router, prefix="/api/identity", tags=["Identity"])
app.include_router(profile_router, prefix="/api/identity", tags=["Identity"])
app.include_router(immersion_router, prefix="/api/immersion", tags=["Immersion"])
app.include_router(reflex_arena_router, prefix="/api/reflex-arena", tags=["ReflexArena"])
app.include_router(social_router, prefix="/api/social", tags=["Social"])
app.include_router(content_router, prefix="/api/content", tags=["Content"])


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    """Liveness probe. Verified before any new work, per Axiom 6."""
    return {"status": "ok"}
