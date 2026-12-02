import asyncio
import flet as ft

from jalali import fa
from menu import CENTER

APP_VERSION = "0.1.0"
DEVELOPER = "راز"
# لینک‌ها رو اینجا بذار (خالی = «به‌زودی»)
TELEGRAM_URL = ""
INSTAGRAM_URL = ""
BANANA_TAB = 0

# «قول بانانوت» — (عنوان، توضیح، آیکون)
PROMISES = [
    ("بدون اینترنت، کامل",
     "یادداشت، یادآوری، تقویم و تبدیل؛ همه‌ش بدون اینترنت کار می‌کنه.",
     ft.Icons.WIFI_OFF_ROUNDED),
    ("تبلیغ؟ فقط اگه خودت بخوای",
     "هیچ تبلیغی وسط کارت نمیاد. اگه دلت خواست، تو «باغ موز» یه تبلیغ می‌بینی "
     "و 🍌 جایزه می‌گیری که خرج تم‌ها و ویژگی‌های ویژه می‌شه.",
     ft.Icons.CARD_GIFTCARD_ROUNDED),
    ("یادداشت‌هات مال خودته",
     "هیچ چیزی از گوشیت بیرون نمی‌ره، مگه خودت پشتیبان بگیری.",
     ft.Icons.SHIELD_ROUNDED),
    ("تاریخ شمسی و قمری",
     "تقویم و تبدیل تاریخ، دقیق و مخصوص ما.",
     ft.Icons.CALENDAR_MONTH_ROUNDED),
]


class AboutMixin:
    """صفحه‌ی «درباره‌ی برنامه» + لینک کانال‌ها"""

    async def open_about_page(self):
        await self.open_sheet("درباره‌ی برنامه", None, self._about_controls)

    def _about_controls(self):
        c = self.colors
        logo = ft.Container(
            width=96, height=96,
            shape=ft.BoxShape.CIRCLE,
            alignment=CENTER,
            gradient=self._gradient(BANANA_TAB),
            shadow=self._glow(BANANA_TAB, 28),
            content=ft.Text("🍌", size=46),
        )
        head = ft.Container(
            padding=ft.Padding.only(top=10, bottom=6),
            content=ft.Column(
                spacing=6,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[logo]),
                    ft.Container(height=4),
                    ft.Text("بانانوت", size=26, font_family=self.bold, color=c["text"]),
                    ft.Text("دستیار روزانه‌ی فارسی", size=14, color=c["subtext"]),
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=12, vertical=3),
                        border_radius=10,
                        bgcolor=ft.Colors.with_opacity(0.08, self.colors["tint"]),
                        content=ft.Text(f"نسخه‌ی {fa(APP_VERSION)}", size=12,
                                        color=c["subtext"]),
                    ),
                ],
            ),
        )

        light = self._gradient(self.current_tab).colors[1]
        promise_rows = [self.s_title("قول بانانوت 🤝", None, ft.Icons.VERIFIED_ROUNDED)]
        for title, text, icon in PROMISES:
            promise_rows.append(
                ft.Row(
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    controls=[
                        ft.Container(
                            margin=ft.Margin.only(top=2),
                            content=ft.Icon(icon, size=20, color=light),
                        ),
                        ft.Column(spacing=2, expand=True, controls=[
                            ft.Text(title, size=14, font_family=self.bold, color=c["text"]),
                            ft.Text(text, size=12, color=c["subtext"]),
                        ]),
                    ],
                )
            )

        # حالت آفلاین کامل: باغ موز و هر چیزی که اینترنت می‌خواد کلاً خاموش می‌شه
        offline = self.offline_mode()
        promise_rows += [
            ft.Divider(height=1, color=ft.Colors.with_opacity(0.08, self.colors["tint"])),
            ft.Row(
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Column(spacing=2, expand=True, controls=[
                        ft.Text("حالت آفلاین کامل", size=14, font_family=self.bold,
                                color=c["text"]),
                        ft.Text("باغ موز مخفی می‌شه و بانانوت حتی یه بایت هم "
                                "به اینترنت وصل نمی‌شه.", size=12, color=c["subtext"]),
                    ]),
                    ft.Switch(value=offline, active_color=light,
                              on_change=self._toggle_offline),
                ],
            ),
        ]
        features = self.s_card(promise_rows)

        links = self.s_card([
            self.s_title("با ما باش", "خبر آپدیت‌ها و ویژگی‌های جدید رو از اینجا بگیر",
                         ft.Icons.CAMPAIGN_ROUNDED),
            self.s_button("کانال تلگرام", ft.Icons.SEND_ROUNDED,
                          lambda e: self.page.run_task(self._open_link, TELEGRAM_URL)),
            self.s_button("اینستاگرام", ft.Icons.CAMERA_ALT_ROUNDED,
                          lambda e: self.page.run_task(self._open_link, INSTAGRAM_URL),
                          outline=True),
        ])

        footer = ft.Text(f"ساخته‌شده با 💛 توسط {DEVELOPER}", size=12, color=c["subtext"],
                         text_align=ft.TextAlign.CENTER)
        return [
            head, features, links,
            ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[footer]),
        ]

    # ---------- حالت آفلاین کامل ----------
    def offline_mode(self):
        """برای بخش‌های آینده (باغ موز و ...) — اگه True باشه هیچ کاری با اینترنت نکنن"""
        return bool(self.get_setting("offline_mode", False))

    def _toggle_offline(self, e):
        on = bool(e.control.value)
        self.set_setting("offline_mode", on)
        self.toast("حالت آفلاین کامل روشن شد 🔒" if on else "باغ موز دوباره در دسترسه 🍌")

    async def _open_link(self, url):
        if not url:
            self.toast("به‌زودی 🍌")
            return
        if self.offline_mode():
            self.toast("حالت آفلاین کامل روشنه")
            return
        try:
            res = self.page.launch_url(url)
            if asyncio.iscoroutine(res):
                await res
        except Exception:
            self.toast("لینک باز نشد 😕")
