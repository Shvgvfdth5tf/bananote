from datetime import date
import flet as ft

from jalali import (
    MONTHS as J_MONTHS, GREG_MONTHS, WEEKDAYS, fa, en, weekday_index,
    gregorian_to_jalali, jalali_to_gregorian, jalali_month_length,
)
from hijri import (
    MONTHS as H_MONTHS, gregorian_to_hijri, hijri_to_gregorian, hijri_month_length,
)
from menu import CENTER

CONVERT_TAB = 3
SEGMENTS = [
    ("تاریخ", ft.Icons.EVENT_REPEAT_ROUNDED),
    ("واحد", ft.Icons.STRAIGHTEN_ROUNDED),
    ("تقویم", ft.Icons.CALENDAR_MONTH_ROUNDED),
]
SEG_H = 46
SEG_PAD = 4

CALS = [("j", "شمسی"), ("g", "میلادی"), ("h", "قمری")]


def fmt_date(cal, y, m, d):
    names = {"j": J_MONTHS, "g": GREG_MONTHS, "h": H_MONTHS}[cal]
    return fa(f"{d} {names[m - 1]} {y}")


class ConvertMixin:
    """تب تبدیل (سبز): تبدیل تاریخ + جای بخش‌های واحد و تقویم"""

    # ---------- ابزار ----------
    def hijri_offset(self):
        return int(self.get_setting("hijri_offset", 0))

    def to_all_cals(self, g: date):
        off = self.hijri_offset()
        return {
            "j": gregorian_to_jalali(g.year, g.month, g.day),
            "g": (g.year, g.month, g.day),
            "h": gregorian_to_hijri(g.year, g.month, g.day, off),
        }

    def _chip(self, text, selected, on_click, idx=CONVERT_TAB):
        c = self.colors
        # alignment نداره: تو ردیف‌های wrap و تمام‌صفحه کل عرض رو نمی‌گیره
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=16, vertical=8),
            border_radius=18,
            gradient=self._gradient(idx) if selected else None,
            bgcolor=None if selected else c["surface"],
            border=ft.Border.all(1, ft.Colors.with_opacity(0 if selected else 0.06,
                                                           self.colors["tint"])),
            ink=True,
            on_click=on_click,
            content=ft.Text(text, size=13, font_family=self.bold,
                            color=self.tab_fg(idx) if selected else c["subtext"]),
        )

    def _card(self, content, padding=16):
        return ft.Container(
            padding=padding,
            border_radius=24,
            bgcolor=self.colors["surface"],
            content=content,
        )

    # ---------- قاب اصلی تب ----------
    def _convert_view(self):
        if not hasattr(self, "conv_seg"):
            self.conv_seg = 0

        # هر بخش خودش expand داره (عرض ثابت نداره، پس با تغییر اندازه‌ی پنجره به هم نمی‌ریزه)
        self.seg_boxes = []
        for i, (title, icon) in enumerate(SEGMENTS):
            ic = ft.Icon(icon, size=18)
            tx = ft.Text(title, size=13, font_family=self.bold)
            box = ft.Container(
                expand=True,
                height=SEG_H - SEG_PAD * 2,
                border_radius=16,
                alignment=CENTER,
                animate=ft.Animation(260, ft.AnimationCurve.EASE_OUT),
                on_click=lambda e, idx=i: self._switch_seg(idx),
                content=ft.Row(tight=True, spacing=6, controls=[ic, tx]),
            )
            self.seg_boxes.append((box, ic, tx))
        self._paint_seg()

        seg_bar = ft.Container(
            height=SEG_H,
            padding=SEG_PAD,
            border_radius=20,
            bgcolor=self.colors["surface"],
            border=ft.Border.all(1, ft.Colors.with_opacity(0.06, self.colors["tint"])),
            content=ft.Row(spacing=0, controls=[b for b, _, _ in self.seg_boxes]),
        )

        self.conv_host = ft.Container(content=self._seg_content(self.conv_seg))
        return ft.Column(key="convert", spacing=14, controls=[seg_bar, self.conv_host])

    def _paint_seg(self):
        fg = self.tab_fg(CONVERT_TAB)
        for i, (box, ic, tx) in enumerate(self.seg_boxes):
            on = i == self.conv_seg
            box.gradient = self._gradient(CONVERT_TAB) if on else None
            box.shadow = self._glow(CONVERT_TAB, 12) if on else None
            color = fg if on else self.colors["subtext"]
            ic.color = color
            tx.color = color

    def _switch_seg(self, idx):
        if idx == self.conv_seg:
            return
        self.conv_seg = idx
        self._paint_seg()
        self.conv_host.content = self._seg_content(idx)
        self.page.update()

    def _seg_content(self, idx):
        if idx == 0:
            return self._date_conv_view()
        if idx == 1:
            return self._units_view()       # از UnitsMixin
        return self._calendar_view()        # از CalendarMixin

    # ---------- تبدیل تاریخ ----------
    def _date_conv_view(self):
        if not hasattr(self, "dc"):
            jy, jm, jd = gregorian_to_jalali(*date.today().timetuple()[:3])
            self.dc = {"cal": "j", "y": jy, "m": jm, "d": jd}
        self.dc_box = ft.Container()
        self._build_dc()
        return self.dc_box

    def _build_dc(self):
        c = self.colors
        dc = self.dc
        names = {"j": J_MONTHS, "g": GREG_MONTHS, "h": H_MONTHS}[dc["cal"]]

        cal_row = ft.Row(
            spacing=8,
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[
                self._chip(t, k == dc["cal"], lambda e, k=k: self._dc_set_cal(k))
                for k, t in CALS
            ],
        )

        def field(value, hint, width, key):
            return ft.TextField(
                value=fa(value),
                hint_text=hint,
                width=width,
                text_align=ft.TextAlign.CENTER,
                keyboard_type=ft.KeyboardType.NUMBER,
                border_radius=16,
                filled=True,
                fill_color=ft.Colors.with_opacity(0.05, self.colors["tint"]),
                border_color=ft.Colors.TRANSPARENT,
                focused_border_color=self._gradient(CONVERT_TAB).colors[1],
                text_style=ft.TextStyle(font_family=self.bold, size=17, color=c["text"]),
                hint_style=ft.TextStyle(color=c["subtext"]),
                content_padding=ft.Padding.symmetric(horizontal=6, vertical=10),
                on_change=lambda e, k=key: self._dc_field(k, e),
            )

        self.dc_month_text = ft.Text(names[dc["m"] - 1], size=15, font_family=self.bold,
                                     color=c["text"], text_align=ft.TextAlign.CENTER)
        month_stepper = ft.Container(
            expand=True,
            height=50,
            border_radius=16,
            bgcolor=ft.Colors.with_opacity(0.05, self.colors["tint"]),
            content=ft.Row(
                spacing=0,
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.IconButton(icon=ft.Icons.CHEVRON_RIGHT_ROUNDED, icon_color=c["subtext"],
                                  on_click=lambda e: self._dc_month(-1)),
                    ft.Container(expand=True, alignment=CENTER, content=self.dc_month_text),
                    ft.IconButton(icon=ft.Icons.CHEVRON_LEFT_ROUNDED, icon_color=c["subtext"],
                                  on_click=lambda e: self._dc_month(1)),
                ],
            ),
        )

        inputs = self._card(
            ft.Column(
                spacing=12,
                controls=[
                    ft.Row(
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            field(dc["d"], "روز", 64, "d"),
                            month_stepper,
                            field(dc["y"], "سال", 84, "y"),
                        ],
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=[self._chip("امروز", False, lambda e: self._dc_today())],
                    ),
                ],
            )
        )

        # نتیجه‌ها
        self.dc_rows = {}
        rows = []
        for k, t in CALS:
            val = ft.Text("", size=15, font_family=self.bold, color=c["text"])
            self.dc_rows[k] = val
            rows.append(
                ft.Row(
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(
                            width=62,
                            padding=ft.Padding.symmetric(vertical=4),
                            border_radius=10,
                            alignment=CENTER,
                            bgcolor=ft.Colors.with_opacity(0.08, self.colors["tint"]),
                            content=ft.Text(t, size=12, color=c["subtext"]),
                        ),
                        val,
                    ],
                )
            )
        self.dc_weekday = ft.Text("", size=13, color=c["subtext"])
        self.dc_distance = ft.Text("", size=13, font_family=self.bold,
                                   color=self._gradient(CONVERT_TAB).colors[1])
        self.dc_events = ft.Column(spacing=4)
        self.dc_error = ft.Text("این تاریخ درست نیست 🤔", size=14, color="#FF5A5F", visible=False)
        self.dc_result = ft.Column(
            spacing=10,
            controls=rows + [
                ft.Divider(height=1, color=ft.Colors.with_opacity(0.08, self.colors["tint"])),
                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                       controls=[self.dc_weekday, self.dc_distance]),
                self.dc_events,
            ],
        )
        results = self._card(ft.Column(spacing=0, controls=[self.dc_error, self.dc_result]))

        self.dc_box.content = ft.Column(
            spacing=12,
            controls=[cal_row, inputs, results, self._hijri_offset_row()],
        )
        self._dc_refresh(update=False)

    def _hijri_offset_row(self):
        c = self.colors
        self.off_text = ft.Text(self._off_label(), size=14, font_family=self.bold,
                                color=c["text"], width=40, text_align=ft.TextAlign.CENTER)
        return self._card(
            ft.Row(
                spacing=4,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Column(
                        spacing=0,
                        expand=True,
                        controls=[
                            ft.Text("تصحیح تاریخ قمری", size=13, font_family=self.bold,
                                    color=c["text"]),
                            ft.Text("اگه با تقویم رسمی یه روز فرق داشت", size=11,
                                    color=c["subtext"]),
                        ],
                    ),
                    ft.IconButton(icon=ft.Icons.REMOVE_ROUNDED, icon_color=c["subtext"],
                                  on_click=lambda e: self._change_offset(-1)),
                    self.off_text,
                    ft.IconButton(icon=ft.Icons.ADD_ROUNDED, icon_color=c["subtext"],
                                  on_click=lambda e: self._change_offset(1)),
                ],
            ),
            padding=ft.Padding.only(right=16, left=6, top=8, bottom=8),
        )

    def _off_label(self):
        off = self.hijri_offset()
        return fa(f"+{off}") if off > 0 else fa(off)

    def _change_offset(self, step):
        off = max(-2, min(2, self.hijri_offset() + step))
        self.set_setting("hijri_offset", off)
        self.off_text.value = self._off_label()
        self._dc_refresh()

    # ---------- منطق ----------
    def _dc_gdate(self):
        """تاریخ میلادیِ ورودی فعلی (یا None اگه نادرسته)"""
        dc = self.dc
        y, m, d = dc["y"], dc["m"], dc["d"]
        try:
            if not y or not d or y < 1 or d < 1:
                return None
            if dc["cal"] == "j":
                if not (1200 <= y <= 1600) or d > jalali_month_length(y, m):
                    return None
                return date(*jalali_to_gregorian(y, m, d))
            if dc["cal"] == "g":
                if not (1800 <= y <= 2200):
                    return None
                return date(y, m, d)
            if not (1200 <= y <= 1650) or d > hijri_month_length(y, m):
                return None
            return date(*hijri_to_gregorian(y, m, d, self.hijri_offset()))
        except (ValueError, OverflowError):
            return None

    def _dc_refresh(self, update=True):
        c = self.colors
        g = self._dc_gdate()
        ok = g is not None
        self.dc_error.visible = not ok
        self.dc_result.visible = ok
        if ok:
            for k, (y, m, d) in self.to_all_cals(g).items():
                self.dc_rows[k].value = fmt_date(k, y, m, d)
            self.dc_weekday.value = WEEKDAYS[weekday_index(g)]
            diff = (g - date.today()).days
            if diff == 0:
                self.dc_distance.value = "امروز"
            elif diff > 0:
                self.dc_distance.value = fa(f"{diff:,}").replace(",", "٬") + " روز دیگه"
            else:
                self.dc_distance.value = fa(f"{-diff:,}").replace(",", "٬") + " روز پیش"

            from occasions import occasions
            evs = occasions(g, self.hijri_offset())
            self.dc_events.controls = [
                ft.Row(spacing=6, controls=[
                    ft.Icon(ft.Icons.CIRCLE, size=8, color="#FF5A5F" if hol else c["subtext"]),
                    ft.Text(t + (" (تعطیل)" if hol else ""), size=12,
                            color="#FF5A5F" if hol else c["subtext"], expand=True),
                ])
                for t, hol in evs
            ]
        if update:
            self.page.update()

    def _dc_field(self, key, e):
        raw = e.data if isinstance(e.data, str) else (e.control.value or "")
        digits = "".join(ch for ch in en(raw) if ch.isdigit())[:4]   # فقط رقم، حداکثر ۴
        shown = fa(digits)
        if e.control.value != shown:           # حروف حذف و انگلیسی فارسی می‌شه
            e.control.value = shown
            try:
                e.control.update()
            except Exception:
                pass
        self.dc[key] = int(digits) if digits else 0
        self._dc_refresh()

    def _dc_month(self, step):
        names = {"j": J_MONTHS, "g": GREG_MONTHS, "h": H_MONTHS}[self.dc["cal"]]
        self.dc["m"] = (self.dc["m"] - 1 + step) % 12 + 1
        self.dc_month_text.value = names[self.dc["m"] - 1]
        self._dc_refresh()

    def _dc_set_cal(self, cal):
        if cal == self.dc["cal"]:
            return
        g = self._dc_gdate() or date.today()
        y, m, d = self.to_all_cals(g)[cal]
        self.dc = {"cal": cal, "y": y, "m": m, "d": d}
        self._build_dc()
        self.page.update()

    def _dc_today(self):
        y, m, d = self.to_all_cals(date.today())[self.dc["cal"]]
        self.dc.update({"y": y, "m": m, "d": d})
        self._build_dc()
        self.page.update()
