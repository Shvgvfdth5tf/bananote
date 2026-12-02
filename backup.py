import json
import os
from datetime import date, datetime
import flet as ft

from jalali import fa, gregorian_to_jalali, pretty_date
from storage import DATA_DIR, _empty_data

BACKUP_DIR = os.path.join(DATA_DIR, "backups")
KEEP_AUTO = 7          # چند نسخه‌ی خودکار نگه داشته بشه


class BackupMixin:
    """پشتیبان‌گیری و بازیابی: فایل JSON، گوگل‌درایو (از پنجره‌ی ذخیره‌ی خود گوشی)، نسخه‌های خودکار"""

    # ---------- نسخه‌ی خودکار روزانه ----------
    def auto_backup(self, tag="auto"):
        """روزی یه بار یه نسخه تو پوشه‌ی backups؛ قدیمی‌ها پاک می‌شن"""
        try:
            os.makedirs(BACKUP_DIR, exist_ok=True)
            today = date.today().isoformat()
            name = f"{tag}-{today}.json" if tag == "auto" else \
                f"{tag}-{datetime.now().strftime('%Y-%m-%d_%H%M%S')}.json"
            path = os.path.join(BACKUP_DIR, name)
            if tag == "auto" and os.path.exists(path):
                return
            if not self.data["notes"] and not self.data["trash"]:
                return
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False)
            files = sorted(self._backup_files(), reverse=True)
            for old in files[KEEP_AUTO:]:
                os.remove(os.path.join(BACKUP_DIR, old))
        except OSError:
            pass

    def _backup_files(self):
        if not os.path.isdir(BACKUP_DIR):
            return []
        return [f for f in os.listdir(BACKUP_DIR) if f.endswith(".json")]

    # ---------- ابزار ----------
    def _backup_bytes(self):
        return json.dumps(self.data, ensure_ascii=False, indent=2).encode("utf-8")

    def _backup_name(self):
        t = date.today()
        jy, jm, jd = gregorian_to_jalali(t.year, t.month, t.day)
        return f"bananote-{jy}-{jm:02d}-{jd:02d}.json"

    def _parse_backup(self, raw):
        """متن/بایت ← دیکشنری داده، یا None اگه فایل بانانوت نیست"""
        try:
            if isinstance(raw, bytes):
                raw = raw.decode("utf-8-sig")
            loaded = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None
        if not isinstance(loaded, dict) or not isinstance(loaded.get("notes"), list):
            return None
        return loaded

    def _apply_restore(self, loaded):
        self.auto_backup(tag="before-restore")    # نسخه‌ی فعلی هم گم نشه
        self.data = _empty_data()
        self.data.update(loaded)
        self.save_data()
        # برنامه با داده‌ی جدید از نو ساخته می‌شه
        self.init_editor()
        self.apply_background(self.get_setting("background", "#0F1117"), save=False)
        self.apply_font(self.get_setting("font", "vazir"))
        self.show_menu()
        self.toast(f"بازیابی شد ✓ ({fa(len(self.data['notes']))} یادداشت)", seconds=2.5)

    # ---------- گرفتن پشتیبان ----------
    async def save_backup(self, e=None):
        self.flush_draft()
        data = self._backup_bytes()
        try:
            path = await ft.FilePicker().save_file(
                dialog_title="ذخیره‌ی پشتیبان بانانوت",
                file_name=self._backup_name(),
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["json"],
                src_bytes=data,
            )
        except Exception:
            self.toast("پنجره‌ی ذخیره باز نشد 😕")
            return
        if not path:
            return   # کاربر بی‌خیال شد
        # روی کامپیوتر خودمون فایل رو می‌نویسیم (روی گوشی خود سیستم با src_bytes می‌نویسه)
        desktop = self.page.platform in (
            ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX, ft.PagePlatform.MACOS
        )
        if desktop:
            try:
                if not path.endswith(".json"):
                    path += ".json"
                with open(path, "wb") as f:
                    f.write(data)
            except OSError:
                pass
        self.toast("پشتیبان ذخیره شد ✓")

    # ---------- بازیابی ----------
    async def pick_restore(self, e=None):
        try:
            files = await ft.FilePicker().pick_files(
                dialog_title="انتخاب فایل پشتیبان",
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["json"],
                with_data=True,
            )
        except Exception:
            self.toast("پنجره‌ی انتخاب فایل باز نشد 😕")
            return
        if not files:
            return
        f = files[0]
        raw = getattr(f, "bytes", None)
        if raw is None and getattr(f, "path", None):
            try:
                with open(f.path, "rb") as fh:
                    raw = fh.read()
            except OSError:
                raw = None
        loaded = self._parse_backup(raw) if raw is not None else None
        if not loaded:
            self.toast("این فایل پشتیبان بانانوت نیست 🤔", seconds=2.5)
            return
        await self._ask_restore(loaded)

    async def _ask_restore(self, loaded):
        n = len(loaded.get("notes", []))

        async def ok():
            self._apply_restore(loaded)

        await self._confirm(                       # از TrashMixin
            "بازیابی بشه؟",
            f"{fa(n)} یادداشت از این پشتیبان جایگزین همه‌ی یادداشت‌های فعلی می‌شه. "
            "(یه نسخه از وضعیت فعلی هم خودکار نگه داشته می‌شه)",
            ft.Icons.SETTINGS_BACKUP_RESTORE_ROUNDED,
            "آره، بازیابی کن",
            ok,
        )

    async def _restore_auto(self, name):
        try:
            with open(os.path.join(BACKUP_DIR, name), "rb") as f:
                loaded = self._parse_backup(f.read())
        except OSError:
            loaded = None
        if not loaded:
            self.toast("این نسخه خراب شده 😕")
            return
        await self._ask_restore(loaded)

    # ---------- صفحه‌ی پشتیبان‌گیری ----------
    async def open_backup_page(self):
        await self.open_sheet("پشتیبان‌گیری و بازیابی", "یادداشت‌هات رو هیچ‌وقت گم نکن",
                              self._backup_controls)

    def _backup_controls(self):
        c = self.colors
        out = [
            self.s_card([
                self.s_title("گرفتن نسخه‌ی پشتیبان",
                             f"{fa(len(self.data['notes']))} یادداشت تو یه فایل ذخیره می‌شه",
                             ft.Icons.SAVE_ALT_ROUNDED),
                self.s_button("ذخیره‌ی فایل پشتیبان", ft.Icons.DOWNLOAD_ROUNDED,
                              self.save_backup),
            ]),
            self.s_card([
                self.s_title("بازیابی از فایل", "فایل پشتیبانی که قبلاً گرفتی رو انتخاب کن",
                             ft.Icons.UPLOAD_FILE_ROUNDED),
                self.s_button("انتخاب فایل", ft.Icons.FOLDER_OPEN_ROUNDED,
                              self.pick_restore, outline=True),
            ]),
        ]

        # نسخه‌های خودکار
        files = sorted(self._backup_files(), reverse=True)
        rows = [self.s_title("نسخه‌های خودکار",
                             f"بانانوت هر روز خودش یه نسخه نگه می‌داره (تا {fa(KEEP_AUTO)} تا)",
                             ft.Icons.HISTORY_ROUNDED)]
        if not files:
            rows.append(self.s_note("هنوز نسخه‌ای ساخته نشده."))
        for name in files:
            path = os.path.join(BACKUP_DIR, name)
            try:
                when = pretty_date(datetime.fromtimestamp(os.path.getmtime(path))
                                   .isoformat(timespec="seconds"))
            except OSError:
                when = name
            label = "قبل از بازیابی" if name.startswith("before-restore") else "خودکار"
            rows.append(
                ft.Container(
                    border_radius=16,
                    padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                    bgcolor=ft.Colors.with_opacity(0.05, self.colors["tint"]),
                    ink=True,
                    on_click=lambda e, n=name: self.page.run_task(self._restore_auto, n),
                    content=ft.Row(spacing=8, controls=[
                        ft.Icon(ft.Icons.RESTORE_ROUNDED, size=18, color=c["subtext"]),
                        ft.Text(when, size=13, color=c["text"], expand=True),
                        ft.Text(label, size=11, color=c["subtext"]),
                    ]),
                )
            )
        out.append(self.s_card(rows))
        return out

    # ---------- صفحه‌ی فضای ابری ----------
    async def open_cloud_page(self):
        await self.open_sheet("فضای ابری", "گوگل‌درایو، رایگان و بدون سرور",
                              self._cloud_controls)

    def _cloud_controls(self):
        return [
            self.s_card([
                self.s_title("یادداشت‌هات فقط مال خودته",
                             "بانانوت سرور نداره و چیزی رو جایی نمی‌فرسته.",
                             ft.Icons.SHIELD_ROUNDED),
                self.s_note("برای نگه داشتن یه نسخه تو گوگل‌درایو: دکمه‌ی پایین رو بزن و "
                            "تو پنجره‌ی ذخیره‌ی گوشی، «Google Drive» رو انتخاب کن."),
                self.s_button("پشتیبان در گوگل‌درایو", ft.Icons.CLOUD_UPLOAD_ROUNDED,
                              self.save_backup),
            ]),
            self.s_card([
                self.s_title("برگردوندن از گوگل‌درایو",
                             "تو پنجره‌ی انتخاب فایل، Google Drive رو باز کن و فایل رو بزن",
                             ft.Icons.CLOUD_DOWNLOAD_ROUNDED),
                self.s_button("انتخاب از درایو", ft.Icons.FOLDER_OPEN_ROUNDED,
                              self.pick_restore, outline=True),
            ]),
            self.s_note("نکته: برای اینکه Google Drive تو این پنجره‌ها بیاد، "
                        "باید اپ Google Drive روی گوشیت نصب باشه."),
        ]
