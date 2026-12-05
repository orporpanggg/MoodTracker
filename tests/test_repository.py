import sqlite3
from datetime import date

import pytest

from moodtracker.models import Mood
from moodtracker.repositories import MoodRepository


def test_repository_is_abstract():
    with pytest.raises(TypeError):
        MoodRepository()  # type: ignore[abstract]


def test_save_and_find(any_repo, make_entry):
    e = make_entry(date(2026, 3, 1), Mood.CALM, "เงียบดี",
                   ["https://open.spotify.com/track/abc123", "https://youtu.be/xyz"])
    any_repo.save(e)
    assert e.entry_id is not None
    found = any_repo.find_by_date(date(2026, 3, 1))
    assert found.mood is Mood.CALM
    assert found.journal == "เงียบดี"
    assert [m.platform_name for m in found.music_list] == ["Spotify", "YouTube"]
    assert any_repo.find_by_date(date(2026, 3, 2)) is None


def test_save_same_date_updates(any_repo, make_entry):
    first = any_repo.save(make_entry(date(2026, 3, 1), Mood.SAD, "", ["https://youtu.be/a"]))
    second = any_repo.save(make_entry(date(2026, 3, 1), Mood.HAPPY, "ดีขึ้นแล้ว"))
    assert first.entry_id == second.entry_id
    assert len(any_repo.find_all()) == 1
    found = any_repo.find_by_date(date(2026, 3, 1))
    assert found.mood is Mood.HAPPY and not found.has_music()


def test_find_by_month_and_all(any_repo, make_entry):
    for d in [date(2026, 2, 28), date(2026, 3, 1), date(2026, 3, 31), date(2026, 4, 1), date(2025, 12, 31)]:
        any_repo.save(make_entry(d))
    march = any_repo.find_by_month(2026, 3)
    assert [e.entry_date.day for e in march] == [1, 31]
    assert len(any_repo.find_by_month(2025, 12)) == 1
    all_dates = [e.entry_date for e in any_repo.find_all()]
    assert all_dates == sorted(all_dates) and len(all_dates) == 5


def test_delete(any_repo, make_entry):
    any_repo.save(make_entry(date(2026, 3, 1), urls=["https://youtu.be/a"]))
    assert any_repo.delete(date(2026, 3, 1)) is True
    assert any_repo.find_by_date(date(2026, 3, 1)) is None
    assert any_repo.delete(date(2026, 3, 1)) is False


def test_returned_entries_are_copies(memory_repo, make_entry):
    memory_repo.save(make_entry(date(2026, 3, 1), Mood.SAD))
    got = memory_repo.find_by_date(date(2026, 3, 1))
    got.change_mood(Mood.HAPPY)
    assert memory_repo.find_by_date(date(2026, 3, 1)).mood is Mood.SAD


def test_sqlite_cascade_deletes_music(sqlite_repo, make_entry, tmp_path):
    sqlite_repo.save(make_entry(date(2026, 3, 1), urls=["https://youtu.be/a", "https://youtu.be/b"]))
    sqlite_repo.delete(date(2026, 3, 1))
    conn = sqlite3.connect(tmp_path / "test.db")
    assert conn.execute("SELECT COUNT(*) FROM music_attachments").fetchone()[0] == 0
    conn.close()


def test_sqlite_stores_platform_and_order(sqlite_repo, make_entry, tmp_path):
    sqlite_repo.save(make_entry(date(2026, 3, 1), urls=["https://soundcloud.com/a/b", "https://youtu.be/x"]))
    conn = sqlite3.connect(tmp_path / "test.db")
    rows = conn.execute("SELECT platform, position FROM music_attachments ORDER BY position").fetchall()
    conn.close()
    assert rows == [("SoundCloud", 0), ("YouTube", 1)]
