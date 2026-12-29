
"""Read and write call results in PostgreSQL and MongoDB."""

from contextlib import contextmanager

from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError

from app.db.models import (
    Appointment,
    Customer,
    Escalation,
    Technician,
)

from app.db.mongo import (
    CALL_TRANSCRIPTS,
    EXTRACTED_DETAILS,
    ensure_collections,
    get_client,
    get_database,
)

from app.db.postgres import get_sessionmaker


class BookingNotFound(LookupError):
    """Appointment or customer was not found."""


class TechnicianNotFound(LookupError):
    """No qualified technician is available."""


# ==================================================
# DATABASE SESSION
# ==================================================

@contextmanager
def session_scope():

    session = get_sessionmaker()()

    try:
        yield session
        session.commit()

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


# ==================================================
# NORMALIZE APPLIANCE
# ==================================================

def normalize_appliance(value: str) -> str:

    if not value:
        return ""

    return (
        value.strip()
        .lower()
        .replace("_", " ")
        .replace("-", " ")
    )


# ==================================================
# GET ALL APPOINTMENTS
# ==================================================

def get_available_appointments():

    with session_scope() as session:

        records = (
            session.query(Appointment, Customer)
            .join(
                Customer,
                Appointment.customer_id == Customer.id,
            )
            .order_by(Appointment.id)
            .all()
        )

        return [
            {
                "id": appointment.id,
                "customer": customer.name,
                "phone": customer.phone,
                "language": customer.language,
                "appliance": customer.appliance,
                "address": customer.address,
                "date": appointment.visit_date.isoformat(),
                "slot": appointment.slot,
                "status": appointment.status,
                "technician_id": appointment.technician_id,
            }
            for appointment, customer in records
        ]


# ==================================================
# LOAD APPOINTMENT
# ==================================================

def load_booking(session, appointment_id: int):

    appointment = session.get(
        Appointment,
        appointment_id,
    )

    if appointment is None:
        raise BookingNotFound(
            f"Appointment {appointment_id} was not found."
        )

    customer = session.get(
        Customer,
        appointment.customer_id,
    )

    if customer is None:
        raise BookingNotFound(
            f"Customer for appointment {appointment_id} was not found."
        )

    return appointment, customer


# ==================================================
# CHECK TECHNICIAN AVAILABILITY
# ==================================================

def slot_is_free(
    session,
    technician_id: int,
    visit_date,
    slot: str,
    ignore_appointment_id: int | None = None,
):

    query = session.query(Appointment).filter(
        Appointment.technician_id == technician_id,
        Appointment.visit_date == visit_date,
        Appointment.slot == slot,
        Appointment.status.notin_(
            ["cancelled", "canceled"]
        ),
    )

    if ignore_appointment_id is not None:
        query = query.filter(
            Appointment.id != ignore_appointment_id
        )

    return query.first() is None


# ==================================================
# GENERATE NEXT ID
# ==================================================

def next_id(session, model):

    current = (
        session.query(func.max(model.id))
        .scalar()
    )

    return (current or 0) + 1


# ==================================================
# RECORD ESCALATION
# ==================================================

def record_escalation(
    session,
    appointment: Appointment,
    reason: str,
    status: str | None = None,
):

    if status is not None:
        appointment.status = status

    escalation = Escalation(
        appointment_id=appointment.id,
        reason=reason,
        status="open",
    )

    session.add(escalation)
    session.flush()

    return escalation.id


# ==================================================
# FIND QUALIFIED TECHNICIAN
# ==================================================

def skilled_technician(
    session,
    appliance: str,
    visit_date,
    slot: str,
    prefer_id: int | None = None,
    ignore_appointment_id: int | None = None,
):

    requested_appliance = normalize_appliance(
        appliance
    )

    technicians = (
        session.query(Technician)
        .order_by(Technician.id)
        .all()
    )

    ordered = sorted(
        technicians,
        key=lambda tech: (
            0 if tech.id == prefer_id else 1
        ),
    )

    for technician in ordered:

        skills = [
            normalize_appliance(skill)
            for skill in (technician.skills or [])
        ]

        if requested_appliance not in skills:
            continue

        if slot_is_free(
            session,
            technician.id,
            visit_date,
            slot,
            ignore_appointment_id,
        ):
            return technician

    return None


# ==================================================
# ASSIGN TECHNICIAN
# ==================================================

def assign_technician(
    session,
    appointment: Appointment,
    appliance: str,
    preferred_technician_id: int | None = None,
):

    technician = skilled_technician(
        session=session,
        appliance=appliance,
        visit_date=appointment.visit_date,
        slot=appointment.slot,
        prefer_id=preferred_technician_id,
        ignore_appointment_id=appointment.id,
    )

    if technician is None:
        return None

    appointment.technician_id = technician.id
    appointment.status = "confirmed"

    session.flush()

    return technician


# ==================================================
# RESCHEDULE APPOINTMENT
# ==================================================

def reschedule_appointment(
    session,
    appointment: Appointment,
    appliance: str,
    preferred_slot: str,
    preferred_technician_id: int | None = None,
):

    technician = skilled_technician(
        session=session,
        appliance=appliance,
        visit_date=appointment.visit_date,
        slot=preferred_slot,
        prefer_id=preferred_technician_id,
        ignore_appointment_id=appointment.id,
    )

    if technician is None:
        return None

    appointment.slot = preferred_slot
    appointment.technician_id = technician.id
    appointment.status = "rescheduled"

    session.flush()

    return technician


# ==================================================
# SAVE CALL DOCUMENTS IN MONGODB
# ==================================================

def save_call_documents(state: dict):

    client = get_client()

    try:

        database = get_database(client)

        ensure_collections(database)

        appointment_id = state["appointment_id"]

        database[CALL_TRANSCRIPTS].replace_one(
            {"appointment_id": appointment_id},
            {
                "appointment_id": appointment_id,
                "language": state.get("language", ""),
                "turns": state.get("turns", []),
                "outcome": state.get("outcome", ""),
                "reason": state.get("reason", ""),
            },
            upsert=True,
        )

        database[EXTRACTED_DETAILS].replace_one(
            {"appointment_id": appointment_id},
            {
                "appointment_id": appointment_id,
                "details": state.get("details", {}),
                "urgent": bool(state.get("urgent")),
            },
            upsert=True,
        )

    finally:
        client.close()


# ==================================================
# SAFE DATABASE ERROR
# ==================================================

def safe_db_error(exc: SQLAlchemyError):

    return RuntimeError(
        f"Could not save the booking "
        f"({exc.__class__.__name__})."
    )
