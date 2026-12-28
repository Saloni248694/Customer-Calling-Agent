
"""Lightweight local embeddings without external ML dependencies."""

import hashlib
import math
import re

from langchain_core.embeddings import Embeddings


class FeatureHashEmbeddings(Embeddings):
    """Create normalized feature vectors using deterministic hashing.

    This is a lightweight lexical embedding, not a transformer model.
    It supports English and Hindi text without downloading a model.
    """

    def __init__(self, dimensions: int = 384):
        self.dimensions = dimensions

    def _embed(self, text: str) -> list[float]:
        text = text.casefold()
        words = re.findall(r"[^\W_]+", text, flags=re.UNICODE)

        features = list(words)

        # Add adjacent word pairs to capture short phrases.
        features.extend(
            f"{words[i]}_{words[i + 1]}"
            for i in range(len(words) - 1)
        )

        # Add character n-grams for Hindi and English word matching.
        for word in words:
            padded = f"^{word}$"
            for size in (2, 3, 4):
                features.extend(
                    padded[i:i + size]
                    for i in range(len(padded) - size + 1)
                )

        vector = [0.0] * self.dimensions

        for feature in features:
            digest = hashlib.blake2b(
                feature.encode("utf-8"),
                digest_size=8,
            ).digest()

            index = int.from_bytes(digest[:4], "big") % self.dimensions
            vector[index] += 1.0

        norm = math.sqrt(sum(value * value for value in vector))

        if norm:
            vector = [value / norm for value in vector]

        return vector

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)
