
"""FAQ and price retrieval with a relevance check."""

import re
from pathlib import Path

from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from langchain_chroma import Chroma

from app.rag.embeddings import FeatureHashEmbeddings
from app.rag.ingest import COLLECTION_NAME


BASE_DIR = Path(__file__).resolve().parents[1].parent
CHROMA_DIR = BASE_DIR / "chroma_data"

MAX_DISTANCE = 1.25

STOP_WORDS = {
    "how", "much", "does", "do", "the", "is", "a", "an",
    "what", "for", "of", "in", "to", "can", "you", "your",
    "we", "are", "our", "and", "i", "want", "please",
    "cost", "price", "tell", "me", "about"
}


def get_tokens(text: str) -> set[str]:
    """Extract English and Hindi words for relevance checking."""

    words = re.findall(
        r"[^\W_]+",
        text.casefold(),
        flags=re.UNICODE,
    )

    return {
        word
        for word in words
        if word not in STOP_WORDS and len(word) > 1
    }


def is_relevant(query: str, document: Document) -> bool:
    """Reject documents that only share generic words."""

    query_words = get_tokens(query)
    document_words = get_tokens(document.page_content)

    overlap = query_words.intersection(document_words)

    return len(overlap) >= 2


def get_vector_store():
    if not CHROMA_DIR.exists():
        raise RuntimeError("ChromaDB is not initialized.")

    store = Chroma(
        collection_name=COLLECTION_NAME,
        persist_directory=str(CHROMA_DIR),
        embedding_function=FeatureHashEmbeddings(),
    )

    if store._collection.count() == 0:
        raise RuntimeError("FAQ collection is empty.")

    return store


class FaqPriceRetriever(BaseRetriever):

    def _get_relevant_documents(
        self,
        query: str,
        *,
        run_manager,
    ) -> list[Document]:

        if not query.strip():
            return []

        store = get_vector_store()

        results = store.similarity_search_with_score(
            query,
            k=10,
        )

        relevant_documents = []

        for document, distance in results:

            if distance > MAX_DISTANCE:
                continue

            if not is_relevant(query, document):
                continue

            relevant_documents.append(document)

            if len(relevant_documents) == 3:
                break

        return relevant_documents


def answer_faq(query: str) -> str:
    """Return relevant FAQ information or request human review."""

    try:
        documents = FaqPriceRetriever().invoke(query)

    except Exception:
        return (
            "The FAQ knowledge base is temporarily unavailable. "
            "Please contact a human representative."
        )

    if not documents:
        return (
            "Sorry, I could not find reliable information "
            "about this service in our FAQ or price list. "
            "A human representative will need to review your question."
        )

    return "\n\n".join(
        document.page_content for document in documents
    )
