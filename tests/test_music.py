import pytest

from moodtracker.models import (
    AppleMusic, GenericMusic, Music, MusicFactory,
    SoundCloudMusic, SpotifyMusic, YouTubeMusic,
)

URL_CASES = [
    ("https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT", SpotifyMusic),
    ("https://open.spotify.com/intl-th/track/4cOdK2wGLETKBW3PvgPWqT?si=abc123", SpotifyMusic),
    ("https://open.spotify.com/album/1DFixLWuPkv3KT3TnV35m3", SpotifyMusic),
    ("https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M?si=xyz", SpotifyMusic),
    ("https://open.spotify.com/episode/512ojhOuo1ktJprKbVcKyQ", SpotifyMusic),
    ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", YouTubeMusic),
    ("https://youtu.be/dQw4w9WgXcQ?si=Zx1", YouTubeMusic),
    ("https://music.youtube.com/watch?v=dQw4w9WgXcQ&feature=share", YouTubeMusic),
    ("https://www.youtube.com/shorts/aBcDeF12345", YouTubeMusic),
    ("https://m.youtube.com/watch?v=dQw4w9WgXcQ", YouTubeMusic),
    ("https://music.apple.com/th/album/some-album/1440857781?i=1440857786", AppleMusic),
    ("https://music.apple.com/us/playlist/todays-hits/pl.f4d106fed2bd41149aaacabb233eb5eb", AppleMusic),
    ("https://soundcloud.com/some-artist/some-track", SoundCloudMusic),
    ("https://soundcloud.com/some-artist/sets/my-set", SoundCloudMusic),
    ("https://www.deezer.com/track/3135556", GenericMusic),
    ("https://open.spotify.com/", GenericMusic),
    ("https://www.youtube.com/watch", GenericMusic),
]


def test_music_is_abstract():
    with pytest.raises(TypeError):
        Music("https://example.com")  # type: ignore[abstract]


@pytest.mark.parametrize("url, expected_cls", URL_CASES)
def test_factory_returns_correct_class(url, expected_cls):
    music = MusicFactory.create(url)
    assert type(music) is expected_cls
    assert music.url == url
    assert isinstance(music, Music)


@pytest.mark.parametrize("url, _cls", URL_CASES)
def test_embed_html_is_non_empty(url, _cls):
    html = MusicFactory.create(url).get_embed_html()
    assert isinstance(html, str) and html.strip()


@pytest.mark.parametrize("bad", [
    "http://open.spotify.com/track/abc", "ftp://x.com/a", "javascript:alert(1)",
    "not a url", "", "   ", "https://",
])
def test_non_https_rejected(bad):
    with pytest.raises(ValueError):
        MusicFactory.create(bad)


def test_spotify_embed_uses_parsed_id():
    m = MusicFactory.create("https://open.spotify.com/intl-th/track/4cOdK2wGLETKBW3PvgPWqT?si=abc")
    html = m.get_embed_html()
    assert 'src="https://open.spotify.com/embed/track/4cOdK2wGLETKBW3PvgPWqT"' in html
    assert "si=abc" not in html
    assert m.platform_name == "Spotify"


@pytest.mark.parametrize("url", [
    "https://youtu.be/dQw4w9WgXcQ", "https://music.youtube.com/watch?v=dQw4w9WgXcQ",
    "https://www.youtube.com/shorts/dQw4w9WgXcQ",
])
def test_youtube_embed_src(url):
    assert 'src="https://www.youtube.com/embed/dQw4w9WgXcQ"' in MusicFactory.create(url).get_embed_html()


def test_youtube_platform_names():
    assert MusicFactory.create("https://music.youtube.com/watch?v=abc").platform_name == "YouTube Music"
    assert MusicFactory.create("https://youtu.be/abc").platform_name == "YouTube"


def test_apple_embed_domain():
    m = MusicFactory.create("https://music.apple.com/th/album/some-album/1440857781?i=1440857786")
    assert "https://embed.music.apple.com/th/album/some-album/1440857781?i=1440857786" in m.get_embed_html()
    assert m.platform_name == "Apple Music"


def test_soundcloud_embed_is_url_encoded():
    m = MusicFactory.create("https://soundcloud.com/some-artist/some-track")
    assert "w.soundcloud.com/player/?url=https%3A%2F%2Fsoundcloud.com%2Fsome-artist%2Fsome-track" in m.get_embed_html()
    assert m.platform_name == "SoundCloud"


def test_injection_attempt_falls_back_to_escaped_link():
    url = 'https://open.spotify.com/track/abc"><script>alert(1)</script>'
    m = MusicFactory.create(url)
    assert type(m) is GenericMusic
    html = m.get_embed_html()
    assert "<script>" not in html and "<iframe" not in html
    assert "เปิดเพลง ↗" in html


def test_bad_id_not_handled():
    assert not YouTubeMusic.can_handle("https://youtu.be/<bad>")
    assert not SoundCloudMusic.can_handle("https://soundcloud.com/only-artist")


@pytest.mark.parametrize("cls, url", [
    (SpotifyMusic, "https://example.com/x"),
    (YouTubeMusic, "https://example.com/x"),
    (AppleMusic, "https://example.com/x"),
    (SoundCloudMusic, "https://example.com/x"),
])
def test_subclass_rejects_foreign_url(cls, url):
    with pytest.raises(ValueError):
        cls(url)


def test_title_display_and_to_dict():
    m = MusicFactory.create("https://youtu.be/dQw4w9WgXcQ", "  Never Gonna  ")
    assert m.title == "Never Gonna"
    assert m.display_title == "Never Gonna"
    assert m.to_dict() == {"url": "https://youtu.be/dQw4w9WgXcQ", "title": "Never Gonna", "platform": "YouTube"}
    untitled = MusicFactory.create("https://www.deezer.com/track/3135556")
    assert untitled.title is None
    assert untitled.display_title == "deezer.com/track/3135556"


def test_long_display_link_is_shortened():
    m = MusicFactory.create("https://example.com/" + "a" * 80)
    assert m.get_display_link().endswith("…") and len(m.get_display_link()) == 46


def test_equality_by_url():
    a = MusicFactory.create("https://youtu.be/abc")
    b = MusicFactory.create("https://youtu.be/abc", "x")
    assert a == b and hash(a) == hash(b)
    assert a != "https://youtu.be/abc"
    assert "YouTubeMusic" in repr(a)
