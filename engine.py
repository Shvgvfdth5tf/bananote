import flet as ft
from menu import MenuMixin
from settings import SettingsMixin
from storage import StorageMixin
from notes import NotesMixin
from trash import TrashMixin
from memories import MemoriesMixin
from convert import ConvertMixin
from units import UnitsMixin
from calendar_view import CalendarMixin
from sheet import SheetMixin
from appearance import AppearanceMixin, all_fonts
from backup import BackupMixin
from lock import LockMixin
from about import AboutMixin
from reminders import RemindersMixin
from notify import NotifyMixin
from pro import ProMixin

# ---------- رنگ‌ها ----------
BG = "#0F1117"
SURFACE = "#1A1D27"
TEXT = "#ECEEF5"
SUBTEXT = "#8A8FA3"
ACCENT = "#7C5CFF"
ACCENT_2 = "#3EC6FF"


class Engine(MenuMixin, SettingsMixin, StorageMixin, NotesMixin, TrashMixin, MemoriesMixin,
             ConvertMixin, UnitsMixin, CalendarMixin, SheetMixin, AppearanceMixin,
             BackupMixin, LockMixin, AboutMixin, RemindersMixin, NotifyMixin, ProMixin):
    """هسته‌ی برنامه — هر بخش جدید به شکل Mixin به این کلاس اضافه می‌شود."""

    def __init__(self, page: ft.Page):
        self.page = page
        self.colors = {
            "bg": BG,
            "surface": SURFACE,
            "text": TEXT,
            "subtext": SUBTEXT,
            "accent": ACCENT,
            "accent2": ACCENT_2,
            "tint": "white",
        }
        self.locked = False
        self.vip_gradient = None
        self.init_notifications()
        self.load_data()
        self.auto_backup()
        self.init_editor()
        self.setup_page()
        self.apply_background(self.get_setting("background", BG), save=False)

        if self.lock_enabled():
            self.show_lock()
        else:
            self.show_menu()
        self.notify_changed()

    def setup_page(self):
        p = self.page
        p.title = "بانانوت"
        p.rtl = True
        p.padding = 0
        p.spacing = 0
        p.bgcolor = self.colors["bg"]
        p.theme_mode = ft.ThemeMode.DARK

        p.window.width = 400
        p.window.height = 820
        p.window.resizable = False

        p.fonts = all_fonts()
        self.apply_font(self.get_setting("font", "vazir"))

        p.on_app_lifecycle_state_change = self.on_lifecycle

    def clear_screen(self):
        self.page.controls.clear()
        self.page.floating_action_button = None

    def toast(self, msg: str, action: str = None, on_action=None, seconds: float = 1.8):
        if self.locked:
            return
        self.page.run_task(self._show_toast, msg, action, on_action, seconds)