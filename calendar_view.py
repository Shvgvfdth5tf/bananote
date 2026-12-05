from datetime import date, datetime, timedelta
import flet as ft

from jalali import (
    MONTHS as J_MONTHS, GREG_MONTHS, WEEKDAYS, fa, weekday_index,
    gregorian_to_jalali, jalali_month_length, jalali_to_date,
)
from hijri import MONTHS as H_MONTHS, gregorian_to_hijri
from occasions import occasions
from menu import CENTER

CONVERT_TAB = 3
RED = "#FF5A5F"
WEEK_SHORT = ["ش", "ی", "د", "س", "چ", "پ", "ج"]
CELL_H = 54
REM_DOT = "#FF4D8D"      # رنگ نقطه‌ی یادآوری


class CalendarMixin:
    """تقویم ماهانه‌ی شمسی + میلادی و قمری کنارش، مناسبت‌ها و تعطیلی‌ها"""

    def _calendar_view(self):
        if not hasattr(self, "cal_ym"):
            jy, jm, _ = gregorian_to_jalali(*date.today().timetuple()[:3])
            self.cal_ym = (jy, jm)
            self.cal_sel = date.today()
        self.cal_box = ft.Container()
        self._build_calendar()
        return self.cal_box

    # ---------- ساخت ----------
    def _build_calendar(self):
        c = self.colors
        jy, jm = self.cal_ym
        off = self.hijri_offset()                     # از ConvertMixin
        first = jalali_to_date(jy, jm, 1)
        n_days = jalali_month_length(jy, jm)
        last = first + timedelta(days=n_days - 1)
        today = date.today()
        light = self._gradient(CONVERT_TAB).colors[1]

        # روزهایی که یادداشت دارن
        note_days = set()
        for n in self.data["notes"]:
            try:
                note_days.add(datetime.fromisoformat(n["created"]).date())
            except (KeyError, ValueError):
                pass

        # روزهایی که یادآوری دارن (تکراری‌ها هم)
        rem_map = self.reminders_by_day(first, last)      # از RemindersMixin

        # ---- سربرگ ماه ----
        h1 = gregorian_to_hijri(first.year, first.month, first.day, off)
        h2 = gregorian_to_hijri(last.year, last.month, last.day, off)
        g_txt = (GREG_MONTHS[first.month - 1] if first.month == last.month
                 else f"{GREG_MONTHS[first.month - 1]}–{GREG_MONTHS[last.month - 1]}")
        h_txt = (H_MONTHS[h1[1] - 1] if h1[1] == h2[1]
                 else f"{H_MONTHS[h1[1] - 1]}–{H_MONTHS[h2[1] - 1]}")
        sub = fa(f"{g_txt} {last.year} · {h_txt} {h2[0]}")

        def nav(icon, step):
            return ft.Container(
                width=40, height=40,
                border_radius=20,
                alignment=CENTER,
                bgcolor=ft.Colors.with_opacity(0.06, self.colors["tint"]),
                ink=True,
                on_click=lambda e: self._cal_move(step),
                content=ft.Icon(icon, size=22, color=c["text"]),
            )

        is_this_month = (jy, jm) == gregorian_to_jalali(*today.timetuple()[:3])[:2]
        header = ft.Row(
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                nav(ft.Icons.CHEVRON_RIGHT_ROUNDED, -1),
                ft.Column(
                    spacing=0,
                    expand=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(fa(f"{J_MONTHS[jm - 1]} {jy}"), size=18,
                                font_family=self.bold, color=c["text"]),
                        ft.Text(sub, size=11, color=c["subtext"],
                                text_align=ft.TextAlign.CENTER),
                    ],
                ),
                nav(ft.Icons.CHEVRON_LEFT_ROUNDED, 1),
            ],
        )

        # ---- سر ستون‌ها ----
        week_head = ft.Row(
            spacing=4,
            controls=[
                ft.Container(
                    expand=True, alignment=CENTER,
                    content=ft.Text(w, size=12, font_family=self.bold,
                                    color=RED if i == 6 else c["subtext"]),
                )
                for i, w in enumerate(WEEK_SHORT)
            ],
        )

        # ---- خونه‌های تقویم ----
        cells = [ft.Container(expand=True, height=CELL_H) for _ in range(weekday_index(first))]
        month_events = []
        for day in range(1, n_days + 1):
            g = first + timedelta(days=day - 1)
            evs = occasions(g, off)
            holiday = weekday_index(g) == 6 or any(h for _, h in evs)
            if evs:
                month_events.append((day, g, evs))
            cells.append(self._cal_cell(day, g, holiday, g == today,
                                        g == self.cal_sel, g in note_days, off, light,
                                        g in rem_map))
        while len(cells) % 7:
            cells.append(ft.Container(expand=True, height=CELL_H))
        grid = ft.Column(
            spacing=4,
            controls=[ft.Row(spacing=4, controls=cells[i:i + 7]) for i in range(0, len(cells), 7)],
        )

        top = [header, week_head, grid]
        if not is_this_month:
            top.append(ft.Row(alignment=ft.MainAxisAlignment.CENTER,
                              controls=[self._chip("برو به امروز", False,
                                                   lambda e: self._cal_today())]))

        self.cal_box.content = ft.Column(
            spacing=12,
            controls=[
                self._card(ft.Column(spacing=10, controls=top), padding=12),
                self._cal_details(self.cal_sel, off),
                self._cal_month_events(month_events),
            ],
        )

    def _cal_cell(self, day, g, holiday, is_today, selected, has_note, off, light,
                  has_rem=False):
        c = self.colors
        _, _, hd = gregorian_to_hijri(g.year, g.month, g.day, off)
        fg = self.tab_fg(CONVERT_TAB) if is_today else (RED if holiday else c["text"])
        small = (ft.Colors.with_opacity(0.85, fg) if is_today
                 else ft.Colors.with_opacity(0.55, RED if holiday else c["subtext"]))
        return ft.Container(
            expand=True,
            height=CELL_H,
            border_radius=14,
            alignment=CENTER,
            gradient=self._gradient(CONVERT_TAB) if is_today else None,
            bgcolor=None if is_today else ft.Colors.with_opacity(0.03, self.colors["tint"]),
            border=ft.Border.all(1.5, light) if selected and not is_today else None,
            ink=True,
            on_click=lambda e, d=g: self._cal_select(d),
            content=ft.Column(
                spacing=0,
                tight=True,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(fa(day), size=15, font_family=self.bold, color=fg),
                    ft.Text(fa(f"{g.day}·{hd}"), size=9, color=small),
                    ft.Row(
                        spacing=3, tight=True,
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=[
                            ft.Container(
                                width=4, height=4, border_radius=2,
                                bgcolor=(fg if is_today else light) if has_note else None,
                            ),
                            ft.Container(
                                width=4, height=4, border_radius=2,
                                bgcolor=(fg if is_today else REM_DOT) if has_rem else None,
                            ),
                        ],
                    ),
                ],
            ),
        )

    def _cal_details(self, g, off):
        """جزئیات روز انتخاب‌شده + یادداشت‌های اون روز"""
        c = self.colors
        jy, jm, jd = gregorian_to_jalali(g.year, g.month, g.day)
        hy, hm, hd = gregorian_to_hijri(g.year, g.month, g.day, off)
        evs = occasions(g, off)
        holiday = weekday_index(g) == 6 or any(h for _, h in evs)

        controls = [
            ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(fa(f"{WEEKDAYS[weekday_index(g)]} {jd} {J_MONTHS[jm - 1]} {jy}"),
                            size=16, font_family=self.bold,
                            color=RED if holiday else c["text"], expand=True),
                    ft.Container(
                        visible=holiday,
                        padding=ft.Padding.symmetric(horizontal=10, vertical=3),
                        border_radius=10,
                        bgcolor=ft.Colors.with_opacity(0.15, RED),
                        content=ft.Text("تعطیل", size=11, font_family=self.bold, color=RED),
                    ),
                ],
            ),
            ft.Text(fa(f"{g.day} {GREG_MONTHS[g.month - 1]} {g.year}  ·  "
                       f"{hd} {H_MONTHS[hm - 1]} {hy}"),
                    size=12, color=c["subtext"]),
        ]
        for t, hol in evs:
            controls.append(
                ft.Row(spacing=6, controls=[
                    ft.Icon(ft.Icons.CIRCLE, size=8, color=RED if hol else c["subtext"]),
                    ft.Text(t, size=13, color=RED if hol else c["text"], expand=True),
                ])
            )

        # یادآوری‌های این روز
        day_rems = self.reminders_by_day(g, g).get(g, [])
        if day_rems:
            controls.append(ft.Divider(height=1, color=ft.Colors.with_opacity(0.08, self.colors["tint"])))
            for r in sorted(day_rems, key=lambda x: x.get("time") or ""):
                controls.append(
                    ft.Container(
                        border_radius=14,
                        padding=ft.Padding.symmetric(horizontal=10, vertical=8),
                        bgcolor=ft.Colors.with_opacity(0.05, self.colors["tint"]),
                        ink=True,
                        on_click=lambda e, i=r["id"]: self._cal_open_reminder(i),
                        content=ft.Row(spacing=8, controls=[
                            ft.Icon(ft.Icons.ALARM_ROUNDED, size=16, color=REM_DOT),
                            ft.Text(r["title"], size=13, color=c["text"], max_lines=1,
                                    overflow=ft.TextOverflow.ELLIPSIS, expand=True),
                            ft.Text(fa(r["time"]) if r.get("time") else "", size=12,
                                    color=c["subtext"]),
                        ]),
                    )
                )
        controls.append(
            ft.Container(
                border_radius=14,
                padding=ft.Padding.symmetric(horizontal=10, vertical=8),
                ink=True,
                on_click=lambda e, d=g: self._cal_add_reminder(d),
                content=ft.Row(spacing=8, controls=[
                    ft.Icon(ft.Icons.ADD_ALARM_ROUNDED, size=16, color=REM_DOT),
                    ft.Text("یادآوری برای این روز", size=13, color=REM_DOT,
                            font_family=self.bold),
                ]),
            )
        )

        # یادداشت‌های این روز
        day_notes = []
        for n in self.data["notes"]:
            try:
                if datetime.fromisoformat(n["created"]).date() == g:
                    day_notes.append(n)
            except (KeyError, ValueError):
                pass
        if day_notes:
            controls.append(ft.Divider(height=1, color=ft.Colors.with_opacity(0.08, self.colors["tint"])))
            for n in day_notes[:4]:
                controls.append(
                    ft.Container(
                        border_radius=14,
                        padding=ft.Padding.symmetric(horizontal=10, vertical=8),
                        bgcolor=ft.Colors.with_opacity(0.05, self.colors["tint"]),
                        ink=True,
                        on_click=lambda e, i=n["id"]: self.open_note(i),
                        content=ft.Row(spacing=8, controls=[
                            ft.Icon(ft.Icons.STICKY_NOTE_2_OUTLINED, size=16,
                                    color=self._gradient(CONVERT_TAB).colors[1]),
                            ft.Text(n["title"] or "بدون عنوان", size=13, color=c["text"],
                                    max_lines=1, overflow=ft.TextOverflow.ELLIPSIS, expand=True),
                        ]),
                    )
                )
        return self._card(ft.Column(spacing=8, controls=controls))

    def _cal_month_events(self, month_events):
        c = self.colors
        if not month_events:
            return ft.Container()
        rows = [ft.Text("مناسبت‌های این ماه", size=14, font_family=self.bold, color=c["text"])]
        for day, g, evs in month_events:
            for t, hol in evs:
                rows.append(
                    ft.Row(
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Container(
                                width=34, height=34,
                                border_radius=17,
                                alignment=CENTER,
                                bgcolor=ft.Colors.with_opacity(0.15, RED if hol else self.colors["tint"]),
                                content=ft.Text(fa(day), size=13, font_family=self.bold,
                                                color=RED if hol else c["text"]),
                            ),
                            ft.Text(t, size=13, color=RED if hol else c["subtext"], expand=True),
                        ],
                    )
                )
        return self._card(ft.Column(spacing=8, controls=rows))

    # ---------- کارها ----------
    def _cal_move(self, step):
        jy, jm = self.cal_ym
        jm += step
        if jm < 1:
            jy, jm = jy - 1, 12
        elif jm > 12:
            jy, jm = jy + 1, 1
        self.cal_ym = (jy, jm)
        self.cal_sel = jalali_to_date(jy, jm, 1)
        today = date.today()
        if gregorian_to_jalali(*today.timetuple()[:3])[:2] == (jy, jm):
            self.cal_sel = today
        self._build_calendar()
        self.page.update()

    def _cal_open_reminder(self, rid):
        self.switch_tab(2)
        self.page.run_task(self.open_reminder_form, rid, None)

    def _cal_add_reminder(self, g):
        self.switch_tab(2)
        self.page.run_task(self.open_reminder_form, None, g)

    def _cal_select(self, g):
        if g == self.cal_sel:
            return
        self.cal_sel = g
        self._build_calendar()
        self.page.update()

    def _cal_today(self):
        today = date.today()
        self.cal_ym = gregorian_to_jalali(*today.timetuple()[:3])[:2]
        self.cal_sel = today
        self._build_calendar()
        self.page.update()
