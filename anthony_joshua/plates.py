"""3D-Hintergrundplatten (Blender/Cycles) für das 2,5D-Video über Anthony Joshua.

  python plates.py <fonts_dir> <outdir> [name ...] [--samples N] [--res WxH]

Je Platte: <out>/<name>.png und <out>/<name>.json (Ankerpunkte: Pixelposition des
Fußpunkts + Pixel pro Meter), optional Ebenen (<name>_<layer>.png, freigestellt),
die vor den Figuren liegen (Gitterstäbe) oder separat bewegt werden (Boxsack).
"""
import json
import math
import os
import random
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "boxer_roulette"))
import lib  # noqa: E402
import look25d as L  # noqa: E402
from lib import (area_light, box, cyl, cyl_between, emission, empty, mat, point_light,  # noqa: E402
                 sign, sphere, spot_light, world_gradient)

R = random.Random(7)
RES = (1080, 1920)
SAMPLES = 24
FONTS = ""
ANCHORS_ONLY = False


# ------------------------------------------------------------------ Materialien
def brick(color, mortar=(0.32, 0.3, 0.27), scale=3.0, name="brick"):
    m = L.grunge(color, dirt=(0.18, 0.12, 0.08), scale=2.0, amount=0.45, bump=0.25, name=name)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    src = b.inputs["Base Color"].links[0].from_socket
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = scale
    br.inputs["Mortar Size"].default_value = 0.018
    br.inputs["Bias"].default_value = 0.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (math.pi / 2, 0, 0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
    dk = nt.nodes.new("ShaderNodeMix")
    dk.data_type = "RGBA"
    dk.inputs["Factor"].default_value = 0.35
    nt.links.new(src, dk.inputs["A"])
    dk.inputs["B"].default_value = (0.05, 0.03, 0.02, 1)
    nt.links.new(src, br.inputs["Color1"])
    nt.links.new(dk.outputs["Result"], br.inputs["Color2"])
    br.inputs["Mortar"].default_value = (*mortar, 1)
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    return m


def stripes(c1=(0.9, 0.65, 0.05), c2=(0.02, 0.02, 0.02), scale=6.0, name="stripes"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = "BANDS"
    wv.bands_direction = "DIAGONAL"
    wv.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.interpolation = "CONSTANT"
    r.color_ramp.elements[0].color = (*c2, 1)
    r.color_ramp.elements[1].position = 0.5
    r.color_ramp.elements[1].color = (*c1, 1)
    nt.links.new(wv.outputs["Fac"], r.inputs[0])
    nt.links.new(r.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.7
    return m


def crowd_mat(scale=2.6, dark=0.16, phones=0.0, tint=(1, 1, 1), name="crowd"):
    """Publikum als Textur: bunte Zellen (Köpfe/Shirts), optional Handylichter."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    v = nt.nodes.new("ShaderNodeTexVoronoi")
    v.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], v.inputs["Vector"])
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    nt.links.new(v.outputs["Color"], mul.inputs["A"])
    mul.inputs["B"].default_value = (dark * tint[0], dark * tint[1], dark * tint[2], 1)
    nt.links.new(mul.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    if phones > 0:
        v2 = nt.nodes.new("ShaderNodeTexVoronoi")
        v2.inputs["Scale"].default_value = scale * 5
        v2.inputs["Randomness"].default_value = 1.0
        nt.links.new(tc.outputs["Object"], v2.inputs["Vector"])
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(v2.outputs["Color"], sep.inputs[0])
        rr = nt.nodes.new("ShaderNodeMath")
        rr.operation = "LESS_THAN"
        rr.inputs[1].default_value = 0.12
        nt.links.new(v2.outputs["Distance"], rr.inputs[0])
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.interpolation = "CONSTANT"
        r.color_ramp.elements[0].color = (0, 0, 0, 1)
        r.color_ramp.elements[1].position = 1 - phones
        r.color_ramp.elements[1].color = (1, 0.95, 0.85, 1)
        nt.links.new(sep.outputs[0], r.inputs[0])
        mm = nt.nodes.new("ShaderNodeMix")
        mm.data_type = "RGBA"
        mm.blend_type = "MULTIPLY"
        mm.inputs["Factor"].default_value = 1.0
        nt.links.new(r.outputs[0], mm.inputs["A"])
        nt.links.new(rr.outputs[0], mm.inputs["B"])
        nt.links.new(mm.outputs["Result"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = 5.0
    return m


def concrete(c=(0.32, 0.3, 0.28), name="concrete", amount=0.5, scale=1.5):
    return L.grunge(c, dirt=(c[0] * 0.4, c[1] * 0.4, c[2] * 0.4), scale=scale, amount=amount, name=name)


# ------------------------------------------------------------------ Rendern
def new_scene():
    lib.setup({"sign": os.path.join(FONTS, "Mont800.ttf")}, res=RES, samples=SAMPLES)
    sc = bpy.context.scene
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 3
    sc.render.image_settings.color_mode = "RGBA"
    return sc


def project(cam, p):
    sc = bpy.context.scene
    W, H = sc.render.resolution_x, sc.render.resolution_y
    v = world_to_camera_view(sc, cam, Vector(p))
    v2 = world_to_camera_view(sc, cam, Vector(p) + Vector((0, 0, 1)))
    return [round(v.x * W, 1), round((1 - v.y) * H, 1), round(abs(v2.y - v.y) * H, 2)]


def dof(cam, focus, fstop):
    if fstop:
        cam.data.dof.use_dof = True
        cam.data.dof.focus_distance = (Vector(focus) - cam.location).length
        cam.data.dof.aperture_fstop = fstop


def render(out, name, cam, anchors, extra=None, layers=None, exclude=()):
    """Rendert Platte + Ebenen; layers: {layername: [objekte]} (nur diese sichtbar, Rest aus)."""
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    data = {k: project(cam, p) for k, p in anchors.items()}
    for k, v in (extra or {}).items():
        data[k] = project(cam, v)
    data["_size"] = list(RES)
    if ANCHORS_ONLY:
        json.dump(data, open(os.path.join(out, name + ".json"), "w"), indent=1)
        return
    meshes = [o for o in sc.objects if o.type in ("MESH", "FONT", "CURVE")]
    layer_objs = set()
    for objs in (layers or {}).values():
        layer_objs |= set(objs)
    for o in meshes:
        o.hide_render = o in layer_objs or o in exclude
    sc.render.film_transparent = False
    sc.render.filepath = os.path.join(out, name + ".png")
    bpy.ops.render.render(write_still=True)
    for lname, objs in (layers or {}).items():
        keep = set(objs)
        for o in meshes:
            o.hide_render = o not in keep or o in exclude
        sc.render.film_transparent = True
        sc.render.filepath = os.path.join(out, f"{name}_{lname}.png")
        bpy.ops.render.render(write_still=True)
    for o in meshes:
        o.hide_render = False
    json.dump(data, open(os.path.join(out, name + ".json"), "w"), indent=1)


def collect(fn):
    """Objekte, die fn() neu anlegt (inkl. Kinder)."""
    before = set(bpy.context.scene.objects)
    fn()
    return [o for o in bpy.context.scene.objects if o not in before]


# ------------------------------------------------------------------ Zelle (Roulette)
def cell_bars(broken):
    m_bar = mat((0.12, 0.12, 0.13), 0.35, 0.9)
    m_frame = L.grunge((0.1, 0.1, 0.11), scale=6, rough=0.5, name="frame")
    box((2.4, 0.3, 0.32), (0, -0.25, 3.2), m_frame)
    box((2.4, 0.3, 0.14), (0, -0.25, 0.07), stripes(scale=5))
    box((2.0, 0.08, 0.08), (0, -0.25, 1.15), m_bar) if not broken else None
    xs = [-0.9 + k * 0.225 for k in range(9)]
    for x in xs:
        if not broken:
            cyl(0.03, 3.0, (x, -0.25, 1.6), m_bar, seg=10)
            continue
        # aufgebogene Stäbe: mittlere Stäbe nach außen gebogen
        d = x / 0.9
        bend = (1 - abs(d)) ** 0.7 * 0.55 * (1 if d >= 0 else -1) if abs(d) > 0.01 else 0.6
        pts = []
        for k in range(11):
            z = 0.12 + k * 0.3
            s = math.sin(math.pi * (z - 0.12) / 3.0) ** 1.4
            pts.append((x + bend * s, -0.25 - 0.25 * s * (1 - abs(d)), z))
        if abs(d) < 0.05:
            # mittlerer Stab abgebrochen
            pts = [(x - 0.05, -0.25, 0.12), (x - 0.25, -0.45, 0.7)]
            cyl_between(pts[0], pts[1], 0.03, m_bar, seg=10)
            cyl_between((x, -0.25, 3.1), (x + 0.2, -0.5, 2.5), 0.03, m_bar, seg=10)
            continue
        for a, b in zip(pts, pts[1:]):
            cyl_between(a, b, 0.03, m_bar, seg=10)
            sphere(0.03, b, m_bar, seg=8, rings=6)


def scene_cell(out):
    new_scene()
    world_gradient((0.02, 0.004, 0.004), (0.03, 0.005, 0.005), 1.0)
    box((2.4, 0.2, 4.4), (0, 1.3, 2.2), brick((0.2, 0.17, 0.16), scale=4.0, name="cellwall"))
    box((2.4, 3.2, 0.2), (0, 0.0, -0.1), concrete((0.2, 0.19, 0.18), "cfloor"))
    box((2.4, 3.2, 0.2), (0, 0.0, 3.45), concrete((0.08, 0.08, 0.08), "cceil"))
    for sx in (-1, 1):
        box((0.36, 1.8, 4.4), (sx * 1.2, 0.35, 2.2), concrete((0.16, 0.15, 0.15), "pillar", scale=3))
    # Pritsche + Decke
    box((1.0, 0.5, 0.08), (0.45, 1.0, 0.55), mat((0.15, 0.15, 0.16), 0.4, 0.8))
    box((0.95, 0.45, 0.06), (0.45, 1.0, 0.62), L.grunge((0.3, 0.3, 0.33), scale=8, name="blanket"))
    for x in (0.0, 0.9):
        box((0.05, 0.05, 0.55), (x, 1.0, 0.27), mat((0.15, 0.15, 0.16), 0.4, 0.8))
    point_light((0, 0.6, 3.1), 60, (1, 0.75, 0.55), radius=0.1)
    area_light((0, -3.5, 3.6), (0, 0.5, 1.2), 110, 2.5, (1, 0.15, 0.1))
    area_light((0, -4, 2.0), (0, 0.5, 1.2), 60, 3, (0.9, 0.85, 0.8))
    area_light((0, -3, 0.3), (0, 0.5, 1.5), 60, 2.0, (0.6, 0.65, 1.0))
    cam = lib.camera(50)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.4 * RES[1] / RES[0]
    lib.look(cam, (0, -9, 1.85), (0, 0, 1.85))
    bars = collect(lambda: cell_bars(False))
    broken = collect(lambda: cell_bars(True))
    render(out, "cell", cam, {"in": (0, 0.45, 0), "out": (0, -0.75, 0)}, layers={"bars": bars}, exclude=broken)
    if ANCHORS_ONLY:
        return
    for o in broken:
        o.hide_render = False
    sc = bpy.context.scene
    for o in sc.objects:
        o.hide_render = o.type in ("MESH", "FONT") and o not in broken
    sc.render.film_transparent = True
    sc.render.filepath = os.path.join(out, "cell_broken.png")
    bpy.ops.render.render(write_still=True)


# ------------------------------------------------------------------ Watford
def house_row(y, x0, x1, levels=3, col=(0.42, 0.18, 0.1), lit=0.3):
    m_b = brick(col, scale=5.0, name="hbrick")
    m_win = mat((0.04, 0.05, 0.07), 0.15, 0.3)
    m_lit = emission((1.0, 0.72, 0.4), 0.7)
    m_frame = mat((0.85, 0.85, 0.82), 0.5)
    h = levels * 2.8 + 0.6
    box((x1 - x0, 6, h), ((x0 + x1) / 2, y + 3, h / 2), m_b)
    box((x1 - x0 + 0.4, 6.4, 0.3), ((x0 + x1) / 2, y + 3, h + 0.15), mat((0.12, 0.12, 0.13), 0.7))
    x = x0 + 0.9
    while x < x1 - 0.9:
        for lv in range(levels):
            z = 1.4 + lv * 2.8
            box((1.1, 0.1, 1.3), (x, y - 0.03, z), m_frame)
            box((0.95, 0.1, 1.15), (x, y - 0.06, z), m_lit if R.random() < lit else m_win)
        x += 2.0


def scene_watford(out):
    new_scene()
    world_gradient((0.95, 0.55, 0.3), (0.25, 0.3, 0.45), 0.9, mid=(0.8, 0.5, 0.4))
    box((60, 4, 0.2), (0, -1, -0.1), L.tiles((0.4, 0.39, 0.37), scale=1.2, name="pave"))
    box((60, 8, 0.18), (0, -7, -0.12), L.grunge((0.08, 0.08, 0.09), scale=2, rough=0.6, name="road"))
    box((60, 0.25, 0.14), (0, -3.0, 0.0), concrete((0.45, 0.44, 0.42), "kerb"))
    house_row(6.0, -12, 12, 2, (0.36, 0.14, 0.08), 0.2)
    house_row(16.0, -30, -2, 5, (0.4, 0.2, 0.12), 0.2)
    for x, h in ((-4, 7), (-1.5, 9), (3.5, 8), (6, 6.5)):
        cyl(0.18, h * 0.5, (x, 4.5, h * 0.25), mat((0.08, 0.05, 0.03), 0.8))
        sphere(h * 0.22, (x, 4.5, h * 0.62), L.grunge((0.12, 0.2, 0.06), scale=4, name="tree"), scale=(1, 1, 0.9))
    # Zaun, Laterne, Mülltonne
    m_rail = mat((0.08, 0.1, 0.09), 0.4, 0.6)
    for x in [k * 0.25 for k in range(-40, 41)]:
        cyl(0.012, 1.0, (x, 1.4, 0.5), m_rail, seg=6)
    box((20, 0.04, 0.05), (0, 1.4, 0.95), m_rail)
    cyl(0.06, 5.0, (2.1, 0.9, 2.5), mat((0.1, 0.1, 0.1), 0.4, 0.7))
    box((0.5, 0.25, 0.15), (2.1, 0.75, 5.0), mat((0.1, 0.1, 0.1), 0.4, 0.7))
    box((0.4, 0.2, 0.05), (2.1, 0.7, 4.92), emission((1, 0.7, 0.35), 15))
    point_light((2.1, 0.6, 4.8), 400, (1, 0.65, 0.35), radius=0.15)
    box((0.6, 0.6, 1.1), (-1.9, 1.0, 0.55), L.grunge((0.12, 0.25, 0.12), scale=6, name="bin"))
    lib.sun((math.radians(78), 0, math.radians(-35)), 2.5, (1.0, 0.62, 0.35), angle=0.1)
    area_light((0, -8, 4), (0, 1, 1.3), 300, 6, (0.7, 0.75, 1.0))
    cam = lib.camera(30)
    lib.look(cam, (0.2, -7.2, 1.35), (0.1, 1.0, 2.0))
    dof(cam, (0, 0, 1), 2.8)
    render(out, "watford", cam, {"L": (-0.85, -0.2, 0), "R": (0.75, -0.2, 0), "C": (0, -0.2, 0),
                                  "farL": (-2.3, -0.2, 0), "farR": (2.6, -0.2, 0)})


# ------------------------------------------------------------------ Boxclub
def room(sign_text, wall_low=(0.05, 0.24, 0.21), wall_up=(0.45, 0.38, 0.26), lamps=True,
         window=True):
    lib.world_gradient((0.5, 0.42, 0.3), (0.5, 0.42, 0.3), 0.06)
    box((14, 10, 0.2), (0, 0, -0.1), L.grunge((0.42, 0.33, 0.3), dirt=(0.2, 0.16, 0.13), scale=1.5,
                                               amount=0.5, name="floor"))
    box((14, 0.3, 1.3), (0, 3.0, 0.65), L.chipped(wall_low, (0.55, 0.5, 0.4), scale=2.5, name="wl"))
    box((14, 0.32, 0.08), (0, 2.99, 1.32), mat((0.05, 0.13, 0.12), 0.5))
    wu = L.grunge(wall_up, dirt=(0.18, 0.14, 0.09), scale=1.8, amount=0.55, name="wu")
    box((14, 0.3, 3.2), (0, 3.0, 2.9), wu)
    box((0.3, 10, 4.5), (-4.2, 0, 2.25), wu)
    box((0.3, 10, 4.5), (4.2, 0, 2.25), wu)
    box((14, 10, 0.2), (0, 0, 4.4), L.grunge((0.35, 0.3, 0.22), dirt=(0.12, 0.1, 0.07), scale=1.2,
                                              amount=0.6, name="ceil"))
    if window:
        for wx in (-2.6, 2.6):
            box((1.5, 0.05, 1.4), (wx, 2.84, 2.5), emission((1.0, 0.85, 0.6), 1.6))
            box((1.7, 0.1, 0.12), (wx, 2.8, 1.75), L.grunge((0.6, 0.58, 0.52), scale=4, name="sill"))
            for b in range(6):
                cyl(0.025, 1.4, (wx - 0.6 + b * 0.24, 2.78, 2.5), mat((0.15, 0.15, 0.15), 0.4, 0.8))
    if lamps:
        for lx, ly in ((-1.4, 0.2), (1.6, 1.4)):
            cyl_between((lx, ly, 4.5), (lx, ly, 3.4), 0.01, mat((0.1, 0.1, 0.1)))
            cyl(0.3, 0.25, (lx, ly, 3.3), L.grunge((0.2, 0.35, 0.3), scale=8, name="shade"), r2=0.05)
            sphere(0.08, (lx, ly, 3.15), emission((1, 0.8, 0.5), 40))
            point_light((lx, ly, 3.05), 300, (1, 0.7, 0.4), radius=0.08)
    area_light((-1.5, -5, 3.2), (0, 1, 0.8), 110, 2.5, (1, 0.85, 0.65))
    area_light((0, 2.5, 3.0), (0, -1, 0.5), 70, 3, (1, 0.8, 0.55))
    if sign_text:
        sign(sign_text, (0.0, 2.83, 2.95), 2.9, 0.42, (0.06, 0.05, 0.04), (1, 0.85, 0.4), size=0.22,
             border=(0.6, 0.45, 0.2))


def scene_gym(out):
    new_scene()
    room(None)
    sign("FINCHLEY ABC", (0.0, 2.83, 2.45), 2.6, 0.4, (0.06, 0.05, 0.04), (1, 0.85, 0.4), size=0.21,
         border=(0.6, 0.45, 0.2))
    wood = L.grunge((0.38, 0.22, 0.1), scale=6, amount=0.3, name="wood")
    box((2.0, 0.45, 0.08), (-2.4, 2.4, 0.45), wood)
    for bx in (-3.2, -1.6):
        box((0.08, 0.4, 0.45), (bx, 2.4, 0.22), wood)
    box((0.9, 0.03, 1.2), (-2.4, 2.84, 1.95), L.grunge((0.85, 0.8, 0.65), dirt=(0.5, 0.42, 0.3), scale=5,
                                                        name="poster"))
    sign("BOXING", (-2.4, 2.82, 2.3), 0.8, 0.18, (0.55, 0.06, 0.04), (1, 0.95, 0.8), size=0.1)
    # Seilchen/Handschuhe an der Wand
    for k, x in enumerate((2.0, 2.3, 2.6)):
        sphere(0.12, (x, 2.78, 1.9), mat((0.6, 0.04, 0.03) if k != 1 else (0.05, 0.1, 0.5), 0.4))
    # Ring-Ecke hinten links
    box((2.2, 2.0, 0.5), (-3.2, 1.6, 0.25), mat((0.1, 0.12, 0.3), 0.6))
    for z in (0.95, 1.35):
        cyl_between((-2.1, 0.6, z), (-2.1, 2.6, z), 0.025, mat((0.7, 0.05, 0.05), 0.4))
    cyl(0.06, 1.4, (-2.1, 0.6, 0.9), mat((0.1, 0.1, 0.1), 0.4))

    def bag():
        cyl_between((1.05, 0.55, 4.4), (1.05, 0.55, 3.55), 0.012, mat((0.2, 0.2, 0.2), 0.4, 1.0))
        cyl(0.27, 1.15, (1.05, 0.55, 2.95), L.grunge((0.55, 0.05, 0.03), dirt=(0.2, 0.05, 0.03), scale=5,
                                                     rough=0.5, name="bag"))
        cyl(0.275, 0.08, (1.05, 0.55, 3.45), mat((0.05, 0.05, 0.05), 0.4))
    bagobjs = collect(bag)
    for o in bagobjs:
        o.location.z -= 1.2
    cam = lib.camera(28)
    lib.look(cam, (0.0, -5.0, 1.75), (-0.05, 0.8, 1.35))
    dof(cam, (0, 0.4, 1.2), 2.2)
    render(out, "gym", cam, {"aj": (0.38, 0.4, 0), "coach": (-0.9, 0.2, 0)},
           extra={"bagpivot": (1.05, 0.55, 3.2)}, layers={"bag": bagobjs})


# ------------------------------------------------------------------ Zelle 2009
def scene_cell2009(out):
    new_scene()
    world_gradient((0.1, 0.1, 0.12), (0.1, 0.1, 0.12), 0.1)
    wall = L.chipped((0.55, 0.55, 0.5), (0.35, 0.33, 0.3), scale=2.0, name="cw")
    box((5, 3.5, 0.2), (0, 0.8, -0.1), concrete((0.3, 0.3, 0.3), "cf"))
    box((5, 0.3, 3.6), (0, 2.3, 1.8), wall)
    box((0.3, 3.5, 3.6), (-2.0, 0.8, 1.8), wall)
    box((0.3, 3.5, 3.6), (2.0, 0.8, 1.8), wall)
    box((5, 3.5, 0.2), (0, 0.8, 3.6), concrete((0.25, 0.25, 0.25), "cc"))
    box((5, 0.31, 1.1), (0, 2.29, 0.55), L.grunge((0.2, 0.22, 0.24), scale=3, name="cwl"))
    # Fenster mit Gitter
    box((0.8, 0.1, 0.5), (0.6, 2.16, 2.7), emission((0.8, 0.88, 1.0), 4.0))
    for k in range(5):
        cyl(0.02, 0.5, (0.3 + k * 0.15, 2.1, 2.7), mat((0.1, 0.1, 0.1), 0.4, 0.8))
    spot_light((0.6, 3.6, 3.2), (-0.2, 0.6, 0), 800, (0.8, 0.88, 1.0), angle=0.5, blend=0.3, radius=0.05)
    # Pritsche
    m_m = mat((0.18, 0.2, 0.22), 0.4, 0.8)
    box((1.9, 0.75, 0.08), (-0.75, 1.75, 0.45), m_m)
    box((1.85, 0.7, 0.12), (-0.75, 1.75, 0.55), L.grunge((0.35, 0.37, 0.4), scale=6, name="matt"))
    for x in (-1.65, 0.15):
        box((0.06, 0.06, 0.45), (x, 1.45, 0.22), m_m)
    # Toilette, Tür
    cyl(0.2, 0.42, (1.45, 1.8, 0.21), mat((0.75, 0.75, 0.75), 0.2, 0.9))
    box((0.04, 0.9, 2.1), (1.84, 0.4, 1.05), mat((0.2, 0.22, 0.25), 0.5, 0.7))
    point_light((0, 0.6, 3.3), 80, (1, 0.9, 0.75), radius=0.2)
    area_light((0, -4, 2.5), (0, 1, 1), 90, 3, (0.85, 0.9, 1.0))
    cam = lib.camera(26)
    lib.look(cam, (0.05, -4.2, 1.45), (-0.2, 1.2, 1.05))
    dof(cam, (-0.5, 1.4, 0.8), 2.2)
    render(out, "cell2009", cam, {"seat": (-0.55, 1.45, 0.61), "floor": (-0.55, 1.2, 0)})


# ------------------------------------------------------------------ Gefängnistor
def scene_gate(out):
    new_scene()
    world_gradient((0.55, 0.56, 0.58), (0.35, 0.38, 0.45), 1.0)
    box((60, 30, 0.2), (0, 5, -0.1), L.grunge((0.2, 0.2, 0.21), scale=1.0, rough=0.35, name="wet"))
    m_w = concrete((0.42, 0.41, 0.38), "pw", amount=0.6, scale=1.0)
    box((30, 1.0, 6.0), (0, 4.0, 3.0), m_w)
    box((3.4, 1.1, 4.0), (0, 3.95, 2.0), mat((0.05, 0.05, 0.05), 0.8))  # Tor-Öffnung
    for sx in (-1, 1):
        box((1.6, 0.1, 3.8), (sx * 2.45, 3.4, 1.9), L.grunge((0.15, 0.2, 0.25), scale=5, rough=0.4, name="gate"))
    box((4.2, 1.2, 0.8), (0, 3.9, 4.4), concrete((0.3, 0.3, 0.3), "lintel"))
    # Stacheldraht
    m_wire = mat((0.3, 0.3, 0.3), 0.3, 1.0)
    for k in range(80):
        x = -15 + k * 0.38
        bpy.ops.mesh.primitive_torus_add(major_radius=0.22, minor_radius=0.012, location=(x, 4.0, 6.25),
                                         rotation=(0, math.pi / 2, 0.3))
        bpy.context.object.data.materials.append(m_wire)
    cyl(0.07, 6, (3.6, 2.6, 3), mat((0.1, 0.1, 0.1), 0.4, 0.8))
    box((0.8, 0.3, 0.2), (3.6, 2.4, 6.0), mat((0.1, 0.1, 0.1), 0.4, 0.8))
    lib.sun((math.radians(60), 0, math.radians(20)), 1.5, (0.9, 0.92, 1.0), angle=0.3)
    area_light((0, -6, 4), (0, 2, 1.5), 300, 6, (0.9, 0.92, 1.0))
    cam = lib.camera(30)
    lib.look(cam, (0.1, -6.0, 1.5), (0, 2.0, 1.9))
    dof(cam, (0, 0, 1), 3.5)
    render(out, "gate", cam, {"gate": (0.0, 2.6, 0), "C": (0.1, 0.0, 0), "near": (0.15, -1.2, 0)})


# ------------------------------------------------------------------ Nacht, Polizei
def car(x, y, col, police=False, rot=0.0):
    root = empty("car", (x, y, 0))
    root.rotation_euler = (0, 0, rot)
    body = L.grunge(col, scale=4, rough=0.25, amount=0.15, bump=0.02, name="carbody")
    box((4.2, 1.8, 0.75), (0, 0, 0.65), body, root, bevel=0.12)
    box((2.3, 1.6, 0.6), (-0.2, 0, 1.25), body, root, bevel=0.15)
    glass = mat((0.02, 0.03, 0.05), 0.05, 0.5)
    box((2.1, 1.62, 0.45), (-0.2, 0, 1.25), glass, root)
    for wx in (-1.35, 1.35):
        for wy in (-0.9, 0.9):
            cyl(0.36, 0.25, (wx, wy, 0.36), mat((0.03, 0.03, 0.03), 0.6), root, rot=(math.pi / 2, 0, 0))
    for wy in (-0.6, 0.6):
        box((0.06, 0.3, 0.15), (2.1, wy, 0.75), emission((1, 0.95, 0.8), 6), root)
        box((0.06, 0.3, 0.12), (-2.1, wy, 0.8), emission((1, 0.05, 0.02), 4), root)
    if police:
        # Battenburg-Streifen
        for k in range(14):
            c = (0.05, 0.15, 0.85) if k % 2 == 0 else (0.95, 0.8, 0.05)
            box((0.3, 1.82, 0.22), (-1.95 + k * 0.3, 0, 0.62), mat(c, 0.35), root)
        box((1.2, 0.3, 0.12), (-0.2, 0, 1.62), mat((0.1, 0.1, 0.1), 0.4), root)
        for k, c in enumerate(((0.1, 0.3, 1.0), (0.1, 0.3, 1.0))):
            box((0.5, 0.28, 0.1), (-0.5 + k * 0.6, 0, 1.72), emission(c, 25), root)
        point_light((x - 0.2, y, 2.2), 600, (0.15, 0.3, 1.0), radius=0.2)
    return root


def scene_night(out):
    new_scene()
    world_gradient((0.02, 0.03, 0.06), (0.01, 0.015, 0.04), 1.0)
    box((60, 30, 0.2), (0, 5, -0.1), L.grunge((0.06, 0.06, 0.07), scale=1.5, rough=0.18, amount=0.4,
                                               name="wetroad"))
    house_row(7.0, -14, 14, 3, (0.3, 0.12, 0.07), 0.45)
    car(-2.6, 2.6, (0.05, 0.05, 0.06), rot=0.0)
    car(3.0, 3.4, (0.9, 0.9, 0.9), police=True, rot=0.15)
    for x in (-4.0, 4.5):
        cyl(0.06, 5.0, (x, 3.6, 2.5), mat((0.1, 0.1, 0.1), 0.4, 0.7))
        box((0.4, 0.2, 0.05), (x, 3.4, 4.92), emission((1, 0.6, 0.25), 20))
        point_light((x, 3.3, 4.8), 700, (1, 0.55, 0.2), radius=0.15)
    area_light((0, -6, 3), (0, 1, 1.2), 60, 4, (0.5, 0.6, 1.0))
    cam = lib.camera(28)
    lib.look(cam, (0.0, -6.0, 1.5), (0, 1.5, 1.5))
    dof(cam, (0, 0, 1), 2.0)
    render(out, "night", cam, {"aj": (-0.75, -0.1, 0), "cop": (0.75, 0.0, 0)},
           extra={"blue": (2.8, 3.4, 1.75)})


# ------------------------------------------------------------------ Ringe
def ring(canvas=(0.3, 0.3, 0.3), ropes=((0.8, 0.04, 0.04), (0.92, 0.92, 0.92), (0.05, 0.12, 0.6)),
         apron=(0.04, 0.05, 0.12), logo=None):
    box((6.4, 6.4, 1.0), (0, 0, 0.5), L.grunge(apron, scale=3, amount=0.2, name="apron"))
    box((6.0, 6.0, 0.06), (0, 0, 1.03), L.grunge(canvas, dirt=(canvas[0] * 0.6, canvas[1] * 0.6, canvas[2] * 0.6),
                                                 scale=1.0, amount=0.3, rough=0.8, bump=0.04, name="canvas"))
    if logo:
        cyl(0.55, 0.01, (0, 2.0, 1.065), mat(logo, 0.7), seg=48)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl(0.09, 1.7, (sx * 2.95, sy * 2.95, 1.9), mat((0.12, 0.12, 0.14), 0.4, 0.8))
            box((0.24, 0.24, 1.0), (sx * 2.82, sy * 2.82, 1.9),
                mat(ropes[0] if sx * sy > 0 else ropes[2], 0.5), rot=(0, 0, math.pi / 4))
    for k, z in enumerate((1.4, 1.75, 2.1, 2.45)):
        col = ropes[k % 3]
        for a, b in [((2.95, -2.95), (2.95, 2.95)), ((2.95, 2.95), (-2.95, 2.95)), ((-2.95, 2.95), (-2.95, -2.95))]:
            cyl_between((a[0], a[1], z), (b[0], b[1], z), 0.035, mat(col, 0.4), seg=8)


def bowl(depth0=8.0, steps=26, step_d=1.1, step_h=0.75, width=90, crowd=None, structure=(0.015, 0.015, 0.018),
         phones=0.0, upper=True):
    m_tier = mat(structure, 0.8)
    cm = crowd or crowd_mat(phones=phones)
    for k in range(steps):
        y = depth0 + k * step_d
        z = 0.4 + k * step_h
        box((width, step_d, 0.25), (0, y, z - 0.12), m_tier)
        box((width, step_d * 0.8, 0.55), (0, y + 0.1, z + 0.25), cm)
    if upper:
        y0 = depth0 + steps * step_d + 2
        z0 = 0.4 + steps * step_h + 3
        box((width, 0.8, 2.2), (0, y0 - 1.5, z0 - 1.5), mat((0.02, 0.02, 0.025), 0.8))
        for k in range(18):
            y = y0 + k * step_d
            z = z0 + k * step_h * 1.1
            box((width, step_d, 0.25), (0, y, z - 0.12), m_tier)
            box((width, step_d * 0.8, 0.55), (0, y + 0.1, z + 0.25), cm)


def lights_rig(color=(1, 0.95, 0.88), energy=1500, spots=None):
    box((5, 5, 0.25), (0, 0, 8.5), mat((0.05, 0.05, 0.05), 0.4))
    for x in (-2, -1, 0, 1, 2):
        for y in (-2, 2):
            box((0.4, 0.3, 0.1), (x, y, 8.33), emission(color, 6))
    area_light((0, 0, 8.2), (0, 0, 0), energy, 5, color)
    area_light((0, -8, 4.5), (0, 0, 2), energy * 0.25, 6, (0.95, 0.95, 1.0))
    for k, c in enumerate(spots or []):
        a = (k + 0.5) / len(spots) * math.pi
        spot_light((14 * math.cos(a), 6 + 6 * math.sin(a), 16), (0, 3, 1), 4000, c, angle=0.25, blend=0.4)


def screen(text_, loc, w=4.0, h=2.2, col=(0.15, 0.2, 0.6)):
    box((w + 0.2, 0.3, h + 0.2), loc, mat((0.03, 0.03, 0.03), 0.4))
    box((w, 0.05, h), (loc[0], loc[1] - 0.16, loc[2]), emission(col, 2.0))
    lib.text(text_, h * 0.32, (loc[0], loc[1] - 0.2, loc[2]), emission((1, 1, 1), 5), extrude=0.002)


def scene_ring(out, name, kind="arena", canvas=(0.32, 0.32, 0.34), ropes=None, world=(0.01, 0.01, 0.02),
               rig=(1, 0.95, 0.88), spots=None, crowd_tint=(1, 1, 1), phones=0.0, roof=False, banner=None,
               screen_col=(0.15, 0.2, 0.6), sky=None, palms=False, logo=None, fstop=2.0, apron=(0.04, 0.05, 0.12)):
    new_scene()
    if sky:
        world_gradient(sky[0], sky[1], 1.0)
    else:
        world_gradient(world, world, 1.0)
    box((120, 120, 0.2), (0, 0, -0.1), mat((0.03, 0.03, 0.035), 0.8))
    ring(canvas, ropes or ((0.8, 0.04, 0.04), (0.92, 0.92, 0.92), (0.05, 0.12, 0.6)), apron=apron, logo=logo)
    cm = crowd_mat(phones=phones, tint=crowd_tint)
    # Ringside-Reihen
    for k in range(4):
        box((30, 0.6, 0.5), (0, 4.6 + k * 0.9, 0.25), cm)
    if kind == "stadium":
        bowl(depth0=10, steps=30, step_d=1.3, step_h=0.85, crowd=cm, upper=True)
        # Dachkante mit Flutlicht
        zr = 0.4 + 30 * 0.85 + 3 + 18 * 0.85 * 1.1 + 4
        box((120, 3, 1.5), (0, 10 + 30 * 1.3 + 22, zr), mat((0.04, 0.04, 0.05), 0.5))
        for k in range(-8, 9):
            box((2.0, 0.2, 0.8), (k * 6, 10 + 30 * 1.3 + 20.4, zr - 1.0), emission((1, 0.97, 0.9), 12))
        if roof:
            for k in range(-6, 7):
                cyl_between((k * 9, 8, zr + 18), (k * 9, 80, zr + 2), 0.4, mat((0.6, 0.6, 0.62), 0.4, 0.8))
            box((140, 90, 0.5), (0, 44, zr + 12), L.grunge((0.08, 0.08, 0.1), scale=0.3, name="roof"),
                rot=(math.radians(-12), 0, 0))
    else:
        bowl(depth0=7.0, steps=14, step_d=1.1, step_h=0.7, crowd=cm, upper=False)
        if kind == "arena":
            box((80, 2, 12), (0, 7 + 14 * 1.1 + 3, 6), mat((0.02, 0.02, 0.025), 0.8))
            box((80, 40, 0.5), (0, 10, 16), mat((0.02, 0.02, 0.025), 0.8))
        screen(banner or "", (0, 9.5, 11.0), col=screen_col)
    if palms:
        for x, y in ((-9, 20), (-14, 28), (10, 22), (16, 30), (-6, 34), (7, 36)):
            h = R.uniform(9, 13)
            cyl(0.25, h, (x, y, h / 2), mat((0.02, 0.015, 0.01), 0.8), r2=0.18)
            for k in range(8):
                a = k / 8 * 2 * math.pi
                cyl_between((x, y, h), (x + 2.6 * math.cos(a), y + 2.6 * math.sin(a), h - 1.0), 0.18,
                            mat((0.01, 0.015, 0.01), 0.8), seg=4)
    if banner and kind == "stadium":
        sign(banner, (0, 9.4, 1.6), 9.0, 1.0, (0.04, 0.04, 0.08), (1, 1, 1), size=0.55)
    lights_rig(rig, 700, spots)
    cam = lib.camera(18)
    lib.look(cam, (0.0, -2.75, 2.3), (0, 1.0, 2.55))
    dof(cam, (0, 0.3, 2.0), fstop)
    render(out, name, cam, {"L": (-0.75, 0.25, 1.06), "R": (0.75, 0.25, 1.06), "C": (0, 0.3, 1.06),
                            "ref": (0.05, 1.3, 1.06), "Lfar": (-0.62, 0.95, 1.06), "Rfar": (0.62, 0.95, 1.06),
                            "C2": (0.0, 1.0, 1.06), "ref2": (0.05, 2.1, 1.06)},
           extra={"outR": (3.6, 0.3, 2.6), "outL": (-3.6, 0.3, 2.6)})


# ------------------------------------------------------------------ Podium, Presse, Spot
def scene_podium(out):
    new_scene()
    world_gradient((0.02, 0.01, 0.03), (0.02, 0.01, 0.03), 1.0)
    box((60, 30, 0.2), (0, 5, -0.1), L.grunge((0.08, 0.06, 0.1), scale=2, rough=0.4, name="pfloor"))
    wall = L.grunge((0.45, 0.05, 0.35), dirt=(0.2, 0.02, 0.2), scale=1.5, amount=0.3, name="pwall")
    box((30, 0.3, 8), (0, 3.0, 4), wall)
    for k, c in enumerate(((0.05, 0.3, 0.75), (0.95, 0.5, 0.05), (0.1, 0.55, 0.2))):
        box((30, 0.32, 0.35), (0, 2.95, 1.0 + k * 0.4), mat(c, 0.5))
    sign("LONDON 2012", (0, 2.8, 4.0), 4.2, 0.8, (0.08, 0.02, 0.1), (1, 0.85, 0.2), size=0.5,
         border=(0.95, 0.7, 0.2))
    pm = L.grunge((0.9, 0.88, 0.85), scale=4, amount=0.15, name="pod")
    for x, h, num in ((0, 0.75, "1"), (-1.25, 0.5, "2"), (1.25, 0.35, "3")):
        box((1.2, 1.0, h), (x, 0.8, h / 2), pm)
        lib.text(num, 0.3, (x, 0.29, h / 2), mat((0.3, 0.05, 0.3), 0.5), extrude=0.01)
    spot_light((0, -3, 7), (0, 0.8, 1.0), 3000, (1, 0.95, 0.85), angle=0.5, blend=0.5)
    area_light((0, -6, 3), (0, 1, 1.5), 250, 5, (0.8, 0.8, 1.0))
    point_light((-3, 2.2, 6), 800, (0.9, 0.3, 1.0))
    point_light((3, 2.2, 6), 800, (0.2, 0.5, 1.0))
    cam = lib.camera(24)
    lib.look(cam, (0, -5.2, 1.6), (0, 1.0, 1.65))
    dof(cam, (0, 0.8, 1.2), 2.5)
    render(out, "podium", cam, {"p1": (0, 0.8, 0.75), "p2": (-1.25, 0.8, 0.5), "p3": (1.25, 0.8, 0.35)})


def scene_desk(out):
    new_scene()
    world_gradient((0.01, 0.01, 0.01), (0.01, 0.01, 0.01), 1.0)
    box((6, 6, 0.1), (0, 0, -0.05), L.grunge((0.3, 0.17, 0.08), scale=5, amount=0.4, rough=0.45, name="desk"))
    sphere(0.2, (1.3, 1.6, 0.12), mat((0.9, 0.9, 0.88), 0.2))  # Tasse
    spot_light((0.5, -0.5, 4), (0, 0, 0), 900, (1, 0.8, 0.55), angle=0.9, blend=0.8, radius=0.3)
    cam = lib.camera(35)
    lib.look(cam, (0, -0.2, 3.4), (0, 0, 0))
    render(out, "desk", cam, {"C": (0, 0, 0)})


def scene_spot(out):
    new_scene()
    world_gradient((0.003, 0.003, 0.004), (0.003, 0.003, 0.004), 1.0)
    box((60, 60, 0.2), (0, 0, -0.1), concrete((0.25, 0.24, 0.23), "sf", amount=0.5))
    bowl(depth0=6.0, steps=10, step_d=1.1, step_h=0.7, crowd=crowd_mat(phones=0.03, dark=0.03), upper=False)
    spot_light((0, -0.5, 9), (0, 0.4, 0), 6000, (1, 0.93, 0.8), angle=0.32, blend=0.25, radius=0.05)
    cam = lib.camera(26)
    lib.look(cam, (0, -5.0, 1.5), (0, 1.0, 1.45))
    dof(cam, (0, 0.4, 1.0), 2.0)
    render(out, "spot", cam, {"C": (0, 0.4, 0)})


SCENES = {
    "cell": scene_cell,
    "watford": scene_watford,
    "gym": scene_gym,
    "cell2009": scene_cell2009,
    "gate": scene_gate,
    "night": scene_night,
    "olympic": lambda o: scene_ring(o, "olympic", "arena", canvas=(0.15, 0.28, 0.5), world=(0.04, 0.02, 0.06),
                                    ropes=((0.9, 0.1, 0.4), (0.95, 0.95, 0.95), (0.1, 0.3, 0.9)),
                                    rig=(1, 0.97, 0.95), spots=[(0.9, 0.2, 0.7), (0.3, 0.4, 1.0), (0.9, 0.2, 0.7)],
                                    crowd_tint=(1.2, 0.9, 1.2), banner="LONDON 2012", screen_col=(0.5, 0.05, 0.4),
                                    apron=(0.4, 0.05, 0.35)),
    "debut": lambda o: scene_ring(o, "debut", "arena", world=(0.005, 0.005, 0.008),
                                  ropes=((0.05, 0.05, 0.05), (0.8, 0.05, 0.05), (0.05, 0.05, 0.05)),
                                  spots=[(1, 0.5, 0.2), (1, 0.85, 0.6), (1, 0.5, 0.2)], banner="PROFI-DEBÜT",
                                  screen_col=(0.5, 0.1, 0.02), apron=(0.05, 0.05, 0.05), logo=(0.6, 0.05, 0.05)),
    "wembley": lambda o: scene_ring(o, "wembley", "stadium", sky=((0.02, 0.03, 0.08), (0.01, 0.01, 0.03)),
                                    phones=0.12, spots=[(1, 0.9, 0.7), (0.4, 0.5, 1.0), (1, 0.9, 0.7), (0.4, 0.5, 1.0)],
                                    banner="WEMBLEY", logo=(0.05, 0.1, 0.45)),
    "msg": lambda o: scene_ring(o, "msg", "arena", world=(0.005, 0.008, 0.02),
                                spots=[(0.3, 0.5, 1.0), (1, 0.9, 0.8), (0.3, 0.5, 1.0)], banner="NEW YORK",
                                screen_col=(0.05, 0.15, 0.6), logo=(0.6, 0.05, 0.05)),
    "saudi": lambda o: scene_ring(o, "saudi", "arena_open", sky=((0.03, 0.04, 0.12), (0.005, 0.008, 0.03)),
                                  canvas=(0.5, 0.42, 0.3), ropes=((0.85, 0.65, 0.15), (0.95, 0.95, 0.9), (0.1, 0.4, 0.2)),
                                  rig=(1, 0.85, 0.6), spots=[(1, 0.7, 0.3), (1, 0.85, 0.5), (1, 0.7, 0.3)],
                                  crowd_tint=(1.1, 1.0, 0.8), palms=True, banner="DIRIYAH", screen_col=(0.5, 0.35, 0.05),
                                  apron=(0.1, 0.25, 0.12)),
    "usyk": lambda o: scene_ring(o, "usyk", "stadium", sky=((0.02, 0.03, 0.06), (0.005, 0.01, 0.03)), phones=0.1,
                                 ropes=((0.05, 0.25, 0.8), (0.95, 0.85, 0.1), (0.05, 0.25, 0.8)),
                                 spots=[(0.2, 0.4, 1.0), (1.0, 0.85, 0.2), (0.2, 0.4, 1.0), (1.0, 0.85, 0.2)],
                                 logo=(0.9, 0.75, 0.1)),
    "cardiff": lambda o: scene_ring(o, "cardiff", "stadium", sky=((0.015, 0.015, 0.02), (0.01, 0.01, 0.015)),
                                    phones=0.12, roof=True, banner="CARDIFF",
                                    ropes=((0.8, 0.05, 0.05), (0.95, 0.95, 0.95), (0.05, 0.45, 0.15)),
                                    spots=[(1, 0.2, 0.15), (1, 0.95, 0.85), (0.2, 0.9, 0.35), (1, 0.95, 0.85)],
                                    logo=(0.6, 0.05, 0.05)),
    "podium": scene_podium,
    "desk": scene_desk,
    "spot": scene_spot,
}


def main():
    global FONTS, SAMPLES, RES, ANCHORS_ONLY
    args = sys.argv[1:]
    if "--anchors" in args:
        args.remove("--anchors")
        ANCHORS_ONLY = True
    if "--samples" in args:
        i = args.index("--samples")
        SAMPLES = int(args[i + 1])
        del args[i:i + 2]
    if "--res" in args:
        i = args.index("--res")
        RES = tuple(int(v) for v in args[i + 1].split("x"))
        del args[i:i + 2]
    FONTS, out = args[0], args[1]
    names = args[2:] or list(SCENES)
    os.makedirs(out, exist_ok=True)
    for n in names:
        if os.path.exists(os.path.join(out, n + ".json")) and not ANCHORS_ONLY:
            continue
        R.seed(7)
        SCENES[n](out)
        print("PLATTE", n, flush=True)


if __name__ == "__main__":
    main()
