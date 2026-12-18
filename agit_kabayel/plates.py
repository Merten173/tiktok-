"""3D-Platten für „Boxer Roulette – Agit Kabayel“ (Blender/Cycles).

  python plates.py <fonts_dir> <outdir> [name ...] [--samples N] [--res WxH] [--anchors]

Neu: Ruhrpott-Straße mit Dönerladen und Förderturm, Ringe in Monte Carlo, dreimal Riad
(Gold, Lila, Rot) und ein grüner WBC-Ring mit vielen Handylichtern. Zelle, Boxgym, Podium und
Spotlight kommen aus den Joshua-Platten (siehe build.sh).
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


def headframe(x, y, s=1.0):
    """Förderturm (Zeche) als dunkle Silhouette."""
    m = mat((0.05, 0.04, 0.04), 0.7, 0.4)
    h = 16 * s
    for sx in (-1, 1):
        cyl_between((x + sx * 3 * s, y, 0), (x + sx * 1.2 * s, y, h), 0.25 * s, m)
        cyl_between((x + sx * 3 * s, y - 2 * s, 0), (x + sx * 1.2 * s, y, h), 0.18 * s, m)
    for k in range(1, 6):
        z = h * k / 6
        w = 3 * s - 1.8 * s * k / 6
        box((2 * w, 0.2 * s, 0.15 * s), (x, y, z), m)
        cyl_between((x - w, y, z), (x + w, y, z + h / 6), 0.08 * s, m)
    box((3.6 * s, 1.4 * s, 1.0 * s), (x, y, h + 0.4 * s), m)
    for dx in (-0.9, 0.9):
        cyl(1.6 * s, 0.15 * s, (x + dx * s, y, h + 2.0 * s), m, rot=(math.pi / 2, 0, 0), seg=28)
        cyl(1.2 * s, 0.2 * s, (x + dx * s, y, h + 2.0 * s), mat((0.02, 0.02, 0.02), 0.6), rot=(math.pi / 2, 0, 0),
            seg=28)
    box((0.3 * s, 0.3 * s, 0.3 * s), (x, y - 0.8 * s, h + 0.2 * s), emission((1, 0.2, 0.1), 30))


def scene_ruhr(out):
    """Ruhrpott-Straße in der Abenddämmerung: Dönerladen, Zechenhäuser, Förderturm."""
    new_scene()
    lib.world_gradient((0.95, 0.5, 0.25), (0.2, 0.22, 0.4), 0.7, mid=(0.75, 0.42, 0.35))
    box((60, 4, 0.2), (0, -1, -0.1), L.tiles((0.42, 0.4, 0.38), scale=1.2, name="pave"))
    box((60, 8, 0.18), (0, -7, -0.12), L.grunge((0.08, 0.08, 0.09), scale=2, rough=0.6, name="road"))
    box((60, 0.25, 0.14), (0, -3.0, 0.0), B.concrete((0.45, 0.44, 0.42), "kerb"))
    B.house_row(6.0, -14, -2.3, 2, (0.38, 0.17, 0.1), 0.35)
    B.house_row(6.0, 5.4, 16, 2, (0.32, 0.14, 0.09), 0.35)
    B.house_row(13.0, -8, 12, 4, (0.36, 0.16, 0.1), 0.3)
    # Dönerladen (einstöckig, davor Markise und Schild)
    shop = L.grunge((0.42, 0.36, 0.3), dirt=(0.2, 0.17, 0.14), scale=3, amount=0.4, name="shop")
    box((7.4, 6, 3.9), (1.55, 9.0, 1.95), shop)
    box((5.6, 0.1, 2.0), (1.55, 5.96, 1.3), emission((1.0, 0.75, 0.42), 0.9))
    box((5.8, 0.12, 0.12), (1.55, 5.92, 2.35), mat((0.1, 0.1, 0.1), 0.4, 0.8))
    for k in range(-2, 3):
        box((0.08, 0.12, 2.0), (1.55 + k * 1.4, 5.92, 1.3), mat((0.1, 0.1, 0.1), 0.4, 0.8))
    box((6.4, 1.3, 0.08), (1.55, 5.35, 2.6), B.stripes((0.75, 0.06, 0.05), (0.95, 0.9, 0.8), scale=8, name="awn"),
        rot=(math.radians(-18), 0, 0))
    sign("DÖNER KEBAB", (1.55, 5.88, 3.3), 5.0, 0.8, (0.7, 0.05, 0.04), (1, 0.9, 0.3), size=0.48,
         border=(0.95, 0.75, 0.2))
    point_light((1.55, 5.0, 2.3), 250, (1, 0.7, 0.4), radius=0.3)
    for x in (0.2, 3.0):  # Stehtische
        cyl(0.04, 1.05, (x, 4.6, 0.52), mat((0.1, 0.1, 0.1), 0.4, 0.8))
        cyl(0.35, 0.05, (x, 4.6, 1.06), mat((0.85, 0.85, 0.85), 0.4))
    headframe(-2.5, 42, 1.4)
    for x, h in ((-5.5, 7), (6.5, 6)):
        cyl(0.16, h * 0.5, (x, 4.5, h * 0.25), mat((0.08, 0.05, 0.03), 0.8))
        sphere(h * 0.22, (x, 4.5, h * 0.62), L.grunge((0.12, 0.2, 0.06), scale=4, name="tree"), scale=(1, 1, 0.9))
    cyl(0.06, 5.0, (-2.4, 0.9, 2.5), mat((0.1, 0.1, 0.1), 0.4, 0.7))
    box((0.5, 0.25, 0.15), (-2.4, 0.75, 5.0), mat((0.1, 0.1, 0.1), 0.4, 0.7))
    box((0.4, 0.2, 0.05), (-2.4, 0.7, 4.92), emission((1, 0.7, 0.35), 15))
    point_light((-2.4, 0.6, 4.8), 400, (1, 0.65, 0.35), radius=0.15)
    lib.sun((math.radians(80), 0, math.radians(-30)), 1.6, (1.0, 0.58, 0.32), angle=0.1)
    area_light((0, -8, 4), (0, 1, 1.3), 300, 6, (0.7, 0.75, 1.0))
    cam = lib.camera(30)
    lib.look(cam, (0.3, -7.2, 1.4), (0.3, 1.0, 2.1))
    dof(cam, (0, 0, 1), 2.8)
    render(out, "ruhr", cam, {"L": (-0.85, -0.2, 0), "R": (0.75, -0.2, 0), "C": (0, -0.2, 0),
                               "farL": (-2.3, -0.2, 0), "farR": (2.6, -0.2, 0)})


W_ = (1, 0.95, 0.85)


def ring_(name, banner, ropes, spots, screen, phones=0.25, world=(0.006, 0.005, 0.01), canvas=(0.32, 0.32, 0.34),
          apron=(0.04, 0.04, 0.05), logo=None, tint=(1, 1, 1), rig=(1, 0.95, 0.88)):
    return lambda o: B.scene_ring(o, name, "arena", canvas=canvas, ropes=ropes, world=world, rig=rig, spots=spots,
                                  crowd_tint=tint, phones=phones, banner=banner, screen_col=screen, apron=apron,
                                  logo=logo)


SCENES = {
    "ruhr": scene_ruhr,
    "monaco": ring_("monaco", "MONTE CARLO", ((0.85, 0.05, 0.08), (0.95, 0.95, 0.95), (0.85, 0.05, 0.08)),
                    [(1, 0.9, 0.75), (0.4, 0.6, 1.0), (1, 0.9, 0.75)], (0.6, 0.05, 0.08), 0.1,
                    world=(0.01, 0.01, 0.025), canvas=(0.15, 0.25, 0.5), apron=(0.6, 0.05, 0.08)),
    "riad_gold": ring_("riad_gold", "RIAD", ((0.85, 0.65, 0.12), (0.95, 0.95, 0.9), (0.85, 0.65, 0.12)),
                       [(1, 0.8, 0.35), W_, (1, 0.8, 0.35)], (0.5, 0.35, 0.05), 0.3, apron=(0.05, 0.05, 0.05),
                       logo=(0.75, 0.55, 0.1), rig=(1, 0.9, 0.75)),
    "riad_lila": ring_("riad_lila", "RIAD", ((0.4, 0.1, 0.6), (0.95, 0.95, 0.95), (0.4, 0.1, 0.6)),
                       [(0.7, 0.3, 1.0), W_, (0.7, 0.3, 1.0)], (0.35, 0.05, 0.45), 0.3, world=(0.008, 0.004, 0.012),
                       apron=(0.2, 0.04, 0.3)),
    "riad_rot": ring_("riad_rot", "RIAD", ((0.8, 0.04, 0.04), (0.95, 0.85, 0.15), (0.8, 0.04, 0.04)),
                      [(1, 0.25, 0.15), W_, (1, 0.25, 0.15)], (0.55, 0.05, 0.03), 0.35, world=(0.012, 0.004, 0.004),
                      apron=(0.45, 0.03, 0.03), tint=(1.2, 0.9, 0.85), logo=(0.85, 0.65, 0.12)),
    "wbc": ring_("wbc", "WBC", ((0.05, 0.4, 0.12), (0.95, 0.85, 0.15), (0.05, 0.4, 0.12)),
                 [(0.3, 1.0, 0.45), W_, (1, 0.85, 0.3), W_], (0.05, 0.4, 0.12), 0.4, apron=(0.04, 0.3, 0.1),
                 logo=(0.85, 0.65, 0.12)),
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
