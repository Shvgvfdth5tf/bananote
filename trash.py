import asyncio
from datetime import datetime
import flet as ft

from jalali import pretty_date, fa
from menu import CENTER, BTN
from storage import TRASH_DAYS

NOTES_TAB = 1
RED_TAB = 2   # رنگ قرمز برای حذف


class TrashMixin:
    """صفحه‌ی «یادداشت‌های حذف‌شده»: برگردوندن، حذف همیشگی، خالی کردن همه"""

    # ---------- ساخت ----------
    def _build_trash(self):
        self.trash_open = False
        self._trash_busy = set()
        self.trash_cards = {}

        self.trash_header = ft.Container()
        self.trash_list = ft.Column(spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)

        # لایه‌ی تمام‌صفحه روی محتوا (زیر پیام پایین صفحه)
        self.trash_layer = ft.Container(
            left=0, right=0, top=0, bottom=0,
            bgcolor=self.colors["bg"],
            visible=False,
            opacity=0,
            offset=ft.Offset(0, 0.04),
            animate_opacity=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
            animate_offset=ft.Animation(380, ft.AnimationCurve.EASE_OUT_CUBIC),
            content=ft.Column(
                expand=True,
                spacing=14,
                controls=[self.trash_header, self.trash_list],
            ),
        )

    # ---------- باز و بسته ----------
    async def open_trash(self):
        if self.trash_open:
            return
        self.trash_open = True
        self._purge_old_trash()          # قدیمی‌تر از ۳۰ روز پاک بشه
        self._fill_trash()
        self.trash_layer.visible = True
        self._paint_all()
        self.page.update()
        await asyncio.sleep(0.02)
        self.trash_layer.opacity = 1
        self.trash_layer.offset = ft.Offset(0, 0)
        self.page.update()

    async def close_trash(self, e=None):
        if not self.trash_open:
            return
        self.trash_open = False
        self.trash_layer.opacity = 0
        self.trash_layer.offset = ft.Offset(0, 0.04)
        if self.current_tab == NOTES_TAB:
            self.refresh_notes(update=False)   # یادداشت‌های برگشته دیده بشن
        self._paint_all()
        self.page.update()
        await asyncio.sleep(0.25)
        if not self.trash_open:
            self.trash_layer.visible = False
            self.page.update()

    # ---------- پر کردن صفحه ----------
    def _fill_trash(self):
        c = self.colors
        idx = self.current_tab
        items = self.get_trash()

        back_btn = ft.Container(
            width=BTN, height=BTN,
            shape=ft.BoxShape.CIRCLE,
            alignment=CENTER,
            gradient=self._gradient(idx),
            shadow=self._glow(idx, 14),
            ink=True,
            tooltip="برگشت",
            on_click=self.close_trash,
            content=ft.Icon(ft.Icons.ARROW_FORWARD_ROUNDED, size=22, color=self.tab_fg(idx)),
        )

        sub = (f"{fa(len(items))} یادداشت · بعد از {fa(TRASH_DAYS)} روز خودکار پاک می‌شن"
               if items else "اینجا خالیه")

        empty_btn = ft.Container(
            visible=bool(items),
            height=38,
            padding=ft.Padding.symmetric(horizontal=14),
            border_radius=19,
            alignment=CENTER,
            gradient=self._gradient(RED_TAB),
            shadow=self._glow(RED_TAB, 10),
            ink=True,
            on_click=self._ask_empty_trash,
            content=ft.Row(
                tight=True,
                spacing=6,
                controls=[
                    ft.Icon(ft.Icons.DELETE_SWEEP_ROUNDED, size=18, color="white"),
                    ft.Text("خالی کردن", size=12, font_family=self.bold, color="white"),
                ],
            ),
        )

        self.trash_header.content = ft.Row(
            spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                back_btn,
                ft.Column(
                    spacing=0,
                    expand=True,
                    controls=[
                        ft.Text("یادداشت‌های حذف‌شده", size=17,
                                font_family=self.bold, color=c["text"]),
                        ft.Text(sub, size=11, color=c["subtext"]),
                    ],
                ),
                empty_btn,
            ],
        )

        self.trash_cards = {}
        if items:
            self.trash_list.controls = [self._trash_card(n) for n in items]
        else:
            self.trash_list.controls = [
                self._empty("سطل زباله خالیه 🍌", ft.Icons.DELETE_OUTLINE_ROUNDED)
            ]

    def _days_left(self, note):
        passed = (datetime.now() - datetime.fromisoformat(note["deleted"])).days
        return max(1, TRASH_DAYS - passed)

    def _circle(self, icon, idx, on_click, tip, fg="white"):
        return ft.Container(
            width=34, height=34,
            shape=ft.BoxShape.CIRCLE,
            alignment=CENTER,
            gradient=self._gradient(idx),
            shadow=self._glow(idx, 10),
            ink=True,
            tooltip=tip,
            on_click=on_click,
            content=ft.Icon(icon, size=19, color=fg),
        )

    def _trash_card(self, note):
        c = self.colors
        idx = self.current_tab
        red = "#FF5A5F"
        left = self._days_left(note)
        title = note["title"] or "بدون عنوان"

        restore_btn = self._circle(
            ft.Icons.RESTORE_ROUNDED, idx,
            lambda e, i=note["id"]: self.page.run_task(self._trash_action, i, "restore"),
            "برگردون", fg=self.tab_fg(idx),
        )
        purge_btn = self._circle(
            ft.Icons.DELETE_FOREVER_ROUNDED, RED_TAB,
            lambda e, i=note["id"]: self.page.run_task(self._ask_purge, i),
            "حذف همیشگی",
        )

        header = ft.Row(
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Text(title, size=15, font_family=self.bold, color=c["text"],
                        max_lines=1, overflow=ft.TextOverflow.ELLIPSIS, expand=True),
                restore_btn,
                purge_btn,
            ],
        )

        controls = [header]
        if note["body"]:
            controls.append(
                ft.Text(note["body"], size=13, color=c["subtext"],
                        max_lines=2, overflow=ft.TextOverflow.ELLIPSIS)
            )

        # «X روز مونده» — نزدیک پاک شدن پررنگ‌تر
        chip = ft.Container(
            padding=ft.Padding.symmetric(horizontal=10, vertical=3),
            border_radius=10,
            bgcolor=ft.Colors.with_opacity(0.35 if left <= 3 else 0.14, red),
            content=ft.Text(f"{fa(left)} روز مونده", size=11,
                            font_family=self.bold,
                            color="white" if left <= 3 else red),
        )
        controls.append(
            ft.Row(
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    chip,
                    ft.Text(f"حذف: {pretty_date(note['deleted'])}", size=11,
                            color=ft.Colors.with_opacity(0.7, c["subtext"])),
                ],
            )
        )

        card = ft.Container(
            key=f"trash-{note['id']}",
            opacity=1,
            scale=1,
            animate_opacity=ft.Animation(250, ft.AnimationCurve.EASE_IN),
            animate_scale=ft.Animation(250, ft.AnimationCurve.EASE_IN_BACK),
            border_radius=22,
            bgcolor=c["surface"],
            border=ft.Border.all(1, ft.Colors.with_opacity(0.05, self.colors["tint"])),
            padding=ft.Padding.only(right=16, left=10, top=10, bottom=14),
            content=ft.Column(spacing=6, controls=controls),
        )
        self.trash_cards[note["id"]] = card
        return card

    # ---------- کارها ----------
    async def _fade_card(self, card):
        try:
            card.opacity = 0
            card.scale = 0.85
            card.update()
            await asyncio.sleep(0.25)
        except RuntimeError:
            pass   # کارت وسط کار عوض شده (Frozen)

    async def _trash_action(self, note_id, action):
        if note_id in self._trash_busy:
            return
        if not any(n["id"] == note_id for n in self.data["trash"]):
            return
        self._trash_busy.add(note_id)
        try:
            card = self.trash_cards.get(note_id)
            if card:
                await self._fade_card(card)
            if action == "restore":
                self.restore_note(note_id)
                msg = "برگشت به یادداشت‌ها ✓"
            else:
                self.purge_note(note_id)
                msg = "برای همیشه پاک شد"
            if self.trash_open:
                self._fill_trash()
            self.toast(msg)
            self.page.update()
        finally:
            self._trash_busy.discard(note_id)

    async def _ask_purge(self, note_id):
        note = next((n for n in self.data["trash"] if n["id"] == note_id), None)
        if not note:
            return
        title = note["title"] or "بدون عنوان"

        async def ok():
            await self._trash_action(note_id, "purge")

        await self._confirm(
            "برای همیشه حذف بشه؟",
            f"«{title}» دیگه برنمی‌گرده.",
            ft.Icons.DELETE_FOREVER_ROUNDED,
            "آره، پاکش کن",
            ok,
        )

    async def _ask_empty_trash(self, e=None):
        if not self.data["trash"]:
            return

        async def ok():
            cards = list(self.trash_cards.values())
            for card in cards:
                try:
                    card.opacity = 0
                    card.scale = 0.85
                except RuntimeError:
                    pass
            try:
                self.page.update()
                await asyncio.sleep(0.25)
            except RuntimeError:
                pass
            self.empty_trash()
            if self.trash_open:
                self._fill_trash()
            self.toast("سطل زباله خالی شد 🧹")
            self.page.update()

        await self._confirm(
            "همه پاک بشن؟",
            f"{fa(len(self.data['trash']))} یادداشت برای همیشه حذف می‌شن و دیگه برنمی‌گردن.",
            ft.Icons.DELETE_SWEEP_ROUNDED,
            "آره، خالیش کن",
            ok,
        )

    # ---------- پنجره‌ی تأیید (عمومی) ----------
    async def _confirm(self, title, text, icon, ok_text, on_ok):
        c = self.colors

        icon_box = ft.Container(
            width=68, height=68,
            shape=ft.BoxShape.CIRCLE,
            alignment=CENTER,
            gradient=self._gradient(RED_TAB),
            shadow=self._glow(RED_TAB, 22),
            content=ft.Icon(icon, size=34, color="white"),
            scale=0.3,
            rotate=ft.Rotate(0, alignment=CENTER),
            animate_scale=ft.Animation(450, ft.AnimationCurve.EASE_OUT_BACK),
            animate_rotation=ft.Animation(110, ft.AnimationCurve.EASE_IN_OUT),
        )

        closed = {"v": False}   # جلوگیری از دوبار بستن با کلیک سریع

        def cancel(e):
            if closed["v"]:
                return
            closed["v"] = True
            self.page.pop_dialog()

        async def confirm(e):
            if closed["v"]:
                return
            closed["v"] = True
            self.page.pop_dialog()
            await on_ok()

        def pill(txt, on_click, gradient=None, bgcolor=None, color="white"):
            return ft.Container(
                expand=True,
                height=48,
                border_radius=24,
                alignment=CENTER,
                ink=True,
                gradient=gradient,
                bgcolor=bgcolor,
                on_click=on_click,
                content=ft.Text(txt, size=14, font_family=self.bold, color=color),
            )

        dialog = ft.AlertDialog(
            bgcolor=c["surface"],
            shape=ft.RoundedRectangleBorder(radius=28),
            content_padding=ft.Padding.only(left=24, right=24, top=28, bottom=6),
            actions_padding=ft.Padding.only(left=20, right=20, bottom=20, top=10),
            content=ft.Container(
                width=290,
                content=ft.Column(
                    tight=True,
                    spacing=14,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        icon_box,
                        ft.Text(title, size=20, font_family=self.bold, color=c["text"]),
                        ft.Text(text, size=13, color=c["subtext"],
                                text_align=ft.TextAlign.CENTER),
                    ],
                ),
            ),
            actions=[
                ft.Row(
                    spacing=10,
                    controls=[
                        pill("نه، بی‌خیال", cancel,
                             bgcolor=ft.Colors.with_opacity(0.07, self.colors["tint"]), color=c["text"]),
                        pill(ok_text, confirm, gradient=self._gradient(RED_TAB)),
                    ],
                )
            ],
        )
        self.page.show_dialog(dialog)

        # انیمیشن: آیکون می‌پره بیرون و تکون می‌خوره
        try:
            await asyncio.sleep(0.06)
            icon_box.scale = 1
            icon_box.update()
            await asyncio.sleep(0.3)
            for angle in (-0.28, 0.28, -0.18, 0.18, -0.08, 0):
                icon_box.rotate = ft.Rotate(angle, alignment=CENTER)
                icon_box.update()
                await asyncio.sleep(0.11)
        except Exception:
            pass   # اگه کاربر سریع پنجره رو بست
