# Mood Tracker

Mood Tracker เป็นเว็บแอปสำหรับบันทึกอารมณ์ในแต่ละวัน ผู้ใช้เลือกอารมณ์ของวันนั้น เขียนบันทึกสั้น ๆ และแนบเพลงที่ตรงกับความรู้สึกได้ แล้วย้อนกลับมาดูได้ผ่านปฏิทินและหน้าสถิติ

> แอปนี้ไม่ใช่เครื่องมือวินิจฉัยทางการแพทย์ ถ้ารู้สึกไม่ไหว โทรสายด่วนสุขภาพจิต 1323 ได้ตลอด 24 ชั่วโมง

## 1. ฟีเจอร์

- **บัญชีผู้ใช้** สมัครด้วยอีเมลและรหัสผ่าน แต่ละคนจะเห็นเฉพาะบันทึกของตัวเอง
- **บันทึกอารมณ์ประจำวัน** เลือกอารมณ์ของวันนี้ได้วันละ 1 ครั้ง ถ้าบันทึกซ้ำในวันเดิมจะเป็นการแก้ไขของเดิม
- **เขียนบันทึก** เขียนเล่าเรื่องราวของวันนั้นสั้น ๆ จะเขียนหรือไม่เขียนก็ได้
- **แนบเพลง** แนบลิงก์เพลงจาก Spotify, YouTube, Apple Music, SoundCloud หรือเว็บอื่น ๆ ได้ และเปิดฟังในแอปได้เลย
- **ปฏิทินอารมณ์** ดูอารมณ์ของแต่ละวันในเดือนเป็นสีและตัวละคร กดที่วันไหนก็ดูสรุปของวันนั้นได้
- **สถิติ** ดูว่าเดือนนี้รู้สึกแบบไหนบ่อยที่สุด อารมณ์เปลี่ยนไปอย่างไร บันทึกต่อเนื่องมากี่วัน และฟังเพลงจากแพลตฟอร์มไหนบ่อย
- **สมุดสติกเกอร์** ได้สติกเกอร์เมื่อบันทึกครบตามเงื่อนไข เช่น บันทึกติดกัน 3 วัน หรือครบหนึ่งสัปดาห์ และมีสติกเกอร์ประจำเดือนเมื่อบันทึกครบ 20 วันในเดือนนั้น ได้สติกเกอร์ใหม่จะมีป๊อปอัปขึ้นมา
- **ดาวน์โหลดข้อมูล** ดาวน์โหลดบันทึกทั้งหมดของตัวเองเป็นไฟล์ CSV
- **เกี่ยวกับอารมณ์** หน้าที่อธิบายความหมายของแต่ละอารมณ์
- **โปรไฟล์** ดูอีเมลที่ใช้สมัคร สรุปการบันทึกทั้งหมด และออกจากระบบ
- ออกแบบเป็นแอปบนมือถือ ใช้งานผ่านเบราว์เซอร์ในมือถือ

## 2. วิธีติดตั้งและรัน

ต้องมี Python 3.11 ขึ้นไป แล้วรันคำสั่งเหล่านี้ในโฟลเดอร์โปรเจกต์

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/seed_data.py
flask --app app run
```

คำสั่ง `seed_data.py` จะสร้างบัญชีทดลองพร้อมข้อมูลตัวอย่างย้อนหลัง 90 วันไว้ให้ ถ้าอยากล้างข้อมูลแล้วเริ่มใหม่ให้รัน `python scripts/seed_data.py --reset`

จากนั้นเปิด http://127.0.0.1:5000 แล้วเข้าสู่ระบบด้วยบัญชีทดลอง

- อีเมล `demo@moodtracker.local`
- รหัสผ่าน `demo-notebook`

หรือจะกด "สร้างเล่มใหม่" เพื่อสมัครบัญชีใหม่ก็ได้ ข้อมูลทั้งหมดเก็บอยู่ในไฟล์ `instance/moodtracker.db`

### รันชุดทดสอบ

```bash
pytest
```

คำสั่งนี้รันเทสทั้งหมดในโฟลเดอร์ `tests/` และแสดงว่าเทสครอบคลุมโค้ดในโฟลเดอร์ `moodtracker/` กี่เปอร์เซ็นต์ GitHub Actions ก็รันคำสั่งเดียวกันทุกครั้งที่ push โค้ดขึ้น GitHub

### เปิดดูแบบมือถือ

แอปนี้ออกแบบมาสำหรับมือถือ วิธีที่ง่ายที่สุดคือเปิดใน Chrome แล้วกด F12 จากนั้นกดปุ่ม Toggle device toolbar แล้วเลือกขนาดจอมือถือ

ถ้าอยากเปิดบนมือถือจริง ให้มือถือกับคอมต่อ Wi-Fi เดียวกัน แล้วรัน

```bash
flask --app app run --host=0.0.0.0
```

จากนั้นเปิด `http://<IP ของคอม>:5000` ในมือถือ ถ้าเปิดไม่ได้ให้ลองอนุญาต Python ใน Firewall ของคอม

## 3. โครงสร้างโฟลเดอร์

```
MoodTracker/
├── app.py              # หน้าเว็บทั้งหมด รับคำขอจากผู้ใช้แล้วส่งต่อให้ service
├── config.py           # ค่าตั้งค่าของแอป
├── moodtracker/
│   ├── models/         # คลาสหลัก เช่น อารมณ์ บันทึก เพลง ผู้ใช้
│   ├── repositories/   # ส่วนที่อ่านและเขียนข้อมูลลงฐานข้อมูล
│   └── services/       # ส่วนจัดการงาน เช่น บันทึก สถิติ ปฏิทิน สติกเกอร์ login
├── templates/          # หน้า HTML
├── static/             # CSS, JavaScript และรูปภาพ
├── scripts/            # สคริปต์สร้างข้อมูลตัวอย่าง
├── tests/              # ชุดทดสอบ
└── docs/               # แผนภาพ UML และไฟล์ดีไซน์
```

## 4. การใช้หลักการโปรแกรมเชิงวัตถุมาประยุกต์ใช้ในการออกแบบโปรเจกต์

### Encapsulation (การห่อหุ้มข้อมูล)

ข้อมูลในบันทึกแต่ละวัน เช่น อารมณ์ ข้อความ และเพลง ถูกเก็บไว้ในคลาส `MoodEntry` (`moodtracker/models/mood_entry.py`) โค้ดส่วนอื่นแก้ข้อมูลตรง ๆ ไม่ได้ ต้องแก้ผ่านเมธอดของคลาสเท่านั้น และเมธอดจะตรวจข้อมูลก่อนทุกครั้ง เช่น บันทึกต้องยาวไม่เกิน 500 ตัวอักษร และแนบเพลงได้ไม่เกิน 3 เพลง

คลาส `User` (`moodtracker/models/user.py`) ก็ใช้หลักเดียวกัน รหัสผ่านถูกเก็บแบบเข้ารหัสไว้ข้างในคลาส ไม่มีใครดึงรหัสผ่านจริงออกมาได้ ทำได้แค่ถามคลาสว่ารหัสที่กรอกมาถูกหรือไม่

### Inheritance (การสืบทอด)

เพลงแต่ละแพลตฟอร์มมีคลาสของตัวเอง ได้แก่ `SpotifyMusic`, `YouTubeMusic`, `AppleMusic`, `SoundCloudMusic` และ `GenericMusic` ทุกคลาสสืบทอดมาจากคลาสแม่ `Music` (`moodtracker/models/music.py`) ส่วนที่เหมือนกัน เช่น การตรวจว่าลิงก์ถูกต้อง เขียนไว้ที่คลาสแม่ครั้งเดียว คลาสลูกเขียนเพิ่มเฉพาะส่วนที่ต่างกัน เช่น วิธีสร้างตัวเล่นเพลงของแต่ละแพลตฟอร์ม

นอกจากนี้ error ที่แจ้งผู้ใช้ เช่น "อีเมลนี้มีบัญชีแล้ว" หรือ "ลิงก์เพลงไม่ถูกต้อง" ก็สืบทอดมาจากคลาส `MoodTrackerError` ตัวเดียวกัน (`moodtracker/models/errors.py`)

### Polymorphism (การมีหลายรูปแบบ)

เวลาหน้าเว็บจะแสดงตัวเล่นเพลง จะเรียกเมธอด `get_embed_html()` เหมือนกันทุกเพลง โดยไม่ต้องเช็กว่าเป็นเพลงจากแพลตฟอร์มไหน แต่ละคลาสจะสร้างตัวเล่นที่เหมาะกับแพลตฟอร์มของตัวเองออกมาเอง

error ก็เหมือนกัน เมื่อผู้ใช้กรอกข้อมูลผิด แอปจับ error แค่แบบเดียวคือ `MoodTrackerError` แล้ว error แต่ละตัวจะบอกเองว่าผิดที่ช่องไหนและต้องแสดงข้อความอะไร

### Abstraction (การซ่อนรายละเอียด)

คลาส `Music` และ `MoodRepository` (`moodtracker/repositories/base.py`) เป็นคลาสต้นแบบ กำหนดไว้แค่ว่าต้องมีเมธอดอะไรบ้าง แต่ไม่ได้เขียนวิธีทำงานจริง และสร้างเป็น object ตรง ๆ ไม่ได้ คลาสลูกต้องเป็นคนเขียนวิธีทำงานเอง ส่วนอื่นของโปรแกรมจึงรู้แค่ว่า "เก็บข้อมูลได้" หรือ "เล่นเพลงได้" โดยไม่ต้องรู้ว่าข้างในทำอย่างไร

### Design pattern ที่ใช้

- **Factory** `MusicFactory` (`moodtracker/models/music_factory.py`) ดูลิงก์ที่ผู้ใช้วางมาแล้วตัดสินใจเองว่าเป็นเพลงจากแพลตฟอร์มไหน จากนั้นสร้าง object ของคลาสนั้นให้ ถ้าไม่รู้จักลิงก์ก็ใช้ `GenericMusic`
- **Repository** การอ่านและเขียนข้อมูลแยกไว้ใน `moodtracker/repositories/` ส่วนอื่นของโปรแกรมไม่ต้องรู้ว่าข้อมูลเก็บที่ไหน ถ้าวันหนึ่งจะย้ายไปเก็บที่อื่นก็แก้แค่ส่วนนี้
- **Observer** เมื่อผู้ใช้บันทึกอารมณ์เสร็จ ระบบบันทึกจะแจ้งไปยังระบบสติกเกอร์ (`moodtracker/services/observers.py`) ให้ตรวจว่าได้สติกเกอร์ใหม่หรือไม่ ทั้งสองระบบจึงแยกจากกันได้
- **Template Method** สติกเกอร์ทุกแบบ (`moodtracker/services/badges.py`) ใช้วิธีคำนวณความคืบหน้าแบบเดียวกันจากคลาสแม่ `Badge` แต่ละแบบเขียนแค่ว่าตัวเองนับอะไร เช่น นับจำนวนวันที่บันทึกติดกัน หรือนับจำนวนเพลงที่แนบ สติกเกอร์ประจำเดือน (`MonthlyBadge`) ก็เป็นคลาสลูกอีกตัวที่นับเฉพาะวันที่บันทึกในเดือนของตัวเอง

### แผนภาพ UML

GitHub แสดงโค้ด Mermaid ด้านล่างเป็นรูปให้เลย กดหัวข้อเพื่อเปิดดู

<details open>
<summary><b>Class Diagram</b> · คลาสทั้งหมดแบ่งเป็น Models / Errors / Repositories / Services (<code>docs/uml/class_diagram.mmd</code>)</summary>

```mermaid
classDiagram
    direction LR

    namespace Models {
        class Mood {
            <<enumeration>>
            ECSTATIC
            EXCITED
            HAPPY
            CALM
            BORED
            TIRED
            WORRIED
            SAD
            STRESSED
            ANGRY
            +label_th: str
            +emoji: str
            +icon_path: str
            +quadrant_th: str
            +color: str
            +valence: int
            +arousal: int
            +is_negative: bool
            +from_string(value)$ Mood
        }

        class MoodEntry {
            -__id: int
            -__entry_date: date
            -__mood: Mood
            -__journal: str
            -__music_list: list~Music~
            +MAX_JOURNAL_LENGTH = 500
            +MAX_MUSIC = 3
            +change_mood(mood)
            +write_journal(text)
            +attach_music(music)
            +remove_music(url)
            +clear_music()
            +has_music() bool
        }

        class Music {
            <<abstract>>
            #_url: str
            #_title: str
            +url: str
            +title: str
            +display_title: str
            +platform_name: str*
            +get_embed_html()* str
            +can_handle(url)$ bool
            +get_display_link() str
            +to_dict() dict
        }
        class SpotifyMusic {
            -_content_type: str
            -_content_id: str
            +canonical_url: str
            +get_embed_html() str
        }
        class YouTubeMusic {
            -_video_id: str
            +get_embed_html() str
        }
        class AppleMusic {
            +get_embed_html() str
        }
        class SoundCloudMusic {
            +get_embed_html() str
        }
        class GenericMusic {
            +get_embed_html() str
        }
        class MusicFactory {
            -_registry: list
            +create(url, title)$ Music
        }

        class User {
            -__email: str
            -__password_hash: str
            -__id: int
            +MIN_PASSWORD_LENGTH = 8
            +email: str
            +user_id: int
            +joined_on: date
            +register(email, password)$ User
            +normalize_email(email)$ str
            +check_password(password) bool
        }
    }

    namespace Errors {
        class ValueError {
            <<builtin>>
        }
        class MoodTrackerError {
            <<exception>>
            +field: str
            +default_message: str
            +message_th: str
            +field_key: str
        }
        class InvalidMoodError
        class JournalTooLongError {
            +max_length: int
        }
        class FutureDateError
        class MusicLimitError {
            +max_music: int
        }
        class InvalidMusicUrlError {
            +slot: int
            +field_key: str
        }
        class InsecureMusicUrlError
        class DuplicateMusicError
        class MusicNotFoundError
        class AuthError
        class InvalidEmailError
        class EmailTakenError
        class WeakPasswordError {
            +min_length: int
        }
        class WrongCredentialsError
    }

    namespace Repositories {
        class MoodRepository {
            <<abstract>>
            +save(entry)* MoodEntry
            +find_by_date(d)* MoodEntry
            +find_by_month(y, m)* list
            +find_all()* list
            +delete(d)* bool
        }
        class SQLiteMoodRepository {
            -_db_path: str
            -_user_id: int
            -_connect()
            -_row_to_entry(row) MoodEntry
        }
        class InMemoryMoodRepository {
            -_entries: dict
        }
        class UserRepository {
            <<abstract>>
            +add(user)* User
            +find_by_email(email)* User
            +find_by_id(id)* User
        }
        class SQLiteUserRepository
        class InMemoryUserRepository
    }

    namespace Services {
        class MoodTrackerService {
            <<facade>>
            -_repo: MoodRepository
            -_clock: Callable
            -_observers: list~EntryObserver~
            +record_today(mood, journal, urls, titles) MoodEntry
            +update_entry(d, mood, journal, urls, titles) MoodEntry
            +get_entry(d) MoodEntry
            +delete_entry(d) bool
            +all_entries() list
            +recent_days(n) list
            +adjacent_entries(d) tuple
            +current_streak() int
            +get_calendar(y, m) MoodCalendar
            +get_statistics(y, m) MoodStatistics
            +get_overall_statistics() MoodStatistics
            +export_csv() str
            +subscribe(observer)
            +unsubscribe(observer)
            -_notify(event)
        }
        class SpotifyMetadataService {
            -_fetch: Callable
            -_cache: OrderedDict
            +lookup(url) dict
        }
        class AuthService {
            -_users: UserRepository
            +register(email, password) User
            +login(email, password) User
            +get(user_id) User
        }
        class MoodStatistics {
            -_entries: list~MoodEntry~
            +total_days() int
            +distribution() dict
            +most_frequent_mood() Mood
            +daily_valence() list
            +average_valence() float
            +mood_map_points() list
            +current_streak(today) int
            +longest_streak() int
            +platform_counts() dict
            +days_with_music() int
            +music_total() int
            +negative_ratio() float
            +insight_message() str
        }
        class MoodCalendar {
            -_year: int
            -_month: int
            -_entries: dict
            +entry_count: int
            +days_in_month: int
            +elapsed_days: int
            +weeks() list
            +previous_month() tuple
            +next_month() tuple
        }
        class CalendarDay {
            +day: int
            +date: date
            +entry: MoodEntry
            +is_today: bool
        }

        class EntryObserver {
            <<interface>>
            +on_entry_saved(event)*
        }
        class EntrySavedEvent {
            +entry: MoodEntry
            +previous_entries: tuple
            +current_entries: tuple
            +is_new_day: bool
        }
        class BadgeWatcher {
            -_book: BadgeBook
            -_on_new_badges: Callable
            +on_entry_saved(event)
        }
        class BadgeBook {
            -_badges: tuple~Badge~
            +default()$ BadgeBook
            +board(entries) list~BadgeProgress~
            +monthly(entries, today) list~MonthlySticker~
            +earned(entries) list~Badge~
            +newly_earned(before, after) list~Badge~
            +find(key) Badge
        }
        class Badge {
            <<abstract>>
            +key: str
            +title_th: str
            +description_th: str
            +goal: int
            +tone: str
            +icon: str
            #_current(stats)* int
            +progress(stats) BadgeProgress
            +is_earned(stats) bool
        }
        class FirstPageBadge
        class StreakBadge
        class StorytellerBadge
        class MusicLoverBadge
        class AllMoodsBadge
        class MonthlyBadge {
            +GOAL_DAYS = 20
            +short_title: str
            +tone: str
            +from_key(key)$ MonthlyBadge
            +top_mood(stats) Mood
        }
        class BadgeProgress {
            +badge: Badge
            +current: int
            +goal: int
            +earned: bool
            +percent: int
        }
        class MonthlySticker {
            +progress: BadgeProgress
            +mood: Mood
        }
    }

    %% Inheritance: errors
    ValueError <|-- MoodTrackerError
    MoodTrackerError <|-- InvalidMoodError
    MoodTrackerError <|-- JournalTooLongError
    MoodTrackerError <|-- FutureDateError
    MoodTrackerError <|-- MusicLimitError
    MoodTrackerError <|-- InvalidMusicUrlError
    InvalidMusicUrlError <|-- InsecureMusicUrlError
    InvalidMusicUrlError <|-- DuplicateMusicError
    InvalidMusicUrlError <|-- MusicNotFoundError
    MoodTrackerError <|-- AuthError
    AuthError <|-- InvalidEmailError
    AuthError <|-- EmailTakenError
    AuthError <|-- WeakPasswordError
    AuthError <|-- WrongCredentialsError

    %% Inheritance: music (Polymorphism)
    Music <|-- SpotifyMusic
    Music <|-- YouTubeMusic
    Music <|-- AppleMusic
    Music <|-- SoundCloudMusic
    Music <|-- GenericMusic

    %% Inheritance: repositories
    MoodRepository <|-- SQLiteMoodRepository
    MoodRepository <|-- InMemoryMoodRepository
    UserRepository <|-- SQLiteUserRepository
    UserRepository <|-- InMemoryUserRepository

    %% Inheritance: badges (Template Method) and Observer
    Badge <|-- FirstPageBadge
    Badge <|-- StreakBadge
    Badge <|-- StorytellerBadge
    Badge <|-- MusicLoverBadge
    Badge <|-- AllMoodsBadge
    Badge <|-- MonthlyBadge
    EntryObserver <|.. BadgeWatcher

    %% Composition / aggregation / association
    MoodEntry "1" *-- "0..3" Music : contains
    MoodEntry --> Mood : has
    User "1" -- "0..*" MoodEntry : owns
    MoodCalendar "1" *-- "28..31" CalendarDay
    CalendarDay --> MoodEntry
    MoodStatistics --> MoodEntry
    MoodTrackerService o-- MoodRepository
    MoodTrackerService o-- "0..*" EntryObserver : notifies
    AuthService o-- UserRepository
    SpotifyMetadataService ..> SpotifyMusic : uses
    BadgeWatcher --> BadgeBook
    BadgeBook o-- "1..*" Badge
    MonthlySticker *-- BadgeProgress

    %% Dependencies
    MusicFactory ..> Music : creates
    SQLiteMoodRepository ..> MusicFactory : uses
    MoodTrackerService ..> MusicFactory : uses
    MoodTrackerService ..> EntrySavedEvent : creates
    MoodTrackerService ..> MoodStatistics : creates
    MoodTrackerService ..> MoodCalendar : creates
    MoodTrackerService ..> MoodTrackerError : raises
    AuthService ..> User : creates
    AuthService ..> AuthError : raises
    UserRepository ..> User : stores
    Badge ..> MoodStatistics : uses
    Badge ..> BadgeProgress : creates
    BadgeBook ..> MonthlySticker : creates
    MonthlyBadge ..> Mood : top_mood
    Mood ..> InvalidMoodError : raises
    Music ..> InvalidMusicUrlError : raises
    MoodEntry ..> MoodTrackerError : raises
```

</details>

<details>
<summary><b>Use Case Diagram</b> · สิ่งที่ผู้ใช้ทำได้ในระบบ (<code>docs/uml/use_case.mmd</code>)</summary>

```mermaid
flowchart LR
    User((ผู้ใช้))
    subgraph System["Mood Tracker"]
        direction TB
        subgraph Account["บัญชี"]
            UC9([สร้างสมุด / สมัครด้วยอีเมล])
            UC10([เข้าสู่ระบบ])
            UC11([ออกจากระบบ])
            UC12([ดูโปรไฟล์และสถิติรวม])
        end
        subgraph Daily["บันทึกประจำวัน"]
            UC1([บันทึกอารมณ์ประจำวัน])
            UC2([เขียนบันทึกสั้น ๆ])
            UC3([แนบลิงก์เพลง])
            UC5([ดูรายละเอียดรายวัน / ฟังเพลง])
            UC6([แก้ไข / ลบบันทึก])
            UC14([ได้รับสติกเกอร์ใหม่])
        end
        subgraph Review["ย้อนดู"]
            UC4([ดูปฏิทินอารมณ์])
            UC7([ดูสถิติรายเดือน])
            UC13([ดูสมุดสติกเกอร์ / ประจำเดือน])
            UC8([Export ข้อมูล CSV])
        end
    end

    User --- UC9
    User --- UC10
    User --- UC11
    User --- UC12
    User --- UC1
    User --- UC5
    User --- UC6
    User --- UC4
    User --- UC7
    User --- UC13
    User --- UC8

    UC1 -.include.-> UC10
    UC4 -.include.-> UC10
    UC7 -.include.-> UC10
    UC12 -.include.-> UC10
    UC2 -.extend.-> UC1
    UC3 -.extend.-> UC1
    UC14 -.extend.-> UC1
    UC4 -.include.-> UC5
    UC6 -.extend.-> UC5
```

</details>

<details>
<summary><b>Sequence Diagram</b> · บันทึกอารมณ์พร้อมแนบเพลงและรับสติกเกอร์ (<code>docs/uml/sequence_record_mood.mmd</code>)</summary>

```mermaid
sequenceDiagram
    actor U as ผู้ใช้
    participant R as Flask Route (POST /entry)
    participant S as MoodTrackerService
    participant F as MusicFactory
    participant DB as SQLiteMoodRepository
    participant E as MoodEntry
    participant W as BadgeWatcher
    participant B as BadgeBook

    U->>R: POST /entry (mood, journal, urls, titles)
    R->>S: record_today(mood, journal, urls, titles)
    S->>S: update_entry(today, ...)
    loop แต่ละ URL ที่ไม่ว่าง
        S->>F: create(url, title)
        F-->>S: SpotifyMusic / YouTubeMusic / ...
    end

    alt ข้อมูลผิด (MoodTrackerError)
        S-->>R: raise InvalidMusicUrlError / DuplicateMusicError / ...
        R-->>U: 400 แสดงฟอร์มเดิม + ข้อความผิดใต้ช่อง
    else ข้อมูลถูก
        S->>DB: find_all() (ก่อนบันทึก)
        S->>DB: find_by_date(today)
        DB-->>S: None หรือ MoodEntry เดิม
        S->>E: new MoodEntry / change_mood(mood)
        S->>E: write_journal(text)
        S->>E: clear_music()
        loop แต่ละเพลง
            S->>E: attach_music(music)
        end
        S->>DB: save(entry)
        DB-->>S: entry
        S->>DB: find_all() (หลังบันทึก)
        S->>W: _notify(EntrySavedEvent) → on_entry_saved(event)
        W->>B: newly_earned(before, after)
        B-->>W: list[Badge]
        opt ได้สติกเกอร์ใหม่
            W-->>U: flash(badge.key, "badge") → ป๊อปอัปสติกเกอร์ใหม่
        end
        S-->>R: entry
        R-->>U: redirect /entry/<date> + flash "บันทึกแล้ว"
    end
```

</details>

## 5. ข้อจำกัดและแนวทางพัฒนาต่อ

- ยังไม่มีระบบยืนยันอีเมลและระบบ "ลืมรหัสผ่าน"
- ดึงชื่อเพลงและรูปปกให้อัตโนมัติเฉพาะลิงก์ Spotify แพลตฟอร์มอื่นผู้ใช้ต้องพิมพ์ชื่อเพลงเอง
- ตัวเล่นเพลงต้องใช้อินเทอร์เน็ต และบางเพลงเจ้าของอาจไม่อนุญาตให้เปิดฟังนอกแพลตฟอร์ม
- การแบ่งอารมณ์ตามค่า valence/arousal เป็นการจัดกลุ่มแบบง่ายเพื่อใช้แสดงผล ไม่ใช่แบบวัดทางจิตวิทยาที่ผ่านการรับรอง

## 6. เอกสารเพิ่มเติม

1. **Caldeira et al. (2017)** Mobile apps for mood tracking

   https://pmc.ncbi.nlm.nih.gov/articles/PMC5977660/

   วิเคราะห์ฟีเจอร์ของแอปบันทึกอารมณ์ 32 แอปอย่างละเอียด และวิเคราะห์รีวิวของผู้ใช้เชิงคุณภาพ

2. **Saarikallio & Erkkilä (2007)** The role of music in adolescents' mood regulation

   https://doi.org/10.1177/0305735607068889

   ตีพิมพ์ใน Psychology of Music เล่ม 35 ฉบับที่ 1 หน้า 88–109

3. **Russell (1980)** A circumplex model of affect

   https://doi.org/10.1037/h0077714

   ที่มาของค่า valence/arousal และ Mood Map ตีพิมพ์ใน Journal of Personality and Social Psychology 39(6), 1161–1178

4. **Li, Dey & Forlizzi (2010)** A stage-based model of personal informatics systems

   https://doi.org/10.1145/1753326.1753409

   เสนอโมเดลระบบ personal informatics 5 ขั้น คือ preparation, collection, integration, reflection และ action ใช้อธิบายว่าทำไมแอปถึงมีหน้าสถิติและหน้าอธิบายอารมณ์

5. **Pennebaker (1997)** Writing about emotional experiences as a therapeutic process

   https://doi.org/10.1111/j.1467-9280.1997.tb00403.x

   รวบรวมงานวิจัยที่พบว่า เมื่อคนเขียนถึงประสบการณ์ทางอารมณ์ สุขภาพกายและใจจะดีขึ้นอย่างมีนัยสำคัญ ช่องเขียนบันทึกในแอปจึงมาจากเหตุผลนี้
