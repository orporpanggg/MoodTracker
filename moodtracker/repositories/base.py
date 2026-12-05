from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from moodtracker.models import MoodEntry


# Repository + Abstraction: the service only knows this interface,
# so SQLite can be swapped for in-memory (tests) or something else later.
class MoodRepository(ABC):
    @abstractmethod
    def save(self, entry: MoodEntry) -> MoodEntry:
        ...

    @abstractmethod
    def find_by_date(self, d: date) -> MoodEntry | None:
        ...

    @abstractmethod
    def find_by_month(self, year: int, month: int) -> list[MoodEntry]:
        ...

    @abstractmethod
    def find_all(self) -> list[MoodEntry]:
        ...

    @abstractmethod
    def delete(self, d: date) -> bool:
        ...
