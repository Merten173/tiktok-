"""Testbild: neues, aufgeräumtes Roulette als 3D-Drehbühne (ein Kämpfer vorne im Spotlight)."""
import importlib.util, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
sp_ = importlib.util.spec_from_file_location("trc", os.path.join(ROOT, "bodyguard_trymacs", "compose.py"))
TR = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(TR)
D, E, P, BG, KC, DC = TR.D, TR.E, TR.P, TR.BG, TR.KC, TR.DC
font, OUT, static, tx = TR.font, TR.OUT, TR.static, TR.tx
W, H = E.W, E.H
TR.C.WORK = "/tmp/claude-0/s/901690682482/scratchpad/d2"

ZC, R = 1900.0, 560.0
TOPU = P.spec(skin=(226, 184, 150), hair="short", hair_col=(26, 20, 16), beard="trim", beard_col=(30, 22, 18),
              top="bare", bottom="fightshorts", bottom_col=(170, 24, 30), height=1.70, build=1.05, mouth="grin",
              brows="angry" if False else "normal", name="topu5")
CONOR = P.spec(skin=(238, 204, 180), hair="short", hair_col=(120, 70, 40), beard="full", beard_col=(160, 84, 44),
               top="jacket", top_col=(36, 52, 96), bottom="pants", bottom_col=(36, 52, 96), height=1.75,
               mouth="smile", name="conor5")
FIG = [("TOPURIA", TOPU), ("OPA HEINZ", KC.OPA), ("KHABIB", BG.KH_MMA), ("CONOR", CONOR), ("DEINE MAMA", BG.MOM)]


def disc_tex():
    def mk():
        n = 1024
        im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([4, 4, n - 4, n - 4], fill=(40, 34, 48, 255), outline=(255, 200, 60, 255), width=18)
        d.ellipse([60, 60, n - 60, n - 60], outline=(90, 70, 40, 255), width=6)
        for k in range(24):
            a = k / 24 * 2 * math.pi
            x, y = n / 2 + math.cos(a) * (n / 2 - 30), n / 2 + math.sin(a) * (n / 2 - 30)
            d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(255, 230, 140, 255))
        return tx(im)
    return static("disc", mk)


def floor_tex():
    def mk():
        im = Image.new("RGBA", (512, 512), (16, 14, 22, 255))
        d = ImageDraw.Draw(im)
        for i in range(0, 512, 64):
            d.line([(i, 0), (i, 512)], fill=(26, 24, 34, 255), width=2)
            d.line([(0, i), (512, i)], fill=(26, 24, 34, 255), width=2)
        return tx(im)
    return static("fl", mk)


def plate(name, sub, blur=0.0):
    im = Image.new("RGBA", (W, 420), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([90, 40, W - 90, 380], radius=40, fill=(150, 20, 30, 255), outline=(255, 210, 60), width=12)
    f = font("anton", 72)
    s = "WER IST DEIN BODYGUARD?"
    d.text((W / 2 - d.textlength(s, font=f) / 2, 62), s, font=f, fill=(255, 255, 255))
    f2 = font("anton", 170)
    d.text((W / 2 - d.textlength(name, font=f2) / 2, 150), name, font=f2, fill=(255, 214, 50), stroke_width=8,
           stroke_fill=OUT)
    a = np.asarray(im).astype(np.float32) / 255
    if blur:
        a = E.hblur(a, int(blur), vertical=True)
    return a


def frame(rot, name, blur=0.0, landed=False):
    cam = E.Cam((0, -740, 250), 0, 0.15, 1500)
    buf = E.new_buf(); buf[..., 3] = 1
    buf[..., :3] = np.array([8, 8, 14], np.float32) / 255
    sc = D.new_scene(cam)
    DC.floor_quad(sc, cam, floor_tex(), -4000, 4000, 600, 6000)
    DC.floor_quad(sc, cam, disc_tex(), -R - 260, R + 260, ZC - R - 260, ZC + R + 260, y=-2)
    for i, (n, sp) in enumerate(FIG):
        a = rot + i / len(FIG) * 2 * math.pi
        x, z = R * math.sin(a), ZC - R * math.cos(a)
        D.actor(sc, sp, BG.idle(1.0 + i, i), (x, 0, z), name="f%d" % i, light=D.LT_WARM, shadow=0.45)
    sc.render(buf)
    # Spotlight: alles außer der Front-Position abdunkeln
    fx, fy = W / 2, 1150
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((xx - fx) / 420, (yy - fy) / 760)
    lit = 0.28 + 0.72 * np.clip(1.25 - r, 0, 1)
    buf[..., :3] *= lit[..., None]
    beam = np.clip(1 - np.abs(xx - fx) / (120 + (yy / H) * 420), 0, 1) ** 1.5 * np.clip(yy / 1500, 0, 1) * 0.16
    buf[..., :3] += beam[..., None] * np.array([1.0, 0.92, 0.75], np.float32)
    out = E.finish(buf, 3, bloom=0.35, thr=0.75)
    if blur:
        out = E.hblur(out, int(blur))
    pl = plate(name, "", blur * 0.6)
    o = out.copy(); al = pl[..., 3:4]
    o[90:510] = o[90:510] * (1 - al) + pl[..., :3] * al
    return o


if __name__ == "__main__":
    a = frame(0.35, "KHABIB", blur=28)
    b = frame(0.0, "TOPURIA", landed=True)
    im = np.concatenate([a, b], 1)
    Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).resize((1080, 960)).save(sys.argv[1])
