"""Komponiert alle Frames für „UFC Roulette – Islam Makhachev“ (2,5D-Look, virale Schnitte).

  python compose.py <work> <outframes> [--range a b] [--frames t1,t2,...] [--jobs N]

Nutzt die Bausteine des Dulatov-Videos (D: Kamera-Effekte, Einschlag-Frames, Blut, CTA) und
darüber Mayweather (FM), Khabib (K), McGregor (M) und Joshua (C). Neu: Kopfkick mit Bein,
Würgegriff am Boden, zwei Gürtel, Siegeszähler bis 16, Rückblende in Grau.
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
TOTAL = 129.6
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

# ------------------------------------------------------------------ Figuren
IM_BASE = dict(skin=(214, 170, 136), hair="buzz", hair_col=(22, 17, 14), beard="stubble", beard_col=(28, 22, 18),
               height=1.78, build=1.08, mouth="flat", brows="angry", name="islam")
IM = F.mma(**IM_BASE, bottom_col=(20, 20, 24), band_col=(30, 120, 60))
IM_BELTS = F.mma(**IM_BASE, bottom_col=(20, 20, 24), band_col=(30, 120, 60))
IM_RED = P.spec(**dict(IM_BASE, top="tracksuit", top_col=(120, 122, 128), top_col2=(150, 152, 158), bottom="pants",
                       bottom_col=(105, 107, 112), shoes=(30, 30, 32), eyes="red"))
IM_KID = P.spec(**dict(IM_BASE, beard=None, height=1.3, build=0.8, top="tshirt", top_col=(200, 40, 40), sleeve="short",
                       bottom="pants", bottom_col=(50, 50, 60), shoes=(30, 30, 34), brows="normal", mouth="teeth",
                       name="ikid"))
KH_KID = K.KID
KH_SUIT = K.KH_SUIT
ABDUL = dict(K.FATHER, name="abdul")
MARTINS = F.mma(skin=P.SKIN["tan"], hair="buzz", hair_col=(25, 20, 16), beard="goatee", bottom_col=(250, 210, 30),
                band_col=(30, 140, 60), height=1.75, build=1.05, name="martins")
OLIVEIRA = F.mma(skin=P.SKIN["tan"], hair="short", hair_col=(22, 18, 15), beard="goatee", bottom_col=(20, 20, 24),
                 band_col=(250, 210, 30), height=1.78, build=0.98, extras=("tattoo",), name="oliveira")
VOLK = F.mma(skin=P.SKIN["pale"], hair="short", hair_col=(110, 80, 50), bottom_col=(30, 60, 170),
             band_col=(240, 240, 240), height=1.68, build=1.15, extras=("tattoo",), name="volk")
POIRIER = F.POIRIER
DELLA = F.mma(skin=P.SKIN["pale"], hair="short", hair_col=(40, 30, 22), beard="stubble", beard_col=(60, 45, 30),
              bottom_col=(30, 120, 60), band_col=(250, 200, 30), height=1.80, build=1.05, name="della")
GARRY = F.mma(skin=P.SKIN["light"], hair="short", hair_col=(25, 20, 16), beard="stubble", bottom_col=(245, 245, 245),
              band_col=(30, 140, 60), height=1.91, build=1.0, name="garry")
VICT = [F.mma(skin=P.SKIN[sk], hair=hs, hair_col=(40, 30, 22), beard=bd, bottom_col=c, band_col=(240, 240, 240),
              height=1.78, build=1.05, name=f"v{i}")
        for i, (sk, hs, bd, c) in enumerate((("light", "short", None, (30, 70, 200)),
                                             ("brown", "buzz", "stubble", (200, 30, 30)),
                                             ("pale", "blond", "stubble", (230, 180, 30))))]

# ------------------------------------------------------------------ Roulette
_order = [0, 3, 6, 1, 8, 2, 10, 4, 12, "IM", 5, 7, 9, 11, 13]
_figs = F.roulette_fighters()
_figs[0] = ("McGREGOR", F.mma(**dict(F.MC_BASE, brows="angry"), bottom_col=(24, 24, 28), band_col=F.GREEN,
                              extras=("tattoo",)))
C.CELLS = [("MAKHACHEV", None) if o == "IM" else _figs[o] for o in _order]
C.N = len(C.CELLS)
N = C.N
TARGET = _order.index("IM")
SPIN_END = 4.4
REVEAL = 6.1
D.N, D.TARGET, D.SPIN_END, D.REVEAL = N, TARGET, SPIN_END, REVEAL


def roulette_pos(T):
    return ease_out(seg(T, 0.0, SPIN_END), 3.2) * (N + TARGET)


D.roulette_pos = roulette_pos


def header(img, sub, chip=None):
    C.pill(img, W / 2, 178, "UFC ROULETTE · MAKHACHEV", 21)
    if sub:
        C.pill(img, W / 2, 218, sub, 19, dot=True)
    if chip:
        C.pill(img, W / 2, 258, chip, 15, fill=(10, 10, 10), outline=(200, 110, 45))


# ------------------------------------------------------------------ Details
def kick_leg(img, where, sp, target, k, col=None):
    """Hohes Bein vom Hüftpunkt der Figur zum Ziel (Kopf des Gegners); k=0..1 Ausholen."""
    if k <= 0:
        return
    x, y, ppm = where
    h = sp["height"] * ppm
    hx, hy = x, y - h * 0.47
    tx = lerp(hx + 0.15 * h, target[0], k)
    ty = lerp(y - h * 0.05, target[1], k)
    kx, ky = (hx + tx) / 2, min(hy, ty) - h * 0.06
    th = h * 0.09
    skin = sp["skin"]
    d = ImageDraw.Draw(img)
    short = sp["bottom_col"]
    d.line([(hx, hy), (kx, ky)], fill=P.OUT, width=int(th * 1.35))
    d.line([(hx, hy), (kx, ky)], fill=short, width=int(th * 1.1))
    d.line([(kx, ky), (tx, ty)], fill=P.OUT, width=int(th * 1.05))
    d.line([(kx, ky), (tx, ty)], fill=skin, width=int(th * 0.8))
    r = th * 0.55
    d.ellipse([tx - r * 1.3, ty - r, tx + r * 1.3, ty + r], fill=skin, outline=P.OUT, width=3)


def ground_choke(fr, T, top, bottom, t_tap, tint=None, dx=0.0):
    """Würgegriff am Boden: Gegner liegt, Islam sitzt dahinter, Gegner klopft ab."""
    tap = t_tap <= T < t_tap + 1.0
    bp = dict(blink=blink(T), mouth="o", brows="sad", gaze=(0, 1), la=(8, -10),
              ra=((100 + 50 * math.sin(T * 30)) if tap else 40, 0))
    fr.add(bottom, bp, fr.anchor("C2", 0.75 + dx), rot=88, shadow=False)
    tp = dict(sit=True, head_dy=-1, la=(60, -90), ra=(60, -90), mouth="teeth", brows="angry", gaze=(0.6, -1),
              blink=blink(T, 2), bob=math.sin(T * 9) * 0.8)
    fr.add(top, tp, fr.anchor("C2", -0.25 + dx, C.KNEE * 0.6))
    fr.add(C.REF, dict(gaze=(1, 0.5), la=(90, 0) if T > t_tap + 0.3 else (8, -10),
                       mouth="open" if T > t_tap + 0.3 else "flat"), "ref2", z=-1)
    return fr.flush(tint=tint)


def win_counter(img, T, t0, t1, a, b, label="SIEGE IN FOLGE", y0=330):
    if T < t0:
        return
    v = a + int(round(seg(T, t0, t1) * (b - a)))
    C.counter(img, label, v, T - t0, y0=y0)


# ------------------------------------------------------------------ Szenen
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


def sc_roulette(T):
    return D.sc_roulette(T)


def sc_reveal(T):
    fr = Frame("cell", zoom=lerp(1.12, 1.26, ease(seg(T, REVEAL, 12.16))), center=(540, 1010))
    pose = dict(la=(25, -152), ra=(25, -152), bob=math.sin(T * 4) * 0.8, blink=False)
    if T > 8.6:
        k = ease_out(seg(T, 8.6, 8.9))
        pose["ra"] = (lerp(25, 120, k), lerp(-152, -100, k))
        pose["mouth"] = "teeth"
    fr.layer("broken")
    if T >= 11.04:
        k = ease_out(seg(T, 11.04, 11.25))
        K.dagestan_flag(fr.img, W / 2, 245 - 30 * (1 - k), 130 * (0.5 + 0.5 * k))
    fr.add(IM_RED, pose, "out", tint=(1.0, 0.85, 0.85))
    fr.flush()
    img = fr.img
    C.beams(img, T)
    if T > 7.9:
        stamp(img, "ULTRA COOKED", W / 2, 1110, T - 7.98, size=62, angle=-7, dur=1.6)
    d = ImageDraw.Draw(img)
    k = min(1.0, (T - 9.64) / 0.12)
    if k > 0:
        fs_ = 84
        a, b = "ISLAM ", "MAKHACHEV"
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
    if T >= 11.04:
        fs = font("mont", 27)
        s1, s2 = "AUS ", "DAGESTAN"
        w1, w2 = text_w(d, s1, fs, 6), text_w(d, s2, fs, 6)
        x = W / 2 - (w1 + w2) / 2
        draw_spaced(d, (x, 885), s1, fs, WHITE, 6, 2, (10, 0, 0))
        draw_spaced(d, (x + w1, 885), s2, fs, (80, 150, 255), 6, 2, (10, 0, 0))
    if T < REVEAL + 0.25:
        img = C.glitch(img, 1 - seg(T, REVEAL, REVEAL + 0.25))
        flash(img, 0.55 * (1 - seg(T, REVEAL, REVEAL + 0.25)), (255, 30, 30))
    return img


def sc_teaser(T):
    """Niemand hält ihn auf: Gegner fliegen nacheinander um, am Ende „WUNDER?“."""
    hits = [12.6, 13.4, 14.2, 15.0]
    idx = min(sum(1 for h in hits if T >= h - 0.4), len(hits) - 1)
    fr = C_ring("oct_empty", T, 12.16, 17.76, 1.14, 1.18, shake=shake_at(T, hits, 14))
    v = VICT[idx % 3]
    h = hits[idx]
    rot_b = fall_angle(T, h, side=-1, max_a=86, dur=0.25) if T >= h - 0.05 else 0
    fight(fr, T, IM, v, hits_a=[h - 0.12], rot_b=rot_b, dx_b=(slide_in(T, h - 0.4, 2.4, 0.2) if idx else 0.0) - 0.75 * ease(seg(T, h, h + 0.25)),
          extra_b=dict(blink=True, mouth="o") if T > h else None, extra_a=dict(mouth="teeth"))
    img = C.gray(fr.img, (1.05, 0.92, 0.85))
    K.dust(img, T, W / 2, 0, 900, 60)
    for x in hits:
        if x < T < x + 0.07:
            flash(img, 0.4)
    stamp(img, "WUNDER?", W / 2, 620, T - 16.6, size=90, angle=-6)
    return img


def sc_village(T):
    pan = ease(seg(T, 17.76, 23.6))
    fr = Frame("dagestan", zoom=lerp(1.05, 1.2, pan), center=(lerp(540, 520, pan), lerp(980, 1080, pan)))
    walk = 0.25 * (T - 17.76)
    fr.add(IM_KID, dict(walk=T * 1.6, blink=blink(T), gaze=(1, 0), mouth="teeth"), fr.anchor("C", -0.9 + walk))
    fr.add(KH_KID, dict(walk=T * 1.6 + 0.5, blink=blink(T, 2), gaze=(-1, 0), mouth="teeth"),
           fr.anchor("C", -0.35 + walk))
    fr.flush(tint=(0.97, 0.99, 1.05))
    img = fr.img
    K.snowfall(img, T, 140, 50, 1)
    if T < 19.5:
        stamp(img, "DAGESTAN", W / 2, 620, T - 17.76, size=60, angle=-5, col=WHITE, dur=1.5)
    if T >= 19.54:
        round_chip(img, "5 MINUTEN ENTFERNT", T - 19.54, y=440, dur=2.0, col=WHITE)
    name_plate(img, "KHABIB", "NURMAGOMEDOV", T - 20.24, dur=1.7, size=54)
    if T >= 22.62:
        round_chip(img, "GLEICHE SCHULE", T - 22.62, y=440, dur=1.0, col=YEL)
    return img


def sc_gym(T):
    fr = Frame("gym_dag", zoom=lerp(1.05, 1.18, ease(seg(T, 23.6, 29.62))), center=(560, 1020))
    hits = [27.72, 28.0, 28.3, 28.6, 28.9, 29.2]
    kp = C.punch_pose(guard(T), "R" if int(T * 3.3) % 2 else "L", C.punch_k(T, hits, 0.14))
    kp.update(gaze=(1, 0), mouth="teeth", brows="angry")
    fr.add(dict(IM_KID, gloves=(200, 25, 25)), kp, fr.anchor("C", -0.45))
    kp2 = C.punch_pose(guard(T, 1.2), "L", C.punch_k(T, [h + 0.15 for h in hits], 0.14))
    kp2.update(gaze=(-1, 0), mouth="teeth", brows="angry")
    fr.add(dict(KH_KID, gloves=(30, 60, 170)), kp2, fr.anchor("C", 0.45))
    if T >= 24.6:
        fr.add(ABDUL, dict(la=(95, 10) if T > 27.5 else (30, -40), ra=(95, 10), gaze=(0.2, 0), blink=blink(T, 3),
                           mouth="open" if T > 27.6 else "flat"), fr.anchor("back", 1.1 - slide_in(T, 24.6, 1.5, 0.4)))
    fr.flush(tint=(1.0, 0.94, 0.86))
    img = fr.img
    if T < 24.6:
        round_chip(img, "GLEICHES GYM", T - 23.68, y=440, dur=0.9, col=YEL)
    name_plate(img, "ABDULMANAP", "NURMAGOMEDOV", T - 25.3, dur=2.2, size=52)
    stamp(img, "HART", W / 2, 1060, T - 27.72, size=70, angle=-6, dur=0.7)
    if T >= 28.44:
        n = 1 + int(seg(T, 28.44, 29.6) * 3649)
        round_chip(img, f"TAG {n}", 0.3, y=440, dur=5, col=WHITE)
    return img


def sc_debut(T):
    loss = 37.04
    if T < 34.16:
        fr = C_ring("oct_houston", T, 29.62, 34.16, 1.14, 1.2, shake=shake_at(T, [32.6], 12))
        rot_b = fall_angle(T, 32.6, side=-1, max_a=86, dur=0.3) if T >= 32.55 else 0
        fight(fr, T, IM, VICT[0], hits_a=[32.48], rot_b=rot_b, extra_b=dict(blink=True, mouth="o") if T > 32.6 else None)
        img = fr.img
        phone_lights(img, T, 240, 600, 110, 101)
        if T < 30.96:
            M.big_year(img, "2015", T - 29.62)
        round_chip(img, "ERSTE UFC-KÄMPFE", T - 30.96, y=440, dur=2.2, col=WHITE)
        return img
    fr = C_ring("oct_houston", T, 34.16, 40.82, 1.14, 1.24, shake=shake_at(T, [loss], 20))
    rot_a = fall_angle(T, loss, side=-1, max_a=84, dur=0.35) if T >= loss - 0.05 else 0
    fight(fr, T, IM, MARTINS, hits_a=[35.5], hits_b=[36.2, loss - 0.12], rot_a=rot_a, ref=True,
          extra_a=dict(blink=True, mouth="o", brows="sad") if T > loss else None,
          extra_b=dict(mouth="grin") if T > loss else None)
    img = fr.img
    phone_lights(img, T, 240, 600, 110, 103)
    name_plate(img, "ADRIANO", "MARTINS", T - 34.32, dur=1.4)
    round_chip(img, "RUNDE 1", T - 35.92, y=440, dur=1.0)
    if loss <= T < loss + 0.1:
        img = impact_frame(img, 1 - (T - loss) / 0.1)
    stamp(img, "K.O.", W / 2, 620, T - loss, size=110, angle=-7, dur=1.1)
    if T >= 38.22:
        img = C.gray(img, (1.0, 0.95, 0.9))
        stamp(img, "EINZIGE NIEDERLAGE", W / 2, 1060, T - 39.4, size=48, angle=-6)
    return img


def sc_neverlose(T):
    hits = [41.1, 41.7, 42.3, 42.9]
    idx = min(sum(1 for h in hits if T >= h - 0.35), len(hits) - 1)
    fr = C_ring("oct_abu2", T, 40.82, 43.42, 1.14, 1.24, shake=shake_at(T, hits, 12))
    v = VICT[idx % 3]
    h = hits[idx]
    rot_b = fall_angle(T, h, side=-1, max_a=86, dur=0.2) if T >= h - 0.05 else 0
    fight(fr, T, IM, v, hits_a=[h - 0.1], rot_b=rot_b, dx_b=slide_in(T, h - 0.35, 2.4, 0.18) if idx else 0.0,
          extra_b=dict(blink=True, mouth="o") if T > h else None, extra_a=dict(mouth="teeth"))
    img = fr.img
    phone_lights(img, T, 240, 600, 160, 105)
    win_counter(img, T, 41.1, 43.0, 1, 12)
    stamp(img, "NIE WIEDER", W / 2, 1060, T - 42.22, size=56, angle=-6, col=GOLD)
    for x in hits:
        if x < T < x + 0.07:
            flash(img, 0.35)
    return img


def sc_memorial(T):
    fr = Frame("memorial", zoom=lerp(1.0, 1.15, ease(seg(T, 43.42, 50.56))))
    if T >= 46.5:
        fr.add(KH_SUIT, dict(blink=blink(T), gaze=(-0.5, -0.5), mouth="frown", brows="sad", la=(10, -30), ra=(10, -30)),
               fr.anchor("C", -0.45))
    fr.flush(tint=(0.9, 0.95, 1.05))
    img = fr.img
    if T < 46.5:
        cx, cy, cp = fr.anchor("chair")
        K.ghost(img, ABDUL, dict(sit=True, blink=True, mouth="flat", brows="sad"), (cx, cy + 0.53 * cp, cp),
                0.55 * (1 - seg(T, 45.6, 46.4)))
    if T >= 47.0:
        x, y, ppm = fr.anchor("C", 0.05)
        g = K.glove_sprite(ppm * 0.28)
        img.alpha_composite(g, (int(x - g.width / 2), int(y - g.height)))
    K.rain(img, T, 120)
    if T < 44.6:
        M.big_year(img, "2020", T - 43.42)
    stamp(img, "ABDULMANAP R.I.P.", W / 2, 1060, T - 44.4, size=50, angle=-5, col=WHITE, dur=1.6)
    if T >= 47.0:
        round_chip(img, "KHABIB HÖRT AUF", T - 46.94, y=440, dur=1.6, col=WHITE)
    if T >= 48.74:
        M.speech(img, 470, 560, "ISLAM WIRD CHAMPION", T - 48.74, size=36, tail=(1, 1))
    return img


def sc_oliveira(T):
    tap = 56.4
    fr = C_ring("oct_abu", T, 50.56, 59.8, 1.14, 1.22, shake=shake_at(T, [55.9], 10))
    if T < 55.9:
        fight(fr, T, IM, OLIVEIRA, hits_a=[54.8, 55.6], hits_b=[55.2], ref=True, tint=(1.03, 0.98, 0.9))
    elif T < 57.36:
        ground_choke(fr, T, IM, OLIVEIRA, tap, tint=(1.03, 0.98, 0.9))
    else:
        k = ease_out(seg(T, 57.4, 57.7))
        fr.add(IM, dict(la=(lerp(25, 155, k), 20), ra=(lerp(25, 155, k), 20), props=("beltup",), mouth="teeth",
                        blink=blink(T)), "C2")
        fr.add(OLIVEIRA, dict(sit=True, head_dy=-2, mouth="frown", brows="sad", la=(18, -45), ra=(18, -45)),
               fr.anchor("Rfar", 0.1, C.KNEE), shadow=False)
        fr.flush(tint=(1.03, 0.98, 0.9))
    img = fr.img
    phone_lights(img, T, 240, 600, 170, 107, burst=1.0 if T > 57.36 else 0.0)
    camera_flashes(img, T, 120, 520, 20 if T > 57.36 else 8, 59)
    if T < 51.84:
        M.big_year(img, "2022", T - 50.56)
    name_plate(img, "CHARLES", "OLIVEIRA", T - 54.12, dur=1.2)
    round_chip(img, "RUNDE 2", T - 55.26, y=440, dur=1.0)
    stamp(img, "WÜRGEGRIFF", W / 2, 1060, T - 56.32, size=56, angle=-6, dur=1.0)
    if T >= 57.36:
        confetti(img, T, 57.36, gold=True, n=90)
        stamp(img, "CHAMPION", W / 2, 1060, T - 58.4, size=64, angle=-6, col=GOLD)
    return img


def sc_like(T):
    ax, ay, ppm = plate("oct_abu").anc["C2"]
    fr = Frame("oct_abu", zoom=lerp(1.4, 1.5, seg(T, 59.8, 63.28)), center=(ax, ay - 0.85 * ppm))
    fr.add(IM, dict(la=(150, 15), ra=(150, 15), props=("beltup",), mouth="teeth", blink=blink(T)), "C2")
    fr.flush(tint=(1.03, 0.98, 0.9))
    img = fr.img
    phone_lights(img, T, 200, 900, 230, 109)
    confetti(img, T, 59.0, gold=True, n=60)
    if T < 62.0:
        round_chip(img, "WER STOPPT IHN?", T - 60.54, y=440, dur=1.5, col=WHITE)
    FM.cta_like(img, T - 62.02, cy=620)
    return img


def sc_volk_intro(T):
    ax, ay, ppm = plate("oct_abu2").anc["Lfar"]
    k = ease(seg(T, 63.28, 70.98))
    fr = Frame("oct_abu2", zoom=lerp(1.5, 1.3, k), center=(ax + 40, ay - 0.7 * ppm))
    fr.add(VOLK, dict(guard(T), gaze=(1, 0), blink=blink(T), brows="angry", mouth="flat"), "Lfar")
    fr.flush()
    img = fr.img
    phone_lights(img, T, 150, 700, 200, 111)
    round_chip(img, "DAS BIST DU", T - 64.22, y=440, dur=1.2, col=WHITE)
    name_plate(img, "ALEXANDER", "VOLKANOVSKI", T - 65.76, dur=2.0, size=56)
    if T >= 67.82:
        stamp(img, "NR. 1 DER WELT", W / 2, 1060, T - 67.9, size=52, angle=-5, col=GOLD)
    if T < 63.38:
        flash(img, 1 - seg(T, 63.28, 63.38))
    return img


def sc_flashback(T):
    fr = C_ring("oct_empty", T, 70.98, 76.3, 1.14, 1.22)
    if T < 73.4:
        fight(fr, T, IM, VOLK, hits_a=[71.6, 72.3, 73.0], hits_b=[71.9, 72.7], ref=True)
    else:
        k = ease_out(seg(T, 73.5, 73.8))
        fr.add(IM, dict(la=(8, -10), ra=(lerp(45, 160, k), 10), mouth="smile", gaze=(0.5, 0)), fr.anchor("Lfar", -0.15))
        fr.add(VOLK, dict(la=(8, -10), ra=(8, -10), mouth="frown", brows="sad", gaze=(-0.5, -0.5), blink=blink(T)),
               fr.anchor("Rfar", 0.2))
        fr.add(C.REF, dict(la=(8, -10), ra=(lerp(45, 150, k), 0), mouth="flat"),
               fr.anchor("C2", 0.12), z=0)
        fr.flush()
    img = C.gray(fr.img, (1.0, 0.97, 0.92))
    if T < 72.6:
        stamp(img, "FEBRUAR 2023", W / 2, 520, T - 71.08, size=56, angle=-4, col=WHITE, dur=1.5)
    if T >= 73.56:
        round_chip(img, "KNAPP NACH PUNKTEN", T - 73.56, y=440, dur=2.0, col=WHITE)
    if T >= 75.52:
        img = img.convert("RGBA")
        flash(img, 0.25 * (1 - seg(T, 75.5, 76.2)), (255, 0, 0))
        stamp(img, "RACHE", W / 2, 1060, T - 75.88, size=80, angle=-7)
    return img


def sc_volk_prep(T):
    k = ease(seg(T, 76.3, 83.1))
    fr = C_ring("oct_abu2", T, 76.3, 83.1, 1.14, 1.3)
    fr.add(IM, dict(guard(T), gaze=(1, 0), blink=blink(T), brows="angry", mouth="flat"), fr.anchor("Lfar", -0.2))
    fr.add(VOLK, dict(guard(T, 1.0), gaze=(-1, 0), blink=blink(T, 2), brows="angry", mouth="flat"),
           fr.anchor("Rfar", 0.2))
    fr.flush()
    img = fr.img
    phone_lights(img, T, 230, 600, 220, 113, burst=seg(T, 82.0, 83.0))
    camera_flashes(img, T, 120, 520, 16, 61)
    if T < 78.2:
        stamp(img, "OKTOBER 2023", W / 2, 520, T - 76.3, size=56, angle=-4, col=WHITE, dur=1.8)
    if T >= 78.22:
        round_chip(img, "ABU DHABI", T - 78.22, y=440, dur=1.6, col=YEL)
    if T >= 80.74:
        n = max(0, 11 - int(seg(T, 80.74, 82.9) * 11))
        M.clock(img, f"{n} TAGE", min(T - 80.74, 0.3), y=330, col=RED)
    return img


def sc_kick(T):
    feint, kick, fall = 84.34, 85.26, 85.5
    sh = shake_at(T, [kick], 24)
    slow = 85.0 < T < 85.9
    fr = C_ring("oct_abu2", T, 83.1, 92.9, 1.16, 1.3, shake=sh)
    ex_a = dict(mouth="teeth", brows="angry")
    rot_b = fall_angle(T, fall, side=-1, max_a=86, dur=0.5) if T > fall else 0
    ex_b = dict(blink=True, mouth="o", brows="sad") if T > kick else dict(mouth="flat", gaze=(-1, 0.3) if T > feint else (-1, 0))
    if T > 88.66:
        rp = dict(la=(90 + math.sin(T * 10) * 40, 0), ra=(90 - math.sin(T * 10) * 40, 0), mouth="open")
        rw = fr.anchor("C2", 0.4)
    else:
        rp, rw = None, "ref2"
    hands = fight(fr, T, IM, VOLK, hits_a=[feint], tint=None, rot_b=rot_b, extra_a=ex_a, extra_b=ex_b, ref=True,
                  ref_pose=rp, ref_where=rw)
    img = fr.img
    kq = seg(T, kick - 0.25, kick) if T < kick + 0.35 else 1 - seg(T, kick + 0.35, kick + 0.6)
    if kq > 0:
        wa = fr.anchor("Lfar")
        wb = fr.anchor("Rfar")
        head = (wb[0] - 0.05 * wb[2], wb[1] - VOLK["height"] * wb[2] * 0.9)
        kick_leg(img, wa, IM, head, ease_out(kq), )
    phone_lights(img, T, 230, 600, 220, 115, burst=1.0 if T > 87.7 else 0.0)
    camera_flashes(img, T, 120, 520, 30 if T > 86 else 8, 63)
    round_chip(img, "RUNDE 1", T - 83.1, y=440, dur=1.0)
    if T >= 84.34 and T < 85.2:
        round_chip(img, "TÄUSCHT AN", T - 84.34, y=440, dur=0.8, col=WHITE)
    if slow:
        speedlines(img, T, 0.5)
    if kick <= T < kick + 0.1:
        img = impact_frame(img, 1 - (T - kick) / 0.1)
    stamp(img, "KOPFKICK", W / 2, 620, T - kick, size=96, angle=-7, dur=1.3)
    if T >= 87.72:
        stamp(img, "K.O.", W / 2, 620, T - 87.8, size=110, angle=-7, dur=0.9)
    if T >= 90.24:
        M.clock(img, "2:0", T - 90.24, y=285, col=GOLD)
        stamp(img, "SCHON WIEDER", W / 2, 1060, T - 90.6, size=56, angle=-6, col=GOLD)
    return img


def sc_poirier(T):
    tap = 96.3
    fr = C_ring("oct_newark", T, 92.9, 98.44, 1.14, 1.22, shake=shake_at(T, [95.5], 10))
    if T < 95.9:
        fight(fr, T, IM, POIRIER, hits_a=[94.2, 95.0], hits_b=[94.6, 95.4], ref=True, tint=(1.03, 0.97, 0.95))
    else:
        ground_choke(fr, T, IM, POIRIER, tap, tint=(1.03, 0.97, 0.95))
    img = fr.img
    phone_lights(img, T, 240, 600, 180, 117)
    if T < 93.62:
        M.big_year(img, "2024", T - 92.9)
    name_plate(img, "DUSTIN", "POIRIER", T - 93.62, dur=1.6)
    round_chip(img, "RUNDE 5", T - 95.4, y=440, dur=1.4)
    stamp(img, "WÜRGEGRIFF", W / 2, 1060, T - 96.16, size=56, angle=-6)
    return img


def sc_msg(T):
    fr = C_ring("oct_msg", T, 98.44, 107.94, 1.14, 1.24)
    if T < 101.1:
        ax, ay, ppm = plate("oct_msg").anc["C2"]
        fr = Frame("oct_msg", zoom=lerp(1.3, 1.22, seg(T, 98.44, 101.1)), center=(ax, ay - 0.7 * ppm))
        fr.add(IM, dict(guard(T), mouth="flat", brows="angry", blink=blink(T)), "C2",
               scale=1.0 + 0.07 * ease_out(seg(T, 99.9, 100.8)))
        fr.flush()
        img = fr.img
        phone_lights(img, T, 200, 900, 230, 119)
        if T < 99.9:
            M.big_year(img, "2025", T - 98.44)
        if T >= 99.88:
            round_chip(img, "WELTERGEWICHT", T - 99.88, y=440, dur=1.4, col=GOLD)
            stamp(img, "+1 KLASSE", W / 2, 1060, T - 100.12, size=56, angle=-6, col=GOLD)
        return img
    if T < 107.24:
        if T < 104.4:
            fight(fr, T, IM, DELLA, hits_a=[102.0, 103.0], hits_b=[102.5], ref=True)
        else:
            ground_choke(fr, T, IM, DELLA, 999, dx=0.0)
    else:
        k = ease_out(seg(T, 107.3, 107.6))
        fr.add(IM, dict(la=(lerp(25, 150, k), 15), ra=(lerp(25, 150, k), 15), props=("belt_L", "belt_R"),
                        mouth="teeth", blink=blink(T)), "C2")
        fr.flush()
    img = fr.img
    phone_lights(img, T, 230, 600, 230, 121, burst=1.0 if T > 107.24 else 0.0)
    camera_flashes(img, T, 120, 520, 14, 65)
    round_chip(img, "MADISON SQUARE GARDEN", T - 101.1, y=440, dur=1.6, col=WHITE)
    name_plate(img, "JACK", "DELLA MADDALENA", T - 103.18, dur=1.4, size=52)
    if 104.6 <= T < 107.2:
        n = 1 + min(4, int(seg(T, 104.6, 106.6) * 5))
        round_chip(img, f"RUNDE {n} · KONTROLLE", 0.3, y=440, dur=5)
    if T >= 107.24:
        confetti(img, T, 107.24, gold=True, n=90)
        stamp(img, "2. GÜRTEL", W / 2, 1060, T - 107.24, size=64, angle=-6, col=GOLD)
    return img


def sc_record(T):
    ax, ay, ppm = plate("spot").anc["C"]
    fr = Frame("spot", zoom=lerp(1.05, 1.18, ease(seg(T, 107.94, 113.44))), center=(ax, ay - 0.6 * ppm))
    fr.add(IM, dict(la=(25, -20), ra=(25, -20), props=("belt_L", "belt_R"), mouth="flat", brows="angry",
                    blink=blink(T)), "C")
    fr.flush(tint=(1.0, 0.95, 0.85))
    img = fr.img
    K.dust(img, T, W / 2, 0, 1000, 70)
    win_counter(img, T, 107.94, 109.6, 1, 16, label="UFC-SIEGE IN FOLGE")
    if T >= 110.52:
        fact_box(img, "UFC-REKORD", "WIE ANDERSON\nSILVA", T - 111.38, cy=1080)
    return img


def sc_garry(T):
    fr = C_ring("oct_330", T, 113.44, 118.84, 1.14, 1.22)
    if T < 117.68:
        fight(fr, T, IM, GARRY, hits_a=[115.0, 116.0, 116.9], hits_b=[115.5, 116.5], ref=True)
    else:
        k = ease_out(seg(T, 117.7, 118.0))
        fr.add(IM, dict(la=(8, -10), ra=(lerp(45, 160, k), 10), mouth="teeth", gaze=(0.5, 0), props=("belt_L",)),
               fr.anchor("Lfar", -0.15))
        fr.add(GARRY, dict(la=(8, -10), ra=(8, -10), mouth="frown", brows="sad", gaze=(-0.5, -0.5), blink=blink(T)),
               fr.anchor("Rfar", 0.2))
        fr.add(C.REF, dict(la=(8, -10), ra=(8, -10), mouth="flat"), fr.anchor("C2", 0.12), z=0)
        fr.flush()
    img = fr.img
    phone_lights(img, T, 230, 600, 230, 123, burst=1.0 if T > 117.68 else 0.0)
    camera_flashes(img, T, 120, 520, 14, 67)
    if T < 114.16:
        M.big_year(img, "2026", T - 113.44)
    name_plate(img, "IAN", "MACHADO GARRY", T - 114.16, dur=1.8, size=52)
    if 116.28 <= T < 117.6:
        n = 1 + min(4, int(seg(T, 116.28, 117.5) * 5))
        round_chip(img, f"RUNDE {n}", 0.3, y=440, dur=5)
    stamp(img, "GEWONNEN", W / 2, 1060, T - 117.96, size=64, angle=-6, col=GOLD)
    return img


def sc_question(T):
    ax, ay, ppm = plate("spot").anc["C"]
    fr = Frame("spot", zoom=lerp(1.05, 1.4, ease(seg(T, 118.84, 123.88))), center=(ax, ay - 0.7 * ppm))
    fr.add(IM, dict(la=(25, -20), ra=(25, -20), props=("belt_L", "belt_R"), mouth="flat", brows="angry",
                    gaze=(0, 0), blink=blink(T)), "C")
    fr.flush(tint=(1.0, 0.95, 0.85))
    img = fr.img
    if T >= 120.12:
        round_chip(img, "WER SCHLÄGT IHN?", T - 120.12, y=440, dur=1.3, col=WHITE)
    if T >= 121.34:
        stamp(img, "NIEMAND?", W / 2, 620, T - 122.26, size=96, angle=-7)
    return img


def sc_end(T):
    pos = N * 2 + TARGET - 6 + ease_out(seg(T, 123.88, 126.6), 2.5) * 6
    img = C.roulette_strip(T, pos)
    C.beams(img, T)
    M.title(img)
    flash(img, 0.45, (0, 0, 0))
    D.cta_end(img, T, 123.88, 124.94)
    if T < 123.98:
        flash(img, 1 - seg(T, 123.88, 123.98))
    if T > 129.2:
        flash(img, seg(T, 129.2, 129.6), (0, 0, 0))
    return img


SHOTS = [
    (0.0, "roulette", sc_roulette, None),
    (REVEAL, "reveal", sc_reveal, None),
    (12.16, "teaser", sc_teaser, None),
    (17.76, "village", sc_village, ("DAGESTAN", "KINDHEIT")),
    (23.6, "gym", sc_gym, ("MACHATSCHKALA", "TRAINING")),
    (29.62, "debut", sc_debut, ("HOUSTON · 2015", "UFC 192")),
    (40.82, "neverlose", sc_neverlose, ("2015–2022", "SIEGESSERIE")),
    (43.42, "memorial", sc_memorial, ("DAGESTAN · 2020", None)),
    (50.56, "oliveira", sc_oliveira, ("ABU DHABI · 22.10.2022", "UFC 280")),
    (59.8, "like", sc_like, None),
    (63.28, "volk_intro", sc_volk_intro, ("DU-PERSPEKTIVE", None)),
    (70.98, "flashback", sc_flashback, ("PERTH · 02/2023", "UFC 284")),
    (76.3, "volk_prep", sc_volk_prep, ("ABU DHABI · 21.10.2023", "UFC 294")),
    (83.1, "kick", sc_kick, ("ABU DHABI · 21.10.2023", "UFC 294")),
    (92.9, "poirier", sc_poirier, ("NEWARK · 01.06.2024", "UFC 302")),
    (98.44, "msg", sc_msg, ("NEW YORK · 15.11.2025", "UFC 322")),
    (107.94, "record", sc_record, ("ZWEI-DIVISIONEN-CHAMP", None)),
    (113.44, "garry", sc_garry, ("15.08.2026", "UFC 330")),
    (118.84, "question", sc_question, None),
    (123.88, "end", sc_end, None),
]


def shot_at(T):
    cur = SHOTS[0]
    for s in SHOTS:
        if T >= s[0]:
            cur = s
    return cur


def header_for(name, T):
    for t0, n, fn, hd in SHOTS:
        if n == name:
            return hd
    return None


RED_WORDS = {"ausgebrochen", "du.", "cooked.", "dagestan.", "ende,", "wunder.", "khabib", "nurmagomedov",
             "abdulmanap", "hart", "k.o.,", "einzige", "niederlage,", "nie", "stirbt,", "champion.", "würgegriff",
             "like", "dran.", "volkanovski,", "rache.", "elf", "kopfkick,", "liegst.", "besiegt.", "poirier,",
             "würgegriff.", "gewichtsklasse", "gürtel,", "16", "silva.", "gewonnen.", "kann.", "speicher", "video",
             "freund,", "makhachev"}
FIX = {"guckt.": "cooked.", "Macherchef": "Makhachev", "Dagestan": "Dagestan", "bleibt": "Bleib",
       "Habib": "Khabib", "Habibs": "Khabibs", "Abdulmanab": "Abdulmanap", "Aleksander": "Alexander",
       "Wolkanowski,": "Volkanovski,", "KO,": "K.o.,", "Gary,": "Garry,", "5": "Fünf"}


def load_words():
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    merged = []
    for w in raw:
        w = dict(w)
        if merged and w["w"].startswith("-"):
            merged[-1]["w"] += w["w"]
            merged[-1]["e"] = w["e"]
            continue
        merged.append(w)
    out = []
    for w in merged:
        s = FIX.get(w["w"], w["w"])
        if w["w"] == "Macherchef" and w["s"] < 20:
            s = "Makhachev."
        if w["w"] == "Dagestan" and w["s"] < 12:
            s = "Dagestan."
        if w["w"] == "2.":
            s = "Zweite" if w["s"] < 60 else "Zweiter"
        if w["w"] in ("erwächst", "Ergeht"):
            a = "Er"
            b = "wächst" if w["w"] == "erwächst" else "geht"
            mid = (w["s"] + w["e"]) / 2
            out.append({"w": a, "t0": w["s"], "t1": mid, "red": False})
            out.append({"w": b, "t0": mid, "t1": w["e"], "red": False})
            continue
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": s.lower() in RED_WORDS})
    return out


# ------------------------------------------------------------------ Kamera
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
        elif s == "ultra":
            cam.hit(w["t0"], 1.4)
            cam.pulse(w["t0"], a=0.55, dur=0.7)
        elif s.startswith("cooked"):
            cam.hit(w["t0"], 0.9)
        elif s == "islam" and w["t0"] < 12:
            cam.hit(w["t0"], 1.0)
        elif w["red"] and w["t0"] > REVEAL:
            cam.punch(w["t0"], 0.035, 0.18)
    for t0, name, fn, hd in SHOTS:
        if t0 > REVEAL + 0.1 and name != "end":
            cam.whip(t0, 70)
            cam.shake(t0, 8, 0.2)
    for t, s in ((12.6, 0.6), (13.4, 0.6), (14.2, 0.6), (15.0, 0.8), (16.6, 0.8), (27.72, 0.6), (32.6, 0.6),
                 (37.04, 1.6), (39.4, 0.6), (41.1, 0.5), (41.7, 0.5), (42.3, 0.5), (42.9, 0.6), (44.4, 0.5),
                 (56.32, 0.9), (57.36, 1.0), (58.4, 0.7), (67.9, 0.6), (75.88, 1.0), (84.34, 0.4), (85.26, 2.0),
                 (87.8, 1.0), (90.24, 0.8), (96.16, 0.9), (100.12, 0.7), (107.24, 1.1), (109.6, 0.6),
                 (111.38, 0.6), (117.96, 0.9), (122.26, 1.0)):
        cam.hit(t, s)
    for t in (37.04, 85.26):
        cam.pulse(t, a=0.45, dur=0.5)
    cam.zblur(84.9, 85.26, 0.2)
    cam.punch(43.42, 0.12, 0.9)
    return cam


def render_frame(args):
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
    hd = header_for(name, T)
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
    warm = 0.6 if name in ("roulette", "reveal", "teaser") else (0.3 if name in ("village", "memorial") else 1.0)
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
        fl = [int(float(x) * FPS) for x in args[args.index("--frames") + 1].split(",")]
    else:
        fl = list(range(a, b))
    os.makedirs(dst, exist_ok=True)
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=init, initargs=(work,)) as p:
        p.map(render_frame, todo, chunksize=4)
    print(f"{len(todo)} Frames")


if __name__ == "__main__":
    main()
