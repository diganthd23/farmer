"""Pydantic schemas for job postings and match results."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class JobEquipmentIn(BaseModel):
    equipment_code: str
    arrangement: Literal["farmer_provides", "worker_brings", "either"] = "farmer_provides"
    needs_operator: bool = True


class JobCreateIn(BaseModel):
    crop_code: str
    task_code: str
    location_id: str | None = None
    village: str | None = None
    lat: float | None = None
    lng: float | None = None
    start_date: date
    end_date: date | None = None
    hours_per_day: int = Field(default=8, ge=1, le=16)
    wage_type: Literal["daily", "hourly", "piece"] = "daily"
    wage_amount: int = Field(..., ge=100, le=50000)
    workers_needed: int = Field(default=1, ge=1, le=50)
    max_distance_km: float = Field(default=25.0, ge=1.0, le=150.0)
    food_provided: bool = False
    accommodation_provided: bool = False
    phone_verified_required: bool = False
    title_note: str | None = None
    equipment_arrangements: list[JobEquipmentIn] = Field(default_factory=list)
    role_slots: list[dict] | None = None


class JobOut(BaseModel):
    id: str
    farmer_user_id: str
    farmer_name: str
    crop_code: str
    crop_name: str
    task_code: str
    task_name: str
    location_id: str
    village: str
    # Exact lat/lng hidden unless booking confirmed for requesting user
    lat: float | None = None
    lng: float | None = None
    start_date: date
    end_date: date
    hours_per_day: int
    wage_type: str
    wage_amount: int
    workers_needed: int
    workers_filled: int
    max_distance_km: float
    food_provided: bool
    accommodation_provided: bool
    status: str
    is_simulated: bool
    equipment_arrangements: list[dict]
    created_at: datetime
