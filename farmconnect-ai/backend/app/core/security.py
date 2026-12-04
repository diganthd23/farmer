"""Security helpers: JWT tokens, hashed OTP/secrets, rate limiting, PII masking."""

import hashlib
import hmac
import secrets
import time
from collections import defaultdict, deque
from collections.abc import Iterable
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from fastapi import Request, status

from app.core.config import get_settings
from app.core.errors import AppError


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def mask_phone(phone: str) -> str:
    """Mask phone numbers before logging so personal data is never logged in plain text."""
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(digits) <= 4:
        return "****"
    return f"******{digits[-4:]}"


def hash_secret(value: str) -> str:
    """HMAC-SHA256 hash using app JWT secret for OTPs and refresh tokens."""
    settings = get_settings()
    return hmac.new(
        settings.jwt_secret_key.encode("utf-8"),
        value.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def verify_secret(value: str, expected_hash: str) -> bool:
    return hmac.compare_digest(hash_secret(value), expected_hash)


def generate_otp(dev_mock: bool = False) -> str:
    if dev_mock:
        return "1234"
    return f"{secrets.randbelow(9000) + 1000}"


def create_token(
    subject: str,
    roles: Iterable[str],
    token_type: str = "access",
    expires_delta: timedelta | None = None,
) -> str:
    settings = get_settings()
    now = utcnow()
    if expires_delta is None:
        expires_delta = (
            timedelta(minutes=settings.access_token_expire_minutes)
            if token_type == "access"
            else timedelta(days=settings.refresh_token_expire_days)
        )
    payload: dict[str, Any] = {
        "sub": subject,
        "roles": list(roles),
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
        "jti": secrets.token_hex(8),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str, expected_type: str = "access") -> dict[str, Any]:
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.PyJWTError as exc:
        raise AppError("UNAUTHORIZED", status_code=status.HTTP_401_UNAUTHORIZED) from exc
    if payload.get("type") != expected_type:
        raise AppError("UNAUTHORIZED", status_code=status.HTTP_401_UNAUTHORIZED)
    return payload


class InMemoryRateLimiter:
    """Simple sliding-window rate limiter per client IP + route bucket."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, limit: int = 30, window_seconds: int = 60) -> None:
        now = time.monotonic()
        bucket = self._hits[key]
        while bucket and bucket[0] < now - window_seconds:
            bucket.popleft()
        if len(bucket) >= limit:
            raise AppError(
                "RATE_LIMITED",
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                next_step="wait",
            )
        bucket.append(now)

    def reset(self) -> None:
        self._hits.clear()


rate_limiter = InMemoryRateLimiter()


def enforce_rate_limit(bucket: str, limit: int = 30, window_seconds: int = 60):
    async def _dep(request: Request) -> None:
        host = request.client.host if request.client else "unknown"
        rate_limiter.check(f"{bucket}:{host}", limit=limit, window_seconds=window_seconds)

    return _dep
