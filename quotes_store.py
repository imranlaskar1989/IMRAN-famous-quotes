"""Quote storage, validation, filtering, and random selection."""

from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import random
from typing import Any


class QuoteStore:
    """In-memory store backed by a JSON dataset of well-known quotes."""

    def __init__(self, quotes: list[dict[str, Any]]) -> None:
        self._quotes = [self._validate_quote(q, idx) for idx, q in enumerate(quotes)]
        self._metadata = self._build_metadata()

    @classmethod
    def from_json_file(cls, path: Path) -> "QuoteStore":
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        if not isinstance(data, list):
            raise ValueError("Quotes dataset must be a JSON array.")
        return cls(data)

    @staticmethod
    def _validate_quote(quote: dict[str, Any], index: int) -> dict[str, Any]:
        if not isinstance(quote, dict):
            raise ValueError(f"Quote at index {index} must be an object.")

        quote_id = quote.get("id")
        text = quote.get("text")
        author = quote.get("author")
        categories = quote.get("categories")

        if not isinstance(quote_id, int) or isinstance(quote_id, bool):
            raise ValueError(f"Quote at index {index} must have an integer 'id'.")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"Quote {quote_id} must have non-empty 'text'.")
        if not isinstance(author, str) or not author.strip():
            raise ValueError(f"Quote {quote_id} must have non-empty 'author'.")
        if (
            not isinstance(categories, list)
            or not categories
            or not all(isinstance(cat, str) and cat.strip() for cat in categories)
        ):
            raise ValueError(
                f"Quote {quote_id} must have a non-empty list of category strings."
            )

        return {
            "id": quote_id,
            "text": text.strip(),
            "author": author.strip(),
            "categories": [cat.strip() for cat in categories],
        }

    def _build_metadata(self) -> dict[str, Any]:
        author_counts: Counter[str] = Counter()
        category_counts: Counter[str] = Counter()

        for quote in self._quotes:
            author_counts[quote["author"]] += 1
            for category in quote["categories"]:
                category_counts[category] += 1

        authors = [
            {"name": name, "count": author_counts[name]}
            for name in sorted(author_counts, key=str.casefold)
        ]
        categories = [
            {"name": name, "count": category_counts[name]}
            for name in sorted(category_counts, key=str.casefold)
        ]

        return {
            "total_quotes": len(self._quotes),
            "authors": authors,
            "categories": categories,
        }

    @property
    def all_quotes(self) -> list[dict[str, Any]]:
        return list(self._quotes)

    def filter_quotes(
        self, author: str = "", category: str = "", query: str = ""
    ) -> list[dict[str, Any]]:
        search_query = query.strip().casefold()
        author_query = author.strip().casefold()
        category_query = category.strip().casefold()
        if category_query == "all":
            category_query = ""

        results: list[dict[str, Any]] = []
        for quote in self._quotes:
            if (
                search_query
                and search_query not in quote["text"].casefold()
                and search_query not in quote["author"].casefold()
            ):
                continue
            if author_query and author_query not in quote["author"].casefold():
                continue
            if category_query and not any(
                cat.casefold() == category_query for cat in quote["categories"]
            ):
                continue
            results.append(quote)
        return results

    def get_random_quote(
        self,
        author: str = "",
        category: str = "",
        exclude_id: int | None = None,
        query: str = "",
    ) -> tuple[dict[str, Any] | None, int]:
        matching = self.filter_quotes(
            author=author, category=category, query=query
        )
        total_matching = len(matching)
        if total_matching == 0:
            return None, 0

        candidates = matching
        if exclude_id is not None and total_matching > 1:
            filtered = [q for q in matching if q["id"] != exclude_id]
            if filtered:
                candidates = filtered

        return random.choice(candidates), total_matching

    def get_metadata(self) -> dict[str, Any]:
        return {
            "total_quotes": self._metadata["total_quotes"],
            "authors": list(self._metadata["authors"]),
            "categories": list(self._metadata["categories"]),
        }
