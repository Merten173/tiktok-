"""3D-Stadt für „The Billboard“ (Blockfiguren-Stil, eigenes Design, Tageslicht).

Sets in EINER Szene:
  Marktplatz mit Werbetafel bei (0,0); Haus mit Außentreppe östlich der Tafel, Bäckerei im Westen.
  Wohnstraße (Maple Street) bei x=200.
bb_shots.py setzt pro Frame Kamera, Figuren, Tafel-Bild.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "leuchtturm"))
import lt_world as WD  # noqa: E402
import rbx  # noqa: E402
import bb_tex  # noqa: E402

L = WD.L
W = WD.W
R = random.Random(21)

BILL = Vector((0, 17.0, 16.75))      # Mitte der Tafel-Vorderseite
BILL_W, BILL_H = 14.0, 7.0
ROOF_Z = 12.8                       # Dach des Treppenhauses
MAPLE = Vector((200, 0, 0))


def pm(name, kind, c1, c2, scale=1.0, rough=0.6, mortar=None, bump=0.25):
    return rbx.pattern_mat(name, kind, c1, c2, scale, rough, mortar, bump)


def P(color, rough=0.5):
    return L.mat(color, rough)


def image_plane(path, size, loc, rot, parent, name, emit=0.0, rough=0.6):
    """Fläche mit Bild, Vorderseite zeigt nach -Y (vor Rotation). Gibt (Objekt, Image-Node) zurück."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    tex.interpolation = "Cubic"
    nt.links.new(tex.outputs[0], b.inputs["Base Color"])
    if emit:
        nt.links.new(tex.outputs[0], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
    bpy.ops.mesh.primitive_plane_add(size=1)
    ob = bpy.context.object
    ob.name = name
    for c in ob.users_collection:
        c.objects.unlink(ob)
    L.link(ob, parent)
    ob.scale = (size[0], size[1], 1)
    ob.location = loc
    ob.rotation_euler = rot
    ob.data.materials.append(m)
    return ob, tex, b


# ------------------------------------------------------------------ Bauteile
def window(loc, w, h, parent, rot=0.0, frame=(0.95, 0.95, 0.93), lit=False):
    g = L.empty("win", loc, parent)
    g.rotation_euler = (0, 0, rot)
    fm = P(frame, 0.45)
    L.box((w + 0.2, 0.14, h + 0.2), (0, 0.0, 0), fm, g, bevel=0.03)
    gm = W["glass_lit"] if lit else W["glass"]
    L.box((w, 0.16, h), (0, -0.01, 0), gm, g)
    L.box((0.08, 0.2, h), (0, -0.02, 0), fm, g)
    L.box((w, 0.2, 0.08), (0, -0.02, 0), fm, g)
    L.box((w + 0.35, 0.3, 0.1), (0, -0.12, -h / 2 - 0.12), fm, g, bevel=0.02)
    return g


def building(x, y, w, d, floors, wall, facing, parent, kind="brick", trim=(0.95, 0.95, 0.92),
             shop=None, awning=None, name="bld", lit_ratio=0.0, side_windows=True):
    """facing = Drehung (rad) der Vorderseite; 0 = Vorderseite zeigt nach -Y."""
    b = L.empty(name, (x, y, 0), parent)
    b.rotation_euler = (0, 0, facing)
    fh = 3.2
    H = floors * fh
    c2 = [v * 0.86 for v in wall]
    key = (kind, tuple(round(v, 3) for v in wall))
    if key not in W["wallcache"]:
        if kind == "brick":
            W["wallcache"][key] = pm(f"bw{len(W['wallcache'])}", "brick", wall, c2, 2.2, 0.75,
                                     mortar=[v * 0.62 + 0.25 for v in wall], bump=0.2)
        elif kind == "planks":
            W["wallcache"][key] = pm(f"bw{len(W['wallcache'])}", "planks", wall, c2, 2.4, 0.7)
        else:
            W["wallcache"][key] = P(wall, 0.7)
    wm = W["wallcache"][key]
    wall_ob = L.box((w, d, H), (0, 0, H / 2), wm, b, bevel=0.05)
    W.setdefault("walls", {})[name] = wall_ob
    tm = P(trim, 0.5)
    L.box((w + 0.4, d + 0.4, 0.45), (0, 0, H + 0.2), tm, b, bevel=0.05)          # Dachkante
    L.box((w + 0.12, d + 0.12, 0.3), (0, 0, fh * 1.0 + 0.0), tm, b, bevel=0.03)  # Gesims EG
    rr = random.Random(hash(name) & 0xffff)
    nx = max(1, int(w / 3.0))
    for f in range(1 if shop else 0, floors):
        z = f * fh + 1.75
        for i in range(nx):
            xx = -w / 2 + (i + 0.5) * w / nx
            window((xx, -d / 2 - 0.02, z), 1.3, 1.6, b, lit=rr.random() < lit_ratio)
        if side_windows:
            ny = max(1, int(d / 3.4))
            for i in range(ny):
                yy = -d / 2 + (i + 0.5) * d / ny
                for sx in (-1, 1):
                    window((sx * (w / 2 + 0.02), yy, z), 1.2, 1.5, b, rot=sx * math.pi / 2)
    if shop:
        shop(b, w, d)
    if awning:
        aw = L.empty("awn", (0, -d / 2 - 0.9, fh - 0.25), b)
        stripes = int(w / 0.8)
        for i in range(stripes):
            m = P(awning if i % 2 == 0 else (0.98, 0.98, 0.96), 0.6)
            L.box((w / stripes + 0.01, 1.9, 0.08), (-w / 2 + (i + 0.5) * w / stripes, 0, 0), m, aw,
                  rot=(-0.32, 0, 0))
        for i in range(stripes):
            m = P(awning if i % 2 == 0 else (0.98, 0.98, 0.96), 0.6)
            L.box((w / stripes + 0.01, 0.06, 0.35), (-w / 2 + (i + 0.5) * w / stripes, -0.92, -0.45), m, aw)
    return b


def plain_door(parent, loc, color, rot=0.0, w=1.3, h=2.4):
    fr = L.empty("doorfr", loc, parent)
    fr.rotation_euler = (0, 0, rot)
    L.box((w + 0.3, 0.2, h + 0.2), (0, 0.04, h / 2 + 0.05), P((0.95, 0.95, 0.92), 0.5), fr, bevel=0.03)
    L.box((w, 0.4, h), (0, 0.12, h / 2), W["dark_in"], fr)
    hinge = L.empty("hinge", (-w / 2, -0.06, 0), fr)
    dm = P(color, 0.45)
    L.box((w, 0.1, h), (w / 2, 0, h / 2), dm, hinge, bevel=0.03)
    L.box((w * 0.7, 0.04, h * 0.3), (w / 2, -0.06, h * 0.7), P([c * 0.8 for c in color], 0.45), hinge, bevel=0.02)
    L.sphere(0.07, (w - 0.18, -0.1, h * 0.48), P((0.95, 0.8, 0.3), 0.25), hinge, seg=10, rings=6)
    return hinge


def tree(x, y, parent, s=1.0, col=(0.25, 0.68, 0.2)):
    t = L.empty("tree", (x, y, 0), parent)
    t.scale = (s, s, s)
    L.box((0.45, 0.45, 2.4), (0, 0, 1.2), W["wood"], t, bevel=0.05)
    lm = P(col, 0.7)
    lm2 = P([c * 0.8 for c in col], 0.7)
    for (dx, dy, dz, r) in ((0, 0, 3.4, 1.5), (0.7, 0.3, 2.9, 1.0), (-0.7, -0.2, 3.0, 1.05), (0.1, 0.1, 4.3, 1.0)):
        L.box((r * 1.6, r * 1.6, r * 1.4), (dx, dy, dz), lm if dz > 3 else lm2, t,
              rot=(0, 0, R.uniform(0, 1)), bevel=0.18)
    return t


def car(x, y, rot, color, parent):
    c = L.empty("car", (x, y, 0), parent)
    c.rotation_euler = (0, 0, rot)
    m = P(color, 0.25)
    L.box((1.9, 4.0, 0.9), (0, 0, 0.75), m, c, bevel=0.15)
    L.box((1.7, 2.1, 0.75), (0, 0.2, 1.5), m, c, bevel=0.14)
    gl = W["glass"]
    L.box((1.72, 1.9, 0.5), (0, 0.2, 1.52), gl, c, bevel=0.05)
    blk = P((0.06, 0.06, 0.07), 0.6)
    for sx in (-1, 1):
        for sy in (-1.25, 1.25):
            L.cyl(0.38, 0.3, (sx * 0.9, sy, 0.38), blk, c, rot=(0, math.pi / 2, 0), seg=16)
            L.cyl(0.18, 0.32, (sx * 0.9, sy, 0.38), P((0.8, 0.8, 0.82), 0.3), c, rot=(0, math.pi / 2, 0), seg=12)
    for sx in (-0.6, 0.6):
        L.box((0.4, 0.05, 0.2), (sx, -2.0, 0.85), P((1, 0.95, 0.7), 0.3), c)
        L.box((0.4, 0.05, 0.18), (sx, 2.0, 0.85), P((0.9, 0.1, 0.1), 0.3), c)
    return c


def lamppost(x, y, parent):
    p = L.empty("lamp", (x, y, 0), parent)
    dark = P((0.12, 0.14, 0.16), 0.35)
    L.cyl(0.13, 4.0, (0, 0, 2.0), dark, p, seg=10)
    L.box((0.42, 0.42, 0.55), (0, 0, 4.25), P((1.0, 0.95, 0.8), 0.3), p, bevel=0.04)
    L.box((0.6, 0.6, 0.1), (0, 0, 4.55), dark, p, bevel=0.03)
    L.box((0.4, 0.4, 0.2), (0, 0, 0.1), dark, p, bevel=0.03)
    return p


def bench(x, y, rot, parent):
    b = L.empty("bench", (x, y, 0), parent)
    b.rotation_euler = (0, 0, rot)
    L.box((1.9, 0.55, 0.12), (0, 0, 0.5), W["wood"], b, bevel=0.03)
    L.box((1.9, 0.1, 0.5), (0, 0.27, 0.85), W["wood"], b, bevel=0.03)
    for sx in (-0.8, 0.8):
        L.box((0.12, 0.5, 0.5), (sx, 0, 0.25), P((0.12, 0.12, 0.14), 0.4), b)


def clouds():
    cm = L.mat((1, 1, 1), 0.9, emit=0.25)
    for i in range(16):
        a = R.uniform(0, 2 * math.pi)
        r = R.uniform(90, 150)
        c = L.empty("cloud", (math.cos(a) * r, math.sin(a) * r + 20, R.uniform(38, 60)))
        c.rotation_euler = (0, 0, R.uniform(0, 3))
        for k in range(R.randint(4, 7)):
            s = R.uniform(4, 8)
            L.box((s * 1.4, s, s * 0.7), (R.uniform(-8, 8), R.uniform(-3, 3), R.uniform(0, 2)), cm, c,
                  bevel=1.2)


# ------------------------------------------------------------------ Marktplatz
def bakery_shop(b, w, d):
    """Großes Schaufenster + offene Ladentür, Innenraum hell (Licht an, niemand drin)."""
    inner = L.empty("bak_in", (0, 0, 0), b)
    floor = pm("bak_floor", "brick", (0.95, 0.92, 0.85), (0.3, 0.3, 0.32), 2.0, 0.4, mortar=(0.5, 0.5, 0.5))
    L.box((w - 1.1, d - 1.1, 0.04), (0, -0.4, 0.37), floor, inner)
    L.box((w - 1.1, 0.05, 2.6), (0, d / 2 - 0.58, 1.65), P((0.98, 0.93, 0.8), 0.7), inner)   # Rückwand hell
    W["bakery_front"] = inner
    sm = P((0.95, 0.72, 0.4), 0.6)
    L.box((w * 0.6, 1.0, 1.1), (-0.6, -d / 2 + 4.5, 0.9), P((0.92, 0.88, 0.8), 0.4), inner, bevel=0.05)  # Theke
    L.box((w * 0.6, 1.05, 0.1), (-0.6, -d / 2 + 4.5, 1.47), P((0.55, 0.33, 0.18), 0.4), inner, bevel=0.03)
    bread = [P((0.82, 0.52, 0.2), 0.6), P((0.7, 0.4, 0.15), 0.6), P((0.92, 0.7, 0.35), 0.6)]
    for i in range(9):
        L.box((0.55, 0.3, 0.25), (-2.4 + i * 0.55, -d / 2 + 4.5, 1.65), bread[i % 3], inner,
              rot=(0, 0, R.uniform(-0.3, 0.3)), bevel=0.11)
    for k in range(3):                                         # Regale hinten
        L.box((w * 0.8, 0.6, 0.1), (0, d / 2 - 1.2, 1.2 + k * 0.6), W["wood"], inner, bevel=0.02)
        for i in range(10):
            L.box((0.45, 0.35, 0.3), (-3 + i * 0.66, d / 2 - 1.2, 1.42 + k * 0.6), bread[(i + k) % 3], inner,
                  bevel=0.12)
    L.box((0.5, 0.4, 0.35), (1.8, -d / 2 + 4.5, 1.7), P((0.2, 0.2, 0.22), 0.3), inner, bevel=0.04)    # Kasse
    for i, xx in enumerate((-2.5, 0, 2.5)):                    # Deckenlampen
        L.box((0.8, 0.8, 0.12), (xx, 0.5, 2.92), W["lamp_warm"], inner)
    pl = L.area_light((b.location.x, b.location.y, 2.9), (b.location.x, b.location.y, 0), 0, 4.0, (1.0, 0.85, 0.6))
    W["bak_light"] = pl
    W["bak_light_local"] = (0, 0.5, 2.8)
    # Schaufensterrahmen
    fm = P((0.35, 0.18, 0.1), 0.45)
    L.box((w - 0.3, 0.25, 0.3), (0, -d / 2 - 0.05, 2.85), fm, b)
    L.box((w - 0.3, 0.25, 0.4), (0, -d / 2 - 0.05, 0.2), fm, b)
    for xx in (-w / 2 + 0.3, -0.4, 1.0, w / 2 - 0.3):
        L.box((0.22, 0.25, 2.7), (xx, -d / 2 - 0.05, 1.45), fm, b)
    # Schild
    sg = L.empty("baksign", (0, -d / 2 - 0.35, 3.95), b)
    L.box((5.4, 0.25, 1.15), (0, 0, 0), P((0.98, 0.95, 0.85), 0.5), sg, bevel=0.08)
    L.text("BAKERY", 0.8, (0, -0.15, 0), P((0.55, 0.25, 0.1), 0.5), sg, font="sign", extrude=0.04)
    op = L.empty("open", (0.3, -d / 2 - 0.2, 1.9), b)
    L.box((0.75, 0.05, 0.32), (0, 0, 0), P((0.1, 0.1, 0.1), 0.4), op)
    L.text("OPEN", 0.2, (0, -0.04, 0), L.mat((1, 0.25, 0.2), 0.4, emit=6.0), op, extrude=0.005)


def cut_open_front(b, w, d, z0=0.3, z1=2.7, x0=None, x1=None):
    """Wand vorne ausschneiden (Boolean) für Schaufenster."""
    wall = W["walls"][b.name.split(".")[0]]
    x0 = -w / 2 + 0.5 if x0 is None else x0
    x1 = w / 2 - 0.5 if x1 is None else x1
    cutter = L.box((x1 - x0, d, z1 - z0), ((x0 + x1) / 2, -0.5, (z0 + z1) / 2), None, b, name="cutter")
    cutter.hide_render = True
    cutter.display_type = "WIRE"
    md = wall.modifiers.new("cut", "BOOLEAN")
    md.object = cutter
    md.operation = "DIFFERENCE"
    md.solver = "EXACT"
    # Wandbevel nach dem Ausschneiden
    for m in list(wall.modifiers):
        if m.type == "BEVEL":
            wall.modifiers.remove(m)
    return cutter


def build_square():
    root = L.empty("square")
    W["square"] = root
    # Boden: Pflaster-Platz, Straßen, Gehwege
    cob = pm("bb_cobble", "cobble", (0.78, 0.74, 0.68), (0.5, 0.47, 0.43), 1.0, 0.8, bump=0.45)
    asph = pm("bb_asph", "sand", (0.24, 0.24, 0.27), (0.18, 0.18, 0.2), 0.5, 0.85, bump=0.08)
    walk = pm("bb_walk", "brick", (0.82, 0.8, 0.76), (0.74, 0.72, 0.68), 0.7, 0.75, mortar=(0.55, 0.53, 0.5),
              bump=0.15)
    grass = pm("bb_grass", "grass", (0.3, 0.75, 0.12), (0.16, 0.52, 0.06), 1.0, 0.85)
    W["grass_mat"] = grass
    L.box((400, 400, 1), (0, 0, -0.52), asph, root)
    L.box((34, 26, 0.2), (0, 0, 0.0), cob, root)                       # Platz
    for (cx, cy, sx, sy) in ((0, 19.5, 60, 5), (0, -19.5, 60, 5), (23, 0, 5, 44), (-23, 0, 5, 44)):
        L.box((sx, sy, 0.25), (cx, cy, 0.02), walk, root)               # Gehwege
    lw = L.mat((0.95, 0.95, 0.95), 0.5)
    for i in range(-8, 9):                                             # Mittellinien
        L.box((1.6, 0.18, 0.02), (i * 3.2, -14.0, 0.005), lw, root)
        L.box((0.18, 1.6, 0.02), (17.0, i * 3.2, 0.005), lw, root)
        L.box((0.18, 1.6, 0.02), (-17.0, i * 3.2, 0.005), lw, root)
    for i in range(6):                                                 # Zebrastreifen
        L.box((0.6, 3.0, 0.02), (-3 + i * 1.2, -14.0, 0.006), lw, root)
    # Grünflächen + Bäume auf dem Platz
    for (gx, gy) in ((-11, -6), (11, -6)):
        L.box((6, 5, 0.35), (gx, gy, 0.1), grass, root, bevel=0.08)
        L.box((6.3, 5.3, 0.3), (gx, gy, 0.05), P((0.7, 0.68, 0.64), 0.6), root, bevel=0.05)
        tree(gx, gy, root, 1.15)
    for (x, y) in ((-14, 8), (14, 8), (-6, -10), (6, -10)):
        tree(x, y, root, 0.9, (0.35, 0.72, 0.22))
    for (x, y, r) in ((-8, -2, 0.0), (8, -2, 0.0), (-11, -9.2, 0.0), (11, -9.2, 0.0)):
        bench(x, y, r, root)
    for (x, y) in ((-16, -12), (16, -12), (-16, 12), (16, 12), (-5, 11.5), (5, 11.5)):
        lamppost(x, y, root)
    # Brunnen in der Mitte
    st = P((0.85, 0.83, 0.8), 0.5)
    L.cyl(2.6, 0.7, (0, -3, 0.35), st, root, seg=24)
    W["water"] = L.cyl(2.3, 0.1, (0, -3, 0.66), L.mat((0.2, 0.6, 0.95), 0.05), root, seg=24)
    L.cyl(0.4, 1.8, (0, -3, 1.2), st, root, seg=16)
    L.cyl(1.0, 0.25, (0, -3, 2.1), st, root, seg=20)
    # --- Werbetafel
    bb = L.empty("billboard", (0, 0, 0), root)
    W["bill_root"] = bb
    steel = P((0.35, 0.37, 0.4), 0.35)
    steel_d = P((0.2, 0.21, 0.23), 0.4)
    wall_m = pm("bb_wall", "brick", (0.78, 0.38, 0.28), (0.68, 0.32, 0.24), 2.2, 0.8, mortar=(0.85, 0.8, 0.75))
    L.box((20, 1.2, 4.0), (0, 18.0, 2.0), wall_m, bb, bevel=0.04)           # Mauer unten
    L.box((20.4, 1.5, 0.3), (0, 18.0, 4.1), P((0.9, 0.88, 0.84), 0.5), bb, bevel=0.04)
    notes, _, _ = image_plane(W["tex"]["notes"], (19.4, 3.6), (0, 17.38, 2.0), (math.pi / 2, 0, 0), bb,
                              "notes", rough=0.8)
    W["notes"] = notes
    for sx in (-5, 5):                                                     # Stützen
        L.box((0.6, 0.6, 9.4), (sx, 18.6, 4.1 + 4.7), steel, bb, bevel=0.05)
        for z in (6.5, 10.0):
            L.box((0.25, 0.25, 0.25), (sx, 18.6, z), steel_d, bb)
        L.box((1.4, 1.4, 0.3), (sx, 18.6, 4.3), steel_d, bb, bevel=0.04)
    face = L.empty("face", BILL, bb)
    L.box((BILL_W + 0.7, 0.6, BILL_H + 0.7), (0, 0.45, 0), P((0.12, 0.12, 0.14), 0.35), face, bevel=0.12)
    scr, tex, bsdf = image_plane(W["tex"]["winner"], (BILL_W, BILL_H), (0, 0.13, 0), (math.pi / 2, 0, 0), face,
                                 "screen", emit=2.2, rough=0.35)
    W["bill_tex"], W["bill_bsdf"], W["bill_screen"] = tex, bsdf, scr
    W["bill_imgs"] = {k: bpy.data.images.load(v) for k, v in W["tex"].items()
                      if isinstance(v, str) and os.path.basename(v).startswith("bill_")}
    for sx in (-1, 1):                                                     # Strahler oben
        for k in (-4, 0, 4):
            L.box((0.25, 1.2, 0.25), (k + sx * 0.0, 16.2, BILL.z + BILL_H / 2 + 0.6), steel_d, bb)
            L.box((0.6, 0.4, 0.3), (k, 15.6, BILL.z + BILL_H / 2 + 0.45), P((0.9, 0.9, 0.85), 0.3), bb, bevel=0.04)
        break
    # Rückseite: Fachwerk, Laufsteg, Metallplatte
    for k in range(5):
        x = -6 + k * 3
        L.box((0.18, 0.18, BILL_H), (x, 18.05, BILL.z), steel, bb)
    for z in (BILL.z - 2.5, BILL.z, BILL.z + 2.5):
        L.box((BILL_W, 0.18, 0.18), (0, 18.05, z), steel, bb)
    for k in range(4):
        x0 = -6 + k * 3
        L.cyl_between((x0, 18.05, BILL.z - 3.3), (x0 + 3, 18.05, BILL.z + 3.3), 0.06, steel, bb)
    cat = P((0.3, 0.3, 0.32), 0.45)
    L.box((BILL_W + 4, 1.6, 0.12), (2, 18.9, BILL.z - BILL_H / 2 - 0.2), cat, bb)       # Laufsteg
    for k in range(13):
        L.box((0.06, 1.6, 0.05), (-5 + k * 1.4, 18.9, BILL.z - BILL_H / 2 - 0.12), steel_d, bb)
    for k in range(10):
        L.box((0.07, 0.07, 1.1), (-5 + k * 1.75, 19.66, BILL.z - BILL_H / 2 + 0.35), steel_d, bb)
    L.box((BILL_W + 4, 0.08, 0.08), (2, 19.66, BILL.z - BILL_H / 2 + 0.9), steel_d, bb)
    pl_ob, _, _ = image_plane(W["tex"]["plate"], (4.0, 3.0), (-1.0, 18.18, BILL.z - 1.9), (math.pi / 2, 0, math.pi),
                              bb, "plate", rough=0.3)
    pl_ob.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.55
    W["plate"] = pl_ob
    L.box((4.3, 0.1, 3.3), (-1.0, 18.12, BILL.z - 1.9), P((0.25, 0.25, 0.27), 0.35), bb, bevel=0.04)
    # --- Häuser um den Platz
    blds = []
    W["wallcache"] = {}
    # Norden (hinter Tafel) links + rechts
    blds.append(building(-16, 28, 12, 10, 5, (0.95, 0.85, 0.6), 0, root, "brick", name="n1", lit_ratio=0.1))
    blds.append(building(0, 34, 12, 10, 6, (0.6, 0.75, 0.9), 0, root, "plain", name="n2"))
    stair = building(13, 22, 9, 9, 4, (0.55, 0.7, 0.55), 0, root, "brick", name="stairhouse",
                     awning=(0.2, 0.55, 0.35))
    W["stairhouse"] = stair
    # Außentreppe (Zickzack) an der Westseite des Treppenhauses
    rail = P((0.15, 0.16, 0.18), 0.35)
    stp = P((0.32, 0.33, 0.36), 0.4)
    sx0 = 13 - 4.5 - 1.0
    for f in range(4):
        z0 = f * 3.2
        y_a, y_b = (17.8, 26.0) if f % 2 == 0 else (26.0, 17.8)
        n = 12
        for i in range(n):
            u = (i + 0.5) / n
            L.box((1.5, 0.35, 0.08), (sx0, y_a + (y_b - y_a) * u, z0 + 3.2 * u), stp, root)
        L.box((1.6, 1.6, 0.12), (sx0, y_b + (0.8 if y_b > y_a else -0.8), z0 + 3.2), stp, root)
        L.cyl_between((sx0 - 0.75, y_a, z0 + 1.0), (sx0 - 0.75, y_b, z0 + 4.2), 0.05, rail, root)
    for yy in (17.0, 26.8):
        L.box((0.12, 0.12, 13.2), (sx0 - 0.75, yy, 6.6), rail, root)
    # Dach: Brüstung + Lüftungskästen + Wassertank
    L.box((2.0, 1.2, 0.8), (15, 23, ROOF_Z + 0.4), P((0.7, 0.7, 0.72), 0.4), root, bevel=0.06)
    L.cyl(1.0, 2.2, (16, 25, ROOF_Z + 1.1), W["wood"], root, seg=14)
    # Osten / Westen / Süden
    blds.append(building(32, -2, 10, 14, 4, (0.95, 0.6, 0.45), -math.pi / 2, root, "brick", name="e1",
                         awning=(0.15, 0.4, 0.85)))
    blds.append(building(32, 14, 10, 12, 5, (0.98, 0.92, 0.82), -math.pi / 2, root, "plain", name="e2"))
    blds.append(building(32, -16, 10, 12, 3, (0.7, 0.55, 0.85), -math.pi / 2, root, "planks", name="e3"))
    bak = building(-30, -2, 14, 12, 3, (0.98, 0.88, 0.72), math.pi / 2, root, "brick", name="bakery",
                   shop=bakery_shop, awning=(0.85, 0.15, 0.15))
    W["bakery"] = bak
    cut_open_front(bak, 14, 12, 0.35, 3.0)
    blds.append(building(-30, 13, 10, 12, 4, (0.6, 0.8, 0.95), math.pi / 2, root, "planks", name="w2"))
    blds.append(building(-30, -16, 10, 12, 5, (0.9, 0.5, 0.5), math.pi / 2, root, "brick", name="w3"))
    blds.append(building(-12, -30, 14, 10, 4, (0.95, 0.75, 0.4), math.pi, root, "brick", name="s1",
                         awning=(0.95, 0.65, 0.1)))
    blds.append(building(4, -30, 12, 10, 6, (0.92, 0.92, 0.95), math.pi, root, "plain", name="s2"))
    blds.append(building(18, -30, 10, 10, 3, (0.45, 0.75, 0.7), math.pi, root, "planks", name="s3"))
    # Uhr am Gebäude s2 (Richtung Platz)
    clk = L.empty("clock", (4, -24.9, 15.0), root)
    L.cyl(1.7, 0.3, (0, 0, 0), P((0.2, 0.2, 0.25), 0.4), clk, rot=(math.pi / 2, 0, 0), seg=32)
    L.cyl(1.5, 0.34, (0, 0, 0), L.mat((1, 1, 0.96), 0.4, emit=0.3), clk, rot=(math.pi / 2, 0, 0), seg=32)
    for k in range(12):
        a = k / 12 * 2 * math.pi
        L.box((0.1, 0.05, 0.3 if k % 3 else 0.45), (math.sin(a) * 1.25, 0.2, math.cos(a) * 1.25),
              P((0.1, 0.1, 0.12), 0.4), clk, rot=(0, a, 0))
    hh = L.empty("hh", (0, 0.22, 0), clk)
    mh = L.empty("mh", (0, 0.26, 0), clk)
    L.box((0.12, 0.05, 0.75), (0, 0, 0.33), P((0.1, 0.1, 0.12), 0.4), hh)
    L.box((0.08, 0.05, 1.15), (0, 0, 0.52), P((0.1, 0.1, 0.12), 0.4), mh)
    W["clock"] = (clk, hh, mh)
    # Autos
    cars = [(-17, -8, 0, (0.9, 0.15, 0.12)), (17, 6, math.pi, (0.15, 0.45, 0.95)), (-17, 10, 0, (1.0, 0.8, 0.1)),
            (8, -14.2, math.pi / 2, (0.95, 0.95, 0.95)), (-10, -14.2, -math.pi / 2, (0.2, 0.75, 0.35))]
    for (x, y, r, c) in cars:
        car(x, y, r, c, root)
    # Stadt drumherum (für Luftaufnahmen)
    cols = [(0.95, 0.85, 0.6), (0.6, 0.75, 0.9), (0.95, 0.6, 0.45), (0.98, 0.92, 0.82), (0.7, 0.55, 0.85),
            (0.6, 0.8, 0.95), (0.9, 0.5, 0.5), (0.45, 0.75, 0.7), (0.95, 0.75, 0.4)]
    rr = random.Random(5)
    walk2 = P((0.8, 0.78, 0.74), 0.75)
    k = 0
    for gx in range(-88, 89, 22):
        for gy in range(-88, 89, 22):
            if abs(gx) < 44 and abs(gy) < 44:
                continue
            L.box((18, 18, 0.22), (gx, gy, 0.02), walk2, root)
            for (ox, oy) in ((-4.3, -4.3), (4.3, -4.3), (-4.3, 4.3), (4.3, 4.3)):
                if rr.random() < 0.15:
                    tree(gx + ox, gy + oy, root, 0.9)
                    continue
                fl = rr.randint(2, 7)
                face = rr.choice((0, math.pi / 2, math.pi, -math.pi / 2))
                building(gx + ox, gy + oy, 7.6, 7.6, fl, cols[k % len(cols)], face, root,
                         rr.choice(("brick", "plain", "planks")), name=f"f{k}", side_windows=False,
                         lit_ratio=0.0)
                k += 1
    clouds()


# ------------------------------------------------------------------ Maple Street
def gable(x, half, z0, hgt, m, parent, th=0.3):
    import bmesh
    bm = bmesh.new()
    vs = [bm.verts.new((dx, y, z)) for dx in (-th / 2, th / 2) for (y, z) in ((-half, 0), (half, 0), (0, hgt))]
    bm.faces.new((vs[0], vs[1], vs[2]))
    bm.faces.new((vs[5], vs[4], vs[3]))
    for i, j in ((0, 1), (1, 2), (2, 0)):
        bm.faces.new((vs[i], vs[j], vs[j + 3], vs[i + 3]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = L.link(L._mesh_from_bm(bm, "gable"), parent)
    ob.location = (x, 0, z0)
    L.set_mat(ob, m)
    return ob


def suburb_house(x, y, facing, wall, roof, num, parent, door_col):
    h = L.empty(f"house{num}", (x, y, 0), parent)
    h.rotation_euler = (0, 0, facing)
    key = ("planks", tuple(wall))
    if key not in W["wallcache"]:
        W["wallcache"][key] = pm(f"hw{num}", "planks", wall, [v * 0.88 for v in wall], 2.4, 0.7)
    wm = W["wallcache"][key]
    L.box((8, 7, 5.6), (0, 0, 2.8), wm, h, bevel=0.05)
    rm = pm(f"hr{num}", "shingle", roof, [v * 0.8 for v in roof], 2.6, 0.6)
    for sx in (-1, 1):
        L.box((8.8, 4.5, 0.3), (0, sx * 1.8, 6.95), rm, h, rot=(sx * -0.62, 0, 0), bevel=0.04)
    for sx in (-1, 1):                                         # Giebel (Dreieck)
        gable(sx * 3.85, 3.55, 5.6, 2.55, wm, h)
    L.box((9.0, 0.35, 0.35), (0, 0, 8.25), rm, h, bevel=0.05)
    L.box((0.8, 0.8, 1.8), (2.4, 1.2, 8.2), P((0.7, 0.35, 0.25), 0.7), h, bevel=0.05)   # Schornstein
    for xx in (-2.6, 2.6):
        window((xx, -3.52, 1.8), 1.4, 1.5, h, lit=False)
        window((xx, -3.52, 4.4), 1.4, 1.4, h)
    window((0, -3.52, 4.4), 1.0, 1.2, h)
    hinge = plain_door(h, (0, -3.5, 0.25), door_col)
    L.box((2.6, 1.6, 0.3), (0, -4.3, 0.15), P((0.75, 0.73, 0.7), 0.6), h, bevel=0.04)  # Stufe
    # Hausnummer
    ns = L.empty("num", (1.5, -3.62, 2.3), h)
    L.box((0.75, 0.06, 0.55), (0, 0, 0), P((0.12, 0.25, 0.55), 0.4), ns, bevel=0.03)
    L.text(str(num), 0.4, (0, -0.04, 0), P((1, 1, 1), 0.4), ns, extrude=0.01)
    # Garten: Rasen, Weg, Zaun, Briefkasten
    L.box((12, 9, 0.22), (0, -8.0, 0.05), W["grass_mat"], h)
    L.box((1.4, 8.5, 0.26), (0, -8.0, 0.06), P((0.8, 0.78, 0.74), 0.6), h, bevel=0.03)
    fw = W["fence_mat"]
    for xx in [-5.6 + k * 0.8 for k in range(7)] + [0.8 + 0.8 + k * 0.8 for k in range(6)]:
        L.box((0.16, 0.16, 1.0), (xx, -12.2, 0.55), fw, h, bevel=0.03)
    for zz in (0.4, 0.8):
        L.box((4.9, 0.08, 0.12), (-3.4, -12.2, zz), fw, h)
        L.box((4.4, 0.08, 0.12), (3.8, -12.2, zz), fw, h)
    mb = L.empty("mail", (1.3, -12.6, 0), h)
    L.box((0.1, 0.1, 1.1), (0, 0, 0.55), W["wood"], mb)
    L.box((0.4, 0.6, 0.35), (0, 0, 1.25), P((0.2, 0.3, 0.75), 0.4), mb, bevel=0.08)
    tree(-4.5, -7.5, h, 0.8)
    for i in range(8):
        L.box((0.24, 0.24, 0.24), (-3 + i * 0.25 * (1 if i % 2 else -1), -4.4 - (i % 3) * 0.2, 0.3),
              P(((1, 0.3, 0.4), (1, 0.85, 0.1), (0.7, 0.4, 1))[i % 3], 0.5), h, bevel=0.05)
    return h, hinge


def build_maple():
    root = L.empty("maple", MAPLE)
    W["maple"] = root
    walk = pm("mp_walk", "brick", (0.82, 0.8, 0.76), (0.74, 0.72, 0.68), 0.7, 0.75, mortar=(0.55, 0.53, 0.5),
              bump=0.15)
    lw = L.mat((0.95, 0.95, 0.95), 0.5)
    for sx in (-1, 1):
        L.box((3.0, 150, 0.25), (sx * 5.5, 20, 0.02), walk, root)
    for i in range(-20, 40):
        L.box((0.18, 1.6, 0.02), (0, i * 3.2, 0.005), lw, root)
    W["fence_mat"] = pm("mp_fence", "planks", (0.96, 0.95, 0.92), (0.88, 0.87, 0.84), 3.0, 0.6)
    walls = [(0.98, 0.85, 0.55), (0.6, 0.78, 0.95), (0.95, 0.65, 0.6), (0.7, 0.88, 0.65), (0.98, 0.95, 0.88),
             (0.85, 0.7, 0.95)]
    roofs = [(0.75, 0.2, 0.15), (0.25, 0.3, 0.45), (0.45, 0.25, 0.2), (0.2, 0.45, 0.3)]
    doors = [(0.85, 0.15, 0.15), (0.15, 0.35, 0.75), (0.2, 0.55, 0.3), (0.95, 0.75, 0.1)]
    W["doors"] = {}
    W["houses"] = {}
    k = 0
    for i, y in enumerate(range(-24, 64, 13)):
        for side in (-1, 1):
            num = 11 + i * 2 + (0 if side < 0 else 1) * 0
            num = 17 + 2 * i if side < 0 else 12 + 2 * i
            x = side * 15.5
            facing = math.pi / 2 if side < 0 else -math.pi / 2
            h, hinge = suburb_house(x, y, facing, walls[k % 6], roofs[k % 4], num, root, doors[k % 4])
            W["doors"][num] = hinge
            W["houses"][num] = h
            k += 1
    # Straßenschild
    ss = L.empty("street", (7.3, -3, 0), root)
    L.cyl(0.07, 3.0, (0, 0, 1.5), P((0.5, 0.5, 0.52), 0.35), ss, seg=8)
    sg = L.empty("sg", (0, 0, 3.05), ss)
    sg.rotation_euler = (0, 0, math.pi / 2)
    L.box((2.2, 0.06, 0.45), (0, 0, 0), P((0.1, 0.45, 0.2), 0.4), sg, bevel=0.03)
    L.text("MAPLE ST", 0.28, (0, -0.04, 0), P((1, 1, 1), 0.4), sg, extrude=0.005)
    L.text("MAPLE ST", 0.28, (0, 0.04, 0), P((1, 1, 1), 0.4), sg, extrude=0.005, rot=(math.pi / 2, 0, math.pi))
    for (x, y, r, c) in ((-3.2, 4, 0, (0.95, 0.95, 0.95)), (3.2, 22, math.pi, (0.9, 0.2, 0.15)),
                         (-3.2, 8, 0, (0.2, 0.5, 0.95))):
        car(x, y, r, c, root)
    for y in range(-20, 64, 13):
        lamppost(-7.2, y + 6, root)
        lamppost(7.2, y, root)


# ------------------------------------------------------------------ Licht + Himmel
def sky_world():
    """Roblox-Himmel: kräftiges Blau oben, hell am Horizont."""
    w = bpy.data.worlds.new("W")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nrm = nt.nodes.new("ShaderNodeVectorMath")
    nrm.operation = "NORMALIZE"
    nt.links.new(tc.outputs["Generated"], nrm.inputs[0])
    nt.links.new(nrm.outputs[0], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.6, 0.8, 1.0, 1)
    e[1].position, e[1].color = 0.45, (0.03, 0.25, 1.0, 1)
    mid = e.new(0.12)
    mid.color = (0.25, 0.55, 1.0, 1)
    nt.links.new(sep.outputs["Z"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 0.75
    W["sky_str"] = bg.inputs[1]
    return w


def build(res=(540, 960), samples=12, fonts=None, texdir=None):
    sc = L.setup({"sign": os.path.join(fonts, "Mont800.ttf")}, res=res, samples=samples)
    sc.render.fps = 30
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 3
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.04
    sc.view_settings.look = "AgX - Punchy"
    sc.cycles.use_light_tree = True
    W["tex"] = bb_tex.build_all(fonts, texdir)
    sun_rot = (math.radians(40), 0, math.radians(25))
    W["sun"] = L.sun(sun_rot, 5.0, (1.0, 0.95, 0.86), math.radians(2.0))
    W["sun_dir"] = (Vector((0, 0, 1)).to_track_quat("Z", "Y").to_matrix() @ Vector((0, 0, 1)))
    from mathutils import Euler
    W["sun_dir"] = Euler(sun_rot).to_matrix() @ Vector((0, 0, 1))
    sky_world()
    W["glass"] = L.mat((0.12, 0.22, 0.35), 0.08, name="glass")
    W["glass_lit"] = L.mat((1.0, 0.85, 0.55), 0.3, emit=2.5, name="glass_lit")
    W["wood"] = pm("bb_wood", "planks", (0.55, 0.36, 0.2), (0.45, 0.28, 0.15), 3.0, 0.75)
    W["lamp_warm"] = L.mat((1.0, 0.9, 0.7), 0.3, emit=8.0, name="lamp_warm")
    W["dark_in"] = L.mat((0.04, 0.035, 0.03), 0.9, name="dark_in")
    W["air"] = L.mat((0, 0, 0), 1.0, alpha=0.0, name="air")
    build_square()
    build_maple()
    # Bäckerei-Innenlicht an richtige Stelle
    bak = W["bakery"]
    bak_m = bak.matrix_world
    W["bak_light"].location = bak_m @ Vector(W["bak_light_local"])
    W["bak_light"].rotation_euler = (0, 0, 0)
    W["bak_light"].data.energy = 900
    # Figuren
    W["ben"] = WD.make_char("ben", (0.15, 0.6, 0.3), (0.3, 0.3, 0.35), (0.85, 0.45, 0.12), spiky=True,
                            backpack=(0.95, 0.75, 0.1))
    W["me"] = WD.make_char("me", (0.78, 0.12, 0.12), (0.15, 0.25, 0.55), (0.2, 0.12, 0.07))
    for c in (W["ben"], W["me"]):
        c.torch_body.hide_render = True
    crowd_cols = [((0.95, 0.75, 0.1), (0.2, 0.25, 0.45)), ((0.3, 0.55, 0.95), (0.25, 0.22, 0.2)),
                  ((0.85, 0.3, 0.6), (0.15, 0.15, 0.2)), ((0.95, 0.95, 0.95), (0.3, 0.3, 0.35)),
                  ((0.5, 0.8, 0.4), (0.35, 0.25, 0.2)), ((1.0, 0.5, 0.2), (0.2, 0.2, 0.3)),
                  ((0.55, 0.35, 0.85), (0.3, 0.3, 0.32)), ((0.2, 0.7, 0.7), (0.25, 0.2, 0.35))]
    hairs = [(0.15, 0.08, 0.05), (0.85, 0.65, 0.25), (0.35, 0.2, 0.1), (0.6, 0.6, 0.6), (0.1, 0.1, 0.1),
             (0.7, 0.3, 0.1)]
    skins = [(0.93, 0.72, 0.55), (0.62, 0.42, 0.28), (0.85, 0.62, 0.45), (0.45, 0.3, 0.2)]
    W["crowd"] = []
    for i in range(16):
        sh, pa = crowd_cols[i % 8]
        c = WD.make_char(f"npc{i}", sh, pa, hairs[i % 6], skin=skins[(i * 3) % 4], scale=R.uniform(1.0, 1.22),
                         cap=(0.9, 0.2, 0.2) if i % 5 == 1 else None, beard=(0.3, 0.2, 0.1) if i % 7 == 3 else None)
        c.torch_body.hide_render = True
        W["crowd"].append(c)
    for c in [W["ben"], W["me"]] + W["crowd"]:
        add_open_mouth(c)
    # Geldscheine
    bill_m = pm("bb_money", "planks", (0.45, 0.8, 0.4), (0.35, 0.68, 0.3), 9.0, 0.6)
    W["bills"] = [L.box((0.36, 0.17, 0.012), (0, 0, -300), bill_m, None, bevel=0.0) for _ in range(70)]
    W["cam"] = L.camera(30)
    W["cam"].data.dof.use_dof = False
    rbx_finish()
    return sc


def add_open_mouth(c):
    """Offener Mund als eigenes Teil (dunkel mit Zunge) statt gestrecktem Lächeln."""
    m = L.empty("mopen", (0, -0.222, 0.15), c.neck)
    L.sphere(1.0, (0, 0, 0), P((0.12, 0.02, 0.03), 0.5), m, scale=(0.075, 0.014, 0.05), seg=14, rings=8)
    L.sphere(1.0, (0, -0.003, -0.022), P((0.9, 0.35, 0.4), 0.5), m, scale=(0.045, 0.012, 0.022), seg=10, rings=6)
    c.mopen = m
    m.scale = (1, 1, 0.001)


def pose(c, mouth=0.0, **kw):
    WD.pose(c, mouth=mouth, **kw)
    if mouth > 0.08:
        c.mouth.scale = (0.001, 0.001, 0.001)
        c.mopen.scale = (0.8 + 0.4 * mouth, 1, 0.35 + 1.0 * mouth)
    else:
        c.mopen.scale = (1, 1, 0.001)
        c.mouth.scale = (1, 1, 1)


def rbx_finish():
    """Rundere Kanten + kräftigere Farben für alle einfachen Plastik-Materialien."""
    for m in bpy.data.materials:
        if not m.use_nodes or m.name.startswith(("bb_", "mp_", "bw", "hw", "hr", "rb_")):
            continue
        if m.name in ("glass", "glass_lit", "air", "screen", "notes", "plate", "lamp_warm", "dark_in"):
            continue
        nt = m.node_tree
        b = nt.nodes.get("Principled BSDF")
        if b is None:
            continue
        bc = b.inputs["Base Color"]
        if not bc.is_linked:
            bc.default_value = rbx._boost(bc.default_value, 1.2, 1.04)
        rbx._bevel(nt, b, 0.035)
        if b.inputs["Roughness"].default_value > 0.6:
            b.inputs["Roughness"].default_value = 0.6
