"""Milestone 2 tests: localized catalogue, profiles, equipment separation, and Sullia seed counts."""

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.seed import seed_database
from app.models.job import Job
from app.models.user import FarmerProfile, WorkerProfile


def test_seed_counts_and_catalog_localization(client: TestClient, db_session: Session) -> None:
    res = seed_database(db_session)
    assert res["already_seeded"] is False
    assert res["workers"] >= 40
    assert res["farmers"] >= 10
    assert res["jobs"] >= 25

    # Idempotent re-run
    again = seed_database(db_session)
    assert again["already_seeded"] is True

    assert len(db_session.scalars(select(WorkerProfile)).all()) >= 40
    assert len(db_session.scalars(select(FarmerProfile)).all()) >= 10
    assert len(db_session.scalars(select(Job)).all()) >= 25

    crops_kn = client.get("/catalog/crops?lang=kn")
    assert crops_kn.status_code == 200
    crops_data = crops_kn.json()
    assert len(crops_data) >= 10
    assert any(c["name"] == "ಭತ್ತ" for c in crops_data)

    tasks_paddy = client.get("/catalog/tasks?lang=hi&crop_code=paddy")
    assert tasks_paddy.status_code == 200
    assert any(t["code"] == "transplanting" and t["name"] == "रोपाई" for t in tasks_paddy.json())

    listings = client.get("/equipment/listings?lang=en")
    assert listings.status_code == 200
    assert len(listings.json()) >= 5


def test_worker_profile_and_equipment_ability_vs_ownership(
    client: TestClient, db_session: Session
) -> None:
    seed_database(db_session)

    client.post("/auth/request-otp", json={"phone": "9811122233"})
    tok = client.post(
        "/auth/verify-otp",
        json={"phone": "9811122233", "otp": "1234", "roles": ["worker"]},
    ).json()
    headers = {"Authorization": f"Bearer {tok['access_token']}"}

    # Worker can operate tractor, does NOT own one
    up = client.put(
        "/workers/me",
        headers=headers,
        json={
            "full_name": "Kiran Driver",
            "village": "Sullia",
            "lat": 12.5646,
            "lng": 75.3879,
            "max_travel_km": 20,
            "preferred_wage_min": 800,
            "preferred_wage_max": 1200,
            "skills": [{"skill_code": "tractor_operation", "years_experience": 4}],
            "equipment_abilities": [
                {
                    "equipment_code": "tractor",
                    "can_operate": True,
                    "license_type": "LMV-TRACTOR",
                    "years_operating": 4,
                }
            ],
        },
    )
    assert up.status_code == 200
    body = up.json()
    assert len(body["equipment_abilities"]) == 1
    assert body["equipment_abilities"][0]["can_operate"] is True
    assert body["equipment_ownerships"] == []
