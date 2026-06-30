"""Keyword-based retrieval engine for matching user queries to SHL assessments."""

import math
import re
from collections import Counter
from typing import Optional

from .catalog import get_catalog


def _tokenize(text: str) -> list[str]:
    """Lowercase, strip punctuation, split into tokens."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s#+.]", " ", text)
    return [t for t in text.split() if len(t) > 1]


def _build_idf(corpus: list[list[str]]) -> dict[str, float]:
    """Compute IDF scores across a corpus of token lists."""
    doc_freq: dict[str, int] = {}
    n_docs = len(corpus)
    for tokens in corpus:
        unique = set(tokens)
        for t in unique:
            doc_freq[t] = doc_freq.get(t, 0) + 1
    return {t: math.log((n_docs + 1) / (df + 1)) + 1 for t, df in doc_freq.items()}


class AssessmentRetriever:
    """BM25-style retriever over the SHL catalog."""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self._catalog: list[dict] = []
        self._doc_tokens: list[list[str]] = []
        self._doc_lengths: list[int] = []
        self._avg_dl: float = 0.0
        self._idf: dict[str, float] = {}
        self._ready = False

    def build_index(self, catalog: Optional[list[dict]] = None):
        """Build the BM25 index from the catalog."""
        self._catalog = catalog or get_catalog()
        self._doc_tokens = []
        self._doc_lengths = []

        for item in self._catalog:
            # Combine name, description, keys, and job_levels into a single text
            text_parts = [
                item.get("name", ""),
                item.get("description", ""),
                " ".join(item.get("keys", [])),
                " ".join(item.get("job_levels", [])),
                item.get("name", "").replace("(", " ").replace(")", " "),
            ]
            text = " ".join(text_parts)
            tokens = _tokenize(text)
            self._doc_tokens.append(tokens)
            self._doc_lengths.append(len(tokens))

        self._avg_dl = (
            sum(self._doc_lengths) / len(self._doc_lengths)
            if self._doc_lengths
            else 1.0
        )
        self._idf = _build_idf(self._doc_tokens)
        self._ready = True

    def _score(self, query_tokens: list[str], doc_idx: int) -> float:
        """Compute BM25 score for a single document."""
        doc_tokens = self._doc_tokens[doc_idx]
        doc_len = self._doc_lengths[doc_idx]
        term_freq = Counter(doc_tokens)
        score = 0.0
        for qt in query_tokens:
            if qt not in self._idf:
                continue
            tf = term_freq.get(qt, 0)
            idf = self._idf[qt]
            numerator = tf * (self.k1 + 1)
            denominator = tf + self.k1 * (
                1 - self.b + self.b * doc_len / self._avg_dl
            )
            score += idf * numerator / denominator
        return score

    def search(
        self,
        query: str,
        top_k: int = 20,
        min_score: float = 0.0,
        test_type_filter: Optional[str] = None,
    ) -> list[dict]:
        """Search the catalog for assessments matching the query.

        Returns a list of catalog items with an added ``_score`` field,
        sorted by relevance descending.
        """
        if not self._ready:
            self.build_index()

        query_tokens = _tokenize(query)
        # Also add bigrams for better matching
        for i in range(len(query_tokens) - 1):
            query_tokens.append(f"{query_tokens[i]}_{query_tokens[i+1]}")

        scores = []
        for idx, item in enumerate(self._catalog):
            # Apply test type filter if specified
            if test_type_filter:
                if test_type_filter not in item.get("test_type_codes", []):
                    continue

            score = self._score(query_tokens, idx)
            if score >= min_score:
                scores.append((score, idx))

        scores.sort(key=lambda x: x[0], reverse=True)

        results = []
        for score, idx in scores[:top_k]:
            item = dict(self._catalog[idx])
            item["_score"] = score
            results.append(item)

        return results

    def search_by_keywords(
        self, keywords: list[str], top_k: int = 20
    ) -> list[dict]:
        """Search by explicit keyword list (e.g., extracted from conversation)."""
        query = " ".join(keywords)
        return self.search(query, top_k=top_k)

    def get_all_by_type(self, test_type: str) -> list[dict]:
        """Get all assessments of a specific test type."""
        if not self._ready:
            self.build_index()
        return [
            item
            for item in self._catalog
            if test_type in item.get("test_type_codes", [])
        ]

    def get_popular_assessments(self) -> list[dict]:
        """Return commonly used assessments as a baseline."""
        popular_names = [
            "occupational personality questionnaire opq32r",
            "shl verify interactive g+",
            "verify numeracy",
            "verify verbal",
            "dependability and safety instrument (dsi)",
            "global skills assessment",
            "graduate scenarios",
            "smart interview live coding",
        ]
        if not self._ready:
            self.build_index()

        results = []
        for item in self._catalog:
            if item["name"].lower() in popular_names:
                results.append(item)
        return results


# Singleton retriever instance
_retriever: Optional[AssessmentRetriever] = None


def get_retriever() -> AssessmentRetriever:
    global _retriever
    if _retriever is None:
        _retriever = AssessmentRetriever()
        _retriever.build_index()
    return _retriever
