"""Roblox-artiger Look für die Leuchtturm-Welt (eigene Umsetzung, keine Roblox-Assets).

apply(W) läuft nach lt_world.build():
  * abgerundete Kanten (Bevel-Normal) auf allen Plastik-Materialien
  * kräftigere, buntere Grundfarben
  * prozedurale Oberflächen: Ziegel (Leuchtturm, Hauswände), Schindeln (Dächer),
    Holzbretter, Gras mit Sprenkeln, Pflaster, Fels
  * Extra-Requisiten: Laternenpfähle, Zäune, Blumen, Kisten, Bänke
"""
import colorsys
import math
import random

import bpy
from mathutils import Vector

import lt_world as WD

L = WD.L


# ------------------------------------------------------------------ Node-Helfer
def _tri_uv(nt, scale):
    """Weltkoordinaten -> 2D-Koordinate, die auf Wänden (x/y) und Böden passt."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nsep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    nt.links.new(geo.outputs["Normal"], nsep.inputs[0])

    def m(op, a, b, clamp=False):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                nt.links.new(v, n.inputs[i])
        return n.outputs[0]

    ax = m("ABSOLUTE", nsep.outputs["X"], 0)
    ay = m("ABSOLUTE", nsep.outputs["Y"], 0)
    az = m("ABSOLUTE", nsep.outputs["Z"], 0)
    # horizontal: an Wänden mit Normal ~X nimm y, sonst x
    u = m("ADD", m("MULTIPLY", sep.outputs["Y"], ax), m("MULTIPLY", sep.outputs["X"], m("SUBTRACT", 1, ax, True)))
    wall = m("SUBTRACT", 1, az, True)
    v = m("ADD", m("MULTIPLY", sep.outputs["Z"], wall), m("MULTIPLY", sep.outputs["Y"], az))
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(u, comb.inputs[0])
    nt.links.new(v, comb.inputs[1])
    sc = nt.nodes.new("ShaderNodeVectorMath")
    sc.operation = "SCALE"
    nt.links.new(comb.outputs[0], sc.inputs[0])
    sc.inputs["Scale"].default_value = scale
    return sc.outputs[0], ay


def _bevel(nt, b, radius=0.05):
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.inputs["Radius"].default_value = radius
    bev.samples = 6
    nin = b.inputs["Normal"]
    if nin.is_linked:
        src = nin.links[0].from_node
        if src.type == "BUMP":
            nt.links.new(bev.outputs[0], src.inputs["Normal"])
        return
    nt.links.new(bev.outputs[0], nin)


def _boost(col, sat=1.3, val=1.08):
    h, s, v = colorsys.rgb_to_hsv(*col[:3])
    r, g, b = colorsys.hsv_to_rgb(h, min(1, s * sat), min(1, v * val))
    return (r, g, b, 1)


def pattern_mat(name, kind, c1, c2, scale=1.0, rough=0.6, mortar=None, bump=0.25):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    uv, _ = _tri_uv(nt, scale)
    col = None
    hgt = None
    if kind in ("brick", "planks", "shingle"):
        br = nt.nodes.new("ShaderNodeTexBrick")
        nt.links.new(uv, br.inputs["Vector"])
        br.inputs["Color1"].default_value = (*c1, 1)
        br.inputs["Color2"].default_value = (*c2, 1)
        br.inputs["Mortar"].default_value = (*(mortar or [x * 0.55 for x in c1]), 1)
        br.inputs["Scale"].default_value = 1.0
        if kind == "brick":
            br.inputs["Mortar Size"].default_value = 0.025
            br.inputs["Brick Width"].default_value = 0.5
            br.inputs["Row Height"].default_value = 0.25
        elif kind == "planks":
            br.offset = 0.37
            br.inputs["Mortar Size"].default_value = 0.012
            br.inputs["Brick Width"].default_value = 2.2
            br.inputs["Row Height"].default_value = 0.3
        else:
            br.offset = 0.5
            br.inputs["Mortar Size"].default_value = 0.02
            br.inputs["Brick Width"].default_value = 0.4
            br.inputs["Row Height"].default_value = 0.22
        br.inputs["Bias"].default_value = 0.0
        col = br.outputs["Color"]
        hgt = br.outputs["Fac"]
    elif kind in ("grass", "rock", "sand", "cobble"):
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nt.links.new(uv, nz.inputs["Vector"])
        nz.inputs["Scale"].default_value = {"grass": 3.0, "rock": 1.2, "sand": 6.0, "cobble": 2.0}[kind]
        nz.inputs["Detail"].default_value = 3
        vo = nt.nodes.new("ShaderNodeTexVoronoi")
        nt.links.new(uv, vo.inputs["Vector"])
        vo.inputs["Scale"].default_value = {"grass": 14.0, "rock": 2.5, "sand": 30.0, "cobble": 2.4}[kind]
        if kind == "cobble":
            vo.feature = "DISTANCE_TO_EDGE"
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        e = ramp.color_ramp.elements
        e[0].color, e[1].color = (*c2, 1), (*c1, 1)
        mix = nt.nodes.new("ShaderNodeMath")
        mix.operation = "MULTIPLY_ADD"
        nt.links.new(nz.outputs["Fac"], mix.inputs[0])
        mix.inputs[1].default_value = 0.7
        src = vo.outputs["Distance"]
        nt.links.new(src, mix.inputs[2])
        if kind == "cobble":
            e[0].position, e[1].position = 0.02, 0.09
            nt.links.new(vo.outputs["Distance"], ramp.inputs[0])
        else:
            e[0].position, e[1].position = 0.45, 0.75
            nt.links.new(mix.outputs[0], ramp.inputs[0])
        col = ramp.outputs[0]
        hgt = ramp.outputs[0]
    nt.links.new(col, b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    nt.links.new(hgt, bp.inputs["Height"])
    nt.links.new(bp.outputs[0], b.inputs["Normal"])
    _bevel(nt, b, 0.05)
    return m


def _swap(old, new):
    for ob in bpy.data.objects:
        if ob.type == "MESH":
            for slot in ob.material_slots:
                if slot.material == old:
                    slot.material = new


def _mat_of(ob):
    return ob.material_slots[0].material if ob.type == "MESH" and ob.material_slots else None


# ------------------------------------------------------------------ Requisiten
def lamppost(pos, root, k):
    p = L.empty("lamppost", pos, root)
    dark = L.mat((0.1, 0.1, 0.12), 0.35)
    L.cyl(0.12, 3.2, (0, 0, 1.6), dark, p, seg=10)
    L.box((0.5, 0.5, 0.12), (0, 0, 3.25), dark, p, bevel=0.03)
    L.box((0.42, 0.42, 0.5), (0, 0, 3.55), k, p)
    L.box((0.55, 0.55, 0.1), (0, 0, 3.85), dark, p, bevel=0.03)
    return p


def fence(a, b, root, m):
    a, b = Vector(a), Vector(b)
    d = b - a
    n = max(2, int(d.length / 1.1))
    ang = math.atan2(d.y, d.x)
    for i in range(n + 1):
        q = a + d * (i / n)
        L.box((0.18, 0.18, 1.0), (q.x, q.y, q.z + 0.5), m, root, bevel=0.03)
    for h in (0.35, 0.75):
        mid = (a + b) / 2
        L.box((d.length, 0.1, 0.14), (mid.x, mid.y, mid.z + h), m, root, rot=(0, 0, ang), bevel=0.02)


def apply(W, night_lamps=True):
    sc = bpy.context.scene
    sc.view_settings.look = "AgX - Punchy"
    rr = random.Random(11)
    root = W["island"]

    # --- Oberflächen
    grass = pattern_mat("rb_grass", "grass", (0.3, 0.75, 0.12), (0.16, 0.52, 0.06), 1.0, 0.85)
    cliff = pattern_mat("rb_rock", "rock", (0.55, 0.53, 0.5), (0.32, 0.3, 0.29), 1.0, 0.8, bump=0.6)
    _swap(bpy.data.materials["grass"], grass)
    _swap(bpy.data.materials["cliff"], cliff)
    _swap(bpy.data.materials["lhbase"], cliff)
    W["grass_mat"] = grass

    # Leuchtturm: Ziegel rot/weiß
    for i in range(6):
        ob = bpy.data.objects[f"lhseg{i}"]
        red = i % 2
        c1 = (0.85, 0.1, 0.08) if red else (0.95, 0.95, 0.92)
        c2 = (0.7, 0.07, 0.06) if red else (0.85, 0.85, 0.82)
        ob.material_slots[0].material = pattern_mat(f"rb_lh{i}", "brick", c1, c2, 1.6, 0.55,
                                                     mortar=(0.6, 0.58, 0.55), bump=0.15)
    # Häuser: Wände Bretter/Ziegel, Dächer Schindeln
    houses = [o for o in root.children if o.name.startswith("house")]
    cache = {}
    for i, h in enumerate(houses):
        kids = list(h.children)
        wall = _mat_of(kids[0])
        roof = _mat_of(kids[1])
        for ob in kids:
            mt = _mat_of(ob)
            if mt is None:
                continue
            if mt == wall:
                key = ("w", mt.name, i % 2)
                if key not in cache:
                    c = tuple(mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value)[:3]
                    c = _boost(c, 1.4, 1.0)[:3]
                    if i % 2:
                        cache[key] = pattern_mat(f"rb_wall{i}", "planks", c, [x * 0.86 for x in c], 2.4, 0.7)
                    else:
                        cache[key] = pattern_mat(f"rb_wall{i}", "brick", c, [x * 0.85 for x in c], 2.0, 0.7,
                                                 mortar=[x * 0.6 for x in c])
                ob.material_slots[0].material = cache[key]
            elif mt == roof:
                key = ("r", mt.name)
                if key not in cache:
                    c = tuple(mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value)[:3]
                    c = _boost(c, 1.5, 1.35)[:3]
                    cache[key] = pattern_mat(f"rb_roof{i}", "shingle", c, [x * 0.8 for x in c], 2.6, 0.6)
                ob.material_slots[0].material = cache[key]

    # Weg -> Pflaster
    cob = pattern_mat("rb_cobble", "cobble", (0.62, 0.6, 0.56), (0.35, 0.33, 0.31), 1.0, 0.8, bump=0.5)
    wood = pattern_mat("rb_wood", "planks", (0.55, 0.36, 0.2), (0.45, 0.28, 0.15), 3.0, 0.75)
    for ob in root.children:
        mt = _mat_of(ob)
        if mt is None:
            continue
        col = tuple(mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value)[:3] \
            if "Principled BSDF" in mt.node_tree.nodes else None
        if col and abs(col[0] - 0.6) < 0.01 and abs(col[1] - 0.52) < 0.01:
            ob.material_slots[0].material = cob

    # Bäume: rundere, hellere Kronen (Tannen-Stil aus Stufen)
    leaf = L.mat((0.2, 0.62, 0.22), 0.75)
    leaf2 = L.mat((0.14, 0.5, 0.18), 0.75)
    for t in [o for o in root.children if o.name.startswith("tree")]:
        kids = list(t.children)
        for k in kids[1:]:
            k.hide_render = True
        _swap_one(kids[0], wood)
        for j, (r, z) in enumerate(((1.6, 2.4), (1.25, 3.3), (0.85, 4.1), (0.45, 4.8))):
            L.cyl(r, 1.0, (0, 0, z), leaf if j % 2 == 0 else leaf2, t, seg=8, r2=r * 0.55, smooth=False)

    # --- Requisiten im Dorf
    lm, lk = WD.em_mat((1.0, 0.78, 0.45), 8.0, "rb_lamp")
    W["rb_lamp"] = lk
    W.setdefault("windows", []).append(lk)
    for i in range(6):
        t = i / 5
        x, y = -4 + 13 * t, -4 + 10.5 * t
        side = 2.6 if i % 2 else -2.6
        n = Vector((-10.5, 13, 0)).normalized()
        lamppost((x + n.x * side, y + n.y * side, 2.0 + 1.3 * max(0, t - 0.6) / 0.4), root, lm)
    fw = pattern_mat("rb_fence", "planks", (0.92, 0.9, 0.85), (0.82, 0.8, 0.75), 3.0, 0.6)
    fence((-16, -14, 2.0), (-4, -16, 2.0), root, fw)
    fence((-23, 4, 2.0), (-19, 14, 2.0), root, fw)
    crate = pattern_mat("rb_crate", "planks", (0.72, 0.5, 0.28), (0.6, 0.4, 0.22), 3.5, 0.7)
    for (x, y, s) in ((-11, 1.5, 0.8), (-10.2, 1.9, 0.6), (-16, -4, 0.8)):
        L.box((s, s, s), (x, y, 2.0 + s / 2), crate, root, rot=(0, 0, rr.uniform(0, 1)), bevel=0.04)
    flowers = [L.mat(c, 0.5) for c in ((0.95, 0.2, 0.3), (1.0, 0.85, 0.1), (0.6, 0.3, 0.95), (1, 1, 1))]
    stem = L.mat((0.15, 0.5, 0.15), 0.7)
    for i in range(70):
        a = rr.uniform(0, 2 * math.pi)
        rad = rr.uniform(4, 26)
        x, y = math.cos(a) * rad, math.sin(a) * rad
        if (Vector((x, y)) - Vector((10, 10))).length < 10.5:
            continue
        L.box((0.06, 0.06, 0.35), (x, y, 2.17), stem, root)
        L.box((0.2, 0.2, 0.2), (x, y, 2.42), flowers[i % 4], root, rot=(0, 0, a), bevel=0.04)
    bench = wood
    for (x, y, r) in ():
        b = L.empty("bench", (x, y, 2.0), root)
        b.rotation_euler = (0, 0, r)
        L.box((1.8, 0.5, 0.12), (0, 0, 0.5), bench, b, bevel=0.03)
        L.box((1.8, 0.1, 0.5), (0, 0.25, 0.8), bench, b, bevel=0.03)
        for sx in (-0.75, 0.75):
            L.box((0.12, 0.45, 0.5), (sx, 0, 0.25), L.mat((0.1, 0.1, 0.12), 0.4), b)

    # --- Wasser: türkis, glänzend
    sea = bpy.data.materials["seamat"].node_tree.nodes["Principled BSDF"]
    sea.inputs["Roughness"].default_value = 0.08

    # --- alle übrigen Plastik-Materialien: kräftiger + runde Kanten
    for m in bpy.data.materials:
        if not m.use_nodes or m.name.startswith("rb_"):
            continue
        nt = m.node_tree
        b = nt.nodes.get("Principled BSDF")
        if b is None:
            continue
        if m.name in ("seamat",):
            continue
        bc = b.inputs["Base Color"]
        if not bc.is_linked:
            bc.default_value = _boost(bc.default_value)
        _bevel(nt, b, 0.04)
        if b.inputs["Roughness"].default_value > 0.6:
            b.inputs["Roughness"].default_value = 0.6


def _swap_one(ob, m):
    if ob.material_slots:
        ob.material_slots[0].material = m


def day_look(W):
    """Roblox-Tag: kräftiges Blau, starke Sonne."""
    W["world_col"].default_value = (0.12, 0.42, 1.0, 1)
    W["world_str"].default_value = 1.0
    W["moon"].data.energy = 3.2
    W["moon"].data.angle = math.radians(1.5)
    W["sea_color"].default_value = (0.0, 0.3, 0.55, 1)
    W["rb_lamp"].default_value = 0.0
    for k, s in W["fog_alpha"]:
        k.default_value = 0.06


def night_look(W):
    """Roblox-Nacht: hell genug zum Erkennen, satt blau."""
    W["world_col"].default_value = (0.03, 0.06, 0.16, 1)
    W["world_str"].default_value = 1.0
    W["moon"].data.energy = 1.8
    W["moon"].data.color = (0.55, 0.68, 1.0)
    W["sea_color"].default_value = (0.0, 0.07, 0.2, 1)
    W["rb_lamp"].default_value = 8.0
