from __future__ import annotations

import concurrent.futures
import os
import time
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


def test_program_creation_and_validation():
    org_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-organizer"})
    org_token = org_login.json()["token"]
    org_headers = {"Authorization": f"Bearer {org_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    # 1. Invalid time range (endsAt <= startsAt) -> 422
    now = datetime.now(UTC).replace(tzinfo=None)
    start_str = now.isoformat()
    end_str = (now - timedelta(hours=1)).isoformat()
    res = client.post(f"/api/v1/events/{event_id}/programs", json={
        "name": "Test Program",
        "description": "Popis",
        "startsAt": start_str,
        "endsAt": end_str,
        "location": "Učebna A",
        "capacity": 10,
        "availableForRoles": ["participant"]
    }, headers=org_headers)
    assert res.status_code == 422

    # 2. Valid program creation
    start_dt = now + timedelta(days=1)
    end_dt = start_dt + timedelta(hours=2)
    res_valid = client.post(f"/api/v1/events/{event_id}/programs", json={
        "name": "Skautský závod",
        "description": "Závod v přírodě",
        "startsAt": start_dt.isoformat(),
        "endsAt": end_dt.isoformat(),
        "location": "Lesní louka",
        "capacity": 2,
        "availableForRoles": ["participant"]
    }, headers=org_headers)
    assert res_valid.status_code == 201
    prog = res_valid.json()
    prog_id = prog["id"]
    assert prog["capacity"] == 2
    assert prog["signedUpCount"] == 0

    # 3. Public program overview without auth
    public_res = client.get(f"/api/v1/events/{event_id}/programs")
    assert public_res.status_code == 200
    assert len(public_res.json()["items"]) >= 1

    # 4. Patch capacity below current signups -> CAPACITY_BELOW_SIGNUPS (409)
    # Sign up 2 users
    p1_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    p1_token = p1_login.json()["token"]
    p1_headers = {"Authorization": f"Bearer {p1_token}"}
    client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "participant",
        "data": {
            "basic": {"firstName": "Jan", "lastName": "Novák", "birthDate": "1995-01-01"},
            "contact": {"email": "jan@example.com", "phone": "+420123456789"}
        }
    }, headers=p1_headers)
    client.post(f"/api/v1/events/{event_id}/programs/{prog_id}/signups", headers=p1_headers)

    p2_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-leader"})
    p2_token = p2_login.json()["token"]
    p2_headers = {"Authorization": f"Bearer {p2_token}"}
    client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "participant",
        "data": {
            "basic": {"firstName": "Petr", "lastName": "Svoboda", "birthDate": "1990-01-01"},
            "contact": {"email": "petr@example.com", "phone": "+420123456789"}
        }
    }, headers=p2_headers)
    client.post(f"/api/v1/events/{event_id}/programs/{prog_id}/signups", headers=p2_headers)

    patch_res = client.patch(f"/api/v1/events/{event_id}/programs/{prog_id}", json={
        "capacity": 1
    }, headers=org_headers)
    assert patch_res.status_code == 409
    assert patch_res.json()["code"] == "CAPACITY_BELOW_SIGNUPS"


def test_program_signup_validation_and_schedule():
    org_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-organizer"})
    org_token = org_login.json()["token"]
    org_headers = {"Authorization": f"Bearer {org_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    now = datetime.now(UTC).replace(tzinfo=None)
    start1 = now + timedelta(days=1)
    end1 = start1 + timedelta(hours=1)
    p1_res = client.post(f"/api/v1/events/{event_id}/programs", json={
        "name": "Program 1",
        "startsAt": start1.isoformat(),
        "endsAt": end1.isoformat(),
        "location": "Místo 1",
        "capacity": 10,
        "availableForRoles": ["participant"]
    }, headers=org_headers)
    p1_id = p1_res.json()["id"]

    # Overlapping program 2
    start2 = start1 + timedelta(minutes=30)
    end2 = start2 + timedelta(hours=1)
    p2_res = client.post(f"/api/v1/events/{event_id}/programs", json={
        "name": "Program 2",
        "startsAt": start2.isoformat(),
        "endsAt": end2.isoformat(),
        "location": "Místo 2",
        "capacity": 10,
        "availableForRoles": ["participant"]
    }, headers=org_headers)
    p2_id = p2_res.json()["id"]

    # Non-overlapping program 3
    start3 = end1 + timedelta(hours=1)
    end3 = start3 + timedelta(hours=1)
    p3_res = client.post(f"/api/v1/events/{event_id}/programs", json={
        "name": "Program 3",
        "startsAt": start3.isoformat(),
        "endsAt": end3.isoformat(),
        "location": "Místo 3",
        "capacity": 10,
        "availableForRoles": ["participant"]
    }, headers=org_headers)
    p3_id = p3_res.json()["id"]

    # Register participant
    p_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-participant"})
    p_token = p_login.json()["token"]
    p_headers = {"Authorization": f"Bearer {p_token}"}

    # Signup without registration -> 404 NOT_FOUND
    res_no_reg = client.post(f"/api/v1/events/{event_id}/programs/{p1_id}/signups", headers=p_headers)
    assert res_no_reg.status_code == 404

    client.post(f"/api/v1/events/{event_id}/registrations", json={
        "role": "participant",
        "data": {
            "basic": {"firstName": "Karel", "lastName": "Svoboda", "birthDate": "1990-01-01"},
            "contact": {"email": "karel@example.com", "phone": "+420123456789"}
        }
    }, headers=p_headers)

    # Success signup on p1
    res_s1 = client.post(f"/api/v1/events/{event_id}/programs/{p1_id}/signups", headers=p_headers)
    assert res_s1.status_code == 201

    # Duplicate signup on p1 -> ALREADY_SIGNED_UP (409)
    res_dup = client.post(f"/api/v1/events/{event_id}/programs/{p1_id}/signups", headers=p_headers)
    assert res_dup.status_code == 409
    assert res_dup.json()["code"] == "ALREADY_SIGNED_UP"

    # Time conflict signup on p2 -> PROGRAM_TIME_CONFLICT (409)
    res_conf = client.post(f"/api/v1/events/{event_id}/programs/{p2_id}/signups", headers=p_headers)
    assert res_conf.status_code == 409
    assert res_conf.json()["code"] == "PROGRAM_TIME_CONFLICT"
    assert res_conf.json()["conflictingProgramId"] == p1_id

    # Success signup on p3 (no conflict)
    res_s3 = client.post(f"/api/v1/events/{event_id}/programs/{p3_id}/signups", headers=p_headers)
    assert res_s3.status_code == 201

    # Check personal schedule
    sched_res = client.get(f"/api/v1/events/{event_id}/registrations/me/schedule", headers=p_headers)
    assert sched_res.status_code == 200
    sched_items = sched_res.json()["items"]
    assert len(sched_items) == 2
    assert sched_items[0]["programId"] == p1_id
    assert sched_items[1]["programId"] == p3_id

    # Sign out from p3
    so_res = client.delete(f"/api/v1/events/{event_id}/programs/{p3_id}/signups/me", headers=p_headers)
    assert so_res.status_code == 204

    sched_after = client.get(f"/api/v1/events/{event_id}/registrations/me/schedule", headers=p_headers).json()["items"]
    assert len(sched_after) == 1


def test_concurrency_300_users_capacity_20():
    org_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-organizer"})
    org_token = org_login.json()["token"]
    org_headers = {"Authorization": f"Bearer {org_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    now = datetime.now(UTC).replace(tzinfo=None)
    start_dt = now + timedelta(days=2)
    end_dt = start_dt + timedelta(hours=1)

    prog_res = client.post(f"/api/v1/events/{event_id}/programs", json={
        "name": "Limitovaný program",
        "startsAt": start_dt.isoformat(),
        "endsAt": end_dt.isoformat(),
        "location": "Hlavní sál",
        "capacity": 20,
        "availableForRoles": ["participant"]
    }, headers=org_headers)
    prog_id = prog_res.json()["id"]

    # Bulk create 300 users and register them
    bulk_res = client.post("/api/v1/test/bulk-users", json={"count": 300, "eventId": event_id, "registered": True})
    assert bulk_res.status_code == 200
    users_data = bulk_res.json()["items"]

    tokens = [u["token"] for u in users_data]

    def signup_task(token):
        h = {"Authorization": f"Bearer {token}"}
        res = client.post(f"/api/v1/events/{event_id}/programs/{prog_id}/signups", headers=h)
        return res.status_code, res.json() if res.status_code == 409 else None

    start_time = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=50) as executor:
        futures = [executor.submit(signup_task, t) for t in tokens]
        results = [f.result() for f in futures]
    duration = time.time() - start_time
    print(f"300 concurrent signup requests finished in {duration:.2f}s")

    successes = sum(1 for status, _ in results if status == 201)
    full_conflicts = sum(1 for status, data in results if status == 409 and data and data.get("code") == "PROGRAM_FULL")

    assert successes == 20
    assert full_conflicts == 280

    # Verify via occupancy and signups list
    occ_res = client.get(f"/api/v1/events/{event_id}/programs/occupancy", headers=org_headers)
    assert occ_res.status_code == 200
    prog_occ = next(item for item in occ_res.json()["items"] if item["programId"] == prog_id)
    assert prog_occ["signedUpCount"] == 20
    assert prog_occ["freeSpots"] == 0
    assert prog_occ["fillRate"] == 1.0

    signups_res = client.get(f"/api/v1/events/{event_id}/programs/{prog_id}/signups", headers=org_headers)
    assert signups_res.status_code == 200
    assert signups_res.json()["total"] == 20
    # No duplicate registrations
    reg_ids = [item["registrationId"] for item in signups_res.json()["items"]]
    assert len(reg_ids) == len(set(reg_ids))


def test_program_available_for_roles_validation():
    org_login = client.post("/api/v1/auth/skautis-mock/login", json={"personId": "p-organizer"})
    org_token = org_login.json()["token"]
    org_headers = {"Authorization": f"Bearer {org_token}"}
    event_id = client.get("/api/v1/events").json()["items"][0]["id"]

    now = datetime.now(UTC).replace(tzinfo=None)
    start_dt = now + timedelta(days=1)
    end_dt = start_dt + timedelta(hours=1)

    # 1. Invalid POST role -> 422
    res_inv = client.post(f"/api/v1/events/{event_id}/programs", json={
        "name": "Invalid Role Program",
        "startsAt": start_dt.isoformat(),
        "endsAt": end_dt.isoformat(),
        "location": "Místo",
        "capacity": 10,
        "availableForRoles": ["program_team"]
    }, headers=org_headers)
    assert res_inv.status_code == 422

    # 2. Valid POST role -> 201
    res_val = client.post(f"/api/v1/events/{event_id}/programs", json={
        "name": "Valid Role Program",
        "startsAt": start_dt.isoformat(),
        "endsAt": end_dt.isoformat(),
        "location": "Místo",
        "capacity": 10,
        "availableForRoles": ["participant", "group_leader"]
    }, headers=org_headers)
    assert res_val.status_code == 201
    prog_id = res_val.json()["id"]
    assert res_val.json()["availableForRoles"] == ["participant", "group_leader"]

    # 3. Invalid PATCH role -> 422, and original data remains immutable
    res_patch_inv = client.patch(f"/api/v1/events/{event_id}/programs/{prog_id}", json={
        "name": "Changed Name",
        "availableForRoles": ["invalid_role"]
    }, headers=org_headers)
    assert res_patch_inv.status_code == 422

    # Verify data immutability on rejected PATCH
    res_get = client.get(f"/api/v1/events/{event_id}/programs/{prog_id}", headers=org_headers)
    assert res_get.json()["name"] == "Valid Role Program"
    assert res_get.json()["availableForRoles"] == ["participant", "group_leader"]
