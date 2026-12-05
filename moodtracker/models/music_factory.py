from __future__ import annotations

from .errors import InvalidMusicUrlError
from .music import (
    AppleMusic,
    GenericMusic,
    Music,
    SoundCloudMusic,
    SpotifyMusic,
    YouTubeMusic,
)


# Factory: give it a link and it picks the right Music subclass.
# New platform = write a subclass and add it to the list, nothing else changes.
class MusicFactory:
    _registry: list[type[Music]] = [SpotifyMusic, YouTubeMusic, AppleMusic, SoundCloudMusic]

    @classmethod
    def create(cls, url: str, title: str | None = None) -> Music:
        if not isinstance(url, str) or not url.strip():
            raise InvalidMusicUrlError("ยังไม่ได้ใส่ลิงก์เพลง")
        url = url.strip()
        for music_cls in cls._registry:
            if music_cls.can_handle(url):
                return music_cls(url, title)
        return GenericMusic(url, title)
