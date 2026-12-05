from datetime import date, timedelta

import pytest

from moodtracker.models import Mood, MoodEntry, MusicFactory
from moodtracker.repositories import InMemoryMoodRepository, SQLiteMoodRepository


@pytest.fixture
def memory_repo():
    return InMemoryMoodRepository()


@pytest.fixture
def sqlite_repo(tmp_path):
    return SQLiteMoodRepository(tmp_path / "test.db")


@pytest.fixture(params=["memory", "sqlite"])
def any_repo(request, tmp_path):
    if request.param == "memory":
        return InMemoryMoodRepository()
    return SQLiteMoodRepository(tmp_path / "any.db")


@pytest.fixture
def make_entry():
    def _make(d: date, mood: Mood = Mood.HAPPY, journal: str = "", urls=()):
        return MoodEntry(d, mood, journal, [MusicFactory.create(u) for u in urls])
    return _make


TEST_EMAIL = "tester@example.com"
TEST_PASSWORD = "notebook-123"


@pytest.fixture
def app(tmp_path):
    from app import create_app
    flask_app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "app.db"),
                            "SECRET_KEY": "test", "CSRF_ENABLED": False})
    flask_app.extensions["auth_service"].register(TEST_EMAIL, TEST_PASSWORD)
    return flask_app


def login_as(client, user_id: int):
    with client.session_transaction() as sess:
        sess["user_id"] = user_id
    return client


@pytest.fixture
def client(app):
    return login_as(app.test_client(), 1)


@pytest.fixture
def anon_client(app):
    return app.test_client()


def days_back(today: date, n: int) -> date:
    return today - timedelta(days=n)
