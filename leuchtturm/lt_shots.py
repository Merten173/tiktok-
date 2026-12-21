"""Shot-Timeline: setzt für jede Zeit t (Sekunden) Kamera, Figuren und Lichter.

Zeiten stammen aus der Wort-Analyse der Stimme (words.json, +9 Halbtöne, Original-Huss eingesetzt).
"""
import math

import bpy
from mathutils import Vector

import lt_world as WD

W = WD.W
LH = Vector((10, 10, 3.4))           # Fuß des Leuchtturms
GAL = LH.z + 18.35                    # Galerieboden
DOOR = Vector((10, 6.85, 3.4))        # Boden vor der Tür
TD = Vector((13.6, 6.4, 3.42))        # Falltür


def V(*a):
    return Vector(a)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def sm(x):
    return WD.L.ease(x)


def lerpv(a, b, t):
    return Vector(a).lerp(Vector(b), t)


def hsh(n):
    x = math.sin(n * 12.9898 + 78.233) * 43758.5453
    return x - math.floor(x)


def flicker(t, rate=14.0, depth=0.85):
    k = int(t * rate)
    return 1.0 - depth * (hsh(k) > 0.55) * hsh(k + 7)


# ------------------------------------------------------------------ Kamera
def cam(pos, target, lens=30, roll=0.0, shake=0.0, t=0.0):
    c = W["cam"]
    p = Vector(pos)
    if shake:
        p += Vector((math.sin(t * 31) + 0.5 * math.sin(t * 57), math.cos(t * 27) * 0.7, math.sin(t * 43))) * shake
    WD.L.look(c, p, target, roll)
    c.data.lens = lens


# ------------------------------------------------------------------ Licht-Zustände
def lamp(level):
    level = max(0.0, level)
    W["lamp_em"].default_value = 40 * level
    W["lamp_light"].data.energy = 2500 * level
    W["beam_alpha"].default_value = 0.30 * min(1.0, level)
    W["beam_spot"].data.energy = 60000 * level
    W["glass_em"].default_value = 0.9 * level
    W["lens_em"].default_value = 2.0 * level
    W["lens_light"].data.energy = 350 * level


def night(t):
    W["world_col"].default_value = (0.012, 0.02, 0.05, 1)
    W["world_str"].default_value = 1.0
    m = W["moon"]
    m.data.energy, m.data.color = 1.3, (0.55, 0.65, 1.0)
    m.rotation_euler = (math.radians(55), 0, math.radians(150))
    W["moon_obj"].hide_render = False
    W["sea_color"].default_value = (0.015, 0.05, 0.1, 1)
    for k, s in W["fog_alpha"]:
        k.default_value, s.default_value = 0.3, 0.4
    for w in W["windows"]:
        w.default_value = 6.0
    bpy.data.materials["star"].node_tree.nodes["Emission"].inputs[1].default_value = 8.0


def day(t):
    W["world_col"].default_value = (0.42, 0.62, 0.95, 1)
    W["world_str"].default_value = 0.7
    m = W["moon"]
    m.data.energy, m.data.color = 2.0, (1.0, 0.93, 0.8)
    m.rotation_euler = (math.radians(40), 0, math.radians(-35))
    W["moon_obj"].hide_render = True
    W["sea_color"].default_value = (0.04, 0.22, 0.4, 1)
    for k, s in W["fog_alpha"]:
        k.default_value, s.default_value = 0.3, 1.2
    for w in W["windows"]:
        w.default_value = 0.0
    bpy.data.materials["star"].node_tree.nodes["Emission"].inputs[1].default_value = 0.0
    lamp(0.0)


def hide_chars():
    for c in [W["ben"], W["me"]] + W["adults"]:
        WD.place(c, (0, 0, -300))
        WD.pose(c)
        c.torch_body.hide_render = True


def reset(t):
    night(t)
    lamp(1.0)
    hide_chars()
    W["beam_rot"].rotation_euler = (0, 0, t * 0.9)
    W["sea_map"].default_value = (t * 0.35, t * 0.2, t * 0.15)
    W["eyes_em"].default_value = 0.0
    W["eyes_root"].location = (0, 0, -400)
    for e in W["eye_objs"]:
        e.scale.z = e.scale.x * 0.5 / 0.75
    W["island"].location = (0, 0, 0)
    W["island"].rotation_euler = (0, 0, 0)
    W["spikes"].location = (0, 0, -16)
    giant(-40, 0.0)
    W["door"].rotation_euler = (0, 0, 0)
    W["door_glow"].default_value = 2.5
    W["hinge"].rotation_euler = (0, 0, 0)
    for pl in W["room_lights"]:
        pl.data.energy = 800
    W["alarm_em"].default_value = 0.0
    W["alarm_light"].data.energy = 0
    W["tank_em"].default_value = 5.0
    W["flash"].data.energy = 0
    W["fill"].data.energy = 0
    W["screen_em"].default_value = 1.5
    for g, r in W["gears"]:
        g.rotation_euler = (math.pi / 2, 0, t * 0.6 / r)
    for pl in W["stair_lights"]:
        pl.data.energy = 120
    W["clock_em"].default_value = 8.0


def show_eyes(level):
    W["eyes_root"].location = (0, 0, 0)
    W["eyes_em"].default_value = 25.0 * level


def walk(c, a, b, u, yaw=None, rate=9.0, amp=0.6, **kw):
    a, b = Vector(a), Vector(b)
    p = a.lerp(b, clamp(u))
    d = b - a
    y = math.atan2(d.x, -d.y) if yaw is None else yaw
    WD.place(c, p, y)
    dist = (b - a).length * clamp(u)
    WD.pose(c, phase=dist * rate, amp=amp, **kw)
    return p


def torch_on(c, spot_target=None):
    c.torch_body.hide_render = False


def sit(c, pos, yaw, **kw):
    p = Vector(pos)
    WD.place(c, (p.x, p.y, p.z - 0.5), yaw)
    WD.pose(c, **kw)
    c.leg[0].rotation_euler = (-1.5, 0, 0.12)
    c.leg[1].rotation_euler = (-1.5, 0, -0.12)


# ------------------------------------------------------------------ Spirale im Leuchtturm
SO = Vector((300, 0, 0))


def spiral(a, rad=1.95):
    return Vector((SO.x + rad * math.cos(a), SO.y + rad * math.sin(a), a / (2 * math.pi) * 6 + 0.08))


def spiral_run(c, a, t, lead=0.0):
    p = spiral(a + lead)
    tang = Vector((-math.sin(a + lead), math.cos(a + lead), 0))
    WD.place(c, p, math.atan2(tang.x, -tang.y))
    WD.pose(c, phase=t * 15 + lead * 3, amp=0.9, lean=0.25, bob=0.08, mouth=0.4, brows=0.8)
    return p


def huss_cuts(t, t0, alarm=False):
    """Drei schnelle Schnitte auf „Huss. Huss. Huss.“ (je ~0.35 s), Kinder rennen die Wendeltreppe hoch."""
    a = 9.0 + (t - t0) * 2.4
    pb = spiral_run(W["ben"], a, t, 0.45)
    pm = spiral_run(W["me"], a, t, 0.0)
    k = int((t - t0) / 0.35)
    if alarm:
        for i, pl in enumerate(W["stair_lights"]):
            pl.data.energy = 120 * flicker(t + i, 18, 0.95)
    if k <= 0:
        cp = spiral(a + 1.25, 2.85) + V(0, 0, 0.9)
        cam(cp, pm + V(0, 0, 1.0) + (pb - pm) * 0.5, 18, roll=0.15, t=t, shake=0.04)
    elif k == 1:
        cp = spiral(a + 1.5, 2.7) + V(0, 0, 1.7)
        cam(cp, pb + V(0, 0, 1.2), 24, roll=-0.12, t=t, shake=0.04)
    else:
        mid = pm + (pb - pm) * 0.5
        cp = V(SO.x, SO.y, mid.z + 1.1)
        cam(cp, mid + V(0, 0, 0.9), 20, roll=-0.25, t=t, shake=0.03)


# ------------------------------------------------------------------ Shots
def s_aerial(t, u, T):
    a = -2.2 + 0.45 * u / T
    r = 72 - 12 * u / T
    cam(V(math.cos(a) * r, math.sin(a) * r, 40 - 12 * u / T), V(4, 6, 8), 24)


def s_lh_low(t, u, T):
    cam(V(16 - 1.5 * u / T, -4.5, 4.4), V(10, 10, 16 + 5 * u / T), 20)


def s_village(t, u, T):
    cam(lerpv((-15, -17, 3.6), (-11, -13.5, 3.9), u / T), V(4, 6, 13), 22)


def s_shore(t, u, T):
    cam(lerpv((-32.5, -25.0, 2.0), (-34.0, -26.6, 1.8), sm(u / T)), V(-62, -52, 4.0), 24)


D_PATH = Vector((13, 10.5, 0)).normalized()
N_PATH = Vector((-D_PATH.y, D_PATH.x, 0))


def s_walk(t, u, T):
    base = V(-5, -5, 2.05)
    p0 = base + D_PATH * (u * 1.1)
    yaw = math.atan2(D_PATH.x, -D_PATH.y)
    for c, side in ((W["ben"], 0.55), (W["me"], -0.55)):
        p = p0 + N_PATH * side
        WD.place(c, p, yaw)
        head = (0, 0)
        arms = None
        if c is W["ben"] and t > 11.3:
            head = (-min(1.0, (t - 11.3) * 4) * 1.2, 0)
        if c is W["ben"] and t > 11.6:
            arms = ((-2.8 + 0.3 * math.sin(t * 14), 0, -0.3), -0.3)
        WD.pose(c, phase=u * 9 + (1.5 if side > 0 else 0), amp=0.55, head=head, arms=arms)
    tgt = p0 + D_PATH * 3 + V(0, 0, 2.2)
    cp = p0 - D_PATH * 4.0 - N_PATH * 1.6 + V(0, 0, 2.0)
    cam(cp, tgt, 22)


def s_door(t, u, T):
    o = W["door"]
    o.rotation_euler = (0, 0, -1.7 * sm((t - 12.5) / 0.8))
    for c, dx in ((W["ben"], 0.45), (W["me"], -0.45)):
        WD.place(c, DOOR + V(dx, -1.6 + 0.6 * sm(u / T), 0), math.pi)
        WD.pose(c, phase=u * 8 if u < 0.6 else None, amp=0.4)
    cam(V(11.2 - 0.6 * u / T, 0.2 + 0.8 * u / T, 5.4), DOOR + V(0, 0, 1.7), 24)


def s_roofs(t, u, T):
    for i, w in enumerate(W["windows"]):
        w.default_value = 6.0 if t < 14.5 + i * 0.22 else 0.0
    cam(lerpv((-2, -24, 13), (-4, -22, 11), u / T), V(-9, -4, 3), 26)


def s_except(t, u, T):
    W["door"].rotation_euler = (0, 0, -1.7)
    for i, w in enumerate(W["windows"]):
        w.default_value = 0.0
    turn = sm((t - 17.9) / 0.4)
    for c, dx in ((W["ben"], 0.45), (W["me"], -0.45)):
        WD.place(c, DOOR + V(dx, -0.7, 0), turn * math.pi)
        WD.pose(c, head=(0.25 * (1 if dx > 0 else -1) * (1 - turn), 0), brows=-0.6,
                blink=1.0 if (c is W["ben"] and 17.2 < t < 17.4) else 0.0)
    cam(V(10, 2.6 - 0.4 * u / T, 4.75), DOOR + V(0, -0.7, 1.45), 28)


def s_huss1(t, u, T):
    huss_cuts(t, 18.42)


def s_up(t, u, T):
    a = 10.2 + (t - 19.5) * 1.2
    spiral_run(W["ben"], a + 6.5, t, 0.5)
    spiral_run(W["me"], a + 6.5, t, 0.0)
    cam(V(SO.x + 0.05, SO.y - 0.05, 0.6), V(SO.x, SO.y + 0.02, 40), 14, roll=(t - 19.5) * 0.3)


LO = Vector((400, 0, 0))
CLOCK_FRONT = Vector((math.sin(0.8), -math.cos(0.8), 0))


def s_clock(t, u, T):
    ck = LO + V(2.0, -1.85, 0.89 + 0.16)
    cp = ck + CLOCK_FRONT * (1.25 - 0.3 * u / T) + V(0, 0, 0.3)
    yaw = math.atan2(CLOCK_FRONT.x, -CLOCK_FRONT.y)
    sit(W["ben"], LO + V(1.15, 0.85, 0), yaw - 0.2, mouth=0.6 if 23.4 < t < 24.2 else 0.0, blink=0.7,
        head=(0, 0.25))
    sit(W["me"], LO + V(-0.35, -1.25, 0), yaw + 0.2, blink=0.5, head=(0.3, 0.2))
    cam(cp, ck - CLOCK_FRONT * 2.2 + V(0, 0, 0.55), 26)


def s_flicker_in(t, u, T):
    lamp(flicker(t, 16, 0.9))
    for c, pos, yaw in ((W["ben"], V(1.15, 0.85, 0), 2.2), (W["me"], V(-0.35, -1.25, 0), 3.3)):
        WD.place(c, LO + pos, yaw)
        WD.pose(c, head=(0, -0.5), mouth=0.3, brows=0.8)
    cam(LO + V(-2.6, -2.2, 0.8), LO + V(0, 0, 2.0), 18)


def s_flicker_out(t, u, T):
    lv = flicker(t, 14, 0.95) if t < 26.34 else 0.0
    lamp(lv)
    W["beam_rot"].rotation_euler = (0, 0, 25.6 * 0.9)
    cam(V(-1, -25, 5), V(10, 10, 16), 22)


def s_dark(t, u, T):
    lamp(0.0)
    for w in W["windows"]:
        w.default_value = 0.0
    for c, pos, yaw in ((W["ben"], V(-0.22, -2.55, 0), -0.2), (W["me"], V(-0.88, -2.45, 0), 0.2)):
        WD.place(c, LO + pos, yaw)
        WD.pose(c, head=(0, 0.1), mouth=0.7, brows=1.0, arms=(-0.2, -0.2))
    f = W["fill"]
    f.location = LO + V(-0.3, -3.5, 2.3)
    f.data.energy = 180
    cam(LO + V(-0.55, -3.85 + 0.2 * u / T, 1.5), LO + V(-0.55, -2.5, 1.35), 18)


def gallery_pos(a, rad=2.55):
    return LH + V(math.cos(a) * rad, math.sin(a) * rad, 18.35)


def s_lights1(t, u, T):
    lamp(0.0)
    for w in W["windows"]:
        w.default_value = 0.0
    show_eyes(sm((t - 28.9) / 0.6))
    a = -2.2
    for c, da in ((W["ben"], 0.28), (W["me"], -0.28)):
        p = gallery_pos(a + da)
        out = V(math.cos(a + da), math.sin(a + da), 0)
        WD.place(c, p, math.atan2(out.x, -out.y))
        WD.pose(c, arms=(-1.2, -1.2) if c is W["me"] else (-0.3, -1.2))
    cp = gallery_pos(a, 1.0) + V(0, 0, 1.9)
    cam(cp, gallery_pos(a, 40) + V(0, 0, -6 + 2 * u / T), 22)


def s_lights2(t, u, T):
    lamp(0.0)
    for w in W["windows"]:
        w.default_value = 0.0
    lv = 1.0
    for b in (31.40, 31.95, 32.50):
        if b <= t < b + 0.2:
            lv = 0.0
    show_eyes(lv)
    a = -2.0 + 0.25 * u / T
    cam(LH + V(math.cos(a) * 6, math.sin(a) * 6, 26), V(math.cos(a) * 90, math.sin(a) * 90, 4), 20)


def s_back(t, u, T):
    on = t > 33.85
    lamp(flicker(t, 20, 0.6) if 33.85 < t < 34.3 else (1.0 if on else 0.0))
    W["beam_rot"].rotation_euler = (0, 0, 2.0 + (t - 33.7) * 0.9)
    if not on:
        show_eyes(1.0)
        for w in W["windows"]:
            w.default_value = 0.0
    for w in W["windows"]:
        w.default_value = 0.0
    cam(V(-30, -46, 18), V(20, 30, 4), 20)


def s_stare(t, u, T):
    for w in W["windows"]:
        w.default_value = 0.0
    a = -2.2
    for c, da in ((W["ben"], 0.18), (W["me"], -0.18)):
        p = gallery_pos(a + da)
        out = V(math.cos(a + da), math.sin(a + da), 0)
        WD.place(c, p, math.atan2(out.x, -out.y))
        WD.pose(c, mouth=0.8, brows=1.0, arms=(-0.4, -0.4))
    cp = gallery_pos(a, 5.6) + V(0, 0, 1.3)
    cam(cp, gallery_pos(a, 2.55) + V(0, 0, 1.25), 24)


VILL = Vector((-8, -3, 2.0))


def s_believe(t, u, T):
    day(t)
    kids = VILL + V(1.5, -3.0, 0)
    for c, dx in ((W["ben"], 0.5), (W["me"], -0.5)):
        WD.place(c, kids + V(dx, 0, 0), math.pi)
        ar = -1.4 + 0.5 * math.sin(t * 9 + dx * 4)
        WD.pose(c, arms=(ar, ar - 0.3), mouth=0.4 + 0.3 * math.sin(t * 11), brows=1.0)
    for i, c in enumerate(W["adults"]):
        p = kids + V(-1.7 + i * 1.7, 2.6 + 0.3 * (i == 1), 0)
        WD.place(c, p, 0.25 * (i - 1))
        laugh = 0.5 + 0.5 * math.sin(t * 16 + i)
        WD.pose(c, mouth=0.5 * laugh if i != 1 else 0.0,
                head=(0.4 * math.sin(t * 9) if i == 1 else 0.0, -0.25 * laugh if i != 1 else 0),
                arms=((-0.2, (-1.7, 0, 0.4)) if i == 0 else None) if i != 2 else (-0.3, -0.3),
                lean=-0.12 * laugh if i != 1 else 0.0)
    cam(kids + V(3.0 - 0.4 * u / T, -2.4, 2.0), kids + V(-0.5, 2.0, 1.8), 22)


def s_search(t, u, T):
    day(t)
    pa, pb = LH + V(-4.5, -4.5, 0), LH + V(1.5, -4.2, 0)
    walk(W["me"], pa, pb, u / T, rate=7, head=(0.6 * math.sin(t * 3), 0.2))
    walk(W["ben"], pa + V(-1.0, 0.7, 0), pb + V(-1.0, 0.7, 0), u / T, rate=7, head=(-0.5 * math.sin(t * 2.4), 0.2))
    cp = lerpv(pa, pb, u / T) + V(1.5, -4.6, 1.9)
    cam(cp, lerpv(pa, pb, u / T) + V(0.0, 0.5, 1.0), 24)


def s_trap(t, u, T):
    day(t)
    W["hinge"].rotation_euler = (-1.95 * sm((t - 43.4) / 1.0), 0, 0)
    for c, off, yaw in ((W["ben"], V(-0.3, -1.5, 0), math.pi), (W["me"], V(1.5, -0.6, 0), math.pi + 1.1)):
        p = TD + off
        WD.place(c, p, yaw)
        WD.pose(c, lean=0.5, head=(0, 0.5), arms=(-1.0, -1.3), mouth=0.4 if t > 43.6 else 0.0,
                brows=0.8 if t > 43.6 else 0.0)
    cam(TD + V(1.0 - 0.3 * u / T, 4.3 - 0.6 * u / T, 3.4 - 0.3 * u / T), TD + V(0.3, -0.7, 0.6), 24)


UO = Vector((500, 0, 0))


def tunnel_z(y):
    return -y / 0.55 * 0.35


def s_tunnel(t, u, T):
    day(t)
    for pl in W["room_lights"]:
        pl.data.energy = 0
    y = 0.5 + 6.0 * u / T
    cp = UO + V(0.15, y, tunnel_z(y) + 1.85)
    tgt = UO + V(0, y + 4, tunnel_z(y + 4) + 1.2)
    cam(cp, tgt, 22, t=t, shake=0.02)
    f = W["flash"]
    f.location = cp + V(0.3, 0, -0.3)
    f.rotation_euler = (tgt - f.location).to_track_quat("-Z", "Y").to_euler()
    f.data.energy = 300
    for c, dy, dx in ((W["ben"], 2.4, -0.35), (W["me"], 3.6, 0.4)):
        yy = y + dy
        WD.place(c, UO + V(dx, yy, tunnel_z(yy)), math.pi)
        WD.pose(c, phase=t * 7 + dx, amp=0.45, arms=(None or -0.2, -1.3))
        c.torch_body.hide_render = False


ROOM = None


def s_machine(t, u, T):
    rm = W["room"]
    cp = lerpv(rm + V(0.6, -11.8, 1.6), rm + V(0.6, -10.5, 4.0), sm(u / T))
    cam(cp, rm + V(0, 4, 3.2 + 1.2 * u / T), 20)
    for c, dx in ((W["ben"], -0.8), (W["me"], 0.8)):
        WD.place(c, rm + V(dx, -8.0 + 0.8 * u / T, 0.0), math.pi)
        WD.pose(c, head=(0, -0.35), arms=(-0.2, -0.2))


MAPC = Vector((481.16, 26.0, -5.0))


def map_pt(px, py, d):
    return Vector((MAPC.x + d, MAPC.y + (px / 1400 - 0.5) * 7, MAPC.z + (0.5 - py / 1000) * 5))


def map_light(cp, tgt, e=900):
    f = W["flash"]
    f.location = cp + V(0.2, -0.3, -0.2)
    f.rotation_euler = (tgt - f.location).to_track_quat("-Z", "Y").to_euler()
    f.data.energy = e


def s_map(t, u, T):
    for pl in W["room_lights"]:
        pl.data.energy = 250
    cp = MAPC + V(9.5 - 2.5 * sm(u / T), -2.5, 0.8)
    cam(cp, MAPC, 24)
    map_light(cp, MAPC)
    for c, dy in ((W["ben"], -1.6), (W["me"], 0.4)):
        WD.place(c, V(MAPC.x + 3.6, MAPC.y + dy, W["room"].z), -math.pi / 2)
        WD.pose(c, arms=(-0.2, -1.2) if c is W["me"] else (-0.2, -0.2), head=(0, 0.2))
        if c is W["me"]:
            c.torch_body.hide_render = False


def s_map_close(t, u, T):
    for pl in W["room_lights"]:
        pl.data.energy = 250
    a = map_pt(560, 380, 0)
    b = map_pt(700, 520, 0)
    tg = a.lerp(b, sm(u / T))
    cp = tg + V(3.4 - 0.6 * u / T, 0, 0)
    cam(cp, tg, 30)
    map_light(cp, tg)


def s_creature(t, u, T):
    for pl in W["room_lights"]:
        pl.data.energy = 250
    pts = []
    for i in range(0, 70, 1):
        tt = i / 69
        ang = 0.4 + tt * 2 * math.pi * 1.45
        rad = 330 - 230 * tt
        pts.append((700 + math.cos(ang) * rad, 520 + math.sin(ang) * rad * 0.78))
    pts = pts[::-1]
    k = sm(u / T) * (len(pts) - 1)
    i = min(int(k), len(pts) - 2)
    f = k - i
    px = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f
    py = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f
    tg = map_pt(px, py, 0)
    cp = tg + V(1.9 - 0.5 * sm(u / T), 0, 0)
    cam(cp, tg, 30)
    map_light(cp, tg)


def s_keeps(t, u, T):
    cam(lerpv((-46, -40, 3.0), (-44, -42, 3.4), u / T), V(10, 10, 14), 22)


def s_keeps2(t, u, T):
    for pl in W["room_lights"]:
        pl.data.energy = 120
    for c, dy in ((W["ben"], -0.42), (W["me"], 0.42)):
        WD.place(c, V(MAPC.x + 2.6, MAPC.y + dy, W["room"].z), -math.pi / 2)
        WD.pose(c, mouth=0.5 + 0.2 * (c is W["ben"]), brows=1.0, arms=(-0.3, -0.3), head=(0, -0.1))
    tg = V(MAPC.x + 2.6, MAPC.y, W["room"].z + 1.3)
    cp = V(MAPC.x + 0.7, MAPC.y - 2.0 + 0.3 * u / T, W["room"].z + 1.45)
    cam(cp, tg, 26 + 5 * u / T)
    f = W["flash"]
    f.location = V(MAPC.x + 1.2, MAPC.y + 0.4, W["room"].z + 0.5)
    f.rotation_euler = (tg - f.location).to_track_quat("-Z", "Y").to_euler()
    f.data.energy = 140 * flicker(t, 7, 0.3)


SCR = None


def s_screen(t, u, T):
    con = W["console"].matrix_world
    scr = con @ Vector((0, 0.15, 2.3))
    pct = 12 if t < 64.0 else max(2, int(12 - (t - 64.0) / 1.2 * 10))
    W["pct"].data.body = f"{pct}%"
    W["bar"].scale.x = max(0.03, pct / 100 * 4)
    W["bar"].location.x = W["bar"].scale.x * 0.5
    if t > 65.2:
        W["scrred_em"].default_value = 8.0 if int(t * 5) % 2 == 0 else 1.0
    else:
        W["scrred_em"].default_value = 8.0
    cam(scr + V(0, -4.4 + 0.9 * u / T, 0.25), scr + V(0, 0, -0.1), 30)


def room_alarm(t):
    on = t > 67.3
    dips = [(67.38, 67.62), (68.66, 68.9)]
    lv = 0.1 if any(a <= t < b for a, b in dips) else 1.0
    for pl in W["room_lights"]:
        pl.data.energy = 800 * lv * (0.55 if on else 1.0)
    W["tank_em"].default_value = 5.0 * lv
    if on:
        pulse = 0.5 + 0.5 * math.sin(t * 9)
        W["alarm_em"].default_value = 30 * pulse
        W["alarm_light"].data.energy = 6000 * pulse


def s_alarm(t, u, T):
    room_alarm(t)
    pct = 2
    W["pct"].data.body = f"{pct}%"
    rm = W["room"]
    con = W["console"].matrix_world.translation
    for c, dx in ((W["ben"], -0.6), (W["me"], 0.6)):
        WD.place(c, V(con.x + dx, con.y - 2.2, rm.z), math.pi)
        look_up = sm((t - 67.4) / 0.3)
        WD.pose(c, head=(0.3 * math.sin(t * 6) * look_up, -0.6 * look_up), mouth=0.8 * look_up, brows=1.0,
                arms=(-0.3, -0.3))
    cam(V(con.x + 2.8 - 0.6 * u / T, con.y - 5.0, rm.z + 0.9), V(con.x, con.y - 2.2, rm.z + 1.9), 22,
        t=t, shake=0.04 if t > 67.4 else 0)


def s_run(t, u, T):
    room_alarm(t)
    W["alarm_em"].default_value = 30
    W["alarm_light"].data.energy = 6000 * (0.5 + 0.5 * math.sin(t * 9))
    rm = W["room"]
    for c, dx, lag in ((W["ben"], -0.5, 0.0), (W["me"], 0.5, 0.2)):
        y = -5.0 - max(0, (u - lag)) * 4.5
        WD.place(c, rm + V(dx, y, 0), math.pi * (1 - sm(u / 0.25)))
        WD.pose(c, phase=t * 16, amp=0.95, lean=0.25, bob=0.08, mouth=0.7, brows=1.0)
    cam(rm + V(2.2, -11.5, 2.2), rm + V(0, -6.0, 1.3), 22, t=t, shake=0.06)


def s_huss2(t, u, T):
    huss_cuts(t, 70.72, alarm=True)
    lamp(0.3 * flicker(t, 10, 0.8))


def s_top(t, u, T):
    lamp(0.35 * flicker(t, 9, 0.7))
    for w in W["windows"]:
        w.default_value = 0.0
    show_eyes(1.0)
    a = -2.2
    k = sm(u / 1.0)
    for c, da in ((W["ben"], 0.28), (W["me"], -0.28)):
        p = gallery_pos(a + da, 1.9 + 0.65 * k)
        out = V(math.cos(a + da), math.sin(a + da), 0)
        WD.place(c, p, math.atan2(out.x, -out.y))
        WD.pose(c, phase=t * 14 if k < 1 else None, amp=0.8, mouth=0.4 * k, brows=1.0)
    cp = gallery_pos(a + 1.0, 2.2) + V(0, 0, 2.9)
    cam(cp, gallery_pos(a, 40) + V(0, 0, -6), 20)


def s_push(t, u, T):
    lamp(0.35 * flicker(t, 9, 0.7))
    for w in W["windows"]:
        w.default_value = 0.0
    show_eyes(1.0)
    a = -2.2
    d = V(math.cos(a), math.sin(a), 0)
    cp = LH + d * (5 + 30 * sm(u / T)) + V(0, 0, 22 - 10 * u / T)
    cam(cp, LH + d * 90 + V(0, 0, 8), 24 + 16 * u / T)


def pick_eye():
    best, bd = None, 1e9
    a = -2.2
    want = V(math.cos(a) * 90, math.sin(a) * 90, 9)
    for e in W["eye_objs"]:
        p = e.parent
        d = (p.location - want).length
        if d < bd:
            best, bd = p, d
    return best


EYE_PIV = None


def s_eyes(t, u, T):
    global EYE_PIV
    lamp(0.35)
    show_eyes(1.0)
    W["eyes_em"].default_value = 2.0
    if EYE_PIV is None:
        EYE_PIV = pick_eye()
    m = EYE_PIV.matrix_basis
    op = sm((t - 76.85) / 0.35)
    for e in EYE_PIV.children:
        e.scale.z = e.scale.x * 0.5 / 0.75 * max(0.05, op)
    s = EYE_PIV.children[0].scale.x / 0.75
    cp = m @ Vector((0, -7.5 * s + 1.2 * s * u / T, 0.3 * s))
    cam(cp, m @ Vector((0, 0, 0)), 30, t=t, shake=0.02)


def s_grab(t, u, T):
    lamp(0.35 * flicker(t, 9, 0.7))
    show_eyes(1.0)
    a = -2.2
    me, ben = W["me"], W["ben"]
    for c, da in ((ben, 0.15), (me, -0.15)):
        p = gallery_pos(a + da)
        out = V(math.cos(a + da), math.sin(a + da), 0)
        WD.place(c, p, math.atan2(out.x, -out.y))
    g = sm((t - 78.2) / 0.35)
    WD.pose(me, mouth=0.6, brows=1.0, arms=(-0.2, -0.2), head=(0.0, 0.0))
    WD.pose(ben, mouth=1.0, brows=1.0, arms=(-0.2, (-0.7 * g, 0, 0.9 * g)), head=(0.5 * g, 0))
    cp = gallery_pos(a, 5.4) + V(0, 0, 1.3)
    cam(cp, gallery_pos(a, 2.55) + V(0, 0, 1.3), 26, t=t, shake=0.015)


def s_moving(t, u, T):
    lamp(0.35 * flicker(t, 9, 0.7))
    show_eyes(1.0)
    k = sm(u / T)
    W["island"].rotation_euler = (0.03 * math.sin(t * 7) * k + 0.05 * k, 0.025 * math.cos(t * 5) * k, 0)
    W["island"].location = (0, 0, 1.6 * k)
    W["spikes"].location = (0, 0, -16 + 15 * k)
    giant(-40 + 32 * k, 0.0)
    cam(V(-48, -58, 30), V(0, 6, 6), 20, t=t, shake=0.25 * k)


def s_end(t, u, T):
    lamp(0.35 * flicker(t, 9, 0.7))
    show_eyes(1.0)
    W["island"].location = (0, 0, 1.6)
    W["island"].rotation_euler = (0.004 * math.sin(t * 9), 0.004 * math.cos(t * 7), 0)
    W["spikes"].location = (0, 0, -1)
    op = sm((t - 83.0) / 0.9)
    giant(-2.5 + 1.5 * u / T, op)
    g = W["giant"].location
    a = math.atan2(g.y - LH.y, g.x - LH.x)
    lift = V(0, 0, 1.6)
    for c, da in ((W["ben"], 0.11), (W["me"], -0.11)):
        p = gallery_pos(a + da, 2.6) + lift
        out = V(math.cos(a + da), math.sin(a + da), 0)
        WD.place(c, p, math.atan2(out.x, -out.y))
        WD.pose(c, arms=(-0.3, (-0.6, 0, 0.6)) if c is W["ben"] else (-0.3, -0.3), head=(0, 0.15))
    k = sm(u / T)
    cp = gallery_pos(a, 1.72) + lift + V(0, 0, 2.15)
    cam(cp, V(g.x, g.y, 2 + 2 * k), 18 + 10 * k, t=t, shake=0.05)


def giant(z, open_=0.0):
    W["giant"].location.z = z
    W["bigeye_em"].default_value = 14.0 * open_
    for e in W["bigeyes"]:
        e.scale.z = 0.2 + 2.8 * open_


SHOTS = [
    (0.00, s_aerial), (3.05, s_lh_low), (5.65, s_village), (7.15, s_shore), (10.0, s_walk), (12.05, s_door),
    (14.25, s_roofs), (16.85, s_except), (18.42, s_huss1), (19.50, s_up), (22.75, s_clock), (24.45, s_flicker_in),
    (25.55, s_flicker_out), (27.2, s_dark), (28.55, s_lights1), (30.5, s_lights2), (33.65, s_back),
    (35.55, s_stare), (37.55, s_believe), (40.05, s_search), (41.9, s_trap), (45.1, s_tunnel),
    (47.9, s_machine), (50.5, s_map), (52.9, s_map_close), (54.8, s_creature), (58.45, s_keeps),
    (60.85, s_keeps2), (63.1, s_screen), (66.2, s_alarm), (69.65, s_run), (70.72, s_huss2), (71.85, s_top),
    (74.35, s_push), (76.75, s_eyes), (78.05, s_grab), (79.8, s_moving), (82.45, s_end),
]
TOTAL = 86.13


def shot_at(t):
    for i in range(len(SHOTS) - 1, -1, -1):
        if t >= SHOTS[i][0]:
            t0 = SHOTS[i][0]
            t1 = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else TOTAL
            return SHOTS[i][1], t0, t1
    return SHOTS[0][1], 0.0, SHOTS[1][0]


def apply(t):
    reset(t)
    fn, t0, t1 = shot_at(t)
    fn(t, t - t0, t1 - t0)
    return fn.__name__
