import asyncio
import hashlib
import secrets
import time
import flet as ft

from jalali import fa
from menu import CENTER

PIN_LEN = 4
LOCK_AFTER = 30        # چند ثانیه بیرون بودن از برنامه = قفل دوباره
MAX_TRIES = 5          # بعد از این تعداد اشتباه، باید صبر کرد
WAIT_SECONDS = 30
BANANA_TAB = 0


class LockMixin:
    """قفل برنامه با رمز ۴ رقمی"""

    # ---------- رمز ----------
    def lock_enabled(self):
        return bool(self.get_setting("lock"))

    def _hash(self, pin, salt):
        return hashlib.sha256(f"{salt}:{pin}".encode()).hexdigest()

    def set_pin(self, pin):
        salt = secrets.token_hex(8)
        self.set_setting("lock", {"salt": salt, "hash": self._hash(pin, salt)})

    def clear_pin(self):
        self.set_setting("lock", None)

    def check_pin(self, pin):
        lock = self.get_setting("lock")
        return bool(lock) and self._hash(pin, lock["salt"]) == lock["hash"]

    # ---------- صفحه‌کلید رمز (مشترک) ----------
    def _pinpad(self, title, sub, on_done, idx):
        c = self.colors
        state = {"pin": "", "busy": False}
        fg = self.tab_fg(idx)

        title_text = ft.Text(title, size=19, font_family=self.bold, color=c["text"],
                             text_align=ft.TextAlign.CENTER)
        sub_text = ft.Text(sub, size=13, color=c["subtext"], text_align=ft.TextAlign.CENTER)

        dots = [
            ft.Container(
                width=16, height=16,
                shape=ft.BoxShape.CIRCLE,
                bgcolor=ft.Colors.with_opacity(0.12, self.colors["tint"]),
                animate_scale=ft.Animation(200, ft.AnimationCurve.EASE_OUT_BACK),
                scale=1,
            )
            for _ in range(PIN_LEN)
        ]
        dots_row = ft.Container(
            offset=ft.Offset(0, 0),
            animate_offset=ft.Animation(60, ft.AnimationCurve.LINEAR),
            content=ft.Row(spacing=18, alignment=ft.MainAxisAlignment.CENTER, controls=dots),
        )

        def paint(error=False):
            for i, d in enumerate(dots):
                filled = i < len(state["pin"])
                if error:
                    d.gradient = self._gradient(2)
                    d.bgcolor = None
                else:
                    d.gradient = self._gradient(idx) if filled else None
                    d.bgcolor = None if filled else ft.Colors.with_opacity(0.12, self.colors["tint"])
                d.scale = 1.25 if filled else 1

        async def shake():
            paint(error=True)
            for x in (-0.06, 0.06, -0.04, 0.04, -0.02, 0):
                dots_row.offset = ft.Offset(x, 0)
                try:
                    dots_row.update()
                except Exception:
                    return
                await asyncio.sleep(0.06)

        def reset(new_sub=None):
            state["pin"] = ""
            if new_sub is not None:
                sub_text.value = new_sub
            paint()

        def set_sub(text, color=None):
            sub_text.value = text
            sub_text.color = color or c["subtext"]

        api = {"shake": shake, "reset": reset, "set_sub": set_sub, "state": state}

        async def press(k):
            if state["busy"]:
                return
            if k == "del":
                state["pin"] = state["pin"][:-1]
            elif len(state["pin"]) < PIN_LEN:
                state["pin"] += k
            paint()
            self.page.update()
            if len(state["pin"]) == PIN_LEN:
                state["busy"] = True
                try:
                    await asyncio.sleep(0.12)
                    await on_done(state["pin"], api)
                finally:
                    state["busy"] = False
                try:
                    self.page.update()
                except Exception:
                    pass

        def key(k):
            if k == "":
                return ft.Container(width=66, height=66)
            content = (ft.Icon(ft.Icons.BACKSPACE_OUTLINED, size=22, color=c["subtext"])
                       if k == "del"
                       else ft.Text(fa(k), size=24, font_family=self.bold, color=c["text"]))
            return ft.Container(
                width=66, height=66,
                shape=ft.BoxShape.CIRCLE,
                alignment=CENTER,
                bgcolor=None if k == "del" else ft.Colors.with_opacity(0.06, self.colors["tint"]),
                ink=True,
                on_click=lambda e, k=k: self.page.run_task(press, k),
                content=content,
            )

        # ردیف‌ها برعکس چیده می‌شن تا تو صفحه‌ی راست‌به‌چپ، ۱ سمت چپ باشه (مثل گوشی)
        layout = [["3", "2", "1"], ["6", "5", "4"], ["9", "8", "7"], ["del", "0", ""]]
        keypad = ft.Column(
            spacing=12,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Row(spacing=22, alignment=ft.MainAxisAlignment.CENTER,
                       controls=[key(k) for k in row])
                for row in layout
            ],
        )
        paint()
        pad = ft.Column(
            spacing=16,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[title_text, sub_text, ft.Container(height=4), dots_row,
                      ft.Container(height=8), keypad],
        )
        return pad, api

    # ---------- صفحه‌ی قفل (موقع باز شدن برنامه) ----------
    def show_lock(self):
        self.locked = True
        self._lock_tries = 0
        self._lock_until = 0
        self.clear_screen()
        c = self.colors

        async def done(pin, api):
            if time.time() < self._lock_until:
                api["reset"]()
                return
            if self.check_pin(pin):
                self.locked = False
                self.show_menu()
                return
            self._lock_tries += 1
            await api["shake"]()
            if self._lock_tries >= MAX_TRIES:
                self._lock_tries = 0
                self._lock_until = time.time() + WAIT_SECONDS
                api["reset"]()
                self.page.run_task(self._lock_countdown, api)
            else:
                left = MAX_TRIES - self._lock_tries
                api["reset"]()
                api["set_sub"](f"رمز اشتباهه — {fa(left)} بار دیگه می‌تونی امتحان کنی",
                               "#FF5A5F")

        pad, _ = self._pinpad("بانانوت قفله 🔒", "رمز ۴ رقمیت رو بزن", done, BANANA_TAB)
        logo = ft.Container(
            width=84, height=84,
            shape=ft.BoxShape.CIRCLE,
            alignment=CENTER,
            gradient=self._gradient(BANANA_TAB),
            shadow=self._glow(BANANA_TAB, 26),
            content=ft.Text("🍌", size=40),
        )
        self.page.add(
            ft.SafeArea(
                expand=True,
                content=ft.Container(
                    expand=True,
                    alignment=CENTER,
                    padding=20,
                    content=ft.Column(
                        tight=True,
                        spacing=22,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[logo, pad],
                    ),
                ),
            )
        )
        self.page.update()

    async def _lock_countdown(self, api):
        while self.locked and time.time() < self._lock_until:
            left = int(self._lock_until - time.time()) + 1
            api["set_sub"](f"زیادی اشتباه زدی؛ {fa(left)} ثانیه صبر کن", "#FF5A5F")
            try:
                self.page.update()
            except Exception:
                return
            await asyncio.sleep(1)
        if self.locked:
            api["set_sub"]("رمز ۴ رقمیت رو بزن")
            try:
                self.page.update()
            except Exception:
                pass

    # ---------- صفحه‌ی تنظیمات قفل ----------
    async def open_lock_page(self):
        self._lock_mode = "menu"
        self._lock_tmp = None
        await self.open_sheet("قفل برنامه", "یادداشت‌هات از چشم بقیه دور بمونه",
                              self._lock_controls)

    def _lock_controls(self):
        mode = self._lock_mode
        if mode == "menu":
            if self.lock_enabled():
                return [
                    self.s_card([
                        self.s_title("قفل روشنه 🔒",
                                     f"موقع باز کردن برنامه و بعد از {fa(LOCK_AFTER)} ثانیه بیرون "
                                     "بودن، رمز پرسیده می‌شه.",
                                     ft.Icons.LOCK_ROUNDED),
                        self.s_button("عوض کردن رمز", ft.Icons.PASSWORD_ROUNDED,
                                      lambda e: self._lock_go("verify_change")),
                        self.s_button("برداشتن قفل", ft.Icons.LOCK_OPEN_ROUNDED,
                                      lambda e: self._lock_go("verify_off"), danger=True),
                    ]),
                    self.s_note("قفل با اثر انگشت تو آپدیت‌های بعدی میاد."),
                ]
            return [
                self.s_card([
                    self.s_title("قفل خاموشه",
                                 "با یه رمز ۴ رقمی، فقط خودت می‌تونی برنامه رو باز کنی.",
                                 ft.Icons.LOCK_OPEN_ROUNDED),
                    self.s_button("گذاشتن رمز", ft.Icons.LOCK_ROUNDED,
                                  lambda e: self._lock_go("new")),
                ]),
                self.s_note("⚠️ اگه رمز رو یادت بره، راهی برای باز کردن برنامه نیست مگه با "
                            "پاک کردن داده‌هاش. قبلش یه پشتیبان بگیر."),
                self.s_note("قفل با اثر انگشت تو آپدیت‌های بعدی میاد."),
            ]

        titles = {
            "new": ("رمز جدید", "یه رمز ۴ رقمی بزن"),
            "confirm": ("تکرار رمز", "همون رمز رو دوباره بزن"),
            "verify_change": ("رمز فعلی", "اول رمز فعلی رو بزن"),
            "verify_off": ("رمز فعلی", "برای برداشتن قفل، رمز فعلی رو بزن"),
        }
        title, sub = titles[mode]
        pad, _ = self._pinpad(title, sub, self._lock_step, self.current_tab)
        return [
            self.s_card([ft.Container(padding=ft.Padding.only(top=8, bottom=8), content=pad)]),
            self.s_button("بی‌خیال", ft.Icons.CLOSE_ROUNDED,
                          lambda e: self._lock_go("menu"), outline=True),
        ]

    def _lock_go(self, mode):
        self._lock_mode = mode
        self.refresh_sheet()

    async def _lock_step(self, pin, api):
        mode = self._lock_mode
        if mode == "new":
            self._lock_tmp = pin
            self._lock_go("confirm")
        elif mode == "confirm":
            if pin == self._lock_tmp:
                self.set_pin(pin)
                self._lock_tmp = None
                self._lock_go("menu")
                self.toast("قفل روشن شد 🔒")
            else:
                await api["shake"]()
                api["reset"]()
                api["set_sub"]("یکی نبودن! دوباره رمز جدید رو بزن", "#FF5A5F")
                self._lock_tmp = None
                self._lock_mode = "new"
        elif mode in ("verify_change", "verify_off"):
            if not self.check_pin(pin):
                await api["shake"]()
                api["reset"]()
                api["set_sub"]("رمز اشتباهه", "#FF5A5F")
                return
            if mode == "verify_change":
                self._lock_go("new")
            else:
                self.clear_pin()
                self._lock_go("menu")
                self.toast("قفل برداشته شد")

    # ---------- برگشتن به برنامه ----------
    def on_lifecycle(self, e):
        """برنامه رفت پس‌زمینه ← ذخیره؛ برگشت بعد از مدتی ← قفل"""
        state = str(getattr(e.state, "value", e.state)).lower()
        if any(s in state for s in ("hide", "pause", "inactive", "detach")):
            if not getattr(self, "locked", False):
                self.flush_draft()
            if ("hide" in state or "pause" in state) and not getattr(self, "_away_since", None):
                self._away_since = time.time()
        elif "resume" in state or "show" in state:
            since = getattr(self, "_away_since", None)
            self._away_since = None
            if (since and self.lock_enabled() and not getattr(self, "locked", False)
                    and time.time() - since > LOCK_AFTER):
                self.show_lock()
