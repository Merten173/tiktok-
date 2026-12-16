"""2,5D-Look: flache 2D-Figuren (Billboards) in texturierter 3D-Umgebung.

Bausteine für Materialien mit Abnutzung (Noise-Flecken, Bump), Billboards mit
Alpha und weichem Schatten, Kamera mit Tiefenunschärfe, Nachbearbeitung.
"""
import math

import bpy
from mathutils import Vector

import lib


def grunge(color, dirt=(0.35, 0.3, 0.25), scale=3.0, amount=0.35, rough=0.85, bump=0.15,
           stains=True, name="grunge"):
    """Principled-Material mit Fleckigkeit, Schmutz und leichter Struktur."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = scale
    n1.inputs["Detail"].default_value = 10
    n1.inputs["Roughness"].default_value = 0.6
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[1].position = 0.75
    nt.links.new(n1.outputs["Fac"], ramp.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*[c * (1 - amount) + d * amount for c, d in zip(color, dirt)], 1)
    mix.inputs["B"].default_value = (*color, 1)
    nt.links.new(ramp.outputs[0], mix.inputs["Factor"])
    out_col = mix.outputs["Result"]
    if stains:
        n2 = nt.nodes.new("ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = scale * 0.35
        n2.inputs["Detail"].default_value = 4
        nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
        r2 = nt.nodes.new("ShaderNodeValToRGB")
        r2.color_ramp.elements[0].position = 0.55
        r2.color_ramp.elements[1].position = 0.62
        nt.links.new(n2.outputs["Fac"], r2.inputs[0])
        mix2 = nt.nodes.new("ShaderNodeMix")
        mix2.data_type = "RGBA"
        nt.links.new(r2.outputs[0], mix2.inputs["Factor"])
        nt.links.new(out_col, mix2.inputs["A"])
        mix2.inputs["B"].default_value = (*[c * 0.6 for c in color], 1)
        out_col = mix2.outputs["Result"]
    nt.links.new(out_col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    if bump:
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        n3 = nt.nodes.new("ShaderNodeTexNoise")
        n3.inputs["Scale"].default_value = scale * 12
        n3.inputs["Detail"].default_value = 8
        nt.links.new(tc.outputs["Object"], n3.inputs["Vector"])
        nt.links.new(n3.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def tiles(color, gap=(0.18, 0.17, 0.16), scale=1.6, name="tiles"):
    """Bodenfliesen: Ziegel-Textur + Grunge."""
    m = grunge(color, scale=2.0, amount=0.3, name=name)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    src = b.inputs["Base Color"].links[0].from_socket
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0.0
    br.inputs["Scale"].default_value = scale
    br.inputs["Mortar Size"].default_value = 0.015
    br.inputs["Brick Width"].default_value = 1.0
    br.inputs["Row Height"].default_value = 1.0
    nt.links.new(src, br.inputs["Color1"])
    nt.links.new(src, br.inputs["Color2"])
    br.inputs["Mortar"].default_value = (*gap, 1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    return m


def billboard(png, height, loc, parent=None, flat=0.55, name="bb", pivot=(0.5, 0.0)):
    """Bild-Ebene mit Alpha, Vorderseite nach -Y. pivot = Ankerpunkt (0..1) im Bild."""
    img = bpy.data.images.load(png, check_existing=True)
    w, h = img.size
    aspect = w / h
    W, H = height * aspect, height
    import bmesh
    bm = bmesh.new()
    px, pz = pivot
    vs = [bm.verts.new(((x - px) * W, 0, (z - pz) * H)) for x, z in ((0, 0), (1, 0), (1, 1), (0, 1))]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new()
    for loop, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = (u, v)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    lib.link(ob, parent)
    ob.location = loc
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img
    t.interpolation = "Cubic"
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    # teilweise selbstleuchtend -> flacher Cartoon-Look, Licht färbt trotzdem leicht
    nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = flat
    b.inputs["Roughness"].default_value = 1.0
    b.inputs["Specular IOR Level"].default_value = 0.0
    m.blend_method = "HASHED" if hasattr(m, "blend_method") else None
    ob.data.materials.append(m)
    return ob


class FlatChar:
    """Scherenschnitt-Puppe aus Kopf, Körper, zwei Armen (Billboards)."""

    def __init__(self, parts, loc, height=1.9, flat=0.55, name="fc", shoulder=0.14):
        self.root = lib.empty(name, loc)
        h = height
        self.body = billboard(parts["body"], h * 0.62, (0, 0, 0), self.root, flat, name + "_body")
        self.arms = []
        for sx in (-1, 1):
            piv = lib.empty("sh", (sx * h * shoulder, -0.03, h * 0.565), self.root)
            a = billboard(parts["arm"], h * 0.36, (0, 0, 0), piv, flat, name + "_arm", pivot=(0.5, 1.0))
            self.arms.append(piv)
        self.head = billboard(parts["head"], h * 0.47, (0, -0.02, h * 0.52), self.root, flat,
                              name + "_head", pivot=(0.5, 0.0))
        # weicher Kontaktschatten am Boden
        self.shadow = contact_shadow(h * 0.22, self.root)

    def arm(self, side, angle):
        """Drehung in der Bildebene (Rad, positiv = nach außen hoch)."""
        sx = -1 if side == 0 else 1
        self.arms[side].rotation_euler = (0, sx * -angle, 0)


def contact_shadow(r, parent, strength=0.55):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=32, radius=1.0)
    me = bpy.data.meshes.new("cs")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("cs", me)
    lib.link(ob, parent)
    ob.location = (0, 0.05, 0.004)
    ob.scale = (r * 1.4, r * 0.55, 1)
    m = bpy.data.materials.new("cs")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    out = nt.nodes["Material Output"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    g = nt.nodes.new("ShaderNodeTexGradient")
    g.gradient_type = "SPHERICAL"
    nt.links.new(tc.outputs["Object"], g.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 0.6
    ramp.color_ramp.elements[1].color = (strength, strength, strength, 1)
    nt.links.new(g.outputs["Color"], ramp.inputs[0])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    df = nt.nodes.new("ShaderNodeBsdfDiffuse")
    df.inputs["Color"].default_value = (0.02, 0.015, 0.01, 1)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ramp.outputs["Color"], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(df.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    me.materials.append(m)
    ob.visible_shadow = False
    return ob


def chipped(base, under, scale=3.0, amount=0.5, name="chip"):
    """Abblätternde Farbe: base-Farbe mit Stellen, an denen 'under' durchscheint."""
    m = grunge(base, scale=scale, amount=0.4, name=name)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    src = b.inputs["Base Color"].links[0].from_socket
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale * 2.2
    n.inputs["Detail"].default_value = 12
    n.inputs["Roughness"].default_value = 0.7
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position = 0.62 - 0.1 * amount
    r.color_ramp.elements[1].position = 0.64 - 0.1 * amount
    nt.links.new(n.outputs["Fac"], r.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    nt.links.new(r.outputs[0], mx.inputs["Factor"])
    nt.links.new(src, mx.inputs["A"])
    mx.inputs["B"].default_value = (*under, 1)
    nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    return m


def dof(cam, focus_obj, fstop=2.2):
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = focus_obj
    cam.data.dof.aperture_fstop = fstop


def grade(path_in, path_out, warm=1.0, grain=0.014, vignette=0.45, glow=0.25, seed=0):
    """Nachbearbeitung: warme Farbgebung, Leuchten um Lichter, Vignette, Filmkorn."""
    import numpy as np
    from PIL import Image, ImageFilter
    im = Image.open(path_in).convert("RGB")
    a = np.asarray(im).astype(np.float32) / 255
    # Glow aus hellen Bereichen
    bright = np.clip((a - 0.75) / 0.25, 0, 1)
    g = Image.fromarray((bright * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(18))
    a = a + glow * np.asarray(g).astype(np.float32) / 255
    # warme Tönung (Schatten leicht oliv/braun, Lichter gelblich)
    a = a * np.array([1.0 + 0.06 * warm, 1.0 + 0.02 * warm, 1.0 - 0.08 * warm])
    a = a ** np.array([0.97, 1.0, 1.06])
    # S-Kurve
    a = np.clip(a, 0, 1)
    a = a + 0.12 * (a - a ** 2) * (2 * a - 1) * -1
    # Vignette
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    a = a * (1 - vignette * np.clip(r - 0.55, 0, 1) ** 1.5)[..., None]
    # Filmkorn
    rng = np.random.default_rng(seed)
    a = a + rng.normal(0, grain, (h, w, 1))
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(path_out)
