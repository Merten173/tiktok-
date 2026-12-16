"""3D-Platten für „UFC Roulette – Khabib“ (Blender/Cycles).

  python plates.py <fonts_dir> <outdir> [name ...] [--samples N] [--res WxH] [--anchors]

Neu: verschneites Bergdorf in Dagestan, Trauerzimmer mit leerem Stuhl und ein leerer
Käfig ohne Publikum (UFC 254, Abu Dhabi 2020). Alles andere kommt aus den Platten
der Joshua- und McGregor-Videos (siehe build.sh).
"""
import importlib.util
import math
import os
import random
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("mcplates", os.path.join(HERE, "..", "conor_mcgregor", "plates.py"))
MP = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(MP)
B = MP.B
from plates import (L, area_light, box, concrete, cyl, cyl_between, dof, emission, lib, mat,  # noqa: E402
                    new_scene, point_light, render, sphere, spot_light, world_gradient)

RR = random.Random(11)


def stone(c=(0.42, 0.4, 0.37), name="stone"):
    return L.grunge(c, dirt=(c[0] * 0.45, c[1] * 0.45, c[2] * 0.45), scale=4.0, amount=0.55, bump=0.35, name=name)


def snow(name="snow"):
    return L.grunge((0.82, 0.85, 0.9), dirt=(0.6, 0.64, 0.72), scale=1.5, amount=0.25, rough=0.7, bump=0.1, name=name)


def house(x, y, w, d, h, roof=True):
    box((w, d, h), (x, y, h / 2), stone())
    if roof:
        box((w + 0.5, d + 0.5, 0.25), (x, y, h + 0.12), L.grunge((0.25, 0.18, 0.12), scale=3, name="roof"))
        box((w + 0.45, d + 0.45, 0.12), (x, y, h + 0.3), snow())
    m_win = mat((0.04, 0.05, 0.07), 0.15, 0.3)
    lit = emission((1.0, 0.7, 0.35), 3.0)
    for k in range(max(1, int(w // 1.6))):
        wx = x - w / 2 + 0.9 + k * 1.6
        if wx > x + w / 2 - 0.5:
            break
        box((0.6, 0.1, 0.7), (wx, y - d / 2 - 0.03, h * 0.55), lit if RR.random() < 0.5 else m_win)
        box((0.75, 0.12, 0.08), (wx, y - d / 2 - 0.05, h * 0.55 - 0.4), snow())


def scene_dagestan(out):
    new_scene()
    world_gradient((0.55, 0.6, 0.7), (0.22, 0.27, 0.38), 1.0, mid=(0.5, 0.52, 0.6))
    box((80, 60, 0.2), (0, 20, -0.1), snow("ground"))
    # Pfad (festgetretener Schnee)
    box((2.2, 30, 0.02), (0.2, 10, 0.01), L.grunge((0.55, 0.55, 0.58), scale=2, amount=0.4, name="path"))
    # Häuser am Hang
    for x, y, w, h in ((-4.2, 6.5, 3.4, 2.8), (3.6, 7.5, 3.0, 2.5), (-1.2, 11, 3.8, 3.2), (5.5, 13, 3.2, 3.0),
                       (-6.5, 14, 3.0, 3.4), (1.5, 17, 3.6, 3.6), (-3.5, 20, 3.2, 3.8)):
        house(x, y, w, 2.6, h)
        box((w, 2.6, 0.4), (x, y, 0.2), stone((0.3, 0.29, 0.27), "base"))
    # Holzzaun, Brennholz
    wood = L.grunge((0.3, 0.2, 0.12), scale=6, amount=0.35, name="wood")
    for k in range(-14, 15):
        cyl(0.04, 1.1, (k * 0.35, 2.8, 0.55), wood, seg=6)
    for z in (0.45, 0.85):
        box((10, 0.05, 0.07), (0, 2.8, z), wood)
    for k in range(5):
        for j in range(3 - k // 2):
            cyl(0.1, 1.0, (-3.2 + j * 0.21 + (k % 2) * 0.1, 4.2, 0.1 + k * 0.19), wood, rot=(0, math.pi / 2, 0), seg=8)
    # Berge
    for x, y, r, hh in ((-30, 70, 22, 28), (-5, 85, 26, 36), (25, 75, 22, 30), (50, 90, 30, 34), (-55, 90, 28, 32)):
        bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=r, depth=hh, location=(x, y, hh / 2 - 2))
        ob = bpy.context.object
        ob.data.materials.append(L.grunge((0.6, 0.64, 0.72), dirt=(0.25, 0.27, 0.32), scale=0.15, amount=0.5,
                                          bump=0.3, name="mtn"))
    # Nebel (Volumen)
    sc = bpy.context.scene
    vol = bpy.data.materials.new("fog")
    vol.use_nodes = True
    nt = vol.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Density"].default_value = 0.005
    pv.inputs["Color"].default_value = (0.8, 0.85, 0.95, 1)
    nt.links.new(pv.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
    box((120, 120, 30), (0, 50, 14), vol)
    sc.cycles.volume_bounces = 0
    lib.sun((math.radians(60), 0, math.radians(-25)), 1.8, (1.0, 0.85, 0.7), angle=0.2)
    area_light((0, -8, 4), (0, 1, 1.3), 300, 6, (0.75, 0.8, 1.0))
    cam = lib.camera(30)
    lib.look(cam, (0.3, -7.0, 1.5), (0.1, 1.0, 2.1))
    dof(cam, (0, 0, 1), 3.0)
    render(out, "dagestan", cam, {"L": (-0.85, -0.2, 0), "R": (0.75, -0.2, 0), "C": (0, -0.2, 0),
                                  "farL": (-2.2, 0.8, 0), "farR": (2.4, 0.8, 0)})


def scene_memorial(out):
    new_scene()
    world_gradient((0.01, 0.01, 0.012), (0.01, 0.01, 0.012), 1.0)
    wall = L.chipped((0.32, 0.3, 0.27), (0.2, 0.18, 0.16), scale=2.0, name="mw")
    box((10, 6, 0.2), (0, 1, -0.1), L.grunge((0.25, 0.17, 0.1), scale=5, amount=0.35, name="mfloor"))
    box((10, 0.3, 4), (0, 2.6, 2), wall)
    # Teppich
    box((2.6, 1.8, 0.02), (0, 1.1, 0.01), L.grunge((0.45, 0.06, 0.05), scale=8, amount=0.4, name="rug"))
    # Fenster mit Regen-Licht
    box((1.4, 0.05, 1.6), (1.6, 2.44, 2.1), emission((0.55, 0.62, 0.75), 1.5))
    for k in range(3):
        box((1.5, 0.08, 0.06), (1.6, 2.4, 1.3 + k * 0.8), mat((0.1, 0.08, 0.06), 0.6))
    # leerer Stuhl
    wood = L.grunge((0.3, 0.18, 0.09), scale=6, amount=0.3, name="cwood")
    cx, cy = -0.2, 1.3
    box((0.55, 0.5, 0.06), (cx, cy, 0.5), wood)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box((0.05, 0.05, 0.5), (cx + sx * 0.24, cy + sy * 0.21, 0.25), wood)
        box((0.05, 0.05, 0.6), (cx + sx * 0.24, cy + 0.22, 0.85), wood)
    box((0.55, 0.04, 0.2), (cx, cy + 0.22, 1.05), wood)
    spot_light((cx, cy - 0.6, 4.0), (cx, cy, 0.4), 900, (1, 0.9, 0.75), angle=0.4, blend=0.6, radius=0.1)
    area_light((1.6, 0.5, 2.1), (cx, cy, 0.8), 40, 1.4, (0.6, 0.7, 0.9))
    cam = lib.camera(30)
    lib.look(cam, (0, -3.6, 1.4), (-0.1, 1.3, 0.8))
    dof(cam, (cx, cy, 0.6), 2.0)
    render(out, "memorial", cam, {"chair": (cx, cy - 0.05, 0.53), "C": (cx + 0.9, cy - 0.4, 0)})


def scene_oct_empty(out):
    """Leere Halle (Abu Dhabi 2020, ohne Publikum)."""
    new_scene()
    world_gradient((0.004, 0.004, 0.006), (0.004, 0.004, 0.006), 1.0)
    box((120, 120, 0.2), (0, 0, -0.1), mat((0.03, 0.03, 0.035), 0.8))
    MP.octagon(accent=(0.7, 0.5, 0.08))
    seats = L.grunge((0.08, 0.08, 0.1), scale=8, amount=0.3, name="seats")
    B.bowl(depth0=9.0, steps=14, step_d=1.1, step_h=0.72, crowd=seats, upper=False)
    box((90, 2, 14), (0, 9 + 14 * 1.1 + 3, 7), mat((0.02, 0.02, 0.025), 0.8))
    B.screen("ABU DHABI", (0, 11.5, 12.0), w=5.0, h=2.4, col=(0.45, 0.3, 0.05))
    B.lights_rig((1, 0.93, 0.82), 600, [(1, 0.85, 0.5), (1, 0.95, 0.85), (1, 0.85, 0.5)])
    cam = lib.camera(18)
    lib.look(cam, (0.0, -2.75, 2.3), (0, 1.0, 2.55))
    dof(cam, (0, 0.3, 2.0), 2.0)
    z0 = MP.Z0
    render(out, "oct_empty", cam, {"L": (-0.75, 0.25, z0), "R": (0.75, 0.25, z0), "C": (0, 0.3, z0),
                                   "ref": (0.05, 1.3, z0), "Lfar": (-0.62, 0.95, z0), "Rfar": (0.62, 0.95, z0),
                                   "C2": (0.0, 1.0, z0), "ref2": (0.05, 2.1, z0)},
           extra={"outR": (3.6, 0.3, 2.6), "outL": (-3.6, 0.3, 2.6)})


SCENES = {"dagestan": scene_dagestan, "memorial": scene_memorial, "oct_empty": scene_oct_empty}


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
        RR.seed(11)
        SCENES[n](out)
        print("PLATTE", n, flush=True)


if __name__ == "__main__":
    main()
