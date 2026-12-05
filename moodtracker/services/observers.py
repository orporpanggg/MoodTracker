from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from moodtracker.models import MoodEntry


@dataclass(frozen=True)
class EntrySavedEvent:
    entry: MoodEntry
    previous_entries: tuple[MoodEntry, ...]
    current_entries: tuple[MoodEntry, ...]

    @property
    def is_new_day(self) -> bool:
        return all(e.entry_date != self.entry.entry_date for e in self.previous_entries)


# Observer: anything that wants to know when an entry is saved implements this.
# The service doesn't need to know who is listening.
class EntryObserver(ABC):
    @abstractmethod
    def on_entry_saved(self, event: EntrySavedEvent) -> None:
        ...
