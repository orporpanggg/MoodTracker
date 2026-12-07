import json

import pytest

from moodtracker.models import InvalidMusicUrlError
from moodtracker.services import SpotifyMetadataService

TRACK = "https://open.spotify.com/intl-th/track/4uLU6hMCjMI75M1A2tKUQC?si=abc"
CANONICAL = "https://open.spotify.com/track/4uLU6hMCjMI75M1A2tKUQC"


class FakeSpotify:
    def __init__(self, body):
        self.body = body
        self.calls = []

    def __call__(self, url):
        self.calls.append(url)
        if isinstance(self.body, Exception):
            raise self.body
        return json.dumps(self.body).encode()


def test_lookup_returns_title_and_cover():
    fetch = FakeSpotify({"title": " Never Gonna Give You Up ", "thumbnail_url": "https://i.scdn.co/a.jpg"})
    result = SpotifyMetadataService(fetch).lookup(TRACK)
    assert result == {"title": "Never Gonna Give You Up", "thumbnail_url": "https://i.scdn.co/a.jpg"}
    assert fetch.calls == ["https://open.spotify.com/oembed?url=https%3A%2F%2Fopen.spotify.com%2Ftrack%2F4uLU6hMCjMI75M1A2tKUQC"]


def test_lookup_is_cached_per_song():
    fetch = FakeSpotify({"title": "A"})
    svc = SpotifyMetadataService(fetch)
    svc.lookup(TRACK)
    svc.lookup(CANONICAL)["title"] = "changed outside"
    assert svc.lookup(TRACK)["title"] == "A"
    assert len(fetch.calls) == 1


def test_cache_drops_the_oldest_song():
    fetch = FakeSpotify({"title": "A"})
    svc = SpotifyMetadataService(fetch, cache_size=1)
    svc.lookup(CANONICAL)
    svc.lookup("https://open.spotify.com/album/1DFixLWuPkv3KT3TnV35m3")
    svc.lookup(CANONICAL)
    assert len(fetch.calls) == 3


@pytest.mark.parametrize("body, expected", [
    ({"title": "", "thumbnail_url": "http://insecure/a.jpg"}, {"title": None, "thumbnail_url": None}),
    ({"title": 5, "thumbnail_url": None}, {"title": None, "thumbnail_url": None}),
])
def test_lookup_drops_unusable_fields(body, expected):
    assert SpotifyMetadataService(FakeSpotify(body)).lookup(TRACK) == expected


def test_lookup_rejects_non_spotify_links_without_calling_out():
    fetch = FakeSpotify({"title": "A"})
    with pytest.raises(InvalidMusicUrlError):
        SpotifyMetadataService(fetch).lookup("https://youtu.be/dQw4w9WgXcQ")
    assert fetch.calls == []


@pytest.mark.parametrize("body, error", [([1, 2], ValueError), (OSError("down"), OSError)])
def test_lookup_bad_responses_raise_and_are_not_cached(body, error):
    fetch = FakeSpotify(body)
    svc = SpotifyMetadataService(fetch)
    for _ in range(2):
        with pytest.raises(error):
            svc.lookup(TRACK)
    assert len(fetch.calls) == 2


def test_cache_size_must_be_positive():
    with pytest.raises(ValueError):
        SpotifyMetadataService(FakeSpotify({}), cache_size=0)


@pytest.fixture
def fake_spotify(app):
    def use(body):
        fetch = FakeSpotify(body)
        app.extensions["spotify_metadata"] = SpotifyMetadataService(fetch)
        return fetch
    return use


def test_metadata_route_returns_json(client, fake_spotify):
    fake_spotify({"title": "Song", "thumbnail_url": "https://i.scdn.co/a.jpg"})
    res = client.get("/api/spotify-metadata", query_string={"url": TRACK})
    assert res.status_code == 200
    assert res.get_json() == {"title": "Song", "thumbnail_url": "https://i.scdn.co/a.jpg"}


@pytest.mark.parametrize("url, body, status", [
    ("https://youtu.be/dQw4w9WgXcQ", {}, 400),
    ("", {}, 400),
    (TRACK, OSError("timeout"), 502),
    (TRACK, ["not", "a", "dict"], 502),
])
def test_metadata_route_errors(client, fake_spotify, url, body, status):
    fake_spotify(body)
    res = client.get("/api/spotify-metadata", query_string={"url": url})
    assert res.status_code == status and res.get_json() == {}


def test_metadata_route_needs_login(anon_client):
    res = anon_client.get("/api/spotify-metadata", query_string={"url": TRACK})
    assert res.status_code == 401


def test_spotify_cards_ask_for_metadata(client):
    res = client.post("/entry", data={"mood": "HAPPY", "music_url": TRACK})
    page = client.get(res.headers["Location"]).get_data(as_text=True)
    assert 'data-song-metadata="/api/spotify-metadata?url=' in page
    assert "เพลงจาก Spotify" in page


def test_default_fetch_reads_a_limited_response(monkeypatch):
    from moodtracker.services import music_metadata

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self, limit):
            seen["limit"] = limit
            return b'{"title": "From network"}'

    seen = {}

    def fake_urlopen(url, timeout):
        seen.update(url=url, timeout=timeout)
        return Response()

    monkeypatch.setattr(music_metadata, "urlopen", fake_urlopen)
    assert SpotifyMetadataService().lookup(TRACK)["title"] == "From network"
    assert seen["timeout"] == 2 and seen["limit"] == music_metadata.MAX_RESPONSE_BYTES
    assert seen["url"].startswith("https://open.spotify.com/oembed?url=")
