import asyncio
import os
import random
import time
import flet as ft

_C = ft.AnimationCurve
_BASE = os.path.dirname(os.path.abspath(__file__))
SOUNDS_DIR = os.path.join(_BASE, "assets", "sounds")
SOUND_KINDS = ("tap", "open", "close", "magic")

PARTICLE_COUNT = 14
BEAT = 1.4            # هر چند ثانیه یه ضربان نور
MOVE_EVERY = 2        # ذرات هر چند ضربان یه بار حرکت کنن

# ویژگی‌های اختصاصی هر تم VIP
#   move   : منحنی حرکت دکمه‌ها و صفحه‌ها (اسم منحنی Flet)
#   speed  : ضریب سرعت انیمیشن‌ها (کمتر = تندتر)
#   kind   : شکل ذرات (dot نقطه‌ی نورانی، star ستاره، ring حباب)
#   mode   : twinkle = سوسو زدن، meander = شناور شدن
#   bias   : -1 به سمت بالا، 0 بی‌جهت
#   size   : بازه‌ی اندازه‌ی ذرات
VIP_FX = {
    "vip_neon":     dict(move="ELASTIC_OUT", speed=0.85, kind="dot",  mode="meander", bias=0,    size=(4, 8)),
    "vip_aurora":   dict(move="EASE_IN_OUT_CUBIC", speed=1.3, kind="dot", mode="meander", bias=-0.3, size=(5, 10)),
    "vip_sunset":   dict(move="EASE_OUT_BACK", speed=1.0, kind="dot", mode="meander", bias=-1,   size=(3, 6)),
    "vip_cyber":    dict(move="EASE_OUT_EXPO", speed=0.7, kind="dot", mode="twinkle", bias=0,    size=(3, 6)),
    "vip_midnight": dict(move="EASE_IN_OUT_SINE", speed=1.4, kind="star", mode="twinkle", bias=0, size=(5, 9)),
    "vip_rose":     dict(move="EASE_OUT_BACK", speed=1.0, kind="dot", mode="meander", bias=-0.5, size=(4, 8)),
    "vip_ocean":    dict(move="EASE_IN_OUT_QUAD", speed=1.25, kind="ring", mode="meander", bias=-1, size=(6, 14)),
    "vip_galaxy":   dict(move="ELASTIC_OUT", speed=1.1, kind="star", mode="twinkle", bias=0,    size=(5, 10)),
    "vip_emerald":  dict(move="EASE_OUT_QUINT", speed=1.0, kind="star", mode="twinkle", bias=0,  size=(5, 9)),
    "vip_ruby":     dict(move="BOUNCE_OUT", speed=0.9, kind="dot", mode="meander", bias=-1,      size=(3, 7)),
}
DEFAULT_FX = dict(move="EASE_OUT_BACK", speed=1.0, kind="dot", mode="meander", bias=0, size=(4, 8))


def _curve(name, fallback=_C.EASE_OUT_BACK):
    return getattr(_C, name, fallback)


def _rgb(h):
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def mix(c1, c2, t):
    """ترکیب دو رنگ هگز؛ t=0 همون رنگ اول، t=1 رنگ دوم"""
    a, b = _rgb(c1), _rgb(c2)
    return "#%02X%02X%02X" % tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


class VipFxMixin:
    """جلوه‌های ویژه‌ی تم VIP: حرکت، گرادیانت پس‌زمینه، ذرات، ضربان نور و صدا"""

    # ---------- پایه ----------
    def is_vip(self):
        return bool(getattr(self, "vip_gradient", None))

    def fx_profile(self):
        return VIP_FX.get(self.get_setting("background"), DEFAULT_FX)

    def fx_anim(self, ms, curve=None, move=False):
        """انیمیشن مناسب تم فعلی.
        move=True فقط برای جابه‌جایی/چرخش/اندازه (منحنی‌های فنری اینجا امنه)؛
        برای رنگ، شفافیت و ... فقط سرعت عوض می‌شه."""
        curve = curve or _C.EASE_OUT
        if not self.is_vip():
            return ft.Animation(ms, curve)
        fx = self.fx_profile()
        if move:
            curve = _curve(fx["move"], curve)
        return ft.Animation(max(60, int(ms * fx["speed"])), curve)

    def fx_click(self, handler, kind="tap"):
        """دور یه کلیک می‌پیچه تا صدا هم پخش بشه (برای کلیک‌های async و عادی)"""
        if handler is None:
            return None
        if asyncio.iscoroutinefunction(handler):
            async def wrapped(e):
                self.play_fx(kind)
                await handler(e)
        else:
            def wrapped(e):
                self.play_fx(kind)
                return handler(e)
        return wrapped

    # ---------- ظاهر ----------
    def vip_bg_gradient(self):
        bg, g = self.colors["bg"], self.vip_gradient
        return ft.LinearGradient(
            begin=ft.Alignment(0, -1), end=ft.Alignment(0, 1),
            colors=[mix(bg, g[0], 0.24), bg, mix(bg, g[1], 0.18)],
        )

    def vip_card_decor(self):
        """کادر و درخشش کارت‌ها در تم VIP"""
        g0 = self.vip_gradient[0]
        return (
            ft.Border.all(1, ft.Colors.with_opacity(0.30, g0)),
            ft.BoxShadow(blur_radius=16, color=ft.Colors.with_opacity(0.16, g0),
                         offset=ft.Offset(0, 4)),
        )

    def vip_dialog_shape(self, radius=28):
        if not self.is_vip():
            return ft.RoundedRectangleBorder(radius=radius)
        return ft.RoundedRectangleBorder(
            radius=radius,
            side=ft.BorderSide(1.5, ft.Colors.with_opacity(0.55, self.vip_gradient[0])),
        )

    # ---------- ساخت لایه‌ها ----------
    def _fx_size(self):
        return (self.page.width or 400), (self.page.height or 820)

    def _build_fx(self):
        """لایه‌های پشت برنامه؛ برای تم عادی None برمی‌گردونه"""
        self._fx_particles = []
        if not self.is_vip():
            return None
        layers = [ft.Container(left=0, right=0, top=0, bottom=0,
                               gradient=self.vip_bg_gradient())]
        if self.get_setting("vip_particles", True):
            fx = self.fx_profile()
            w, h = self._fx_size()
            for _ in range(PARTICLE_COUNT):
                size = random.uniform(*fx["size"])
                color = random.choice(self.vip_gradient)
                x, y = random.uniform(0, w - size), random.uniform(0, h - size)
                if fx["kind"] == "star":
                    ctrl = ft.Container(content=ft.Icon(ft.Icons.STAR_ROUNDED, size=size * 2, color=color))
                elif fx["kind"] == "ring":
                    ctrl = ft.Container(width=size, height=size, border_radius=size / 2,
                                        border=ft.Border.all(1.2, color))
                else:
                    ctrl = ft.Container(width=size, height=size, border_radius=size / 2,
                                        bgcolor=color,
                                        shadow=ft.BoxShadow(blur_radius=size * 2,
                                                            color=ft.Colors.with_opacity(0.8, color)))
                ctrl.left, ctrl.top = x, y
                ctrl.opacity = random.uniform(0.1, 0.7)
                ctrl.animate_position = ft.Animation(int(BEAT * MOVE_EVERY * 1000), _C.EASE_IN_OUT)
                ctrl.animate_opacity = ft.Animation(int(BEAT * MOVE_EVERY * 1000), _C.EASE_IN_OUT)
                self._fx_particles.append({"ctrl": ctrl, "size": size,
                                           "dir": random.choice((-1, 1))})
                layers.append(ctrl)
        return ft.Container(left=0, right=0, top=0, bottom=0,
                            content=ft.Stack(controls=layers, expand=True))

    def _build_flash(self):
        """افکت نور موقع عوض شدن تم (فقط یه بار)"""
        self._fx_flash = None
        if not (self.is_vip() and getattr(self, "_fx_flash_pending", False)):
            self._fx_flash_pending = False
            return None
        self._fx_flash_pending = False
        self._fx_flash = ft.Container(
            left=0, right=0, top=0, bottom=0,
            opacity=0.6,
            animate_opacity=ft.Animation(900, _C.EASE_OUT),
            gradient=ft.LinearGradient(begin=ft.Alignment(1, -1), end=ft.Alignment(-1, 1),
                                       colors=list(self.vip_gradient)),
        )
        return self._fx_flash

    def fx_start(self):
        """بعد از ساخت صفحه صدا زده می‌شه: حلقه‌ی ضربان و ذرات"""
        self._fx_token = getattr(self, "_fx_token", 0) + 1
        if self.is_vip():
            self.page.run_task(self._fx_loop, self._fx_token)
        if getattr(self, "_fx_flash", None) is not None:
            self.page.run_task(self._fx_flash_run, self._fx_flash)

    async def _fx_flash_run(self, flash):
        await asyncio.sleep(0.05)
        flash.opacity = 0
        self.page.update()
        await asyncio.sleep(0.95)
        flash.visible = False
        self.page.update()

    async def _fx_loop(self, token):
        beat = 0
        while token == self._fx_token:
            await asyncio.sleep(BEAT)
            if token != self._fx_token:
                return
            if self.locked:
                continue
            beat += 1
            try:
                # ضربان نور نوار تب
                self.indicator.shadow = self._glow(self.current_tab, 26 if beat % 2 else 10)
                if beat % MOVE_EVERY == 0:
                    self._fx_move_particles()
                self.page.update()
            except Exception:
                pass

    def _fx_move_particles(self):
        fx = self.fx_profile()
        w, h = self._fx_size()
        for p in self._fx_particles:
            c, size = p["ctrl"], p["size"]
            span = 14 if fx["mode"] == "twinkle" else 60
            x = c.left + random.uniform(-span, span)
            y = c.top + random.uniform(-span, span) + fx["bias"] * 45 * p["dir"]
            # به لبه‌ها که رسید برمی‌گرده
            if x < 0 or x > w - size:
                x = min(max(x, 0), w - size)
            if y < 0 or y > h - size:
                y = min(max(y, 0), h - size)
                p["dir"] *= -1
            c.left, c.top = x, y
            c.opacity = random.uniform(0.05, 0.9) if fx["mode"] == "twinkle" else random.uniform(0.25, 0.8)

    # ---------- صدا ----------
    def _fx_setup_audio(self):
        """صدای تم فعلی رو آماده می‌کنه (فقط وقتی تم عوض شده)"""
        theme = self.get_setting("background") if self.is_vip() else None
        if theme == getattr(self, "_fx_audio_theme", None):
            return
        self._fx_audio_theme = theme
        for a in getattr(self, "_fx_audio_ctrls", []):
            try:
                self.page.services.remove(a)
            except Exception:
                pass
        self._fx_audio_ctrls = []
        self._fx_audio = {}
        self._fx_audio_error = None
        if not theme:
            self._fx_audio_error = "اول یه تم ویژه انتخاب کن"
            return
        try:
            import flet_audio as fta
        except Exception:
            self._fx_audio_error = "بسته‌ی flet-audio نصب نیست (pip install flet-audio==1.1.4)"
            return
        on_device = bool(os.getenv("FLET_APP_STORAGE_DATA"))
        for kind in SOUND_KINDS:
            name = f"{theme}_{kind}.wav"
            if not on_device and not os.path.exists(os.path.join(SOUNDS_DIR, name)):
                self._fx_audio_error = "فایل‌های صدا نیستن؛ make_sounds.py رو اجرا کن"
                continue
            try:
                a = fta.Audio(src=f"sounds/{name}", autoplay=False, volume=1.0)
                self.page.services.append(a)
                self._fx_audio_ctrls.append(a)
                self._fx_audio[kind] = a
            except Exception as ex:
                self._fx_audio_error = f"ساخت پخش‌کننده نشد: {ex}"

    def play_fx(self, kind="tap"):
        if not self.is_vip() or not self.get_setting("vip_sound", True):
            return
        a = getattr(self, "_fx_audio", {}).get(kind)
        if a is None:
            return
        now = time.monotonic()
        if kind != "magic" and now - getattr(self, "_fx_last", 0) < 0.22:
            return                          # صداها روی هم نیفتن
        self._fx_last = now
        try:
            self.page.run_task(self._fx_play, a)
        except Exception:
            pass

    async def _fx_play(self, a):
        try:
            try:
                await a.seek(ft.Duration(milliseconds=0))
            except Exception:
                pass
            await a.play()
        except Exception as ex:
            if not getattr(self, "_fx_play_err_shown", False):
                self._fx_play_err_shown = True
                self.toast(f"خطای پخش صدا: {ex}", seconds=6)

    # ---------- کلیدهای صفحه‌ی فونت‌ها ----------
    def _fx_toggle_cards(self):
        c = self.colors
        light_c = self._gradient(self.current_tab).colors[1]

        def row(title, sub, key, on_change):
            return self.s_card([
                ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Column(spacing=2, expand=True, controls=[
                            ft.Text(title, size=15, font_family=self.bold, color=c["text"]),
                            ft.Text(sub, size=12, color=c["subtext"]),
                        ]),
                        ft.Switch(value=bool(self.get_setting(key, True)), on_change=on_change),
                    ],
                ),
            ])

        return [
            ft.Text("جلوه‌های تم‌های ویژه ✨", size=14, font_family=self.bold, color=c["text"]),
            row("ذرات متحرک", "اگه گوشی کند شد خاموشش کن", "vip_particles", self._toggle_particles),
            row("صدا", "صدای دکمه‌ها، صفحه‌ها و پنجره‌ها", "vip_sound", self._toggle_sound),
            self.s_note("این گزینه‌ها فقط روی تم‌های ویژه اثر دارن."),
            ft.Divider(color=ft.Colors.with_opacity(0.1, c["tint"])),
        ]

    def _toggle_particles(self, e):
        self.set_setting("vip_particles", bool(e.control.value))
        self._rebuild_keep_sheet()

    def _toggle_sound(self, e):
        self.set_setting("vip_sound", bool(e.control.value))
        if e.control.value:
            if self.is_vip() and self._fx_audio:
                self.play_fx("tap")
            else:
                self.toast(getattr(self, "_fx_audio_error", None) or "صدا آماده نیست", seconds=5)
