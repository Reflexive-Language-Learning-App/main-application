"""Language settings must not create, reset or advance a lesson."""
from uuid import uuid4

from app.modules.identity.models import User
from app.modules.immersion.progress.models import UserLanguageState
from app.modules.immersion.sentences import Preferences, Request, practice, read_preferences


async def test_read_and_save_settings_without_opening_practice(db_session):
    user = User(email=f"{uuid4()}@example.org", hashed_password="unused")
    db_session.add(user)
    await db_session.commit()
    assert await read_preferences("es", user.id, db_session) == Preferences()
    assert await db_session.get(UserLanguageState, (user.id, "es")) is None
    saved = {"attempt": {"token": "resume-me"}, "recent": ["prior"]}
    row = UserLanguageState(user_id=user.id, language_code="es", sentence_practice=saved.copy())
    db_session.add(row)
    await db_session.commit()
    prefs = Preferences(quiet=True, unrestricted=True)
    await practice(Request(action="save", preferences=prefs), user.id, db_session)
    assert await read_preferences("es", user.id, db_session) == prefs
    await db_session.refresh(row)
    assert row.sentence_practice == {**saved, "preferences": prefs.model_dump()}
