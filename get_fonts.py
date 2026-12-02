"""یه بار اجراش کن تا فونت‌ها تو assets/fonts دانلود بشن (برنامه آفلاین می‌شه)
    python get_fonts.py
"""
import os
import urllib.request

from appearance import FONTS, FONTS_DIR

os.makedirs(FONTS_DIR, exist_ok=True)
for key, (name, reg, bold, url_dirs) in FONTS.items():
    for fname in sorted({reg, bold}):
        path = os.path.join(FONTS_DIR, fname)
        if os.path.exists(path) and os.path.getsize(path) > 1000:
            print(f"✓ {fname} (از قبل هست)")
            continue
        ok = False
        for d in url_dirs:                    # چند آدرس رو امتحان می‌کنه
            try:
                urllib.request.urlretrieve(f"{d}/{fname}", path)
                if os.path.getsize(path) > 1000:
                    ok = True
                    break
            except Exception:
                pass
        if ok:
            print(f"✓ {fname}")
        else:
            if os.path.exists(path):
                os.remove(path)
            print(f"✗ {fname} — دانلود نشد")
print("تموم شد.")
