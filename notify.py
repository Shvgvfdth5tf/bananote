import os
from datetime import date, datetime, timedelta
import flet as ft

from menu import CENTER
from reminders import _when, next_date, describe_date

try:
    import flet_notifications as ftn      # افزونه‌ی رسمی Flet (فقط تو APK کار می‌کنه)
except Exception:                          # روی کامپیوتر یا اگه نصب نباشه
    ftn = None

REMINDER_TAB = 2
TEST_ID = 2_000_000_000                    # شناسه‌ی اعلان آزمایشی (از شناسه‌ی یادآوری‌ها بزرگ‌تره)
DEFAULT_HOUR = 9                           # یادآوری بدون ساعت: ۹ صبح همون روز
# چند دفعه‌ی بعدیِ یه یادآوری تکراری از قبل زمان‌بندی بشه
AHEAD = {"daily": 14, "weekly": 12, "monthly": 12, "yearly": 5}

BATTERY_TIPS = [
    ("همه‌ی گوشی‌ها", "تنظیمات ← برنامه‌ها ← بانانوت ← باتری ← «بدون محدودیت» (Unrestricted). "
                      "بانانوت رو از لیست «برنامه‌های خوابیده» هم دربیار."),
    ("شیائومی / پوکو / ردمی", "تنظیمات ← برنامه‌ها ← مدیریت برنامه‌ها ← بانانوت ← «شروع خودکار» روشن، "
                              "و صرفه‌جویی باتری روی «بدون محدودیت». تو آخرین برنامه‌های باز، "
                              "بانانوت رو قفل کن (آیکون قفل)."),
    ("سامسونگ", "تنظیمات ← برنامه‌ها ← بانانوت ← باتری ← «بدون محدودیت». "
                "تنظیمات ← مراقبت از دستگاه ← باتری ← محدودیت‌های مصرف پس‌زمینه ← "
                "«برنامه‌های خوابیده» رو چک کن."),
    ("هوآوی / آنر", "تنظیمات ← باتری ← راه‌اندازی برنامه ← بانانوت ← «مدیریت دستی» و "
                    "هر سه گزینه (راه‌اندازی خودکار، راه‌اندازی ثانویه، اجرا در پس‌زمینه) روشن."),
    ("اوپو / ریلمی / ویوو", "تنظیمات ← باتری ← بانانوت ← اجازه‌ی فعالیت در پس‌زمینه، "
                            "و «شروع خودکار» رو برای بانانوت روشن کن."),
]


def _nid(rid: str, k: int = 0) -> int:
    """شناسه‌ی عددی اعلان از روی شناسه‌ی یادآوری (k = شماره‌ی دفعه)"""
    return int(rid[:6], 16) * 100 + k


class NotifyMixin:
    """اعلان یادآوری‌ها (فقط روی گوشی)؛ روی کامپیوتر هیچ کاری نمی‌کنه و خطا هم نمی‌ده"""

    def init_notifications(self):
        self.notifier = None
        self._notify_fail = False
        on_device = bool(os.getenv("FLET_APP_STORAGE_DATA"))
        if ftn is None or not on_device:
            self._notify_why = ("پکیج اعلان نصب نشده" if ftn is None
                                else "روی کامپیوتر اجرا شده")
            return
        try:
            self.notifier = ftn.Notifications()
        except Exception as ex:
            self.notifier = None
            self._notify_why = f"{type(ex).__name__}: {str(ex)[:90]}"

    # ---------- زمان‌بندی ----------
    def _fire_times(self, r):
        """زمان‌های اعلان یه یادآوری (فقط آینده)"""
        now = datetime.now()
        at = _when(r)
        if not r.get("time"):
            at = at.replace(hour=DEFAULT_HOUR, minute=0)
        repeat = r.get("repeat", "none")
        if repeat == "none":
            return [at] if at > now else []
        out, d, guard = [], date.fromisoformat(r["date"]), 0
        while len(out) < AHEAD[repeat] and guard < 4000:
            t = datetime.combine(d, at.time())
            if t > now:
                out.append(t)
            d = next_date(d, repeat)
            guard += 1
        return out

    async def sync_notifications(self):
        """همه‌ی اعلان‌های زمان‌بندی‌شده از نو و مطابق لیست فعلی ساخته می‌شن"""
        n = self.notifier
        if not n:
            return
        try:
            # اجازه‌ی اعلان: اگه هنوز تصمیمی نگرفته باشی، همین‌جا پنجره‌ی اندروید میاد
            # (اگه قبلاً داده یا رد شده باشه، بی‌صدا رد می‌شه)
            try:
                await n.request_permissions()
            except Exception:
                pass
            await n.cancel_all_pending()
            exact = False
            try:
                exact = await n.can_schedule_exact_alarms()
            except Exception:
                pass
            mode = (ftn.AndroidScheduleMode.EXACT_ALLOW_WHILE_IDLE if exact
                    else ftn.AndroidScheduleMode.INEXACT_ALLOW_WHILE_IDLE)
            for r in self._reminders():
                if r.get("done"):
                    continue
                body = r.get("note") or "وقتشه! 🍌"
                for k, t in enumerate(self._fire_times(r)):
                    await n.schedule(
                        id=_nid(r["id"], k), when=t,
                        title=r["title"], body=body,
                        payload=r["id"], schedule_mode=mode,
                    )
            self._notify_fail = False
        except Exception as ex:
            if not self._notify_fail:       # فقط یه بار پیام بده
                self._notify_fail = True
                self._notify_report("زمان‌بندی اعلان‌ها", f"{type(ex).__name__}: {str(ex)[:90]}")

    def notify_changed(self):
        """بعد از هر تغییر تو یادآوری‌ها صدا زده می‌شه"""
        if self.notifier:
            self.page.run_task(self.sync_notifications)

    # ---------- صفحه‌ی اعلان‌ها ----------
    async def open_notify_page(self, e=None):
        await self.open_sheet("اعلان‌ها", "تا یادآوری‌هات رو به‌موقع بشنوی",
                              self._notify_controls)

    def _notify_controls(self):
        c = self.colors
        if not self.notifier:
            return [self.s_card([
                self.s_title("اعلان فقط تو برنامه‌ی نصب‌شده روی گوشی کار می‌کنه",
                             "دلیل: " + getattr(self, "_notify_why", "نامشخص"),
                             ft.Icons.PHONE_ANDROID_ROUNDED),
            ])]
        out = [
            self.s_card([
                self.s_title("اجازه‌ها", "بدون این‌ها اعلان نمیاد", ft.Icons.NOTIFICATIONS_ACTIVE_ROUNDED),
                self.s_button("اجازه‌ی نمایش اعلان", ft.Icons.NOTIFICATIONS_ROUNDED,
                              self._notify_ask_permission),
                self.s_button("اجازه‌ی زنگ دقیق (سر ساعتِ دقیق)", ft.Icons.ALARM_ON_ROUNDED,
                              self._notify_ask_exact, outline=True),
                self.s_note("اگه زنگ دقیق رو ندی، اعلان ممکنه چند دقیقه دیر بیاد."),
            ]),
            self.s_card([
                self.s_title("آزمایش", "یه اعلان ۱۰ ثانیه‌ی دیگه می‌فرسته", ft.Icons.SCIENCE_ROUNDED),
                self.s_button("اعلان آزمایشی", ft.Icons.SEND_ROUNDED, self._notify_test),
                self.s_note("بعد از زدن، برنامه رو ببند یا برو صفحه‌ی اصلی گوشی تا ببینی میاد یا نه."),
            ]),
            self.s_card(
                [self.s_title("اگه اعلان نیومد: باتری", "بعضی گوشی‌ها برنامه‌های پس‌زمینه رو می‌بندن",
                              ft.Icons.BATTERY_ALERT_ROUNDED)]
                + [ft.Column(spacing=2, controls=[
                    ft.Text(name, size=13, font_family=self.bold, color=c["text"]),
                    ft.Text(tip, size=12, color=c["subtext"]),
                ]) for name, tip in BATTERY_TIPS]
                + [self.s_button("باز کردن تنظیمات اعلان بانانوت", ft.Icons.SETTINGS_ROUNDED,
                                 self._notify_open_settings, outline=True),
                   self.s_note("اسم منوها تو هر گوشی و نسخه‌ی اندروید کمی فرق می‌کنه.")]
            ),
        ]
        return out

    async def _notify_ask_permission(self, e=None):
        err = ""
        try:
            ok = await self.notifier.request_permissions()
        except Exception as ex:
            ok, err = False, f"{type(ex).__name__}: {str(ex)[:90]}"
        if ok:
            self.toast("اجازه‌ی اعلان داده شد ✓", seconds=2.5)
        else:
            self._notify_report("اجازه‌ی اعلان", err)
        if ok:
            await self.sync_notifications()

    def _notify_report(self, what, err=""):
        """پیام خطا با دلیل واقعی، تا بشه ازش عکس گرفت"""
        self.toast(f"{what} ناموفق بود" + (f"\n{err}" if err else
                   " (احتمالاً از تنظیمات گوشی خاموشه)"), seconds=6)

    async def _notify_ask_exact(self, e=None):
        try:
            if await self.notifier.can_schedule_exact_alarms():
                self.toast("زنگ دقیق از قبل فعاله ✓")
                return
            await self.notifier.request_exact_alarm_permission()
            self.toast("تو صفحه‌ی باز شده اجازه رو روشن کن و برگرد", seconds=3)
        except Exception as ex:
            self._notify_report("زنگ دقیق", f"{type(ex).__name__}: {str(ex)[:90]}")

    async def _notify_test(self, e=None):
        try:
            if not await self.notifier.request_permissions():
                self.toast("اول اجازه‌ی اعلان رو بده")
                return
            await self.notifier.schedule(
                id=TEST_ID, when=timedelta(seconds=10),
                title="بانانوت 🍌", body="اعلان آزمایشی: همه‌چی درسته!",
            )
            self.toast("۱۰ ثانیه‌ی دیگه میاد…", seconds=2.5)
        except Exception as ex:
            self._notify_report("اعلان آزمایشی", f"{type(ex).__name__}: {str(ex)[:90]}")

    async def _notify_open_settings(self, e=None):
        try:
            await self.notifier.open_settings()
        except Exception:
            self.toast("تنظیمات باز نشد 😕")
