
"""Decision agent: confirm, cancel, reschedule, assign or escalate."""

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
)


VALID_SLOTS = {
    "09:00-11:00",
    "11:00-13:00",
    "14:00-16:00",
    "16:00-18:00",
}


def _escalate(session, appointment, reason):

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


def _eligible_technician(
    session,
    appointment: Appointment,
    appliance: str,
    slot: str,
):

    if not appliance or not slot:
        return None

    return skilled_technician(
        session=session,
        appliance=appliance,
        visit_date=appointment.visit_date,
        slot=slot,
        prefer_id=appointment.technician_id,
        ignore_appointment_id=appointment.id,
    )


def _confirm_visit(
    session,
    appointment: Appointment,
    customer: Customer,
    details: dict,
):

    # Use existing database values when customer only confirms.
    appliance = (
        details.get("appliance")
        or customer.appliance
    )

    preferred = (
        details.get("preferred_slot")
        or appointment.slot
    )

    technician = _eligible_technician(
        session,
        appointment,
        appliance,
        preferred,
    )

    if technician is None:

        return _escalate(
            session,
            appointment,
            (
                f"No qualified technician is available for "
                f"{appliance} at {preferred}. "
                "Human review is required."
            ),
        )

    customer.appliance = appliance

    appointment.technician_id = technician.id
    appointment.slot = preferred
    appointment.status = "confirmed"

    session.flush()

    return {
        "reason": (
            f"Confirmed {customer.name}'s appointment "
            f"with {technician.name} at {preferred}."
        ),
        "technician_id": technician.id,
        "technician_name": technician.name,
        "slot": preferred,
    }


def _reschedule_visit(
    session,
    appointment: Appointment,
    customer: Customer,
    details: dict,
):

    preferred = details.get("preferred_slot") or ""

    appliance = (
        details.get("appliance")
        or customer.appliance
    )

    if preferred not in VALID_SLOTS:

        return _escalate(
            session,
            appointment,
            "Invalid preferred time slot. Human review required.",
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
                f"No qualified technician is available at "
                f"{preferred}. Original appointment was retained."
            ),
            "technician_id": appointment.technician_id,
            "slot": appointment.slot,
        }

    customer.appliance = appliance

    appointment.slot = preferred
    appointment.technician_id = technician.id
    appointment.status = "rescheduled"

    session.flush()

    return {
        "reason": (
            f"Rescheduled {customer.name}'s appointment "
            f"with {technician.name} at {preferred}."
        ),
        "technician_id": technician.id,
        "technician_name": technician.name,
        "slot": preferred,
    }


def _fill_cancelled_slot(
    session,
    appointment: Appointment,
    freed_technician_id: int | None,
    customer_name: str,
):

    freed_slot = appointment.slot
    visit_date = appointment.visit_date

    appointment.status = "cancelled"
    appointment.technician_id = None

    session.flush()

    waiters = (
        session.query(WaitingListEntry)
        .filter(
            WaitingListEntry.status == "waiting"
        )
        .order_by(
            WaitingListEntry.priority,
            WaitingListEntry.id,
        )
        .all()
    )

    for waiter in waiters:

        technician = skilled_technician(
            session=session,
            appliance=waiter.appliance,
            visit_date=visit_date,
            slot=freed_slot,
            prefer_id=freed_technician_id,
            ignore_appointment_id=appointment.id,
        )

        if technician is None:
            continue

        new_customer = Customer(
            id=next_id(session, Customer),
            name=waiter.name,
            phone=waiter.phone,
            language=waiter.language,
            address=waiter.address,
            appliance=waiter.appliance,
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

        waiter.status = "booked"

        session.flush()

        return (
            f"Cancelled {customer_name}'s appointment. "
            f"The released slot was assigned to "
            f"{waiter.name} with technician {technician.name}."
        )

    return (
        f"Cancelled {customer_name}'s appointment. "
        "The slot is now available because no eligible "
        "waiting customer was found."
    )


def run_decision_agent(state: AgentState) -> dict[str, Any]:
    """Execute final appointment decision."""

    details = state.get("details") or {}

    if state.get("urgent") or details.get("urgent"):

        return {
            "reason": (
                "Urgent safety issue reported. "
                "Human intervention is required."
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

            # DO NOT CALL
            if outcome == "do_not_call":

                customer.do_not_call = True

                return {
                    "reason": (
                        "Customer requested no further calls. "
                        "Appointment remains unchanged."
                    ),
                    "technician_id": appointment.technician_id,
                    "slot": appointment.slot,
                }

            # CANCEL
            if outcome == "cancel":

                freed_technician_id = appointment.technician_id

                reason = _fill_cancelled_slot(
                    session,
                    appointment,
                    freed_technician_id,
                    customer.name,
                )

                return {
                    "reason": reason,
                    "technician_id": None,
                    "slot": appointment.slot,
                }

            # CONFIRM
            if outcome == "confirm":

                # Confirmation does not require new problem,
                # landmark or time information.
                confirmation_details = {
                    "appliance": customer.appliance,
                    "preferred_slot": appointment.slot,
                    "complete": True,
                }

                return _confirm_visit(
                    session,
                    appointment,
                    customer,
                    confirmation_details,
                )

            # RESCHEDULE
            if outcome == "reschedule":

                if not details.get("complete"):

                    return _escalate(
                        session,
                        appointment,
                        (
                            "Rescheduling details are incomplete. "
                            "Human review is required."
                        ),
                    )

                return _reschedule_visit(
                    session,
                    appointment,
                    customer,
                    details,
                )

            # UNKNOWN RESPONSE
            return _escalate(
                session,
                appointment,
                (
                    "Customer response could not be processed. "
                    "Human review is required."
                ),
            )

    except SQLAlchemyError as exc:

        raise safe_db_error(exc) from exc
