import math
import flet as ft

from jalali import fa, en
from menu import CENTER

CONVERT_TAB = 3

# (اسم واحد، ضریب نسبت به واحد پایه)
UNITS = {
    "طول": [
        ("میلی‌متر", 0.001), ("سانتی‌متر", 0.01), ("متر", 1), ("کیلومتر", 1000),
        ("اینچ", 0.0254), ("فوت", 0.3048), ("یارد", 0.9144), ("مایل", 1609.344),
    ],
    "وزن": [
        ("گرم", 0.001), ("کیلوگرم", 1), ("تن", 1000), ("مثقال", 0.004608),
        ("سیر", 0.075), ("پوند", 0.45359237), ("اونس", 0.028349523125), ("قیراط", 0.0002),
    ],
    "دما": [("سلسیوس", None), ("فارنهایت", None), ("کلوین", None)],
    "حجم": [
        ("میلی‌لیتر", 0.001), ("لیتر", 1), ("متر مکعب", 1000), ("گالن", 3.785411784),
        ("لیوان", 0.24), ("قاشق غذاخوری", 0.015), ("قاشق چای‌خوری", 0.005),
    ],
    "مساحت": [
        ("سانتی‌متر مربع", 0.0001), ("متر مربع", 1), ("هکتار", 10000),
        ("کیلومتر مربع", 1e6), ("فوت مربع", 0.09290304), ("ایکر", 4046.8564224),
    ],
    "سرعت": [
        ("کیلومتر بر ساعت", 1 / 3.6), ("متر بر ثانیه", 1),
        ("مایل بر ساعت", 0.44704), ("گره دریایی", 0.514444),
    ],
    "زمان": [
        ("ثانیه", 1), ("دقیقه", 60), ("ساعت", 3600), ("روز", 86400),
        ("هفته", 604800), ("سال", 31536000),
    ],
    "داده": [
        ("بایت", 1), ("کیلوبایت", 1024), ("مگابایت", 1024 ** 2),
        ("گیگابایت", 1024 ** 3), ("ترابایت", 1024 ** 4),
    ],
}

DEFAULT_UNIT = {"طول": 1, "وزن": 1, "دما": 0, "حجم": 1, "مساحت": 1,
                "سرعت": 0, "زمان": 2, "داده": 2}


def _to_celsius(v, unit):
    if unit == "فارنهایت":
        return (v - 32) * 5 / 9
    if unit == "کلوین":
        return v - 273.15
    return v


def _from_celsius(c, unit):
    if unit == "فارنهایت":
        return c * 9 / 5 + 32
    if unit == "کلوین":
        return c + 273.15
    return c


def _group(int_part: str) -> str:
    """۱۲۳۴۵۶۷ ← ۱٬۲۳۴٬۵۶۷"""
    out = ""
    while len(int_part) > 3:
        out = "٬" + int_part[-3:] + out
        int_part = int_part[:-3]
    return int_part + out


def fmt_num(v):
    """عدد خوانا و فارسی، بدون نماد علمی: ۱٬۲۳۴٫۵ ، ۰٫۰۰۰۹۷۶۶ ، ۲٫۵ میلیارد"""
    if v == 0:
        return "۰"
    a = abs(v)
    sign = "−" if v < 0 else ""

    # خیلی بزرگ ← با کلمه
    for size, word in ((1e15, "هزار تریلیون"), (1e12, "تریلیون"), (1e9, "میلیارد")):
        if a >= size:
            return sign + fmt_num(a / size) + " " + word

    # خیلی کوچیک ← تقریباً صفر
    if a < 1e-6:
        return "≈ ۰"

    if a >= 1:
        decimals = 4
    else:
        # کوچیک‌تر از ۱: ۴ رقم معنی‌دار نشون داده بشه
        decimals = -math.floor(math.log10(a)) + 3
    txt = f"{a:.{decimals}f}"
    if "." in txt:
        txt = txt.rstrip("0").rstrip(".")
    int_part, _, dec_part = txt.partition(".")
    txt = _group(int_part) + ("٫" + dec_part if dec_part else "")
    return sign + fa(txt)


def clean_number(raw: str, allow_negative=False) -> str:
    """فقط رقم، یه ممیز و (برای دما) منفی؛ همه به انگلیسی"""
    raw = en(raw).replace("٫", ".").replace("/", ".").replace(",", ".")
    out, has_dot = "", False
    for i, ch in enumerate(raw):
        if ch.isdigit():
            out += ch
        elif ch == "." and not has_dot:
            out += "." if out else "0."
            has_dot = True
        elif ch in "-−" and allow_negative and not out:
            out += "-"
    return out[:18]


def show_number(clean: str) -> str:
    """رشته‌ی تمیز ← نمایش فارسی (ممیز «٫»)"""
    return fa(clean.replace(".", "٫").replace("-", "−"))


class UnitsMixin:
    """بخش تبدیل واحد در تب تبدیل"""

    def _units_view(self):
        if not hasattr(self, "uc"):
            self.uc = {"cat": "طول", "unit": DEFAULT_UNIT["طول"], "value": "1"}
        self.units_box = ft.Container()
        self._build_units()
        return self.units_box

    def _build_units(self):
        c = self.colors
        uc = self.uc
        units = UNITS[uc["cat"]]

        # دسته‌ها می‌رن خط بعد (نه اسکرول افقی) تا همه‌شون همیشه دیده بشن
        cats = ft.Row(
            spacing=8,
            wrap=True,
            run_spacing=8,
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[
                self._chip(cat, cat == uc["cat"], lambda e, k=cat: self._uc_set_cat(k))
                for cat in UNITS
            ],
        )

        value_field = ft.TextField(
            value=show_number(uc["value"]),
            hint_text="عدد",
            keyboard_type=ft.KeyboardType.NUMBER,
            text_align=ft.TextAlign.CENTER,
            border_radius=18,
            filled=True,
            fill_color=ft.Colors.with_opacity(0.05, self.colors["tint"]),
            border_color=ft.Colors.TRANSPARENT,
            focused_border_color=self._gradient(CONVERT_TAB).colors[1],
            text_style=ft.TextStyle(font_family=self.bold, size=24, color=c["text"]),
            hint_style=ft.TextStyle(color=c["subtext"]),
            content_padding=ft.Padding.symmetric(horizontal=12, vertical=12),
            on_change=self._uc_value,
        )

        from_units = ft.Row(
            spacing=8,
            wrap=True,
            run_spacing=8,
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[
                self._chip(name, i == uc["unit"], lambda e, i=i: self._uc_set_unit(i))
                for i, (name, _) in enumerate(units)
            ],
        )

        self.uc_results = ft.Column(spacing=8)
        self.units_box.content = ft.Column(
            spacing=12,
            controls=[
                cats,
                self._card(ft.Column(spacing=12, controls=[value_field, from_units])),
                self.uc_results,
            ],
        )
        self._uc_refresh(update=False)

    def _uc_number(self):
        raw = self.uc["value"]
        if raw in ("", "-", "0.", "-0."):
            return None if raw in ("", "-") else 0.0
        try:
            return float(raw)
        except ValueError:
            return None

    def _uc_refresh(self, update=True):
        c = self.colors
        units = UNITS[self.uc["cat"]]
        src_name, src_factor = units[self.uc["unit"]]
        v = self._uc_number()

        rows = []
        if v is None:
            rows.append(self._card(ft.Text("یه عدد درست بنویس 🔢", size=14, color=c["subtext"],
                                           text_align=ft.TextAlign.CENTER)))
        else:
            for i, (name, factor) in enumerate(units):
                if i == self.uc["unit"]:
                    continue
                if self.uc["cat"] == "دما":
                    out = _from_celsius(_to_celsius(v, src_name), name)
                else:
                    out = v * src_factor / factor
                rows.append(
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=18, vertical=12),
                        border_radius=20,
                        bgcolor=c["surface"],
                        content=ft.Row(
                            spacing=10,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Text(name, size=13, color=c["subtext"], expand=True),
                                ft.Text(fmt_num(out), size=16, font_family=self.bold,
                                        color=c["text"], selectable=True),
                            ],
                        ),
                    )
                )
        self.uc_results.controls = rows
        if update:
            self.page.update()

    def _uc_value(self, e):
        raw = e.data if isinstance(e.data, str) else (e.control.value or "")
        clean = clean_number(raw, allow_negative=self.uc["cat"] == "دما")
        shown = show_number(clean)
        if e.control.value != shown:           # حروف حذف و انگلیسی فارسی می‌شه
            e.control.value = shown
            try:
                e.control.update()
            except Exception:
                pass
        self.uc["value"] = clean
        self._uc_refresh()

    def _uc_set_cat(self, cat):
        if cat == self.uc["cat"]:
            return
        if cat != "دما":
            self.uc["value"] = self.uc["value"].lstrip("-")   # منفی فقط برای دما
        self.uc["cat"] = cat
        self.uc["unit"] = DEFAULT_UNIT[cat]
        self._build_units()
        self.page.update()

    def _uc_set_unit(self, i):
        if i == self.uc["unit"]:
            return
        self.uc["unit"] = i
        self._build_units()
        self.page.update()
