"""3D-Platten für „UFC Roulette – Carlos Prates“ (Blender/Cycles).

  python plates.py <fonts_dir> <outdir> [name ...] [--samples N] [--res WxH] [--anchors]

Neu: Straße in Taubaté (bunte Häuser am Hang, Abendsonne), Muay-Thai-Camp in Thailand (offenes Dach,
Sandsäcke, Palmen) und die Oktagons Las Vegas (Contender Series) und Perth. Zelle, Spotlight, Gym,
Nachtstraße, Pressekonferenz und New York kommen aus früheren Videos (siehe build.sh).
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
    return L.grunge(c, dirt=(c[0] * 0.7, c[1] * 0.7, c[2] * 0.7), scale=2.5, amount=0.25, name=name)


def palm(x, y, h, k):
    trunk = L.grunge((0.45, 0.33, 0.22), scale=6, amount=0.5, name=f"trunk{k}")
    for i in range(6):
        cyl(0.16 - i * 0.012, h / 6 + 0.05, (x + math.sin(i * 0.5) * 0.08 * i, y, h / 12 + i * h / 6), trunk)
    top = (x + math.sin(2.5) * 0.4, y, h)
    leaf = painted((0.15, 0.5, 0.18), f"leaf{k}")
    for a in range(7):
        ang = a * 2 * math.pi / 7
        box((1.9, 0.35, 0.06), (top[0] + math.cos(ang) * 0.85, top[1] + math.sin(ang) * 0.85, top[2] - 0.25),
            leaf, rot=(0, math.radians(22), ang))


def scene_taubate(out):
    """Straße in Taubaté am Abend: bunte, gestapelte Häuser am Hang, Stromleitungen, Kopfsteinpflaster."""
    new_scene()
    lib.world_gradient((1.0, 0.62, 0.35), (0.25, 0.4, 0.75), 0.65, mid=(0.85, 0.6, 0.55))
    box((80, 40, 0.2), (0, 5, -0.1), L.grunge((0.5, 0.42, 0.36), scale=3, amount=0.5, name="pflaster"))
    cols = [(0.95, 0.55, 0.2), (0.2, 0.6, 0.55), (0.95, 0.85, 0.3), (0.35, 0.5, 0.85), (0.9, 0.4, 0.45),
            (0.55, 0.75, 0.35), (0.92, 0.9, 0.85)]
    k = 0
    for row, (yy, z0, sc) in enumerate(((7.0, 0.0, 0.85), (11.0, 2.4, 0.9), (15.0, 4.6, 0.9), (19.0, 6.8, 0.9))):
        x = -14 + row * 0.9
        while x < 14:
            w = (2.6 + (k % 3) * 0.7) * sc
            h = (2.5 + (k % 2) * 1.0) * sc if row == 0 else (2.6 + (k % 2) * 2.0) * sc
            box((w, 3.5, h), (x + w / 2, yy, z0 + h / 2), painted(cols[(k * 3 + row) % len(cols)], f"h{k}"))
            for wx in (x + w * 0.3, x + w * 0.7):
                for lv in range(int(h // 2.4)):
                    win = emission((1.0, 0.75, 0.4), 0.6) if (k + lv) % 3 == 0 else mat((0.06, 0.06, 0.07), 0.4)
                    box((0.55, 0.1, 0.7), (wx, yy - 1.78, z0 + 1.3 + lv * 2.4), win)
            box((w + 0.2, 3.7, 0.12), (x + w / 2, yy, z0 + h + 0.05), mat((0.55, 0.5, 0.45), 0.8))
            if row == 0 and k % 4 == 1:
                box((0.9, 0.1, 1.9), (x + w / 2, yy - 1.78, 0.95), painted((0.35, 0.2, 0.12), f"door{k}"))
            x += w + 0.08
            k += 1
        # Hang zwischen den Reihen
        box((40, 4.5, z0 + 0.1), (0, yy + 2.25, (z0 + 0.1) / 2), L.grunge((0.45, 0.35, 0.25), scale=3, name=f"hang{row}"))
    # Strommasten + Leitungen
    pole = mat((0.25, 0.22, 0.2), 0.7)
    for px in (-5.0, 3.5):
        cyl(0.08, 6.5, (px, 4.6, 3.25), pole)
        box((1.4, 0.08, 0.08), (px, 4.6, 6.2), pole)
    for dz in (6.15, 5.85):
        for dx in (-0.6, 0.6):
            B.cyl_between((-5.0 + dx, 4.6, dz), (3.5 + dx, 4.6, dz - 0.25), 0.012, mat((0.05, 0.05, 0.05), 0.5))
    sign("TAUBATÉ", (-1.2, 5.15, 2.5), 2.2, 0.55, (0.05, 0.45, 0.2), (1, 0.9, 0.2), size=0.34)
    # Mauer mit Graffiti-Farben vorne rechts
    box((3.0, 0.3, 1.1), (4.6, 4.9, 0.55), painted((0.85, 0.85, 0.8), "mauer"))
    for i, c in enumerate(((0.9, 0.2, 0.3), (0.2, 0.5, 0.95), (0.95, 0.8, 0.1))):
        box((0.7, 0.05, 0.5), (3.6 + i * 0.95, 4.73, 0.55), mat(c, 0.6))
    lib.sun((math.radians(72), 0, math.radians(-40)), 2.2, (1.0, 0.7, 0.45), angle=0.08)
    area_light((0, -6, 3), (0, 2, 1), 220, 6, (0.85, 0.8, 1.0))
    cam = lib.camera(28)
    lib.look(cam, (0.0, -5.0, 1.5), (0.0, 3.0, 2.1))
    dof(cam, (0, 0, 1), 3.2)
    render(out, "taubate", cam, {"C": (0, 0, 0), "L": (-0.8, 0, 0), "R": (0.8, 0, 0)})


def scene_thai(out):
    """Muay-Thai-Camp in Thailand: offenes Wellblechdach, Holzboden, Sandsäcke, Palmen, Sonnenuntergang."""
    new_scene()
    lib.world_gradient((1.0, 0.55, 0.25), (0.25, 0.3, 0.7), 0.75, mid=(0.95, 0.5, 0.5))
    box((80, 40, 0.2), (0, 5, -0.1), L.grunge((0.6, 0.5, 0.32), scale=2, amount=0.5, name="sand"))
    box((12, 6.5, 0.18), (0, 2.6, 0.02), L.grunge((0.55, 0.35, 0.18), scale=7, amount=0.45, name="planken"))
    post = L.grunge((0.4, 0.27, 0.15), scale=6, amount=0.5, name="pfosten")
    for px in (-5.6, -2.7, 2.7, 5.6):
        for py in (3.2, 5.9):
            box((0.22, 0.22, 4.3), (px, py, 2.15), post)
    roof = L.grunge((0.55, 0.55, 0.58), scale=3, amount=0.5, rough=0.4, name="wellblech")
    box((12.6, 3.2, 0.08), (0, 4.6, 4.4), roof, rot=(math.radians(-6), 0, 0))
    for rx in range(-6, 7):
        box((0.04, 3.2, 0.06), (rx, 4.6, 4.45), mat((0.4, 0.4, 0.42), 0.4, 0.5), rot=(math.radians(-6), 0, 0))
    # Sandsäcke an Ketten
    for i, (bx, by) in enumerate(((-2.1, 3.6), (-1.0, 4.8), (1.3, 4.6), (2.3, 3.4))):
        col = ((0.75, 0.1, 0.08), (0.1, 0.12, 0.35), (0.75, 0.1, 0.08), (0.1, 0.1, 0.1))[i]
        cyl(0.3, 1.4, (bx, by, 1.6), L.grunge(col, scale=4, amount=0.3, rough=0.5, name=f"sack{i}"))
        cyl(0.015, 2.0, (bx, by, 3.3), mat((0.6, 0.6, 0.62), 0.3, 0.8))
    # Banner hinten
    sign("MUAY THAI", (0, 5.5, 3.7), 3.4, 0.6, (0.75, 0.08, 0.08), (1, 0.85, 0.2), size=0.36)
    for k, (x, y, h) in enumerate(((-3.0, 9, 7.6), (-1.0, 13, 9.0), (2.0, 10, 8.0), (3.6, 14, 9.6), (0.6, 17, 10.4))):
        palm(x, y, h, k)
    lib.sun((math.radians(80), 0, math.radians(25)), 2.6, (1.0, 0.6, 0.3), angle=0.06)
    area_light((0, -6, 3), (0, 2, 1), 240, 6, (1.0, 0.85, 0.8))
    area_light((0, 2.5, 3.4), (0, 2.5, 0), 120, 4, (1.0, 0.8, 0.6))
    cam = lib.camera(28)
    lib.look(cam, (0.0, -5.0, 1.5), (0.0, 3.0, 1.9))
    dof(cam, (0, 0, 1), 3.2)
    render(out, "thai", cam, {"C": (0, 0, 0), "L": (-0.8, 0, 0), "R": (0.8, 0, 0)})


def scene_gym_br(out):
    """Gym aus dem Joshua-Video mit eigenen Schildern (Vale Top Team, Muay Thai)."""
    sign0, render0 = B.sign, B.render
    names = {"FINCHLEY ABC": "VALE TOP TEAM", "BOXING": "MUAY THAI"}
    B.sign = lambda body, *a, **k: sign0(names.get(body, body), *a, **k)
    B.render = lambda o, name, *a, **k: render0(o, "gym_br", *a, **k)
    try:
        B.scene_gym(out)
    finally:
        B.sign, B.render = sign0, render0


def oct_(name, banner, accent, spots, screen, phones=0.3, world=(0.006, 0.006, 0.01), tint=(1, 1, 1),
         rig=(1, 0.95, 0.88)):
    return lambda o: MP.scene_octagon(o, name, accent=accent, spots=spots, phones=phones, world=world,
                                      crowd_tint=tint, rig=rig, banner=banner, screen_col=screen)


W_ = (1, 0.95, 0.85)
SCENES = {
    "taubate": scene_taubate,
    "thai": scene_thai,
    "gym_br": scene_gym_br,
    "oct_dwcs": oct_("oct_dwcs", "LAS VEGAS", (0.75, 0.5, 0.05), [(1, 0.8, 0.35), W_, (1, 0.8, 0.35), W_],
                     (0.55, 0.35, 0.03), 0.15, rig=(1, 0.92, 0.8)),
    "oct_perth": oct_("oct_perth", "PERTH", (0.04, 0.35, 0.12), [(0.3, 1.0, 0.45), W_, (1, 0.85, 0.3), W_],
                      (0.05, 0.35, 0.15), 0.4),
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
