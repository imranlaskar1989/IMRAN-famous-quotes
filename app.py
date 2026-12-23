"""Flask web application for Famous Quotes."""

from __future__ import annotations

import csv
import io
from pathlib import Path

from flask import Flask, Response, jsonify, render_template, request

from quotes_store import QuoteStore

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "quotes.json"


def _parse_int_param(raw_value: str | None) -> int | None:
    if not raw_value:
        return None
    try:
        return int(raw_value)
    except ValueError:
        return None


def _extract_filter_params() -> tuple[str, str, str]:
    query = request.args.get("q", "").strip()
    author = request.args.get("author", "").strip()
    category = request.args.get("category", "").strip()
    if category.casefold() == "all":
        category = ""
    return query, author, category


def create_app(data_path: Path | str | None = None) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    resolved_path = Path(data_path) if data_path is not None else DEFAULT_DATA_PATH
    store = QuoteStore.from_json_file(resolved_path)
    app.config["QUOTE_STORE"] = store

    @app.get("/")
    def index() -> str:
        return render_template("index.html")

    @app.get("/api/metadata")
    def api_metadata():
        return jsonify(store.get_metadata())

    @app.get("/api/quotes")
    def api_quotes():
        query, author, category = _extract_filter_params()
        quotes = store.filter_quotes(author=author, category=category, query=query)
        return jsonify(
            {
                "quotes": quotes,
                "total": len(quotes),
                "filters": {
                    "q": query,
                    "author": author,
                    "category": category,
                },
            }
        )

    @app.get("/api/quotes/export")
    def api_export_quotes_csv():
        query, author, category = _extract_filter_params()
        quotes = store.filter_quotes(author=author, category=category, query=query)

        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["id", "text", "author", "categories"])
        for quote in quotes:
            writer.writerow(
                [
                    quote["id"],
                    quote["text"],
                    quote["author"],
                    ", ".join(quote["categories"]),
                ]
            )

        return Response(
            buffer.getvalue(),
            mimetype="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": 'attachment; filename="famous-quotes.csv"'
            },
        )

    @app.get("/api/quotes/random")
    def api_random_quote():
        query, author, category = _extract_filter_params()
        exclude_id = _parse_int_param(request.args.get("exclude_id"))

        quote, total_matching = store.get_random_quote(
            author=author,
            category=category,
            exclude_id=exclude_id,
            query=query,
        )
        if quote is None:
            return (
                jsonify(
                    {
                        "error": "No quotes found matching your filters.",
                        "total_matching": 0,
                    }
                ),
                404,
            )

        return jsonify({"quote": quote, "total_matching": total_matching})

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
