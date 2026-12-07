import asyncio
import math
import flet as ft

from jalali import pretty_date, fa
from menu import TABS, CENTER

NOTES_TAB = 1
REMINDER_TAB = 2   # رنگ قرمز برای حذف


class NotesMixin:
    """تب یادداشت‌ها: لیست، جستجو، سنجاق، حذف و ویرایش"""

    # ---------- پیش‌نویس و ذخیره‌ی خودکار ----------
    def init_editor(self):
        """بعد از load_data صدا زده می‌شه — پیش‌نویس نیمه‌کاره رو برمی‌گردونه"""
        self.draft_id = self.get_setting("draft_id")
        self.editing = bool(self.get_setting("draft_editing", False))
        if self.draft_id and not self.get_note(self.draft_id):
            self.draft_id, self.editing = None, False
        self.form = {"title": "", "body": ""}
        self._save_token = 0
        self._deleting = set()
        self.note_cards = {}

    def current_draft(self):
        note = self.get_note(self.draft_id) if self.draft_id else None
        if self.draft_id and not note:          # یادداشتش حذف شده
            self._set_draft(None, False)
        self.form = {
            "title": note["title"] if note else "",
            "body": note["body"] if note else "",
        }
        return note

    def _set_draft(self, note_id, editing):
        self.draft_id, self.editing = note_id, editing
        self.set_setting("draft_id", note_id, save=False)
        self.set_setting("draft_editing", editing, save=False)

    async def _on_note_change(self, e):
        # مقدار جدید رو مستقیم از رویداد می‌گیریم
        value = e.data if isinstance(e.data, str) else (e.control.value or "")
        field = "title" if e.control is self.note_title else "body"
        self.form[field] = value
        self._apply_draft()

        # ذخیره روی فایل، ۰٫۷ ثانیه بعد از آخرین تایپ
        self._save_token += 1
        token = self._save_token
        await asyncio.sleep(0.7)
        if token == self._save_token:
            self.save_data()

    def _apply_draft(self):
        """متن فرم رو تو حافظه به یه یادداشت واقعی تبدیل می‌کنه"""
        title = self.form["title"].strip()
        body = self.form["body"].strip()

        if self.draft_id and not self.get_note(self.draft_id):
            self._set_draft(None, False)

        if not title and not body:
            # پیش‌نویس جدیدی که کامل پاک شده، یادداشت هم نمی‌شه
            if self.draft_id and not self.editing:
                self.remove_note(self.draft_id, save=False)
                self._set_draft(None, False)
            return

        if self.draft_id:
            self.update_note(self.draft_id, save=False, title=title, body=body)
        else:
            note = self.add_note(title, body, save=False)
            self._set_draft(note["id"], False)

    def flush_draft(self):
        """ذخیره‌ی فوری (موقع عوض شدن تب یا بسته شدن برنامه)"""
        self._save_token += 1
        self.save_data()

    # ---------- دکمه‌ی جدید ----------
    def new_note(self, e=None):
        had_text = bool(self.form["title"].strip() or self.form["body"].strip())
        if had_text:
            self._apply_draft()          # قبلی تو یادداشت‌ها می‌مونه
        self._set_draft(None, False)
        self.form = {"title": "", "body": ""}
        self.flush_draft()

        self.new_angle += 2 * math.pi    # یه دور کامل چرخش
        self._paint_all()
        self.replace_content(self._tab_content(0))
        if had_text:
            self.toast("قبلی تو یادداشت‌ها ذخیره شد 📒")
        self.page.update()

    # ---------- دکمه‌ی تیک ----------
    def save_current_note(self, e=None):
        if not self.form["title"].strip() and not self.form["body"].strip():
            self.toast("هنوز چیزی ننوشتی ✍️")
            return

        self._apply_draft()
        was_editing = self.editing
        self._set_draft(None, False)
        self.form = {"title": "", "body": ""}
        self.flush_draft()

        if was_editing:
            self.toast("ویرایش ذخیره شد ✓")
            self.switch_tab(NOTES_TAB)
        else:
            self.toast("ذخیره شد ✓")
            self.replace_content(self._tab_content(0))   # فرم خالی جدید
            self.page.update()

    def open_note(self, note_id):
        """باز کردن یادداشت برای ویرایش در تب افزودن"""
        self.flush_draft()
        self._set_draft(note_id, True)
        self.switch_tab(0)

    # ---------- صفحه‌ی لیست ----------
    def _notes_view(self):
        c = self.colors
        self.notes_query = ""
        self.notes_list = ft.Column(spacing=12)

        search = ft.TextField(
            hint_text="جستجو...",
            prefix_icon=ft.Icons.SEARCH_ROUNDED,
            border_radius=18,
            filled=True,
            fill_color=c["surface"],
            border_color=ft.Colors.TRANSPARENT,
            focused_border_color=self._accent_colors(NOTES_TAB)[1],
            text_style=ft.TextStyle(color=c["text"]),
            hint_style=ft.TextStyle(color=c["subtext"]),
            content_padding=ft.Padding.symmetric(horizontal=16, vertical=12),
            on_change=self._on_search,
        )

        self.refresh_notes(update=False)
        return ft.Column(
            key="notes",
            spacing=16,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,   # کادر جستجو هم‌عرض کارت‌ها
            controls=[search, self.notes_list],
        )

    def _on_search(self, e):
        self.notes_query = (e.control.value or "").strip()
        self.refresh_notes()

    def refresh_notes(self, update=True):
        q = self.notes_query
        notes = [
            n for n in self.get_notes()
            if not q or q in n["title"] or q in n["body"]
        ]
        self.note_cards = {}
        if notes:
            cards = [self._note_card(n) for n in notes]
            memories = None if q else self._memories_card()   # از MemoriesMixin
            self.notes_list.controls = ([memories] if memories else []) + cards
        elif q:
            self.notes_list.controls = [self._empty("چیزی پیدا نشد", ft.Icons.SEARCH_OFF_ROUNDED)]
        else:
            self.notes_list.controls = [self._empty("هنوز یادداشتی نداری", ft.Icons.STICKY_NOTE_2_OUTLINED)]
        if update:
            self.page.update()

    # ---------- کارت یادداشت ----------
    def _note_card(self, note):
        c = self.colors
        dark, light = self._accent_colors(NOTES_TAB)
        pinned = note.get("pinned", False)
        title = note["title"] or "بدون عنوان"
        s = self.text_scale()                  # از AppearanceMixin

        def icon_btn(icon, color, on_click, tip):
            return ft.IconButton(
                icon=icon, icon_size=20, icon_color=color,
                tooltip=tip, on_click=on_click,
                style=ft.ButtonStyle(padding=6),
            )

        async def ask_delete(e, i=note["id"]):
            await self._ask_delete(i)

        # دکمه‌ی گرد قرمز سطل زباله
        trash_btn = ft.Container(
            width=34,
            height=34,
            border_radius=17,
            alignment=CENTER,
            gradient=self._gradient(REMINDER_TAB),
            shadow=self._glow(REMINDER_TAB, 10),
            ink=True,
            tooltip="حذف",
            on_click=ask_delete,
            content=ft.Icon(ft.Icons.DELETE_OUTLINE_ROUNDED, size=19, color="white"),
        )

        header = ft.Row(
            spacing=4,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Text(title, size=16 * s, font_family=self.bold, color=c["text"],
                        max_lines=1, overflow=ft.TextOverflow.ELLIPSIS, expand=True),
                icon_btn(
                    ft.Icons.PUSH_PIN_ROUNDED if pinned else ft.Icons.PUSH_PIN_OUTLINED,
                    light if pinned else c["subtext"],
                    lambda e, i=note["id"]: self._pin(i),
                    "سنجاق",
                ),
                trash_btn,
            ],
        )

        controls = [header]
        if note["body"]:
            controls.append(
                ft.Text(note["body"], size=13 * s, color=c["subtext"],
                        max_lines=3, overflow=ft.TextOverflow.ELLIPSIS)
            )
        controls.append(ft.Text(pretty_date(note["updated"]), size=11,
                                color=ft.Colors.with_opacity(0.7, c["subtext"])))

        card = ft.Container(
            key=note["id"],
            opacity=1,
            scale=1,
            animate_opacity=ft.Animation(250, ft.AnimationCurve.EASE_IN),
            animate_scale=ft.Animation(250, ft.AnimationCurve.EASE_IN_BACK),
            border_radius=22,
            bgcolor=c["surface"],
            ink=True,
            on_click=lambda e, i=note["id"]: self.open_note(i),
            border=ft.Border.all(1, ft.Colors.with_opacity(0.35, light) if pinned
                                 else ft.Colors.with_opacity(0.05, self.colors["tint"])),
            padding=ft.Padding.only(right=12, left=6, top=10, bottom=14),
            content=ft.Row(
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    # نوار رنگی کنار عنوان (ارتفاع ثابت تا داخل لیست اسکرولی خطا نده)
                    ft.Container(
                        width=5,
                        height=34,
                        margin=ft.Margin.only(top=6),
                        border_radius=3,
                        gradient=self._gradient(NOTES_TAB),
                    ),
                    ft.Column(spacing=6, expand=True, controls=controls),
                ],
            ),
        )
        self.note_cards[note["id"]] = card
        return card

    def _empty(self, text, icon):
        c = self.colors
        return ft.Container(
            padding=ft.Padding.only(top=100),
            alignment=CENTER,
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
                controls=[
                    ft.Icon(icon, size=48, color=c["subtext"]),
                    ft.Text(text, size=15, color=c["subtext"]),
                ],
            ),
        )

    # ---------- کارها ----------
    def _pin(self, note_id):
        note = self.toggle_pin(note_id)
        self.refresh_notes(update=False)
        self.toast("سنجاق شد 📌" if note and note["pinned"] else "از سنجاق برداشته شد")
        self.page.update()   # بدون این، لیست تا عوض شدن تب به‌روز نمی‌شد

    # ---------- پنجره‌ی تأیید حذف ----------
    async def _ask_delete(self, note_id):
        note = self.get_note(note_id)
        if not note:
            return
        c = self.colors
        title = note["title"] or "بدون عنوان"

        icon_box = ft.Container(
            width=68,
            height=68,
            border_radius=34,
            alignment=CENTER,
            gradient=self._gradient(REMINDER_TAB),
            shadow=self._glow(REMINDER_TAB, 22),
            content=ft.Icon(ft.Icons.DELETE_ROUNDED, size=34, color="white"),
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
            await self._remove_card(note_id)

        def pill(text, on_click, gradient=None, bgcolor=None, color="white"):
            return ft.Container(
                expand=True,
                height=48,
                border_radius=24,
                alignment=CENTER,
                ink=True,
                gradient=gradient,
                bgcolor=bgcolor,
                on_click=on_click,
                content=ft.Text(text, size=14, font_family=self.bold, color=color),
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
                        ft.Text("حذفش کنم؟", size=20, font_family=self.bold, color=c["text"]),
                        ft.Text(
                            f"«{title}» می‌ره به یادداشت‌های حذف‌شده و تا ۳۰ روز می‌تونی برش گردونی.",
                            size=13,
                            color=c["subtext"],
                            text_align=ft.TextAlign.CENTER,
                        ),
                    ],
                ),
            ),
            actions=[
                ft.Row(
                    spacing=10,
                    controls=[
                        pill("نه، بمونه", cancel,
                             bgcolor=ft.Colors.with_opacity(0.07, self.colors["tint"]), color=c["text"]),
                        pill("آره، حذف کن", confirm, gradient=self._gradient(REMINDER_TAB)),
                    ],
                )
            ],
        )
        self.page.show_dialog(dialog)

        # انیمیشن: سطل می‌پره بیرون و تکون می‌خوره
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

    async def _remove_card(self, note_id):
        """کارت کوچیک و محو می‌شه، بعد حذف"""
        # جلوگیری از حذف دوباره‌ی همون یادداشت (کلیک‌های سریع پشت سر هم)
        if note_id in self._deleting or not self.get_note(note_id):
            return
        self._deleting.add(note_id)
        try:
            card = self.note_cards.get(note_id)
            if card:
                try:
                    card.opacity = 0
                    card.scale = 0.85
                    card.update()
                    await asyncio.sleep(0.25)
                except RuntimeError:
                    # کارت وسط کار عوض شده (Frozen) — بدون انیمیشن حذف کن
                    pass
            self._delete(note_id)
        finally:
            self._deleting.discard(note_id)

    def _delete(self, note_id):
        if not self.get_note(note_id):
            return
        self.delete_note(note_id)
        self.refresh_notes(update=False)

        def undo(e):
            self.restore_note(note_id)
            if self.current_tab == NOTES_TAB:
                self.refresh_notes()

        self.toast("به یادداشت‌های حذف‌شده رفت", action="برگردون", on_action=undo, seconds=3.5)
        self.page.update()
