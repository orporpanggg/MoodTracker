from __future__ import annotations

import random
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import Config  # noqa: E402
from moodtracker.models import Mood  # noqa: E402
from moodtracker.models import EmailTakenError  # noqa: E402
from moodtracker.repositories import SQLiteMoodRepository, SQLiteUserRepository  # noqa: E402
from moodtracker.services import AuthService, MoodTrackerService  # noqa: E402

DEMO_EMAIL = "demo@moodtracker.local"
DEMO_PASSWORD = "demo-notebook"

SAMPLE_MUSIC = [
    ("https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT", "Never Gonna Give You Up"),
    ("https://open.spotify.com/track/0VjIjW4GlUZAMYd2vXMi3b", "Blinding Lights"),
    ("https://open.spotify.com/intl-th/track/7qiZfU4dY1lWllzX7mPBI3?si=sample", "Shape of You"),
    ("https://open.spotify.com/playlist/37i9dQZF1DX4sWSpwq3LiO", "Peaceful Piano"),
    ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "Never Gonna Give You Up (MV)"),
    ("https://youtu.be/4NRXx6U8ABQ", "Blinding Lights (MV)"),
    ("https://www.youtube.com/watch?v=jfKfPfyJRdk", "lofi hip hop radio"),
    ("https://music.youtube.com/watch?v=JGwWNGJdvx8", "Shape of You"),
    ("https://music.apple.com/th/album/blinding-lights/1488408555?i=1488408568", "Blinding Lights"),
    ("https://soundcloud.com/lofi-girl/sets/lofi-hip-hop-beats", "Lofi beats"),
]

JOURNALS = {
    Mood.ECSTATIC: ["สอบผ่านแล้ว! ดีใจจนนอนไม่หลับ", "ได้ไปคอนเสิร์ตวงที่ชอบ ร้องตามทุกเพลง"],
    Mood.EXCITED: ["พรุ่งนี้จะได้ไปเที่ยวทะเลกับเพื่อน", "เริ่มโปรเจกต์ใหม่ อยากลงมือเร็ว ๆ"],
    Mood.HAPPY: ["กินข้าวกับครอบครัว คุยกันสนุก", "อากาศดี ได้เดินเล่นสวนสาธารณะ", "เพื่อนชมงานที่ทำ ใจฟูมาก"],
    Mood.CALM: ["นั่งอ่านหนังสือที่ร้านกาแฟเงียบ ๆ", "ฝนตกเบา ๆ ฟังเพลงไปทำการบ้านไป", "วันธรรมดาที่เรียบง่ายดี"],
    Mood.BORED: ["ไม่มีอะไรทำทั้งวัน เลื่อนมือถือไปเรื่อย ๆ", "เรียนออนไลน์ยาว ๆ จนง่วง"],
    Mood.TIRED: ["เรียนเต็มวัน กลับมาหมดแรง", "นอนดึกเพราะทำรายงาน ตาจะปิดแล้ว"],
    Mood.WORRIED: ["ใกล้สอบแล้ว ยังอ่านไม่ทัน", "รอผลสัมภาษณ์ คิดวนทั้งวัน"],
    Mood.SAD: ["คิดถึงบ้าน อยากกลับไปหาแม่", "ทะเลาะกับเพื่อนสนิท รู้สึกแย่"],
    Mood.STRESSED: ["งานกลุ่มส่งพรุ่งนี้ แต่ยังไม่เสร็จ", "เดดไลน์ชนกันสามวิชา"],
    Mood.ANGRY: ["โดนแซงคิวตอนซื้อข้าว หงุดหงิดมาก"],
}

WEIGHTS = {Mood.ECSTATIC: 4, Mood.EXCITED: 6, Mood.HAPPY: 14, Mood.CALM: 13, Mood.BORED: 7,
           Mood.TIRED: 10, Mood.WORRIED: 8, Mood.SAD: 5, Mood.STRESSED: 7, Mood.ANGRY: 3}

DAYS = 90
SKIP_RATE = 0.15
SAME_MOOD_RATE = 0.5
MUSIC_RATE = 0.6


def generate(today: date, rng: random.Random) -> list[tuple[date, Mood, str, list[tuple[str, str]]]]:
    rows = []
    previous: Mood | None = None
    moods, weights = list(WEIGHTS), list(WEIGHTS.values())
    for offset in range(DAYS - 1, -1, -1):
        d = today - timedelta(days=offset)
        if offset > 0 and rng.random() < SKIP_RATE:
            continue
        if previous and rng.random() < SAME_MOOD_RATE:
            mood = previous
        else:
            mood = rng.choices(moods, weights)[0]
        previous = mood
        journal = rng.choice(JOURNALS[mood])
        music = rng.sample(SAMPLE_MUSIC, rng.choice([1, 1, 2])) if rng.random() < MUSIC_RATE else []
        rows.append((d, mood, journal, music))
    return rows


def main() -> None:
    db_path = Path(Config.DATABASE)
    if "--reset" in sys.argv and db_path.exists():
        db_path.unlink()
    rng = random.Random(42)
    auth = AuthService(SQLiteUserRepository(db_path))
    try:
        demo = auth.register(DEMO_EMAIL, DEMO_PASSWORD)
    except EmailTakenError:
        demo = auth.login(DEMO_EMAIL, DEMO_PASSWORD)
    service = MoodTrackerService(SQLiteMoodRepository(db_path, demo.user_id))
    rows = generate(service.today(), rng)
    for d, mood, journal, music in rows:
        service.update_entry(d, mood, journal, [u for u, _ in music], [t for _, t in music])

    csv_path = ROOT / "data" / "sample_mood_entries.csv"
    csv_path.parent.mkdir(exist_ok=True)
    csv_path.write_text(service.export_csv(), encoding="utf-8")
    print(f"Saved {len(rows)} entries for {DEMO_EMAIL} to {db_path}")
    print(f"Exported CSV to {csv_path}")


if __name__ == "__main__":
    main()
