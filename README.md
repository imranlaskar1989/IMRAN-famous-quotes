# Famous Quotes

A lightweight web application built with **Python Flask** and **plain vanilla HTML, CSS, and ES6 JavaScript** for discovering, filtering, and browsing a curated anthology of **100 well-known quotes** across **54 authors** and **12 categories**.

---

## Features

- **Featured Random Quote**: Displays a highlighted random quote at the top of the page. Respects active author and category filters, shows the matching pool size, avoids back-to-back repeats when multiple quotes match, and automatically disables the random button when only a single quote matches.
- **Live Quote & Author Search with Autocomplete**: Case-insensitive partial-match search across both quote text and author names (debounced at `180ms`), backed by an HTML `<datalist>` populated with all authors in the dataset.
- **Category Filter Chips**: Interactive category pills displaying live quote counts (`Courage`, `Creativity`, `Happiness`, `Inspiration`, `Knowledge`, `Leadership`, `Life`, `Perseverance`, `Philosophy`, `Science`, `Success`, `Wisdom`), combinable with author search and toggleable on click.
- **Interactive Quote Grid**: Responsive card grid of all matching quotes. Click (or press `Enter`/`Space` on) any card to promote it to the featured hero section, or click any author name or category tag to filter immediately.
- **Convenience & Accessibility**:
  - One-click **Copy Quote** button on the featured hero and a **Copy to Clipboard** button on every quote card (Clipboard API with legacy fallback).
  - **Export to CSV** button to download the currently matching quotes (respecting active author and category filters) as `famous-quotes.csv`.
  - **Light / Dark Mode Toggle** in the header that switches CSS root color variables and persists the preference in `localStorage`.
  - Keyboard shortcut **`R`** to load another random quote.
  - Semantic HTML5 landmarks, ARIA live regions, focus-visible indicators, and `prefers-reduced-motion` support.

---

## Architecture

### Server-Side (Python & Flask)
- **`app.py`**: Uses the Flask application factory pattern (`create_app()`) to load the quote dataset once at startup and expose the HTML shell route (`GET /`), three JSON endpoints (`/api/metadata`, `/api/quotes`, `/api/quotes/random`), and a CSV download endpoint (`/api/quotes/export`).
- **`quotes_store.py`**: Provides `QuoteStore`, an in-memory engine that loads and validates `data/quotes.json`, precomputes sorted author/category counts, performs case-insensitive filtering, and handles non-repeating random selection (`exclude_id`).
- **`data/quotes.json`**: Static dataset of 100 validated quote objects.

### Client-Side (Vanilla HTML, CSS, JS)
- **`templates/index.html`**: Semantic HTML5 page shell with hero card, filter controls, datalist autocomplete, results grid, and empty-state containers.
- **`static/js/app.js`**: Self-contained ES6 IIFE managing client state, parallel initial hydration (`Promise.all`), debounced search, `AbortController`-based request cancellation to prevent race conditions, safe DOM rendering (`createElement` / `textContent` / `DocumentFragment`), clipboard copying, and keyboard shortcuts.
- **`static/css/styles.css`**: Plain CSS using custom properties (`:root` design tokens), responsive CSS Grid, featured card highlighting, mobile breakpoints, and reduced-motion styles.

---

## Project Structure

```text
famous-quotes/
├── app.py                  # Flask app factory, HTML view, and JSON API routes
├── quotes_store.py         # Dataset loader, validator, filter, and random engine
├── data/
│   └── quotes.json         # 100 curated quotes (54 authors, 12 categories)
├── templates/
│   └── index.html          # Semantic HTML5 frontend shell
├── static/
│   ├── css/
│   │   └── styles.css      # Plain vanilla CSS styling
│   └── js/
│       └── app.js          # Plain vanilla ES6 client logic
├── tests/
│   └── test_app.py         # Dataset, QuoteStore, and Flask API unit tests
├── requirements.txt        # Python dependencies (Flask)
└── README.md
```

---

## Getting Started

### Prerequisites

- Python **3.9+**

### Installation & Run

```bash
# Create and activate a virtual environment (skip creation if .venv already exists)
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start the Flask development server
python app.py
```

Open **`http://127.0.0.1:5000`** in your browser.

---

## API Reference

All API endpoints are `GET` routes returning `application/json`.

### `GET /`
Serves the web application (`templates/index.html`).

### `GET /api/metadata`
Returns the total number of quotes along with alphabetically sorted lists of authors and categories and their counts.

**Response (`200 OK`):**
```json
{
  "total_quotes": 100,
  "authors": [
    { "name": "Abraham Lincoln", "count": 2 },
    { "name": "Ada Lovelace", "count": 1 }
  ],
  "categories": [
    { "name": "Courage", "count": 27 },
    { "name": "Creativity", "count": 20 }
  ]
}
```

### `GET /api/quotes`
Returns quotes matching optional filter parameters.

| Query Parameter | Description |
|---|---|
| `q` | Optional case-insensitive substring match against either the quote text or the author's name. |
| `author` | Optional case-insensitive substring match against the author's name. |
| `category` | Optional case-insensitive exact match against a quote's categories (`all` is treated as no filter). |

**Example:** `GET /api/quotes?q=einstein&category=Perseverance`

**Response (`200 OK`):**
```json
{
  "quotes": [
    {
      "id": 2,
      "text": "Life is like riding a bicycle. To keep your balance, you must keep moving.",
      "author": "Albert Einstein",
      "categories": ["Life", "Perseverance", "Wisdom"]
    },
    {
      "id": 3,
      "text": "In the middle of difficulty lies opportunity.",
      "author": "Albert Einstein",
      "categories": ["Perseverance", "Inspiration", "Wisdom"]
    }
  ],
  "total": 2,
  "filters": {
    "q": "einstein",
    "author": "",
    "category": "Perseverance"
  }
}
```

### `GET /api/quotes/random`
Returns a single random quote matching the optional filters.

| Query Parameter | Description |
|---|---|
| `q` | Optional case-insensitive substring match against either the quote text or the author's name. |
| `author` | Optional case-insensitive substring match against the author's name. |
| `category` | Optional case-insensitive exact match against a quote's categories (`all` is treated as no filter). |
| `exclude_id` | Optional integer quote ID to exclude when more than one quote matches (non-integer values are ignored). |

**Example:** `GET /api/quotes/random?author=einstein&category=Perseverance&exclude_id=2`

**Response (`200 OK`):**
```json
{
  "quote": {
    "id": 3,
    "text": "In the middle of difficulty lies opportunity.",
    "author": "Albert Einstein",
    "categories": ["Perseverance", "Inspiration", "Wisdom"]
  },
  "total_matching": 2
}
```

**Response (`404 Not Found` — when no quotes match):**
```json
{
  "error": "No quotes found matching your filters.",
  "total_matching": 0
}
```

### `GET /api/quotes/export`
Downloads all quotes matching the optional `q`, `author`, and `category` filters as a UTF-8 CSV file (`famous-quotes.csv`) with columns `id,text,author,categories`.

**Example:** `GET /api/quotes/export?author=einstein&category=Perseverance`

**Response (`200 OK`, `Content-Type: text/csv; charset=utf-8`):**
```csv
id,text,author,categories
2,"Life is like riding a bicycle. To keep your balance, you must keep moving.",Albert Einstein,"Life, Perseverance, Wisdom"
3,In the middle of difficulty lies opportunity.,Albert Einstein,"Perseverance, Inspiration, Wisdom"
```

---

## Dataset Schema

Each entry in `data/quotes.json` is validated on startup by `QuoteStore._validate_quote()` and must conform to:

```json
{
  "id": 1,
  "text": "Imagination is more important than knowledge. Knowledge is limited. Imagination encircles the world.",
  "author": "Albert Einstein",
  "categories": ["Creativity", "Knowledge", "Science"]
}
```

- `id`: Unique integer (`1`–`100`).
- `text`: Non-empty string.
- `author`: Non-empty string.
- `categories`: Non-empty array of non-empty category strings.

---

## Running Tests

Run the automated `unittest` suite (19 tests covering dataset integrity, `QuoteStore` filtering/randomness, and Flask API/CSV endpoints):

```bash
.venv/bin/python -m unittest discover -s tests -v
```
