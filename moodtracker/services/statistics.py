from __future__ import annotations

from collections import Counter
from datetime import date, timedelta

from moodtracker.models import Mood, MoodEntry

HOTLINE_MESSAGE = (
    "ช่วงนี้ดูเหมือนจะมีวันที่หนักใจอยู่หลายวัน ขอบคุณที่ยังจดบันทึกให้ตัวเองนะ "
    "ถ้าอยากมีคนรับฟัง โทรคุยกับสายด่วนสุขภาพจิต 1323 ได้ตลอด 24 ชั่วโมง"
)


class MoodStatistics:
    def __init__(self, entries: list[MoodEntry]) -> None:
        self._entries = sorted(entries, key=lambda e: e.entry_date)

    @property
    def entries(self) -> tuple[MoodEntry, ...]:
        return tuple(self._entries)

    def total_days(self) -> int:
        return len(self._entries)

    def is_empty(self) -> bool:
        return not self._entries

    def distribution(self) -> dict[Mood, int]:
        counts = Counter(e.mood for e in self._entries)
        return {mood: counts.get(mood, 0) for mood in Mood}

    def most_frequent_mood(self) -> Mood | None:
        if not self._entries:
            return None
        counts = Counter(e.mood for e in self._entries)
        last_seen = {e.mood: e.entry_date for e in self._entries}
        return max(counts, key=lambda m: (counts[m], last_seen[m]))

    def daily_valence(self) -> list[tuple[date, int]]:
        return [(e.entry_date, e.mood.valence) for e in self._entries]

    def average_valence(self) -> float | None:
        if not self._entries:
            return None
        return round(sum(e.mood.valence for e in self._entries) / len(self._entries), 2)

    def mood_map_points(self) -> list[dict]:
        return [
            {"date": e.entry_date.isoformat(), "mood": e.mood.name,
             "valence": e.mood.valence, "arousal": e.mood.arousal}
            for e in self._entries
        ]

    def current_streak(self, today: date) -> int:
        dates = {e.entry_date for e in self._entries}
        day = today if today in dates else today - timedelta(days=1)
        streak = 0
        while day in dates:
            streak += 1
            day -= timedelta(days=1)
        return streak

    def longest_streak(self) -> int:
        best = run = 0
        previous: date | None = None
        for e in self._entries:
            run = run + 1 if previous and e.entry_date - previous == timedelta(days=1) else 1
            best = max(best, run)
            previous = e.entry_date
        return best

    def platform_counts(self) -> dict[str, int]:
        counts = Counter(m.platform_name for e in self._entries for m in e.music_list)
        return dict(counts.most_common())

    def days_with_music(self) -> int:
        return sum(1 for e in self._entries if e.has_music())

    def music_total(self) -> int:
        return sum(len(e.music_list) for e in self._entries)

    def negative_ratio(self) -> float:
        if not self._entries:
            return 0.0
        return sum(1 for e in self._entries if e.mood.is_negative) / len(self._entries)

    def insight_message(self) -> str:
        mood = self.most_frequent_mood()
        if mood is None:
            return "ยังไม่มีบันทึกในเดือนนี้ ลองเริ่มจดวันนี้ดูนะ"
        count = self.distribution()[mood]
        message = f"เดือนนี้คุณรู้สึก {mood.label_th} บ่อยที่สุด ({count} วัน)"
        if self.negative_ratio() > 0.5:
            message += " " + HOTLINE_MESSAGE
        elif self.average_valence() and self.average_valence() > 0:
            message += " ดีใจด้วยที่เดือนนี้มีวันดี ๆ เยอะนะ"
        return message
