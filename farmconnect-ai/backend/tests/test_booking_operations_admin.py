"""Milestones 6 & 7 tests: booking lifecycle, cancellation replacement, attendance, wages, admin."""

from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.seed import seed_database
from app.models.user import User, UserRole


def _login(client: TestClient, phone: str, roles: list[str], name: str) -> tuple[str, str]:
    client.post("/auth/request-otp", json={"phone": phone})
    res = client.post(
        "/auth/verify-otp",
        json={"phone": phone, "otp": "1234", "roles": roles, "full_name": name},
    ).json()
    return res["access_token"], res["user"]["id"]


def test_full_booking_replacement_attendance_wage_admin_flow(
    client: TestClient, db_session: Session
) -> None:
    seed_database(db_session)

    f_tok, _ = _login(client, "9700011111", ["farmer"], "Subrahmanya")
    w1_tok, w1_id = _login(client, "9700022222", ["worker"], "Ramesh")
    w2_tok, w2_id = _login(client, "9700033333", ["worker"], "Suresh")

    # Give both workers transplanting skill in Sullia
    for tok in (w1_tok, w2_tok):
        client.put(
            "/workers/me",
            headers={"Authorization": f"Bearer {tok}"},
            json={
                "village": "Sullia",
                "lat": 12.5646,
                "lng": 75.3879,
                "max_travel_km": 20,
                "preferred_wage_min": 500,
                "skills": [{"skill_code": "transplanting", "years_experience": 3}],
                "availability": [{"weekly_days": [0, 1, 2, 3, 4, 5, 6], "is_available": True}],
            },
        )

    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    job_res = client.post(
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
            "workers_needed": 2,
        },
    ).json()
    job_id = job_res["id"]

    # Farmer invites w1; w1 accepts; farmer confirms booking
    inv = client.post(
        f"/jobs/{job_id}/invite",
        headers={"Authorization": f"Bearer {f_tok}"},
        json={"worker_user_id": w1_id},
    )
    assert inv.status_code == 201
    app_id = inv.json()["id"]

    resp = client.post(
        f"/applications/{app_id}/respond",
        headers={"Authorization": f"Bearer {w1_tok}"},
        json={"action": "accept"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "accepted_by_worker"

    conf = client.post(
        f"/bookings/{job_id}/confirm",
        headers={"Authorization": f"Bearer {f_tok}"},
        json={},
    )
    assert conf.status_code == 200
    booking_id = conf.json()["booking_id"]
    assert conf.json()["workers_confirmed"] == 1

    # Idempotent confirm
    conf2 = client.post(
        f"/bookings/{job_id}/confirm",
        headers={"Authorization": f"Bearer {f_tok}"},
        json={},
    )
    assert conf2.status_code == 200
    assert conf2.json()["workers_confirmed"] == 1

    # w1 cancels -> replacement suggestions returned -> farmer invites w2
    canc = client.post(
        f"/bookings/{booking_id}/cancel",
        headers={"Authorization": f"Bearer {w1_tok}"},
        json={"reason": "fever"},
    )
    assert canc.status_code == 200
    assert len(canc.json()["replacement_suggestions"]) >= 1

    rep = client.post(
        f"/bookings/{booking_id}/replace",
        headers={"Authorization": f"Bearer {f_tok}"},
        json={"cancelled_worker_user_id": w1_id, "replacement_worker_user_id": w2_id},
    )
    assert rep.status_code == 200

    # Confirm w2
    client.post(
        f"/bookings/{job_id}/confirm",
        headers={"Authorization": f"Bearer {f_tok}"},
        json={},
    )
    bks = client.get("/bookings", headers={"Authorization": f"Bearer {f_tok}"}).json()
    bw2 = next(w for w in bks[0]["workers"] if w["worker_user_id"] == w2_id)

    # Mark attendance & compute wage
    att = client.post(
        "/attendance/mark",
        headers={"Authorization": f"Bearer {f_tok}"},
        json={
            "booking_id": booking_id,
            "work_date": tomorrow,
            "entries": [{"booking_worker_id": bw2["booking_worker_id"], "status": "present"}],
        },
    )
    assert att.status_code == 200

    wage = client.post(
        "/wages/record",
        headers={"Authorization": f"Bearer {f_tok}"},
        json={
            "booking_id": booking_id,
            "worker_user_id": w2_id,
            "days_worked": 2,
            "advance_paid": 200,
        },
    )
    assert wage.status_code == 201
    assert wage.json()["total_due"] == 1000
    wage_id = wage.json()["id"]

    paid = client.patch(
        f"/wages/{wage_id}/status",
        headers={"Authorization": f"Bearer {f_tok}"},
        json={"status": "paid", "payment_method_note": "upi"},
    )
    assert paid.status_code == 200
    assert paid.json()["status"] == "paid"

    # Worker reviews farmer and checks notifications
    rev = client.post(
        "/reviews",
        headers={"Authorization": f"Bearer {w2_tok}"},
        json={"booking_id": booking_id, "target_user_id": w2_id, "is_positive": True},
    )
    assert rev.status_code == 201

    notifs = client.get("/notifications", headers={"Authorization": f"Bearer {w2_tok}"}).json()
    assert len(notifs) >= 1

    # Non-admin blocked from /admin/metrics
    forbidden = client.get("/admin/metrics", headers={"Authorization": f"Bearer {f_tok}"})
    assert forbidden.status_code == 403

    # Admin user (seeded 9999999999) accesses metrics
    admin_user = db_session.scalars(select(User).where(User.phone == "9999999999")).first()
    assert admin_user is not None
    assert any(
        r.role == "admin"
        for r in db_session.scalars(select(UserRole).where(UserRole.user_id == admin_user.id)).all()
    )
    a_tok, _ = _login(client, "9999999999", ["admin"], "Admin")
    metrics = client.get("/admin/metrics", headers={"Authorization": f"Bearer {a_tok}"})
    assert metrics.status_code == 200
    assert metrics.json()["kpis"]["total_jobs"] >= 26
