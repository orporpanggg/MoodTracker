from __future__ import annotations

import sqlite3
from datetime import date, datetime
from pathlib import Path

from moodtracker.models import Mood, MoodEntry, MusicFactory

from . import schema
from .base import MoodRepository

# Inheritance: the real storage. Every query is filtered by user_id,
# so one person's repository can't see anyone else's pages.
class SQLiteMoodRepository(MoodRepository):
    def __init__(self, db_path: str | Path, user_id: int | None = None) -> None:
        super().__init__()
        self._db_path = schema.prepare_path(db_path)
        self._user_id = user_id
        schema.ensure_schema(self._db_path)

    @property
    def user_id(self) -> int | None:
        return self._user_id

    def _connect(self) -> sqlite3.Connection:
        return schema.connect(self._db_path)

    def _row_to_entry(self, row: sqlite3.Row, conn: sqlite3.Connection) -> MoodEntry:
        music_rows = conn.execute(
            "SELECT url, title FROM music_attachments WHERE entry_id = ? ORDER BY position",
            (row["id"],),
        ).fetchall()
        music = [MusicFactory.create(m["url"], m["title"]) for m in music_rows]
        return MoodEntry(
            date.fromisoformat(row["entry_date"]),
            Mood.from_string(row["mood"]),
            row["journal"],
            music,
            row["id"],
        )

    def _query(self, sql: str, params: tuple = ()) -> list[MoodEntry]:
        conn = self._connect()
        try:
            rows = conn.execute(sql, params).fetchall()
            return [self._row_to_entry(r, conn) for r in rows]
        finally:
            conn.close()

    def save(self, entry: MoodEntry) -> MoodEntry:
        now = datetime.now().isoformat(timespec="seconds")
        key = entry.entry_date.isoformat()
        conn = self._connect()
        try:
            with conn:
                row = conn.execute("SELECT id FROM mood_entries WHERE user_id IS ? AND entry_date = ?",
                                   (self._user_id, key)).fetchone()
                if row:
                    entry_id = row["id"]
                    conn.execute(
                        "UPDATE mood_entries SET mood = ?, journal = ?, updated_at = ? WHERE id = ?",
                        (entry.mood.name, entry.journal, now, entry_id),
                    )
                    conn.execute("DELETE FROM music_attachments WHERE entry_id = ?", (entry_id,))
                else:
                    cur = conn.execute(
                        "INSERT INTO mood_entries (user_id, entry_date, mood, journal, created_at, updated_at)"
                        " VALUES (?, ?, ?, ?, ?, ?)",
                        (self._user_id, key, entry.mood.name, entry.journal, now, now),
                    )
                    entry_id = cur.lastrowid
                conn.executemany(
                    "INSERT INTO music_attachments (entry_id, url, title, platform, position)"
                    " VALUES (?, ?, ?, ?, ?)",
                    [(entry_id, m.url, m.title, m.platform_name, i) for i, m in enumerate(entry.music_list)],
                )
        finally:
            conn.close()
        entry.assign_id(entry_id)
        return entry

    def find_by_date(self, d: date) -> MoodEntry | None:
        found = self._query("SELECT * FROM mood_entries WHERE user_id IS ? AND entry_date = ?",
                            (self._user_id, d.isoformat()))
        return found[0] if found else None

    def find_by_month(self, year: int, month: int) -> list[MoodEntry]:
        start = date(year, month, 1)
        end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
        return self._query(
            "SELECT * FROM mood_entries WHERE user_id IS ? AND entry_date >= ? AND entry_date < ?"
            " ORDER BY entry_date",
            (self._user_id, start.isoformat(), end.isoformat()),
        )

    def find_all(self) -> list[MoodEntry]:
        return self._query("SELECT * FROM mood_entries WHERE user_id IS ? ORDER BY entry_date", (self._user_id,))

    def delete(self, d: date) -> bool:
        conn = self._connect()
        try:
            with conn:
                cur = conn.execute("DELETE FROM mood_entries WHERE user_id IS ? AND entry_date = ?",
                                   (self._user_id, d.isoformat()))
            return cur.rowcount > 0
        finally:
            conn.close()
