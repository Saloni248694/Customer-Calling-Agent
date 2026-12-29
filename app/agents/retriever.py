
"""Backward-compatible RAG interface."""

from app.rag.retriever import answer_question


def answer_faq(query: str) -> str:
    result = answer_question(query)

    if result.get("escalate"):
        return "HUMAN_HANDOFF: " + result.get("answer", "")

    return result.get("answer", "No answer available.")
