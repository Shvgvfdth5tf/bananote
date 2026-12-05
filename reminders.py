import uuid
from datetime import date, datetime, timedelta
import flet as ft

from jalali import (MONTHS, fa, en, today_jalali, jalali_to_date, jalali_month_length,
                    gregorian_to_jalali)
from menu import CENTER

REMINDER_TAB = 2

REPEATS = [
    ("none", "فقط یه بار"),
    ("daily", "هر روز"),
    ("weekly", "هر هفته"),
    ("monthly", "هر ماه (شمسی)"),
    ("yearly", "هر سال (شمسی)"),
]
REPEAT_SHORT = {"daily": "هر روز", "weekly": "هر هفته",
                "monthly": "هر ماه", "yearly": "هر سال"}
QUICK_TIMES = [(8, 0), (12, 0), (18, 0), (21, 0)]


# ---------- محاسبه‌ی تاریخ ----------
def _when(rem):
    """زمان یادآوری به‌صورت datetime (بدون ساعت ← آخر روز، که تا آخر روز «گذشته» حساب نشه)"""
    d = date.fromisoformat(rem["date"])
    if rem.get("time"):
        h, m = (int(x) for x in rem["time"].split(":"))
        return datetime(d.year, d.month, d.day, h, m)
    return datetime(d.year, d.month, d.day, 23, 59)


def next_date(rem_date: date, repeat: str) -> date:
    """تاریخِ دفعه‌ی بعدِ یه یادآوری تکراری (ماه و سال بر پایه‌ی تقویم شمسی)"""
    if repeat == "daily":
        return rem_date + timedelta(days=1)
    if repeat == "weekly":
        return rem_date + timedelta(days=7)
    jy, jm, jd = gregorian_to_jalali(rem_date.year, rem_date.month, rem_date.day)
    if repeat == "monthly":
        jm += 1
        if jm > 12:
            jm, jy = 1, jy + 1
    elif repeat == "yearly":
        jy += 1
    else:
        return rem_date
    return jalali_to_date(jy, jm, min(jd, jalali_month_length(jy, jm)))


def describe_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    today = date.today()
    if d == today:
        return "امروز"
    if d == today + timedelta(days=1):
        return "فردا"
    if d == today - timedelta(days=1):
        return "دیروز"
    jy, jm, jd = gregorian_to_jalali(d.year, d.month, d.day)
    jty = today_jalali()[0]
    txt = f"{jd} {MONTHS[jm - 1]}" + ("" if jy == jty else f" {jy}")
    return fa(txt)


class RemindersMixin:
    """تب یادآوری‌ها: ساختن، ویرایش، حذف و لیست (اعلان‌ها تو فاز بعدی)"""

    # ---------- داده ----------
    def _reminders(self):
        return self.data.setdefault("reminders", [])

    def _get_reminder(self, rid):
        return next((r for r in self._reminders() if r["id"] == rid), None)

    def _sorted_reminders(self):
        now = datetime.now()
        late, soon, done = [], [], []
        for r in self._reminders():
            if r.get("done"):
                done.append(r)
            elif _when(r) < now:
                late.append(r)
            else:
                soon.append(r)
        late.sort(key=_when)
        soon.sort(key=_when)
        done.sort(key=_when, reverse=True)
        return late, soon, done

    def reminders_by_day(self, first: date, last: date):
        """{تاریخ: [یادآوری‌ها]} برای بازه‌ی first..last (تکراری‌ها هم حساب می‌شن)"""
        out = {}
        for r in self._reminders():
            if r.get("done"):
                continue
            repeat = r.get("repeat", "none")
            d = date.fromisoformat(r["date"])
            guard = 0
            while d <= last and guard < 800:
                if d >= first:
                    out.setdefault(d, []).append(r)
                if repeat == "none":
                    break
                d = next_date(d, repeat)
                guard += 1
        return out

    def _reminders_changed(self):
        self.save_data()
        self.tab_host.content = self._reminders_view()
        self.page.update()
        self.notify_changed()              # از NotifyMixin

    # ---------- نمایش تب ----------
    def _reminders_view(self):
        c = self.colors
        s = self.text_scale()
        late, soon, done = self._sorted_reminders()

        controls = [
            self.s_button("یادآوری جدید", ft.Icons.ADD_ALARM_ROUNDED,
                          lambda e: self.page.run_task(self.open_reminder_form, None)),
        ]
        if not (late or soon or done):
            controls.append(
                ft.Container(
                    padding=ft.Padding.only(top=70),
                    alignment=CENTER,
                    content=ft.Column(
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=10,
                        controls=[
                            ft.Icon(ft.Icons.ALARM_ROUNDED, size=48, color=c["subtext"]),
                            ft.Text("هنوز یادآوری‌ای نداری", size=16 * s,
                                    font_family=self.bold, color=c["subtext"]),
                            ft.Text("یه کار، قرار یا تولد رو اینجا بنویس 🍌", size=13 * s,
                                    color=c["subtext"]),
                        ],
                    ),
                )
            )
        for label, items, danger in (("گذشته", late, True), ("پیش‌رو", soon, False),
                                     ("انجام‌شده", done, False)):
            if not items:
                continue
            controls.append(
                ft.Text(f"{label} ({fa(len(items))})", size=12 * s,
                        font_family=self.bold,
                        color="#FF5A5F" if danger else c["subtext"])
            )
            controls.extend(self._reminder_card(r, danger) for r in items)

        return ft.Container(
            key="reminders",
            content=ft.Column(spacing=10, controls=controls),
        )

    def _reminder_card(self, r, late=False):
        c = self.colors
        s = self.text_scale()
        done = bool(r.get("done"))
        idx = REMINDER_TAB

        parts = [describe_date(r["date"])]
        if r.get("time"):
            parts.append(fa(r["time"]))
        if r.get("repeat", "none") != "none":
            parts.append("🔁 " + REPEAT_SHORT[r["repeat"]])
        sub_color = "#FF5A5F" if late else c["subtext"]

        check = ft.Container(
            width=34, height=34,
            border_radius=17,
            alignment=CENTER,
            gradient=self._gradient(idx) if done else None,
            border=None if done else ft.Border.all(2, ft.Colors.with_opacity(0.3, c["subtext"])),
            ink=True,
            tooltip="انجام شد",
            on_click=lambda e, i=r["id"]: self._reminder_toggle(i),
            content=ft.Icon(ft.Icons.CHECK_ROUNDED, size=20, color=self.tab_fg(idx),
                            visible=done),
        )
        body = [
            ft.Text(r["title"], size=15 * s, font_family=self.bold,
                    color=c["subtext"] if done else c["text"], max_lines=2,
                    overflow=ft.TextOverflow.ELLIPSIS),
            ft.Text("  ·  ".join(parts), size=12 * s, color=sub_color),
        ]
        if r.get("note"):
            body.append(ft.Text(r["note"], size=12 * s, color=c["subtext"], max_lines=2,
                                overflow=ft.TextOverflow.ELLIPSIS))
        linked = next((n for n in self.data["notes"] if n["id"] == r.get("note_id")), None)
        link_btn = ft.IconButton(
            icon=ft.Icons.STICKY_NOTE_2_OUTLINED, icon_size=20,
            icon_color=self._gradient(idx).colors[1],
            tooltip="باز کردن یادداشت وصل‌شده",
            visible=linked is not None,
            on_click=lambda e, i=r.get("note_id"): self.open_note(i),
        )
        delete = ft.IconButton(
            icon=ft.Icons.DELETE_OUTLINE_ROUNDED, icon_size=20, icon_color=c["subtext"],
            tooltip="حذف",
            on_click=lambda e, i=r["id"]: self._reminder_delete(i),
        )
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=12, vertical=10),
            border_radius=22,
            bgcolor=c["surface"],
            ink=True,
            on_click=lambda e, i=r["id"]: self.page.run_task(self.open_reminder_form, i),
            content=ft.Row(
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[check,
                          ft.Container(expand=True, opacity=0.55 if done else 1,
                                       content=ft.Column(spacing=2, controls=body)),
                          link_btn, delete],
            ),
        )

    # ---------- انجام شد / حذف ----------
    def _reminder_toggle(self, rid):
        r = self._get_reminder(rid)
        if not r:
            return
        repeat = r.get("repeat", "none")
        if repeat != "none" and not r.get("done"):
            # تکراری: انجام‌شده نمی‌شه، می‌ره سراغ دفعه‌ی بعد
            d = date.fromisoformat(r["date"])
            for _ in range(2000):
                d = next_date(d, repeat)
                r["date"] = d.isoformat()
                if _when(r) > datetime.now():
                    break
            self._reminders_changed()
            self.toast(f"دفعه‌ی بعد: {describe_date(r['date'])} ✓")
            return
        r["done"] = not r.get("done")
        self._reminders_changed()
        self.toast("انجام شد ✓" if r["done"] else "برگشت به لیست")

    def _reminder_delete(self, rid):
        r = self._get_reminder(rid)
        if not r:
            return
        pos = self._reminders().index(r)
        self._reminders().remove(r)
        self._reminders_changed()

        def undo(e=None):
            self._reminders().insert(min(pos, len(self._reminders())), r)
            self._reminders_changed()

        self.toast("حذف شد", action="برگردون", on_action=undo, seconds=4)

    # ---------- فرم ----------
    async def open_reminder_form(self, rid=None, day=None):
        r = self._get_reminder(rid) if rid else None
        if r:
            d = date.fromisoformat(r["date"])
            y, m, dd = gregorian_to_jalali(d.year, d.month, d.day)
            hh, mm = (int(x) for x in r["time"].split(":")) if r.get("time") else (None, None)
            self.rf = {"id": rid, "title": r["title"], "note": r.get("note", ""),
                       "y": y, "m": m, "d": dd, "has_time": bool(r.get("time")),
                       "hh": hh if hh is not None else 8, "mm": mm if mm is not None else 0,
                       "repeat": r.get("repeat", "none"),
                       "note_id": r.get("note_id", "")}
        else:
            y, m, dd = today_jalali()
            self.rf = {"id": None, "title": "", "note": "", "y": y, "m": m, "d": dd,
                       "has_time": False, "hh": 8, "mm": 0, "repeat": "none",
                       "note_id": ""}
            if day:
                self.rf["y"], self.rf["m"], self.rf["d"] = gregorian_to_jalali(
                    day.year, day.month, day.day)
        await self.open_sheet("ویرایش یادآوری" if r else "یادآوری جدید",
                              "چی رو، کِی؟", self._rf_controls)

    def _rf_text(self, key, hint, multiline=False):
        c = self.colors
        s = self.text_scale()

        def changed(e):
            self.rf[key] = e.data if isinstance(e.data, str) else (e.control.value or "")

        return ft.TextField(
            value=self.rf[key],
            hint_text=hint,
            on_change=changed,
            multiline=multiline,
            min_lines=2 if multiline else 1,
            max_lines=4 if multiline else 1,
            border_radius=18,
            filled=True,
            fill_color=ft.Colors.with_opacity(0.05, c["tint"]),
            border_color=ft.Colors.TRANSPARENT,
            focused_border_color=self._gradient(REMINDER_TAB).colors[1],
            text_style=ft.TextStyle(font_family=self.bold if not multiline else None,
                                    size=16 * s, color=c["text"]),
            hint_style=ft.TextStyle(color=c["subtext"]),
            content_padding=ft.Padding.symmetric(horizontal=14, vertical=12),
        )

    def _rf_num(self, key, hint, maxlen, pad=False):
        c = self.colors
        v = self.rf[key]

        def changed(e):
            raw = e.data if isinstance(e.data, str) else (e.control.value or "")
            digits = "".join(ch for ch in en(raw) if ch.isdigit())[:maxlen]
            shown = fa(digits)
            if e.control.value != shown:
                e.control.value = shown
                try:
                    e.control.update()
                except Exception:
                    pass
            self.rf[key] = int(digits) if digits else None

        return ft.TextField(
            value="" if v is None else fa(f"{v:02d}" if pad else v),
            hint_text=hint,
            keyboard_type=ft.KeyboardType.NUMBER,
            text_align=ft.TextAlign.CENTER,
            expand=True,
            border_radius=16,
            filled=True,
            fill_color=ft.Colors.with_opacity(0.05, c["tint"]),
            border_color=ft.Colors.TRANSPARENT,
            focused_border_color=self._gradient(REMINDER_TAB).colors[1],
            text_style=ft.TextStyle(font_family=self.bold, size=18, color=c["text"]),
            hint_style=ft.TextStyle(color=c["subtext"]),
            content_padding=ft.Padding.symmetric(horizontal=6, vertical=10),
            on_change=changed,
        )

    def _rf_wheel(self, key, count):
        """چرخ ساعت/دقیقه: فقط با کشیدن بالا و پایین؛ تایپ ندارد، پس مقدار نادرست نمی‌شه"""
        c = self.colors
        ROW_H = 44

        def pick(e):
            try:
                i = int(e.data)
            except (TypeError, ValueError):
                i = getattr(e.control, "selected_index", 0)
            self.rf[key] = max(0, min(count - 1, i))

        cur = min(max(self.rf[key] or 0, 0), count - 1)
        items = [
            ft.Container(
                alignment=CENTER,
                content=ft.Text(fa(f"{i:02d}"), size=24, font_family=self.bold,
                                color=c["text"]),
            )
            for i in range(count)
        ]
        try:
            picker = ft.CupertinoPicker(
                selected_index=cur,
                item_extent=ROW_H,
                magnification=1.15,
                use_magnifier=True,
                on_change=pick,
                controls=items,
            )
        except Exception:
            # اگه چرخ نبود: دکمه‌های بالا/پایین (باز هم بدون تایپ)
            def step(d):
                self.rf[key] = (cur + d) % count
                self.refresh_sheet()
            return ft.Container(
                expand=True,
                border_radius=18,
                bgcolor=ft.Colors.with_opacity(0.05, c["tint"]),
                content=ft.Column(
                    spacing=0, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.IconButton(icon=ft.Icons.KEYBOARD_ARROW_UP_ROUNDED,
                                      icon_color=c["text"], on_click=lambda e: step(1)),
                        ft.Text(fa(f"{cur:02d}"), size=24, font_family=self.bold,
                                color=c["text"]),
                        ft.IconButton(icon=ft.Icons.KEYBOARD_ARROW_DOWN_ROUNDED,
                                      icon_color=c["text"], on_click=lambda e: step(-1)),
                    ],
                ),
            )
        return ft.Container(
            expand=True,
            height=ROW_H * 3,
            border_radius=18,
            bgcolor=ft.Colors.with_opacity(0.05, c["tint"]),
            content=picker,
        )

    def _rf_step_month(self, step):
        self.rf["m"] = (self.rf["m"] or 1) - 1
        self.rf["m"] = (self.rf["m"] + step) % 12 + 1
        self.refresh_sheet()

    def _rf_set(self, **kw):
        self.rf.update(kw)
        self.refresh_sheet()

    def _rf_quick_day(self, days):
        t = date.today() + timedelta(days=days)
        y, m, d = gregorian_to_jalali(t.year, t.month, t.day)
        self._rf_set(y=y, m=m, d=d)

    def _rf_controls(self):
        c = self.colors
        rf = self.rf
        idx = REMINDER_TAB
        label = lambda t: ft.Text(t, size=12, color=c["subtext"])
        chips = lambda items: ft.Row(wrap=True, spacing=8, run_spacing=8, controls=items)
        chip = lambda text, sel, fn: self._chip(text, sel, fn, idx=idx)

        month_row = ft.Row(
            spacing=0,
            expand=2,
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.IconButton(icon=ft.Icons.CHEVRON_RIGHT_ROUNDED, icon_color=c["text"],
                              on_click=lambda e: self._rf_step_month(-1)),
                ft.Text(MONTHS[(rf["m"] or 1) - 1], size=15, font_family=self.bold,
                        color=c["text"], text_align=ft.TextAlign.CENTER),
                ft.IconButton(icon=ft.Icons.CHEVRON_LEFT_ROUNDED, icon_color=c["text"],
                              on_click=lambda e: self._rf_step_month(1)),
            ],
        )

        date_card = self.s_card([
            label("تاریخ (شمسی)"),
            ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                self._rf_num("d", "روز", 2),
                month_row,
                self._rf_num("y", "سال", 4),
            ]),
            chips([
                chip("امروز", False, lambda e: self._rf_quick_day(0)),
                chip("فردا", False, lambda e: self._rf_quick_day(1)),
                chip("پس‌فردا", False, lambda e: self._rf_quick_day(2)),
                chip("هفته‌ی دیگه", False, lambda e: self._rf_quick_day(7)),
            ]),
        ])

        time_items = [
            chips([
                chip("بدون ساعت", not rf["has_time"], lambda e: self._rf_set(has_time=False)),
                chip("با ساعت", rf["has_time"], lambda e: self._rf_set(has_time=True)),
            ])
        ]
        if rf["has_time"]:
            time_items.append(
                ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    self._rf_wheel("mm", 60),
                    ft.Text(":", size=26, font_family=self.bold, color=c["text"]),
                    self._rf_wheel("hh", 24),
                ])
            )
            time_items.append(chips([
                chip(fa(f"{h:02d}:{m:02d}"), rf["hh"] == h and rf["mm"] == m,
                     lambda e, h=h, m=m: self._rf_set(hh=h, mm=m))
                for h, m in QUICK_TIMES
            ]))
        time_card = self.s_card([label("ساعت")] + time_items)

        repeat_card = self.s_card([
            label("تکرار"),
            chips([chip(name, rf["repeat"] == key,
                        lambda e, k=key: self._rf_set(repeat=k))
                   for key, name in REPEATS]),
            self.s_note("«هر ماه» و «هر سال» بر اساس تاریخ شمسی حساب می‌شن "
                        "(مثلاً تولد ۱۲ مهر، هر سال ۱۲ مهر)."),
        ])

        notes = [n for n in self.data["notes"]][:8]
        link_items = [label("وصل کردن به یادداشت (اختیاری)")]
        if notes:
            link_items.append(chips(
                [chip("هیچ‌کدوم", not rf["note_id"], lambda e: self._rf_set(note_id=""))]
                + [chip((n["title"] or "بدون عنوان")[:14], rf["note_id"] == n["id"],
                        lambda e, i=n["id"]: self._rf_set(note_id=i))
                   for n in notes]
            ))
        else:
            link_items.append(self.s_note("هنوز یادداشتی نداری."))
        link_card = self.s_card(link_items)

        return [
            self.s_card([self._rf_text("title", "عنوان (مثلاً: قبض برق)"),
                         self._rf_text("note", "توضیح (اختیاری)", multiline=True)]),
            date_card,
            time_card,
            repeat_card,
            link_card,
            self.s_button("ذخیره", ft.Icons.CHECK_ROUNDED, self._rf_save),
        ]

    async def _rf_save(self, e=None):
        rf = self.rf
        title = (rf["title"] or "").strip()
        if not title:
            self.toast("اول یه عنوان بنویس ✍️")
            return
        y, m, d = rf["y"], rf["m"], rf["d"]
        if not (y and m and d and 1300 <= y <= 1600 and 1 <= m <= 12
                and 1 <= d <= jalali_month_length(y, m)):
            self.toast("تاریخ درست نیست 🤔")
            return
        time = ""
        if rf["has_time"]:
            hh, mm = rf["hh"], rf["mm"]
            if hh is None or mm is None or hh > 23 or mm > 59:
                self.toast("ساعت درست نیست 🤔")
                return
            time = f"{hh:02d}:{mm:02d}"

        fields = {
            "title": title,
            "note": (rf["note"] or "").strip(),
            "date": jalali_to_date(y, m, d).isoformat(),
            "time": time,
            "repeat": rf["repeat"],
            "note_id": rf.get("note_id", ""),
            "done": False,
        }
        r = self._get_reminder(rf["id"]) if rf["id"] else None
        if r:
            r.update(fields)
        else:
            self._reminders().append({
                "id": uuid.uuid4().hex,
                "created": datetime.now().isoformat(timespec="seconds"),
                **fields,
            })
        await self.close_sheet()
        self._reminders_changed()
        self.toast("ذخیره شد ✓")
