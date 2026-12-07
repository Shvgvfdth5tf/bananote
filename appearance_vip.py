import flet as ft
from menu import CENTER

# (شناسه، اسم، رنگ پس‌زمینه، رنگ کارت، رنگ متن، متن کم‌رنگ، رنگ سایه، روشنه؟, رنگ گرادیانت)
VIP_BACKGROUNDS = [
    ("vip_neon", "نئون شب", "#0A0A0F", "#16161F", "#FFFFFF", "#A0A0B0", "white", False, ["#FF007F", "#00F0FF"]),
    ("vip_aurora", "شفق قطبی", "#0B131A", "#15222D", "#E0F7FA", "#8DA6B2", "white", False, ["#00FF87", "#60EFFF"]),
    ("vip_sunset", "غروب طلایی", "#1A100D", "#2B1C17", "#FFE8D6", "#B89A8A", "white", False, ["#FF512F", "#F09819"]),
    ("vip_cyber", "سایبرپانک", "#0D0C10", "#1C1A23", "#E6E6FF", "#9E9EBD", "white", False, ["#9D4EDD", "#FF2A6D"]),
    ("vip_midnight", "نیمه شب", "#050814", "#0D152A", "#DCE6F9", "#7889A6", "white", False, ["#4364F7", "#6FB1FC"]),
    ("vip_rose", "رز طلایی", "#FDFBFB", "#FFFFFF", "#2C2A2A", "#8A8484", "black", True, ["#EB3349", "#F45C43"]),
    ("vip_ocean", "اقیانوس عمیق", "#0A192F", "#112240", "#CCD6F6", "#8892B0", "white", False, ["#007991", "#78FFD6"]),
    ("vip_galaxy", "کهکشان", "#12101A", "#1E1B2B", "#F5F0FF", "#A49BB8", "white", False, ["#8E2DE2", "#4A00E0"]),
    ("vip_emerald", "زمرد سلطنتی", "#06130E", "#0F2219", "#EAF7EE", "#8FB5A0", "white", False, ["#0BAB64", "#F5C242"]),
    ("vip_ruby", "یاقوت آتشین", "#0E0507", "#1F0C10", "#FFE9E6", "#B58A86", "white", False, ["#E52D27", "#FF8A00"]),
]

class VipAppearanceMixin:
    """بخش مربوط به تم‌های ویژه (VIP) و انیمیشن‌های اختصاصی آن‌ها"""

    def get_vip_theme(self, theme_id):
        return next((t for t in VIP_BACKGROUNDS if t[0] == theme_id), None)

    def apply_vip_theme(self, theme_id):
        """اعمال تم VIP به کل برنامه"""
        if not self.get_vip_theme(theme_id):
            return
        self.apply_background(theme_id)
        self.set_setting("is_vip_theme", True)
        self._rebuild_keep_sheet()

    def _vip_background_controls(self):
        """ساخت لیست تم‌های VIP برای نمایش در تنظیمات"""
        c = self.colors
        current = self.get_setting("background")
        light_c = self._gradient(self.current_tab).colors[1]
        tiles = []
        
        for tid, name, bg, surface, text, subtext, tint, light, grad_colors in VIP_BACKGROUNDS:
            selected = tid == current
            # ساخت پیش‌نمایش اختصاصی با گرادیانت VIP
            preview = ft.Container(
                width=92, height=110,
                border_radius=20,
                bgcolor=bg,
                border=ft.Border.all(2 if selected else 1, 
                                     ft.Colors.with_opacity(0.5 if selected else 0.12, c["tint"])),
                padding=10,
                content=ft.Column(
                    spacing=6,
                    controls=[
                        # نوار بالای پیش‌نمایش با گرادیانت VIP
                        ft.Container(
                            height=8, border_radius=4,
                            gradient=ft.LinearGradient(colors=grad_colors),
                        ),
                        ft.Container(
                            height=34, border_radius=10, bgcolor=surface,
                            padding=ft.Padding.symmetric(horizontal=8, vertical=6),
                            content=ft.Column(spacing=4, controls=[
                                ft.Container(height=5, width=40, border_radius=3, bgcolor=text),
                                ft.Container(height=4, width=28, border_radius=2, bgcolor=subtext),
                            ]),
                        ),
                        ft.Container(
                            alignment=CENTER,
                            content=ft.Icon(
                                ft.Icons.STAR_ROUNDED if self.is_pro() else ft.Icons.LOCK_ROUNDED,
                                size=22, color=light_c,
                                visible=selected or not self.is_pro()),
                        ),
                    ],
                ),
            )
            
            # فریم دور پیش‌نمایش با گرادیانت
            framed = ft.Container(
                border_radius=22,
                padding=2,
                gradient=ft.LinearGradient(colors=grad_colors) if selected else None,
                content=preview,
            )
            
            # دکمه انتخاب تم
            tiles.append(
                ft.Container(
                    ink=True,
                    border_radius=22,
                    on_click=lambda e, t_id=tid: self._pick_vip_background(t_id),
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
        return tiles

    def _pick_vip_background(self, theme_id):
        """انتخاب تم VIP با انیمیشن و پیام مخصوص"""
        if not self.is_pro():
            self.pro_offer("این تم")
            return
        if theme_id == self.get_setting("background"):
            return

        self._fx_flash_pending = True      # افکت نور موقع عوض شدن تم
        self.apply_vip_theme(theme_id)
        self._fx_setup_audio()
        self.play_fx("magic")
        # پیام اختصاصی برای تم‌های VIP
        self.toast("تم ویژه با موفقیت فعال شد ✨", seconds=2.5)