"""Smoke test for the FastAPI app wiring itself together.

This is the baseline-health check Axiom 6 asks for before any new
backend work starts, not a feature test.
"""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Backend"))

from app.main import app  # noqa: E402

client = TestClient(app)


def test_health_check_returns_ok() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
