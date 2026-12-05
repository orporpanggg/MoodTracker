from datetime import date

import pytest

from moodtracker.models import Mood, MoodEntry, MusicFactory

D = date(2026, 3, 14)


def make(n):
    return [MusicFactory.create(f"https://youtu.be/vid{i}") for i in range(n)]


def test_create_and_read_properties():
    e = MoodEntry(D, Mood.HAPPY, "  วันนี้ดีมาก  ", make(2))
    assert e.entry_date == D
    assert e.mood is Mood.HAPPY
    assert e.journal == "วันนี้ดีมาก"
    assert len(e.music_list) == 2
    assert e.entry_id is None
    assert e.has_music()
    assert "HAPPY" in repr(e)


def test_journal_max_length():
    e = MoodEntry(D, Mood.CALM)
    e.write_journal("ก" * 500)
    assert len(e.journal) == 500
    with pytest.raises(ValueError):
        e.write_journal("ก" * 501)
    with pytest.raises(ValueError):
        MoodEntry(D, Mood.CALM, "x" * 501)


def test_journal_none_becomes_empty():
    e = MoodEntry(D, Mood.CALM, None)
    assert e.journal == ""


def test_attach_more_than_three_fails():
    e = MoodEntry(D, Mood.SAD, music_list=make(3))
    with pytest.raises(ValueError):
        e.attach_music(MusicFactory.create("https://youtu.be/another"))


def test_duplicate_url_fails():
    e = MoodEntry(D, Mood.SAD)
    e.attach_music(MusicFactory.create("https://youtu.be/same"))
    with pytest.raises(ValueError):
        e.attach_music(MusicFactory.create("https://youtu.be/same"))


def test_attach_non_music_fails():
    with pytest.raises(ValueError):
        MoodEntry(D, Mood.SAD).attach_music("https://youtu.be/x")


def test_music_list_cannot_be_modified_from_outside():
    e = MoodEntry(D, Mood.HAPPY, music_list=make(1))
    lst = e.music_list
    assert isinstance(lst, tuple)
    with pytest.raises(AttributeError):
        lst.append(make(1)[0])  # type: ignore[attr-defined]
    with pytest.raises(AttributeError):
        e.music_list = ()  # type: ignore[misc]
    assert len(e.music_list) == 1


def test_private_attributes_are_name_mangled():
    e = MoodEntry(D, Mood.HAPPY)
    assert not hasattr(e, "__mood")
    assert hasattr(e, "_MoodEntry__mood")


def test_no_entry_date_setter():
    e = MoodEntry(D, Mood.HAPPY)
    with pytest.raises(AttributeError):
        e.entry_date = date(2020, 1, 1)  # type: ignore[misc]
    assert e.entry_date == D


@pytest.mark.parametrize("bad", ["HAPPY", None, 3])
def test_change_mood_requires_enum(bad):
    e = MoodEntry(D, Mood.HAPPY)
    with pytest.raises(ValueError):
        e.change_mood(bad)
    e.change_mood(Mood.ANGRY)
    assert e.mood is Mood.ANGRY


def test_entry_date_must_be_date():
    with pytest.raises(ValueError):
        MoodEntry("2026-03-14", Mood.HAPPY)  # type: ignore[arg-type]


def test_remove_and_clear_music():
    e = MoodEntry(D, Mood.HAPPY, music_list=make(2))
    e.remove_music("https://youtu.be/vid0")
    assert [m.url for m in e.music_list] == ["https://youtu.be/vid1"]
    with pytest.raises(ValueError):
        e.remove_music("https://youtu.be/missing")
    e.clear_music()
    assert not e.has_music()


def test_assign_id_once():
    e = MoodEntry(D, Mood.HAPPY)
    e.assign_id(5)
    e.assign_id(5)
    assert e.entry_id == 5
    with pytest.raises(ValueError):
        e.assign_id(6)
