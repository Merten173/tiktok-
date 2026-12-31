"""UFC-Roulette „Ausgebrochen“ – Khamzat Chimaev, im 3D-Look wie Topuria, mit senkrechtem Zellen-Roulette.

  python compose.py <work> <frames> [--frames t1,t2] [--range a b] [--jobs N]
  python compose.py <work> --audio

Roulette: reel_test.py (Zellenturm läuft von unten nach oben, gelbe Nadel).
Danach Szenen aus ilia_topuria/compose.py (Oktagon, Straße, Ringerhalle) mit Chimaev statt Topuria,
teils über Zeit-Abbildung (alte Szenenzeit aus neuer Zeit), dazu eigene Szenen (Schweden, krank, Burns, Strickland).
Parodie.
"""
import importlib.util
import json
import math
import os
import sys
import wave
from multiprocessing import Pool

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


RT = _load("kzreel", os.path.join(HERE, "reel_test.py"))
TP3 = _load("topu3d", os.path.join(ROOT, "ilia_topuria", "compose.py"))
DM, E, C, P, KB = TP3.DM, TP3.E, TP3.C, TP3.P, TP3.KB
from engine import W, H, clamp, lerp, seg, ease_out, ease_io, Cam  # noqa: E402

FPS = 30
TOTAL = 150.6
OUT, YEL, GRN, RED = TP3.OUT, TP3.YEL, TP3.GRN, TP3.RED
DARK = (30, 30, 36)
font = C.font
stamp, counter, paste_c, fit_font = DM.stamp, DM.counter, DM.paste_c, DM.fit_font
sc_octa, oct_cam, grade, lens, fighter = TP3.sc_octa, TP3.oct_cam, TP3.grade, TP3.lens, TP3.fighter
guard, punch_pose, fight_pose_time, ZO = TP3.guard, TP3.punch_pose, TP3.fight_pose_time, TP3.ZO

# ------------------------------------------------------------------ Wolfssymbol für alle Sprite-Module
KZ = RT.KZ


def _wrap(mod):
    orig = mod.sprite

    def spr(sp, pose, h, tint=None):
        v = orig(sp, pose, h, tint)
        if sp.get("name") != "kz_slim":
            return v
        im, (fx_, fy_), hands = v
        k = h / P.TOP
        im = im.copy()
        logo = RT.wolf_logo(13 * k)
        im.alpha_composite(logo, (int(fx_ - 9.5 * k * KZ["build"] - logo.width / 2), int(fy_ - 27 * k - logo.height / 2)))
        return im, (fx_, fy_), hands
    mod.sprite = spr


for _m in list(sys.modules.values()):
    if getattr(_m, "sprite", None) is not None and hasattr(_m, "_SPR") and _m is not RT.R.KC:
        _wrap(_m)
if TP3.BG.KC.sprite.__name__ != "spr":          # Oktagon-Szenen nutzen ein eigenes Sprite-Modul
    _wrap(TP3.BG.KC)

# ------------------------------------------------------------------ Figuren (Parodie)
TP3.TOPU = KZ


def mma(name, skin, hair, hair_col, beard, shorts, band=(240, 240, 240), height=1.80, build=1.0):
    return P.spec(skin=skin, hair=hair, hair_col=hair_col, beard=beard, beard_col=hair_col, top="bare",
                  bottom="fightshorts", bottom_col=shorts, band_col=band, height=height, build=build, mouth="flat",
                  name=name)


BURNS = mma("burns", (190, 140, 102), "buzz", (24, 18, 14), "stubble", (30, 140, 70), (250, 210, 40), 1.78, 1.05)
WHIT = mma("whit", (214, 170, 140), "short", (26, 20, 16), "trim", (30, 40, 90), height=1.84)
DDP = mma("ddp", (236, 196, 168), "short", (120, 80, 50), "stubble", (20, 20, 24), (40, 130, 60), 1.86, 1.08)
STRICK = mma("strick", (234, 192, 166), "short", (110, 76, 50), "mustache", (30, 30, 34), (200, 30, 30), 1.86)
DEB1 = mma("deb1", (226, 186, 150), "short", (40, 30, 24), None, (200, 60, 30))
DEB2 = mma("deb2", (160, 110, 80), "buzz", (20, 16, 14), "stubble", (40, 60, 160))
OPP3 = mma("opp3", (230, 196, 170), "short", (160, 120, 70), "trim", (120, 120, 130))
KZ_W = P.spec(skin=KZ["skin"], hair="buzz", hair_col=(26, 20, 16), beard="full", beard_col=(30, 22, 18), top="tank",
              top_col=(30, 80, 170), bottom="shorts", bottom_col=(30, 80, 170), shoes=(240, 240, 240), height=1.88,
              build=0.95, mouth="teeth", brows="angry", name="kz_w")
SWE = P.spec(skin=(236, 204, 178), hair="short", hair_col=(220, 190, 120), top="tank", top_col=(200, 30, 30),
             bottom="shorts", bottom_col=(200, 30, 30), shoes=(240, 240, 240), height=1.84, build=1.0, mouth="o",
             name="swe")

# ------------------------------------------------------------------ Wortzeiten
T_AUS, T_GEG, T_DU, T_KHQ, T_NEIN, T_ISQ, T_FAST, T_NAME = 2.74, 3.98, 5.70, 7.08, 7.90, 8.66, 9.58, 10.54
T_BRU, T_COOK, T_LIKE, T_FOLG, T_BLEIB, T_DENN = 12.68, 13.78, 15.20, 16.72, 17.68, 19.00
T_GEB, T_MIT19, T_SCHW, T_NIEM, T_MATTE, T_JAHRE, T_MEIST = 22.38, 24.02, 25.12, 26.08, 27.46, 28.80, 30.72
T_SPITZ, T_BORZ, T_WOLF = 32.50, 33.72, 34.60
T_2020, T_DEB, T_GEW, T_ZEHN, T_WIEDER, T_SO = 35.84, 37.18, 38.52, 39.44, 41.80, 43.58
T_K3, T_SCHLAG, T_S17, T_VORBEI, T_ALLE = 47.18, 48.82, 49.74, 50.98, 51.80
T_KRANK, T_MONAT, T_SCHREIBT, T_HOERE, T_LUFT, T_DOCH, T_NEIN2, T_ZURUECK = (54.88, 56.84, 59.32, 60.82, 62.16, 64.54,
                                                                            65.96, 66.64)
T_DRAN, T_BURNS, T_BESTEN, T_APRIL, T_DENKEN, T_MACHT = 68.04, 69.80, 71.70, 73.60, 75.80, 77.34
T_R1, T_BODEN, T_STEH, T_R2, T_TRIFF, T_HART, T_WACK, T_HALLE = 79.68, 80.54, 81.78, 82.94, 84.38, 85.38, 86.62, 88.78
T_R3, T_LEER, T_KEINER, T_URTEIL, T_KZGEW, T_KNAPP, T_ABER, T_MENSCH = (90.62, 91.58, 93.64, 94.78, 96.30, 97.72,
                                                                        98.52, 100.14)
T_LERNT, T_2024, T_WHIT, T_EHEM, T_ERSTE, T_VORBEI2 = 102.32, 104.26, 106.02, 107.14, 107.98, 109.38
T_2025, T_DDP, T_DERCH, T_FUENF, T_CHAMP, T_UFCCH, T_UNG, T_KEINER2 = (110.36, 112.02, 113.46, 114.54, 117.16, 118.42,
                                                                       119.96, 121.04)
T_BIS, T_STRICK, T_DIST, T_WIED2, T_RICHT, T_ZWEI, T_GETEILT, T_ERSTMAL = (122.72, 125.24, 126.44, 128.32, 130.20,
                                                                           131.94, 133.50, 135.30)
T_NEXT, T_GEGEN, T_SCHREIB, T_SCHICK, T_ENDNAME = 139.30, 140.10, 142.50, 144.02, 148.12

# Roulette-Zeiten: Khabib bei „Khabib?“, Stempel bei „Nein“, Islam bei „Islam?“, „Fast“, Chimaev beim Namen
RT.ST1, RT.ST2 = T_NEIN - 7.2, T_FAST - 8.75
RT.set_times(T_SPIN0=0.35, T_OPA=7.2, T_COU0=8.4, T_COU=8.75, T_KH0=9.75, T_KH=T_NAME + 0.06,
             T_DOOR0=T_NAME + 0.5, T_DOOR1=T_NAME + 1.0, T_WALK0=T_NAME + 0.9, T_WALK1=T_NAME + 2.0,
             T_SIGN=99.0)

SHOTS = [(0.0, "reel"), (T_LIKE, "like"), (T_GEB, "heimat"), (T_MIT19, "schweden"), (T_SPITZ, "wolf"),
         (T_2020, "debut"), (T_ZEHN, "debut2"), (T_K3, "k3"), (T_ALLE, "stopp"), (T_KRANK, "krank"),
         (T_DOCH, "zurueck"), (T_DRAN, "du"), (T_DENKEN, "faceoff"), (T_R1, "burns"), (T_URTEIL, "urteil"),
         (T_LERNT, "whit"), (T_2025, "ddp"), (T_CHAMP, "champ"), (T_BIS, "mai"), (T_STRICK, "strick"),
         (T_WIED2, "urteil2"), (T_NEXT, "end")]


def shot_at(T):
    cur = SHOTS[0]
    for s in SHOTS:
        if T >= s[0]:
            cur = s
    return cur


def tmap(T, pts):
    """Stückweise lineare Abbildung neue Zeit -> alte Szenenzeit; pts: [(neu, alt), ...]."""
    if T <= pts[0][0]:
        return pts[0][1] + (T - pts[0][0])
    for (a, ao), (b, bo) in zip(pts, pts[1:]):
        if T < b:
            return lerp(ao, bo, (T - a) / (b - a))
    return pts[-1][1] + (T - pts[-1][0])


def with_specs(fn, T, **kw):
    """Szene aus dem Topuria-Modul mit getauschten Figuren rendern."""
    old = {k: getattr(TP3, k) for k in kw}
    for k, v in kw.items():
        setattr(TP3, k, v)
    try:
        return fn(T)
    finally:
        for k, v in old.items():
            setattr(TP3, k, v)


# ================================================================== Szenen
def sc_reel(T):
    return RT.render(T)


def sc_like(T):
    return TP3.sc_tease(tmap(T, [(T_LIKE, TP3.T_TEASE), (T_GEB, TP3.T_TEASE + 4.2)]))


def _ortsschild():
    im = Image.new("RGBA", (420, 760), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([200, 200, 220, 760], fill=(160, 160, 166, 255), outline=OUT, width=4)
    d.rounded_rectangle([0, 0, 420, 240], radius=18, fill=(250, 210, 40, 255), outline=OUT, width=8)
    d.rounded_rectangle([12, 12, 408, 228], radius=12, outline=(20, 20, 20, 255), width=6)
    f = fit_font(d, "TSCHETSCHENIEN", 80, 370)
    d.text((210 - d.textlength("TSCHETSCHENIEN", font=f) / 2, 70), "TSCHETSCHENIEN", font=f, fill=(20, 20, 20, 255))
    return im


TP3._ortsschild = _ortsschild


def sc_heimat(T):
    return TP3.sc_halle(tmap(T, [(T_GEB, TP3.T_HALLE), (T_MIT19, TP3.T_HALLE + 1.8)]))


def _gymwall_swe():
    im = Image.new("RGBA", (6000, 2400), (120, 110, 100, 255))
    d = ImageDraw.Draw(im)
    for x in range(0, 6000, 300):
        d.rectangle([x, 300, x + 200, 900], fill=(170, 200, 230, 255), outline=(60, 60, 60, 255), width=10)
    d.rectangle([0, 1700, 6000, 2400], fill=(90, 80, 70, 255))
    for x0 in (1500, 3900):                      # schwedische Flaggen
        d.rectangle([x0, 1050, x0 + 520, 1380], fill=(0, 90, 170, 255), outline=OUT, width=8)
        d.rectangle([x0 + 150, 1050, x0 + 230, 1380], fill=(254, 204, 0, 255))
        d.rectangle([x0, 1175, x0 + 520, 1255], fill=(254, 204, 0, 255))
    f = font("anton", 160)
    d.text((2220, 1120), "BROTTNING", font=f, fill=(200, 40, 40, 255))
    return im


def sc_schweden(T):
    k = ease_io(seg(T, T_MIT19, T_SPITZ))
    cam = Cam.orbit((0, -700, 2200), lerp(1700, 1250, k), lerp(-0.3, 0.25, k), 0.10, 1150)
    sc = TP3.new_scene(cam, (cam.to_cam((0, -700, 2200))[2], 6.0, 7.0))
    sc.planes.append(lambda b: E.plane(b, cam, TP3.static("gymw_swe", lambda: E.pyramid(TP3.tx(_gymwall_swe()))),
                                       (-3000, -2400, 3300), (1, 0, 0), (0, 1, 0), dof=sc.dof))
    TP3.floor_quad(sc, cam, TP3.static("wood", lambda: TP3.tx(TP3._wood())), -5000, 5000, 0, 3300)
    TP3.floor_quad(sc, cam, DM.mat_tex(), -1100, 1100, 1300, 3100, y=-2)
    if T < T_JAHRE:
        alone = T < T_MATTE
        fighter(sc, KZ_W, T, 0 if alone else -120, 2200, 71,
                dict(mouth="flat", brows="normal", gaze=(0, 0.3) if alone else (1, 0), ra=(15, -15), la=(15, -15)))
        if not alone:
            fighter(sc, SWE, T, 260, 2200, 72, dict(mouth="flat", gaze=(-1, 0)))
    elif T < T_MEIST:
        grab = ease_io(clamp((math.sin((T - T_JAHRE) * 2.4) + 1) / 2, 0, 1))
        fighter(sc, KZ_W, T, lerp(-260, -150, grab), 2200, 71, dict(ra=(120, -60), la=(120, -60), mouth="teeth",
                                                                     brows="angry", gaze=(1, 0)), rot=lerp(0, 15, grab))
        fighter(sc, SWE, T, lerp(260, 170, grab), 2200, 72, dict(ra=(120, -60), la=(120, -60), mouth="o",
                                                                 gaze=(-1, 0)), rot=lerp(0, -12, grab))
    else:
        kk = ease_out(seg(T, T_MEIST, T_MEIST + 0.4))
        fighter(sc, KZ_W, T, -150, 2200, 71, dict(ra=(lerp(20, 170, kk), -170), la=(lerp(20, 170, kk), -170),
                                                  mouth="grin", gaze=(0, 0)))
        fighter(sc, SWE, T, 300, 2200, 72, dict(mouth="sad", brows="sad", gaze=(-1, 0.3)), rot=lerp(0, 84, kk),
                )
    buf = sc.render()
    TP3.beams(buf, cam, [(0, 2200, (255, 240, 210), 0.7)], T)
    return lens(grade(buf, T, warm=(0.03, 0.02, -0.01), cool=(-0.02, 0.0, 0.05)), [])


def sc_wolf(T):
    return TP3.sc_tease(tmap(T, [(T_SPITZ, TP3.T_TEASE + 0.3), (T_2020, TP3.T_TEASE + 4.0)]))


def sc_debut(T):
    return with_specs(TP3.sc_debut, tmap(T, [(T_2020, TP3.T_DEBUT), (T_GEW + 0.14, TP3.T_WINS)]), DEBUT=DEB1)


def sc_debut2(T):
    return with_specs(TP3.sc_debut, tmap(T, [(T_ZEHN, TP3.T_DEBUT + 1.0), (42.30, TP3.T_WINS)]), DEBUT=DEB2)


def sc_k3(T):
    tt = tmap(T, [(T_K3, TP3.T_VOLK), (T_SCHLAG, TP3.T_VRECHTE), (T_VORBEI, TP3.T_VORBEI),
                  (T_ALLE, TP3.T_VORBEI + 0.8)])
    return with_specs(TP3.sc_volk, tt, VOLK=OPP3)


def sc_stopp(T):
    return TP3.sc_unbeaten(tmap(T, [(T_ALLE, TP3.T_UNG), (T_KRANK, TP3.T_UNG + 2.6)]))


def sc_krank(T):
    """Dunkles, leeres Oktagon; Chimaev allein, krank und müde. Blaues, entsättigtes Licht."""
    k = ease_io(seg(T, T_KRANK, T_DOCH))
    cam = Cam.orbit((0, -900, ZO), lerp(2000, 1350, k), lerp(-0.2, 0.15, k), 0.05, 1150)
    pa = dict(mouth="frown", brows="sad", gaze=(0, 0.45), ra=(10, -10), la=(10, -10), blink=(T % 4.0) < 0.5)
    buf = sc_octa(T, KZ, None, cam, pa, None, xa=0, lights=[(0, ZO, (130, 150, 210), 0.55)])
    out = grade(buf, T, warm=(-0.02, 0.0, 0.03), cool=(-0.03, 0.0, 0.08), bloom=0.2, sat=0.45, vig=0.75)
    if T >= T_LUFT:
        out = out * (1 - 0.25 * seg(T, T_LUFT, T_LUFT + 0.6))
    return out


def sc_zurueck(T):
    return TP3.sc_tease(tmap(T, [(T_DOCH, TP3.T_TEASE), (T_DRAN, TP3.T_TEASE + 3.6)]))


def sc_du(T):
    return with_specs(TP3.sc_du, tmap(T, [(T_DRAN, TP3.T_DRAN), (T_DENKEN, TP3.T_ABU)]), HOLLO=BURNS)


def sc_faceoff(T):
    tt = tmap(T, [(T_DENKEN, TP3.T_ABU), (T_MACHT, TP3.T_SAGT), (T_R1, TP3.T_SAGT + 2.6)])
    return with_specs(TP3.sc_abu, tt, HOLLO=BURNS)


def sc_burns(T):
    """Chimaev (A) gegen Burns (B = du): Takedown, aufstehen, Treffer, Chimaev wackelt, Runde 3 müde."""
    if T < T_R2:
        cam = oct_cam(T, T_R1, d0=2900, d1=2300, yaw0=-0.35, yaw1=0.1, dur=3.2)
    elif T < T_HALLE:
        cam = oct_cam(T, T_R2, d0=2500, d1=1900, yaw0=0.4, yaw1=0.05, dur=4.5)
    elif T < T_R3:
        cam = oct_cam(T, T_HALLE, target=(0, -900, ZO), d0=3800, d1=3300, yaw0=0.0, yaw1=0.2, p0=0.2, p1=0.15,
                      dur=1.8)
    else:
        cam = oct_cam(T, T_R3, d0=2300, d1=1900, yaw0=-0.25, yaw1=0.15, dur=4.2)
    pa, pb = fight_pose_time(T, T_R1, 1, 7), fight_pose_time(T, T_R1, -1, 8)
    ra = rb = 0.0
    xa, xb = -520, 520
    if T_BODEN <= T < T_R2:
        down = ease_io(seg(T, T_BODEN, T_BODEN + 0.35)) * (1 - ease_io(seg(T, T_STEH + 0.2, T_STEH + 0.8)))
        rb = 84 * down
        xb = lerp(520, 300, down)
        xa = lerp(-520, -40, down)
        pa = dict(ra=(lerp(110, 150, down), lerp(-120, 10, down)), la=(lerp(100, 150, down), lerp(-110, 10, down)),
                  mouth="teeth", brows="angry", gaze=(1, 0.5 * down), head_dy=8 * down)
        pb = dict(mouth="o", brows="sad", gaze=(0, -0.3), ra=(60, -40), la=(60, -40)) if down > 0.3 else \
            dict(mouth="teeth", brows="angry", gaze=(-1, 0), ra=(110, -120), la=(100, -110))
    if T_TRIFF <= T < T_TRIFF + 0.5:
        pb = punch_pose(-1, "R", math.sin(seg(T, T_TRIFF, T_TRIFF + 0.5) * math.pi))
    if T_TRIFF + 0.2 <= T < T_HALLE:
        w = math.exp(-(T - T_TRIFF - 0.2) * 0.9)
        ra = 9 * math.sin((T - T_TRIFF) * 9) * w
        pa = dict(mouth="o", brows="raised", gaze=(0.5, 0.2), ra=(40, -30), la=(40, -30))
    if T >= T_R3:
        b = math.sin(T * 3)
        pa = dict(mouth="open", brows="sad", gaze=(1, 0.1), ra=(70 + 6 * b, -50), la=(60 - 6 * b, -40),
                  bob=0.5 + 0.5 * b)
        pb = dict(mouth="open", brows="sad", gaze=(-1, 0.1), ra=(70 - 6 * b, -50), la=(60 + 6 * b, -40),
                  bob=0.5 - 0.5 * b)
    buf = sc_octa(T, KZ, BURNS, cam, pa, pb, ra=ra, rb=rb, xa=xa, xb=xb)
    if T_TRIFF + 0.12 <= T < T_TRIFF + 0.3:
        buf[..., :3] += 0.45 * (1 - seg(T, T_TRIFF + 0.12, T_TRIFF + 0.3))
    return grade(buf, T, sat=0.85 if T >= T_R3 else 1.08)


def sc_urteil(T):
    tt = tmap(T, [(T_URTEIL, TP3.T_WINS - 1.6), (T_KZGEW, TP3.T_WINS - 0.5), (T_LERNT, TP3.T_WINS + 5.5)])
    return with_specs(TP3.sc_debut, tt, DEBUT=BURNS)


def sc_whit(T):
    if T < T_2024:
        return TP3.sc_tease(tmap(T, [(T_LERNT, TP3.T_TEASE + 1.0), (T_2024, TP3.T_TEASE + 3.0)]))
    tt = tmap(T, [(T_2024, TP3.T_OLIV - 3.5), (T_ERSTE, TP3.T_OLIV), (T_VORBEI2, TP3.T_OKO),
                  (T_2025, TP3.T_OKO + 0.6)])
    return with_specs(TP3.sc_oliv, tt, OLIV=WHIT)


def sc_ddp(T):
    """du Plessis am Boden, Chimaev oben drauf; Rundenzähler 1-5."""
    cam = oct_cam(T, T_2025, target=(0, -500, ZO), d0=2400, d1=1700, yaw0=0.5, yaw1=0.1, p0=0.25, p1=0.18, dur=6.5)
    pin = ease_io(seg(T, T_DDP - 0.4, T_DDP + 0.3)) if T >= T_DDP - 0.4 else 0.0
    if pin <= 0:
        pa, pb = fight_pose_time(T, T_2025, 1, 3), fight_pose_time(T, T_2025, -1, 4)
        buf = sc_octa(T, KZ, DDP, cam, pa, pb)
    else:
        b = math.sin(T * 4)
        pa = dict(ra=(150, 15 + 6 * b), la=(150, 10 - 6 * b), mouth="teeth", brows="angry", gaze=(1, 0.6),
                  head_dy=10)
        pb = dict(mouth="o", brows="sad", gaze=(0, -0.4), ra=(60 + 10 * b, -60), la=(60, -40))
        buf = sc_octa(T, KZ, DDP, cam, pa, pb, xa=lerp(-520, -60, pin), xb=lerp(520, 330, pin), rb=84 * pin)
    return grade(buf, T)


def sc_champ(T):
    return TP3.sc_like(tmap(T, [(T_CHAMP, TP3.T_LIKE), (T_BIS, TP3.T_LIKE + 3.3)]))


def sc_mai(T):
    buf = TP3.sc_tease(tmap(T, [(T_BIS, TP3.T_TEASE + 2.0), (T_STRICK, TP3.T_TEASE + 4.0)]))
    k = seg(T, T_BIS, T_BIS + 0.4)
    g = buf.mean(axis=2, keepdims=True)
    return (buf * (1 - k) + g * k) * lerp(1.0, 0.55, k)


def sc_strick(T):
    tt = tmap(T, [(T_STRICK, TP3.T_ABU), (T_WIED2, TP3.T_ABU + 2.9)])
    return with_specs(TP3.sc_abu, tt, HOLLO=STRICK)


def sc_urteil2(T):
    """Ringrichter zwischen beiden; bei „Strickland“ hebt er Stricklands Arm. Chimaev geschockt."""
    k = ease_io(seg(T, T_WIED2, T_NEXT))
    cam = Cam.orbit((0, -950, ZO), lerp(2300, 1800, k), lerp(0.25, -0.1, k), 0.06, 1150)
    won = T >= T_ZWEI + 0.64
    kk = ease_out(seg(T, T_ZWEI + 0.64, T_ZWEI + 1.0))
    pa = dict(ra=(15, -15), la=(lerp(20, 170, kk) if won else 20, -170 if won else -20),
              mouth="grin" if won else "flat", gaze=(0, 0))
    pb = dict(mouth="o" if won else "flat", brows="sad" if won else "normal", gaze=(-1, 0.2) if won else (0, 0),
              ra=(15, -15), la=(15, -15))
    refp = dict(la=(lerp(20, 170, kk) if won else 20, -170 if won else -20), mouth="flat",
                gaze=(-1, 0) if won else (0, 0))
    buf = sc_octa(T, STRICK, KZ, cam, pa, pb, xa=-430, xb=430, ref=True, refpose=refp)
    out = grade(buf, T, sat=0.8 if T >= T_ERSTMAL else 1.0)
    return out


def sc_end(T):
    return TP3.sc_end(tmap(T, [(T_NEXT, TP3.T_END), (TOTAL, TP3.T_END + 8.0)]))


SCENES = {n: globals()["sc_" + n] for _, n in SHOTS}


# ================================================================== Overlays
def wolf_badge(img, T, t0, cy=980):
    k = ease_out(seg(T, t0, t0 + 0.3), 2.5)
    if k <= 0:
        return
    s = int(420 * k * (1 + 0.04 * math.sin(T * 6)))
    paste_c(img, RT.wolf_logo(max(8, s)), 540, cy)


def post_card(img, T, t0):
    """Handy-Post (ohne echtes Profil): „Ich höre auf.“"""
    k = ease_out(seg(T, t0, t0 + 0.3), 2.5)
    if k <= 0:
        return
    im = Image.new("RGBA", (860, 380), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 860, 380], radius=36, fill=(250, 250, 252, 245), outline=OUT, width=6)
    d.ellipse([36, 36, 136, 136], fill=(40, 40, 46))
    paste_c(im, RT.wolf_logo(80), 86, 86)
    d.text((160, 44), "KHAMZAT", font=font("anton", 54), fill=(20, 20, 24))
    d.text((160, 104), "gerade eben", font=font("anton", 32), fill=(130, 130, 140))
    if T >= T_HOERE:
        d.text((44, 190), "ICH HÖRE AUF.", font=font("anton", 120), fill=(200, 30, 36))
    else:
        dots = "." * (1 + int((T * 4) % 3))
        d.text((44, 220), "schreibt" + dots, font=font("anton", 60), fill=(150, 150, 160))
    im = im.resize((int(860 * lerp(0.7, 1, k)), int(380 * lerp(0.7, 1, k))), Image.BILINEAR)
    paste_c(img, im, 540, 760, k)


def candidates(img, T, t0):
    names = ["STRICKLAND?", "DU PLESSIS?", "PEREIRA?", "DU?"]
    for i, n in enumerate(names):
        t = t0 + i * 0.35
        if T < t:
            continue
        k = ease_out(seg(T, t, t + 0.25), 2.5)
        x = 300 if i % 2 == 0 else 780
        y = 580 + (i // 2) * 230
        stamp(img, T, t, TOTAL + 1, n, cx=x, cy=y, fill=(255, 255, 255) if i < 3 else YEL, bg=DARK if i < 3 else RED,
              w=470, size=80, rot=-4 if i % 2 == 0 else 4)


def scorecards(img, T):
    for i, (t, name, col) in enumerate(((T_RICHT, "CHIMAEV", (30, 30, 36)), (T_ZWEI, "STRICKLAND", RED),
                                        (T_ZWEI + 0.35, "STRICKLAND", RED))):
        if T < t:
            continue
        k = ease_out(seg(T, t, t + 0.25), 2.5)
        im = Image.new("RGBA", (330, 230), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, 330, 230], radius=22, fill=(250, 248, 240, 245), outline=OUT, width=6)
        R_ = f"RICHTER {i + 1}"
        d.text((165 - d.textlength(R_, font=font("anton", 40)) / 2, 18), R_, font=font("anton", 40),
               fill=(110, 110, 120))
        f = fit_font(d, name, 70, 300)
        d.rounded_rectangle([14, 96, 316, 206], radius=16, fill=col)
        d.text((165 - d.textlength(name, font=f) / 2, 110), name, font=f, fill=(255, 255, 255))
        paste_c(img, im.rotate((-1) ** i * 3, expand=True, resample=Image.BICUBIC), 190 + i * 350,
                lerp(420, 520, k), k)


def overlays(img, T):
    name = shot_at(T)[1]
    if name == "reel":
        if T < T_NAME:
            RT.needle(img, T)
        if T < T_NAME + 0.3:
            RT.banner(img, T)
        stamp(img, T, T_AUS, T_GEG - 0.05, "AUSGEBROCHEN", cy=1300, fill=(255, 255, 255), bg=RED, w=860, size=130,
              rot=-4)
        stamp(img, T, T_GEG, T_DU - 0.05, "SEIN NÄCHSTER GEGNER:", cy=1300, fill=YEL, bg=DARK, w=920, size=96, rot=3)
        stamp(img, T, T_DU, T_KHQ - 0.1, "DU", cy=1300, fill=(255, 255, 255), bg=RED, w=420, size=220, rot=-5)
        if T >= T_NAME + 0.05:
            TP3.name_plate(img, T, "KHAMZAT CHIMAEV", "AUSGEBROCHEN:", T_NAME + 0.05, y=60)
        stamp(img, T, T_COOK, T_LIKE, "KOMPLETT COOKED", cy=1330, fill=YEL, bg=RED, w=900, size=120, rot=-4)
    elif name == "like":
        k = ease_out(seg(T, T_LIKE, T_LIKE + 0.3), 2.5)
        if T < T_FOLG:
            s = int(380 * k * (1 + 0.08 * math.sin(T * 9)))
            paste_c(img, DM.heart_img(max(8, s)), 540, 640)
            stamp(img, T, T_LIKE + 0.2, T_FOLG, "LIKE DA LASSEN", cy=900, fill=(255, 255, 255), bg=RED, w=760,
                  size=110, rot=-3)
        stamp(img, T, T_FOLG, T_BLEIB, "+ FOLGEN", cy=700, fill=(255, 255, 255), bg=RED, w=560, size=130, rot=3)
        stamp(img, T, T_BLEIB, T_DENN + 0.4, "BLEIB BIS ZUM ENDE", cy=600, fill=YEL, bg=DARK, w=860, size=104, rot=-3)
        stamp(img, T, 19.96, T_GEB, "ER WOLLTE AUFHÖREN?!", cy=600, fill=(255, 255, 255), bg=RED, w=900, size=96,
              rot=3)
    elif name == "heimat":
        TP3.chip(img, T, T_GEB + 0.1, "TSCHETSCHENIEN", "HEIMAT")
        stamp(img, T, 22.8, T_MIT19, "GEBOREN IN TSCHETSCHENIEN", cy=640, fill=YEL, bg=DARK, w=940, size=84, rot=-3)
    elif name == "schweden":
        TP3.chip(img, T, T_MIT19 + 0.1, "SCHWEDEN", "MIT 19")
        stamp(img, T, T_MIT19 + 0.1, T_NIEM, "MIT 19 NACH SCHWEDEN", cy=760, fill=(255, 255, 255), bg=(0, 90, 170),
              w=900, size=96, rot=-3)
        stamp(img, T, T_NIEM, T_MATTE, "KENNT NIEMANDEN", cy=760, fill=YEL, bg=DARK, w=820, size=104, rot=3)
        stamp(img, T, T_MATTE, T_JAHRE, "NUR EINE RINGERMATTE", cy=760, fill=(255, 255, 255), bg=RED, w=900, size=92,
              rot=-3)
        stamp(img, T, T_MEIST - 0.1, T_SPITZ, "SCHWEDISCHER MEISTER", cy=760, fill=(0, 60, 130), bg=(254, 204, 0),
              w=920, size=92, rot=-4)
    elif name == "wolf":
        stamp(img, T, T_SPITZ + 0.1, T_BORZ - 0.05, "SPITZNAME?", cy=560, fill=YEL, bg=DARK, w=640, size=110, rot=-3)
        stamp(img, T, T_BORZ, T_2020, "BORZ", cy=560, fill=(255, 255, 255), bg=RED, w=520, size=170, rot=-4)
        if T >= T_WOLF:
            wolf_badge(img, T, T_WOLF)
            stamp(img, T, T_WOLF + 0.1, T_2020, "= DER WOLF", cy=1260, fill=YEL, bg=DARK, w=700, size=120, rot=3)
    elif name in ("debut", "debut2"):
        TP3.chip(img, T, T_2020 + 0.15, "UFC-DEBÜT", "2020")
        if name == "debut":
            stamp(img, T, T_2020, T_DEB, "2020", cy=600, fill=YEL, bg=DARK, w=460, size=170, rot=-4)
            stamp(img, T, T_GEW + 0.1, T_ZEHN, "SIEG", cy=600, fill=(255, 255, 255), bg=GRN, w=440, size=170, rot=-4)
        else:
            if T < T_WIEDER + 0.45:
                counter(img, T, T_ZEHN, 40.3, 1, 10, 540, 640, size=190, fmt="+{:.0f} TAGE", col=YEL, label="SPÄTER")
            stamp(img, T, T_WIEDER + 0.5, T_SO, "WIEDER SIEG", cy=600, fill=(255, 255, 255), bg=GRN, w=720, size=130,
                  rot=3)
            stamp(img, T, T_SO, T_K3, "UFC-REKORD", cy=600, fill=YEL, bg=RED, w=720, size=140, rot=-4)
    elif name == "k3":
        stamp(img, T, T_K3, T_SCHLAG - 0.05, "KAMPF NR. 3", cy=600, fill=(255, 255, 255), bg=DARK, w=700, size=130,
              rot=-3)
        stamp(img, T, T_SCHLAG, T_S17 - 0.05, "EIN SCHLAG", cy=600, fill=YEL, bg=RED, w=700, size=140, rot=4)
        if T >= T_S17:
            counter(img, T, T_S17, T_S17 + 0.7, 0, 17, 540, 640, size=220, fmt="0:{:02.0f}", col=YEL,
                    label="SEKUNDEN")
        stamp(img, T, T_VORBEI, T_ALLE, "VORBEI", cy=900, fill=(255, 255, 255), bg=RED, w=600, size=150, rot=-5)
    elif name == "stopp":
        stamp(img, T, T_ALLE + 0.2, T_KRANK, "NICHT AUFZUHALTEN", cy=620, fill=YEL, bg=RED, w=900, size=110, rot=-4)
    elif name == "krank":
        stamp(img, T, T_KRANK + 0.9, T_MONAT, "KRANK", cy=600, fill=(255, 255, 255), bg=(60, 80, 140), w=520,
              size=160, rot=-4)
        stamp(img, T, T_MONAT, T_SCHREIBT - 0.1, "MONATELANG", cy=600, fill=YEL, bg=DARK, w=740, size=130, rot=3)
        if T >= T_SCHREIBT:
            post_card(img, T, T_SCHREIBT)
        stamp(img, T, T_LUFT, T_DOCH, "DIE UFC HÄLT DIE LUFT AN", cy=1180, fill=(255, 255, 255), bg=DARK, w=960,
              size=80, rot=-3)
    elif name == "zurueck":
        stamp(img, T, T_NEIN2, T_ZURUECK, "NEIN.", cy=620, fill=(255, 255, 255), bg=RED, w=520, size=170, rot=-4)
        stamp(img, T, T_ZURUECK, T_DRAN, "ICH KOMME ZURÜCK", cy=620, fill=YEL, bg=DARK, w=900, size=110, rot=3)
    elif name == "du":
        stamp(img, T, T_DRAN, T_BURNS - 0.05, "JETZT BIST DU DRAN", cy=600, fill=YEL, bg=DARK, w=900, size=100,
              rot=-3)
        if T_BURNS <= T < T_APRIL:
            TP3.name_plate(img, T, "GILBERT BURNS", "DU BIST", T_BURNS)
        stamp(img, T, T_BESTEN, T_APRIL - 0.05, "EINER DER BESTEN", cy=900, fill=YEL, bg=DARK, w=800, size=110, rot=4)
        if T >= T_APRIL:
            TP3.chip(img, T, T_APRIL, "APRIL 2022", "DU = BURNS")
    elif name == "faceoff":
        stamp(img, T, T_DENKEN + 0.2, T_MACHT, "ALLE DENKEN:", cy=600, fill=(255, 255, 255), bg=DARK, w=700, size=110,
              rot=-3)
        if T >= T_MACHT:
            counter(img, T, T_MACHT, 78.6, 0, 60, 540, 640, size=200, fmt="0:{:02.0f}", col=YEL, label="IN 1 MINUTE?")
    elif name == "burns":
        stamp(img, T, T_R1, T_R1 + 0.85, "RUNDE 1", cy=600, fill=(255, 255, 255), bg=RED, w=560, size=130, rot=-4)
        stamp(img, T, T_BODEN, T_STEH, "TAKEDOWN", cy=600, fill=YEL, bg=DARK, w=640, size=130, rot=3)
        stamp(img, T, T_STEH, T_R2 - 0.05, "DU STEHST AUF", cy=600, fill=(255, 255, 255), bg=GRN, w=760, size=120,
              rot=-3)
        stamp(img, T, T_R2, T_TRIFF - 0.05, "RUNDE 2", cy=600, fill=(255, 255, 255), bg=RED, w=560, size=130, rot=4)
        stamp(img, T, T_TRIFF + 0.1, T_WACK - 0.05, "VOLLTREFFER", cy=600, fill=YEL, bg=RED, w=700, size=130, rot=-5)
        stamp(img, T, T_WACK, T_HALLE - 0.05, "CHIMAEV WACKELT", cy=600, fill=(255, 255, 255), bg=RED, w=860,
              size=110, rot=3)
        stamp(img, T, T_HALLE, T_R3 - 0.05, "DIE HALLE STEHT", cy=600, fill=YEL, bg=DARK, w=820, size=110, rot=-3)
        stamp(img, T, T_R3, T_LEER - 0.05, "RUNDE 3", cy=600, fill=YEL, bg=RED, w=560, size=130, rot=-4)
        stamp(img, T, T_LEER, T_KEINER - 0.05, "BEIDE LEER", cy=600, fill=(255, 255, 255), bg=DARK, w=640, size=130,
              rot=3)
        stamp(img, T, T_KEINER, T_URTEIL, "KEINER FÄLLT", cy=600, fill=YEL, bg=DARK, w=700, size=130, rot=-3)
    elif name == "urteil":
        stamp(img, T, T_URTEIL, T_KZGEW - 0.05, "DAS URTEIL...", cy=600, fill=(255, 255, 255), bg=DARK, w=720,
              size=120, rot=-3)
        stamp(img, T, T_KZGEW, T_KNAPP - 0.05, "CHIMAEV GEWINNT", cy=600, fill=(255, 255, 255), bg=GRN, w=860,
              size=110, rot=3)
        stamp(img, T, T_KNAPP, T_ABER, "KNAPP", cy=600, fill=YEL, bg=RED, w=480, size=170, rot=-4)
        stamp(img, T, T_ABER + 0.3, T_LERNT, "AUCH ER IST NUR EIN MENSCH", cy=600, fill=(255, 255, 255), bg=DARK,
              w=960, size=80, rot=-3)
    elif name == "whit":
        stamp(img, T, T_LERNT + 0.1, T_2024 - 0.05, "ER LERNT DARAUS", cy=600, fill=YEL, bg=DARK, w=800, size=110,
              rot=-3)
        stamp(img, T, T_2024, T_WHIT - 0.05, "2024", cy=600, fill=YEL, bg=DARK, w=460, size=170, rot=-4)
        stamp(img, T, T_WHIT, T_ERSTE - 0.05, "ROBERT WHITTAKER", cy=600, fill=(255, 255, 255), bg=(30, 40, 90),
              w=860, size=110, rot=3)
        stamp(img, T, T_EHEM, T_ERSTE - 0.05, "EX-CHAMPION", cy=800, fill=YEL, bg=DARK, w=640, size=100, rot=-3)
        stamp(img, T, T_ERSTE, T_VORBEI2 - 0.05, "RUNDE 1", cy=600, fill=(255, 255, 255), bg=RED, w=560, size=130,
              rot=-4)
        stamp(img, T, T_VORBEI2, T_2025, "VORBEI", cy=600, fill=YEL, bg=RED, w=600, size=150, rot=-5)
    elif name == "ddp":
        stamp(img, T, T_2025, T_DDP - 0.05, "2025", cy=600, fill=YEL, bg=DARK, w=460, size=170, rot=-4)
        stamp(img, T, T_DDP, T_FUENF - 0.05, "DRICUS DU PLESSIS", cy=470, fill=(255, 255, 255), bg=(40, 130, 60),
              w=900, size=100, rot=3)
        stamp(img, T, T_DERCH, T_FUENF - 0.05, "DER CHAMPION", cy=670, fill=YEL, bg=DARK, w=700, size=100, rot=-3)
        if T >= T_FUENF:
            counter(img, T, T_FUENF, 116.9, 1, 5, 540, 640, size=200, fmt="RUNDE {:.0f}", col=YEL, label="AM BODEN")
    elif name == "champ":
        TP3.chip(img, T, T_CHAMP + 0.15, "UFC", "CHAMPION 2025")
        stamp(img, T, T_UFCCH, T_UNG - 0.05, "UFC-CHAMPION", cy=900, fill=YEL, bg=RED, w=820, size=130, rot=-4)
        stamp(img, T, T_UNG, T_KEINER2 - 0.05, "UNGESCHLAGEN", cy=900, fill=(255, 255, 255), bg=GRN, w=820, size=130,
              rot=3)
        stamp(img, T, T_KEINER2, T_BIS, "KEINER STOPPT IHN", cy=900, fill=YEL, bg=DARK, w=860, size=110, rot=-3)
    elif name == "mai":
        stamp(img, T, T_BIS, T_STRICK, "BIS MAI 2026...", cy=760, fill=(255, 255, 255), bg=RED, w=860, size=120,
              rot=-4)
    elif name == "strick":
        TP3.name_plate(img, T, "SEAN STRICKLAND", "MAI 2026", T_STRICK)
        stamp(img, T, T_DIST, T_WIED2, "VOLLE DISTANZ", cy=900, fill=YEL, bg=DARK, w=800, size=110, rot=3)
    elif name == "urteil2":
        stamp(img, T, T_WIED2, T_RICHT - 0.05, "WIEDER DAS URTEIL", cy=600, fill=(255, 255, 255), bg=DARK, w=880,
              size=100, rot=-3)
        if T < T_ERSTMAL:
            scorecards(img, T)
        stamp(img, T, T_GETEILT, T_ERSTMAL - 0.05, "GETEILTE ENTSCHEIDUNG", cy=900, fill=YEL, bg=RED, w=960, size=90,
              rot=-3)
        stamp(img, T, T_ERSTMAL, T_NEXT, "ERSTE NIEDERLAGE", cy=600, fill=(255, 255, 255), bg=RED, w=880, size=110,
              rot=-4)
    elif name == "end":
        if T < T_SCHICK:
            stamp(img, T, T_NEXT, T_SCHICK - 0.2, "WER ALS NÄCHSTES?", cy=330, fill=YEL, bg=RED, w=900, size=110,
                  rot=-3)
            candidates(img, T, T_GEGEN + 0.6)
            stamp(img, T, T_SCHREIB, T_SCHICK - 0.2, "IN DIE KOMMENTARE", cy=1060, fill=(255, 255, 255), bg=DARK,
                  w=860, size=96, rot=3)
        stamp(img, T, T_SCHICK, TOTAL + 1, "AN DEINEN FREUND SCHICKEN", cy=330, fill=YEL, bg=DARK, w=940, size=84,
              rot=-3)
        if T >= T_ENDNAME:
            TP3.name_plate(img, T, "KHAMZAT CHIMAEV", "BORZ · DER WOLF", T_ENDNAME, y=480, big=120)


# ================================================================== Untertitel
RED_WORDS = {"knast", "ausgebrochen", "du.", "khabib?", "nein.", "islam?", "fast.", "khamzat", "chimaev!", "cooked.",
             "like", "folg", "ende,", "aufhören.", "tschetschenien,", "schweden.", "niemanden,", "ringermatte.",
             "meister", "borz.", "wolf.", "gewinnt.", "wieder.", "zweimal", "siebzehn", "vorbei.", "aufzuhalten.",
             "krank.", "monatelang.", "auf.", "zurück.", "dran.", "burns,", "minute", "boden.", "hart.", "wackelt",
             "chimaev.", "steht.", "leer.", "fällt.", "urteil.", "knapp.", "mensch.", "whittaker,", "dricus",
             "champion.", "ungeschlagen.", "2026.", "strickland.", "entscheidung.", "verliert", "nächstes",
             "kommentare.", "freund,", "chimaev", "khamzat"}
FIX = {"UFC": "UFC", "Habib?": "Khabib?", "Ramsat": "Khamzat", "Shemayev!": "Chimaev!", "Shemayev": "Chimaev",
       "Shemayev.": "Chimaev.", "guckt.": "cooked.", "folgt": "folg", "Chechenien,": "Tschetschenien,",
       "Spitzname?": "Spitzname:", "Borts.": "Borz.", "Einschlag.": "Ein Schlag.", "17": "Siebzehn",
       "Undeschlagen.": "Ungeschlagen.", "Whitaker,": "Whittaker,", "Drikus": "Dricus", "Duplessis,": "du Plessis,",
       "Schreibt": "Schreib's", "schickt": "schick", "3.": "drei.", "19": "neunzehn"}
DROP = {142.86}


def load_words():
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    out = []
    for w in raw:
        if round(w["s"], 2) in DROP:
            continue
        s = w["w"]
        if out and s.startswith("-"):
            out[-1]["w"] += s
            out[-1]["t1"] = w["e"]
            out[-1]["red"] = out[-1]["red"] or "champion" in s.lower()
            continue
        s = FIX.get(s, s)
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": s.lower() in RED_WORDS})
    return out


GROUPS = None


def caption_y(T):
    return 1560


def frame(T):
    for m in (TP3.BG, RT.BG):
        m._SH.clear()
    name = shot_at(T)[1]
    img = E.to_pil(SCENES[name](T)).convert("RGBA")
    for t0, n in SHOTS[1:]:
        if t0 <= T < t0 + 0.07:
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 120)))
    overlays(img, T)
    if GROUPS:
        C.W = img.width
        C.captions(img, GROUPS, T, y=caption_y(T), size=100)
    DM.DC.parodie(img)
    return img.convert("RGB")


def set_work(work):
    """WORK (Schriften-Ordner) in allen geladenen Modulen setzen, auch in nicht registrierten Unter-Modulen."""
    seen = set()
    todo = [m for m in list(sys.modules.values()) if m is not None]
    todo += [RT, TP3]
    while todo:
        m = todo.pop()
        if id(m) in seen:
            continue
        seen.add(id(m))
        if hasattr(m, "WORK") and hasattr(m, "font"):
            m.WORK = work
        f = getattr(m, "__file__", "") or ""
        if "tiktok-" not in f and m not in (RT, TP3):
            continue
        for v in list(vars(m).values()):
            if type(v).__name__ == "module" and id(v) not in seen:
                todo.append(v)
    C.WORK = work


def _init(work):
    global GROUPS
    set_work(work)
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


# ================================================================== Ton
def audio(work):
    sys.path.insert(0, os.path.join(ROOT, "boxer_roulette"))
    import audio as A
    KS = RT.R._load("khsfx", os.path.join(ROOT, "khabib", "sfx.py"), os.path.join(ROOT, "khabib"))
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

    def slam():
        p_, t_ = A.punch(), KS.thud()
        m = max(len(p_), len(t_))
        return np.pad(p_, (0, m - len(p_))) * 0.8 + np.pad(t_, (0, m - len(t_))) * 0.6

    RT.R.reel_sfx(add, A, KS, tt, sweep, ding)
    for t in (T_AUS, T_GEG, T_DU, T_COOK):
        add(A.stamp_hit(), t, 0.6)
    add(A.boom(40, 1.2), T_DU, 0.6)
    add(ding(), T_LIKE + 0.2, 0.6)
    add(A.stamp_hit(), T_FOLG, 0.6)
    add(A.whoosh(0.5), T_DENN, 0.5)
    add(A.stamp_hit(), 19.96, 0.6)
    for t in (T_GEB, T_MIT19, T_NIEM, T_MATTE):
        add(A.whoosh(0.35), t, 0.4)
    for k in range(5):
        add(KS.thud(), T_JAHRE + 0.3 + k * 0.4, 0.4)
    add(ding(), T_MEIST, 0.7)
    add(A.stamp_hit(), T_BORZ, 0.8)
    add(A.boom(38, 1.6), T_WOLF, 0.7)
    add(A.bell(), T_DEB, 0.6)
    for t in (T_GEW + 0.1, T_WIEDER + 0.5):
        add(slam(), t, 0.6)
        add(ding(), t + 0.1, 0.5)
    for k in range(10):
        add(A.tick(), T_ZEHN + k * 0.09, 0.6)
    add(A.stamp_hit(), T_SO, 0.7)
    add(A.bell(), T_K3, 0.6)
    add(slam(), T_SCHLAG, 1.0)
    add(A.boom(44, 1.2), T_SCHLAG, 0.8)
    for k in range(17):
        add(A.tick(), T_S17 + k * 0.04, 0.5)
    add(KS.thud(), T_VORBEI, 0.9)
    add(A.stamp_hit(), T_ALLE + 0.2, 0.6)
    add(KS.drone(5.0, 45), T_KRANK, 0.5)
    add(KS.heartbeat(4, 60, 0.6), T_MONAT)
    for k in range(6):
        add(A.tick(), T_SCHREIBT + k * 0.25, 0.35)
    add(A.stamp_hit(), T_HOERE, 0.9)
    add(A.boom(34, 2.0), T_HOERE, 0.6)
    add(sweep(60, 400, 0.5, 0.4), T_NEIN2 - 0.4)
    add(A.boom(44, 1.2), T_NEIN2, 0.8)
    add(A.stamp_hit(), T_ZURUECK, 0.7)
    add(A.whoosh(0.5), T_DRAN, 0.6)
    add(A.stamp_hit(), T_BURNS, 0.7)
    for k in range(6):
        add(A.tick(), T_MACHT + 0.4 + k * 0.2, 0.5)
    add(A.bell(), T_R1, 0.7)
    add(slam(), T_BODEN + 0.2, 0.9)
    add(A.whoosh(0.4), T_STEH, 0.5)
    add(A.bell(), T_R2, 0.6)
    add(slam(), T_TRIFF + 0.15, 1.0)
    add(A.boom(44, 1.0), T_TRIFF + 0.15, 0.7)
    add(A.bell(), T_R3, 0.6)
    add(KS.heartbeat(3, 70, 0.5), T_LEER)
    add(KS.drone(1.6, 50), T_URTEIL, 0.5)
    add(ding(), T_KZGEW, 0.7)
    add(A.stamp_hit(), T_KNAPP, 0.7)
    add(A.whoosh(0.5), T_LERNT, 0.5)
    add(slam(), T_VORBEI2 - 0.4, 0.9)
    add(A.boom(44, 1.0), T_VORBEI2 - 0.4, 0.6)
    for k in range(5):
        add(A.bell(), T_FUENF + k * 0.5, 0.25)
    add(ding(), T_UFCCH, 0.8)
    add(A.stamp_hit(), T_UNG, 0.6)
    add(sweep(500, 60, 0.6, 0.5), T_BIS)
    add(KS.drone(2.4, 40), T_BIS, 0.6)
    add(A.stamp_hit(), T_STRICK, 0.7)
    add(KS.heartbeat(4, 80, 0.6), T_WIED2)
    for t in (T_RICHT, T_ZWEI, T_ZWEI + 0.35):
        add(A.stamp_hit(), t, 0.8)
    add(A.boom(38, 1.6), T_GETEILT, 0.8)
    add(KS.thud(), T_ERSTMAL, 0.8)
    add(A.whoosh(0.5), T_NEXT, 0.6)
    for k in range(4):
        add(A.stamp_hit(), T_GEGEN + 0.6 + k * 0.35, 0.5)
    add(ding(), T_SCHREIB, 0.6)
    add(A.stamp_hit(), T_SCHICK, 0.6)
    add(A.boom(40, 1.4), T_ENDNAME, 0.7)
    np.save(os.path.join(work, "sfx_only.npy"), sfx.astype(np.float32))   # für die Kurzfassung (short.py)
    mus = A.music(TOTAL)
    x = np.arange(n) / SR
    g = np.full(n, 0.42)
    for a, b, gg in ((9.75, T_NAME, 0.25), (T_KRANK, T_DOCH, 0.14), (T_WIED2, T_GETEILT, 0.18)):
        g = np.where((x >= a) & (x < b), gg, g)
    g *= np.minimum(1, (TOTAL - x) / 1.0)
    out = np.tanh((sfx * 0.85 + mus * g) * 0.95) * 0.85
    data = (np.stack([out, out], 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(work, "music_sfx.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print("music_sfx.wav")


def main():
    work = sys.argv[1]
    set_work(work)
    if "--audio" in sys.argv:
        audio(work)
        return
    dst = sys.argv[2]
    args = sys.argv[3:]
    jobs = int(args[args.index("--jobs") + 1]) if "--jobs" in args else 3
    if "--frames" in args:
        fl = [int(round(float(x) * FPS)) for x in args[args.index("--frames") + 1].split(",")]
    elif "--range" in args:
        i = args.index("--range")
        fl = list(range(int(float(args[i + 1]) * FPS), int(float(args[i + 2]) * FPS)))
    else:
        fl = list(range(int(TOTAL * FPS)))
    os.makedirs(dst, exist_ok=True)
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=_init, initargs=(work,), maxtasksperchild=150) as p:
        p.map(_job, todo, chunksize=1)
    print(len(todo), "Frames")


if __name__ == "__main__":
    main()
