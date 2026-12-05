from __future__ import annotations


# Inheritance: every error the user can fix extends this one.
# Polymorphism: each subclass knows its own Thai message and which field it belongs to,
# so app.py only catches MoodTrackerError and never checks the exact type.
class MoodTrackerError(ValueError):
    field: str = "form"
    default_message: str = "บันทึกไม่สำเร็จ ลองใหม่อีกครั้งนะ"

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or self.default_message)

    @property
    def message_th(self) -> str:
        return str(self.args[0])

    @property
    def field_key(self) -> str:
        return self.field


class InvalidMoodError(MoodTrackerError):
    field = "mood"
    default_message = "เลือกเจ้าโน้ตที่ตรงกับใจก่อนนะ"


class JournalTooLongError(MoodTrackerError):
    field = "journal"

    def __init__(self, max_length: int) -> None:
        self.max_length = max_length
        super().__init__(f"บันทึกยาวได้ไม่เกิน {max_length} ตัวอักษร")


class FutureDateError(MoodTrackerError):
    default_message = "ยังบันทึกล่วงหน้าไม่ได้นะ"


class MusicLimitError(MoodTrackerError):
    def __init__(self, max_music: int) -> None:
        self.max_music = max_music
        super().__init__(f"แนบเพลงได้สูงสุด {max_music} เพลงต่อวัน")


class InvalidMusicUrlError(MoodTrackerError):
    field = "music_url"
    default_message = "อ่านลิงก์เพลงนี้ไม่ได้ ลองกดแชร์ในแอปเพลงแล้วคัดลอกลิงก์มาใหม่"

    def __init__(self, message: str | None = None, slot: int | None = None) -> None:
        super().__init__(message)
        self.slot = slot

    @property
    def field_key(self) -> str:
        return self.field if self.slot is None else f"{self.field}-{self.slot}"


class InsecureMusicUrlError(InvalidMusicUrlError):
    default_message = "ลิงก์เพลงต้องขึ้นต้นด้วย https://"


class DuplicateMusicError(InvalidMusicUrlError):
    default_message = "ลิงก์เพลงนี้แนบไว้แล้ว"


class MusicNotFoundError(InvalidMusicUrlError):
    default_message = "ไม่พบลิงก์เพลงนี้"


# Login / sign-up errors, same base class so the form code works as is.
class AuthError(MoodTrackerError):
    pass


class InvalidEmailError(AuthError):
    field = "email"
    default_message = "รูปแบบอีเมลไม่ถูกต้อง เช่น name@example.com"


class EmailTakenError(AuthError):
    field = "email"
    default_message = "อีเมลนี้มีสมุดอยู่แล้ว ลองเข้าสู่ระบบแทนนะ"


class WeakPasswordError(AuthError):
    field = "password"

    def __init__(self, min_length: int, message: str | None = None) -> None:
        self.min_length = min_length
        super().__init__(message or f"รหัสผ่านต้องยาวอย่างน้อย {min_length} ตัว")


class WrongCredentialsError(AuthError):
    default_message = "อีเมลหรือรหัสผ่านไม่ถูกต้อง"
