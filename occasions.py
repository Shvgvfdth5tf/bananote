"""مناسبت‌ها و تعطیلی‌های رسمی ایران (شمسی، قمری، میلادی)"""
from datetime import date, timedelta

from jalali import gregorian_to_jalali, jalali_month_length, weekday_index
from hijri import gregorian_to_hijri, hijri_month_length

# (ماه، روز): (متن، تعطیل؟)
SOLAR = {
    (1, 1): ("جشن نوروز، آغاز سال نو", True),
    (1, 2): ("عید نوروز", True),
    (1, 3): ("عید نوروز", True),
    (1, 4): ("عید نوروز", True),
    (1, 12): ("روز جمهوری اسلامی", True),
    (1, 13): ("روز طبیعت (سیزده‌به‌در)", True),
    (2, 12): ("روز معلم", False),
    (3, 14): ("رحلت امام خمینی", True),
    (3, 15): ("قیام ۱۵ خرداد", True),
    (7, 1): ("آغاز سال تحصیلی", False),
    (9, 16): ("روز دانشجو", False),
    (9, 30): ("شب یلدا", False),
    (11, 22): ("پیروزی انقلاب اسلامی", True),
    (12, 29): ("ملی شدن صنعت نفت", True),
}

# (ماه قمری، روز)؛ روز 0 یعنی «آخرین روز ماه»
LUNAR = {
    (1, 1): ("آغاز سال قمری", False),
    (1, 9): ("تاسوعای حسینی", True),
    (1, 10): ("عاشورای حسینی", True),
    (2, 20): ("اربعین حسینی", True),
    (2, 28): ("رحلت پیامبر اکرم و شهادت امام حسن مجتبی", True),
    (2, 0): ("شهادت امام رضا", True),
    (3, 8): ("شهادت امام حسن عسکری", True),
    (3, 17): ("میلاد پیامبر اکرم و امام جعفر صادق", True),
    (6, 3): ("شهادت حضرت فاطمه زهرا", True),
    (6, 20): ("ولادت حضرت فاطمه زهرا، روز مادر", False),
    (7, 13): ("ولادت امام علی، روز پدر", True),
    (7, 27): ("عید مبعث", True),
    (8, 15): ("ولادت حضرت قائم", True),
    (9, 1): ("آغاز ماه رمضان", False),
    (9, 19): ("شب قدر", False),
    (9, 21): ("شهادت امام علی", True),
    (10, 1): ("عید سعید فطر", True),
    (10, 2): ("تعطیل به مناسبت عید فطر", True),
    (10, 25): ("شهادت امام جعفر صادق", True),
    (12, 9): ("روز عرفه", False),
    (12, 10): ("عید سعید قربان", True),
    (12, 18): ("عید سعید غدیر خم", True),
}

GREGORIAN = {
    (1, 1): ("آغاز سال میلادی", False),
    (12, 25): ("کریسمس", False),
}


def _last_wednesday_eve(jy) -> tuple:
    """چهارشنبه‌سوری: سه‌شنبه‌شبِ آخرین چهارشنبه‌ی سال"""
    from jalali import jalali_to_date
    d = jalali_to_date(jy, 12, jalali_month_length(jy, 12))
    while weekday_index(d) != 4:      # چهارشنبه
        d -= timedelta(days=1)
    return gregorian_to_jalali(*(d - timedelta(days=1)).timetuple()[:3])


def occasions(g: date, hijri_offset=0):
    """لیست (متن، تعطیل؟) برای یه روز"""
    out = []
    jy, jm, jd = gregorian_to_jalali(g.year, g.month, g.day)
    hy, hm, hd = gregorian_to_hijri(g.year, g.month, g.day, hijri_offset)

    if (jm, jd) in SOLAR:
        out.append(SOLAR[(jm, jd)])
    if jm == 12 and (jy, jm, jd) == _last_wednesday_eve(jy):
        out.append(("چهارشنبه‌سوری", False))
    if (hm, hd) in LUNAR:
        out.append(LUNAR[(hm, hd)])
    if (hm, 0) in LUNAR and hd == hijri_month_length(hy, hm):
        out.append(LUNAR[(hm, 0)])
    if (g.month, g.day) in GREGORIAN:
        out.append(GREGORIAN[(g.month, g.day)])
    return out


def is_holiday(g: date, hijri_offset=0) -> bool:
    if weekday_index(g) == 6:   # جمعه
        return True
    return any(h for _, h in occasions(g, hijri_offset))
