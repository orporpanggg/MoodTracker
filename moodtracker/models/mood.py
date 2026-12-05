from __future__ import annotations

from enum import Enum

from .errors import InvalidMoodError


class Mood(Enum):
    ECSTATIC = ("ดีใจสุด ๆ", "🤩", "#F28C38", 2, 2)
    EXCITED = ("ตื่นเต้น", "😆", "#EC7FA9", 1, 2)
    HAPPY = ("มีความสุข", "😊", "#F2C14E", 2, 1)
    CALM = ("สงบ", "😌", "#7DB59A", 1, -1)
    BORED = ("เบื่อ", "😑", "#B9AD9C", -1, -1)
    TIRED = ("เหนื่อย", "😮‍💨", "#8FA3BA", -1, -2)
    WORRIED = ("กังวล", "😟", "#A98BD1", -1, 1)
    SAD = ("เศร้า", "😢", "#5B7FC4", -2, -1)
    STRESSED = ("เครียด", "😣", "#B5568F", -2, 1)
    ANGRY = ("โกรธ", "😠", "#D8504A", -2, 2)

    @property
    def label_th(self) -> str:
        return self.value[0]

    @property
    def emoji(self) -> str:
        return self.value[1]

    @property
    def color(self) -> str:
        return self.value[2]

    @property
    def valence(self) -> int:
        return self.value[3]

    @property
    def arousal(self) -> int:
        return self.value[4]

    @property
    def icon_path(self) -> str:
        return f"img/moods/{self.name.lower()}.svg"

    @property
    def quadrant_th(self) -> str:
        side = "บวก" if self.valence > 0 else "ลบ"
        energy = "พลังสูง" if self.arousal > 0 else "พลังต่ำ"
        return f"{side} · {energy}"

    @property
    def is_negative(self) -> bool:
        return self.valence < 0

    @classmethod
    def from_string(cls, value: str) -> "Mood":
        if not isinstance(value, str) or not value.strip():
            raise InvalidMoodError()
        try:
            return cls[value.strip().upper()]
        except KeyError:
            raise InvalidMoodError() from None
