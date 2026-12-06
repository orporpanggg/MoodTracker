from __future__ import annotations

import sqlite3
from abc import ABC, abstractmethod
from datetime import date, datetime
from pathlib import Path

from moodtracker.models import EmailTakenError, User

from . import schema


# Same Repository idea as MoodRepository, but for accounts.
class UserRepository(ABC):
    @abstractmethod
    def add(self, user: User) -> User:
        ...

    @abstractmethod
    def find_by_email(self, email: str) -> User | None:
        ...

    @abstractmethod
    def find_by_id(self, user_id: int) -> User | None:
        ...


class InMemoryUserRepository(UserRepository):
    def __init__(self) -> None:
        self._users: dict[int, User] = {}

    def add(self, user: User) -> User:
        if self.find_by_email(user.email):
            raise EmailTakenError()
        user.assign_id(len(self._users) + 1)
        self._users[user.user_id] = User(user.email, user.password_hash, user.user_id, user.joined_on)
        return user

    def find_by_email(self, email: str) -> User | None:
        return next((u for u in self._users.values() if u.email == email), None)

    def find_by_id(self, user_id: int) -> User | None:
        return self._users.get(user_id)


class SQLiteUserRepository(UserRepository):
    def __init__(self, db_path: str | Path) -> None:
        self._db_path = schema.prepare_path(db_path)
        schema.ensure_schema(self._db_path)

    def add(self, user: User) -> User:
        conn = schema.connect(self._db_path)
        try:
            with conn:
                cur = conn.execute(
                    "INSERT INTO users (email, password_hash, created_at) VALUES (?, ?, ?)",
                    (user.email, user.password_hash,
                     datetime.combine(user.joined_on, datetime.now().time()).isoformat(timespec="seconds")),
                )
                user_id = cur.lastrowid
                if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1:
                    conn.execute("UPDATE mood_entries SET user_id = ? WHERE user_id IS NULL", (user_id,))
        except sqlite3.IntegrityError as exc:
            raise EmailTakenError() from exc
        finally:
            conn.close()
        user.assign_id(user_id)
        return user

    def _find(self, sql: str, param) -> User | None:
        conn = schema.connect(self._db_path)
        try:
            row = conn.execute(sql, (param,)).fetchone()
        finally:
            conn.close()
        if row is None:
            return None
        return User(row["email"], row["password_hash"], row["id"],
                    date.fromisoformat(row["created_at"][:10]))

    def find_by_email(self, email: str) -> User | None:
        return self._find("SELECT * FROM users WHERE email = ?", email)

    def find_by_id(self, user_id: int) -> User | None:
        return self._find("SELECT * FROM users WHERE id = ?", user_id)
