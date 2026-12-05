![tests](https://github.com/<OWNER>/<REPO>/actions/workflows/tests.yml/badge.svg)

> แทน `<OWNER>/<REPO>` ด้วยชื่อ GitHub repository จริงหลัง push ขึ้น GitHub

# Mood Tracker

เว็บแอปบันทึกอารมณ์ประจำวัน เขียนบันทึกสั้น ๆ และแนบเพลงที่สะท้อนอารมณ์วันนั้น แล้วย้อนดูผ่านปฏิทินและสถิติรายเดือน
พัฒนาด้วย Python + Flask + SQLite สำหรับวิชา Object-Oriented Programming

> แอปนี้ไม่ใช่เครื่องมือวินิจฉัยทางการแพทย์ ถ้ารู้สึกไม่ไหว โทรสายด่วนสุขภาพจิต 1323 ได้ตลอด 24 ชั่วโมง

## 1. ฟีเจอร์

- **บัญชีผู้ใช้** — สมัครด้วยอีเมล + รหัสผ่าน (อย่างน้อย 8 ตัว) แต่ละคนเห็นเฉพาะหน้า ปฏิทิน สถิติ สติกเกอร์ และ CSV ของตัวเอง รหัสผ่านเก็บเป็น hash (scrypt) เท่านั้น ทุกฟอร์มมี CSRF token
- **Daily Mood** — เลือกอารมณ์ 1 จาก 10 แบบ (1 วัน = 1 หน้า บันทึกซ้ำวันเดิม = แก้ไข)
- **Mood Journal** — เขียนบันทึกได้ไม่เกิน 500 ตัวอักษร (ไม่บังคับ)
- **Music Attachment** — แนบลิงก์เพลงได้ 3 ลิงก์ต่อวัน รองรับ Spotify, YouTube / YouTube Music, Apple Music, SoundCloud และลิงก์อื่น ๆ พร้อม embed player
- **Mood Calendar** — ปฏิทินรายเดือน สีและตัวละครตามอารมณ์ เลือกวันเพื่อดูสรุป
- **Mood Statistics** — อารมณ์ที่พบบ่อยสุด สัดส่วนอารมณ์ กราฟ valence รายวัน streak แพลตฟอร์มเพลง และ Mood Map (valence × arousal)
- **สมุดสติกเกอร์** — สะสมสติกเกอร์ 6 แบบ (หน้าแรก, ติดกัน 3 วัน, ครบสัปดาห์, นักเล่าเรื่อง, นักสะสมเพลง, ครบทั้ง 10 โน้ต) ได้ใหม่จะมีข้อความเด้งหลังบันทึก
- **Export CSV** — ดาวน์โหลดข้อมูลทั้งหมด (`/export.csv`)
- **About Moods** — อธิบายอารมณ์ทั้ง 10 แบบและแกน valence/arousal
- ใช้ได้ทั้งคอม (ดีไซน์ "สมุดบนโต๊ะ") และมือถือ (แถบเมนูลอย) จาก template เดียวกัน
- ดีไซน์ "สมุดโน้ตเพลง": ต่อยอดจาก `docs/design_reference/` (layout และสีเดิม) เพิ่มกระดาษจุด ดินสอ ยางลบ ตรายาง และใช้บรรทัด 5 เส้น/ตัวโน้ต/ตัวหยุดแทนสถานะต่าง ๆ (โหลด ว่าง ผิดพลาด บันทึกสำเร็จ) ดูรายละเอียด token และสถานะทั้งหมดที่ `docs/design-system.md`

## 2. วิธีติดตั้งและรัน

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/seed_data.py         # สร้างบัญชี demo + ข้อมูลตัวอย่าง 90 วัน (ใส่ --reset เพื่อล้างฐานข้อมูลก่อน)
flask --app app run
```

เปิด http://127.0.0.1:5000

- ฐานข้อมูลอยู่ที่ `instance/moodtracker.db` (เปลี่ยนได้ด้วย env `MOODTRACKER_DB`)
- ทุกหน้าต้อง login ก่อน สร้างบัญชีใหม่ที่ `/register` หรือเข้าบัญชี demo ที่ seed สร้างไว้:
  อีเมล `demo@moodtracker.local` · รหัสผ่าน `demo-notebook` (ใช้ทดลองเท่านั้น อย่าใช้รหัสนี้ที่อื่น)
- ฐานข้อมูลเก่าที่ยังไม่มีบัญชี: ระบบย้ายตารางให้อัตโนมัติ และ**บัญชีแรกที่สมัคร**จะได้หน้าเดิมทั้งหมดไป
- `SECRET_KEY` (ใช้เซ็น cookie login): ตั้งผ่าน environment variable เมื่อใช้งานจริง ถ้าไม่ตั้ง แอปจะสุ่มครั้งแรกแล้วเก็บไว้ที่ `instance/secret_key`

## 3. วิธีรัน test

```bash
pytest -v
```

`pytest.ini` ตั้งให้วัด coverage ทุกครั้ง เปิดรายงานแบบละเอียดได้ที่ `htmlcov/index.html`
ผลล่าสุด: ผ่าน 262 test, coverage ของ `moodtracker/` ประมาณ 99%
GitHub Actions (`.github/workflows/tests.yml`) รัน `pytest` ทุกครั้งที่ push / pull request และจะ fail ถ้า coverage ต่ำกว่า 80%

### 3.1 ทดสอบบนมือถือโดยไม่ต้อง deploy

1. ต่อ Wi-Fi วงเดียวกับคอม
2. รัน `flask --app app run --host=0.0.0.0`
3. เปิด `http://<IP ของคอม>:5000` บนมือถือ (ถ้าเปิดไม่ได้ ให้อนุญาต Python ใน Firewall)

หรือใช้ Chrome DevTools → Toggle device toolbar แล้วเลือกขนาดจอ 360px

## 4. โครงสร้างโฟลเดอร์

```
MoodTracker/
├── app.py                  # Presentation: Flask routes (บาง เรียก service อย่างเดียว)
├── ui_helpers.py           # Presentation: วันที่ภาษาไทย คำทักทาย
├── config.py
├── moodtracker/
│   ├── models/             # Domain: Mood, Music + 5 subclasses, MusicFactory, MoodEntry (ไม่ import Flask/sqlite3)
│   ├── repositories/       # Data access: MoodRepository (ABC), SQLite, InMemory
│   └── services/           # Service: MoodStatistics, MoodCalendar, MoodTrackerService
├── templates/              # Jinja2 (partials/ = macro และฟอร์มที่ใช้ร่วมกัน)
├── static/                 # css/style.css, js/app.js, js/entry_form.js, js/stats.js, img/
├── scripts/seed_data.py
├── data/sample_mood_entries.csv
├── docs/uml/               # class_diagram.mmd, use_case.mmd, sequence_record_mood.mmd
├── docs/design_reference/  # ไฟล์ดีไซน์ต้นแบบ
├── docs/design-system.md   # token, สเกล และสถานะ UI ทั้งหมด
├── tests/                  # pytest (unit + integration)
└── .github/workflows/tests.yml
```

สถาปัตยกรรม Layered 4 ชั้น: Presentation → Service → Domain → Data access (ชั้นบนเรียกชั้นล่างเท่านั้น)

## 5. หลัก OOP 4 ข้อในโค้ด

| หลัก | ไฟล์ / คลาส | อธิบาย |
|---|---|---|
| **Encapsulation** | `moodtracker/models/mood_entry.py:12` `MoodEntry` | attribute เป็น private (`__mood`, `__journal`, `__music_list`, `__entry_date`) อ่านผ่าน `@property` แก้ไขผ่าน `change_mood()`, `write_journal()`, `attach_music()`, `remove_music()` ที่ validate ทุกครั้ง; `music_list` คืน tuple สำเนา; `entry_date` ไม่มี setter; `moodtracker/models/user.py` `User` เก็บ `__password_hash` แบบ private ไม่มีทางอ่านรหัสผ่านจริงคืน ถามได้แค่ `check_password()` |
| **Inheritance** | `moodtracker/models/music.py:96-258` `SpotifyMusic`, `YouTubeMusic`, `AppleMusic`, `SoundCloudMusic`, `GenericMusic` ← `Music`; `moodtracker/repositories/sqlite_repository.py:14` `SQLiteMoodRepository` ← `MoodRepository`; `moodtracker/models/errors.py` error 8 คลาส ← `MoodTrackerError` ← `ValueError`; `moodtracker/services/badges.py` badge 5 คลาส ← `Badge` | subclass เรียก `super().__init__()` เพื่อใช้การตรวจ `https://` ร่วมกัน และใช้ `get_display_link()`, `to_dict()` จากคลาสแม่; error แต่ละตัวสืบทอด `message_th` / `field_key` และเปลี่ยนแค่ข้อความหรือช่องของตัวเอง |
| **Polymorphism** | `music.get_embed_html()`, `music.platform_name` ใน `templates/partials/_macros.html` และ `MoodStatistics.platform_counts()` | template / service เรียก method เดียวกันกับเพลงทุกแพลตฟอร์ม โดยไม่เช็ก type; `app.py` จับแค่ `except MoodTrackerError` แล้วใช้ `exc.field_key` / `exc.message_th` ไม่ต้องเช็กว่าเป็น error ชนิดไหน (`InvalidMusicUrlError` override `field_key` ให้บอกช่องเพลงที่ผิด) |
| **Abstraction** | `moodtracker/models/music.py:40` `Music(ABC)`, `moodtracker/repositories/base.py:11` `MoodRepository(ABC)`, `moodtracker/repositories/user_repository.py` `UserRepository(ABC)` | ใช้ `@abstractmethod`; สร้าง instance ตรง ๆ แล้วได้ `TypeError` (มี test ยืนยัน) |

## 6. Design patterns

- **Factory** — `MusicFactory.create(url)` วนถาม `can_handle()` ของคลาสที่ลงทะเบียนไว้ ไม่มีใครรับ → `GenericMusic`
- **Repository** — `MoodRepository` ซ่อนรายละเอียดการเก็บข้อมูล (`SQLiteMoodRepository`, `InMemoryMoodRepository`); `UserRepository` ทำแบบเดียวกันกับบัญชี `SQLiteMoodRepository(db, user_id)` กรองทุก query ด้วย `user_id` จึงอ่านหน้าของคนอื่นไม่ได้
- **Factory (ต่อผู้ใช้)** — `create_app` มี `service_for(user_id)` สร้าง `MoodTrackerService` ของคนที่ login อยู่ทีละ request
- **Facade** — `MoodTrackerService` เป็นทางเข้าเดียวที่ route เรียกใช้ (`AuthService` สำหรับสมัคร/login)
- **Observer** — `MoodTrackerService` (subject) แจ้ง `EntryObserver` ทุกตัวหลังบันทึกสำเร็จ (`moodtracker/services/observers.py`); `BadgeWatcher` เป็น observer ที่หาสติกเกอร์ใหม่ แล้วส่งต่อให้ `app.py` แสดงข้อความ service จึงไม่ต้องรู้จัก Flask หรือระบบสติกเกอร์
- **Template Method** — `Badge.progress()` / `is_earned()` เขียนครั้งเดียวในคลาสแม่ แต่ละ badge เขียนแค่ `_current()` ว่านับอะไร (`moodtracker/services/badges.py`)
- **Exception hierarchy** — error ที่ผู้ใช้แก้ได้เป็นคลาสลูกของ `MoodTrackerError` บอกได้เองว่าผิดช่องไหน ส่วน error จากโค้ดผิด (เช่นส่ง type ผิด) ยังเป็น `ValueError` ธรรมดา
- **Dependency Injection** — `MoodTrackerService(repo, clock)` รับ repository และ "วันนี้" ผ่าน constructor ทำให้ test ใช้ repo ใน memory และวันที่คงที่ได้

## 7. ข้อจำกัดและแนวทางต่อยอด

- ระบบ login เป็นส่วนต่อยอดจาก spec (spec เดิมกำหนดผู้ใช้คนเดียว) ยังไม่มีเมลยืนยัน ไม่มี "ลืมรหัสผ่าน" ไม่มีจำกัดจำนวนครั้งที่ login ผิด และข้อมูลอยู่ในไฟล์ SQLite บนเครื่อง
- ไม่ดึงชื่อเพลง/ศิลปินจาก API อัตโนมัติ (ผู้ใช้กรอกชื่อเพลงเองได้)
- embed player ต้องต่ออินเทอร์เน็ต และบางเพลงเจ้าของอาจปิดการ embed
- ค่า valence/arousal เป็นการจัดกลุ่มแบบง่ายเพื่อการแสดงผล ไม่ใช่แบบวัดทางจิตวิทยาที่ผ่านการรับรอง
- ต่อยอด: เพิ่ม `SupabaseMoodRepository` สืบทอดจาก `MoodRepository` เพื่อเก็บข้อมูลบนคลาวด์ได้โดยไม่ต้องแก้ service, เพิ่มแพลตฟอร์มเพลงใหม่ด้วยการเขียน subclass ของ `Music` แล้วลงทะเบียนใน `MusicFactory`, ทำเป็น PWA ติดตั้งบนมือถือ

## 8. เอกสารอ้างอิง

1. Caldeira, C., Chen, Y., Chan, L., Pham, V., Chen, Y., & Zheng, K. (2017). Mobile apps for mood tracking: an analysis of features and user reviews. *AMIA Annual Symposium Proceedings, 2017*, 495–504.
2. Saarikallio, S., & Erkkilä, J. (2007). The role of music in adolescents' mood regulation. *Psychology of Music, 35*(1), 88–109. https://doi.org/10.1177/0305735607068889
3. Janata, P., Tomic, S. T., & Rakowski, S. K. (2007). Characterisation of music-evoked autobiographical memories. *Memory, 15*(8), 845–860.
4. Russell, J. A. (1980). A circumplex model of affect. *Journal of Personality and Social Psychology, 39*(6), 1161–1178.
5. Li, I., Dey, A., & Forlizzi, J. (2010). A stage-based model of personal informatics systems. *Proceedings of the SIGCHI Conference on Human Factors in Computing Systems (CHI '10)*, 557–566.
6. Lieberman, M. D., Eisenberger, N. I., Crockett, M. J., Tom, S. M., Pfeifer, J. H., & Way, B. M. (2007). Putting feelings into words: Affect labeling disrupts amygdala activity in response to affective stimuli. *Psychological Science, 18*(5), 421–428.
7. Pennebaker, J. W. (1997). Writing about emotional experiences as a therapeutic process. *Psychological Science, 8*(3), 162–166.
