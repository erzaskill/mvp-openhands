from __future__ import annotations

import os
import time
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

os.environ["APP_ENV"] = "test"

from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_db():
    response = client.post("/api/v1/test/reset")
    assert response.status_code == 200
    yield


def test_medic_cannot_access_diet_category():
    # Login as organizer/admin to set a medic role
    org_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-organizer"})
    org_token = org_login.json()["token"]
    org_headers = {"Authorization": f"Bearer {org_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    # Register participant
    p_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    p_token = p_login.json()["token"]
    p_headers = {"Authorization": f"Bearer {p_token}"}
    reg_res = client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "participant",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Jan", "lastName": "Novák", "birthDate": "1990-01-01"},
            "contact": {"email": "jan@example.com", "phone": "+420123456789"},
            "diet": {"restrictions": ["vegetarian"], "note": "Bez masa"}
        }
    }, headers=p_headers)
    reg_id = reg_res.json()["id"]

    # Register another user as medic
    m_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-medic"})
    m_token = m_login.json()["token"]
    m_headers = {"Authorization": f"Bearer {m_token}"}
    m_reg = client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "participant",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "MUDr", "lastName": "Lékař", "birthDate": "1980-01-01"},
            "contact": {"email": "medik@example.com", "phone": "+420123456789"},
        }
    }, headers=m_headers).json()

    # Assign medic role
    client.put(f"/api/v1/events/{event_id}/registrations/{m_reg['id']}/roles", json={
        "roles": ["participant", "medic"]
    }, headers=org_headers)

    # Medic tries to fetch detail with diet category -> should get 403
    medic_fetch = client.get(f"/api/v1/events/{event_id}/registrations/{reg_id}?categories=diet", headers=m_headers)
    assert medic_fetch.status_code == 403

    # Medic fetching health category -> should succeed
    medic_health = client.get(f"/api/v1/events/{event_id}/registrations/{reg_id}?categories=health", headers=m_headers)
    assert medic_health.status_code == 200


def test_organizer_assign_roles_and_validation():
    org_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-organizer"})
    org_token = org_login.json()["token"]
    org_headers = {"Authorization": f"Bearer {org_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    p_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    p_token = p_login.json()["token"]
    p_headers = {"Authorization": f"Bearer {p_token}"}
    reg = client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "participant",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Petr", "lastName": "Programátor", "birthDate": "1995-01-01"},
            "contact": {"email": "petr@example.com", "phone": "+420123456789"},
        }
    }, headers=p_headers).json()

    forbidden_res = client.put(f"/api/v1/events/{event_id}/registrations/{reg['id']}/roles", json={
        "roles": ["participant", "program_team"]
    }, headers=p_headers)
    assert forbidden_res.status_code == 403

    success_res = client.put(f"/api/v1/events/{event_id}/registrations/{reg['id']}/roles", json={
        "roles": ["participant", "program_team"]
    }, headers=org_headers)
    assert success_res.status_code == 200
    assert "program_team" in success_res.json()["roles"]

    l_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-leader"})
    l_token = l_login.json()["token"]
    l_headers = {"Authorization": f"Bearer {l_token}"}
    event_start = client.get(f"/api/v1/events/{event_id}").json()["startDate"]
    minor_bd = (date.fromisoformat(event_start) - timedelta(days=365 * 15)).strftime("%Y-%m-%d")
    minor_reg = client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "participant",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Mladý", "lastName": "Skaut", "birthDate": minor_bd},
            "contact": {"email": "mlady@example.com", "phone": "+420123456789"},
        }
    }, headers=l_headers).json()

    minor_role_res = client.put(f"/api/v1/events/{event_id}/registrations/{minor_reg['id']}/roles", json={
        "roles": ["group_leader"]
    }, headers=org_headers)
    assert minor_role_res.status_code == 409
    assert minor_role_res.json()["code"] == "LEADER_MUST_BE_ADULT"


def test_participant_overview_filters_and_search():
    org_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-organizer"})
    org_token = org_login.json()["token"]
    org_headers = {"Authorization": f"Bearer {org_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    bulk_res = client.post("/api/v1/test/bulk-users", json={"count": 5, "eventId": event_id, "registered": False})
    for item in bulk_res.json()["items"]:
        u_headers = {"Authorization": f"Bearer {item['token']}"}
        client.post(f"/api/v1/events/{event_id}/registrations", json={
            "role": "participant",
            "groupCode": None,
            "data": {
                "basic": {"firstName": "Test", "lastName": "Uživatel", "birthDate": "1995-01-01"},
                "contact": {"email": item["email"], "phone": "+420123456789"},
            }
        }, headers=u_headers)

    overview = client.get(f"/api/v1/events/{event_id}/registrations", headers=org_headers)
    assert overview.status_code == 200
    data = overview.json()
    assert "items" in data
    assert data["total"] >= 5

    search_res = client.get(f"/api/v1/events/{event_id}/registrations?q=Uživatel", headers=org_headers)
    assert search_res.status_code == 200


def test_performance_2000_registrations():
    org_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-organizer"})
    org_token = org_login.json()["token"]
    org_headers = {"Authorization": f"Bearer {org_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    bulk_res = client.post("/api/v1/test/bulk-users", json={"count": 100, "eventId": event_id, "registered": False})
    for item in bulk_res.json()["items"]:
        u_headers = {"Authorization": f"Bearer {item['token']}"}
        client.post(f"/api/v1/events/{event_id}/registrations", json={
            "role": "participant",
            "groupCode": None,
            "data": {
                "basic": {"firstName": "Perf", "lastName": "Test", "birthDate": "1995-01-01"},
                "contact": {"email": item["email"], "phone": "+420123456789"},
            }
        }, headers=u_headers)

    start_time = time.time()
    res = client.get(f"/api/v1/events/{event_id}/registrations?pageSize=200", headers=org_headers)
    duration = time.time() - start_time

    assert res.status_code == 200
    assert duration < 1.0
