"""Flask web application for Famous Quotes."""

from __future__ import annotations

from pathlib import Path

from flask import Flask, jsonify, render_template, request

from quotes_store import QuoteStore

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "quotes.json"


def _parse_int_param(raw_value: str | None) -> int | None:
    if not raw_value:
        return None
    try:
        return int(raw_value)
    except ValueError:
        return None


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
        author = request.args.get("author", "").strip()
        category = request.args.get("category", "").strip()
        if category.casefold() == "all":
            category = ""

        quotes = store.filter_quotes(author=author, category=category)
        return jsonify(
            {
                "quotes": quotes,
                "total": len(quotes),
                "filters": {
                    "author": author,
                    "category": category,
                },
            }
        )

    @app.get("/api/quotes/random")
    def api_random_quote():
        author = request.args.get("author", "").strip()
        category = request.args.get("category", "").strip()
        if category.casefold() == "all":
            category = ""
        exclude_id = _parse_int_param(request.args.get("exclude_id"))

        quote, total_matching = store.get_random_quote(
            author=author,
            category=category,
            exclude_id=exclude_id,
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
