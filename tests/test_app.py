"""Automated tests for the Famous Quotes dataset, store, and Flask API."""

from __future__ import annotations

import csv
import io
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

    def test_filter_by_query_matches_text_and_author_case_insensitive(self) -> None:
        text_results = self.store.filter_quotes(query="BICYCLE")
        self.assertEqual(len(text_results), 1)
        self.assertIn("bicycle", text_results[0]["text"].casefold())

        author_results = self.store.filter_quotes(query="einstein")
        self.assertGreaterEqual(len(author_results), 2)
        for quote in author_results:
            self.assertTrue(
                "einstein" in quote["author"].casefold()
                or "einstein" in quote["text"].casefold()
            )

    def test_filter_by_query_and_category_combined(self) -> None:
        results = self.store.filter_quotes(query="imagination", category="Science")
        self.assertGreaterEqual(len(results), 2)
        for quote in results:
            self.assertIn("Science", quote["categories"])
            self.assertTrue(
                "imagination" in quote["text"].casefold()
                or "imagination" in quote["author"].casefold()
            )

    def test_random_quote_respects_query_filter(self) -> None:
        quote, total = self.store.get_random_quote(query="bicycle")
        self.assertIsNotNone(quote)
        self.assertEqual(total, 1)
        self.assertIn("bicycle", quote["text"].casefold())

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
        self.assertIn("search-input", body)
        self.assertIn("category-chips", body)
        self.assertIn("export-csv-btn", body)
        self.assertIn("theme-toggle", body)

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

        query_resp = self.client.get("/api/quotes?q=imagination&category=Science")
        self.assertEqual(query_resp.status_code, 200)
        query_data = query_resp.get_json()
        self.assertEqual(query_data["filters"]["q"], "imagination")
        self.assertGreaterEqual(query_data["total"], 2)
        for quote in query_data["quotes"]:
            self.assertIn("Science", quote["categories"])
            self.assertTrue(
                "imagination" in quote["text"].casefold()
                or "imagination" in quote["author"].casefold()
            )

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

        query_ok_resp = self.client.get("/api/quotes/random?q=bicycle")
        self.assertEqual(query_ok_resp.status_code, 200)
        query_ok_data = query_ok_resp.get_json()
        self.assertEqual(query_ok_data["total_matching"], 1)
        self.assertIn("bicycle", query_ok_data["quote"]["text"].casefold())

    def test_random_quote_endpoint_ignores_invalid_exclude_id(self) -> None:
        response = self.client.get("/api/quotes/random?exclude_id=not-a-number")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("quote", data)
        self.assertEqual(data["total_matching"], 100)

    def test_export_csv_endpoint_unfiltered_and_filtered(self) -> None:
        all_resp = self.client.get("/api/quotes/export")
        self.assertEqual(all_resp.status_code, 200)
        self.assertIn("text/csv", all_resp.content_type)
        self.assertIn(
            'attachment; filename="famous-quotes.csv"',
            all_resp.headers.get("Content-Disposition", ""),
        )
        all_rows = list(csv.DictReader(io.StringIO(all_resp.get_data(as_text=True))))
        self.assertEqual(len(all_rows), 100)
        self.assertEqual(
            list(all_rows[0].keys()), ["id", "text", "author", "categories"]
        )

        filtered_resp = self.client.get(
            "/api/quotes/export?author=einstein&category=Perseverance"
        )
        self.assertEqual(filtered_resp.status_code, 200)
        filtered_rows = list(
            csv.DictReader(io.StringIO(filtered_resp.get_data(as_text=True)))
        )
        self.assertEqual(len(filtered_rows), 2)
        for row in filtered_rows:
            self.assertIn("einstein", row["author"].casefold())
            self.assertIn("Perseverance", row["categories"])

        query_export_resp = self.client.get("/api/quotes/export?q=bicycle")
        self.assertEqual(query_export_resp.status_code, 200)
        query_rows = list(
            csv.DictReader(io.StringIO(query_export_resp.get_data(as_text=True)))
        )
        self.assertEqual(len(query_rows), 1)
        self.assertIn("bicycle", query_rows[0]["text"].casefold())

    def test_export_csv_endpoint_empty_matches_returns_header_only(self) -> None:
        resp = self.client.get("/api/quotes/export?author=DoesNotExist123")
        self.assertEqual(resp.status_code, 200)
        rows = list(csv.reader(io.StringIO(resp.get_data(as_text=True))))
        self.assertEqual(rows, [["id", "text", "author", "categories"]])


if __name__ == "__main__":
    unittest.main()
