"""FastAPI entrypoint for the modular monolith.

Deployment topology, module boundaries, and vertical-slice code
organization are settled in `Documentation/Foundational/architecture.md`.
Each module below owns its own routes; this file only wires them together.

No module has real endpoints yet — this is scaffolding only, per
`Documentation/Implementation/README.md` (nothing here is a shipped stage).
"""

from fastapi import FastAPI

from app.core.config import get_settings
from app.modules.content.routes import router as content_router
from app.modules.identity.routes import router as identity_router
from app.modules.immersion.routes import router as immersion_router
from app.modules.reflex_arena.routes import router as reflex_arena_router
from app.modules.social.routes import router as social_router

settings = get_settings()

app = FastAPI(title=settings.app_name)

app.include_router(identity_router, prefix="/api/identity", tags=["Identity"])
app.include_router(immersion_router, prefix="/api/immersion", tags=["Immersion"])
app.include_router(reflex_arena_router, prefix="/api/reflex-arena", tags=["ReflexArena"])
app.include_router(social_router, prefix="/api/social", tags=["Social"])
app.include_router(content_router, prefix="/api/content", tags=["Content"])


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    """Liveness probe. Verified before any new work, per Axiom 6."""
    return {"status": "ok"}
