import asyncio
import flet as ft

from menu import CENTER, BTN


class SheetMixin:
    """صفحه‌ی تمام‌صفحه‌ی عمومی برای گزینه‌های تنظیمات (مثل صفحه‌ی حذف‌شده‌ها)"""

    # ---------- ساخت ----------
    def _build_sheet(self):
        self.sheet_open = False
        self._sheet = None   # (عنوان، زیرعنوان، تابع سازنده‌ی محتوا)

        self.sheet_header = ft.Container()
        self.sheet_body = ft.Column(spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)
        self.sheet_layer = ft.Container(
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
                controls=[self.sheet_header, self.sheet_body],
            ),
        )

    # ---------- باز و بسته ----------
    async def open_sheet(self, title, sub, builder, instant=False):
        """builder: تابعی که لیست کنترل‌های محتوای صفحه رو برمی‌گردونه
        instant: بدون انیمیشن باز بشه (مثلاً بعد از ساخت دوباره‌ی صفحه)"""
        self._sheet = (title, sub, builder)
        self._fill_sheet()
        if self.sheet_open:
            self.page.update()
            return
        self.sheet_open = True
        self.sheet_layer.visible = True
        if instant:
            self.sheet_layer.opacity = 1
            self.sheet_layer.offset = ft.Offset(0, 0)
        self._paint_all()
        self.page.update()
        if instant:
            return
        await asyncio.sleep(0.02)
        self.sheet_layer.opacity = 1
        self.sheet_layer.offset = ft.Offset(0, 0)
        self.page.update()

    async def close_sheet(self, e=None):
        if not self.sheet_open:
            return
        self.sheet_open = False
        self.sheet_layer.opacity = 0
        self.sheet_layer.offset = ft.Offset(0, 0.04)
        self._paint_all()
        self.page.update()
        await asyncio.sleep(0.25)
        if not self.sheet_open:
            self.sheet_layer.visible = False
            self.page.update()

    def refresh_sheet(self, update=True):
        """دوباره ساختن محتوای صفحه‌ی باز (بدون انیمیشن)"""
        if self._sheet:
            self._fill_sheet()
            if update:
                self.page.update()

    # ---------- پر کردن ----------
    def _fill_sheet(self):
        c = self.colors
        idx = self.current_tab
        title, sub, builder = self._sheet

        back_btn = ft.Container(
            width=BTN, height=BTN,
            shape=ft.BoxShape.CIRCLE,
            alignment=CENTER,
            gradient=self._gradient(idx),
            shadow=self._glow(idx, 14),
            ink=True,
            tooltip="برگشت",
            on_click=self.close_sheet,
            content=ft.Icon(ft.Icons.ARROW_FORWARD_ROUNDED, size=22, color=self.tab_fg(idx)),
        )
        texts = [ft.Text(title, size=17, font_family=self.bold, color=c["text"])]
        if sub:
            texts.append(ft.Text(sub, size=11, color=c["subtext"]))

        self.sheet_header.content = ft.Row(
            spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[back_btn, ft.Column(spacing=0, expand=True, controls=texts)],
        )
        self.sheet_body.controls = builder()

    # ---------- ابزار ساخت محتوا (برای همه‌ی صفحه‌های تنظیمات) ----------
    def s_card(self, controls, padding=16, selected=False):
        c = self.colors
        inner = ft.Container(
            padding=padding,
            border_radius=22 if selected else 24,
            bgcolor=c["surface"],
            content=ft.Column(spacing=10, controls=controls),
        )
        if not selected:
            return inner
        # قاب گرادیانی برای گزینه‌ی انتخاب‌شده
        return ft.Container(
            border_radius=24, padding=2,
            gradient=self._gradient(self.current_tab),
            content=inner,
        )

    def s_title(self, text, sub=None, icon=None):
        c = self.colors
        idx = self.current_tab
        controls = []
        if icon:
            controls.append(
                ft.Container(
                    width=38, height=38,
                    shape=ft.BoxShape.CIRCLE,
                    alignment=CENTER,
                    gradient=self._gradient(idx),
                    content=ft.Icon(icon, size=20, color=self.tab_fg(idx)),
                )
            )
        col = [ft.Text(text, size=15, font_family=self.bold, color=c["text"])]
        if sub:
            col.append(ft.Text(sub, size=12, color=c["subtext"]))
        controls.append(ft.Column(spacing=2, expand=True, controls=col))
        return ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                      controls=controls)

    def s_button(self, text, icon, on_click, danger=False, outline=False):
        c = self.colors
        idx = 2 if danger else self.current_tab
        fg = "white" if danger else self.tab_fg(idx)
        if outline:
            return ft.Container(
                height=46,
                border_radius=23,
                alignment=CENTER,
                bgcolor=ft.Colors.with_opacity(0.07, self.colors["tint"]),
                ink=True,
                on_click=on_click,
                content=ft.Row(tight=True, spacing=8, controls=[
                    ft.Icon(icon, size=19, color=c["text"]),
                    ft.Text(text, size=14, font_family=self.bold, color=c["text"]),
                ]),
            )
        return ft.Container(
            height=46,
            border_radius=23,
            alignment=CENTER,
            gradient=self._gradient(idx),
            shadow=self._glow(idx, 10),
            ink=True,
            on_click=on_click,
            content=ft.Row(tight=True, spacing=8, controls=[
                ft.Icon(icon, size=19, color=fg),
                ft.Text(text, size=14, font_family=self.bold, color=fg),
            ]),
        )

    def s_note(self, text):
        return ft.Text(text, size=12, color=self.colors["subtext"])
