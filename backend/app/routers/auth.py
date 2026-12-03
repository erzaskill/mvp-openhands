from __future__ import annotations

import secrets
from datetime import datetime

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuthToken, User

router = APIRouter(tags=["auth"])

SEED_PERSONS = [
    {
        "personId": "p-admin",
        "firstName": "Jan",
        "lastName": "Admin",
        "birthDate": "1980-01-01",
        "email": "admin@skaut.cz",
        "unit": "Středisko Polárka",
        "isAdmin": True,
    },
    {
        "personId": "p-organizer",
        "firstName": "Ota",
        "lastName": "Pořadatel",
        "birthDate": "1985-05-15",
        "email": "organizer@skaut.cz",
        "unit": "Středisko Polárka",
        "isAdmin": False,
    },
    {
        "personId": "p-leader",
        "firstName": "Lucie",
        "lastName": "Vedoucí",
        "birthDate": "1990-03-10",
        "email": "leader@skaut.cz",
        "unit": "1. oddíl Skautů",
        "isAdmin": False,
    },
    {
        "personId": "p-participant",
        "firstName": "Pavel",
        "lastName": "Účastník",
        "birthDate": "1995-07-20",
        "email": "participant@skaut.cz",
        "unit": "2. oddíl Skautek",
        "isAdmin": False,
    },
    {
        "personId": "p-minor",
        "firstName": "Vojta",
        "lastName": "Mladý",
        "birthDate": "2012-10-05",
        "email": "minor@skaut.cz",
        "unit": "Vlčata",
        "isAdmin": False,
    },
    {
        "personId": "p-medic",
        "firstName": "MUDr. Alena",
        "lastName": "Zdravotníková",
        "birthDate": "1988-12-12",
        "email": "medic@skaut.cz",
        "unit": "Zdravotní komise",
        "isAdmin": False,
    },
    {
        "personId": "p-program",
        "firstName": "Petr",
        "lastName": "Programátor",
        "birthDate": "1992-04-18",
        "email": "program@skaut.cz",
        "unit": "Programový tým",
        "isAdmin": False,
    },
]


def get_current_user(
    authorization: str | None = Header(None), db: Session = Depends(get_db)  # noqa: B008
) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Chybějící nebo neplatný token",
        )
    token = authorization.split(" ")[1]
    auth_token = db.query(AuthToken).filter(AuthToken.token == token).first()
    if not auth_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Neplatný nebo expirovaný token",
        )
    user = db.query(User).filter(User.id == auth_token.user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Uživatel nenalezen",
        )
    return user


def get_optional_current_user(
    authorization: str | None = Header(None), db: Session = Depends(get_db)  # noqa: B008
) -> User | None:
    if not authorization or not authorization.startswith("Bearer "):
        return None
    try:
        return get_current_user(authorization=authorization, db=db)
    except HTTPException:
        return None


@router.get("/auth/skautis-mock/persons")
def list_skautis_mock_persons(db: Session = Depends(get_db)):  # noqa: B008
    items = []
    for sp in SEED_PERSONS:
        u = db.query(User).filter(User.skautis_person_id == sp["personId"]).first()
        item = dict(sp)
        if u:
            item["userId"] = str(u.id)
        items.append(item)
    return {"items": items}


@router.post("/auth/skautis-mock/login")
def skautis_mock_login(payload: dict, db: Session = Depends(get_db)):  # noqa: B008
    person_id = payload.get("personId")
    if not person_id:
        raise HTTPException(status_code=422, detail="Missing personId")

    seed_person = next((p for p in SEED_PERSONS if p["personId"] == person_id), None)
    if not seed_person:
        raise HTTPException(status_code=404, detail="Person not found in simulation")

    user = db.query(User).filter(User.skautis_person_id == person_id).first()
    if not user:
        user = User(
            skautis_person_id=seed_person["personId"],
            email=seed_person["email"],
            display_name=f"{seed_person['firstName']} {seed_person['lastName']}",
            is_admin=seed_person.get("isAdmin", False),
            first_name=seed_person["firstName"],
            last_name=seed_person["lastName"],
            birth_date=datetime.strptime(seed_person["birthDate"], "%Y-%m-%d").date(),
            unit=seed_person["unit"],
        )
        db.add(user)
        db.commit()
        db.refresh(user)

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
        "prefill": {
            "basic": {
                "firstName": user.first_name,
                "lastName": user.last_name,
                "birthDate": user.birth_date.isoformat() if user.birth_date else None,
            },
            "contact": {
                "email": user.email,
                "phone": None,
            },
        },
    }


@router.get("/auth/me")
def auth_me(current_user: User = Depends(get_current_user)):  # noqa: B008
    return {
        "user": {
            "id": str(current_user.id),
            "skautisPersonId": current_user.skautis_person_id,
            "email": current_user.email,
            "displayName": current_user.display_name,
            "isAdmin": current_user.is_admin,
        },
        "registrations": [],
    }


@router.post("/auth/logout", status_code=204)
def auth_logout(authorization: str | None = Header(None), db: Session = Depends(get_db)):  # noqa: B008
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ")[1]
        db.query(AuthToken).filter(AuthToken.token == token).delete()
        db.commit()
