from __future__ import annotations

import uuid
from datetime import datetime, date
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Event, User, Registration
from app.routers.auth import get_current_user, get_optional_current_user

router = APIRouter(prefix="/events", tags=["events"])


def serialize_event(event: Event, current_user: Optional[User] = None, db: Optional[Session] = None) -> dict:
    registered_count = len(event.registrations) if event.registrations else 0
    
    organizer_ids = [str(org.id) for org in event.organizers] if event.organizers else []
    
    # Check if current user should see organizerUserIds
    show_organizers = False
    if current_user:
        if current_user.is_admin or any(org.id == current_user.id for org in event.organizers):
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
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    query = db.query(Event).order_by(Event.start_date.asc())
    total = query.count()
    offset = (page - 1) * page_size
    events = query.offset(offset).limit(page_size).all()

    items = [serialize_event(ev, current_user, db) for ev in events]
    total_pages = (total + page_size - 1) // page_size if total > 0 else 1

    return {
        "items": items,
        "page": page,
        "pageSize": page_size,
        "totalItems": total,
        "totalPages": total_pages,
    }


@router.post("", status_code=201)
def create_event(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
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
    organizer_user_ids = payload.get("organizerUserIds", [])

    if not all([name, start_date_str, end_date_str, reg_opens_str, reg_closes_str, prog_opens_str, prog_closes_str, organizer_user_ids]):
        raise HTTPException(status_code=422, detail="Missing required event fields")

    event = Event(
        name=name,
        start_date=datetime.strptime(start_date_str, "%Y-%m-%d").date(),
        end_date=datetime.strptime(end_date_str, "%Y-%m-%d").date(),
        registration_opens_at=datetime.fromisoformat(reg_opens_str.replace("Z", "+00:00")),
        registration_closes_at=datetime.fromisoformat(reg_closes_str.replace("Z", "+00:00")),
        program_selection_opens_at=datetime.fromisoformat(prog_opens_str.replace("Z", "+00:00")),
        program_selection_closes_at=datetime.fromisoformat(prog_closes_str.replace("Z", "+00:00")),
        capacity=capacity,
        max_group_size=max_group_size,
        open_roles=open_roles,
    )

    # Assign organizers
    for org_id_str in organizer_user_ids:
        org_user = db.query(User).filter(User.id == org_id_str).first()
        if org_user:
            event.organizers.append(org_user)

    db.add(event)
    db.commit()
    db.refresh(event)

    return serialize_event(event, current_user, db)


@router.get("/{eventId}")
def get_event(
    eventId: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    try:
        ev_uuid = uuid.UUID(eventId)
    except ValueError:
        raise HTTPException(status_code=404, detail="Neplatné ID akce")

    event = db.query(Event).filter(Event.id == ev_uuid).first()
    if not event:
        raise HTTPException(status_code=404, detail="Akce nenalezena")

    return serialize_event(event, current_user, db)


@router.patch("/{eventId}")
def patch_event(
    eventId: str,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        ev_uuid = uuid.UUID(eventId)
    except ValueError:
        raise HTTPException(status_code=404, detail="Neplatné ID akce")

    event = db.query(Event).filter(Event.id == ev_uuid).first()
    if not event:
        raise HTTPException(status_code=404, detail="Akce nenalezena")

    # Check permission: admin or organizer of this event
    is_organizer = any(org.id == current_user.id for org in event.organizers)
    if not current_user.is_admin and not is_organizer:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Nemáte oprávnění upravovat tuto akci",
        )

    organizer_user_ids = payload.get("organizerUserIds")
    if organizer_user_ids is not None:
        if not current_user.is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Pouze administrátor může měnit pořadatele akce",
            )
        event.organizers.clear()
        for org_id_str in organizer_user_ids:
            org_user = db.query(User).filter(User.id == org_id_str).first()
            if org_user:
                event.organizers.append(org_user)

    if "name" in payload:
        event.name = payload["name"]
    if "startDate" in payload:
        event.start_date = datetime.strptime(payload["startDate"], "%Y-%m-%d").date()
    if "endDate" in payload:
        event.end_date = datetime.strptime(payload["endDate"], "%Y-%m-%d").date()
    if "registrationOpensAt" in payload:
        event.registration_opens_at = datetime.fromisoformat(payload["registrationOpensAt"].replace("Z", "+00:00"))
    if "registrationClosesAt" in payload:
        event.registration_closes_at = datetime.fromisoformat(payload["registrationClosesAt"].replace("Z", "+00:00"))
    if "programSelectionOpensAt" in payload:
        event.program_selection_opens_at = datetime.fromisoformat(payload["programSelectionOpensAt"].replace("Z", "+00:00"))
    if "programSelectionClosesAt" in payload:
        event.program_selection_closes_at = datetime.fromisoformat(payload["programSelectionClosesAt"].replace("Z", "+00:00"))
    if "capacity" in payload:
        event.capacity = payload["capacity"]
    if "maxGroupSize" in payload:
        event.max_group_size = payload["maxGroupSize"]
    if "openRoles" in payload:
        event.open_roles = payload["openRoles"]

    db.commit()
    db.refresh(event)

    return serialize_event(event, current_user, db)
