import re
import sqlite3
from datetime import date

import pytest

from app import create_app
from moodtracker.repositories import SQLiteMoodRepository, SQLiteUserRepository
from tests.conftest import TEST_EMAIL, TEST_PASSWORD, login_as

TODAY = date.today()


def _post_entry(client, mood="HAPPY", journal=""):
    return client.post("/entry", data={"mood": mood, "journal": journal})


@pytest.mark.parametrize("url", ["/", "/calendar", "/stats", "/about", "/export.csv",
                                 f"/entry/{TODAY.isoformat()}"])
def test_pages_need_login(anon_client, url):
    res = anon_client.get(url)
    assert res.status_code == 302
    assert res.headers["Location"].startswith("/login?next=")


def test_next_keeps_query_string(anon_client):
    res = anon_client.get("/calendar?year=2026&month=3")
    assert "next=/calendar?year%3D2026%26month%3D3" in res.headers["Location"]


def test_api_needs_login(anon_client):
    res = anon_client.get("/api/preview-music?url=https://youtu.be/abc")
    assert res.status_code == 401 and "error" in res.get_json()


def test_static_and_404_without_login(anon_client):
    assert anon_client.get("/static/css/style.css").status_code == 200
    assert anon_client.get("/no-such-page").status_code == 404


def test_login_page_has_no_nav(anon_client):
    html = anon_client.get("/login").get_data(as_text=True)
    assert "ยินดีต้อนรับกลับมา" in html
    assert 'autocomplete="current-password"' in html
    assert "mobile-nav" not in html and "ออกจากระบบ" not in html
    html = anon_client.get("/register").get_data(as_text=True)
    assert "สร้างบัญชีใหม่" in html and 'autocomplete="new-password"' in html
    assert "อย่างน้อย 8 ตัวอักษร" in html


def test_login_then_logout(anon_client):
    res = anon_client.post("/login", data={"email": TEST_EMAIL, "password": TEST_PASSWORD})
    assert res.status_code == 302 and res.headers["Location"] == "/"
    html = anon_client.get("/profile").get_data(as_text=True)
    assert TEST_EMAIL in html and "ออกจากระบบ" in html
    res = anon_client.post("/logout")
    assert res.headers["Location"] == "/login"
    assert anon_client.get("/").status_code == 302
    with anon_client.session_transaction() as sess:
        assert "user_id" not in sess


def test_login_follows_safe_next(anon_client):
    data = {"email": TEST_EMAIL, "password": TEST_PASSWORD, "next": "/stats?year=2026&month=1"}
    assert anon_client.post("/login", data=data).headers["Location"] == "/stats?year=2026&month=1"


@pytest.mark.parametrize("evil", ["//evil.com", "https://evil.com", "/\\evil.com", "evil"])
def test_login_ignores_unsafe_next(anon_client, evil):
    data = {"email": TEST_EMAIL, "password": TEST_PASSWORD, "next": evil}
    assert anon_client.post("/login", data=data).headers["Location"] == "/"


def test_wrong_password_shows_one_message(anon_client):
    res = anon_client.post("/login", data={"email": TEST_EMAIL, "password": "nope-nope"})
    html = res.get_data(as_text=True)
    assert res.status_code == 400
    assert "อีเมลหรือรหัสผ่านไม่ถูกต้อง" in html
    assert f'value="{TEST_EMAIL}"' in html
    assert "nope-nope" not in html


def test_logged_in_user_skips_login_page(client):
    assert client.get("/login").status_code == 302
    assert client.get("/register").status_code == 302


def test_deleted_account_is_logged_out(app):
    c = login_as(app.test_client(), 999)
    assert c.get("/").status_code == 302
    with c.session_transaction() as sess:
        assert "user_id" not in sess


def test_session_changes_on_login(anon_client):
    with anon_client.session_transaction() as sess:
        sess["planted"] = "x"
    anon_client.post("/login", data={"email": TEST_EMAIL, "password": TEST_PASSWORD})
    with anon_client.session_transaction() as sess:
        assert "planted" not in sess and sess["user_id"] == 1


def test_register_logs_in_with_empty_notebook(app, client, anon_client):
    _post_entry(client, journal="ของคนแรก")
    res = anon_client.post("/register", data={"email": "new@example.com", "password": "brand-new-1"})
    assert res.status_code == 302 and res.headers["Location"] == "/"
    html = anon_client.get("/").get_data(as_text=True)
    assert "สมัครสมาชิกแล้ว" in html
    assert "new@example.com" in anon_client.get("/profile").get_data(as_text=True)
    assert "ของคนแรก" not in anon_client.get(f"/entry/{TODAY.isoformat()}").get_data(as_text=True)


@pytest.mark.parametrize("email, password, field, message", [
    ("bad-email", "12345678", "email", "รูปแบบอีเมลไม่ถูกต้อง"),
    (TEST_EMAIL, "12345678", "email", "มีบัญชีแล้ว"),
    ("ok@example.com", "short", "password", "อย่างน้อย 8 ตัว"),
])
def test_register_errors_under_the_field(anon_client, email, password, field, message):
    res = anon_client.post("/register", data={"email": email, "password": password})
    html = res.get_data(as_text=True)
    assert res.status_code == 400
    assert f'id="err-{field}"' in html and message in html
    assert f'aria-describedby="err-{field}"' in html


def test_two_people_do_not_share_pages(app, client):
    other = app.extensions["auth_service"].register("other@example.com", "other-pass-1")
    other_client = login_as(app.test_client(), other.user_id)

    _post_entry(client, "HAPPY", "ของฉัน")
    assert "ของฉัน" not in other_client.get(f"/entry/{TODAY.isoformat()}", follow_redirects=True).get_data(as_text=True)
    assert "ของฉัน" not in other_client.get("/export.csv").get_data(as_text=True)
    assert "ของฉัน" in client.get("/export.csv").get_data(as_text=True)

    assert "ได้แล้ว 0/6" in other_client.get("/").get_data(as_text=True)
    assert "ได้แล้ว 1/6" in client.get("/").get_data(as_text=True)

    _post_entry(other_client, "SAD", "ของอีกคน")
    other_client.post(f"/entry/{TODAY.isoformat()}/delete")
    assert "ของฉัน" in client.get("/export.csv").get_data(as_text=True)


@pytest.fixture
def csrf_app(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "c.db"), "SECRET_KEY": "t"})
    app.extensions["auth_service"].register(TEST_EMAIL, TEST_PASSWORD)
    return app


def _token(html: str) -> str:
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


def test_post_without_token_is_rejected(csrf_app):
    c = csrf_app.test_client()
    res = c.post("/login", data={"email": TEST_EMAIL, "password": TEST_PASSWORD})
    assert res.status_code == 400
    assert "เปิดค้างไว้นานเกินไป" in res.get_data(as_text=True)
    token = _token(c.get("/login").get_data(as_text=True))
    bad = {"email": TEST_EMAIL, "password": TEST_PASSWORD, "csrf_token": token + "x"}
    assert c.post("/login", data=bad).status_code == 400


def test_post_with_token_works_everywhere(csrf_app):
    c = csrf_app.test_client()
    token = _token(c.get("/login").get_data(as_text=True))
    res = c.post("/login", data={"email": TEST_EMAIL, "password": TEST_PASSWORD, "csrf_token": token})
    assert res.status_code == 302
    html = c.get("/").get_data(as_text=True)
    token = _token(html)
    assert html.count('name="csrf_token"') >= 1
    assert 'name="csrf_token"' in c.get("/profile").get_data(as_text=True)
    assert c.post("/entry", data={"mood": "CALM", "csrf_token": token}).status_code == 302
    assert c.post("/entry", data={"mood": "CALM"}).status_code == 400
    assert 'name="csrf_token"' in c.get(f"/entry/{TODAY.isoformat()}?confirm_delete=1").get_data(as_text=True)
    assert c.post("/logout", data={"csrf_token": token}).status_code == 302


def test_secret_key_is_made_once_and_kept(tmp_path):
    db = str(tmp_path / "inst" / "m.db")
    first = create_app({"DATABASE": db, "SECRET_KEY": None}).config["SECRET_KEY"]
    second = create_app({"DATABASE": db, "SECRET_KEY": None}).config["SECRET_KEY"]
    assert first == second and len(first) == 64
    assert (tmp_path / "inst" / "secret_key").read_text() == first


OLD_SCHEMA = """
CREATE TABLE mood_entries (id INTEGER PRIMARY KEY AUTOINCREMENT, entry_date TEXT NOT NULL UNIQUE,
    mood TEXT NOT NULL, journal TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE music_attachments (id INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_id INTEGER NOT NULL REFERENCES mood_entries(id) ON DELETE CASCADE,
    url TEXT NOT NULL, title TEXT, platform TEXT NOT NULL, position INTEGER NOT NULL);
INSERT INTO mood_entries VALUES (1, '2026-03-01', 'CALM', 'หน้าเก่า', '2026-03-01T10:00:00', '2026-03-01T10:00:00');
INSERT INTO music_attachments VALUES (1, 1, 'https://youtu.be/abc', NULL, 'YouTube', 0);
"""


def test_old_database_goes_to_the_first_account(tmp_path):
    from moodtracker.models import User
    db = tmp_path / "old.db"
    conn = sqlite3.connect(db)
    conn.executescript(OLD_SCHEMA)
    conn.close()

    users = SQLiteUserRepository(db)
    cols = {r[1] for r in sqlite3.connect(db).execute("PRAGMA table_info(mood_entries)")}
    assert "user_id" in cols

    first = users.add(User.register("first@example.com", "12345678"))
    second = users.add(User.register("second@example.com", "12345678"))
    mine = SQLiteMoodRepository(db, first.user_id).find_all()
    assert [e.journal for e in mine] == ["หน้าเก่า"]
    assert mine[0].music_list[0].platform_name == "YouTube"
    assert SQLiteMoodRepository(db, second.user_id).find_all() == []

    SQLiteMoodRepository(db, first.user_id)
    assert len(SQLiteMoodRepository(db, first.user_id).find_all()) == 1


def test_profile_shows_account_and_overall_stats(client):
    _post_entry(client, journal="วันแรก")
    html = client.get("/profile").get_data(as_text=True)
    assert TEST_EMAIL in html and "สมัครเมื่อ" in html
    assert "อารมณ์ที่เจอบ่อยที่สุด" in html and "1 วัน" in html
    assert "ออกจากระบบ" in html and 'action="/logout"' in html


def test_profile_without_entries_invites_first_entry(client):
    html = client.get("/profile").get_data(as_text=True)
    assert "ยังไม่มีบันทึก" in html and "สติกเกอร์ที่ได้" in html


def test_profile_needs_login(anon_client):
    res = anon_client.get("/profile")
    assert res.status_code == 302 and "/login" in res.headers["Location"]


def test_logout_message(client):
    res = client.post("/logout", follow_redirects=True)
    assert "ออกจากระบบแล้ว" in res.get_data(as_text=True)
