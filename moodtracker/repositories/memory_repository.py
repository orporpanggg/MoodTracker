from __future__ import annotations

from datetime import date

from moodtracker.models import MoodEntry

from .base import MoodRepository


def _copy(entry: MoodEntry) -> MoodEntry:
    return MoodEntry(entry.entry_date, entry.mood, entry.journal,
                     list(entry.music_list), entry.entry_id)


# Inheritance: same interface, kept in a dict. Used in tests.
class InMemoryMoodRepository(MoodRepository):
    def __init__(self) -> None:
        super().__init__()
        self._entries: dict[date, MoodEntry] = {}
        self._next_id = 1

    def save(self, entry: MoodEntry) -> MoodEntry:
        existing = self._entries.get(entry.entry_date)
        if existing is not None:
            entry.assign_id(existing.entry_id)
        elif entry.entry_id is None:
            entry.assign_id(self._next_id)
            self._next_id += 1
        self._entries[entry.entry_date] = _copy(entry)
        return entry

    def find_by_date(self, d: date) -> MoodEntry | None:
        entry = self._entries.get(d)
        return _copy(entry) if entry else None

    def find_by_month(self, year: int, month: int) -> list[MoodEntry]:
        return [e for e in self.find_all() if (e.entry_date.year, e.entry_date.month) == (year, month)]

    def find_all(self) -> list[MoodEntry]:
        return [_copy(self._entries[d]) for d in sorted(self._entries)]

    def delete(self, d: date) -> bool:
        return self._entries.pop(d, None) is not None
