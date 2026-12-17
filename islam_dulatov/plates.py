"""3D-Platten für „UFC Roulette – Islam Dulatov“ (Blender/Cycles).

  python plates.py <fonts_dir> <outdir> [name ...] [--samples N] [--res WxH] [--anchors]

Neu: Königsallee bei Nacht (Düsseldorf), Laufsteg in Mailand, Fotostudio und
Krankenhauszimmer. Zelle, Tschetschenien (Bergdorf), Oktagons, Spotlight und Schreibtisch
kommen aus den Joshua-, McGregor- und Khabib-Platten (siehe build.sh).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "anthony_joshua"))
import plates as B  # noqa: E402
from plates import (L, area_light, box, cyl, cyl_between, dof, emission, lib, mat, new_scene, point_light,  # noqa: E402
                    render, sign, sphere, spot_light, world_gradient)


def scene_koe(out):
    """Königsallee: Luxus-Schaufenster, Lichterbäume, Kanal mit Spiegelung."""
    new_scene()
    world_gradient((0.02, 0.03, 0.07), (0.05, 0.06, 0.12), 1.0, mid=(0.04, 0.05, 0.1))
    box((60, 5, 0.2), (0, 0, -0.1), L.tiles((0.32, 0.31, 0.3), scale=1.4, name="pave"))
    box((60, 8, 0.1), (0, -7, -0.25), mat((0.01, 0.02, 0.04), 0.05, 0.0, name="water"))
    box((60, 0.3, 0.3), (0, -2.65, 0.0), B.concrete((0.4, 0.39, 0.37), "kerb"))
    facade = L.grunge((0.55, 0.5, 0.42), dirt=(0.3, 0.27, 0.22), scale=2.0, amount=0.3, name="facade")
    box((40, 0.5, 9), (0, 4.0, 4.5), facade)
    shops = [(-6.0, (1.0, 0.85, 0.6), "MODE"), (-2.2, (1.0, 0.78, 0.5), "LUXUS"), (1.8, (0.95, 0.9, 0.8), "BOUTIQUE"),
             (5.6, (1.0, 0.8, 0.55), "JUWELIER")]
    for x, col, txt in shops:
        box((3.0, 0.1, 2.6), (x, 3.72, 1.5), emission(col, 2.2))
        box((3.3, 0.3, 0.2), (x, 3.65, 2.9), mat((0.05, 0.05, 0.06), 0.3, 0.8))
        sign(txt, (x, 3.55, 3.3), 2.2, 0.4, (0.03, 0.03, 0.04), (1, 0.85, 0.45), size=0.22)
        for k in range(3):
            cyl(0.04, 1.5, (x - 0.9 + k * 0.9, 3.55, 0.75), mat((0.9, 0.9, 0.9), 0.4))
            sphere(0.13, (x - 0.9 + k * 0.9, 3.55, 1.6), mat((0.85, 0.75, 0.65), 0.5))
        point_light((x, 3.0, 1.6), 120, col, radius=0.4)
    for row in range(3):
        for k in range(16):
            box((0.9, 0.08, 1.3), (-11 + k * 1.5, 3.74, 4.6 + row * 1.6),
                emission((1, 0.8, 0.5), 1.2) if (k * 7 + row * 3) % 5 < 2 else mat((0.05, 0.06, 0.09), 0.2))
    sign("KÖNIGSALLEE", (-3.0, 1.2, 3.0), 2.6, 0.45, (0.05, 0.2, 0.08), (1, 1, 1), size=0.24,
         border=(0.9, 0.9, 0.9))
    cyl(0.04, 3.0, (-3.0, 1.2, 1.5), mat((0.1, 0.1, 0.1), 0.4, 0.8))
    for x in (-8, -4.5, 3.5, 7.5):
        cyl(0.15, 3.6, (x, -1.8, 1.8), mat((0.06, 0.04, 0.03), 0.8))
        sphere(1.5, (x, -1.8, 4.2), L.grunge((0.04, 0.08, 0.03), scale=4, name="tree"), scale=(1, 1, 0.8))
        for k in range(26):
            a = k * 2.4
            r = 1.2 + 0.25 * math.sin(k * 3.1)
            sphere(0.035, (x + r * math.cos(a), -1.8 + r * math.sin(a) * 0.6 - 0.5, 3.5 + (k % 7) * 0.2),
                   emission((1, 0.85, 0.5), 30))
    for x in (-6.5, 5.0):
        cyl(0.05, 4.0, (x, -2.2, 2.0), mat((0.08, 0.08, 0.08), 0.4, 0.8))
        sphere(0.2, (x, -2.2, 4.1), emission((1, 0.8, 0.5), 20))
        point_light((x, -2.2, 3.9), 300, (1, 0.75, 0.45), radius=0.2)
    area_light((0, -7, 4), (0, 1, 1.2), 120, 6, (0.5, 0.6, 1.0))
    cam = lib.camera(30)
    lib.look(cam, (0.2, -7.0, 1.4), (0.0, 1.0, 1.8))
    dof(cam, (0, 0, 1), 2.6)
    render(out, "koe", cam, {"L": (-0.9, -0.3, 0), "R": (0.8, -0.3, 0), "C": (0, -0.3, 0),
                              "farL": (-2.4, -0.3, 0), "farR": (2.6, -0.3, 0)})


def scene_runway(out):
    """Laufsteg in Mailand: glänzender Steg in die Tiefe, Publikum mit Handylichtern."""
    new_scene()
    world_gradient((0.005, 0.005, 0.008), (0.005, 0.005, 0.008), 1.0)
    box((30, 40, 0.2), (0, 10, -0.1), mat((0.02, 0.02, 0.025), 0.5))
    box((2.2, 30, 0.5), (0, 12, 0.25), mat((0.9, 0.9, 0.92), 0.08, 0.0, name="catwalk"))
    for sx in (-1, 1):
        box((0.04, 30, 0.04), (sx * 1.12, 12, 0.5), emission((1, 1, 1), 8))
        for r in range(4):
            box((5, 30, 0.6), (sx * (3.3 + r * 1.1), 12, 0.3 + r * 0.55),
                B.crowd_mat(scale=3.0, dark=0.12, phones=0.25, name=f"cr{sx}{r}"))
    box((12, 0.4, 7), (0, 27.5, 3.5), mat((0.02, 0.02, 0.02), 0.4))
    box((3.4, 0.1, 4.5), (0, 27.2, 2.25), emission((1, 0.97, 0.92), 2.0))
    sign("MILANO", (0, 27.1, 5.4), 3.6, 0.7, (0.01, 0.01, 0.01), (1, 0.85, 0.45), size=0.45)
    for k in range(9):
        y = 2 + k * 3
        for sx in (-1, 1):
            spot_light((sx * 3.0, y, 7), (0, y + 0.5, 0.5), 900, (1, 0.95, 0.88), angle=0.35, blend=0.5)
    for k in range(40):
        x = (k % 2 * 2 - 1) * (2.2 + (k * 37 % 30) / 10)
        y = 1 + (k * 53 % 260) / 10
        sphere(0.05, (x, y, 1.1 + (k * 13 % 20) / 10), emission((1, 1, 1), 60))
    cam = lib.camera(32)
    lib.look(cam, (0.0, -6.0, 1.9), (0.0, 6.0, 1.4))
    dof(cam, (0, 0.5, 1.4), 2.4)
    render(out, "runway", cam, {"C": (0, 0.6, 0.5), "mid": (0, 5.0, 0.5), "far": (0, 12.0, 0.5)})


def scene_studio(out):
    """Fotostudio: weiße Hohlkehle, zwei Softboxen, Kamera auf Stativ."""
    new_scene()
    world_gradient((0.05, 0.05, 0.05), (0.05, 0.05, 0.05), 1.0)
    white = mat((0.92, 0.92, 0.93), 0.7, name="cyc")
    box((9, 9, 0.2), (0, 3, -0.1), white)
    box((9, 0.2, 7), (0, 5, 3.5), white)
    box((9, 1.0, 1.0), (0, 4.6, 0.1), white)
    box((20, 20, 0.2), (0, 0, -0.12), mat((0.08, 0.08, 0.09), 0.6))
    for sx in (-1, 1):
        x = sx * 2.6
        cyl(0.03, 2.2, (x, 1.6, 1.1), mat((0.08, 0.08, 0.08), 0.4, 0.8))
        box((1.1, 0.1, 1.5), (x, 1.6, 2.6), emission((1, 1, 1), 6), )
        box((1.25, 0.3, 1.65), (x, 1.68, 2.6), mat((0.05, 0.05, 0.05), 0.5))
        area_light((x, 1.5, 2.6), (0, 2.6, 1.3), 450, 1.3, (1, 0.98, 0.95))
    # Kamera auf Stativ (vorne rechts)
    for a in (0, 2.1, 4.2):
        cyl_between((1.6, -0.4, 1.3), (1.6 + 0.45 * math.cos(a), -0.4 + 0.45 * math.sin(a), 0), 0.02,
                    mat((0.08, 0.08, 0.08), 0.4, 0.8))
    box((0.35, 0.25, 0.25), (1.6, -0.4, 1.45), mat((0.04, 0.04, 0.04), 0.3, 0.5))
    cyl(0.09, 0.25, (1.6, -0.26, 1.45), mat((0.02, 0.02, 0.02), 0.1, 0.8), rot=(math.pi / 2, 0, 0))
    area_light((0, -4, 3), (0, 3, 1.2), 200, 4, (1, 1, 1))
    cam = lib.camera(32)
    lib.look(cam, (0.0, -4.5, 1.5), (0.0, 3.0, 1.25))
    dof(cam, (0, 2.6, 1), 2.8)
    render(out, "studio", cam, {"C": (0, 2.6, 0), "L": (-0.8, 2.6, 0), "R": (0.8, 2.6, 0)})


def scene_hospital(out):
    """Krankenhauszimmer bei Nacht: Bett, Monitor, Infusionsständer, Fenster."""
    new_scene()
    world_gradient((0.02, 0.03, 0.05), (0.02, 0.03, 0.05), 0.4)
    wall = L.grunge((0.45, 0.55, 0.5), dirt=(0.25, 0.3, 0.28), scale=2.0, amount=0.25, name="hw")
    box((10, 8, 0.2), (0, 1, -0.1), L.tiles((0.5, 0.52, 0.5), scale=1.3, name="htiles"))
    box((10, 0.3, 4), (0, 2.8, 2), wall)
    box((0.3, 8, 4), (-3.5, 1, 2), wall)
    box((1.6, 0.05, 1.4), (1.9, 2.64, 2.2), emission((0.12, 0.18, 0.35), 1.2))
    for k in range(2):
        box((1.7, 0.08, 0.06), (1.9, 2.6, 1.5 + k * 1.4), mat((0.8, 0.8, 0.8), 0.4))
    # Bett
    bx, by = -0.4, 1.4
    m_frame = mat((0.75, 0.76, 0.78), 0.3, 0.8)
    box((2.1, 1.0, 0.12), (bx, by, 0.55), m_frame)
    box((2.0, 0.95, 0.18), (bx, by, 0.7), mat((0.92, 0.93, 0.95), 0.8, name="mattress"))
    box((0.5, 0.7, 0.14), (bx - 0.75, by, 0.86), mat((0.95, 0.95, 0.97), 0.8, name="pillow"))
    box((0.06, 1.0, 0.7), (bx - 1.05, by, 0.85), m_frame)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl(0.03, 0.5, (bx + sx * 0.95, by + sy * 0.42, 0.25), m_frame)
    # Monitor + Infusion
    cyl(0.025, 1.6, (bx - 1.5, by + 0.6, 0.8), m_frame)
    box((0.55, 0.12, 0.4), (bx - 1.5, by + 0.6, 1.75), mat((0.05, 0.05, 0.06), 0.4))
    box((0.47, 0.02, 0.32), (bx - 1.5, by + 0.53, 1.75), emission((0.1, 1.0, 0.35), 3.0))
    cyl(0.02, 2.0, (bx + 1.25, by + 0.5, 1.0), m_frame)
    box((0.18, 0.06, 0.28), (bx + 1.25, by + 0.5, 1.9), mat((0.8, 0.9, 1.0), 0.1, alpha=0.6, name="iv"))
    cyl_between((bx + 1.25, by + 0.5, 1.75), (bx + 0.6, by + 0.1, 0.82), 0.006, mat((0.9, 0.9, 0.9), 0.2))
    spot_light((bx, by - 0.5, 3.8), (bx, by, 0.7), 700, (0.85, 0.95, 1.0), angle=0.6, blend=0.7, radius=0.2)
    point_light((bx - 1.5, by + 0.3, 1.75), 30, (0.2, 1.0, 0.4), radius=0.1)
    area_light((0, -4, 3), (0, 2, 1), 60, 4, (0.6, 0.7, 1.0))
    cam = lib.camera(30)
    lib.look(cam, (0.3, -3.8, 1.9), (-0.3, 1.4, 0.75))
    dof(cam, (bx, by, 0.8), 2.4)
    render(out, "hospital", cam, {"bed": (bx + 0.5, by - 0.05, 0.79), "C": (bx + 1.4, by - 1.0, 0)})


SCENES = {"koe": scene_koe, "runway": scene_runway, "studio": scene_studio, "hospital": scene_hospital}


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
