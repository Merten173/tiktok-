"""Profilbild "BOX ROULETTE": Cartoon-Boxer (frei erfunden) mit Handschuhen vor Roulette-Rad. 1080x1080."""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "knast2d"))
import hdchar as H  # noqa: E402

FONT = sys.argv[1]
OUTP = sys.argv[2]
N = 1080
img = Image.new("RGBA", (N, N), (14, 14, 20, 255))
# Strahlen-Hintergrund
d = ImageDraw.Draw(img)
for i in range(24):
    a0 = i * 15
    col = (40, 14, 18, 255) if i % 2 else (24, 10, 14, 255)
    d.pieslice([-600, -600, N + 600, N + 600], a0, a0 + 15, fill=col)
# Roulette-Rad
R = 470
wheel = Image.new("RGBA", (N, N), (0, 0, 0, 0))
dw = ImageDraw.Draw(wheel)
cx, cy = N // 2, 470
dw.ellipse([cx - R - 26, cy - R - 26, cx + R + 26, cy + R + 26], fill=(150, 104, 40, 255))
dw.ellipse([cx - R - 14, cy - R - 14, cx + R + 14, cy + R + 14], fill=(230, 180, 70, 255))
n = 18
for i in range(n):
    col = (200, 24, 30, 255) if i % 2 else (22, 22, 26, 255)
    if i == 0:
        col = (20, 150, 70, 255)
    dw.pieslice([cx - R, cy - R, cx + R, cy + R], i * 360 / n - 90, (i + 1) * 360 / n - 90, fill=col,
                outline=(230, 180, 70, 255), width=5)
f = ImageFont.truetype(FONT, 54)
for i in range(n):
    a = math.radians((i + 0.5) * 360 / n - 90)
    t = Image.new("RGBA", (90, 70), (0, 0, 0, 0))
    s = str([0, 32, 15, 19, 4, 21, 2, 25, 17, 34, 6, 27, 13, 36, 11, 30, 8, 23][i])
    ImageDraw.Draw(t).text((45 - ImageDraw.Draw(t).textlength(s, font=f) / 2, 0), s, font=f, fill=(255, 255, 255, 255))
    t = t.rotate(-math.degrees(a) - 90, expand=True, resample=Image.BICUBIC)
    rr = R - 50
    wheel.alpha_composite(t, (int(cx + math.cos(a) * rr - t.width / 2), int(cy + math.sin(a) * rr - t.height / 2)))
dw.ellipse([cx - R + 110, cy - R + 110, cx + R - 110, cy + R - 110], fill=(60, 40, 20, 255), outline=(230, 180, 70, 255), width=8)
img.alpha_composite(wheel)
# Licht hinter dem Kopf
glow = Image.new("RGBA", (N, N), (0, 0, 0, 0))
ImageDraw.Draw(glow).ellipse([cx - 300, cy - 300, cx + 300, cy + 300], fill=(255, 210, 140, 120))
img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(90)))
# Boxer
spec = dict(skin=H.SKIN["olive"], hair="buzz", hair_col=(28, 22, 20), beard="short", beard_col=(30, 24, 20),
            ears="cauli", outfit="fight", gloves=(210, 26, 32), glove_band=(245, 245, 245), shorts=(20, 20, 24),
            build=1.12, jaw=1.08, face_w=1.02, nose="wide")
fig = H.fighter(spec, 1150, expr="angry", glow=0.65, seed=3, crop_u=150, ss=2,
                arms={"L": (40, 150), "R": (40, 150)})
sh = Image.new("RGBA", (N, N), (0, 0, 0, 0))
img.alpha_composite(fig, (N // 2 - fig.width // 2, 150))
# Augen-Glühen
k = 1150 / H.H_U
ey = 150 + (H.YOFF + 44) * k
gl = Image.new("RGBA", (N, N), (0, 0, 0, 0))
dg = ImageDraw.Draw(gl)
for sx in (-1, 1):
    ex = N // 2 + sx * 10.5 * k
    dg.ellipse([ex - 48, ey - 48, ex + 48, ey + 48], fill=(255, 60, 20, 110))
img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(30)))
# Schriftzug
band = Image.new("RGBA", (N, 300), (0, 0, 0, 0))
db = ImageDraw.Draw(band)
db.rounded_rectangle([120, 40, N - 120, 270], radius=36, fill=(16, 16, 22, 240), outline=(230, 180, 70, 255), width=10)
for txt, y, col, sz in (("BOX", 40, (255, 255, 255), 118), ("ROULETTE", 140, (235, 36, 40), 118)):
    ff = ImageFont.truetype(FONT, sz)
    w = db.textlength(txt, font=ff)
    db.text((N / 2 - w / 2, y), txt, font=ff, fill=col, stroke_width=6, stroke_fill=(10, 10, 14))
band = band.rotate(-4, expand=False, resample=Image.BICUBIC)
img.alpha_composite(band, (0, 740))
# Vignette (kreisförmig, da TikTok rund zuschneidet)
v = Image.new("L", (N, N), 0)
ImageDraw.Draw(v).ellipse([-80, -80, N + 80, N + 80], fill=255)
v = v.filter(ImageFilter.GaussianBlur(120))
dark = Image.new("RGBA", (N, N), (0, 0, 0, 255))
out = Image.composite(img, dark, v).convert("RGB")
out.save(OUTP, quality=95)
# Vorschau rund
prev = Image.new("RGB", (N, N), (255, 255, 255))
m = Image.new("L", (N, N), 0)
ImageDraw.Draw(m).ellipse([0, 0, N, N], fill=255)
prev.paste(out, (0, 0), m)
prev.save(OUTP.replace(".jpg", "_rund_vorschau.jpg"), quality=90)
