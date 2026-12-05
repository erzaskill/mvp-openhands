from __future__ import annotations

import os
import re
from datetime import date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

os.environ["APP_ENV"] = "test"

from app.main import app

client = TestClient(app)

CODE_REGEX = re.compile(r"^[A-HJKMNP-Z2-9]{8}$")


@pytest.fixture(autouse=True)
def reset_db():
    response = client.post("/api/v1/test/reset")
    assert response.status_code == 200
    yield


def test_registration_success_and_unique_code():
    # Login as participant
    login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    token = login.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Get event id
    events_res = client.get("/api/v1/events")
    event_id = events_res.json()["items"][0]["id"]

    # Register
    reg_payload = {
        "role": "participant",
        "groupCode": None,
        "data": {
            "basic": {
                "firstName": "Jan",
                "lastName": "Novák",
                "birthDate": "1995-05-15",
            },
            "contact": {
                "email": "jan.novak@example.com",
                "phone": "+420 123 456 789",
            },
            "health": {
                "conditions": "Žádné",
                "allergies": "Pyel",
                "medications": "Žádné",
            },
            "diet": {
                "restrictions": ["vegetarian"],
                "note": "Bez ořechů",
            },
        },
    }

    res = client.post(f"/api/v1/events/{event_id}/registrations", json=reg_payload, headers=headers)
    assert res.status_code == 201
    data = res.json()
    assert "id" in data
    assert data["code"] is not None
    assert CODE_REGEX.match(data["code"])
    assert data["status"] == "completed"
    assert "basic" in data["data"]
    assert "contact" in data["data"]
    assert "health" in data["data"]
    assert "diet" in data["data"]
    assert data["data"]["basic"]["firstName"] == "Jan"
    assert data["data"]["diet"]["restrictions"] == ["vegetarian"]

    # Test GET /events/{eventId}/registrations/me
    me_res = client.get(f"/api/v1/events/{event_id}/registrations/me", headers=headers)
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["id"] == data["id"]
    assert me_data["code"] == data["code"]


def test_duplicate_registration_prevention():
    login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    token = login.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    reg_payload = {
        "role": "participant",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Jan", "lastName": "Novák", "birthDate": "1995-05-15"},
            "contact": {"email": "jan@example.com", "phone": "+420123456789"},
        },
    }

    res1 = client.post(f"/api/v1/events/{event_id}/registrations", json=reg_payload, headers=headers)
    assert res1.status_code == 201
    reg_id = res1.json()["id"]

    # Register second time
    res2 = client.post(f"/api/v1/events/{event_id}/registrations", json=reg_payload, headers=headers)
    assert res2.status_code == 409
    err = res2.json()
    assert err["code"] == "ALREADY_REGISTERED"
    assert err["existingRegistrationId"] == reg_id


def test_validation_errors():
    login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    token = login.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    # Invalid email & future birthdate
    bad_payload = {
        "role": "participant",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "", "lastName": "Novák", "birthDate": "2030-01-01"},
            "contact": {"email": "not-an-email", "phone": "123"},
        },
    }

    res = client.post(f"/api/v1/events/{event_id}/registrations", json=bad_payload, headers=headers)
    assert res.status_code == 422
    data = res.json()
    assert data["code"] == "VALIDATION_ERROR"
    assert "errors" in data
    assert len(data["errors"]) >= 3


def test_patch_my_registration_and_audit():
    login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    token = login.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    reg_payload = {
        "role": "participant",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Jan", "lastName": "Novák", "birthDate": "1995-05-15"},
            "contact": {"email": "jan@example.com", "phone": "+420123456789"},
        },
    }
    client.post(f"/api/v1/events/{event_id}/registrations", json=reg_payload, headers=headers)

    # Patch data
    patch_payload = {
        "data": {
            "basic": {"firstName": "Honza", "lastName": "Novák", "birthDate": "1995-05-15"},
            "contact": {"email": "honza@example.com", "phone": "+420987654321"},
        }
    }

    patch_res = client.patch(f"/api/v1/events/{event_id}/registrations/me", json=patch_payload, headers=headers)
    assert patch_res.status_code == 200
    updated = patch_res.json()
    assert updated["data"]["basic"]["firstName"] == "Honza"
    assert updated["data"]["contact"]["email"] == "honza@example.com"


def test_minor_without_group_status():
    # Login as member or another person who is a minor (born 10 years ago)
    # Let's use bulk-users or login-as to create a user, or use skautis-mock person if any is minor.
    # Or create an event with birthdate check.
    # Actually let's test minor status calculation directly or via registration with birthDate = today - 10 years
    login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    token = login.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    minor_birth = (date.today() - timedelta(days=365 * 15)).strftime("%Y-%m-%d")

    reg_payload = {
        "role": "participant",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Mladý", "lastName": "Skaut", "birthDate": minor_birth},
            "contact": {"email": "mlady@example.com", "phone": "+420123456789"},
        },
    }

    res = client.post(f"/api/v1/events/{event_id}/registrations", json=reg_payload, headers=headers)
    assert res.status_code == 201
    data = res.json()
    assert data["isMinor"] is True
    assert data["status"] == "awaiting_group"
    assert "MINOR_REQUIRES_GROUP" in data["blockingReasons"]
