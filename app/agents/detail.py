"""Detail agent: turn Hindi or English replies into structured JSON."""

from app.agents.mock_llm import extract_details
from app.graph.state import AgentState


def run_detail_agent(state: AgentState) -> dict:
    customer_text = "\n".join(
        turn["text"] for turn in state.get("turns", []) if turn.get("role") == "customer"
    )
    details = extract_details.invoke(
        {
            "text": customer_text,
            "language": state.get("language", "en"),
            "known_appliance": state.get("appliance", ""),
            "current_slot": state.get("slot") or "",
            "outcome": state.get("outcome", ""),
        }
    )
    reason = ""
    if details["urgent"]:
        reason = "Urgent safety issue reported. A person must review this call before anyone is assigned."
    elif not details["complete"]:
        reason = "The appliance problem, landmark, or time slot was unclear, so a person must review the call."
    return {"details": details, "urgent": details["urgent"], "language": details["language"], "reason": reason}
