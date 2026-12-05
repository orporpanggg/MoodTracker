from datetime import date

import pytest

from moodtracker.models import (
    DuplicateMusicError, FutureDateError, InsecureMusicUrlError, InvalidMoodError,
    InvalidMusicUrlError, JournalTooLongError, Mood, MoodEntry, MoodTrackerError,
    MusicFactory, MusicLimitError, MusicNotFoundError, SpotifyMusic,
)
from moodtracker.repositories import InMemoryMoodRepository
from moodtracker.services import MoodTrackerService

TODAY = date(2026, 3, 15)
YT = "https://youtu.be/dQw4w9WgXcQ"


@pytest.fixture
def service():
    return MoodTrackerService(InMemoryMoodRepository(), clock=lambda: TODAY)


@pytest.mark.parametrize("cls", [
    InvalidMoodError, JournalTooLongError, FutureDateError, MusicLimitError,
    InvalidMusicUrlError, InsecureMusicUrlError, DuplicateMusicError, MusicNotFoundError,
])
def test_every_error_is_a_mood_tracker_error_and_a_value_error(cls):
    assert issubclass(cls, MoodTrackerError)
    assert issubclass(cls, ValueError)


def test_url_errors_share_a_parent():
    for cls in (InsecureMusicUrlError, DuplicateMusicError, MusicNotFoundError):
        assert issubclass(cls, InvalidMusicUrlError)


@pytest.mark.parametrize("error, field, text", [
    (InvalidMoodError(), "mood", "เลือกเจ้าโน้ต"),
    (JournalTooLongError(500), "journal", "500"),
    (FutureDateError(), "form", "ล่วงหน้า"),
    (MusicLimitError(3), "form", "3 เพลง"),
    (InvalidMusicUrlError(), "music_url", "ลิงก์เพลง"),
    (InsecureMusicUrlError(slot=2), "music_url-2", "https://"),
    (DuplicateMusicError(slot=0), "music_url-0", "แนบไว้แล้ว"),
])
def test_polymorphic_field_and_message(error, field, text):
    assert error.field_key == field
    assert text in error.message_th
    assert str(error) == error.message_th


def test_custom_message_overrides_default():
    assert InvalidMoodError("ลองใหม่").message_th == "ลองใหม่"


def test_models_raise_specific_errors():
    with pytest.raises(InvalidMoodError):
        Mood.from_string("joyful")
    with pytest.raises(InvalidMoodError):
        Mood.from_string("")
    with pytest.raises(InsecureMusicUrlError):
        MusicFactory.create("http://open.spotify.com/track/abc")
    with pytest.raises(InvalidMusicUrlError):
        MusicFactory.create("   ")
    with pytest.raises(InvalidMusicUrlError, match="Spotify"):
        SpotifyMusic("https://example.com/not-spotify")
    entry = MoodEntry(TODAY, Mood.CALM)
    with pytest.raises(JournalTooLongError):
        entry.write_journal("ก" * 501)
    entry.attach_music(MusicFactory.create(YT))
    with pytest.raises(DuplicateMusicError):
        entry.attach_music(MusicFactory.create(YT))
    with pytest.raises(MusicNotFoundError):
        entry.remove_music("https://example.com/none")
    for i in range(2):
        entry.attach_music(MusicFactory.create(f"https://example.com/{i}"))
    with pytest.raises(MusicLimitError):
        entry.attach_music(MusicFactory.create("https://example.com/x"))


def test_programming_mistakes_are_not_user_errors():
    with pytest.raises(ValueError) as info:
        MoodEntry(TODAY, "CALM")
    assert not isinstance(info.value, MoodTrackerError)


def test_service_tags_the_bad_slot(service):
    with pytest.raises(InsecureMusicUrlError) as info:
        service.record_today(Mood.CALM, "", [YT, "", "http://insecure.example/x"])
    assert info.value.field_key == "music_url-2"


def test_service_tags_duplicate_slot(service):
    with pytest.raises(DuplicateMusicError) as info:
        service.record_today(Mood.CALM, "", [YT, YT])
    assert info.value.field_key == "music_url-1"
    assert service.get_entry(TODAY) is None


def test_service_future_date(service):
    with pytest.raises(FutureDateError):
        service.update_entry(date(2026, 3, 16), Mood.CALM)
