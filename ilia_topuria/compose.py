"""UFC-Roulette „Ausgebrochen“ – Ilia Topuria, im 3D-Look (Papiertheater-3D) mit Realismus-Pass.

  python compose.py <work> <frames> [--frames t1,t2] [--range a b] [--jobs N]
  python compose.py <work> --audio

Baut auf duell_mcgregor_pimblett/compose.py auf (dort hängen look3d-Engine, Figuren, Overlays).
Neu: Gefängnis mit Suchscheinwerfer-Roulette, Oktagon mit Käfig, Scheinwerferkegeln, Staub, Dunst,
Handylichtern; Halle, Ringermatte, Alicante-Strand; Holloway aus der Du-Sicht. Parodie.
"""
import importlib.util
import json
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
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


DM = _load("duellpaddy", os.path.join(ROOT, "duell_mcgregor_pimblett", "compose.py"))
D, E, TP, DC, BG, C, P, KB = DM.D, DM.E, DM.TP, DM.DC, DM.BG, DM.C, DM.P, DM.KB
from engine import W, H, clamp, lerp, seg, ease_out, ease_io, Cam  # noqa: E402

OUT, YEL, GRN, RED = P.OUT, DM.YEL, DM.GRN, (210, 30, 40)
FPS = 30
TOTAL = 93.6
font = C.font
actor, prop, new_scene, static = D.actor, D.prop, D.new_scene, D.static
LT_WARM = D.LT_WARM
tx, floor_quad, fit_font = DC.tx, DC.floor_quad, DM.fit_font
paste_c, stamp, counter = DM.paste_c, DM.stamp, DM.counter
_GY, _GX = np.mgrid[0:H, 0:W].astype(np.float32)

# ------------------------------------------------------------------ Figuren (Parodie)
TOPU = TP.TOPU
SKIN_T = (226, 184, 150)


def jump(sp_kw, name):
    kw = dict(top="jumpsuit", top_col=(232, 112, 30), top_col2=(232, 112, 30), bottom="pants",
              bottom_col=(232, 112, 30), shoes=(240, 240, 240), height=1.78, build=1.05, mouth="flat", name=name)
    kw.update(sp_kw)
    return P.spec(**kw)


TOPU_J = jump(dict(skin=SKIN_T, hair="short", hair_col=(26, 20, 16), beard="trim", beard_col=(30, 22, 18),
                   height=1.70, mouth="grin"), "topu_j")
CELLMATES = [
    ("NGANNOU", jump(dict(skin=(96, 62, 44), hair="buzz", hair_col=(20, 16, 14), height=1.93, build=1.2), "ng_j")),
    ("KHABIB", jump(dict(skin=(214, 168, 130), hair="buzz", hair_col=(28, 22, 18), beard="full",
                         beard_col=(34, 26, 20), build=1.1), "kh_j")),
    ("JON JONES", jump(dict(skin=(120, 80, 56), hair="buzz", hair_col=(20, 16, 14), height=1.93), "jj_j")),
    ("CONOR", jump(dict(skin=(238, 204, 180), hair="short", hair_col=(120, 70, 40), beard="full",
                        beard_col=(160, 84, 44), height=1.75), "co_j")),
    ("TOPURIA", TOPU_J),
]
HOLLO = P.spec(skin=(196, 146, 108), hair="short", hair_col=(22, 18, 16), beard="trim", beard_col=(26, 20, 18),
               top="bare", bottom="fightshorts", bottom_col=(236, 236, 236), height=1.80, build=1.0, mouth="flat",
               name="hollo")
VOLK = P.spec(skin=(232, 190, 160), hair="buzz", hair_col=(90, 60, 40), beard="trim", beard_col=(110, 70, 44),
              top="bare", bottom="fightshorts", bottom_col=(30, 60, 150), height=1.68, build=1.05, mouth="flat",
              name="volk")
OLIV = P.spec(skin=(200, 150, 112), hair="short", hair_col=(24, 18, 14), beard="trim", beard_col=(30, 22, 18),
              top="bare", bottom="fightshorts", bottom_col=(250, 196, 40), height=1.78, build=0.98, mouth="flat",
              name="oliv")
DEBUT = P.spec(skin=(200, 160, 120), hair="short", hair_col=(30, 24, 20), top="bare", bottom="fightshorts",
               bottom_col=(40, 40, 46), height=1.74, build=1.0, mouth="flat", name="debut")
BRO = P.spec(skin=SKIN_T, hair="short", hair_col=(30, 22, 18), beard="stubble", beard_col=(40, 30, 24), top="tank",
             top_col=(30, 30, 36), bottom="shorts", bottom_col=(40, 60, 120), height=1.74, build=1.0, mouth="smile",
             name="bro")
KID = P.spec(skin=SKIN_T, hair="short", hair_col=(26, 20, 16), top="tank", top_col=(200, 30, 40), bottom="shorts",
             bottom_col=(200, 30, 40), height=1.30, build=0.85, mouth="grin", name="kidtopu")
KID2 = P.spec(skin=(236, 200, 170), hair="short", hair_col=(150, 100, 50), top="tank", top_col=(30, 70, 170),
              bottom="shorts", bottom_col=(30, 70, 170), height=1.32, build=0.9, mouth="o", name="kid2")
REF = DM.REF

# ------------------------------------------------------------------ Zeitplan (Wortzeiten)
T_AUS, T_GEG, T_DU, T_BRU, T_COOK, T_NAME, T_MATA = 2.34, 4.16, 4.94, 6.42, 7.52, 9.52, 10.88
T_TEASE, T_NIE = 12.24, 15.08
T_HALLE, T_DE, T_GEO = 16.42, 18.58, 20.62
T_MATTE = 21.66
T_SPAIN, T_ALI = 24.28, 26.38
T_DEBUT, T_WINS = 28.96, 32.36
T_VOLK, T_VR2, T_VRECHTE, T_VORBEI, T_WM = 35.50, 39.78, 40.90, 41.46, 42.54
T_LIKE = 44.72
T_DRAN, T_HOLLO, T_LEG, T_NIEKO = 47.98, 49.80, 51.62, 54.40
T_ABU, T_SAGT = 55.94, 59.02
T_R1, T_TRIFF, T_R2, T_R3, T_RECHTE, T_HAKEN, T_FALL, T_ERST = 62.74, 64.58, 65.68, 68.48, 69.34, 70.30, 71.38, 72.36
T_OLI, T_KLASSE, T_OLIV, T_OKO, T_ZWEI = 75.30, 77.46, 79.08, 81.42, 82.10
T_UNG, T_END = 84.64, 86.90

SHOTS = [(0.0, "knast"), (T_BRU, "lineup"), (T_TEASE, "tease"), (T_HALLE, "halle"), (T_MATTE, "matte"),
         (T_SPAIN, "spain"), (T_DEBUT, "debut"), (T_VOLK, "volk"), (T_LIKE, "like"), (T_DRAN, "du"),
         (T_ABU, "abu"), (T_R1, "fight"), (T_OLI, "oliv"), (T_UNG, "unbeaten"), (T_END, "end")]
CHIPS = {"halle": ("HALLE (SAALE)", "1997"), "matte": ("GEORGIEN", "KINDHEIT"), "spain": ("ALICANTE", "SPANIEN"),
         "debut": ("UFC-DEBÜT", "2020"), "volk": ("ANAHEIM", "FEBRUAR 2024"), "abu": ("ABU DHABI", "OKTOBER 2024"),
         "fight": ("ABU DHABI", "DU = HOLLOWAY"), "oliv": ("LAS VEGAS", "JUNI 2025")}


def shot_at(T):
    cur = SHOTS[0]
    for s in SHOTS:
        if T >= s[0]:
            cur = s
    return cur


# ================================================================== Realismus-Pass
def beams(buf, cam, lights, T, dust=True):
    """Volumetrische Scheinwerferkegel (von oben) + schwebender Staub. lights: [(x, z, col, strength)]."""
    acc = np.zeros((H // 4, W // 4, 3), np.float32)
    gx, gy = _GX[::4, ::4], _GY[::4, ::4]
    for (x, z, col, s0) in lights:
        top, zt = cam.proj((x, -3600, z))
        bot, zb = cam.proj((x, 0, z))
        if zt < 50 or zb < 50:
            continue
        s = s0 * clamp((zb - 900) / 1400, 0.15, 1.0)
        x0, y0 = top[0], top[1]
        x1, y1 = bot[0], bot[1]
        L = max(1.0, math.hypot(x1 - x0, y1 - y0))
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        t = ((gx - x0) * ux + (gy - y0) * uy) / L
        d = np.abs((gx - x0) * uy - (gy - y0) * ux)
        wid = (0.10 + 0.9 * np.clip(t, 0, 1)) * (cam.f * 700 / zb)
        m = np.clip(1 - d / np.maximum(wid, 1), 0, 1) ** 1.6 * np.clip(t, 0, 1.0) * (t <= 1.02)
        acc += m[..., None] * (np.array(col, np.float32) / 255 * s)
        # Lichtfleck am Boden
        E.glow(buf, x1, y1, min(420, cam.f * 900 / zb), col, 0.12 * s)
    acc = cv2.resize(cv2.GaussianBlur(acc, (0, 0), 3), (W, H), interpolation=cv2.INTER_LINEAR)
    buf[..., :3] += acc * 0.22
    if dust:
        rng = np.random.default_rng(7)
        n = 260
        base = rng.uniform(0, 1, (n, 3))
        for (x, z, col, s) in lights[:3]:
            pts = np.stack([x + (base[:, 0] - 0.5) * 900 + np.sin(T * 0.3 + base[:, 1] * 9) * 40,
                            -200 - ((base[:, 1] * 3000 + T * 60) % 3000),
                            z + (base[:, 2] - 0.5) * 900], 1)
            E.dots(buf, cam, pts, 3.2, (255, 240, 220), 0.35 * s, 1.0)


def haze(buf, y0=0.25, a=0.10, col=(70, 60, 80)):
    """Leichter Dunst nach oben hin (Tiefe)."""
    k = np.clip(1 - _GY / (H * (1 - y0)), 0, 1)[..., None] ** 1.5 * a
    buf[..., :3] = buf[..., :3] * (1 - k) + np.array(col, np.float32) / 255 * k


def lens(out, flares=(), ca=1.0):
    """Chromatische Aberration am Rand + kleine Lens-Flares auf hellen Lichtern."""
    if ca > 0:
        s = 1 + 0.0025 * ca
        M1 = cv2.getRotationMatrix2D((W / 2, H / 2), 0, s)
        M2 = cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1 / s)
        r = cv2.warpAffine(out[..., 0], M1, (W, H), borderMode=cv2.BORDER_REFLECT)
        b = cv2.warpAffine(out[..., 2], M2, (W, H), borderMode=cv2.BORDER_REFLECT)
        out = np.dstack([r, out[..., 1], b])
    for (x, y, a) in flares:
        lay = np.zeros((H // 4, W // 4, 3), np.float32)
        cv2.line(lay, (int(x / 4 - 120), int(y / 4)), (int(x / 4 + 120), int(y / 4)), (1.0, 0.85, 0.7), 1)
        lay = cv2.GaussianBlur(lay, (0, 0), 1.5)
        lay = cv2.resize(lay, (W, H))
        out = out + lay * a * 0.6
        cx, cy = W / 2, H / 2
        for j, (f, r, c) in enumerate(((0.5, 40, (0.4, 0.6, 1.0)), (-0.3, 70, (1.0, 0.5, 0.3)), (-0.8, 25, (0.6, 1, 0.6)))):
            px, py = cx + (cx - x) * f, cy + (cy - y) * f
            lay = np.zeros((H // 4, W // 4, 3), np.float32)
            cv2.circle(lay, (int(px / 4), int(py / 4)), int(r / 4), c, -1)
            lay = cv2.resize(cv2.GaussianBlur(lay, (0, 0), 3), (W, H))
            out = out + lay * a * 0.10
    return np.clip(out, 0, 1)


def grade(buf, T, warm=(0.04, 0.01, -0.02), cool=(-0.02, 0.0, 0.05), bloom=0.38, sat=1.08, vig=0.55):
    out = E.finish(buf, int(T * 30), warm=warm, cool=cool, bloom=bloom, thr=0.72, vig=vig, sat=sat)
    rng = np.random.default_rng(int(T * 30) + 99)
    out = out + rng.normal(0, 0.012, (H // 2, W // 2, 1)).astype(np.float32).repeat(2, 0).repeat(2, 1)
    return np.clip(out, 0, 1)


# ================================================================== Oktagon
ZO, RO, HC = 2600.0, 2100.0, 1650.0          # Mitte z, Käfig-Radius, Käfighöhe


def canvas_tex():
    def mk():
        n = 1600
        im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        pts = [(n / 2 + math.cos(math.pi / 8 + k * math.pi / 4) * n / 2,
                n / 2 + math.sin(math.pi / 8 + k * math.pi / 4) * n / 2) for k in range(8)]
        d.polygon(pts, fill=(196, 200, 206, 255))
        pin = [(n / 2 + (x - n / 2) * 0.93, n / 2 + (y - n / 2) * 0.93) for x, y in pts]
        d.polygon(pin, outline=(60, 62, 70, 255), width=14)
        d.ellipse([n / 2 - 230, n / 2 - 230, n / 2 + 230, n / 2 + 230], fill=(170, 26, 34, 255),
                  outline=(255, 255, 255, 255), width=10)
        f = font("anton", 150)
        d.text((n / 2 - d.textlength("MMA", font=f) / 2, n / 2 - 100), "MMA", font=f, fill=(255, 255, 255, 255))
        f2 = font("anton", 70)
        for k, s in enumerate(("ABU DHABI", "EL MATADOR", "FIGHT NIGHT", "PARODIE")):
            a = k * math.pi / 2
            t = Image.new("RGBA", (600, 110), (0, 0, 0, 0))
            ImageDraw.Draw(t).text((300 - d.textlength(s, font=f2) / 2, 10), s, font=f2, fill=(150, 154, 166, 255))
            t = t.rotate(-math.degrees(a) + 90, expand=True)
            cx, cy = n / 2 + math.cos(a) * 520, n / 2 + math.sin(a) * 520
            im.alpha_composite(t, (int(cx - t.width / 2), int(cy - t.height / 2)))
        im = im.transpose(Image.FLIP_TOP_BOTTOM)
        rng = np.random.default_rng(2)
        arr = np.asarray(im).astype(np.float32)
        arr[..., :3] *= rng.uniform(0.94, 1.0, (n, n, 1))
        return E.pyramid(np.clip(arr / 255, 0, 1).astype(np.float32))
    return static("canvas", mk)


def mesh_tex():
    def mk():
        w, h = 900, 760
        a = np.zeros((h, w), np.float32)
        for i in range(-h, w, 22):
            cv2.line(a, (i, 0), (i + h, h), 1.0, 2)
            cv2.line(a, (i + h, 0), (i, h), 1.0, 2)
        a *= 0.38
        a[:, :12] = 1
        a[:, -12:] = 1
        a[:40] = 1
        t = np.zeros((h, w, 4), np.float32)
        t[..., 3] = a
        t[..., :3] = 0.07
        t[:40, :, :3] = 0.1
        return t
    return static("mesh", mk)


def crowd_tex():
    def mk():
        w, h = 4800, 1700
        im = Image.new("RGBA", (w, h), (8, 8, 14, 255))
        d = ImageDraw.Draw(im)
        rng = np.random.default_rng(9)
        for row in range(14):
            y = 300 + row * 90
            for i in range(130):
                x = i * 38 + rng.uniform(-8, 8) + (row % 2) * 19
                c = int(40 + row * 5)
                sh = [(c + 30, c, c), (c, c, c + 30), (c, c + 20, c), (c + 10, c + 10, c + 10)][int(rng.integers(0, 4))]
                d.ellipse([x - 15, y - 34, x + 15, y - 4], fill=(c + 20, c + 10, c, 255))
                d.rounded_rectangle([x - 22, y - 6, x + 22, y + 60], radius=12, fill=sh + (255,))
        d.rectangle([0, 1560, w, h], fill=(20, 20, 28, 255))
        return E.pyramid(tx(im))
    return static("crowd", mk)


_PHONES = np.random.default_rng(5).uniform(0, 1, (220, 3))


def octagon(sc, cam, T, yaw_spin=0.0, phones=True):
    """Boden, Käfig (8 Felder) und Publikum hinter dem Käfig."""
    sc.planes.append(lambda b: E.plane(b, cam, crowd_tex(), (-4800, -2600, ZO + RO + 1700), (2, 0, 0), (0, 1, 0),
                                       dof=sc.dof))
    fl = static("afl_pyr", lambda: E.pyramid(DM.arena_floor()))
    sc.planes.append(lambda b: E.plane(b, cam, fl, (-9000, 1, -4000), (36, 0, 0), (0, 0, 36), dof=sc.dof))
    csz = 2 * RO * 1.08 / 1600
    sc.planes.append(lambda b: E.plane(b, cam, canvas_tex(), (-RO * 1.08, 0, ZO - RO * 1.08), (csz, 0, 0),
                                       (0, 0, csz), dof=sc.dof))
    mt = mesh_tex()
    for k in range(8):
        a0 = math.pi / 8 + k * math.pi / 4
        a1 = a0 + math.pi / 4
        p0 = (math.cos(a0) * RO, math.sin(a0) * RO)
        p1 = (math.cos(a1) * RO, math.sin(a1) * RO)
        cs = [(p0[0], -HC, ZO + p0[1]), (p1[0], -HC, ZO + p1[1]), (p1[0], 0, ZO + p1[1]), (p0[0], 0, ZO + p0[1])]
        mid = ((p0[0] + p1[0]) / 2, -HC / 2, ZO + (p0[1] + p1[1]) / 2)
        _, zc = cam.proj(mid)
        if zc < 80:
            continue
        sc.add(zc, (lambda c: lambda b: E.quad3d(b, cam, mt, c, sc.coc(zc) if sc.dof else 0, 0.95))(cs))
    if phones:
        def ph(b):
            pts = []
            al = []
            for i, (u, v, s) in enumerate(_PHONES):
                on = math.sin(T * (1.5 + s * 3) + i) > 0.2
                if not on:
                    continue
                pts.append((-4600 + u * 9200, -2300 + v * 1200, ZO + RO + 1690))
            E.dots(b, cam, np.array(pts, np.float64), 12.0, (235, 240, 255), 1.0, 1.6)
        sc.planes.append(ph)


OCT_LIGHTS = [(-700, ZO - 300, (255, 236, 205), 1.0), (700, ZO + 300, (255, 236, 205), 1.0),
              (0, ZO + 900, (210, 225, 255), 0.7)]


def oct_cam(T, t0, target=(0, -760, ZO), d0=3400, d1=2600, yaw0=0.35, yaw1=-0.1, p0=0.12, p1=0.06, dur=5.0):
    k = ease_io(seg(T, t0, t0 + dur))
    d0, d1 = min(d0, 1900 + (d0 - 1900) * 0.25), min(d1, 1700 + (d1 - 1700) * 0.25)
    p0, p1 = 0.09, 0.07
    return Cam.orbit(target, lerp(d0, d1, k), lerp(yaw0, yaw1, k) + math.sin(T * 0.7) * 0.012, lerp(p0, p1, k), 1150)


def fighter(sc, sp, T, x, z, seed, pose=None, rot=0.0, k=1.0, name=None, yaw=0.0, squash=0.0):
    pose = pose or {}
    actor(sc, sp, BG.idle(T, seed, **pose), (x, 0.0, z), k=k, rot=rot, light=LT_WARM, name=name or sp["name"],
          shadow=0.55, yaw=yaw, follow=0.85, squash=squash)


def guard(side, T, seed=0):
    """Kampfhaltung mit leichtem Wippen. side=+1 schaut nach rechts."""
    b = math.sin(T * 6 + seed)
    return dict(ra=(110 + 8 * b, -120), la=(100 - 8 * b, -110), mouth="flat", brows="angry",
                gaze=(side, 0), bob=0.5 + 0.5 * b)


def punch_pose(side, kind, k):
    """kind 'R' = rechte Gerade, 'L' = linker Haken; k 0..1."""
    p = guard(side, 0)
    if kind == "R":
        p["ra"] = (lerp(110, 175, k), lerp(-120, -95, k))
    else:
        p["la"] = (lerp(100, 160, k), lerp(-110, -30, k))
    p["mouth"] = "teeth"
    return p


# ================================================================== Szenen
def sc_knast(T):
    """Gefängnisgang nachts: aufgebogene Gitter, Alarmlicht, Suchscheinwerfer durchs Fenster."""
    k = ease_io(seg(T, 0.0, T_BRU))
    cam = Cam.orbit((0, -1000, 2600), lerp(2900, 2000, k), lerp(-0.25, 0.12, k) + math.sin(T * 0.8) * 0.01,
                    lerp(0.02, 0.06, k), 1150)
    sc = new_scene(cam, (1500, 7.0, 7.0))
    sc.planes.append(lambda b: E.plane(b, cam, static("cwall", lambda: E.pyramid(tx(_cellwall()))),
                                       (-3000, -2600, 3600), (2, 0, 0), (0, 1, 0), dof=sc.dof))
    floor_quad(sc, cam, static("cfloor", lambda: tx(_cellfloor())), -6000, 6000, 0, 3600)
    for i, x in enumerate((-1900, -700, 500, 1700)):
        bent = i == 1
        prop(sc, static(("bars", bent), lambda b=bent: tx(_bars(b))), (300, 1300), (x, 0, 3000), scale=1.6, yaw=0.0,
             follow=0.0, zbias=-5)
    # Bettdecke als Seil aus dem offenen Fenster
    prop(sc, static("rope", lambda: tx(_rope())), (40, 0), (-700, -2350, 3450), scale=1.7, yaw=0.0, follow=0.0)
    buf = sc.render()
    # Alarm (rot, pulsierend) + Suchscheinwerfer
    al = 0.5 + 0.5 * math.sin(T * 7)
    buf[..., :3] = buf[..., :3] * (0.78 + 0.18 * al) + np.array([0.35, 0.02, 0.02], np.float32) * al * 0.22
    sx = W / 2 + math.sin(T * 1.4) * 700
    beam = np.clip(1 - np.abs(_GX - (sx + (_GY - 300) * 0.35)) / (90 + _GY * 0.12), 0, 1) ** 2 * 0.35
    buf[..., :3] += beam[..., None] * np.array([0.9, 0.95, 1.0], np.float32)
    haze(buf, 0.2, 0.12, (40, 30, 40))
    out = grade(buf, T, warm=(0.02, 0.0, -0.01), cool=(-0.02, 0.0, 0.06))
    return lens(out, [(sx, 330, 0.8)])


def _cellwall():
    w, h = 6000, 2600
    im = Image.new("RGBA", (w, h), (52, 54, 60, 255))
    d = ImageDraw.Draw(im)
    for y in range(0, h, 90):
        for x in range((y // 90 % 2) * 90, w, 180):
            d.rectangle([x, y, x + 176, y + 86], outline=(40, 42, 48, 255), width=4)
    d.rectangle([2300, 300, 2700, 800], fill=(14, 18, 30, 255), outline=(20, 20, 24, 255), width=14)
    for x in range(2340, 2700, 70):
        d.rectangle([x, 300, x + 14, 800], fill=(20, 20, 24, 255))
    d.rectangle([0, 2000, w, h], fill=(36, 38, 42, 255))
    f = font("anton", 120)
    d.text((3600, 1500), "BLOCK C", font=f, fill=(200, 190, 60, 255))
    return im


def _cellfloor():
    im = Image.new("RGBA", (512, 512), (46, 46, 50, 255))
    d = ImageDraw.Draw(im)
    for i in range(0, 512, 128):
        d.line([(i, 0), (i, 512)], fill=(38, 38, 42, 255), width=4)
        d.line([(0, i), (512, i)], fill=(38, 38, 42, 255), width=4)
    return im


def _bars(bent):
    im = Image.new("RGBA", (600, 1300), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 600, 40], fill=(70, 72, 80, 255), outline=OUT, width=5)
    d.rectangle([0, 1260, 600, 1300], fill=(70, 72, 80, 255), outline=OUT, width=5)
    for i, x in enumerate(range(40, 600, 90)):
        if bent and i in (2, 3):
            dx = -120 if i == 2 else 120
            pts = [(x, 40), (x + dx * 0.3, 400), (x + dx, 650), (x + dx * 0.3, 900), (x, 1260)]
            d.line(pts, fill=(90, 92, 100, 255), width=24, joint="curve")
            d.line(pts, fill=(140, 142, 150, 255), width=8, joint="curve")
        else:
            d.rectangle([x - 12, 40, x + 12, 1260], fill=(90, 92, 100, 255), outline=OUT, width=4)
            d.line([(x - 4, 40), (x - 4, 1260)], fill=(140, 142, 150, 255), width=5)
    return im


def _rope():
    im = Image.new("RGBA", (80, 1300), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for y in range(0, 1300, 60):
        d.ellipse([10, y, 70, y + 80], fill=(230, 230, 220, 255), outline=OUT, width=4)
    return im


def sc_lineup(T):
    """Gefängnishof nachts: fünf Ausbrecher, Suchscheinwerfer als Roulette, stoppt bei Topuria."""
    xs = [-1600, -800, 0, 800, 1600]
    zline = 2200
    # Lichtposition: läuft über die Reihe und bremst bei Index 4 (rechts außen)
    u = seg(T, T_BRU, T_NAME)
    pos = 4 + 3 * 5 * (1 - (1 - u) ** 2.4) - 15 if T < T_NAME else 4.0
    pos = pos % 5 if T < T_NAME else 4.0
    lx = lerp(xs[int(pos) % 5], xs[(int(pos) + 1) % 5], pos - int(pos)) if int(pos) < 4 else xs[4]
    k = ease_io(seg(T, T_NAME, T_NAME + 0.8))
    cam = Cam.orbit((lerp(0, xs[4], k), -950, zline), lerp(2600, 1300, k), 0.0, 0.04, 1150)
    sc = new_scene(cam, (cam.to_cam((xs[4], -900, zline))[2], 6.0, 7.0))
    sc.planes.append(lambda b: E.plane(b, cam, static("ywall", lambda: E.pyramid(tx(_yardwall()))),
                                       (-4000, -3200, 3600), (2, 0, 0), (0, 1, 0), dof=sc.dof))
    floor_quad(sc, cam, static("cfloor", lambda: tx(_cellfloor())), -8000, 8000, 0, 3600)
    for i, (n, sp) in enumerate(CELLMATES):
        lit = abs(lx - xs[i]) < 400
        pose = dict(mouth="flat", gaze=(0, -0.2))
        if i == 4 and T >= T_NAME:
            kk = ease_out(seg(T, T_NAME + 0.1, T_NAME + 0.5))
            pose = dict(mouth="grin", brows="angry", ra=(lerp(15, 150, kk), -150), la=(lerp(15, 150, kk), -150))
        fighter(sc, sp, T, xs[i], zline, 40 + i, pose, name=f"c{i}")
    buf = sc.render()
    # Dunkel bis auf den Kegel
    fx, _ = cam.proj((lx, -900, zline))
    fx = fx[0]
    r = np.abs(_GX - fx) / (380 + _GY * 0.12)
    lit = 0.32 + 0.68 * np.clip(1.2 - r, 0, 1) ** 1.2
    buf[..., :3] *= lit[..., None]
    beam = np.clip(1 - r, 0, 1) ** 2 * np.clip(1 - _GY / H, 0, 1) * 0.25
    buf[..., :3] += beam[..., None] * np.array([0.95, 0.97, 1.0], np.float32)
    beams(buf, cam, [(lx, zline, (230, 236, 255), 0.6)], T, dust=True)
    if T >= T_NAME:
        E.confetti3d(buf, cam, static("lconf", lambda: E.make_confetti(140, (xs[4], -1900, zline), 160, 1300,
                                                                          T_NAME, 3)), T)
    out = grade(buf, T, cool=(-0.02, 0.0, 0.07))
    out = lens(out, [(fx, 90, 1.0)])
    sp = abs((pos - (4 + 3 * 5 * (1 - (1 - seg(T + 0.03, T_BRU, T_NAME)) ** 2.4) - 15) % 5))
    return out


def _yardwall():
    w, h = 8000, 3200
    im = Image.new("RGBA", (w, h), (8, 10, 20, 255))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(1)
    for _ in range(300):
        x, y = rng.uniform(0, w), rng.uniform(0, 1100)
        d.point((x, y), fill=(200, 200, 220, 255))
    d.rectangle([0, 1300, w, h], fill=(60, 60, 66, 255))
    for y in range(1300, h, 90):
        d.line([(0, y), (w, y)], fill=(48, 48, 54, 255), width=4)
    for x in range(0, w, 160):
        d.line([(x, 1100), (x, 1300)], fill=(30, 30, 34, 255), width=5)
    for x in range(0, w, 40):
        d.line([(x, 1110), (x + 40, 1140)], fill=(70, 70, 76, 255), width=3)
        d.line([(x + 40, 1110), (x, 1140)], fill=(70, 70, 76, 255), width=3)
    d.rectangle([3400, 600, 3800, 1300], fill=(40, 40, 46, 255))
    d.rectangle([3300, 520, 3900, 620], fill=(50, 50, 56, 255))
    return im


def sc_octa(T, a, b, cam, pa, pb, ra=0.0, rb=0.0, xa=-520, xb=520, za=ZO, zb=ZO, ref=False, refpose=None,
            lights=None, extra=None):
    sc = new_scene(cam, (cam.to_cam((0, -900, ZO))[2], 5.0, 6.0))
    octagon(sc, cam, T)
    if a is not None:
        fighter(sc, a, T, xa, za, 11, pa, rot=ra, name="A")
    if b is not None:
        fighter(sc, b, T, xb, zb, 12, pb, rot=rb, name="B")
    if ref:
        fighter(sc, REF, T, 0, ZO + 700, 13, refpose or dict(mouth="flat", gaze=(0, 0)), name="ref")
    if extra:
        extra(sc)
    buf = sc.render()
    beams(buf, cam, lights or OCT_LIGHTS, T)
    haze(buf, 0.3, 0.10, (60, 56, 76))
    return buf


def sc_tease(T):
    cam = oct_cam(T, T_TEASE, target=(0, -950, ZO), d0=2200, d1=1500, yaw0=-0.4, yaw1=0.2, p0=0.05, p1=0.04,
                  dur=4.2)
    b = math.sin(T * 6)
    pose = dict(ra=(110 + 30 * max(0, math.sin(T * 5)), -120), la=(100, -110), mouth="flat", brows="angry",
                gaze=(0, 0))
    buf = sc_octa(T, TOPU, None, cam, pose, None, xa=0, lights=[(0, ZO, (255, 236, 205), 1.3)])
    out = grade(buf, T)
    p, _ = cam.proj((0, -3600, ZO))
    return lens(out, [(p[0], max(60, p[1]), 0.7)])


def _street_tex():
    w, h = 7000, 2600
    im = Image.new("RGBA", (w, h), (150, 190, 230, 255))
    d = ImageDraw.Draw(im)
    for y in range(0, 900, 8):
        c = int(lerp(120, 200, y / 900))
        d.rectangle([0, y, w, y + 8], fill=(c - 30, c, 240))
    rng = np.random.default_rng(4)
    x = 0
    cols = [(200, 120, 90), (230, 210, 170), (170, 80, 60), (220, 200, 200), (190, 170, 130)]
    while x < w:
        bw = int(rng.uniform(500, 800))
        top = int(rng.uniform(500, 900))
        col = cols[int(rng.integers(0, len(cols)))]
        d.rectangle([x, top, x + bw, 2300], fill=col + (255,), outline=OUT, width=6)
        d.polygon([(x - 20, top), (x + bw + 20, top), (x + bw / 2, top - 260)], fill=(110, 50, 40, 255),
                  outline=OUT)
        for wx in range(x + 60, x + bw - 100, 150):
            for wy in range(top + 80, 2050, 260):
                d.rectangle([wx, wy, wx + 90, wy + 150], fill=(70, 90, 120, 255), outline=(250, 250, 250, 255),
                            width=6)
        x += bw + 10
    d.rectangle([0, 2300, w, h], fill=(110, 110, 116, 255))
    return im


def sc_halle(T):
    k = ease_io(seg(T, T_HALLE, T_MATTE))
    cam = Cam.orbit((0, -800, 2200), lerp(2300, 1700, k), lerp(0.12, -0.12, k), 0.05, 1150)
    sc = new_scene(cam, (cam.to_cam((0, -800, 2200))[2], 5.0, 6.0))
    sc.planes.append(lambda b: E.plane(b, cam, static("street", lambda: E.pyramid(tx(_street_tex()))),
                                       (-8000, -2600, 3600), (2.3, 0, 0), (0, 1, 0), dof=sc.dof))
    pv = static("pave_pyr", lambda: E.pyramid(tx(_pave())))
    sc.planes.append(lambda b: E.plane(b, cam, pv, (-8000, 0, -2000), (32, 0, 0), (0, 0, 32), dof=sc.dof))
    prop(sc, static("ortsschild", lambda: tx(_ortsschild())), (160, 760), (-900, 0, 2500), scale=1.2, yaw=0.0,
         follow=0.4, shadow=0.3, sw=200)
    # Familie mit kleinem Ilia
    fam = [(P.spec(skin=SKIN_T, hair="short", hair_col=(30, 22, 18), beard="stubble", beard_col=(40, 30, 24),
                   top="jacket", top_col=(60, 70, 90), bottom="pants", bottom_col=(40, 40, 50), height=1.80,
                   mouth="smile", name="papa"), 0, 1.0),
           (P.spec(skin=SKIN_T, hair="long", hair_col=(40, 26, 20), top="shirt", top_col=(170, 60, 70),
                   sleeve="long", bottom="pants", bottom_col=(50, 50, 70), height=1.66, mouth="smile",
                   name="mama"), 420, 1.0),
           (KID, 210, 0.62)]
    for i, (sp, x, kk) in enumerate(fam):
        fighter(sc, sp, T, x, 2200, 60 + i, dict(mouth="smile" if i < 2 else "grin"), k=kk, name=f"fam{i}")
    buf = sc.render()
    out = grade(buf, T, warm=(0.05, 0.02, -0.02), cool=(0.0, 0.0, 0.03), bloom=0.3, vig=0.45)
    return lens(out, [], ca=0.6)


def _pave():
    im = Image.new("RGBA", (512, 512), (120, 118, 116, 255))
    d = ImageDraw.Draw(im)
    for y in range(0, 512, 64):
        for x in range((y // 64 % 2) * 32, 512, 64):
            d.rectangle([x, y, x + 62, y + 62], outline=(96, 94, 92, 255), width=3)
    return im


def _ortsschild():
    im = Image.new("RGBA", (320, 760), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([150, 200, 170, 760], fill=(160, 160, 166, 255), outline=OUT, width=4)
    d.rounded_rectangle([0, 0, 320, 240], radius=18, fill=(250, 210, 40, 255), outline=OUT, width=8)
    d.rounded_rectangle([12, 12, 308, 228], radius=12, outline=(20, 20, 20, 255), width=6)
    f = font("anton", 92)
    d.text((160 - d.textlength("HALLE", font=f) / 2, 20), "HALLE", font=f, fill=(20, 20, 20, 255))
    f2 = font("anton", 54)
    d.text((160 - d.textlength("(SAALE)", font=f2) / 2, 140), "(SAALE)", font=f2, fill=(20, 20, 20, 255))
    return im


def flag_geo():
    def mk():
        im = Image.new("RGBA", (600, 400), (255, 255, 255, 255))
        d = ImageDraw.Draw(im)
        d.rectangle([255, 0, 345, 400], fill=(220, 30, 40, 255))
        d.rectangle([0, 155, 600, 245], fill=(220, 30, 40, 255))
        for cx, cy in ((128, 78), (472, 78), (128, 322), (472, 322)):
            d.rectangle([cx - 12, cy - 45, cx + 12, cy + 45], fill=(220, 30, 40, 255))
            d.rectangle([cx - 45, cy - 12, cx + 45, cy + 12], fill=(220, 30, 40, 255))
        d.rectangle([0, 0, 599, 399], outline=OUT, width=8)
        return im
    return static("geo", mk)


def sc_matte(T):
    k = ease_io(seg(T, T_MATTE, T_SPAIN))
    cam = Cam.orbit((0, -450, 2200), lerp(1150, 950, k), lerp(-0.3, 0.25, k), 0.12, 1150)
    sc = new_scene(cam, (cam.to_cam((0, -500, 2200))[2], 6.0, 7.0))
    sc.planes.append(lambda b: E.plane(b, cam, static("gymw", lambda: E.pyramid(tx(_gymwall()))),
                                       (-3000, -2400, 3300), (1, 0, 0), (0, 1, 0), dof=sc.dof))
    floor_quad(sc, cam, static("wood", lambda: tx(_wood())), -5000, 5000, 0, 3300)
    floor_quad(sc, cam, DM.mat_tex(), -1100, 1100, 1300, 3100, y=-2)
    ph = (T - T_MATTE)
    grab = ease_io(clamp((math.sin(ph * 2.2) + 1) / 2, 0, 1))
    fighter(sc, KID, T, lerp(-260, -150, grab), 2200, 71, dict(ra=(120, -60), la=(120, -60), mouth="teeth",
                                                               brows="angry", gaze=(1, 0)), k=0.62, rot=lerp(0, 18, grab))
    fighter(sc, KID2, T, lerp(260, 170, grab), 2200, 72, dict(ra=(120, -60), la=(120, -60), mouth="o",
                                                              gaze=(-1, 0)), k=0.62, rot=lerp(0, -12, grab))
    buf = sc.render()
    beams(buf, cam, [(0, 2200, (255, 240, 210), 0.7)], T)
    out = grade(buf, T, warm=(0.05, 0.02, -0.02))
    return lens(out, [])


def _gymwall():
    im = Image.new("RGBA", (6000, 2400), (120, 110, 100, 255))
    d = ImageDraw.Draw(im)
    for x in range(0, 6000, 300):
        d.rectangle([x, 300, x + 200, 900], fill=(170, 200, 230, 255), outline=(60, 60, 60, 255), width=10)
    d.rectangle([0, 1700, 6000, 2400], fill=(90, 80, 70, 255))
    f = font("anton", 160)
    d.text((2300, 1100), "ჭიდაობა", font=font("anton", 10), fill=(0, 0, 0, 0))
    d.text((2200, 1150), "RINGEN", font=f, fill=(200, 40, 40, 255))
    return im


def _wood():
    im = Image.new("RGBA", (512, 512), (150, 110, 70, 255))
    d = ImageDraw.Draw(im)
    for y in range(0, 512, 40):
        d.line([(0, y), (512, y)], fill=(120, 86, 54, 255), width=3)
    return im


def sc_spain(T):
    k = ease_io(seg(T, T_SPAIN, T_DEBUT))
    cam = Cam.orbit((0, -900, 2300), lerp(2400, 1700, k), lerp(-0.35, 0.15, k), 0.04, 1150)
    sc = new_scene(cam, (cam.to_cam((0, -900, 2300))[2], 5.0, 6.0))

    def skyfn(b):
        E.sky(b, cam, (60, 80, 160), (255, 150, 80))
    sc.planes.append(skyfn)
    sc.planes.append(lambda b: E.quad3d(b, cam, static("sea", lambda: tx(_sea())), [(-20000, 0, 30000),
                                                                                   (20000, 0, 30000),
                                                                                   (20000, 0, 3600),
                                                                                   (-20000, 0, 3600)], 0))
    floor_quad(sc, cam, static("sand", lambda: tx(_sand())), -8000, 8000, 0, 3600)
    for i, (x, z) in enumerate(((-1700, 2900), (1500, 3200), (-2600, 1800))):
        prop(sc, static("palm", lambda: tx(_palm())), (300, 1500), (x, 0, z), scale=1.8 - i * 0.2, yaw=0.0,
             follow=0.3, shadow=0.25, sw=300)
    prop(sc, static("alisign", lambda: tx(_alisign())), (300, 520), (1100, 0, 1900), scale=1.1, yaw=-0.2, follow=0.3,
         shadow=0.3)
    ph = (T * 3) % 1
    fighter(sc, TP.TOPU, T, -330, 2300, 81, punch_pose(1, "R" if ph < 0.5 else "L", math.sin(ph * math.pi)),
            name="ti")
    fighter(sc, BRO, T, 330, 2300, 82, dict(ra=(130, -150), la=(130, -150), mouth="smile", gaze=(-1, 0)), name="br")
    buf = sc.render()
    sun, _ = cam.proj((-3000, -1200, 30000))
    E.glow(buf, sun[0], sun[1], 260, (255, 180, 100), 0.9)
    out = grade(buf, T, warm=(0.07, 0.03, -0.03), cool=(0.0, 0.0, 0.02), bloom=0.45, vig=0.45)
    return lens(out, [(sun[0], sun[1], 1.0)])


def _sea():
    im = Image.new("RGBA", (256, 256), (40, 90, 140, 255))
    d = ImageDraw.Draw(im)
    for y in range(0, 256, 16):
        d.line([(0, y), (256, y)], fill=(70, 120, 160, 255), width=2)
    return im


def _sand():
    im = Image.new("RGBA", (512, 512), (226, 196, 150, 255))
    rng = np.random.default_rng(3)
    a = np.asarray(im).astype(np.float32)
    a[..., :3] *= rng.uniform(0.92, 1.03, (512, 512, 1))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def _palm():
    im = Image.new("RGBA", (600, 1500), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(300 + math.sin(t / 10) * 60, 1500 - t * 120) for t in range(11)]
    d.line(pts, fill=(110, 80, 50, 255), width=46)
    tx_, ty = pts[-1]
    for a in range(0, 360, 40):
        ex = tx_ + math.cos(math.radians(a)) * 290
        ey = ty + math.sin(math.radians(a)) * 120 + 60
        d.line([(tx_, ty), ((tx_ + ex) / 2, ty - 60), (ex, ey)], fill=(40, 110, 50, 255), width=28, joint="curve")
    return im


def _alisign():
    im = Image.new("RGBA", (600, 520), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([280, 180, 320, 520], fill=(90, 70, 50, 255))
    d.rounded_rectangle([0, 0, 600, 200], radius=24, fill=(250, 240, 220, 255), outline=OUT, width=8)
    f = font("anton", 120)
    d.text((300 - d.textlength("ALICANTE", font=f) / 2, 20), "ALICANTE", font=f, fill=(200, 40, 40, 255))
    return im


def fight_pose_time(T, t0, side, seed):
    """Kampf-Animation: wippen, ab und zu ein Schlag."""
    ph = ((T - t0) * 1.3 + seed * 0.37) % 1
    if ph < 0.18:
        return punch_pose(side, "R" if seed % 2 else "L", math.sin(ph / 0.18 * math.pi))
    return guard(side, T, seed)


def sc_debut(T):
    cam = oct_cam(T, T_DEBUT, d0=3200, d1=2500, yaw0=0.4, yaw1=-0.2, dur=6.5)
    won = T >= T_WINS - 0.5
    if not won:
        pa, pb = fight_pose_time(T, T_DEBUT, 1, 1), fight_pose_time(T, T_DEBUT, -1, 2)
        rb = 0
        refp = None
    else:
        kk = ease_out(seg(T, T_WINS - 0.5, T_WINS))
        pa = dict(ra=(lerp(110, 170, kk), -170), la=(100, -110), mouth="grin", gaze=(0, 0))
        pb = dict(mouth="sad", brows="sad", gaze=(0, 0.3), ra=(20, -20), la=(20, -20))
        refp = dict(la=(lerp(20, 170, kk), -170), mouth="flat", gaze=(-1, 0))
    return grade(sc_octa(T, TOPU, DEBUT, cam, pa, pb, ref=won, refpose=refp), T)


def sc_volk(T):
    if T < T_VRECHTE - 0.2:
        cam = oct_cam(T, T_VOLK, d0=3000, d1=2300, yaw0=-0.3, yaw1=0.15, dur=5.0)
        pa, pb = fight_pose_time(T, T_VOLK, 1, 3), fight_pose_time(T, T_VOLK, -1, 4)
        return grade(sc_octa(T, TOPU, VOLK, cam, pa, pb), T)
    # Die Rechte: Kamera nah, Zeitlupe
    tt = T_VRECHTE - 0.2 + (T - (T_VRECHTE - 0.2)) * (0.35 if T < T_VORBEI + 0.4 else 1.0)
    k = ease_io(seg(T, T_VRECHTE - 0.2, T_VRECHTE + 0.3))
    cam = Cam.orbit((lerp(0, 300, k), -800, ZO), lerp(1900, 1550, k), lerp(0.15, 0.4, k), 0.07, 1150)
    hit = ease_out(seg(T, T_VRECHTE, T_VRECHTE + 0.25))
    fall = ease_io(seg(T, T_VORBEI, T_VORBEI + 0.7))
    pa = punch_pose(1, "R", hit if T < T_VORBEI else 1 - fall * 0.8)
    pb = dict(mouth="o", brows="sad", gaze=(0, -0.4), ra=(lerp(110, 60, hit), -60), la=(lerp(100, 40, hit), -40))
    if T >= T_WM:
        kk = ease_out(seg(T, T_WM, T_WM + 0.4))
        pa = dict(ra=(lerp(30, 170, kk), -170), la=(lerp(30, 170, kk), -170), mouth="grin", gaze=(0, 0))
    buf = sc_octa(tt, TOPU, VOLK, cam, pa, pb, rb=lerp(0, 82, fall), xb=lerp(520, 760, fall),
                  extra=(lambda sc: _belt_prop(sc, T)) if T >= T_WM else None)
    if T_VRECHTE <= T < T_VRECHTE + 0.2:
        buf[..., :3] += 0.4 * (1 - seg(T, T_VRECHTE, T_VRECHTE + 0.2))
    out = grade(buf, T)
    if T < T_VORBEI + 0.4:
        out = E.zoom_blur(out, 0.12 * (1 - seg(T, T_VRECHTE, T_VORBEI + 0.4)))
    return out


def _belt_prop(sc, T):
    hp = sc.hands.get("A", {}).get("R")
    if hp is None:
        return
    prop(sc, KB.belt_tex(), (KB.belt_tex().shape[1] / 2, KB.belt_tex().shape[0] / 2), (hp[0], hp[1] - 40, hp[2] - 30),
         scale=0.8, zbias=-30)


def sc_like(T):
    cam = oct_cam(T, T_LIKE, target=(0, -1000, ZO), d0=1700, d1=1400, yaw0=0.2, yaw1=-0.1, p0=0.03, p1=0.03, dur=3.3)
    pa = dict(ra=(170, -170), la=(15, -15), mouth="grin", gaze=(0, 0))
    buf = sc_octa(T, TOPU, None, cam, pa, None, xa=0, extra=lambda sc: _belt_prop(sc, T),
                  lights=[(0, ZO, (255, 236, 205), 1.3)])
    return grade(buf, T)


def sc_du(T):
    """Über die Schulter von Holloway (du) auf Topuria."""
    k = ease_io(seg(T, T_DRAN, T_ABU))
    cam = Cam.orbit((300, -900, ZO), lerp(1900, 1600, k), lerp(1.35, 1.15, k), 0.06, 1150)
    pa = guard(-1, T, 5)
    pa["gaze"] = (-0.4, 0)
    pb = guard(1, T, 6)
    lights = [(x, z, c, s * 0.4) for (x, z, c, s) in OCT_LIGHTS]
    buf = sc_octa(T, TOPU, HOLLO, cam, pa, pb, xa=600, xb=-250, za=ZO + 350, zb=ZO - 250, lights=lights)
    return grade(buf, T, bloom=0.25)


def sc_abu(T):
    k = ease_io(seg(T, T_ABU, T_R1))
    cam = Cam.orbit((0, -850, ZO), lerp(2000, 1450, k), lerp(-0.1, 0.12, k), 0.06, 1150)
    point = T >= T_SAGT
    pa = dict(ra=(lerp(15, 95, ease_out(seg(T, T_SAGT, T_SAGT + 0.3))), -95) if point else (15, -15),
              la=(15, -15), mouth="open" if point and (T * 6) % 1 < 0.5 and T < 61.9 else "grin", brows="angry",
              gaze=(1, 0))
    pb = dict(mouth="flat", brows="normal", gaze=(-1, 0))
    buf = sc_octa(T, TOPU, HOLLO, cam, pa, pb, xa=-300, xb=300, ref=False)
    return grade(buf, T)


def sc_fight(T):
    if T < T_R3:
        r2 = T >= T_R2
        cam = oct_cam(T, T_R1 if not r2 else T_R2, d0=2900, d1=2300, yaw0=-0.35 if not r2 else 0.4,
                      yaw1=0.1 if not r2 else -0.05, dur=3.0)
        pa, pb = fight_pose_time(T, T_R1, 1, 7), fight_pose_time(T, T_R1, -1, 8)
        if T_TRIFF <= T < T_TRIFF + 0.4:
            pb = punch_pose(-1, "R", math.sin(seg(T, T_TRIFF, T_TRIFF + 0.4) * math.pi))
        if r2:
            pb["mouth"] = "smile"
        return grade(sc_octa(T, TOPU, HOLLO, cam, pa, pb), T)
    # Runde 3: Rechte, linker Haken, du fällst – Zeitlupe
    slow = T_RECHTE - 0.1 <= T < T_FALL + 0.9
    k = ease_io(seg(T, T_R3, T_RECHTE))
    k2 = ease_io(seg(T, T_FALL - 0.2, T_FALL + 0.6))
    cam = Cam.orbit((lerp(0, 250, k2), lerp(-800, -600, k2), ZO), lerp(1900, 1550, k) + 300 * k2,
                    lerp(0.25, 0.4, k) - 0.35 * k2, lerp(0.07, 0.12, k2), 1150)
    r = ease_out(seg(T, T_RECHTE, T_RECHTE + 0.3))
    l = ease_out(seg(T, T_HAKEN, T_HAKEN + 0.3))
    fall = ease_io(seg(T, T_FALL, T_FALL + 0.8))
    if T < T_HAKEN:
        pa = punch_pose(1, "R", r)
    else:
        pa = punch_pose(1, "L", l)
    if T >= T_ERST:
        pa = dict(ra=(170, -170), la=(15, -15), mouth="grin", gaze=(0, 0))
    pb = dict(mouth="o", brows="sad", gaze=(0, -0.3), ra=(lerp(110, 40, r), -40), la=(lerp(100, 30, l), -30))
    buf = sc_octa(T, TOPU, HOLLO, cam, pa, pb, rb=lerp(0, 84, fall), xb=lerp(520, 820, fall), ref=T >= T_ERST,
                  refpose=dict(ra=(160, -40), la=(160, -40), mouth="open", gaze=(1, 0)))
    for t0 in (T_RECHTE + 0.1, T_HAKEN + 0.1):
        if t0 <= T < t0 + 0.18:
            buf[..., :3] += 0.45 * (1 - seg(T, t0, t0 + 0.18))
    out = grade(buf, T, sat=0.92 if slow else 1.08)
    if slow:
        out = E.zoom_blur(out, 0.03)
    return out


def sc_oliv(T):
    if T < T_OLIV:
        cam = oct_cam(T, T_OLI, target=(0, -1050, ZO), d0=1800, d1=1500, yaw0=-0.15, yaw1=0.1, dur=3.5)
        pa = dict(ra=(15, -15), la=(15, -15), mouth="grin", gaze=(0, 0))
        return grade(sc_octa(T, TOPU, None, cam, pa, None, xa=0, lights=[(0, ZO, (255, 236, 205), 1.2)]), T)
    k = ease_io(seg(T, T_OKO - 0.3, T_OKO + 0.3))
    cam = oct_cam(T, T_OLIV, d0=2900, d1=2200, yaw0=0.35, yaw1=-0.1, dur=2.5)
    hit = ease_out(seg(T, T_OKO - 0.15, T_OKO + 0.1))
    fall = ease_io(seg(T, T_OKO, T_OKO + 0.7))
    pa = fight_pose_time(T, T_OLIV, 1, 9) if T < T_OKO - 0.15 else punch_pose(1, "R", hit)
    pb = fight_pose_time(T, T_OLIV, -1, 10) if T < T_OKO else dict(mouth="o", brows="sad", gaze=(0, -0.3))
    if T >= T_ZWEI:
        kk = ease_out(seg(T, T_ZWEI, T_ZWEI + 0.4))
        pa = dict(ra=(lerp(30, 170, kk), -170), la=(lerp(30, 170, kk), -170), mouth="grin", gaze=(0, 0))
    buf = sc_octa(T, TOPU, OLIV, cam, pa, pb, rb=lerp(0, 84, fall), xb=lerp(520, 800, fall))
    if T_OKO <= T < T_OKO + 0.18:
        buf[..., :3] += 0.45 * (1 - seg(T, T_OKO, T_OKO + 0.18))
    return grade(buf, T)


def sc_unbeaten(T):
    cam = oct_cam(T, T_UNG, target=(0, -1050, ZO), d0=1500, d1=1800, yaw0=-0.2, yaw1=0.2, p0=0.1, p1=0.02,
                  dur=2.2)
    pa = dict(ra=(170, -170), la=(170, -170), mouth="grin", gaze=(0, 0))
    buf = sc_octa(T, TOPU, None, cam, pa, None, xa=0, lights=[(0, ZO, (255, 236, 205), 1.3)])
    E.confetti3d(buf, cam, static("uconf", lambda: E.make_confetti(220, (0, -2600, ZO), 400, 1200, T_UNG, 5)), T)
    return grade(buf, T)


def sc_end(T):
    cam = oct_cam(T, T_END, target=(0, -1050, ZO), d0=1500, d1=1150, yaw0=0.15, yaw1=0.0, p0=0.02, p1=0.02,
                  dur=6.0)
    point = ease_out(seg(T, T_END + 1.5, T_END + 1.9))
    pa = dict(ra=(lerp(15, 95, point), -95), la=(15, -15), mouth="grin", brows="angry", gaze=(0, 0))
    buf = sc_octa(T, TOPU, None, cam, pa, None, xa=0, lights=[(0, ZO, (255, 236, 205), 1.2)])
    return grade(buf, T)


SCENES = {"knast": sc_knast, "lineup": sc_lineup, "tease": sc_tease, "halle": sc_halle, "matte": sc_matte,
          "spain": sc_spain, "debut": sc_debut, "volk": sc_volk, "like": sc_like, "du": sc_du, "abu": sc_abu,
          "fight": sc_fight, "oliv": sc_oliv, "unbeaten": sc_unbeaten, "end": sc_end}


# ================================================================== Overlays (PIL)
def chip(img, T, t0, top, sub):
    k = ease_out(seg(T, t0, t0 + 0.35), 2.5)
    if k <= 0:
        return
    im = Image.new("RGBA", (W, 230), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = font("anton", 84)
    f2 = font("anton", 52)
    tw = max(d.textlength(top, font=f), d.textlength(sub or "", font=f2)) + 80
    d.rounded_rectangle([60, 30, 60 + tw, 210 if sub else 140], radius=22, fill=(16, 16, 22, 220))
    d.rectangle([60, 30, 74, 210 if sub else 140], fill=RED)
    d.text((100, 36), top, font=f, fill=(255, 255, 255))
    if sub:
        d.text((100, 140), sub, font=f2, fill=YEL)
    img.alpha_composite(im, (int(-W * (1 - k)), 250))


def name_plate(img, T, name, sub, t0, y=230, big=150):
    k = ease_out(seg(T, t0, t0 + 0.3), 2.5)
    im = Image.new("RGBA", (W, 400), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([80, 30, W - 80, 370], radius=40, fill=(150, 20, 30, 240), outline=(255, 210, 60), width=12)
    f = fit_font(d, sub, 70, W - 260)
    d.text((W / 2 - d.textlength(sub, font=f) / 2, 52), sub, font=f, fill=(255, 255, 255))
    f2 = fit_font(d, name, big, W - 280)
    d.text((W / 2 - d.textlength(name, font=f2) / 2, 140 + (big - f2.size) * 0.5), name, font=f2, fill=YEL,
           stroke_width=8, stroke_fill=OUT)
    s = lerp(1.25, 1.0, k)
    im = im.resize((int(W * s), int(400 * s)), Image.BILINEAR)
    paste_c(img, im, W / 2, y + 200, k)


def roulette_name(T):
    u = seg(T, T_BRU, T_NAME)
    pos = (4 + 3 * 5 * (1 - (1 - u) ** 2.4) - 15) % 5 if T < T_NAME else 4.0
    return CELLMATES[int(round(pos)) % 5][0]


def overlays(img, T):
    name = shot_at(T)[1]
    if name in CHIPS and T - shot_at(T)[0] < 99:
        chip(img, T, shot_at(T)[0] + 0.15, *CHIPS[name])
    if name == "knast":
        stamp(img, T, T_AUS, T_GEG - 0.05, "AUSGEBROCHEN", cy=700, fill=(255, 255, 255), bg=RED, w=860, size=130,
              rot=-4)
        stamp(img, T, T_GEG, T_DU - 0.05, "SEIN NÄCHSTER GEGNER:", cy=700, fill=YEL, bg=(30, 30, 36), w=920, size=96,
              rot=3)
        stamp(img, T, T_DU, T_BRU + 0.2, "DU", cy=760, fill=(255, 255, 255), bg=RED, w=420, size=220, rot=-5)
    if name == "lineup":
        if T < T_NAME:
            name_plate(img, T, roulette_name(T), "WER IST AUSGEBROCHEN?", T_BRU)
            stamp(img, T, T_COOK, T_NAME - 0.05, "ULTRA COOKED", cy=1180, fill=YEL, bg=RED, w=820, size=120, rot=-4)
        else:
            name_plate(img, T, "ILIA TOPURIA", "EL MATADOR" if T >= T_MATA else "AUSGEBROCHEN:", T_NAME)
    if name == "tease":
        stamp(img, T, T_TEASE + 0.1, T_NIE - 0.1, "BLEIB BIS ZUM ENDE", cy=560, fill=YEL, bg=(30, 30, 36), w=860,
              size=104, rot=-3)
        stamp(img, T, T_NIE, T_HALLE, "0 NIEDERLAGEN", cy=560, fill=(255, 255, 255), bg=RED, w=860, size=120, rot=3)
    if name == "halle":
        stamp(img, T, T_DE, T_GEO - 0.05, "GEBOREN IN DEUTSCHLAND", cy=640, fill=YEL, bg=(30, 30, 36), w=920, size=92,
              rot=-3)
        if T >= T_GEO:
            k = ease_out(seg(T, T_GEO, T_GEO + 0.3), 2.5)
            fl = flag_geo().resize((max(8, int(360 * k)), max(8, int(240 * k))), Image.BILINEAR)
            paste_c(img, fl.rotate(-4, expand=True), 540, 640)
            stamp(img, T, T_GEO + 0.15, T_MATTE, "FAMILIE AUS GEORGIEN", cy=850, fill=(255, 255, 255), bg=RED, w=860,
                  size=90, rot=3)
    if name == "matte":
        stamp(img, T, T_MATTE + 0.6, T_SPAIN, "RINGEN", cy=620, fill=YEL, bg=(30, 30, 36), w=560, size=140, rot=-4)
    if name == "spain":
        stamp(img, T, 24.42, T_ALI, "MIT 15", cy=620, fill=(255, 255, 255), bg=RED, w=480, size=140, rot=-4)
        stamp(img, T, 27.58, T_DEBUT, "JEDEN TAG", cy=620, fill=YEL, bg=(30, 30, 36), w=600, size=130, rot=3)
    if name == "debut":
        if T >= T_WINS:
            n = int(clamp((T - T_WINS) / 2.6, 0, 1) * 11) + 1
            counter(img, T, -1, 0, n, n, 540, 640, size=190, fmt="{:.0f} SIEGE", col=YEL, label="IN FOLGE")
    if name == "volk":
        stamp(img, T, T_VOLK + 0.8, T_VR2 - 0.1, "VOLKANOVSKI", cy=600, fill=(255, 255, 255), bg=(30, 60, 150),
              w=820, size=120, rot=-3)
        stamp(img, T, 38.82, T_VR2 - 0.1, "DER CHAMPION", cy=800, fill=YEL, bg=(30, 30, 36), w=700, size=96, rot=3)
        stamp(img, T, T_VR2, T_VRECHTE, "RUNDE 2", cy=600, fill=(255, 255, 255), bg=RED, w=560, size=130, rot=-4)
        stamp(img, T, T_VORBEI, T_WM - 0.05, "K.O.", cy=600, fill=YEL, bg=RED, w=480, size=200, rot=-6)
        stamp(img, T, T_WM, T_LIKE, "WELTMEISTER", cy=600, fill=YEL, bg=(30, 30, 36), w=820, size=130, rot=-3)
    if name == "like":
        k = ease_out(seg(T, 46.8, 47.1), 2.5)
        if k > 0:
            s = int(380 * k * (1 + 0.08 * math.sin(T * 9)))
            paste_c(img, DM.heart_img(max(8, s)), 540, 640)
            stamp(img, T, 46.9, T_DRAN, "LIKE DA LASSEN", cy=900, fill=(255, 255, 255), bg=RED, w=760, size=110,
                  rot=-3)
    if name == "du":
        stamp(img, T, T_DRAN, T_HOLLO - 0.05, "JETZT BIST DU DRAN", cy=600, fill=YEL, bg=(30, 30, 36), w=900,
              size=100, rot=-3)
        if T >= T_HOLLO:
            name_plate(img, T, "MAX HOLLOWAY", "DU BIST", T_HOLLO)
        stamp(img, T, T_LEG, T_NIEKO - 0.05, "LEGENDE", cy=900, fill=YEL, bg=(30, 30, 36), w=560, size=130, rot=4)
        stamp(img, T, T_NIEKO, T_ABU, "NIE K.O.", cy=900, fill=(255, 255, 255), bg=RED, w=560, size=150, rot=-4)
        if 52.7 <= T < T_NIEKO:
            counter(img, T, 52.8, 53.6, 0, 30, 540, 1150, size=170, fmt="{:.0f}+", col=YEL, label="KÄMPFE")
    if name == "abu" and T >= T_SAGT:
        stamp(img, T, T_SAGT + 0.9, T_R1, "„ICH BIN DER ERSTE“", cy=640, fill=(255, 255, 255), bg=RED, w=900,
              size=96, rot=-3)
    if name == "fight":
        stamp(img, T, T_R1, T_R1 + 1.2, "RUNDE 1", cy=600, fill=(255, 255, 255), bg=RED, w=560, size=130, rot=-4)
        stamp(img, T, T_R2, T_R2 + 1.2, "RUNDE 2", cy=600, fill=(255, 255, 255), bg=RED, w=560, size=130, rot=4)
        stamp(img, T, T_R3, T_R3 + 0.8, "RUNDE 3", cy=600, fill=YEL, bg=RED, w=560, size=130, rot=-4)
        stamp(img, T, T_FALL, T_ERST - 0.05, "K.O.", cy=600, fill=YEL, bg=RED, w=480, size=200, rot=-6)
        stamp(img, T, T_ERST, T_OLI, "DEIN ERSTES K.O.", cy=600, fill=(255, 255, 255), bg=RED, w=860, size=110,
              rot=-3)
    if name == "oliv":
        stamp(img, T, T_OLI + 0.1, T_KLASSE - 0.05, "2025", cy=600, fill=YEL, bg=(30, 30, 36), w=460, size=170,
              rot=-4)
        if T_KLASSE <= T < T_OLIV:
            stamp(img, T, T_KLASSE, T_OLIV, "GEWICHTSKLASSE ↑", cy=600, fill=(255, 255, 255), bg=RED, w=900, size=100,
                  rot=3)
        stamp(img, T, T_OLIV, T_OKO - 0.05, "OLIVEIRA", cy=600, fill=(30, 30, 36), bg=(250, 196, 40), w=700,
              size=130, rot=-3)
        stamp(img, T, T_OKO, T_ZWEI - 0.05, "RUNDE 1 · K.O.", cy=600, fill=YEL, bg=RED, w=820, size=120, rot=-5)
        stamp(img, T, T_ZWEI, T_UNG, "2 GEWICHTSKLASSEN", cy=600, fill=(255, 255, 255), bg=RED, w=900, size=100,
              rot=3)
        if T >= T_ZWEI:
            for j, x in enumerate((330, 750)):
                k = ease_out(seg(T, T_ZWEI + 0.2 + j * 0.25, T_ZWEI + 0.5 + j * 0.25), 2.5)
                if k > 0:
                    paste_c(img, _belt_img(int(320 * k)), x, 830 + 10 * math.sin(T * 3 + j))
    if name == "unbeaten":
        stamp(img, T, T_UNG, T_END, "UNGESCHLAGEN", cy=620, fill=YEL, bg=RED, w=860, size=140, rot=-4)
    if name == "end":
        stamp(img, T, T_END, TOTAL + 1, "SPEICHERN", cy=560, fill=(255, 255, 255), bg=GRN, w=620, size=120, rot=-4)
        stamp(img, T, 88.42, TOTAL + 1, "AN DEINEN FREUND SCHICKEN", cy=760, fill=YEL, bg=(30, 30, 36), w=940,
              size=84, rot=3)


def _belt_img(w):
    def mk():
        t = KB.belt_tex()
        return Image.fromarray((np.clip(t, 0, 1) * 255).astype(np.uint8), "RGBA")
    b = static("beltimg", mk)
    w = max(8, w)
    return b.resize((w, max(8, int(w * b.height / b.width))), Image.BILINEAR)


# ================================================================== Ton
def audio(work):
    sys.path.insert(0, os.path.join(ROOT, "boxer_roulette"))
    import audio as A
    KS = D._load("khsfx", os.path.join(ROOT, "khabib", "sfx.py"), os.path.join(ROOT, "khabib"))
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

    def slam():
        p_, t_ = A.punch(), KS.thud()
        m = max(len(p_), len(t_))
        return np.pad(p_, (0, m - len(p_))) * 0.8 + np.pad(t_, (0, m - len(t_))) * 0.6

    def siren(d):
        x = tt(d)
        f = 700 + 250 * np.sin(2 * np.pi * 0.9 * x)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.12 * np.minimum(1, x * 4) * np.minimum(1, (d - x) * 2)

    def ding():
        x = tt(1.4)
        return sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 3) * a for f, a in ((1320, 0.4), (1980, 0.25)))

    def bell():
        x = tt(1.6)
        return sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 2.2) * a for f, a in ((880, 0.35), (1760, 0.2)))

    add(siren(T_BRU), 0.0, 1.0)
    add(A.boom(36, 1.6), 0.05, 0.7)
    for t in (T_AUS, T_GEG, T_DU):
        add(slam(), t, 0.6)
    # Roulette: Ticks, wenn der Lichtkegel eine Person passiert
    last = None
    t = T_BRU
    while t < T_NAME:
        nm = roulette_name(t)
        if nm != last:
            add(A.tick(), t, 0.5)
            last = nm
        t += 1 / 300
    add(ding(), T_NAME, 0.8)
    add(A.boom(40, 1.4), T_NAME, 0.6)
    add(slam(), T_COOK, 0.5)
    add(slam(), T_NIE, 0.5)
    for t in (T_DE, T_GEO, T_MATTE + 0.6, 24.42, 27.58):
        add(slam(), t, 0.35)
    for t0 in (T_DEBUT, T_VOLK, T_R1, T_R2, T_R3, T_OLIV):
        add(bell(), t0 + 0.05, 0.7)
    for t0, t1, rate in ((T_DEBUT + 0.5, T_WINS - 0.5, 1.3), (T_VOLK + 0.5, T_VRECHTE - 0.3, 1.3),
                         (T_R1 + 0.3, T_R3, 1.3), (T_OLIV + 0.2, T_OKO - 0.2, 1.3)):
        t = t0
        while t < t1:
            add(A.punch(), t + 0.07, 0.35)
            t += 1 / rate
    for t in (T_VRECHTE, T_RECHTE, T_HAKEN, T_OKO):
        add(slam(), t + 0.05, 1.0)
        add(A.boom(44, 1.0), t + 0.05, 0.5)
    for t in (T_VORBEI, T_FALL + 0.4, T_OKO + 0.5):
        add(KS.thud(), t, 1.0)
    for t in (T_WM, T_ERST, T_ZWEI, T_UNG):
        add(ding(), t, 0.6)
    add(KS.heartbeat(6, 80, 0.6), T_R3 - 1.0)
    add(slam(), T_END, 0.5)
    mus = A.music(TOTAL)
    xx = np.arange(n) / SR
    g = np.full(n, 0.40)
    g = np.where((xx >= T_RECHTE - 0.2) & (xx < T_ERST), 0.15, g)
    g *= np.minimum(1, (TOTAL - xx) / 1.2)
    out = np.tanh((sfx * 0.85 + mus * g) * 0.95) * 0.85
    data = (np.stack([out, out], 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(work, "music_sfx.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print("music_sfx.wav")


# ================================================================== Untertitel + Rahmen
RED_WORDS = {"knast", "ausgebrochen", "du,", "ultra", "cooked.", "topuria,", "topuria", "topuria.", "matador.",
             "verloren.", "halle", "deutschland.", "georgien.", "ringermatte.", "spanien.", "alicante", "champion.",
             "weltmeister.", "like", "holloway,", "legende.", "ko", "abu", "dhabi.", "fällst.", "karriere.",
             "oliveira,", "ko.", "ungeschlagen.", "speicher", "freund,"}
FIX = {"guckt.": "cooked.", "Ilya": "Ilia", "Ilja": "Ilia", "Andersale": "an der Saale", "Volkanovsky,": "Volkanovski,",
       "KO": "K.o.", "KO.": "K.o.", "erwechselt": "er wechselt", "Bleibt": "Bleib", "Holloway,": "Holloway,"}


def load_words():
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    out = []
    for w in raw:
        s = w["w"]
        if out and s.startswith("-"):
            out[-1]["w"] += s
            out[-1]["t1"] = w["e"]
            continue
        s = FIX.get(s, s)
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": s.lower() in RED_WORDS})
    return out


GROUPS = None


def caption_y(T):
    return 1560


def frame(T):
    BG._SH.clear()
    name = shot_at(T)[1]
    img = E.to_pil(SCENES[name](T)).convert("RGBA")
    # kurzer Weißblitz beim Schnitt
    for t0, _ in SHOTS[1:]:
        if t0 <= T < t0 + 0.07:
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 120)))
    overlays(img, T)
    if GROUPS:
        C.W = img.width
        C.captions(img, GROUPS, T, y=caption_y(T), size=100)
    DC.parodie(img)
    return img.convert("RGB")


def _init(work):
    global GROUPS
    C.WORK = work
    GROUPS = C.caption_groups(load_words())


def _job(args):
    i, dst = args
    if os.path.exists(dst):
        return
    try:
        frame(i / FPS).save(dst, compress_level=1)
    except Exception:
        import traceback
        print("FEHLER", i / FPS, traceback.format_exc()[-2500:], flush=True)


def main():
    work = sys.argv[1]
    C.WORK = work
    if "--audio" in sys.argv:
        audio(work)
        return
    dst = sys.argv[2]
    args = sys.argv[3:]
    jobs = int(args[args.index("--jobs") + 1]) if "--jobs" in args else 2
    if "--frames" in args:
        fl = [int(round(float(x) * FPS)) for x in args[args.index("--frames") + 1].split(",")]
    elif "--range" in args:
        i = args.index("--range")
        fl = list(range(int(float(args[i + 1]) * FPS), int(float(args[i + 2]) * FPS)))
    else:
        fl = list(range(int(TOTAL * FPS)))
    os.makedirs(dst, exist_ok=True)
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=_init, initargs=(work,)) as p:
        p.map(_job, todo, chunksize=1)
    print(len(todo), "Frames")


if __name__ == "__main__":
    main()
