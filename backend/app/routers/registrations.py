from __future__ import annotations

import re
import secrets
import uuid
from datetime import UTC, date, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, text
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuditLog, Event, Group, Registration, User
from app.routers.auth import get_current_user

router = APIRouter(prefix="/events/{eventId}/registrations", tags=["registrations"])

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_REGEX = re.compile(r"^\+?[0-9 ]{9,20}$")


def generate_registration_code(db: Session) -> str:
    for _ in range(100):
        code = "".join(secrets.choice(ALPHABET) for _ in range(8))
        exists = db.query(Registration).filter(Registration.code == code).first()
        if not exists:
            return code
    return "SKAUT001"


def calculate_age_at_event(birth_date: date, event_start_date: date) -> int:
    age = event_start_date.year - birth_date.year
    if (event_start_date.month, event_start_date.day) < (birth_date.month, birth_date.day):
        age -= 1
    return age


def validate_registration_data(data: dict):
    errors = []
    if not isinstance(data, dict):
        raise HTTPException(status_code=422, detail="Missing data object")

    basic = data.get("basic")
    if not basic:
        errors.append({"field": "data.basic", "code": "REQUIRED", "message": "Chybí základní údaje"})
    else:
        fn = basic.get("firstName")
        ln = basic.get("lastName")
        bd = basic.get("birthDate")
        if not fn or not isinstance(fn, str) or len(fn.strip()) == 0:
            errors.append({"field": "data.basic.firstName", "code": "REQUIRED", "message": "Chybí jméno"})
        if not ln or not isinstance(ln, str) or len(ln.strip()) == 0:
            errors.append({"field": "data.basic.lastName", "code": "REQUIRED", "message": "Chybí příjmení"})
        if not bd:
            errors.append({"field": "data.basic.birthDate", "code": "REQUIRED", "message": "Chybí datum narození"})
        else:
            try:
                b_date = datetime.strptime(bd, "%Y-%m-%d").date()
                if b_date > date.today():
                    errors.append({"field": "data.basic.birthDate", "code": "IN_FUTURE", "message": "Datum narození nesmí být v budoucnosti"})
            except ValueError:
                errors.append({"field": "data.basic.birthDate", "code": "INVALID_FORMAT", "message": "Neplatný formát data narození"})

    contact = data.get("contact")
    if not contact:
        errors.append({"field": "data.contact", "code": "REQUIRED", "message": "Chybí kontaktní údaje"})
    else:
        email = contact.get("email")
        phone = contact.get("phone")
        if not email or not isinstance(email, str) or not EMAIL_REGEX.match(email):
            errors.append({"field": "data.contact.email", "code": "INVALID_FORMAT", "message": "Neplatný formát e-mailu"})
        if not phone or not isinstance(phone, str) or not PHONE_REGEX.match(phone):
            errors.append({"field": "data.contact.phone", "code": "INVALID_FORMAT", "message": "Neplatný formát telefonu"})

    if errors:
        raise HTTPException(
            status_code=422,
            detail={
                "type": "about:blank",
                "status": 422,
                "code": "VALIDATION_ERROR",
                "title": "Neplatný vstup",
                "detail": "Validace vstupních dat selhala",
                "errors": errors,
            },
        )


def validate_registration_patch_data(data: dict):
    errors = []
    if not isinstance(data, dict):
        raise HTTPException(status_code=422, detail="Missing data object")

    if "basic" in data and data["basic"] is not None:
        basic = data["basic"]
        if "firstName" in basic:
            fn = basic["firstName"]
            if not fn or not isinstance(fn, str) or len(fn.strip()) == 0:
                errors.append({"field": "data.basic.firstName", "code": "REQUIRED", "message": "Chybí jméno"})
            elif len(fn) > 100:
                errors.append({"field": "data.basic.firstName", "code": "TOO_LONG", "message": "Jméno je příliš dlouhé"})
        if "lastName" in basic:
            ln = basic["lastName"]
            if not ln or not isinstance(ln, str) or len(ln.strip()) == 0:
                errors.append({"field": "data.basic.lastName", "code": "REQUIRED", "message": "Chybí příjmení"})
            elif len(ln) > 100:
                errors.append({"field": "data.basic.lastName", "code": "TOO_LONG", "message": "Příjmení je příliš dlouhé"})
        if "birthDate" in basic:
            bd = basic["birthDate"]
            if not bd:
                errors.append({"field": "data.basic.birthDate", "code": "REQUIRED", "message": "Chybí datum narození"})
            else:
                try:
                    b_date = datetime.strptime(bd, "%Y-%m-%d").date()
                    if b_date > date.today():
                        errors.append({"field": "data.basic.birthDate", "code": "IN_FUTURE", "message": "Datum narození nesmí být v budoucnosti"})
                except ValueError:
                    errors.append({"field": "data.basic.birthDate", "code": "INVALID_FORMAT", "message": "Neplatný formát data narození"})

    if "contact" in data and data["contact"] is not None:
        contact = data["contact"]
        if "email" in contact:
            email = contact["email"]
            if not email or not isinstance(email, str) or not EMAIL_REGEX.match(email):
                errors.append({"field": "data.contact.email", "code": "INVALID_FORMAT", "message": "Neplatný formát e-mailu"})
        if "phone" in contact:
            phone = contact["phone"]
            if not phone or not isinstance(phone, str) or not PHONE_REGEX.match(phone):
                errors.append({"field": "data.contact.phone", "code": "INVALID_FORMAT", "message": "Neplatný formát telefonu"})

    if errors:
        raise HTTPException(
            status_code=422,
            detail={
                "type": "about:blank",
                "status": 422,
                "code": "VALIDATION_ERROR",
                "title": "Neplatný vstup",
                "detail": "Validace vstupních dat selhala",
                "errors": errors,
            },
        )


def serialize_registration(reg: Registration, viewer: User, event: Event, db: Session) -> dict:
    is_owner = viewer and reg.user_id == viewer.id
    is_admin = viewer and viewer.is_admin
    is_organizer = viewer and any(org.id == viewer.id for org in event.organizers)

    viewer_roles = []
    if viewer:
        v_reg = db.query(Registration).filter(Registration.event_id == event.id, Registration.user_id == viewer.id).first()
        if v_reg and v_reg.roles:
            viewer_roles = v_reg.roles

    has_medic_role = "medic" in viewer_roles

    if is_owner or is_admin or is_organizer:
        visible_categories = ["basic", "contact", "health", "diet"]
    elif has_medic_role:
        visible_categories = ["basic", "contact", "health"]
    else:
        visible_categories = ["basic"]

    age = calculate_age_at_event(reg.birth_date, event.start_date) if reg.birth_date and event.start_date else 0
    is_minor = age < 18

    data_output = {}
    if "basic" in visible_categories:
        data_output["basic"] = {
            "firstName": reg.first_name,
            "lastName": reg.last_name,
            "birthDate": reg.birth_date.isoformat() if reg.birth_date else None,
        }
    if "contact" in visible_categories:
        data_output["contact"] = {
            "email": reg.email,
            "phone": reg.phone,
        }
    if "health" in visible_categories:
        data_output["health"] = {
            "conditions": reg.conditions,
            "allergies": reg.allergies,
            "medications": reg.medications,
        }
    if "diet" in visible_categories:
        restr = reg.diet_restrictions.split(",") if reg.diet_restrictions else []
        data_output["diet"] = {
            "restrictions": [r.strip() for r in restr if r.strip()],
            "note": reg.diet_note,
        }

    blocking_reasons = []
    if is_minor and not reg.group_id and reg.status == "awaiting_group":
        blocking_reasons = ["MINOR_REQUIRES_GROUP"]

    return {
        "id": str(reg.id),
        "eventId": str(reg.event_id),
        "userId": str(reg.user_id),
        "code": reg.code,
        "roles": reg.roles or ["participant"],
        "status": reg.status,
        "blockingReasons": blocking_reasons,
        "groupId": str(reg.group_id) if reg.group_id else None,
        "ageAtEventStart": age,
        "isMinor": is_minor,
        "visibleCategories": visible_categories,
        "data": data_output,
        "createdAt": reg.created_at.isoformat() if reg.created_at else None,
        "updatedAt": reg.updated_at.isoformat() if reg.updated_at else None,
    }

def serialize_registration_list_item(reg: Registration, viewer: User, event: Event, db: Session) -> dict:
    base = serialize_registration(reg, viewer, event, db)
    base["groupName"] = reg.group.name if reg.group else None
    return base


@router.get("")
def list_registrations(
    eventId: str,
    role: list[str] = Query(None),
    groupId: str = Query(None),
    status: str = Query(None),
    minorWithoutGroup: bool = Query(None),
    q: str = Query(None),
    sort: str = Query("lastName"),
    page: int = Query(1, ge=1),
    pageSize: int = Query(20, ge=1, le=200),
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

    is_admin = current_user.is_admin
    is_organizer = any(org.id == current_user.id for org in event.organizers)
    v_reg = db.query(Registration).filter(Registration.event_id == event.id, Registration.user_id == current_user.id).first()
    viewer_roles = v_reg.roles if v_reg and v_reg.roles else []
    has_medic = "medic" in viewer_roles

    if not (is_admin or is_organizer or has_medic):
        raise HTTPException(status_code=403, detail="Přístup odepřen k přehledu registrací")

    query = db.query(Registration).filter(Registration.event_id == event.id)

    if groupId == "none":
        query = query.filter(Registration.group_id.is_(None))
    elif groupId:
        try:
            g_uuid = uuid.UUID(groupId)
            query = query.filter(Registration.group_id == g_uuid)
        except ValueError:
            pass

    if status:
        query = query.filter(Registration.status == status)

    if q:
        search_filter = or_(
            Registration.first_name.ilike(f"%{q}%"),
            Registration.last_name.ilike(f"%{q}%"),
            Registration.email.ilike(f"%{q}%"),
            Registration.code.ilike(f"%{q}%"),
        )
        query = query.filter(search_filter)

    regs = query.all()

    filtered = []
    for r in regs:
        if role:
            r_roles = r.roles or ["participant"]
            if not any(rol in r_roles for rol in role):
                continue
        if minorWithoutGroup is True:
            age = calculate_age_at_event(r.birth_date, event.start_date) if r.birth_date else 0
            is_min = age < 18
            if not (is_min and r.group_id is None):
                continue
        elif minorWithoutGroup is False:
            age = calculate_age_at_event(r.birth_date, event.start_date) if r.birth_date else 0
            is_min = age < 18
            if is_min and r.group_id is None:
                continue
        filtered.append(r)

    if sort == "lastName":
        filtered.sort(key=lambda x: (x.last_name or "", x.first_name or ""))
    elif sort == "-lastName":
        filtered.sort(key=lambda x: (x.last_name or "", x.first_name or ""), reverse=True)
    elif sort == "createdAt":
        filtered.sort(key=lambda x: x.created_at)
    elif sort == "-createdAt":
        filtered.sort(key=lambda x: x.created_at, reverse=True)

    total = len(filtered)
    start_idx = (page - 1) * pageSize
    end_idx = start_idx + pageSize
    page_items = filtered[start_idx:end_idx]

    items = [serialize_registration_list_item(reg, current_user, event, db) for reg in page_items]

    return {
        "page": page,
        "pageSize": pageSize,
        "total": total,
        "items": items,
    }


@router.get("/me")
def get_my_registration(
    eventId: str,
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

    reg = db.query(Registration).filter(Registration.event_id == event.id, Registration.user_id == current_user.id).first()
    if not reg:
        raise HTTPException(status_code=404, detail="Registrace nenalezena")

    return serialize_registration(reg, current_user, event, db)


@router.patch("/me")
def patch_my_registration(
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

    reg = db.query(Registration).filter(Registration.event_id == event.id, Registration.user_id == current_user.id).first()
    if not reg:
        raise HTTPException(status_code=404, detail="Registrace nenalezena")

    now = datetime.now(UTC).replace(tzinfo=None)
    if now > event.registration_closes_at:
        raise HTTPException(
            status_code=409,
            detail={
                "status": 409,
                "code": "REGISTRATION_CLOSED",
                "title": "Registrace uzavřena",
                "detail": "Registrace je uzavřena, údaje nelze měnit",
            },
        )

    data = payload.get("data", {})
    validate_registration_patch_data(data)

    lead_group = db.query(Group).filter(Group.leader_registration_id == reg.id).first()
    if lead_group and "basic" in data and "birthDate" in data["basic"]:
        try:
            new_bd = datetime.strptime(data["basic"]["birthDate"], "%Y-%m-%d").date()
            new_age = calculate_age_at_event(new_bd, event.start_date)
            if new_age < 18:
                member_count = db.query(Registration).filter(Registration.group_id == lead_group.id).count()
                if member_count > 0:
                    raise HTTPException(
                        status_code=409,
                        detail={
                            "status": 409,
                            "code": "LEADER_MUST_BE_ADULT",
                            "title": "Neplatný věk vedoucího",
                            "detail": "Vedoucí nemůže být nezletilý, dokud má skupina členy",
                        },
                    )
        except ValueError:
            pass

    changed_fields = []

    if "basic" in data:
        basic = data["basic"]
        if "firstName" in basic:
            reg.first_name = basic["firstName"]
            changed_fields.append("firstName")
        if "lastName" in basic:
            reg.last_name = basic["lastName"]
            changed_fields.append("lastName")
        if "birthDate" in basic:
            try:
                reg.birth_date = datetime.strptime(basic["birthDate"], "%Y-%m-%d").date()
                changed_fields.append("birthDate")
            except ValueError:
                pass

    if "contact" in data:
        contact = data["contact"]
        if "email" in contact:
            reg.email = contact["email"]
            changed_fields.append("email")
        if "phone" in contact:
            reg.phone = contact["phone"]
            changed_fields.append("phone")

    if "health" in data:
        health = data["health"]
        if "conditions" in health:
            reg.conditions = health["conditions"]
            changed_fields.append("conditions")
        if "allergies" in health:
            reg.allergies = health["allergies"]
            changed_fields.append("allergies")
        if "medications" in health:
            reg.medications = health["medications"]
            changed_fields.append("medications")

    if "diet" in data:
        diet = data["diet"]
        if "restrictions" in diet:
            restrs = diet["restrictions"]
            reg.diet_restrictions = ",".join(restrs) if isinstance(restrs, list) else None
            changed_fields.append("diet_restrictions")
        if "note" in diet:
            reg.diet_note = diet["note"]
            changed_fields.append("diet_note")

    db.commit()
    db.refresh(reg)

    if changed_fields:
        audit = AuditLog(
            event_id=event.id,
            actor_user_id=current_user.id,
            action="registration.updated",
            target_type="registration",
            target_id=str(reg.id),
            details={"changedFields": changed_fields},
        )
        db.add(audit)
        db.commit()

    return serialize_registration(reg, current_user, event, db)


@router.get("/{registrationId}")
def get_registration_detail(
    eventId: str,
    registrationId: str,
    categories: list[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        ev_uuid = uuid.UUID(eventId)
        reg_uuid = uuid.UUID(registrationId)
    except ValueError:
        raise HTTPException(status_code=404, detail="Neplatné ID")

    event = db.query(Event).filter(Event.id == ev_uuid).first()
    if not event:
        raise HTTPException(status_code=404, detail="Akce nenalezena")

    reg = db.query(Registration).filter(Registration.id == reg_uuid, Registration.event_id == event.id).first()
    if not reg:
        raise HTTPException(status_code=404, detail="Registrace nenalezena")

    is_owner = reg.user_id == current_user.id
    is_admin = current_user.is_admin
    is_organizer = any(org.id == current_user.id for org in event.organizers)
    
    v_reg = db.query(Registration).filter(Registration.event_id == event.id, Registration.user_id == current_user.id).first()
    viewer_roles = v_reg.roles if v_reg and v_reg.roles else []
    has_medic = "medic" in viewer_roles

    is_group_leader_of_reg = False
    if reg.group_id:
        group = db.query(Group).filter(Group.id == reg.group_id).first()
        if group and group.leader_registration_id:
            leader_reg = db.query(Registration).filter(Registration.id == group.leader_registration_id).first()
            if leader_reg and leader_reg.user_id == current_user.id:
                is_group_leader_of_reg = True

    can_view = is_owner or is_admin or is_organizer or has_medic or is_group_leader_of_reg
    if not can_view:
        raise HTTPException(status_code=403, detail="Přístup odepřen k této registraci")

    if is_owner or is_admin or is_organizer or is_group_leader_of_reg:
        allowed_categories = ["basic", "contact", "health", "diet"]
    elif has_medic:
        allowed_categories = ["basic", "contact", "health"]
    else:
        allowed_categories = ["basic"]

    if categories:
        for cat in categories:
            if cat not in allowed_categories:
                raise HTTPException(status_code=403, detail=f"Kategorie '{cat}' není povolena pro Vaši roli")

    serialized = serialize_registration(reg, current_user, event, db)
    if categories:
        filtered_categories = [c for c in serialized["visibleCategories"] if c in categories]
        serialized["visibleCategories"] = filtered_categories
        filtered_data = {k: v for k, v in serialized["data"].items() if k in filtered_categories}
        serialized["data"] = filtered_data

    return serialized


@router.put("/{registrationId}/roles")
def update_registration_roles(
    eventId: str,
    registrationId: str,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        ev_uuid = uuid.UUID(eventId)
        reg_uuid = uuid.UUID(registrationId)
    except ValueError:
        raise HTTPException(status_code=404, detail="Neplatné ID")

    event = db.query(Event).filter(Event.id == ev_uuid).first()
    if not event:
        raise HTTPException(status_code=404, detail="Akce nenalezena")

    is_admin = current_user.is_admin
    is_organizer = any(org.id == current_user.id for org in event.organizers)
    if not (is_admin or is_organizer):
        raise HTTPException(status_code=403, detail="Pouze pořadatel nebo administrátor může měnit role")

    reg = db.query(Registration).filter(Registration.id == reg_uuid, Registration.event_id == event.id).first()
    if not reg:
        raise HTTPException(status_code=404, detail="Registrace nenalezena")

    new_roles = payload.get("roles")
    if not isinstance(new_roles, list) or len(new_roles) == 0:
        raise HTTPException(status_code=422, detail="Roles musí být neprázdný seznam")

    valid_roles = ["participant", "group_leader", "medic", "program_team", "organizer"]
    for r in new_roles:
        if r not in valid_roles:
            raise HTTPException(status_code=422, detail=f"Neplatná role: {r}")

    if "group_leader" in new_roles:
        age = calculate_age_at_event(reg.birth_date, event.start_date) if reg.birth_date else 0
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

    old_roles = reg.roles or ["participant"]
    reg.roles = new_roles
    db.commit()
    db.refresh(reg)

    audit = AuditLog(
        event_id=event.id,
        actor_user_id=current_user.id,
        action="registration.roles_updated",
        target_type="registration",
        target_id=str(reg.id),
        details={"oldRoles": old_roles, "newRoles": new_roles},
    )
    db.add(audit)
    db.commit()

    return serialize_registration(reg, current_user, event, db)



@router.post("", status_code=201)
def create_registration(
    eventId: str,
    payload: dict,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
):
    try:
        ev_uuid = uuid.UUID(eventId)
    except ValueError:
        raise HTTPException(status_code=404, detail="Neplatné ID akce")

    db.execute(text("LOCK TABLE registrations IN EXCLUSIVE MODE"))

    event = db.query(Event).filter(Event.id == ev_uuid).first()
    if not event:
        raise HTTPException(status_code=404, detail="Akce nenalezena")

    role = payload.get("role", "participant")
    group_code = payload.get("groupCode")
    data = payload.get("data", {})

    validate_registration_data(data)

    if role not in ["participant", "group_leader"]:
        raise HTTPException(
            status_code=409,
            detail={
                "status": 409,
                "code": "VALIDATION_ERROR",
                "title": "Neplatná role",
                "detail": "Nepodporovaná role",
            },
        )

    now = datetime.now(UTC).replace(tzinfo=None)
    if now < event.registration_opens_at or now > event.registration_closes_at:
        raise HTTPException(
            status_code=409,
            detail={
                "status": 409,
                "code": "REGISTRATION_CLOSED",
                "title": "Registrace uzavřena",
                "detail": "Registrace na tuto akci není otevřena",
            },
        )

    open_roles = event.open_roles or ["participant", "group_leader"]
    if role not in open_roles:
        raise HTTPException(
            status_code=409,
            detail={
                "status": 409,
                "code": "ROLE_NOT_OPEN",
                "title": "Role uzavřena",
                "detail": "Zvolená role není pro tuto akci otevřena",
            },
        )

    existing = db.query(Registration).filter(Registration.event_id == event.id, Registration.user_id == current_user.id).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail={
                "status": 409,
                "code": "ALREADY_REGISTERED",
                "title": "Již registrován",
                "detail": "Uživatel již má registraci na tuto akci",
                "existingRegistrationId": str(existing.id),
            },
        )

    basic = data.get("basic", {})
    birth_date = datetime.strptime(basic.get("birthDate"), "%Y-%m-%d").date()
    age = calculate_age_at_event(birth_date, event.start_date)
    is_minor = age < 18

    if role == "group_leader" and is_minor:
        raise HTTPException(
            status_code=409,
            detail={
                "status": 409,
                "code": "LEADER_MUST_BE_ADULT",
                "title": "Neplatný vedoucí",
                "detail": "Vedoucí skupiny musí být plnoletý",
            },
        )

    group = None
    if group_code:
        group = db.query(Group).filter(Group.event_id == event.id, Group.join_code == group_code).first()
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
                    "detail": "Skupina nemá plnoletého vedoucího",
                },
            )
        if event.max_group_size and len(group.members) >= event.max_group_size:
            raise HTTPException(
                status_code=409,
                detail={
                    "status": 409,
                    "code": "GROUP_FULL",
                    "title": "Skupina plná",
                    "detail": "Skupina dosáhla maximální kapacity",
                },
            )

    if event.capacity is not None:
        current_reg_count = db.query(Registration).filter(Registration.event_id == event.id).count()
        if current_reg_count >= event.capacity:
            raise HTTPException(
                status_code=409,
                detail={
                    "status": 409,
                    "code": "EVENT_FULL",
                    "title": "Kapacita naplněna",
                    "detail": "Kapacita akce je naplněna",
                },
            )

    status_val = "completed"
    if is_minor and not group_code:
        status_val = "awaiting_group"

    code = generate_registration_code(db)

    contact = data.get("contact", {})
    health = data.get("health", {})
    diet = data.get("diet", {})
    diet_restrictions_list = diet.get("restrictions", [])
    diet_restrictions_str = ",".join(diet_restrictions_list) if isinstance(diet_restrictions_list, list) else None

    registration = Registration(
        event_id=event.id,
        user_id=current_user.id,
        code=code,
        roles=[role],
        status=status_val,
        group_id=group.id if group else None,
        first_name=basic.get("firstName"),
        last_name=basic.get("lastName"),
        birth_date=birth_date,
        email=contact.get("email"),
        phone=contact.get("phone"),
        conditions=health.get("conditions"),
        allergies=health.get("allergies"),
        medications=health.get("medications"),
        diet_restrictions=diet_restrictions_str,
        diet_note=diet.get("note"),
    )

    db.add(registration)
    db.commit()
    db.refresh(registration)

    audit = AuditLog(
        event_id=event.id,
        actor_user_id=current_user.id,
        action="registration.created",
        target_type="registration",
        target_id=str(registration.id),
        details={"status": registration.status, "roles": registration.roles},
    )
    db.add(audit)
    db.commit()

    return serialize_registration(registration, current_user, event, db)


@router.get("/me")
def get_my_registration(
    eventId: str,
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

    reg = db.query(Registration).filter(Registration.event_id == event.id, Registration.user_id == current_user.id).first()
    if not reg:
        raise HTTPException(status_code=404, detail="Registrace nenalezena")

    return serialize_registration(reg, current_user, event, db)


@router.patch("/me")
def patch_my_registration(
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

    reg = db.query(Registration).filter(Registration.event_id == event.id, Registration.user_id == current_user.id).first()
    if not reg:
        raise HTTPException(status_code=404, detail="Registrace nenalezena")

    now = datetime.now(UTC).replace(tzinfo=None)
    if now > event.registration_closes_at:
        raise HTTPException(
            status_code=409,
            detail={
                "status": 409,
                "code": "REGISTRATION_CLOSED",
                "title": "Registrace uzavřena",
                "detail": "Registrace je uzavřena, údaje nelze měnit",
            },
        )

    data = payload.get("data", {})
    validate_registration_patch_data(data)

    lead_group = db.query(Group).filter(Group.leader_registration_id == reg.id).first()
    if lead_group and "basic" in data and "birthDate" in data["basic"]:
        try:
            new_bd = datetime.strptime(data["basic"]["birthDate"], "%Y-%m-%d").date()
            new_age = calculate_age_at_event(new_bd, event.start_date)
            if new_age < 18:
                member_count = db.query(Registration).filter(Registration.group_id == lead_group.id).count()
                if member_count > 0:
                    raise HTTPException(
                        status_code=409,
                        detail={
                            "status": 409,
                            "code": "LEADER_MUST_BE_ADULT",
                            "title": "Neplatný věk vedoucího",
                            "detail": "Vedoucí nemůže být nezletilý, dokud má skupina členy",
                        },
                    )
        except ValueError:
            pass

    changed_fields = []

    if "basic" in data:
        basic = data["basic"]
        if "firstName" in basic:
            reg.first_name = basic["firstName"]
            changed_fields.append("firstName")
        if "lastName" in basic:
            reg.last_name = basic["lastName"]
            changed_fields.append("lastName")
        if "birthDate" in basic:
            try:
                reg.birth_date = datetime.strptime(basic["birthDate"], "%Y-%m-%d").date()
                changed_fields.append("birthDate")
            except ValueError:
                pass

    if "contact" in data:
        contact = data["contact"]
        if "email" in contact:
            reg.email = contact["email"]
            changed_fields.append("email")
        if "phone" in contact:
            reg.phone = contact["phone"]
            changed_fields.append("phone")

    if "health" in data:
        health = data["health"]
        if "conditions" in health:
            reg.conditions = health["conditions"]
            changed_fields.append("conditions")
        if "allergies" in health:
            reg.allergies = health["allergies"]
            changed_fields.append("allergies")
        if "medications" in health:
            reg.medications = health["medications"]
            changed_fields.append("medications")

    if "diet" in data:
        diet = data["diet"]
        if "restrictions" in diet:
            restrs = diet["restrictions"]
            reg.diet_restrictions = ",".join(restrs) if isinstance(restrs, list) else None
            changed_fields.append("diet_restrictions")
        if "note" in diet:
            reg.diet_note = diet["note"]
            changed_fields.append("diet_note")

    db.commit()
    db.refresh(reg)

    if changed_fields:
        audit = AuditLog(
            event_id=event.id,
            actor_user_id=current_user.id,
            action="registration.updated",
            target_type="registration",
            target_id=str(reg.id),
            details={"changedFields": changed_fields},
        )
        db.add(audit)
        db.commit()

    return serialize_registration(reg, current_user, event, db)
