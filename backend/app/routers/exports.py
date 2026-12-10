from __future__ import annotations

import csv
import io
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuditLog, Event, Group, Registration, User
from app.routers.auth import get_current_user
from app.routers.registrations import calculate_age_at_event, remove_diacritics

router = APIRouter(prefix="/events/{eventId}", tags=["exports", "audit"])

ALL_COLUMNS_MAP = {
    "code": {"category": "basic", "label": "Identifikační kód"},
    "firstName": {"category": "basic", "label": "Jméno"},
    "lastName": {"category": "basic", "label": "Příjmení"},
    "birthDate": {"category": "basic", "label": "Datum narození"},
    "ageAtEventStart": {"category": "basic", "label": "Věk k začátku akce"},
    "roles": {"category": "basic", "label": "Role"},
    "status": {"category": "basic", "label": "Stav"},
    "groupName": {"category": "basic", "label": "Skupina"},
    "email": {"category": "contact", "label": "E-mail"},
    "phone": {"category": "contact", "label": "Telefon"},
    "healthConditions": {"category": "health", "label": "Zdravotní omezení"},
    "allergies": {"category": "health", "label": "Alergie"},
    "medications": {"category": "health", "label": "Léky"},
    "dietRestrictions": {"category": "diet", "label": "Stravovací omezení"},
    "dietNote": {"category": "diet", "label": "Poznámka ke stravě"},
}


def get_viewer_categories(user: User, event: Event, db: Session) -> list[str]:
    is_admin = user.is_admin
    is_organizer = any(org.id == user.id for org in event.organizers)
    if is_admin or is_organizer:
        return ["basic", "contact", "health", "diet"]

    v_reg = db.query(Registration).filter(Registration.event_id == event.id, Registration.user_id == user.id).first()
    if not v_reg:
        raise HTTPException(status_code=403, detail="Přístup odepřen k exportům")

    viewer_roles = v_reg.roles or []
    if "medic" in viewer_roles:
        return ["basic", "contact", "health"]

    raise HTTPException(status_code=403, detail="Nemáte oprávnění provádět exporty")


@router.get("/exports/columns")
def get_export_columns(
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

    visible_categories = get_viewer_categories(current_user, event, db)

    items = []
    for key, info in ALL_COLUMNS_MAP.items():
        if info["category"] in visible_categories:
            items.append({
                "key": key,
                "category": info["category"],
                "label": info["label"],
            })

    return {"items": items}


@router.post("/exports")
def create_export(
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

    columns = payload.get("columns")
    if not columns or not isinstance(columns, list) or len(columns) == 0:
        raise HTTPException(
            status_code=422,
            detail={
                "status": 422,
                "code": "NO_COLUMNS_SELECTED",
                "title": "Neplatný požadavek",
                "detail": "Musíte vybral alespoň jeden sloupec pro export",
            },
        )

    visible_categories = get_viewer_categories(current_user, event, db)
    for col in columns:
        if col not in ALL_COLUMNS_MAP:
            raise HTTPException(status_code=422, detail=f"Neznámý sloupec: {col}")
        if ALL_COLUMNS_MAP[col]["category"] not in visible_categories:
            raise HTTPException(status_code=403, detail=f"Nemáte oprávnění exportovat sloupec '{col}'")

    filters = payload.get("filters") or {}
    f_roles = filters.get("role")
    f_groupId = filters.get("groupId")
    f_status = filters.get("status")
    f_minor = filters.get("minorWithoutGroup")
    f_q = filters.get("q")

    query = db.query(Registration).filter(Registration.event_id == event.id)
    if f_groupId == "none":
        query = query.filter(Registration.group_id.is_(None))
    elif f_groupId:
        try:
            g_uuid = uuid.UUID(f_groupId)
            query = query.filter(Registration.group_id == g_uuid)
        except ValueError:
            pass

    if f_status:
        query = query.filter(Registration.status == f_status)

    regs = query.all()
    filtered_regs = []
    for r in regs:
        if f_q:
            q_norm = remove_diacritics(f_q).lower()
            fn = remove_diacritics(r.first_name or "").lower()
            ln = remove_diacritics(r.last_name or "").lower()
            email = remove_diacritics(r.email or "").lower()
            code = remove_diacritics(r.code or "").lower()
            full_name = f"{fn} {ln}"
            if not (q_norm in fn or q_norm in ln or q_norm in email or q_norm in code or q_norm in full_name):
                continue
        if f_roles:
            r_roles = r.roles or ["participant"]
            if not any(rol in r_roles for rol in f_roles):
                continue
        if f_minor is True:
            age = calculate_age_at_event(r.birth_date, event.start_date) if r.birth_date else 0
            if not (age < 18 and r.group_id is None):
                continue
        elif f_minor is False:
            age = calculate_age_at_event(r.birth_date, event.start_date) if r.birth_date else 0
            if age < 18 and r.group_id is None:
                continue
        filtered_regs.append(r)

    output = io.StringIO()
    writer = csv.writer(output, delimiter=",", quoting=csv.QUOTE_MINIMAL)
    writer.writerow(columns)

    for r in filtered_regs:
        row_vals = []
        age = calculate_age_at_event(r.birth_date, event.start_date) if r.birth_date and event.start_date else 0
        group_name = r.group.name if r.group else ""
        roles_str = ", ".join(r.roles or ["participant"])

        for col in columns:
            if col == "code":
                val = r.code or ""
            elif col == "firstName":
                val = r.first_name or ""
            elif col == "lastName":
                val = r.last_name or ""
            elif col == "birthDate":
                val = r.birth_date.isoformat() if r.birth_date else ""
            elif col == "ageAtEventStart":
                val = str(age)
            elif col == "roles":
                val = roles_str
            elif col == "status":
                val = r.status or ""
            elif col == "groupName":
                val = group_name
            elif col == "email":
                val = r.email or ""
            elif col == "phone":
                val = r.phone or ""
            elif col == "healthConditions":
                val = r.conditions or ""
            elif col == "allergies":
                val = r.allergies or ""
            elif col == "medications":
                val = r.medications or ""
            elif col == "dietRestrictions":
                val = r.diet_restrictions or ""
            elif col == "dietNote":
                val = r.diet_note or ""
            else:
                val = ""
            row_vals.append(val)
        writer.writerow(row_vals)

    csv_data = "\ufeff" + output.getvalue()
    timestamp = datetime.utcnow().strftime("%Y%m%d-%H%M%ss")
    filename = f"export-{eventId}-{timestamp}.csv"

    audit = AuditLog(
        event_id=event.id,
        actor_user_id=current_user.id,
        action="export.created",
        target_type="export",
        target_id=str(uuid.uuid4()),
        details={
            "columns": columns,
            "filters": filters,
            "rowCount": len(filtered_regs),
        },
    )
    db.add(audit)
    db.commit()

    return Response(
        content=csv_data,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/audit-log")
def get_audit_log(
    eventId: str,
    action: list[str] = Query(None),  # noqa: B008
    actorUserId: str = Query(None),
    targetRegistrationId: str = Query(None),
    from_dt: str = Query(None, alias="from"),
    to_dt: str = Query(None, alias="to"),
    page: int = Query(1, ge=1),
    pageSize: int = Query(20, ge=1, le=200),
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
    if not (is_admin or is_organizer):
        raise HTTPException(status_code=403, detail="Přístup k historii operací mají pouze pořadatelé a administrátoři")

    query = db.query(AuditLog).filter(AuditLog.event_id == event.id)

    if action:
        query = query.filter(AuditLog.action.in_(action))

    if actorUserId:
        try:
            actor_uuid = uuid.UUID(actorUserId)
            query = query.filter(AuditLog.actor_user_id == actor_uuid)
        except ValueError:
            pass

    if targetRegistrationId:
        # Check target_id or details->>'targetRegistrationId' or details->>'registrationId'
        query = query.filter(
            (AuditLog.target_id == targetRegistrationId)
            | (AuditLog.details['targetRegistrationId'].astext == targetRegistrationId)
            | (AuditLog.details['registrationId'].astext == targetRegistrationId)
        )

    if from_dt:
        try:
            dt_from = datetime.fromisoformat(from_dt.replace("Z", "+00:00"))
            query = query.filter(AuditLog.at >= dt_from)
        except ValueError:
            pass

    if to_dt:
        try:
            dt_to = datetime.fromisoformat(to_dt.replace("Z", "+00:00"))
            query = query.filter(AuditLog.at <= dt_to)
        except ValueError:
            pass

    total = query.count()
    query = query.order_by(AuditLog.at.desc(), AuditLog.id.desc())
    offset = (page - 1) * pageSize
    logs = query.offset(offset).limit(pageSize).all()

    items = []
    for log in logs:
        details = log.details or {}
        t_reg_id = details.get("targetRegistrationId") or details.get("registrationId")
        if not t_reg_id and log.target_type == "registration":
            t_reg_id = log.target_id

        items.append({
            "id": str(log.id),
            "eventId": str(log.event_id) if log.event_id else None,
            "at": log.at.isoformat() if log.at else None,
            "actorUserId": str(log.actor_user_id) if log.actor_user_id else None,
            "action": log.action,
            "targetType": log.target_type,
            "targetId": log.target_id,
            "targetRegistrationId": t_reg_id,
            "details": details,
        })

    return {
        "items": items,
        "page": page,
        "pageSize": pageSize,
        "total": total,
    }
