"""3D-Platten für „UFC Roulette – Francis Ngannou“ (Blender/Cycles).

  python plates.py <fonts_dir> <outdir> [name ...] [--samples N] [--res WxH] [--anchors]

Neu: Sandmine in Kamerun, Sahara bei Sonnenuntergang, Meer bei Nacht (Küstenlichter Spaniens),
Pariser Parkhaus mit Pappkartons, leeres Oktagon in Las Vegas und volle Oktagons in Riad und
Los Angeles. Zelle, Spotlight, Gym, Fotostudio, Gedenkraum und die Boxringe in Riad kommen aus
früheren Videos (siehe build.sh).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "anthony_joshua"))
import plates as B  # noqa: E402
from plates import (L, area_light, box, cyl, cyl_between, dof, emission, lib, mat, new_scene,  # noqa: E402
                    point_light, render, sign, sphere)

import importlib.util  # noqa: E402

_sp = importlib.util.spec_from_file_location("mcplates", os.path.join(ROOT, "conor_mcgregor", "plates.py"))
MP = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(MP)


def sand(c=(0.72, 0.5, 0.3), name="sand", scale=2.5):
    return L.grunge(c, dirt=(c[0] * 0.65, c[1] * 0.6, c[2] * 0.55), scale=scale, amount=0.45, name=name)


def tree(x, y, h, col=(0.1, 0.22, 0.06)):
    cyl(0.12 * h / 5, h * 0.55, (x, y, h * 0.27), mat((0.12, 0.07, 0.04), 0.8))
    sphere(h * 0.24, (x, y, h * 0.62), L.grunge(col, scale=4, name="leaf"), scale=(1.3, 1.3, 0.8))


def scene_sandmine(out):
    """Sandgrube bei Batié: Sandhaufen, Leiter, Eimer, Schaufeln, grüne Hügel."""
    new_scene()
    lib.world_gradient((0.9, 0.7, 0.45), (0.1, 0.3, 0.75), 0.55, mid=(0.45, 0.6, 0.8))
    box((80, 80, 0.2), (0, 20, -0.1), sand())
    # Grubenwand hinten
    for k, (x, r) in enumerate(((-4.5, 3.2), (-0.5, 3.8), (3.8, 3.4), (8, 3.0), (-8.5, 3.0))):
        sphere(r, (x, 7.5 + (k % 2), -0.6), sand((0.66, 0.42, 0.24), f"wall{k}"), scale=(1.4, 0.8, 0.85))
    for k, (x, y, r) in enumerate(((-2.4, 2.8, 0.7), (2.2, 3.4, 0.9), (0.4, 4.6, 0.6))):
        sphere(r, (x, y, 0), sand((0.78, 0.56, 0.32), f"heap{k}"), scale=(1.3, 1.0, 0.55))
    # grüne Hügel + Bäume am Horizont
    for k, x in enumerate((-14, -5, 6, 15)):
        sphere(7, (x, 32, -3), L.grunge((0.12, 0.3, 0.08), scale=3, name=f"hill{k}"), scale=(1.6, 1, 0.7))
    for x, y in ((-7, 14), (-3.5, 15), (5, 13), (9, 15), (1, 16)):
        tree(x, y, 5.5)
    # Leiter
    wood = L.grunge((0.4, 0.26, 0.12), scale=6, name="wood")
    for sx in (-0.22, 0.22):
        cyl_between((2.9 + sx, 5.0, 0), (2.9 + sx, 6.1, 3.2), 0.04, wood)
    for k in range(7):
        z = 0.4 + k * 0.42
        cyl_between((2.67, 5.0 + z / 3.2 * 1.1, z), (3.13, 5.0 + z / 3.2 * 1.1, z), 0.025, wood)
    # Eimer und Schaufeln
    for k, (x, y) in enumerate(((-1.4, 1.6), (-1.0, 1.9), (1.8, 1.4))):
        cyl(0.18, 0.32, (x, y, 0.16), mat((0.15, 0.25, 0.55) if k % 2 else (0.6, 0.2, 0.1), 0.5))
    for k, (x, y, a) in enumerate(((-2.0, 2.6, 0.3), (1.2, 2.7, -0.4))):
        cyl_between((x, y, 0.1), (x + math.sin(a) * 0.4, y, 1.3), 0.025, wood)
        box((0.25, 0.04, 0.3), (x, y, 0.15), mat((0.3, 0.3, 0.32), 0.4, 0.7), rot=(0, a, 0))
    lib.sun((math.radians(50), 0, math.radians(-35)), 2.2, (1.0, 0.85, 0.65), angle=0.08)
    area_light((0, -6, 3), (0, 2, 1), 250, 6, (0.75, 0.8, 1.0))
    cam = lib.camera(30)
    lib.look(cam, (0.0, -5.5, 1.5), (0.0, 2.0, 1.4))
    dof(cam, (0, 0, 1), 3.2)
    render(out, "sandmine", cam, {"C": (0, 0, 0), "L": (-0.8, 0, 0), "R": (0.8, 0, 0), "far": (0.5, 2.0, 0)})


def scene_sahara(out):
    """Dünen bei Sonnenuntergang, tief stehende Sonne."""
    new_scene()
    lib.world_gradient((1.0, 0.5, 0.2), (0.12, 0.08, 0.35), 0.65, mid=(0.8, 0.25, 0.3))
    box((300, 300, 0.2), (0, 100, -0.1), sand((0.85, 0.52, 0.28), "dsand", 1.5))
    dunes = [(-20, 40, 14), (14, 46, 18), (-4, 70, 22), (34, 80, 24), (-40, 85, 26), (6, 22, 7), (-12, 18, 6)]
    for k, (x, y, r) in enumerate(dunes):
        sphere(r, (x, y, -r * 0.72), sand((0.88, 0.5, 0.26), f"dune{k}", 1.2), scale=(2.2, 1.0, 1.0), seg=40,
               rings=20)
    sphere(4.0, (-10, 160, 9), emission((1.0, 0.7, 0.3), 12))
    lib.sun((math.radians(84), 0, math.radians(185)), 2.4, (1.0, 0.6, 0.3), angle=0.05)
    area_light((0, -6, 3), (0, 2, 1), 120, 6, (0.6, 0.6, 1.0))
    cam = lib.camera(30)
    lib.look(cam, (0.0, -5.5, 1.3), (0.0, 4.0, 1.7))
    dof(cam, (0, 0, 1), 3.5)
    render(out, "sahara", cam, {"C": (0, 0, 0), "L": (-0.9, 0, 0), "R": (0.9, 0, 0), "farR": (2.5, 0, 0),
                                "farL": (-2.5, 0, 0)})


def scene_sea(out):
    """Meer bei Nacht: Mond, Wellen, in der Ferne die Lichter der spanischen Küste."""
    new_scene()
    lib.world_gradient((0.02, 0.04, 0.09), (0.005, 0.008, 0.02), 1.0, mid=(0.03, 0.05, 0.12))
    water = L.grunge((0.02, 0.06, 0.12), dirt=(0.01, 0.03, 0.06), scale=0.8, amount=0.5, rough=0.12, bump=0.6,
                     name="water")
    box((400, 400, 0.2), (0, 150, -0.1), water)
    for k in range(40):
        x = -60 + k * 3.1 + (k * 7 % 5)
        sphere(0.12 + (k % 3) * 0.05, (x, 120 + (k % 4) * 2, 0.4), emission((1.0, 0.75, 0.4), 40))
    box((260, 4, 1.4), (0, 126, 0.3), mat((0.01, 0.012, 0.02), 0.9))
    sphere(5, (25, 260, 60), emission((0.9, 0.93, 1.0), 6))
    lib.sun((math.radians(70), 0, math.radians(170)), 0.25, (0.6, 0.7, 1.0), angle=0.02)
    area_light((0, -6, 3), (0, -2, 1), 15, 6, (0.4, 0.5, 0.9))
    cam = lib.camera(30)
    lib.look(cam, (0.0, -5.5, 1.6), (0.0, 4.0, 1.4))
    dof(cam, (0, 0, 0.5), 4.0)
    render(out, "sea", cam, {"C": (0, 0, 0), "L": (-0.8, 0, 0), "R": (0.8, 0, 0)})


def scene_parkhaus(out):
    """Pariser Parkhaus bei Nacht: Betonpfeiler, Neonröhren, Pappkartons am Boden."""
    new_scene()
    lib.world_gradient((0.01, 0.012, 0.02), (0.01, 0.012, 0.02), 1.0)
    floor = B.concrete((0.3, 0.3, 0.3), "pfloor", 0.55, 1.0)
    box((40, 40, 0.2), (0, 10, -0.1), floor)
    box((40, 40, 0.3), (0, 10, 2.75), B.concrete((0.36, 0.36, 0.35), "pceil", 0.4, 1.5))
    box((40, 0.3, 3), (0, 9.5, 1.4), B.concrete((0.33, 0.32, 0.3), "pwall", 0.5, 1.5))
    sign("P  NIVEAU -2", (-2.6, 9.3, 2.0), 2.6, 0.5, (0.05, 0.2, 0.55), (1, 1, 1), size=0.3)
    pillar = B.concrete((0.42, 0.42, 0.4), "pill", 0.5, 2.0)
    for x in (-3.2, 3.2):
        for y in (1.6, 6.0):
            box((0.5, 0.5, 2.7), (x, y, 1.35), pillar)
            box((0.52, 0.52, 0.5), (x, y, 0.25), B.stripes((0.9, 0.65, 0.05), (0.03, 0.03, 0.03), 8, "pstr"))
    for k in range(-3, 4):
        box((0.08, 4.0, 0.01), (k * 2.4, 6.0, 0.005), mat((0.85, 0.85, 0.8), 0.6))
    for y in (1.0, 4.5, 8.0):
        box((1.6, 0.1, 0.05), (0, y, 2.58), emission((0.85, 0.95, 1.0), 25))
        area_light((0, y, 2.5), (0, y, 0), 80, 1.4, (0.85, 0.95, 1.0))
    # geparktes Auto hinten links
    B.car(-4.6, 6.2, (0.4, 0.05, 0.05))
    # Pappkartons
    card = L.grunge((0.55, 0.38, 0.2), dirt=(0.35, 0.24, 0.12), scale=6, amount=0.3, name="card")
    box((2.0, 1.0, 0.03), (0.3, 0.9, 0.015), card, rot=(0, 0, 0.08))
    box((0.6, 0.45, 0.45), (1.6, 1.8, 0.22), card, rot=(0, 0, 0.3))
    box((0.5, 0.4, 0.35), (-1.2, 2.2, 0.17), card, rot=(0, 0, -0.2))
    cam = lib.camera(26)
    lib.look(cam, (0.0, -3.8, 1.3), (0.0, 3.0, 1.0))
    dof(cam, (0, 0.8, 0.5), 2.4)
    render(out, "parkhaus", cam, {"C": (0.3, 0.9, 0), "L": (-0.7, 0.6, 0), "R": (0.9, 0.6, 0)})


def scene_oct_vegas(out):
    """Leere Halle in Las Vegas (2021 ohne Publikum)."""
    new_scene()
    lib.world_gradient((0.004, 0.004, 0.006), (0.004, 0.004, 0.006), 1.0)
    box((120, 120, 0.2), (0, 0, -0.1), mat((0.03, 0.03, 0.035), 0.8))
    MP.octagon(accent=(0.6, 0.05, 0.05))
    seats = L.grunge((0.08, 0.08, 0.1), scale=8, amount=0.3, name="seats")
    B.bowl(depth0=9.0, steps=14, step_d=1.1, step_h=0.72, crowd=seats, upper=False)
    box((90, 2, 14), (0, 9 + 14 * 1.1 + 3, 7), mat((0.02, 0.02, 0.025), 0.8))
    B.screen("LAS VEGAS", (0, 11.5, 12.0), w=5.0, h=2.4, col=(0.5, 0.05, 0.05))
    B.lights_rig((1, 0.93, 0.82), 600, [(1, 0.4, 0.3), (1, 0.95, 0.85), (1, 0.4, 0.3)])
    cam = lib.camera(18)
    lib.look(cam, (0.0, -2.75, 2.3), (0, 1.0, 2.55))
    dof(cam, (0, 0.3, 2.0), 2.0)
    z0 = MP.Z0
    render(out, "oct_vegas", cam, {"L": (-0.75, 0.25, z0), "R": (0.75, 0.25, z0), "C": (0, 0.3, z0),
                                   "ref": (0.05, 1.3, z0), "Lfar": (-0.62, 0.95, z0), "Rfar": (0.62, 0.95, z0),
                                   "C2": (0.0, 1.0, z0), "ref2": (0.05, 2.1, z0)})


def oct_(name, banner, accent, spots, screen, phones=0.3, world=(0.006, 0.006, 0.01), tint=(1, 1, 1),
         rig=(1, 0.95, 0.88)):
    return lambda o: MP.scene_octagon(o, name, accent=accent, spots=spots, phones=phones, world=world,
                                      crowd_tint=tint, rig=rig, banner=banner, screen_col=screen)


W_ = (1, 0.95, 0.85)
SCENES = {
    "sandmine": scene_sandmine,
    "sahara": scene_sahara,
    "sea": scene_sea,
    "parkhaus": scene_parkhaus,
    "oct_vegas": scene_oct_vegas,
    "oct_riad": oct_("oct_riad", "RIAD", (0.04, 0.35, 0.12), [(0.3, 1.0, 0.45), W_, (1, 0.85, 0.3)],
                     (0.05, 0.4, 0.12), 0.35),
    "oct_la": oct_("oct_la", "LOS ANGELES", (0.6, 0.04, 0.3), [(1, 0.3, 0.6), W_, (0.4, 0.5, 1.0), W_],
                   (0.5, 0.05, 0.3), 0.35, world=(0.01, 0.004, 0.01)),
}


def main():
    args = sys.argv[1:]
    if "--anchors" in args:
        args.remove("--anchors")
        B.ANCHORS_ONLY = True
    if "--samples" in args:
        i = args.index("--samples")
        B.SAMPLES = int(args[i + 1])
        del args[i:i + 2]
    if "--res" in args:
        i = args.index("--res")
        B.RES = tuple(int(v) for v in args[i + 1].split("x"))
        del args[i:i + 2]
    B.FONTS, out = args[0], args[1]
    names = args[2:] or list(SCENES)
    os.makedirs(out, exist_ok=True)
    for n in names:
        if os.path.exists(os.path.join(out, n + ".json")) and not B.ANCHORS_ONLY:
            continue
        B.R.seed(7)
        SCENES[n](out)
        print("PLATTE", n, flush=True)


if __name__ == "__main__":
    main()
