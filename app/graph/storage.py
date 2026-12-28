"""Read and write call results in PostgreSQL and MongoDB."""

from contextlib import contextmanager

from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError

from app.db.models import Appointment, Customer, Escalation, Technician, WaitingListEntry
from app.db.mongo import CALL_TRANSCRIPTS, EXTRACTED_DETAILS, ensure_collections, get_client, get_database
from app.db.postgres import get_sessionmaker


class BookingNotFound(LookupError):
    """Raised when the appointment id is not in PostgreSQL."""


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


def load_booking(session, appointment_id: int) -> tuple[Appointment, Customer]:
    appointment = session.get(Appointment, appointment_id)
    if appointment is None:
        raise BookingNotFound(f"Appointment {appointment_id} was not found.")
    customer = session.get(Customer, appointment.customer_id)
    if customer is None:
        raise BookingNotFound(f"Customer for appointment {appointment_id} was not found.")
    return appointment, customer


def slot_is_free(session, technician_id: int, visit_date, slot: str, ignore_appointment_id: int | None = None) -> bool:
    query = session.query(Appointment).filter(
        Appointment.technician_id == technician_id,
        Appointment.visit_date == visit_date,
        Appointment.slot == slot,
        Appointment.status != "cancelled",
    )
    if ignore_appointment_id is not None:
        query = query.filter(Appointment.id != ignore_appointment_id)
    return query.count() == 0


def next_id(session, model) -> int:
    current = session.query(func.max(model.id)).scalar()
    return (current or 0) + 1


def record_escalation(session, appointment: Appointment, reason: str, status: str | None = None) -> int:
    if status is not None:
        appointment.status = status
    escalation = Escalation(appointment_id=appointment.id, reason=reason, status="open")
    session.add(escalation)
    session.flush()
    return escalation.id


def skilled_technician(session, appliance: str, visit_date, slot: str, prefer_id: int | None, ignore_appointment_id: int):
    technicians = session.query(Technician).order_by(Technician.id).all()
    ordered = sorted(technicians, key=lambda tech: 0 if tech.id == prefer_id else 1)
    for technician in ordered:
        skills = technician.skills or []
        if appliance in skills and slot_is_free(session, technician.id, visit_date, slot, ignore_appointment_id):
            return technician
    return None


def save_call_documents(state: dict) -> None:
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


def safe_db_error(exc: SQLAlchemyError) -> RuntimeError:
    return RuntimeError(f"Could not save the booking ({exc.__class__.__name__}).")
