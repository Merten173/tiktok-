"""Frames (540x960) -> 1080x1920 mit Ein-Wort-Untertiteln (gelb, schwarze Kontur), Farb-Grading, Glow, Vignette.

  python compose.py <work>   liest <work>/fr/fNNNNN.png, <work>/words.json, schreibt <work>/video.mp4 (ohne Ton)
"""
import json
import math
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
TOTAL = 74.9
work = sys.argv[1]
fonts = os.environ.get("FONTS_DIR", os.path.join(work, "..", "fonts"))
FONT = os.path.join(fonts, "Mont800.ttf")

RED = {"MILLIONAIRE", "HUSS", "NOTHING", "1962", "PARKER", "EMPTY", "COUNTDOWN", "23", "HOURS", "ADDRESS", "BRO...", "NEXT", "NOBODY"}


def captions():
    words = json.load(open(os.path.join(work, "words.json")))
    out = []
    for x in words:
        w = x["w"]
        if w.lower().startswith(("hush", "huss")):
            continue
        if w == "Mrs.":
            out.append(["MRS.", x["s"], None])
            continue
        if w == "Bro,":
            out.append(["BRO...", x["s"], None])
            continue
        w = re.sub(r"[,.!?]+$", "", w).upper()
        out.append([w, x["s"], None])
    for t0 in (23.57, 23.92, 24.27, 65.12, 65.47, 65.82):
        out.append(["HUSS", t0, t0 + 0.34])
    out.sort(key=lambda c: c[1])
    for i, c in enumerate(out):
        nxt = out[i + 1][1] if i + 1 < len(out) else TOTAL
        end = c[2] if c[2] else c[1] + 0.75
        c[2] = min(end, nxt)
    return out


CAPS = captions()
_fc = {}


def font(sz):
    if sz not in _fc:
        _fc[sz] = ImageFont.truetype(FONT, sz)
    return _fc[sz]


def draw_word(im, word, age, t):
    base = 138 if len(word) <= 7 else max(90, int(138 * 7 / len(word) * 1.25))
    if word == "HUSS":
        base = 165
    pop = 1.0 + 0.22 * max(0.0, 1 - age / 0.09)
    sz = int(base * pop)
    f = font(sz)
    col = (255, 60, 50) if word in RED else (255, 222, 0)
    l, tp, r, b = f.getbbox(word, stroke_width=int(sz * 0.11))
    tw, th = r - l, b - tp
    lay = Image.new("RGBA", (tw + 40, th + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.text((20 - l, 20 - tp), word, font=f, fill=col, stroke_width=int(sz * 0.11), stroke_fill=(0, 0, 0))
    sh = lay.split()[3].filter(ImageFilter.GaussianBlur(10))
    x = (W - lay.width) // 2
    y = int(H * 0.60) - lay.height // 2
    if word == "HUSS":
        x += int(14 * math.sin(t * 90))
        y += int(10 * math.cos(t * 77))
        lay = lay.rotate(6 * math.sin(t * 40), resample=Image.BICUBIC, expand=False)
    shadow = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    shadow.putalpha(sh.point(lambda v: int(v * 0.6)))
    im.alpha_composite(shadow, (x + 4, y + 8))
    im.alpha_composite(lay, (x, y))


yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
VIG = np.clip(1 - 0.28 * np.clip(r - 0.55, 0, None) ** 1.4, 0, 1)[..., None].astype(np.float32)
rng = np.random.default_rng(1)

n = int(round(TOTAL * FPS))
ONLY = [round(float(x) * FPS) for x in os.environ["LT_ONLY"].split(",")] if os.environ.get("LT_ONLY") else None
ff = None if ONLY else subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                       "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "14",
                       "-pix_fmt", "yuv420p", os.path.join(work, "video.mp4")], stdin=subprocess.PIPE)
last = None
for i in (ONLY or range(n)):
    t = i / FPS
    p = os.path.join(work, "fr", f"f{i:05d}.png")
    if os.path.exists(p):
        last = p
    elif last is None:
        last = sorted(f for f in os.listdir(os.path.join(work, "fr")) if f.endswith(".png"))[-1]
        last = os.path.join(work, "fr", last)
    src = Image.open(last).convert("RGB")
    a = np.asarray(src).astype(np.float32) / 255.0
    lum = a.mean(axis=2, keepdims=True)
    a = np.clip(lum + (a - lum) * 1.22, 0, 1)                     # Sättigung
    a = np.clip((a - 0.5) * 1.08 + 0.5 + 0.02, 0, 1)                # Kontrast + etwas heller
    hi = np.clip((a - 0.72) / 0.28, 0, 1)                           # Glow aus hellen Stellen
    glow = Image.fromarray((hi * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9))
    a = np.clip(a + np.asarray(glow).astype(np.float32) / 255.0 * 0.22, 0, 1)
    src = Image.fromarray((a * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    src = src.filter(ImageFilter.UnsharpMask(2, 60, 2))
    a = np.asarray(src).astype(np.float32) * VIG
    a += rng.normal(0, 1.6, (H // 4, W // 4, 1)).repeat(4, 0).repeat(4, 1)
    fade = min(1.0, (TOTAL - t) / 0.5)
    a *= max(0.0, fade)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    for w, s, e in CAPS:
        if s <= t < e:
            draw_word(im, w, t - s, t)
    if ONLY:
        im.convert("RGB").save(os.path.join(work, f"cap_{i:05d}.jpg"), quality=88)
        continue
    ff.stdin.write(im.convert("RGB").tobytes())
    if i % 300 == 0:
        print("compose", i, n, flush=True)
if ff:
    ff.stdin.close()
    ff.wait()
