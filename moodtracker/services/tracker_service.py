from __future__ import annotations

import csv
import io
from datetime import date, timedelta
from typing import Callable, Iterable

from moodtracker.models import (
    DuplicateMusicError, FutureDateError, InvalidMusicUrlError, Mood, MoodEntry, MusicFactory,
)
from moodtracker.repositories import MoodRepository

from .calendar import MoodCalendar
from .observers import EntryObserver, EntrySavedEvent
from .statistics import MoodStatistics

CSV_HEADER = ["date", "mood", "mood_th", "valence", "arousal", "journal", "music_urls", "platforms"]


# Facade: the routes only talk to this class.
# Dependency Injection: repo and clock come in through __init__, so tests can pass
# a fake repo and a fixed date.
# Observer (subject): subscribe() observers and they get told after every save.
class MoodTrackerService:
    def __init__(self, repo: MoodRepository, clock: Callable[[], date] = date.today) -> None:
        self._repo = repo
        self._clock = clock
        self._observers: list[EntryObserver] = []

    def subscribe(self, observer: EntryObserver) -> None:
        if not isinstance(observer, EntryObserver):
            raise TypeError("observer must be an EntryObserver")
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer: EntryObserver) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def _notify(self, event: EntrySavedEvent) -> None:
        for observer in list(self._observers):
            observer.on_entry_saved(event)

    def today(self) -> date:
        return self._clock()

    def record_today(self, mood: Mood | str, journal: str = "",
                     music_urls: Iterable[str] = (), music_titles: Iterable[str | None] = ()) -> MoodEntry:
        return self.update_entry(self.today(), mood, journal, music_urls, music_titles)

    def update_entry(self, d: date, mood: Mood | str, journal: str = "",
                     music_urls: Iterable[str] = (), music_titles: Iterable[str | None] = ()) -> MoodEntry:
        if d > self.today():
            raise FutureDateError()
        mood = mood if isinstance(mood, Mood) else Mood.from_string(mood)
        titles = list(music_titles)
        music = []
        for i, url in enumerate(music_urls):
            if not (url and url.strip()):
                continue
            title = titles[i] if i < len(titles) else None
            try:
                item = MusicFactory.create(url, title)
            except InvalidMusicUrlError as exc:
                exc.slot = i
                raise
            if any(m.url == item.url for m in music):
                raise DuplicateMusicError(slot=i)
            music.append(item)

        before = tuple(self._repo.find_all()) if self._observers else ()
        entry = self._repo.find_by_date(d)
        if entry is None:
            entry = MoodEntry(d, mood)
        else:
            entry.change_mood(mood)
        entry.write_journal(journal)
        entry.clear_music()
        for m in music:
            entry.attach_music(m)
        saved = self._repo.save(entry)
        if self._observers:
            self._notify(EntrySavedEvent(saved, before, tuple(self._repo.find_all())))
        return saved

    def delete_entry(self, d: date) -> bool:
        return self._repo.delete(d)

    def get_entry(self, d: date) -> MoodEntry | None:
        return self._repo.find_by_date(d)

    def get_calendar(self, year: int, month: int) -> MoodCalendar:
        return MoodCalendar(year, month, self._repo.find_by_month(year, month), self.today())

    def get_statistics(self, year: int, month: int) -> MoodStatistics:
        return MoodStatistics(self._repo.find_by_month(year, month))

    def all_entries(self) -> list[MoodEntry]:
        return self._repo.find_all()

    def get_overall_statistics(self) -> MoodStatistics:
        return MoodStatistics(self._repo.find_all())

    def current_streak(self) -> int:
        return MoodStatistics(self._repo.find_all()).current_streak(self.today())

    def recent_days(self, n: int = 7) -> list[tuple[date, MoodEntry | None]]:
        today = self.today()
        start = today - timedelta(days=n - 1)
        by_date = {e.entry_date: e for e in self._repo.find_all() if start <= e.entry_date <= today}
        return [(start + timedelta(days=i), by_date.get(start + timedelta(days=i))) for i in range(n)]

    def adjacent_entries(self, d: date) -> tuple[MoodEntry | None, MoodEntry | None]:
        entries = self._repo.find_all()
        before = [e for e in entries if e.entry_date < d]
        after = [e for e in entries if e.entry_date > d]
        return (before[-1] if before else None, after[0] if after else None)

    def export_csv(self) -> str:
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(CSV_HEADER)
        for e in self._repo.find_all():
            writer.writerow([
                e.entry_date.isoformat(), e.mood.name, e.mood.label_th,
                e.mood.valence, e.mood.arousal, e.journal,
                " | ".join(m.url for m in e.music_list),
                " | ".join(m.platform_name for m in e.music_list),
            ])
        return buffer.getvalue()
