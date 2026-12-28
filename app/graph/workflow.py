
"""LangGraph workflow connecting the three agents and saving results."""

import argparse
import json

from langgraph.graph import END, START, StateGraph

from app.agents.calling import run_calling_agent
from app.agents.decision import run_decision_agent
from app.agents.detail import run_detail_agent
from app.config import SettingsError, get_llm_mode
from app.graph.state import AgentState
from app.graph.storage import (
    load_booking,
    record_escalation,
    save_call_documents,
    session_scope,
)

_workflow = None


def route_after_calling(state: AgentState) -> str:
    outcome = state.get("outcome")

    if state.get("urgent"):
        return "detail"

    if outcome in {"confirm", "reschedule"}:
        return "detail"

    if outcome == "cancel":
        return "decision"

    if outcome in {"no_answer", "do_not_call"}:
        return "save"

    return "human_handoff"


def route_after_detail(state: AgentState) -> str:
    details = state.get("details") or {}

    if (
        state.get("urgent")
        or details.get("urgent")
        or not details.get("complete")
    ):
        return "human_handoff"

    return "decision"


def run_human_handoff(state: AgentState) -> dict:
    """Record unclear or urgent cases for human review."""

    details = state.get("details") or {}
    urgent = bool(state.get("urgent") or details.get("urgent"))
    outcome = state.get("outcome")

    if urgent:
        reason = (
            "Urgent safety issue reported. "
            "A person must review this call before technician assignment."
        )
        status = "escalated"

    elif outcome == "faq_unanswered":
        reason = state.get("reason") or (
            "FAQ answer unavailable. Human review is required."
        )
        status = None

    elif outcome == "wrong_input":
        reason = (
            "The customer gave two invalid replies. "
            "Human review is required."
        )
        status = None

    else:
        reason = (
            "The appliance problem, landmark, or time slot was unclear. "
            "Human review is required."
        )
        status = None

    with session_scope() as session:
        appointment, _customer = load_booking(
            session,
            state["appointment_id"],
        )

        escalation_id = record_escalation(
            session,
            appointment,
            reason,
            status=status,
        )

        technician_id = appointment.technician_id
        slot = appointment.slot

    return {
        "reason": reason,
        "escalation_id": escalation_id,
        "urgent": urgent,
        "technician_id": technician_id,
        "slot": slot,
    }


def save_results(state: AgentState) -> dict:
    """Save final booking state and call transcript."""

    outcome = state.get("outcome")

    with session_scope() as session:
        appointment, customer = load_booking(
            session,
            state["appointment_id"],
        )

        if outcome == "no_answer":
            appointment.status = "no_answer"

        elif outcome == "do_not_call":
            customer.do_not_call = True

    save_call_documents(state)

    return {}


def build_workflow():
    graph = StateGraph(AgentState)

    graph.add_node("calling", run_calling_agent)
    graph.add_node("detail", run_detail_agent)
    graph.add_node("decision", run_decision_agent)
    graph.add_node("human_handoff", run_human_handoff)
    graph.add_node("save", save_results)

    graph.add_edge(START, "calling")

    graph.add_conditional_edges(
        "calling",
        route_after_calling,
        {
            "detail": "detail",
            "decision": "decision",
            "save": "save",
            "human_handoff": "human_handoff",
        },
    )

    graph.add_conditional_edges(
        "detail",
        route_after_detail,
        {
            "decision": "decision",
            "human_handoff": "human_handoff",
        },
    )

    graph.add_edge("decision", "save")
    graph.add_edge("human_handoff", "save")
    graph.add_edge("save", END)

    return graph.compile()


def get_workflow():
    global _workflow

    if _workflow is None:
        _workflow = build_workflow()

    return _workflow


def run_workflow(appointment_id: int, replies: list[str]) -> dict:
    if get_llm_mode() != "mock":
        raise SettingsError(
            "Set LLM_MODE=mock to run the text simulation without an API key."
        )

    return get_workflow().invoke(
        {
            "appointment_id": appointment_id,
            "replies": replies,
        }
    )


def main():
    parser = argparse.ArgumentParser(
        description="Simulate one customer call."
    )

    parser.add_argument(
        "--appointment",
        type=int,
        required=True,
    )

    parser.add_argument(
        "--reply",
        action="append",
        default=[],
        help="Customer text. Repeat for multiple replies.",
    )

    args = parser.parse_args()

    result = run_workflow(
        args.appointment,
        args.reply,
    )

    print(f"Outcome: {result.get('outcome', '')}")
    print(f"Reason: {result.get('reason', '')}")

    if result.get("details"):
        print(
            json.dumps(
                result["details"],
                ensure_ascii=False,
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
