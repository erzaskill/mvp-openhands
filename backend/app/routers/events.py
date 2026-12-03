from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Event, User
from app.routers.auth import get_current_user, get_optional_current_user

router = APIRouter(prefix="/events", tags=["events"])


def serialize_event(event: Event, current_user: User | None = None) -> dict:
    registered_count = len(event.registrations) if event.registrations else 0
    organizer_ids = [str(org.id) for org in event.organizers] if event.organizers else []

    show_organizers = False
    if current_user and (current_user.is_admin or any(org.id == current_user.id for org in event.organizers)):
        show_organizers = True

    data = {
        "id": str(event.id),
        "name": event.name,
        "startDate": event.start_date.isoformat() if event.start_date else None,
        "endDate": event.end_date.isoformat() if event.end_date else None,
        "registrationOpensAt": event.registration_opens_at.isoformat() if event.registration_opens_at else None,
        "registrationClosesAt": event.registration_closes_at.isoformat() if event.registration_closes_at else None,
        "programSelectionOpensAt": event.program_selection_opens_at.isoformat() if event.program_selection_opens_at else None,
        "programSelectionClosesAt": event.program_selection_closes_at.isoformat() if event.program_selection_closes_at else None,
        "capacity": event.capacity,
        "maxGroupSize": event.max_group_size,
        "openRoles": event.open_roles or ["participant", "group_leader"],
        "registeredCount": registered_count,
    }
    if show_organizers:
        data["organizerUserIds"] = organizer_ids
    return data


@router.get("")
def list_events(
    page: int = Query(1, ge=1),
    pageSize: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User | None = Depends(get_optional_current_user),  # noqa: B008
):
    query = db.query(Event).order_by(Event.start_date.asc())
    total = query.count()
    offset = (page - 1) * pageSize
    events = query.offset(offset).limit(pageSize).all()

    items = [serialize_event(ev, current_user) for ev in events]

    return {
        "items": items,
        "page": page,
        "pageSize": pageSize,
        "total": total,
    }


@router.post("", status_code=201)
def create_event(
    payload: dict,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
):
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Pouze administrátor může zakládat akce",
        )

    name = payload.get("name")
    start_date_str = payload.get("startDate")
    end_date_str = payload.get("endDate")
    reg_opens_str = payload.get("registrationOpensAt")
    reg_closes_str = payload.get("registrationClosesAt")
    prog_opens_str = payload.get("programSelectionOpensAt")
    prog_closes_str = payload.get("programSelectionClosesAt")
    capacity = payload.get("capacity")
    max_group_size = payload.get("maxGroupSize")
    open_roles = payload.get("openRoles", ["participant", "group_leader"])
    organizer_user_ids = payload.get("organizerUserIds")

    if capacity is not None and capacity < 1:
        raise HTTPException(status_code=422, detail="Kapacita musí být alespoň 1")

    if not organizer_user_ids or not isinstance(organizer_user_ids, list) or len(organizer_user_ids) < 1:
        raise HTTPException(status_code=422, detail="Akce musí mít alespoň jednoho pořadatele (organizerUserIds)")

    if not all([name, start_date_str, end_date_str, reg_opens_str, reg_closes_str, prog_opens_str, prog_closes_str]):
        raise HTTPException(status_code=422, detail="Missing required event fields")

    event = Event(
        name=name,
        start_date=datetime.strptime(start_date_str, "%Y-%m-%d").date(),
        end_date=datetime.strptime(end_date_str, "%Y-%m-%d").date(),
        registration_opens_at=datetime.fromisoformat(reg_opens_str),
        registration_closes_at=datetime.fromisoformat(reg_closes_str),
        program_selection_opens_at=datetime.fromisoformat(prog_opens_str),
        program_selection_closes_at=datetime.fromisoformat(prog_closes_str),
        capacity=capacity,
        max_group_size=max_group_size,
        open_roles=open_roles,
    )

    for org_id_str in organizer_user_ids:
        org_user = None
        try:
            org_uuid = uuid.UUID(org_id_str)
            org_user = db.query(User).filter(User.id == org_uuid).first()
        except ValueError:
            pass
        if not org_user:
            org_user = db.query(User).filter(User.skautis_person_id == org_id_str).first()
        if org_user:
            event.organizers.append(org_user)

    if not event.organizers:
        raise HTTPException(status_code=422, detail="Zadaní pořadatelé nebyli nalezeni v databázi")

    db.add(event)
    db.commit()
    db.refresh(event)

    return serialize_event(event, current_user)


@router.get("/{eventId}")
def get_event(
    eventId: str,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User | None = Depends(get_optional_current_user),  # noqa: B008
):
    try:
        ev_uuid = uuid.UUID(eventId)
    except ValueError:
        raise HTTPException(status_code=404, detail="Neplatné ID akce")

    event = db.query(Event).filter(Event.id == ev_uuid).first()
    if not event:
        raise HTTPException(status_code=404, detail="Akce nenalezena")

    return serialize_event(event, current_user)


@router.patch("/{eventId}")
def patch_event(
    eventId: str,
    payload: dict,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
):
    try:
        ev_uuid = uuid.UUID(eventId)
    except ValueError:
        raise HTTPException(status_code=404, detail="Neplatné ID akce")

    event = db.query(Event).filter(Event.id == ev_uuid).first()
    if not event:
        raise HTTPException(status_code=404, detail="Akce nenalezena")

    is_organizer = any(org.id == current_user.id for org in event.organizers)
    if not current_user.is_admin and not is_organizer:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Nemáte oprávnění upravovat tuto akci",
        )

    capacity = payload.get("capacity")
    if capacity is not None and capacity < 1:
        raise HTTPException(status_code=422, detail="Kapacita musí být alespoň 1")

    organizer_user_ids = payload.get("organizerUserIds")
    if organizer_user_ids is not None:
        if not current_user.is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Pouze administrátor může měnit pořadatele akce",
            )
        if not isinstance(organizer_user_ids, list) or len(organizer_user_ids) < 1:
            raise HTTPException(status_code=422, detail="organizerUserIds nesmí být prázdné pole (minItems: 1)")

        event.organizers.clear()
        for org_id_str in organizer_user_ids:
            org_user = None
            try:
                org_uuid = uuid.UUID(org_id_str)
                org_user = db.query(User).filter(User.id == org_uuid).first()
            except ValueError:
                pass
            if not org_user:
                org_user = db.query(User).filter(User.skautis_person_id == org_id_str).first()
            if org_user:
                event.organizers.append(org_user)

    if "name" in payload:
        event.name = payload["name"]
    if "startDate" in payload:
        event.start_date = datetime.strptime(payload["startDate"], "%Y-%m-%d").date()
    if "endDate" in payload:
        event.end_date = datetime.strptime(payload["endDate"], "%Y-%m-%d").date()
    if "registrationOpensAt" in payload:
        event.registration_opens_at = datetime.fromisoformat(payload["registrationOpensAt"])
    if "registrationClosesAt" in payload:
        event.registration_closes_at = datetime.fromisoformat(payload["registrationClosesAt"])
    if "programSelectionOpensAt" in payload:
        event.program_selection_opens_at = datetime.fromisoformat(payload["programSelectionOpensAt"])
    if "programSelectionClosesAt" in payload:
        event.program_selection_closes_at = datetime.fromisoformat(payload["programSelectionClosesAt"])
    if "capacity" in payload:
        event.capacity = payload["capacity"]
    if "maxGroupSize" in payload:
        event.max_group_size = payload["maxGroupSize"]
    if "openRoles" in payload:
        event.open_roles = payload["openRoles"]

    db.commit()
    db.refresh(event)

    return serialize_event(event, current_user)
