import json
import os
import shutil
import uuid
from datetime import datetime, timedelta

# پوشه‌ی داده‌ی برنامه: روی گوشی Flet خودش این مسیر رو می‌ده، روی کامپیوتر کنار برنامه
DATA_DIR = os.getenv("FLET_APP_STORAGE_DATA") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "data"
)
DATA_FILE = os.path.join(DATA_DIR, "bananote.json")

TRASH_DAYS = 30   # یادداشت‌های حذف‌شده بعد از این مدت پاک می‌شن
DATA_VERSION = 1


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _empty_data():
    return {
        "version": DATA_VERSION,
        "notes": [],
        "trash": [],
        "reminders": [],
        "settings": {},
    }


class StorageMixin:
    """ذخیره و بازیابی همه‌ی داده‌ها در یک فایل JSON"""

    # ---------- خواندن و نوشتن ----------
    def load_data(self):
        os.makedirs(DATA_DIR, exist_ok=True)
        self.data = _empty_data()
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                self.data.update(loaded)
            except (json.JSONDecodeError, OSError):
                # فایل خراب شده: یه نسخه ازش نگه دار و از نو شروع کن
                shutil.copy(DATA_FILE, DATA_FILE + ".broken")
        self._purge_old_trash()

    def save_data(self):
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = DATA_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, DATA_FILE)   # نوشتن امن: فایل اصلی هیچ‌وقت نصفه نمی‌مونه

    # ---------- یادداشت‌ها ----------
    def get_notes(self):
        """یادداشت‌ها، سنجاق‌شده‌ها اول، بعد جدیدترها"""
        return sorted(
            self.data["notes"],
            key=lambda n: (n.get("pinned", False), n["updated"]),
            reverse=True,
        )

    def get_note(self, note_id):
        return next((n for n in self.data["notes"] if n["id"] == note_id), None)

    def add_note(self, title, body, save=True):
        note = {
            "id": uuid.uuid4().hex,
            "title": title.strip(),
            "body": body.strip(),
            "created": _now(),
            "updated": _now(),
            "pinned": False,
        }
        self.data["notes"].append(note)
        if save:
            self.save_data()
        return note

    def update_note(self, note_id, save=True, **fields):
        note = self.get_note(note_id)
        if not note:
            return None
        note.update(fields)
        note["updated"] = _now()
        if save:
            self.save_data()
        return note

    def remove_note(self, note_id, save=True):
        """حذف کامل بدون رفتن به سطل زباله (برای پیش‌نویس خالی)"""
        self.data["notes"] = [n for n in self.data["notes"] if n["id"] != note_id]
        if save:
            self.save_data()

    def toggle_pin(self, note_id):
        note = self.get_note(note_id)
        if note:
            note["pinned"] = not note.get("pinned", False)
            self.save_data()
        return note

    # ---------- سطل زباله ----------
    def delete_note(self, note_id):
        """انتقال به یادداشت‌های حذف‌شده"""
        note = self.get_note(note_id)
        if not note:
            return
        self.data["notes"].remove(note)
        note["deleted"] = _now()
        self.data["trash"].append(note)
        self.save_data()

    def get_trash(self):
        return sorted(self.data["trash"], key=lambda n: n["deleted"], reverse=True)

    def restore_note(self, note_id):
        note = next((n for n in self.data["trash"] if n["id"] == note_id), None)
        if not note:
            return
        self.data["trash"].remove(note)
        note.pop("deleted", None)
        self.data["notes"].append(note)
        self.save_data()

    def purge_note(self, note_id):
        """حذف همیشگی"""
        self.data["trash"] = [n for n in self.data["trash"] if n["id"] != note_id]
        self.save_data()

    def empty_trash(self):
        self.data["trash"] = []
        self.save_data()

    def _purge_old_trash(self):
        limit = datetime.now() - timedelta(days=TRASH_DAYS)
        before = len(self.data["trash"])
        self.data["trash"] = [
            n for n in self.data["trash"]
            if datetime.fromisoformat(n["deleted"]) > limit
        ]
        if len(self.data["trash"]) != before:
            self.save_data()

    # ---------- تنظیمات ----------
    def get_setting(self, key, default=None):
        return self.data["settings"].get(key, default)

    def set_setting(self, key, value, save=True):
        self.data["settings"][key] = value
        if save:
            self.save_data()

    # ---------- پشتیبان‌گیری ----------
    def export_backup(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def import_backup(self, path):
        """برمی‌گردونه True اگه موفق بود"""
        try:
            with open(path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if not isinstance(loaded, dict) or "notes" not in loaded:
                return False
        except (json.JSONDecodeError, OSError):
            return False
        self.data = _empty_data()
        self.data.update(loaded)
        self.save_data()
        return True
