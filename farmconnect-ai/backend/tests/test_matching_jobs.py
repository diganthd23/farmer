"""Milestone 3 tests: rule-based matching engine, eligibility rules, scoring, group & reverse match."""

from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.seed import seed_database
from app.matching.engine import (
    JobRequirementInput,
    WorkerCandidateInput,
    evaluate_eligibility,
    haversine_km,
    rank_candidates_for_job,
    rank_jobs_for_worker,
)


def _sample_worker(**overrides) -> WorkerCandidateInput:
    base = dict(
        user_id="w1",
        full_name="Ramesh",
        phone_verified=True,
        is_blocked=False,
        lat=12.5646,
        lng=75.3879,
        village="Sullia",
        max_travel_km=20.0,
        preferred_wage_min=500,
        preferred_wage_max=800,
        years_experience_total=4,
        rating_avg=4.8,
        rating_count=10,
        attendance_rate=0.96,
        is_mukadam=False,
        skills={"transplanting": 4, "tractor_operation": 3},
        equipment_abilities={"tractor": {"can_operate": True, "license_type": "LMV-TRACTOR"}},
        equipment_ownerships=set(),
        available_ranges=[(date.today(), date.today() + timedelta(days=10), [0, 1, 2, 3, 4, 5, 6], True)],
        booked_dates=set(),
    )
    base.update(overrides)
    return WorkerCandidateInput(**base)


def _sample_job(**overrides) -> JobRequirementInput:
    base = dict(
        job_id="j1",
        crop_code="paddy",
        task_code="transplanting",
        lat=12.5646,
        lng=75.3879,
        village="Sullia",
        start_date=date.today() + timedelta(days=1),
        end_date=date.today() + timedelta(days=1),
        wage_amount=600,
        workers_needed=3,
        max_distance_km=20.0,
        phone_verified_required=True,
        mandatory_skills={"transplanting": 1},
    )
    base.update(overrides)
    return JobRequirementInput(**base)


def test_haversine_distance() -> None:
    # Sullia to Bellare ~ 9-10 km
    d = haversine_km(12.5646, 75.3879, 12.6418, 75.3490)
    assert 8.0 <= d <= 12.0


def test_all_seven_hard_eligibility_rules() -> None:
    job = _sample_job()

    # Eligible baseline
    ok = evaluate_eligibility(_sample_worker(), job)
    assert ok.eligible is True

    # 1. Booked date conflict
    conflict = evaluate_eligibility(_sample_worker(booked_dates={job.start_date}), job)
    assert not conflict.eligible and "unavailable_on_dates" in conflict.failure_codes

    # 2. Missing mandatory skill
    no_skill = evaluate_eligibility(_sample_worker(skills={"weeding": 5}), job)
    assert not no_skill.eligible and "missing_skill:transplanting" in no_skill.failure_codes

    # 3. Insufficient experience
    low_exp = evaluate_eligibility(
        _sample_worker(skills={"transplanting": 0}),
        _sample_job(mandatory_skills={"transplanting": 2}),
    )
    assert not low_exp.eligible and "insufficient_experience:transplanting" in low_exp.failure_codes

    # 4. Missing required licence
    no_lic = evaluate_eligibility(
        _sample_worker(equipment_abilities={}),
        _sample_job(required_license_type="LMV-TRACTOR"),
    )
    assert not no_lic.eligible and "missing_license:LMV-TRACTOR" in no_lic.failure_codes

    # 5. Can operate tractor, but job requires worker_brings and worker doesn't own it
    tractor_job = _sample_job(
        mandatory_skills={"tractor_operation": 1},
        required_license_type="LMV-TRACTOR",
        equipment_arrangements=[
            {"equipment_code": "tractor", "arrangement": "worker_brings", "needs_operator": True}
        ],
    )
    op_only = evaluate_eligibility(_sample_worker(equipment_ownerships=set()), tractor_job)
    assert not op_only.eligible
    assert "missing_equipment_ownership:tractor" in op_only.failure_codes

    # 6. Outside distance radius (Puttur ~29 km from Sullia, worker max 10 km)
    far = evaluate_eligibility(_sample_worker(lat=12.7595, lng=75.2041, max_travel_km=10.0), job)
    assert not far.eligible and "outside_travel_radius" in far.failure_codes

    # 7. Blocked or unverified phone
    unver = evaluate_eligibility(_sample_worker(phone_verified=False), job)
    assert not unver.eligible and "phone_not_verified" in unver.failure_codes


def test_scoring_ranking_shortage_and_group_team() -> None:
    job = _sample_job(workers_needed=5)
    near_leader = _sample_worker(
        user_id="leader1",
        full_name="Leader",
        is_mukadam=True,
        group_id="g1",
        group_member_count=5,
        years_experience_total=6,
    )
    far_worker = _sample_worker(
        user_id="far1",
        full_name="Far",
        lat=12.6418,
        lng=75.3490,
        years_experience_total=1,
        skills={"transplanting": 1},
    )
    res = rank_candidates_for_job([far_worker, near_leader], job)
    assert res["candidates"][0].worker_user_id == "leader1"
    assert res["candidates"][0].total_score > res["candidates"][1].total_score
    assert res["matched_headcount"] == 5
    assert res["suggested_team"][0]["group_id"] == "g1"

    # Shortage diagnostics when no tractor owners match
    tractor_job = _sample_job(
        mandatory_skills={"tractor_operation": 1},
        required_license_type="LMV-TRACTOR",
        equipment_arrangements=[
            {"equipment_code": "tractor", "arrangement": "worker_brings", "needs_operator": True}
        ],
    )
    empty_res = rank_candidates_for_job([near_leader], tractor_job)
    assert empty_res["candidates"] == []
    assert len(empty_res["shortage_diagnostics"]) == 1

    # Reverse matcher
    rev = rank_jobs_for_worker(near_leader, [job])
    assert len(rev) == 1 and rev[0]["total_score"] > 70


def test_jobs_api_create_match_and_privacy(client: TestClient, db_session: Session) -> None:
    seed_database(db_session)

    # Farmer logs in
    client.post("/auth/request-otp", json={"phone": "9888877777"})
    f_tok = client.post(
        "/auth/verify-otp",
        json={"phone": "9888877777", "otp": "1234", "roles": ["farmer"], "full_name": "Bhat"},
    ).json()["access_token"]

    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    created = client.post(
        "/jobs",
        headers={"Authorization": f"Bearer {f_tok}"},
        json={
            "crop_code": "paddy",
            "task_code": "transplanting",
            "village": "Sullia",
            "lat": 12.5646,
            "lng": 75.3879,
            "start_date": tomorrow,
            "wage_amount": 600,
            "workers_needed": 5,
        },
    )
    assert created.status_code == 201
    job_id = created.json()["id"]

    # Matches endpoint returns ranked eligible Sullia workers
    matches = client.get(f"/jobs/{job_id}/matches", headers={"Authorization": f"Bearer {f_tok}"})
    assert matches.status_code == 200
    mdata = matches.json()
    assert len(mdata["candidates"]) >= 5
    assert mdata["candidates"][0]["breakdown"]["skill"] == 30.0

    # Unauthenticated list hides exact lat/lng
    pub = client.get("/jobs")
    assert pub.status_code == 200
    assert pub.json()["items"][0]["lat"] is None
