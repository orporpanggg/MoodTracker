from __future__ import annotations

from datetime import date, datetime

MONTHS_FULL = ["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน",
               "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม"]
MONTHS_SHORT = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.",
                "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]
WEEKDAYS_FULL = ["จันทร์", "อังคาร", "พุธ", "พฤหัสบดี", "ศุกร์", "เสาร์", "อาทิตย์"]
WEEKDAYS_SHORT = ["จ", "อ", "พ", "พฤ", "ศ", "ส", "อา"]

MOOD_BLURBS = {
    "ECSTATIC": "โน้ตเด้งสองชั้น ดีใจจนเก็บไม่อยู่",
    "EXCITED": "ตาเป็นประกาย ใจเต้นรอสิ่งใหม่",
    "HAPPY": "ยิ้มแก้มแดง วันธรรมดาที่ดี",
    "CALM": "หลับตาฟังเพลงเบา ๆ ใจนิ่ง",
    "BORED": "ไม่มีอะไรเกิดขึ้นเลยจริง ๆ",
    "TIRED": "ตัวแบน หางโน้ตตก หมดแบตแล้ว",
    "WORRIED": "เหงื่อตก คิดวนเรื่องเดิม",
    "SAD": "หางโน้ตห้อย น้ำตาซึมนิดหน่อย",
    "STRESSED": "หางโน้ตบิดเป็นเกลียว งานล้นหัว",
    "ANGRY": "ควันขึ้นหัว หางโน้ตแหลม",
}

MOBILE_ORDER = ["CALM", "HAPPY", "EXCITED", "ECSTATIC", "TIRED", "BORED", "WORRIED", "SAD", "STRESSED", "ANGRY"]


def thai_date(d: date, pattern: str = "{d} {B} {Y}") -> str:
    wd = d.weekday()
    return pattern.format(
        A=WEEKDAYS_FULL[wd], a=WEEKDAYS_SHORT[wd], d=d.day,
        B=MONTHS_FULL[d.month - 1], b=MONTHS_SHORT[d.month - 1], Y=d.year + 543,
    )


def month_name(month: int) -> str:
    return MONTHS_FULL[month - 1]


def greeting(now: datetime | None = None) -> str:
    hour = (now or datetime.now()).hour
    if 5 <= hour < 12:
        return "สวัสดีตอนเช้า"
    if 12 <= hour < 17:
        return "สวัสดีตอนบ่าย"
    return "สวัสดีตอนเย็น"


def signed(value: float | int | None) -> str:
    if value is None:
        return "–"
    text = f"{value:.2f}".rstrip("0").rstrip(".") if isinstance(value, float) else str(value)
    return f"+{text}" if value > 0 else text
