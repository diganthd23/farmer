"""Authentication routes: OTP request/verify (dev mock OTP), JWT refresh, logout."""

import logging
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import get_user_roles, log_event
from app.core.errors import AppError
from app.core.security import (
    create_token,
    decode_token,
    enforce_rate_limit,
    generate_otp,
    hash_secret,
    mask_phone,
    utcnow,
    verify_secret,
)
from app.db.session import get_db
from app.models.user import OtpCode, RefreshToken, User, UserRole
from app.schemas.auth import (
    AuthTokensOut,
    RefreshIn,
    RequestOtpIn,
    RequestOtpOut,
    UserOut,
    VerifyOtpIn,
)

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger("farmconnect.auth")


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def serialize_user(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        phone=user.phone,
        full_name=user.full_name,
        avatar_icon=user.avatar_icon,
        phone_verified=user.phone_verified,
        roles=get_user_roles(user),
        preferred_lang=user.preferred_lang,
        low_literacy_mode=user.low_literacy_mode,
        auto_read=user.auto_read,
        voice_speed=user.voice_speed,
        text_scale=user.text_scale,
        theme=user.theme,
        numeral_script=user.numeral_script,
        location_consent=user.location_consent,
        data_consent=user.data_consent,
        data_retention_days=user.data_retention_days,
        is_simulated=user.is_simulated,
        created_at=user.created_at,
    )


@router.post(
    "/request-otp",
    response_model=RequestOtpOut,
    dependencies=[Depends(enforce_rate_limit("otp_request", limit=20, window_seconds=60))],
)
def request_otp(payload: RequestOtpIn, db: Session = Depends(get_db)) -> RequestOtpOut:
    settings = get_settings()
    code = generate_otp(dev_mock=settings.dev_mock_otp)
    otp = OtpCode(
        phone=payload.phone,
        code_hash=hash_secret(code),
        expires_at=utcnow() + timedelta(minutes=5),
    )
    db.add(otp)
    db.commit()
    logger.info("OTP issued for %s", mask_phone(payload.phone))
    return RequestOtpOut(
        phone_masked=mask_phone(payload.phone),
        dev_otp=code if settings.dev_mock_otp else None,
    )


@router.post(
    "/verify-otp",
    response_model=AuthTokensOut,
    dependencies=[Depends(enforce_rate_limit("otp_verify", limit=30, window_seconds=60))],
)
def verify_otp(payload: VerifyOtpIn, db: Session = Depends(get_db)) -> AuthTokensOut:
    stmt = (
        select(OtpCode)
        .where(OtpCode.phone == payload.phone, OtpCode.consumed.is_(False))
        .order_by(OtpCode.created_at.desc())
    )
    otp_row = db.scalars(stmt).first()
    if otp_row is None:
        raise AppError("INVALID_OTP", status_code=status.HTTP_400_BAD_REQUEST, next_step="retry_otp")
    if _as_utc(otp_row.expires_at) < utcnow():
        raise AppError("OTP_EXPIRED", status_code=status.HTTP_400_BAD_REQUEST, next_step="resend_otp")
    if not verify_secret(payload.otp, otp_row.code_hash):
        raise AppError("INVALID_OTP", status_code=status.HTTP_400_BAD_REQUEST, next_step="retry_otp")

    otp_row.consumed = True

    user = db.scalars(select(User).where(User.phone == payload.phone)).first()
    if user is None:
        # Never allow self-registration as admin via public OTP verify
        allowed_signup_roles = [r for r in payload.roles if r != "admin"] or ["worker"]
        user = User(
            phone=payload.phone,
            full_name=payload.full_name,
            phone_verified=True,
            preferred_lang=payload.preferred_lang,
            low_literacy_mode=payload.low_literacy_mode,
            auto_read=payload.low_literacy_mode,
        )
        db.add(user)
        db.flush()
        for role_name in dict.fromkeys(allowed_signup_roles):
            db.add(UserRole(user_id=user.id, role=role_name))
        log_event(db, user.id, "user", user.id, "registered", {"roles": allowed_signup_roles})
    else:
        if user.deleted_at is not None or user.is_blocked:
            raise AppError("UNAUTHORIZED", status_code=status.HTTP_401_UNAUTHORIZED)
        user.phone_verified = True
        existing_roles = {r.role for r in user.roles}
        for role_name in payload.roles:
            if role_name != "admin" and role_name not in existing_roles:
                db.add(UserRole(user_id=user.id, role=role_name))
        log_event(db, user.id, "user", user.id, "logged_in", {})

    db.flush()
    db.refresh(user)
    roles = get_user_roles(user)
    access_token = create_token(user.id, roles, token_type="access")
    refresh_token = create_token(user.id, roles, token_type="refresh")
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_secret(refresh_token),
            expires_at=utcnow() + timedelta(days=get_settings().refresh_token_expire_days),
        )
    )
    db.commit()
    db.refresh(user)
    return AuthTokensOut(
        access_token=access_token,
        refresh_token=refresh_token,
        user=serialize_user(user),
    )


@router.post("/refresh", response_model=AuthTokensOut)
def refresh_tokens(payload: RefreshIn, db: Session = Depends(get_db)) -> AuthTokensOut:
    decoded = decode_token(payload.refresh_token, expected_type="refresh")
    user_id = decoded.get("sub")
    token_hash = hash_secret(payload.refresh_token)
    row = db.scalars(
        select(RefreshToken).where(
            RefreshToken.user_id == user_id,
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked.is_(False),
        )
    ).first()
    if row is None or _as_utc(row.expires_at) < utcnow():
        raise AppError("UNAUTHORIZED", status_code=status.HTTP_401_UNAUTHORIZED)

    user = db.get(User, user_id)
    if user is None or user.deleted_at is not None or user.is_blocked:
        raise AppError("UNAUTHORIZED", status_code=status.HTTP_401_UNAUTHORIZED)

    row.revoked = True
    roles = get_user_roles(user)
    new_access = create_token(user.id, roles, token_type="access")
    new_refresh = create_token(user.id, roles, token_type="refresh")
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_secret(new_refresh),
            expires_at=utcnow() + timedelta(days=get_settings().refresh_token_expire_days),
        )
    )
    db.commit()
    return AuthTokensOut(
        access_token=new_access,
        refresh_token=new_refresh,
        user=serialize_user(user),
    )


@router.post("/logout")
def logout(payload: RefreshIn, db: Session = Depends(get_db)) -> dict:
    token_hash = hash_secret(payload.refresh_token)
    row = db.scalars(select(RefreshToken).where(RefreshToken.token_hash == token_hash)).first()
    if row:
        row.revoked = True
        db.commit()
    return {"ok": True}
