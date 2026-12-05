from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Callable, Iterable, Sequence

from moodtracker.models import Mood, MoodEntry

from .observers import EntryObserver, EntrySavedEvent
from .statistics import MoodStatistics


@dataclass(frozen=True)
class BadgeProgress:
    badge: "Badge"
    current: int
    goal: int

    @property
    def earned(self) -> bool:
        return self.current >= self.goal

    @property
    def percent(self) -> int:
        return round(self.current / self.goal * 100)


# Abstraction + Inheritance: each badge subclass only says what to count (_current).
class Badge(ABC):
    tone: str = "yellow"
    icon: str = "note"

    def __init__(self, key: str, title_th: str, description_th: str, goal: int) -> None:
        if goal < 1:
            raise ValueError("goal must be at least 1")
        self._key = key
        self._title_th = title_th
        self._description_th = description_th
        self._goal = goal

    @property
    def key(self) -> str:
        return self._key

    @property
    def title_th(self) -> str:
        return self._title_th

    @property
    def description_th(self) -> str:
        return self._description_th

    @property
    def goal(self) -> int:
        return self._goal

    @abstractmethod
    def _current(self, stats: MoodStatistics) -> int:
        ...

    # Template Method: written once here, uses each subclass's _current().
    def progress(self, stats: MoodStatistics) -> BadgeProgress:
        return BadgeProgress(self, min(self._current(stats), self._goal), self._goal)

    def is_earned(self, stats: MoodStatistics) -> bool:
        return self.progress(stats).earned

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self._key!r})"


class FirstPageBadge(Badge):
    tone, icon = "blush", "journal"

    def __init__(self) -> None:
        super().__init__("first-page", "หน้าแรก", "เขียนหน้าแรกของสมุด", 1)

    def _current(self, stats: MoodStatistics) -> int:
        return stats.total_days()


class StreakBadge(Badge):
    tone, icon = "yellow", "calendar"

    def __init__(self, days: int) -> None:
        title = "ครบสัปดาห์" if days == 7 else f"ติดกัน {days} วัน"
        super().__init__(f"streak-{days}", title, f"บันทึกติดกัน {days} วัน", days)

    def _current(self, stats: MoodStatistics) -> int:
        return stats.longest_streak()


class StorytellerBadge(Badge):
    tone, icon = "mint", "edit"

    def __init__(self, days: int = 10) -> None:
        super().__init__(f"storyteller-{days}", "นักเล่าเรื่อง", f"เขียนบันทึกเล่าเรื่องครบ {days} วัน", days)

    def _current(self, stats: MoodStatistics) -> int:
        return sum(1 for e in stats.entries if e.journal)


class MusicLoverBadge(Badge):
    tone, icon = "sky", "music-solid"

    def __init__(self, songs: int = 10) -> None:
        super().__init__(f"music-{songs}", "นักสะสมเพลง", f"แนบเพลงรวมครบ {songs} เพลง", songs)

    def _current(self, stats: MoodStatistics) -> int:
        return stats.music_total()


class AllMoodsBadge(Badge):
    tone, icon = "blush", "note"

    def __init__(self) -> None:
        super().__init__("all-moods", "ครบทั้ง 10 โน้ต", "เคยบันทึกครบทุกอารมณ์", len(Mood))

    def _current(self, stats: MoodStatistics) -> int:
        return sum(1 for n in stats.distribution().values() if n)


# Polymorphism: loops over all badges and calls progress() without caring which kind.
class BadgeBook:
    def __init__(self, badges: Iterable[Badge]) -> None:
        self._badges = tuple(badges)
        keys = [b.key for b in self._badges]
        if len(keys) != len(set(keys)):
            raise ValueError("badge keys must be unique")

    @classmethod
    def default(cls) -> "BadgeBook":
        return cls([FirstPageBadge(), StreakBadge(3), StreakBadge(7),
                    StorytellerBadge(10), MusicLoverBadge(10), AllMoodsBadge()])

    @property
    def badges(self) -> tuple[Badge, ...]:
        return self._badges

    def board(self, entries: Sequence[MoodEntry]) -> list[BadgeProgress]:
        stats = MoodStatistics(list(entries))
        return [b.progress(stats) for b in self._badges]

    def earned(self, entries: Sequence[MoodEntry]) -> list[Badge]:
        return [p.badge for p in self.board(entries) if p.earned]

    def newly_earned(self, before: Sequence[MoodEntry], after: Sequence[MoodEntry]) -> list[Badge]:
        had = {b.key for b in self.earned(before)}
        return [b for b in self.earned(after) if b.key not in had]


# Observer: after a save it works out which badges are new and hands them to
# on_new_badges (the app shows a toast). Keeps Flask out of this file.
class BadgeWatcher(EntryObserver):
    def __init__(self, book: BadgeBook, on_new_badges: Callable[[list[Badge]], None]) -> None:
        self._book = book
        self._on_new_badges = on_new_badges

    def on_entry_saved(self, event: EntrySavedEvent) -> None:
        new = self._book.newly_earned(event.previous_entries, event.current_entries)
        if new:
            self._on_new_badges(new)
