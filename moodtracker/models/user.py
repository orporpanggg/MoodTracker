from __future__ import annotations

import re
from datetime import date

from werkzeug.security import check_password_hash, generate_password_hash

from .errors import InvalidEmailError, WeakPasswordError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# Encapsulation: email, hash, id and sign-up date are private (__).
# We never keep the real password, only its hash, and the only thing you can
# do with it from outside is ask check_password().
class User:
    MIN_PASSWORD_LENGTH = 8
    MAX_PASSWORD_LENGTH = 128
    MAX_EMAIL_LENGTH = 254

    def __init__(self, email: str, password_hash: str, user_id: int | None = None,
                 joined_on: date | None = None) -> None:
        self.__email = self.normalize_email(email)
        if not password_hash:
            raise ValueError("password_hash is required")
        self.__password_hash = password_hash
        self.__id = user_id
        self.__joined_on = joined_on or date.today()

    @classmethod
    def register(cls, email: str, password: str) -> "User":
        email = cls.normalize_email(email)
        if not isinstance(password, str) or len(password) < cls.MIN_PASSWORD_LENGTH:
            raise WeakPasswordError(cls.MIN_PASSWORD_LENGTH)
        if len(password) > cls.MAX_PASSWORD_LENGTH:
            raise WeakPasswordError(cls.MIN_PASSWORD_LENGTH,
                                    f"รหัสผ่านยาวได้ไม่เกิน {cls.MAX_PASSWORD_LENGTH} ตัว")
        return cls(email, generate_password_hash(password))

    @classmethod
    def normalize_email(cls, email: str) -> str:
        if not isinstance(email, str):
            raise InvalidEmailError()
        email = email.strip().lower()
        if len(email) > cls.MAX_EMAIL_LENGTH or not EMAIL_RE.match(email):
            raise InvalidEmailError()
        return email

    @property
    def email(self) -> str:
        return self.__email

    @property
    def user_id(self) -> int | None:
        return self.__id

    @property
    def joined_on(self) -> date:
        return self.__joined_on

    @property
    def password_hash(self) -> str:
        return self.__password_hash

    def check_password(self, password: str) -> bool:
        return isinstance(password, str) and check_password_hash(self.__password_hash, password)

    def assign_id(self, user_id: int) -> None:
        if self.__id is not None and self.__id != user_id:
            raise ValueError("user already has an id")
        self.__id = user_id

    def __repr__(self) -> str:
        return f"User({self.__email!r}, id={self.__id})"
