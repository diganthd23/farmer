"""User account, accessibility settings, consent, and delete-my-data routes."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.auth import serialize_user
from app.core.deps import get_current_user, log_event
from app.core.security import utcnow
from app.db.session import get_db
from app.models.user import RefreshToken, User, UserRole
from app.schemas.auth import UserOut, UserUpdateIn
from app.schemas.common import OkResponse

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserOut)
def get_me(user: User = Depends(get_current_user)) -> UserOut:
    return serialize_user(user)


@router.patch("/me", response_model=UserOut)
def update_me(
    payload: UserUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    fields = payload.model_dump(exclude_unset=True)
    roles = fields.pop("roles", None)

    for key, val in fields.items():
        setattr(user, key, val)

    if payload.location_consent or payload.data_consent:
        user.consent_at = utcnow()

    if roles is not None:
        existing_admin = any(r.role == "admin" for r in user.roles)
        user.roles.clear()
        db.flush()
        new_roles = list(dict.fromkeys(roles))
        if existing_admin and "admin" not in new_roles:
            new_roles.append("admin")
        for r in new_roles:
            db.add(UserRole(user_id=user.id, role=r))

    log_event(db, user.id, "user", user.id, "preferences_updated", {"keys": list(fields.keys())})
    db.commit()
    db.refresh(user)
    return serialize_user(user)


@router.delete("/me", response_model=OkResponse)
def delete_my_account(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OkResponse:
    """Anonymize PII and soft-delete the account per privacy policy."""
    user.full_name = "Deleted User"
    user.phone = f"deleted-{user.id[:8]}"
    user.is_active = False
    user.deleted_at = utcnow()
    user.location_consent = False
    user.data_consent = False

    tokens = db.scalars(select(RefreshToken).where(RefreshToken.user_id == user.id)).all()
    for tok in tokens:
        tok.revoked = True

    log_event(db, user.id, "user", user.id, "account_deleted", {})
    db.commit()
    return OkResponse(ok=True, message="Account and personal data removed.")
