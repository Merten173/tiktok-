"""Alle Sets und Shots. Jeder Shot-Builder baut seine Szene und gibt
update(i, t) zurück (i = lokaler Frame, t = Sekunden ab Shotbeginn)."""
import math
import random

import bpy  # noqa: F401
import bmesh
from mathutils import Matrix, Vector

import common as C
from lib import (Char, area_light, arc, box, camera, cyl, cyl_between, ease, ease_out,
                 emission, empty, ico, lerp, look, mat, point_light, sign, sphere,
                 spot_light, sun, text, world_gradient)

R = random.Random(4)

# ------------------------------------------------------------ Farben
CONCRETE = (0.16, 0.15, 0.15)
RED_DARK = (0.25, 0.01, 0.01)
GOLD = (1.0, 0.65, 0.15)


# ------------------------------------------------------------ Figuren-Presets
def tyson(loc=(0, 0, 0), age="pro", **kw):
    base = dict(skin="brown", hair="short", hair_col=(0.02, 0.015, 0.01), top="none",
                bottom="trunks", bottom_col=(0.015, 0.015, 0.015), gloves=None,
                brows="angry", mouth="flat", build=1.12, name="tyson")
    if age == "kid":
        base.update(scale=0.68, top="shirt", top_col=(0.85, 0.15, 0.12), bottom="shorts",
                    bottom_col=(0.2, 0.28, 0.55), build=1.0, brows="sad", mouth="frown",
                    shoes=(0.85, 0.85, 0.85))
    elif age == "teen":
        base.update(scale=0.82, top="shirt", top_col=(0.92, 0.92, 0.9), bottom="pants",
                    bottom_col=(0.12, 0.13, 0.2), build=1.05, brows="normal", mouth="smile")
    elif age == "old":
        base.update(hair="none", tattoo=True, build=1.08)
    base.update(kw)
    return Char(loc, **base)


def generic_boxer(loc, seed, **kw):
    r = random.Random(seed)
    skin = r.choice(["dark", "brown", "tan", "light", "light", "brown"])
    hair = r.choice(["short", "short", "afro", "none", "flat"])
    hc = (0.02, 0.015, 0.01) if skin != "light" else r.choice([(0.25, 0.15, 0.05), (0.03, 0.02, 0.01), (0.6, 0.45, 0.2)])
    trunks = r.choice([(0.8, 0.05, 0.05), (0.05, 0.15, 0.7), (0.9, 0.9, 0.9), (0.9, 0.6, 0.05), (0.05, 0.4, 0.15)])
    d = dict(skin=skin, hair=hair, hair_col=hc, bottom_col=trunks, brows="angry",
             mouth=r.choice(["flat", "frown", "grin"]), beard=(0.03, 0.02, 0.01) if r.random() < 0.25 else None,
             build=r.uniform(1.0, 1.15))
    d.update(kw)
    return Char(loc, **d)


# ------------------------------------------------------------ Roulette-Zellen
def build_cells(with_people=True, tyson_inside=False):
    world_gradient((0.02, 0.0, 0.0), (0.06, 0.0, 0.005), 1.0)
    m_con = mat(CONCRETE, 0.85)
    m_con_d = mat((0.07, 0.065, 0.065), 0.9)
    m_bar = mat((0.25, 0.25, 0.27), 0.35, 0.8)
    m_floor = mat((0.05, 0.045, 0.045), 0.7)
    n = len(C.CELLS)
    P = C.PITCH
    W = P * (n + 2)
    xc = P * (n - 1) / 2
    box((W, 8, 0.2), (xc, -2.5, -0.1), m_floor)
    # Gitterrost-Streifen im Gang
    for k in range(-10, int(W / 0.5)):
        box((0.05, 0.04, 0.02), (k * 0.5 - P, -2.2, 0.01), m_con_d)
    box((W, 0.3, 4.5), (xc, 1.6, 2.25), m_con_d)          # Rückwand
    box((W, 2.2, 0.3), (xc, 0.6, 3.25), m_con_d)          # Decke über Zellen
    box((W, 0.3, 0.8), (xc, -0.25, 2.95), m_con)          # Sturz über den Gittern
    for i, (name, escaped) in enumerate(C.CELLS):
        x = i * P
        # Trennwand / Pfeiler
        box((0.28, 2.1, 3.4), (x - P / 2, 0.6, 1.7), m_con, bevel=0.02)
        box((P - 0.3, 0.05, 3.0), (x, 1.42, 1.5), mat((0.11, 0.1, 0.1), 0.9))
        # Pritsche
        box((1.0, 0.5, 0.08), (x + 0.45, 1.1, 0.5), mat((0.3, 0.2, 0.12), 0.7))
        box((1.0, 0.5, 0.12), (x + 0.45, 1.1, 0.58), mat((0.55, 0.55, 0.5), 0.8))
        # Namensschild
        sign(name, (x, -0.42, 2.92), 1.05, 0.26, (0.92, 0.92, 0.9), (0.03, 0.03, 0.03),
             size=0.15, border=(0.1, 0.1, 0.1))
        # Gitter
        bars_x = [x - 0.95 + k * (1.9 / 8) for k in range(9)]
        if escaped:
            for k, bx in enumerate(bars_x):
                if 2 <= k <= 6:
                    knee = Vector((bx + (k - 4) * 0.22, -0.55 - 0.15 * (4 - abs(k - 4)), 1.2 + R.uniform(-0.2, 0.2)))
                    cyl_between((bx, -0.2, 0.0), knee, 0.035, m_bar)
                    cyl_between(knee, (bx + (k - 4) * 0.05, -0.2, 2.55), 0.035, m_bar)
                else:
                    cyl_between((bx, -0.2, 0.0), (bx, -0.2, 2.55), 0.035, m_bar)
            for z in (0.15, 2.45):
                box((1.95, 0.06, 0.06), (x, -0.2, z), m_bar)
            # Trümmer
            for k in range(5):
                box((R.uniform(0.1, 0.25),) * 3, (x + R.uniform(-0.7, 0.7), R.uniform(-1.2, -0.4), 0.05),
                    m_con, rot=(0, 0, R.uniform(0, 3)))
        else:
            for bx in bars_x:
                cyl_between((bx, -0.2, 0.0), (bx, -0.2, 2.55), 0.035, m_bar)
            for z in (0.15, 1.3, 2.45):
                box((1.95, 0.06, 0.06), (x, -0.2, z), m_bar)
            if with_people:
                generic_boxer((x - 0.15, 0.6, 0), seed=i * 7 + 3, scale=0.95,
                              gloves=None)
        # schwaches Zellenlicht
        point_light((x, 0.8, 2.6), 70, (1.0, 0.3, 0.25), radius=0.3)
        spot_light((x, -3.0, 3.6), (x, 0.4, 1.0), 450, (1.0, 0.18, 0.12), angle=0.9, blend=0.5, radius=0.3)
        if tyson_inside and name == "TYSON":
            tyson((x - 0.1, 0.6, 0))
    # roter Raum-Look
    area_light((xc, -6, 5), (xc, 0, 1), 4000, size=W, color=(1.0, 0.12, 0.1), shape="RECTANGLE").data.size_y = 3
    return xc


def red_beacon(cam):
    """Rotes Alarmlicht oben in der Bildmitte (an der Kamera befestigt)."""
    b = empty("beacon", (0, 0.95, -3.0), cam)
    sphere(0.09, (0, 0, 0), emission((1, 0.05, 0.03), 18), b, scale=(1, 1, 0.7))
    box((0.24, 0.12, 0.05), (0, 0, 0.06), mat((0.05, 0.05, 0.05), 0.4), b)
    pl = point_light((0, 0, 0), 30, (1, 0.05, 0.03), radius=0.05)
    pl.parent = b
    return b


def sweep_light(loc):
    s = spot_light(loc, (loc[0], 0, 1), 3000, (1, 0.05, 0.02), angle=0.5, blend=0.6)
    return s


# ------------------------------------------------------------ Shot: Roulette
def shot_roulette(info):
    build_cells()
    cam = camera(24)
    red_beacon(cam)
    sw = sweep_light((0, -4, 4))

    n = info["f1"] - info["f0"]
    tx = C.TARGET * C.PITCH

    def update(i, t):
        if i <= C.ROLL:
            x = C.roulette_x(i)
            look(cam, (x, -8.5, 1.7), (x, 0, 1.45))
        else:
            k = ease((i - C.ROLL) / (n - C.ROLL))
            y = -8.5 + 5.0 * k
            look(cam, (tx, y, 1.7 - 0.2 * k), (tx, 0, 1.4))
        x = cam.location.x
        sw.location = (x + 2.5 * math.sin(t * 5), -4, 4)
        sw.rotation_euler = (Vector((x + 3 * math.sin(t * 5 + 1.5), 0.5, 0.8)) - sw.location).to_track_quat("-Z", "Y").to_euler()
    return update


# ------------------------------------------------------------ Shot: Reveal
def shot_reveal(info):
    build_cells(with_people=False)
    tx = C.TARGET * C.PITCH
    t = tyson((tx, -1.1, 0), eye_glow=(1.0, 0.02, 0.01), mouth="grin", brows="angry")
    # US-Flagge über der Zelle
    fl = empty("flag", (tx, -0.45, 3.6))
    for k in range(7):
        box((1.3, 0.03, 0.09), (0, -0.01 * (k % 2), -k * 0.09), mat((0.75, 0.03, 0.05) if k % 2 == 0 else (0.95, 0.95, 0.95), 0.6), fl)
    box((0.55, 0.05, 0.36), (-0.375, -0.03, -0.135), mat((0.03, 0.08, 0.35), 0.6), fl)
    cyl(0.025, 1.6, (-0.68, 0, -0.5), mat((0.6, 0.6, 0.6), 0.3, 1.0), fl)
    area_light((tx, -4, 2.4), (tx, -1, 1.5), 130, 2.5, (1, 0.75, 0.65))
    spot_light((tx, -1.5, 4.5), (tx, -1.1, 0), 350, (1, 0.15, 0.1), angle=0.9)
    cam = camera(32)
    red_beacon(cam)

    def update(i, t_):
        k = ease_out(t_ / 4.5)
        look(cam, (tx + 0.25 * (1 - k), -7.6 + 1.4 * k, 1.35), (tx, -1.0, 1.75))
        t.bob(t_, 0.01, 0.8)
        t.arm(0, x=0.15 * math.sin(t_ * 2))
    return update


# ------------------------------------------------------------ Brooklyn
def build_street():
    world_gradient((0.95, 0.62, 0.38), (0.35, 0.55, 0.85), 1.1, mid=(0.95, 0.75, 0.55))
    sun((math.radians(55), 0, math.radians(-35)), 3.2, (1.0, 0.85, 0.65), angle=0.08)
    m_asph = mat((0.06, 0.06, 0.065), 0.8)
    box((80, 30, 0.2), (0, -14, -0.1), m_asph)
    for k in range(-10, 11):
        box((1.6, 0.12, 0.01), (k * 4, -3.6, 0.005), mat((0.9, 0.9, 0.85), 0.6))
    box((80, 3.5, 0.18), (0, 1.25, 0.09), mat((0.55, 0.53, 0.5), 0.8))      # Gehweg
    box((80, 0.15, 0.2), (0, -0.55, 0.1), mat((0.4, 0.39, 0.37), 0.8))      # Bordstein
    for k in range(-20, 21):
        box((0.02, 3.5, 0.005), (k * 1.6, 1.25, 0.181), mat((0.35, 0.34, 0.32), 0.8))
    cols = [(0.36, 0.14, 0.08), (0.42, 0.2, 0.12), (0.3, 0.11, 0.07), (0.45, 0.28, 0.18), (0.33, 0.16, 0.1)]
    for b in range(-5, 6):
        x = b * 3.6
        c = cols[b % len(cols)]
        H = 7.5 + (b % 3) * 0.6
        box((3.55, 5, H), (x, 5.5, H / 2), mat(c, 0.8))
        box((3.7, 5.2, 0.35), (x, 5.4, H + 0.1), mat((0.2, 0.08, 0.05), 0.7))   # Gesims
        for fl in range(3):
            z = 2.6 + fl * 2.0
            for wx in (-1.0, 0.0, 1.0):
                box((0.72, 0.1, 1.2), (x + wx, 2.97, z), mat((0.85, 0.82, 0.75), 0.6))
                box((0.58, 0.12, 1.06), (x + wx, 2.96, z), mat((0.08, 0.12, 0.2), 0.15, emit=0.05))
        # Treppe (Stoop) und Tür
        box((1.0, 0.12, 2.0), (x + 1.0, 2.94, 2.0), mat((0.12, 0.05, 0.03), 0.6))
        for s in range(5):
            box((1.3, 0.35, 0.2 * (s + 1)), (x + 1.0, 2.8 - (4 - s) * 0.35 + 0.0, 0.1 * (s + 1) + 0.18), mat((0.38, 0.17, 0.1), 0.8))
        for sx in (-0.65, 0.65):
            cyl_between((x + 1.0 + sx, 1.25, 0.4), (x + 1.0 + sx, 2.9, 1.25), 0.025, mat((0.02, 0.02, 0.02), 0.4))
        # Feuerleiter
        for fl in range(3):
            z = 3.3 + fl * 2.0
            box((2.4, 0.7, 0.05), (x - 0.5, 2.6, z), mat((0.03, 0.03, 0.03), 0.5))
            box((2.4, 0.03, 0.5), (x - 0.5, 2.27, z + 0.25), mat((0.03, 0.03, 0.03), 0.5))
    # Straßenlaterne + Schild
    cyl(0.07, 4.2, (-2.2, -0.2, 2.1), mat((0.1, 0.25, 0.15), 0.4))
    box((0.6, 0.3, 0.2), (-2.0, -0.2, 4.2), mat((0.1, 0.25, 0.15), 0.4))
    sign("BROWNSVILLE", (-2.2, -0.31, 3.3), 1.6, 0.34, (0.05, 0.4, 0.15), (1, 1, 1), size=0.2,
         border=(0.95, 0.95, 0.95))
    # Bäume (low poly)
    for x in (-6.5, 5.5):
        cyl(0.1, 2.4, (x, 0.6, 1.2), mat((0.25, 0.15, 0.08), 0.8))
        for k in range(3):
            o = ico(0.9 - k * 0.1, (x + R.uniform(-0.4, 0.4), 0.6 + R.uniform(-0.3, 0.3), 2.8 + k * 0.5),
                    mat((0.2, 0.45, 0.12), 0.8))
    # Hydrant
    cyl(0.14, 0.5, (3.2, 0.0, 0.43), mat((0.8, 0.1, 0.05), 0.4))
    sphere(0.15, (3.2, 0.0, 0.7), mat((0.8, 0.1, 0.05), 0.4))


def shot_street(info):
    build_street()
    kid = tyson((0.1, 1.0, 0.18), age="kid", rot_z=0.25)
    b1 = Char((-0.9, 1.3, 0.18), skin="tan", hair="afro", hair_col=(0.05, 0.03, 0.02), top="shirt",
              top_col=(0.1, 0.45, 0.3), bottom="pants", bottom_col=(0.15, 0.2, 0.45), scale=0.85,
              brows="angry", mouth="grin", rot_z=-0.4)
    b2 = Char((1.15, 1.5, 0.18), skin="dark", hair="short", top="shirt", top_col=(0.9, 0.75, 0.15),
              bottom="pants", bottom_col=(0.3, 0.2, 0.12), scale=0.88, brows="angry", mouth="grin",
              rot_z=0.5)
    cam = camera(32)

    def update(i, t):
        k = ease(t / 6.2)
        look(cam, (0.6 - 0.6 * k, -7.5 + 1.6 * k, 1.9 - 0.3 * k), (0.1, 1.0, 1.2))
        # Schubsen
        p = max(0.0, math.sin(t * 3.0))
        b1.arm(1, x=1.4 * p)
        b2.arm(0, x=1.2 * max(0.0, math.sin(t * 3.0 + 1.6)))
        kid.root.location.x = 0.1 + 0.05 * math.sin(t * 6)
        kid.head.rotation_euler.y = 0.1 * math.sin(t * 6)
        b1.bob(t, 0.02, 1.5)
        b2.bob(t + 0.3, 0.02, 1.5)
    return update


def shot_fight(info):
    build_street()
    kid = tyson((0.0, 1.0, 0.18), age="kid", brows="angry", mouth="flat", rot_z=-0.3)
    b1 = Char((-1.0, 1.4, 0.18), skin="tan", hair="afro", hair_col=(0.05, 0.03, 0.02), top="shirt",
              top_col=(0.1, 0.45, 0.3), bottom="pants", bottom_col=(0.15, 0.2, 0.45), scale=0.85,
              brows="sad", mouth="open", rot_z=-0.4)
    # Polizeilicht
    pr = point_light((2.8, -1.5, 1.6), 0, (1, 0.05, 0.05), radius=0.3)
    pb = point_light((3.3, -1.5, 1.6), 0, (0.05, 0.2, 1), radius=0.3)
    t_jh = C.word_time(info, "Jugendheim", 3.5)
    t_kl = C.word_time(info, "klaust", 2.0)
    cam = camera(30)

    def update(i, t):
        k = ease(t / 5.0)
        look(cam, (-0.75 + 0.3 * k, -5.4 + 0.7 * k, 1.4), (-0.6, 1.1, 1.0))
        kid.guard(1.0)
        # Schläge
        ph = (t * 2.2) % 1.0
        punch = math.exp(-((ph - 0.25) ** 2) / 0.01)
        kid.arm(0, x=1.45 + 0.2 * punch, z=0.55 - 0.45 * punch)
        hit = min(1.0, t / 1.0)
        b1.root.rotation_euler = (0, -0.25 * hit, -0.4)
        b1.root.location.x = -1.0 - 0.35 * hit
        b1.raise_arm(0, 0.5)
        b1.raise_arm(1, 0.5)
        on = t > t_kl
        blink = (int(t * 6) % 2 == 0)
        pr.data.energy = 900 if (on and blink) else 0
        pb.data.energy = 900 if (on and not blink) else 0
    return update


# ------------------------------------------------------------ Innenraum (Tryon / Memorial)
def build_room(sign_text=None, bag=True, window=True):
    world_gradient((0.9, 0.8, 0.6), (0.9, 0.8, 0.6), 0.4)
    m_floor = mat((0.45, 0.25, 0.12), 0.6)
    box((14, 10, 0.2), (0, 0, -0.1), m_floor)
    for k in range(-14, 15):
        box((0.02, 10, 0.004), (k * 0.5, 0, 0.002), mat((0.3, 0.15, 0.07), 0.6))
    # Wand: unten petrol, oben beige
    box((14, 0.3, 1.3), (0, 3.0, 0.65), mat((0.1, 0.32, 0.3), 0.6))
    box((14, 0.32, 0.08), (0, 2.99, 1.32), mat((0.05, 0.15, 0.14), 0.5))
    box((14, 0.3, 3.2), (0, 3.0, 2.9), mat((0.82, 0.68, 0.45), 0.8))
    box((0.3, 10, 4.5), (-5.5, 0, 2.25), mat((0.78, 0.64, 0.42), 0.8))
    if window:
        for wx in (-2.6, 2.6):
            box((1.5, 0.05, 1.4), (wx, 2.84, 2.5), emission((1.0, 0.92, 0.75), 2.5))
            box((1.7, 0.1, 0.12), (wx, 2.8, 1.75), mat((0.9, 0.9, 0.88), 0.5))
            for b in range(6):
                cyl(0.025, 1.4, (wx - 0.6 + b * 0.24, 2.78, 2.5), mat((0.9, 0.9, 0.9), 0.4))
    # Hängelampe
    cyl_between((-1.8, -0.5, 4.5), (-1.8, -0.5, 3.6), 0.01, mat((0.1, 0.1, 0.1)))
    cyl(0.35, 0.3, (-1.8, -0.5, 3.5), mat((0.9, 0.9, 0.85), 0.5), r2=0.06)
    sphere(0.09, (-1.8, -0.5, 3.33), emission((1, 0.85, 0.6), 30))
    point_light((-1.8, -0.5, 3.2), 260, (1, 0.8, 0.55), radius=0.15)
    area_light((0, -6, 3.5), (0, 1, 1), 650, 5, (1, 0.9, 0.8))
    if sign_text:
        sign(sign_text, (0.0, 2.83, 2.95), 2.9, 0.42, (0.05, 0.05, 0.05), (1, 0.85, 0.4),
             size=0.22, border=(0.6, 0.45, 0.2))
    bag_ob = None
    if bag:
        bag_ob = empty("bag", (1.25, 0.6, 3.5))
        cyl_between((0, 0, 0), (0, 0, -0.9), 0.012, mat((0.2, 0.2, 0.2), 0.4, 1.0), bag_ob)
        cyl(0.27, 1.1, (0, 0, -1.45), mat((0.6, 0.04, 0.03), 0.45), bag_ob)
        cyl(0.275, 0.08, (0, 0, -1.0), mat((0.05, 0.05, 0.05), 0.4), bag_ob)
    return bag_ob


def shot_tryon(info):
    bag = build_room("TRYON SCHOOL FOR BOYS")
    kid = tyson((0.55, 0.45, 0), age="kid", top="tank", top_col=(0.95, 0.95, 0.95),
                gloves=(0.7, 0.03, 0.03), brows="angry", mouth="flat", rot_z=-0.9)
    bob = Char((-1.0, 0.2, 0), skin="light", hair="short", hair_col=(0.35, 0.22, 0.1),
               mustache=True, top="shirt", top_col=(0.45, 0.47, 0.5), sleeves="long",
               bottom="pants", bottom_col=(0.15, 0.17, 0.25), mouth="smile", build=1.1,
               rot_z=0.35, name="bobby")
    cam = camera(30)

    def update(i, t):
        k = ease(t / 5.4)
        look(cam, (0.3 - 0.4 * k, -6.4 + 1.2 * k, 1.75), (0.0, 0.7, 1.25))
        kid.guard(1.0)
        ph = (t * 1.6) % 1.0
        punch = math.exp(-((ph - 0.3) ** 2) / 0.008)
        punch2 = math.exp(-((ph - 0.7) ** 2) / 0.008)
        kid.arm(0, x=1.5 + 0.1 * punch, z=0.55 - 0.6 * punch)
        kid.arm(1, x=1.5 + 0.1 * punch2, z=-0.55 + 0.6 * punch2)
        swing = 0.12 * math.sin(t * 4.2) * min(1, t)
        bag.rotation_euler = (swing * 0.4, swing, 0)
        bob.raise_arm(1, 0.35 + 0.1 * math.sin(t * 3))
        bob.bob(t, 0.01, 1)
    return update


def shot_memorial(info):
    build_room(None, bag=False, window=True)
    # Porträt von Cus an der Wand
    fr = empty("frame", (-0.9, 2.8, 2.6))
    box((1.6, 0.1, 1.9), (0, 0, 0), mat((0.35, 0.2, 0.08), 0.5), fr, bevel=0.02)
    box((1.36, 0.1, 1.66), (0, -0.03, 0), mat((0.85, 0.8, 0.65), 0.8), fr)
    cus = Char((-0.9, 2.55, 1.35), skin="light", hair="sides", hair_col=(0.85, 0.85, 0.85),
               top="jacket", top_col=(0.12, 0.12, 0.15), bottom="pants", sleeves="long",
               mouth="smile", build=1.15, scale=0.9, name="cus")
    cus.root.scale = (0.9, 0.12, 0.9)          # flach ins Bild gepresst
    box((1.6, 0.4, 1.5), (-0.9, 2.45, 0.85), mat((0.1, 0.32, 0.3), 0.6))   # verdeckt Körper
    sign("CUS D'AMATO  1908 – 1985", (-0.9, 2.7, 1.45), 1.9, 0.18, (0.15, 0.1, 0.05), (1, 0.85, 0.5), size=0.11)
    # Tisch + Kerze
    box((1.4, 0.6, 0.08), (-0.9, 2.2, 1.0), mat((0.3, 0.15, 0.07), 0.6))
    for sx in (-0.6, 0.6):
        box((0.06, 0.06, 1.0), (-0.9 + sx, 2.2, 0.5), mat((0.3, 0.15, 0.07), 0.6))
    cyl(0.05, 0.3, (-1.35, 2.2, 1.19), mat((0.95, 0.92, 0.85), 0.6))
    flame = sphere(0.035, (-1.35, 2.2, 1.39), emission((1, 0.6, 0.15), 25), scale=(1, 1, 1.8))
    candle = point_light((-1.35, 2.0, 1.5), 40, (1, 0.6, 0.25), radius=0.05)
    sphere(0.12, (-0.45, 2.2, 1.12), mat((0.9, 0.9, 0.9), 0.4))      # Blumen
    for k in range(5):
        sphere(0.06, (-0.45 + R.uniform(-0.1, 0.1), 2.2 + R.uniform(-0.08, 0.08), 1.32 + R.uniform(0, 0.12)),
               mat((0.85, 0.1, 0.1), 0.6))
    t = tyson((0.55, 0.9, 0), age="teen", brows="sad", mouth="frown", rot_z=1.2,
              top="shirt", top_col=(0.15, 0.15, 0.18))
    cam = camera(30)

    def update(i, t_):
        k = ease(t_ / 3.8)
        look(cam, (0.2, -5.0 + 0.8 * k, 1.8), (-0.2, 1.5, 1.6))
        flame.scale = (1, 1, 1.8 + 0.25 * math.sin(t_ * 17))
        candle.data.energy = 40 + 8 * math.sin(t_ * 23)
        t.head.rotation_euler.x = 0.25
    return update


# ------------------------------------------------------------ Catskill
def build_catskill():
    world_gradient((0.85, 0.85, 0.8), (0.3, 0.55, 0.9), 1.0)
    sun((math.radians(50), 0, math.radians(30)), 3.5, (1.0, 0.92, 0.8), angle=0.06)
    box((80, 60, 0.2), (0, 10, -0.1), mat((0.25, 0.5, 0.15), 0.9))
    box((1.4, 8, 0.02), (0, -1.5, 0.01), mat((0.6, 0.55, 0.45), 0.8))     # Weg
    # Haus
    m_w = mat((0.92, 0.92, 0.88), 0.7)
    box((8, 5, 4.6), (0, 6.5, 2.3), m_w)
    roof = bpy.data.meshes.new("roof")
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in [(-4.4, 3.7, 4.6), (4.4, 3.7, 4.6), (4.4, 9.3, 4.6), (-4.4, 9.3, 4.6), (-4.4, 6.5, 7.2), (4.4, 6.5, 7.2)]]
    for f in [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]:
        bm.faces.new([v[i] for i in f])
    bm.to_mesh(roof)
    bm.free()
    ro = bpy.data.objects.new("roof", roof)
    bpy.context.scene.collection.objects.link(ro)
    ro.data.materials.append(mat((0.25, 0.25, 0.3), 0.7))
    box((1.6, 1.6, 2.4), (2.6, 6.0, 7.5), m_w)                     # Türmchen
    for wx in (-2.8, -1.4, 1.4, 2.8):
        for z in (1.6, 3.6):
            if wx in (-1.4, 1.4) and z == 1.6:
                continue
            box((0.9, 0.1, 1.2), (wx, 3.97, z), mat((0.2, 0.25, 0.3), 0.6))
            box((0.75, 0.12, 1.05), (wx, 3.96, z), mat((0.3, 0.4, 0.5), 0.2, emit=0.05))
            for sx in (-0.55, 0.55):
                box((0.25, 0.08, 1.2), (wx + sx, 3.95, z), mat((0.1, 0.25, 0.15), 0.6))
    box((1.0, 0.12, 2.0), (0, 3.95, 1.4), mat((0.3, 0.12, 0.05), 0.5))   # Tür
    # Veranda
    box((5.5, 1.8, 0.3), (0, 3.1, 0.35), mat((0.6, 0.55, 0.5), 0.8))
    box((5.7, 2.0, 0.15), (0, 3.0, 3.0), m_w)
    for px in (-2.6, -1.3, 1.3, 2.6):
        cyl(0.09, 2.55, (px, 2.3, 1.75), m_w)
    for s in range(3):
        box((1.6, 0.35, 0.1 * (s + 1)), (0, 2.05 - (2 - s) * 0.35, 0.05 * (s + 1)), mat((0.6, 0.55, 0.5), 0.8))
    # Zaun
    sign("CATSKILL, NY", (2.9, 1.6, 1.3), 1.5, 0.34, (0.1, 0.3, 0.15), (1, 1, 1), size=0.2,
         border=(0.95, 0.95, 0.95))
    cyl(0.05, 1.2, (2.9, 1.65, 0.6), mat((0.3, 0.2, 0.1), 0.7))
    for x, y, c in [(-6, 4, (0.85, 0.45, 0.1)), (6.5, 5, (0.2, 0.5, 0.15)), (-8, 9, (0.2, 0.45, 0.12)),
                    (8, 10, (0.75, 0.3, 0.08)), (-4.8, 1.0, (0.25, 0.55, 0.15))]:
        cyl(0.15, 2.5, (x, y, 1.25), mat((0.3, 0.18, 0.08), 0.8))
        for k in range(3):
            ico(1.3 - k * 0.2, (x + R.uniform(-0.5, 0.5), y + R.uniform(-0.4, 0.4), 3.0 + k * 0.7), mat(c, 0.8))
    for k in range(12):
        ico(0.25, (R.uniform(-8, 8), R.uniform(15, 25), 0.2), mat((0.3, 0.55, 0.2), 0.8), scale=(1, 1, 0.6))


def cus_char(loc, **kw):
    d = dict(skin="light", hair="sides", hair_col=(0.85, 0.85, 0.85), top="jacket",
             top_col=(0.12, 0.12, 0.15), bottom="pants", bottom_col=(0.15, 0.15, 0.17),
             sleeves="long", mouth="smile", build=1.18, brows="raised", name="cus")
    d.update(kw)
    return Char(loc, **d)


def shot_catskill(info):
    build_catskill()
    cus = cus_char((-0.6, 0.6, 0), rot_z=0.35)
    t = tyson((0.65, 0.4, 0), age="teen", rot_z=-0.35, mouth="flat")
    bobby = Char((1.6, 0.9, 0), skin="light", hair="short", hair_col=(0.35, 0.22, 0.1),
                 mustache=True, top="shirt", top_col=(0.45, 0.47, 0.5), sleeves="long",
                 bottom="pants", bottom_col=(0.15, 0.17, 0.25), mouth="smile", build=1.1, rot_z=-0.5)
    t_wm = C.word_time(info, "Weltmeister", 4.0)
    t_sagt = C.word_time(info, "sagt", 3.0)
    cam = camera(30)

    def update(i, t_):
        k = ease(t_ / 6.0)
        look(cam, (0.3 + 0.3 * k, -7.8 + 2.0 * k, 1.8), (0.2, 0.8, 1.5))
        a = ease((t_ - t_sagt) / 0.6)
        cus.raise_arm(1, 0.0)
        cus.arm(1, x=1.4 * a, z=-0.6 * a)          # zeigt auf Tyson
        cus.bob(t_, 0.01, 1)
        g = ease((t_ - t_wm) / 0.5)
        t.mouth_state = g
        bobby.bob(t_ + 0.4, 0.01, 1)
    return update


def shot_porch(info):
    build_catskill()
    cus = cus_char((-0.45, 2.25, 0.5), rot_z=0.4)
    t = tyson((0.45, 2.05, 0.5), age="teen", rot_z=-0.25, mouth="smile", brows="normal")
    cam = camera(32)

    def update(i, t_):
        k = ease(t_ / 3.2)
        look(cam, (-0.2 + 0.4 * k, -3.6 + 0.4 * k, 1.7), (0.0, 2.2, 1.65))
        cus.arm(0, x=0.0)
        cus.arm(1, x=0.7, z=-0.2, y=0.9)           # Hand auf Tysons Schulter
        t.bob(t_, 0.008, 1.2)
    return update


# ------------------------------------------------------------ Boxring
def crowd_mesh(rows, mats):
    bm = bmesh.new()
    lay = []
    for (x, y, z, rot) in rows:
        M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, "Z")
        mi = R.randrange(len(mats))
        r1 = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.22, radius2=0.18,
                                   depth=0.6, matrix=M @ Matrix.Translation((0, 0, 0.3)))
        r2 = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.17,
                                        matrix=M @ Matrix.Translation((0, 0, 0.78)))
        skin = len(mats) + R.randrange(3)
        lay.append((r1["verts"], mi))
        lay.append((r2["verts"], skin))
    bm.verts.index_update()
    for verts, mi in lay:
        vs = set(verts)
        for f in {f for v in verts for f in v.link_faces}:
            if all(v in vs for v in f.verts):
                f.material_index = mi
    me = bpy.data.meshes.new("crowd")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("crowd", me)
    bpy.context.scene.collection.objects.link(ob)
    for m in mats:
        me.materials.append(m)
    for s in [(0.16, 0.075, 0.04), (0.62, 0.36, 0.22), (0.8, 0.55, 0.42)]:
        me.materials.append(mat(s, 0.6))
    return ob


def build_ring(banner="LAS VEGAS", apron=(0.05, 0.1, 0.45), flags=None, arena=False,
               rope=(0.85, 0.05, 0.05), world=(0.008, 0.008, 0.02)):
    world_gradient(world, world, 1.0)
    box((60, 60, 0.2), (0, 0, -0.1), mat((0.03, 0.03, 0.04), 0.8))
    # Ring
    box((6.4, 6.4, 1.0), (0, 0, 0.5), mat(apron, 0.6))
    box((6.0, 6.0, 0.06), (0, 0, 1.03), mat((0.55, 0.55, 0.53), 0.75))
    text(banner.split("·")[0].strip(), 0.55, (0, 0, 1.065), mat((0.6, 0.1, 0.1), 0.7),
         rot=(0, 0, 0), extrude=0.002)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = (0.8, 0.05, 0.05) if sx * sy > 0 else (0.05, 0.15, 0.7)
            cyl(0.1, 1.6, (sx * 2.95, sy * 2.95, 1.8), mat(c, 0.4))
    for k, z in enumerate((1.45, 1.85, 2.25)):
        col = rope if k != 1 else (0.95, 0.95, 0.95)
        for a, b in [((-2.95, -2.95), (2.95, -2.95)), ((2.95, -2.95), (2.95, 2.95)),
                     ((2.95, 2.95), (-2.95, 2.95)), ((-2.95, 2.95), (-2.95, -2.95))]:
            cyl_between((a[0], a[1], z), (b[0], b[1], z), 0.035, mat(col, 0.4), seg=8)
    # Tribünen
    m_tier = mat((0.06, 0.06, 0.08), 0.8)
    seats = []
    for k in range(7):
        d = 6.5 + k * 1.1
        h = 0.4 + k * 0.6
        box((2 * d + 2, 1.1, h), (0, d, h / 2), m_tier)
        box((1.1, 2 * d, h), (-d, 0, h / 2), m_tier)
        box((1.1, 2 * d, h), (d, 0, h / 2), m_tier)
        for x in range(-int(d), int(d) + 1):
            if R.random() < 0.9:
                seats.append((x + R.uniform(-0.2, 0.2), d, h, math.pi))
        for y in range(-int(d) + 2, int(d)):
            if R.random() < 0.9:
                seats.append((-d, y + R.uniform(-0.2, 0.2), h, -math.pi / 2))
                seats.append((d, y + R.uniform(-0.2, 0.2), h, math.pi / 2))
    cm = [mat(c, 0.7) for c in [(0.6, 0.1, 0.1), (0.1, 0.2, 0.6), (0.8, 0.8, 0.8), (0.1, 0.1, 0.1), (0.8, 0.6, 0.1), (0.2, 0.5, 0.2)]]
    crowd_mesh(seats, cm)
    # Banner hinten
    sign(banner, (0, 6.0, 4.6), 7.0, 1.1, (0.06, 0.06, 0.1), (1, 0.8, 0.3), size=0.6,
         border=(0.9, 0.65, 0.15))
    if flags == "japan":
        for x in (-4.6, 4.6):
            f = empty("jflag", (x, 6.0, 4.6))
            box((1.4, 0.05, 0.95), (0, 0, 0), mat((0.95, 0.95, 0.95), 0.6), f)
            cyl(0.27, 0.06, (0, -0.03, 0), mat((0.8, 0.02, 0.05), 0.5), f, rot=(math.pi / 2, 0, 0), seg=32)
    if arena:
        for x in (-5.5, 5.5):
            box((3.6, 0.2, 2.1), (x, 7.5, 7.4), mat((0.05, 0.05, 0.05), 0.4))
            box((3.4, 0.05, 1.9), (x, 7.38, 7.4), emission((0.25, 0.1, 0.6), 2.5))
            text("2024", 0.9, (x, 7.33, 7.4), emission((1, 1, 1), 4), extrude=0.002)
        for k in range(10):
            a = k / 10 * 2 * math.pi
            spot_light((9 * math.cos(a), 9 * math.sin(a), 11), (0, 0, 1), 300,
                       (0.6, 0.2, 1.0) if k % 2 else (0.2, 0.4, 1.0), angle=0.35, blend=0.3)
    # Licht-Rig über dem Ring
    box((5, 5, 0.25), (0, 0, 8.5), mat((0.05, 0.05, 0.05), 0.4))
    for x in (-2, -1, 0, 1, 2):
        for y in (-2, 2):
            box((0.4, 0.3, 0.1), (x, y, 8.33), emission((1, 0.95, 0.85), 6))
    area_light((0, 0, 8.2), (0, 0, 0), 1500, 5, (1, 0.95, 0.88))
    area_light((0, -9, 5), (0, 0, 1.5), 500, 6, (0.9, 0.9, 1.0))
    area_light((0, 9, 6), (0, 0, 2), 600, 6, (1.0, 0.6, 0.4))


def referee(loc, rot_z=0.0):
    return Char(loc, skin="light", hair="short", hair_col=(0.3, 0.3, 0.3), top="shirt",
                top_col=(0.95, 0.95, 0.95), sleeves="short", bottom="pants",
                bottom_col=(0.05, 0.05, 0.05), bowtie=True, mouth="open", brows="raised",
                rot_z=rot_z, name="ref", build=1.05)


def fall(ch, k, direction=1):
    """Figur kippt nach hinten (k 0..1)."""
    ch.root.rotation_euler.x = direction * 1.45 * ease_out(k)
    ch.root.location.z = 1.06 + 0.18 * math.sin(min(1, k) * math.pi) * 0.4


def shot_debut(info):
    build_ring("ALBANY · NEW YORK", apron=(0.35, 0.05, 0.05))
    t = tyson((-0.6, 0.2, 1.06), rot_z=0.5, gloves=(0.65, 0.02, 0.02))
    op = generic_boxer((0.9, 0.5, 1.06), seed=11, gloves=(0.05, 0.2, 0.75), rot_z=-2.6,
                       mouth="open", brows="sad")
    ref = referee((0.3, 1.9, 1.06), rot_z=0.3)
    cam = camera(30)
    t_ko = C.word_time(info, "Fünfzehn", 2.0)

    def update(i, t_):
        k = ease(t_ / 5.5)
        look(cam, (1.5 - 2.0 * k, -8.0 + 1.6 * k, 3.2 - 0.6 * k), (0.0, 0.5, 1.9))
        t.guard(1.0)
        punch = ease((t_ - (t_ko - 0.5)) / 0.2) * (1 - ease((t_ - t_ko) / 0.3))
        t.arm(1, x=1.5 + 0.1 * punch, z=-0.55 + 0.7 * punch)
        kk = (t_ - t_ko) / 0.7
        op.guard(1.0 - min(1, max(0, kk)))
        if kk > 0:
            op.root.rotation_euler = (0, 0, -2.6)
            op.root.rotation_euler.rotate_axis("X", -1.45 * ease_out(kk))
            op.root.location = (0.9 + 0.5 * ease_out(kk), 0.5 + 0.3 * ease_out(kk), 1.06)
        cnt = max(0.0, t_ - t_ko - 0.6)
        ref.raise_arm(0, 0.4 + 0.5 * abs(math.sin(cnt * 3)) if cnt > 0 else 0.0)
        t.bob(t_, 0.02, 1.8)
    return update


def shot_vegas(info):
    build_ring("LAS VEGAS HILTON", apron=(0.05, 0.1, 0.45))
    t = tyson((-0.3, 0.0, 1.06), rot_z=0.25, gloves=(0.65, 0.02, 0.02))
    tb = tyson((-0.3, 0.0, 1.06), belt=True, mouth="grin", brows="raised", gloves=(0.65, 0.02, 0.02))
    op = Char((1.1, 0.4, 1.06), skin="dark", hair="short", beard=None, mustache=True,
              bottom_col=(0.9, 0.9, 0.9), gloves=(0.9, 0.9, 0.9), rot_z=-2.5, mouth="open",
              brows="sad", build=1.12)
    ref = referee((0.6, 1.8, 1.06), rot_z=0.4)
    t_ko = C.word_time(info, "K.o.", 2.2)
    t_20 = C.word_time(info, "zwanzig", 3.5)
    conf = []
    for k in range(60):
        o = box((0.06, 0.01, 0.1), (R.uniform(-3, 3), R.uniform(-3, 2), R.uniform(4, 9)),
                mat(R.choice([(1, 0.8, 0.1), (0.9, 0.1, 0.1), (0.9, 0.9, 0.9), (0.1, 0.3, 0.9)]), 0.5))
        conf.append((o, R.uniform(0.8, 1.6), R.uniform(0, 6)))
    cam = camera(30)

    def update(i, t_):
        after = t_ >= t_20 - 0.25
        for ob in t.parts + [t.root]:
            ob.hide_render = after
        for ob in tb.parts + [tb.root]:
            ob.hide_render = not after
        if not after:
            k = ease(t_ / max(0.1, t_20))
            look(cam, (1.8 - 1.2 * k, -7.5 + 1.5 * k, 2.9), (0.3, 0.4, 1.9))
            t.guard(1.0)
            punch = ease((t_ - (t_ko - 0.3)) / 0.2) * (1 - ease((t_ - t_ko) / 0.4))
            t.arm(1, x=1.6 + 0.2 * punch, z=-0.55 + 0.75 * punch)
            kk = (t_ - t_ko) / 0.8
            op.guard(1.0 - min(1, max(0, kk)))
            if kk > 0:
                op.root.rotation_euler = (0, 0, -2.5)
                op.root.rotation_euler.rotate_axis("X", -1.45 * ease_out(kk))
                op.root.location = (1.1 + 0.5 * ease_out(kk), 0.4 + 0.3 * ease_out(kk), 1.06)
            t.bob(t_, 0.02, 1.8)
        else:
            u = t_ - t_20
            k = ease(u / 3.0)
            look(cam, (0.2, -5.2 + 0.9 * k, 2.3), (-0.3, 0.0, 2.3))
            tb.raise_arm(1, min(1, u * 3))
            tb.raise_arm(0, min(1, u * 3) * 0.9)
            tb.bob(u, 0.02, 2.0)
            op.root.hide_render = True
            for ob in op.parts:
                ob.hide_render = True
            ref.raise_arm(1, 0.2)
            for o, sp, ph in conf:
                o.location.z = 9 - ((u * sp + ph) % 8.5)
                o.rotation_euler = (u * 3 + ph, u * 2, ph)
    return update


def shot_tokyo(info):
    build_ring("TOKYO DOME", apron=(0.5, 0.05, 0.08), flags="japan", rope=(0.95, 0.95, 0.95))
    t = tyson((-0.3, 0.2, 1.06), rot_z=0.4, gloves=(0.65, 0.02, 0.02), mouth="grin", brows="normal")
    dg = Char((0.9, 0.6, 1.06), skin="dark", hair="short", mustache=True, bottom_col=(0.95, 0.95, 0.95),
              gloves=(0.9, 0.9, 0.9), rot_z=-2.6, mouth="flat", brows="angry", build=1.15, scale=1.05,
              name="douglas")
    ref = referee((0.4, 2.0, 1.06), rot_z=0.2)
    t_ko = C.word_time(info, "K.o.", 5.0)
    t_dann = C.word_time(info, "Dann", 4.0)
    cam = camera(30)

    def update(i, t_):
        k = ease(t_ / 6.4)
        look(cam, (-1.6 + 1.6 * k, -7.8 + 1.4 * k, 3.0 - 0.5 * k), (0.2, 0.5, 1.8))
        t.guard(0.6)
        dg.guard(1.0)
        punch = ease((t_ - (t_ko - 0.6)) / 0.2) * (1 - ease((t_ - t_ko + 0.1) / 0.3))
        dg.arm(0, x=1.6 + 0.2 * punch, z=0.55 - 0.75 * punch)
        kk = (t_ - t_ko + 0.2) / 0.8
        if kk > 0:
            t.guard(0.6 * (1 - min(1, kk)))
            t.root.rotation_euler = (0, 0, 0.4)
            t.root.rotation_euler.rotate_axis("X", 1.45 * ease_out(kk))
            t.root.location = (-0.3 - 0.3 * ease_out(kk), 0.2 + 0.4 * ease_out(kk), 1.06)
        t.bob(t_, 0.02 if kk <= 0 else 0, 1.6)
        dg.bob(t_ + 0.2, 0.02, 1.6)
        ref.raise_arm(1, 0.5 if t_ > t_ko + 0.8 else 0.0)
    return update


def shot_holyfield(info):
    build_ring("MGM GRAND", apron=(0.1, 0.1, 0.12))
    t = tyson((-0.25, 0.2, 1.06), rot_z=0.9, gloves=(0.65, 0.02, 0.02), mouth="grin")
    hf = Char((0.45, 0.45, 1.06), skin="dark", hair="none", bottom_col=(0.95, 0.95, 0.95),
              gloves=(0.05, 0.2, 0.75), rot_z=-2.2, mouth="flat", brows="angry", build=1.12,
              name="holyfield")
    ref = referee((1.6, 1.6, 1.06), rot_z=-0.6)
    t_ohr = C.word_time(info, "Ohr", 3.5)
    t_dq = C.word_time(info, "Disqualifiziert", 4.5)
    cam = camera(32)

    def update(i, t_):
        k = ease(t_ / 6.3)
        look(cam, (0.5 - 0.6 * k, -6.4 + 1.8 * k, 2.6), (0.1, 0.4, 2.1))
        clinch = ease((t_ - (t_ohr - 1.2)) / 0.8)
        t.root.location.x = -0.25 + 0.25 * clinch
        t.root.location.y = 0.2 + 0.05 * clinch
        t.guard(1.0 - 0.5 * clinch)
        hf.guard(1.0 - 0.5 * clinch)
        jump = max(0.0, math.sin(min(math.pi, max(0.0, (t_ - t_ohr) * 5))))
        hf.body.location.z = 0.35 * jump
        if t_ > t_ohr:
            hf.raise_arm(0, 0.8)
            hf.raise_arm(1, 0.8)
            hf.root.location.x = 0.45 + 0.6 * ease((t_ - t_ohr) / 0.6)
        ref.raise_arm(0, ease((t_ - t_dq) / 0.3) * 0.9)
        t.bob(t_, 0.015, 1.7)
    return update


# ------------------------------------------------------------ Gefängnis
def shot_prison(info):
    world_gradient((0.02, 0.02, 0.03), (0.02, 0.02, 0.03), 1.0)
    m_c = mat((0.32, 0.32, 0.33), 0.85)
    box((10, 10, 0.2), (0, 0, -0.1), mat((0.22, 0.22, 0.23), 0.85))
    box((5, 0.3, 4), (0, 2.2, 2), m_c)
    box((0.3, 5, 4), (-2.3, 0, 2), m_c)
    box((0.3, 5, 4), (2.3, 0, 2), m_c)
    for k in range(10):
        box((5, 0.02, 0.01), (0, 2.04, 0.3 + k * 0.38), mat((0.25, 0.25, 0.26), 0.9))
    # Fenster mit Lichtstrahl
    box((0.9, 0.05, 0.6), (0.9, 2.04, 3.1), emission((0.9, 0.95, 1.0), 4))
    for b in range(4):
        cyl(0.02, 0.6, (0.6 + b * 0.2, 2.0, 3.1), mat((0.1, 0.1, 0.1), 0.4))
    area_light((0.9, 2.5, 3.1), (0.0, 0.0, 0.0), 300, 0.9, (0.8, 0.85, 1.0))
    # Bett
    box((1.0, 2.0, 0.12), (-1.6, 0.9, 0.5), mat((0.25, 0.25, 0.28), 0.5, 0.8))
    box((1.0, 2.0, 0.15), (-1.6, 0.9, 0.62), mat((0.7, 0.68, 0.6), 0.85))
    for sx in (-0.45, 0.45):
        for sy in (0, 1.8):
            box((0.05, 0.05, 0.5), (-1.6 + sx, sy, 0.25), mat((0.25, 0.25, 0.28), 0.5, 0.8))
    # Gitter vorne links
    for b in range(5):
        cyl(0.035, 4, (-2.1 + b * 0.25, -1.6, 2), mat((0.15, 0.15, 0.16), 0.4, 0.8))
    # Kalender
    cal = empty("cal", (1.05, 2.03, 1.9))
    box((0.9, 0.04, 1.05), (0, 0, 0), mat((0.95, 0.95, 0.92), 0.7), cal)
    box((0.9, 0.05, 0.25), (0, -0.01, 0.4), mat((0.75, 0.08, 0.06), 0.6), cal)
    text("KALENDER", 0.11, (0, -0.04, 0.4), mat((1, 1, 1), 0.5), cal, extrude=0.003)
    years = []
    for y in (1992, 1993, 1994, 1995):
        years.append(text(str(y), 0.3, (0, -0.03, -0.1), mat((0.05, 0.05, 0.05), 0.5), cal, extrude=0.005))
    t = tyson((-0.25, 0.3, 0), age="pro", top="shirt", top_col=(0.85, 0.5, 0.15), bottom="pants",
              bottom_col=(0.85, 0.5, 0.15), sleeves="short", brows="sad", mouth="frown", rot_z=-0.3)
    point_light((0, -1, 3.5), 120, (0.8, 0.85, 1.0), radius=0.5)
    area_light((0, -5, 2.5), (0, 1, 1.2), 250, 3, (0.8, 0.85, 1.0))
    cam = camera(30)
    t_drei = C.word_time(info, "Drei", 2.0)

    def update(i, t_):
        k = ease(t_ / 4.5)
        look(cam, (0.5 - 0.4 * k, -5.0 + 0.8 * k, 1.8), (0.2, 1.2, 1.55))
        idx = 0 if t_ < t_drei else min(3, int((t_ - t_drei) / 0.45) + 1)
        for j, ob in enumerate(years):
            ob.hide_render = j != idx
        t.head.rotation_euler.x = 0.2
        t.bob(t_, 0.008, 0.5)
    return update


# ------------------------------------------------------------ Arena 2024
def shot_arena(info):
    build_ring("ARLINGTON · TEXAS", apron=(0.08, 0.05, 0.2), arena=True,
               world=(0.01, 0.005, 0.03))
    t = tyson((-0.35, 0.1, 1.06), age="old", rot_z=0.5, gloves=(0.65, 0.02, 0.02), mouth="flat")
    # kleiner grauer Kinnbart
    sphere(0.06, (0, -0.33, 0.2), mat((0.22, 0.21, 0.2), 0.9), t.head, scale=(1.2, 0.6, 0.7))
    op = Char((0.95, 0.5, 1.06), skin="light", hair="short", hair_col=(0.3, 0.18, 0.08),
              bottom_col=(0.1, 0.1, 0.12), gloves=(0.9, 0.9, 0.9), rot_z=-2.6, mouth="grin",
              brows="raised", build=1.0, name="youngster")
    cam = camera(30)

    def update(i, t_):
        k = ease(t_ / 5.2)
        look(cam, (-0.6 + 0.4 * k, -6.2 + 0.8 * k, 2.4), (0.2, 0.3, 2.1))
        t.guard(1.0)
        op.guard(0.9)
        t.bob(t_, 0.015, 1.4)
        op.bob(t_ + 0.3, 0.03, 2.2)
    return update


# ------------------------------------------------------------ Outro
def shot_outro(info):
    build_cells(tyson_inside=True)
    cam = camera(24)
    red_beacon(cam)
    tx = C.TARGET * C.PITCH

    def update(i, t_):
        x = tx + 2.5 * (t_ ** 2)
        look(cam, (x, -7.0 - 0.6 * t_, 1.7), (x, 0, 1.45))
    return update


SHOTS = {
    "roulette": shot_roulette, "reveal": shot_reveal, "street": shot_street,
    "fight": shot_fight, "tryon": shot_tryon, "catskill": shot_catskill,
    "porch": shot_porch, "debut": shot_debut, "memorial": shot_memorial,
    "vegas": shot_vegas, "tokyo": shot_tokyo, "prison": shot_prison,
    "holyfield": shot_holyfield, "arena": shot_arena, "outro": shot_outro,
}
