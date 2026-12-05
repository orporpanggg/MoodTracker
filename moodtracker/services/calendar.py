from __future__ import annotations

import calendar as _cal
from dataclasses import dataclass
from datetime import date

from moodtracker.models import MoodEntry


@dataclass(frozen=True)
class CalendarDay:
    day: int
    date: date
    entry: MoodEntry | None
    is_today: bool


class MoodCalendar:
    def __init__(self, year: int, month: int, entries: list[MoodEntry], today: date | None = None) -> None:
        if not 1 <= month <= 12:
            raise ValueError("month must be 1..12")
        if not 1 <= year <= 9999:
            raise ValueError("year out of range")
        self._year = year
        self._month = month
        self._today = today or date.today()
        self._entries = {e.entry_date: e for e in entries
                         if (e.entry_date.year, e.entry_date.month) == (year, month)}

    @property
    def year(self) -> int:
        return self._year

    @property
    def month(self) -> int:
        return self._month

    @property
    def entry_count(self) -> int:
        return len(self._entries)

    def days_in_month(self) -> int:
        return _cal.monthrange(self._year, self._month)[1]

    def elapsed_days(self) -> int:
        first = date(self._year, self._month, 1)
        if first > self._today:
            return 0
        if (self._year, self._month) == (self._today.year, self._today.month):
            return self._today.day
        return self.days_in_month()

    def weeks(self) -> list[list[CalendarDay | None]]:
        rows = []
        for week in _cal.Calendar(firstweekday=0).monthdayscalendar(self._year, self._month):
            row: list[CalendarDay | None] = []
            for day in week:
                if day == 0:
                    row.append(None)
                    continue
                d = date(self._year, self._month, day)
                row.append(CalendarDay(day, d, self._entries.get(d), d == self._today))
            rows.append(row)
        return rows

    def previous_month(self) -> tuple[int, int]:
        return (self._year - 1, 12) if self._month == 1 else (self._year, self._month - 1)

    def next_month(self) -> tuple[int, int]:
        return (self._year + 1, 1) if self._month == 12 else (self._year, self._month + 1)
