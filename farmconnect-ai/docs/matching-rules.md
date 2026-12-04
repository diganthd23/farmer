# Transparent Rule-Based Matching Rules

Implemented as pure Python functions in `backend/app/matching/engine.py`, with weights configured in `backend/app/matching/weights.yaml`.

## Step 1: Hard Eligibility Filters (Fail = Never Recommended)
1. **Schedule Availability:** Worker has no overlapping confirmed booking on any job date and calendar covers required dates.
2. **Mandatory Skills:** Worker possesses all required skills for the task.
3. **Minimum Experience:** Worker meets `min_years_experience` if marked mandatory.
4. **Qualification / Licence:** Worker holds required licence (e.g., `LMV-TRACTOR` for tractor tasks).
5. **Equipment Ability vs. Ownership:**
   - If the job requires an operator, worker must have `can_operate = True`.
   - If arrangement is `worker_brings`, worker must additionally own/have access to that equipment.
6. **Travel Radius:** `Haversine(worker, job) <= min(worker.max_travel_km, job.max_distance_km)`.
7. **Account & Phone Status:** Not blocked/deleted; `phone_verified = True` if job requires it.

## Step 2: Weighted Scoring (0–100 Points)
| Factor | Default Weight | Explanation |
|---|---:|---|
| Skill compatibility | 30 | Ratio of mandatory + optional skills matched |
| Task / crop experience | 20 | Years of relevant experience (saturated at 5 yrs) |
| Distance proximity | 15 | Linearly decays to 0 at effective max radius |
| Availability fit | 10 | Full date coverage vs partial/unconfirmed calendar |
| Wage fit | 10 | Full score if offered wage ≥ worker minimum |
| Equipment compatibility | 10 | Operator readiness + ownership bonus |
| Ratings & attendance | 5 | Historical rating average (60%) + attendance rate (40%) |

## Shortage Diagnostics & Explainability
- Every candidate includes per-factor scores, localized plain-language reason chips, and uncertainty flags (e.g., `no_past_ratings`).
- When fewer workers match than requested, the engine surfaces the top bottleneck (e.g., missing tractor licence or radius limit) and actionable suggestions.
