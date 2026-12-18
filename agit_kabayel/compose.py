"""Komponiert alle Frames für „Boxer Roulette – Agit Kabayel“ (2,5D-Look, virale Schnitte).

  python compose.py <work> <outframes> [--range a b] [--frames t1,t2,...] [--jobs N]

Nutzt die Bausteine des Dulatov-Videos (D: Kamera-Effekte, Einschlag-Frames, CTA) und darüber
Mayweather (FM), Khabib (K), McGregor (M) und Joshua (C). Neu: Ruhrpott mit Dönerladen,
kurdische Flagge, Niederschläge mit Anzählen (8, 9, 10), Usyk legt die Gürtel nieder,
Schmeling als Geist von 1932.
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

W, H, FPS = C.W, C.H, C.FPS
RED, YEL, WHITE, GOLD = C.RED, C.YEL, C.WHITE, C.GOLD
TOTAL = 101.6
Frame, plate, flash, glow_spot = C.Frame, C.plate, C.flash, C.glow_spot
seg, ease, ease_out, lerp, clamp = C.seg, C.ease, C.ease_out, C.lerp, C.clamp
font, text_w, draw_spaced = C.font, C.text_w, C.draw_spaced
stamp, name_plate, round_chip, fact_box = C.stamp, C.name_plate, C.round_chip, C.fact_box
blink, guard, slide_in, shake_at, fall_angle = C.blink, C.guard, C.slide_in, C.shake_at, C.fall_angle
camera_flashes, confetti, fight = C.camera_flashes, C.confetti, C.fight
phone_lights, impact_frame, speedlines = FM.phone_lights, D.impact_frame, D.speedlines
C.REF = P.referee()
GROUPS = None
CAM = None

# ------------------------------------------------------------------ Figuren
AK_BASE = dict(skin=(222, 178, 140), hair="short", hair_col=(20, 16, 13), beard="stubble", beard_col=(24, 19, 16),
               height=1.91, build=1.15, mouth="flat", brows="angry", name="agit")
AK = P.spec(**AK_BASE, bottom_col=(20, 20, 22), band_col=(236, 180, 40), gloves=(20, 20, 22),
            glove_cuff=(236, 180, 40), boots=(20, 20, 22))
AK_RED = P.spec(**dict(AK_BASE, top="tracksuit", top_col=(120, 122, 128), top_col2=(150, 152, 158), bottom="pants",
                       bottom_col=(105, 107, 112), shoes=(30, 30, 32), eyes="red"))
AK_KID = P.spec(**dict(AK_BASE, beard=None, height=1.3, build=0.8, top="tshirt", top_col=(40, 120, 60), sleeve="short",
                       bottom="pants", bottom_col=(50, 50, 60), shoes=(240, 240, 240), brows="normal", mouth="teeth",
                       name="akid"))
FATHER = dict(D.FATHER, top="shirt", top_col=(240, 240, 236), sleeve="short", beard="mustache", mouth="smile",
              brows="normal", name="vater")
MOTHER = dict(D.MOTHER, mouth="smile", brows="normal", name="mutter")
CHISORA = P.spec(skin=P.SKIN["dark"], hair="buzz", hair_col=(15, 12, 10), beard="full", beard_col=(20, 16, 14),
                 bottom_col=(245, 245, 245), band_col=(30, 70, 200), gloves=(245, 245, 245), boots=(245, 245, 245),
                 height=1.87, build=1.22, belly=True, mouth="flat", name="chisora")
MAKH = P.spec(skin=P.SKIN["pale"], hair="buzz", hair_col=(30, 24, 20), beard="stubble", beard_col=(40, 32, 26),
              bottom_col=(200, 30, 30), band_col=(240, 240, 240), gloves=(200, 30, 30), boots=(200, 30, 30),
              height=1.96, build=1.25, mouth="flat", brows="angry", name="makh")
SANCHEZ = P.spec(skin=P.SKIN["brown"], hair="short", hair_col=(18, 14, 12), beard="stubble", beard_col=(20, 16, 14),
                 bottom_col=(245, 245, 245), band_col=(30, 70, 200), gloves=(30, 70, 200), boots=(245, 245, 245),
                 height=1.93, build=1.1, mouth="flat", name="sanchez")
ZHANG = P.spec(skin=(236, 200, 160), hair="buzz", hair_col=(20, 16, 14), beard=None,
               bottom_col=(200, 25, 30), band_col=(250, 200, 30), gloves=(200, 25, 30), boots=(200, 25, 30),
               height=1.98, build=1.35, belly=True, mouth="flat", brows="angry", name="zhang")
USYK = dict(C.USYK, name="usyk")
SCHMELING = P.spec(skin=P.SKIN["light"], hair="short", hair_col=(15, 12, 10), bottom_col=(20, 20, 22),
                   band_col=(240, 240, 240), gloves=(120, 70, 40), boots=(20, 20, 22), height=1.85, build=1.05,
                   mouth="flat", brows="normal", name="schmeling")
VICT = [P.spec(skin=P.SKIN[s], hair="short", hair_col=(30, 24, 18), bottom_col=c, band_col=(240, 240, 240), gloves=c,
               boots=c, height=1.9, build=1.15, mouth="flat", name=f"v{i}")
        for i, (s, c) in enumerate((("tan", (30, 70, 200)), ("light", (30, 130, 60)), ("brown", (200, 30, 30))))]

# ------------------------------------------------------------------ Roulette
_boxers = P.roulette_boxers()
_boxers[13] = ("JOSHUA", P.aj("pro"))
_order = [0, 3, 6, 1, 8, 2, 10, 4, 12, "AK", 5, 7, 9, 11, 13]
C.CELLS = [("KABAYEL", None) if o == "AK" else _boxers[o] for o in _order]
C.N = len(C.CELLS)
N = C.N
TARGET = _order.index("AK")
SPIN_END = 4.3
REVEAL = 5.9


def roulette_pos(T):
    return ease_out(seg(T, 0.0, SPIN_END), 3.2) * (N + TARGET)


def header(img, sub, chip=None):
    C.pill(img, W / 2, 178, "BOXER ROULETTE · KABAYEL", 21)
    if sub:
        C.pill(img, W / 2, 218, sub, 19, dot=True)
    if chip:
        C.pill(img, W / 2, 258, chip, 15, fill=(10, 10, 10), outline=(200, 110, 45))


# ------------------------------------------------------------------ Details
def kurd_flag(img, cx, cy, w):
    h = w * 0.6
    d = ImageDraw.Draw(img)
    for sx in (-1, 1):
        d.line([(cx + sx * w * 0.35, cy - h / 2), (cx + sx * w * 0.2, cy - h / 2 - 60)], fill=(40, 40, 44), width=4)
    for k, col in enumerate(((220, 30, 35), (250, 250, 250), (30, 140, 60))):
        d.rectangle([cx - w / 2, cy - h / 2 + k * h / 3, cx + w / 2, cy - h / 2 + (k + 1) * h / 3], fill=col)
    r = h * 0.2
    for i in range(21):
        a = i / 21 * 2 * math.pi
        d.polygon([(cx + math.cos(a - 0.12) * r * 0.8, cy + math.sin(a - 0.12) * r * 0.8),
                   (cx + math.cos(a) * r * 1.35, cy + math.sin(a) * r * 1.35),
                   (cx + math.cos(a + 0.12) * r * 0.8, cy + math.sin(a + 0.12) * r * 0.8)], fill=(250, 200, 20))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(250, 200, 20))
    d.rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], outline=P.OUT, width=4)


def flag_pop(img, cx, cy, w, age, fn):
    if age < 0:
        return
    k = ease_out(age / 0.2)
    lay = Image.new("RGBA", (int(w * 1.6), int(w * 1.6)), (0, 0, 0, 0))
    fn(lay, lay.width / 2, lay.height / 2 + 30, w * (0.5 + 0.5 * k))
    lay = lay.rotate(-6 * (1 - k), resample=Image.BICUBIC)
    img.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))


def laugh(img, T, t0, t1):
    if not t0 <= T < t1:
        return
    r = random.Random(11)
    for i, s in enumerate(("HAHA", "WER?", "NIE GEHÖRT", "LOL", "HAHAHA", "NO NAME")):
        ts = t0 + i * 0.3
        if T < ts:
            continue
        x, y = r.uniform(150, W - 150), r.uniform(340, 760)
        M.speech(img, x, y, s, T - ts, size=34, tail=(r.choice((-1, 1)), 1))


def big_count(img, s, age, col=WHITE):
    """Ringrichter zählt: große Zahl mit Zoom."""
    if age < 0 or age > 0.8:
        return
    k = ease_out(age / 0.12)
    f = font("anton", int(300 * (1.5 - 0.5 * k)))
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    tw = d.textlength(s, font=f)
    d.text((W / 2 - tw / 2, 330), s, font=f, fill=col, stroke_width=10, stroke_fill=(20, 0, 0))
    a = 1 - seg(age, 0.6, 0.8)
    lay.putalpha(lay.split()[3].point(lambda v: int(v * a)))
    img.alpha_composite(lay)


def heart_vignette(img, T, t0, t1, a=0.35):
    if t0 <= T < t1:
        beat = max(0.0, math.sin((T - t0) * 2 * math.pi * 1.3)) ** 6
        flash(img, a * beat, (120, 0, 0))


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


def sc_roulette(T):
    pos = roulette_pos(T)
    img = C.roulette_strip(T, pos)
    d = ImageDraw.Draw(img)
    if T > REVEAL - 0.45:
        k = ease(seg(T, REVEAL - 0.45, REVEAL))
        z = 1 + 1.6 * k
        cy = 610
        big = img.resize((int(W * z), int(H * z)), Image.BICUBIC)
        tx = W / 2 * z - W / 2
        ty = cy * z - lerp(cy, H / 2, k)
        img = big.crop((int(tx), int(ty), int(tx) + W, int(ty) + H))
        d = ImageDraw.Draw(img)
        img = C.glitch(img, 0.6 * k)
        flash(img, 0.2 * k, (255, 0, 0))
    C.beams(img, T)
    C.title(img, 1 - seg(T, REVEAL - 0.5, REVEAL - 0.3))
    if T < REVEAL - 0.5:
        d.rectangle([W / 2 - 3, 300, W / 2 + 3, 905], fill=(255, 200, 30))
        d.ellipse([W / 2 - 9, 290, W / 2 + 9, 308], fill=(255, 200, 30))
    t_on = stamp_time()
    if t_on is not None:
        stamp(img, "AUSGEBROCHEN", W / 2, 1000, T - t_on, size=38)
    return img


def sc_reveal(T):
    fr = Frame("cell", zoom=lerp(1.12, 1.26, ease(seg(T, REVEAL, 12.04))), center=(540, 1010))
    pose = dict(la=(25, -152), ra=(25, -152), bob=math.sin(T * 4) * 0.8, blink=False)
    if T > 8.18:
        k = ease_out(seg(T, 8.18, 8.48))
        pose["ra"] = (lerp(25, 120, k), lerp(-152, -100, k))
        pose["mouth"] = "teeth"
    fr.layer("broken")
    if T >= 10.52:
        flag_pop(fr.img, W / 2 - 90, 235, 120, T - 10.52, D.german_flag)
        flag_pop(fr.img, W / 2 + 90, 235, 120, T - 10.75, kurd_flag)
    fr.add(AK_RED, pose, "out", tint=(1.0, 0.85, 0.85))
    fr.flush()
    img = fr.img
    C.beams(img, T)
    if T > 7.3:
        stamp(img, "MAXIMAL GEKNALLT", W / 2, 1110, T - 7.32, size=56, angle=-7, dur=2.0)
    d = ImageDraw.Draw(img)
    k = min(1.0, (T - 9.52) / 0.12)
    if k > 0:
        fs_ = 84
        a, b = "AGIT ", "KABAYEL"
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
    if T >= 10.52:
        fs = font("mont", 27)
        s1, s2 = "AUS ", "DEUTSCHLAND"
        w1, w2 = text_w(d, s1, fs, 6), text_w(d, s2, fs, 6)
        x = W / 2 - (w1 + w2) / 2
        draw_spaced(d, (x, 885), s1, fs, WHITE, 6, 2, (10, 0, 0))
        draw_spaced(d, (x + w1, 885), s2, fs, (250, 200, 20), 6, 2, (10, 0, 0))
    if T < REVEAL + 0.25:
        img = C.glitch(img, 1 - seg(T, REVEAL, REVEAL + 0.25))
        flash(img, 0.55 * (1 - seg(T, REVEAL, REVEAL + 0.25)), (255, 30, 30))
    return img


def sc_teaser(T):
    """Gegner fallen nacheinander um, am Ende „UNGESCHLAGEN“."""
    hits = [12.5, 13.3, 14.1, 14.9]
    idx = min(sum(1 for h in hits if T >= h - 0.4), len(hits) - 1)
    fr = C.ring_frame("riad_gold", T, 12.04, 16.32, 1.08, 1.16, shake=shake_at(T, hits, 14))
    v = VICT[idx % 3]
    h = hits[idx]
    rot_b = fall_angle(T, h, side=-1, max_a=86, dur=0.25) if T >= h - 0.05 else 0
    fight(fr, T, AK, v, hits_a=[h - 0.12], rot_b=rot_b,
          dx_b=(slide_in(T, h - 0.4, 2.4, 0.2) if idx else 0.0) - 0.6 * ease(seg(T, h, h + 0.25)),
          extra_b=dict(blink=True, mouth="o") if T > h else None, extra_a=dict(mouth="teeth"))
    img = C.gray(fr.img, (1.05, 0.92, 0.85))
    K.dust(img, T, W / 2, 0, 900, 60)
    for x in hits:
        if x < T < x + 0.07:
            flash(img, 0.4)
    stamp(img, "0 NIEDERLAGEN", W / 2, 620, T - 15.28, size=60, angle=-6)
    return img


def sc_ruhr(T):
    pan = ease(seg(T, 16.32, 25.38))
    fr = Frame("ruhr", zoom=lerp(1.08, 1.22, pan), center=(lerp(560, 600, pan), lerp(1000, 1080, pan)))
    fr.add(FATHER, dict(blink=blink(T, 2), gaze=(0.6, 0), la=(30, -60), ra=(8, -10),
                        mouth="open" if 23.66 <= T < 25.2 else "smile"), fr.anchor("R", 0.15))
    fr.add(MOTHER, dict(blink=blink(T, 3), gaze=(0.3, 0)), fr.anchor("L", 0.2))
    if T < 24.4:
        kp = dict(walk=T * 1.6 if T < 19.0 else 0.0, blink=blink(T), gaze=(1, 0), mouth="teeth")
        x = -1.9 + 1.85 * ease(seg(T, 16.32, 19.0))
    else:
        kp = C.punch_pose(guard(T), "R" if int(T * 3.3) % 2 else "L",
                          C.punch_k(T, [24.55, 24.85, 25.15], 0.14))
        kp.update(gaze=(1, 0), mouth="teeth", brows="angry")
        x = -0.05
    fr.add(dict(AK_KID, gloves=(200, 25, 25)) if T >= 24.4 else AK_KID, kp, fr.anchor("C", x))
    fr.flush(tint=(1.02, 0.97, 0.92))
    img = fr.img
    round_chip(img, "LEVERKUSEN", T - 16.32, y=440, dur=0.75, col=WHITE)
    if 17.04 <= T < 19.1:
        M.big_year(img, "1992", T - 17.04)
    if T >= 19.94:
        flag_pop(img, W / 2, 520, 150, T - 19.94, kurd_flag) if T < 21.7 else None
        round_chip(img, "KURDISCHE FAMILIE", T - 19.94, y=440, dur=1.75, col=YEL)
    stamp(img, "DÖNERLADEN", W / 2, 620, T - 21.78, size=64, angle=-6, col=YEL, dur=1.6)
    if 22.62 <= T < 23.5:
        round_chip(img, "RUHRPOTT", T - 22.62, y=440, dur=0.9, col=WHITE)
    if T >= 23.66:
        M.speech(img, 330, 560, "HIER MUSST DU KÄMPFEN", T - 23.66, size=34, tail=(1, 1))
    return img


def sc_euro(T):
    ax, ay, ppm = plate("monaco").anc["C2"]
    fr = Frame("monaco", zoom=lerp(1.45, 1.35, seg(T, 25.38, 28.56)), center=(ax, ay - 0.85 * ppm))
    k = ease_out(seg(T, 27.4, 27.7))
    fr.add(AK, dict(la=(lerp(25, 150, k), 15), ra=(lerp(25, 150, k), 15), props=("beltup",) if k > 0.5 else (),
                    mouth="teeth" if k > 0 else "flat", blink=blink(T)), "C2")
    fr.flush()
    img = fr.img
    phone_lights(img, T, 200, 900, 160, 31)
    if T < 27.4:
        M.big_year(img, "2017", T - 25.38)
    else:
        confetti(img, T, 27.4, gold=True, n=70)
        camera_flashes(img, T, 120, 520, 14, 33)
    stamp(img, "EUROPAMEISTER", W / 2, 1060, T - 27.54, size=60, angle=-6, col=GOLD)
    return img


def sc_chisora(T):
    fr = C.ring_frame("monaco", T, 28.56, 31.44, 1.1, 1.2)
    if T < 30.6:
        fight(fr, T, AK, CHISORA, hits_a=[29.3, 30.0], hits_b=[29.6, 30.3], ref=True)
    else:
        k = ease_out(seg(T, 30.66, 30.9))
        fr.add(AK, dict(la=(8, -10), ra=(lerp(45, 160, k), 10), mouth="teeth", gaze=(0.5, 0)), fr.anchor("Lfar", -0.15))
        fr.add(CHISORA, dict(la=(8, -10), ra=(8, -10), mouth="frown", brows="angry", gaze=(-0.5, 0), blink=blink(T)),
               fr.anchor("Rfar", 0.2))
        fr.add(C.REF, dict(la=(8, -10), ra=(lerp(45, 150, k), 0), mouth="flat"), fr.anchor("C2", 0.12), z=0)
        fr.flush()
    img = fr.img
    phone_lights(img, T, 230, 600, 160, 35)
    name_plate(img, "DEREK", "CHISORA", T - 28.76, dur=1.7)
    stamp(img, "GANZ KNAPP", W / 2, 1060, T - 30.66, size=58, angle=-6, col=GOLD)
    return img


def sc_ignored(T):
    fr = Frame("gym_ak", zoom=lerp(1.0, 1.1, ease(seg(T, 31.44, 34.52))), center=(760, 1060))
    hits = [31.9, 32.3, 32.7, 33.1, 33.5, 33.9, 34.3]
    ang = 0.0
    for h in hits:
        if T >= h:
            x = T - h
            ang += 9 * math.exp(-x * 2.2) * math.sin(x * 7)
    fr.layer("bag", rot=ang, pivot="bagpivot")
    kp = C.punch_pose(guard(T), "R", C.punch_k(T, [h - 0.08 for h in hits], 0.2))
    kp.update(mouth="teeth", brows="angry", gaze=(1, 0))
    fr.add(AK, kp, "aj")
    fr.flush(tint=(1.0, 0.9, 0.8))
    img = C.gray(fr.img, (1.0, 0.95, 0.88))
    laugh(img, T, 32.28, 34.52)
    stamp(img, "UNTERSCHÄTZT", W / 2, 1060, T - 32.76, size=60, angle=-6)
    return img


def sc_makh(T):
    kd = [38.6, 39.06, 39.26]
    ko = 40.9
    fr = C.ring_frame("riad_gold", T, 34.52, 42.06, 1.08, 1.2, shake=shake_at(T, kd + [ko], 16))
    down_b = 38.7 <= T < 39.95
    rot_b = fall_angle(T, ko, side=-1, max_a=86, dur=0.35) if T >= ko - 0.05 else 0
    fight(fr, T, AK, MAKH, hits_a=[36.6, 37.4] + [h - 0.1 for h in kd] + [40.4, ko - 0.12], hits_b=[37.0, 38.0],
          rot_b=rot_b, down_b=down_b and rot_b == 0, ref=T > 37.5,
          extra_a=dict(mouth="teeth"), extra_b=dict(blink=True, mouth="o", brows="sad") if T > ko else None)
    img = fr.img
    phone_lights(img, T, 240, 600, 200, 37, burst=1.0 if T > ko else 0.0)
    camera_flashes(img, T, 120, 520, 16 if T > ko else 6, 39)
    if T < 35.98:
        M.big_year(img, "2023", T - 34.52)
    name_plate(img, "ARSLANBEK", "MAKHMUDOV", T - 35.98, dur=1.5, size=54)
    if 37.58 <= T < 38.55:
        round_chip(img, "UNGESCHLAGEN", T - 37.58, y=440, dur=1.0, col=WHITE)
    for i, h in enumerate(kd):
        if h <= T < 40.0:
            C.counter(img, "NIEDERSCHLÄGE", i + 1, T - h)
        if h <= T < h + 0.07:
            flash(img, 0.4)
    round_chip(img, "RUNDE 4", T - 40.0, y=440, dur=0.9)
    if ko <= T < ko + 0.1:
        img = impact_frame(img, 1 - (T - ko) / 0.1)
    stamp(img, "VORBEI", W / 2, 620, T - 41.06, size=100, angle=-7)
    return img


def sc_sanchez(T):
    ko = 46.1
    fr = C.ring_frame("riad_lila", T, 42.06, 47.02, 1.08, 1.18, shake=shake_at(T, [45.5, ko], 16))
    rot_b = fall_angle(T, ko, side=-1, max_a=86, dur=0.35) if T >= ko - 0.05 else 0
    fight(fr, T, AK, SANCHEZ, hits_a=[44.3, 45.0, 45.5, ko - 0.12], hits_b=[44.7], rot_b=rot_b, ref=True,
          extra_a=dict(mouth="teeth"), extra_b=dict(blink=True, mouth="o", brows="sad") if T > ko else None)
    img = fr.img
    phone_lights(img, T, 240, 600, 200, 41, burst=1.0 if T > ko else 0.0)
    camera_flashes(img, T, 120, 520, 16 if T > ko else 6, 43)
    if T < 43.74:
        M.big_year(img, "2024", T - 42.06)
    name_plate(img, "FRANK", "SANCHEZ", T - 43.74, dur=1.3)
    round_chip(img, "RUNDE 7", T - 45.12, y=440, dur=0.9)
    if ko <= T < ko + 0.1:
        img = impact_frame(img, 1 - (T - ko) / 0.1)
    stamp(img, "K.O.", W / 2, 620, T - 46.2, size=110, angle=-7)
    return img


def sc_like(T):
    ax, ay, ppm = plate("riad_lila").anc["C2"]
    fr = Frame("riad_lila", zoom=lerp(1.4, 1.5, seg(T, 47.02, 50.44)), center=(ax, ay - 0.85 * ppm))
    k = ease_out(seg(T, 47.05, 47.35))
    fr.add(AK, dict(la=(lerp(25, 150, k), 15), ra=(lerp(25, 150, k), 15), mouth="teeth", blink=blink(T)), "C2")
    fr.flush()
    img = fr.img
    phone_lights(img, T, 200, 900, 220, 45)
    confetti(img, T, 47.05, gold=True, n=60)
    if T < 49.1:
        round_chip(img, "WER HÄLT IHN AUF?", T - 47.84, y=440, dur=1.3, col=WHITE)
    FM.cta_like(img, T - 49.2, cy=620)
    return img


def sc_zhang_intro(T):
    ax, ay, ppm = plate("riad_rot").anc["Rfar"]
    k = ease(seg(T, 50.44, 54.86))
    fr = Frame("riad_rot", zoom=lerp(1.3, 1.18, k), center=(ax - 40, ay - 0.52 * ppm))
    fr.add(ZHANG, dict(guard(T), gaze=(-1, 0), blink=blink(T), brows="angry", mouth="flat"), "Rfar")
    fr.flush()
    img = fr.img
    phone_lights(img, T, 150, 700, 220, 47)
    round_chip(img, "DAS BIST DU", T - 51.34, y=440, dur=1.4, col=WHITE)
    name_plate(img, "ZHILEI", "ZHANG", T - 52.84, dur=1.4)
    stamp(img, "BIG BANG", W / 2, 1060, T - 54.28, size=70, angle=-6, col=RED)
    if T < 50.54:
        flash(img, 1 - seg(T, 50.44, 50.54))
    return img


def sc_r5(T):
    down = 61.0
    up = 66.72
    fr = C.ring_frame("riad_rot", T, 54.86, 67.84, 1.08, 1.28, shake=shake_at(T, [60.26, down], 18))
    is_down = down + 0.25 <= T < up
    rot_a = fall_angle(T, down, side=1, max_a=40, dur=0.25) if down <= T < down + 0.25 else 0
    ex_b = dict(mouth="grin" if T > 61.2 else "teeth", brows="angry")
    ex_a = dict(mouth="o", brows="sad") if is_down else dict(mouth="flat")
    if T >= up:
        k = ease_out(seg(T, up, up + 0.4))
        ex_a = dict(mouth="teeth", brows="angry", gaze=(1, 0))
        ex_b = dict(mouth="o", brows="raised")
    fight(fr, T, AK, ZHANG, hits_a=[59.0], hits_b=[59.4, 60.15], rot_a=rot_a, down_a=is_down, ref=T > 58.4,
          extra_a=ex_a, extra_b=ex_b)
    img = fr.img
    phone_lights(img, T, 240, 600, 220, 49, burst=seg(T, 61.0, 62.0) * (1 - seg(T, 65.5, 66.5)))
    camera_flashes(img, T, 120, 520, 18 if down < T < 64 else 6, 51)
    if T < 57.7:
        stamp(img, "FEBRUAR 2025", W / 2, 520, T - 54.86, size=56, angle=-4, col=WHITE, dur=2.8)
    if 57.74 <= T < 58.5:
        round_chip(img, "RIAD", T - 57.74, y=440, dur=0.8, col=YEL)
    round_chip(img, "RUNDE 5", T - 58.52, y=440, dur=1.4)
    if 60.15 <= T < 60.25:
        img = impact_frame(img, 1 - (T - 60.15) / 0.1)
    stamp(img, "NIEDERSCHLAG", W / 2, 1060, T - 61.46, size=64, angle=-7, dur=1.3)
    if 62.06 <= T < 64.2:
        round_chip(img, "ZUM 1. MAL AM BODEN", T - 62.06, y=330, dur=2.2, col=WHITE)
    if 64.32 <= T < 66.6:
        M.speech(img, 600, 560, "HAB ICH DICH!", T - 64.44, size=40, tail=(1, 1))
    heart_vignette(img, T, 62.0, 66.7, 0.35)
    if T >= 66.72:
        img = img.convert("RGBA")
        stamp(img, "STEHT AUF", W / 2, 1060, T - 66.8, size=64, angle=-6, col=GOLD)
    return img


def sc_r6(T):
    knee = 71.7
    body = [69.4, 69.9, 70.25, 70.55, 71.0]
    fr = C.ring_frame("riad_rot", T, 67.84, 76.64, 1.12, 1.28, shake=shake_at(T, body, 14))
    is_down = knee <= T < 76.64
    ex_b = dict(mouth="o", brows="sad", blink=T > 74.9) if T > 69.5 else dict(mouth="flat", brows="angry")
    ex_a = dict(mouth="teeth", brows="angry")
    rp, rw = None, "ref2"
    if 72.3 <= T < 74.9:
        cnt = 72.5 if T < 73.3 else (73.3 if T < 74.12 else 74.12)
        k = ease_out(seg(T, cnt, cnt + 0.15))
        rp = dict(la=(8, -10), ra=(lerp(60, 110, k), lerp(-40, 0, k)), mouth="open", gaze=(1, 0.5))
        rw = fr.anchor("C2", 0.25)
    elif T >= 74.9:
        k = ease_out(seg(T, 74.9, 75.2))
        rp = dict(la=(lerp(10, 120, k), 0), ra=(lerp(10, 120, k), 0), mouth="open")
        rw = fr.anchor("C2", 0.25)
    if T >= 75.14:
        k = ease_out(seg(T, 75.14, 75.4))
        ex_a = dict(la=(lerp(25, 155, k), 15), ra=(lerp(25, 155, k), 15), mouth="teeth", brows="angry", bob=0)
    fight(fr, T, AK, ZHANG, hits_a=body, rot_b=0, down_b=is_down, ref=True, ref_pose=rp, ref_where=rw,
          extra_a=ex_a, extra_b=ex_b)
    img = fr.img
    phone_lights(img, T, 240, 600, 230, 53, burst=1.0 if T > 74.9 else 0.0)
    camera_flashes(img, T, 120, 520, 30 if T > 74.9 else 8, 55)
    round_chip(img, "RUNDE 6", T - 67.84, y=440, dur=1.2)
    if 69.3 < T < 71.0:
        round_chip(img, "KÖRPERTREFFER", T - 69.4, y=440, dur=1.6, col=WHITE)
    for h in body:
        if h <= T < h + 0.06:
            flash(img, 0.3)
    if knee <= T < knee + 0.1:
        img = impact_frame(img, 1 - (T - knee) / 0.1)
    for t, s in ((72.5, "8"), (73.3, "9"), (74.12, "10")):
        big_count(img, s, T - t, RED if s == "10" else WHITE)
    if T >= 74.88:
        confetti(img, T, 74.9, gold=True, n=90)
        stamp(img, "K.O.", W / 2, 620, T - 74.9, size=110, angle=-7, dur=1.0)
        stamp(img, "WBC-INTERIMSTITEL", W / 2, 1060, T - 75.3, size=48, angle=-6, col=GOLD)
    return img


def sc_usyk(T):
    ax, ay, ppm = plate("spot").anc["C"]
    fr = Frame("spot", zoom=lerp(0.98, 1.08, ease(seg(T, 76.64, 82.34))), center=(ax, ay - 0.42 * ppm))
    drop = 80.3
    walk = slide_in(T, 81.3, -3.2, 0.9) if T > 81.3 else 0.0
    pose = dict(la=(150, 15), ra=(150, 15), props=("belt_L", "beltup"), mouth="flat", blink=blink(T), bob=0)
    if T >= drop:
        k = ease_out(seg(T, drop, drop + 0.3))
        pose = dict(la=(lerp(150, 10, k), 0), ra=(lerp(150, 10, k), 0), mouth="smile", blink=blink(T), gaze=(-1, 0),
                    walk=(T * 1.8) if T > 81.3 else 0.0)
    fr.add(USYK, pose, fr.anchor("C", walk))
    fr.flush(tint=(0.92, 0.95, 1.05))
    img = fr.img
    if T >= drop:
        x, y, pp = fr.anchor("C")
        top = y - USYK["height"] * pp * 0.85
        for i, (dx, sp_) in enumerate(((-150, 1.6), (0, -1.2), (150, 2.2))):
            k = ease_out(seg(T, drop + i * 0.12, drop + i * 0.12 + 0.5), 2)
            C.fly_belt(img, (x + dx * 0.3, top), (x + dx, y - 10), k, 120, spin=sp_ * 0.3, arc=60)
            if k >= 1:
                C.fly_belt(img, (x + dx, y - 10), (x + dx, y - 10), 1.0, 120)
    if T < 77.86:
        M.big_year(img, "2026", T - 76.64)
    name_plate(img, "OLEKSANDR", "USYK", T - 77.86, dur=1.5)
    if 78.4 <= T < 79.5:
        round_chip(img, "PFLICHTKAMPF: KABAYEL", T - 78.4, y=440, dur=1.1, col=WHITE)
    stamp(img, "NIEDERGELEGT", W / 2, 620, T - 81.22, size=80, angle=-6)
    return img


def sc_champ(T):
    ax, ay, ppm = plate("wbc").anc["C2"]
    fr = Frame("wbc", zoom=lerp(1.12, 1.24, seg(T, 82.34, 86.04)), center=(ax, ay - 0.72 * ppm))
    k = ease_out(seg(T, 84.56, 84.86))
    fr.add(AK, dict(la=(lerp(25, 150, k), 15), ra=(lerp(25, 150, k), 15), props=("beltup",) if k > 0.5 else (),
                    mouth="teeth" if k > 0 else "flat", blink=blink(T)), "C2")
    fr.flush()
    img = fr.img
    phone_lights(img, T, 200, 900, 240, 57, burst=1.0 if T > 84.56 else 0.0)
    camera_flashes(img, T, 120, 520, 24 if T > 84.56 else 8, 59)
    round_chip(img, "EINEN TAG SPÄTER", T - 82.34, y=1060, dur=2.0, col=WHITE)
    if T >= 84.56:
        confetti(img, T, 84.56, gold=True, n=110)
    stamp(img, "WELTMEISTER", W / 2, 1060, T - 84.86, size=72, angle=-6, col=GOLD)
    if T < 82.44:
        flash(img, 1 - seg(T, 82.34, 82.44))
    return img


def sc_schmeling(T):
    ax, ay, ppm = plate("spot").anc["C"]
    fr = Frame("spot", zoom=lerp(1.0, 1.1, ease(seg(T, 86.04, 91.94))), center=(ax, ay - 0.55 * ppm))
    fr.add(AK, dict(la=(25, -20), ra=(25, -20), props=("belt_L",), mouth="flat", brows="angry", gaze=(-1, 0),
                    blink=blink(T)), fr.anchor("C", 0.38))
    fr.flush(tint=(1.0, 0.95, 0.85))
    img = fr.img
    if T >= 88.3:
        a = 0.6 * ease_out(seg(T, 88.3, 88.9))
        K.ghost(img, SCHMELING, dict(la=(25, -20), ra=(25, -20), props=("belt_R",), gaze=(1, 0), mouth="flat"),
                fr.anchor("C", -0.42), a)
    K.dust(img, T, W / 2, 0, 1000, 70)
    fact_box(img, "ERSTER DEUTSCHER", "SCHWERGEWICHTS-\nWELTMEISTER SEIT", T - 86.04, cy=1080) if T < 88.5 else None
    name_plate(img, "MAX", "SCHMELING", T - 88.64, dur=1.0)
    if T >= 89.68:
        M.big_year(img, "1932", min(T - 89.68, 0.4))
    if T < 86.14:
        flash(img, 1 - seg(T, 86.04, 86.14))
    return img


def sc_record(T):
    ax, ay, ppm = plate("spot").anc["C"]
    fr = Frame("spot", zoom=lerp(0.85, 0.92, ease(seg(T, 91.94, 95.1))), center=(ax, ay - 0.12 * ppm))
    fr.add(AK, dict(la=(25, -20), ra=(25, -20), props=("belt_L",), mouth="flat", brows="angry", blink=blink(T)), "C")
    fr.flush(tint=(1.0, 0.95, 0.85))
    img = fr.img
    K.dust(img, T, W / 2, 0, 1000, 70)
    if T >= 91.94:
        v = 1 + int(seg(T, 91.94, 92.6) * 27)
        C.counter(img, "KÄMPFE", v, T - 91.94, y0=290)
    if T >= 93.46:
        v = 1 + int(seg(T, 93.46, 94.0) * 27)
        C.counter(img, "SIEGE", v, T - 93.46, y0=425, col=(40, 160, 70))
    stamp(img, "28:0", W / 2, 1060, T - 94.06, size=90, angle=-6, col=GOLD)
    return img


def sc_end(T):
    pos = N * 2 + TARGET - 6 + ease_out(seg(T, 95.1, 97.8), 2.5) * 6
    img = C.roulette_strip(T, pos)
    C.beams(img, T)
    C.title(img)
    flash(img, 0.45, (0, 0, 0))
    D.cta_end(img, T, 95.1, 96.6)
    if T < 95.2:
        flash(img, 1 - seg(T, 95.1, 95.2))
    if T > 101.2:
        flash(img, seg(T, 101.2, 101.6), (0, 0, 0))
    return img


SHOTS = [
    (0.0, "roulette", sc_roulette, None),
    (REVEAL, "reveal", sc_reveal, None),
    (12.04, "teaser", sc_teaser, None),
    (16.32, "ruhr", sc_ruhr, ("RUHRPOTT", "KINDHEIT")),
    (25.38, "euro", sc_euro, ("2017", "EUROPAMEISTER")),
    (28.56, "chisora", sc_chisora, ("MONTE CARLO · 2017", "EM-TITELKAMPF")),
    (31.44, "ignored", sc_ignored, ("2017–2023", "UNTERSCHÄTZT")),
    (34.52, "makh", sc_makh, ("RIAD · 23.12.2023", "KINGDOM ARENA")),
    (42.06, "sanchez", sc_sanchez, ("RIAD · 21.12.2024", "WBC-ELIMINATOR")),
    (47.02, "like", sc_like, None),
    (50.44, "zhang_intro", sc_zhang_intro, ("DU-PERSPEKTIVE", None)),
    (54.86, "r5", sc_r5, ("RIAD · 22.02.2025", "WBC INTERIM")),
    (67.84, "r6", sc_r6, ("RIAD · 22.02.2025", "WBC INTERIM")),
    (76.64, "usyk", sc_usyk, ("JUNI 2026", None)),
    (82.34, "champ", sc_champ, ("WBC-WELTMEISTER", "SCHWERGEWICHT")),
    (86.04, "schmeling", sc_schmeling, ("SEIT 1932", None)),
    (91.94, "record", sc_record, ("BILANZ", "UNGESCHLAGEN")),
    (95.1, "end", sc_end, None),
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


RED_WORDS = {"ausgebrochen", "du.", "geknallt.", "deutschland.", "ende,", "verloren.", "kurdisch,", "dönerladen",
             "kämpfen.", "europameister.", "chisora", "knapp.", "ernst.", "makhmudov.", "ungeschlagen.", "dreimal",
             "vorbei.", "sanchez.", "k.o.", "like", "dran.", "zhang.", "bang.", "körper.", "boden.", "karriere.",
             "auf.", "knie.", "zehn.", "raus.", "usyk", "niederlegt.", "weltmeister.", "schmeling.", "1932.",
             "siege.", "speicher", "video.", "freund,", "kabayel"}
FIX = {"Machmudov.": "Makhmudov.", "Riat.": "Riad.", "Usig": "Usyk", "Gürtelnieder.": "Gürtel nieder.",
       "Vierter": "Vierte", "Siebter": "Siebte", "später.": "später:", "Schwergewichtsweltmeister":
       "Schwergewichts-Weltmeister", "28": "Achtundzwanzig", "Ende,": "Ende.", "Mann": "Mann"}


def load_words():
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    out = []
    i = 0
    while i < len(raw):
        w = dict(raw[i])
        s = FIX.get(w["w"], w["w"])
        if w["w"] == "Arslan" and i + 1 < len(raw) and raw[i + 1]["w"] == "Beck":
            out.append({"w": "Arslanbek", "t0": w["s"], "t1": raw[i + 1]["e"], "red": False})
            i += 2
            continue
        if w["w"] == "K" and i + 1 < len(raw) and raw[i + 1]["w"].startswith(".O"):
            out.append({"w": "K.o.", "t0": w["s"], "t1": raw[i + 1]["e"], "red": True})
            i += 2
            continue
        if w["w"] == "Kabayel" and w["s"] < 12:
            s = "Kabayel."
        if w["w"] == "Gürtelnieder.":
            mid = (w["s"] + w["e"]) / 2
            out.append({"w": "Gürtel", "t0": w["s"], "t1": mid, "red": False})
            out.append({"w": "nieder.", "t0": mid, "t1": w["e"], "red": True})
            i += 1
            continue
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": s.lower() in RED_WORDS})
        i += 1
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
        elif s == "maximal":
            cam.hit(w["t0"], 1.4)
            cam.pulse(w["t0"], a=0.55, dur=0.7)
        elif s.startswith("geknallt"):
            cam.hit(w["t0"], 0.9)
        elif s == "agit" and w["t0"] < 12:
            cam.hit(w["t0"], 1.0)
        elif w["red"] and w["t0"] > REVEAL:
            cam.punch(w["t0"], 0.035, 0.18)
    for t0, name, fn, hd in SHOTS:
        if t0 > REVEAL + 0.1 and name != "end":
            cam.whip(t0, 70)
            cam.shake(t0, 8, 0.2)
    for t, s in ((12.5, 0.6), (13.3, 0.6), (14.1, 0.6), (14.9, 0.8), (15.28, 0.8), (21.78, 0.5), (27.54, 0.8),
                 (30.66, 0.6), (32.76, 0.6), (38.6, 0.7), (39.06, 0.7), (39.26, 0.7), (40.9, 1.6), (41.06, 0.8),
                 (46.1, 1.6), (54.28, 0.8), (60.15, 1.6), (61.0, 1.2), (61.46, 0.8), (66.8, 0.8), (69.4, 0.5),
                 (69.9, 0.5), (70.25, 0.5), (70.55, 0.5), (71.0, 0.9), (71.7, 1.4), (72.5, 0.6), (73.3, 0.7),
                 (74.12, 1.0), (74.9, 1.4), (81.22, 0.9), (84.86, 1.1), (89.68, 0.8), (94.06, 1.0)):
        cam.hit(t, s)
    for t in (40.9, 46.1, 60.15, 74.12):
        cam.pulse(t, a=0.45, dur=0.5)
    cam.zblur(59.8, 60.15, 0.2)
    cam.zblur(71.3, 71.7, 0.2)
    cam.punch(86.04, 0.1, 0.9)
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
    warm = 0.6 if name in ("roulette", "reveal", "teaser") else (0.3 if name in ("ignored", "schmeling") else 1.0)
    out = C.grade(img, i, warm=warm)
    out.save(dst, compress_level=1)


def init(work):
    global GROUPS, CAM
    C.WORK = work
    GROUPS = C.caption_groups(load_words())
    CAM = build_cam()


def make_gym(work):
    """Joshua-Gym ohne dessen Vereinsschild: Schild übermalen, eigene Aufschrift."""
    pd = os.path.join(work, "plates")
    if os.path.exists(os.path.join(pd, "gym_ak.png")):
        return
    im = Image.open(os.path.join(pd, "gym.png")).convert("RGBA")
    d = ImageDraw.Draw(im)
    col = im.getpixel((240, 600))
    d.rectangle([186, 548, 936, 656], fill=col)
    f = font("mont", 46)
    s = "BOXGYM"
    tw = d.textlength(s, font=f)
    d.text((561 - tw / 2, 575), s, font=f, fill=(236, 200, 120))
    im.save(os.path.join(pd, "gym_ak.png"))
    for ext in (".json", "_bag.png"):
        src = os.path.join(pd, "gym" + ext)
        if os.path.exists(src):
            open(os.path.join(pd, "gym_ak" + ext), "wb").write(open(src, "rb").read())


def main():
    work, dst = sys.argv[1:3]
    C.WORK = work
    make_gym(work)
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
