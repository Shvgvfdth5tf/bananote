import asyncio
import math
import flet as ft

from menu import BTN, CENTER

PANEL_BG = "#20232F"
NECK_W = BTN + 12          # عرض گردنه‌ای که دکمه رو به منو می‌چسبونه
NECK_H = BTN + 12
PILL_H = 50
PILL_GAP = 10

SETTINGS_ITEMS = [
    ("نسخه‌ی VIP", ft.Icons.STAR_ROUNDED),
    ("تغییر پس‌زمینه", ft.Icons.WALLPAPER_ROUNDED),
    ("فونت‌ها", ft.Icons.FONT_DOWNLOAD_ROUNDED),
    ("اندازه‌ی متن", ft.Icons.FORMAT_SIZE_ROUNDED),
    ("یادداشت‌های حذف‌شده", ft.Icons.DELETE_SWEEP_ROUNDED),
    ("فضای ابری", ft.Icons.CLOUD_SYNC_ROUNDED),
    ("پشتیبان‌گیری و بازیابی", ft.Icons.SETTINGS_BACKUP_RESTORE_ROUNDED),
    ("قفل برنامه", ft.Icons.LOCK_ROUNDED),
    ("درباره‌ی برنامه", ft.Icons.INFO_OUTLINE_ROUNDED),
]

PANEL_H = len(SETTINGS_ITEMS) * (PILL_H + PILL_GAP) + 14


class SettingsMixin:
    """منوی کشویی تنظیمات که به دکمه‌ی تنظیمات چسبیده"""

    # ---------- ساخت ----------
    def _build_settings(self):
        self.settings_open = False

        # پرده‌ی تیره روی محتوا
        self.scrim = ft.Container(
            left=0, right=0, top=0, bottom=0,
            bgcolor="black",
            opacity=0,
            visible=False,
            animate_opacity=ft.Animation(250, ft.AnimationCurve.EASE_OUT),
            on_click=self._scrim_click,
        )

        # گردنه‌ی گرد پشت دکمه
        self.neck = ft.Container(
            left=0, top=0,
            width=NECK_W,
            height=NECK_H + 2,
            bgcolor=self.colors["surface"],
            border_radius=ft.BorderRadius.only(top_left=NECK_W / 2, top_right=NECK_W / 2),
            opacity=0,
            animate_opacity=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
        )

        # دکمه‌های داخل منو
        self.settings_items = [
            self._settings_item(i, title, icon)
            for i, (title, icon) in enumerate(SETTINGS_ITEMS)
        ]

        self.panel = ft.Container(
            left=0, right=0, top=NECK_H,
            height=0,
            bgcolor=self.colors["surface"],
            border_radius=ft.BorderRadius.only(
                top_left=0, top_right=26, bottom_left=26, bottom_right=26
            ),
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            animate=self.fx_anim(480, ft.AnimationCurve.EASE_OUT_BACK),
            content=ft.Container(
                padding=ft.Padding.only(left=12, right=12, top=12, bottom=2),
                content=ft.Column(
                    spacing=PILL_GAP,
                    scroll=ft.ScrollMode.AUTO,
                    controls=self.settings_items,
                ),
            ),
        )

    def _settings_item(self, i, title, icon):
        dur = 320 + i * 70   # تأخیر پله‌ای برای ورود بامزه
        ic = ft.Icon(icon, size=20)
        ic_box = ft.Container(
            width=34, height=34,
            border_radius=17,
            alignment=CENTER,
            content=ic,
        )
        tx = ft.Text(title, size=14, font_family=self.bold, expand=True)
        arrow = ft.Icon(ft.Icons.CHEVRON_LEFT_ROUNDED, size=22)

        item = ft.Container(
            height=PILL_H,
            border_radius=PILL_H / 2,
            padding=ft.Padding.only(right=8, left=12),
            ink=True,
            on_click=lambda e, t=title: self.page.run_task(self._settings_item_click, t),
            content=ft.Row(
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[ic_box, tx, arrow],
            ),
            offset=ft.Offset(0, -0.5),
            opacity=0,
            scale=0.8,
            animate=ft.Animation(350, ft.AnimationCurve.EASE_OUT),
            animate_offset=self.fx_anim(dur, ft.AnimationCurve.EASE_OUT_BACK, move=True),
            animate_opacity=self.fx_anim(dur, ft.AnimationCurve.EASE_OUT),
            animate_scale=self.fx_anim(dur, ft.AnimationCurve.EASE_OUT_BACK, move=True),
        )
        item.data = {"icon": ic, "icon_box": ic_box, "text": tx, "arrow": arrow}
        return item

    async def _settings_item_click(self, title):
        pages = {
            "نسخه‌ی VIP": self.open_pro_page,                   # ProMixin
            "تغییر پس‌زمینه": self.open_background_page,      # AppearanceMixin
            "فونت‌ها": self.open_fonts_page,
            "اندازه‌ی متن": self.open_text_size_page,
            "یادداشت‌های حذف‌شده": self.open_trash,           # TrashMixin
            "فضای ابری": self.open_cloud_page,                # BackupMixin
            "پشتیبان‌گیری و بازیابی": self.open_backup_page,
            "قفل برنامه": self.open_lock_page,                # LockMixin
            "درباره‌ی برنامه": self.open_about_page,          # AboutMixin
        }
        opener = pages.get(title)
        if not opener:
            self.toast(f"{title} — به‌زودی")
            return
        self.play_fx("tap")
        self.page.run_task(self.toggle_settings)   # منو بسته بشه
        await asyncio.sleep(0.12)
        await opener()

    # ---------- رنگ ----------
    def _paint_settings(self):
        idx = self.current_tab
        fg = self.tab_fg(idx)
        for item in self.settings_items:
            d = item.data
            item.gradient = self._gradient(idx)
            d["icon"].color = fg
            d["text"].color = fg
            d["arrow"].color = fg
            d["icon_box"].bgcolor = ft.Colors.with_opacity(0.18, fg)

    # ---------- باز و بسته ----------
    async def _scrim_click(self, e=None):
        if self.settings_open:
            await self.toggle_settings()

    async def toggle_settings(self, e=None):
        self.settings_open = not self.settings_open
        opened = self.settings_open
        self.play_fx("open" if opened else "close")

        if opened:
            self.scrim.visible = True
            self.page.update()

        # منو
        self.panel.animate = (
            self.fx_anim(480, ft.AnimationCurve.EASE_OUT_BACK)
            if opened else self.fx_anim(260, ft.AnimationCurve.EASE_IN_CUBIC)
        )
        self.panel.height = PANEL_H if opened else 0
        self.scrim.opacity = 0.01 if opened else 0   # نامرئی: فقط برای بستن با لمس بیرون
        if opened:
            self.neck.opacity = 1

        for item in self.settings_items:
            item.offset = ft.Offset(0, 0) if opened else ft.Offset(0, -0.5)
            item.opacity = 1 if opened else 0
            item.scale = 1 if opened else 0.8

        # تنظیمات ← بستن (با چرخش)
        self.settings_angle += (math.pi / 2) * (1 if opened else -1)
        self.settings_icon.icon = ft.Icons.CLOSE_ROUNDED if opened else ft.Icons.SETTINGS_ROUNDED

        self._paint_all()
        self.page.update()

        # بعد از تموم شدن انیمیشن بسته شدن، گردنه و پرده رو جمع کن
        if not opened:
            await asyncio.sleep(0.27)
            if not self.settings_open:
                self.neck.opacity = 0
                self.scrim.visible = False
                self.page.update()
