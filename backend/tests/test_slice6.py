from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

os.environ["APP_ENV"] = "test"

from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_db():
    response = client.post("/api/v1/test/reset")
    assert response.status_code == 200
    org_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-organizer"})
    org_token = org_login.json()["token"]
    org_headers = {"Authorization": f"Bearer {org_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]
    client.patch(f"/api/v1/events/{event_id}", json={
        "programSelectionOpensAt": "2020-01-01T00:00:00",
        "programSelectionClosesAt": "2030-01-01T00:00:00"
    }, headers=org_headers)
    yield


def test_export_columns_and_validation():
    org_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-organizer"})
    org_token = org_login.json()["token"]
    org_headers = {"Authorization": f"Bearer {org_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    # 1. Get export columns for organizer
    res = client.get(f"/api/v1/events/{event_id}/exports/columns", headers=org_headers)
    assert res.status_code == 200
    columns_data = res.json()["items"]
    keys = [c["key"] for c in columns_data]
    assert "code" in keys
    assert "firstName" in keys
    assert "healthConditions" in keys
    assert "dietRestrictions" in keys

    # 2. Try export without columns -> 422 NO_COLUMNS_SELECTED
    res_no_cols = client.post(f"/api/v1/events/{event_id}/exports", json={"columns": []}, headers=org_headers)
    assert res_no_cols.status_code == 422
    assert res_no_cols.json()["code"] == "NO_COLUMNS_SELECTED"


def test_csv_export_and_utf8_diacritics():
    org_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-organizer"})
    org_token = org_login.json()["token"]
    org_headers = {"Authorization": f"Bearer {org_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    # Register participant with Czech diakritika
    p_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    p_token = p_login.json()["token"]
    p_headers = {"Authorization": f"Bearer {p_token}"}
    client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "participant",
        "data": {
            "basic": {"firstName": "Žofie", "lastName": "Řeháková", "birthDate": "2000-05-12"},
            "contact": {"email": "zofie@skaut.cz", "phone": "+420 601 234 567"},
            "health": {"conditions": "Alergie na pyl", "allergies": "Pyly", "medications": "Žádné"},
            "diet": {"restrictions": ["vegetariánská"], "note": "Bez ořechů"}
        }
    }, headers=p_headers)

    # Export CSV with selected columns
    res_exp = client.post(f"/api/v1/events/{event_id}/exports", json={
        "columns": ["code", "firstName", "lastName", "email", "healthConditions", "dietRestrictions"]
    }, headers=org_headers)
    assert res_exp.status_code == 200
    assert "text/csv" in res_exp.headers["content-type"]
    content = res_exp.content

    # Check UTF-8 BOM
    assert content.startswith(b"\xef\xbb\xbf")

    csv_text = content.decode("utf-8-sig")
    assert "Žofie" in csv_text
    assert "Řeháková" in csv_text
    assert "Alergie na pyl" in csv_text
    assert "vegetariánská" in csv_text


def test_comprehensive_audit_log_and_mutations():
    org_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-organizer"})
    org_token = org_login.json()["token"]
    org_headers = {"Authorization": f"Bearer {org_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    # 1. Registration created (registration.created)
    p_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    p_token = p_login.json()["token"]
    p_headers = {"Authorization": f"Bearer {p_token}"}
    reg_res = client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "participant",
        "data": {
            "basic": {"firstName": "Jan", "lastName": "Novák", "birthDate": "2000-01-01"},
            "contact": {"email": "jan@example.com", "phone": "+420123456789"},
            "health": {"conditions": "Astma", "allergies": "Prach", "medications": "Inhalátor"}
        }
    }, headers=p_headers)
    assert reg_res.status_code == 201
    reg_id = reg_res.json()["id"]

    # 2. Registration updated (registration.updated)
    client.patch(f"/api/v1/events/{event_id}/registrations/me", json={
        "data": {
            "basic": {"firstName": "Jan", "lastName": "Novotný", "birthDate": "2000-01-01"}
        }
    }, headers=p_headers)

    # 3. Roles changed (registration.roles_changed) by organizer
    reg_uuid = reg_res.json()["id"]
    client.put(f"/api/v1/events/{event_id}/registrations/{reg_uuid}/roles", json={
        "roles": ["participant", "group_leader"]
    }, headers=org_headers)

    # 4. Group created (group.created)
    leader_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-leader"})
    leader_token = leader_login.json()["token"]
    leader_headers = {"Authorization": f"Bearer {leader_token}"}
    client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "group_leader",
        "data": {
            "basic": {"firstName": "Vedoucí", "lastName": "Skupiny", "birthDate": "1980-01-01"},
            "contact": {"email": "leader@example.com", "phone": "+420987654321"}
        }
    }, headers=leader_headers)

    group_res = client.post(f"/api/v1/events/{event_id}/groups", json={"name": "Vlčata"}, headers=leader_headers)
    assert group_res.status_code == 201
    group_id = group_res.json()["id"]
    join_code = group_res.json()["joinCode"]

    # 5. Member joined group (group.member_joined)
    join_res = client.post(f"/api/v1/events/{event_id}/groups/join", json={"code": join_code}, headers=p_headers)
    assert join_res.status_code == 200

    # 6. Member removed from group (group.member_removed)
    rem_res = client.delete(f"/api/v1/events/{event_id}/groups/{group_id}/members/{reg_id}", headers=leader_headers)
    assert rem_res.status_code == 204

    # 7. Program signup & signout
    now = datetime.now(UTC).replace(tzinfo=None)
    prog_res = client.post(f"/api/v1/events/{event_id}/programs", json={
        "name": "Beseda",
        "startsAt": (now + timedelta(days=2)).isoformat(),
        "endsAt": (now + timedelta(days=2, hours=1)).isoformat(),
        "location": "Stan",
        "capacity": 10,
        "availableForRoles": ["participant"]
    }, headers=org_headers)
    prog_id = prog_res.json()["id"]

    client.post(f"/api/v1/events/{event_id}/programs/{prog_id}/signups", headers=p_headers)
    client.delete(f"/api/v1/events/{event_id}/programs/{prog_id}/signups/me", headers=p_headers)

    # 8. Export created (export.created)
    client.post(f"/api/v1/events/{event_id}/exports", json={"columns": ["code", "lastName"]}, headers=org_headers)

    # Now verify Audit Log via GET /events/{eventId}/audit-log
    audit_res = client.get(f"/api/v1/events/{event_id}/audit-log", headers=org_headers)
    assert audit_res.status_code == 200
    data = audit_res.json()
    items = data["items"]
    print("ACTIONS:", [item["action"] for item in items])
    assert len(items) >= 7

    actions = [item["action"] for item in items]
    assert "registration.created" in actions
    assert "registration.updated" in actions
    assert "registration.roles_changed" in actions
    assert "group.created" in actions
    assert "group.member_joined" in actions
    assert "group.member_removed" in actions
    assert "program.signed_up" in actions
    assert "program.signed_out" in actions
    assert "export.created" in actions

    # Check sensitive data omission check: ensure health conditions / allergies values ("Astma", "Prach") are NOT present in any audit log details
    for item in items:
        details_str = str(item["details"])
        assert "Astma" not in details_str
        assert "Prach" not in details_str
        assert "Inhalátor" not in details_str

    # Test filtering audit log by action
    filtered_res = client.get(f"/api/v1/events/{event_id}/audit-log?action=export.created", headers=org_headers)
    assert filtered_res.status_code == 200
    f_items = filtered_res.json()["items"]
    assert len(f_items) >= 1
    assert all(i["action"] == "export.created" for i in f_items)

    # Test unauthorized access to audit log -> 403 Forbidden
    unauthorized_res = client.get(f"/api/v1/events/{event_id}/audit-log", headers=p_headers)
    assert unauthorized_res.status_code == 403

    # Test unauthorized export access for regular participant -> 403 Forbidden
    col_forbidden = client.get(f"/api/v1/events/{event_id}/exports/columns", headers=p_headers)
    assert col_forbidden.status_code == 403

    exp_forbidden = client.post(f"/api/v1/events/{event_id}/exports", json={"columns": ["firstName"]}, headers=p_headers)
    assert exp_forbidden.status_code == 403

