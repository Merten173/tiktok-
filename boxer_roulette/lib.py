"""Bausteine: Materialien, Grundkörper, 3D-Schilder, Cartoon-Figuren, Kamera."""
import math
import random

import bpy  # noqa: I001  (bpy muss vor bmesh importiert werden)
import bmesh
from mathutils import Euler, Vector

FONT_SIGN = None   # wird in setup() gesetzt
FONT_PATHS = {}

_mats = {}


# ------------------------------------------------------------------ Szene
def setup(fonts, res=(720, 1280), samples=10):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    FONT_PATHS.update(fonts)
    _mats.clear()
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 1
    sc.cycles.transparent_max_bounces = 6
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    return sc


def world_gradient(bottom, top, strength=1.0, mid=None):
    w = bpy.data.worlds.new("W")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.45, (*bottom, 1)
    e[1].position, e[1].color = 0.85, (*top, 1)
    if mid:
        n = e.new(0.55)
        n.color = (*mid, 1)
    bg.inputs[1].default_value = strength
    return w


# ------------------------------------------------------------------ Material
def mat(color, rough=0.6, metal=0.0, emit=0.0, name=None, alpha=1.0):
    key = (tuple(round(c, 4) for c in color), rough, metal, emit, alpha, name)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name or f"m{len(_mats)}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    col = (*color[:3], 1)
    b.inputs["Base Color"].default_value = col
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = col
        b.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    _mats[key] = m
    return m


def emission(color, strength):
    key = ("emit", tuple(color), strength)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new("emit")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*color[:3], 1)
    e.inputs[1].default_value = strength
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs[0])
    _mats[key] = m
    return m


def outline_mat():
    if "outline" in _mats:
        return _mats["outline"]
    m = bpy.data.materials.new("outline")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (0.01, 0.008, 0.008, 1)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geo.outputs["Backfacing"], mix.inputs[0])
    nt.links.new(em.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs[0])
    _mats["outline"] = m
    return m


def set_mat(ob, m):
    ob.data.materials.clear()
    ob.data.materials.append(m)
    return ob


# ------------------------------------------------------------------ Grundkörper
def link(ob, parent=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent:
        ob.parent = parent
    return ob


def empty(name="e", loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    link(e, parent)
    e.location = loc
    return e


def _mesh_from_bm(bm, name):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return bpy.data.objects.new(name, me)


def box(size, loc=(0, 0, 0), m=None, parent=None, rot=(0, 0, 0), bevel=0.0, name="box"):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    ob = link(_mesh_from_bm(bm, name), parent)
    ob.location, ob.rotation_euler = loc, rot
    if bevel:
        md = ob.modifiers.new("bev", "BEVEL")
        md.width, md.segments = bevel, 2
        md.limit_method = "ANGLE"
    if m:
        set_mat(ob, m)
    return ob


def sphere(r, loc=(0, 0, 0), m=None, parent=None, scale=(1, 1, 1), seg=24, rings=12,
           smooth=True, name="sph", rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    ob = link(_mesh_from_bm(bm, name), parent)
    ob.location, ob.scale, ob.rotation_euler = loc, scale, rot
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = True
    if m:
        set_mat(ob, m)
    return ob


def ico(r, loc=(0, 0, 0), m=None, parent=None, scale=(1, 1, 1), sub=1, name="ico"):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    ob = link(_mesh_from_bm(bm, name), parent)
    ob.location, ob.scale = loc, scale
    if m:
        set_mat(ob, m)
    return ob


def cyl(r, depth, loc=(0, 0, 0), m=None, parent=None, rot=(0, 0, 0), seg=20,
        smooth=True, r2=None, name="cyl", scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r,
                          radius2=r if r2 is None else r2, depth=depth)
    ob = link(_mesh_from_bm(bm, name), parent)
    ob.location, ob.rotation_euler, ob.scale = loc, rot, scale
    if smooth:
        for p in ob.data.polygons:
            if abs(p.normal.z) < 0.9:
                p.use_smooth = True
    if m:
        set_mat(ob, m)
    return ob


def cyl_between(a, b, r, m=None, parent=None, seg=12):
    a, b = Vector(a), Vector(b)
    d = b - a
    ob = cyl(r, d.length, loc=(a + b) / 2, m=m, parent=parent, seg=seg)
    ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return ob


def arc(major, minor, loc, m, parent=None, upper=False, rot=(math.pi / 2, 0, 0),
        span=1.0, name="arc"):
    """Halber Torus (Mund/Augenbraue). upper=False -> Lächeln (untere Hälfte)."""
    bm = bmesh.new()
    seg = 24
    verts = []
    ring = 8
    a0 = math.pi + (1 - span) * math.pi / 2 if not upper else (1 - span) * math.pi / 2
    a1 = a0 + span * math.pi
    for i in range(seg + 1):
        a = a0 + (a1 - a0) * i / seg
        c = Vector((math.cos(a) * major, math.sin(a) * major, 0))
        rowv = []
        for j in range(ring):
            b = 2 * math.pi * j / ring
            n = Vector((math.cos(a), math.sin(a), 0))
            p = c + n * math.cos(b) * minor + Vector((0, 0, 1)) * math.sin(b) * minor
            rowv.append(bm.verts.new(p))
        verts.append(rowv)
    for i in range(seg):
        for j in range(ring):
            bm.faces.new((verts[i][j], verts[i][(j + 1) % ring],
                          verts[i + 1][(j + 1) % ring], verts[i + 1][j]))
    bm.faces.new(list(reversed(verts[0])))
    bm.faces.new(verts[-1])
    ob = link(_mesh_from_bm(bm, name), parent)
    for p in ob.data.polygons:
        p.use_smooth = True
    ob.location, ob.rotation_euler = loc, rot
    set_mat(ob, m)
    return ob


def cap(r, cut_z, loc, m, parent=None, scale=(1, 1, 1), keep="above", seg=28, rings=16,
        name="cap", rot=(0, 0, 0)):
    """Kugelkappe (Haare): behält Teil über/unter cut_z (in Radien, -1..1)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    kill = [v for v in bm.verts if (v.co.z < cut_z * r if keep == "above" else v.co.z > cut_z * r)]
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    ob = link(_mesh_from_bm(bm, name), parent)
    md = ob.modifiers.new("sol", "SOLIDIFY")
    md.thickness = 0.03
    for p in ob.data.polygons:
        p.use_smooth = True
    ob.location, ob.scale, ob.rotation_euler = loc, scale, rot
    set_mat(ob, m)
    return ob


def text(body, size, loc=(0, 0, 0), m=None, parent=None, rot=(math.pi / 2, 0, 0),
         font="sign", extrude=0.01, align="CENTER", name="txt"):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.font = bpy.data.fonts.load(FONT_PATHS[font], check_existing=True)
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align
    cu.align_y = "CENTER"
    ob = link(bpy.data.objects.new(name, cu), parent)
    ob.location, ob.rotation_euler = loc, rot
    if m:
        ob.data.materials.append(m)
    return ob


def sign(body, loc, w, h, bg, fg=(1, 1, 1), size=None, parent=None, rot=(0, 0, 0),
         border=None, depth=0.06, font="sign"):
    """Schild: Platte + Text, Vorderseite zeigt nach -Y."""
    root = empty("sign", loc, parent)
    root.rotation_euler = rot
    if border:
        box((w + 0.08, depth * 0.8, h + 0.08), (0, depth * 0.2, 0), mat(border, 0.5), root)
    box((w, depth, h), (0, 0, 0), mat(bg, 0.55), root)
    text(body, size or h * 0.55, (0, -depth / 2 - 0.004, 0), mat(fg, 0.5, emit=0.3), root,
         font=font, extrude=0.004)
    return root


def flatten(ob):
    for p in ob.data.polygons:
        p.use_smooth = False


# ------------------------------------------------------------------ Figuren
SKIN = {
    "dark": (0.16, 0.075, 0.04),
    "brown": (0.30, 0.15, 0.075),
    "tan": (0.62, 0.36, 0.22),
    "light": (0.80, 0.55, 0.42),
}


class Char:
    """Cartoon-Figur mit großem Kopf. Wurzel an den Füßen, Blick nach -Y."""

    def __init__(self, loc=(0, 0, 0), skin="dark", hair="short", hair_col=(0.02, 0.015, 0.01),
                 top="none", top_col=(0.9, 0.9, 0.9), bottom="trunks",
                 bottom_col=(0.02, 0.02, 0.02), shoes=(0.02, 0.02, 0.02), gloves=None,
                 scale=1.0, mustache=False, beard=None, glasses=False, tattoo=False,
                 brows="normal", mouth="smile", eye_glow=None, belt=False, rot_z=0.0,
                 sleeves="short", build=1.0, bowtie=False, name="char", cap_col=None):
        self.parts = []
        S = SKIN.get(skin, skin)
        m_skin = mat(S, 0.55)
        m_skin_d = mat(tuple(c * 0.7 for c in S), 0.6)
        self.root = empty(name, loc)
        self.root.rotation_euler = (0, 0, rot_z)
        self.root.scale = (scale, scale, scale)
        self.body = empty("body", (0, 0, 0), self.root)
        R = self.root
        B = self.body
        w = build

        def add(ob):
            self.parts.append(ob)
            return ob

        # Beine (mit Hüft-Pivot)
        m_bot = mat(bottom_col, 0.6)
        self.legs = []
        for sx in (-1, 1):
            hip = empty("hip", (sx * 0.12 * w, 0, 0.62), B)
            leg_m = m_skin if bottom in ("trunks", "shorts") else m_bot
            add(cyl(0.085 * w, 0.56, (0, 0, -0.28), leg_m, hip))
            add(sphere(0.11, (0, -0.05, -0.58), mat(shoes, 0.4), hip, scale=(0.85, 1.35, 0.6)))
            if bottom == "trunks":
                pass
            elif bottom == "shorts":
                add(cyl(0.1 * w, 0.22, (0, 0, -0.1), m_bot, hip))
            self.legs.append(hip)
        # Hose/Shorts-Körper
        if bottom == "trunks":
            add(cyl(0.255 * w, 0.26, (0, 0, 0.62), m_bot, B, seg=28))
            add(cyl(0.262 * w, 0.06, (0, 0, 0.76), mat((0.92, 0.92, 0.92), 0.5), B, seg=28))
            for sx in (-1, 1):
                add(cyl(0.12 * w, 0.16, (sx * 0.12 * w, 0, 0.5), m_bot, B))
        else:
            add(cyl(0.25 * w, 0.24, (0, 0, 0.62), m_bot, B, seg=28))
        # Oberkörper
        m_top = m_skin if top == "none" else mat(top_col, 0.65)
        torso = add(sphere(0.3, (0, 0, 0.98), m_top, B, scale=(0.95 * w, 0.72 * w, 1.05)))
        if top == "none" and w > 0.95:
            # Brustmuskeln andeuten
            for sx in (-1, 1):
                add(sphere(0.12, (sx * 0.1, -0.17 * w, 1.06), m_skin, B, scale=(1.1, 0.5, 0.75)))
        if top == "jacket":
            add(box((0.04, 0.02, 0.5), (0, -0.215 * w, 0.98), mat((0.95, 0.95, 0.95)), B))
        if bowtie:
            for sx in (-1, 1):
                add(sphere(0.05, (sx * 0.05, -0.2, 1.22), mat((0.02, 0.02, 0.02)), B,
                           scale=(1.2, 0.5, 0.8)))
        if belt:
            add(cyl(0.27 * w, 0.12, (0, 0, 0.74), mat((1.0, 0.68, 0.12), 0.25, 1.0), B, seg=32))
            add(sphere(0.13, (0, -0.24 * w, 0.75), mat((1.0, 0.72, 0.15), 0.2, 1.0), B,
                       scale=(1.3, 0.35, 1.0)))
            add(sphere(0.05, (0, -0.29 * w, 0.75), mat((0.8, 0.05, 0.05), 0.2, emit=0.5), B,
                       scale=(1, 0.4, 1)))
        # Arme mit Schulter-Pivot
        self.arms = []
        arm_m = m_skin if (top == "none" or sleeves == "short") else m_top
        for sx in (-1, 1):
            sh = empty("shoulder", (sx * 0.3 * w, 0, 1.18), B)
            add(cyl(0.075 * w, 0.5, (0, 0, -0.25), arm_m, sh))
            if top != "none" and sleeves == "short":
                add(cyl(0.095 * w, 0.18, (0, 0, -0.07), m_top, sh))
            if gloves:
                add(sphere(0.16, (0, -0.02, -0.56), mat(gloves, 0.25), sh, scale=(0.95, 1.1, 1.15)))
                add(cyl(0.1, 0.12, (0, 0, -0.42), mat((0.95, 0.95, 0.95), 0.4), sh))
            else:
                add(sphere(0.085, (0, 0, -0.54), m_skin, sh))
            sh.rotation_euler = (0, -sx * 0.12, 0)
            self.arms.append(sh)
        # Kopf
        self.head = empty("head", (0, 0, 1.25), B)
        H = self.head
        add(cyl(0.09, 0.14, (0, 0, 0.03), m_skin, H))
        hz = 0.42
        add(sphere(0.38, (0, 0, hz), m_skin, H, scale=(1.0, 0.92, 0.98), seg=32, rings=16))
        for sx in (-1, 1):
            add(sphere(0.08, (sx * 0.37, 0.02, hz), m_skin, H, scale=(0.6, 0.8, 1)))
        # Augen
        m_white = mat((0.95, 0.95, 0.95), 0.3)
        m_pupil = mat((0.01, 0.01, 0.01), 0.2)
        if eye_glow:   # rot glühende Augen (Reveal)
            m_white = emission((1.0, 0.04, 0.02), 1.6)
            m_pupil = emission((0.25, 0.0, 0.0), 1.0)
        self.eyes = []
        for sx in (-1, 1):
            e = empty("eye", (sx * 0.13, -0.31, hz + 0.06), H)
            add(sphere(0.1, (0, 0, 0), m_white, e, scale=(1, 0.5, 1.2)))
            add(sphere(0.05, (0, -0.045, -0.01), m_pupil, e, scale=(1, 0.5, 1.1)))
            add(sphere(0.014, (0.02, -0.07, 0.03), emission((1, 1, 1), 3), e))
            self.eyes.append(e)
            # Augenbraue
            bz = 0.17 if brows != "angry" else 0.14
            br = add(box((0.13, 0.03, 0.035), (sx * 0.14, -0.33, hz + 0.06 + bz),
                         mat(hair_col if hair_col[0] < 0.5 else (0.6, 0.6, 0.6), 0.6), H,
                         bevel=0.01))
            tilt = {"angry": -0.35, "sad": 0.3, "normal": 0.0, "raised": 0.15}[brows]
            br.rotation_euler = (0, sx * tilt, 0)
        # Nase
        add(sphere(0.055, (0, -0.37, hz - 0.04), m_skin_d, H, scale=(1.15, 0.8, 0.8)))
        # Mund
        m_mouth = mat((0.18, 0.02, 0.02), 0.5)
        mz = hz - 0.17
        if mouth == "smile":
            add(arc(0.08, 0.016, (0, -0.33, mz + 0.03), m_mouth, H))
        elif mouth == "frown":
            add(arc(0.07, 0.016, (0, -0.33, mz - 0.02), m_mouth, H, upper=True))
        elif mouth == "flat":
            add(box((0.12, 0.02, 0.025), (0, -0.335, mz), m_mouth, H, bevel=0.01))
        elif mouth in ("grin", "open"):
            add(sphere(0.085, (0, -0.31, mz), m_mouth, H, scale=(1.2, 0.5, 0.6 if mouth == "grin" else 0.9)))
            add(box((0.15, 0.02, 0.035), (0, -0.345, mz + 0.025), m_white, H))
        # Haare
        if hair == "short":
            add(cap(0.395, 0.15, (0, 0.02, hz + 0.01), mat(hair_col, 0.8), H,
                    scale=(1.02, 0.95, 1.0), rot=(-0.25, 0, 0)))
        elif hair == "afro":
            add(cap(0.47, 0.0, (0, 0.05, hz + 0.08), mat(hair_col, 0.9), H, rot=(-0.3, 0, 0)))
        elif hair == "sides":   # Glatze mit Haarkranz
            for sx in (-1, 1):
                add(sphere(0.12, (sx * 0.33, 0.1, hz + 0.02), mat(hair_col, 0.8), H,
                           scale=(0.6, 1.4, 0.9)))
            add(sphere(0.18, (0, 0.3, hz + 0.02), mat(hair_col, 0.8), H, scale=(1.6, 0.5, 0.8)))
        elif hair == "flat":
            add(cap(0.40, 0.35, (0, 0.02, hz), mat(hair_col, 0.8), H, scale=(1.02, 0.96, 1.0)))
        elif hair == "cap" and cap_col:
            add(cap(0.40, 0.25, (0, 0.0, hz + 0.02), mat(cap_col, 0.6), H))
        if mustache:
            add(sphere(0.07, (0, -0.36, mz + 0.07), mat(hair_col, 0.8), H, scale=(1.6, 0.5, 0.45)))
        if beard:
            add(cap(0.385, -0.05, (0, -0.01, hz - 0.03), mat(beard, 0.9), H, keep="below",
                    scale=(1.0, 0.95, 1.0)))
            add(sphere(0.07, (0, -0.33, mz), m_mouth, H, scale=(1.1, 0.3, 0.5)))
        if glasses:
            gm = mat((0.05, 0.05, 0.05), 0.3)
            for sx in (-1, 1):
                ring = arc(0.075, 0.012, (sx * 0.13, -0.37, hz + 0.06), gm, H, span=2.0)
                add(ring)
            add(box((0.08, 0.015, 0.015), (0, -0.38, hz + 0.08), gm, H))
        if tattoo:
            tm = mat((0.02, 0.02, 0.03), 0.6)
            for k, (dx, dz, rr) in enumerate([(0.2, 0.08, 0.1), (0.22, 0.17, 0.08), (0.25, 0.0, 0.07)]):
                a = add(arc(rr, 0.01, (dx, -0.33, hz + dz), tm, H, upper=k % 2 == 0, span=0.7))
                a.rotation_euler = (math.pi / 2 - 0.25, 0.0, 0.5)
        self.add_outline()

    def add_outline(self, thick=0.016):
        om = outline_mat()
        for ob in self.parts:
            if ob.type != "MESH":
                continue
            ob.data.materials.append(om)
            md = ob.modifiers.new("outline", "SOLIDIFY")
            sx = max(ob.scale) * (self.root.scale[0])
            md.thickness = thick / max(sx, 0.2)
            md.offset = 1.0
            md.use_flip_normals = False
            md.use_rim = False
            md.material_offset = len(ob.data.materials) - 1

    # -------- Posen
    def arm(self, side, x=0.0, y=0.0, z=0.0):
        """side 0=rechts(Bild links), 1=links. Winkel in rad."""
        sx = -1 if side == 0 else 1
        self.arms[side].rotation_euler = (-x, -sx * 0.12 + y, z)

    def guard(self, amount=1.0):
        for s in (0, 1):
            self.arm(s, x=2.1 * amount, y=(-0.5 if s == 0 else 0.5) * amount)

    def raise_arm(self, side, amount=1.0):
        sx = -1 if side == 0 else 1
        self.arm(side, x=0.2 * amount, y=-sx * 2.6 * amount)

    def sit(self):
        for h in self.legs:
            h.rotation_euler = (math.pi / 2, 0, 0)
        self.body.location.z = -0.05

    def bob(self, t, amp=0.012, speed=2.0):
        self.body.location.z = amp * math.sin(t * speed * 2 * math.pi)
        self.head.rotation_euler.x = 0.03 * math.sin(t * speed * math.pi + 1)


# ------------------------------------------------------------------ Kamera
def camera(lens=35):
    cd = bpy.data.cameras.new("cam")
    cd.lens = lens
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 24
    cd.clip_start, cd.clip_end = 0.05, 400
    cam = link(bpy.data.objects.new("cam", cd))
    bpy.context.scene.camera = cam
    return cam


def look(cam, pos, target, roll=0.0):
    cam.location = Vector(pos)
    d = Vector(target) - Vector(pos)
    q = d.to_track_quat("-Z", "Y")
    cam.rotation_euler = q.to_euler()
    if roll:
        cam.rotation_euler.rotate(Euler((0, 0, roll)))


def area_light(loc, target, energy, size=2.0, color=(1, 1, 1), shape="SQUARE"):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object
    l.data.energy, l.data.size, l.data.color = energy, size, color
    l.data.shape = shape
    l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return l


def point_light(loc, energy, color=(1, 1, 1), radius=0.1):
    bpy.ops.object.light_add(type="POINT", location=loc)
    l = bpy.context.object
    l.data.energy, l.data.color = energy, color
    l.data.shadow_soft_size = radius
    return l


def spot_light(loc, target, energy, color=(1, 1, 1), angle=0.6, blend=0.4, radius=0.1):
    bpy.ops.object.light_add(type="SPOT", location=loc)
    l = bpy.context.object
    l.data.energy, l.data.color = energy, color
    l.data.spot_size, l.data.spot_blend = angle, blend
    l.data.shadow_soft_size = radius
    l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return l


def sun(rot, energy, color=(1, 1, 1), angle=0.05):
    bpy.ops.object.light_add(type="SUN")
    l = bpy.context.object
    l.data.energy, l.data.color, l.data.angle = energy, color, angle
    l.rotation_euler = rot
    return l


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(len(a)))
