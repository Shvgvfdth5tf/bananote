import os
from urllib.parse import quote
import flet as ft

from menu import CENTER
from appearance_vip import VIP_BACKGROUNDS, VipAppearanceMixin
from vip_fx import VipFxMixin

# (اسم، پس‌زمینه، کارت، متن، متن کم‌رنگ، رنگ سایه‌روشن، روشنه؟)
BACKGROUNDS = [
    ("شب", "#0F1117", "#1A1D27", "#ECEEF5", "#8A8FA3", "white", False),
    ("جنگلی", "#0B1713", "#162620", "#EAF3EE", "#8AA398", "white", False),
    ("مشکی کامل", "#000000", "#141414", "#EDEDED", "#8E8E8E", "white", False),
    ("سفید", "#F3F4F8", "#FFFFFF", "#1B1D26", "#6B7083", "black", True),
    ("موزی", "#FFE27A", "#FFF4C7", "#2A1A00", "#7A5A12", "black", True),
]
DEFAULT_BG = BACKGROUNDS[0][1]

_CDN = "https://cdn.jsdelivr.net"
_BASE = os.path.dirname(os.path.abspath(__file__))
FONTS_DIR = os.path.join(_BASE, "assets", "fonts")

FONTS = {
    "vazir": ("وزیرمتن", "Vazirmatn-Regular.ttf", "Vazirmatn-Bold.ttf",
              [f"{_CDN}/gh/rastikerdar/vazirmatn@v33.003/fonts/ttf"]),
    "sahel": ("ساحل", "Sahel.ttf", "Sahel-Bold.ttf",
              [f"{_CDN}/npm/sahel-font@3.4.0/dist"]),
    "parastoo": ("پرستو", "Parastoo.ttf", "Parastoo-Bold.ttf",
                 [f"{_CDN}/npm/parastoo-font@2.0.1/dist",
                  f"{_CDN}/npm/parastoo-font@2.0.1"]),
    "gandom": ("گندم", "Gandom.ttf", "Gandom.ttf",
               [f"{_CDN}/npm/gandom-font@0.8.0/dist",
                f"{_CDN}/npm/gandom-font@0.8.0"]),
}

# ---------- فونت‌های ویژه (همه با مجوز آزاد SIL OFL) ----------
_GF = lambda d: [f"{_CDN}/gh/google/fonts@main/ofl/{d}",
                 f"https://raw.githubusercontent.com/google/fonts/main/ofl/{d}"]
_RK = lambda r: [f"{_CDN}/gh/rastikerdar/{r}/dist",
                 f"https://raw.githubusercontent.com/rastikerdar/{r}/master/dist"]

VIP_FONTS = {
    "shabnam": ("شبنم", "Shabnam.ttf", "Shabnam-Bold.ttf", _RK("shabnam-font")),
    "samim": ("صمیم", "Samim.ttf", "Samim-Bold.ttf", _RK("samim-font")),
    "lalezar": ("لاله‌زار", "Lalezar-Regular.ttf", "Lalezar-Regular.ttf", _GF("lalezar")),
    "amiri": ("امیری", "Amiri-Regular.ttf", "Amiri-Bold.ttf", _GF("amiri")),
    "scheherazade": ("شهرزاد", "ScheherazadeNew-Regular.ttf", "ScheherazadeNew-Bold.ttf",
                     _GF("scheherazadenew")),
    "arefruqaa": ("عارف رقعه", "ArefRuqaa-Regular.ttf", "ArefRuqaa-Bold.ttf", _GF("arefruqaa")),
    "harmattan": ("هارماتان", "Harmattan-Regular.ttf", "Harmattan-Bold.ttf", _GF("harmattan")),
    "lateef": ("لطیف", "Lateef-Regular.ttf", "Lateef-Bold.ttf", _GF("lateef")),
    "kufi": ("کوفی", "NotoKufiArabic-VF.ttf", "NotoKufiArabic-VF.ttf", _GF("notokufiarabic")),
    "naskh": ("نسخ", "NotoNaskhArabic-VF.ttf", "NotoNaskhArabic-VF.ttf", _GF("notonaskharabic")),
}
# اسم فایل روی سرور (فونت‌های متغیر اسم دیگه‌ای دارن)
REMOTE_NAMES = {
    "NotoKufiArabic-VF.ttf": "NotoKufiArabic[wght].ttf",
    "NotoNaskhArabic-VF.ttf": "NotoNaskhArabic[wght].ttf",
}
ALL_FONTS = {**FONTS, **VIP_FONTS}


def _font_src(fname, url_dirs):
    on_device = bool(os.getenv("FLET_APP_STORAGE_DATA"))
    if on_device or os.path.exists(os.path.join(FONTS_DIR, fname)):
        return f"fonts/{fname}"
    remote = quote(REMOTE_NAMES.get(fname, fname))
    return f"{url_dirs[0]}/{remote}"


def all_fonts():
    fonts = {}
    for key, (_, reg, bold, url_dirs) in ALL_FONTS.items():
        fonts[f"F-{key}"] = _font_src(reg, url_dirs)
        fonts[f"F-{key}-b"] = _font_src(bold, url_dirs)
    return fonts


def find_background(color):
    for bg in BACKGROUNDS:
        if bg[1].lower() == str(color).lower():
            return bg
    return BACKGROUNDS[0]


TEXT_SIZES = [("کوچیک", 0.9), ("معمولی", 1.0), ("بزرگ", 1.15), ("خیلی بزرگ", 1.3)]
SAMPLE = "بانانوت، دفترچه‌ی روزهای تو 🍌"


class AppearanceMixin(VipAppearanceMixin, VipFxMixin):
    """تنظیمات ظاهر: پس‌زمینه، فونت، اندازه‌ی متن"""

    def apply_font(self, key):
        if key not in ALL_FONTS or (key in VIP_FONTS and not self.is_pro()):
            key = "vazir"
        self.regular = f"F-{key}"
        self.bold = f"F-{key}-b"
        self.page.theme = ft.Theme(font_family=self.regular,
                                   color_scheme_seed=self.colors["accent"])
        self.page.dark_theme = ft.Theme(font_family=self.regular,
                                        color_scheme_seed=self.colors["accent"])

    def text_scale(self):
        return float(self.get_setting("text_scale", 1.0))

    def apply_background(self, color, save=True):
        """رنگ‌های کل برنامه از روی پس‌زمینه (تیره یا روشن)"""
        # اول چک کن آیا تم VIP هست یا نه
        vip_theme = self.get_vip_theme(color) if self.is_pro() else None
        if vip_theme:
            _, _, bg, surface, text, subtext, tint, light, grad = vip_theme
            self.colors.update({
                "bg": bg, "surface": surface, "text": text,
                "subtext": subtext, "tint": tint,
            })
            self.vip_gradient = grad   # رنگ‌های اصلی کل برنامه می‌شه گرادیانت VIP
            self.page.bgcolor = bg
            self.page.theme_mode = ft.ThemeMode.LIGHT if light else ft.ThemeMode.DARK
            if save:
                self.set_setting("background", color)
            return

        # اگه VIP نبود، تم‌های معمولی رو اعمال کن
        self.vip_gradient = None
        _, bg, surface, text, subtext, tint, light = find_background(color)
        self.colors.update({
            "bg": bg, "surface": surface, "text": text,
            "subtext": subtext, "tint": tint,
        })
        self.page.bgcolor = bg
        self.page.theme_mode = ft.ThemeMode.LIGHT if light else ft.ThemeMode.DARK
        if save:
            self.set_setting("background", bg)

    def _rebuild_keep_sheet(self):
        self.show_menu(tab=self.current_tab, sheet=self._sheet)

    async def open_background_page(self):
        await self.open_sheet("تغییر پس‌زمینه", "یه رنگ برای پشت برنامه انتخاب کن",
                              self._background_controls)

    def _background_controls(self):
        c = self.colors
        current = "" if self.vip_gradient else self.colors["bg"]
        light_c = self._gradient(self.current_tab).colors[1]
        tiles = []
        for name, bg, surface, text, subtext, tint, _ in BACKGROUNDS:
            selected = bg.lower() == current.lower()
            preview = ft.Container(
                width=92, height=110,
                border_radius=20,
                bgcolor=bg,
                border=ft.Border.all(1, ft.Colors.with_opacity(0.12, c["tint"])),
                padding=10,
                content=ft.Column(
                    spacing=6,
                    controls=[
                        ft.Container(height=14, border_radius=7, bgcolor=surface),
                        ft.Container(
                            height=34, border_radius=10, bgcolor=surface,
                            padding=ft.Padding.symmetric(horizontal=8, vertical=6),
                            content=ft.Column(spacing=4, controls=[
                                ft.Container(height=5, width=40, border_radius=3,
                                             bgcolor=text),
                                ft.Container(height=4, width=28, border_radius=2,
                                             bgcolor=subtext),
                            ]),
                        ),
                        ft.Container(
                            alignment=CENTER,
                            content=ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, size=22,
                                            color=light_c, visible=selected),
                        ),
                    ],
                ),
            )
            framed = ft.Container(
                border_radius=22,
                padding=2,
                gradient=self._gradient(self.current_tab) if selected else None,
                content=preview,
            )
            tiles.append(
                ft.Container(
                    ink=True,
                    border_radius=22,
                    on_click=lambda e, col=bg: self._pick_background(col),
                    content=ft.Column(
                        spacing=6,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            framed,
                            ft.Text(name, size=12, font_family=self.bold,
                                    color=c["text"] if selected else c["subtext"]),
                        ],
                    ),
                )
            )

        # تم‌های VIP
        vip_tiles = self._vip_background_controls()

        return [
            ft.Text("تم‌های ویژه ✨", size=14, font_family=self.bold, color=c["text"]),
            ft.Row(wrap=True, spacing=12, run_spacing=14,
                   alignment=ft.MainAxisAlignment.CENTER, controls=vip_tiles),
            ft.Divider(color=ft.Colors.with_opacity(0.1, c["tint"])),
            *self._fx_toggle_cards(),
            ft.Text("تم‌های عادی", size=14, font_family=self.bold, color=c["text"]),
            ft.Row(wrap=True, spacing=12, run_spacing=14,
                   alignment=ft.MainAxisAlignment.CENTER, controls=tiles),
        ]

    def _pick_background(self, color):
        if color.lower() == self.colors["bg"].lower() and not self.vip_gradient:
            return
        self.apply_background(color)
        self._rebuild_keep_sheet()
        self.toast("پس‌زمینه عوض شد ✓")

    async def open_fonts_page(self):
        await self.open_sheet("فونت‌ها", "هر فونت با شکل خودش نوشته شده",
                              self._fonts_controls)

    def _fonts_controls(self):
        c = self.colors
        current = self.get_setting("font", "vazir")
        light_c = self._gradient(self.current_tab).colors[1]
        cards = []
        for key, (name, _, _, _) in ALL_FONTS.items():
            if key == next(iter(VIP_FONTS)):
                cards.append(ft.Text("فونت‌های ویژه ✨", size=14, font_family=self.bold,
                                     color=c["text"]))
            selected = key == current
            card = self.s_card(
                [
                    ft.Row(
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text(name, size=18, font_family=f"F-{key}-b",
                                    color=c["text"], expand=True),
                            ft.Icon(ft.Icons.LOCK_ROUNDED if (key in VIP_FONTS and not self.is_pro())
                                    else ft.Icons.CHECK_CIRCLE_ROUNDED, size=22,
                                    color=light_c,
                                    visible=selected or (key in VIP_FONTS and not self.is_pro())),
                        ],
                    ),
                    ft.Text(SAMPLE, size=15, font_family=f"F-{key}", color=c["subtext"]),
                    ft.Text("۰۱۲۳۴۵۶۷۸۹", size=13, font_family=f"F-{key}",
                            color=ft.Colors.with_opacity(0.7, c["subtext"])),
                ],
                selected=selected,
            )
            cards.append(
                ft.Container(
                    ink=True, border_radius=24,
                    on_click=lambda e, k=key: self._pick_font(k),
                    content=card,
                )
            )
        return cards

    def _pick_font(self, key):
        if key == self.get_setting("font", "vazir"):
            return
        if key in VIP_FONTS and not self.is_pro():
            self.pro_offer("این فونت")
            return
        self.set_setting("font", key)
        self.apply_font(key)
        self._rebuild_keep_sheet()
        self.toast(f"فونت شد «{ALL_FONTS[key][0]}» ✓")

    async def open_text_size_page(self):
        await self.open_sheet("اندازه‌ی متن", "برای نوشتن و خوندن یادداشت‌ها",
                              self._text_size_controls)

    def _text_size_controls(self):
        c = self.colors
        s = self.text_scale()
        chips = ft.Row(
            spacing=8,
            wrap=True,
            run_spacing=8,
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[
                self._chip(name, abs(val - s) < 0.01,
                           lambda e, v=val: self._pick_text_size(v),
                           idx=self.current_tab)
                for name, val in TEXT_SIZES
            ],
        )
        preview = self.s_card([
            ft.Text("پیش‌نمایش", size=11, color=c["subtext"]),
            ft.Text("خرید هفته", size=16 * s, font_family=self.bold, color=c["text"]),
            ft.Text("نون، پنیر، گوجه، یه شونه تخم‌مرغ و البته موز 🍌",
                    size=13 * s, color=c["subtext"]),
        ])
        return [chips, preview]

    def _pick_text_size(self, val):
        self.set_setting("text_scale", val)
        self.refresh_sheet(update=False)
        if self.current_tab in (0, 1):
            self.replace_content(self._tab_content(self.current_tab))
        self.page.update()