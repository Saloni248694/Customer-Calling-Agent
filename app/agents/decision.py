
"""Decision agent: book a technician, fill a cancellation, or escalate."""

from typing import Any

from sqlalchemy.exc import SQLAlchemyError

from app.db.models import Appointment, Customer, WaitingListEntry
from app.graph.state import AgentState
from app.graph.storage import (
    load_booking,
    next_id,
    record_escalation,
    safe_db_error,
    session_scope,
    skilled_technician,
    slot_is_free,
)


VALID_SLOTS = {
    "09:00-11:00",
    "11:00-13:00",
    "14:00-16:00",
    "16:00-18:00",
}


def _escalate(
    session,
    appointment: Appointment,
    reason: str,
) -> dict:
    """Create a human-review escalation."""

    escalation_id = record_escalation(
        session,
        appointment,
        reason,
        status="escalated",
    )

    return {
        "reason": reason,
        "escalation_id": escalation_id,
        "technician_id": appointment.technician_id,
        "slot": appointment.slot,
    }


def _fill_cancelled_slot(
    session,
    appointment: Appointment,
    freed_technician_id: int | None,
    customer_name: str,
) -> str:
    """Release a cancelled slot and assign an eligible waiting customer."""

    freed_slot = appointment.slot
    visit_date = appointment.visit_date

    appointment.status = "cancelled"
    appointment.technician_id = None
    session.flush()

    waiters = (
        session.query(WaitingListEntry)
        .filter(WaitingListEntry.status == "waiting")
        .order_by(
            WaitingListEntry.priority,
            WaitingListEntry.id,
        )
        .all()
    )

    chosen = None
    technician = None

    for waiter in waiters:
        technician = skilled_technician(
            session,
            waiter.appliance,
            visit_date,
            freed_slot,
            prefer_id=freed_technician_id,
            ignore_appointment_id=appointment.id,
        )

        if technician is not None:
            chosen = waiter
            break

    if chosen is None or technician is None:
        return (
            f"Cancelled {customer_name}'s {freed_slot} visit. "
            "The slot remains open because no waiting customer "
            "matches technician skills and availability."
        )

    new_customer = Customer(
        id=next_id(session, Customer),
        name=chosen.name,
        phone=chosen.phone,
        language=chosen.language,
        address=chosen.address,
        appliance=chosen.appliance,
        do_not_call=False,
    )

    session.add(new_customer)
    session.flush()

    new_appointment = Appointment(
        id=next_id(session, Appointment),
        customer_id=new_customer.id,
        technician_id=technician.id,
        visit_date=visit_date,
        slot=freed_slot,
        status="scheduled",
    )

    session.add(new_appointment)

    chosen.status = "booked"
    session.flush()

    return (
        f"Cancelled {customer_name}'s {freed_slot} visit and "
        f"assigned that slot to {chosen.name} "
        f"with {technician.name}."
    )


def _eligible_technician(
    session,
    appointment: Appointment,
    appliance: str,
    slot: str,
):
    """Find a qualified technician with an available slot."""

    if not appliance or slot not in VALID_SLOTS:
        return None

    technician = skilled_technician(
        session,
        appliance,
        appointment.visit_date,
        slot,
        prefer_id=appointment.technician_id,
        ignore_appointment_id=appointment.id,
    )

    if technician is None:
        return None

    if appliance not in (technician.skills or []):
        return None

    if not slot_is_free(
        session,
        technician.id,
        appointment.visit_date,
        slot,
        ignore_appointment_id=appointment.id,
    ):
        return None

    return technician


def _confirm_visit(
    session,
    appointment: Appointment,
    customer: Customer,
    details: dict,
) -> dict:
    """Confirm a visit after validating technician availability."""

    preferred = details.get("preferred_slot") or appointment.slot
    appliance = details.get("appliance") or customer.appliance

    original_slot = appointment.slot

    technician = _eligible_technician(
        session,
        appointment,
        appliance,
        preferred,
    )

    if technician is None:
        reason = (
            f"No qualified technician is available for "
            f"{appliance} at {preferred}. "
            "The visit requires human review."
        )

        return _escalate(session, appointment, reason)

    customer.appliance = appliance
    appointment.technician_id = technician.id
    appointment.slot = preferred
    appointment.status = "confirmed"

    session.flush()

    if preferred == original_slot:
        reason = (
            f"Confirmed {customer.name} with "
            f"{technician.name} at {preferred}."
        )
    else:
        reason = (
            f"Confirmed {customer.name} with "
            f"{technician.name} and moved the visit "
            f"to {preferred}."
        )

    return {
        "reason": reason,
        "technician_id": technician.id,
        "slot": preferred,
    }


def _reschedule_visit(
    session,
    appointment: Appointment,
    customer: Customer,
    details: dict,
) -> dict:
    """Reschedule only when the requested slot is available."""

    preferred = details.get("preferred_slot") or ""
    appliance = details.get("appliance") or customer.appliance

    if preferred not in VALID_SLOTS:
        return _escalate(
            session,
            appointment,
            "The requested time slot is invalid or unclear. "
            "Human review is required.",
        )

    technician = _eligible_technician(
        session,
        appointment,
        appliance,
        preferred,
    )

    if technician is None:
        return {
            "reason": (
                f"Requested slot {preferred} is already booked, "
                f"so {customer.name}'s original visit was kept."
            ),
            "technician_id": appointment.technician_id,
            "slot": appointment.slot,
        }

    original_slot = appointment.slot

    customer.appliance = appliance
    appointment.technician_id = technician.id
    appointment.slot = preferred
    appointment.status = "rescheduled"

    session.flush()

    if preferred == original_slot:
        reason = (
            f"Rescheduled {customer.name} with "
            f"{technician.name} at {preferred}."
        )
    else:
        reason = (
            f"Rescheduled {customer.name} with "
            f"{technician.name} and moved the visit "
            f"to {preferred}."
        )

    return {
        "reason": reason,
        "technician_id": technician.id,
        "slot": preferred,
    }


def run_decision_agent(state: AgentState) -> dict[str, Any]:
    """Execute the final appointment decision."""

    details = state.get("details") or {}

    # Urgent cases must always go to a human.
    if state.get("urgent") or details.get("urgent"):
        return {
            "reason": (
                "Urgent safety issue reported. "
                "Human intervention is required before "
                "any technician can be assigned."
            ),
            "urgent": True,
        }

    try:
        with session_scope() as session:

            appointment, customer = load_booking(
                session,
                state["appointment_id"],
            )

            outcome = state.get("outcome")

            # Do not modify appointments for DNC requests.
            if outcome == "do_not_call":
                customer.do_not_call = True

                return {
                    "reason": (
                        "Customer requested no further calls. "
                        "The appointment was left unchanged."
                    ),
                    "technician_id": appointment.technician_id,
                    "slot": appointment.slot,
                }

            # Cancellation and waiting-list replacement.
            if outcome == "cancel":
                freed_technician_id = appointment.technician_id

                reason = _fill_cancelled_slot(
                    session,
                    appointment,
                    freed_technician_id,
                    customer.name,
                )

                session.flush()

                return {
                    "reason": reason,
                    "technician_id": appointment.technician_id,
                    "slot": appointment.slot,
                }

            # Confirmation.
            if outcome == "confirm":

                if not details.get("complete"):
                    return _escalate(
                        session,
                        appointment,
                        "Customer details are incomplete. "
                        "Human review is required before confirmation.",
                    )

                return _confirm_visit(
                    session,
                    appointment,
                    customer,
                    details,
                )

            # Rescheduling.
            if outcome == "reschedule":

                if not details.get("complete"):
                    return _escalate(
                        session,
                        appointment,
                        "Rescheduling details are incomplete. "
                        "Human review is required.",
                    )

                return _reschedule_visit(
                    session,
                    appointment,
                    customer,
                    details,
                )

            # Unknown or unsupported outcome.
            return _escalate(
                session,
                appointment,
                "The customer response could not be processed "
                "automatically. Human review is required.",
            )

    except SQLAlchemyError as exc:
        raise safe_db_error(exc) from exc
