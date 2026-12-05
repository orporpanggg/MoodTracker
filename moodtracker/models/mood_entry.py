from __future__ import annotations

from datetime import date

from .errors import DuplicateMusicError, JournalTooLongError, MusicLimitError, MusicNotFoundError
from .mood import Mood
from .music import Music


# Encapsulation: every field is private. You read them through properties
# and change them only through methods that check the value first.
class MoodEntry:
    MAX_JOURNAL_LENGTH = 500
    MAX_MUSIC = 3

    def __init__(self, entry_date: date, mood: Mood, journal: str = "",
                 music_list: list[Music] | None = None, entry_id: int | None = None) -> None:
        if not isinstance(entry_date, date):
            raise ValueError("entry_date must be a date")
        self.__id = entry_id
        self.__entry_date = entry_date
        self.__mood: Mood
        self.__journal = ""
        self.__music_list: list[Music] = []
        self.change_mood(mood)
        self.write_journal(journal)
        for music in music_list or []:
            self.attach_music(music)

    @property
    def entry_id(self) -> int | None:
        return self.__id

    @property
    def entry_date(self) -> date:
        return self.__entry_date

    @property
    def mood(self) -> Mood:
        return self.__mood

    @property
    def journal(self) -> str:
        return self.__journal

    @property
    def music_list(self) -> tuple[Music, ...]:
        return tuple(self.__music_list)

    def change_mood(self, mood: Mood) -> None:
        if not isinstance(mood, Mood):
            raise ValueError("mood must be a Mood")
        self.__mood = mood

    def write_journal(self, text: str | None) -> None:
        text = (text or "").strip()
        if len(text) > self.MAX_JOURNAL_LENGTH:
            raise JournalTooLongError(self.MAX_JOURNAL_LENGTH)
        self.__journal = text

    def attach_music(self, music: Music) -> None:
        if not isinstance(music, Music):
            raise ValueError("music must be a Music object")
        if len(self.__music_list) >= self.MAX_MUSIC:
            raise MusicLimitError(self.MAX_MUSIC)
        if any(m.url == music.url for m in self.__music_list):
            raise DuplicateMusicError()
        self.__music_list.append(music)

    def remove_music(self, url: str) -> None:
        before = len(self.__music_list)
        self.__music_list = [m for m in self.__music_list if m.url != url]
        if len(self.__music_list) == before:
            raise MusicNotFoundError()

    def clear_music(self) -> None:
        self.__music_list = []

    def has_music(self) -> bool:
        return bool(self.__music_list)

    def assign_id(self, entry_id: int) -> None:
        if self.__id is not None and self.__id != entry_id:
            raise ValueError("entry already has an id")
        self.__id = entry_id

    def __repr__(self) -> str:
        return f"MoodEntry({self.__entry_date.isoformat()}, {self.__mood.name})"
