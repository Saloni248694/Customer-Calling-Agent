"""Shared state passed between the calling, detail, and decision agents."""

from typing import TypedDict


class AgentState(TypedDict, total=False):
    appointment_id: int
    customer_id: int
    customer_name: str
    language: str
    appliance: str
    visit_date: str
    technician_id: int | None
    slot: str | None
    replies: list[str]
    turns: list[dict]
    outcome: str
    wrong_input_count: int
    details: dict
    urgent: bool
    reason: str
    escalation_id: int | None
    faq_answered: bool
