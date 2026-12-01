# Quick Note Application

A single-page note-taking application built with **Flask** and **SQLite** to demonstrate clean client-server request-response flow and persistent database storage.

## Features
- **Single-page workflow**: Write, save, search, pin, edit, and delete notes without reloading the page.
- **Persistent SQLite storage**: Notes are stored in `notes.db` with `created_at` and `updated_at` timestamps.
- **Live Request-Response status**: Header status indicator displays the latest API request and HTTP response code (e.g., `POST /api/notes -> 201`).
- **Color labels & pinning**: Categorize notes with 5 paper tints and pin important notes to the top.

## Project Structure
- `app.py` — Flask application factory, SQLite schema initialization, and REST endpoints (`/`, `/api/notes`, `/api/notes/<id>`).
- `templates/index.html` — Single-page HTML shell.
- `static/styles.css` — Responsive paper-and-ink UI styling.
- `static/app.js` — Fetch-based client state and DOM rendering.
- `tests/test_app.py` — Unit and API integration tests.

## Running Locally

```powershell
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

## Running Tests

```powershell
python -m unittest discover -s tests -v
```

