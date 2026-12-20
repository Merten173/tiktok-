"""3D-Platten für „UFC Roulette – Jon Jones“ (Blender/Cycles).

  python plates.py <fonts_dir> <outdir> [name ...] [--samples N] [--res WxH] [--anchors]

Neu: verschneite Vorortstraße in Rochester (Holzhäuser mit Satteldach, Ortsschild) und Oktagons
Las Vegas (zwei Farbstimmungen) und Anaheim. Zelle, Spotlight, Pressekonferenz, Nachtstraße und
die Oktagons Newark / New York kommen aus früheren Videos (siehe build.sh).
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


def scene_rochester(out):
    """Vorortstraße in Rochester im Winter: Holzhäuser, Schnee, Ortsschild."""
    new_scene()
    lib.world_gradient((0.85, 0.88, 0.95), (0.35, 0.5, 0.75), 0.6)
    box((80, 60, 0.2), (0, 10, -0.1), L.grunge((0.88, 0.9, 0.95), dirt=(0.7, 0.72, 0.78), scale=2, amount=0.4,
                                                name="snow"))
    box((80, 3.2, 0.02), (0, 1.8, 0.01), L.grunge((0.28, 0.28, 0.3), scale=1.5, amount=0.4, name="road"))
    cols = [(0.75, 0.2, 0.18), (0.85, 0.82, 0.7), (0.3, 0.42, 0.6), (0.55, 0.6, 0.45), (0.9, 0.9, 0.88)]
    roof = mat((0.32, 0.12, 0.1), 0.7)
    x = -14
    k = 0
    while x < 14:
        w = 4.6
        h = 3.6 + (k % 2) * 0.8
        box((w, 4, h), (x + w / 2, 8.0, h / 2), painted(cols[k % len(cols)], f"h{k}"))
        box((w * 0.72, 3.9, w * 0.72), (x + w / 2, 8.0, h), roof, rot=(0, math.radians(45), 0))
        for wx in (x + w * 0.25, x + w * 0.75):
            box((0.8, 0.1, 1.0), (wx, 5.97, 2.0), mat((0.95, 0.95, 0.95), 0.6))
            box((0.65, 0.1, 0.85), (wx, 5.95, 2.0), emission((1.0, 0.8, 0.5), 0.5) if k % 2 else
                mat((0.08, 0.1, 0.14), 0.1, 0.3))
        box((0.9, 0.1, 1.9), (x + w / 2, 5.97, 0.95), mat((0.25, 0.15, 0.1), 0.6))
        x += w + 1.4
        k += 1
    for k, xx in enumerate((-9.5, -2.5, 4.5, 11.5)):
        cyl(0.12, 3.2, (xx, 5.4, 1.6), mat((0.25, 0.18, 0.12), 0.8))
        sphere(1.0, (xx, 5.4, 3.6), L.grunge((0.12, 0.28, 0.14), scale=4, name=f"pine{k}"), scale=(1, 1, 1.6))
    cyl(0.05, 2.6, (-1.1, 3.2, 1.3), mat((0.5, 0.5, 0.52), 0.4, 0.8))
    sign("ROCHESTER, NY", (-1.1, 3.15, 2.6), 2.4, 0.5, (0.05, 0.35, 0.18), (1, 1, 1), size=0.3)
    lib.sun((math.radians(45), 0, math.radians(-35)), 2.0, (1.0, 0.95, 0.88), angle=0.1)
    area_light((0, -6, 3), (0, 2, 1), 220, 6, (0.8, 0.85, 1.0))
    cam = lib.camera(28)
    lib.look(cam, (0.0, -5.0, 1.5), (0.0, 3.0, 1.9))
    dof(cam, (0, 0, 1), 3.2)
    render(out, "rochester", cam, {"C": (0, 0, 0), "L": (-0.8, 0, 0), "R": (0.8, 0, 0)})


def oct_(name, banner, accent, spots, screen, phones=0.3, world=(0.006, 0.006, 0.01), tint=(1, 1, 1),
         rig=(1, 0.95, 0.88)):
    return lambda o: MP.scene_octagon(o, name, accent=accent, spots=spots, phones=phones, world=world,
                                      crowd_tint=tint, rig=rig, banner=banner, screen_col=screen)


W_ = (1, 0.95, 0.85)
SCENES = {
    "rochester": scene_rochester,
    "oct_vegas_r": oct_("oct_vegas_r", "LAS VEGAS", (0.6, 0.04, 0.04), [(1, 0.25, 0.15), W_, (1, 0.85, 0.4), W_],
                        (0.55, 0.05, 0.03), 0.35, world=(0.012, 0.004, 0.004)),
    "oct_vegas_g": oct_("oct_vegas_g", "LAS VEGAS", (0.75, 0.5, 0.05), [(1, 0.8, 0.35), W_, (1, 0.8, 0.35), W_],
                        (0.55, 0.35, 0.03), 0.4, rig=(1, 0.92, 0.8)),
    "oct_anaheim": oct_("oct_anaheim", "ANAHEIM", (0.05, 0.2, 0.6), [(0.3, 0.5, 1.0), W_, (0.3, 0.5, 1.0), W_],
                        (0.05, 0.15, 0.5), 0.4),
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
