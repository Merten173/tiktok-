"""Test: senkrechtes 3D-Zellen-Roulette (Zellen laufen von unten nach oben) für Khamzat Chimaev.

  python reel_test.py <work> <frames> [--frames t1,t2] [--jobs N]
  python reel_test.py <work> --audio

Baut auf look3d/demo.py auf (3D-Zellen mit Gitter, Fassade, Namensschild, Lauflicht).
Neu: ein hoher Zellenturm, eine Spalte groß im Bild, Kamera fährt nach unten -> Zellen ziehen nach oben;
gelbe Nadel links und rechts; Stopps: KHABIB (NEIN!) -> ISLAM (FAST!) -> CHIMAEV; Gitter hoch, er tritt raus.
"""
import importlib.util
import math
import os
import sys
import wave
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")


def _load(name, path):
    sys.path.insert(0, os.path.dirname(path))
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp)
    sys.modules[name] = m
    sp.loader.exec_module(m)
    return m


R = _load("look3ddemo", os.path.join(ROOT, "look3d", "demo.py"))
G = _load("gymkzim", os.path.join(ROOT, "gym_chimaev_makhachev", "compose.py"))
E, BG, C, P = R.E, R.BG, R.C, R.P
from engine import W, H, clamp, lerp, seg, ease_out, ease_io, Cam  # noqa: E402

FPS = 30
font = C.font
OUT = P.OUT
YEL, RED = (255, 214, 50), (210, 30, 40)

# ------------------------------------------------------------------ Zellen-Inhalt (von oben nach unten)
_bx = {n: sp for n, sp in P.roulette_boxers()}
# Chimaev schlank (build 1.32 und 1.1 wirkten zu dick)
KZ = G.F.mma(**dict(G.KZ_BASE, build=0.95, mouth="flat"), bottom_col=(20, 20, 24), band_col=(200, 30, 30),
             name="kz_slim")
REEL = [("TYSON", _bx["TYSON"]), ("JON JONES", G.JJ), ("USYK", R.KC.USYK), ("NGANNOU", G.NG),
        ("McGREGOR", dict(G.F.MC["mma"], name="mc_mma")), ("KHABIB", G.KH_MMA), ("ISLAM", G.IM_MMA),
        ("CHIMAEV", KZ), ("OPA HEINZ", R.KC.OPA)]
NC = len(REEL)
I_KHAB, I_ISL, I_KZ = 5, 6, 7

# Zeiten (Test; später aus den Wortzeiten der Stimme)
T_SPIN0 = 0.35
T_OPA, T_COU0, T_COU, T_KH0, T_KH = 5.6, 6.7, 7.05, 7.9, 9.0
T_DOOR0, T_DOOR1, T_WALK0, T_WALK1, T_SIGN = 9.45, 9.95, 9.85, 10.95, 10.6
TOTAL = 12.6
ST1, ST2 = 0.3, 0.25                # Stempel NEIN!/FAST! so lange nach dem Stopp
SPIN_FLOORS = NC + I_KHAB           # so viele Etagen laufen bis zum ersten Stopp durch

# look3d-Modul auf diesen Ablauf umstellen
R.REEL, R.NC = REEL, NC
R.I_OPA, R.I_COU, R.I_KH = I_KHAB, I_ISL, I_KZ
R.KH = KZ


def wolf_logo(px):
    """Wolfskopf (weiß mit schwarzer Kontur) für Chimaevs Kampfhose, px breit."""
    ss = 4
    n = max(8, int(px * ss))
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(-0.85, -0.95), (-0.4, -0.4), (0.4, -0.4), (0.85, -0.95), (0.78, -0.05), (0.58, 0.32), (0.22, 0.55),
           (0.0, 0.95), (-0.22, 0.55), (-0.58, 0.32), (-0.78, -0.05)]
    q = [(n / 2 + x * n * 0.46, n / 2 + y * n * 0.46) for x, y in pts]
    d.polygon(q, fill=(232, 232, 236), outline=(10, 10, 12), width=max(2, n // 18))
    for sx in (-1, 1):                                    # Ohren innen
        d.polygon([(n / 2 + sx * n * 0.36, n / 2 - n * 0.36), (n / 2 + sx * n * 0.22, n / 2 - n * 0.2),
                   (n / 2 + sx * n * 0.33, n / 2 - n * 0.12)], fill=(150, 150, 158))
        d.line([(n / 2 + sx * n * 0.08, n / 2 + n * 0.02), (n / 2 + sx * n * 0.26, n / 2 - n * 0.06)],
               fill=(200, 20, 30), width=max(2, n // 14))   # böse Augen
    d.polygon([(n / 2 - n * 0.08, n / 2 + n * 0.32), (n / 2 + n * 0.08, n / 2 + n * 0.32), (n / 2, n / 2 + n * 0.42)],
              fill=(10, 10, 12))
    return im.resize((max(2, int(px)), max(2, int(px))), Image.LANCZOS)


_sprite0 = R.KC.sprite


def _sprite_wolf(sp, pose, h, tint=None):
    """Wie KC.sprite, aber Chimaevs Hose bekommt das Wolfssymbol."""
    v = _sprite0(sp, pose, h, tint)
    if sp.get("name") != "kz_slim":
        return v
    im, (fx_, fy_), hands = v
    k = h / P.TOP
    im = im.copy()
    logo = wolf_logo(13 * k)
    im.alpha_composite(logo, (int(fx_ - 9.5 * k * KZ["build"] - logo.width / 2), int(fy_ - 27 * k - logo.height / 2)))
    return im, (fx_, fy_), hands


R.KC.sprite = _sprite_wolf

_idle0 = BG.idle


def _idle(T, seed, **kw):
    """Beim Rauskommen nicht die Arme vor dem Bauch (wirkte dick), sondern locker an der Seite."""
    if kw.get("la") == (40, -120) and kw.get("ra") == (40, -120):
        kw["la"], kw["ra"] = (14, -14), (14, -14)
    return _idle0(T, seed, **kw)


BG.idle = _idle
BG.KC.sprite = _sprite_wolf
R.LT_CELL = dict(dir=(-1, -0.5), rim=(255, 236, 200))      # Licht schräg von vorn: Gesichter heller
R.SIGN = ("CHIMAEV", "KHAMZAT „BORZ“")
for k in ("T_SPIN0", "T_OPA", "T_COU0", "T_COU", "T_KH0", "T_KH", "T_DOOR0", "T_DOOR1", "T_WALK0", "T_WALK1",
          "T_SIGN"):
    setattr(R, k, globals()[k])
R.T_LAND = T_KH
R.T_ZOOM, R.R_END = 99.0, 99.0
CW, CH, HDR, ZF, CD, PITCH = R.CW, R.CH, R.HDR, R.ZF, R.CD, R.PITCH
FOC = 1900.0                         # groß: eine Zelle füllt die halbe Bildbreite
LAND = SPIN_FLOORS + 2               # Etage, auf der Chimaev sitzt


def reel_pos(T):
    """Etagen-Position in der Bildmitte (steigt -> Kamera fährt runter -> Zellen ziehen nach oben)."""
    P0 = SPIN_FLOORS
    if T < T_SPIN0:
        return 0.0
    if T < T_OPA:
        k = seg(T, T_SPIN0, T_OPA)
        return P0 * (1 - (1 - k) ** 2.6) if k > 0.0 else 0.0
    if T < T_COU0:
        d = T - T_OPA
        return P0 - 0.13 * math.exp(-d * 6) * math.sin(d * 18)
    if T < T_KH0:
        if T < T_COU:
            return P0 + ease_out(seg(T, T_COU0, T_COU), 3)
        d = T - T_COU
        return P0 + 1 - 0.1 * math.exp(-d * 7) * math.sin(d * 20)
    if T < T_KH:
        p = P0 + 1 + 0.42 * ease_out(seg(T, T_KH0, T_KH0 + 0.35), 2)
        if T_KH0 + 0.35 <= T < T_KH0 + 0.65:
            p += 0.02 * math.sin((T - T_KH0 - 0.35) * 30)
        return p + 0.58 * seg(T, T_KH0 + 0.65, T_KH) ** 2.4
    d = T - T_KH
    return P0 + 2 - 0.14 * math.exp(-d * 5.5) * math.sin(d * 17)


R.reel_pos = reel_pos


def set_times(**kw):
    """Zeiten (T_OPA, T_COU, ...) hier und im look3d-Modul setzen (für das fertige Video)."""
    for k, v in kw.items():
        globals()[k] = v
        setattr(R, k, v)
    R.T_LAND = globals()["T_KH"]
    R.ST_OPA, R.ST_COU = ST1, ST2


def cell_mid_y(p):
    return R.floor_y(p) - (CH + HDR) / 2 + 20


def cam_at(T):
    p = reel_pos(T)
    punch = 0.0
    for t0, s in ((T_OPA, 0.03), (T_COU, 0.025), (T_KH, 0.05)):
        if T >= t0:
            punch += s * math.exp(-(T - t0) * 6)
    sway = math.sin(T * 0.7) * 10
    y = cell_mid_y(p)
    if T < T_DOOR1:
        return Cam((sway, y, 0), 0, 0, FOC * (1 + punch))
    k = ease_io(seg(T, T_DOOR1, T_WALK1 + 0.3))
    # Kamera bleibt auf z=0 (die Tiefensortierung von look3d rechnet mit Welt-z); rauszoomen über die Brennweite
    return Cam((sway * (1 - k), lerp(y, y + 110, k), 0), 0, 0, FOC * lerp(1.0, 0.8, k) * (1 + punch))


def lights(T, t):
    """(Helligkeit, Lauflicht) für Etage t in der Mittelspalte."""
    p = reel_pos(T)
    lit = max(0.0, 1 - abs(p - t) * 1.6) if T >= T_SPIN0 else 0.0
    if T >= T_KH:
        lit = 1.0 if t == LAND else 0.0
    base = 0.55 if T < T_KH else (0.55 if t == LAND else 0.3)
    flick = 1.0 if (T * 13 + t * 3.1) % 7 > 0.4 else 0.85
    return max(0.08, (base + 0.45 * lit) * flick), lit


def render(T):
    cam = cam_at(T)
    p = reel_pos(T)
    buf = E.new_buf()
    buf[..., 3] = 1
    buf[..., :3] = np.array([12, 12, 18], np.float32) / 255
    focus = R.kh_out(T)[0] if T > T_DOOR1 else ZF + CD * 0.55
    dof = (cam.to_cam((0, cell_mid_y(LAND), focus))[2], 6.0, 7.0) if T > T_DOOR1 else None
    sc = R.new_scene(cam, dof)
    door = R.ease_in(seg(T, T_DOOR0, T_DOOR1), 1.6)
    c0 = int(math.floor(p))
    for t in range(c0 - 2, c0 + 4):
        j = t % NC
        b, lit = lights(T, t)
        R.draw_cell(sc, cam, T, j, t, 0, b, lit, door if t == LAND else 0.0)
        for col in (-1, 1):
            R.draw_cell(sc, cam, T, None, t, col, 0.2, 0.0)
        R.walkway(sc, cam, t)
    # 3D-Stempel NEIN!/FAST! vor der Zelle
    for floor_, t0, t1, word, fill, fg, rot in ((SPIN_FLOORS, T_OPA + ST1, T_COU0) + R.STAMP1,
                                               (SPIN_FLOORS + 1, T_COU + ST2, T_KH0) + R.STAMP2):
        if t0 <= T < t1 + 0.25:
            s = lerp(2.4, 1.0, ease_out(seg(T, t0, t0 + 0.14), 2)) * 0.62
            op = 1 - seg(T, t1, t1 + 0.25)
            cy = R.floor_y(floor_) - CH * 0.5
            zz = ZF - R.WALK - 30
            sc.add(zz, lambda b_, s=s, op=op, cy=cy, word=word, fill=fill, fg=fg, rot=rot, zz=zz: E.quad3d(
                b_, cam, R.stamp_tex(word, fill, fg, rot),
                [(-310 * s, cy - 150 * s, zz), (310 * s, cy - 150 * s, zz),
                 (310 * s, cy + 150 * s, zz), (-310 * s, cy + 150 * s, zz)], 0, op))
    sc.render(buf)
    wy = R.floor_y(LAND) - R.floor_y(1)
    E.confetti3d(buf, cam, R.static("kzconf", lambda: E.make_confetti(150, (0, -350 + wy, ZF - 300), 120, 1300,
                                                                       T_KH, 3)), T)
    out = E.finish(buf, int(T * 30), warm=(0.03, 0.01, -0.01), cool=(-0.01, 0.0, 0.04), bloom=0.3, thr=0.8)
    # Bewegungsunschärfe senkrecht (nur beim schnellen Drehen)
    v = abs(reel_pos(T + 1 / 60) - reel_pos(T - 1 / 60)) * 30 * PITCH * FOC / ZF / FPS
    n = int(min(v * 0.5, 90))
    if n >= 3:
        ker = np.zeros((n, 1), np.float32)
        ker[:] = 1.0 / n
        out = cv2.filter2D(out, -1, ker)
    for t0, col, amt in ((T_OPA, (1, 0.2, 0.15), 0.18), (T_COU, (1, 0.7, 0.2), 0.14), (T_KH, (1, 1, 1), 0.5)):
        if t0 <= T < t0 + 0.25:
            k = amt * (1 - seg(T, t0, t0 + 0.25))
            out = out + (np.array(col, np.float32) - out) * k
    if T_KH0 <= T < T_KH:
        k = math.sin(seg(T, T_KH0, T_KH) * math.pi) * 0.25
        out = out * (1 - k * E._VIG[..., None] * 2.5)
    return out


# ------------------------------------------------------------------ Overlays
def needle(img, T):
    """Lange gelbe Nadel links, zeigt auf die Zelle in der Bildmitte; zittert beim Durchlaufen."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    p = reel_pos(T)
    wob = 0.0
    if T_SPIN0 < T < T_KH + 0.6:
        frac = (p + 0.5) % 1.0
        wob = (frac - 0.5) * 30 * min(1.0, abs(reel_pos(T + 0.03) - p) * 20)
    cy = H / 2 + 20
    tipx = W / 2 - CW * FOC / ZF / 2 - 6
    for sx in (-1, 1):
        x0 = 0 if sx < 0 else W
        tx = tipx if sx < 0 else W - tipx
        ang = math.radians(wob * sx)
        tip = (tx, cy + (tx - x0) * math.tan(ang))
        d.polygon([(x0, cy - 30), (tip[0] - sx * 70, tip[1] - 30), tip, (tip[0] - sx * 70, tip[1] + 30), (x0, cy + 30)],
                  fill=(255, 210, 40), outline=OUT)
        d.line([(x0, cy - 12), (tip[0] - sx * 80, tip[1] - 12)], fill=(255, 244, 170), width=6)
        d.ellipse([x0 - 46, cy - 46, x0 + 46, cy + 46], fill=(40, 40, 46), outline=(255, 210, 40), width=8)
    img.alpha_composite(lay)


def banner(img, T):
    d = ImageDraw.Draw(img)
    f = font("anton", 92)
    s1, s2 = "WER IST ", "AUSGEBROCHEN?"
    tw = d.textlength(s1 + s2, font=f)
    x, y = W / 2 - tw / 2, 120
    d.rounded_rectangle([x - 30, y - 10, x + tw + 30, y + 120], radius=22, fill=(16, 16, 22))
    d.text((x, y), s1, font=f, fill=(255, 255, 255))
    d.text((x + d.textlength(s1, font=f), y), s2, font=f, fill=RED)


def name_drop(img, T):
    if T < T_KH + 0.05:
        return
    k = ease_out(seg(T, T_KH + 0.05, T_KH + 0.35), 2.5)
    lay = Image.new("RGBA", (W, 330), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([70, 20, W - 70, 310], radius=36, fill=(150, 20, 30, 240), outline=(255, 210, 60), width=12)
    R.text_c(d, W / 2, 30, "KHAMZAT", font("anton", 110), (255, 255, 255), 6)
    R.text_c(d, W / 2, 150, "CHIMAEV", font("anton", 140), YEL, 8)
    s = lerp(1.3, 1.0, k)
    lay = lay.resize((int(W * s), int(330 * s)), Image.BILINEAR)
    a = np.asarray(lay).copy()
    a[..., 3] = (a[..., 3] * k).astype(np.uint8)
    img.alpha_composite(Image.fromarray(a), (int(W / 2 - lay.width / 2), int(1580 - lay.height / 2)))


def parodie(img):
    R.parodie(img)


def frame(T):
    BG._SH.clear()
    img = E.to_pil(render(T)).convert("RGBA")
    if T < T_KH + 0.6:
        needle(img, T)
    banner(img, T)
    name_drop(img, T)
    parodie(img)
    return img.convert("RGB")


def _job(args):
    i, dst = args
    if os.path.exists(dst):
        return
    try:
        frame(i / FPS).save(dst, compress_level=1)
    except Exception:
        import traceback
        print("FEHLER", i / FPS, traceback.format_exc()[-2500:], flush=True)


def _init(work):
    C.WORK = work


def audio(work):
    sys.path.insert(0, os.path.join(ROOT, "boxer_roulette"))
    import audio as A
    KS = R._load("khsfx", os.path.join(ROOT, "khabib", "sfx.py"), os.path.join(ROOT, "khabib"))
    SR = A.SR
    n = int(TOTAL * SR)
    sfx = np.zeros(n)

    def tt(d):
        return np.arange(int(d * SR)) / SR

    def add(sig, t, g=1.0):
        i = int(t * SR)
        m = min(len(sig), n - i)
        if m > 0 and i >= 0:
            sfx[i:i + m] += sig[:m] * g

    def sweep(f0, f1, d, g=0.5):
        x = tt(d)
        ph = 2 * np.pi * np.cumsum(np.linspace(f0, f1, len(x))) / SR
        return np.sin(ph) * g * np.minimum(1, x * 8) * np.minimum(1, (d - x) * 4)

    def ding():
        x = tt(1.4)
        return sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 3) * a for f, a in ((1320, 0.4), (1980, 0.25)))
    R.ST_OPA, R.ST_COU = 0.3, 0.25
    R.reel_sfx(add, A, KS, tt, sweep, ding)
    mus = A.music(TOTAL)
    x = np.arange(n) / SR
    g = np.where((x >= T_KH0) & (x < T_KH), 0.25, 0.45) * np.minimum(1, (TOTAL - x) / 0.8)
    out = np.tanh((sfx * 0.85 + mus * g) * 0.95) * 0.85
    data = (np.stack([out, out], 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(work, "test_audio.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print("test_audio.wav")


def main():
    work = sys.argv[1]
    C.WORK = work
    if "--audio" in sys.argv:
        audio(work)
        return
    dst = sys.argv[2]
    args = sys.argv[3:]
    jobs = int(args[args.index("--jobs") + 1]) if "--jobs" in args else 4
    if "--frames" in args:
        fl = [int(round(float(x) * FPS)) for x in args[args.index("--frames") + 1].split(",")]
    else:
        fl = list(range(int(TOTAL * FPS)))
    os.makedirs(dst, exist_ok=True)
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=_init, initargs=(work,)) as p:
        p.map(_job, todo, chunksize=1)
    print(len(todo), "Frames")


if __name__ == "__main__":
    main()
