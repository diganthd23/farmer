"""Matching Engine Evaluation Script (Simulated Data, BCS586).

Computes Precision@k, average match latency, and fill rate across hand-labelled
scenarios on the Sullia/Dakshina Kannada simulated dataset.
"""

import statistics
import time
from datetime import date, timedelta

from app.matching.engine import (
    JobRequirementInput,
    WorkerCandidateInput,
    rank_candidates_for_job,
)


def run_evaluation() -> dict:
    today = date.today()
    avail = [(today, today + timedelta(days=14), [0, 1, 2, 3, 4, 5, 6], True)]

    workers = [
        WorkerCandidateInput(
            user_id="w_ideal_transplanter",
            full_name="Ramesh (Sullia)",
            phone_verified=True,
            is_blocked=False,
            lat=12.5646,
            lng=75.3879,
            village="Sullia",
            max_travel_km=20,
            preferred_wage_min=500,
            preferred_wage_max=700,
            years_experience_total=6,
            rating_avg=4.9,
            rating_count=15,
            attendance_rate=0.98,
            is_mukadam=False,
            skills={"transplanting": 6, "weeding": 5},
            equipment_abilities={},
            equipment_ownerships=set(),
            available_ranges=avail,
            is_simulated=True,
        ),
        WorkerCandidateInput(
            user_id="w_bellare_transplanter",
            full_name="Savitha (Bellare)",
            phone_verified=True,
            is_blocked=False,
            lat=12.6418,
            lng=75.3490,
            village="Bellare",
            max_travel_km=25,
            preferred_wage_min=550,
            preferred_wage_max=750,
            years_experience_total=3,
            rating_avg=4.6,
            rating_count=8,
            attendance_rate=0.95,
            is_mukadam=False,
            skills={"transplanting": 3},
            equipment_abilities={},
            equipment_ownerships=set(),
            available_ranges=avail,
            is_simulated=True,
        ),
        WorkerCandidateInput(
            user_id="w_tractor_owner",
            full_name="Mahesh (Tractor+Lic)",
            phone_verified=True,
            is_blocked=False,
            lat=12.5621,
            lng=75.3428,
            village="Jalsoor",
            max_travel_km=30,
            preferred_wage_min=900,
            preferred_wage_max=1300,
            years_experience_total=8,
            rating_avg=4.8,
            rating_count=12,
            attendance_rate=0.97,
            is_mukadam=False,
            skills={"tractor_operation": 7, "ploughing": 7},
            equipment_abilities={"tractor": {"can_operate": True, "license_type": "LMV-TRACTOR"}},
            equipment_ownerships={"tractor"},
            available_ranges=avail,
            is_simulated=True,
        ),
        WorkerCandidateInput(
            user_id="w_tractor_no_own",
            full_name="Kiran (Driver Only)",
            phone_verified=True,
            is_blocked=False,
            lat=12.5646,
            lng=75.3879,
            village="Sullia",
            max_travel_km=20,
            preferred_wage_min=800,
            preferred_wage_max=1100,
            years_experience_total=4,
            rating_avg=4.5,
            rating_count=5,
            attendance_rate=0.94,
            is_mukadam=False,
            skills={"tractor_operation": 4},
            equipment_abilities={"tractor": {"can_operate": True, "license_type": "LMV-TRACTOR"}},
            equipment_ownerships=set(),
            available_ranges=avail,
            is_simulated=True,
        ),
    ]

    scenarios = [
        (
            "Paddy transplanting (Sullia)",
            JobRequirementInput(
                job_id="eval_1",
                crop_code="paddy",
                task_code="transplanting",
                lat=12.5646,
                lng=75.3879,
                village="Sullia",
                start_date=today + timedelta(days=1),
                end_date=today + timedelta(days=1),
                wage_amount=600,
                workers_needed=2,
                max_distance_km=20,
                phone_verified_required=True,
                mandatory_skills={"transplanting": 1},
            ),
            {"w_ideal_transplanter", "w_bellare_transplanter"},
            2,
        ),
        (
            "Tractor ploughing (worker brings tractor)",
            JobRequirementInput(
                job_id="eval_2",
                crop_code="paddy",
                task_code="tractor_driving",
                lat=12.5646,
                lng=75.3879,
                village="Sullia",
                start_date=today + timedelta(days=2),
                end_date=today + timedelta(days=2),
                wage_amount=1200,
                workers_needed=1,
                max_distance_km=25,
                phone_verified_required=True,
                mandatory_skills={"tractor_operation": 2},
                required_license_type="LMV-TRACTOR",
                equipment_arrangements=[
                    {"equipment_code": "tractor", "arrangement": "worker_brings", "needs_operator": True}
                ],
            ),
            {"w_tractor_owner"},
            1,
        ),
    ]

    precisions = []
    latencies_ms = []
    fill_rates = []

    for label, job, expected_ids, k in scenarios:
        t0 = time.perf_counter()
        res = rank_candidates_for_job(workers, job)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        top_k = [c.worker_user_id for c in res["candidates"][:k]]
        hits = sum(1 for wid in top_k if wid in expected_ids)
        p_at_k = hits / k
        fill = min(1.0, res["matched_headcount"] / job.workers_needed)
        precisions.append(p_at_k)
        latencies_ms.append(elapsed_ms)
        fill_rates.append(fill)
        print(f"[{label}] Precision@{k}={p_at_k:.2f}, Fill={fill:.2f}, Time={elapsed_ms:.3f}ms")

    summary = {
        "mean_precision_at_k": round(statistics.mean(precisions), 3),
        "mean_fill_rate": round(statistics.mean(fill_rates), 3),
        "mean_latency_ms": round(statistics.mean(latencies_ms), 3),
    }
    print("Simulated Evaluation Summary:", summary)
    return summary


if __name__ == "__main__":
    run_evaluation()
