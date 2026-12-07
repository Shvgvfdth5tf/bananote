import asyncio
import math
import flet as ft


# (عنوان، آیکون، [رنگ پررنگ سمت راست، رنگ روشن سمت چپ]، رنگ آیکون/متن روی رنگ)
TABS = [
    ("افزودن یادداشت", ft.Icons.ADD_CIRCLE_OUTLINE_ROUNDED, ["#FF8A00", "#FFE14D"], "#2A1A00"),
    ("یادداشت‌ها", ft.Icons.STICKY_NOTE_2_OUTLINED, ["#7C5CFF", "#3EC6FF"], "white"),
    ("یادآوری‌ها", ft.Icons.ALARM_ROUNDED, ["#C2185B", "#FF5A5F"], "white"),
    ("تبدیل و تاریخ", ft.Icons.SWAP_HORIZ_ROUNDED, ["#0F9D8A", "#4ADE80"], "white"),
]

PAD_H = 16      # فاصله‌ی کناره‌های صفحه
BAR_PAD = 6     # فاصله‌ی داخلی نوار تب
BAR_H = 68      # ارتفاع نوار تب
BTN = 46        # اندازه‌ی دکمه‌های گرد
BTN_INSET = 6   # فاصله‌ی دکمه از لبه‌ی گردنه
CONTENT_TOP = BTN + BTN_INSET * 2 + 8

# جهت‌ها (x, y) — از -1 تا 1
CENTER = ft.Alignment(0, 0)
TOP_RIGHT = ft.Alignment(1, -1)
BOTTOM_LEFT = ft.Alignment(-1, 1)

# کشیدن برای عوض کردن تب
SWIPE_MIN = 80          # حداقل مسافت کشیدن (پیکسل)
SWIPE_MIN_CONVERT = 150 # تو تب تبدیل بیشتر، تا با تقویم قاطی نشه
SWIPE_DEBUG = False     # اگه کشیدن کار نکرد True کن؛ مقدار کشیدن تو پیام پایین نشون داده می‌شه
SWIPE_LEFT_IS_NEXT = False   # اگه جهت برعکس حس شد، فقط این رو False کن

ANIM = ft.Animation(420, ft.AnimationCurve.EASE_OUT_CUBIC)
POP = ft.Animation(480, ft.AnimationCurve.EASE_OUT_BACK)


class MenuMixin:
    """منوی اصلی با تب‌بار انیمیشنی"""

    # ---------- ساخت صفحه ----------
    def show_menu(self, tab=0, sheet=None):
        """sheet: اگه داده بشه، اون صفحه‌ی تنظیمات از اول باز ساخته می‌شه (بدون چشمک)"""
        self.clear_screen()
        self._fx_setup_audio()          # صدای تم VIP (از VipFxMixin)
        self.pro_check_once()           # چک خرید VIP از مایکت (از ProMixin)
        self.current_tab = tab
        self.settings_angle = 0.0
        self._painted_idx = None
        self._swap_token = 0

        self._build_tabbar()
        self._build_actions()
        self._build_settings()          # از SettingsMixin
        self._build_trash()             # از TrashMixin
        self._build_sheet()             # از SheetMixin
        self._build_toast()
        if self.is_vip():               # پس‌زمینه‌ی گرادیانتی برای صفحه‌های روی محتوا
            self.sheet_layer.gradient = self.vip_bg_gradient()
            self.trash_layer.gradient = self.vip_bg_gradient()

        # جای محتوای تب — انیمیشنش فقط موقع عوض شدن تب اجرا می‌شه
        self.tab_host = ft.Container(
            content=self._tab_content(tab),
            opacity=1,
            scale=1,
            animate_opacity=ft.Animation(160, ft.AnimationCurve.EASE_OUT),
            animate_scale=self.fx_anim(380, ft.AnimationCurve.EASE_OUT_BACK, move=True),
        )

        content_area = ft.Container(
            left=0, right=0, top=CONTENT_TOP, bottom=0,
            content=self._swipe_area(
                ft.Column(scroll=ft.ScrollMode.AUTO, controls=[self.tab_host])
            ),
        )

        # لایه‌ها: محتوا ← پرده ← گردنه ← منوی تنظیمات ← دکمه‌ها ← پیام
        body = ft.Stack(
            expand=True,
            controls=[
                content_area,
                self.scrim,
                self.neck,
                self.panel,
                self.new_btn,
                self.tick_btn,
                self.bell_btn,
                self.settings_btn,
                self.trash_layer,
                self.sheet_layer,
                self.toast_layer,
            ],
        )

        self.page.on_resize = self._on_resize
        main = ft.SafeArea(
            expand=True,
            content=ft.Container(
                expand=True,
                padding=ft.Padding.only(left=PAD_H, right=PAD_H, top=16, bottom=8),
                content=ft.Column(
                    expand=True,
                    spacing=8,
                    controls=[self.tab_bar, body],
                ),
            ),
        )
        fx_bg = self._build_fx()        # گرادیانت و ذرات (فقط تم VIP)
        flash = self._build_flash()
        if fx_bg is None:
            self.page.add(main)
        else:
            layers = [
                fx_bg,
                ft.Container(left=0, right=0, top=0, bottom=0, content=main),
            ]
            if flash is not None:
                layers.append(flash)
            self.page.add(ft.Stack(expand=True, controls=layers))
        if sheet:                       # بازسازی بعد از عوض شدن فونت/پس‌زمینه
            self._sheet = sheet
            self._fill_sheet()
            self.sheet_open = True
            self.sheet_layer.visible = True
            self.sheet_layer.opacity = 1
            self.sheet_layer.offset = ft.Offset(0, 0)

        self._layout_tabbar()
        self._paint_all()
        self.page.update()
        self.fx_start()                 # ضربان نور و ذرات (VipFxMixin)

    # ---------- ابزار رنگ ----------
    def _gradient(self, idx):
        return ft.LinearGradient(
            begin=TOP_RIGHT,
            end=BOTTOM_LEFT,
            colors=self._accent_colors(idx),
        )

    def _accent_colors(self, idx):
        """رنگ‌های اصلی؛ اگه تم VIP فعال باشه، گرادیانت اون رو می‌ده"""
        vip = getattr(self, "vip_gradient", None)
        return list(vip) if vip else TABS[idx][2]

    def _glow(self, idx, blur=18):
        return ft.BoxShadow(
            blur_radius=blur,
            color=ft.Colors.with_opacity(0.45, self._accent_colors(idx)[0]),
            offset=ft.Offset(0, 4),
        )

    def tab_fg(self, idx):
        vip = getattr(self, "vip_gradient", None)
        if vip:
            # روی رنگ روشن، متن تیره؛ روی رنگ تیره، متن سفید
            lum = sum(
                0.299 * int(h[1:3], 16) + 0.587 * int(h[3:5], 16) + 0.114 * int(h[5:7], 16)
                for h in vip
            ) / len(vip)
            return "#101018" if lum > 150 else "white"
        return TABS[idx][3]

    # ---------- نوار تب ----------
    def _build_tabbar(self):
        c = self.colors

        self.indicator = ft.Container(
            top=BAR_PAD,
            height=BAR_H - BAR_PAD * 2,
            border_radius=18,
            animate=self.fx_anim(420, ft.AnimationCurve.EASE_OUT_CUBIC),
            animate_position=self.fx_anim(420, ft.AnimationCurve.EASE_OUT_CUBIC, move=True),
        )

        self.tab_icons, self.tab_texts, self.tab_icon_boxes = [], [], []
        items = []
        for i, (title, icon, _, _) in enumerate(TABS):
            ic = ft.Icon(icon, size=22)
            tx = ft.Text(title, size=11, font_family=self.bold, max_lines=1)
            box = ft.Container(content=ic, animate_scale=self.fx_anim(480, ft.AnimationCurve.EASE_OUT_BACK, move=True))
            self.tab_icons.append(ic)
            self.tab_texts.append(tx)
            self.tab_icon_boxes.append(box)
            items.append(
                ft.Container(
                    expand=True,
                    alignment=CENTER,
                    on_click=lambda e, idx=i: self.switch_tab(idx),
                    content=ft.Column(
                        spacing=3,
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[box, tx],
                    ),
                )
            )

        self.tab_row = ft.Row(
            top=BAR_PAD,
            left=BAR_PAD,
            height=BAR_H - BAR_PAD * 2,
            spacing=0,
            controls=items,
        )

        self.tab_bar = ft.Container(
            height=BAR_H,
            border_radius=24,
            bgcolor=c["surface"],
            border=ft.Border.all(1, ft.Colors.with_opacity(0.06, self.colors["tint"])),
            content=ft.Stack([self.indicator, self.tab_row]),
        )

    def _layout_tabbar(self):
        width = (self.page.width or 400) - PAD_H * 2
        self.tab_w = (width - BAR_PAD * 2) / len(TABS)
        self.tab_bar.width = width
        self.tab_row.width = width - BAR_PAD * 2
        self.indicator.width = self.tab_w
        self._move_indicator()

    def _move_indicator(self):
        # صفحه راست‌به‌چپه، پس تب اول سمت راسته
        pos = len(TABS) - 1 - self.current_tab
        self.indicator.left = BAR_PAD + pos * self.tab_w

    # ---------- دکمه‌های گرد (تنظیمات و تیک) ----------
    def _round_btn(self, content, on_click, left):
        return ft.Container(
            left=left,
            top=BTN_INSET,
            width=BTN,
            height=BTN,
            border_radius=BTN / 2,
            alignment=CENTER,
            ink=True,
            on_click=self.fx_click(on_click),
            content=content,
            animate=self.fx_anim(420, ft.AnimationCurve.EASE_OUT_CUBIC),
            animate_rotation=self.fx_anim(480, ft.AnimationCurve.EASE_OUT_BACK, move=True),
            animate_scale=self.fx_anim(480, ft.AnimationCurve.EASE_OUT_BACK, move=True),
            animate_opacity=ft.Animation(250, ft.AnimationCurve.EASE_OUT),
            rotate=ft.Rotate(0, alignment=CENTER),
            scale=1,
        )

    def _build_actions(self):
        # دکمه تنظیمات (موقع باز شدن منو می‌چرخه و ضربدر می‌شه)
        self.settings_icon = ft.Icon(ft.Icons.SETTINGS_ROUNDED, size=22)
        self.settings_btn = self._round_btn(
            self.settings_icon, self.toggle_settings, BTN_INSET
        )

        # دکمه جدید، بین تنظیمات و تیک
        self.new_angle = 0.0
        self.new_icon = ft.Icon(ft.Icons.NOTE_ADD_ROUNDED, size=22)
        self.new_btn = self._round_btn(
            self.new_icon,
            self.new_note,                 # از NotesMixin
            BTN_INSET * 3 + BTN,
        )

        # دکمه‌ی اعلان‌ها (فقط تب یادآوری‌ها، هم‌ردیف دکمه‌ی تنظیمات)
        self.bell_icon = ft.Icon(ft.Icons.NOTIFICATIONS_ACTIVE_ROUNDED, size=22)
        self.bell_btn = self._round_btn(
            self.bell_icon,
            lambda e: self.page.run_task(self.open_notify_page),
            BTN_INSET * 3 + BTN,
        )
        self.bell_btn.tooltip = "اعلان‌ها"

        # دکمه تیک
        self.tick_icon = ft.Icon(ft.Icons.CHECK_ROUNDED, size=22)
        self.tick_btn = self._round_btn(
            self.tick_icon,
            self.save_current_note,
            BTN_INSET * 5 + BTN * 2,
        )
        # تیک کمی دیرتر از «جدید» می‌پره بیرون (حالت موجی)
        self.tick_btn.animate_scale = self.fx_anim(600, ft.AnimationCurve.EASE_OUT_BACK, move=True)
        self.tick_btn.animate_rotation = self.fx_anim(600, ft.AnimationCurve.EASE_OUT_BACK, move=True)

    # ---------- رنگ‌آمیزی و انیمیشن ----------
    def _paint_all(self):
        c = self.colors
        idx = self.current_tab
        fg = self.tab_fg(idx)

        # رنگ‌ها فقط وقتی تب عوض شده دوباره ست می‌شن (تا انیمیشن الکی اجرا نشه)
        if self._painted_idx != idx:
            self._painted_idx = idx
            self.indicator.gradient = self._gradient(idx)
            self.indicator.shadow = self._glow(idx)
            for i in range(len(TABS)):
                active = i == idx
                color = fg if active else c["subtext"]
                self.tab_icons[i].color = color
                self.tab_texts[i].color = color
                self.tab_icon_boxes[i].scale = 1.15 if active else 1.0

            for btn, icon in (
                (self.settings_btn, self.settings_icon),
                (self.new_btn, self.new_icon),
                (self.tick_btn, self.tick_icon),
                (self.bell_btn, self.bell_icon),
            ):
                btn.gradient = self._gradient(idx)
                btn.shadow = self._glow(idx, 14)
                icon.color = fg

            self._paint_settings()

        # چرخش تنظیمات
        self._set_rotate(self.settings_btn, self.settings_angle)

        # وقتی یه صفحه روی محتوا بازه، دکمه‌ی تنظیمات (و سایه‌ی رنگیش) کلاً مخفی می‌شه
        covered = self.trash_open or self.sheet_open
        self._set_attr(self.settings_btn, "visible", not covered)

        # دکمه‌های جدید و تیک: فقط در تب افزودن یادداشت، وقتی منو و صفحه‌های روی محتوا بسته‌ن
        show = (idx == 0 and not self.settings_open
                and not self.trash_open and not self.sheet_open)
        for btn, angle in ((self.new_btn, self.new_angle), (self.tick_btn, 0.0)):
            self._set_attr(btn, "scale", 1 if show else 0)
            self._set_attr(btn, "opacity", 1 if show else 0)
            self._set_attr(btn, "disabled", not show)
            self._set_rotate(btn, angle if show else angle - math.pi)

        # دکمه‌ی اعلان‌ها: فقط تب یادآوری‌ها
        show_bell = (idx == 2 and not self.settings_open
                     and not self.trash_open and not self.sheet_open)
        self._set_attr(self.bell_btn, "scale", 1 if show_bell else 0)
        self._set_attr(self.bell_btn, "opacity", 1 if show_bell else 0)
        self._set_attr(self.bell_btn, "disabled", not show_bell)

    # فقط اگه مقدار واقعاً عوض شده باشه ست کن
    def _set_attr(self, ctrl, name, value):
        if getattr(ctrl, name, None) != value:
            setattr(ctrl, name, value)

    def _set_rotate(self, ctrl, angle):
        old = getattr(ctrl.rotate, "angle", None)
        if old != angle:
            ctrl.rotate = ft.Rotate(angle, alignment=CENTER)

    # ---------- پیام پایین صفحه (جایگزین SnackBar) ----------
    def _build_toast(self):
        c = self.colors
        self.toast_text = ft.Text("", size=13, color="#ECEEF5")   # پیام همیشه تیره‌ست
        self.toast_action = ft.TextButton(visible=False)
        self.toast_pill = ft.Container(
            padding=ft.Padding.only(left=8, right=18, top=6, bottom=6),
            border_radius=24,
            bgcolor="#262A38",
            border=ft.Border.all(1, ft.Colors.with_opacity(0.08, self.colors["tint"])),
            shadow=ft.BoxShadow(blur_radius=20, color=ft.Colors.with_opacity(0.4, "black")),
            content=ft.Row(
                tight=True,
                spacing=4,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[self.toast_text, self.toast_action],
            ),
        )
        self.toast_layer = ft.Container(
            left=0, right=0, bottom=12,
            visible=False,
            opacity=0,
            offset=ft.Offset(0, 0.6),
            animate_opacity=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
            animate_offset=self.fx_anim(320, ft.AnimationCurve.EASE_OUT_BACK, move=True),
            content=ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[self.toast_pill]),
        )
        self._toast_token = 0

    async def _show_toast(self, msg, action=None, on_action=None, seconds=1.8):
        self._toast_token += 1
        token = self._toast_token

        self.toast_text.value = msg
        if action:
            async def clicked(e):
                self._toast_token += 1
                await self._hide_toast()
                if on_action:
                    on_action(e)
            self.toast_action.content = ft.Text(
                action, size=13, font_family=self.bold, color=self._accent_colors(self.current_tab)[1]
            )
            self.toast_action.on_click = clicked
            self.toast_action.visible = True
            self.toast_pill.padding = ft.Padding.only(left=6, right=18, top=2, bottom=2)
        else:
            self.toast_action.visible = False
            self.toast_pill.padding = ft.Padding.only(left=18, right=18, top=10, bottom=10)

        self.toast_layer.visible = True
        self.toast_layer.update()
        await asyncio.sleep(0.02)
        self.toast_layer.opacity = 1
        self.toast_layer.offset = ft.Offset(0, 0)
        self.toast_layer.update()

        await asyncio.sleep(seconds)
        if token == self._toast_token:
            await self._hide_toast()

    async def _hide_toast(self):
        token = self._toast_token
        self.toast_layer.opacity = 0
        self.toast_layer.offset = ft.Offset(0, 0.6)
        self.toast_layer.update()
        await asyncio.sleep(0.25)
        if token == self._toast_token:
            self.toast_layer.visible = False
            self.toast_layer.update()

    # ---------- عوض کردن محتوای تب ----------
    async def _swap_content(self, content):
        """انیمیشن عوض شدن تب: محو و کوچیک ← محتوای جدید با پرش"""
        self._swap_token += 1
        token = self._swap_token
        host = self.tab_host
        host.opacity = 0
        host.scale = 0.94
        host.update()
        await asyncio.sleep(0.13)
        if token != self._swap_token:
            return
        host.content = content
        host.opacity = 1
        host.scale = 1
        host.update()

    def replace_content(self, content):
        """عوض کردن محتوای تب بدون انیمیشن (مثلاً فرم خالی جدید)"""
        self.tab_host.content = content

    def switch_tab(self, idx: int):
        if idx == self.current_tab:
            return
        # چرخش چرخ‌دنده در جهت حرکت تب
        self.play_fx("tap")
        direction = 1 if idx > self.current_tab else -1
        self.settings_angle += direction * math.pi
        self.current_tab = idx
        self.flush_draft()           # هر چی نوشته شده، همین الان ذخیره بشه
        if self.trash_open:          # صفحه‌ی حذف‌شده‌ها با عوض شدن تب بسته می‌شه
            self.page.run_task(self.close_trash)
        if self.sheet_open:          # صفحه‌های تنظیمات هم همین‌طور
            self.page.run_task(self.close_sheet)

        self._move_indicator()
        self._paint_all()
        self.page.update()
        self.page.run_task(self._swap_content, self._tab_content(idx))

    # ---------- کشیدن برای عوض شدن تب ----------
    def _swipe_area(self, child):
        kw = dict(
            expand=True,
            on_horizontal_drag_start=self._swipe_start,
            on_horizontal_drag_update=self._swipe_update,
            on_horizontal_drag_end=self._swipe_end,
            content=child,
        )
        if hasattr(ft, "HitTestBehavior"):       # کل سطح (حتی جاهای خالی) کشیدن رو بگیره
            try:
                return ft.GestureDetector(
                    hit_test_behavior=ft.HitTestBehavior.TRANSLUCENT, **kw)
            except Exception:
                pass
        return ft.GestureDetector(**kw)

    @staticmethod
    def _ev_dx(e):
        """مقدار افقی حرکت از هر شکلی که رویداد داده بشه"""
        for name in ("primary_delta", "delta_x"):
            v = getattr(e, name, None)
            if isinstance(v, (int, float)):
                return float(v)
        for name in ("local_delta", "global_delta"):
            d = getattr(e, name, None)
            if d is None:
                continue
            for k in ("x", "dx"):
                v = d.get(k) if isinstance(d, dict) else getattr(d, k, None)
                if isinstance(v, (int, float)):
                    return float(v)
        return 0.0

    def _swipe_start(self, e):
        self._swipe_dx = 0.0

    def _swipe_update(self, e):
        self._swipe_dx = getattr(self, "_swipe_dx", 0.0) + self._ev_dx(e)

    def _swipe_end(self, e):
        dx = getattr(self, "_swipe_dx", 0.0)
        self._swipe_dx = 0.0
        if abs(dx) < 1:                           # اگه به‌روزرسانی‌ای نیومد، از سرعت پایانی
            for name in ("primary_velocity", "velocity_x"):
                v = getattr(e, name, None)
                if isinstance(v, (int, float)) and abs(v) > 300:
                    dx = 200.0 if v > 0 else -200.0
                    break
        if SWIPE_DEBUG:
            self.toast(f"dx = {dx:.0f}")
        if (getattr(self, "locked", False) or self.sheet_open or self.trash_open
                or self.panel_open_any()):
            return
        need = SWIPE_MIN_CONVERT if self.current_tab == 3 else SWIPE_MIN
        if abs(dx) < need:
            return
        left = dx < 0
        nxt = left == SWIPE_LEFT_IS_NEXT
        idx = self.current_tab + (1 if nxt else -1)
        if 0 <= idx < len(TABS):
            self.switch_tab(idx)

    def panel_open_any(self):
        return bool(getattr(self, "settings_open", False))

    def _on_resize(self, e):
        self._layout_tabbar()
        self.page.update()

    # ---------- محتوای تب‌ها ----------
    def _tab_content(self, idx: int):
        if idx == 0:
            return self._add_note_view()
        if idx == 1:
            return self._notes_view()          # از NotesMixin
        if idx == 2:
            return self._reminders_view()      # از RemindersMixin
        if idx == 3:
            return self._convert_view()        # از ConvertMixin
        title, icon, _, _ = TABS[idx]
        return self._placeholder(title, icon)

    def _add_note_view(self):
        c = self.colors
        s = self.text_scale()                  # از AppearanceMixin
        note = self.current_draft()            # از NotesMixin

        self.note_title = ft.TextField(
            value=self.form["title"],
            on_change=self._on_note_change,
            hint_text="عنوان",
            border=ft.InputBorder.NONE,
            text_size=22 * s,
            text_style=ft.TextStyle(font_family=self.bold, color=c["text"]),
            hint_style=ft.TextStyle(color=c["subtext"]),
        )
        self.note_body = ft.TextField(
            value=self.form["body"],
            on_change=self._on_note_change,
            hint_text="بنویس...",
            border=ft.InputBorder.NONE,
            multiline=True,
            min_lines=12,
            text_size=15 * s,
            text_style=ft.TextStyle(color=c["text"]),
            hint_style=ft.TextStyle(color=c["subtext"]),
        )
        controls = []
        if note and self.editing:
            # برچسب «در حال ویرایش»
            controls.append(
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=12, vertical=4),
                    border_radius=12,
                    gradient=self._gradient(0),
                    content=ft.Row(
                        tight=True,
                        spacing=6,
                        controls=[
                            ft.Icon(ft.Icons.EDIT_ROUNDED, size=14, color=self.tab_fg(0)),
                            ft.Text("در حال ویرایش", size=12, font_family=self.bold,
                                    color=self.tab_fg(0)),
                        ],
                    ),
                )
            )

        return ft.Container(
            key=f"add-{self.draft_id or 'new'}-{self._save_token}",
            padding=20,
            border_radius=24,
            bgcolor=c["surface"],
            content=ft.Column(
                spacing=10,
                horizontal_alignment=ft.CrossAxisAlignment.START,
                controls=controls + [
                    self.note_title,
                    ft.Divider(height=1, color=ft.Colors.with_opacity(0.08, self.colors["tint"])),
                    self.note_body,
                ],
            ),
        )

    def _placeholder(self, title, icon):
        c = self.colors
        return ft.Container(
            key=title,
            padding=ft.Padding.only(top=120),
            alignment=CENTER,
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
                controls=[
                    ft.Icon(icon, size=48, color=c["subtext"]),
                    ft.Text(title, size=16, color=c["subtext"]),
                ],
            ),
        )
