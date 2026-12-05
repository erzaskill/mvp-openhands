from __future__ import annotations

import os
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


def test_group_creation_success():
    # Login as group leader (adult)
    login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-leader"})
    token = login.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    # Register as group_leader
    reg_payload = {
        "role": "group_leader",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Vedoucí", "lastName": "Dospělý", "birthDate": "1990-01-01"},
            "contact": {"email": "vedouci@example.com", "phone": "+420123456789"},
        },
    }
    r = client.post(f"/api/v1/events/{event_id}/registrations", json=reg_payload, headers=headers)
    assert r.status_code == 201

    # Create group
    group_res = client.post(f"/api/v1/events/{event_id}/groups", json={"name": "Kmen Vlčat"}, headers=headers)
    assert group_res.status_code == 201
    g_data = group_res.json()
    assert g_data["name"] == "Kmen Vlčat"
    assert "joinCode" in g_data
    assert len(g_data["joinCode"]) == 6
    assert g_data["memberCount"] == 1
    assert len(g_data["members"]) == 1
    assert g_data["members"][0]["isLeader"] is True


def test_group_creation_by_non_leader_forbidden():
    login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    token = login.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    reg_payload = {
        "role": "participant",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Účastník", "lastName": "Běžný", "birthDate": "1995-01-01"},
            "contact": {"email": "ucastnik@example.com", "phone": "+420123456789"},
        },
    }
    client.post(f"/api/v1/events/{event_id}/registrations", json=reg_payload, headers=headers)

    res = client.post(f"/api/v1/events/{event_id}/groups", json={"name": "Pokusná skupina"}, headers=headers)
    assert res.status_code == 403


def test_group_creation_by_minor_leader_rejected():
    login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-minor"})
    token = login.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    event_id = client.get("/api/v1/events").json()["items"][0]["id"]
    event_start = client.get(f"/api/v1/events/{event_id}").json()["startDate"]
    start_date = date.fromisoformat(event_start)
    minor_bd = (start_date - timedelta(days=365 * 16)).strftime("%Y-%m-%d")

    reg_payload = {
        "role": "group_leader",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Nezletilý", "lastName": "Vedoucí", "birthDate": minor_bd},
            "contact": {"email": "mladyvedouci@example.com", "phone": "+420123456789"},
        },
    }
    r = client.post(f"/api/v1/events/{event_id}/registrations", json=reg_payload, headers=headers)
    # Registering as leader when minor is rejected with LEADER_MUST_BE_ADULT
    assert r.status_code == 409
    assert r.json()["code"] == "LEADER_MUST_BE_ADULT"


def test_join_group_case_insensitive_and_whitespace():
    # 1. Leader creates group
    l_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-leader"})
    l_token = l_login.json()["token"]
    l_headers = {"Authorization": f"Bearer {l_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "group_leader",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Vedoucí", "lastName": "Alfa", "birthDate": "1985-01-01"},
            "contact": {"email": "l@example.com", "phone": "+420123456789"},
        }
    }, headers=l_headers)

    g_res = client.post(f"/api/v1/events/{event_id}/groups", json={"name": "Skupina A"}, headers=l_headers)
    join_code = g_res.json()["joinCode"]

    # 2. Participant joins using lowercase and padded code
    p_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    p_token = p_login.json()["token"]
    p_headers = {"Authorization": f"Bearer {p_token}"}

    client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "participant",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Účastník", "lastName": "Beta", "birthDate": "1995-01-01"},
            "contact": {"email": "p@example.com", "phone": "+420123456789"},
        }
    }, headers=p_headers)

    padded_lower_code = f"  {join_code.lower()}  "
    join_res = client.post(f"/api/v1/events/{event_id}/groups/join", json={"code": padded_lower_code}, headers=p_headers)
    assert join_res.status_code == 200
    assert join_res.json()["groupId"] == g_res.json()["id"]


def test_minor_awaiting_group_and_joining_completes():
    # 1. Leader creates group
    l_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-leader"})
    l_token = l_login.json()["token"]
    l_headers = {"Authorization": f"Bearer {l_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "group_leader",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Vedoucí", "lastName": "Alfa", "birthDate": "1985-01-01"},
            "contact": {"email": "l@example.com", "phone": "+420123456789"},
        }
    }, headers=l_headers)
    g_res = client.post(f"/api/v1/events/{event_id}/groups", json={"name": "Skupina dětí"}, headers=l_headers)
    join_code = g_res.json()["joinCode"]
    group_id = g_res.json()["id"]

    # 2. Minor registers without group code -> awaiting_group
    m_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    m_token = m_login.json()["token"]
    m_headers = {"Authorization": f"Bearer {m_token}"}
    event_start = client.get(f"/api/v1/events/{event_id}").json()["startDate"]
    minor_bd = (date.fromisoformat(event_start) - timedelta(days=365 * 14)).strftime("%Y-%m-%d")

    reg_res = client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "participant",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Nezletilý", "lastName": "Dítě", "birthDate": minor_bd},
            "contact": {"email": "kid@example.com", "phone": "+420123456789"},
        }
    }, headers=m_headers)

    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    assert reg_data["isMinor"] is True
    assert reg_data["status"] == "awaiting_group"
    assert "MINOR_REQUIRES_GROUP" in reg_data["blockingReasons"]

    # 3. Minor joins group using join code -> status becomes completed
    join_res = client.post(f"/api/v1/events/{event_id}/groups/join", json={"code": join_code}, headers=m_headers)
    assert join_res.status_code == 200
    updated_reg = join_res.json()
    assert updated_reg["status"] == "completed"
    assert updated_reg["groupId"] == group_id
    assert len(updated_reg["blockingReasons"]) == 0


def test_member_removal_minor_becomes_awaiting_group():
    # 1. Leader creates group and minor joins
    l_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-leader"})
    l_token = l_login.json()["token"]
    l_headers = {"Authorization": f"Bearer {l_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "group_leader",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Vedoucí", "lastName": "Alfa", "birthDate": "1985-01-01"},
            "contact": {"email": "l@example.com", "phone": "+420123456789"},
        }
    }, headers=l_headers)
    g_res = client.post(f"/api/v1/events/{event_id}/groups", json={"name": "Skupina"}, headers=l_headers)
    group_id = g_res.json()["id"]
    join_code = g_res.json()["joinCode"]

    m_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    m_token = m_login.json()["token"]
    m_headers = {"Authorization": f"Bearer {m_token}"}
    event_start = client.get(f"/api/v1/events/{event_id}").json()["startDate"]
    minor_bd = (date.fromisoformat(event_start) - timedelta(days=365 * 13)).strftime("%Y-%m-%d")

    reg_res = client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "participant",
        "groupCode": join_code,
        "data": {
            "basic": {"firstName": "Dítě", "lastName": "Nezletilé", "birthDate": minor_bd},
            "contact": {"email": "kid2@example.com", "phone": "+420123456789"},
        }
    }, headers=m_headers)
    minor_reg_id = reg_res.json()["id"]
    assert reg_res.json()["status"] == "completed"

    # 2. Leader removes minor member
    del_res = client.delete(f"/api/v1/events/{event_id}/groups/{group_id}/members/{minor_reg_id}", headers=l_headers)
    assert del_res.status_code == 204

    # 3. Check minor status is now awaiting_group
    check_res = client.get(f"/api/v1/events/{event_id}/registrations/me", headers=m_headers)
    assert check_res.status_code == 200
    assert check_res.json()["status"] == "awaiting_group"
    assert check_res.json()["groupId"] is None


def test_leader_cannot_become_minor_while_group_has_members():
    l_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-leader"})
    l_token = l_login.json()["token"]
    l_headers = {"Authorization": f"Bearer {l_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]
    event_start = client.get(f"/api/v1/events/{event_id}").json()["startDate"]

    client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "group_leader",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Vedoucí", "lastName": "Alfa", "birthDate": "1985-01-01"},
            "contact": {"email": "l@example.com", "phone": "+420123456789"},
        }
    }, headers=l_headers)
    client.post(f"/api/v1/events/{event_id}/groups", json={"name": "Skupina"}, headers=l_headers)

    minor_bd = (date.fromisoformat(event_start) - timedelta(days=365 * 17)).strftime("%Y-%m-%d")
    patch_res = client.patch(f"/api/v1/events/{event_id}/registrations/me", json={
        "data": {
            "basic": {"birthDate": minor_bd}
        }
    }, headers=l_headers)

    assert patch_res.status_code == 409
    assert patch_res.json()["code"] == "LEADER_MUST_BE_ADULT"

def test_leader_removal_resets_minor_to_awaiting_group():
    l_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-leader"})
    l_token = l_login.json()["token"]
    l_headers = {"Authorization": f"Bearer {l_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]
    l_reg = client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "group_leader",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Vedoucí", "lastName": "Alfa", "birthDate": "1985-01-01"},
            "contact": {"email": "l@example.com", "phone": "+420123456789"},
        }
    }, headers=l_headers).json()
    l_reg_id = l_reg["id"]
    g_res = client.post(f"/api/v1/events/{event_id}/groups", json={"name": "Skupina B"}, headers=l_headers)
    group_id = g_res.json()["id"]
    join_code = g_res.json()["joinCode"]
    m_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    m_token = m_login.json()["token"]
    m_headers = {"Authorization": f"Bearer {m_token}"}
    event_start = client.get(f"/api/v1/events/{event_id}").json()["startDate"]
    minor_bd = (date.fromisoformat(event_start) - timedelta(days=365 * 12)).strftime("%Y-%m-%d")
    m_reg = client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "participant",
        "groupCode": join_code,
        "data": {
            "basic": {"firstName": "Dítě", "lastName": "Mladé", "birthDate": minor_bd},
            "contact": {"email": "kid3@example.com", "phone": "+420123456789"},
        }
    }, headers=m_headers).json()
    assert m_reg["status"] == "completed"

    del_res = client.delete(f"/api/v1/events/{event_id}/groups/{group_id}/members/{l_reg_id}", headers=l_headers)
    assert del_res.status_code == 204

    admin_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-admin"})
    admin_token = admin_login.json()["token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    g_detail = client.get(f"/api/v1/events/{event_id}/groups/{group_id}", headers=admin_headers).json()
    assert g_detail["leaderRegistrationId"] is None

    m_check = client.get(f"/api/v1/events/{event_id}/registrations/me", headers=m_headers).json()
    assert m_check["status"] == "awaiting_group"
    assert m_check["groupId"] is None


def test_groups_list_pagemeta():
    l_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-leader"})
    l_token = l_login.json()["token"]
    l_headers = {"Authorization": f"Bearer {l_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]
    client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "group_leader",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Vedoucí", "lastName": "Alfa", "birthDate": "1985-01-01"},
            "contact": {"email": "l@example.com", "phone": "+420123456789"},
        }
    }, headers=l_headers)
    client.post(f"/api/v1/events/{event_id}/groups", json={"name": "Skupina 1"}, headers=l_headers)

    res = client.get(f"/api/v1/events/{event_id}/groups", headers=l_headers)
    assert res.status_code == 200
    data = res.json()
    assert "items" in data
    assert "page" in data
    assert "pageSize" in data
    assert "total" in data
    assert data["total"] >= 1


def test_cannot_join_leaderless_group():
    l_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-leader"})
    l_token = l_login.json()["token"]
    l_headers = {"Authorization": f"Bearer {l_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]
    l_reg = client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "group_leader",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Vedoucí", "lastName": "Alfa", "birthDate": "1985-01-01"},
            "contact": {"email": "l@example.com", "phone": "+420123456789"},
        }
    }, headers=l_headers).json()
    g_res = client.post(f"/api/v1/events/{event_id}/groups", json={"name": "Skupina C"}, headers=l_headers)
    group_id = g_res.json()["id"]
    join_code = g_res.json()["joinCode"]

    # Leader removes themselves
    client.delete(f"/api/v1/events/{event_id}/groups/{group_id}/members/{l_reg['id']}", headers=l_headers)

    # Another user tries to join leaderless group
    p_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    p_headers = {"Authorization": f"Bearer {p_login.json()['token']}"}
    client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "participant",
        "groupCode": None,
        "data": {
            "basic": {"firstName": "Účastník", "lastName": "Nový", "birthDate": "1995-01-01"},
            "contact": {"email": "u@example.com", "phone": "+420123456789"},
        }
    }, headers=p_headers)

    join_res = client.post(f"/api/v1/events/{event_id}/groups/join", json={"code": join_code}, headers=p_headers)
    assert join_res.status_code == 409
    assert join_res.json()["code"] == "GROUP_HAS_NO_LEADER"


def test_groups_pagination_validation_bounds():
    l_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-leader"})
    l_headers = {"Authorization": f"Bearer {l_login.json()['token']}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    res_zero = client.get(f"/api/v1/events/{event_id}/groups?page=0&pageSize=0", headers=l_headers)
    assert res_zero.status_code == 422
    assert res_zero.json()["code"] == "VALIDATION_ERROR"

