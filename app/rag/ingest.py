
"""Load FAQ and price-list documents into ChromaDB."""

import hashlib
import json
import re
from pathlib import Path

import chromadb
from langchain_core.documents import Document
from langchain_chroma import Chroma

from app.rag.embeddings import FeatureHashEmbeddings

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
CHROMA_DIR = BASE_DIR / "chroma_data"

COLLECTION_NAME = "faq_prices"


def load_documents() -> list[Document]:
    documents = []

    faq_path = DATA_DIR / "faq.md"
    price_path = DATA_DIR / "price_list.json"

    # Read FAQ as individual question-and-answer documents.
    if faq_path.exists():
        faq_text = faq_path.read_text(encoding="utf-8-sig")

        matches = re.findall(
            r"Q:\s*(.*?)\s*\nA:\s*(.*?)(?=\n\s*\n|\Z)",
            faq_text,
            flags=re.DOTALL,
        )

        for question, answer in matches:
            documents.append(
                Document(
                    page_content=f"Question: {question.strip()}\n"
                                 f"Answer: {answer.strip()}",
                    metadata={"source": "faq"},
                )
            )

    # Read price-list entries.
    if price_path.exists():
        prices = json.loads(
            price_path.read_text(encoding="utf-8-sig")
        )

        for item in prices:
            content = (
                f"Appliance: {item['appliance']}. "
                f"Service: {item['service']}. "
                f"Price: {item['currency']} {item['price']}. "
                f"Note: {item['note']}."
            )

            documents.append(
                Document(
                    page_content=content,
                    metadata={
                        "source": "price_list",
                        "appliance": item["appliance"],
                        "service": item["service"],
                    },
                )
            )

    return documents


def ingest_documents():
    documents = load_documents()

    if not documents:
        raise ValueError("No FAQ or price documents found.")

    # Rebuild only this Chroma collection to avoid duplicate documents.
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))

    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass

    ids = [
        hashlib.sha256(
            f"{doc.metadata}:{doc.page_content}".encode("utf-8")
        ).hexdigest()
        for doc in documents
    ]

    vector_store = Chroma.from_documents(
        documents=documents,
        embedding=FeatureHashEmbeddings(),
        ids=ids,
        collection_name=COLLECTION_NAME,
        persist_directory=str(CHROMA_DIR),
        collection_metadata={"hnsw:space": "cosine"},
    )

    return vector_store


if __name__ == "__main__":
    store = ingest_documents()
    print(f"Successfully indexed {store._collection.count()} documents.")
    print(f"Chroma directory: {CHROMA_DIR}")
