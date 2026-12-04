"""Pydantic v2 schemas for auth, OTP, consent, and user preferences."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

RoleName = Literal["worker", "farmer", "provider", "admin"]
LangCode = Literal["kn", "hi", "en"]


def normalize_phone(raw: str) -> str:
    digits = "".join(ch for ch in raw if ch.isdigit())
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    if len(digits) != 10:
        raise ValueError("Phone number must be 10 digits")
    return digits


class RequestOtpIn(BaseModel):
    phone: str = Field(..., min_length=10, max_length=16)

    @field_validator("phone")
    @classmethod
    def _clean_phone(cls, v: str) -> str:
        return normalize_phone(v)


class RequestOtpOut(BaseModel):
    ok: bool = True
    phone_masked: str
    expires_in_seconds: int = 300
    dev_otp: str | None = None
    verification_note: str = (
        "Phone verification confirms reachability only; it does not prove skills or identity."
    )


class VerifyOtpIn(BaseModel):
    phone: str
    otp: str = Field(..., min_length=4, max_length=6)
    roles: list[RoleName] = Field(default_factory=lambda: ["worker"])
    preferred_lang: LangCode = "kn"
    low_literacy_mode: bool = True
    full_name: str = ""

    @field_validator("phone")
    @classmethod
    def _clean_phone(cls, v: str) -> str:
        return normalize_phone(v)


class RefreshIn(BaseModel):
    refresh_token: str


class UserOut(BaseModel):
    id: str
    phone: str
    full_name: str
    avatar_icon: str
    phone_verified: bool
    phone_verification_note: str = (
        "Phone verification confirms phone number only, not skill or identity."
    )
    roles: list[str]
    preferred_lang: str
    low_literacy_mode: bool
    auto_read: bool
    voice_speed: float
    text_scale: str
    theme: str
    numeral_script: str
    location_consent: bool
    data_consent: bool
    data_retention_days: int
    is_simulated: bool
    created_at: datetime


class AuthTokensOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut


class UserUpdateIn(BaseModel):
    full_name: str | None = Field(default=None, max_length=120)
    avatar_icon: str | None = Field(default=None, max_length=60)
    preferred_lang: LangCode | None = None
    low_literacy_mode: bool | None = None
    auto_read: bool | None = None
    voice_speed: float | None = Field(default=None, ge=0.6, le=1.5)
    text_scale: Literal["normal", "large", "xlarge"] | None = None
    theme: Literal["sunlight", "dark"] | None = None
    numeral_script: Literal["latin", "native"] | None = None
    location_consent: bool | None = None
    data_consent: bool | None = None
    data_retention_days: int | None = Field(default=None, ge=30, le=1825)
    roles: list[Literal["worker", "farmer", "provider"]] | None = None
