"""3D-Welt für „The Lost & Found“ (Blockfiguren-Stil wie „The Billboard“, eigenes Design).

Sets in EINER Szene:
  Schule außen bei (0,0): Schulgebäude (Front bei y=7) mit Eingangstreppe, Straße entlang y=-6.
  Turnhalle innen bei x=100: Tribüne an der Nordwand, Doppeltür + Fundkiste an der Südwand, Uhr über der Tür.
  Schulbus (fährt in -X, Tür rechts = +Y-Seite), Innenraum begehbar.
lf_shots.py setzt pro Frame Kamera, Figuren, Requisiten, Licht.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "billboard"))
import bb_world as BW  # noqa: E402
import lf_tex  # noqa: E402

L = BW.L
WD = BW.WD
W = BW.W
P = BW.P
pm = BW.pm
R = random.Random(5)

GYM = Vector((100, 0, 0))
DOOR_X = (104.0, 108.0)          # Doppeltür der Halle (Südwand y=-9)
BOX_HOME = Vector((109.7, -8.05, 0.0))
BUS_STOP = Vector((1.0, -6.2, 0.0))


def uniq_mat(color, rough=0.5, emit=0.0, name="u"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = emit
    return m, b


def img(path, size, loc, rot, parent, name, emit=0.0):
    return BW.image_plane(path, size, loc, rot, parent, name, emit=emit)


# ------------------------------------------------------------------ Schule außen
def school_ground_floor(b, w, d):
    """Fenster im EG, aber nicht über dem Eingang."""
    nx = max(1, int(w / 3.0))
    for i in range(nx):
        xx = -w / 2 + (i + 0.5) * w / nx
        if abs(xx) < 3.0:
            continue
        BW.window((xx, -d / 2 - 0.02, 1.75), 1.3, 1.6, b)


def build_school():
    root = L.empty("school_set")
    grass = pm("lf_grass", "grass", (0.3, 0.75, 0.12), (0.16, 0.52, 0.06), 1.0, 0.85)
    asph = pm("lf_asph", "sand", (0.24, 0.24, 0.27), (0.18, 0.18, 0.2), 0.5, 0.85, bump=0.08)
    walk = pm("lf_walk", "brick", (0.82, 0.8, 0.76), (0.74, 0.72, 0.68), 0.7, 0.75, mortar=(0.55, 0.53, 0.5),
              bump=0.15)
    conc = P((0.78, 0.77, 0.74), 0.7)
    L.box((300, 300, 1), (0, 0, -0.52), grass, root)
    L.box((300, 7, 0.1), (0, -6.0, -0.02), asph, root)                    # Straße
    lw = L.mat((0.95, 0.85, 0.2), 0.5)
    for i in range(-30, 31):
        L.box((1.6, 0.16, 0.02), (i * 3.2, -6.0, 0.04), lw, root)
    L.box((300, 2.2, 0.22), (0, -1.4, 0.0), walk, root)                    # Gehweg
    L.box((300, 0.3, 0.3), (0, -2.55, 0.0), conc, root)                    # Bordstein
    L.box((3.2, 4.0, 0.2), (0, 1.9, 0.0), walk, root)                      # Weg zum Eingang
    b = BW.building(0, 14, 34, 14, 2, (0.72, 0.3, 0.22), 0.0, root, name="school",
                    shop=school_ground_floor, lit_ratio=0.0)
    W["school"] = b
    # Podest + Treppe (Stufen 0.24 hoch, 0.5 tief)
    L.box((7, 2.2, 1.2), (0, 5.9, 0.6), conc, root, bevel=0.03)
    W["steps"] = []
    for k in range(4):
        top = 0.96 - 0.24 * k
        y1 = 4.8 - 0.5 * k
        L.box((5.0, 0.5, top), (0, y1 - 0.25, top / 2), conc, root, bevel=0.02)
        W["steps"].append((y1 - 0.25, top))
    rail = P((0.15, 0.17, 0.2), 0.35)
    for sx in (-2.7, 2.7):
        L.cyl_between(Vector((sx, 2.8, 1.1)), Vector((sx, 4.8, 2.1)), 0.05, rail, root)
        for yy, zz in ((2.8, 0.0), (4.8, 1.2)):
            L.cyl(0.05, 1.0 + 0.1, (sx, yy, zz + 0.55), rail, root, seg=8)
    door = BW.plain_door(b, (0, -7.0, 1.2), (0.15, 0.35, 0.75), w=2.2, h=2.6)
    door.rotation_euler = (0, 0, 0)
    img(W["tex"]["school"], (6.4, 1.44), (0, -7.08, 4.6), (math.pi / 2, 0, 0), b, "school_sign", emit=0.15)
    # Fahnenmast, Bäume, Laternen, Büsche
    L.cyl(0.08, 9.0, (-7.5, 3.0, 4.5), P((0.85, 0.85, 0.88), 0.25), root, seg=10)
    flag = L.empty("flag", (-7.5, 3.0, 8.4), root)
    L.box((0.02, 1.8, 1.1), (0, 0.9, 0), P((0.2, 0.45, 0.9), 0.6), flag)
    W["flag"] = flag
    for x in (-13, -9, 9, 13):
        BW.tree(x, 3.5, root, 1.0)
    for x in (-24, -16, -4.5, 4.5, 16, 24):
        BW.lamppost(x, -2.2, root)
    bush = P((0.22, 0.6, 0.18), 0.7)
    for x in (-15, -11.5, -7, -4.5, 4.5, 7, 11.5, 15):
        L.box((2.2, 1.2, 1.0), (x, 6.3, 0.5), bush, root, bevel=0.3)
    # Fahrradständer
    for i in range(5):
        L.cyl_between(Vector((5.5 + i * 0.6, 1.2, 0.1)), Vector((5.5 + i * 0.6, 1.2, 0.85)), 0.04, rail, root)
    # Häuser auf der anderen Straßenseite
    cols = [(0.95, 0.88, 0.7), (0.7, 0.85, 0.95), (0.95, 0.75, 0.7), (0.8, 0.9, 0.75)]
    for i, x in enumerate(range(-40, 41, 13)):
        BW.building(x, -19, 9, 8, 2, cols[i % 4], math.pi, root, kind="planks", name=f"house{i}")
        BW.tree(x + 6, -14, root, 0.85, (0.35, 0.72, 0.22))
    for i, (x, c) in enumerate(((-14, (0.85, 0.15, 0.15)), (-8, (0.2, 0.4, 0.85)), (12, (0.95, 0.95, 0.95)))):
        BW.car(x, -10.0, math.pi / 2, c, root)
    BW.clouds()
    return root


# ------------------------------------------------------------------ Turnhalle
def build_gym():
    root = L.empty("gym_set", GYM)
    gx = GYM.x
    floor = pm("lf_gfloor", "planks", (0.85, 0.62, 0.36), (0.78, 0.55, 0.3), 3.0, 0.35)
    L.box((26, 18, 0.2), (0, 0, -0.1), floor, root)
    line = L.mat((0.95, 0.95, 0.95), 0.4)
    redl = L.mat((0.85, 0.15, 0.15), 0.4)
    L.box((0.12, 14, 0.02), (0, 0, 0.005), line, root)
    L.cyl(2.0, 0.02, (0, 0, 0.004), redl, root, seg=48)
    L.cyl(1.85, 0.03, (0, 0, 0.006), floor, root, seg=48)
    for sx in (-1, 1):
        L.box((0.12, 6.0, 0.02), (sx * 9.0, 0, 0.005), line, root)
        L.box((3.0, 0.12, 0.02), (sx * 10.5, 3.0, 0.005), line, root)
        L.box((3.0, 0.12, 0.02), (sx * 10.5, -3.0, 0.005), line, root)
    wall = pm("lf_gwall", "brick", (0.9, 0.88, 0.82), (0.84, 0.82, 0.76), 2.0, 0.8, mortar=(0.7, 0.68, 0.64),
              bump=0.1)
    stripe = L.mat((0.15, 0.3, 0.7), 0.5)
    Hh = 9.0
    L.box((26.8, 0.4, Hh), (0, 9.2, Hh / 2), wall, root)                     # Nord
    L.box((0.4, 18.8, Hh), (-13.2, 0, Hh / 2), wall, root)                  # West
    L.box((0.4, 18.8, Hh), (13.2, 0, Hh / 2), wall, root)                   # Ost
    d0, d1 = DOOR_X[0] - gx, DOOR_X[1] - gx                                  # Süd mit Türöffnung
    L.box((d0 + 13.4, 0.4, Hh), ((-13.4 + d0) / 2, -9.2, Hh / 2), wall, root)
    L.box((13.4 - d1, 0.4, Hh), ((13.4 + d1) / 2, -9.2, Hh / 2), wall, root)
    L.box((d1 - d0, 0.4, Hh - 2.8), ((d0 + d1) / 2, -9.2, 2.8 + (Hh - 2.8) / 2), wall, root)
    L.box((26.8, 18.8, 0.3), (0, 0, Hh + 0.15), P((0.7, 0.7, 0.72), 0.8), root)
    for y in (8.98, -8.98):
        L.box((26, 0.04, 0.5), (0, y, 1.5), stripe, root)
    for x in (12.98, -12.98):
        L.box((0.04, 18, 0.5), (x, 0, 1.5), stripe, root)
    # Hinter der Tür: dunkler Flur
    L.box((d1 - d0 + 1, 3, 2.8), ((d0 + d1) / 2, -11.0, 1.4), W["dark_in"], root)
    # Doppeltür (zeigt in die Halle)
    W["gym_doors"] = []
    dcol = (0.2, 0.45, 0.8)
    for i, (x, rot) in enumerate(((d0 + 1.0, math.pi), (d1 - 1.0, math.pi))):
        h = BW.plain_door(root, (x, -9.0, 0), dcol, rot=rot, w=2.0, h=2.7)
        W["gym_doors"].append(h)
    img(W["tex"]["gym"], (2.4, 0.9), ((d0 + d1) / 2, -8.97, 3.4), (math.pi / 2, 0, math.pi), root, "gym_sign",
        emit=0.2)
    # Notausgang-Schild
    ex, _ = uniq_mat((0.1, 0.9, 0.3), 0.4, 3.0, "exit")
    L.box((0.9, 0.06, 0.35), ((d0 + d1) / 2, -8.95, 2.95), ex, root)
    # Uhr über der Tür
    clk = L.empty("gclock", ((d0 + d1) / 2 + 3.6, -8.93, 4.6), root)
    L.cyl(0.72, 0.1, (0, 0.02, 0), P((0.1, 0.1, 0.12), 0.4), clk, rot=(math.pi / 2, 0, 0), seg=32)
    img(W["tex"]["clock"], (1.3, 1.3), (0, 0.075, 0), (math.pi / 2, 0, math.pi), clk, "clockface", emit=0.35)
    hm = P((0.08, 0.08, 0.1), 0.4)
    hh = L.empty("hh", (0, 0.095, 0), clk)
    L.box((0.07, 0.03, 0.38), (0, 0, 0.16), hm, hh)
    mh = L.empty("mh", (0, 0.115, 0), clk)
    L.box((0.045, 0.03, 0.56), (0, 0, 0.25), hm, mh)
    sh = L.empty("sh", (0, 0.135, 0), clk)
    L.box((0.02, 0.02, 0.56), (0, 0, 0.22), P((0.85, 0.1, 0.1), 0.4), sh)
    W["clock"] = (clk, hh, mh, sh)
    # Hohe Fenster (Licht steuerbar: Tag/Abend/Nacht)
    W["gwin_mat"], W["gwin_b"] = uniq_mat((0.75, 0.88, 1.0), 0.3, 3.0, "gwin")
    fr = P((0.9, 0.9, 0.92), 0.5)
    for y, ry in ((8.96, 0.0), (-8.96, math.pi)):
        for i in range(7):
            x = -10.5 + i * 3.5
            if y < 0 and DOOR_X[0] - gx - 2 < x < DOOR_X[1] - gx + 4.5:
                continue
            L.box((2.6, 0.1, 1.6), (x, y, 7.0), fr, root)
            L.box((2.3, 0.12, 1.35), (x, y, 7.0), W["gwin_mat"], root)
            L.box((0.08, 0.14, 1.35), (x, y, 7.0), fr, root)
    # Deckenlampen + Flächenlichter
    W["glamp_mat"], W["glamp_b"] = uniq_mat((1.0, 0.97, 0.9), 0.3, 6.0, "glamp")
    W["glights"] = []
    for x in (-7, 0, 7):
        for y in (-4, 4):
            L.box((2.2, 0.8, 0.12), (x, y, Hh - 0.1), W["glamp_mat"], root)
            l = L.area_light((gx + x, y, Hh - 0.3), (gx + x, y, 0), 700, size=2.5, color=(1.0, 0.96, 0.9))
            W["glights"].append(l)
    W["moon"] = L.area_light((gx, -6, 8.0), (gx + 3, 4, 0), 0, size=6, color=(0.45, 0.6, 1.0))
    # Körbe
    for sx in (-1, 1):
        b = L.empty("hoop", (sx * 12.6, 0, 0), root)
        L.box((0.12, 1.8, 1.1), (0, 0, 3.6), P((0.97, 0.97, 0.97), 0.3), b)
        L.box((0.14, 0.6, 0.45), (-sx * 0.01, 0, 3.4), redl, b)
        L.cyl(0.28, 0.04, (-sx * 0.45, 0, 3.05), P((0.95, 0.35, 0.1), 0.4), b, seg=20)
        L.box((0.6, 0.1, 0.1), (-sx * 0.2, 0, 3.05), P((0.95, 0.35, 0.1), 0.4), b)
    # Matten an der Westwand
    for i, c in enumerate(((0.2, 0.45, 0.85), (0.85, 0.2, 0.2), (0.2, 0.45, 0.85))):
        L.box((0.4, 2.0, 2.6), (-12.7, -5 + i * 2.1, 1.3), P(c, 0.7), root, bevel=0.15)
    # Bälle
    bm = P((0.95, 0.45, 0.1), 0.6)
    for (x, y) in ((-10.5, -7.5), (-10.0, -7.9), (-11.0, -7.0), (5.0, 2.0)):
        L.sphere(0.25, (x, y, 0.25), bm, root, seg=16, rings=10)
    # Tribüne an der Nordwand (offene Sitzreihen, man sieht durch die Lücken)
    seat = pm("lf_bench", "planks", (0.75, 0.52, 0.3), (0.68, 0.46, 0.25), 2.5, 0.5)
    metal = P((0.55, 0.58, 0.62), 0.35)
    W["bleach"] = []
    for i in range(5):
        y = 3.9 + 0.8 * i
        z = 0.45 + 0.5 * i
        L.box((16, 0.4, 0.09), (0, y, z), seat, root, bevel=0.02)
        L.box((16, 0.3, 0.06), (0, y - 0.42, z - 0.28), seat, root, bevel=0.015)
        W["bleach"].append((y, z))
    for x in (-7.8, -3.9, 0, 3.9, 7.8):
        for i in range(5):
            y, z = W["bleach"][i]
            L.box((0.1, 0.1, z), (x, y + 0.15, z / 2), metal, root)
        L.cyl_between(Vector((x, 3.7, 0.0)), Vector((x, 7.35, 2.4)), 0.05, metal, root)
    return root


# ------------------------------------------------------------------ Fundkiste + Requisiten
def build_box():
    root = L.empty("lfbox", BOX_HOME)
    wood = pm("lf_crate", "planks", (0.62, 0.44, 0.26), (0.52, 0.36, 0.2), 4.0, 0.7)
    dark = P((0.2, 0.13, 0.08), 0.8)
    w, d, h = 1.3, 0.8, 0.72
    L.box((w, d, 0.08), (0, 0, 0.04), wood, root)
    L.box((w - 0.1, d - 0.1, 0.02), (0, 0, 0.09), dark, root)
    L.box((w, 0.08, h), (0, -d / 2 + 0.04, h / 2), wood, root, bevel=0.01)
    L.box((w, 0.08, h), (0, d / 2 - 0.04, h / 2), wood, root, bevel=0.01)
    L.box((0.08, d, h), (-w / 2 + 0.04, 0, h / 2), wood, root, bevel=0.01)
    L.box((0.08, d, h), (w / 2 - 0.04, 0, h / 2), wood, root, bevel=0.01)
    L.box((w - 0.16, d - 0.16, 0.02), (0, 0, 0.1), dark, root)
    img(W["tex"]["lf_sign"], (1.05, 0.35), (0, d / 2 + 0.005, 0.42), (math.pi / 2, 0, math.pi), root, "lfsign")
    hinge = L.empty("lid", (0, -d / 2, h), root)          # Scharnier an der Wandseite, Schild zeigt in die Halle (+Y)
    L.box((w + 0.04, d + 0.04, 0.07), (0, d / 2, 0.035), wood, hinge, bevel=0.01)
    L.box((0.25, 0.05, 0.05), (0, d + 0.02, 0.02), dark, hinge)
    W["box"], W["lid"] = root, hinge
    W["box_inner"] = Vector((0, 0, 0.1))
    # Requisiten (unabhängige Objekte, werden pro Shot positioniert)
    items = {}
    u = L.empty("umbrella")
    red = P((0.88, 0.1, 0.12), 0.5)
    WD.cone(0.13, 0.02, 0.75, (0, 0, 0.45), red, u, seg=10)
    L.cyl(0.018, 1.0, (0, 0, 0.45), P((0.2, 0.2, 0.22), 0.3), u, seg=8)
    L.arc(0.07, 0.018, (0.07, 0, -0.06), P((0.25, 0.15, 0.1), 0.4), u, rot=(math.pi / 2, 0, 0))
    items["umbrella"] = u
    ph = L.empty("phone")
    L.box((0.085, 0.17, 0.012), (0, 0, 0.006), P((0.08, 0.08, 0.1), 0.3), ph, bevel=0.004)
    img(W["tex"]["phone"], (0.075, 0.155), (0, 0, 0.0125), (0, 0, 0), ph, "phonescr", emit=1.2)
    items["phone"] = ph
    bp = L.empty("pack")
    teal = P((0.1, 0.5, 0.6), 0.55)
    L.box((0.46, 0.2, 0.5), (0, 0, 0.25), teal, bp, bevel=0.07)
    L.box((0.34, 0.08, 0.22), (0, -0.12, 0.17), P((0.07, 0.38, 0.46), 0.55), bp, bevel=0.03)
    L.box((0.3, 0.02, 0.03), (0, -0.165, 0.27), P((0.9, 0.85, 0.3), 0.3), bp)
    items["pack"] = bp
    bt = L.empty("bottle")
    L.cyl(0.05, 0.24, (0, 0, 0.12), P((0.2, 0.6, 0.95), 0.2), bt, seg=12)
    L.cyl(0.035, 0.04, (0, 0, 0.26), P((0.95, 0.95, 0.95), 0.4), bt, seg=10)
    items["bottle"] = bt
    cp = L.empty("cap")
    L.box((0.24, 0.24, 0.1), (0, 0, 0.05), P((0.2, 0.65, 0.3), 0.6), cp, bevel=0.05)
    L.box((0.22, 0.12, 0.02), (0, -0.16, 0.01), P((0.2, 0.65, 0.3), 0.6), cp)
    items["cap"] = cp
    sk = L.empty("sock")
    L.box((0.1, 0.3, 0.05), (0, 0, 0.025), P((0.95, 0.95, 0.95), 0.8), sk, bevel=0.02)
    L.box((0.1, 0.12, 0.05), (0, -0.2, 0.025), P((0.95, 0.95, 0.95), 0.8), sk, rot=(0, 0, 0.6), bevel=0.02)
    items["sock"] = sk
    nt = L.empty("note")
    img(W["tex"]["note"], (0.24, 0.187), (0, 0, 0), (math.pi / 2, 0, 0), nt, "notepl", emit=0.15)
    items["note"] = nt
    for o in items.values():
        o.location = (0, 0, -300)
    W["items"] = items


# ------------------------------------------------------------------ Schulbus
def build_bus():
    root = L.empty("bus", (0, 0, -300))
    yel = P((0.98, 0.7, 0.03), 0.35)
    blk = P((0.06, 0.06, 0.07), 0.5)
    seatm = P((0.15, 0.45, 0.3), 0.6)
    flo = P((0.25, 0.25, 0.28), 0.8)
    Lh = 11.0
    x0, x1 = -5.5, 5.5
    L.box((Lh, 2.6, 0.2), (0, 0, 0.9), flo, root)                               # Boden (oben z=1.0)
    L.box((Lh, 2.6, 0.45), (0, 0, 0.6), yel, root)
    dg = (-5.2, -4.0)                                                             # Türöffnung (rechts, +Y)
    for sy in (-1, 1):
        if sy > 0:
            L.box((x1 - dg[1], 0.1, 1.2), ((x1 + dg[1]) / 2, 1.3, 1.1 + 0.0), yel, root)
            L.box((dg[0] - x0, 0.1, 1.2), ((x0 + dg[0]) / 2, 1.3, 1.1), yel, root)
        else:
            L.box((Lh, 0.1, 1.2), (0, -1.3, 1.1), yel, root)
        for (xa, xb) in (((x0, dg[0]), (dg[1], x1)) if sy > 0 else ((x0, x1),)):
            L.box((xb - xa, 0.12, 0.12), ((xa + xb) / 2, sy * 1.31, 1.2), blk, root)
            L.box((xb - xa, 0.12, 0.08), ((xa + xb) / 2, sy * 1.31, 1.55), blk, root)
        L.box((Lh, 0.1, 0.75), (0, sy * 1.3, 2.95), yel, root)
        for i in range(10):
            x = -3.9 + i * 1.05
            L.box((0.14, 0.1, 0.95), (x, sy * 1.3, 2.18), yel, root)
        if sy < 0:
            for x in (-5.45, -4.6):
                L.box((0.14, 0.1, 0.95), (x, -1.3, 2.18), yel, root)
    img(W["tex"]["bus"], (5.0, 0.62), (0.5, 1.36, 2.95), (math.pi / 2, 0, math.pi), root, "bus_txt")
    img(W["tex"]["bus"], (5.0, 0.62), (0.5, -1.36, 2.95), (math.pi / 2, 0, 0), root, "bus_txt2")
    L.box((Lh + 0.2, 2.8, 0.18), (0, 0, 3.38), yel, root, bevel=0.08)            # Dach
    L.box((Lh, 2.5, 0.05), (0, 0, 3.26), P((0.92, 0.92, 0.9), 0.6), root)         # Decke innen
    W["bus_lamp_mat"], W["bus_lamp_b"] = uniq_mat((1.0, 0.95, 0.8), 0.3, 4.0, "buslamp")
    L.box((Lh - 1, 0.25, 0.04), (0, 0, 3.22), W["bus_lamp_mat"], root)
    # Front: Motorhaube, Scheibe oben offen
    L.box((0.1, 2.6, 1.2), (x0 - 0.05, 0, 1.1), yel, root)
    L.box((0.1, 2.6, 0.45), (x0 - 0.05, 0, 3.05), yel, root)
    L.box((0.1, 0.12, 1.0), (x0 - 0.05, 0, 2.2), blk, root)
    L.box((1.5, 2.4, 1.05), (x0 - 0.75, 0, 1.05), yel, root, bevel=0.12)
    L.box((0.08, 1.4, 0.5), (x0 - 1.52, 0, 1.0), P((0.75, 0.75, 0.78), 0.25), root)
    for sy in (-0.9, 0.9):
        L.box((0.06, 0.3, 0.2), (x0 - 1.52, sy, 1.15), L.mat((1.0, 0.95, 0.75), 0.3, emit=1.5), root)
    L.box((0.2, 2.7, 0.25), (x0 - 1.55, 0, 0.55), blk, root, bevel=0.05)
    # Heck geschlossen
    L.box((0.1, 2.6, 2.55), (x1 + 0.05, 0, 1.9), yel, root)
    L.box((0.12, 1.2, 0.8), (x1 + 0.06, 0, 2.3), W["glass"], root)
    for sy in (-0.9, 0.9):
        L.box((0.06, 0.25, 0.25), (x1 + 0.11, sy, 1.2), L.mat((0.95, 0.1, 0.1), 0.3, emit=1.0), root)
    # Räder
    for x in (-4.4, 3.6):
        for sy in (-1, 1):
            L.cyl(0.55, 0.35, (x, sy * 1.2, 0.55), blk, root, rot=(math.pi / 2, 0, 0), seg=18)
            L.cyl(0.25, 0.37, (x, sy * 1.2, 0.55), P((0.75, 0.75, 0.78), 0.3), root, rot=(math.pi / 2, 0, 0),
                  seg=12)
    # Sitze
    for i in range(8):
        x = -3.3 + i * 1.1
        for sy in (-1, 1):
            if sy > 0 and x < -3.2:
                continue
            L.box((0.45, 1.0, 0.18), (x, sy * 0.72, 1.48), seatm, root, bevel=0.05)
            L.box((0.14, 1.0, 0.75), (x + 0.28, sy * 0.72, 1.85), seatm, root, bevel=0.05)
            L.box((0.1, 0.1, 0.45), (x, sy * 0.72, 1.2), blk, root)
    # Fahrersitz + Lenkrad
    L.box((0.5, 0.6, 0.18), (-4.5, -0.75, 1.48), P((0.2, 0.2, 0.22), 0.6), root, bevel=0.05)
    L.box((0.14, 0.6, 0.85), (-4.2, -0.75, 1.9), P((0.2, 0.2, 0.22), 0.6), root, bevel=0.05)
    L.box((0.3, 0.3, 0.5), (-4.5, -0.75, 1.2), blk, root)
    L.cyl(0.22, 0.04, (-5.05, -0.75, 1.95), blk, root, rot=(0, math.radians(60), 0), seg=20)
    W["bus_driver_seat"] = Vector((-4.5, -0.75, 1.57))
    # Falttür (zwei Flügel)
    dm = P((0.98, 0.7, 0.03), 0.35)
    W["bus_doors"] = []
    for hx, sgn in ((dg[0], 1), (dg[1], -1)):
        h = L.empty("bdoor", (hx, 1.3, 0.0), root)
        L.box((0.6, 0.06, 2.4), (sgn * 0.3, 0, 2.0), dm, h)
        L.box((0.45, 0.07, 1.1), (sgn * 0.3, 0, 2.3), W["glass"], h)
        W["bus_doors"].append((h, sgn))
    W["bus"] = root
    W["bus_light"] = L.point_light((0, 0, -300), 0, (1.0, 0.92, 0.75), 0.3)
    W["bus_light"].parent = root
    W["bus_light"].location = (-1.0, 0, 3.0)
    W["bus_light2"] = L.point_light((0, 0, -300), 0, (1.0, 0.92, 0.75), 0.3)
    W["bus_light2"].parent = root
    W["bus_light2"].location = (-4.3, 0, 3.0)


# ------------------------------------------------------------------ Regen
def build_rain(n=320):
    m = L.mat((0.75, 0.82, 0.95), 0.3, emit=0.6, name="rain")
    W["rain"] = [L.box((0.012, 0.012, 0.5), (0, 0, -300), m, None) for _ in range(n)]


# ------------------------------------------------------------------ Figuren
def add_pack(c, col=(0.1, 0.5, 0.6)):
    m = P(col, 0.55)
    parts = [L.box((0.46, 0.2, 0.5), (0, 0.27, 0.86), m, c.body, bevel=0.07),
             L.box((0.34, 0.08, 0.22), (0, 0.39, 0.78), P([x * 0.75 for x in col], 0.55), c.body, bevel=0.03)]
    for sx in (-0.2, 0.2):
        parts.append(L.box((0.07, 0.36, 0.06), (sx, 0.0, 1.09), m, c.body))
    return parts


def build(res=(540, 960), samples=10, fonts=None, texdir=None):
    sc = L.setup({"sign": os.path.join(fonts, "Mont800.ttf")}, res=res, samples=samples)
    sc.render.fps = 30
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 3
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.04
    sc.view_settings.look = "AgX - Punchy"
    sc.cycles.use_light_tree = True
    W["tex"] = lf_tex.build_all(fonts, texdir)
    W["wallcache"] = {}
    sun_rot = (math.radians(40), 0, math.radians(25))
    W["sun"] = L.sun(sun_rot, 5.0, (1.0, 0.95, 0.86), math.radians(2.0))
    BW.sky_world()
    W["glass"] = L.mat((0.12, 0.22, 0.35), 0.08, name="glass")
    W["glass_lit"] = L.mat((1.0, 0.85, 0.55), 0.3, emit=2.5, name="glass_lit")
    W["wood"] = pm("bb_wood", "planks", (0.55, 0.36, 0.2), (0.45, 0.28, 0.15), 3.0, 0.75)
    W["dark_in"] = L.mat((0.04, 0.035, 0.03), 0.9, name="dark_in")
    build_school()
    build_gym()
    build_box()
    build_bus()
    build_rain()
    # Figuren
    W["me"] = WD.make_char("me", (0.78, 0.12, 0.12), (0.15, 0.25, 0.55), (0.2, 0.12, 0.07))
    W["my_pack"] = add_pack(W["me"])
    W["ben"] = WD.make_char("ben", (0.15, 0.6, 0.3), (0.3, 0.3, 0.35), (0.85, 0.45, 0.12), spiky=True,
                            backpack=(0.95, 0.75, 0.1))
    cols = [((0.92, 0.4, 0.65), (0.25, 0.22, 0.4)), ((0.25, 0.5, 0.95), (0.25, 0.25, 0.3)),
            ((0.32, 0.38, 0.55), (0.2, 0.22, 0.3)), ((0.95, 0.75, 0.1), (0.2, 0.25, 0.45)),
            ((0.95, 0.95, 0.95), (0.3, 0.3, 0.35)), ((0.5, 0.8, 0.4), (0.35, 0.25, 0.2)),
            ((1.0, 0.5, 0.2), (0.2, 0.2, 0.3)), ((0.55, 0.35, 0.85), (0.3, 0.3, 0.32)),
            ((0.2, 0.7, 0.7), (0.25, 0.2, 0.35)), ((0.85, 0.3, 0.3), (0.15, 0.15, 0.2))]
    hairs = [(0.35, 0.2, 0.1), (0.15, 0.08, 0.05), (0.55, 0.55, 0.55), (0.85, 0.65, 0.25), (0.1, 0.1, 0.1),
             (0.7, 0.3, 0.1), (0.15, 0.08, 0.05), (0.85, 0.65, 0.25), (0.35, 0.2, 0.1), (0.1, 0.1, 0.1)]
    skins = [(0.93, 0.72, 0.55), (0.62, 0.42, 0.28), (0.88, 0.7, 0.58), (0.45, 0.3, 0.2), (0.85, 0.62, 0.45)]
    W["crowd"] = []
    for i in range(10):
        sh, pa = cols[i]
        c = WD.make_char(f"npc{i}", sh, pa, hairs[i], skin=skins[i % 5],
                         scale=1.25 if i == 2 else R.uniform(0.95, 1.08),
                         cap=(0.85, 0.15, 0.15) if i == 1 else ((0.15, 0.2, 0.35) if i == 2 else None),
                         beard=None,
                         backpack=[(0.3, 0.3, 0.8), None, None, (0.9, 0.3, 0.3), None, (0.3, 0.7, 0.3), None,
                                   (0.9, 0.6, 0.1), None, None][i])
        W["crowd"].append(c)
    mia = W["crowd"][0]
    L.box((0.5, 0.16, 0.62), (0, 0.24, 0.16), P(hairs[0], 0.7), mia.neck, bevel=0.06)     # lange Haare
    for c in [W["me"], W["ben"]] + W["crowd"]:
        c.torch_body.hide_render = True
        BW.add_open_mouth(c)
    W["cam"] = L.camera(30)
    W["cam"].data.dof.use_dof = False
    BW.rbx_finish()
    return sc
