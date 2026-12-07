from __future__ import annotations

import json
from collections import OrderedDict
from typing import Callable
from urllib.parse import urlencode
from urllib.request import urlopen

from moodtracker.models.music import SpotifyMusic

OEMBED_URL = "https://open.spotify.com/oembed"
MAX_RESPONSE_BYTES = 65536


def _fetch_url(url: str) -> bytes:
    with urlopen(url, timeout=2) as response:
        return response.read(MAX_RESPONSE_BYTES)


# Encapsulation: the HTTP call and the cache stay inside this class, so routes
# only ask for a song's title and cover and never talk to Spotify themselves.
# Dependency Injection: fetch comes in through __init__, so tests need no network.
class SpotifyMetadataService:
    def __init__(self, fetch: Callable[[str], bytes] = _fetch_url, cache_size: int = 256) -> None:
        if cache_size < 1:
            raise ValueError("cache_size must be at least 1")
        self._fetch = fetch
        self._cache_size = cache_size
        self._cache: OrderedDict[str, dict[str, str | None]] = OrderedDict()

    def lookup(self, url: str) -> dict[str, str | None]:
        key = SpotifyMusic(url).canonical_url
        if key in self._cache:
            self._cache.move_to_end(key)
            return dict(self._cache[key])

        data = json.loads(self._fetch(f"{OEMBED_URL}?{urlencode({'url': key})}"))
        if not isinstance(data, dict):
            raise ValueError("Spotify returned an unexpected response")
        title = data.get("title")
        cover = data.get("thumbnail_url")
        result = {
            "title": title.strip() if isinstance(title, str) and title.strip() else None,
            "thumbnail_url": cover if isinstance(cover, str) and cover.startswith("https://") else None,
        }

        self._cache[key] = result
        if len(self._cache) > self._cache_size:
            self._cache.popitem(last=False)
        return dict(result)
