"""FastAPI authentication, RBAC, and audit logging dependencies."""

from collections.abc import Iterable
from typing import Any

from fastapi import Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import decode_token
from app.db.session import get_db
from app.models.operations import EventLog
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_user_roles(user: User) -> list[str]:
    return [r.role for r in user.roles]


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if creds is None or not creds.credentials:
        raise AppError("UNAUTHORIZED", status_code=status.HTTP_401_UNAUTHORIZED)
    payload = decode_token(creds.credentials, expected_type="access")
    user_id = payload.get("sub")
    user = db.get(User, user_id)
    if user is None or user.deleted_at is not None or not user.is_active or user.is_blocked:
        raise AppError("UNAUTHORIZED", status_code=status.HTTP_401_UNAUTHORIZED)
    return user


def get_optional_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    if creds is None or not creds.credentials:
        return None
    try:
        return get_current_user(creds=creds, db=db)
    except AppError:
        return None


def require_roles(allowed_roles: Iterable[str]):
    allowed = set(allowed_roles)

    def _checker(user: User = Depends(get_current_user)) -> User:
        roles = set(get_user_roles(user))
        if "admin" in roles:
            return user
        if not roles.intersection(allowed):
            raise AppError(
                "FORBIDDEN_ROLE",
                status_code=status.HTTP_403_FORBIDDEN,
                next_step="switch_role",
            )
        return user

    return _checker


def log_event(
    db: Session,
    actor_user_id: str | None,
    entity_type: str,
    entity_id: str,
    action: str,
    payload: dict[str, Any] | None = None,
) -> EventLog:
    entry = EventLog(
        actor_user_id=actor_user_id,
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        payload_json=payload or {},
    )
    db.add(entry)
    return entry
