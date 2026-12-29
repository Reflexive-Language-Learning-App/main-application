"""Run once as the release job before starting backend workers."""
import asyncio

from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import get_settings


async def check_lessons():
    engine = create_async_engine(get_settings().database_url)
    try:
        async with engine.connect() as db:
            await db.execute(text("SELECT user_id, topic, state, updated_at FROM lesson_progress LIMIT 0"))
            await db.execute(text("SELECT receipt FROM review_logs LIMIT 0"))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    command.upgrade(Config("alembic.ini"), "head")
    asyncio.run(check_lessons())
