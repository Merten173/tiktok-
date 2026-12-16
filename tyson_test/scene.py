"""Geschichts-Roulette – Mike Tyson (10 s, 720x1280, 30 fps).

Baut die komplette 3D-Szene mit bpy und rendert sie als PNG-Sequenz.
Aufruf:  python scene.py <ausgabeordner> [start end] [--preview]
"""
import math
import sys

import bpy
from mathutils import Vector

FPS = 30
FRAMES = 300
CUT = 121           # ab hier: Faktenkarte statt Roulette
LAND = 100          # Kugel liegt im Fach
N_SEG = 12
NAMES = ["CAESAR", "KLEOPATRA", "NAPOLEON", "CURIE", "EINSTEIN", "DA VINCI",
         "LINCOLN", "GANDHI", "TYSON", "GOETHE", "KOLUMBUS", "JEANNE D'ARC"]
TARGET = NAMES.index("TYSON")
SEG = 2 * math.pi / N_SEG

FONT_BOLD = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
FONT_XB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"

# Farbpalette (eigenes Design: Mitternachtsblau, Signalrot, Gold)
NAVY = (0.006, 0.010, 0.035, 1)
RED = (0.60, 0.012, 0.03, 1)
CHAR = (0.012, 0.014, 0.03, 1)
GOLD = (1.0, 0.55, 0.06, 1)
WHITE = (0.92, 0.92, 0.95, 1)


# ---------------------------------------------------------------- helpers
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, color, metal=0.0, rough=0.4, emit=0.0, emit_col=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = emit_col or color
    b.inputs["Emission Strength"].default_value = emit
    return m


def assign(obj, m):
    obj.data.materials.clear()
    obj.data.materials.append(m)


def text(body, size, font, m, extrude=0.04, bevel=0.01, align="CENTER"):
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = body
    cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.size = size
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.bevel_resolution = 2
    cu.align_x = align
    cu.align_y = "CENTER"
    ob = bpy.data.objects.new("txt_" + body[:10], cu)
    bpy.context.collection.objects.link(ob)
    assign(ob, m)
    return ob


def key_scale(ob, frames_vals):
    for f, s in frames_vals:
        ob.scale = (s, s, s)
        ob.keyframe_insert("scale", frame=f)


def pop(ob, start, end=None, length=8):
    """Elastisches Hereinploppen (mit Overshoot) und optional Wegploppen."""
    seq = [(1, 0.0), (start, 0.0), (start + length * 0.6, 1.18),
           (start + length, 1.0)]
    if end:
        seq += [(end - 5, 1.0), (end, 0.0)]
    key_scale(ob, seq)


def visible(ob, frames):
    """frames: Liste von (frame, sichtbar)."""
    for f, v in frames:
        ob.hide_render = not v
        ob.keyframe_insert("hide_render", frame=f)
        ob.hide_viewport = not v
        ob.keyframe_insert("hide_viewport", frame=f)


def sector(name, r0, r1, a0, a1, h, steps=10):
    verts, faces = [], []
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        for r in (r0, r1):
            for z in (0, h):
                verts.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(steps):
        b, n = i * 4, (i + 1) * 4
        # Reihenfolge je Schritt: (r0,0) (r0,h) (r1,0) (r1,h)
        faces += [(b + 1, b + 3, n + 3, n + 1),   # oben
                  (b + 0, n + 0, n + 2, b + 2),   # unten
                  (b + 2, n + 2, n + 3, b + 3),   # außen
                  (b + 0, b + 1, n + 1, n + 0)]   # innen
    last = steps * 4
    faces += [(0, 2, 3, 1), (last, last + 1, last + 3, last + 2)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def smooth01(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- scene
def build():
    reset()
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, FRAMES

    world = bpy.data.worlds.new("W")
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = NAVY
    world.node_tree.nodes["Background"].inputs[1].default_value = 1.0

    m_red = mat("red", RED, rough=0.25)
    m_char = mat("char", CHAR, rough=0.3)
    m_hit = mat("hit", RED, rough=0.25)            # TYSON-Feld, leuchtet auf
    m_gold = mat("gold", GOLD, metal=1.0, rough=0.22)
    m_white = mat("white", WHITE, rough=0.35)
    m_txtw = mat("txtw", WHITE, rough=0.5, emit=0.6)
    m_txtg = mat("txtg", GOLD, metal=0.6, rough=0.3, emit=0.8)
    m_txtr = mat("txtr", (0.9, 0.03, 0.05, 1), rough=0.3, emit=1.2)
    m_base = mat("base", (0.02, 0.025, 0.06, 1), rough=0.5)
    m_ball = mat("ball", (1, 1, 1, 1), rough=0.08)

    # Leuchten des Treffer-Feldes
    hb = m_hit.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for f, v in [(1, 0), (LAND, 0), (LAND + 5, 6), (LAND + 10, 2.5), (CUT, 3)]:
        hb.default_value = v
        hb.keyframe_insert("default_value", frame=f)

    # ---------------- Roulette-Rad (dreht sich als Ganzes)
    wheel = bpy.data.objects.new("wheel", None)
    sc.collection.objects.link(wheel)

    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=4.3, depth=0.5,
                                        location=(0, 0, -0.25))
    base = bpy.context.object
    assign(base, m_base)

    bpy.ops.mesh.primitive_torus_add(major_radius=3.95, minor_radius=0.16,
                                     major_segments=96, location=(0, 0, 0.18))
    rim = bpy.context.object
    assign(rim, m_gold)

    for i, name in enumerate(NAMES):
        a0, a1 = i * SEG, (i + 1) * SEG
        s = sector(f"seg{i}", 1.15, 3.75, a0 + 0.004, a1 - 0.004, 0.2)
        assign(s, m_hit if i == TARGET else (m_red if i % 2 == 0 else m_char))
        s.parent = wheel
        bpy.ops.object.shade_flat()
        # Goldene Trennstege als Fächer für die Kugel
        bpy.ops.mesh.primitive_cube_add(size=1)
        d = bpy.context.object
        d.scale = (0.75, 0.035, 0.11)
        rr = 3.35
        d.location = (rr * math.cos(a0), rr * math.sin(a0), 0.31)
        d.rotation_euler = (0, 0, a0)
        assign(d, m_gold)
        d.parent = wheel
        # Name radial auf das Feld
        ac = (a0 + a1) / 2
        t = text(name, 0.36 if len(name) < 9 else 0.29, FONT_XB,
                 m_txtg if i == TARGET else m_txtw, extrude=0.015, bevel=0.004)
        t.location = (2.2 * math.cos(ac), 2.2 * math.sin(ac), 0.21)
        t.rotation_euler = (0, 0, ac)
        t.parent = wheel

    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=1.15, radius2=0.25,
                                    depth=0.7, location=(0, 0, 0.35))
    cone = bpy.context.object
    assign(cone, m_gold)
    bpy.ops.object.shade_smooth()
    for arm in range(4):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.05, depth=1.6,
                                            location=(0, 0, 0.82))
        c = bpy.context.object
        c.rotation_euler = (math.pi / 2, 0, arm * math.pi / 4)
        assign(c, m_gold)
        c.parent = wheel
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16, location=(0, 0, 0.9))
    assign(bpy.context.object, m_gold)
    bpy.ops.object.shade_smooth()
    for o in (base, rim, cone):
        o.parent = wheel

    # Raddrehung: bremst bis LAND ab, danach leichtes Nachdrehen
    def wheel_angle(f):
        x = min(f, LAND + 20) / (LAND + 20)
        return 2.6 * math.pi * (1 - (1 - x) ** 2)

    # Kugel: läuft gegen die Drehrichtung, springt und fällt ins TYSON-Fach
    rel_end = (TARGET + 0.5) * SEG

    def ball_rel(f):
        x = min(f, LAND) / LAND
        return rel_end - 7.0 * math.pi * (1 - x) ** 2.2

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.17, segments=32, ring_count=16)
    ball = bpy.context.object
    ball.name = "ball"
    assign(ball, m_ball)
    bpy.ops.object.shade_smooth()
    ticks = []
    prev = None
    for f in range(1, CUT + 1):
        wa = wheel_angle(f)
        rel = ball_rel(f)
        x = f / LAND
        r = 3.65 - 0.55 * smooth01((x - 0.7) / 0.3)
        hop = 0.0
        if 0.7 < x < 1.0:   # kleine Sprünge über die Stege
            hop = abs(math.sin((x - 0.7) * 3 * math.pi * 3)) * 0.35 * (1 - x) / 0.3
        a = wa + rel
        ball.location = (r * math.cos(a), r * math.sin(a), 0.38 + hop)
        ball.keyframe_insert("location", frame=f)
        wheel.rotation_euler = (0, 0, wa)
        wheel.keyframe_insert("rotation_euler", frame=f)
        seg_idx = math.floor(rel / SEG)
        if prev is not None and seg_idx != prev and f <= LAND:
            ticks.append(f)
        prev = seg_idx

    # Endposition des TYSON-Feldes (Welt) für die Kamerafahrt
    wa_end = wheel_angle(CUT)
    tys = Vector((3.0 * math.cos(wa_end + rel_end),
                  3.0 * math.sin(wa_end + rel_end), 0.3))

    # ---------------- Licht
    def area(loc, energy, size, color=(1, 1, 1)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        l = bpy.context.object
        l.data.energy, l.data.size, l.data.color = energy, size, color
        d = Vector((0, 0, 0)) - Vector(loc)
        l.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        return l

    area((-5, -6, 10), 2500, 6)
    area((7, 2, 6), 1200, 4, (1.0, 0.75, 0.5))
    area((0, 8, 4), 800, 6, (0.4, 0.5, 1.0))

    # ---------------- Kamera
    cam_d = bpy.data.cameras.new("cam")
    cam_d.lens = 30
    cam_d.sensor_fit = "VERTICAL"
    cam_d.sensor_height = 36
    cam = bpy.data.objects.new("cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    aim = bpy.data.objects.new("aim", None)
    sc.collection.objects.link(aim)
    tr = cam.constraints.new("TRACK_TO")
    tr.target = aim
    tr.track_axis, tr.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"

    def cam_key(f, loc, look, interp="BEZIER"):
        cam.location = loc
        cam.keyframe_insert("location", frame=f)
        aim.location = look
        aim.keyframe_insert("location", frame=f)

    cam_key(1, (0, -9.6, 12.0), (0, 0.2, 0))
    cam_key(LAND - 10, (0.9, -8.3, 10.6), (0, 0.2, 0))
    push = tys + Vector((0, 0, 3.2)) + (tys.normalized() * -1.2)
    cam_key(CUT - 1, tuple(push), tuple(tys))

    # ---------------- Overlay-Texte im Roulette-Teil (an Kamera geheftet)
    def hud(ob, x, y, dist=8.0, tilt=0.0):
        ob.parent = cam
        ob.location = (x, y, -dist)
        ob.rotation_euler = (tilt, 0, 0)

    t1 = text("GESCHICHTS-", 0.62, FONT_XB, m_txtw, extrude=0.08, bevel=0.015)
    hud(t1, 0, 3.35, tilt=0.12)
    t2 = text("ROULETTE", 0.95, FONT_XB, m_txtg, extrude=0.12, bevel=0.02)
    hud(t2, 0, 2.55, tilt=0.12)
    t3 = text("Wer ist heute dran?", 0.42, FONT_BOLD, m_txtw, extrude=0.03)
    hud(t3, 0, -3.25)
    pop(t1, 3, LAND - 2)
    pop(t2, 7, LAND - 2)
    pop(t3, 30, LAND - 2)

    # ---------------- Teil 2: Faktenkarte (separater Ort, ab CUT)
    O = Vector((100, 0, 0))
    part2 = []

    bpy.ops.mesh.primitive_plane_add(size=60, location=O + Vector((0, 6, 0)),
                                     rotation=(math.pi / 2, 0, 0))
    back = bpy.context.object
    m_back = mat("back", (0.01, 0.015, 0.05, 1), rough=0.9)
    assign(back, m_back)
    part2.append(back)

    # Ring-Spotlight-Scheibe hinter dem Handschuh
    bpy.ops.mesh.primitive_torus_add(major_radius=2.25, minor_radius=0.06,
                                     major_segments=128,
                                     location=O + Vector((0, 3, 0.9)),
                                     rotation=(math.pi / 2, 0, 0))
    ring = bpy.context.object
    assign(ring, mat("ringm", GOLD, emit=4.0))
    part2.append(ring)
    bpy.ops.mesh.primitive_circle_add(vertices=128, radius=2.15, fill_type="NGON",
                                      location=O + Vector((0, 3.05, 0.9)),
                                      rotation=(math.pi / 2, 0, 0))
    disc = bpy.context.object
    assign(disc, mat("disc", (0.08, 0.005, 0.015, 1), rough=0.6, emit=0.6))
    part2.append(disc)

    # Stilisierter Boxhandschuh aus Grundkörpern
    glove = bpy.data.objects.new("glove", None)
    sc.collection.objects.link(glove)
    glove.location = O + Vector((0, 0.5, 0.9))
    m_glove = mat("glove", (0.55, 0.01, 0.02, 1), rough=0.18)
    m_cuff = mat("cuff", (0.9, 0.9, 0.92, 1), rough=0.3)
    parts = []
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=48, ring_count=24)
    fist = bpy.context.object
    fist.scale = (0.95, 0.85, 1.15)
    fist.location = (0, 0, 0.35)
    parts.append((fist, m_glove))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.42, segments=32, ring_count=16)
    thumb = bpy.context.object
    thumb.scale = (0.8, 0.85, 1.35)
    thumb.location = (-0.85, -0.25, 0.05)
    thumb.rotation_euler = (0, 0.4, 0)
    parts.append((thumb, m_glove))
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.72, depth=0.95,
                                        location=(0, 0, -0.9))
    cuff = bpy.context.object
    parts.append((cuff, m_cuff))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.74, minor_radius=0.07,
                                     location=(0, 0, -0.62))
    parts.append((bpy.context.object, m_glove))
    for o, m in parts:
        assign(o, m)
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.shade_smooth()
        o.select_set(False)
        o.parent = glove
    glove.scale = (0.95, 0.95, 0.95)
    for f, rz, s in [(CUT, -1.2, 0.0), (CUT + 10, 0.25, 1.05), (CUT + 14, 0.0, 0.95),
                     (FRAMES, -0.45, 0.95)]:
        glove.rotation_euler = (0.25, 0.15, rz)
        glove.keyframe_insert("rotation_euler", frame=f)
        glove.scale = (s, s, s)
        glove.keyframe_insert("scale", frame=f)
    part2 += [glove] + [p for p, _ in parts]

    def card_text(body, size, font, m, z, start, ex=0.1, bv=0.02):
        t = text(body, size, font, m, extrude=ex, bevel=bv)
        t.location = O + Vector((0, -0.6, z))
        t.rotation_euler = (math.pi / 2, 0, 0)
        pop(t, start)
        part2.append(t)
        return t

    card_text("MIKE TYSON", 0.95, FONT_XB, m_txtg, 4.55, CUT + 2, ex=0.16, bv=0.03)
    card_text("1986", 1.75, FONT_XB, m_txtw, -2.0, CUT + 16, ex=0.25, bv=0.03)
    card_text("MIT NUR 20 JAHREN", 0.5, FONT_XB, m_txtr, -3.35, CUT + 40, ex=0.06)
    card_text("Jüngster Schwergewichts-", 0.44, FONT_BOLD, m_txtw, -4.25, CUT + 75,
              ex=0.04, bv=0.008)
    card_text("Weltmeister aller Zeiten", 0.44, FONT_BOLD, m_txtw, -4.9, CUT + 82,
              ex=0.04, bv=0.008)
    card_text("#GESCHICHTSROULETTE", 0.22, FONT_BOLD, m_txtg, -5.95, CUT + 100,
              ex=0.01, bv=0.0)

    # Lichter für Teil 2
    def spot(loc, energy, color=(1, 1, 1), size=3):
        l = area(tuple(O + Vector(loc)), energy, size, color)
        l.rotation_euler = (O + Vector((0, 0, 0.5)) - l.location).to_track_quat(
            "-Z", "Y").to_euler()
        part2.append(l)

    spot((-4, -6, 5), 900)
    spot((5, -4, 2), 600, (1, 0.6, 0.35))
    spot((0, -3, -6), 300, (0.35, 0.45, 1))

    # Teil 2 erst ab CUT sichtbar, Rad danach weg (spart Renderzeit)
    for o in part2:
        visible(o, [(1, False), (CUT, True)])
    for o in [ball, base, rim, cone] + [c for c in wheel.children]:
        visible(o, [(1, True), (CUT, False)])

    # Kamera springt zu Teil 2: leichte Dolly-Fahrt auf die Karte
    cam_key(CUT, tuple(O + Vector((0.6, -11.8, 0.9))), tuple(O + Vector((0, 0, -0.35))))
    cam_key(FRAMES, tuple(O + Vector((-0.4, -10.6, 0.5))), tuple(O + Vector((0, 0, -0.35))))
    # Hartschnitt: Kamera-Keys an CUT-1/CUT konstant interpolieren
    for ob in (cam, aim):
        for fc in all_fcurves(ob.animation_data.action):
            for k in fc.keyframe_points:
                if abs(k.co[0] - (CUT - 1)) < 0.5:
                    k.interpolation = "CONSTANT"

    # ---------------- Render
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 16
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.render.image_settings.file_format = "PNG"
    sc.render.film_transparent = False
    return ticks


def all_fcurves(action):
    if hasattr(action, "fcurves"):
        return list(action.fcurves)
    return [fc for layer in action.layers for strip in layer.strips
            for bag in strip.channelbags for fc in bag.fcurves]


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = args[0]
    ticks = build()
    sc = bpy.context.scene
    # Kugel-Keys linear (gleichmäßige Bewegung pro Frame)
    ball = bpy.data.objects["ball"]
    for fc in all_fcurves(ball.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
    with open(out.rstrip("/") + "_ticks.txt", "w") as fh:
        fh.write(" ".join(map(str, ticks)))
    if "--preview" in sys.argv:
        sc.render.resolution_percentage = 50
        sc.cycles.samples = 8
    start, end = (int(args[1]), int(args[2])) if len(args) > 2 else (1, FRAMES)
    if "--frames" in sys.argv:
        frames = [int(x) for x in args[1:]]
    else:
        frames = range(start, end + 1)
    for f in frames:
        sc.frame_set(f)
        sc.render.filepath = f"{out}/f{f:04d}.png"
        bpy.ops.render.render(write_still=True)
