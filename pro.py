import asyncio
import json
import os
import flet as ft

import pro_config as cfg
from storage import DATA_DIR

try:                                  # پل مایکت (بعداً اضافه می‌شه)
    from flet_myket import MyketService
except Exception:
    MyketService = None

# جدا از فایل یادداشت‌ها، تا با پشتیبان‌گیری و بازیابی به گوشی دیگه منتقل نشه
PRO_FILE = os.path.join(DATA_DIR, "pro.json")

FEATURES = [
    "۱۰ تم ویژه با گرادیانت، ذرات متحرک، درخشش و صدا",
    "۱۰ فونت ویژه‌ی فارسی",
    "انیمیشن‌های مخصوص دکمه‌ها و پنجره‌ها",
    "یه بار پرداخت، برای همیشه",
]

EXPLAIN = (
    "VIP رو یه بار می‌خری و برای همیشه مال خودته. خریدت به حساب «مایکت» خودت وصله، نه به برنامه.\n\n"
    "اگه برنامه رو پاک کردی یا گوشیت عوض شد، مایکت رو باز کن و با همون شماره‌ای که خریدی وارد شو. "
    "بعد تو بانانوت روی «بازیابی خرید» بزن. VIP برمی‌گرده و لازم نیست دوباره پول بدی.\n\n"
    "مایکت باید نصب باشه و اینترنت وصل باشه."
)


class ProMixin:
    """نسخه‌ی VIP: قفل تم‌ها و فونت‌ها، خرید و بازیابی"""

    # ---------- وضعیت ----------
    def is_pro(self):
        if getattr(self, "_pro", None) is None:
            self._pro = self._pro_load()
        return self._pro

    def _pro_load(self):
        try:
            with open(PRO_FILE, "r", encoding="utf-8") as f:
                return bool(json.load(f).get("pro"))
        except Exception:
            return False

    def _pro_set(self, value):
        self._pro = bool(value)
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            with open(PRO_FILE, "w", encoding="utf-8") as f:
                json.dump({"pro": self._pro, "sku": cfg.PRODUCT_ID}, f)
        except OSError:
            pass

    # ---------- ارتباط با مایکت ----------
    def _billing_ready(self):
        return cfg.TEST_MODE or (MyketService is not None and bool(cfg.RSA_KEY))

    async def _pro_service(self):
        """سرویس مایکت رو آماده می‌کنه؛ اگه نشد None"""
        self._pro_error = None
        if MyketService is None or not cfg.RSA_KEY:
            self._pro_error = "خرید داخل برنامه هنوز فعال نشده"
            return None
        svc = getattr(self, "_pro_svc", None)
        if svc is None:
            try:
                svc = MyketService()
                self.page.services.append(svc)
                self.page.update()
                await asyncio.sleep(0.4)
                res = await svc.setup(cfg.RSA_KEY) or {}
            except Exception as ex:
                self._pro_error = f"اتصال به مایکت نشد ({ex})"
                return None
            if not res.get("ok"):
                self._pro_error = "اتصال به مایکت نشد؛ مایکت نصب و اینترنت وصل باشه"
                return None
            self._pro_svc = svc
        return svc

    def pro_check_once(self):
        """هر بار برنامه باز می‌شه، خرید رو از مایکت دوباره چک می‌کنه"""
        if getattr(self, "_pro_checked", False):
            return
        self._pro_checked = True
        if cfg.TEST_MODE or MyketService is None or not cfg.RSA_KEY:
            return
        self.page.run_task(self.pro_refresh)

    async def pro_refresh(self):
        svc = await self._pro_service()
        if svc is None:
            return                      # اینترنت یا مایکت نبود: وضعیت قبلی می‌مونه
        try:
            res = await svc.owned() or {}
        except Exception:
            return
        if not res.get("ok"):
            return
        has = cfg.PRODUCT_ID in (res.get("skus") or [])
        if has and not self.is_pro():
            self._pro_set(True)
            self._rebuild_keep_sheet()
            self.toast("VIP برگشت ✨")
        elif not has and self.is_pro() and not cfg.TEST_MODE:
            self._pro_set(False)        # مثلاً خرید برگشت خورده
            self._pro_downgrade()

    def _pro_downgrade(self):
        from appearance import VIP_FONTS
        if self.vip_gradient:
            self.apply_background("#0F1117")
        if self.get_setting("font", "vazir") in VIP_FONTS:
            self.set_setting("font", "vazir")
            self.apply_font("vazir")
        self._rebuild_keep_sheet()

    # ---------- خرید و بازیابی ----------
    async def pro_buy(self, e=None):
        if self.is_pro():
            self.toast("VIP از قبل فعاله ✨")
            return
        if cfg.TEST_MODE:
            self._pro_set(True)
            self._rebuild_keep_sheet()
            self.play_fx("magic")
            self.toast("حالت آزمایشی: VIP باز شد")
            return
        svc = await self._pro_service()
        if svc is None:
            self.toast(self._pro_error or "خرید الان ممکن نیست", seconds=3.5)
            return
        try:
            res = await svc.purchase(cfg.PRODUCT_ID, timeout=180) or {}
        except Exception as ex:
            self.toast(f"خرید انجام نشد ({ex})", seconds=3.5)
            return
        if res.get("ok") and res.get("sku") == cfg.PRODUCT_ID:
            self._pro_set(True)
            self._rebuild_keep_sheet()
            self.play_fx("magic")
            self.toast("VIP فعال شد ✨ ممنون از حمایتت", seconds=3)
        else:
            self.toast(res.get("message") or "خرید انجام نشد", seconds=3.5)

    async def pro_restore(self, e=None):
        if cfg.TEST_MODE:
            self.toast("حالت آزمایشی: بازیابی کاری نمی‌کنه")
            return
        svc = await self._pro_service()
        if svc is None:
            self.toast(self._pro_error or "الان ممکن نیست", seconds=3.5)
            return
        try:
            res = await svc.owned() or {}
        except Exception as ex:
            self.toast(f"چک نشد ({ex})", seconds=3.5)
            return
        if not res.get("ok"):
            self.toast("چک نشد؛ مایکت نصب و اینترنت وصل باشه", seconds=3.5)
        elif cfg.PRODUCT_ID in (res.get("skus") or []):
            self._pro_set(True)
            self._rebuild_keep_sheet()
            self.play_fx("magic")
            self.toast("خریدت پیدا شد، VIP فعال شد ✨", seconds=3)
        else:
            self.toast("با این حساب مایکت خریدی پیدا نشد", seconds=3.5)

    # ---------- پنجره‌ی پیشنهاد (وقتی روی چیز قفل‌شده می‌زنه) ----------
    def pro_offer(self, what="این ویژگی"):
        c = self.colors
        closed = {"v": False}

        def close(e=None):
            if not closed["v"]:
                closed["v"] = True
                self.page.pop_dialog()

        async def go(e):
            close()
            await self.open_pro_page()

        if cfg.COMING_SOON:
            text = f"{what} با نسخه‌ی VIP میاد و به‌زودی فعال می‌شه."
            actions = [ft.FilledButton("باشه", on_click=close)]
        else:
            text = f"{what} فقط برای کاربرهای VIP بازه. یه بار می‌خری و برای همیشه مال خودته."
            actions = [
                ft.TextButton("بعداً", on_click=close),
                ft.FilledButton(f"دیدن VIP ({cfg.PRICE_TEXT})", on_click=go),
            ]
        dialog = ft.AlertDialog(
            bgcolor=c["surface"],
            shape=self.vip_dialog_shape(),
            title=ft.Text("مخصوص VIP ✨", font_family=self.bold, color=c["text"]),
            content=ft.Text(text, color=c["subtext"]),
            actions=actions,
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.play_fx("open")
        self.page.show_dialog(dialog)

    # ---------- صفحه‌ی «نسخه‌ی VIP» ----------
    async def open_pro_page(self):
        if cfg.COMING_SOON:
            self.toast("نسخه‌ی VIP به‌زودی میاد ✨", seconds=2.5)
            return
        await self.open_sheet("نسخه‌ی VIP", "تم‌ها و فونت‌های ویژه", self._pro_controls)

    def _pro_controls(self):
        c = self.colors
        light_c = self._gradient(self.current_tab).colors[1]
        pro = self.is_pro()
        status = self.s_card([
            ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ft.Icons.STAR_ROUNDED if pro else ft.Icons.LOCK_ROUNDED,
                            size=30, color=light_c),
                    ft.Column(spacing=2, expand=True, controls=[
                        ft.Text("VIP فعاله ✨" if pro else "هنوز VIP نگرفتی",
                                size=17, font_family=self.bold, color=c["text"]),
                        ft.Text("همه‌ی تم‌ها و فونت‌های ویژه برات بازه" if pro
                                else f"فقط {cfg.PRICE_TEXT}، یه بار برای همیشه",
                                size=12, color=c["subtext"]),
                    ]),
                ],
            ),
        ])
        items = [status]
        if not pro:
            items.append(self.s_button(f"خرید VIP — {cfg.PRICE_TEXT}", ft.Icons.STAR_ROUNDED,
                                       lambda e: self.page.run_task(self.pro_buy)))
        items.append(self.s_button("بازیابی خرید", ft.Icons.RESTORE_ROUNDED,
                                   lambda e: self.page.run_task(self.pro_restore),
                                   outline=True))
        items.append(ft.Text("چی می‌گیری؟", size=14, font_family=self.bold, color=c["text"]))
        for f in FEATURES:
            items.append(ft.Row(spacing=8, controls=[
                ft.Icon(ft.Icons.CHECK_ROUNDED, size=18, color=light_c),
                ft.Text(f, size=13, color=c["subtext"], expand=True),
            ]))
        items.append(ft.Divider(color=ft.Colors.with_opacity(0.1, c["tint"])))
        items.append(ft.Text("خریدم کجا ذخیره می‌شه؟", size=14, font_family=self.bold,
                             color=c["text"]))
        items.append(self.s_note(EXPLAIN))
        if cfg.TEST_MODE:
            items.append(self.s_note("⚠️ حالت آزمایشی روشنه (TEST_MODE)"))
        return items
