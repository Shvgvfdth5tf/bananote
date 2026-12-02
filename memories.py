import flet as ft

from jalali import fa, MONTHS, today_jalali, jalali_from_iso
from menu import CENTER

BANANA_TAB = 0     # رنگ زرد (موزی) برای کارت خاطره
MAX_MEMORIES = 3


class MemoriesMixin:
    """«امروز، پارسال»: یادداشت‌هایی که همین روز (شمسی) در سال‌های قبل نوشته شدن"""

    def get_memories(self):
        ty, tm, td = today_jalali()
        found = []
        for n in self.data["notes"]:
            try:
                jy, jm, jd = jalali_from_iso(n["created"])
            except (KeyError, ValueError):
                continue
            if jm == tm and jd == td and jy < ty:
                found.append((ty - jy, n))
        found.sort(key=lambda x: (x[0], x[1]["created"]))
        return found[:MAX_MEMORIES]

    def _memories_card(self):
        mems = self.get_memories()
        if not mems:
            return None

        c = self.colors
        fg = self.tab_fg(BANANA_TAB)
        _, tm, td = today_jalali()
        only_last_year = all(y == 1 for y, _ in mems)
        head = "امروز، پارسال" if only_last_year else "امروز، تو سال‌های قبل"

        rows = []
        for years, note in mems:
            title = note["title"] or "بدون عنوان"
            ago = "پارسال" if years == 1 else f"{fa(years)} سال پیش"
            parts = [
                ft.Row(
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(
                            padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                            border_radius=9,
                            gradient=self._gradient(BANANA_TAB),
                            content=ft.Text(ago, size=10, font_family=self.bold, color=fg),
                        ),
                        ft.Text(title, size=14, font_family=self.bold, color=c["text"],
                                max_lines=1, overflow=ft.TextOverflow.ELLIPSIS, expand=True),
                    ],
                )
            ]
            if note["body"]:
                parts.append(
                    ft.Text(note["body"], size=12, color=c["subtext"],
                            max_lines=2, overflow=ft.TextOverflow.ELLIPSIS)
                )
            rows.append(
                ft.Container(
                    border_radius=16,
                    padding=ft.Padding.symmetric(horizontal=10, vertical=8),
                    bgcolor=ft.Colors.with_opacity(0.05, self.colors["tint"]),
                    ink=True,
                    on_click=lambda e, i=note["id"]: self.open_note(i),
                    content=ft.Column(spacing=4, controls=parts),
                )
            )

        header = ft.Row(
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Container(
                    width=36, height=36,
                    shape=ft.BoxShape.CIRCLE,
                    alignment=CENTER,
                    gradient=self._gradient(BANANA_TAB),
                    shadow=self._glow(BANANA_TAB, 10),
                    content=ft.Icon(ft.Icons.HISTORY_ROUNDED, size=20, color=fg),
                ),
                ft.Column(
                    spacing=0,
                    expand=True,
                    controls=[
                        ft.Text(head, size=15, font_family=self.bold, color=c["text"]),
                        ft.Text(fa(f"{td} {MONTHS[tm - 1]}") + " · یه نگاه به گذشته 🍌",
                                size=11, color=c["subtext"]),
                    ],
                ),
            ],
        )

        # قاب گرادیانی زرد دور کارت
        return ft.Container(
            key="memories",
            border_radius=24,
            padding=1.5,
            gradient=self._gradient(BANANA_TAB),
            content=ft.Container(
                border_radius=23,
                bgcolor=c["surface"],
                padding=ft.Padding.only(left=12, right=12, top=12, bottom=12),
                content=ft.Column(spacing=10, controls=[header] + rows),
            ),
        )
