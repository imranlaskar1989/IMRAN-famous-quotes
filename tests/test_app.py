"""Automated tests for the Famous Quotes dataset, store, and Flask API."""

from __future__ import annotations

import json
from pathlib import Path
import unittest

from app import DEFAULT_DATA_PATH, create_app
from quotes_store import QuoteStore


class TestQuoteDataset(unittest.TestCase):
    def setUp(self) -> None:
        with Path(DEFAULT_DATA_PATH).open("r", encoding="utf-8") as handle:
            self.raw_quotes = json.load(handle)

    def test_has_exact_100_quotes(self) -> None:
        self.assertIsInstance(self.raw_quotes, list)
        self.assertEqual(len(self.raw_quotes), 100)

    def test_quotes_schema_and_uniqueness(self) -> None:
        ids = set()
        texts = set()

        for quote in self.raw_quotes:
            self.assertIsInstance(quote["id"], int)
            self.assertNotIn(quote["id"], ids, f"Duplicate id: {quote['id']}")
            ids.add(quote["id"])

            text = quote["text"].strip()
            self.assertTrue(text)
            normalized_text = text.casefold()
            self.assertNotIn(normalized_text, texts, f"Duplicate quote text: {text}")
            texts.add(normalized_text)

            self.assertTrue(quote["author"].strip())
            self.assertIsInstance(quote["categories"], list)
            self.assertGreaterEqual(len(quote["categories"]), 1)
            for category in quote["categories"]:
                self.assertIsInstance(category, str)
                self.assertTrue(category.strip())

        self.assertEqual(ids, set(range(1, 101)))


class TestQuoteStore(unittest.TestCase):
    def setUp(self) -> None:
        self.store = QuoteStore.from_json_file(DEFAULT_DATA_PATH)

    def test_filter_by_partial_author_case_insensitive(self) -> None:
        results = self.store.filter_quotes(author="einstein")
        self.assertGreaterEqual(len(results), 2)
        for quote in results:
            self.assertIn("einstein", quote["author"].casefold())

    def test_filter_by_category_case_insensitive(self) -> None:
        results = self.store.filter_quotes(category="wisdom")
        self.assertGreater(len(results), 0)
        for quote in results:
            categories_lower = [cat.casefold() for cat in quote["categories"]]
            self.assertIn("wisdom", categories_lower)

    def test_filter_by_author_and_category_combined(self) -> None:
        results = self.store.filter_quotes(author="Einstein", category="Science")
        self.assertGreaterEqual(len(results), 1)
        for quote in results:
            self.assertIn("einstein", quote["author"].casefold())
            self.assertIn("Science", quote["categories"])

    def test_random_quote_excludes_previous_id_when_multiple_match(self) -> None:
        einstein_quotes = self.store.filter_quotes(author="Albert Einstein")
        self.assertGreater(len(einstein_quotes), 1)
        excluded_id = einstein_quotes[0]["id"]

        for _ in range(25):
            quote, total = self.store.get_random_quote(
                author="Albert Einstein", exclude_id=excluded_id
            )
            self.assertIsNotNone(quote)
            self.assertEqual(total, len(einstein_quotes))
            self.assertNotEqual(quote["id"], excluded_id)

    def test_random_quote_returns_single_match_even_if_excluded(self) -> None:
        matches = self.store.filter_quotes(author="Ernest Hemingway")
        self.assertEqual(len(matches), 1)
        only_id = matches[0]["id"]

        quote, total = self.store.get_random_quote(
            author="Ernest Hemingway", exclude_id=only_id
        )
        self.assertIsNotNone(quote)
        self.assertEqual(total, 1)
        self.assertEqual(quote["id"], only_id)

    def test_random_quote_returns_none_when_no_matches(self) -> None:
        quote, total = self.store.get_random_quote(author="Nonexistent Author XYZ")
        self.assertIsNone(quote)
        self.assertEqual(total, 0)

    def test_metadata_counts_consistent(self) -> None:
        meta = self.store.get_metadata()
        self.assertEqual(meta["total_quotes"], 100)
        self.assertEqual(sum(a["count"] for a in meta["authors"]), 100)
        self.assertGreaterEqual(len(meta["categories"]), 10)


class TestFlaskAPI(unittest.TestCase):
    def setUp(self) -> None:
        self.app = create_app(DEFAULT_DATA_PATH)
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def test_index_returns_html(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("Famous Quotes", body)
        self.assertIn("author-input", body)
        self.assertIn("category-chips", body)

    def test_metadata_endpoint(self) -> None:
        response = self.client.get("/api/metadata")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["total_quotes"], 100)
        self.assertGreater(len(data["authors"]), 20)
        self.assertGreaterEqual(len(data["categories"]), 10)

    def test_quotes_endpoint_unfiltered_and_filtered(self) -> None:
        all_resp = self.client.get("/api/quotes")
        self.assertEqual(all_resp.status_code, 200)
        all_data = all_resp.get_json()
        self.assertEqual(all_data["total"], 100)
        self.assertEqual(len(all_data["quotes"]), 100)

        filtered_resp = self.client.get("/api/quotes?author=maya&category=Perseverance")
        self.assertEqual(filtered_resp.status_code, 200)
        filtered_data = filtered_resp.get_json()
        self.assertGreaterEqual(filtered_data["total"], 2)
        for quote in filtered_data["quotes"]:
            self.assertIn("maya", quote["author"].casefold())
            self.assertIn("Perseverance", quote["categories"])

    def test_random_quote_endpoint_success_and_404(self) -> None:
        ok_resp = self.client.get("/api/quotes/random?category=Science")
        self.assertEqual(ok_resp.status_code, 200)
        ok_data = ok_resp.get_json()
        self.assertIn("quote", ok_data)
        self.assertIn("Science", ok_data["quote"]["categories"])
        self.assertGreater(ok_data["total_matching"], 0)

        missing_resp = self.client.get("/api/quotes/random?author=DoesNotExist123")
        self.assertEqual(missing_resp.status_code, 404)
        missing_data = missing_resp.get_json()
        self.assertEqual(missing_data["total_matching"], 0)
        self.assertIn("error", missing_data)

    def test_random_quote_endpoint_ignores_invalid_exclude_id(self) -> None:
        response = self.client.get("/api/quotes/random?exclude_id=not-a-number")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("quote", data)
        self.assertEqual(data["total_matching"], 100)


if __name__ == "__main__":
    unittest.main()
