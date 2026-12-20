"""3D-Platten für „UFC Roulette – Israel Adesanya“ (Blender/Cycles).

  python plates.py <fonts_dir> <outdir> [name ...] [--samples N] [--res WxH] [--anchors]

Neu: Straße in Lagos (bunte Häuser, gelber Bus, Marktschirme), Schulhof in Rotorua mit grünen
Hügeln, volles Stadion-Oktagon in Melbourne und Oktagon in Miami. Zelle, Spotlight, Studio,
Oktagons New York / Riad und die Kickbox-Ringe kommen aus früheren Videos (siehe build.sh).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "anthony_joshua"))
import plates as B  # noqa: E402
from plates import (L, area_light, box, cyl, dof, emission, lib, mat, new_scene, render, sign,  # noqa: E402
                    sphere)

import importlib.util  # noqa: E402

_sp = importlib.util.spec_from_file_location("mcplates", os.path.join(ROOT, "conor_mcgregor", "plates.py"))
MP = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(MP)


def painted(c, name):
    return L.grunge(c, dirt=(c[0] * 0.55, c[1] * 0.55, c[2] * 0.55), scale=2.5, amount=0.45, name=name)


def scene_lagos(out):
    """Straße in Lagos am Nachmittag: bunte Häuser, gelber Bus, Marktschirme."""
    new_scene()
    lib.world_gradient((0.95, 0.75, 0.45), (0.2, 0.45, 0.8), 0.6, mid=(0.6, 0.65, 0.75))
    box((80, 40, 0.2), (0, 5, -0.1), L.grunge((0.45, 0.32, 0.22), scale=2, amount=0.5, name="dirt"))
    cols = [(0.85, 0.35, 0.15), (0.2, 0.55, 0.45), (0.9, 0.75, 0.25), (0.35, 0.45, 0.75), (0.8, 0.8, 0.75),
            (0.75, 0.25, 0.3)]
    x = -12
    k = 0
    while x < 12:
        w = 3.2 + (k % 3) * 0.8
        h = 3.2 + (k % 2) * 2.8
        box((w, 4, h), (x + w / 2, 7.0, h / 2), painted(cols[k % len(cols)], f"h{k}"))
        for wx in (x + w * 0.3, x + w * 0.7):
            for lv in range(int(h // 2.8)):
                box((0.7, 0.1, 0.9), (wx, 4.97, 1.6 + lv * 2.8), mat((0.05, 0.05, 0.06), 0.4))
        box((w + 0.3, 4.4, 0.15), (x + w / 2, 7.0, h + 0.05), mat((0.5, 0.45, 0.4), 0.8))
        x += w + 0.1
        k += 1
    sign("LAGOS", (-2.5, 4.9, 3.6), 2.2, 0.55, (0.05, 0.45, 0.2), (1, 1, 1), size=0.36)
    # gelber Bus
    bus = L.grunge((0.95, 0.75, 0.05), scale=4, rough=0.35, amount=0.2, name="bus")
    box((4.6, 1.9, 1.9), (4.2, 3.6, 1.25), bus, bevel=0.15)
    box((4.65, 1.95, 0.12), (4.2, 3.6, 1.0), mat((0.05, 0.05, 0.05), 0.5))
    for wx in (2.6, 3.5, 4.4, 5.3):
        box((0.7, 0.05, 0.6), (wx, 2.63, 1.65), mat((0.08, 0.1, 0.12), 0.1, 0.3))
    for wx in (2.8, 5.6):
        cyl(0.38, 0.3, (wx, 2.65, 0.38), mat((0.03, 0.03, 0.03), 0.6), rot=(math.pi / 2, 0, 0))
    # Marktschirme
    for k, (ux, uy, c) in enumerate(((-4.0, 3.2, (0.85, 0.15, 0.1)), (-1.6, 3.8, (0.1, 0.35, 0.8)),
                                     (-6.5, 3.6, (0.95, 0.7, 0.1)))):
        cyl(0.03, 2.1, (ux, uy, 1.05), mat((0.2, 0.2, 0.2), 0.5))
        sphere(1.1, (ux, uy, 2.1), painted(c, f"umb{k}"), scale=(1, 1, 0.35))
        box((1.2, 0.7, 0.8), (ux, uy, 0.4), L.grunge((0.45, 0.3, 0.15), scale=5, name=f"stall{k}"))
    lib.sun((math.radians(55), 0, math.radians(-30)), 2.4, (1.0, 0.85, 0.65), angle=0.08)
    area_light((0, -6, 3), (0, 2, 1), 200, 6, (0.75, 0.8, 1.0))
    cam = lib.camera(28)
    lib.look(cam, (0.0, -5.0, 1.5), (0.0, 3.0, 1.9))
    dof(cam, (0, 0, 1), 3.2)
    render(out, "lagos", cam, {"C": (0, 0, 0), "L": (-0.8, 0, 0), "R": (0.8, 0, 0)})


def scene_school(out):
    """Schulhof in Rotorua: Backsteinschule, Zaun, grüne Hügel."""
    new_scene()
    lib.world_gradient((0.8, 0.85, 0.95), (0.15, 0.4, 0.85), 0.6)
    box((80, 60, 0.2), (0, 10, -0.1), L.grunge((0.3, 0.3, 0.32), scale=1.5, amount=0.4, name="asph"))
    for k in range(-2, 3):
        box((0.1, 6, 0.01), (k * 2.5, 2.5, 0.005), mat((0.85, 0.85, 0.3), 0.6))
    box((22, 5, 6.5), (0, 9.5, 3.25), B.brick((0.5, 0.22, 0.14), scale=5.0, name="sbrick"))
    for x in range(-9, 10, 2):
        for z in (1.6, 4.4):
            box((1.3, 0.1, 1.3), (x, 6.97, z), mat((0.85, 0.85, 0.82), 0.5))
            box((1.15, 0.1, 1.15), (x, 6.94, z), mat((0.1, 0.15, 0.22), 0.1, 0.3))
    sign("ROTORUA HIGH SCHOOL", (0, 6.9, 6.0), 6.0, 0.6, (0.1, 0.2, 0.5), (1, 1, 1), size=0.36)
    for k, x in enumerate((-22, -8, 9, 24)):
        sphere(10, (x, 40, -4), L.grunge((0.15, 0.4, 0.12), scale=3, name=f"hill{k}"), scale=(1.6, 1, 0.8))
    m = mat((0.3, 0.32, 0.34), 0.4, 0.8)
    for x in range(-10, 11):
        cyl(0.03, 1.4, (x, 5.0, 0.7), m)
    box((22, 0.05, 0.05), (0, 5.0, 1.38), m)
    lib.sun((math.radians(50), 0, math.radians(30)), 2.4, (1.0, 0.95, 0.85), angle=0.08)
    area_light((0, -6, 3), (0, 2, 1), 200, 6, (0.75, 0.8, 1.0))
    cam = lib.camera(28)
    lib.look(cam, (0.0, -5.0, 1.5), (0.0, 3.0, 2.0))
    dof(cam, (0, 0, 1), 3.2)
    render(out, "school", cam, {"C": (0, 0, 0), "L": (-0.8, 0, 0), "R": (0.8, 0, 0), "farL": (-2.0, 1.2, 0),
                                "farR": (2.0, 1.2, 0)})


def oct_(name, banner, accent, spots, screen, phones=0.3, world=(0.006, 0.006, 0.01), tint=(1, 1, 1),
         rig=(1, 0.95, 0.88)):
    return lambda o: MP.scene_octagon(o, name, accent=accent, spots=spots, phones=phones, world=world,
                                      crowd_tint=tint, rig=rig, banner=banner, screen_col=screen)


W_ = (1, 0.95, 0.85)
SCENES = {
    "lagos": scene_lagos,
    "school": scene_school,
    "oct_melbourne": oct_("oct_melbourne", "MELBOURNE", (0.05, 0.2, 0.6), [(0.3, 0.5, 1.0), W_, (1, 0.85, 0.3), W_],
                          (0.05, 0.15, 0.5), 0.45),
    "oct_miami": oct_("oct_miami", "MIAMI", (0.05, 0.45, 0.5), [(0.2, 1.0, 0.9), W_, (1, 0.3, 0.6), W_],
                      (0.05, 0.4, 0.45), 0.4, world=(0.004, 0.01, 0.012)),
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
