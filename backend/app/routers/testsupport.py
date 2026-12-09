from __future__ import annotations

import os
import secrets
import uuid
from datetime import UTC, date, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    AuthToken,
    Event,
    Group,
    Program,
    ProgramSignup,
    Registration,
    User,
    event_organizers,
)
from app.routers.auth import SEED_PERSONS

router = APIRouter(prefix="/test", tags=["test-support"])


def check_test_env():
    if os.getenv("APP_ENV") != "test":
        raise HTTPException(status_code=404, detail="Endpoint dostupný jen v testovacím prostředí (APP_ENV=test)")


@router.post("/reset")
def test_reset(db: Session = Depends(get_db)):  # noqa: B008
    check_test_env()

    db.execute(text("ALTER TABLE program_signups ADD COLUMN IF NOT EXISTS created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"))
    db.commit()

    db.query(AuthToken).delete()
    db.query(ProgramSignup).delete()
    db.query(Group).update({Group.leader_registration_id: None})
    db.query(Registration).update({Registration.group_id: None})
    db.commit()
    db.query(Registration).delete()
    db.query(Group).delete()
    db.query(Program).delete()
    db.execute(event_organizers.delete())
    db.query(Event).delete()
    db.query(User).delete()
    db.commit()

    event_id = uuid.UUID("11111111-1111-4111-8111-111111111111")
    event = Event(
        id=event_id,
        name="Skautské národní setkání",
        start_date=date(2027, 7, 1),
        end_date=date(2027, 7, 7),
        registration_opens_at=datetime(2026, 1, 1, 0, 0, 0),
        registration_closes_at=datetime(2027, 6, 30, 23, 59, 59),
        program_selection_opens_at=datetime(2027, 2, 1, 0, 0, 0),
        program_selection_closes_at=datetime(2027, 6, 30, 23, 59, 59),
        capacity=500,
        max_group_size=15,
        open_roles=["participant", "group_leader"],
    )
    db.add(event)
    db.commit()

    user_ids = {}
    for sp in SEED_PERSONS:
        u = User(
            skautis_person_id=sp["personId"],
            email=sp["email"],
            display_name=f"{sp['firstName']} {sp['lastName']}",
            is_admin=sp.get("isAdmin", False),
            first_name=sp["firstName"],
            last_name=sp["lastName"],
            birth_date=datetime.strptime(sp["birthDate"], "%Y-%m-%d").date(),
            unit=sp["unit"],
        )
        db.add(u)
        db.commit()
        db.refresh(u)

        role_key = sp["personId"].replace("p-", "")
        user_ids[role_key] = str(u.id)

        if sp["personId"] in ["p-admin", "p-organizer"]:
            event.organizers.append(u)

    db.commit()

    group_id = uuid.uuid4()
    group = Group(
        id=group_id,
        event_id=event.id,
        name="Lišky",
        join_code="LISKY1",
    )
    db.add(group)
    db.commit()

    prog_ids = {}
    programs_data = [
        ("lanove", "Lanové centrum", datetime(2026, 7, 2, 9, 0, 0), datetime(2026, 7, 2, 12, 0, 0), 20),
        ("lukostrelba", "Lukostřelba", datetime(2026, 7, 3, 14, 0, 0), datetime(2026, 7, 3, 16, 0, 0), 15),
        ("navazujici", "Navazující program", datetime(2026, 7, 4, 10, 0, 0), datetime(2026, 7, 4, 12, 0, 0), 30),
        ("zatez", "Zátěžový program", datetime(2026, 7, 5, 9, 0, 0), datetime(2026, 7, 5, 17, 0, 0), 25),
        ("jenVedouci", "Program pro vedoucí", datetime(2026, 7, 6, 15, 0, 0), datetime(2026, 7, 6, 17, 0, 0), 50),
    ]

    for key, name, starts, ends, cap in programs_data:
        p = Program(
            event_id=event.id,
            name=name,
            description="Testovací program",
            location="Areál",
            starts_at=starts,
            ends_at=ends,
            capacity=cap,
            available_for_roles=["participant", "group_leader"],
        )
        db.add(p)
        db.commit()
        db.refresh(p)
        prog_ids[key] = str(p.id)

    return {
        "eventId": str(event.id),
        "groupIds": {"lisky": str(group_id)},
        "programIds": prog_ids,
        "userIds": user_ids,
    }


@router.post("/login-as")
def test_login_as(payload: dict, db: Session = Depends(get_db)):  # noqa: B008
    check_test_env()
    email = payload.get("email")
    if not email:
        raise HTTPException(status_code=422, detail="Missing email")

    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="Uživatel s tímto e-mailem nenalezen")

    token_str = secrets.token_hex(32)
    auth_token = AuthToken(token=token_str, user_id=user.id)
    db.add(auth_token)
    db.commit()

    return {
        "token": token_str,
        "user": {
            "id": str(user.id),
            "skautisPersonId": user.skautis_person_id,
            "email": user.email,
            "displayName": user.display_name,
            "isAdmin": user.is_admin,
        },
    }


@router.post("/bulk-users")
def test_bulk_users(payload: dict, db: Session = Depends(get_db)):  # noqa: B008
    check_test_env()
    count = payload.get("count", 1)
    event_id_str = payload.get("eventId")
    registered = payload.get("registered", True)

    if not event_id_str:
        raise HTTPException(status_code=422, detail="Missing eventId")

    try:
        ev_uuid = uuid.UUID(event_id_str)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid eventId")

    event = db.query(Event).filter(Event.id == ev_uuid).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    items = []
    for i in range(count):
        idx = int(datetime.now(UTC).timestamp() * 1000) + i
        email = f"bulkuser{idx}@skaut.cz"
        skautis_id = f"p-bulk-{idx}"
        u = User(
            skautis_person_id=skautis_id,
            email=email,
            display_name=f"Hromadný Uživatel {i}",
            is_admin=False,
            first_name=f"Uživatel{i}",
            last_name="Test",
            birth_date=date(1990, 1, 1),
            unit="1. oddíl",
        )
        db.add(u)
        db.commit()
        db.refresh(u)

        token_str = secrets.token_hex(32)
        auth_token = AuthToken(token=token_str, user_id=u.id)
        db.add(auth_token)
        db.commit()

        reg_id = None
        if registered:
            from app.models import Registration
            code = f"BULK{i:04d}"
            reg = Registration(
                event_id=event.id,
                user_id=u.id,
                code=code,
                roles=["participant"],
                status="completed",
                first_name=u.first_name,
                last_name=u.last_name,
                birth_date=u.birth_date,
                email=u.email,
                phone="+420123456789",
            )
            db.add(reg)
            db.commit()
            db.refresh(reg)
            reg_id = str(reg.id)

        items.append({
            "userId": str(u.id),
            "email": u.email,
            "token": token_str,
            "registrationId": reg_id,
        })

    return {"items": items}
