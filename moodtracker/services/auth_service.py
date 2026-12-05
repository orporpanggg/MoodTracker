from __future__ import annotations

import secrets

from moodtracker.models import EmailTakenError, InvalidEmailError, User, WrongCredentialsError
from moodtracker.repositories import UserRepository

_dummy: User | None = None


def _dummy_user() -> User:
    global _dummy
    if _dummy is None:
        _dummy = User.register("dummy@example.com", secrets.token_urlsafe(16))
    return _dummy


# Facade for accounts: routes call register() / login() and don't touch the repository.
class AuthService:
    def __init__(self, users: UserRepository) -> None:
        self._users = users

    def register(self, email: str, password: str) -> User:
        user = User.register(email, password)
        if self._users.find_by_email(user.email):
            raise EmailTakenError()
        return self._users.add(user)

    def login(self, email: str, password: str) -> User:
        try:
            email = User.normalize_email(email)
        except InvalidEmailError:
            email = None
        user = self._users.find_by_email(email) if email else None
        if user is None:
            _dummy_user().check_password(password or "")
            raise WrongCredentialsError()
        if not user.check_password(password or ""):
            raise WrongCredentialsError()
        return user

    def get(self, user_id: int | None) -> User | None:
        return self._users.find_by_id(user_id) if user_id is not None else None
