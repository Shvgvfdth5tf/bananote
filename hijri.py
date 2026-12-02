"""تاریخ قمری (هجری) به روش رؤیت هلال در تهران — بدون پکیج اضافه

ایران ماه قمری رو با رؤیت هلال شروع می‌کنه، نه با جدول ثابت.
اینجا لحظه‌ی مقارنه (ماه نو) با فرمول‌های نجومی Meeus حساب می‌شه و
اگه سن ماه موقع غروب تهران به حد دیده شدن رسیده باشه، فرداش اول ماهه.
ممکنه گاهی یک روز با تقویم رسمی فرق کنه؛ برای همین «تصحیح» (offset) داریم.
"""
import math
from datetime import date, timedelta

MONTHS = [
    "محرم", "صفر", "ربیع‌الاول", "ربیع‌الثانی", "جمادی‌الاول", "جمادی‌الثانی",
    "رجب", "شعبان", "رمضان", "شوال", "ذی‌القعده", "ذی‌الحجه",
]

TEHRAN_LAT = 35.69
TEHRAN_LON = 51.39
MIN_AGE_HOURS = 15.0      # کمترین سن ماه (ساعت) موقع غروب برای دیده شدن هلال

_JD_UNIX = 2440587.5      # روز ژولینی ۱ ژانویه‌ی ۱۹۷۰ (نیمه‌شب UTC)
_start_cache = {}


# ---------- ابزار ----------
def _jdn(d: date) -> int:
    """شماره‌ی روز ژولینی (ظهر همون روز)"""
    return d.toordinal() + 1721425


def _date_from_jd(jd: float) -> date:
    """روز ژولینی (UTC) ← تاریخ میلادی"""
    return date.fromordinal(int(math.floor(jd - 1721424.5)))


# ---------- لحظه‌ی ماه نو (Meeus، فصل ۴۹) ----------
def _new_moon_jde(k: int) -> float:
    T = k / 1236.85
    jde = (2451550.09766 + 29.530588861 * k + 0.00015437 * T ** 2
           - 0.000000150 * T ** 3 + 0.00000000073 * T ** 4)
    E = 1 - 0.002516 * T - 0.0000074 * T ** 2
    r = math.radians
    M = r(2.5534 + 29.10535670 * k - 0.0000014 * T ** 2)
    Mp = r(201.5643 + 385.81693528 * k + 0.0107582 * T ** 2)
    F = r(160.7108 + 390.67050284 * k - 0.0016118 * T ** 2)
    Om = r(124.7746 - 1.56375588 * k + 0.0020672 * T ** 2)
    jde += (-0.40720 * math.sin(Mp) + 0.17241 * E * math.sin(M)
            + 0.01608 * math.sin(2 * Mp) + 0.01039 * math.sin(2 * F)
            + 0.00739 * E * math.sin(Mp - M) - 0.00514 * E * math.sin(Mp + M)
            + 0.00208 * E * E * math.sin(2 * M) - 0.00111 * math.sin(Mp - 2 * F)
            - 0.00057 * math.sin(Mp + 2 * F) + 0.00056 * E * math.sin(2 * Mp + M)
            - 0.00042 * math.sin(3 * Mp) + 0.00042 * E * math.sin(M + 2 * F)
            + 0.00038 * E * math.sin(M - 2 * F) - 0.00024 * E * math.sin(2 * Mp - M)
            - 0.00017 * math.sin(Om) - 0.00007 * math.sin(Mp + 2 * M))
    return jde - 0.0008   # TT ← UTC (تقریبی، حدود ۷۰ ثانیه)


def _sunset_jd(d: date) -> float:
    """لحظه‌ی غروب آفتاب در تهران (روز ژولینی UTC)"""
    n = d.timetuple().tm_yday
    g = 2 * math.pi / 365 * (n - 1)
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g)
            - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g))
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                    - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    lat = math.radians(TEHRAN_LAT)
    cos_h = (math.cos(math.radians(90.833)) / (math.cos(lat) * math.cos(decl))
             - math.tan(lat) * math.tan(decl))
    h = math.degrees(math.acos(max(-1.0, min(1.0, cos_h))))
    minutes_utc = 720 - 4 * (TEHRAN_LON - h) - eqt
    return _jdn(d) - 0.5 + minutes_utc / 1440


def _month_start(k: int) -> date:
    """اولین روز ماه قمریِ مربوط به ماه نو شماره‌ی k"""
    if k in _start_cache:
        return _start_cache[k]
    conj = _new_moon_jde(k)
    d = _date_from_jd(conj)
    while True:
        age = (_sunset_jd(d) - conj) * 24
        if age >= MIN_AGE_HOURS:
            break
        d += timedelta(days=1)
    start = d + timedelta(days=1)
    _start_cache[k] = start
    return start


def _k_near(d: date) -> int:
    year = d.year + (d.timetuple().tm_yday - 1) / 365.25
    return int(math.floor((year - 2000) * 12.3685))


def _start_on_or_before(d: date):
    """(k، شروع ماه) برای ماهی که d داخلشه"""
    k = _k_near(d) + 1
    while _month_start(k) > d:
        k -= 1
    return k, _month_start(k)


# ---------- جدول ثابت (فقط برای پیدا کردن شماره‌ی ماه و سال) ----------
def _tab_to_jd(y, m, d):
    return d + math.ceil(29.5 * (m - 1)) + (y - 1) * 354 + (3 + 11 * y) // 30 + 1948439


def _tab_from_jd(jd):
    y = (30 * (jd - 1948440) + 10646) // 10631
    m = min(12, math.ceil((jd - (29 + _tab_to_jd(y, 1, 1))) / 29.5) + 1)
    return y, m, jd - _tab_to_jd(y, m, 1) + 1


# ---------- تبدیل‌ها ----------
def gregorian_to_hijri(gy, gm, gd, offset=0):
    d = date(gy, gm, gd) - timedelta(days=offset)
    _, start = _start_on_or_before(d)
    hy, hm, _ = _tab_from_jd(_jdn(start + timedelta(days=14)))   # وسط ماه
    return hy, hm, (d - start).days + 1


def hijri_month_start(hy, hm) -> date:
    mid = date.fromordinal(_tab_to_jd(hy, hm, 15) - 1721425)
    _, start = _start_on_or_before(mid)
    return start


def hijri_month_length(hy, hm) -> int:
    start = hijri_month_start(hy, hm)
    k, _ = _start_on_or_before(start)
    return (_month_start(k + 1) - start).days


def hijri_to_gregorian(hy, hm, hd, offset=0):
    g = hijri_month_start(hy, hm) + timedelta(days=hd - 1 + offset)
    return g.year, g.month, g.day
