from __future__ import annotations

import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuditLog, Event, Group, Registration, User
from app.routers.auth import get_current_user
from app.routers.registrations import calculate_age_at_event, serialize_registration

router = APIRouter(prefix="/events/{eventId}/groups", tags=["groups"])

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def generate_group_join_code(db: Session, event_id: uuid.UUID) -> str:
    for _ in range(100):
        code = "".join(secrets.choice(ALPHABET) for _ in range(6))
        exists = db.query(Group).filter(Group.event_id == event_id, Group.join_code == code).first()
        if not exists:
            return code
    return "SKAUTG"


def serialize_group(group: Group, db: Session) -> dict:
    leader_reg = db.query(Registration).filter(Registration.id == group.leader_registration_id).first() if group.leader_registration_id else None
    leader_name = f"{leader_reg.first_name} {leader_reg.last_name}" if leader_reg else "Neznámý"
    member_count = db.query(Registration).filter(Registration.group_id == group.id).count()
    return {
        "id": str(group.id),
        "eventId": str(group.event_id),
        "name": group.name,
        "joinCode": group.join_code,
        "leaderRegistrationId": str(group.leader_registration_id) if group.leader_registration_id else None,
        "leaderName": leader_name,
        "memberCount": member_count,
    }


def serialize_group_detail(group: Group, event: Event, viewer: User, db: Session) -> dict:
    base = serialize_group(group, db)
    members_regs = db.query(Registration).filter(Registration.group_id == group.id).all()
    members_list = []
    for reg in members_regs:
        age = calculate_age_at_event(reg.birth_date, event.start_date) if reg.birth_date and event.start_date else 0
        is_minor = age < 18
        is_leader = reg.id == group.leader_registration_id
        reg_serialized = serialize_registration(reg, viewer, event, db)
        members_list.append({
            "registrationId": str(reg.id),
            "code": reg.code,
            "firstName": reg.first_name,
            "lastName": reg.last_name,
            "ageAtEventStart": age,
            "isMinor": is_minor,
            "isLeader": is_leader,
            "data": reg_serialized["data"],
        })
    base["members"] = members_list
    return base


@router.post("", status_code=201)
def create_group(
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

    user_reg = db.query(Registration).filter(Registration.event_id == event.id, Registration.user_id == current_user.id).first()
    if not user_reg or "group_leader" not in (user_reg.roles or []):
        raise HTTPException(
            status_code=403,
            detail={
                "status": 403,
                "code": "FORBIDDEN",
                "title": "Zakázáno",
                "detail": "Skupinu může založit pouze uživatel registrovaný v roli vedoucí skupiny",
            },
        )

    age = calculate_age_at_event(user_reg.birth_date, event.start_date) if user_reg.birth_date and event.start_date else 0
    if age < 18:
        raise HTTPException(
            status_code=409,
            detail={
                "status": 409,
                "code": "LEADER_MUST_BE_ADULT",
                "title": "Neplatný vedoucí",
                "detail": "Vedoucí skupiny musí být plnoletý",
            },
        )

    name = payload.get("name")
    if not name or not isinstance(name, str) or len(name.strip()) == 0 or len(name) > 100:
        raise HTTPException(status_code=422, detail="Neplatný název skupiny")

    join_code = generate_group_join_code(db, event.id)

    group = Group(
        event_id=event.id,
        name=name.strip(),
        join_code=join_code,
        leader_registration_id=user_reg.id,
    )
    db.add(group)
    db.commit()
    db.refresh(group)

    user_reg.group_id = group.id
    db.commit()

    audit = AuditLog(
        event_id=event.id,
        actor_user_id=current_user.id,
        action="group.created",
        target_type="group",
        target_id=str(group.id),
        details={"name": group.name, "groupId": str(group.id)},
    )
    db.add(audit)
    db.commit()

    return serialize_group_detail(group, event, current_user, db)


@router.get("")
def list_groups(
    eventId: str,
    page: int = Query(1, ge=1),
    pageSize: int = Query(50, ge=1, le=200),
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

    is_admin = current_user.is_admin
    is_organizer = any(org.id == current_user.id for org in event.organizers)

    query = db.query(Group).filter(Group.event_id == event.id)
    if not is_admin and not is_organizer:
        user_reg = db.query(Registration).filter(Registration.event_id == event.id, Registration.user_id == current_user.id).first()
        if not user_reg or not user_reg.group_id:
            return {"items": [], "page": page, "pageSize": pageSize, "total": 0}
        query = query.filter(Group.id == user_reg.group_id)

    total = query.count()
    groups = query.offset((page - 1) * pageSize).limit(pageSize).all()

    items = [serialize_group(g, db) for g in groups]
    return {
        "items": items,
        "page": page,
        "pageSize": pageSize,
        "total": total,
    }


@router.post("/join")
def join_group(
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

    user_reg = db.query(Registration).filter(Registration.event_id == event.id, Registration.user_id == current_user.id).first()
    if not user_reg:
        raise HTTPException(status_code=404, detail="Registrace nenalezena")

    code_input = payload.get("code")
    if not code_input or not isinstance(code_input, str):
        raise HTTPException(status_code=422, detail="Chybí kód skupiny")

    clean_code = code_input.strip()
    group = db.query(Group).filter(Group.event_id == event.id, func.upper(Group.join_code) == clean_code.upper()).first()
    if not group:
        raise HTTPException(
            status_code=409,
            detail={
                "status": 409,
                "code": "GROUP_CODE_INVALID",
                "title": "Neplatný kód skupiny",
                "detail": "Zadaný kód skupiny neexistuje",
            },
        )

    if not group.leader_registration_id:
        raise HTTPException(
            status_code=409,
            detail={
                "status": 409,
                "code": "GROUP_HAS_NO_LEADER",
                "title": "Skupina nemá vedoucího",
                "detail": "Do skupiny bez plnoletého vedoucího se nelze připojit",
            },
        )

    current_member_count = db.query(Registration).filter(Registration.group_id == group.id).count()
    if event.max_group_size and current_member_count >= event.max_group_size:
        raise HTTPException(
            status_code=409,
            detail={
                "status": 409,
                "code": "GROUP_FULL",
                "title": "Skupina plná",
                "detail": "Skupina dosáhla maximální kapacity",
            },
        )

    group_id_before = user_reg.group_id
    user_reg.group_id = group.id

    age = calculate_age_at_event(user_reg.birth_date, event.start_date) if user_reg.birth_date and event.start_date else 0
    is_minor = age < 18
    if is_minor and user_reg.status == "awaiting_group":
        user_reg.status = "completed"

    db.commit()
    db.refresh(user_reg)

    if group_id_before != group.id:
        audit = AuditLog(
            event_id=event.id,
            actor_user_id=current_user.id,
            action="group.member_joined",
            target_type="group",
            target_id=str(group.id),
            details={"groupId": str(group.id), "targetRegistrationId": str(user_reg.id)},
        )
        db.add(audit)
        db.commit()

    return serialize_registration(user_reg, current_user, event, db)


@router.get("/{groupId}")
def get_group_detail(
    eventId: str,
    groupId: str,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
):
    try:
        ev_uuid = uuid.UUID(eventId)
        gr_uuid = uuid.UUID(groupId)
    except ValueError:
        raise HTTPException(status_code=404, detail="Neplatné ID")

    event = db.query(Event).filter(Event.id == ev_uuid).first()
    if not event:
        raise HTTPException(status_code=404, detail="Akce nenalezena")

    group = db.query(Group).filter(Group.id == gr_uuid, Group.event_id == event.id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Skupina nenalezena")

    is_admin = current_user.is_admin
    is_organizer = any(org.id == current_user.id for org in event.organizers)
    user_reg = db.query(Registration).filter(Registration.event_id == event.id, Registration.user_id == current_user.id).first()
    is_leader = user_reg and group.leader_registration_id == user_reg.id

    if not is_admin and not is_organizer and not is_leader:
        raise HTTPException(
            status_code=403,
            detail={
                "status": 403,
                "code": "FORBIDDEN",
                "title": "Zakázáno",
                "detail": "K této skupině mají přístup pouze vedoucí, pořadatel nebo administrátor",
            },
        )

    return serialize_group_detail(group, event, current_user, db)


@router.delete("/{groupId}/members/{registrationId}", status_code=204)
def remove_group_member(
    eventId: str,
    groupId: str,
    registrationId: str,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
):
    try:
        ev_uuid = uuid.UUID(eventId)
        gr_uuid = uuid.UUID(groupId)
        reg_uuid = uuid.UUID(registrationId)
    except ValueError:
        raise HTTPException(status_code=404, detail="Neplatné ID")

    event = db.query(Event).filter(Event.id == ev_uuid).first()
    if not event:
        raise HTTPException(status_code=404, detail="Akce nenalezena")

    group = db.query(Group).filter(Group.id == gr_uuid, Group.event_id == event.id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Skupina nenalezena")

    is_admin = current_user.is_admin
    is_organizer = any(org.id == current_user.id for org in event.organizers)
    user_reg = db.query(Registration).filter(Registration.event_id == event.id, Registration.user_id == current_user.id).first()
    is_leader = user_reg and group.leader_registration_id == user_reg.id

    if not is_admin and not is_organizer and not is_leader:
        raise HTTPException(
            status_code=403,
            detail={
                "status": 403,
                "code": "FORBIDDEN",
                "title": "Zakázáno",
                "detail": "Nemáte oprávnění odebírat členy ze skupiny",
            },
        )

    target_reg = db.query(Registration).filter(Registration.id == reg_uuid, Registration.event_id == event.id, Registration.group_id == group.id).first()
    if not target_reg:
        raise HTTPException(status_code=404, detail="Člen skupiny nenalezen")

    is_leader_removed = target_reg.id == group.leader_registration_id

    target_reg.group_id = None
    age = calculate_age_at_event(target_reg.birth_date, event.start_date) if target_reg.birth_date and event.start_date else 0
    is_minor = age < 18
    if is_minor:
        target_reg.status = "awaiting_group"

    if is_leader_removed:
        group.leader_registration_id = None
        remaining_members = db.query(Registration).filter(Registration.group_id == group.id).all()
        for member in remaining_members:
            m_age = calculate_age_at_event(member.birth_date, event.start_date) if member.birth_date and event.start_date else 0
            if m_age < 18:
                member.group_id = None
                member.status = "awaiting_group"

    db.commit()

    audit = AuditLog(
        event_id=event.id,
        actor_user_id=current_user.id,
        action="group.member_removed",
        target_type="group",
        target_id=str(group.id),
        details={"groupId": str(group.id), "registrationId": str(target_reg.id), "targetRegistrationId": str(target_reg.id)},
    )
    db.add(audit)
    db.commit()
