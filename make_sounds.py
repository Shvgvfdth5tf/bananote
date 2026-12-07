"""یه بار اجراش کن تا صدای تم‌های ویژه تو assets/sounds ساخته بشن (بدون نیاز به اینترنت)
    python make_sounds.py
"""
import math
import os
import struct
import wave

RATE = 22050
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "sounds")

# هر تم: (شکل موج، نت پایه به هرتز، ویبره، هارمونیک زنگی)
THEMES = {
    "vip_neon":     ("square",   660, 0.0, False),
    "vip_aurora":   ("sine",     523, 5.0, False),
    "vip_sunset":   ("triangle", 440, 0.0, False),
    "vip_cyber":    ("saw",      392, 0.0, False),
    "vip_midnight": ("sine",     330, 0.0, False),
    "vip_rose":     ("sine",     784, 0.0, True),
    "vip_ocean":    ("sine",     392, 3.0, False),
    "vip_galaxy":   ("triangle", 587, 6.0, True),
    "vip_emerald":  ("sine",     523, 0.0, True),
    "vip_ruby":     ("triangle", 349, 0.0, False),
}

# هر صدا: لیست (ضریب فرکانس، مدت به ثانیه)
SHAPES = {
    "tap":   [(1.0, 0.07)],
    "open":  [(1.0, 0.09), (1.5, 0.14)],
    "close": [(1.5, 0.09), (1.0, 0.14)],
    "magic": [(1.0, 0.11), (1.25, 0.11), (1.5, 0.11), (2.0, 0.30)],
}


def osc(wave_type, phase):
    p = phase % 1.0
    if wave_type == "square":
        return 0.6 if p < 0.5 else -0.6
    if wave_type == "saw":
        return 2 * p - 1
    if wave_type == "triangle":
        return 4 * abs(p - 0.5) - 1
    return math.sin(2 * math.pi * p)


def note(wave_type, freq, dur, vibrato, bell):
    n = int(RATE * dur)
    out = []
    for i in range(n):
        t = i / RATE
        f = freq * (1 + 0.012 * math.sin(2 * math.pi * vibrato * t)) if vibrato else freq
        s = osc(wave_type, f * t)
        if bell:
            s = 0.7 * s + 0.25 * math.sin(2 * math.pi * f * 2 * t) + 0.12 * math.sin(2 * math.pi * f * 3 * t)
        attack = min(1.0, i / (RATE * 0.005))
        decay = math.exp(-3.2 * t / dur)
        release = min(1.0, (n - i) / (RATE * 0.01))
        out.append(s * attack * decay * release)
    return out


def write_wav(path, samples):
    peak = max(abs(s) for s in samples) or 1
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(s / peak * 0.45 * 32767)) for s in samples))


os.makedirs(OUT, exist_ok=True)
count = 0
for theme, (wtype, base, vib, bell) in THEMES.items():
    for kind, notes in SHAPES.items():
        samples = []
        for mult, dur in notes:
            samples += note(wtype, base * mult, dur, vib, bell)
        write_wav(os.path.join(OUT, f"{theme}_{kind}.wav"), samples)
        count += 1
print(f"✓ {count} صدا تو {OUT} ساخته شد.")
