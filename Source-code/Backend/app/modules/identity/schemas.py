"""Pydantic schemas for the identity wire contract.

Stage 1 only needs register/login/logout, so only `UserRead` and
`UserCreate` are exercised today; `UserUpdate` is defined now because
`fastapi-users`' generics expect all three together, but nothing mounts
a users-router against it until Stage 6.
"""

import uuid

from fastapi_users import schemas


class UserRead(schemas.BaseUser[uuid.UUID]):
    is_guest: bool = False


class UserCreate(schemas.BaseUserCreate):
    pass


class UserUpdate(schemas.BaseUserUpdate):
    pass
