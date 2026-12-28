"""Calling agent: classify customer replies and handle FAQ questions."""

from app.agents.mock_llm import classify_reply, contains_safety_issue
from app.agents.retriever import answer_faq
from app.graph.state import AgentState
from app.graph.storage import load_booking, session_scope

OPENING = (
    "Hello {name}. Your {appliance} visit is on {visit_date} at {slot}. "
    "Reply 1 to confirm, 2 to cancel, or 3 to reschedule. "
    "कन्फर्म के लिए 1, रद्द के लिए 2, समय बदलने के लिए 3."
)

UNKNOWN_ANSWER_PREFIX = "Sorry, I could not find reliable information"



def run_calling_agent(state: AgentState) -> dict:
    with session_scope() as session:
        appointment, customer = load_booking(
            session, state["appointment_id"]
        )

        visit_date = appointment.visit_date.isoformat()
        slot = appointment.slot
        appliance = customer.appliance
        name = customer.name
        language = customer.language
        customer_id = customer.id
        technician_id = appointment.technician_id

    turns = [{
        "role": "agent",
        "text": OPENING.format(
            name=name,
            appliance=appliance,
            visit_date=visit_date,
            slot=slot,
        ),
    }]

    outcome = ""
    reason = ""
    wrong_input_count = 0
    faq_answered = False
    urgent = False

    replies = list(state.get("replies") or [])

    for reply_index, reply in enumerate(replies):
        reply = reply.strip()

        if not reply:
            continue

        turns.append({"role": "customer", "text": reply})

        if contains_safety_issue(reply):
            urgent = True

        choice = classify_reply.invoke(reply)

        # Handle FAQ questions separately.
        if choice == "faq":
            faq_response = answer_faq(reply)

            turns.append({
                "role": "agent",
                "text": faq_response,
            })

            if faq_response.startswith(UNKNOWN_ANSWER_PREFIX):
                turns.append({
                    "role": "agent",
                    "text": (
                        "I do not have this exact information in my FAQ "
                        "or price list yet. A human representative can "
                        "confirm the correct price. "
                        "You can still reply 1 to confirm, 2 to cancel, "
                        "or 3 to reschedule."
                    ),
                })

            faq_answered = True
            continue

        if choice == "wrong_input":
            wrong_input_count += 1

            if wrong_input_count >= 2:
                outcome = "wrong_input"
                reason = (
                    "Two invalid replies received. "
                    "Human review is required."
                )
                break

            turns.append({
                "role": "agent",
                "text": (
                    "Please reply 1 to confirm, 2 to cancel, "
                    "or 3 to reschedule."
                ),
            })
            continue

        outcome = choice

        # Preserve all subsequent customer replies.
        for remaining_reply in replies[reply_index + 1:]:
            remaining_reply = remaining_reply.strip()

            if not remaining_reply:
                continue

            turns.append({
                "role": "customer",
                "text": remaining_reply,
            })

            if contains_safety_issue(remaining_reply):
                urgent = True

        break

    if not outcome:
        if wrong_input_count:
            outcome = "wrong_input"
            reason = "Invalid customer input. Human review is required."
        else:
            outcome = "no_answer"
            reason = (
                "No valid customer response received. "
                "The booking remains unchanged."
            )

    if outcome == "do_not_call":
        reason = (
            "Do-not-call recorded. The original booking remains unchanged."
        )

    return {
        "customer_id": customer_id,
        "customer_name": name,
        "language": language,
        "appliance": appliance,
        "visit_date": visit_date,
        "technician_id": technician_id,
        "slot": slot,
        "turns": turns,
        "outcome": outcome,
        "wrong_input_count": wrong_input_count,
        "faq_answered": faq_answered,
        "urgent": urgent,
        "reason": reason,
    }
