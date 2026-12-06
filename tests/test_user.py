import sqlite3

import pytest

from moodtracker.models import (
    AuthError, EmailTakenError, InvalidEmailError, MoodTrackerError, User, WeakPasswordError,
    WrongCredentialsError,
)
from moodtracker.repositories import InMemoryUserRepository, SQLiteUserRepository
from moodtracker.services import AuthService


def test_register_normalises_email_and_hashes_password():
    user = User.register("  Mook@Example.COM ", "secret-pass")
    assert user.email == "mook@example.com"
    assert user.password_hash != "secret-pass"
    assert user.password_hash.startswith("scrypt:")
    assert user.check_password("secret-pass")
    assert not user.check_password("secret-pasS")
    assert not user.check_password(None)  # type: ignore[arg-type]
    assert "scrypt" not in repr(user)


def test_password_is_private():
    user = User.register("a@b.co", "12345678")
    assert not hasattr(user, "password")
    with pytest.raises(AttributeError):
        user.__password_hash


@pytest.mark.parametrize("email", ["", "abc", "a@b", "a b@c.co", "@b.co", None, "x" * 250 + "@b.co"])
def test_bad_email(email):
    with pytest.raises(InvalidEmailError) as info:
        User.register(email, "12345678")
    assert info.value.field_key == "email"


@pytest.mark.parametrize("password", ["", "1234567", None])
def test_short_password(password):
    with pytest.raises(WeakPasswordError) as info:
        User.register("a@b.co", password)
    assert info.value.field_key == "password"
    assert "8" in info.value.message_th


def test_too_long_password():
    with pytest.raises(WeakPasswordError, match="128"):
        User.register("a@b.co", "x" * 129)


def test_user_needs_hash_and_id_once():
    with pytest.raises(ValueError):
        User("a@b.co", "")
    user = User("a@b.co", "hash")
    user.assign_id(3)
    user.assign_id(3)
    with pytest.raises(ValueError):
        user.assign_id(4)


def test_auth_errors_are_mood_tracker_errors():
    for cls in (InvalidEmailError, EmailTakenError, WrongCredentialsError):
        assert issubclass(cls, AuthError) and issubclass(cls, MoodTrackerError)
    assert WrongCredentialsError().field_key == "form"
    assert WrongCredentialsError().message_th == "อีเมลหรือรหัสผ่านไม่ถูกต้อง"


@pytest.fixture(params=["memory", "sqlite"])
def users(request, tmp_path):
    if request.param == "memory":
        return InMemoryUserRepository()
    return SQLiteUserRepository(tmp_path / "users.db")


def test_add_and_find(users):
    user = users.add(User.register("a@b.co", "12345678"))
    assert user.user_id == 1
    assert users.find_by_email("a@b.co").user_id == 1
    assert users.find_by_id(1).email == "a@b.co"
    assert users.find_by_id(1).check_password("12345678")
    assert users.find_by_email("x@y.co") is None
    assert users.find_by_id(99) is None


def test_duplicate_email(users):
    users.add(User.register("a@b.co", "12345678"))
    with pytest.raises(EmailTakenError):
        users.add(User.register("A@B.co", "different-1"))


def test_sqlite_stores_only_the_hash(tmp_path):
    db = tmp_path / "users.db"
    SQLiteUserRepository(db).add(User.register("a@b.co", "my-secret-99"))
    row = sqlite3.connect(db).execute("SELECT email, password_hash FROM users").fetchone()
    assert row[0] == "a@b.co"
    assert row[1].startswith("scrypt:") and "my-secret-99" not in row[1]


@pytest.fixture
def auth():
    return AuthService(InMemoryUserRepository())


def test_register_then_login(auth):
    made = auth.register("Mook@Example.com", "12345678")
    assert auth.login(" mook@example.com ", "12345678").user_id == made.user_id
    assert auth.get(made.user_id).email == "mook@example.com"
    assert auth.get(None) is None


def test_register_twice(auth):
    auth.register("a@b.co", "12345678")
    with pytest.raises(EmailTakenError):
        auth.register("a@b.co", "87654321")


@pytest.mark.parametrize("email, password", [
    ("a@b.co", "wrong-pass"),
    ("nobody@b.co", "12345678"),
    ("not-an-email", "12345678"),
    ("a@b.co", None),
])
def test_login_fails_with_one_message(auth, email, password):
    auth.register("a@b.co", "12345678")
    with pytest.raises(WrongCredentialsError) as info:
        auth.login(email, password)
    assert info.value.message_th == "อีเมลหรือรหัสผ่านไม่ถูกต้อง"


def test_joined_on_is_kept_by_both_repositories(tmp_path):
    from datetime import date
    for users in (InMemoryUserRepository(), SQLiteUserRepository(tmp_path / "u.db")):
        users.add(User("j@b.co", "hash", joined_on=date(2026, 9, 8)))
        assert users.find_by_id(1).joined_on == date(2026, 9, 8)
    assert User("k@b.co", "hash").joined_on == date.today()
