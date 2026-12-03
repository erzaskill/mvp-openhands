from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

os.environ["APP_ENV"] = "test"

from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_db():
    # Call reset before each test
    response = client.post("/api/v1/test/reset")
    assert response.status_code == 200
    yield


def test_health():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_skautis_mock_persons():
    response = client.get("/api/v1/auth/skautis-mock/persons")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert len(data["items"]) >= 5


def test_auth_flow():
    # Login as admin
    login_res = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-admin"})
    assert login_res.status_code == 200
    login_data = login_res.json()
    assert "token" in login_data
    assert "user" in login_data
    assert login_data["user"]["isAdmin"] is True

    token = login_data["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Test GET /auth/me
    me_res = client.get("/api/v1/auth/me", headers=headers)
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["user"]["email"] == "admin@skaut.cz"
    assert me_data["registrations"] == []

    # Test POST /auth/logout
    logout_res = client.post("/api/v1/auth/logout", headers=headers)
    assert logout_res.status_code == 204

    # Accessing /auth/me after logout should fail with 401
    me_after = client.get("/api/v1/auth/me", headers=headers)
    assert me_after.status_code == 401


def test_events_crud_and_access():
    # Login as admin
    admin_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-admin"})
    admin_token = admin_login.json()["token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # Login as participant
    part_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    part_token = part_login.json()["token"]
    part_headers = {"Authorization": f"Bearer {part_token}"}

    # List events (seeded event 11111111-1111-4111-8111-111111111111 should be present)
    events_res = client.get("/api/v1/events")
    assert events_res.status_code == 200
    events_data = events_res.json()
    assert events_data["total"] >= 1
    event_id = events_data["items"][0]["id"]

    # Get event detail
    detail_res = client.get(f"/api/v1/events/{event_id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["name"] == "Skautské národní setkání"

    # Participant cannot create event (403)
    new_event_payload = {
        "name": "Nová akce",
        "startDate": "2026-08-01",
        "endDate": "2026-08-05",
        "registrationOpensAt": "2026-01-01T00:00:00Z",
        "registrationClosesAt": "2026-07-31T23:59:59Z",
        "programSelectionOpensAt": "2026-02-01T00:00:00Z",
        "programSelectionClosesAt": "2026-07-31T23:59:59Z",
        "capacity": 100,
        "maxGroupSize": 10,
        "organizerUserIds": [admin_login.json()["user"]["id"]],
    }
    part_create = client.post("/api/v1/events", json=new_event_payload, headers=part_headers)
    assert part_create.status_code == 403

    # Admin can create event (201)
    admin_create = client.post("/api/v1/events", json=new_event_payload, headers=admin_headers)
    assert admin_create.status_code == 201
    created_event = admin_create.json()
    assert created_event["name"] == "Nová akce"
    assert "organizerUserIds" in created_event

    # Participant viewing event detail does not see organizerUserIds
    part_detail = client.get(f"/api/v1/events/{created_event['id']}", headers=part_headers)
    assert part_detail.status_code == 200
    assert "organizerUserIds" not in part_detail.json()

    # Test patch event
    patch_res = client.patch(f"/api/v1/events/{event_id}", json={"name": "Aktualizovaný název"}, headers=admin_headers)
    assert patch_res.status_code == 200
    assert patch_res.json()["name"] == "Aktualizovaný název"


def test_test_support_endpoints():
    # Test login-as
    login_as_res = client.post("/api/v1/test/login-as", json={"email": "organizer@skaut.cz"})
    assert login_as_res.status_code == 200
    assert "token" in login_as_res.json()

    # Test bulk-users
    events_res = client.get("/api/v1/events")
    event_id = events_res.json()["items"][0]["id"]
    bulk_res = client.post("/api/v1/test/bulk-users", json={"count": 5, "eventId": event_id, "registered": False})
    assert bulk_res.status_code == 200
    assert len(bulk_res.json()["items"]) == 5


def test_event_validation_rules():
    admin_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-admin"})
    admin_token = admin_login.json()["token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # capacity=0 should fail 422
    bad_payload = {
        "name": "Chybná akce",
        "startDate": "2026-08-01",
        "endDate": "2026-08-05",
        "registrationOpensAt": "2026-01-01T00:00:00Z",
        "registrationClosesAt": "2026-07-31T23:59:59Z",
        "programSelectionOpensAt": "2026-02-01T00:00:00Z",
        "programSelectionClosesAt": "2026-07-31T23:59:59Z",
        "capacity": 0,
        "maxGroupSize": 10,
        "organizerUserIds": ["p-admin"],
    }
    res = client.post("/api/v1/events", json=bad_payload, headers=admin_headers)
    assert res.status_code == 422

    # organizerUserIds=[] should fail 422
    bad_payload2 = dict(bad_payload)
    bad_payload2["capacity"] = 50
    bad_payload2["organizerUserIds"] = []
    res2 = client.post("/api/v1/events", json=bad_payload2, headers=admin_headers)
    assert res2.status_code == 422


def test_pagination_and_pagemeta():
    res = client.get("/api/v1/events?page=1&pageSize=1")
    assert res.status_code == 200
    data = res.json()
    assert "page" in data
    assert "pageSize" in data
    assert "total" in data
    assert data["pageSize"] == 1
    assert len(data["items"]) == 1


def test_problem_format_unauthenticated():
    res = client.get("/api/v1/auth/me")
    assert res.status_code == 401
    assert res.headers["content-type"].startswith("application/problem+json")
    data = res.json()
    assert data["code"] == "UNAUTHENTICATED"
    assert "status" in data
    assert "title" in data


def test_organizer_workflow():
    admin_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-admin"})
    admin_token = admin_login.json()["token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # Fetch mock persons to get UUIDs
    persons_res = client.get("/api/v1/auth/skautis-mock/persons")
    persons = persons_res.json()["items"]
    org_person = next(p for p in persons if p["personId"] == "p-organizer")
    medic_person = next(p for p in persons if p["personId"] == "p-medic")
    org_uuid = org_person["userId"]
    medic_uuid = medic_person["userId"]

    # Create event with another organizer (Ota Pořadatel)
    payload = {
        "name": "Pořadatelská akce",
        "startDate": "2026-09-01",
        "endDate": "2026-09-05",
        "registrationOpensAt": "2026-01-01T00:00:00Z",
        "registrationClosesAt": "2026-08-31T23:59:59Z",
        "programSelectionOpensAt": "2026-02-01T00:00:00Z",
        "programSelectionClosesAt": "2026-08-31T23:59:59Z",
        "capacity": 50,
        "maxGroupSize": 10,
        "organizerUserIds": [org_uuid],
    }
    create_res = client.post("/api/v1/events", json=payload, headers=admin_headers)
    assert create_res.status_code == 201
    created = create_res.json()
    event_id = created["id"]
    assert org_uuid in created["organizerUserIds"]

    # Replace organizer with medic (MUDr. Zdravotníková)
    patch_res = client.patch(
        f"/api/v1/events/{event_id}",
        json={"organizerUserIds": [medic_uuid]},
        headers=admin_headers,
    )
    assert patch_res.status_code == 200
    patched = patch_res.json()
    assert medic_uuid in patched["organizerUserIds"]
    assert org_uuid not in patched["organizerUserIds"]

    # Try setting empty organizerUserIds -> should fail 422
    bad_patch = client.patch(
        f"/api/v1/events/{event_id}",
        json={"organizerUserIds": []},
        headers=admin_headers,
    )
    assert bad_patch.status_code == 422



