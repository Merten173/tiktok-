"""3D-Welt für „The Lighthouse must never go out“ (Blockfiguren-Stil, eigenes Design).

Alle Sets liegen in EINER Blender-Szene, weit auseinander:
  Insel (Nacht/Tag) bei (0,0), Leuchtturm-Treppenhaus bei x=300, Laternenraum bei x=400,
  Tunnel + Maschinenraum unter der Erde bei x=500.
shots.py setzt pro Frame Kamera, Figuren, Lichter.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "boxer_roulette"))
import lib as L  # noqa: E402

R = random.Random(7)
W = {}          # Referenzen auf alles, was pro Frame geändert wird


# ------------------------------------------------------------------ Material-Helfer
def _clean(m):
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    return nt


def em_mat(color, strength, name):
    """Emission mit steuerbarer Stärke (Node-Input wird zurückgegeben)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = _clean(m)
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*color, 1)
    e.inputs[1].default_value = strength
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs[0])
    return m, e.inputs[1]


def veil_mat(color, strength, alpha, name, axis="Z", fade=True, invert=False):
    """Halbtransparente leuchtende Fläche (Nebel, Lichtkegel). Deckkraft per Node steuerbar."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = _clean(m)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*color, 1)
    e.inputs[1].default_value = strength
    mix = nt.nodes.new("ShaderNodeMixShader")
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = alpha
    if fade:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sep.inputs[0])
        if invert:
            inv = nt.nodes.new("ShaderNodeMath")
            inv.operation = "SUBTRACT"
            inv.inputs[0].default_value = 1.0
            nt.links.new(sep.outputs[axis], inv.inputs[1])
            nt.links.new(inv.outputs[0], mul.inputs[0])
        else:
            nt.links.new(sep.outputs[axis], mul.inputs[0])
    else:
        mul.inputs[0].default_value = 1.0
    nt.links.new(mul.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(e.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs[0])
    return m, mul.inputs[1], e.inputs[1]


def plastic(color, rough=0.55):
    return L.mat(color, rough)


def rock_mat(color, scale=1.2, name="rock"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.9
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*[c * 0.6 for c in color], 1)
    ramp.color_ramp.elements[1].color = (*[min(1, c * 1.25) for c in color], 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.4
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


def image_mat(path, name, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.85
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    nt.links.new(tex.outputs[0], b.inputs["Base Color"])
    if emit:
        nt.links.new(tex.outputs[0], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
    return m


def cone(r1, r2, depth, loc, m, parent=None, rot=(0, 0, 0), seg=16, name="cone"):
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r1, radius2=r2, depth=depth,
                                    location=(0, 0, 0))
    ob = bpy.context.object
    ob.name = name
    for c in ob.users_collection:
        c.objects.unlink(ob)
    L.link(ob, parent)
    ob.location, ob.rotation_euler = loc, rot
    L.set_mat(ob, m)
    return ob


def tube(r, depth, loc, m, parent=None, seg=24, name="tube"):
    """Offener Zylindermantel (ohne Deckel)."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=depth, end_fill_type="NOTHING")
    ob = bpy.context.object
    ob.name = name
    for c in ob.users_collection:
        c.objects.unlink(ob)
    L.link(ob, parent)
    ob.location = loc
    L.set_mat(ob, m)
    return ob


# ------------------------------------------------------------------ Blockfiguren
class Char:
    pass


def make_char(name, shirt, pants, hair, skin=(0.93, 0.72, 0.55), shoes=(0.12, 0.1, 0.1),
              scale=1.0, beard=None, spiky=False, cap=None, backpack=None):
    c = Char()
    c.name = name
    c.root = L.empty(name)
    c.body = L.empty(name + "_body", (0, 0, 0), c.root)
    c.root.scale = (scale, scale, scale)
    ms, mp, mh, mk, mo = plastic(shirt), plastic(pants), plastic(hair, 0.7), plastic(skin, 0.5), plastic(shoes)
    black = plastic((0.02, 0.02, 0.02), 0.3)
    white = L.mat((1, 1, 1), 0.3, emit=0.4)
    bv = 0.045
    sole = plastic((0.95, 0.95, 0.95), 0.4)
    c.leg = []
    for sx in (-1, 1):
        p = L.empty("hip", (sx * 0.13, 0, 0.56), c.body)
        L.box((0.25, 0.27, 0.5), (0, 0, -0.25), mp, p, bevel=bv)
        L.box((0.27, 0.33, 0.1), (0, -0.02, -0.5), mo, p, bevel=0.03)
        L.box((0.28, 0.34, 0.035), (0, -0.02, -0.545), sole, p, bevel=0.012)
        c.leg.append(p)
    L.box((0.52, 0.28, 0.56), (0, 0, 0.84), ms, c.body, bevel=bv)
    L.box((0.53, 0.29, 0.06), (0, 0, 0.6), plastic([x * 0.55 for x in pants]), c.body, bevel=0.02)  # Gürtel
    light = plastic([min(1, x * 1.35 + 0.08) for x in shirt])
    L.box((0.3, 0.02, 0.12), (0, -0.142, 0.72), light, c.body, bevel=0.01)          # Bauchtasche
    for sx in (-1, 1):                                                              # Kordeln
        L.box((0.025, 0.012, 0.16), (sx * 0.06, -0.146, 0.98), plastic((0.95, 0.95, 0.95), 0.4), c.body)
    L.box((0.4, 0.12, 0.2), (0, 0.17, 1.02), ms, c.body, bevel=0.05)                # Kapuze hinten
    c.arm = []
    for sx in (-1, 1):
        p = L.empty("sh", (sx * 0.37, 0, 1.08), c.body)
        L.box((0.21, 0.24, 0.46), (0, 0, -0.2), ms, p, bevel=bv)
        L.box((0.22, 0.25, 0.05), (0, 0, -0.42), light, p, bevel=0.015)            # Bündchen
        L.box((0.19, 0.21, 0.13), (0, 0, -0.5), mk, p, bevel=0.04)
        c.arm.append(p)
    c.neck = L.empty("neck", (0, 0, 1.12), c.body)
    L.box((0.48, 0.44, 0.44), (0, 0, 0.23), mk, c.neck, bevel=0.11)
    c.eyes = []
    for sx in (-1, 1):
        e = L.sphere(1.0, (sx * 0.1, -0.222, 0.25), black, c.neck, scale=(0.04, 0.012, 0.062), seg=12, rings=8)
        L.sphere(1.0, (sx * 0.088, -0.232, 0.275), white, c.neck, scale=(0.013, 0.006, 0.016), seg=8, rings=6)
        c.eyes.append(e)
    c.brow = [L.box((0.1, 0.02, 0.025), (sx * 0.1, -0.222, 0.35), plastic([h * 0.7 for h in hair]), c.neck,
                    bevel=0.008) for sx in (-1, 1)]
    c.mouth = L.arc(0.075, 0.014, (0, -0.222, 0.15), plastic((0.05, 0.02, 0.02), 0.4), c.neck)
    L.box((0.5, 0.46, 0.12), (0, 0, 0.48), mh, c.neck, bevel=0.05)
    L.box((0.5, 0.12, 0.36), (0, 0.18, 0.31), mh, c.neck, bevel=0.05)
    L.box((0.5, 0.08, 0.1), (0, -0.2, 0.41), mh, c.neck, bevel=0.03)
    for sx in (-1, 1):
        L.box((0.05, 0.42, 0.24), (sx * 0.238, 0.02, 0.35), mh, c.neck, bevel=0.02)
    if backpack:
        bpm = plastic(backpack, 0.55)
        L.box((0.4, 0.18, 0.46), (0, 0.24, 0.86), bpm, c.body, bevel=0.06)
        L.box((0.3, 0.06, 0.18), (0, 0.35, 0.78), plastic([x * 0.75 for x in backpack]), c.body, bevel=0.03)
    if spiky:
        for i, (x, y) in enumerate(((-0.12, -0.05), (0.06, 0.0), (0.16, 0.1), (-0.02, 0.12))):
            L.box((0.15, 0.15, 0.13), (x, y, 0.57 + 0.02 * (i % 2)), mh, c.neck, rot=(0.2, 0.3 * (i - 1.5), 0.4 * i), bevel=0.03)
    if beard:
        L.box((0.46, 0.1, 0.17), (0, -0.2, 0.07), plastic(beard, 0.8), c.neck)
    if cap:
        mc = plastic(cap, 0.6)
        L.box((0.48, 0.46, 0.13), (0, 0, 0.47), mc, c.neck)
        L.box((0.44, 0.2, 0.04), (0, -0.3, 0.42), mc, c.neck)
    # Taschenlampe in der rechten Hand (nur beim Erzähler sichtbar geschaltet)
    c.torch = L.empty("torch", (0, -0.1, -0.55), c.arm[1])
    c.torch_body = L.cyl(0.05, 0.25, (0, 0, 0), plastic((0.15, 0.15, 0.17), 0.3), c.torch, rot=(math.pi / 2, 0, 0))
    c.torch_lens, c.torch_lens_em = None, None
    c.home = Vector((0, 0, -200))
    return c


def place(c, pos, yaw=0.0):
    c.root.location = Vector(pos)
    c.root.rotation_euler = (0, 0, yaw)


def face_to(c, pos, target):
    d = Vector(target) - Vector(pos)
    place(c, pos, math.atan2(d.x, -d.y))


def pose(c, phase=None, amp=0.6, arms=None, head=(0, 0), mouth=0.0, brows=0.0, lean=0.0, bob=0.0,
         blink=0.0):
    """phase: Laufzyklus (rad) oder None. arms: (links, rechts) X-Rotation, negativ = nach vorne."""
    s = math.sin(phase) if phase is not None else 0.0
    c.leg[0].rotation_euler = (s * amp, 0, 0)
    c.leg[1].rotation_euler = (-s * amp, 0, 0)
    a = arms or (-s * amp * 0.9, s * amp * 0.9)
    for i in range(2):
        v = a[i]
        if isinstance(v, tuple):
            c.arm[i].rotation_euler = v
        else:
            c.arm[i].rotation_euler = (v, 0, 0)
    c.neck.rotation_euler = (head[1], 0, head[0])
    c.body.rotation_euler = (lean, 0, 0)
    c.body.location = (0, 0, abs(s) * bob)
    c.mouth.scale = (1 - 0.2 * mouth, 1 + 2.5 * mouth, 1 + 1.5 * mouth)
    for i, b in enumerate(c.brow):
        sx = -1 if i == 0 else 1
        b.rotation_euler = (0, sx * 0.35 * brows, 0)
        b.location.z = 0.35 + 0.025 * abs(brows)
    for e in c.eyes:
        e.scale = (0.04 * (1 + 0.25 * mouth), 0.012, 0.062 * max(0.08, 1 - blink) * (1 + 0.3 * mouth))


# ------------------------------------------------------------------ Bauteile
def house(x, y, rot, wall, roof, root, idx):
    h = L.empty("house", (x, y, 2.0), root)
    h.rotation_euler = (0, 0, rot)
    L.box((4.2, 3.6, 3.0), (0, 0, 1.5), plastic(wall, 0.75), h)
    rm = plastic(roof, 0.7)
    for sx in (-1, 1):
        L.box((4.6, 2.35, 0.25), (0, sx * 0.95, 3.75), rm, h, rot=(sx * -0.72, 0, 0))
    L.box((4.0, 0.3, 1.2), (0, 0, 3.4), plastic(wall, 0.75), h)  # Giebelfüllung
    L.box((0.9, 0.12, 1.6), (0.9, -1.82, 0.8), plastic((0.35, 0.2, 0.1)), h)
    m, k = em_mat((1.0, 0.72, 0.35), 6.0, f"win{idx}")
    for wx in (-1.0,):
        L.box((0.8, 0.12, 0.8), (wx, -1.82, 1.8), m, h)
        L.box((0.95, 0.14, 0.1), (wx, -1.84, 1.37), plastic((0.95, 0.95, 0.9)), h)
    L.box((0.12, 0.8, 0.8), (2.12, 0, 1.8), m, h)
    L.box((0.6, 0.6, 1.4), (1.2, 0.6, 4.3), plastic((0.5, 0.3, 0.25)), h)  # Schornstein
    W.setdefault("windows", []).append(k)
    return h


def tree(x, y, z, root, s=1.0):
    t = L.empty("tree", (x, y, z), root)
    t.scale = (s, s, s)
    L.box((0.5, 0.5, 2.2), (0, 0, 1.1), plastic((0.38, 0.24, 0.12), 0.8), t)
    g = plastic((0.12, 0.38, 0.14), 0.8)
    L.box((2.2, 2.2, 1.6), (0, 0, 2.6), g, t)
    L.box((1.5, 1.5, 1.2), (0.1, -0.1, 3.8), g, t)


def lighthouse(pos, root):
    lh = L.empty("lighthouse", pos, root)
    W["lh"] = lh
    red, white = plastic((0.78, 0.08, 0.07), 0.45), plastic((0.92, 0.92, 0.9), 0.45)
    z, r = 0.0, 2.7
    for i in range(6):
        r2 = r - 0.15
        cone(r, r2, 3.0, (0, 0, z + 1.5), red if i % 2 else white, lh, seg=16, name=f"lhseg{i}")
        z += 3.0
        r = r2
    W["lh_top"] = z                                    # 18
    stone = rock_mat((0.45, 0.43, 0.4), 2.0, "lhbase")
    L.cyl(3.2, 1.0, (0, 0, 0.5), stone, lh, seg=16)
    dh = L.empty("doorhinge", (-0.65, -2.8, 1.0), lh)
    W["door"] = dh
    L.box((1.3, 0.2, 2.2), (0.65, 0, 1.1), plastic((0.3, 0.17, 0.08), 0.7), dh)          # Tür
    L.box((0.12, 0.08, 0.12), (1.1, -0.14, 1.1), plastic((0.8, 0.65, 0.2), 0.3), dh)
    dm, dk = em_mat((1.0, 0.7, 0.35), 4.0, "doorlight")
    W["door_glow"] = dk
    L.box((1.25, 0.1, 2.15), (0, -2.66, 2.08), dm, lh)
    for zz in (6.5, 12.0):
        wm, _ = em_mat((1.0, 0.75, 0.4), 3.0, "lhwin")
        L.box((0.6, 0.3, 0.9), (0, -2.55 + zz * 0.05, zz), wm, lh)
    # Galerie
    dark = plastic((0.12, 0.12, 0.13), 0.4)
    L.cyl(3.1, 0.35, (0, 0, z + 0.17), dark, lh, seg=24)
    for i in range(24):
        a = i / 24 * 2 * math.pi
        L.box((0.07, 0.07, 1.0), (math.cos(a) * 2.95, math.sin(a) * 2.95, z + 0.85), dark, lh)
    tube(2.95, 0.08, (0, 0, z + 1.33), dark, lh, seg=24)
    W["gallery_z"] = z + 0.35
    # Laterne
    gm, gstr, gem = veil_mat((1.0, 0.85, 0.5), 3.0, 0.55, "glass", fade=False)
    W["glass_em"] = gem
    tube(1.6, 2.4, (0, 0, z + 1.55), gm, lh, seg=12)
    for i in range(12):
        a = (i + 0.5) / 12 * 2 * math.pi
        L.box((0.08, 0.08, 2.4), (math.cos(a) * 1.62, math.sin(a) * 1.62, z + 1.55), dark, lh)
    cone(2.0, 0.2, 1.5, (0, 0, z + 3.5), red, lh, seg=12)
    L.sphere(0.25, (0, 0, z + 4.35), dark, lh)
    lm, lk = em_mat((1.0, 0.92, 0.7), 40.0, "lamp")
    W["lamp_em"] = lk
    W["lamp_obj"] = L.sphere(0.55, (0, 0, z + 1.6), lm, lh)
    pl = L.point_light((0, 0, 0), 2500, (1.0, 0.85, 0.6), 0.5)
    pl.parent = lh
    pl.location = (0, 0, z + 1.6)
    W["lamp_light"] = pl
    # Lichtkegel
    rot = L.empty("beamrot", (0, 0, z + 1.6), lh)
    W["beam_rot"] = rot
    bm, bk, bstr = veil_mat((1.0, 0.92, 0.65), 1.6, 0.30, "beam", axis="Z", invert=True)
    W["beam_alpha"] = bk
    for sgn in (1, -1):
        piv = L.empty("bp", (0, 0, 0), rot)
        piv.rotation_euler = (0, 0.05, 0 if sgn > 0 else math.pi)
        cone(0.4, 7.0, 70, (35, 0, 0), bm, piv, rot=(0, math.pi / 2, 0), seg=24, name="beam")
    # Spot für echte Beleuchtung entlang des Kegels
    sp = L.spot_light((0, 0, 0), (1, 0, 0), 60000, (1.0, 0.9, 0.7), angle=0.2, blend=0.5, radius=0.3)
    sp.parent = rot
    sp.location = (0, 0, 0)
    sp.rotation_euler = (0, -math.pi / 2 + 0.05, 0)
    W["beam_spot"] = sp
    return lh


def eye_field(root):
    """Hunderte Augenpaare im Nebel (gelb, mit Schlitzpupille). Ein Material = alle blinken gleich."""
    em, ek = em_mat((1.0, 0.5, 0.02), 0.0, "eyes")
    W["eyes_em"] = ek
    pm = plastic((0.01, 0.01, 0.01), 0.3)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
    proto = bpy.context.object
    for c in proto.users_collection:
        c.objects.unlink(proto)
    L.set_mat(proto, em)
    mesh = proto.data
    bpy.ops.mesh.primitive_cube_add(size=1)
    pp = bpy.context.object
    for c in pp.users_collection:
        c.objects.unlink(pp)
    L.set_mat(pp, pm)
    pmesh = pp.data
    W["eye_objs"] = []
    rr = random.Random(11)
    n = 0
    while n < 150:
        a = rr.uniform(0, 2 * math.pi)
        rad = rr.uniform(84, 96)
        z = rr.uniform(-0.5, 22) ** 1.0
        s = rr.uniform(0.5, 1.4) * (1 + rad / 200)
        pivot = L.empty("eyepair", (math.cos(a) * rad, math.sin(a) * rad, z + 1.5), root)
        pivot.rotation_euler = (0, 0, math.atan2(math.cos(a), -math.sin(a)) + math.pi / 2 + math.pi)
        # Pivot schaut zur Inselmitte (-Y der Pivot-Achse zeigt nach innen)
        d = Vector((0, 0, 0)) - Vector((math.cos(a), math.sin(a), 0))
        pivot.rotation_euler = (0, 0, math.atan2(d.x, -d.y))
        for sx in (-1, 1):
            e = bpy.data.objects.new("eye", mesh)
            L.link(e, pivot)
            e.location = (sx * 1.3 * s, 0, 0)
            e.scale = (0.75 * s, 0.35 * s, 0.5 * s)
            e.rotation_euler = (0, sx * -0.25, 0)
            p = bpy.data.objects.new("pupil", pmesh)
            L.link(p, e)
            p.location = (0, -0.9, 0)
            p.scale = (0.18, 0.2, 1.5)
            W["eye_objs"].append(e)
        n += 1


def map_png(path):
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    w, h = 1400, 1000
    im = Image.new("RGB", (w, h), (214, 186, 132))
    px = im.load()
    rr = random.Random(5)
    for _ in range(9000):
        x, y = rr.randrange(w), rr.randrange(h)
        c = px[x, y]
        k = rr.randint(-18, 8)
        px[x, y] = tuple(max(0, min(255, v + k)) for v in c)
    im = im.filter(ImageFilter.GaussianBlur(1.2))
    d = ImageDraw.Draw(im)
    ink = (62, 40, 22)
    # Wellenlinien
    for row in range(0, h, 70):
        for col in range(0, w, 120):
            x0 = col + (row // 70 % 2) * 60
            d.arc((x0, row, x0 + 40, row + 22), 200, 340, fill=(150, 120, 80), width=3)
    # andere Inseln
    for cx, cy, rx in ((180, 180, 80), (1230, 170, 60), (1180, 840, 90), (200, 830, 55)):
        pts = [(cx + math.cos(t) * rx * (0.8 + 0.3 * math.sin(3 * t + cx)),
                cy + math.sin(t) * rx * 0.7 * (0.8 + 0.3 * math.cos(2 * t + cy))) for t in [i / 30 * 2 * math.pi for i in range(30)]]
        d.polygon(pts, fill=(190, 160, 100), outline=ink)
    # zusammengerollte Kreatur (Spirale aus Segmenten)
    cx, cy = 700, 520
    segs = []
    for i in range(70):
        t = i / 69
        ang = 0.4 + t * 2 * math.pi * 1.45
        rad = 330 - 230 * t
        segs.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad * 0.78, 58 - 30 * t))
    for i, (x, y, r) in enumerate(segs):
        d.ellipse((x - r, y - r, x + r, y + r), fill=(96, 70, 44), outline=ink, width=4)
        if i % 4 == 0:
            d.polygon([(x - r * 0.4, y - r * 0.8), (x, y - r * 1.7), (x + r * 0.4, y - r * 0.8)], fill=ink)
    # Kopf am äußeren Ende (Startpunkt der Spirale), geschlossenes Auge
    x, y, r = segs[0]
    d.ellipse((x - 95, y - 70, x + 95, y + 75), fill=(96, 70, 44), outline=ink, width=5)
    d.arc((x - 40, y - 25, x + 30, y + 15), 20, 160, fill=ink, width=7)
    d.polygon([(x + 70, y - 40), (x + 150, y - 10), (x + 80, y + 10)], fill=(96, 70, 44), outline=ink)
    # Kompass
    kx, ky = 1250, 520
    d.ellipse((kx - 70, ky - 70, kx + 70, ky + 70), outline=ink, width=4)
    d.polygon([(kx, ky - 95), (kx - 18, ky), (kx, ky + 95), (kx + 18, ky)], fill=ink)
    try:
        f = ImageFont.truetype(os.path.join(os.environ.get("FONTS_DIR", ""), "Anton.ttf"), 64)
        d.text((380, 30), "MARE  SOMNIUM", fill=ink, font=f)
    except Exception:
        pass
    d.rectangle((8, 8, w - 9, h - 9), outline=ink, width=10)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    im.save(path)


# ------------------------------------------------------------------ Sets
def build_island():
    root = L.empty("island")
    W["island"] = root
    grass = rock_mat((0.22, 0.55, 0.2), 0.8, "grass")
    W["grass_mat"] = grass
    cliff = rock_mat((0.42, 0.38, 0.34), 1.5, "cliff")
    L.cyl(30, 8, (0, 0, -2.5), cliff, root, seg=28)
    L.cyl(29.4, 0.6, (0, 0, 1.7), grass, root, seg=28)
    L.cyl(10, 2.4, (10, 10, 2.2), grass, root, seg=20)       # Hügel unter dem Leuchtturm
    L.cyl(10.4, 2.2, (10, 10, 1.9), cliff, root, seg=20)
    rr = random.Random(3)
    for i in range(40):
        a = rr.uniform(0, 2 * math.pi)
        rad = rr.uniform(28.5, 33)
        s = rr.uniform(1.0, 3.2)
        L.box((s, s * 1.2, s * 0.8), (math.cos(a) * rad, math.sin(a) * rad, rr.uniform(-0.6, 0.8)), cliff, root,
              rot=(rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), rr.uniform(0, 3)))
    # Weg
    path = plastic((0.6, 0.52, 0.38), 0.9)
    for i in range(10):
        t = i / 9
        L.box((1.8, 2.2, 0.1), (-4 + 13 * t, -4 + 10.5 * t, 2.04 + 1.3 * max(0, t - 0.6) / 0.4 + 0.05), path, root,
              rot=(0, 0, math.atan2(10.5, 13) - math.pi / 2))
    walls = [(0.95, 0.9, 0.8), (0.6, 0.75, 0.9), (0.95, 0.85, 0.55), (0.8, 0.55, 0.45), (0.75, 0.85, 0.7)]
    roofs = [(0.5, 0.15, 0.12), (0.2, 0.25, 0.4), (0.35, 0.22, 0.15)]
    spots = [(-12, -6, 0.2), (-6, -12, -0.4), (-15, 3, 0.9), (-3, 0, 0.1), (-9, 8, 1.4), (2, -14, -0.2),
             (-18, -10, 0.5), (6, -6, -0.6), (-14, 13, 1.8), (-21, -2, 0.7)]
    for i, (x, y, r) in enumerate(spots):
        house(x, y, r, walls[i % 5], roofs[i % 3], root, i)
    for (x, y, s) in ((-20, 8, 1.1), (-8, -19, 1.0), (15, -12, 1.2), (20, 0, 0.9), (-24, -8, 1.0), (3, 18, 1.1),
                      (12, -20, 0.8), (-2, 9, 0.9)):
        tree(x, y, 2.0, root, s)
    # Brunnen/Bank im Dorf
    L.cyl(1.0, 0.8, (-8, -3, 2.4), rock_mat((0.5, 0.5, 0.5), 2, "well"), root, seg=12)
    # Bootswrack am Ufer
    wood = plastic((0.4, 0.27, 0.15), 0.85)
    b = L.empty("boat", (-39, -32, 0.15), None)
    b.rotation_euler = (0.22, 0.12, 0.9)
    L.box((4.5, 1.8, 0.2), (0, 0, 0), wood, b)
    for sy in (-1, 1):
        L.box((4.5, 0.2, 0.7), (0, sy * 0.9, 0.35), wood, b)
    lighthouse((10, 10, 3.4), root)
    # Trapdoor neben dem Leuchtturm (Tag-Szene)
    td = L.empty("trapdoor", (13.6, 6.4, 3.42), root)
    td.rotation_euler = (0, 0, 0.5)
    W["trapdoor"] = td
    L.box((1.6, 1.6, 0.12), (0, 0, -0.02), plastic((0.03, 0.03, 0.03), 0.9), td)     # Loch
    hinge = L.empty("hinge", (0, 0.75, 0.04), td)
    W["hinge"] = hinge
    rust = rock_mat((0.45, 0.22, 0.1), 6.0, "rust")
    L.box((1.5, 1.5, 0.1), (0, -0.75, 0.02), rust, hinge)
    for k in (-0.4, 0.4):
        L.box((1.5, 0.08, 0.04), (0, -0.75 + k, 0.08), plastic((0.25, 0.12, 0.06), 0.6), hinge)
    L.box((0.3, 0.06, 0.06), (0, -1.3, 0.1), plastic((0.2, 0.2, 0.2), 0.3, ), hinge)
    # Gras-Büschel um die Luke
    for i in range(10):
        a = i / 10 * 2 * math.pi
        L.box((0.3, 0.3, 0.35), (13.6 + math.cos(a) * 1.3, 6.4 + math.sin(a) * 1.3, 3.55), grass, root,
              rot=(0, 0, a))

    # Meer
    sea = bpy.data.meshes.new("sea")
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=400)
    bm.to_mesh(sea)
    bm.free()
    so = L.link(bpy.data.objects.new("sea", sea))
    so.location = (0, 0, 0)
    m = bpy.data.materials.new("seamat")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.02, 0.08, 0.14, 1)
    b.inputs["Roughness"].default_value = 0.18
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.35
    nz.inputs["Detail"].default_value = 4
    W["sea_noise_w"] = None
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["Object"], mp.inputs[0])
    nt.links.new(mp.outputs[0], nz.inputs["Vector"])
    W["sea_map"] = mp.inputs["Location"]
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])
    so.data.materials.append(m)
    W["sea_color"] = b.inputs["Base Color"]
    # Nebelwand (mehrere Schalen)
    W["fog_alpha"] = []
    for i, rad in enumerate((62, 72, 82, 100, 125)):
        fm, fk, fs = veil_mat((0.62, 0.66, 0.74), 0.55, 0.42, f"fog{i}", axis="Z", invert=True)
        tube(rad, 45, (0, 0, 22), fm, None, seg=48, name="fog")
        W["fog_alpha"].append((fk, fs))
    W["eyes_root"] = L.empty("eyes_root")
    eye_field(W["eyes_root"])
    # Rückenstacheln der Kreatur (steigen am Ende aus dem Meer)
    W["spikes"] = L.empty("spikes", (0, 0, -16))
    sk = rock_mat((0.12, 0.16, 0.14), 1.0, "skin")
    W["skin_mat"] = sk
    for i in range(18):
        a = -1.2 + i * 0.16
        rad = 38 + 4 * math.sin(i)
        s = 5 + 3 * math.sin(i * 0.7) ** 2
        L.box((s, s, s * 1.6), (math.cos(a) * rad, math.sin(a) * rad, 0), sk, W["spikes"], rot=(0.5, 0.4, a))
    # Riese: Kopf taucht am Ende aus dem Meer auf, zwei riesige Augen öffnen sich
    gi = L.empty("giant", (-12, -62, -40))
    gi.rotation_euler = (0, 0, math.atan2(12, -62))
    W["giant"] = gi
    L.sphere(1.0, (0, 0, 0), sk, gi, scale=(26, 18, 14), seg=20, rings=10, smooth=False)
    for k in range(7):
        L.box((4, 4, 7), (-12 + k * 4, 6, 12.5 - abs(k - 3) * 0.8), sk, gi, rot=(0.4, 0, 0.785))
    ge, gk = em_mat((1.0, 0.62, 0.08), 0.0, "bigeye")
    W["bigeye_em"] = gk
    W["bigeyes"] = []
    for sx in (-1, 1):
        e = L.sphere(1.0, (sx * 9, -16.6, 4), ge, gi, scale=(4.5, 2.0, 0.2), rot=(0, sx * 0.15, 0))
        L.box((0.22, 0.3, 1.6), (0, -0.85, 0), plastic((0.01, 0.01, 0.01), 0.3), e)
        W["bigeyes"].append(e)
    # Mond + Sterne
    mm, _ = em_mat((0.85, 0.9, 1.0), 6.0, "moon")
    W["moon_obj"] = L.sphere(9, (-120, 220, 140), mm, None)
    st, _ = em_mat((1, 1, 1), 8.0, "star")
    rr = random.Random(9)
    for i in range(160):
        a = rr.uniform(0, 2 * math.pi)
        el = rr.uniform(0.35, 1.3)
        L.ico(rr.uniform(0.4, 0.9), (math.cos(a) * math.cos(el) * 300, math.sin(a) * math.cos(el) * 300,
                                     math.sin(el) * 300), st, None, sub=1)


def build_stairs():
    """Leuchtturm innen: Wendeltreppe."""
    o = Vector((300, 0, 0))
    root = L.empty("stairs", o)
    wall = rock_mat((0.72, 0.68, 0.6), 1.5, "inwall")
    tube(3.2, 44, (0, 0, 20), wall, root, seg=24)
    L.cyl(3.3, 0.3, (0, 0, -0.15), rock_mat((0.4, 0.38, 0.35), 2, "infloor"), root, seg=24)
    step = plastic((0.5, 0.33, 0.2), 0.75)
    rail = plastic((0.15, 0.15, 0.15), 0.4)
    for i in range(140):
        a = i * 2 * math.pi / 20
        z = i * 0.3
        L.box((2.2, 0.75, 0.16), (math.cos(a) * 1.95, math.sin(a) * 1.95, z), step, root, rot=(0, 0, a))
        L.box((0.06, 0.06, 0.9), (math.cos(a) * 0.9, math.sin(a) * 0.9, z + 0.45), rail, root)
        L.box((0.06, 0.06, 0.9), (math.cos(a) * 3.0, math.sin(a) * 3.0, z + 0.45), rail, root)
    for k in range(8):
        a = k * 2.2
        z = 2.5 + k * 5
        lm, _ = em_mat((1.0, 0.7, 0.35), 12.0, "walllamp")
        L.box((0.3, 0.3, 0.45), (math.cos(a) * 3.05, math.sin(a) * 3.05, z), lm, root)
        pl = L.point_light((o.x + math.cos(a) * 2.6, o.y + math.sin(a) * 2.6, z), 120, (1.0, 0.65, 0.35), 0.2)
        W.setdefault("stair_lights", []).append(pl)
        wm, _ = em_mat((0.35, 0.45, 0.8), 2.0, "slit")
        L.box((0.3, 0.3, 1.0), (math.cos(a + 1.5) * 3.15, math.sin(a + 1.5) * 3.15, z + 1.5), wm, root)
    L.cyl(3.3, 0.3, (0, 0, 42.2), rock_mat((0.4, 0.38, 0.35), 2, "inceil"), root, seg=24)
    W["stairs_o"] = o


def build_lantern():
    """Laternenraum innen: große Linse, Tisch mit Digitaluhr, Fenster in die Nacht."""
    o = Vector((400, 0, 0))
    root = L.empty("lantern", o)
    W["lan_o"] = o
    L.cyl(4.0, 0.3, (0, 0, -0.15), plastic((0.3, 0.3, 0.32), 0.6), root, seg=16)
    L.cyl(4.0, 0.3, (0, 0, 4.6), plastic((0.6, 0.1, 0.08), 0.6), root, seg=16)
    frame = plastic((0.12, 0.12, 0.13), 0.4)
    for i in range(12):
        a = (i + 0.5) / 12 * 2 * math.pi
        L.box((0.15, 0.15, 4.6), (math.cos(a) * 3.9, math.sin(a) * 3.9, 2.3), frame, root)
    L.box((0.2, 0.2, 0.2), (0, 0, 0), frame, root)
    tube(3.95, 0.12, (0, 0, 1.0), frame, root, seg=12)
    # Nacht draußen
    sky, _ = em_mat((0.03, 0.05, 0.12), 1.0, "lansky")
    tube(40, 60, (0, 0, 0), sky, root, seg=24)
    fm, fk, _ = veil_mat((0.55, 0.6, 0.7), 0.5, 0.7, "lanfog", axis="Z", invert=True)
    tube(35, 25, (0, 0, -8), fm, root, seg=24)
    # Linse
    lm, lk = em_mat((1.0, 0.8, 0.4), 5.0, "lens")
    W["lens_em"] = lk
    L.cyl(0.9, 2.2, (0, 0, 1.6), lm, root, seg=16)
    ring = plastic((0.6, 0.5, 0.25), 0.3, )
    for z in (0.7, 1.2, 1.7, 2.2, 2.7):
        tube(0.95, 0.06, (0, 0, z), ring, root, seg=16)
    L.cyl(1.1, 0.5, (0, 0, 0.25), plastic((0.25, 0.25, 0.27), 0.4), root, seg=16)
    pl = L.point_light((o.x, o.y, 1.8), 350, (1.0, 0.85, 0.6), 0.6)
    W["lens_light"] = pl
    # Tisch + Uhr
    wood = plastic((0.45, 0.28, 0.14), 0.7)
    L.box((1.6, 0.9, 0.08), (2.2, -1.6, 0.85), wood, root, rot=(0, 0, 0.55))
    for dx, dy in ((-0.6, -0.3), (0.6, -0.3), (-0.6, 0.3), (0.6, 0.3)):
        L.box((0.08, 0.08, 0.85), (2.2 + dx * 0.85 - dy * 0.52, -1.6 + dx * 0.52 + dy * 0.85, 0.42), wood, root)
    ck = L.empty("clock", (2.0, -1.85, 0.89), root)
    ck.rotation_euler = (0, 0, 0.55 + 0.25)
    W["clock"] = ck
    L.box((0.62, 0.22, 0.3), (0, 0, 0.15), plastic((0.07, 0.07, 0.08), 0.3), ck)
    cm, ck_em = em_mat((1.0, 0.12, 0.08), 8.0, "clockdig")
    W["clock_em"] = ck_em
    t = L.text("3:07", 0.2, (0, -0.115, 0.16), cm, ck, font="sign", extrude=0.003)
    W["clock_txt"] = t
    # Becher + Hocker
    L.cyl(0.07, 0.14, (2.5, -1.3, 0.96), plastic((0.2, 0.4, 0.7), 0.4), root, seg=10)
    for (x, y) in ((1.2, -2.6), (2.9, -0.7)):
        L.cyl(0.3, 0.55, (x, y, 0.27), wood, root, seg=10)


def build_under():
    """Luke -> Treppe in den Fels -> Maschinenraum."""
    o = Vector((500, 0, 0))
    W["und_o"] = o
    root = L.empty("under", o)
    rock = rock_mat((0.3, 0.27, 0.24), 0.9, "cave")
    stone = rock_mat((0.42, 0.4, 0.37), 2.0, "steps")
    # Tunnel: Stufen entlang +Y, fallen 0.35 pro 0.55
    for i in range(30):
        y = i * 0.55
        z = -i * 0.35
        L.box((2.0, 0.55, 0.35), (0, y, z - 0.17), stone, root)
        L.box((0.5, 0.6, 3.6), (-1.3, y, z + 1.3), rock, root, rot=(0, 0, 0.05 * math.sin(i)))
        L.box((0.5, 0.6, 3.6), (1.3, y, z + 1.3), rock, root, rot=(0, 0, 0.05 * math.cos(i)))
        L.box((3.0, 0.6, 0.5), (0, y, z + 3.0), rock, root)
    pipe = plastic((0.35, 0.2, 0.1), 0.5)
    for k in (0, 1):
        L.cyl(0.07, 17.5, (1.0 - k * 0.18, 8.2, -4.8 + 2.4 - k * 0.15), pipe, root,
              rot=(math.pi / 2 + math.atan2(0.35, 0.55) * -1, 0, 0), seg=8)
    W["tunnel_lamps"] = []
    # Maschinenraum: Boden auf z=-10.5, ab y=16
    ry, rz = 28, -10.5
    W["room"] = Vector((o.x, o.y + ry, o.z + rz))
    L.box((40, 30, 1), (0, ry, rz - 0.5), stone, root)
    L.box((40, 30, 1), (0, ry, rz + 16), rock, root)
    L.box((40, 1, 18), (0, ry + 14.5, rz + 7), rock, root)
    for sx in (-1, 1):
        L.box((1, 30, 18), (sx * 19.5, ry, rz + 7), rock, root)
    L.box((17.5, 1, 18), (-10.25, ry - 14.5, rz + 7), rock, root)
    L.box((17.5, 1, 18), (10.25, ry - 14.5, rz + 7), rock, root)
    L.box((3, 1, 8), (0, ry - 14.5, rz + 12), rock, root)
    # Maschine
    metal = plastic((0.32, 0.34, 0.36), 0.35)
    dark = plastic((0.12, 0.13, 0.14), 0.4)
    mx, my = 0, ry + 7
    L.box((9, 5, 9), (mx, my, rz + 4.5), metal, root)
    L.box((10, 5.6, 0.6), (mx, my, rz + 9.2), dark, root)
    L.box((6, 4, 3), (mx, my, rz + 10.8), metal, root)
    tm, tk = em_mat((0.2, 0.75, 1.0), 5.0, "tank")
    W["tank_em"] = tk
    for sx in (-1, 1):
        L.cyl(1.6, 8, (mx + sx * 7.2, my - 0.5, rz + 4), tm, root, seg=16)
        L.cyl(1.8, 0.6, (mx + sx * 7.2, my - 0.5, rz + 8.2), dark, root, seg=16)
        L.cyl(1.8, 0.6, (mx + sx * 7.2, my - 0.5, rz + 0.1), dark, root, seg=16)
        for h in (2.5, 5.5):
            L.cyl(0.35, 4.0, (mx + sx * 4.6, my - 0.5, rz + h), dark, root, rot=(0, math.pi / 2, 0), seg=10)
    for k in range(5):
        L.cyl(0.45, 7, (mx - 3 + k * 1.5, my + 0.5, rz + 13.5), pipe if k % 2 else dark, root, seg=10)
    W["gears"] = []
    for (gx, gz, gr) in ((-2.5, 5.5, 1.6), (1.4, 6.6, 1.1), (2.9, 3.2, 1.3)):
        g = L.empty("gear", (mx + gx, my - 2.6, rz + gz), root)
        g.rotation_euler = (math.pi / 2, 0, 0)
        L.cyl(gr, 0.3, (0, 0, 0), plastic((0.55, 0.42, 0.2), 0.35), g, seg=16)
        for t in range(10):
            a = t / 10 * 2 * math.pi
            L.box((0.35, 0.35, 0.3), (math.cos(a) * (gr + 0.12), math.sin(a) * (gr + 0.12), 0),
                  plastic((0.55, 0.42, 0.2), 0.35), g, rot=(0, 0, a))
        W["gears"].append((g, gr))
    # Warnlichter (rot, rotierend)
    am, ak = em_mat((1.0, 0.05, 0.03), 0.0, "alarm")
    W["alarm_em"] = ak
    for sx in (-1, 1):
        L.box((0.6, 0.6, 0.5), (mx + sx * 5, my - 2.6, rz + 9.8), am, root)
    al = L.point_light((o.x, o.y + ry + 2, o.z + rz + 9), 0, (1.0, 0.08, 0.05), 1.0)
    W["alarm_light"] = al
    # Bildschirm / Konsole
    con = L.empty("console", (mx + 0.0, my - 5.2, rz), root)
    W["console"] = con
    L.box((4.2, 1.6, 1.2), (0, 0, 0.6), dark, con)
    L.box((3.6, 0.3, 2.2), (0, 0.4, 2.3), metal, con, rot=(-0.25, 0, 0))
    sm, sk = em_mat((0.02, 0.12, 0.06), 1.5, "screen")
    W["screen_em"] = sk
    L.box((3.2, 0.1, 1.8), (0, 0.22, 2.32), sm, con, rot=(-0.25, 0, 0))
    gm, gk = em_mat((0.25, 1.0, 0.45), 6.0, "scrtxt")
    W["scrtxt_em"] = gk
    W["scr_mat"] = gm
    rm, rk = em_mat((1.0, 0.1, 0.06), 8.0, "scrred")
    W["scrred_em"] = rk
    t1 = L.text("ENERGY", 0.42, (0, 0.13, 2.75), gm, con, rot=(math.pi / 2 - 0.25, 0, 0), font="sign", extrude=0.003)
    W["pct"] = L.text("12%", 0.62, (0, 0.13, 2.2), rm, con, rot=(math.pi / 2 - 0.25, 0, 0), font="sign", extrude=0.003)
    L.box((2.6, 0.04, 0.22), (0, 0.15, 1.72), plastic((0.05, 0.05, 0.05), 0.4), con, rot=(-0.25, 0, 0))
    bar = L.empty("barp", (-1.28, 0.12, 1.73), con)
    bar.rotation_euler = (-0.25, 0, 0)
    W["bar"] = L.box((1.0, 0.04, 0.16), (0.5, 0, 0), rm, bar)
    for i in range(6):
        L.box((0.25, 0.25, 0.08), (-1.5 + i * 0.6, -0.55, 1.22),
              em_mat([(1, 0.2, 0.1), (0.2, 1, 0.3), (1, 0.8, 0.1)][i % 3], 3.0, "btn")[0], con)
    # Karte an der linken Wand
    mp = os.path.join(os.environ.get("LT_WORK", "/tmp"), "map.png")
    if not os.path.exists(mp):
        map_png(mp)
    mmat = image_mat(mp, "map", emit=0.0)
    mq = bpy.data.meshes.new("mapq")
    mq.from_pydata([(-3.5, 0, -2.5), (3.5, 0, -2.5), (3.5, 0, 2.5), (-3.5, 0, 2.5)], [], [(0, 1, 2, 3)])
    mq.uv_layers.new()
    for i, uv in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        mq.uv_layers[0].data[i].uv = uv
    mob = L.link(bpy.data.objects.new("map", mq), root)
    mob.location = (-18.84, ry - 2, rz + 5.5)
    mob.rotation_euler = (0, 0, math.pi / 2)
    mob.data.materials.append(mmat)
    W["map"] = mob
    L.box((7.4, 0.2, 5.4), (-19.0, ry - 2, rz + 5.5), plastic((0.25, 0.15, 0.08), 0.7), root, rot=(0, 0, -math.pi / 2))
    # Deckenlampen (warm, schwach)
    W["room_lights"] = []
    for (x, y) in ((-10, ry - 6), (10, ry - 6), (0, ry + 2), (-10, ry + 8), (10, ry + 8)):
        pl = L.point_light((o.x + x, o.y + y, o.z + rz + 13), 800, (1.0, 0.75, 0.45), 1.0)
        W["room_lights"].append(pl)
        L.box((1, 1, 0.3), (x, y, rz + 15.3), em_mat((1, 0.8, 0.5), 10, "clamp")[0], root)
    # Taschenlampe (Spot, folgt der Kamera)
    W["flash"] = L.spot_light((0, 0, 0), (0, 1, 0), 0, (1.0, 0.95, 0.85), angle=0.75, blend=0.6, radius=0.05)
    # Kabel zur Decke
    for k in range(4):
        L.cyl(0.12, 9, (-4 + k * 2.6, ry + 13.8, rz + 9), plastic((0.05, 0.05, 0.05), 0.5), root, seg=8)


def build(res=(540, 960), samples=12, fonts=None):
    sc = L.setup({"sign": os.path.join(fonts, "Mont800.ttf")}, res=res, samples=samples)
    sc.render.fps = 30
    sc.cycles.transparent_max_bounces = 16
    sc.cycles.max_bounces = 4
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.05
    sc.render.film_transparent = False
    w = bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    W["world_col"], W["world_str"] = bg.inputs[0], bg.inputs[1]
    W["moon"] = L.sun((math.radians(55), 0, math.radians(150)), 1.2, (0.6, 0.7, 1.0), 0.02)
    build_island()
    build_stairs()
    build_lantern()
    build_under()
    W["ben"] = make_char("ben", (0.15, 0.6, 0.3), (0.3, 0.3, 0.35), (0.85, 0.45, 0.12), spiky=True,
                         backpack=(0.95, 0.75, 0.1))
    W["me"] = make_char("me", (0.78, 0.12, 0.12), (0.15, 0.25, 0.55), (0.2, 0.12, 0.07))
    W["adults"] = [
        make_char("a1", (0.45, 0.4, 0.6), (0.25, 0.22, 0.2), (0.35, 0.33, 0.3), scale=1.25, beard=(0.55, 0.55, 0.55)),
        make_char("a2", (0.85, 0.65, 0.2), (0.25, 0.3, 0.5), (0.15, 0.08, 0.05), scale=1.2, skin=(0.62, 0.42, 0.28)),
        make_char("a3", (0.3, 0.55, 0.75), (0.3, 0.25, 0.2), (0.5, 0.3, 0.15), scale=1.22, cap=(0.2, 0.2, 0.5)),
    ]
    W["cam"] = L.camera(30)
    W["fill"] = L.point_light((0, 0, -500), 0, (0.6, 0.7, 1.0), 0.5)
    return sc
