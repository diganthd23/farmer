"""Worker skills, equipment abilities/ownership (kept separate), availability, and groups."""

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base, JSONType


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class WorkerSkill(Base):
    __tablename__ = "worker_skills"
    __table_args__ = (UniqueConstraint("worker_id", "skill_id", name="uq_worker_skill"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    worker_id: Mapped[str] = mapped_column(
        ForeignKey("worker_profiles.id", ondelete="CASCADE"), index=True
    )
    skill_id: Mapped[str] = mapped_column(
        ForeignKey("skills.id", ondelete="CASCADE"), index=True
    )
    years_experience: Mapped[int] = mapped_column(Integer, default=1)


class WorkerEquipmentAbility(Base):
    """Separate from ownership: tracks whether a worker can safely operate equipment."""

    __tablename__ = "worker_equipment_ability"
    __table_args__ = (
        UniqueConstraint("worker_id", "equipment_type_id", name="uq_worker_equip_ability"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    worker_id: Mapped[str] = mapped_column(
        ForeignKey("worker_profiles.id", ondelete="CASCADE"), index=True
    )
    equipment_type_id: Mapped[str] = mapped_column(
        ForeignKey("equipment_types.id", ondelete="CASCADE"), index=True
    )
    can_operate: Mapped[bool] = mapped_column(Boolean, default=True)
    license_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    years_operating: Mapped[int] = mapped_column(Integer, default=1)


class WorkerEquipmentOwnership(Base):
    """Separate from ability: tracks whether a user/provider owns or has access to equipment."""

    __tablename__ = "worker_equipment_ownership"
    __table_args__ = (
        UniqueConstraint("owner_user_id", "equipment_type_id", name="uq_owner_equip"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    equipment_type_id: Mapped[str] = mapped_column(
        ForeignKey("equipment_types.id", ondelete="CASCADE"), index=True
    )
    owns_or_has_access: Mapped[bool] = mapped_column(Boolean, default=True)
    is_available_for_rent: Mapped[bool] = mapped_column(Boolean, default=True)
    with_operator: Mapped[bool] = mapped_column(Boolean, default=False)
    daily_rent_inr: Mapped[int] = mapped_column(Integer, default=0)
    condition_note: Mapped[str | None] = mapped_column(String(120), nullable=True)


class WorkerAvailability(Base):
    __tablename__ = "worker_availability"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    worker_id: Mapped[str] = mapped_column(
        ForeignKey("worker_profiles.id", ondelete="CASCADE"), index=True
    )
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    # List of weekday numbers 0=Mon..6=Sun when recurring
    weekly_days: Mapped[list | None] = mapped_column(JSONType, nullable=True)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True)


class Group(Base):
    """Team leader (Mukadam) group of agricultural workers."""

    __tablename__ = "groups"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    leader_user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    member_count: Mapped[int] = mapped_column(Integer, default=1)
    primary_skill_codes: Mapped[list | None] = mapped_column(JSONType, nullable=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class GroupMember(Base):
    __tablename__ = "group_members"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    group_id: Mapped[str] = mapped_column(ForeignKey("groups.id", ondelete="CASCADE"), index=True)
    worker_user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    member_name: Mapped[str] = mapped_column(String(100), nullable=False)
    role_tag: Mapped[str] = mapped_column(String(48), default="worker")
