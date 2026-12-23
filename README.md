# Famous Quotes

A lightweight web application built with **Python Flask** and **plain vanilla HTML, CSS, and JavaScript** for discovering and searching **100 well-known quotes**.

## Features

- **Featured Random Quote**: Displays a random quote at the top that respects active author and category filters and avoids immediate repeats when multiple quotes match.
- **Author Search**: Live, case-insensitive substring search with autocomplete suggestions from all authors in the dataset.
- **Category Filters**: Interactive category chips with quote counts; combine author search and category selection seamlessly.
- **Browse & Feature**: Responsive grid of matching quotes below—click any quote card to feature it, or click an author/category pill to filter immediately.
- **Convenience**: One-click **Copy Quote** button and keyboard shortcut (`R`) for grabbing a new random quote.

## Project Structure

```text
famous-quotes/
├── app.py                  # Flask app factory, HTML view, and JSON API
├── quotes_store.py         # Dataset loader, filtering, and random selection engine
├── data/quotes.json        # 100 curated well-known quotes
├── templates/index.html    # Semantic HTML5 frontend
├── static/
│   ├── css/styles.css      # Plain vanilla CSS
│   └── js/app.js           # Plain vanilla ES6 JavaScript
├── tests/test_app.py       # Unit & API tests (unittest)
└── requirements.txt        # Python dependencies
```

## Setup & Run

```bash
# Activate the virtual environment
source .venv/bin/activate

# Install dependencies (already installed if .venv was prepared)
pip install -r requirements.txt

# Start the Flask development server
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

## Running Automated Tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```

## API Endpoints

- `GET /` — Serves the web application.
- `GET /api/metadata` — Returns total quote count plus sorted lists of authors and categories with counts.
- `GET /api/quotes?author=<text>&category=<name>` — Returns matching quotes and total count.
- `GET /api/quotes/random?author=<text>&category=<name>&exclude_id=<id>` — Returns a random matching quote (or `404` if none match).
