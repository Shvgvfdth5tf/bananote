"""تبدیل تاریخ میلادی ↔ شمسی و نمایش فارسی (بدون نیاز به پکیج اضافه)"""
from datetime import datetime, date, timedelta

MONTHS = [
    "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
]
GREG_MONTHS = [
    "ژانویه", "فوریه", "مارس", "آوریل", "مه", "ژوئن",
    "ژوئیه", "اوت", "سپتامبر", "اکتبر", "نوامبر", "دسامبر",
]
WEEKDAYS = ["شنبه", "یکشنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه"]

_FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_EN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def fa(text) -> str:
    """تبدیل اعداد انگلیسی به فارسی"""
    return str(text).translate(_FA_DIGITS)


def en(text) -> str:
    """تبدیل اعداد فارسی/عربی به انگلیسی (برای خوندن ورودی کاربر)"""
    return str(text).translate(_EN_DIGITS)


def weekday_index(d) -> int:
    """شنبه = ۰ ... جمعه = ۶"""
    return (d.weekday() + 2) % 7


def gregorian_to_jalali(gy, gm, gd):
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = (355666 + 365 * gy + (gy2 + 3) // 4 - (gy2 + 99) // 100
            + (gy2 + 399) // 400 + gd + g_d_m[gm - 1])
    jy = -1595 + 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm, jd = 1 + days // 31, 1 + days % 31
    else:
        jm, jd = 7 + (days - 186) // 30, 1 + (days - 186) % 30
    return jy, jm, jd


def jalali_to_gregorian(jy, jm, jd):
    jy += 1595
    days = (-355668 + 365 * jy + (jy // 33) * 8 + ((jy % 33) + 3) // 4 + jd
            + ((jm - 1) * 31 if jm < 7 else (jm - 7) * 30 + 186))
    gy = 400 * (days // 146097)
    days %= 146097
    if days > 36524:
        days -= 1
        gy += 100 * (days // 36524)
        days %= 36524
        if days >= 365:
            days += 1
    gy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        gy += (days - 1) // 365
        days = (days - 1) % 365
    gd = days + 1
    leap = (gy % 4 == 0 and gy % 100 != 0) or gy % 400 == 0
    month_days = [31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    gm = 1
    for md in month_days:
        if gd <= md:
            break
        gd -= md
        gm += 1
    return gy, gm, gd


def is_jalali_leap(jy) -> bool:
    gy, gm, gd = jalali_to_gregorian(jy, 12, 30)
    return gregorian_to_jalali(gy, gm, gd) == (jy, 12, 30)


def jalali_month_length(jy, jm) -> int:
    if jm <= 6:
        return 31
    if jm <= 11:
        return 30
    return 30 if is_jalali_leap(jy) else 29


def jalali_to_date(jy, jm, jd) -> date:
    return date(*jalali_to_gregorian(jy, jm, jd))


def today_jalali():
    """(سال، ماه، روز) شمسیِ امروز"""
    t = date.today()
    return gregorian_to_jalali(t.year, t.month, t.day)


def jalali_from_iso(iso: str):
    """(سال، ماه، روز) شمسی از یه تاریخ ISO"""
    dt = datetime.fromisoformat(iso)
    return gregorian_to_jalali(dt.year, dt.month, dt.day)


def pretty_date(iso: str) -> str:
    """'امروز ۲۳:۵۲' / 'دیروز ۱۰:۰۵' / '۶ آذر ۱۴۰۵'"""
    dt = datetime.fromisoformat(iso)
    today = date.today()
    clock = fa(dt.strftime("%H:%M"))
    if dt.date() == today:
        return f"امروز {clock}"
    if dt.date() == today - timedelta(days=1):
        return f"دیروز {clock}"
    jy, jm, jd = gregorian_to_jalali(dt.year, dt.month, dt.day)
    jty, _, _ = gregorian_to_jalali(today.year, today.month, today.day)
    if jy == jty:
        return fa(f"{jd} {MONTHS[jm - 1]}")
    return fa(f"{jd} {MONTHS[jm - 1]} {jy}")
