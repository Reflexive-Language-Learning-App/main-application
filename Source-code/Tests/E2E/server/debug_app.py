"""Thin wrapper around the real FastAPI app, adding one throwaway route.

`test_identity_stage1.py` (`Tests/Backend/`) mounts a `/_debug/whoami`
route directly onto the shared `app` object at import time, specifically
so Stage 1's pytest suite has something to prove the session cookie
resolves to the right user — its own docstring explains why: no real
protected route exists until Stage 6's `users/me`, and this is the same
`fastapi_users.current_user` dependency that route will use.

This file does the identical thing for the E2E suite, which can't reuse
that pytest file directly because the E2E suite runs against a real,
separately-running `uvicorn` process (a live server a browser talks to),
not an ASGI app imported in-process by a test harness. `app/main.py`
itself is untouched — this module is the only thing that ever imports it,
and only this module is what `uvicorn` is pointed at for local
cross-site dev (`scripts/run-cross-site-dev.sh`) and the
`e2e-cross-site` CI job. Never run in production.

Why the E2E spec needs this at all, rather than trusting the UI: landing
on `/app` after login only proves the *frontend's own* `store/auth.ts`
set `status = "authenticated"` — that happens straight from a successful
login response, with nothing yet to check it against (Stage 6 isn't
built). It would say "authenticated" even if the browser silently
dropped the `SameSite=None` cookie. Hitting this route for real, through
the same browser context, is what actually proves the cookie survived
the cross-site round trip.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "Backend"))

from fastapi import Depends  # noqa: E402

from app.main import app  # noqa: E402
from app.modules.identity.routes import fastapi_users  # noqa: E402

_current_user = fastapi_users.current_user(active=True)


@app.get("/_debug/whoami")
async def _whoami(user=Depends(_current_user)) -> dict[str, str]:
    return {"id": str(user.id), "email": user.email}
