"""Job posting, requirements, equipment arrangements, applications, and bookings."""

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base, JSONType


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    farmer_user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    crop_id: Mapped[str] = mapped_column(ForeignKey("crops.id"), index=True)
    task_id: Mapped[str] = mapped_column(ForeignKey("tasks.id"), index=True)
    location_id: Mapped[str] = mapped_column(ForeignKey("locations.id"), index=True)

    title_note: Mapped[str | None] = mapped_column(String(200), nullable=True)
    start_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    hours_per_day: Mapped[int] = mapped_column(Integer, default=8)
    wage_type: Mapped[str] = mapped_column(String(16), default="daily")  # daily | hourly | piece
    wage_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    workers_needed: Mapped[int] = mapped_column(Integer, default=1)
    max_distance_km: Mapped[float] = mapped_column(default=25.0)

    food_provided: Mapped[bool] = mapped_column(Boolean, default=False)
    accommodation_provided: Mapped[bool] = mapped_column(Boolean, default=False)
    phone_verified_required: Mapped[bool] = mapped_column(Boolean, default=False)
    # Mixed-role team specification e.g. [{"task_code":"spraying","count":1},{"task_code":"picking","count":6}]
    role_slots: Mapped[list | None] = mapped_column(JSONType, nullable=True)

    status: Mapped[str] = mapped_column(
        String(24), default="open", index=True
    )  # open | partially_filled | confirmed | in_progress | completed | cancelled
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)


class JobRequirement(Base):
    __tablename__ = "job_requirements"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    skill_id: Mapped[str] = mapped_column(ForeignKey("skills.id"), index=True)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=True)
    min_years_experience: Mapped[int] = mapped_column(Integer, default=0)
    required_license_type: Mapped[str | None] = mapped_column(String(64), nullable=True)


class JobEquipmentArrangement(Base):
    __tablename__ = "job_equipment_arrangements"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    equipment_type_id: Mapped[str] = mapped_column(ForeignKey("equipment_types.id"), index=True)
    arrangement: Mapped[str] = mapped_column(
        String(24), default="farmer_provides"
    )  # farmer_provides | worker_brings | either
    needs_operator: Mapped[bool] = mapped_column(Boolean, default=True)


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    worker_user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    group_id: Mapped[str | None] = mapped_column(ForeignKey("groups.id"), nullable=True)
    initiated_by: Mapped[str] = mapped_column(String(16), default="worker")  # worker | farmer
    status: Mapped[str] = mapped_column(
        String(24), default="pending", index=True
    )  # pending | invited | accepted_by_worker | declined | confirmed | cancelled
    headcount: Mapped[int] = mapped_column(Integer, default=1)
    role_slot: Mapped[str | None] = mapped_column(String(48), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    farmer_user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[str] = mapped_column(
        String(24), default="confirmed", index=True
    )  # confirmed | in_progress | completed | cancelled
    workers_confirmed: Mapped[int] = mapped_column(Integer, default=0)
    workers_needed: Mapped[int] = mapped_column(Integer, default=1)
    exact_location_shared: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)


class BookingWorker(Base):
    __tablename__ = "booking_workers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    booking_id: Mapped[str] = mapped_column(
        ForeignKey("bookings.id", ondelete="CASCADE"), index=True
    )
    worker_user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    group_id: Mapped[str | None] = mapped_column(ForeignKey("groups.id"), nullable=True)
    headcount: Mapped[int] = mapped_column(Integer, default=1)
    role_slot: Mapped[str | None] = mapped_column(String(48), nullable=True)
    agreed_wage: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(
        String(24), default="confirmed"
    )  # confirmed | cancelled | replaced | completed
    replaced_by_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
