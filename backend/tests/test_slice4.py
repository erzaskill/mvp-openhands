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
                "basic": {"firstName": "Jana", "lastName": "Černá", "birthDate": "1995-01-01"},
                "contact": {"email": item["email"], "phone": "+420123456789"},
            }
        }, headers=u_headers)

    overview = client.get(f"/api/v1/events/{event_id}/registrations", headers=org_headers)
    assert overview.status_code == 200
    data = overview.json()
    assert "items" in data
    assert data["total"] >= 5

    # Test diacritic-insensitive search: "Cerna" matches "Černá"
    search_res = client.get(f"/api/v1/events/{event_id}/registrations?q=Cerna", headers=org_headers)
    assert search_res.status_code == 200
    assert search_res.json()["total"] >= 5


def test_search_q_negative_and_exact_code_and_group_filter():
    org_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-organizer"})
    org_token = org_login.json()["token"]
    org_headers = {"Authorization": f"Bearer {org_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    p_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    p_token = p_login.json()["token"]
    p_headers = {"Authorization": f"Bearer {p_token}"}
    reg_res = client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "participant",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "UniqueTestName", "lastName": "UniqueLastName", "birthDate": "1990-01-01"},
            "contact": {"email": "unique@example.com", "phone": "+420123456789"},
        }
    }, headers=p_headers)
    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    reg_code = reg_data["code"]
    reg_id = reg_data["id"]

    # 1. Negative search for non-existent name -> total 0
    neg_res = client.get(f"/api/v1/events/{event_id}/registrations?q=NonExistentName12345", headers=org_headers)
    assert neg_res.status_code == 200
    assert neg_res.json()["total"] == 0

    # 2. Exact unique registration code search -> total 1
    code_res = client.get(f"/api/v1/events/{event_id}/registrations?q={reg_code}", headers=org_headers)
    assert code_res.status_code == 200
    assert code_res.json()["total"] == 1
    assert code_res.json()["items"][0]["code"] == reg_code

    # 3. Group filter test (groupId=none)
    none_group_res = client.get(f"/api/v1/events/{event_id}/registrations?groupId=none", headers=org_headers)
    assert none_group_res.status_code == 200
    assert none_group_res.json()["total"] >= 1

    # 4. Detail endpoint includes roles and groupName
    detail_res = client.get(f"/api/v1/events/{event_id}/registrations/{reg_id}", headers=org_headers)
    assert detail_res.status_code == 200
    detail_json = detail_res.json()
    assert "roles" in detail_json
    assert "groupName" in detail_json


def test_group_leader_access_member_contact():
    l_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-leader"})
    l_token = l_login.json()["token"]
    l_headers = {"Authorization": f"Bearer {l_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "group_leader",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Vedoucí", "lastName": "Skupiny", "birthDate": "1980-01-01"},
            "contact": {"email": "leader@example.com", "phone": "+420123456789"},
        }
    }, headers=l_headers)
    g_res = client.post(f"/api/v1/events/{event_id}/groups", json={"name": "Kmen"}, headers=l_headers)
    join_code = g_res.json()["joinCode"]

    m_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    m_token = m_login.json()["token"]
    m_headers = {"Authorization": f"Bearer {m_token}"}
    m_reg = client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "participant",
        "groupCode": join_code,
        "data": {
            "basic": {"firstName": "Člen", "lastName": "Skupiny", "birthDate": "2005-01-01"},
            "contact": {"email": "member@example.com", "phone": "+420123456789"},
        }
    }, headers=m_headers).json()

    # Leader requests member contact category
    leader_get = client.get(f"/api/v1/events/{event_id}/registrations/{m_reg['id']}?categories=contact", headers=l_headers)
    assert leader_get.status_code == 200
    data = leader_get.json()
    assert "contact" in data["data"]
    assert data["data"]["contact"]["email"] == "member@example.com"


def test_performance_2000_registrations():
    org_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-organizer"})
    org_token = org_login.json()["token"]
    org_headers = {"Authorization": f"Bearer {org_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    import uuid

    from app.database import SessionLocal
    from app.models import Registration, User

    db = SessionLocal()
    try:
        ev_uuid = uuid.UUID(event_id)
        existing_count = db.query(Registration).filter(Registration.event_id == ev_uuid).count()
        if existing_count < 2000:
            to_add_users = []
            to_add_regs = []
            for i in range(2000 - existing_count):
                u_id = uuid.uuid4()
                u = User(
                    id=u_id,
                    skautis_person_id=f"p-perf-{i}",
                    email=f"perf{i}@skaut.cz",
                    display_name=f"PerfUser {i}",
                    first_name=f"Jmeno{i}",
                    last_name=f"Prijmeni{i}",
                    birth_date=date(2000, 1, 1),
                    unit="1. oddíl"
                )
                to_add_users.append(u)
                reg = Registration(
                    event_id=ev_uuid,
                    user_id=u_id,
                    code=f"PERF{i:04d}",
                    roles=["participant"],
                    status="completed",
                    first_name=f"Jmeno{i}",
                    last_name=f"Prijmeni{i}",
                    birth_date=date(2000, 1, 1),
                    email=f"perf{i}@skaut.cz",
                    phone="+420123456789"
                )
                to_add_regs.append(reg)
            db.bulk_save_objects(to_add_users)
            db.bulk_save_objects(to_add_regs)
            db.commit()
    finally:
        db.close()

    # Measure p95 over 20 requests
    durations = []
    for _ in range(20):
        start_time = time.time()
        res = client.get(f"/api/v1/events/{event_id}/registrations?pageSize=50", headers=org_headers)
        duration = time.time() - start_time
        assert res.status_code == 200
        durations.append(duration)

    durations.sort()
    p95_index = int(len(durations) * 0.95)
    p95_duration = durations[p95_index]

    assert p95_duration < 1.0
