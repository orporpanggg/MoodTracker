from datetime import date, timedelta

import pytest

from app import get_progress_range
from moodtracker.models import Mood

TODAY = date.today()


@pytest.mark.parametrize(("today", "expected"), [
    (date(2026, 1, 3), (1, 5, "วันที่ 1-5 ของเดือน")),
    (date(2026, 1, 8), (6, 10, "วันที่ 6-10 ของเดือน")),
    (date(2026, 1, 14), (11, 15, "วันที่ 11-15 ของเดือน")),
    (date(2026, 1, 19), (16, 20, "วันที่ 16-20 ของเดือน")),
    (date(2026, 1, 23), (21, 25, "วันที่ 21-25 ของเดือน")),
    (date(2026, 1, 28), (26, 31, "วันที่ 26-31 ของเดือน")),
    (date(2026, 1, 31), (26, 31, "วันที่ 26-31 ของเดือน")),
    (date(2026, 4, 27), (26, 30, "วันที่ 26-30 ของเดือน")),
])
def test_get_progress_range_for_current_month(today, expected):
    assert get_progress_range(today.year, today.month, today) == expected


def test_get_progress_range_for_other_months():
    today = date(2026, 6, 12)
    assert get_progress_range(2026, 5, today) == (26, 31, "วันที่ 26-31 ของเดือน")
    assert get_progress_range(2026, 7, today) == (1, 5, "วันที่ 1-5 ของเดือน")


def svc(app):
    return app.extensions["service_for"](1)


@pytest.mark.parametrize("path", ["/", "/calendar", "/stats", "/about",
                                  "/calendar?year=2024&month=2", "/stats?year=1999&month=13",
                                  "/stats?ym=2026-1", "/calendar?selected=bad"])
def test_pages_ok(client, path):
    res = client.get(path)
    assert res.status_code == 200
    assert "Mood Tracker" in res.get_data(as_text=True)


def test_post_entry_saves_and_redirects(client, app):
    res = client.post("/entry", data={
        "mood": "happy", "journal": "วันนี้ดี",
        "music_url": ["https://youtu.be/dQw4w9WgXcQ", "", ""], "music_title": ["เพลงเช้า", "", ""],
    })
    assert res.status_code == 302
    assert res.headers["Location"].endswith(f"/entry/{TODAY.isoformat()}")
    entry = svc(app).get_entry(TODAY)
    assert entry.mood is Mood.HAPPY and entry.journal == "วันนี้ดี"
    assert entry.music_list[0].title == "เพลงเช้า"

    page = client.get(res.headers["Location"], follow_redirects=True).get_data(as_text=True)
    assert "บันทึกแล้ว" in page
    assert "https://www.youtube.com/embed/dQw4w9WgXcQ" in page
    assert "วันนี้บันทึกแล้ว" in client.get("/").get_data(as_text=True)


@pytest.mark.parametrize("data, message", [
    ({"mood": "joyful"}, "เลือกเจ้าโน้ต"),
    ({}, "เลือกเจ้าโน้ต"),
    ({"mood": "CALM", "journal": "ก" * 501}, "500"),
    ({"mood": "CALM", "music_url": "http://insecure.example/x"}, "https://"),
])
def test_invalid_post_shows_error(client, app, data, message):
    res = client.post("/entry", data=data)
    assert res.status_code == 400
    assert message in res.get_data(as_text=True)
    assert svc(app).get_entry(TODAY) is None


def test_user_text_is_escaped(client):
    client.post("/entry", data={"mood": "CALM", "journal": "<script>alert(1)</script>"})
    page = client.get(f"/entry/{TODAY.isoformat()}").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;" in page


def test_future_edit_rejected(client, app):
    future = (TODAY + timedelta(days=3)).isoformat()
    assert client.get(f"/entry/{future}/edit").status_code == 400
    res = client.post(f"/entry/{future}/edit", data={"mood": "HAPPY"})
    assert res.status_code == 400
    assert svc(app).get_entry(TODAY + timedelta(days=3)) is None
    assert client.get(f"/entry/{future}").status_code == 404


def test_backdated_edit_and_detail(client, app):
    past = TODAY - timedelta(days=5)
    res = client.get(f"/entry/{past.isoformat()}")
    assert res.status_code == 302 and res.headers["Location"].endswith("/edit")
    assert client.get(f"/entry/{past.isoformat()}/edit").status_code == 200
    res = client.post(f"/entry/{past.isoformat()}/edit", data={"mood": "SAD", "journal": "เหนื่อยใจ"})
    assert res.status_code == 302
    assert svc(app).get_entry(past).mood is Mood.SAD
    bad = client.post(f"/entry/{past.isoformat()}/edit", data={"mood": "nope"})
    assert bad.status_code == 400
    page = client.get(f"/entry/{past.isoformat()}?confirm_delete=1").get_data(as_text=True)
    assert "ลบเลย" in page
    cal = client.get(f"/calendar?year={past.year}&month={past.month}&selected={past.isoformat()}")
    assert "เหนื่อยใจ" in cal.get_data(as_text=True)


def test_delete(client, app):
    client.post("/entry", data={"mood": "ANGRY"})
    res = client.post(f"/entry/{TODAY.isoformat()}/delete")
    assert res.status_code == 302 and "/calendar" in res.headers["Location"]
    assert svc(app).get_entry(TODAY) is None


def test_bad_date_404(client):
    assert client.get("/entry/2026-13-40").status_code == 404
    assert client.get("/no-such-page").status_code == 404


def test_export_csv(client):
    client.post("/entry", data={"mood": "CALM", "journal": "ok", "music_url": "https://open.spotify.com/track/abc"})
    res = client.get("/export.csv")
    assert res.status_code == 200
    assert res.mimetype == "text/csv"
    text = res.get_data(as_text=True).lstrip("﻿")
    assert text.splitlines()[0] == "date,mood,mood_th,valence,arousal,journal,music_urls,platforms"
    assert "CALM" in text and "Spotify" in text


@pytest.mark.parametrize("url, platform", [
    ("https://open.spotify.com/intl-th/track/abc123?si=x", "Spotify"),
    ("https://youtu.be/dQw4w9WgXcQ", "YouTube"),
    ("https://music.youtube.com/watch?v=dQw4w9WgXcQ", "YouTube Music"),
    ("https://music.apple.com/th/album/some-album/1440857781?i=1440857786", "Apple Music"),
    ("https://soundcloud.com/a/b", "SoundCloud"),
    ("https://example.com/song", "ลิงก์เพลง"),
])
def test_preview_music(client, url, platform):
    res = client.get("/api/preview-music", query_string={"url": url})
    assert res.status_code == 200
    body = res.get_json()
    assert body["platform"] == platform and body["embed_html"]


def test_preview_music_invalid(client):
    res = client.get("/api/preview-music", query_string={"url": "http://x.com"})
    assert res.status_code == 400 and "error" in res.get_json()


@pytest.mark.parametrize("songs", [
    [("https://open.spotify.com/track/abc123", "embed--spotify")],
    [("https://youtu.be/dQw4w9WgXcQ", "embed--youtube"),
     ("https://music.apple.com/th/album/some-album/1440857781?i=1440857786", "embed--apple")],
    [("https://soundcloud.com/a/b", "embed--soundcloud"),
     ("https://open.spotify.com/track/abc123", "embed--spotify"),
     ("https://example.com/song", 'class="btn btn--secondary music-link" href="https://example.com/song"')],
])
def test_shared_music_player_frames(client, app, songs):
    template_marker = "<template data-music-player>"
    frame_marker = '<div class="music-card__inner music-card__frame tape-host">'
    assert frame_marker in client.get("/").get_data(as_text=True).split(template_marker)[1].split("</template>")[0]

    svc(app).update_entry(TODAY, Mood.HAPPY, music_urls=[url for url, _ in songs])
    path = f"/entry/{TODAY.isoformat()}"
    page = client.get(path).get_data(as_text=True)
    saved_cards = page.split('<div class="music-list">')[1].split("</details>")
    for card, (_, player_marker) in zip(saved_cards, songs, strict=False):
        summary, frame = card.split("</summary>")
        assert 'name="entry-music"' in summary
        assert frame_marker in frame and player_marker in frame
        assert "music-card__row" not in frame and "chip--platform" not in frame
    assert len(saved_cards) == len(songs) + 1

    edit_template = client.get(f"{path}/edit").get_data(as_text=True).split(template_marker)[1].split("</template>")[0]
    assert frame_marker in edit_template and "music-card__row" not in edit_template


@pytest.mark.parametrize("count", range(4))
def test_entry_detail_only_displays_saved_music(client, app, count):
    urls = [f"https://youtu.be/track{index}" for index in range(count)]
    svc(app).update_entry(TODAY, Mood.HAPPY, music_urls=urls)
    path = f"/entry/{TODAY.isoformat()}"
    page = client.get(path).get_data(as_text=True)
    assert f"({count}/3)" in page
    assert page.count('name="entry-music"') == count
    assert ("ยังไม่มีเพลงสำหรับวันนี้" in page) == (count == 0)
    for marker in ('name="music_url"', "data-add-music", "บันทึกเพลง", "เพลงประจำวันนี้"):
        assert marker not in page
    assert client.post(path, data={"music_url": "https://example.com/song"}).status_code == 405
    assert [song.url for song in svc(app).get_entry(TODAY).music_list] == urls


def test_edit_music_can_replace_and_remove_saved_songs(client, app):
    path = f"/entry/{TODAY.isoformat()}"
    old, keep, added = "https://youtu.be/old", "https://soundcloud.com/a/b", "https://example.com/song"
    svc(app).update_entry(TODAY, Mood.HAPPY, "journal", [old, keep], ["Old", "Keep"])
    edit_page = client.get(f"{path}/edit").get_data(as_text=True)
    assert "ยกเลิกการแก้ไข" in edit_page
    assert edit_page.count("data-slot hidden") == 1
    assert "data-music-count>2</span>/3" in edit_page
    assert 'value="Keep"' in edit_page

    response = client.post(f"{path}/edit", data={
        "mood": "HAPPY", "journal": "journal", "music_url": [keep, added],
        "music_title": ["Edited", "New"],
    })
    assert response.status_code == 302 and response.headers["Location"] == path
    preview = client.get(path).get_data(as_text=True)
    assert "Edited" in preview and "New" in preview
    assert [(song.url, song.title) for song in svc(app).get_entry(TODAY).music_list] == [
        (keep, "Edited"), (added, "New"),
    ]


def test_stats_with_data(client, app):
    for i, mood in enumerate([Mood.HAPPY, Mood.SAD, Mood.SAD]):
        svc(app).update_entry(TODAY - timedelta(days=i), mood, music_urls=["https://youtu.be/v%d" % i])
    page = client.get("/stats").get_data(as_text=True)
    assert "stats-data" in page and "โน้ตถึงตัวเอง" in page
    assert "1323" in page
    assert get_progress_range(TODAY.year, TODAY.month, TODAY)[2] in page
    assert "ข้อมูลจากบันทึกของคุณในเดือนนี้" in page
    assert '"valence": 2' in page
    assert 'class="top-mood"' in page and 'id="daily-chart"' in page
    assert page.count('<div class="num-card">') == 2
    assert "สัดส่วนอารมณ์" not in page and "วันที่บันทึก" not in page
    assert "/static/css/style.css?v=8" in page
    assert "/static/js/stats.js?v=2" in page
    assert client.get("/static/css/style.css?v=8").status_code == 200
    chart_script = client.get("/static/js/stats.js?v=2").get_data(as_text=True)
    assert "dailyValueLabels" in chart_script and "ctx.fillText(label" in chart_script
    assert "spanGaps: true" in chart_script


def test_stats_shows_actual_days_and_count_for_final_range(client, app):
    svc(app).update_entry(date(2024, 1, 31), Mood.CALM)

    page = client.get("/stats?year=2024&month=1").get_data(as_text=True)

    assert "วันที่ 26-31 ของเดือน" in page
    assert "บันทึกแล้ว 1/6" in page
    assert page.count('class="month-start__day"') + page.count('class="month-start__day is-filled"') == 6
    for day in range(26, 32):
        assert f"<span>{day}</span>" in page


def test_bad_music_url_error_sits_next_to_its_field(client, app):
    res = client.post("/entry", data={
        "mood": "CALM",
        "music_url": ["https://youtu.be/dQw4w9WgXcQ", "http://insecure.example/x"],
        "music_title": ["", ""],
    })
    page = res.get_data(as_text=True)
    assert res.status_code == 400
    assert 'id="err-music_url-1"' in page
    assert 'aria-describedby="err-music_url-1" aria-invalid="true"' in page
    assert "ลิงก์เพลงต้องขึ้นต้นด้วย https://" in page
    assert svc(app).get_entry(TODAY) is None


def test_missing_mood_error_marks_the_picker(client):
    page = client.post("/entry", data={"journal": "x"}).get_data(as_text=True)
    assert 'aria-describedby="err-mood"' in page and 'id="err-mood"' in page


def test_flash_is_a_dismissible_stamp(client):
    client.post("/entry", data={"mood": "HAPPY"})
    page = client.get(f"/entry/{TODAY.isoformat()}").get_data(as_text=True)
    assert "data-flash" in page and "data-flash-close" in page and "บันทึกแล้ว" in page


def test_empty_states_share_one_component(client):
    assert "empty-state--month" in client.get("/calendar?year=2020&month=1").get_data(as_text=True)
    assert "empty-state--missing" in client.get("/no-such-page").get_data(as_text=True)
    future = (TODAY + timedelta(days=5)).isoformat()
    assert "empty-state--future" in client.get(f"/entry/{future}/edit").get_data(as_text=True)


def test_skip_link_on_every_page(client):
    assert 'class="skip-link" href="#main"' in client.get("/about").get_data(as_text=True)


def test_preview_api_returns_thai_message_and_field(client):
    body = client.get("/api/preview-music?url=http://x.example/a").get_json()
    assert body["error"] == "ลิงก์เพลงต้องขึ้นต้นด้วย https://" and body["field"] == "music_url"


def test_duplicate_link_error_sits_on_second_slot(client):
    url = "https://youtu.be/dQw4w9WgXcQ"
    page = client.post("/entry", data={"mood": "CALM", "music_url": [url, url]}).get_data(as_text=True)
    assert 'aria-describedby="err-music_url-1" aria-invalid="true"' in page
    assert "แนบไว้แล้ว" in page


def test_first_save_shows_new_sticker_toast(client):
    client.post("/entry", data={"mood": "HAPPY"})
    page = client.get(f"/entry/{TODAY.isoformat()}").get_data(as_text=True)
    assert "ได้สติกเกอร์ใหม่" in page and "หน้าแรก" in page and "data-sticker-pop" in page
    client.post("/entry", data={"mood": "CALM"})
    assert "ได้สติกเกอร์ใหม่" not in client.get(f"/entry/{TODAY.isoformat()}").get_data(as_text=True)


def test_today_shows_sticker_board(client):
    page = client.get("/").get_data(as_text=True)
    assert "สมุดสติกเกอร์" in page and "ได้แล้ว 0/6" in page
    client.post("/entry", data={"mood": "HAPPY"})
    assert "ได้แล้ว 1/6" in client.get("/").get_data(as_text=True)


def test_today_page_shows_monthly_row(client):
    page = client.get("/").get_data(as_text=True)
    assert "ประจำเดือน" in page and "0/20" in page


def test_calendar_stops_at_this_month(client):
    nxt = (TODAY.replace(day=28) + timedelta(days=5))
    for path in (f"/calendar?year={nxt.year}&month={nxt.month}", "/calendar?year=2099&month=1"):
        res = client.get(path)
        assert res.status_code == 302 and res.headers["Location"].endswith("/calendar")
    page = client.get("/calendar").get_data(as_text=True)
    assert "is-disabled" in page and "cal-today-link" not in page
    assert 'aria-label="เดือนถัดไป"' not in page


def test_past_month_has_way_back(client):
    page = client.get("/calendar?year=2024&month=2").get_data(as_text=True)
    assert "cal-today-link" in page and "เดือนนี้</a>" in page
    assert 'aria-label="เดือนถัดไป"' in page and "is-disabled" not in page
    assert "/stats?year=2024&amp;month=2" in page


@pytest.mark.parametrize("path", ["/calendar?month=13", "/calendar?year=abc", "/calendar?ym=2026-99"])
def test_calendar_bad_month_redirects(client, path):
    res = client.get(path)
    assert res.status_code == 302 and res.headers["Location"].endswith("/calendar")


def test_future_day_is_described_for_screen_readers(client):
    page = client.get("/calendar").get_data(as_text=True)
    if TODAY.day < 28:
        assert "ยังมาไม่ถึง</span>" in page and 'aria-disabled="true"' not in page


def test_not_found_page_copy(client, anon_client):
    page = client.get("/no-such-page").get_data(as_text=True)
    assert "หน้านี้ไม่มีในสมุด" in page and "ดูปฏิทิน" in page
    anon = anon_client.get("/no-such-page")
    assert anon.status_code == 404 and "ดูปฏิทิน" not in anon.get_data(as_text=True)
    assert client.post("/about").status_code == 405


def test_server_error_page_is_thai(app, client):
    app.config["PROPAGATE_EXCEPTIONS"] = False

    @app.get("/boom")
    def boom():
        raise RuntimeError("x")

    res = client.get("/boom")
    assert res.status_code == 500 and "มีบางอย่างผิดพลาด" in res.get_data(as_text=True)
