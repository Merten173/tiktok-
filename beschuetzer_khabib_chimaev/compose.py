"""„Einer beschützt dich, einer ist hinter dir her“ – Khabib (Bodyguard) vs. Khamzat Chimaev. Parodie.
3D-Look (look3d), Aufbau wie chimaev_shara/compose.py.

  python compose.py <work> <frames> [--frames t1,t2] [--jobs N]
  python compose.py <work> --audio
"""
import importlib.util
import math
import os
import subprocess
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


CS = _load("shcompose", os.path.join(ROOT, "chimaev_shara", "compose.py"))
K, TP3, DM, E, C, P = CS.K, CS.TP3, CS.DM, CS.E, CS.C, CS.P
from engine import W, H, clamp, lerp, seg, ease_out, ease_io, Cam  # noqa: E402

FPS = 30
VOICE_LEN = 87.64
TAIL = 1.0
TOTAL = round(VOICE_LEN + TAIL, 2)
OUT, YEL, GRN, RED, DARK = K.OUT, K.YEL, K.GRN, K.RED, K.DARK
font, stamp, counter, paste_c, fit_font = K.font, K.stamp, K.counter, K.paste_c, K.fit_font
fighter, actor, prop, new_scene, static, tx, floor_quad = (TP3.fighter, TP3.actor, TP3.prop, TP3.new_scene,
                                                         TP3.static, TP3.tx, TP3.floor_quad)
grade, lens, sc_octa, oct_cam, ZO = TP3.grade, TP3.lens, TP3.sc_octa, TP3.oct_cam, TP3.ZO
walkp = CS.walkp

# ------------------------------------------------------------------ Figuren (Parodie)
KZ, DU = CS.KZ, CS.DU
KH_BASE = dict(skin=(214, 168, 130), hair="buzz", hair_col=(28, 22, 18), beard="full", beard_col=(34, 26, 20),
               hat="papakha", top="tshirt", top_col=(32, 32, 36), sleeve="short", bottom="pants",
               bottom_col=(32, 32, 36), shoes=(20, 20, 22), height=1.78, build=1.12, mouth="flat", brows="angry")
KHB = P.spec(**KH_BASE, name="khb")
KH_MMA = K.RT.G.KH_MMA
TEACH = P.spec(skin=(232, 196, 168), hair="short", hair_col=(120, 110, 100), top="jacket", top_col=(200, 40, 40),
               bottom="pants", bottom_col=(30, 30, 60), shoes=(240, 240, 240), height=1.80, build=1.1, mouth="o",
               beard="mustache", beard_col=(120, 110, 100), name="lehrer")

# ------------------------------------------------------------------ Zeiten (Stimme = Video)
T = dict(EINER=0.0, ANDERE=1.62, BODY=3.96, KHAB=5.62, UND=8.00, KZ=9.90, BRU=11.78, TAG=13.80, MITTEN=15.20,
         LIKE=16.46, BLEIB=19.66, ABEND=21.08, WARUM=22.50, UHR8=24.80, BUS=26.24, HAELT=27.56, AUS=28.64,
         RENNT=30.28, SCHNELL=31.32, GRIFF=33.06, BODEN=34.60, SAGT=37.26, NICHT=38.66, S10=40.06, SPORT=42.20,
         LEHRER=43.24, RINGEN=44.34, TUER=45.58, STEHT=46.84, GEGEN=48.42, DAVOR=49.78, HANDY=52.18, MAMA=54.04,
         BEIMAMA=55.38, CHANCE=58.14, DREI=59.84, MATTE=60.58, S11=62.62, ABENDS=63.94, PARK=64.82, BEIDE=66.60,
         NEBEN=68.66, ZUSAMMEN=72.08, TEST=74.60, BESTANDEN=75.84, KSAGT=77.76, FUENF=79.04, DAG=80.70,
         BERGE=81.60, WUERD=83.10, KOMM=86.10)

SHOTS = [(0.0, "intro"), (T["BODY"], "khabib"), (T["UND"], "kz"), (T["BRU"], "tag"), (T["LIKE"], "cta"),
         (T["UHR8"], "bus"), (T["SPORT"] - 0.4, "sport"), (T["ABENDS"] - 0.4, "park"), (T["FUENF"], "berge")]


def shot_at(t):
    cur = SHOTS[0]
    for s in SHOTS:
        if t >= s[0]:
            cur = s
    return cur


# ================================================================== Kulissen
def _busstop():
    im = Image.new("RGBA", (900, 1500), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([40, 300, 70, 1500], fill=(150, 150, 160, 255), outline=OUT, width=4)
    d.rectangle([830, 300, 860, 1500], fill=(150, 150, 160, 255), outline=OUT, width=4)
    d.rectangle([20, 260, 880, 320], fill=(60, 110, 70, 255), outline=OUT, width=6)
    d.rectangle([90, 340, 810, 1100], fill=(190, 220, 240, 110), outline=(120, 140, 160, 255), width=6)
    d.rectangle([150, 1150, 750, 1210], fill=(120, 80, 50, 255), outline=OUT, width=4)
    # H-Schild
    d.rectangle([-0, 0, 0, 0])
    d.ellipse([-10, 10, 200, 220], fill=(250, 210, 40, 255), outline=OUT, width=8)
    d.ellipse([20, 40, 170, 190], fill=(40, 140, 70, 255))
    f = font("anton", 110)
    d.text((95 - d.textlength("H", font=f) / 2, 40), "H", font=f, fill=(250, 210, 40, 255))
    return im


def _bus():
    im = Image.new("RGBA", (3000, 1400), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 80, 3000, 1220], radius=90, fill=(240, 200, 40, 255), outline=OUT, width=12)
    for x in range(260, 2800, 420):
        d.rounded_rectangle([x, 200, x + 340, 620], radius=30, fill=(120, 170, 210, 255), outline=OUT, width=8)
    d.rectangle([80, 200, 230, 1150], fill=(90, 130, 170, 255), outline=OUT, width=8)       # Tür vorne
    d.rectangle([0, 900, 3000, 960], fill=(30, 30, 36, 255))
    for cx in (500, 2400):
        d.ellipse([cx - 190, 1020, cx + 190, 1400], fill=(30, 30, 34, 255), outline=OUT, width=8)
        d.ellipse([cx - 80, 1130, cx + 80, 1290], fill=(160, 160, 170, 255))
    f = font("anton", 120)
    d.text((1300, 700), "LINIE 5", font=f, fill=(30, 30, 36, 255))
    return im


def _gymwall_school():
    im = TP3._gymwall().copy()
    d = ImageDraw.Draw(im)
    d.rectangle([2300, 250, 3700, 650], fill=(30, 90, 160, 255), outline=OUT, width=10)
    f = font("anton", 220)
    d.text((3000 - d.textlength("TURNHALLE", font=f) / 2, 300), "TURNHALLE", font=f, fill=(255, 255, 255, 255))
    return im


def _park():
    w, h = 8000, 2800
    im = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    for y in range(0, 2000, 8):
        k = y / 2000
        d.rectangle([0, y, w, y + 8], fill=(int(lerp(70, 255, k)), int(lerp(60, 150, k)), int(lerp(140, 90, k)),
                                           255))
    d.ellipse([3600, 1250, 4400, 2050], fill=(255, 210, 120, 255))
    d.rectangle([0, 1900, w, h], fill=(60, 110, 60, 255))
    rng = np.random.default_rng(3)
    for x in range(-100, w, 380):
        x2 = x + int(rng.uniform(-80, 80))
        top = int(rng.uniform(900, 1400))
        d.rectangle([x2 + 120, top + 300, x2 + 170, 2000], fill=(80, 56, 40, 255), outline=OUT, width=4)
        d.ellipse([x2, top, x2 + 290, top + 480], fill=(50, 100, 60, 255), outline=OUT, width=6)
    return im


def _grass():
    im = Image.new("RGBA", (512, 512), (86, 140, 72, 255))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(1)
    for _ in range(500):
        x, y = rng.integers(0, 512, 2)
        d.line([(x, y), (x + 2, y - 8)], fill=(70, 120, 60, 255), width=2)
    return im


def _mountains():
    w, h = 8000, 3000
    im = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    for y in range(0, 2400, 8):
        k = y / 2400
        d.rectangle([0, y, w, y + 8], fill=(int(lerp(40, 250, k)), int(lerp(60, 170, k)), int(lerp(120, 120, k)),
                                           255))
    rng = np.random.default_rng(7)
    for layer, (col, base) in enumerate((((110, 100, 130), 1600), ((80, 74, 96), 2000), ((60, 80, 60), 2400))):
        pts = [(0, h)]
        x = 0
        while x <= w:
            pts.append((x, base - int(rng.uniform(300, 1000 - layer * 250))))
            x += int(rng.uniform(500, 900))
        pts += [(w, h)]
        d.polygon(pts, fill=col + (255,), outline=OUT)
        if layer == 0:
            for px, py in pts[1:-1]:
                d.polygon([(px - 120, py + 160), (px + 120, py + 160), (px, py)], fill=(245, 245, 250, 255))
    return im


# ================================================================== Szenen
def _street(t, cam, cast, dark=False, props=()):
    sc = new_scene(cam, (cam.to_cam((0, -800, 2200))[2], 5.0, 6.0))
    sc.planes.append(lambda b: E.plane(b, cam, static("streetday", lambda: E.pyramid(tx(CS._street_day()))),
                                       (-9000, -2600, 3600), (2.25, 0, 0), (0, 1, 0), dof=sc.dof))
    pv = static("pave_pyr", lambda: E.pyramid(tx(TP3._pave())))
    sc.planes.append(lambda b: E.plane(b, cam, pv, (-8000, 0, -2000), (32, 0, 0), (0, 0, 32), dof=sc.dof))
    for p_ in props:
        p_(sc)
    for c in cast:
        c(sc)
    buf = sc.render()
    if dark:
        return grade(buf, t, warm=(-0.03, -0.01, 0.04), cool=(-0.03, 0.0, 0.08), sat=0.7, vig=0.75) * 0.8
    return lens(grade(buf, t, warm=(0.05, 0.02, -0.02), cool=(0.0, 0.0, 0.03), bloom=0.3, vig=0.45), [], ca=0.6)


def sc_intro(t):
    k = ease_io(seg(t, 0, T["BODY"]))
    cam = Cam.orbit((0, -800, 2200), lerp(2600, 1500, k), lerp(-0.2, 0.15, k), 0.06, 1150)
    look = (-1, 0) if t < T["ANDERE"] else (1, 0)
    return _street(t, cam, [lambda sc: fighter(sc, DU, t, 0, 2200, 11, dict(mouth="o" if t >= T["ANDERE"] else
                                                                            "smile", brows="raised", gaze=look))],
                   dark=True)


def sc_khabib(t):
    cam = oct_cam(t, T["BODY"], target=(0, -950, ZO), d0=2300, d1=1500, yaw0=-0.4, yaw1=0.15, p0=0.05, p1=0.04,
                  dur=4.0)
    b = math.sin(t * 5)
    pose = dict(ra=(110 + 10 * b, -120), la=(100 - 10 * b, -110), mouth="flat", brows="angry", gaze=(0, 0))
    buf = sc_octa(t, KH_MMA, None, cam, pose, None, xa=0, lights=[(0, ZO, (230, 240, 255), 1.3)])
    return grade(buf, t, warm=(0.0, 0.02, 0.03))


def sc_kz(t):
    cam = oct_cam(t, T["UND"], target=(0, -950, ZO), d0=2300, d1=1400, yaw0=0.4, yaw1=-0.15, p0=0.05, p1=0.04,
                  dur=3.8)
    pose = dict(ra=(110, -120), la=(100, -110), mouth="teeth", brows="angry", gaze=(0, 0))
    buf = sc_octa(t, KZ, None, cam, pose, None, xa=0, lights=[(0, ZO, (255, 120, 90), 1.4)])
    return grade(buf, t, warm=(0.08, -0.01, -0.03))


def sc_tag(t):
    k = ease_io(seg(t, T["BRU"], T["LIKE"]))
    cam = Cam.orbit((0, -820, 2200), lerp(2300, 2000, k), 0.0, 0.06, 1150)
    cast = [lambda sc: fighter(sc, DU, t, 0, 2200, 11, dict(mouth="o", brows="sad", gaze=(0, 0.2))),
            lambda sc: fighter(sc, KHB, t, -560, 2200, 12, dict(mouth="flat", brows="angry", gaze=(1, 0))),
            lambda sc: fighter(sc, KZ, t, 600, 2250, 13, dict(mouth="teeth", brows="angry", gaze=(-1, 0)))]
    return _street(t, cam, cast, dark=True)


def sc_cta(t):
    k = ease_io(seg(t, T["LIKE"], T["UHR8"]))
    cam = Cam.orbit((0, -900, 2200), lerp(1700, 1400, k), lerp(-0.2, 0.2, k), 0.05, 1150)
    cast = [lambda sc: fighter(sc, DU, t, 180, 2200, 11, dict(mouth="smile", gaze=(-1, 0))),
            lambda sc: fighter(sc, KHB, t, -260, 2200, 12, dict(mouth="flat", brows="normal", gaze=(1, 0),
                                                                la=(30, -20), ra=(150, -170)))]
    if t >= T["WARUM"]:
        cast.append(lambda sc: fighter(sc, KZ, t, 1100, 2800, 13, dict(mouth="grin", brows="angry", gaze=(-1, 0))))
    return _street(t, cam, cast)


def sc_bus(t):
    kf = ease_io(seg(t, T["GRIFF"] - 0.3, T["BODEN"] + 0.6)) * (1 - ease_io(seg(t, T["S10"] - 0.5, T["S10"] + 0.5)))
    cam = Cam.orbit((0, -850, 2200), lerp(1950, 1500, kf), lerp(-0.1, 0.08, seg(t, T["UHR8"], T["SPORT"])), 0.05,
                    1150)
    # Bus fährt ein und hält
    bx = lerp(4200, 250, ease_out(seg(t, T["BUS"], T["HAELT"] + 0.4), 2.2))
    if t >= T["RENNT"] + 1.0:
        bx = lerp(250, -6000, ease_io(seg(t, T["RENNT"] + 1.0, T["RENNT"] + 4.0)))
    props_ = [lambda sc: prop(sc, static("busstop", lambda: tx(_busstop())), (450, 1500), (-1350, 0, 2900),
                              scale=1.2, yaw=0.0, follow=0.0, shadow=0.3),
              lambda sc: prop(sc, static("bus", lambda: tx(_bus())), (0, 1400), (bx, 0, 2850), scale=1.15, yaw=0.0,
                              follow=0.0, shadow=0.4)]
    # DU wartet, Khabib daneben
    du_pose = dict(mouth="smile", gaze=(1, 0))
    if t >= T["AUS"]:
        du_pose = dict(mouth="o", brows="raised", gaze=(1, 0))
    if t >= T["SAGT"]:
        du_pose = dict(mouth="grin", gaze=(1, 0))
    xd = -450
    # Chimaev steigt aus, rennt los, Khabib greift ans Bein, Chimaev landet sanft
    xk, rk, kz_pose = None, 0.0, None
    if t >= T["AUS"]:
        xk = lerp(430, 330, ease_out(seg(t, T["AUS"], T["AUS"] + 0.5)))
        kz_pose = dict(mouth="grin", brows="angry", gaze=(-1, 0))
        if t >= T["RENNT"]:
            xk = lerp(330, 80, ease_io(seg(t, T["RENNT"] + 0.1, T["GRIFF"])))
            kz_pose = walkp(t, 3.0, mouth="teeth", brows="angry", gaze=(-1, 0), ra=(60, -40), la=(60, -40))
        if t >= T["GRIFF"]:
            f = ease_io(seg(t, T["BODEN"], T["BODEN"] + 1.0))
            kz_pose = dict(mouth="o", brows="raised", gaze=(0, -0.4), ra=(60, -40), la=(60, -40))
            rk = -84 * f
            xk = lerp(80, -20, f)
    if t < T["SCHNELL"]:
        xh, kh_pose = -900, dict(mouth="flat", brows="normal", gaze=(1, 0))
    elif t < T["GRIFF"]:
        xh = lerp(-900, -160, ease_io(seg(t, T["SCHNELL"], T["GRIFF"])))
        kh_pose = walkp(t, 2.6, mouth="flat", brows="angry")
    else:
        xh = -160
        kh_pose = dict(mouth="flat", brows="angry", gaze=(1, 0.4), ra=(120, -10), la=(120, -10), head_dy=6)
        if t >= T["SAGT"]:
            kh_pose = dict(mouth="flat", brows="normal", gaze=(0, 0), ra=(20, -20), la=(20, -20))
    cast = [lambda sc: fighter(sc, DU, t, xd, 2250, 11, du_pose),
            lambda sc: fighter(sc, KHB, t, xh, 2150, 12, kh_pose)]
    if xk is not None:
        cast.append(lambda sc: fighter(sc, KZ, t, xk, 2200, 13, kz_pose, rot=rk))
    return _street(t, cam, cast, props=props_)


def sc_sport(t):
    kc = ease_io(seg(t, T["CHANCE"], T["DREI"])) * (1 - ease_io(seg(t, T["S11"], T["ABENDS"])))
    cam = Cam.orbit((0, -800, 2200), lerp(lerp(2000, 1800, seg(t, T["SPORT"], T["CHANCE"])), 1450, kc),
                    lerp(-0.15, 0.12, seg(t, T["SPORT"], T["ABENDS"])), 0.08, 1150)
    sc = new_scene(cam, (cam.to_cam((0, -800, 2200))[2], 6.0, 7.0))
    sc.planes.append(lambda b: E.plane(b, cam, static("gymschool", lambda: E.pyramid(tx(_gymwall_school()))),
                                       (-3000, -2400, 3300), (1, 0, 0), (0, 1, 0), dof=sc.dof))
    floor_quad(sc, cam, static("wood", lambda: tx(TP3._wood())), -3500, 3500, 1300, 3300)
    floor_quad(sc, cam, DM.mat_tex(), -1100, 1100, 1700, 2900, y=-2)
    # Lehrer
    fighter(sc, TEACH, t, -820, 2600, 21, dict(mouth="o" if T["LEHRER"] <= t < T["TUER"] else "flat",
                                                 gaze=(1, 0), ra=(80, -60)))
    # DU
    du_pose = dict(mouth="smile", gaze=(-1, 0))
    if t >= T["STEHT"]:
        du_pose = dict(mouth="o", brows="raised", gaze=(1, 0))
    xd, rd = -150, 0.0
    # Chimaev kommt rein
    xk, kz_pose = None, None
    if t >= T["TUER"]:
        xk = lerp(1900, 520, ease_io(seg(t, T["TUER"] + 0.3, T["STEHT"] + 0.5)))
        kz_pose = walkp(t, 1.6, mouth="grin", brows="angry", gaze=(-1, 0)) if t < T["STEHT"] + 0.5 else \
            dict(mouth="grin", brows="angry", gaze=(-1, 0), ra=(110, -120), la=(100, -110))
    # Khabib
    xh = -600
    kh_pose = dict(mouth="flat", brows="normal", gaze=(1, 0))
    if t >= T["DAVOR"]:
        xh = lerp(-600, 180, ease_io(seg(t, T["DAVOR"], T["DAVOR"] + 0.7)))
        kh_pose = dict(mouth="flat", brows="angry", gaze=(1, 0), ra=(110, -120), la=(100, -110))
    if t >= T["HANDY"]:
        ring = T["HANDY"] <= t < T["MAMA"]
        kh_pose = dict(mouth="o" if ring else "smile", brows="raised" if ring else "normal", gaze=(-1, 0.2),
                       ra=(150, -20), props=("phone_R",))
        if t >= T["BEIMAMA"]:
            xh = lerp(180, -1500, ease_io(seg(t, T["BEIMAMA"], T["CHANCE"] + 0.4)))
            kh_pose = walkp(t, 1.4, mouth="smile", gaze=(-1, 0), ra=(150, -20), props=("phone_R",))
    if t >= T["CHANCE"]:
        xk = lerp(520, 420, ease_io(seg(t, T["CHANCE"], T["DREI"])))
        kz_pose = dict(mouth="teeth", brows="angry", gaze=(-1, 0.3), ra=(120, -30), la=(120, -30))
        f = ease_io(seg(t, T["DREI"] + 0.3, T["MATTE"] + 0.3))
        rd = 84 * f
        xd = lerp(-150, 230, f)
        if f > 0.3:
            du_pose = dict(mouth="o", brows="sad", gaze=(0, -0.4), ra=(60, -40), la=(60, -40))
        if t >= T["S11"]:
            kz_pose = dict(mouth="grin", brows="normal", gaze=(0, 0), ra=(170, -170), la=(170, -170))
    fighter(sc, DU, t, xd, 2250, 11, du_pose, rot=rd)
    fighter(sc, KHB, t, xh, 2150, 12, kh_pose)
    if xk is not None:
        fighter(sc, KZ, t, xk, 2200, 13, kz_pose)
    buf = sc.render()
    TP3.beams(buf, cam, [(0, 2200, (255, 240, 210), 0.6)], t)
    return lens(grade(buf, t, warm=(0.04, 0.02, -0.01), cool=(0.0, 0.0, 0.03)), [])


def _nature(t, cam, backdrop_key, backdrop_fn, floor_key, floor_fn):
    sc = new_scene(cam, (cam.to_cam((0, -800, 2300))[2], 5.0, 6.0))
    sc.planes.append(lambda b: E.plane(b, cam, static(backdrop_key, lambda: E.pyramid(tx(backdrop_fn()))),
                                       (-8000, -2800 * 1.6, 3800), (2.0, 0, 0), (0, 1.6, 0), dof=sc.dof))
    floor_quad(sc, cam, static(floor_key, lambda: tx(floor_fn())), -3500, 3500, 1300, 3800)
    return sc


def sc_park(t):
    k = ease_io(seg(t, T["ABENDS"], T["NEBEN"]))
    cam = Cam.orbit((100, -850, 2300), lerp(2000, 1650, k), lerp(-0.2, 0.1, k), 0.05, 1150)
    sc = _nature(t, cam, "park", _park, "grass", _grass)
    xd = lerp(-1300, -330, ease_io(seg(t, T["ABENDS"], T["PARK"] + 1.2)))
    du_pose = walkp(t) if t < T["PARK"] + 1.2 else dict(mouth="o", brows="raised", gaze=(1, 0))
    if t >= T["BESTANDEN"]:
        du_pose = dict(mouth="grin", gaze=(1, 0), ra=(160, -170), la=(160, -170))
    fighter(sc, DU, t, xd, 2300, 11, du_pose)
    if t >= T["BEIDE"] - 0.1:
        a = ease_out(seg(t, T["BEIDE"] - 0.1, T["BEIDE"] + 0.4))
        side = T["ZUSAMMEN"] <= t < T["TEST"] + 0.6
        kh_pose = dict(mouth="smile" if t >= T["ZUSAMMEN"] else "flat", brows="normal", gaze=(-1, 0) if side else (0, 0))
        kz_pose = dict(mouth="grin" if t >= T["ZUSAMMEN"] else "flat", brows="normal",
                       gaze=(1, 0) if side else (0, 0))
        if side:                                   # Handschlag
            kh_pose.update(ra=(80, -40))
            kz_pose.update(la=(80, -40))
        if t >= T["KSAGT"]:
            kh_pose = dict(mouth="o", brows="normal", gaze=(-1, 0), ra=(140, -100))
        fighter(sc, KHB, t, lerp(500, 150, a), 2350, 12, kh_pose)
        fighter(sc, KZ, t, lerp(1100, 560, a), 2350, 13, kz_pose, yaw=0.0)
    buf = sc.render()
    sun, _ = cam.proj((0, -1200, 3800))
    E.glow(buf, sun[0], sun[1], 420, (255, 170, 90), 0.7)
    out = grade(buf, t, warm=(0.08, 0.03, -0.03), cool=(0.0, 0.0, 0.03), bloom=0.45, vig=0.5)
    return lens(out, [(sun[0], sun[1], 0.8)])


def sc_berge(t):
    k = ease_io(seg(t, T["FUENF"], TOTAL))
    cam = Cam.orbit((0, -850, 2300), lerp(1750, 1500, k), lerp(0.2, -0.15, k), 0.06, 1150)
    sc = _nature(t, cam, "berge", _mountains, "grass", _grass)
    fighter(sc, KHB, t, -520, 2300, 12, dict(mouth="smile", gaze=(1, 0)))
    fighter(sc, DU, t, 0, 2300, 11, dict(mouth="o" if t < T["WUERD"] else "grin", brows="raised", gaze=(0, 0)))
    fighter(sc, KZ, t, 520, 2300, 13, dict(mouth="grin", gaze=(-1, 0), ra=(150, -160)))
    buf = sc.render()
    return lens(grade(buf, t, warm=(0.05, 0.02, -0.02), cool=(0.0, 0.0, 0.05), bloom=0.4, vig=0.5), [])


SCENES = {n: globals()["sc_" + n] for _, n in SHOTS}


# ================================================================== Overlays
def scoreboard(img, t):
    if t < T["S10"] or t >= T["BEIDE"]:
        return
    a = 1 if t >= T["S11"] else 0
    k = ease_out(seg(t, T["S10"], T["S10"] + 0.3), 2.5) * (1 - seg(t, T["BEIDE"] - 0.3, T["BEIDE"]))
    pop = 1 + 0.18 * math.exp(-max(0, t - (T["S11"] if a else T["S10"])) * 6)
    im = Image.new("RGBA", (760, 170), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 760, 170], radius=26, fill=(24, 24, 30, 235), outline=YEL, width=6)
    f, fb = font("anton", 56), font("anton", 110)
    d.text((30, 52), "KHABIB", font=f, fill=(255, 255, 255))
    d.text((730 - d.textlength("CHIMAEV", font=f), 52), "CHIMAEV", font=f, fill=(255, 255, 255))
    s = f"1 : {a}"
    d.text((380 - d.textlength(s, font=fb) / 2, 10), s, font=fb, fill=YEL)
    im = im.resize((int(760 * pop), int(170 * pop)), Image.BILINEAR)
    paste_c(img, im, 540, 140, k)


def overlays(img, t):
    name = shot_at(t)[1]
    if name == "intro":
        stamp(img, t, 0.15, T["ANDERE"] - 0.05, "EINER BESCHÜTZT DICH", cy=620, fill=(255, 255, 255), bg=GRN, w=900,
              size=96, rot=-3)
        stamp(img, t, T["ANDERE"], T["BODY"], "DER ANDERE IST HINTER DIR HER", cy=620, fill=YEL, bg=RED, w=980,
              size=76, rot=3)
    elif name == "khabib":
        stamp(img, t, T["BODY"], T["KHAB"] - 0.05, "DEIN BODYGUARD:", cy=620, fill=(255, 255, 255), bg=GRN, w=800,
              size=104, rot=-3)
        if t >= T["KHAB"]:
            TP3.name_plate(img, t, "KHABIB NURMAGOMEDOV", "DEIN BODYGUARD", T["KHAB"], big=120)
    elif name == "kz":
        stamp(img, t, T["UND"], T["KZ"] - 0.05, "UND HINTER DIR HER IST...", cy=620, fill=YEL, bg=DARK, w=900,
              size=90, rot=3)
        if t >= T["KZ"]:
            TP3.name_plate(img, t, "KHAMZAT CHIMAEV", "IST HINTER DIR HER", T["KZ"])
    elif name == "tag":
        stamp(img, t, T["BRU"] + 0.8, T["MITTEN"], "2 RINGER · 1 TAG", cy=560, fill=YEL, bg=RED, w=820, size=120,
              rot=-4)
        stamp(img, t, T["MITTEN"], T["LIKE"], "DU MITTENDRIN", cy=560, fill=(255, 255, 255), bg=DARK, w=760,
              size=120, rot=3)
    elif name == "cta":
        k = ease_out(seg(t, T["LIKE"] + 0.2, T["LIKE"] + 0.5), 2.5)
        if t < T["BLEIB"]:
            s = int(380 * k * (1 + 0.08 * math.sin(t * 9)))
            paste_c(img, DM.heart_img(max(8, s)), 540, 560)
            stamp(img, t, T["LIKE"] + 0.4, T["BLEIB"], "LIKE = KHABIB BESCHÜTZT DICH", cy=820, fill=(255, 255, 255),
                  bg=RED, w=960, size=62, rot=-3)
        stamp(img, t, T["BLEIB"], T["WARUM"] - 0.05, "BLEIB BIS ZUM ENDE", cy=620, fill=YEL, bg=DARK, w=860,
              size=104, rot=3)
        stamp(img, t, T["WARUM"], T["UHR8"], "WARUM IST ER HINTER DIR HER?", cy=620, fill=(255, 255, 255), bg=RED,
              w=960, size=76, rot=-3)
    elif name == "bus":
        TP3.chip(img, t, T["UHR8"], "08:00 UHR", "BUSHALTESTELLE")
        stamp(img, t, T["AUS"] + 0.3, T["RENNT"], "CHIMAEV STEIGT AUS", cy=620, fill=YEL, bg=DARK, w=860, size=96,
              rot=3)
        stamp(img, t, T["RENNT"], T["SCHNELL"], "ER RENNT LOS", cy=620, fill=(255, 255, 255), bg=RED, w=680, size=110,
              rot=-4)
        stamp(img, t, T["SCHNELL"], T["GRIFF"], "KHABIB IST SCHNELLER", cy=620, fill=(255, 255, 255), bg=GRN, w=900,
              size=92, rot=3)
        stamp(img, t, T["BODEN"] + 0.3, T["SAGT"], "GANZ SANFT", cy=620, fill=YEL, bg=DARK, w=620, size=120, rot=-4)
        stamp(img, t, T["NICHT"], T["S10"], "NICHT HEUTE, BRUDER", cy=620, fill=(255, 255, 255), bg=DARK, w=900,
              size=96, rot=3)
    elif name == "sport":
        TP3.chip(img, t, T["SPORT"], "SPORTUNTERRICHT", "HEUTE: RINGEN")
        stamp(img, t, T["STEHT"] + 0.2, T["DAVOR"], "ER WILL GEGEN DICH RINGEN", cy=620, fill=YEL, bg=RED, w=960,
              size=80, rot=-3)
        stamp(img, t, T["DAVOR"], T["HANDY"], "KHABIB STELLT SICH DAVOR", cy=620, fill=(255, 255, 255), bg=GRN, w=940,
              size=82, rot=3)
        stamp(img, t, T["HANDY"] + 0.2, T["MAMA"], "RING RING", cy=620, fill=YEL, bg=DARK, w=600, size=120, rot=-4)
        stamp(img, t, T["MAMA"], T["CHANCE"], "ANRUF VON MAMA", cy=620, fill=(255, 255, 255), bg=RED, w=760, size=104,
              rot=3)
        if t >= T["DREI"]:
            counter(img, t, T["DREI"], T["DREI"] + 0.9, 0, 3, 540, 640, size=200, fmt="0:0{:.0f}", col=YEL,
                    label="SEKUNDEN")
    elif name == "park":
        TP3.chip(img, t, T["ABENDS"], "20:00 UHR", "IM PARK")
        stamp(img, t, T["BEIDE"] + 0.3, T["ZUSAMMEN"], "PLÖTZLICH BEIDE", cy=620, fill=YEL, bg=RED, w=800, size=104,
              rot=-3)
        stamp(img, t, T["ZUSAMMEN"], T["TEST"], "SIE HABEN ZUSAMMENGEARBEITET", cy=620, fill=(255, 255, 255), bg=DARK,
              w=980, size=74, rot=3)
        stamp(img, t, T["TEST"], T["BESTANDEN"], "ES WAR EIN TEST", cy=620, fill=YEL, bg=DARK, w=760, size=110, rot=-4)
        stamp(img, t, T["BESTANDEN"], T["FUENF"], "BESTANDEN!", cy=620, fill=(255, 255, 255), bg=GRN, w=700,
              size=120, rot=3)
    elif name == "berge":
        stamp(img, t, T["FUENF"], T["WUERD"], "MORGEN · 05:00 UHR", cy=480, fill=YEL, bg=DARK, w=860, size=100,
              rot=-3)
        stamp(img, t, T["DAG"], T["WUERD"], "DAGESTAN", cy=680, fill=(255, 255, 255), bg=RED, w=640, size=130, rot=3)
        stamp(img, t, T["WUERD"], TOTAL + 1, "WÜRDEST DU DAS ÜBERLEBEN?", cy=520, fill=YEL, bg=RED, w=960, size=84,
              rot=-3)
        stamp(img, t, T["KOMM"], TOTAL + 1, "SCHREIB'S IN DIE KOMMENTARE", cy=720, fill=(255, 255, 255), bg=DARK,
              w=940, size=80, rot=3)
    scoreboard(img, t)


# ================================================================== Untertitel
FIX = {"Chabib": "Khabib", "Chabib.": "Khabib.", "Hamza": "Khamzat", "Chimayev.": "Chimaev.", "Chimayev": "Chimaev",
       "Puder,": "Bruder,", "einen": "ein", "Eingriff": "Ein Griff", "fliegt": "liegt",
       "Nurmagomedov.": "Nurmagomedov!", "5": "fünf"}
RED_WORDS = {"beschützt", "her.", "khabib", "nurmagomedov!", "khamzat", "chimaev.", "mittendrin.", "like",
             "ende,", "wirklich", "bushaltestelle.", "aus.", "los,", "schneller.", "bein", "boden.", "heute,",
             "khabib.", "ringen.", "chimaev", "handy.", "mama.", "niemals", "chance.", "matte.", "park.", "beide",
             "nebeneinander.", "gearbeitet.", "test.", "bestanden.", "dagestan.", "bergen.", "überleben?",
             "kommentare."}


def load_words():
    import json
    raw = json.load(open(os.path.join(C.WORK, "words.json")))
    out = []
    for i, w in enumerate(raw):
        s = w["w"]
        if s == "einen" and i + 1 < len(raw) and raw[i + 1]["w"] != "Like":
            pass
        elif s in FIX:
            s = FIX[s]
        out.append({"w": s, "t0": w["s"], "t1": w["e"], "red": s.lower() in RED_WORDS})
    return out


GROUPS = None


def frame(t):
    for m in (TP3.BG, K.RT.BG):
        m._SH.clear()
    name = shot_at(t)[1]
    img = E.to_pil(SCENES[name](t)).convert("RGBA")
    for t0, n in SHOTS[1:]:
        if t0 <= t < t0 + 0.07:
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 120)))
    overlays(img, t)
    if GROUPS:
        C.W = img.width
        C.captions(img, GROUPS, t, y=1560, size=100)
    DM.DC.parodie(img)
    return img.convert("RGB")


def _init(work):
    global GROUPS
    K.set_work(work)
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
    KS = K.RT.R._load("khsfx", os.path.join(ROOT, "khabib", "sfx.py"), os.path.join(ROOT, "khabib"))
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

    def ding():
        x = tt(1.4)
        return sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 3) * a for f, a in ((1320, 0.4), (1980, 0.25)))

    def ringtone(d):
        x = tt(d)
        on = ((x * 2.5) % 1) < 0.55
        return (np.sin(2 * np.pi * 880 * x) + 0.6 * np.sin(2 * np.pi * 1320 * x)) * on * 0.25

    def engine(d):
        x = tt(d)
        rng = np.random.default_rng(2)
        nz = np.convolve(rng.standard_normal(len(x)), np.ones(200) / 200, "same")
        return (np.sin(2 * np.pi * 55 * x) * 0.3 + nz * 2.0) * np.minimum(1, x * 2) * np.minimum(1, (d - x) * 2)

    def brakes():
        x = tt(0.9)
        return np.sin(2 * np.pi * np.cumsum(np.linspace(2400, 1800, len(x))) / SR) * 0.12 * np.exp(-x * 2)

    def whistle():
        x = tt(0.7)
        return np.sin(2 * np.pi * (2600 + 60 * np.sin(x * 60)) * x) * 0.25 * np.minimum(1, (0.7 - x) * 6)

    add(A.boom(40, 1.4), 0.05, 0.6)
    for t in (0.15, T["ANDERE"], T["BODY"], T["UND"]):
        add(A.stamp_hit(), t, 0.6)
    add(A.boom(44, 1.2), T["KHAB"], 0.7)
    add(A.boom(36, 1.6), T["KZ"], 0.9)
    add(A.stamp_hit(), T["BRU"] + 0.8, 0.7)
    add(A.stamp_hit(), T["MITTEN"], 0.6)
    add(ding(), T["LIKE"] + 0.2, 0.6)
    add(A.stamp_hit(), T["BLEIB"], 0.6)
    add(KS.drone(2.2, 45), T["WARUM"], 0.5)
    add(A.whoosh(0.5), T["UHR8"] - 0.3, 0.6)
    add(engine(3.2), T["BUS"] - 0.2, 0.6)
    add(brakes(), T["HAELT"] - 0.3, 1.0)
    add(A.stamp_hit(), T["AUS"] + 0.3, 0.5)
    add(engine(3.0), T["RENNT"] + 1.0, 0.5)
    for k in range(6):
        add(KS.thud(), T["RENNT"] + 0.2 + k * 0.3, 0.25)
    add(A.whoosh(0.6), T["SCHNELL"], 0.7)
    add(A.whoosh(0.9), T["BODEN"], 0.6)
    add(KS.thud(), T["BODEN"] + 0.9, 0.5)
    add(A.stamp_hit(), T["NICHT"], 0.6)
    add(ding(), T["S10"], 0.8)
    add(A.whoosh(0.5), T["SPORT"] - 0.4, 0.6)
    add(whistle(), T["LEHRER"], 0.8)
    add(A.boom(44, 1.0), T["STEHT"], 0.6)
    add(A.stamp_hit(), T["DAVOR"], 0.6)
    add(ringtone(1.8), T["HANDY"] + 0.3, 0.9)
    add(A.stamp_hit(), T["MAMA"], 0.6)
    for k in range(3):
        add(A.tick(), T["DREI"] + k * 0.3, 0.7)
    add(KS.thud(), T["MATTE"] + 0.2, 0.9)
    add(ding(), T["S11"], 0.8)
    add(A.whoosh(0.6), T["ABENDS"] - 0.4, 0.6)
    add(KS.drone(3.0, 40), T["BEIDE"], 0.6)
    add(A.boom(40, 1.4), T["BEIDE"], 0.7)
    add(A.stamp_hit(), T["TEST"], 0.7)
    add(ding(), T["BESTANDEN"], 0.9)
    add(A.whoosh(0.5), T["FUENF"], 0.6)
    add(A.boom(44, 1.2), T["DAG"], 0.6)
    add(A.stamp_hit(), T["WUERD"], 0.6)
    add(A.stamp_hit(), T["KOMM"], 0.6)
    mus = A.music(TOTAL)[:n]
    x = np.arange(n) / SR
    g = np.full(n, 0.42)
    for a, b, gg in ((T["HANDY"], T["MAMA"], 0.2), (T["BEIDE"], T["ZUSAMMEN"], 0.15)):
        g = np.where((x >= a) & (x < b), gg, g)
    g *= np.minimum(1, (TOTAL - x) / 1.2)
    out = np.tanh((sfx * 0.85 + mus * g) * 0.95) * 0.85
    data = (np.stack([out, out], 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(work, "music_sfx.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print("music_sfx.wav", TOTAL)


def main():
    work = sys.argv[1]
    K.set_work(work)
    if "--audio" in sys.argv:
        audio(work)
        return
    dst = sys.argv[2]
    args = sys.argv[3:]
    jobs = int(args[args.index("--jobs") + 1]) if "--jobs" in args else 3
    if "--frames" in args:
        fl = [int(round(float(x) * FPS)) for x in args[args.index("--frames") + 1].split(",")]
    else:
        fl = list(range(int(TOTAL * FPS)))
    os.makedirs(dst, exist_ok=True)
    todo = [(i, os.path.join(dst, f"f{i:05d}.png")) for i in fl]
    with Pool(jobs, initializer=_init, initargs=(work,), maxtasksperchild=150) as p:
        p.map(_job, todo, chunksize=1)
    print(len(todo), "Frames, Länge", TOTAL)


if __name__ == "__main__":
    main()
