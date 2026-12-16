"""Komponiert alle Frames für „UFC Roulette – Conor McGregor“ (2,5D-Look).

  python compose.py <work> <outframes> [--range a b] [--frames t1,t2,...] [--jobs N]

Nutzt Zeichen-, Effekt- und UI-Bausteine aus anthony_joshua/compose.py.
<work> enthält plates/, words.json und fonts/.
"""
import importlib.util
import json
import math
import os
import random
import sys
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("ajcompose", os.path.join(HERE, "..", "anthony_joshua", "compose.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)
P = C.P

from fighters import (ALDO, ALDO_TRACK, DIAZ, HOLLOWAY, KHABIB, MAY, MC, MC_RED, POIRIER, REF_UFC,  # noqa: E402
                      roulette_fighters)

W, H, FPS = C.W, C.H, C.FPS
RED, YEL, WHITE, GOLD = C.RED, C.YEL, C.WHITE, C.GOLD
TOTAL = 100.7
Frame, plate, flash, glow_spot = C.Frame, C.plate, C.flash, C.glow_spot
seg, ease, ease_out, lerp, clamp = C.seg, C.ease, C.ease_out, C.lerp, C.clamp
font, text_w, draw_spaced = C.font, C.text_w, C.draw_spaced
stamp, name_plate, round_chip, fact_box = C.stamp, C.name_plate, C.round_chip, C.fact_box
blink, guard, slide_in, shake_at, fall_angle = C.blink, C.guard, C.slide_in, C.shake_at, C.fall_angle
camera_flashes, confetti, fight = C.camera_flashes, C.confetti, C.fight
C.REF = REF_UFC
GROUPS = None

# ------------------------------------------------------------------ Roulette
FIGHTERS = roulette_fighters()
_order = [0, 3, 6, 1, 8, 2, 10, 4, 12, "MC", 5, 7, 9, 11, 13]
C.CELLS = [("McGREGOR", None) if o == "MC" else FIGHTERS[o] for o in _order]
C.N = len(C.CELLS)
TARGET = _order.index("MC")
N = C.N
SPIN_END = 4.8
REVEAL = 6.6


def roulette_pos(T):
    return ease_out(seg(T, 0.0, SPIN_END), 3.2) * (N + TARGET)


def header(img, sub, chip=None):
    C.pill(img, W / 2, 178, "UFC ROULETTE · McGREGOR", 21)
    if sub:
        C.pill(img, W / 2, 218, sub, 19, dot=True)
    if chip:
        C.pill(img, W / 2, 258, chip, 15, fill=(10, 10, 10), outline=(200, 110, 45))


def title(img, alpha=1.0):
    if alpha <= 0:
        return
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    f = font("mont", 56)
    a, b = "UFC ", "ROULETTE"
    wa, wb = d.textlength(a, font=f), d.textlength(b, font=f)
    x = W / 2 - (wa + wb) / 2
    for s, col, xx in ((a, WHITE, x), (b, RED, x + wa)):
        d.text((xx, 96), s, font=f, fill=col, stroke_width=3, stroke_fill=(20, 0, 0))
    if alpha < 1:
        lay.putalpha(lay.split()[3].point(lambda v: int(v * alpha)))
    img.alpha_composite(lay)


def irish_flag(img, cx, cy, w):
    h = w * 0.6
    d = ImageDraw.Draw(img)
    for sx in (-1, 1):
        d.line([(cx + sx * w * 0.35, cy - h / 2), (cx + sx * w * 0.2, cy - h / 2 - 60)], fill=(40, 40, 44), width=4)
    x0 = cx - w / 2
    for k, c in enumerate(((22, 155, 72), (245, 245, 245), (255, 136, 30))):
        d.rectangle([x0 + k * w / 3, cy - h / 2, x0 + (k + 1) * w / 3, cy + h / 2], fill=c)
    d.rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], outline=P.OUT, width=4)


def sc_roulette(T):
    pos = roulette_pos(T)
    img = C.roulette_strip(T, pos)
    d = ImageDraw.Draw(img)
    if T > REVEAL - 0.4:
        k = ease(seg(T, REVEAL - 0.4, REVEAL))
        z = 1 + 1.4 * k
        cy = 610
        big = img.resize((int(W * z), int(H * z)), Image.BICUBIC)
        tx = W / 2 * z - W / 2
        ty = cy * z - lerp(cy, H / 2, k)
        img = big.crop((int(tx), int(ty), int(tx) + W, int(ty) + H))
        d = ImageDraw.Draw(img)
    C.beams(img, T)
    title(img, 1 - seg(T, REVEAL - 0.45, REVEAL - 0.25))
    if T < REVEAL - 0.45:
        d.rectangle([W / 2 - 3, 300, W / 2 + 3, 905], fill=(255, 200, 30))
        d.ellipse([W / 2 - 9, 290, W / 2 + 9, 308], fill=(255, 200, 30))
    t_on = stamp_time()
    if t_on is not None:
        stamp(img, "AUSGEBROCHEN", W / 2, 1000, T - t_on, size=38)
    return img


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


def sc_reveal(T):
    fr = Frame("cell", zoom=lerp(1.12, 1.22, ease(seg(T, REVEAL, 12.4))), center=(540, 1010))
    pose = dict(la=(25, -152), ra=(25, -152), bob=math.sin(T * 4) * 0.8, blink=False)
    if T > 8.6:
        k = ease_out(seg(T, 8.6, 8.9))
        pose["ra"] = (lerp(25, 95, k), lerp(-152, -10, k))
        pose["mouth"] = "grin"
    fr.layer("broken")
    irish_flag(fr.img, W / 2, 245, 130)
    fr.add(MC_RED, pose, "out", tint=(1.0, 0.85, 0.85))
    fr.flush()
    img = fr.img
    C.beams(img, T)
    if T > 8.1:
        stamp(img, "ULTRA COOKED", W / 2, 1110, T - 8.14, size=62, angle=-7, dur=1.75)
    d = ImageDraw.Draw(img)
    k = min(1.0, (T - 9.86) / 0.15)
    if k > 0:
        fs_ = 72
        a, b = "CONOR ", "McGREGOR"
        while True:
            f = font("mont", fs_)
            wa, wb = d.textlength(a, font=f), d.textlength(b, font=f)
            if wa + wb < W - 50:
                break
            fs_ -= 3
        x = W / 2 - (wa + wb) / 2
        y = 780 - 20 * (1 - k)
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        for s, col, xx in ((a, WHITE, x), (b, RED, x + wa)):
            ld.text((xx, y), s, font=f, fill=col, stroke_width=4, stroke_fill=(15, 0, 0))
        lay.putalpha(lay.split()[3].point(lambda v: int(v * k)))
        img.alpha_composite(lay)
    if T >= 10.96:
        fs = font("mont", 27)
        s1, s2 = "AUS ", "IRLAND"
        w1, w2 = text_w(d, s1, fs, 6), text_w(d, s2, fs, 6)
        x = W / 2 - (w1 + w2) / 2
        draw_spaced(d, (x, 880), s1, fs, WHITE, 6, 2, (10, 0, 0))
        draw_spaced(d, (x + w1, 880), s2, fs, (40, 200, 90), 6, 2, (10, 0, 0))
    if T < REVEAL + 0.2:
        img = C.glitch(img, 1 - seg(T, REVEAL, REVEAL + 0.2))
    return img


def sc_teaser(T):
    """„Bleib bis zum Ende“: Vorschau auf das Ende, grau und verrauscht."""
    fr = Frame("oct_gold", zoom=lerp(1.25, 1.4, seg(T, 12.4, 16.7)), center=(540, 1150))
    fr.add(MC["mma"], dict(blink=True, mouth="o", brows="sad", la=(30, -60), ra=(40, -70)), fr.anchor("C2", -0.55), rot=-80)
    fr.add(HOLLOWAY, dict(la=(25, -152), ra=(25, -152), gaze=(-1, 0.6), mouth="o", brows="raised"),
           fr.anchor("Rfar", 0.2))
    fr.flush()
    img = C.gray(fr.img, (1.0, 0.9, 0.9))
    r = random.Random(int(T * FPS))
    if r.random() < 0.25:
        img = C.glitch(img, r.uniform(0.3, 1.0))
    stamp(img, "???", W / 2, 620, T - 15.46, size=90, angle=-6)
    if T < 12.5:
        flash(img, 1 - seg(T, 12.4, 12.5))
    return img


# ------------------------------------------------------------------ Szenen
def speech(img, cx, cy, s, age, size=40, tail=(-1, 1), dur=None):
    if age < 0 or (dur and age > dur):
        return
    k = ease_out(age / 0.15)
    d = ImageDraw.Draw(img)
    f = font("anton", int(size * (0.7 + 0.3 * k)))
    lines = s.split("\n")
    tw = max(d.textlength(ln, font=f) for ln in lines)
    lh = f.size * 1.15
    bw, bh = tw + 50, lh * len(lines) + 30
    box = [cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2]
    tx, ty = cx + tail[0] * bw * 0.25, box[3] - 4
    d.polygon([(tx - 18, ty), (tx + 18, ty), (tx + tail[0] * 34, ty + 46 * tail[1])], fill=WHITE, outline=P.OUT)
    d.rounded_rectangle(box, radius=26, fill=WHITE, outline=P.OUT, width=5)
    d.polygon([(tx - 15, ty - 6), (tx + 15, ty - 6), (tx + tail[0] * 30, ty + 40 * tail[1])], fill=WHITE)
    y = box[1] + 15
    for ln in lines:
        lw = d.textlength(ln, font=f)
        d.text((cx - lw / 2, y), ln, font=f, fill=(20, 20, 30))
        y += lh


def sc_dublin(T):
    fr = Frame("dublin", zoom=lerp(1.1, 1.22, ease(seg(T, 16.7, 23.1))), center=(540, 1060))
    pose = dict(blink=blink(T), gaze=(0, 0), mouth="flat")
    props = []
    if T > 17.6:
        k = ease_out(seg(T, 17.6, 17.9))
        pose["ra"] = (lerp(6, 120, k), lerp(-8, 25, k))
        props.append("wrench_R")
    if T > 18.9:
        k = ease_out(seg(T, 18.9, 19.2))
        pose["la"] = (lerp(6, 110, k), lerp(-8, 30, k))
        props.append("letter_L")
        pose["brows"] = "sad"
    if T > 20.1:
        pose.update(la=(30, -30), ra=(30, -30), mouth="frown", brows="sad", gaze=(0, -1))
        props = []
    if T > 21.1:
        k = ease_out(seg(T, 21.1, 21.35))
        pose.update(la=(lerp(30, 150, k), 20), ra=(lerp(30, 150, k), 20), mouth="open", brows="angry", gaze=(0, 0))
    pose["props"] = tuple(props)
    fr.add(MC["track"], pose, "C")
    fr.flush(tint=(0.95, 0.98, 1.02))
    img = fr.img
    if 18.98 <= T < 20.1:
        stamp(img, "SOZIALHILFE", W / 2, 1060, T - 18.98, size=40, angle=-5)
    if T >= 20.14 and T < 21.1:
        round_chip(img, "KONTO: 0 €", T - 20.14, y=440, dur=1.0, col=RED)
    speech(img, W / 2 + 40, 430, "ICH WERDE\nDER GRÖSSTE!", T - 21.35, size=46)
    return img


def sc_presser(T):
    fr = Frame("presser", zoom=lerp(1.05, 1.18, ease(seg(T, 23.1, 30.5))), center=(540, 1080))
    grab = T > 27.6
    mouth = "open" if (25.82 < T < 30.5 and int(T * 7) % 2 == 0) else "grin"
    mc = dict(blink=blink(T), gaze=(1, 0), mouth=mouth if T > 25.8 else "smile")
    if 25.82 < T < 27.5:
        mc["ra"] = (95, -5)
    if grab:
        k = ease_out(seg(T, 27.6, 27.9))
        mc.update(la=(lerp(8, 155, k), 20), ra=(lerp(8, 155, k), 20), props=("beltup",), mouth="grin")
    al = dict(blink=blink(T, 3), gaze=(-1, 0), mouth="flat", brows="angry", props=() if grab else ("belt_L",))
    fr.add(MC["suit"], mc, "L")
    fr.add(ALDO_TRACK, al, "R")
    fr.flush(tint=(1.0, 0.97, 0.95))
    img = fr.img
    camera_flashes(img, T, 500, 1250, 10 if T < 28.6 else 34, 7)
    name_plate(img, "JOSÉ", "ALDO", T - 23.28, dur=1.0)
    if 24.28 <= T < 25.8:
        fact_box(img, "BILANZ", "10 JAHRE\nUNGESCHLAGEN", T - 24.28, cy=640)
    speech(img, 230, 420, "#@!%&?!", T - 26.9, size=56, tail=(1, 1), dur=1.4)
    if grab and T < 28.0:
        flash(img, 0.3 * (1 - seg(T, 27.6, 28.0)))
    return img


def sc_aldo(T):
    sh = shake_at(T, [32.62])
    fr = C.ring_frame("oct_blue", T, 30.5, 36.9, 1.03, 1.08, shake=sh)
    ko = 32.7
    rot_b = fall_angle(T, ko, side=-1, max_a=84, dur=0.35)
    belt = T > 35.1
    ex_a = None
    if belt:
        k = ease_out(seg(T, 35.1, 35.4))
        ex_a = dict(la=(lerp(25, 155, k), 20), ra=(lerp(25, 155, k), 20), props=("beltup",), mouth="grin", bob=0)
    elif T > ko:
        ex_a = dict(mouth="grin")
    ex_b = dict(blink=True, mouth="o") if T > ko else None
    fight(fr, T, MC["mma"], ALDO, hits_a=[32.5], tint=(0.95, 0.97, 1.05), rot_b=rot_b, extra_a=ex_a, extra_b=ex_b,
          dx_b=slide_in(T, 30.6, 2.4, 0.45), ref=T > 33.2,
          ref_pose=dict(la=(90, 0), ra=(90, 0), mouth="open") if T > 33.2 and not belt else None)
    img = fr.img
    camera_flashes(img, T, 120, 520, 10)
    if ko < T < ko + 0.12:
        flash(img, 0.45, (255, 255, 255))
    stamp(img, "K.O.", W / 2, 1060, T - 32.9, size=60, angle=-6, dur=1.0)
    if 33.44 <= T < 35.0:
        clock(img, "0:13", T - 33.44)
    if belt:
        confetti(img, T, 35.16, gold=True)
    return img


def clock(img, s, age, y=330, col=YEL):
    if age < 0:
        return
    k = ease_out(age / 0.15)
    d = ImageDraw.Draw(img)
    f = font("anton", int(120 * (1.3 - 0.3 * k)))
    tw = d.textlength(s, font=f)
    bx = [W / 2 - tw / 2 - 30, y, W / 2 + tw / 2 + 30, y + f.size * 1.25]
    d.rounded_rectangle(bx, radius=18, fill=(12, 12, 12), outline=col, width=6)
    d.text((W / 2 - tw / 2, y + 4), s, font=f, fill=col)


def sc_diaz(T):
    fr0 = plate("oct_red")
    if T < 44.4:
        fr = C.ring_frame("oct_red", T, 36.9, 44.4, 1.03, 1.1)
    else:
        q = ease(seg(T, 44.4, 45.4))
        ax, ay, ppm = fr0.anc["C2"]
        fr = Frame("oct_red", zoom=lerp(1.1, 1.75, q),
                   center=(lerp(540, ax - 0.2 * ppm, q), lerp(1120, ay - 1.15 * ppm, q)))
    choke = T > 40.6
    if not choke:
        fight(fr, T, MC["mma"], DIAZ, hits_a=[39.6], hits_b=[39.9, 40.2], tint=(1.03, 0.95, 0.93),
              dx_b=slide_in(T, 37.0, 2.6, 0.5), extra_b=dict(mouth="smile") if T < 39.4 else None, ref=True)
    else:
        tap = 43.3 < T < 44.4
        mc = dict(sit=True, head_dy=-2.0, mouth="o" if T < 44.4 else "flat", brows="sad", gaze=(0, 0),
                  la=(20, -40), ra=((60 + 50 * math.sin(T * 30)) if tap else 30, -20), blink=blink(T))
        if T > 44.4:
            mc.update(gaze=(0.3, -1), ra=(18, -45), la=(18, -45))
        wa = fr.anchor("C2", -0.2, C.KNEE)
        wb = fr.anchor("C2", 0.05)
        wb = (wb[0], wb[1] - 0.25 * wb[2], wb[2] * 0.99)
        dz = dict(la=(120, -95), ra=(120, -95), gaze=(-0.4, -0.8), mouth="teeth", brows="angry", blink=blink(T, 4))
        if T < 44.4:
            fr.add(DIAZ, dz, wb, z=0)
        fr.add(MC["mma"], mc, wa, shadow=False)
        if T < 44.4:
            fr.add(C.REF, dict(gaze=(-1, 0), mouth="open" if tap else "flat", la=(90, 0) if T > 43.8 else (8, -10)),
                   "ref2", z=-1)
        fr.flush(tint=(1.03, 0.95, 0.93))
    img = fr.img
    camera_flashes(img, T, 120, 520, 8, 2)
    name_plate(img, "NATE", "DIAZ", T - 37.84, dur=1.2)
    round_chip(img, "ERSATZGEGNER", T - 39.14, dur=1.1, col=WHITE)
    if 40.6 < T < 43.3:
        round_chip(img, "WÜRGEGRIFF", 0.3, dur=5, col=RED)
    if 43.36 < T < 43.9:
        stamp(img, "TAP", W / 2 - 120, 700, T - 43.36, size=50, angle=10, dur=0.6, col=YEL)
    stamp(img, "AUFGEGEBEN", W / 2, 1060, T - 43.8, size=44, angle=-6, dur=0.7)
    if T > 44.4:
        C.glow_spot(img, W / 2, 640, 500, (0, 0, 0), 0.0)
    return img


def sc_rematch(T):
    if T < 49.4:
        sh = shake_at(T, [48.05, 48.5])
        fr = C.ring_frame("oct_blue", T, 47.6, 49.4, 1.03, 1.06, shake=sh)
        fight(fr, T, MC["mma"], DIAZ, hits_a=[47.95, 48.4, 48.9], hits_b=[48.2, 48.7], tint=(0.95, 0.97, 1.05),
              ref=True)
        img = fr.img
        camera_flashes(img, T, 120, 520, 10, 4)
        round_chip(img, "SIEG NACH PUNKTEN", T - 48.5, dur=0.9, col=WHITE)
        return img
    ax, ay, ppm = plate("oct_blue").anc["C2"]
    fr = Frame("oct_blue", zoom=lerp(1.4, 1.5, seg(T, 49.4, 52.2)), center=(ax, ay - 0.85 * ppm))
    k = ease_out(seg(T, 49.5, 49.8))
    pose = dict(la=(lerp(25, 150, k), 15), ra=(lerp(25, 150, k), 15), mouth="grin", blink=blink(T),
                props=("belt_L", "belt_R"))
    fr.add(MC["mma"], pose, "C2")
    fr.flush(tint=(0.95, 0.97, 1.05))
    img = fr.img
    camera_flashes(img, T, 120, 900, 26, 5)
    confetti(img, T, 49.5, gold=True, n=90)
    stamp(img, "2 GÜRTEL", W / 2, 1060, T - 50.64, size=54, angle=-6, col=GOLD)
    if T < 49.5:
        flash(img, 1 - seg(T, 49.4, 49.5))
    return img


def money(img, T, t0, n=60):
    if T < t0:
        return
    age = T - t0
    r = random.Random(77)
    for i in range(n):
        x0 = r.uniform(-30, W + 30)
        v = r.uniform(220, 420)
        y = -40 + v * age - r.uniform(0, 500)
        if y < -60 or y > H + 40:
            continue
        x = x0 + math.sin(age * r.uniform(2, 4) + i) * 40
        a = math.degrees(math.sin(age * r.uniform(2, 5) + i)) * 0.8
        bill = Image.new("RGBA", (64, 30), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bill)
        bd.rectangle([0, 0, 63, 29], fill=(110, 170, 100), outline=(30, 70, 30), width=2)
        bd.ellipse([24, 6, 40, 23], fill=(70, 130, 70))
        bd.text((5, 6), "$", font=font("anton", 16), fill=(30, 70, 30))
        bill = bill.rotate(a, expand=True, resample=Image.BICUBIC)
        img.alpha_composite(bill, (int(x), int(y)))


def sc_mayweather(T):
    sh = shake_at(T, [52.9, 53.6], 8)
    fr = C.ring_frame("boxring", T, 52.2, 55.2, 1.03, 1.08, shake=sh)
    fight(fr, T, MC["boxing"], MAY, hits_a=[52.6, 53.9], hits_b=[52.85, 53.55, 54.3], tint=(1.0, 0.96, 0.9),
          dx_b=slide_in(T, 52.25, 2.4, 0.4), extra_b=dict(mouth="smile"), ref=True)
    img = fr.img
    camera_flashes(img, T, 120, 520, 12, 8)
    money(img, T, 53.2)
    if 53.24 <= T < 55.2:
        fact_box(img, "GAGE (LAUT BERICHTEN)", "100 MIO. $", T - 53.24, cy=640)
    name_plate(img, "FLOYD", "MAYWEATHER", T - 54.1, dur=1.1)
    return img


def dolly_sprite(k=1.0):
    im = Image.new("RGBA", (int(70 * k), int(120 * k)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lw = max(2, int(5 * k))
    d.line([(20 * k, 8 * k), (20 * k, 100 * k), (60 * k, 100 * k)], fill=(170, 30, 30), width=int(9 * k), joint="curve")
    d.line([(20 * k, 8 * k), (20 * k, 100 * k), (60 * k, 100 * k)], fill=P.OUT, width=lw)
    d.line([(8 * k, 8 * k), (32 * k, 8 * k)], fill=P.OUT, width=int(8 * k))
    d.ellipse([10 * k, 92 * k, 34 * k, 116 * k], fill=(25, 25, 28), outline=P.OUT, width=lw)
    return im


def crack(img, cx, cy, r, seed=3):
    rr = random.Random(seed)
    d = ImageDraw.Draw(img)
    for i in range(11):
        a = i / 11 * 2 * math.pi + rr.uniform(-0.2, 0.2)
        pts = [(cx, cy)]
        x, y = cx, cy
        for s in range(4):
            x += math.cos(a + rr.uniform(-0.4, 0.4)) * r / 4
            y += math.sin(a + rr.uniform(-0.4, 0.4)) * r / 4 * 0.7
            pts.append((x, y))
        d.line(pts, fill=(235, 240, 250), width=3)
    for q in (0.3, 0.6):
        d.ellipse([cx - r * q, cy - r * q * 0.7, cx + r * q, cy + r * q * 0.7], outline=(220, 228, 240), width=2)


def sc_bus(T):
    hit = 57.25
    sh = shake_at(T, [hit], 18)
    fr = Frame("bus", zoom=lerp(1.08, 1.15, seg(T, 55.2, 59.3)), center=(540, 1000), shake=sh)
    k = ease_out(seg(T, 55.95, 56.35))
    pose = dict(blink=blink(T), gaze=(1, 0.3), mouth="teeth", brows="angry",
                la=(lerp(150, 70, seg(T, 56.35, 56.6)), 10), ra=(lerp(150, 70, seg(T, 56.35, 56.6)), 10))
    if T < 55.95:
        pose.update(la=(lerp(20, 150, k), 10), ra=(lerp(20, 150, k), 10))
    hands = None
    fr.add(MC["street"], pose, "mc")
    hands = fr.flush(tint=(0.9, 0.97, 1.0))
    img = fr.img
    wx, wy, ppm = fr.anchor("win")
    hx, hy = hands.get("mc", {}).get("R", (wx, wy))
    if T < 56.45:
        s = dolly_sprite(ppm / 180)
        img.alpha_composite(s, (int(hx - s.width / 2), int(hy - s.height)))
    elif T < hit:
        q = seg(T, 56.45, hit)
        s = dolly_sprite(ppm / 180).rotate(-q * 300, expand=True, resample=Image.BICUBIC)
        x = lerp(hx, wx, q)
        y = lerp(hy - 60, wy, q) - math.sin(q * math.pi) * 160
        img.alpha_composite(s, (int(x - s.width / 2), int(y - s.height / 2)))
    else:
        crack(img, wx, wy, 0.75 * ppm)
        if T < hit + 0.15:
            flash(img, 0.5 * (1 - seg(T, hit, hit + 0.15)))
        r = random.Random(5)
        for i in range(25):
            age = T - hit
            vx, vy = r.uniform(-260, 260), r.uniform(-320, 60)
            x = wx + vx * age
            y = wy + vy * age + 900 * age * age
            if y < H:
                ImageDraw.Draw(img).polygon([(x, y), (x + 8, y + 3), (x + 3, y + 9)], fill=(200, 220, 240))
    name_plate(img, "KHABIB", "NURMAGOMEDOV", T - 58.4, dur=0.9, size=56)
    return img


def sc_khabib(T):
    sh = shake_at(T, [60.4, 64.45], 12)
    fr = C.ring_frame("oct_green", T, 59.3, 65.3, 1.03, 1.08, shake=sh)
    td = 60.4
    if T < td:
        fight(fr, T, MC["mma"], KHABIB, hits_a=[59.7], hits_b=[60.0], tint=(0.95, 1.02, 0.95), ref=True)
    elif T < 64.4:
        tap = 62.6 < T < 63.8
        mc = dict(blink=blink(T), mouth="o", brows="sad", gaze=(0, 1), la=(8, -10),
                  ra=((100 + 50 * math.sin(T * 30)) if tap else 40, 0))
        fr.add(MC["mma"], mc, fr.anchor("C2", -0.75), rot=-88, shadow=False)
        kh = dict(sit=True, head_dy=-1, la=(28, 0), ra=(28, 0), mouth="teeth", brows="angry", gaze=(-0.6, -1),
                  blink=blink(T, 2), bob=math.sin(T * 9) * 0.8)
        fr.add(KHABIB, kh, fr.anchor("C2", 0.25, C.KNEE * 0.6))
        fr.add(C.REF, dict(gaze=(-1, 0.5), la=(90, 0) if T > 63.6 else (8, -10), mouth="open" if T > 63.6 else "flat"),
               "ref2", z=-1)
        fr.flush(tint=(0.95, 1.02, 0.95))
    else:
        q = seg(T, 64.4, 65.0)
        a = fr.anchor("C2", 0.2)
        b = fr.anchor("Rfar", 1.4, 0.9)
        x = lerp(a[0], b[0], ease(q))
        y = lerp(a[1], b[1], ease(q)) - math.sin(q * math.pi) * 120
        fr.add(MC["mma"], dict(sit=True, head_dy=-2, mouth="o", brows="sad", la=(18, -45), ra=(18, -45)),
               fr.anchor("Lfar", 0.3, C.KNEE), shadow=False)
        fr.add(KHABIB, dict(la=(150, 20), ra=(150, 20), mouth="teeth", brows="angry", gaze=(1, -0.5)),
               (x, y, a[2]), rot=-25 * q, shadow=q < 0.1)
        fr.flush(tint=(0.95, 1.02, 0.95))
    img = fr.img
    camera_flashes(img, T, 120, 520, 10, 9)
    if 60.9 <= T < 62.6:
        n = 1 + min(3, int(seg(T, 60.9, 61.95) * 4))
        round_chip(img, f"RUNDE {n}", 0.2, dur=5)
    stamp(img, "AUFGEGEBEN", W / 2, 1060, T - 63.66, size=44, angle=-6, dur=0.75)
    if T > 64.4:
        C.beams(img, T, 1.3)
        if int(T * 10) % 3 == 0:
            flash(img, 0.12, (255, 40, 40))
        stamp(img, "CHAOS", W / 2, 620, T - 64.4, size=70, angle=-8)
    return img


def sc_poirier(T):
    brk = 66.55
    sh = shake_at(T, [brk], 16)
    fr = C.ring_frame("oct_red", T, 65.3, 69.5, 1.03, 1.08, shake=sh)
    rot_a = fall_angle(T, brk, side=1, max_a=80, dur=0.35)
    ex_a = dict(blink=True, mouth="open", brows="sad") if T > brk else None
    fight(fr, T, MC["mma"], POIRIER, hits_a=[65.7], hits_b=[66.0, 66.35], tint=(1.03, 0.95, 0.93), rot_a=rot_a,
          extra_a=ex_a, dx_a=0.7 * abs(math.sin(math.radians(rot_a))), dx_b=slide_in(T, 65.35, 2.2, 0.4), ref=T > 66.8,
          ref_pose=dict(la=(90, 0), ra=(90, 0), mouth="open"))
    img = fr.img
    if brk < T < brk + 0.15:
        flash(img, 0.5, (255, 40, 40))
    stamp(img, "BEINBRUCH", W / 2, 1060, T - 66.86, size=48, angle=-6, dur=0.95)
    camera_flashes(img, T, 120, 900, 14 if T < 67.8 else 40, 12)
    if T > 67.86:
        live_chip(img, T)
    name_plate(img, "DUSTIN", "POIRIER", T - 65.5, dur=0.95)
    return img


def live_chip(img, T):
    d = ImageDraw.Draw(img)
    f = font("anton", 46)
    s = "LIVE"
    tw = d.textlength(s, font=f)
    x0 = W / 2 - (tw + 80) / 2
    d.rounded_rectangle([x0, 430, x0 + tw + 80, 500], radius=12, fill=(200, 20, 25))
    if int(T * 3) % 2 == 0:
        d.ellipse([x0 + 18, 452, x0 + 44, 478], fill=WHITE)
    d.text((x0 + 58, 432), s, font=f, fill=WHITE)


def cup(img, cx, cy, s, crossed_age):
    d = ImageDraw.Draw(img)
    w, h = 90 * s, 130 * s
    d.rounded_rectangle([cx - w / 2 + 6, cy - h / 2 + 10, cx + w / 2 + 6, cy + h / 2 + 10], radius=12, fill=(0, 0, 0, 120))
    d.polygon([(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w * 0.4, cy + h / 2), (cx - w * 0.4, cy + h / 2)],
              fill=(240, 240, 235), outline=P.OUT)
    d.rectangle([cx - w / 2 - 4, cy - h / 2 - 14, cx + w / 2 + 4, cy - h / 2 + 4], fill=(40, 110, 200), outline=P.OUT, width=3)
    d.rectangle([cx - w * 0.32, cy - h * 0.1, cx + w * 0.32, cy + h * 0.2], fill=(255, 255, 255), outline=(120, 120, 120))
    d.text((cx - w * 0.25, cy - h * 0.08), "TEST", font=font("anton", int(22 * s)), fill=(40, 40, 50))
    if crossed_age >= 0:
        k = ease_out(crossed_age / 0.12)
        r = w * 0.75 * (1.4 - 0.4 * k)
        for a, b in (((-1, -1), (1, 1)), ((-1, 1), (1, -1))):
            d.line([(cx + a[0] * r, cy + a[1] * r), (cx + b[0] * r, cy + b[1] * r)], fill=RED, width=int(18 * s))


def sc_doping(T):
    fr = Frame("desk", zoom=lerp(1.0, 1.1, seg(T, 69.5, 74.0)))
    img = fr.img
    for i, (t, x) in enumerate(((70.06, 170), (70.58, 360), (71.16, 550))):
        cup(img, x, 600, 1.25, T - t)
    if T >= 72.28:
        fact_box(img, "SPERRE", "18 MONATE", T - 72.28, cy=870)
    stamp(img, "GESPERRT", W / 2, 1060, T - 73.02, size=48, angle=-6)
    return img


def sc_final(T):
    if T < 79.4:
        k = ease(seg(T, 74.0, 78.0))
        fr = Frame("oct_gold", zoom=lerp(1.25, 1.0, k), center=(540, lerp(800, 1120, k)))
        fr.add(MC["mma"], dict(guard(T), gaze=(0, 0), blink=blink(T), brows="angry", mouth="grin"), fr.anchor("C2"))
        fr.flush(tint=(1.0, 0.95, 0.88))
        img = fr.img
        camera_flashes(img, T, 120, 650, 18, 21)
        if T >= 76.62:
            big_year(img, "2026", T - 76.62)
        round_chip(img, "5 JAHRE PAUSE", T - 78.0, y=440, dur=1.4, col=WHITE)
        if T < 74.1:
            flash(img, 1 - seg(T, 74.0, 74.1))
        return img
    knee = 89.1
    sh = shake_at(T, [83.4, 84.5, knee], 12)
    walk = ease(seg(T, 85.8, 86.8))
    z1 = lerp(1.05, 1.22, walk)
    fr = Frame("oct_gold", zoom=z1, center=(540, lerp(1120, 1080, walk)), shake=sh)
    rot_a = fall_angle(T, knee, side=1, max_a=78, dur=0.4)
    ex_a = dict(mouth="grin", brows="angry")
    if T > knee:
        ex_a = dict(blink=True, mouth="open", brows="sad")
    win = T > 90.3
    ex_b = dict(gaze=(-1, 0), brows="raised" if T > 85.8 else "normal")
    if win:
        k = ease_out(seg(T, 90.3, 90.6))
        ex_b = dict(la=(lerp(25, 155, k), 20), ra=(lerp(25, 155, k), 20), mouth="grin", bob=0, gaze=(0, 0))
    hits_a = [87.3, 87.8] if T < knee else []
    fight(fr, T, MC["mma"], HOLLOWAY, hits_a=hits_a, hits_b=[87.55], tint=(1.0, 0.95, 0.88), rot_a=rot_a,
          dx_a=0.35 * walk + 0.75 * abs(math.sin(math.radians(rot_a))), dx_b=slide_in(T, 79.45, 2.6, 0.45), extra_a=ex_a, extra_b=ex_b, ref=T > 89.6,
          ref_pose=dict(la=(90, 0), ra=(90, 0), mouth="open"))
    img = fr.img
    camera_flashes(img, T, 120, 520, 10 if not (83.38 < T < 85.8) else 40, 23)
    name_plate(img, "MAX", "HOLLOWAY", T - 80.04, dur=1.3)
    round_chip(img, "DAS BIST DU", T - 80.6, y=440, dur=0.8, col=WHITE)
    round_chip(img, "2013: McGREGOR SIEGT", T - 81.5, y=440, dur=1.8, col=WHITE)
    if 83.38 < T < 85.8:
        if int(T * 8) % 2 == 0:
            flash(img, 0.07)
        C.glow_spot(img, W / 2, 300, 600, (255, 210, 120), 0.25)
    if 87.16 <= T < 88.9:
        n = min(69, int(seg(T, 87.16, 87.8) * 69))
        clock(img, f"{n // 60}:{n % 60:02d}", 0.3)
    if knee < T < knee + 0.15:
        flash(img, 0.55, (255, 40, 40))
    stamp(img, "KNIE KAPUTT", W / 2, 1060, T - 89.5, size=46, angle=-6, dur=0.8)
    if win:
        confetti(img, T, 90.3)
        camera_flashes(img, T, 120, 700, 30, 25)
        stamp(img, "SIEG", W / 2, 1060, T - 90.9, size=60, angle=-6, col=GOLD)
    return img


def big_year(img, s, age):
    k = ease_out(age / 0.2)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    f = font("anton", int(230 * (1.4 - 0.4 * k)))
    tw = d.textlength(s, font=f)
    d.text((W / 2 - tw / 2, 330), s, font=f, fill=YEL, stroke_width=8, stroke_fill=(15, 8, 0))
    a = min(1.0, k) * (1 - seg(age, 1.1, 1.38))
    lay.putalpha(lay.split()[3].point(lambda v: int(v * a)))
    img.alpha_composite(lay)


def sc_outro(T):
    if T < 95.2:
        fr = Frame("spot", zoom=lerp(1.05, 1.25, ease(seg(T, 91.8, 95.2))), center=(540, 1150))
        fr.add(MC["mma"], dict(sit=True, head_dy=-1.5, gaze=(0, -1), brows="sad", mouth="flat", la=(10, -60),
                               ra=(10, -60), blink=blink(T)), fr.anchor("C"))
        fr.flush(tint=(1.0, 0.95, 0.85))
        img = fr.img
        if T >= 92.04:
            fact_box(img, "LETZTER SIEG", "JANUAR 2020", T - 92.04, cy=640)
        if T < 91.9:
            flash(img, 1 - seg(T, 91.8, 91.9))
        return img
    pos = N * 2 + TARGET - 6 + ease_out(seg(T, 95.2, 98.2), 2.5) * 6
    img = C.roulette_strip(T, pos)
    C.beams(img, T)
    title(img)
    d = ImageDraw.Draw(img)
    d.rectangle([W / 2 - 3, 300, W / 2 + 3, 905], fill=(255, 200, 30))
    if T > 96.7:
        stamp(img, "DU?", W / 2, 1000, T - 96.7, size=70, angle=-6)
    if T > 99.1:
        comment_icon(img, T - 99.14)
    if T < 95.3:
        flash(img, 1 - seg(T, 95.2, 95.3))
    if T > 100.35:
        flash(img, seg(T, 100.35, 100.7), (0, 0, 0))
    return img


def comment_icon(img, age):
    if age < 0:
        return
    k = ease_out(age / 0.15)
    s = 1.3 - 0.3 * k
    d = ImageDraw.Draw(img)
    cx, cy = W / 2, 640
    w, h = 300 * s, 170 * s
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=40 * s, fill=WHITE, outline=P.OUT, width=6)
    d.polygon([(cx - 60 * s, cy + h / 2 - 3), (cx - 10 * s, cy + h / 2 - 3), (cx - 80 * s, cy + h / 2 + 60 * s)],
              fill=WHITE, outline=P.OUT)
    d.polygon([(cx - 57 * s, cy + h / 2 - 8), (cx - 13 * s, cy + h / 2 - 8), (cx - 75 * s, cy + h / 2 + 52 * s)], fill=WHITE)
    for i in (-1, 0, 1):
        d.ellipse([cx + i * 70 * s - 18 * s, cy - 18 * s, cx + i * 70 * s + 18 * s, cy + 18 * s], fill=RED)


# ------------------------------------------------------------------ Ablauf
SHOTS = [
    (0.0, "roulette", sc_roulette, None),
    (REVEAL, "reveal", sc_reveal, None),
    (12.4, "teaser", sc_teaser, None),
    (16.7, "dublin", sc_dublin, ("DUBLIN · IRLAND", "CRUMLIN")),
    (23.1, "presser", sc_presser, ("DUBLIN · 2015", "PRESSETOUR")),
    (30.5, "aldo", sc_aldo, ("LAS VEGAS · 12.12.2015", "UFC 194")),
    (36.9, "diaz", sc_diaz, ("LAS VEGAS · 05.03.2016", "UFC 196")),
    (47.6, "rematch", sc_rematch, ("LAS VEGAS · 20.08.2016", "RÜCKKAMPF")),
    (52.2, "mayweather", sc_mayweather, ("LAS VEGAS · 26.08.2017", "BOXKAMPF")),
    (55.2, "bus", sc_bus, ("NEW YORK · 05.04.2018", "BROOKLYN")),
    (59.3, "khabib", sc_khabib, ("LAS VEGAS · 06.10.2018", "UFC 229")),
    (65.3, "poirier", sc_poirier, ("LAS VEGAS · 10.07.2021", "UFC 264")),
    (69.5, "doping", sc_doping, ("2024", "VERPASSTE TESTS")),
    (74.0, "final", sc_final, ("LAS VEGAS · 11.07.2026", "UFC 329")),
    (91.8, "outro", sc_outro, None),
]


def shot_at(T):
    cur = SHOTS[0]
    for s in SHOTS:
        if T >= s[0]:
            cur = s
    return cur


def header_for(name, T):
    if name == "rematch" and T >= 49.4:
        return ("NEW YORK · 12.11.2016", "UFC 205")
    for t0, n, fn, hd in SHOTS:
        if n == name:
            return hd
    return None


# ------------------------------------------------------------------ Untertitel
RED_WORDS = {"ausgebrochen", "du.", "cooked.", "irland.", "ende,", "keiner.", "sozialhilfe,", "maul.", "ungeschlagen.",
             "welt.", "13", "sekunden.", "ihm.", "diaz.", "würgt", "ab.", "still.", "revanche.", "zwei", "100",
             "millionen", "busfenster", "khabib.", "boden.", "chaos.", "bein.", "millionen.", "dopingtests.", "sperre.",
             "dran.", "2026.", "holloway.", "geschlagen.", "explodiert.", "69", "reißt.", "gewonnen.", "2020",
             "kommentare.", "mcgregor."}
FIX = {"guckt.": "cooked.", "Corner": "Conor", "ihr": "dir", "Jose": "José", "ihn.": "ihm.", "erwirkt": "er würgt",
       "gleichzeitig?": "gleichzeitig.", "reist.": "reißt.", "Klemmtner-Lehrling,": "Klempnerlehrling,",
       "Doping-Tests.": "Dopingtests."}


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
        if s == "Klemmtner-Lehrling,":
            s = "Klempnerlehrling,"
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": s.lower() in RED_WORDS})
    for w in out:
        if w["w"] == "McGregor" and w["t0"] > 12:
            w["red"] = False
    return out


def render_frame(args):
    i, dst = args
    if os.path.exists(dst):
        return
    T = i / FPS
    t0, name, fn, _ = shot_at(T)
    img = fn(T)
    age = T - t0
    if 0 <= age < 0.12 and name not in ("roulette",):
        z = 1 + 0.06 * (1 - age / 0.12)
        im2 = img.resize((int(W * z), int(H * z)), Image.BICUBIC)
        img = im2.crop((int((im2.width - W) / 2), int((im2.height - H) / 2), int((im2.width - W) / 2) + W,
                        int((im2.height - H) / 2) + H))
    if name in ("roulette", "reveal") or (name == "outro" and T > 95.2):
        r = random.Random(i)
        if r.random() < 0.08 or (1.92 <= T < 2.0) or (i in (2, 3)):
            C.lightning(img, i, r.uniform(0.6, 1.0))
            flash(img, 0.12, (255, 60, 60))
    hd = header_for(name, T)
    if hd:
        header(img, *hd)
    if name == "roulette" or (name == "outro" and T > 95.2):
        C.captions(img, GROUPS, T, y=1090, size=58)
    elif name == "reveal":
        C.captions(img, GROUPS, T, y=960, size=58)
    else:
        C.captions(img, GROUPS, T)
    out = C.grade(img, i, warm=0.6 if name in ("roulette", "reveal", "teaser") else 1.0)
    out.save(dst, compress_level=1)


def init(work):
    global GROUPS
    C.WORK = work
    GROUPS = C.caption_groups(load_words())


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
    init(work)
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=init, initargs=(work,)) as p:
        p.map(render_frame, todo, chunksize=4)
    print(f"{len(todo)} Frames")


if __name__ == "__main__":
    main()
