"""3D-Hintergrundplatten (Blender/Cycles) für das 2,5D-Video über Conor McGregor.

  python plates.py <fonts_dir> <outdir> [name ...] [--samples N] [--res WxH] [--anchors]

Nutzt die Bausteine aus anthony_joshua/plates.py (Materialien, Publikum, Licht, render())
und ergänzt den UFC-Käfig (Achteck), eine Dubliner Straße, eine Pressekonferenz und
die Laderampe mit dem Bus. Zelle, Boxring, Schreibtisch und Spotlight werden aus den
Joshua-Platten übernommen (siehe build.sh).
"""
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "anthony_joshua"))
import plates as B  # noqa: E402
from plates import (L, area_light, box, brick, concrete, crowd_mat, cyl, cyl_between, dof, emission,  # noqa: E402
                    lib, mat, new_scene, point_light, render, sign, spot_light, world_gradient)

R_OCT = 4.6                      # Umkreisradius des Achtecks (m)
Z0 = 1.06                        # Bodenhöhe im Käfig


# ------------------------------------------------------------------ Maschendraht
def chainlink(col=(0.05, 0.05, 0.055), scale=13.0, wire=0.36, name="chain"):
    """Rautengitter als Alpha-Maske (lokale x/z-Koordinaten des Paneels)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    out = nt.nodes["Material Output"]
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Metallic"].default_value = 0.6
    b.inputs["Roughness"].default_value = 0.45
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])

    def op(o, a, bb=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = o
        for i, v in enumerate((a, bb)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                nt.links.new(v, n.inputs[i])
        return n.outputs[0]

    masks = []
    for sgn in ("ADD", "SUBTRACT"):
        u = op(sgn, sep.outputs["X"], sep.outputs["Z"])
        f = op("FRACT", op("MULTIPLY", u, scale))
        masks.append(op("GREATER_THAN", op("ABSOLUTE", op("SUBTRACT", f, 0.5)), wire))
    mask = op("MAXIMUM", masks[0], masks[1])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mask, mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(b.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


# ------------------------------------------------------------------ Käfig
def octagon(accent=(0.05, 0.12, 0.5), canvas=(0.19, 0.19, 0.2), pad=(0.03, 0.03, 0.035)):
    rot8 = (0, 0, math.radians(22.5))
    cyl(R_OCT + 0.35, 1.0, (0, 0, 0.5), L.grunge((0.03, 0.03, 0.035), scale=3, amount=0.2, name="octbase"),
        seg=8, rot=rot8)
    cyl(R_OCT, 0.06, (0, 0, Z0 - 0.03), L.grunge(canvas, dirt=tuple(c * 0.6 for c in canvas), scale=1.0, amount=0.3,
                                                  rough=0.8, bump=0.04, name="octcanvas"), seg=8, rot=rot8)
    # Mittelkreis + Ring
    cyl(1.25, 0.01, (0, 0, Z0 + 0.005), mat(accent, 0.7), seg=64)
    cyl(1.05, 0.012, (0, 0, Z0 + 0.006), mat(tuple(min(1, c * 0.5 + 0.02) for c in canvas), 0.7), seg=64)
    for k in range(8):
        a = math.radians(k * 45 + 22.5)
        cyl_between((R_OCT * 0.62 * math.sin(a), R_OCT * 0.62 * math.cos(a), Z0 + 0.004),
                    (R_OCT * 0.62 * math.sin(a + math.radians(45)), R_OCT * 0.62 * math.cos(a + math.radians(45)),
                     Z0 + 0.004), 0.025, mat(accent, 0.6), seg=6)
    m_pad = L.grunge(pad, scale=6, amount=0.25, rough=0.5, name="pad")
    m_chain = chainlink()
    apo = R_OCT * math.cos(math.radians(22.5))
    side = 2 * R_OCT * math.sin(math.radians(22.5))
    for k in range(8):
        th = math.radians(k * 45)
        cx, cy = apo * math.sin(th), apo * math.cos(th)
        box((side, 0.02, 1.75), (cx, cy, Z0 + 0.25 + 0.875), m_chain, rot=(0, 0, -th))
        box((side, 0.18, 0.25), (cx, cy, Z0 + 0.125), m_pad, rot=(0, 0, -th))
        va = math.radians(k * 45 + 22.5)
        vb = math.radians(k * 45 + 67.5)
        pa = (R_OCT * math.sin(va), R_OCT * math.cos(va))
        pb = (R_OCT * math.sin(vb), R_OCT * math.cos(vb))
        cyl_between((pa[0], pa[1], Z0 + 1.98), (pb[0], pb[1], Z0 + 1.98), 0.08, m_pad, seg=10)
        cyl(0.11, 2.0, (pa[0], pa[1], Z0 + 1.0), m_pad, seg=12)
        # farbiger Streifen am Pfosten
        cyl(0.115, 0.25, (pa[0], pa[1], Z0 + 1.55), mat(accent, 0.5), seg=12)


def scene_octagon(out, name, accent=(0.05, 0.12, 0.5), spots=None, rig=(1, 0.95, 0.88), crowd_tint=(1, 1, 1),
                  phones=0.08, world=(0.006, 0.006, 0.01), canvas=(0.19, 0.19, 0.2), fstop=2.0, banner=None,
                  screen_col=(0.15, 0.2, 0.6)):
    new_scene()
    world_gradient(world, world, 1.0)
    box((120, 120, 0.2), (0, 0, -0.1), mat((0.03, 0.03, 0.035), 0.8))
    octagon(accent, canvas)
    cm = crowd_mat(phones=phones, tint=crowd_tint)
    for k in range(4):
        box((40, 0.6, 0.5), (0, 6.0 + k * 0.9, 0.25), cm)
    B.bowl(depth0=9.0, steps=16, step_d=1.1, step_h=0.72, crowd=cm, upper=False)
    box((90, 2, 14), (0, 9 + 16 * 1.1 + 3, 7), mat((0.02, 0.02, 0.025), 0.8))
    box((90, 50, 0.5), (0, 12, 18), mat((0.02, 0.02, 0.025), 0.8))
    if banner:
        B.screen(banner, (0, 11.5, 12.0), w=5.0, h=2.4, col=screen_col)
    B.lights_rig(rig, 700, spots)
    cam = lib.camera(18)
    lib.look(cam, (0.0, -2.75, 2.3), (0, 1.0, 2.55))
    dof(cam, (0, 0.3, 2.0), fstop)
    render(out, name, cam, {"L": (-0.75, 0.25, Z0), "R": (0.75, 0.25, Z0), "C": (0, 0.3, Z0),
                            "ref": (0.05, 1.3, Z0), "Lfar": (-0.62, 0.95, Z0), "Rfar": (0.62, 0.95, Z0),
                            "C2": (0.0, 1.0, Z0), "ref2": (0.05, 2.1, Z0)},
           extra={"outR": (3.6, 0.3, 2.6), "outL": (-3.6, 0.3, 2.6)})


# ------------------------------------------------------------------ Dublin
def scene_dublin(out):
    new_scene()
    world_gradient((0.55, 0.58, 0.62), (0.3, 0.34, 0.42), 0.9)
    box((60, 4, 0.2), (0, -1, -0.1), L.tiles((0.36, 0.36, 0.37), scale=1.2, name="pave"))
    box((60, 8, 0.18), (0, -7, -0.12), L.grunge((0.07, 0.07, 0.08), scale=2, rough=0.3, name="road"))
    box((60, 0.25, 0.14), (0, -3.0, 0.0), concrete((0.45, 0.44, 0.42), "kerb"))
    B.house_row(6.0, -14, 14, 2, (0.34, 0.16, 0.1), 0.15)
    B.house_row(16.0, -30, -1, 4, (0.32, 0.3, 0.3), 0.1)
    # bunte Haustüren
    for x, c in ((-5.1, (0.05, 0.3, 0.12)), (-1.1, (0.7, 0.05, 0.05)), (2.9, (0.05, 0.12, 0.45)),
                 (6.9, (0.85, 0.6, 0.05))):
        box((1.1, 0.12, 2.2), (x, 5.95, 1.1), L.grunge(c, scale=6, amount=0.25, rough=0.4, name="door"))
        cyl(0.4, 0.12, (x, 5.95, 2.2), emission((1, 0.8, 0.5), 0.5), rot=(math.pi / 2, 0, 0), seg=24)
        box((1.5, 0.3, 0.12), (x, 5.8, 0.06), concrete((0.5, 0.5, 0.48), "step"))
    # Pub-Schild
    sign("THE CRUMLIN", (-3.1, 5.8, 3.3), 3.2, 0.5, (0.04, 0.12, 0.06), (1, 0.85, 0.4), size=0.28,
         border=(0.7, 0.55, 0.2))
    m_rail = mat((0.05, 0.06, 0.05), 0.4, 0.6)
    for x in [k * 0.25 for k in range(-40, 41)]:
        cyl(0.012, 1.0, (x, 1.4, 0.5), m_rail, seg=6)
    box((20, 0.04, 0.05), (0, 1.4, 0.95), m_rail)
    cyl(0.06, 5.0, (2.1, 0.9, 2.5), mat((0.08, 0.1, 0.08), 0.4, 0.7))
    box((0.4, 0.2, 0.05), (2.1, 0.7, 4.92), emission((1, 0.7, 0.35), 15))
    point_light((2.1, 0.6, 4.8), 300, (1, 0.65, 0.35), radius=0.15)
    lib.sun((math.radians(55), 0, math.radians(-30)), 1.4, (0.85, 0.88, 1.0), angle=0.4)
    area_light((0, -8, 4), (0, 1, 1.3), 300, 6, (0.75, 0.8, 1.0))
    cam = lib.camera(30)
    lib.look(cam, (0.2, -7.2, 1.35), (0.1, 1.0, 2.0))
    dof(cam, (0, 0, 1), 2.8)
    render(out, "dublin", cam, {"L": (-0.85, -0.2, 0), "R": (0.75, -0.2, 0), "C": (0, -0.2, 0)})


# ------------------------------------------------------------------ Pressekonferenz
def scene_presser(out):
    new_scene()
    world_gradient((0.01, 0.01, 0.015), (0.01, 0.01, 0.015), 1.0)
    box((60, 30, 0.2), (0, 5, -0.1), mat((0.03, 0.03, 0.035), 0.8))
    box((12, 4, 0.5), (0, 1.0, 0.25), L.grunge((0.06, 0.06, 0.07), scale=3, amount=0.2, rough=0.4, name="stage"))
    # Rückwand: Kacheln mit Schriftzug
    wall = L.grunge((0.05, 0.06, 0.12), scale=1.5, amount=0.2, name="pwall")
    box((14, 0.3, 6), (0, 3.1, 3), wall)
    for i in range(-3, 4):
        for j in range(3):
            sign("FIGHT WEEK", (i * 1.9, 2.93, 1.3 + j * 0.95), 1.6, 0.5, (0.06, 0.07, 0.14), (0.85, 0.87, 0.95),
                 size=0.17)
    sign("PRESSEKONFERENZ", (0, 2.9, 4.4), 5.0, 0.7, (0.6, 0.04, 0.05), (1, 1, 1), size=0.4)
    # Tisch mit Mikros
    box((5.0, 0.8, 0.06), (0, 2.3, 1.25), mat((0.05, 0.05, 0.05), 0.5))
    box((5.0, 0.05, 0.75), (0, 1.9, 0.88), L.grunge((0.05, 0.05, 0.1), scale=4, name="cloth"))
    for x in (-1.8, -0.6, 0.6, 1.8):
        cyl_between((x, 2.2, 1.28), (x, 2.0, 1.5), 0.012, mat((0.1, 0.1, 0.1), 0.4, 0.8))
        cyl(0.03, 0.1, (x, 2.0, 1.53), mat((0.15, 0.15, 0.15), 0.4))
    spot_light((-2.5, -4, 6), (0, 1.0, 1.4), 2500, (1, 0.95, 0.88), angle=0.6, blend=0.5)
    spot_light((2.5, -4, 6), (0, 1.0, 1.4), 2000, (0.9, 0.95, 1.0), angle=0.6, blend=0.5)
    area_light((0, 0, 6), (0, 1, 0), 200, 6, (1, 0.95, 0.9))
    cam = lib.camera(26)
    lib.look(cam, (0, -5.2, 1.7), (0, 1.0, 1.6))
    dof(cam, (0, 0.6, 1.2), 2.4)
    render(out, "presser", cam, {"L": (-0.62, 0.5, 0.5), "R": (0.62, 0.5, 0.5), "C": (0, 0.5, 0.5)})


# ------------------------------------------------------------------ Laderampe mit Bus
def scene_bus(out):
    new_scene()
    world_gradient((0.01, 0.01, 0.012), (0.01, 0.01, 0.012), 1.0)
    box((60, 30, 0.2), (0, 5, -0.1), L.grunge((0.18, 0.18, 0.19), scale=1.2, rough=0.35, amount=0.5, name="gfloor"))
    box((60, 30, 0.2), (0, 5, 5.2), concrete((0.12, 0.12, 0.12), "gceil"))
    box((60, 0.3, 5.3), (0, 8.0, 2.6), concrete((0.28, 0.27, 0.25), "gwall", amount=0.6))
    for x in (-6, 6):
        box((0.6, 0.6, 5.2), (x, 1.2, 2.6), stripes(x))
    for x in (-6, -2, 2, 6):
        box((1.6, 0.12, 0.06), (x, 1.5, 5.05), emission((0.9, 1.0, 0.95), 12))
        point_light((x, 1.5, 4.8), 250, (0.85, 1.0, 0.95), radius=0.3)
    # Bus (seitlich), Fensterreihe
    body = L.grunge((0.78, 0.78, 0.8), scale=4, rough=0.3, amount=0.2, bump=0.02, name="busbody")
    bx, by = 0.8, 4.6
    box((12, 2.5, 2.9), (bx, by, 1.85), body, bevel=0.1)
    box((12.02, 2.52, 0.35), (bx, by, 0.75), mat((0.1, 0.1, 0.12), 0.5))
    glass = mat((0.02, 0.03, 0.05), 0.05, 0.5)
    for k in range(6):
        box((1.6, 0.05, 0.9), (bx - 4.8 + k * 1.9, by - 1.26, 2.35), glass)
    box((12.02, 2.52, 0.12), (bx, by, 1.55), mat((0.6, 0.05, 0.05), 0.4))
    for wx in (-3.8, 4.0):
        cyl(0.55, 0.3, (bx + wx, by - 1.2, 0.55), mat((0.03, 0.03, 0.03), 0.6), rot=(math.pi / 2, 0, 0))
    area_light((0, -6, 3), (0, 1, 1.2), 120, 5, (0.85, 0.9, 1.0))
    cam = lib.camera(26)
    lib.look(cam, (0, -6.5, 1.6), (0, 1.5, 1.7))
    dof(cam, (0, 0, 1), 2.6)
    render(out, "bus", cam, {"mc": (-1.1, 0.2, 0), "C": (0, 0.2, 0), "R": (1.0, 0.2, 0)},
           extra={"win": (bx - 0.05, by - 1.3, 2.35)})


def stripes(_x):
    return B.stripes(scale=4)


SCENES = {
    "dublin": scene_dublin,
    "presser": scene_presser,
    "bus": scene_bus,
    "oct_blue": lambda o: scene_octagon(o, "oct_blue", accent=(0.05, 0.15, 0.6),
                                        spots=[(0.3, 0.5, 1.0), (1, 0.95, 0.85), (0.3, 0.5, 1.0)],
                                        banner="LAS VEGAS", screen_col=(0.08, 0.15, 0.55)),
    "oct_red": lambda o: scene_octagon(o, "oct_red", accent=(0.6, 0.04, 0.04), world=(0.012, 0.004, 0.004),
                                       spots=[(1, 0.25, 0.15), (1, 0.9, 0.8), (1, 0.25, 0.15)],
                                       crowd_tint=(1.2, 0.9, 0.85), banner="LAS VEGAS", screen_col=(0.55, 0.05, 0.03)),
    "oct_green": lambda o: scene_octagon(o, "oct_green", accent=(0.04, 0.35, 0.12),
                                         spots=[(0.3, 1.0, 0.45), (1, 0.95, 0.85), (1, 0.85, 0.3)],
                                         banner="LAS VEGAS", screen_col=(0.05, 0.4, 0.12)),
    "oct_gold": lambda o: scene_octagon(o, "oct_gold", accent=(0.75, 0.5, 0.05), phones=0.14,
                                        spots=[(1, 0.8, 0.35), (1, 0.95, 0.85), (1, 0.8, 0.35), (1, 0.95, 0.85)],
                                        rig=(1, 0.92, 0.8), banner="COMEBACK", screen_col=(0.55, 0.35, 0.03)),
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
