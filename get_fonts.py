"""یه بار اجراش کن تا فونت‌ها تو assets/fonts دانلود بشن (برنامه آفلاین می‌شه)
    python get_fonts.py
فونت‌های ویژه بعد از دانلود چک می‌شن که حروف فارسی (پ چ ژ گ ک ی) و رقم‌های فارسی داشته باشن.
(برای این چک: pip install fonttools — اگه نصب نباشه چک رد می‌شه)
"""
import os
import urllib.request
from urllib.parse import quote

from appearance import ALL_FONTS, VIP_FONTS, FONTS_DIR, REMOTE_NAMES

NEEDED = "\u067E\u0686\u0698\u06AF\u06A9\u06CC\u06F0\u06F1\u06F2\u06F3\u06F4\u06F5\u06F6\u06F7\u06F8\u06F9"


def supports_persian(path):
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        return True
    try:
        cmap = TTFont(path, lazy=True).getBestCmap()
        return all(ord(ch) in cmap for ch in NEEDED)
    except Exception:
        return False


os.makedirs(FONTS_DIR, exist_ok=True)
bad = []
for key, (name, reg, bold, url_dirs) in ALL_FONTS.items():
    for fname in sorted({reg, bold}):
        path = os.path.join(FONTS_DIR, fname)
        if os.path.exists(path) and os.path.getsize(path) > 1000:
            print(f"✓ {fname} (از قبل هست)")
            continue
        ok = False
        for d in url_dirs:                    # چند آدرس رو امتحان می‌کنه
            try:
                urllib.request.urlretrieve(f"{d}/{quote(REMOTE_NAMES.get(fname, fname))}", path)
                if os.path.getsize(path) > 1000:
                    ok = True
                    break
            except Exception:
                pass
        if ok and key in VIP_FONTS and not supports_persian(path):
            os.remove(path)
            print(f"✗ {fname} — حروف یا رقم فارسی نداشت، حذف شد")
            bad.append(name)
        elif ok:
            print(f"✓ {fname}")
        else:
            if os.path.exists(path):
                os.remove(path)
            print(f"✗ {fname} — دانلود نشد")
            bad.append(name)
print("تموم شد." if not bad else f"تموم شد؛ این فونت‌ها مشکل داشتن: {', '.join(sorted(set(bad)))}")
