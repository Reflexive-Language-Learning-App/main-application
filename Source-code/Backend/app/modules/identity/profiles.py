"""Profile API, and Identity's public `current_user` export for other modules."""

from dataclasses import dataclass
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.modules.identity.models import User
from app.modules.identity.routes import current_verified_user, fastapi_users

# Signed-in, active and email-verified. Other modules depend on this name.
current_user = current_verified_user
current_active_user = fastapi_users.current_user(active=True)

router = APIRouter()


@dataclass(frozen=True)
class ActiveAccount:
    id: UUID
    is_verified: bool


async def active_account(user: User = Depends(current_active_user)) -> ActiveAccount:
    """Minimal account data for features with conditional verification."""
    return ActiveAccount(id=user.id, is_verified=user.is_verified)


async def current_user_id(user: User = Depends(current_user)) -> UUID:
    """What other modules should depend on: just the signed-in learner's id."""
    return user.id


class Profile(BaseModel):
    id: UUID
    email: str
    is_verified: bool


@router.get("/profile", response_model=Profile)
async def read_profile(user: User = Depends(current_user)) -> Profile:
    return Profile(id=user.id, email=user.email, is_verified=user.is_verified)
