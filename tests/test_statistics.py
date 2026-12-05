from datetime import date

import pytest

from moodtracker.models import Mood
from moodtracker.services import MoodStatistics


@pytest.fixture
def stats_of(make_entry):
    def _build(*items):
        entries = []
        for item in items:
            d, mood = item[0], item[1]
            urls = item[2] if len(item) > 2 else ()
            entries.append(make_entry(d, mood, urls=urls))
        return MoodStatistics(entries)
    return _build


def test_empty():
    s = MoodStatistics([])
    assert s.is_empty() and s.total_days() == 0
    assert s.most_frequent_mood() is None
    assert s.average_valence() is None
    assert s.daily_valence() == [] and s.mood_map_points() == []
    assert s.current_streak(date(2026, 3, 1)) == 0
    assert s.longest_streak() == 0
    assert s.platform_counts() == {}
    assert set(s.distribution().values()) == {0} and len(s.distribution()) == 10
    assert "ยังไม่มีบันทึก" in s.insight_message()
    assert s.negative_ratio() == 0.0


def test_most_frequent_and_tie_uses_latest(stats_of):
    s = stats_of((date(2026, 3, 1), Mood.SAD), (date(2026, 3, 2), Mood.HAPPY),
                 (date(2026, 3, 3), Mood.HAPPY), (date(2026, 3, 4), Mood.SAD))
    assert s.most_frequent_mood() is Mood.SAD
    s2 = stats_of((date(2026, 3, 4), Mood.SAD), (date(2026, 3, 1), Mood.CALM), (date(2026, 3, 2), Mood.CALM))
    assert s2.most_frequent_mood() is Mood.CALM


def test_distribution_valence_and_points(stats_of):
    s = stats_of((date(2026, 3, 2), Mood.ANGRY), (date(2026, 3, 1), Mood.ECSTATIC))
    assert s.distribution()[Mood.ANGRY] == 1 and s.distribution()[Mood.CALM] == 0
    assert s.daily_valence() == [(date(2026, 3, 1), 2), (date(2026, 3, 2), -2)]
    assert s.average_valence() == 0
    assert s.mood_map_points()[0] == {"date": "2026-03-01", "mood": "ECSTATIC", "valence": 2, "arousal": 2}


def test_streak_breaks_on_gap(stats_of):
    s = stats_of((date(2026, 3, 1), Mood.CALM), (date(2026, 3, 2), Mood.CALM),
                 (date(2026, 3, 4), Mood.CALM), (date(2026, 3, 5), Mood.CALM), (date(2026, 3, 6), Mood.CALM))
    assert s.current_streak(date(2026, 3, 6)) == 3
    assert s.current_streak(date(2026, 3, 7)) == 3
    assert s.current_streak(date(2026, 3, 8)) == 0
    assert s.current_streak(date(2026, 3, 2)) == 2
    assert s.longest_streak() == 3


def test_platform_counts(stats_of):
    s = stats_of((date(2026, 3, 1), Mood.CALM, ["https://youtu.be/a", "https://open.spotify.com/track/x"]),
                 (date(2026, 3, 2), Mood.CALM, ["https://youtu.be/b"]))
    assert s.platform_counts() == {"YouTube": 2, "Spotify": 1}
    assert list(s.platform_counts())[0] == "YouTube"


def test_insight_positive(stats_of):
    s = stats_of((date(2026, 3, 1), Mood.CALM), (date(2026, 3, 2), Mood.CALM))
    msg = s.insight_message()
    assert "สงบ" in msg and "(2 วัน)" in msg and "1323" not in msg


def test_insight_negative_suggests_hotline(stats_of):
    s = stats_of((date(2026, 3, 1), Mood.SAD), (date(2026, 3, 2), Mood.SAD), (date(2026, 3, 3), Mood.HAPPY))
    msg = s.insight_message()
    assert "เศร้า" in msg and "1323" in msg
    for word in ("ซึมเศร้า", "โรค", "วินิจฉัย"):
        assert word not in msg


def test_music_counts(stats_of):
    s = stats_of((date(2026, 3, 1), Mood.CALM, ["https://youtu.be/a", "https://youtu.be/b"]),
                 (date(2026, 3, 2), Mood.CALM))
    assert s.days_with_music() == 1
    assert s.music_total() == 2
