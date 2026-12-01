from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from flask import Flask, g, jsonify, render_template, request

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "notes.db"
ALLOWED_COLORS = {"default", "amber", "sage", "sky", "rose"}


def utc_now_iso() -> str:
    """Return the current UTC timestamp as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()


def serialize_note(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a SQLite note row into a JSON-serializable dictionary."""
    return {
        "id": row["id"],
        "title": row["title"],
        "content": row["content"],
        "color": row["color"],
        "pinned": bool(row["pinned"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=os.environ.get("NOTES_DB_PATH", str(DEFAULT_DB_PATH)),
    )
    if test_config:
        app.config.update(test_config)

    def get_db() -> sqlite3.Connection:
        if "db" not in g:
            db_path = Path(app.config["DATABASE"])
            db_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row
            g.db = conn
        return g.db

    @app.teardown_appcontext
    def close_db(_error: BaseException | None = None) -> None:
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def init_db() -> None:
        db = get_db()
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL DEFAULT '',
                content TEXT NOT NULL,
                color TEXT NOT NULL DEFAULT 'default',
                pinned INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        db.commit()

    with app.app_context():
        init_db()

    @app.get("/")
    def index() -> str:
        """Serve the single-page Quick Note application."""
        return render_template("index.html")

    @app.get("/api/notes")
    def list_notes():
        """Return all saved notes, optionally filtered by query string `q`."""
        query = request.args.get("q", "").strip()
        db = get_db()

        if query:
            pattern = f"%{query}%"
            rows = db.execute(
                """
                SELECT id, title, content, color, pinned, created_at, updated_at
                FROM notes
                WHERE title LIKE ? OR content LIKE ?
                ORDER BY pinned DESC, updated_at DESC, id DESC
                """,
                (pattern, pattern),
            ).fetchall()
        else:
            rows = db.execute(
                """
                SELECT id, title, content, color, pinned, created_at, updated_at
                FROM notes
                ORDER BY pinned DESC, updated_at DESC, id DESC
                """
            ).fetchall()

        return jsonify({"notes": [serialize_note(row) for row in rows]}), 200

    @app.post("/api/notes")
    def create_note():
        """Validate, store, and return a newly created note."""
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "Request body must be a JSON object."}), 400

        raw_title = payload.get("title", "")
        raw_content = payload.get("content", "")
        raw_color = payload.get("color", "default")
        pinned = 1 if payload.get("pinned") else 0

        if not isinstance(raw_title, str) or not isinstance(raw_content, str):
            return jsonify({"error": "Title and content must be strings."}), 400

        title = raw_title.strip()
        content = raw_content.strip()
        color = raw_color if isinstance(raw_color, str) and raw_color in ALLOWED_COLORS else "default"

        if not content:
            return jsonify({"error": "Note content cannot be empty."}), 400

        now = utc_now_iso()
        db = get_db()
        cursor = db.execute(
            """
            INSERT INTO notes (title, content, color, pinned, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (title, content, color, pinned, now, now),
        )
        db.commit()

        row = db.execute(
            """
            SELECT id, title, content, color, pinned, created_at, updated_at
            FROM notes
            WHERE id = ?
            """,
            (cursor.lastrowid,),
        ).fetchone()

        return jsonify({"note": serialize_note(row)}), 201

    @app.patch("/api/notes/<int:note_id>")
    def update_note(note_id: int):
        """Update an existing note's title, content, color, or pinned status."""
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "Request body must be a JSON object."}), 400

        db = get_db()
        existing = db.execute(
            """
            SELECT id, title, content, color, pinned, created_at, updated_at
            FROM notes
            WHERE id = ?
            """,
            (note_id,),
        ).fetchone()

        if existing is None:
            return jsonify({"error": "Note not found."}), 404

        title = existing["title"]
        content = existing["content"]
        color = existing["color"]
        pinned = existing["pinned"]

        if "title" in payload:
            if not isinstance(payload["title"], str):
                return jsonify({"error": "Title must be a string."}), 400
            title = payload["title"].strip()

        if "content" in payload:
            if not isinstance(payload["content"], str):
                return jsonify({"error": "Content must be a string."}), 400
            content = payload["content"].strip()
            if not content:
                return jsonify({"error": "Note content cannot be empty."}), 400

        if "color" in payload:
            if not isinstance(payload["color"], str) or payload["color"] not in ALLOWED_COLORS:
                return jsonify({"error": "Invalid color selection."}), 400
            color = payload["color"]

        if "pinned" in payload:
            if not isinstance(payload["pinned"], bool):
                return jsonify({"error": "Pinned must be a boolean."}), 400
            pinned = 1 if payload["pinned"] else 0

        updated_at = utc_now_iso()
        db.execute(
            """
            UPDATE notes
            SET title = ?, content = ?, color = ?, pinned = ?, updated_at = ?
            WHERE id = ?
            """,
            (title, content, color, pinned, updated_at, note_id),
        )
        db.commit()

        updated = db.execute(
            """
            SELECT id, title, content, color, pinned, created_at, updated_at
            FROM notes
            WHERE id = ?
            """,
            (note_id,),
        ).fetchone()

        return jsonify({"note": serialize_note(updated)}), 200

    @app.delete("/api/notes/<int:note_id>")
    def delete_note(note_id: int):
        """Delete a note by ID."""
        db = get_db()
        cursor = db.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        db.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Note not found."}), 404

        return jsonify({"deleted_id": note_id}), 200

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)

