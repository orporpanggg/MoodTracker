from datetime import date

import pytest

from moodtracker.models import Mood
from moodtracker.services import CalendarDay, MoodCalendar


def test_leap_february(make_entry):
    cal = MoodCalendar(2024, 2, [make_entry(date(2024, 2, 29), Mood.HAPPY)], today=date(2024, 2, 29))
    days = [c for week in cal.weeks() for c in week if c]
    assert len(days) == 29 == cal.days_in_month()
    last = days[-1]
    assert last.day == 29 and last.entry.mood is Mood.HAPPY and last.is_today
    assert cal.entry_count == 1


def test_non_leap_february():
    assert MoodCalendar(2026, 2, []).days_in_month() == 28


def test_weeks_start_monday():
    first_week = MoodCalendar(2026, 3, []).weeks()[0]
    assert first_week[:6] == [None] * 6
    assert first_week[6].day == 1
    assert all(len(w) == 7 for w in MoodCalendar(2026, 3, []).weeks())


def test_year_wrap():
    dec = MoodCalendar(2025, 12, [])
    assert dec.next_month() == (2026, 1)
    assert dec.previous_month() == (2025, 11)
    jan = MoodCalendar(2026, 1, [])
    assert jan.previous_month() == (2025, 12)
    assert jan.next_month() == (2026, 2)
    assert (jan.year, jan.month) == (2026, 1)


def test_ignores_entries_of_other_months(make_entry):
    cal = MoodCalendar(2026, 3, [make_entry(date(2026, 4, 1))])
    assert cal.entry_count == 0


def test_calendar_day_is_frozen():
    cell = CalendarDay(1, date(2026, 3, 1), None, False)
    with pytest.raises(Exception):
        cell.day = 2  # type: ignore[misc]


@pytest.mark.parametrize("y, m", [(2026, 0), (2026, 13), (0, 1)])
def test_invalid_month(y, m):
    with pytest.raises(ValueError):
        MoodCalendar(y, m, [])


@pytest.mark.parametrize("y, m, expected", [(2026, 2, 28), (2026, 3, 15), (2026, 4, 0)])
def test_elapsed_days(y, m, expected):
    assert MoodCalendar(y, m, [], today=date(2026, 3, 15)).elapsed_days() == expected
