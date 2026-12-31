"""Testbild: Shara Bullet (Parodie) mit grauem Auge in drei Haarfarben, neben Chimaev, im 3D-Oktagon."""
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "khamzat_chimaev"))
sys.argv = sys.argv[:1] + sys.argv[1:]
import compose as K  # noqa: E402

work, out = sys.argv[1], sys.argv[2]
K.set_work(work)
HAIR = [("SHARA BULLET (PARODIE)", (70, 46, 30))]   # vom User gewählt: braun


def shara(col):
    return K.P.spec(skin=(226, 188, 156), hair="short", hair_col=col, beard="trim", beard_col=col if col[0] < 200 else (120, 84, 50),
                    top="bare", bottom="fightshorts", bottom_col=(245, 245, 245), band_col=(210, 170, 40),
                    height=1.85, build=0.92, mouth="flat", eyes="grey_r", name="shara_" + str(col[0]))


tiles = []
for label, col in HAIR:
    cam = K.Cam.orbit((0, -620, K.ZO), 1150, 0.0, 0.04, 1300)
    buf = K.sc_octa(0.5, K.KZ, shara(col), cam, dict(mouth="flat", brows="angry", gaze=(1, 0)),
                    dict(mouth="grin", brows="normal", gaze=(-1, 0)), xa=-300, xb=300)
    im = K.E.to_pil(K.grade(buf, 0.5)).convert("RGB")
    im = im.crop((0, 300, 1080, 1800))
    d = ImageDraw.Draw(im)
    f = K.font("anton", 90)
    d.text((540 - d.textlength(label, font=f) / 2, 40), label, font=f, fill=(255, 220, 40), stroke_width=6,
           stroke_fill=(0, 0, 0))
    tiles.append(im)
sheet = Image.new("RGB", (1080 * len(tiles), 1500))
for i, t in enumerate(tiles):
    sheet.paste(t, (i * 1080, 0))
sheet.save(out)
# Nahaufnahme der Augen
tiles[0].crop((560, 250, 1000, 690)).resize((460, 460)).save(out.replace(".png", "_auge.png"))
