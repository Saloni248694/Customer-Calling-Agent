
"""Retrieve grounded answers from the local FAQ and price-list Chroma index."""

from pathlib import Path

from langchain_chroma import Chroma

from app.rag.embeddings import FeatureHashEmbeddings
from app.rag.ingest import (
    CHROMA_DIR,
    COLLECTION_NAME,
    ingest_documents,
)

# Conservative threshold: low-confidence matches are sent for human review.
MIN_RELEVANCE_SCORE = 0.25


def get_vector_store():
    """Open the existing index, or build it if it does not exist yet."""
    chroma_path = Path(CHROMA_DIR)

    if not chroma_path.exists():
        ingest_documents()

    try:
        return Chroma(
            collection_name=COLLECTION_NAME,
            persist_directory=str(CHROMA_DIR),
            embedding_function=FeatureHashEmbeddings(),
        )
    except Exception:
        # Rebuild the FAQ collection if the index cannot be opened.
        return ingest_documents()


def answer_question(question: str) -> dict:
    """
    Return a grounded FAQ answer or request human review.

    No LLM-generated facts or prices are added.
    """
    question = (question or "").strip()

    if not question:
        return {
            "status": "human_handoff",
            "answer": "I could not identify the customer's question. A team member will assist.",
            "reason": "empty_question",
            "sources": [],
            "score": None,
        }

    try:
        store = get_vector_store()
        matches = store.similarity_search_with_relevance_scores(
            question,
            k=3,
        )
    except Exception as exc:
        return {
            "status": "human_handoff",
            "answer": "I cannot access the service information right now. A team member will assist.",
            "reason": f"retrieval_error: {exc}",
            "sources": [],
            "score": None,
        }

    if not matches:
        return {
            "status": "human_handoff",
            "answer": "I don't have verified information for that question. A team member will assist.",
            "reason": "no_matching_documents",
            "sources": [],
            "score": None,
        }

    document, score = matches[0]

    if score < MIN_RELEVANCE_SCORE:
        return {
            "status": "human_handoff",
            "answer": "I don't have verified information for that question. A team member will assist.",
            "reason": "low_retrieval_confidence",
            "sources": [],
            "score": float(score),
        }

    content = document.page_content.strip()
    source = document.metadata.get("source", "knowledge_base")

    # The answer is taken from the indexed source, not generated.
    if "Answer:" in content:
        answer = content.split("Answer:", 1)[1].strip()
    else:
        answer = content

    return {
        "status": "answered",
        "answer": answer,
        "reason": "grounded_retrieval",
        "sources": [source],
        "score": float(score),
        "matched_document": content,
    }
