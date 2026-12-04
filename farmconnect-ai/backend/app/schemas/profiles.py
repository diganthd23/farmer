"""Pydantic schemas for worker, farmer, equipment provider, and mukadam group profiles."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class WorkerSkillIn(BaseModel):
    skill_code: str
    years_experience: int = Field(default=1, ge=0, le=60)


class WorkerEquipmentAbilityIn(BaseModel):
    equipment_code: str
    can_operate: bool = True
    license_type: str | None = None
    years_operating: int = Field(default=1, ge=0, le=50)


class EquipmentOwnershipIn(BaseModel):
    equipment_code: str
    owns_or_has_access: bool = True
    is_available_for_rent: bool = True
    with_operator: bool = False
    daily_rent_inr: int = Field(default=0, ge=0, le=50000)
    condition_note: str | None = None


class AvailabilitySlotIn(BaseModel):
    start_date: date | None = None
    end_date: date | None = None
    weekly_days: list[int] | None = None  # 0=Mon..6=Sun
    is_available: bool = True


class WorkerProfileUpsertIn(BaseModel):
    full_name: str | None = None
    location_id: str | None = None
    village: str | None = None
    lat: float | None = None
    lng: float | None = None
    max_travel_km: float = Field(default=15.0, ge=1.0, le=150.0)
    preferred_wage_min: int = Field(default=500, ge=100, le=20000)
    preferred_wage_max: int = Field(default=800, ge=100, le=20000)
    wage_unit: Literal["daily", "hourly", "piece"] = "daily"
    years_experience_total: int = Field(default=1, ge=0, le=60)
    is_mukadam: bool = False
    bio_note: str | None = None
    skills: list[WorkerSkillIn] = Field(default_factory=list)
    equipment_abilities: list[WorkerEquipmentAbilityIn] = Field(default_factory=list)
    availability: list[AvailabilitySlotIn] = Field(default_factory=list)


class WorkerProfileOut(BaseModel):
    user_id: str
    worker_profile_id: str
    full_name: str
    avatar_icon: str
    phone_verified: bool
    is_simulated: bool
    location_id: str | None = None
    village: str | None = None
    max_travel_km: float
    preferred_wage_min: int
    preferred_wage_max: int
    wage_unit: str
    years_experience_total: int
    is_mukadam: bool
    rating_avg: float
    rating_count: int
    attendance_rate: float
    skills: list[dict]
    equipment_abilities: list[dict]
    equipment_ownerships: list[dict]
    availability: list[dict]


class FarmerProfileUpsertIn(BaseModel):
    full_name: str | None = None
    location_id: str | None = None
    village: str | None = None
    lat: float | None = None
    lng: float | None = None
    farm_size_acres: float | None = Field(default=None, ge=0.1, le=500.0)
    primary_crops: list[str] = Field(default_factory=list)


class FarmerProfileOut(BaseModel):
    user_id: str
    farmer_profile_id: str
    full_name: str
    phone_verified: bool
    is_simulated: bool
    location_id: str | None = None
    village: str | None = None
    farm_size_acres: float | None = None
    primary_crops: list[str]
    rating_avg: float


class GroupCreateIn(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    member_names: list[str] = Field(default_factory=list)
    primary_skill_codes: list[str] = Field(default_factory=list)


class GroupOut(BaseModel):
    id: str
    leader_user_id: str
    leader_name: str
    name: str
    member_count: int
    primary_skill_codes: list[str]
    members: list[dict]
    is_simulated: bool
