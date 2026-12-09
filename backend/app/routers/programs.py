from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuditLog, Event, Program, ProgramSignup, Registration, User
from app.routers.auth import get_current_user, get_optional_current_user

router = APIRouter(prefix="/events/{eventId}/programs", tags=["programs"])


def get_event_or_404(event_id: str, db: Session) -> Event:
    try:
        ev_uuid = uuid.UUID(event_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Neplatné ID akce")
    event = db.query(Event).filter(Event.id == ev_uuid).first()
    if not event:
        raise HTTPException(status_code=404, detail="Akce nenalezena")
    return event


def check_program_manager(user: User, event: Event, db: Session) -> bool:
    if user.is_admin:
        return True
    if any(org.id == user.id for org in event.organizers):
        return True
    reg = db.query(Registration).filter(Registration.event_id == event.id, Registration.user_id == user.id).first()
    if reg and any(r in (reg.roles or []) for r in ["program_team", "organizer"]):
        return True
    return False


def check_organizer_or_admin(user: User, event: Event, db: Session) -> bool:
    if user.is_admin:
        return True
    if any(org.id == user.id for org in event.organizers):
        return True
    return False


def serialize_program(program: Program, current_user: User | None = None, db: Session | None = None) -> dict:
    signed_up_count = len(program.signups) if program.signups else 0
    free_spots = max(0, program.capacity - signed_up_count)
    fill_rate = round(signed_up_count / program.capacity, 2) if program.capacity > 0 else 0.0

    data = {
        "id": str(program.id),
        "eventId": str(program.event_id),
        "name": program.name,
        "description": program.description,
        "startsAt": program.starts_at.isoformat() if program.starts_at else None,
        "endsAt": program.ends_at.isoformat() if program.ends_at else None,
        "location": program.location,
        "capacity": program.capacity,
        "availableForRoles": program.available_for_roles or [],
        "signedUpCount": signed_up_count,
        "freeSpots": free_spots,
        "fillRate": fill_rate,
    }

    if current_user and db:
        reg = db.query(Registration).filter(Registration.event_id == program.event_id, Registration.user_id == current_user.id).first()
        if reg:
            is_signed_up = db.query(ProgramSignup).filter(
                ProgramSignup.program_id == program.id,
                ProgramSignup.registration_id == reg.id
            ).first() is not None
            data["isSignedUp"] = is_signed_up

    return data


@router.get("")
def list_programs(
    eventId: str,
    from_time: datetime | None = Query(None, alias="from"),
    to_time: datetime | None = Query(None, alias="to"),
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User | None = Depends(get_optional_current_user),  # noqa: B008
):
    event = get_event_or_404(eventId, db)
    query = db.query(Program).filter(Program.event_id == event.id)

    if from_time:
        query = query.filter(Program.ends_at >= from_time)
    if to_time:
        query = query.filter(Program.starts_at <= to_time)

    programs = query.order_by(Program.starts_at.asc()).all()
    items = [serialize_program(p, current_user, db) for p in programs]
    return {"items": items}


@router.post("", status_code=201)
def create_program(
    eventId: str,
    payload: dict,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
):
    event = get_event_or_404(eventId, db)
    if not check_program_manager(current_user, event, db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Pouze člen týmu programu nebo pořadatel může vytvářet programy",
        )

    name = payload.get("name")
    description = payload.get("description")
    starts_at_str = payload.get("startsAt")
    ends_at_str = payload.get("endsAt")
    location = payload.get("location")
    capacity = payload.get("capacity")
    available_for_roles = payload.get("availableForRoles", ["participant"])

    if not name or not starts_at_str or not ends_at_str or not location or capacity is None:
        raise HTTPException(status_code=422, detail="Chybí povinná pole programu")

    if capacity < 1:
        raise HTTPException(status_code=422, detail="Kapacita musí být alespoň 1")

    try:
        starts_at = datetime.fromisoformat(starts_at_str)
        ends_at = datetime.fromisoformat(ends_at_str)
    except ValueError:
        raise HTTPException(status_code=422, detail="Neplatný formát data a času")

    if ends_at <= starts_at:
        raise HTTPException(status_code=422, detail="Konec programu musí být po jeho začátku")

    program = Program(
        event_id=event.id,
        name=name,
        description=description,
        starts_at=starts_at,
        ends_at=ends_at,
        location=location,
        capacity=capacity,
        available_for_roles=available_for_roles,
    )
    db.add(program)
    db.commit()
    db.refresh(program)

    return serialize_program(program, current_user, db)


@router.get("/occupancy")
def get_programs_occupancy(
    eventId: str,
    sort: str = Query("startsAt", pattern="^(startsAt|-startsAt|fillRate|-fillRate)$"),
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
):
    event = get_event_or_404(eventId, db)
    if not check_program_manager(current_user, event, db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Nemáte oprávnění zobrazit přehled obsazenosti",
        )

    programs = db.query(Program).filter(Program.event_id == event.id).all()

    items = []
    total_capacity = 0
    total_signed_up = 0

    for p in programs:
        signed_up_count = len(p.signups) if p.signups else 0
        free_spots = max(0, p.capacity - signed_up_count)
        fill_rate = round(signed_up_count / p.capacity, 2) if p.capacity > 0 else 0.0

        total_capacity += p.capacity
        total_signed_up += signed_up_count

        items.append({
            "programId": str(p.id),
            "name": p.name,
            "startsAt": p.starts_at.isoformat() if p.starts_at else None,
            "endsAt": p.ends_at.isoformat() if p.ends_at else None,
            "location": p.location,
            "capacity": p.capacity,
            "signedUpCount": signed_up_count,
            "freeSpots": free_spots,
            "fillRate": fill_rate,
        })

    if sort == "startsAt":
        items.sort(key=lambda x: x["startsAt"] or "")
    elif sort == "-startsAt":
        items.sort(key=lambda x: x["startsAt"] or "", reverse=True)
    elif sort == "fillRate":
        items.sort(key=lambda x: (x["fillRate"], x["startsAt"] or ""))
    elif sort == "-fillRate":
        items.sort(key=lambda x: (x["fillRate"], x["startsAt"] or ""), reverse=True)

    return {
        "items": items,
        "totals": {
            "programCount": len(programs),
            "capacity": total_capacity,
            "signedUpCount": total_signed_up,
        },
    }


@router.get("/{programId}")
def get_program_detail(
    eventId: str,
    programId: str,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User | None = Depends(get_optional_current_user),  # noqa: B008
):
    event = get_event_or_404(eventId, db)
    try:
        prog_uuid = uuid.UUID(programId)
    except ValueError:
        raise HTTPException(status_code=404, detail="Neplatné ID programu")

    program = db.query(Program).filter(Program.id == prog_uuid, Program.event_id == event.id).first()
    if not program:
        raise HTTPException(status_code=404, detail="Program nenalezen")

    return serialize_program(program, current_user, db)


@router.patch("/{programId}")
def patch_program(
    eventId: str,
    programId: str,
    payload: dict,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
):
    event = get_event_or_404(eventId, db)
    if not check_program_manager(current_user, event, db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Nemáte oprávnění upravovat program",
        )

    try:
        prog_uuid = uuid.UUID(programId)
    except ValueError:
        raise HTTPException(status_code=404, detail="Neplatné ID programu")

    program = db.query(Program).filter(Program.id == prog_uuid, Program.event_id == event.id).first()
    if not program:
        raise HTTPException(status_code=404, detail="Program nenalezen")

    current_signed_up = len(program.signups) if program.signups else 0

    if "capacity" in payload:
        new_capacity = payload["capacity"]
        if new_capacity is not None:
            if new_capacity < 1:
                raise HTTPException(status_code=422, detail="Kapacita musí být alespoň 1")
            if new_capacity < current_signed_up:
                raise HTTPException(
                    status_code=409,
                    detail={
                        "status": 409,
                        "code": "CAPACITY_BELOW_SIGNUPS",
                        "title": "Neplatná kapacita",
                        "detail": "Kapacitu nelze snížit pod aktuální počet přihlášených",
                    },
                )
            program.capacity = new_capacity

    starts_at = program.starts_at
    ends_at = program.ends_at

    if "startsAt" in payload and payload["startsAt"]:
        try:
            starts_at = datetime.fromisoformat(payload["startsAt"])
        except ValueError:
            raise HTTPException(status_code=422, detail="Neplatný formát startsAt")
    if "endsAt" in payload and payload["endsAt"]:
        try:
            ends_at = datetime.fromisoformat(payload["endsAt"])
        except ValueError:
            raise HTTPException(status_code=422, detail="Neplatný formát endsAt")

    if ends_at <= starts_at:
        raise HTTPException(status_code=422, detail="Konec programu musí být po jeho začátku")

    if "name" in payload:
        program.name = payload["name"]
    if "description" in payload:
        program.description = payload["description"]
    if "location" in payload:
        program.location = payload["location"]
    if "availableForRoles" in payload:
        program.available_for_roles = payload["availableForRoles"]

    program.starts_at = starts_at
    program.ends_at = ends_at

    db.commit()
    db.refresh(program)

    return serialize_program(program, current_user, db)


@router.delete("/{programId}", status_code=204)
def delete_program(
    eventId: str,
    programId: str,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
):
    event = get_event_or_404(eventId, db)
    if not check_organizer_or_admin(current_user, event, db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Smazat program může jen pořadatel nebo administrátor",
        )

    try:
        prog_uuid = uuid.UUID(programId)
    except ValueError:
        raise HTTPException(status_code=404, detail="Neplatné ID programu")

    program = db.query(Program).filter(Program.id == prog_uuid, Program.event_id == event.id).first()
    if not program:
        raise HTTPException(status_code=404, detail="Program nenalezen")

    db.delete(program)
    db.commit()
    return None


@router.post("/{programId}/signups", status_code=201)
def signup_program(
    eventId: str,
    programId: str,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
):
    event = get_event_or_404(eventId, db)

    try:
        prog_uuid = uuid.UUID(programId)
    except ValueError:
        raise HTTPException(status_code=404, detail="Neplatné ID programu")

    # 1. Check registration exists
    reg = db.query(Registration).filter(Registration.event_id == event.id, Registration.user_id == current_user.id).first()
    if not reg:
        raise HTTPException(
            status_code=404,
            detail={
                "status": 404,
                "code": "NOT_FOUND",
                "title": "Nenalezeno",
                "detail": "Pro tuto akci nemáte vytvořenu registraci",
            },
        )

    # 2. Check registration completed
    if reg.status != "completed":
        raise HTTPException(
            status_code=409,
            detail={
                "status": 409,
                "code": "REGISTRATION_NOT_COMPLETED",
                "title": "Registrace není dokončena",
                "detail": "Pro přihlášení na program musíte mít dokončenou registraci",
            },
        )

    # 3. Check program selection window
    now = datetime.utcnow()
    if now < event.program_selection_opens_at or now > event.program_selection_closes_at:
        raise HTTPException(
            status_code=409,
            detail={
                "status": 409,
                "code": "PROGRAM_SELECTION_CLOSED",
                "title": "Výběr programů je uzavřen",
                "detail": "Výběr programů není v tomto čase otevřen",
            },
        )

    # Use row-level locking on program with with_for_update() to prevent race conditions & oversubscription (US-F7.4)
    program = db.query(Program).filter(Program.id == prog_uuid, Program.event_id == event.id).with_for_update().first()
    if not program:
        raise HTTPException(status_code=404, detail="Program nenalezen")

    # 4. Check available for roles
    if program.available_for_roles and len(program.available_for_roles) > 0:
        user_roles = reg.roles or ["participant"]
        if not any(r in program.available_for_roles for r in user_roles):
            raise HTTPException(
                status_code=409,
                detail={
                    "status": 409,
                    "code": "PROGRAM_NOT_AVAILABLE_FOR_ROLE",
                    "title": "Program není dostupný pro vaši roli",
                    "detail": "Program není určen pro vaše role",
                },
            )

    # 5. Check already signed up
    existing_signup = db.query(ProgramSignup).filter(
        ProgramSignup.program_id == program.id,
        ProgramSignup.registration_id == reg.id
    ).first()
    if existing_signup:
        raise HTTPException(
            status_code=409,
            detail={
                "status": 409,
                "code": "ALREADY_SIGNED_UP",
                "title": "Již přihlášen",
                "detail": "Na tento program jste již přihlášen/a",
            },
        )

    # 6. Check time overlap with other signed-up programs
    user_signups = db.query(ProgramSignup).filter(ProgramSignup.registration_id == reg.id).all()
    for s in user_signups:
        p_other = s.program
        if p_other.id == program.id:
            continue
        # Overlap condition: starts_at < other.ends_at and other.starts_at < ends_at
        if program.starts_at < p_other.ends_at and p_other.starts_at < program.ends_at:
            raise HTTPException(
                status_code=409,
                detail={
                    "status": 409,
                    "code": "PROGRAM_TIME_CONFLICT",
                    "title": "Časová kolize programů",
                    "detail": "Program se časově překrývá s jiným programem, na který jste přihlášen/a",
                    "conflictingProgramId": str(p_other.id),
                },
            )

    # 7. Check capacity atomically inside transaction lock
    signed_count = db.query(ProgramSignup).filter(ProgramSignup.program_id == program.id).count()
    if signed_count >= program.capacity:
        raise HTTPException(
            status_code=409,
            detail={
                "status": 409,
                "code": "PROGRAM_FULL",
                "title": "Program je obsazen",
                "detail": "Program je plně obsazen",
            },
        )

    signup = ProgramSignup(
        program_id=program.id,
        registration_id=reg.id,
    )
    db.add(signup)
    db.commit()
    db.refresh(signup)

    free_spots = max(0, program.capacity - (signed_count + 1))

    audit = AuditLog(
        event_id=event.id,
        actor_user_id=current_user.id,
        action="program.signed_up",
        target_type="program",
        target_id=str(program.id),
        details={"programId": str(program.id), "registrationId": str(reg.id)},
    )
    db.add(audit)
    db.commit()

    return {
        "programId": str(program.id),
        "registrationId": str(reg.id),
        "createdAt": signup.created_at.isoformat() if signup.created_at else datetime.utcnow().isoformat(),
        "freeSpots": free_spots,
    }


@router.get("/{programId}/signups")
def list_program_signups(
    eventId: str,
    programId: str,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
):
    event = get_event_or_404(eventId, db)
    if not check_organizer_or_admin(current_user, event, db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Jmenný seznam přihlášených mohou vidět pouze pořadatel a administrátor",
        )

    try:
        prog_uuid = uuid.UUID(programId)
    except ValueError:
        raise HTTPException(status_code=404, detail="Neplatné ID programu")

    program = db.query(Program).filter(Program.id == prog_uuid, Program.event_id == event.id).first()
    if not program:
        raise HTTPException(status_code=404, detail="Program nenalezen")

    signups = program.signups or []
    items = []
    for s in signups:
        reg = s.registration
        if reg:
            items.append({
                "registrationId": str(reg.id),
                "code": reg.code,
                "firstName": reg.first_name,
                "lastName": reg.last_name,
                "signedUpAt": s.created_at.isoformat() if s.created_at else datetime.utcnow().isoformat(),
            })

    return {
        "items": items,
        "total": len(items),
    }


@router.delete("/{programId}/signups/me", status_code=204)
def signout_program(
    eventId: str,
    programId: str,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
):
    event = get_event_or_404(eventId, db)

    try:
        prog_uuid = uuid.UUID(programId)
    except ValueError:
        raise HTTPException(status_code=404, detail="Neplatné ID programu")

    reg = db.query(Registration).filter(Registration.event_id == event.id, Registration.user_id == current_user.id).first()
    if not reg:
        raise HTTPException(status_code=404, detail="Registrace nenalezena")

    # Check program selection window open for sign-out
    now = datetime.utcnow()
    if now > event.program_selection_closes_at:
        raise HTTPException(
            status_code=409,
            detail={
                "status": 409,
                "code": "PROGRAM_SELECTION_CLOSED",
                "title": "Výběr programů je uzavřen",
                "detail": "Z programu se lze odhlásit pouze během otevřeného okna výběru",
            },
        )

    signup = db.query(ProgramSignup).filter(
        ProgramSignup.program_id == prog_uuid,
        ProgramSignup.registration_id == reg.id
    ).first()
    if not signup:
        raise HTTPException(status_code=404, detail="Přihláška na program nenalezena")

    db.delete(signup)
    db.commit()

    audit = AuditLog(
        event_id=event.id,
        actor_user_id=current_user.id,
        action="program.signed_out",
        target_type="program",
        target_id=programId,
        details={"programId": programId, "registrationId": str(reg.id)},
    )
    db.add(audit)
    db.commit()

    return None


@router.get("/registrations/me/schedule")
def get_my_schedule(
    eventId: str,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
):
    event = get_event_or_404(eventId, db)
    reg = db.query(Registration).filter(Registration.event_id == event.id, Registration.user_id == current_user.id).first()
    if not reg:
        raise HTTPException(status_code=404, detail="Registrace nenalezena")

    signups = db.query(ProgramSignup).filter(ProgramSignup.registration_id == reg.id).all()
    programs = [s.program for s in signups if s.program]
    programs.sort(key=lambda p: p.starts_at)

    items = []
    for p in programs:
        items.append({
            "programId": str(p.id),
            "name": p.name,
            "startsAt": p.starts_at.isoformat() if p.starts_at else None,
            "endsAt": p.ends_at.isoformat() if p.ends_at else None,
            "location": p.location,
        })

    return {"items": items}
