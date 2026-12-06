from datetime import date, timedelta

import pytest

from moodtracker.models import Mood
from moodtracker.repositories import InMemoryMoodRepository
from moodtracker.services import (
    AllMoodsBadge, Badge, BadgeBook, BadgeWatcher, EntryObserver, EntrySavedEvent,
    FirstPageBadge, MonthlyBadge, MoodStatistics, MoodTrackerService, MusicLoverBadge, StorytellerBadge,
    StreakBadge,
)

TODAY = date(2026, 3, 15)


@pytest.fixture
def service():
    return MoodTrackerService(InMemoryMoodRepository(), clock=lambda: TODAY)


def stats(make_entry, n, **kw):
    return MoodStatistics([make_entry(TODAY - timedelta(days=i), **kw) for i in range(n)])


def test_badge_is_abstract():
    with pytest.raises(TypeError):
        Badge("x", "x", "x", 1)


def test_goal_must_be_positive():
    with pytest.raises(ValueError):
        StreakBadge(0)


@pytest.mark.parametrize("badge, n, kw, current, earned", [
    (FirstPageBadge(), 0, {}, 0, False),
    (FirstPageBadge(), 1, {}, 1, True),
    (StreakBadge(3), 2, {}, 2, False),
    (StreakBadge(3), 5, {}, 3, True),
    (StorytellerBadge(2), 2, {"journal": "x"}, 2, True),
    (StorytellerBadge(2), 3, {}, 0, False),
    (MusicLoverBadge(2), 2, {"urls": ["https://example.com/a"]}, 2, True),
    (AllMoodsBadge(), 3, {"mood": Mood.SAD}, 1, False),
])
def test_progress_polymorphism(make_entry, badge, n, kw, current, earned):
    p = badge.progress(stats(make_entry, n, **kw))
    assert (p.current, p.earned) == (current, earned)
    assert badge.is_earned(stats(make_entry, n, **kw)) is earned


def test_all_moods_badge(make_entry):
    entries = [make_entry(TODAY - timedelta(days=i), mood=m) for i, m in enumerate(Mood)]
    assert AllMoodsBadge().is_earned(MoodStatistics(entries))


def test_progress_percent_and_titles():
    p = StreakBadge(7).progress(MoodStatistics([]))
    assert p.percent == 0 and StreakBadge(7).title_th == "ครบสัปดาห์"
    assert StreakBadge(3).title_th == "ติดกัน 3 วัน"
    assert StreakBadge(3).description_th == "บันทึกติดกัน 3 วัน"
    assert repr(StreakBadge(3)) == "StreakBadge('streak-3')"


def test_book_rejects_duplicate_keys():
    with pytest.raises(ValueError):
        BadgeBook([StreakBadge(3), StreakBadge(3)])


def test_book_board_and_newly_earned(make_entry):
    book = BadgeBook.default()
    one = [make_entry(TODAY)]
    three = [make_entry(TODAY - timedelta(days=i)) for i in range(3)]
    assert len(book.board([])) == len(book.badges) == 6
    assert [b.key for b in book.newly_earned([], one)] == ["first-page"]
    assert [b.key for b in book.newly_earned(three[:2], three)] == ["streak-3"]
    assert book.newly_earned(three, three) == []


class Recorder(EntryObserver):
    def __init__(self):
        self.events = []

    def on_entry_saved(self, event):
        self.events.append(event)


def test_observer_is_notified_after_save(service):
    rec = Recorder()
    service.subscribe(rec)
    service.subscribe(rec)
    service.record_today(Mood.CALM)
    service.record_today(Mood.HAPPY)
    assert len(rec.events) == 2
    first, second = rec.events
    assert isinstance(first, EntrySavedEvent) and first.is_new_day
    assert first.previous_entries == () and len(first.current_entries) == 1
    assert not second.is_new_day and second.entry.mood is Mood.HAPPY


def test_observer_not_notified_when_save_fails(service):
    rec = Recorder()
    service.subscribe(rec)
    with pytest.raises(ValueError):
        service.record_today("nope")
    assert rec.events == []


def test_unsubscribe_and_type_check(service):
    rec = Recorder()
    service.subscribe(rec)
    service.unsubscribe(rec)
    service.unsubscribe(rec)
    service.record_today(Mood.CALM)
    assert rec.events == []
    with pytest.raises(TypeError):
        service.subscribe(lambda e: None)


def test_badge_watcher_reports_only_new_badges(service):
    got = []
    service.subscribe(BadgeWatcher(BadgeBook.default(), got.append))
    service.update_entry(TODAY - timedelta(days=2), Mood.CALM)
    service.update_entry(TODAY - timedelta(days=1), Mood.CALM)
    service.update_entry(TODAY, Mood.CALM)
    service.update_entry(TODAY, Mood.HAPPY)
    assert [[b.key for b in batch] for batch in got] == [["first-page"], ["streak-3"]]


def _month_entries(make_entry, year, month, days, mood=Mood.CALM):
    return [make_entry(date(year, month, d), mood) for d in range(1, days + 1)]


def test_monthly_badge_counts_only_its_month(make_entry):
    entries = _month_entries(make_entry, 2026, 2, 20) + _month_entries(make_entry, 2026, 3, 5)
    feb, mar = MonthlyBadge(2026, 2), MonthlyBadge(2026, 3)
    st = MoodStatistics(entries)
    assert feb.is_earned(st) and feb.progress(st).current == 20
    assert not mar.is_earned(st) and mar.progress(st).current == 5
    assert feb.top_mood(st) is Mood.CALM and MonthlyBadge(2025, 1).top_mood(st) is None
    assert feb.title_th == "กุมภาพันธ์ 2569" and feb.short_title == "ก.พ. 69"


def test_monthly_badge_keys_round_trip():
    badge = MonthlyBadge(2026, 12)
    assert badge.key == "month-2026-12"
    assert MonthlyBadge.from_key(badge.key).key == badge.key
    for bad in ("month-2026-13", "month-26-1", "", None, "first-page"):
        assert MonthlyBadge.from_key(bad) is None
    with pytest.raises(ValueError):
        MonthlyBadge(2026, 0)


def test_book_lists_months_newest_first(make_entry):
    book = BadgeBook.default()
    rows = book.monthly([make_entry(date(2026, 1, 10))], TODAY)
    assert [r.progress.badge.key for r in rows] == ["month-2026-03", "month-2026-02", "month-2026-01"]
    assert rows[2].mood is Mood.HAPPY and rows[0].mood is None
    assert [r.progress.badge.key for r in book.monthly([], TODAY)] == ["month-2026-03"]


def test_book_find_and_monthly_newly_earned(make_entry):
    book = BadgeBook.default()
    assert book.find("first-page").title_th == "หน้าแรก"
    assert book.find("month-2026-03").key == "month-2026-03"
    assert book.find("nope") is None
    before = _month_entries(make_entry, 2026, 3, 19)
    after = _month_entries(make_entry, 2026, 3, 20)
    assert "month-2026-03" in [b.key for b in book.newly_earned(before, after)]
