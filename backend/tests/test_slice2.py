from __future__ import annotations

import concurrent.futures
import os
import re
from datetime import date, timedelta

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
    login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    token = login.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    events_res = client.get("/api/v1/events")
    event_id = events_res.json()["items"][0]["id"]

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
    assert data["data"]["basic"]["firstName"] == "Jan"
    assert data["data"]["diet"]["restrictions"] == ["vegetarian"]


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


def test_patch_validation_error_preserves_data():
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

    # Attempt invalid patch with bad email and empty firstName
    bad_patch = {
        "data": {
            "basic": {"firstName": "", "lastName": "Novák", "birthDate": "1995-05-15"},
            "contact": {"email": "invalid-email", "phone": "+420123456789"},
        }
    }

    patch_res = client.patch(f"/api/v1/events/{event_id}/registrations/me", json=bad_patch, headers=headers)
    assert patch_res.status_code == 422
    assert patch_res.json()["code"] == "VALIDATION_ERROR"

    # Verify original data is preserved
    me_res = client.get(f"/api/v1/events/{event_id}/registrations/me", headers=headers)
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["data"]["basic"]["firstName"] == "Jan"
    assert me_data["data"]["contact"]["email"] == "jan@example.com"


def test_diet_data_editing():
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
            "diet": {"restrictions": ["vegetarian"], "note": "Bez ořechů"},
        },
    }
    client.post(f"/api/v1/events/{event_id}/registrations", json=reg_payload, headers=headers)

    # Patch diet data (US-F2.4 AK1)
    diet_patch = {
        "data": {
            "diet": {"restrictions": ["vegan", "gluten_free"], "note": "Strict vegan"}
        }
    }
    patch_res = client.patch(f"/api/v1/events/{event_id}/registrations/me", json=diet_patch, headers=headers)
    assert patch_res.status_code == 200
    updated = patch_res.json()
    assert updated["data"]["diet"]["restrictions"] == ["vegan", "gluten_free"]
    assert updated["data"]["diet"]["note"] == "Strict vegan"


def test_patch_registration_and_audit():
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


def test_concurrent_registrations_capacity_and_duplicates():
    # Admin login to create an event with capacity 3
    admin_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-admin"})
    admin_token = admin_login.json()["token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    event_payload = {
        "name": "Malá akce",
        "startDate": "2027-08-01",
        "endDate": "2027-08-05",
        "registrationOpensAt": "2026-01-01T00:00:00Z",
        "registrationClosesAt": "2027-07-31T23:59:59Z",
        "programSelectionOpensAt": "2026-02-01T00:00:00Z",
        "programSelectionClosesAt": "2027-07-31T23:59:59Z",
        "capacity": 3,
        "maxGroupSize": 10,
        "organizerUserIds": [admin_login.json()["user"]["id"]],
    }
    ev_res = client.post("/api/v1/events", json=event_payload, headers=admin_headers)
    assert ev_res.status_code == 201
    event_id = ev_res.json()["id"]

    # Generate 5 bulk users
    bulk_res = client.post("/api/v1/test/bulk-users", json={"count": 5, "eventId": event_id, "registered": False})
    assert bulk_res.status_code == 200
    bulk_items = bulk_res.json()["items"]

    # Concurrently register 5 users when capacity is 3
    def register_user(item):
        tc = TestClient(app)
        headers = {"Authorization": f"Bearer {item['token']}"}
        reg_payload = {
            "role": "participant",
            "groupCode": None,
            "data": {
                "basic": {"firstName": "Test", "lastName": "User", "birthDate": "1990-01-01"},
                "contact": {"email": item["email"], "phone": "+420123456789"},
            },
        }
        r = tc.post(f"/api/v1/events/{event_id}/registrations", json=reg_payload, headers=headers)
        return r.status_code

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(register_user, item) for item in bulk_items]
        results = [f.result() for f in concurrent.futures.as_completed(futures)]

    # Exactly 3 should succeed (201), and 2 should be rejected with EVENT_FULL (409)
    assert results.count(201) == 3
    assert results.count(409) == 2

    # Check event registered count is exactly 3
    detail_res = client.get(f"/api/v1/events/{event_id}")
    assert detail_res.json()["registeredCount"] == 3


def test_patch_registration_closed():
    admin_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-admin"})
    admin_token = admin_login.json()["token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    event_payload = {
        "name": "Akce s uzávěrkou",
        "startDate": "2027-08-01",
        "endDate": "2027-08-05",
        "registrationOpensAt": "2026-01-01T00:00:00Z",
        "registrationClosesAt": "2027-12-31T23:59:59Z",
        "programSelectionOpensAt": "2026-02-01T00:00:00Z",
        "programSelectionClosesAt": "2027-12-31T23:59:59Z",
        "capacity": 100,
        "maxGroupSize": 10,
        "organizerUserIds": [admin_login.json()["user"]["id"]],
    }
    ev_res = client.post("/api/v1/events", json=event_payload, headers=admin_headers)
    assert ev_res.status_code == 201
    event_id = ev_res.json()["id"]

    part_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    part_token = part_login.json()["token"]
    part_headers = {"Authorization": f"Bearer {part_token}"}

    reg_payload = {
        "role": "participant",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Jan", "lastName": "Novák", "birthDate": "1995-05-15"},
            "contact": {"email": "jan@example.com", "phone": "+420123456789"},
        },
    }
    r = client.post(f"/api/v1/events/{event_id}/registrations", json=reg_payload, headers=part_headers)
    assert r.status_code == 201

    client.patch(f"/api/v1/events/{event_id}", json={"registrationClosesAt": "2020-01-01T00:00:00Z"}, headers=admin_headers)

    patch_res = client.patch(f"/api/v1/events/{event_id}/registrations/me", json={"data": {"basic": {"firstName": "Změna"}}}, headers=part_headers)
    assert patch_res.status_code == 409
    assert patch_res.json()["code"] == "REGISTRATION_CLOSED"
