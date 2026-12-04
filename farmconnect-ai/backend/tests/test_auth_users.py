"""Milestone 1 tests: OTP auth, JWT refresh, RBAC, consent, and account deletion."""

from fastapi.testclient import TestClient


def test_health_check(client: TestClient) -> None:
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_otp_signup_refresh_and_delete_account(client: TestClient) -> None:
    # Request mock OTP
    res = client.post("/auth/request-otp", json={"phone": "9876543210"})
    assert res.status_code == 200
    data = res.json()
    assert data["dev_otp"] == "1234"
    assert data["phone_masked"] == "******3210"

    # Wrong OTP fails with localized Kannada message by default
    bad = client.post(
        "/auth/verify-otp",
        json={"phone": "9876543210", "otp": "9999", "roles": ["worker"]},
    )
    assert bad.status_code == 400
    assert bad.json()["error"]["code"] == "INVALID_OTP"
    assert "kn" in bad.json()["error"]["messages"]

    # Correct OTP succeeds and never grants admin on self-signup
    ok = client.post(
        "/auth/verify-otp",
        json={
            "phone": "9876543210",
            "otp": "1234",
            "roles": ["worker", "admin"],
            "preferred_lang": "kn",
            "full_name": "Ramesh",
        },
    )
    assert ok.status_code == 200
    tokens = ok.json()
    assert tokens["user"]["roles"] == ["worker"]
    assert tokens["user"]["phone_verified"] is True

    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    me = client.patch(
        "/users/me",
        headers=headers,
        json={"location_consent": True, "data_consent": True, "roles": ["worker", "farmer"]},
    )
    assert me.status_code == 200
    assert set(me.json()["roles"]) == {"worker", "farmer"}
    assert me.json()["location_consent"] is True

    # Refresh token rotation works
    ref = client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert ref.status_code == 200
    new_access = ref.json()["access_token"]

    # Delete account anonymizes & revokes
    deleted = client.delete("/users/me", headers={"Authorization": f"Bearer {new_access}"})
    assert deleted.status_code == 200

    me_after = client.get("/users/me", headers={"Authorization": f"Bearer {new_access}"})
    assert me_after.status_code == 401
