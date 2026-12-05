from __future__ import annotations

import sqlite3
from pathlib import Path

USERS = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL
);
"""

MOOD_ENTRIES = """
CREATE TABLE IF NOT EXISTS {name} (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER REFERENCES users(id) ON DELETE CASCADE,
    entry_date  TEXT NOT NULL,
    mood        TEXT NOT NULL,
    journal     TEXT NOT NULL DEFAULT '',
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL,
    UNIQUE (user_id, entry_date)
);
"""

MUSIC = """
CREATE TABLE IF NOT EXISTS music_attachments (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_id    INTEGER NOT NULL REFERENCES mood_entries(id) ON DELETE CASCADE,
    url         TEXT NOT NULL,
    title       TEXT,
    platform    TEXT NOT NULL,
    position    INTEGER NOT NULL
);
"""


def connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def prepare_path(db_path: str | Path) -> str:
    db_path = str(db_path)
    if db_path != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    return db_path


def _columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}


def ensure_schema(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(USERS)
        old = _columns(conn, "mood_entries")
        if old and "user_id" not in old:
            _add_owner_column(conn)
        conn.executescript(MOOD_ENTRIES.format(name="mood_entries") + MUSIC)
    finally:
        conn.close()


def _add_owner_column(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA foreign_keys = OFF")
    with conn:
        conn.executescript(
            "BEGIN;"
            + MOOD_ENTRIES.format(name="mood_entries_new")
            + "INSERT INTO mood_entries_new (id, user_id, entry_date, mood, journal, created_at, updated_at)"
              " SELECT id, NULL, entry_date, mood, journal, created_at, updated_at FROM mood_entries;"
              "DROP TABLE mood_entries;"
              "ALTER TABLE mood_entries_new RENAME TO mood_entries;"
              "COMMIT;"
        )
