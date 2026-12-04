"""Transparent, deterministic, rule-based matching engine for FarmConnect AI.

Pure Python functions (no DB queries inside) so every rule can be unit-tested
and explained cleanly in a college viva.
"""

import math
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import yaml

DEFAULT_WEIGHTS: dict[str, int] = {
    "skill": 30,
    "experience": 20,
    "distance": 15,
    "availability": 10,
    "wage": 10,
    "equipment": 10,
    "reliability": 5,
}


def load_weights(path: Path | None = None) -> dict[str, int]:
    target = path or (Path(__file__).parent / "weights.yaml")
    if not target.exists():
        return dict(DEFAULT_WEIGHTS)
    with target.open("r", encoding="utf-8") as fh:
        loaded = yaml.safe_load(fh) or {}
    merged = dict(DEFAULT_WEIGHTS)
    for key in DEFAULT_WEIGHTS:
        if key in loaded:
            merged[key] = int(loaded[key])
    return merged


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance between two coordinates in kilometres."""
    r = 6371.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


def _date_range(start: date, end: date) -> list[date]:
    days: list[date] = []
    cur = start
    while cur <= end:
        days.append(cur)
        cur += timedelta(days=1)
    return days


@dataclass
class WorkerCandidateInput:
    user_id: str
    full_name: str
    phone_verified: bool
    is_blocked: bool
    lat: float | None
    lng: float | None
    village: str
    max_travel_km: float
    preferred_wage_min: int
    preferred_wage_max: int
    years_experience_total: int
    rating_avg: float
    rating_count: int
    attendance_rate: float
    is_mukadam: bool
    skills: dict[str, int]  # skill_code -> years_experience
    equipment_abilities: dict[str, dict[str, Any]]  # equip_code -> {can_operate, license_type}
    equipment_ownerships: set[str]  # equip_codes owned / accessible
    available_ranges: list[tuple[date | None, date | None, list[int] | None, bool]]
    booked_dates: set[date] = field(default_factory=set)
    group_id: str | None = None
    group_member_count: int = 1
    is_simulated: bool = False


@dataclass
class JobRequirementInput:
    job_id: str
    crop_code: str
    task_code: str
    lat: float
    lng: float
    village: str
    start_date: date
    end_date: date
    wage_amount: int
    workers_needed: int
    max_distance_km: float
    phone_verified_required: bool
    mandatory_skills: dict[str, int]  # skill_code -> min_years
    optional_skills: list[str] = field(default_factory=list)
    required_license_type: str | None = None
    equipment_arrangements: list[dict[str, Any]] = field(default_factory=list)
    # [{"equipment_code": "tractor", "arrangement": "worker_brings", "needs_operator": True}]
    role_slots: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class EligibilityResult:
    eligible: bool
    failure_codes: list[str]
    distance_km: float | None


@dataclass
class CandidateMatch:
    worker_user_id: str
    full_name: str
    village: str
    distance_km: float | None
    total_score: float
    breakdown: dict[str, float]
    reasons: list[dict[str, Any]]
    uncertainty_flags: list[str]
    is_mukadam: bool
    group_id: str | None
    group_member_count: int
    rating_avg: float
    attendance_rate: float
    phone_verified: bool
    is_simulated: bool


def _check_date_availability(
    worker: WorkerCandidateInput, required_days: list[date]
) -> tuple[bool, float]:
    """Return (all_days_free, availability_fit_ratio 0..1)."""
    if any(d in worker.booked_dates for d in required_days):
        return False, 0.0

    if not worker.available_ranges:
        # No explicit calendar yet -> allow with partial fit uncertainty
        return True, 0.7

    covered = 0
    for d in required_days:
        day_ok = False
        for start_d, end_d, weekly_days, is_avail in worker.available_ranges:
            if not is_avail:
                continue
            in_dates = (start_d is None or d >= start_d) and (end_d is None or d <= end_d)
            in_week = weekly_days is None or d.weekday() in weekly_days
            if in_dates and in_week:
                day_ok = True
                break
        if day_ok:
            covered += 1

    if covered < len(required_days):
        return False, covered / max(1, len(required_days))
    return True, 1.0


def evaluate_eligibility(
    worker: WorkerCandidateInput, job: JobRequirementInput
) -> EligibilityResult:
    failures: list[str] = []

    if worker.is_blocked:
        failures.append("blocked_account")
    if job.phone_verified_required and not worker.phone_verified:
        failures.append("phone_not_verified")

    # 1. Distance check
    dist_km: float | None = None
    if worker.lat is not None and worker.lng is not None:
        dist_km = haversine_km(worker.lat, worker.lng, job.lat, job.lng)
        effective_max = min(worker.max_travel_km, job.max_distance_km)
        if dist_km > effective_max:
            failures.append("outside_travel_radius")
    else:
        failures.append("missing_location")

    # 2. Date availability & non-overlapping confirmed bookings
    req_days = _date_range(job.start_date, job.end_date)
    avail_ok, _ = _check_date_availability(worker, req_days)
    if not avail_ok:
        failures.append("unavailable_on_dates")

    # 3. Mandatory skills & minimum experience
    for skill_code, min_years in job.mandatory_skills.items():
        if skill_code not in worker.skills:
            failures.append(f"missing_skill:{skill_code}")
        elif worker.skills[skill_code] < min_years:
            failures.append(f"insufficient_experience:{skill_code}")

    # 4. Required qualification / licence
    if job.required_license_type:
        has_lic = any(
            ab.get("can_operate") and ab.get("license_type") == job.required_license_type
            for ab in worker.equipment_abilities.values()
        )
        if not has_lic:
            failures.append(f"missing_license:{job.required_license_type}")

    # 5. Equipment operating ability vs ownership arrangement (never conflated)
    for eq_req in job.equipment_arrangements:
        eq_code = eq_req["equipment_code"]
        arrangement = eq_req.get("arrangement", "farmer_provides")
        needs_op = bool(eq_req.get("needs_operator", True))

        if needs_op:
            ab = worker.equipment_abilities.get(eq_code)
            if not ab or not ab.get("can_operate"):
                failures.append(f"cannot_operate:{eq_code}")

        if arrangement == "worker_brings" and eq_code not in worker.equipment_ownerships:
            failures.append(f"missing_equipment_ownership:{eq_code}")

    return EligibilityResult(
        eligible=(len(failures) == 0),
        failure_codes=failures,
        distance_km=dist_km,
    )


def score_candidate(
    worker: WorkerCandidateInput,
    job: JobRequirementInput,
    dist_km: float | None,
    weights: dict[str, int] | None = None,
) -> CandidateMatch:
    w = weights or DEFAULT_WEIGHTS
    reasons: list[dict[str, Any]] = []
    uncertainty: list[str] = []

    # 1. Skill compatibility (30)
    all_target_skills = list(job.mandatory_skills.keys()) + job.optional_skills
    if all_target_skills:
        matched_skills = [s for s in all_target_skills if s in worker.skills]
        skill_ratio = len(matched_skills) / len(all_target_skills)
    else:
        skill_ratio = 1.0
    skill_score = round(w["skill"] * skill_ratio, 2)
    if skill_ratio >= 0.99:
        reasons.append({
            "icon": "check",
            "key": "skill_match",
            "en": "Has all required skills",
            "kn": "ಅಗತ್ಯವಿರುವ ಎಲ್ಲಾ ಕೌಶಲ್ಯಗಳಿವೆ",
            "hi": "सभी आवश्यक कौशल उपलब्ध हैं",
        })

    # 2. Experience on this task/crop (20)
    relevant_years = max(
        [worker.skills.get(s, 0) for s in job.mandatory_skills] + [worker.years_experience_total]
    )
    exp_ratio = min(1.0, relevant_years / 5.0)
    exp_score = round(w["experience"] * exp_ratio, 2)
    if relevant_years >= 2:
        reasons.append({
            "icon": "award",
            "key": "experienced",
            "en": f"{relevant_years} yrs experience",
            "kn": f"{relevant_years} ವರ್ಷಗಳ ಅನುಭವ",
            "hi": f"{relevant_years} साल का अनुभव",
        })

    # 3. Distance (15)
    max_r = max(1.0, min(worker.max_travel_km, job.max_distance_km))
    if dist_km is not None:
        dist_ratio = max(0.0, 1.0 - (dist_km / max_r))
        dist_score = round(w["distance"] * dist_ratio, 2)
        reasons.append({
            "icon": "map_pin",
            "key": "nearby",
            "en": f"{dist_km} km away ({worker.village})",
            "kn": f"{dist_km} ಕಿ.ಮೀ ದೂರ ({worker.village})",
            "hi": f"{dist_km} कि.मी. दूर ({worker.village})",
        })
    else:
        dist_score = round(w["distance"] * 0.4, 2)
        uncertainty.append("location_incomplete")

    # 4. Availability fit (10)
    _, avail_ratio = _check_date_availability(worker, _date_range(job.start_date, job.end_date))
    avail_score = round(w["availability"] * avail_ratio, 2)
    if not worker.available_ranges:
        uncertainty.append("availability_unconfirmed")
    elif avail_ratio >= 1.0:
        reasons.append({
            "icon": "calendar",
            "key": "available",
            "en": "Free on your dates",
            "kn": "ನಿಮ್ಮ ದಿನಾಂಕದಂದು ಲಭ್ಯ",
            "hi": "आपकी तारीखों पर उपलब्ध",
        })

    # 5. Wage fit (10)
    if job.wage_amount >= worker.preferred_wage_min:
        wage_ratio = 1.0
        reasons.append({
            "icon": "banknote",
            "key": "wage_fit",
            "en": "Matches wage expectation",
            "kn": "ಕೂಲಿ ದರಕ್ಕೆ ಒಪ್ಪಿಗೆ",
            "hi": "मजदूरी दर से मेल",
        })
    else:
        gap = worker.preferred_wage_min - job.wage_amount
        wage_ratio = max(0.2, 1.0 - (gap / max(1, worker.preferred_wage_min)))
    wage_score = round(w["wage"] * wage_ratio, 2)

    # 6. Equipment compatibility (10)
    if not job.equipment_arrangements:
        equip_score = float(w["equipment"])
    else:
        eq_points = 0.0
        for eq_req in job.equipment_arrangements:
            code = eq_req["equipment_code"]
            can_op = worker.equipment_abilities.get(code, {}).get("can_operate", False)
            owns = code in worker.equipment_ownerships
            if can_op and owns:
                eq_points += 1.0
            elif can_op:
                eq_points += 0.8
        equip_score = round(w["equipment"] * (eq_points / len(job.equipment_arrangements)), 2)
        if equip_score >= w["equipment"] * 0.8:
            reasons.append({
                "icon": "tractor",
                "key": "equipment_ready",
                "en": "Trained equipment operator",
                "kn": "ಯಂತ್ರ ಚಾಲನಾ ತರಬೇತಿ ಇದೆ",
                "hi": "मशीन चलाने में दक्ष",
            })

    # 7. Past ratings & attendance reliability (5)
    if worker.rating_count == 0:
        uncertainty.append("no_past_ratings")
    rel_ratio = ((worker.rating_avg / 5.0) * 0.6) + (worker.attendance_rate * 0.4)
    rel_score = round(w["reliability"] * min(1.0, rel_ratio), 2)

    total = round(
        skill_score + exp_score + dist_score + avail_score + wage_score + equip_score + rel_score,
        2,
    )

    return CandidateMatch(
        worker_user_id=worker.user_id,
        full_name=worker.full_name,
        village=worker.village,
        distance_km=dist_km,
        total_score=total,
        breakdown={
            "skill": skill_score,
            "experience": exp_score,
            "distance": dist_score,
            "availability": avail_score,
            "wage": wage_score,
            "equipment": equip_score,
            "reliability": rel_score,
        },
        reasons=reasons,
        uncertainty_flags=uncertainty,
        is_mukadam=worker.is_mukadam,
        group_id=worker.group_id,
        group_member_count=worker.group_member_count,
        rating_avg=worker.rating_avg,
        attendance_rate=worker.attendance_rate,
        phone_verified=worker.phone_verified,
        is_simulated=worker.is_simulated,
    )


def _summarize_shortages(
    failure_counts: dict[str, int], job: JobRequirementInput
) -> list[dict[str, str]]:
    if not failure_counts:
        return []
    top_reason = max(failure_counts.items(), key=lambda kv: kv[1])[0]
    messages: list[dict[str, str]] = []

    if top_reason.startswith("missing_license") or top_reason.startswith("cannot_operate"):
        messages.append({
            "code": top_reason,
            "en": f"No qualified operators within {int(job.max_distance_km)} km on that date.",
            "kn": f"{int(job.max_distance_km)} ಕಿ.ಮೀ ಒಳಗೆ ಅರ್ಹ ಯಂತ್ರ ಚಾಲಕರು ಲಭ್ಯವಿಲ್ಲ.",
            "hi": f"{int(job.max_distance_km)} कि.मी. के भीतर योग्य ऑपरेटर उपलब्ध नहीं हैं।",
            "suggestion_en": "Try widening distance or switching equipment to farmer provides.",
            "suggestion_kn": "ದೂರವನ್ನು ಹೆಚ್ಚಿಸಿ ಅಥವಾ ಯಂತ್ರ ವ್ಯವಸ್ಥೆಯನ್ನು ಬದಲಿಸಿ.",
            "suggestion_hi": "दूरी बढ़ाएं या मशीन व्यवस्था बदलें।",
        })
    elif top_reason.startswith("missing_equipment_ownership"):
        messages.append({
            "code": top_reason,
            "en": "Operators found, but none own the required equipment.",
            "kn": "ಚಾಲಕರಿದ್ದಾರೆ, ಆದರೆ ಅವರ ಹತ್ತಿರ ಸ್ವಂತ ಯಂತ್ರವಿಲ್ಲ.",
            "hi": "ऑपरेटर हैं, लेकिन उनके पास खुद की मशीन नहीं है।",
            "suggestion_en": "Rent equipment separately or mark 'Farmer provides'.",
            "suggestion_kn": "ಯಂತ್ರವನ್ನು ಬಾಡಿಗೆಗೆ ಪಡೆಯಿರಿ ಅಥವಾ ರೈತರು ಕೊಡುತ್ತಾರೆ ಎಂದು ಆಯ್ಕೆಮಾಡಿ.",
            "suggestion_hi": "मशीन किराए पर लें या 'किसान देगा' चुनें।",
        })
    elif top_reason == "outside_travel_radius":
        messages.append({
            "code": top_reason,
            "en": f"No eligible workers within {int(job.max_distance_km)} km.",
            "kn": f"{int(job.max_distance_km)} ಕಿ.ಮೀ ಒಳಗೆ ಕೆಲಸಗಾರರು ಸಿಗಲಿಲ್ಲ.",
            "hi": f"{int(job.max_distance_km)} कि.मी. के अंदर श्रमिक नहीं मिले।",
            "suggestion_en": "Increase search distance to 30 km.",
            "suggestion_kn": "ಹುಡುಕಾಟ ದೂರವನ್ನು 30 ಕಿ.ಮೀಗೆ ಹೆಚ್ಚಿಸಿ.",
            "suggestion_hi": "खोज दूरी 30 कि.मी. तक बढ़ाएं।",
        })
    else:
        messages.append({
            "code": top_reason,
            "en": "Not enough available workers matching all mandatory rules.",
            "kn": "ಎಲ್ಲಾ ನಿಯಮಗಳಿಗೆ ಹೊಂದಿಕೆಯಾಗುವ ಕೆಲಸಗಾರರು ಕಡಿಮೆ ಇದ್ದಾರೆ.",
            "hi": "सभी नियमों से मेल खाने वाले पर्याप्त श्रमिक नहीं हैं।",
            "suggestion_en": "Try shifting dates by 1 day or loosening experience requirements.",
            "suggestion_kn": "ದಿನಾಂಕವನ್ನು 1 ದಿನ ಬದಲಿಸಿ ನೋಡಿ.",
            "suggestion_hi": "तारीख 1 दिन आगे-पीछे करके देखें।",
        })
    return messages


def rank_candidates_for_job(
    workers: list[WorkerCandidateInput],
    job: JobRequirementInput,
    weights: dict[str, int] | None = None,
    exclude_user_ids: set[str] | None = None,
) -> dict[str, Any]:
    """Filter, score, assemble suggested team, and diagnose shortages."""
    w = weights or load_weights()
    excluded = exclude_user_ids or set()
    matches: list[CandidateMatch] = []
    failure_counts: dict[str, int] = {}

    for worker in workers:
        if worker.user_id in excluded:
            continue
        elig = evaluate_eligibility(worker, job)
        if not elig.eligible:
            for code in elig.failure_codes:
                failure_counts[code] = failure_counts.get(code, 0) + 1
            continue
        matches.append(score_candidate(worker, job, elig.distance_km, weights=w))

    matches.sort(key=lambda m: (-m.total_score, m.distance_km or 999.0))

    # Assemble suggested team up to job.workers_needed (supports mukadam groups)
    suggested_team: list[dict[str, Any]] = []
    covered_headcount = 0
    for m in matches:
        if covered_headcount >= job.workers_needed:
            break
        take = (
            min(m.group_member_count, job.workers_needed - covered_headcount)
            if m.is_mukadam and m.group_id and job.workers_needed > 1
            else 1
        )
        suggested_team.append({
            "worker_user_id": m.worker_user_id,
            "full_name": m.full_name,
            "headcount": take,
            "group_id": m.group_id if take > 1 else None,
            "total_score": m.total_score,
        })
        covered_headcount += take

    shortages = (
        _summarize_shortages(failure_counts, job)
        if covered_headcount < job.workers_needed
        else []
    )

    return {
        "job_id": job.job_id,
        "workers_needed": job.workers_needed,
        "matched_headcount": covered_headcount,
        "partial_fulfilment": 0 < covered_headcount < job.workers_needed,
        "candidates": matches,
        "suggested_team": suggested_team,
        "shortage_diagnostics": shortages,
    }


def rank_jobs_for_worker(
    worker: WorkerCandidateInput,
    jobs: list[JobRequirementInput],
    weights: dict[str, int] | None = None,
) -> list[dict[str, Any]]:
    """Reverse matcher: return ranked eligible jobs with explainability for a worker."""
    w = weights or load_weights()
    ranked: list[dict[str, Any]] = []
    for job in jobs:
        elig = evaluate_eligibility(worker, job)
        if not elig.eligible:
            continue
        cm = score_candidate(worker, job, elig.distance_km, weights=w)
        ranked.append({
            "job_id": job.job_id,
            "crop_code": job.crop_code,
            "task_code": job.task_code,
            "village": job.village,
            "start_date": job.start_date.isoformat(),
            "end_date": job.end_date.isoformat(),
            "wage_amount": job.wage_amount,
            "workers_needed": job.workers_needed,
            "distance_km": elig.distance_km,
            "total_score": cm.total_score,
            "breakdown": cm.breakdown,
            "reasons": cm.reasons,
            "uncertainty_flags": cm.uncertainty_flags,
        })
    ranked.sort(key=lambda r: (-r["total_score"], r["distance_km"] or 999.0))
    return ranked
