"""Komponiert alle Frames für „UFC Roulette – Carlos Prates“ (2,5D-Look, virale Schnitte).

  python compose.py <work> <outframes> [--range a b] [--frames t1,t2,...] [--jobs N]

Gleiche Bausteine wie das Jon-Jones-Video. Neu: Taubaté (Mutter, Freunde), Muay-Thai-Training, vier
Niederlagen, Thailand, Zigarette, Contender Series, K.o.-Serie, Leon Edwards aus der Du-Sicht
(zwei Takedowns, dann die gerade Linke), Della Maddalena in Perth (Wadenkicks) und Titelkampf gegen Morales.
"""
import importlib.util
import json
import math
import os
import random
import sys
from multiprocessing import Pool

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


D = _load("idcompose", os.path.join(ROOT, "islam_dulatov", "compose.py"))
fx = D.fx
FM, K, M, C, P = D.FM, D.K, D.M, D.C, D.P
import fighters as F  # noqa: E402

W, H, FPS = C.W, C.H, C.FPS
RED, YEL, WHITE, GOLD = C.RED, C.YEL, C.WHITE, C.GOLD
TOTAL = 94.0
Frame, plate, flash, glow_spot = C.Frame, C.plate, C.flash, C.glow_spot
seg, ease, ease_out, lerp, clamp = C.seg, C.ease, C.ease_out, C.lerp, C.clamp
font, text_w, draw_spaced = C.font, C.text_w, C.draw_spaced
stamp, name_plate, round_chip, fact_box = C.stamp, C.name_plate, C.round_chip, C.fact_box
blink, guard, slide_in, shake_at, fall_angle = C.blink, C.guard, C.slide_in, C.shake_at, C.fall_angle
camera_flashes, confetti, fight = C.camera_flashes, C.confetti, C.fight
phone_lights, C_ring, impact_frame, speedlines = FM.phone_lights, D.C_ring, D.impact_frame, D.speedlines
C.REF = F.REF_UFC
GROUPS = None
CAM = None
GREEN_BR, YEL_BR = (20, 140, 60), (250, 205, 30)

# ------------------------------------------------------------------ Figuren
# Carlos Prates: groß und schlaksig, hellbraun, kurz rasiert, dünner Schnurrbart mit Kinnbart, tätowiert
CP_SKIN = (176, 122, 84)
CP_BASE = dict(skin=CP_SKIN, hair="buzz", hair_col=(22, 17, 14), beard="thin", beard_col=(26, 20, 16),
               height=1.86, build=0.86, mouth="flat", brows="angry", name="cp", tattoo_col=(48, 52, 62))
INK = ("chest_ink", "sleeve_L", "sleeve_R")
CP = F.mma(**CP_BASE, bottom_col=(20, 20, 24), band_col=YEL_BR, extras=INK)
CP_RED = P.spec(**dict(CP_BASE, name="cp_red", top="tracksuit", top_col=(120, 122, 128), top_col2=(150, 152, 158),
                       bottom="pants", bottom_col=(105, 107, 112), shoes=(30, 30, 32), eyes="red"))
CP_TEE = P.spec(**dict(CP_BASE, name="cp_tee", top="tshirt", top_col=(22, 22, 26), sleeve="short", bottom="pants",
                       bottom_col=(40, 42, 50), shoes=(240, 240, 240), extras=("sleeve_L", "sleeve_R")))
CP_KID = P.spec(**dict(CP_BASE, name="cp_kid", beard=None, height=1.45, build=0.78, top="tshirt", top_col=GREEN_BR,
                       sleeve="short", bottom="shorts", bottom_col=YEL_BR, shoes=(30, 30, 30), brows="normal",
                       mouth="flat"))
CP_TEEN = P.spec(**dict(CP_BASE, name="cp_teen", beard=None, height=1.75, build=0.8, top="bare",
                        bottom="shorts", bottom_col=(200, 30, 30), shoes=None, gloves=(200, 30, 30),
                        glove_cuff=(240, 240, 240), brows="angry"))
CP_TEEN["shoes"] = CP_SKIN
CP_YOUNG = F.mma(**dict(CP_BASE, name="cp_young", beard=None, build=0.82), bottom_col=(40, 40, 46),
                 band_col=(240, 240, 240))
CP_THAI = P.spec(**dict(CP_BASE, name="cp_thai", top="bare", bottom="shorts", bottom_col=(30, 60, 170),
                        shoes=None, gloves=(200, 30, 30), glove_cuff=(250, 205, 30), extras=INK))
CP_THAI["shoes"] = CP_SKIN
MOTHER = P.spec(skin=(186, 130, 92), hair="long", hair_col=(30, 22, 18), top="shirt", top_col=(230, 120, 60),
                sleeve="short", bottom="pants", bottom_col=(50, 60, 110), shoes=(240, 240, 240), height=1.62,
                build=0.95, mouth="smile", brows="normal", name="mother")
FRIENDS = [P.spec(skin=sk, hair="buzz", hair_col=(20, 16, 14), top="hoodie", top_col=tc, bottom="pants",
                  bottom_col=(40, 40, 46), shoes=(240, 240, 240), height=1.72, build=0.9, mouth="flat",
                  brows="angry", hat="cap" if i == 1 else None, hat_col=(20, 20, 24), name=f"friend{i}")
           for i, (sk, tc) in enumerate((((150, 100, 70), (40, 40, 44)), ((200, 150, 110), (120, 20, 20)),
                                         ((110, 72, 50), (30, 50, 90))))]
TRAINER = P.spec(skin=(200, 150, 110), hair="short", hair_col=(80, 80, 84), beard="trim", beard_col=(90, 90, 94),
                 top="tshirt", top_col=(20, 20, 24), sleeve="short", bottom="pants", bottom_col=(30, 30, 34),
                 shoes=(20, 20, 20), height=1.72, build=1.1, mouth="flat", brows="normal", name="trainer")
OPP_LOSS = [F.mma(skin=sk, hair=hs, hair_col=(30, 24, 20), beard=bd, height=1.84, build=1.15, bottom_col=bc,
                  band_col=(240, 240, 240), name=f"opl{i}")
            for i, (sk, hs, bd, bc) in enumerate(((P.SKIN["light"], "short", "stubble", (200, 30, 30)),
                                                   (P.SKIN["tan"], "buzz", "full", (30, 90, 200))))]
DWCS_OPP = F.mma(skin=P.SKIN["light"], hair="short", hair_col=(80, 55, 35), beard="stubble", height=1.82,
                 build=1.1, bottom_col=(240, 240, 240), band_col=(30, 30, 34), name="dwcs")
KO_OPPS = [F.mma(skin=sk, hair=hs, hair_col=hc, beard=bd, height=1.84, build=b, bottom_col=bc, band_col=(240, 240, 240),
                 name=f"ko{i}")
           for i, (sk, hs, hc, bd, b, bc) in enumerate((
               ((104, 66, 44), "buzz", (18, 14, 12), "stubble", 1.15, (200, 30, 30)),     # Giles
               (P.SKIN["pale"], "short", (150, 90, 45), "full", 1.1, (30, 90, 200)),       # Radtke
               (P.SKIN["light"], "short", (20, 16, 14), None, 1.12, (220, 30, 30)),        # Li Jingliang
               ((104, 66, 44), "buzz", (18, 14, 12), None, 1.05, (240, 240, 240)),         # Magny
           ))]
LE_BASE = dict(skin=(104, 66, 44), hair="buzz", hair_col=(18, 14, 12), beard="stubble", beard_col=(30, 22, 18),
               height=1.83, build=1.08, mouth="flat", brows="angry", name="le")
LE = F.mma(**LE_BASE, bottom_col=(245, 245, 245), band_col=(200, 30, 40))
JDM = F.mma(skin=P.SKIN["light"], hair="short", hair_col=(30, 24, 20), beard="trim", beard_col=(40, 30, 24),
            height=1.8, build=1.1, bottom_col=(20, 20, 24), band_col=(30, 120, 60), name="jdm")
MORALES = P.spec(skin=(190, 135, 95), hair="short", hair_col=(20, 16, 14), beard="trim", beard_col=(24, 18, 14),
                 top="tshirt", top_col=(245, 245, 245), sleeve="short", bottom="pants", bottom_col=(30, 30, 34),
                 shoes=(20, 20, 20), height=1.83, build=1.12, mouth="flat", brows="angry", name="morales")

# ------------------------------------------------------------------ Roulette
_order = [0, 3, 6, 2, 8, 10, 5, "CP", 7, 9, 11, 13, 4, 12]
_figs = F.roulette_fighters()
C.CELLS = [("PRATES", None) if o == "CP" else _figs[o] for o in _order]
C.N = len(C.CELLS)
N = C.N
TARGET = _order.index("CP")
SPIN_END = 4.4
REVEAL = 6.1
D.N, D.TARGET, D.SPIN_END, D.REVEAL = N, TARGET, SPIN_END, REVEAL


def roulette_pos(T):
    return ease_out(seg(T, 0.0, SPIN_END), 3.2) * (N + TARGET)


D.roulette_pos = roulette_pos


def header(img, sub, chip=None):
    C.pill(img, W / 2, 178, "UFC ROULETTE · CARLOS PRATES", 21)
    if sub:
        C.pill(img, W / 2, 218, sub, 19, dot=True)
    if chip:
        C.pill(img, W / 2, 258, chip, 15, fill=(10, 10, 10), outline=(200, 110, 45))


_stamp_t = []


def stamp_time():
    if not _stamp_t:
        _stamp_t.append(None)
        for i in range(int(REVEAL * FPS)):
            pos = roulette_pos(i / FPS)
            near = round(pos)
            if near % N == TARGET and abs(pos - near) < 0.3:
                _stamp_t[0] = i / FPS
                break
    return _stamp_t[0]


D.stamp_time = stamp_time


# ------------------------------------------------------------------ Details
def kick_leg(img, where, sp, target, k):
    """Bein vom Hüftpunkt der Figur zum Ziel; k=0..1 Ausholen."""
    if k <= 0:
        return
    x, y, ppm = where
    h = sp["height"] * ppm
    hx, hy = x, y - h * 0.47
    tx = lerp(hx + 0.15 * h, target[0], k)
    ty = lerp(y - h * 0.05, target[1], k)
    kx, ky = (hx + tx) / 2, min(hy, ty) - h * 0.06
    th = h * 0.09
    d = ImageDraw.Draw(img)
    d.line([(hx, hy), (kx, ky)], fill=P.OUT, width=int(th * 1.35))
    d.line([(hx, hy), (kx, ky)], fill=sp["bottom_col"], width=int(th * 1.1))
    d.line([(kx, ky), (tx, ty)], fill=P.OUT, width=int(th * 1.05))
    d.line([(kx, ky), (tx, ty)], fill=sp["skin"], width=int(th * 0.8))
    r = th * 0.55
    d.ellipse([tx - r * 1.3, ty - r, tx + r * 1.3, ty + r], fill=sp["skin"], outline=P.OUT, width=3)


def smoke(img, x, y, T, s=1.0):
    """Graue Rauchschwaden, die vom Punkt (x, y) aufsteigen."""
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for k in range(7):
        ph = (T * 0.55 + k / 7) % 1.0
        r = (10 + 46 * ph) * s
        cx = x + math.sin(ph * 5 + k) * 22 * s + ph * 30 * s
        cy = y - ph * 260 * s
        a = int(120 * (1 - ph) * min(1, ph * 6))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(215, 215, 220, a))
    img.alpha_composite(lay)


def year(img, s, T, t0, dur=1.3):
    if t0 <= T < t0 + dur:
        M.big_year(img, s, T - t0)


def win_ref(fr, T, t0, winner, loser, wa="Lfar", wb="Rfar"):
    """Ringrichter hebt die Hand des Siegers."""
    k = ease_out(seg(T, t0, t0 + 0.3))
    fr.add(winner, dict(la=(8, -10), ra=(lerp(45, 165, k), 10), mouth="grin", gaze=(0.5, 0), blink=blink(T)),
           fr.anchor(wa, 0.25))
    fr.add(loser, dict(la=(8, -10), ra=(8, -10), mouth="frown", brows="sad", gaze=(-0.5, -0.5), blink=blink(T)),
           fr.anchor(wb, -0.05))
    fr.add(C.REF, dict(la=(8, -10), ra=(lerp(45, 160, k), 0), mouth="flat"), fr.anchor("C2", 0.0), z=0)
    return fr.flush()


# ------------------------------------------------------------------ Szenen
def sc_roulette(T):
    return D.sc_roulette(T)


def sc_reveal(T):
    fr = Frame("cell", zoom=lerp(1.12, 1.26, ease(seg(T, REVEAL, 12.6))), center=(540, 1010))
    pose = dict(la=(25, -152), ra=(25, -152), bob=math.sin(T * 4) * 0.8, blink=False)
    if T > 7.5:
        k = ease_out(seg(T, 7.5, 7.8))
        pose["ra"] = (lerp(25, 120, k), lerp(-152, -100, k))
        pose["mouth"] = "teeth"
    fr.layer("broken")
    fr.add(CP_RED, pose, "out", tint=(1.0, 0.85, 0.85))
    fr.flush()
    img = fr.img
    C.beams(img, T)
    if T > 8.5:
        stamp(img, "KRANKENHAUS", W / 2, 1110, T - 8.5, size=72, angle=-7, dur=1.4)
    d = ImageDraw.Draw(img)
    k = min(1.0, (T - 10.0) / 0.12)
    if k > 0:
        fs_ = 92
        a, b = "CARLOS ", "PRATES"
        while True:
            f = font("mont", fs_)
            wa, wb = d.textlength(a, font=f), d.textlength(b, font=f)
            if wa + wb < W - 60:
                break
            fs_ -= 3
        x = W / 2 - (wa + wb) / 2
        y = 785
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        for s, col, xx in ((a, WHITE, x), (b, RED, x + wa)):
            ld.text((xx, y), s, font=f, fill=col, stroke_width=4, stroke_fill=(15, 0, 0))
        sc = 1 + 0.6 * (1 - k)
        if sc > 1.001:
            lay = lay.resize((int(W * sc), int(H * sc)), Image.BICUBIC)
            cx, cy = W / 2 * sc, (y + 40) * sc
            lay = lay.crop((int(cx - W / 2), int(cy - y - 40), int(cx - W / 2) + W, int(cy - y - 40) + H))
        lay.putalpha(lay.split()[3].point(lambda v: int(v * k)))
        img.alpha_composite(lay)
    if T >= 11.45:
        fs = font("mont", 30)
        s1, s2 = "„THE ", "NIGHTMARE“"
        w1, w2 = text_w(d, s1, fs, 8), text_w(d, s2, fs, 8)
        x = W / 2 - (w1 + w2) / 2
        draw_spaced(d, (x, 890), s1, fs, WHITE, 8, 2, (10, 0, 0))
        draw_spaced(d, (x + w1, 890), s2, fs, (255, 190, 60), 8, 2, (10, 0, 0))
    if T < REVEAL + 0.25:
        img = C.glitch(img, 1 - seg(T, REVEAL, REVEAL + 0.25))
        flash(img, 0.55 * (1 - seg(T, REVEAL, REVEAL + 0.25)), (255, 30, 30))
    return img


def sc_teaser(T):
    fr = Frame("cell", zoom=lerp(1.35, 1.6, ease(seg(T, 12.6, 18.1))), center=(540, 1000))
    pose = dict(la=(120, -60), ra=(120, -60), blink=blink(T), mouth="flat", brows="angry", gaze=(0, 0))
    fr.add(CP_RED, pose, "in", tint=(1.1, 1.05, 1.05))
    fr.flush()
    fr.layer("bars")
    img = fr.img
    flash(img, 0.18, (20, 40, 90))
    round_chip(img, "BLEIB BIS ZUM ENDE", T - 12.6, y=440, dur=1.5, col=WHITE)
    if T >= 15.1 and T < 17.1:
        round_chip(img, "2 EX-CHAMPIONS", T - 15.1, y=440, dur=2.0, col=YEL)
    stamp(img, "ZERSTÖRT", W / 2, 1080, T - 17.1, size=84, angle=-6)
    return img


def sc_taubate(T):
    t0, t1 = 18.1, 24.85
    k = seg(T, t0, t1)
    crime = T >= 22.35
    fr = Frame("taubate", zoom=lerp(1.05, 1.18, ease(k)), center=(540, 1120))
    if not crime:
        mum = T >= 20.15
        fr.add(CP_KID, dict(blink=blink(T), gaze=(-1, 0.3) if mum else (0, 0), la=(10, -30), ra=(10, -30),
                            mouth="smile" if mum else "flat"), fr.anchor("C", 0.35 if mum else 0.0), scale=0.95)
        if mum:
            q = ease_out(seg(T, 20.15, 20.5))
            fr.add(MOTHER, dict(blink=blink(T, 3), gaze=(1, -0.3), la=(20, -30), ra=(60, -10)),
                   fr.anchor("C", lerp(-1.8, -0.45, q)))
        fr.flush(tint=(1.05, 1.0, 0.95))
    else:
        q = ease_out(seg(T, 22.35, 22.8))
        fr.add(CP_KID, dict(blink=blink(T), gaze=(1, 0), la=(10, -30), ra=(10, -30), mouth="flat", brows="sad"),
               fr.anchor("C", -0.8), scale=0.95)
        for i, sp in enumerate(FRIENDS):
            fr.add(sp, dict(blink=blink(T, i * 3), gaze=(-1 if i == 0 else 0.4, 0), la=(15, -20), ra=(15, -20)),
                   fr.anchor("C", lerp(2.4, 0.15 + i * 0.55, q)))
        fr.flush(tint=(0.72, 0.72, 0.88))
    img = fr.img
    if T < 20.1:
        stamp(img, "TAUBATÉ", W / 2, 620, T - 18.25, size=96, angle=-5, col=WHITE, dur=1.0)
        if T >= 19.25:
            stamp(img, "BRASILIEN", W / 2, 620, T - 19.25, size=96, angle=-5, col=YEL, dur=0.85)
    elif not crime:
        round_chip(img, "NUR SEINE MUTTER", T - 20.2, y=440, dur=2.1, col=WHITE)
    else:
        round_chip(img, "FREUNDE VON DAMALS", T - 22.4, y=440, dur=1.8, col=WHITE)
        stamp(img, "KRIMINALITÄT", W / 2, 1080, T - 24.15, size=78, angle=-6, col=RED)
    return img


def sc_muaythai(T):
    t0, t1 = 24.85, 30.05
    k = seg(T, t0, t1)
    fr = Frame("gym_br", zoom=lerp(1.12, 1.24, ease(k)), center=(540, 1060))
    if T < 25.85:
        fr.add(MOTHER, dict(blink=blink(T, 3), gaze=(1, 0), la=(20, -30), ra=(100, -10)), fr.anchor("aj", -0.6))
        fr.add(CP_KID, dict(blink=blink(T), gaze=(-1, 0.3), la=(10, -30), ra=(10, -30), mouth="frown"),
               fr.anchor("aj", 0.35), scale=0.95)
        fr.flush(tint=(1.05, 1.0, 0.95))
    else:
        hits = [26.3, 26.6, 26.9, 27.35, 27.65, 28.2, 28.5]
        pa = C.punch_pose(guard(T), "R" if int(T * 3) % 2 else "L", C.punch_k(T, hits))
        pa.update(mouth="teeth", gaze=(1, 0), blink=blink(T))
        fr.add(CP_TEEN, pa, fr.anchor("aj"))
        fr.add(TRAINER, dict(la=(95, 15), ra=(95, -5), gaze=(-1, 0), blink=blink(T, 2), mouth="flat"),
               fr.anchor("coach"))
        fr.flush(tint=(1.05, 1.0, 0.95))
    img = fr.img
    if T >= 26.55:
        stamp(img, "MUAY THAI", W / 2, 620, T - 26.55, size=96, angle=-6, col=YEL, dur=1.3)
    if T >= 29.05:
        stamp(img, "SEINE RETTUNG", W / 2, 1080, T - 29.05, size=72, angle=-6, col=GOLD)
    return img


def sc_losses(T):
    t0, t1 = 30.05, 32.45
    fr = C_ring("oct_newark", T, t0, t1, 1.15, 1.28, shake=shake_at(T, [30.7, 31.35], 12))
    opp = OPP_LOSS[int(T * 1.6) % 2]
    fr.add(opp, dict(la=(lerp(25, 155, ease_out(seg(T, 30.4, 30.7))), 20), ra=(155, 20), mouth="grin",
                     blink=blink(T)), fr.anchor("C2", -0.3))
    fr.add(CP_YOUNG, dict(sit=True, head_dy=-2, mouth="frown", brows="sad", la=(18, -45), ra=(18, -45),
                          blink=True), fr.anchor("Rfar", 0.1, C.KNEE), shadow=False)
    fr.flush()
    img = C.gray(fr.img, (1.0, 0.95, 0.95))
    n = min(4, int(seg(T, 30.4, 31.6) * 4) + 1)
    C.counter(img, "NIEDERLAGEN", n, T - 30.4, y0=330, col=RED)
    if T >= 31.4:
        stamp(img, "VIERMAL", W / 2, 1080, T - 31.4, size=96, angle=-6, col=RED, dur=1.0)
    return img


def sc_thai(T):
    t0, t1 = 32.45, 36.85
    k = seg(T, t0, t1)
    fr = Frame("thai", zoom=lerp(1.1, 1.22, ease(k)), center=(540, 1080))
    kick = (T * 1.6) % 1.0
    pa = dict(la=(110, -60), ra=(110, -60), gaze=(1, 0), blink=blink(T), mouth="teeth", bob=math.sin(T * 6) * 1.0)
    fr.add(CP_THAI, pa, fr.anchor("C", -0.35))
    fr.flush(tint=(1.1, 0.98, 0.9))
    img = fr.img
    if kick < 0.45:
        wa = fr.anchor("C", -0.35)
        tgt = fr.anchor("C", 0.75)
        kick_leg(img, wa, CP_THAI, (tgt[0], tgt[1] - CP_THAI["height"] * tgt[2] * 0.55), math.sin(kick / 0.45 * math.pi))
    if T >= 33.35 and T < 34.4:
        stamp(img, "THAILAND", W / 2, 620, T - 33.35, size=100, angle=-6, col=YEL, dur=1.0)
    if T >= 34.45:
        n = min(6, int(seg(T, 34.45, 35.2) * 6) + 1)
        C.counter(img, "JAHRE", n, T - 34.45, y0=330, col=GOLD)
    if T >= 35.55:
        stamp(img, "OHNE SPONSOR", W / 2, 1080, T - 35.55, size=70, angle=-6, col=RED)
    return img


def sc_smoke(T):
    t0, t1 = 36.85, 40.35
    k = seg(T, t0, t1)
    ax, ay, ppm0 = plate("night").anc["aj"]
    fr = Frame("night", zoom=lerp(1.5, 1.7, ease(k)), center=(ax + 0.15 * ppm0, ay - 0.95 * ppm0))
    pose = dict(la=(10, -30), ra=(10, -30), gaze=(0.4, -0.2), blink=blink(T), mouth="flat", props=("cig",))
    where = fr.anchor("aj", 0.0)
    fr.add(CP_TEE, pose, where)
    fr.flush(tint=(0.95, 0.95, 1.05))
    img = fr.img
    x, y, ppm = where
    h = CP_TEE["height"] * ppm
    smoke(img, x + 0.075 * h, y - 0.86 * h, T, s=ppm / 300)
    glow_spot(img, x + 0.072 * h, y - 0.855 * h, 0.05 * h, (255, 120, 40), 0.5 + 0.3 * math.sin(T * 7))
    if T >= 37.4:
        round_chip(img, "BIS HEUTE", T - 37.4, y=440, dur=1.2, col=WHITE)
    if T >= 38.55:
        stamp(img, "SOGAR AM KAMPFTAG", W / 2, 1080, T - 38.55, size=52, angle=-6, col=YEL)
    return img


def sc_dwcs(T):
    t0, t1 = 40.35, 44.75
    ko = 41.15
    fr = C_ring("oct_dwcs", T, t0, t1, 1.12, 1.26, shake=shake_at(T, [ko], 18))
    if T < 43.25:
        down = T >= ko + 0.3
        fight(fr, T, CP, DWCS_OPP, hits_a=[40.6, 40.85, ko - 0.12], hits_b=[40.45], ref=True,
              extra_b=dict(blink=True, mouth="o", brows="sad") if T > ko else None, extra_a=dict(mouth="teeth"),
              down_b=down)
    else:
        k = ease_out(seg(T, 43.25, 43.55))
        fr.add(CP, dict(la=(lerp(25, 155, k), 20), ra=(lerp(25, 155, k), 20), mouth="grin", blink=blink(T)), "C2")
        fr.add(DWCS_OPP, dict(sit=True, head_dy=-2, mouth="frown", brows="sad", la=(18, -45), ra=(18, -45)),
               fr.anchor("Rfar", 0.1, C.KNEE), shadow=False)
        fr.flush()
    img = fr.img
    phone_lights(img, T, 230, 600, 90, 153)
    year(img, "2023", T, t0, 1.2)
    if ko <= T < ko + 0.1:
        img = impact_frame(img, 1 - (T - ko) / 0.1)
    if T >= 41.95 and T < 43.25:
        stamp(img, "CONTENDER SERIES", W / 2, 620, T - 41.95, size=64, angle=-6, col=WHITE, dur=1.3)
    if T >= 43.25:
        confetti(img, T, 43.25, gold=True, n=70)
        stamp(img, "UFC-VERTRAG", W / 2, 1080, T - 43.25, size=80, angle=-6, col=GOLD)
    return img


KO_T = [44.75, 45.55, 46.35, 47.15]
KO_RINGS = ["oct_vegas_r", "oct_dwcs", "oct_vegas_g", "oct_msg"]
KO_NAMES = [("TREVIN", "GILES"), ("CHARLES", "RADTKE"), ("LI", "JINGLIANG"), ("NEIL", "MAGNY")]


def sc_kos(T):
    i = max(j for j in range(4) if T >= KO_T[j])
    t0 = KO_T[i]
    t1 = KO_T[i] + 0.8 if i < 3 else 48.05
    hit = t0 + 0.28
    fr = C_ring(KO_RINGS[i], T, t0, t1, 1.18, 1.3, shake=shake_at(T, [hit], 18))
    opp = KO_OPPS[i]
    rot_b = fall_angle(T, hit + 0.06, side=-1, max_a=86, dur=0.3) if T >= hit + 0.06 else 0
    fight(fr, T, CP, opp, hits_a=[t0 + 0.08, hit], hits_b=[], rot_b=rot_b, extra_a=dict(mouth="teeth"),
          extra_b=dict(blink=True, mouth="o", brows="sad") if T > hit else None)
    img = fr.img
    phone_lights(img, T, 230, 600, 230, 160 + i, burst=1.0 if T > hit else 0.0)
    if hit <= T < hit + 0.08:
        img = impact_frame(img, 1 - (T - hit) / 0.08)
    name_plate(img, *KO_NAMES[i], T - t0, dur=0.75, size=56)
    stamp(img, "K.O.", W / 2, 1080, T - hit, size=110, angle=-7, dur=0.5)
    if T >= 46.9:
        C.counter(img, "SIEGE · ALLE K.O.", min(4, i + 1), T - 44.75, y0=1380, col=RED)
    return img


def sc_like(T):
    ax, ay, ppm = plate("oct_msg").anc["C2"]
    fr = Frame("oct_msg", zoom=lerp(1.3, 1.4, seg(T, 48.05, 52.05)), center=(ax, ay - 1.2 * ppm))
    fr.add(CP, dict(la=(150, 15), ra=(150, 15), mouth="teeth", blink=blink(T)), "C2")
    fr.flush()
    img = fr.img
    phone_lights(img, T, 230, 600, 200, 170)
    if T < 50.5:
        round_chip(img, "ÜBERSTEHST DU EINE RUNDE?", T - 48.05, y=330, dur=2.4, col=WHITE)
    FM.cta_like(img, T - 50.55, cy=620)
    return img


def sc_edwards(T):
    t0, t1 = 52.05, 59.95
    fr = Frame("spot", zoom=lerp(1.18, 1.32, ease(seg(T, t0, t1))), center=(540, 1060))
    k = ease_out(seg(T, 55.85, 56.2))
    pose = dict(la=(lerp(20, 150, k), 15), ra=(lerp(20, 150, k), 15), props=("beltup",) if k > 0.5 else (),
                mouth="flat", brows="angry", blink=blink(T), gaze=(0, 0))
    fr.add(LE, pose, fr.anchor("C"))
    fr.flush(tint=(1.15, 1.1, 1.05))
    img = fr.img
    if T < 52.15:
        flash(img, 1 - seg(T, 52.05, 52.15))
    if T < 53.95:
        round_chip(img, "UND JETZT BIST DU DRAN", T - 52.05, y=440, dur=1.9, col=WHITE)
    elif T < 55.85:
        round_chip(img, "DAS BIST DU", T - 53.95, y=440, dur=1.9, col=YEL)
    name_plate(img, "LEON", "EDWARDS", T - 54.55, dur=1.5, size=62)
    if T >= 55.85:
        confetti(img, T, 55.85, gold=True, n=40)
        round_chip(img, "EX-CHAMPION", T - 55.85, y=440, dur=1.0, col=GOLD)
    if T >= 58.35:
        stamp(img, "NOCH NIE K.O.", W / 2, 1080, T - 58.35, size=80, angle=-6, col=WHITE)
    return img


def sc_msg(T):
    t0, t1 = 59.95, 72.45
    td = [65.55, 66.05]
    punch, fall = 68.35, 69.35
    fr = C_ring("oct_msg", T, t0, t1, 1.12, 1.3, shake=shake_at(T, td + [punch, fall], 20))
    slow = 67.9 < T < 68.5
    if T < 65.5:
        fight(fr, T, CP, LE, hits_a=[64.0, 64.8], hits_b=[63.8, 64.4, 65.0], ref=True,
              extra_a=dict(mouth="flat"), extra_b=dict(mouth="teeth"))
    elif T < 66.85:
        # Takedowns: Edwards oben, Prates am Boden
        e = (T * 2.4) % 1.0
        fr.add(CP, dict(blink=blink(T), mouth="frown", brows="sad", gaze=(0, 1), la=(60, -40), ra=(60, -40)),
               fr.anchor("C2", 0.7), rot=88, shadow=False)
        fr.add(LE, dict(sit=True, head_dy=-1, la=(60, -90), ra=(lerp(60, 150, math.sin(e * math.pi)), -120),
                        mouth="teeth", brows="angry", gaze=(0.6, -1), blink=blink(T, 2)),
               fr.anchor("C2", -0.2, C.KNEE * 0.6))
        fr.add(C.REF, dict(la=(8, -10), ra=(8, -10), mouth="flat"), fr.anchor("Rfar", 0.3), z=0)
        fr.flush()
    elif T < 71.4:
        rot_b = fall_angle(T, fall, side=-1, max_a=86, dur=0.45) if T >= fall else (math.sin(T * 9) * 6 if T > punch else 0)
        ex_b = dict(blink=True, mouth="o", brows="sad") if T > punch else None
        fight(fr, T, CP, LE, hits_a=[67.4, punch - 0.1], hits_b=[67.1, 67.7], rot_b=rot_b,
              dx_b=-0.7 * ease_out(seg(T, fall, fall + 0.45)),
              extra_a=dict(mouth="teeth"), extra_b=ex_b, ref=True,
              ref_pose=dict(la=(90 + math.sin(T * 10) * 40, 0), ra=(90 - math.sin(T * 10) * 40, 0), mouth="open")
              if T > fall + 0.4 else None, ref_where=fr.anchor("C2", 0.4) if T > fall + 0.4 else "ref2")
    else:
        k = ease_out(seg(T, 71.4, 71.7))
        fr.add(CP, dict(la=(lerp(25, 155, k), 20), ra=(lerp(25, 155, k), 20), mouth="grin", blink=blink(T)),
               fr.anchor("Lfar", 0.1))
        fr.add(LE, dict(blink=True, mouth="o", brows="sad"), fr.anchor("Rfar", -0.15, -0.05), rot=86, shadow=False,
               scale=0.8)
        fr.flush()
    img = fr.img
    phone_lights(img, T, 230, 600, 230 if T < fall else 320, 171, burst=1.0 if T > fall else 0.0)
    camera_flashes(img, T, 120, 520, 26 if T > fall else 6, 77)
    if t0 <= T < 61.3:
        round_chip(img, "NOVEMBER 2025", T - t0, y=440, dur=1.3, col=WHITE)
        year(img, "2025", T, t0, 1.2)
    if 62.15 <= T < 63.65:
        round_chip(img, "MADISON SQUARE GARDEN", T - 62.15, y=440, dur=1.5, col=WHITE)
    if 63.65 <= T < 65.55:
        round_chip(img, "RUNDE 1 · GEHÖRT DIR", T - 63.65, y=440, dur=1.9, col=YEL)
    if 65.55 <= T < 66.85:
        stamp(img, "2 TAKEDOWNS", W / 2, 620, T - 65.55, size=80, angle=-6, col=WHITE, dur=1.3)
    if 66.85 <= T < 68.0:
        round_chip(img, "RUNDE 2", T - 66.85, y=440, dur=1.15)
    if slow:
        speedlines(img, T, 0.5)
    if punch <= T < punch + 0.1:
        img = impact_frame(img, 1 - (T - punch) / 0.1)
    stamp(img, "GERADE LINKE", W / 2, 1080, T - 68.05, size=78, angle=-7, dur=1.25)
    if T >= 69.35 and T < 69.95:
        stamp(img, "DU FÄLLST", W / 2, 620, T - 69.35, size=90, angle=-6, col=WHITE, dur=0.6)
    if T >= 69.95:
        stamp(img, "1. K.O.", W / 2, 620, T - 69.95, size=110, angle=-7, col=RED)
        if T >= 70.75:
            round_chip(img, "DEINER KARRIERE", T - 70.75, y=440, dur=1.7, col=WHITE)
    return img


def sc_perth(T):
    t0, t1 = 72.45, 82.75
    kicks = [78.15, 78.75, 79.45]
    stop = 81.95
    fr = C_ring("oct_perth", T, t0, t1, 1.12, 1.28, shake=shake_at(T, kicks + [stop], 18))
    kd = sum(1 for kk in kicks if T >= kk + 0.15)
    downs = [kk + 0.15 for kk in kicks]
    is_down = any(dt <= T < dt + 0.45 for dt in downs) or T >= 80.45
    if T < stop:
        fight(fr, T, CP, JDM, hits_a=[75.6, 76.4, 77.3, 80.8, 81.2, 81.6], hits_b=[75.2, 76.8, 77.6], ref=True,
              extra_a=dict(mouth="teeth"), extra_b=dict(blink=True, mouth="o", brows="sad") if kd else None,
              down_b=is_down)
    else:
        win_ref(fr, T, stop, CP, JDM)
    img = fr.img
    for kk in kicks:
        q = seg(T, kk - 0.2, kk) if T < kk + 0.25 else 1 - seg(T, kk + 0.25, kk + 0.45)
        if q > 0 and T < kk + 0.45:
            wa, wb = fr.anchor("Lfar"), fr.anchor("Rfar")
            calf = (wb[0] - 0.08 * wb[2], wb[1] - JDM["height"] * wb[2] * 0.14)
            kick_leg(img, wa, CP, calf, ease_out(q))
        if kk <= T < kk + 0.08:
            img = impact_frame(img, 1 - (T - kk) / 0.08)
    phone_lights(img, T, 230, 600, 230 if T < stop else 320, 181, burst=1.0 if T > stop else 0.0)
    camera_flashes(img, T, 120, 520, 24 if T > stop else 6, 83)
    if t0 <= T < 74.55:
        round_chip(img, "MAI 2026", T - t0, y=440, dur=2.0, col=WHITE)
        year(img, "2026", T, t0, 1.2)
    if 74.55 <= T < 75.05:
        stamp(img, "PERTH", W / 2, 620, T - 74.55, size=100, angle=-6, col=YEL, dur=0.5)
    name_plate(img, "JACK", "DELLA MADDALENA", T - 75.05, dur=1.75, size=50)
    if 76.85 <= T < 78.1:
        round_chip(img, "AUCH EX-CHAMPION", T - 76.85, y=440, dur=1.25, col=GOLD)
    if 78.1 <= T < 79.45:
        stamp(img, "WADENKICKS", W / 2, 1080, T - 78.1, size=80, angle=-6, col=RED, dur=1.35)
    if T >= 79.45 and T < stop:
        C.counter(img, "MAL AM BODEN", max(1, kd), T - 79.45, y0=330, col=RED)
    if 80.45 <= T < stop:
        round_chip(img, "RUNDE 3", T - 80.45, y=1500, dur=1.5)
    if T >= stop:
        stamp(img, "ABBRUCH", W / 2, 1080, T - stop, size=100, angle=-7, col=RED)
    return img


def sc_title(T):
    t0, t1 = 82.75, 87.4
    fr = Frame("presser", zoom=lerp(1.15, 1.28, ease(seg(T, t0, t1))), center=(540, 1080))
    mor = T >= 85.0
    fr.add(CP_TEE, dict(la=(10, -30), ra=(10, -30), mouth="flat", brows="angry", blink=blink(T),
                        gaze=(1 if mor else 0, 0)), fr.anchor("C", lerp(0.0, -0.45, ease(seg(T, 84.8, 85.2)))))
    if mor:
        q = ease_out(seg(T, 85.0, 85.4))
        fr.add(MORALES, dict(la=(10, -30), ra=(10, -30), mouth="flat", brows="angry", blink=blink(T, 3),
                             gaze=(-1, 0)), fr.anchor("C", lerp(1.8, 0.45, q)))
    fr.flush()
    img = fr.img
    camera_flashes(img, T, 120, 900, 18, 91)
    if T < 84.15:
        round_chip(img, "JANUAR 2027", T - 82.8, y=440, dur=1.35, col=WHITE)
    if T >= 84.15:
        x, y = W / 2, 650
        glow_spot(img, x, y, 220, (255, 210, 120), 0.45)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([x - 190, y - 40, x + 190, y + 40], radius=16, fill=(30, 26, 20), outline=P.OUT, width=4)
        d.ellipse([x - 70, y - 70, x + 70, y + 70], fill=(230, 180, 60), outline=P.OUT, width=5)
        d.ellipse([x - 42, y - 42, x + 42, y + 42], fill=(250, 215, 110), outline=(150, 100, 20), width=3)
        stamp(img, "TITELKAMPF", W / 2, 1080, T - 84.15, size=96, angle=-6, col=GOLD, dur=0.95)
    name_plate(img, "MICHAEL", "MORALES", T - 86.05, dur=1.3, size=62)
    if T >= 85.15 and T < 86.05:
        round_chip(img, "UNGESCHLAGEN", T - 85.15, y=440, dur=0.9, col=RED)
    return img


def sc_end(T):
    t0 = 87.4
    pos = N * 2 + TARGET - 6 + ease_out(seg(T, t0, t0 + 2.7), 2.5) * 6
    img = C.roulette_strip(T, pos)
    C.beams(img, T)
    M.title(img)
    flash(img, 0.45, (0, 0, 0))
    D.cta_end(img, T, 87.45, 89.05)
    if T < t0 + 0.1:
        flash(img, 1 - seg(T, t0, t0 + 0.1))
    if T > TOTAL - 0.4:
        flash(img, seg(T, TOTAL - 0.4, TOTAL), (0, 0, 0))
    return img


SHOTS = [
    (0.0, "roulette", sc_roulette, None),
    (REVEAL, "reveal", sc_reveal, None),
    (12.6, "teaser", sc_teaser, None),
    (18.1, "taubate", sc_taubate, ("TAUBATÉ · BRASILIEN", "KINDHEIT")),
    (24.85, "muaythai", sc_muaythai, ("TAUBATÉ · BRASILIEN", "VALE TOP TEAM")),
    (30.05, "losses", sc_losses, ("MMA-ANFÄNGE", None)),
    (32.45, "thai", sc_thai, ("THAILAND", "FAST 6 JAHRE")),
    (36.85, "smoke", sc_smoke, None),
    (40.35, "dwcs", sc_dwcs, ("LAS VEGAS · 2023", "CONTENDER SERIES")),
    (44.75, "kos", sc_kos, ("UFC · 2024–2025", None)),
    (48.05, "like", sc_like, None),
    (52.05, "edwards", sc_edwards, ("DU-PERSPEKTIVE", None)),
    (59.95, "msg", sc_msg, ("NEW YORK · 15.11.2025", "UFC 322")),
    (72.45, "perth", sc_perth, ("PERTH · 02.05.2026", "MAIN EVENT")),
    (82.75, "title", sc_title, ("JANUAR 2027", None)),
    (87.4, "end", sc_end, None),
]


def shot_at(T):
    cur = SHOTS[0]
    for s in SHOTS:
        if T >= s[0]:
            cur = s
    return cur


def header_for(name):
    for t0, n, fn, hd in SHOTS:
        if n == name:
            return hd
    return None


RED_WORDS = {"ausgebrochen", "du.", "krankenhaus", "prates", "prates.", "nightmare", "zerstört.", "brasilien.",
             "kriminalität.", "rettung.", "viermal.", "thailand.", "sponsor.", "kampftag.", "ufc-vertrag.", "k.o.",
             "like", "dran.", "edwards,", "gegangen.", "garden.", "takedowns.", "linke.", "fällst.", "karriere.",
             "maddalena,", "wade.", "boden.", "abbruch.", "titel", "morales.", "speicher", "video", "freund,"}
FIX = {"Pratis": "Prates", "Tauberté": "Taubaté", "KO.": "K.o.", "KO": "K.o.", "linke.": "Linke.",
       "Take-downs.": "Takedowns.", "fällst": "fällst.", "Thai": "Thai-", "Training.": "Training."}


def load_words():
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    merged = []
    for w in raw:
        w = dict(w)
        if merged and w["w"].startswith("-"):
            merged[-1]["w"] += w["w"]
            merged[-1]["e"] = w["e"]
            continue
        if w["w"] in ("–", "-"):
            continue
        merged.append(w)
    out = []
    for w in merged:
        s = FIX.get(w["w"], w["w"])
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": s.lower() in RED_WORDS})
    # „Muay Thai- Training.“ -> „Muay-Thai-Training.“
    for i in range(len(out) - 1):
        if out[i]["w"] == "Thai-" and out[i + 1]["w"] == "Training.":
            out[i]["w"] = "Thai-Training."
            out[i]["t1"] = out[i + 1]["t1"]
            out[i + 1]["w"] = ""
    return [w for w in out if w["w"]]


# ------------------------------------------------------------------ Kamera
HITS = ((8.5, 1.2), (10.0, 1.0), (11.45, 0.6), (15.1, 0.6), (17.1, 0.9), (18.25, 0.7), (19.25, 0.7), (24.15, 0.9),
        (26.55, 0.8), (29.05, 0.8), (30.7, 0.8), (31.4, 1.0), (33.35, 0.8), (35.55, 0.7), (38.55, 0.8),
        (41.15, 1.4), (41.95, 0.6), (43.25, 1.0), (45.03, 1.0), (45.83, 1.0), (46.63, 1.0), (47.43, 1.0),
        (54.55, 0.6), (55.85, 0.7), (58.35, 0.9), (65.55, 1.0), (66.05, 1.0), (68.35, 2.0), (69.35, 1.2),
        (69.95, 1.2), (74.55, 0.7), (78.15, 1.0), (78.75, 1.0), (79.45, 1.2), (81.95, 1.2), (84.15, 1.0),
        (86.05, 0.6))


def build_cam():
    cam = fx.Cam(W, H)
    cam.punch(0.03, 0.22, 0.55)
    cam.shake(0.03, 10, 0.4)
    prev = None
    for i in range(int(SPIN_END * FPS) + 2):
        T = i / FPS
        cell = math.floor(roulette_pos(T) + 0.5)
        if prev is not None and cell != prev and T > 2.4:
            cam.punch(T, 0.025, 0.12)
        prev = cell

    def strip_blur(img, T):
        if T >= SPIN_END:
            return img
        v = (roulette_pos(T + 1 / FPS) - roulette_pos(T)) * 290
        return fx.motion_blur(img, min(55, v * 0.3), region=(300, 960)) if v > 6 else img
    cam.dyn.append(strip_blur)
    st = stamp_time()
    if st:
        cam.hit(st, 0.7)
    cam.zblur(REVEAL - 0.45, REVEAL, 0.35)
    cam.hit(REVEAL, 1.3)
    cam.pulse(REVEAL, a=0.5, dur=0.6)
    for w in [w for g in GROUPS for w in g]:
        s = w["w"].lower()
        if s.startswith("bruder"):
            cam.hit(w["t0"], 0.6)
        elif w["red"] and w["t0"] > REVEAL:
            cam.punch(w["t0"], 0.035, 0.18)
    for t0, name, fn, hd in SHOTS:
        if t0 > REVEAL + 0.1 and name not in ("end",):
            cam.whip(t0, 70)
            cam.shake(t0, 8, 0.2)
    for t in KO_T[1:]:
        cam.whip(t, 60)
    for t, s in HITS:
        cam.hit(t, s)
    for t in (41.15, 68.35, 78.15, 81.95):
        cam.pulse(t, a=0.45, dur=0.5)
    cam.zblur(67.9, 68.35, 0.2)
    return cam


def render_frame(args):
    try:
        _render_frame(args)
    except Exception:
        import traceback
        print("FEHLER bei", args[0] / FPS, traceback.format_exc()[-1200:], flush=True)


def _render_frame(args):
    i, dst = args
    if os.path.exists(dst):
        return
    T = i / FPS
    t0, name, fn, _ = shot_at(T)
    img = fn(T)
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    if name in ("roulette", "reveal"):
        r = random.Random(i)
        if r.random() < 0.08 or (1.92 <= T < 2.0) or (i in (2, 3)):
            C.lightning(img, i, r.uniform(0.6, 1.0))
            flash(img, 0.12, (255, 60, 60))
    img = CAM.apply(img, T)
    hd = header_for(name)
    if hd:
        header(img, *hd)
    if name == "roulette":
        C.captions(img, GROUPS, T, y=1090, size=58)
    elif name == "reveal":
        C.captions(img, GROUPS, T, y=960, size=58)
    elif name in ("end", "like"):
        C.captions(img, GROUPS, T, y=1060, size=60)
    else:
        C.captions(img, GROUPS, T)
    warm = 0.6 if name in ("roulette", "reveal", "teaser") else (0.3 if name in ("losses", "smoke") else 1.0)
    out = C.grade(img, i, warm=warm)
    out.save(dst, compress_level=1)


def init(work):
    global GROUPS, CAM
    C.WORK = work
    GROUPS = C.caption_groups(load_words())
    CAM = build_cam()


def main():
    work, dst = sys.argv[1:3]
    a, b = 0, int(TOTAL * FPS)
    jobs = 4
    args = sys.argv[3:]
    if "--range" in args:
        i = args.index("--range")
        a, b = int(float(args[i + 1]) * FPS), int(float(args[i + 2]) * FPS)
    if "--jobs" in args:
        jobs = int(args[args.index("--jobs") + 1])
    if "--frames" in args:
        fl = [int(round(float(x) * FPS)) for x in args[args.index("--frames") + 1].split(",")]
    else:
        fl = list(range(a, b))
    os.makedirs(dst, exist_ok=True)
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=init, initargs=(work,)) as p:
        p.map(render_frame, todo, chunksize=4)
    print(f"{len(todo)} Frames")


if __name__ == "__main__":
    main()
