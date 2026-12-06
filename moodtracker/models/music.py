from __future__ import annotations

import re
from abc import ABC, abstractmethod
from html import escape
from urllib.parse import parse_qs, quote, urlparse

from .errors import InsecureMusicUrlError, InvalidMusicUrlError

SAFE_ID = re.compile(r"^[A-Za-z0-9_-]+$")


def _unreadable(platform: str) -> str:
    return f"อ่านลิงก์ {platform} นี้ไม่ได้ ลองกดแชร์ในแอปแล้วคัดลอกลิงก์มาใหม่"


def _host(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def _segments(url: str) -> list[str]:
    return [s for s in urlparse(url).path.split("/") if s]


def _iframe(src: str, title: str, css_class: str, height: int | None = None,
            allow: str = "autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture") -> str:
    height_attr = f' height="{height}"' if height else ""
    return (
        f'<iframe class="embed {css_class}" src="{escape(src)}" title="{escape(title)}"'
        f'{height_attr} loading="lazy" frameborder="0" allow="{allow}"'
        ' referrerpolicy="strict-origin-when-cross-origin"></iframe>'
    )


# Abstraction: Music is an ABC, so you can't make a plain Music().
# Each platform below inherits from it and fills in the abstract parts.
# Polymorphism: the rest of the app just calls platform_name / get_embed_html()
# and never checks which platform it got.
class Music(ABC):
    def __init__(self, url: str, title: str | None = None) -> None:
        if not isinstance(url, str):
            raise ValueError("Music URL must be a string")
        url = url.strip()
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname:
            raise InsecureMusicUrlError()
        self._url = url
        self._title = (title or "").strip() or None

    @property
    def url(self) -> str:
        return self._url

    @property
    def title(self) -> str | None:
        return self._title

    @property
    @abstractmethod
    def platform_name(self) -> str:
        ...

    @abstractmethod
    def get_embed_html(self) -> str:
        ...

    @classmethod
    @abstractmethod
    def can_handle(cls, url: str) -> bool:
        ...

    def get_display_link(self) -> str:
        parsed = urlparse(self._url)
        text = _host(self._url) + parsed.path.rstrip("/")
        return text if len(text) <= 48 else text[:45] + "…"

    @property
    def display_title(self) -> str:
        return self._title or self.get_display_link()

    def to_dict(self) -> dict:
        return {"url": self._url, "title": self._title, "platform": self.platform_name}

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Music) and other.url == self.url

    def __hash__(self) -> int:
        return hash(self._url)

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self._url!r})"


# Inheritance: shares the https check and to_dict() from Music.
class SpotifyMusic(Music):
    TYPES = ("track", "album", "playlist", "episode", "show", "artist")

    def __init__(self, url: str, title: str | None = None) -> None:
        super().__init__(url, title)
        parsed = self._parse(self._url)
        if parsed is None:
            raise InvalidMusicUrlError(_unreadable("Spotify"))
        self._content_type, self._content_id = parsed

    @classmethod
    def _parse(cls, url: str) -> tuple[str, str] | None:
        if _host(url) != "open.spotify.com":
            return None
        segs = _segments(url)
        if segs and segs[0].startswith("intl-"):
            segs = segs[1:]
        if segs and segs[0] == "embed":
            segs = segs[1:]
        if len(segs) >= 2 and segs[0] in cls.TYPES and SAFE_ID.match(segs[1]):
            return segs[0], segs[1]
        return None

    @classmethod
    def can_handle(cls, url: str) -> bool:
        return cls._parse(url) is not None

    @property
    def platform_name(self) -> str:
        return "Spotify"

    @property
    def canonical_url(self) -> str:
        return f"https://open.spotify.com/{self._content_type}/{self._content_id}"

    def get_embed_html(self) -> str:
        src = f"https://open.spotify.com/embed/{self._content_type}/{self._content_id}"
        height = 152 if self._content_type in ("track", "episode") else 352
        return _iframe(src, "Spotify player", "embed--spotify", height)


class YouTubeMusic(Music):
    HOSTS = ("youtube.com", "m.youtube.com", "music.youtube.com")

    def __init__(self, url: str, title: str | None = None) -> None:
        super().__init__(url, title)
        video_id = self._parse(self._url)
        if video_id is None:
            raise InvalidMusicUrlError(_unreadable("YouTube"))
        self._video_id = video_id
        self._is_music = _host(self._url) == "music.youtube.com"

    @classmethod
    def _parse(cls, url: str) -> str | None:
        host = _host(url)
        segs = _segments(url)
        candidate = None
        if host == "youtu.be" and segs:
            candidate = segs[0]
        elif host in cls.HOSTS:
            if segs[:1] == ["watch"]:
                candidate = (parse_qs(urlparse(url).query).get("v") or [None])[0]
            elif len(segs) >= 2 and segs[0] in ("shorts", "embed", "live"):
                candidate = segs[1]
        if candidate and SAFE_ID.match(candidate):
            return candidate
        return None

    @classmethod
    def can_handle(cls, url: str) -> bool:
        return cls._parse(url) is not None

    @property
    def platform_name(self) -> str:
        return "YouTube Music" if self._is_music else "YouTube"

    def get_embed_html(self) -> str:
        src = f"https://www.youtube.com/embed/{self._video_id}"
        return _iframe(src, "YouTube player", "embed--youtube")


class AppleMusic(Music):
    COUNTRY = re.compile(r"^[a-z]{2}$")
    TYPES = ("album", "playlist", "song", "music-video", "station")

    def __init__(self, url: str, title: str | None = None) -> None:
        super().__init__(url, title)
        parsed = self._parse(self._url)
        if parsed is None:
            raise InvalidMusicUrlError(_unreadable("Apple Music"))
        self._country, self._kind, self._slug, self._content_id, self._track_id = parsed

    @classmethod
    def _parse(cls, url: str):
        if _host(url) != "music.apple.com":
            return None
        segs = _segments(url)
        if len(segs) < 3 or not cls.COUNTRY.match(segs[0]) or segs[1] not in cls.TYPES:
            return None
        if len(segs) >= 4:
            slug, content_id = segs[2], segs[3]
        else:
            slug, content_id = "", segs[2]
        bare_id = content_id[3:] if content_id.startswith("pl.") else content_id
        if not SAFE_ID.match(bare_id):
            return None
        track = (parse_qs(urlparse(url).query).get("i") or [None])[0]
        if track is not None and not SAFE_ID.match(track):
            track = None
        return segs[0], segs[1], slug, content_id, track

    @classmethod
    def can_handle(cls, url: str) -> bool:
        return cls._parse(url) is not None

    @property
    def platform_name(self) -> str:
        return "Apple Music"

    def get_embed_html(self) -> str:
        parts = [self._country, self._kind]
        if self._slug:
            parts.append(quote(self._slug, safe=""))
        parts.append(quote(self._content_id, safe="."))
        src = "https://embed.music.apple.com/" + "/".join(parts)
        if self._track_id:
            src += f"?i={self._track_id}"
        height = 175 if (self._track_id or self._kind == "song") else 450
        return _iframe(src, "Apple Music player", "embed--apple", height,
                       allow="autoplay *; encrypted-media *; fullscreen *; clipboard-write")


class SoundCloudMusic(Music):
    HOSTS = ("soundcloud.com", "m.soundcloud.com")

    def __init__(self, url: str, title: str | None = None) -> None:
        super().__init__(url, title)
        parsed = self._parse(self._url)
        if parsed is None:
            raise InvalidMusicUrlError(_unreadable("SoundCloud"))
        self._path = parsed

    @classmethod
    def _parse(cls, url: str) -> str | None:
        if _host(url) not in cls.HOSTS:
            return None
        segs = _segments(url)
        if len(segs) < 2 or not all(SAFE_ID.match(s) for s in segs[:3]):
            return None
        return "/".join(segs[:3] if len(segs) >= 3 and segs[1] == "sets" else segs[:2])

    @classmethod
    def can_handle(cls, url: str) -> bool:
        return cls._parse(url) is not None

    @property
    def platform_name(self) -> str:
        return "SoundCloud"

    def get_embed_html(self) -> str:
        track_url = quote(f"https://soundcloud.com/{self._path}", safe="")
        src = f"https://w.soundcloud.com/player/?url={track_url}&color=%23213f95&visual=false"
        return _iframe(src, "SoundCloud player", "embed--soundcloud", 166, allow="autoplay")


# Fallback when no other platform matches the link.
class GenericMusic(Music):
    @classmethod
    def can_handle(cls, url: str) -> bool:
        return isinstance(url, str) and urlparse(url.strip()).scheme == "https"

    @property
    def platform_name(self) -> str:
        return "ลิงก์เพลง"

    def get_embed_html(self) -> str:
        return (
            f'<a class="btn btn--secondary music-link" href="{escape(self._url)}" '
            'target="_blank" rel="noopener noreferrer">เปิดเพลง ↗</a>'
        )
