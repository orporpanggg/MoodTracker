import csv
import io
from datetime import date

import pytest

from moodtracker.models import Mood
from moodtracker.services import FutureDateError, MoodTrackerService

TODAY = date(2026, 3, 15)


@pytest.fixture
def service(memory_repo):
    return MoodTrackerService(memory_repo, clock=lambda: TODAY)


def test_record_get_update_delete(service):
    e = service.record_today("happy", "สดใส", ["https://youtu.be/abc", ""], ["เพลงเช้า"])
    assert e.entry_date == TODAY and e.entry_id is not None
    got = service.get_entry(TODAY)
    assert got.mood is Mood.HAPPY and got.journal == "สดใส"
    assert got.music_list[0].title == "เพลงเช้า"

    service.update_entry(TODAY, Mood.CALM, "เปลี่ยนใจ", [])
    got = service.get_entry(TODAY)
    assert got.mood is Mood.CALM and not got.has_music() and got.entry_id == e.entry_id

    assert service.delete_entry(TODAY) is True
    assert service.get_entry(TODAY) is None


def test_record_twice_same_day_updates(service):
    service.record_today(Mood.SAD)
    service.record_today(Mood.HAPPY)
    assert len(service.get_statistics(2026, 3).entries) == 1


def test_backdate_allowed_future_rejected(service):
    service.update_entry(date(2026, 3, 1), Mood.TIRED)
    assert service.get_entry(date(2026, 3, 1)).mood is Mood.TIRED
    with pytest.raises(FutureDateError):
        service.update_entry(date(2026, 3, 16), Mood.TIRED)


def test_invalid_input_saves_nothing(service):
    with pytest.raises(ValueError):
        service.record_today("nope")
    with pytest.raises(ValueError):
        service.record_today(Mood.HAPPY, "x" * 501)
    with pytest.raises(ValueError):
        service.record_today(Mood.HAPPY, "", ["http://insecure.com/a"])
    with pytest.raises(ValueError):
        service.record_today(Mood.HAPPY, "", ["https://youtu.be/a"] * 2)
    assert service.get_entry(TODAY) is None


def test_calendar_stats_streak_recent(service):
    for day in (10, 12, 13, 14, 15):
        service.update_entry(date(2026, 3, day), Mood.CALM)
    service.update_entry(date(2026, 2, 28), Mood.SAD)
    cal = service.get_calendar(2026, 3)
    assert cal.entry_count == 5
    assert service.get_statistics(2026, 3).total_days() == 5
    assert service.current_streak() == 4
    recent = service.recent_days(7)
    assert len(recent) == 7 and recent[-1][0] == TODAY and recent[0][0] == date(2026, 3, 9)
    assert recent[0][1] is None and recent[-1][1].mood is Mood.CALM
    prev, nxt = service.adjacent_entries(date(2026, 3, 12))
    assert prev.entry_date == date(2026, 3, 10) and nxt.entry_date == date(2026, 3, 13)
    assert service.adjacent_entries(date(2026, 2, 28))[0] is None


def test_export_csv(service):
    service.update_entry(date(2026, 3, 1), Mood.HAPPY, 'มี "คำพูด", และจุลภาค',
                         ["https://youtu.be/a", "https://open.spotify.com/track/b"])
    rows = list(csv.reader(io.StringIO(service.export_csv())))
    assert rows[0] == ["date", "mood", "mood_th", "valence", "arousal", "journal", "music_urls", "platforms"]
    assert rows[1][:5] == ["2026-03-01", "HAPPY", "มีความสุข", "2", "1"]
    assert rows[1][5] == 'มี "คำพูด", และจุลภาค'
    assert rows[1][7] == "YouTube | Spotify"


def test_default_clock(memory_repo):
    assert MoodTrackerService(memory_repo).today() == date.today()
