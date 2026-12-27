"""Shot-Timeline für „The Lost & Found“: setzt pro Zeit t (s) Kamera, Figuren, Requisiten, Licht.

Zeiten aus words.json (ElevenLabs „Bill“, 70.0 s).
"""
import math

from mathutils import Matrix, Vector

import lf_world as LW

W = LW.W
WD = LW.WD
BW = LW.BW
L = LW.L
G = LW.GYM
BOX = LW.BOX_HOME
STOP = LW.BUS_STOP
TOTAL = 70.3


def V(*a):
    return Vector(a)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def sm(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def lerpv(a, b, u):
    return Vector(a).lerp(Vector(b), u)


def hsh(n):
    x = math.sin(n * 12.9898 + 78.233) * 43758.5453
    return x - math.floor(x)


def talk(t, on=True, rate=11.0):
    if not on:
        return 0.0
    return clamp(0.25 + 0.5 * abs(math.sin(t * rate)) * (0.6 + 0.4 * math.sin(t * 3.1)))


def blink(t, seed=0):
    p = (t + seed * 1.37) % 3.3
    return 1.0 if p < 0.12 else 0.0


def pop(t, t0, d=0.18):
    """0 vor t0, dann kurzes Überschwingen auf 1."""
    if t < t0:
        return 0.0
    k = clamp((t - t0) / d)
    return 1.0 + 0.25 * math.sin(k * math.pi) * (1 - k) if k < 1 else 1.0


# ------------------------------------------------------------------ Kamera
def cam(pos, target, lens=30, roll=0.0, shake=0.0, t=0.0, dof=None, fstop=2.2):
    c = W["cam"]
    p = Vector(pos)
    if shake:
        p += V(math.sin(t * 31) + 0.5 * math.sin(t * 57), math.cos(t * 27) * 0.7, math.sin(t * 43)) * shake
    L.look(c, p, Vector(target), roll)
    c.data.lens = lens
    c.data.dof.use_dof = dof is not None
    if dof is not None:
        c.data.dof.focus_distance = dof if dof > 0 else (Vector(target) - p).length
        c.data.dof.aperture_fstop = fstop


# ------------------------------------------------------------------ Figuren
def P(c, **kw):
    BW.pose(c, **kw)


def chars():
    return [W["me"], W["ben"]] + W["crowd"]


def put(c, pos, yaw=None, look_at=None, **kw):
    if look_at is not None:
        WD.face_to(c, pos, look_at)
    else:
        WD.place(c, pos, yaw or 0.0)
    P(c, **kw)


def walk(c, a, b, u, rate=8.0, amp=0.6, yaw=None, **kw):
    a, b = Vector(a), Vector(b)
    u = clamp(u)
    p = a.lerp(b, u)
    d = b - a
    WD.place(c, p, math.atan2(d.x, -d.y) if yaw is None else yaw)
    P(c, phase=(b - a).length * u * rate, amp=amp, **kw)
    return p


def sit(c, seat_top, yaw, **kw):
    s = c.root.scale.x
    WD.place(c, Vector(seat_top) - V(0, 0, 0.56 * s), yaw)
    P(c, **kw)
    for lg in c.leg:
        lg.rotation_euler = (-1.45, 0, 0)


def crouch(c, pos, look_at, **kw):
    WD.face_to(c, pos, look_at)
    P(c, **kw)
    c.body.location = (0, 0, -0.32)
    for lg in c.leg:
        lg.rotation_euler = (-0.9, 0, 0)


def local_pt(c, off):
    """Punkt im Figuren-Koordinatensystem -> Welt."""
    return c.root.location + Matrix.Rotation(c.root.rotation_euler.z, 3, "Z") @ (Vector(off) * c.root.scale.x)


def my_pack(on):
    for p in W["my_pack"]:
        p.hide_render = not on


# ------------------------------------------------------------------ Requisiten / Licht
SLOTS = {"sock": ((-0.38, 0.12, 0.11), (0, 0, 0.5)), "cap": ((0.32, 0.18, 0.11), (0, 0, -0.4)),
         "bottle": ((0.05, 0.2, 0.17), (math.pi / 2, 0, 1.4)), "umbrella": ((-0.05, -0.05, 0.2), (0, 1.57, 0.25)),
         "phone": ((-0.28, 0.12, 0.13), (0, 0, math.pi + 0.35)), "pack": ((0.2, 0.02, 0.11), (0, 0, math.pi + 0.15))}


def item_at(name, loc, rot=(0, 0, 0), s=1.0):
    o = W["items"][name]
    o.location = Vector(loc)
    o.rotation_euler = rot
    o.scale = (s, s, s)


def in_box(name, s=1.0):
    off, rot = SLOTS[name]
    item_at(name, W["box"].location + V(*off), rot, s)


def box_items(t, pack=False):
    """Was zu Zeit t in der Kiste liegt."""
    for name, t0 in (("sock", 4.45), ("cap", 5.45), ("bottle", 6.1), ("umbrella", 11.35), ("phone", 18.62)):
        if t >= t0:
            in_box(name, pop(t, t0))
    if pack:
        in_box("pack")


def lid(a):
    W["lid"].rotation_euler = (a, 0, 0)


def gym_light(mode, k=1.0):
    """day / dusk / night / dawn."""
    gb, lb = W["gwin_b"], W["glamp_b"]
    cols = {"day": ((0.75, 0.88, 1.0), 3.0, 700, 6.0, 0), "dusk": ((1.0, 0.55, 0.25), 2.0, 350, 3.0, 0),
            "night": ((0.2, 0.32, 0.75), 1.5, 0, 0.0, 800), "dawn": ((0.8, 0.7, 0.9), 1.8, 90, 0.0, 400)}
    c, ws, ls, le, mo = cols[mode]
    gb.inputs["Emission Color"].default_value = (*c, 1)
    gb.inputs["Base Color"].default_value = (*c, 1)
    gb.inputs["Emission Strength"].default_value = ws
    lb.inputs["Emission Strength"].default_value = le
    for l in W["glights"]:
        l.data.energy = ls
    W["moon"].data.energy = mo


def gym_blend(a, b, k):
    """Zwischen zwei Modi überblenden (für den Zeitraffer)."""
    modes = {"day": ((0.75, 0.88, 1.0), 3.0, 700, 6.0, 0), "dusk": ((1.0, 0.55, 0.25), 2.0, 350, 3.0, 0),
             "night": ((0.2, 0.32, 0.75), 1.5, 0, 0.0, 800), "dawn": ((0.8, 0.7, 0.9), 1.8, 90, 0.0, 400)}
    A, B = modes[a], modes[b]
    c = [A[0][i] + (B[0][i] - A[0][i]) * k for i in range(3)]
    vals = [A[j] + (B[j] - A[j]) * k for j in range(1, 5)]
    gb, lb = W["gwin_b"], W["glamp_b"]
    gb.inputs["Emission Color"].default_value = (*c, 1)
    gb.inputs["Base Color"].default_value = (*c, 1)
    gb.inputs["Emission Strength"].default_value = vals[0]
    lb.inputs["Emission Strength"].default_value = vals[2]
    for l in W["glights"]:
        l.data.energy = vals[1]
    W["moon"].data.energy = vals[3]


def outdoor(mode="day"):
    s = W["sun"]
    if mode == "day":
        s.data.energy, s.data.color = 5.0, (1.0, 0.95, 0.86)
        W["sky_str"].default_value = 0.75
    elif mode == "rain":
        s.data.energy, s.data.color = 0.6, (0.7, 0.75, 0.9)
        W["sky_str"].default_value = 0.22
    elif mode == "dawn":
        s.data.energy, s.data.color = 2.2, (1.0, 0.7, 0.5)
        W["sky_str"].default_value = 0.42


def outdoor_blend(k):
    s = W["sun"]
    s.data.energy = 5.0 + (0.6 - 5.0) * k
    s.data.color = tuple(a + (b - a) * k for a, b in zip((1.0, 0.95, 0.86), (0.7, 0.75, 0.9)))
    W["sky_str"].default_value = 0.75 + (0.22 - 0.75) * k


def clock(minute_of_day, sec=0.0):
    clk, hh, mh, sh = W["clock"]
    h = (minute_of_day / 60.0) % 12
    m = minute_of_day % 60
    hh.rotation_euler = (0, -math.radians(h * 30), 0)
    mh.rotation_euler = (0, -math.radians(m * 6), 0)
    sh.rotation_euler = (0, -math.radians(sec * 6), 0)


def rain(t, center, on=1.0, spread=(7, 7), top=7.0):
    for i, r in enumerate(W["rain"]):
        if on <= 0 or hsh(i * 3.1) > on:
            r.location = (0, 0, -300)
            continue
        x = center.x + (hsh(i) - 0.5) * 2 * spread[0]
        y = center.y + (hsh(i + 77) - 0.5) * 2 * spread[1]
        z = top - ((t * 11 + hsh(i + 33) * top) % top)
        r.location = (x, y, z)
        r.rotation_euler = (0.12, 0.05, 0)


def bus_at(pos):
    W["bus"].location = Vector(pos)


def bus_doors(k):
    for h, sgn in W["bus_doors"]:
        h.rotation_euler = (0, 0, sgn * -1.4 * k)


def bus_lights(on, flick=False, t=0.0):
    e = 4.0 if on else 0.0
    if flick:
        r = hsh(int(t * 18))
        e = 4.0 if r > 0.35 else (0.3 if r > 0.15 else 0.0)
    W["bus_lamp_b"].inputs["Emission Strength"].default_value = e
    W["bus_light"].data.energy = 60 * e
    W["bus_light2"].data.energy = 40 * e


def reset(t):
    for c in chars():
        WD.place(c, (0, 0, -300))
        P(c)
    my_pack(True)
    for o in W["items"].values():
        o.location = (0, 0, -300)
        o.scale = (1, 1, 1)
    W["box"].location = BOX
    W["box"].rotation_euler = (0, 0, 0)
    lid(0.0)
    bus_at((0, 0, -300))
    bus_doors(0)
    bus_lights(False)
    rain(t, V(0, 0, 0), 0)
    gym_light("day")
    outdoor("day")
    clock(12 * 60 + 5)
    for d in W["gym_doors"]:
        d.rotation_euler = (0, 0, 0)
    W["flag"].rotation_euler = (0, 0, 0.25 * math.sin(t * 2.2))


# ------------------------------------------------------------------ Shots
def kids_walk_in(t, n=7, t0=0.0):
    """Schüler laufen vom Gehweg die Treppe hoch zur Tür."""
    for i, c in enumerate(W["crowd"][3:3 + n]):
        u = ((t - t0) * 0.09 + i * 0.13) % 1.0
        x = -2.0 + (i % 4) * 1.2
        pts = [V(x - 6 + i, -1.5, 0.12), V(x * 0.4, 2.5, 0.12), V(x * 0.4, 4.9, 1.2), V(x * 0.3, 6.6, 1.2)]
        seg = min(2, int(u * 3))
        k = u * 3 - seg
        p = pts[seg].lerp(pts[seg + 1], k)
        if seg == 1:
            p.z = 0.12 + 1.08 * k
        d = pts[seg + 1] - pts[seg]
        WD.place(c, p, math.atan2(d.x, -d.y))
        P(c, phase=t * 8 + i, amp=0.6)


def s_open(t, u, T):
    kids_walk_in(t)
    put(W["me"], V(-1.2, -0.6, 0.12), look_at=V(0, 8, 2), blink=blink(t))
    put(W["ben"], V(-2.1, -0.9, 0.12), look_at=V(0, 8, 2), blink=blink(t, 2))
    k = sm(u / T)
    cam(lerpv((-14, -26, 16), (-3.5, -9, 3.2), k), lerpv((0, 6, 3), (0, 6, 3.4), k), 24 + 6 * k)


def s_box_reveal(t, u, T):
    gym_light("day")
    box_items(t)
    k = sm(u / T)
    for i, c in enumerate(W["crowd"][3:6]):
        walk(c, V(G.x - 4 + i * 1.5, -3 - i, 0.1), V(G.x - 8 + i, 2 + i, 0.1), (t * 0.25 + i * 0.2) % 1)
    cam(lerpv((G.x + 11.2, -3.6, 1.6), (G.x + 11.0, -5.6, 1.3), k), lerpv(V(G.x + 8.2, -8.6, 1.5), BOX + V(-0.9, 0, 0.8), k),
        24 + 6 * k)


def s_morning(t, u, T):
    """Zeitraffer über drei Morgen: Deckel auf, je ein Teil mehr."""
    gym_light("day")
    box_items(t)
    lid(1.9 * sm((t - 3.95) / 0.35))
    k = sm(u / T)
    clock(8 * 60 + (t - 3.9) * 40)
    cam(BOX + V(-0.1 + 0.1 * k, 1.3 - 0.15 * k, 2.6 - 0.2 * k), BOX + V(0, 0.05, 0.15), 30)


def s_nobody(t, u, T):
    gym_light("day")
    box_items(t)
    lid(1.9)
    for i, c in enumerate(W["crowd"][3:9]):
        a = V(G.x + 6.0 + (i % 3) * 0.7, -8.6, 0.1)
        b = V(G.x - 4 + i * 1.3, 3.0 - (i % 2), 0.1)
        walk(c, a, b, clamp((t - 6.9 - i * 0.28) / 3.0), blink=blink(t, i))
    k = sm(u / T)
    push = sm((t - 8.9) / 1.3)
    cam(lerpv(BOX + V(1.9, 3.2, 0.5), BOX + V(1.6, 2.8, 0.5), k) + V(-1.4 * push, -1.4 * push, 0.7 * push),
        BOX + V(-1.4 + 1.4 * push, 0.6 * (1 - push), 0.6 - 0.2 * push), 22 + 10 * push)


def topdown(t, u, T, t_new, z0=1.7):
    gym_light("day")
    box_items(t)
    lid(1.9)
    k = sm(u / T)
    cam(BOX + V(0.0, 0.45, z0 - 0.25 * k), BOX + V(0.0, 0.0, 0.1), 34, roll=0.0)


def s_monday(t, u, T):
    topdown(t, u, T, 11.35)


def s_rain(t, u, T):
    k = sm((t - 12.5) / 1.2)
    outdoor_blend(k)
    rain(t, V(0, -3, 0), clamp((t - 13.55) / 0.4), spread=(10, 9), top=9)
    bus_at(STOP)
    bus_lights(True)
    for i, c in enumerate(W["crowd"][3:8]):
        walk(c, V(-3 + i, 3.0, 0.12), V(-1.5 + i * 0.6, -2.0, 0.12), clamp((t - 13.6 - i * 0.12) / 1.4), rate=12,
             amp=0.8)
    W["flag"].rotation_euler = (0, 0, 0.6 * math.sin(t * 6))
    kk = sm(u / T)
    cam(lerpv((7.9, -14.5, 5.0), (6.9, -13.1, 4.6), kk), (0, -1, 2.6), 26)


def s_bus_mia(t, u, T):
    outdoor("rain")
    bus_at(STOP)
    bus_lights(True)
    rain(t, STOP + V(0, 0, 0), 1.0, spread=(9, 6), top=8)
    b = W["bus"].location
    seat = b + V(0.0, 0.72, 1.57)
    mia = W["crowd"][0]
    if t < 15.75:
        sit(mia, seat + V(0, 0.22, 0), -math.pi / 2, blink=blink(t, 4), head=(0.3, 0))
    else:
        walk(mia, seat + V(-0.3, -0.75, -0.56), b + V(-3.6, 0.2, 1.0), clamp((t - 15.8) / 1.2), rate=9)
        mia.root.location.z = b.z + 1.0
    item_at("umbrella", seat + V(0.05, -0.3, 0.1), (math.pi / 2, 0, 0.25))
    for i, (c, x) in enumerate(((W["crowd"][3], 1.1), (W["crowd"][5], 2.2), (W["crowd"][7], -1.1))):
        sit(c, b + V(x, 0.72 if i % 2 else -0.72, 1.57), -math.pi / 2, blink=blink(t, i))
    k = sm(u / T)
    push = sm((t - 16.3) / 1.0)
    cam(lerpv(b + V(-0.55, -0.95, 2.55), b + V(-0.5, -0.85, 2.5), k) + V(0.0, 0.45 * push, -0.25 * push),
        lerpv(seat + V(0, 0.2, 0.4), seat + V(0.05, -0.3, 0.1), push), 22 + 12 * push)


def s_tuesday(t, u, T):
    topdown(t, u, T, 18.62)


def stair_z(y):
    if y > 4.8:
        return 1.2
    for yc, top in W["steps"]:
        if yc - 0.25 <= y <= yc + 0.25:
            return top
    return 0.11


def phone_drop(t):
    """Handy fällt 20.8 -> 21.95 die Stufen runter."""
    k = clamp((t - 20.8) / 1.15)
    p0 = V(0.95, 4.55, 1.95)
    pts = [p0, V(0.9, 3.9, 0.75), V(0.85, 3.25, 0.5), V(0.8, 2.6, 0.24), V(0.75, 2.1, 0.11)]
    seg = min(3, int(k * 4))
    f = k * 4 - seg
    p = pts[seg].lerp(pts[seg + 1], f)
    p.z += 0.35 * math.sin(f * math.pi) * (1 - seg * 0.2)
    rot = (k * 9.0 * (1 - k), k * 6.0 * (1 - k), 0.4 + k * 2)
    if k >= 1:
        rot = (0, 0, 0.35)
    return p, rot


def s_jake(t, u, T):
    outdoor("day")
    jake = W["crowd"][1]
    kk = clamp((t - 19.6) / 2.3)
    y = 6.2 - 2.2 * kk
    p = V(0.95, y, stair_z(y))
    stop = t > 21.1
    if stop:
        p = V(0.95, 6.2 - 2.2 * clamp((21.1 - 19.6) / 2.3), 0)
        p.z = stair_z(p.y)
    WD.place(jake, p, 0.0)
    shock = t > 20.85
    P(jake, phase=None if stop else t * 8, amp=0.45,
      arms=((-1.0, 0, 0.3), (-1.0, 0, -0.3)) if not shock else ((-1.6, 0, 0.5), (-1.7, 0, -0.5)),
      head=(0, -0.35 if not shock else 0.2), mouth=0.8 if shock else 0.0, brows=-0.4 if shock else 0.0,
      blink=blink(t, 5))
    if t < 20.8:
        item_at("phone", local_pt(jake, (0.0, -0.5, 0.95)) + V(0, 0, p.z * 0), (0.9, 0, 0))
    else:
        pp, rot = phone_drop(t)
        item_at("phone", pp, rot)
    kids_walk_in(t * 0.5, 3)
    k = sm(u / T)
    if t < 20.85:
        cam(lerpv((2.3, 2.0, 1.5), (2.2, 2.2, 1.55), k), V(0.9, 4.6, 1.95), 28)
    else:
        pp, _ = phone_drop(t)
        cam(V(1.9, 1.3, 0.45), pp.lerp(V(0.8, 2.6, 0.3), 0.3), 40)


def s_crack(t, u, T):
    if t < 23.9:
        outdoor("day")
        item_at("phone", V(0.75, 2.1, 0.11), (0, 0, 0.35))
        c = V(0.75, 2.1, 0.12)
    else:
        gym_light("day")
        box_items(t)
        lid(1.9)
        off, rot = SLOTS["phone"]
        c = BOX + V(*off) + V(0, 0, 0.01)
    k = sm(((t - 22.75) if t < 23.9 else (t - 23.9)) / 1.2)
    cam(c + V(0.0, (-0.16 + 0.04 * k) * (1 if t < 23.9 else -1), 0.42 - 0.08 * k), c, 32, roll=0.0)


def hide_spot(i):
    return V(G.x - 1.0 + i * 1.6, 8.35, 0.1)


def s_hide(t, u, T):
    gym_light("day")
    box_items(t)
    lid(0.0)
    clock(15 * 60 + 20)
    me, ben = W["me"], W["ben"]
    k = clamp((t - 25.2) / 2.2)
    if k < 1:
        walk(me, V(G.x + 9.5, 7.2, 0.1), hide_spot(0), k, rate=10, amp=0.7)
        walk(ben, V(G.x + 10.6, 7.4, 0.1), hide_spot(1), clamp(k * 1.05), rate=10, amp=0.7)
    else:
        crouch(me, hide_spot(0), BOX, blink=blink(t), head=(0, 0.1))
        crouch(ben, hide_spot(1), BOX, blink=blink(t, 3), head=(0, 0.1), mouth=talk(t, 28.6 < t < 30.9))
    kk = sm(u / T)
    if t < 27.3:
        cam(V(G.x + 6, 2.5, 2.4), lerpv(V(G.x + 9, 7.5, 1.2), V(G.x + 1, 8.3, 0.9), sm((t - 25.2) / 2.1)), 26)
    elif t < 29.4:
        cam(lerpv(V(G.x + 3.8, 8.7, 1.5), V(G.x + 3.5, 8.7, 1.45), kk), V(G.x - 0.2, 7.9, 0.8), 22)
    else:
        cam(lerpv(V(G.x + 1.5, 8.8, 1.05), V(G.x + 1.5, 8.75, 1.0), kk), BOX + V(0, 0, 0.4), 24 + 10 * kk)


def s_wait(t, u, T):
    box_items(t)
    lid(0.0)
    k = clamp((t - 31.15) / 3.0)
    if k < 0.35:
        gym_blend("day", "dusk", k / 0.35)
    else:
        gym_blend("dusk", "night", clamp((k - 0.35) / 0.4))
    clock(15 * 60 + 20 + k * 11 * 60 + (t - 31.15) * 0)
    me, ben = W["me"], W["ben"]
    sleepy = clamp((t - 33.0) / 1.0)
    crouch(me, hide_spot(0), BOX, blink=0.6 * sleepy + blink(t), head=(0, 0.1 - 0.4 * sleepy))
    crouch(ben, hide_spot(1), BOX, blink=0.85 * sleepy, head=(0.2 * sleepy, 0.1 - 0.5 * sleepy),
           mouth=0.9 if 32.5 < t < 33.1 else 0.0)
    kk = sm(u / T)
    if t < 33.2:
        cam(V(G.x + 1.0, 2.0, 2.6), V(G.x + 0.4, 8.3, 0.9), 30)
    else:
        cam(lerpv(V(G.x + 8, -2, 3.5), V(G.x + 7, -1, 3.2), kk), V(G.x + 0.4, 7.5, 1.0), 26)


def s_six(t, u, T):
    gym_light("night")
    clock(5 * 60 + 59 + clamp((t - 36.4) / 0.08), sec=(t - 35.45) * 12 % 60 if t < 36.4 else 0)
    clk = W["clock"][0]
    c = clk.matrix_world.translation if False else (G + V(LW.DOOR_X[0] - G.x + (LW.DOOR_X[1] - LW.DOOR_X[0]) / 2 + 3.6,
                                                       -8.93, 4.6))
    k = sm(u / T)
    cam(c + V(0.2, 2.6 - 0.8 * k, -0.4 + 0.2 * k), c, 30, shake=0.01 if t > 36.4 else 0.0, t=t)


def s_lid(t, u, T):
    gym_light("dawn")
    box_items(t, pack=True)
    rattle = 0.0
    if t > 37.6:
        rattle = 0.12 * abs(math.sin(t * 38)) * (1 if t < 38.6 else 0)
    open_k = sm((t - 38.6) / 0.9)
    lid(rattle + 1.9 * open_k)
    k = sm(u / T)
    cam(BOX + V(-2.6 + 1.2 * k, -0.2 + 1.2 * k, 1.1 - 0.15 * k), BOX + V(0, 0, 0.45), 26 + 8 * k,
        shake=0.012 if 37.6 < t < 38.7 else 0.0, t=t)


def s_run(t, u, T):
    gym_light("dawn")
    box_items(t, pack=True)
    lid(1.9)
    me, ben = W["me"], W["ben"]
    k = clamp((t - 39.95) / 0.95)
    a, b = hide_spot(0) + V(1.5, -0.8, 0), BOX + V(-0.9, 1.0, 0.1)
    a2, b2 = hide_spot(1) + V(1.5, -0.8, 0), BOX + V(0.2, 1.25, 0.1)
    if k < 1:
        walk(me, a, b, k, rate=13, amp=0.9)
        walk(ben, a2, b2, k, rate=13, amp=0.9)
    else:
        put(me, b, look_at=BOX, head=(0, -0.55), blink=blink(t))
        put(ben, b2, look_at=BOX, head=(0, -0.5), blink=blink(t, 2))
    kk = sm(u / T)
    mid = (me.root.location + ben.root.location) / 2
    cam(lerpv(BOX + V(-3.4, -0.4, 1.7), BOX + V(-3.0, -0.2, 1.6), kk), mid + V(0, 0, 1.0), 24)


def s_pack(t, u, T):
    gym_light("dawn")
    box_items(t, pack=True)
    lid(1.9)
    k = sm(u / T)
    cam(BOX + V(0.2, 0.6, 2.1 - 0.35 * k), BOX + V(0.2, 0.02, 0.3), 30 + 6 * k)


def stand_at_box(t, talk_ben=False):
    me, ben = W["me"], W["ben"]
    put(me, BOX + V(-0.85, 1.0, 0.1), look_at=BOX, head=(0, -0.45), blink=blink(t))
    put(ben, BOX + V(0.25, 1.3, 0.1), look_at=BOX + V(-0.6, 0.5, 0), head=(0, -0.3), blink=blink(t, 2),
        mouth=talk(t, talk_ben))


def s_wearing(t, u, T):
    gym_light("dawn")
    box_items(t, pack=True)
    lid(1.9)
    stand_at_box(t)
    me = W["me"]
    k = sm(u / T)
    pk = local_pt(me, (0, 0.27, 0.86))
    cam(pk + V(-1.2 + 0.4 * k, 1.6 - 0.5 * k, 0.6), pk + V(0, 0, -0.1), 30 + 8 * k)


def s_note(t, u, T):
    gym_light("dawn")
    box_items(t, pack=True)
    lid(1.9)
    stand_at_box(t)
    off, rot = SLOTS["pack"]
    pocket = BOX + V(*off) + V(0, 0.17, 0.28)
    rise = sm((t - 45.6) / 1.4)
    turn = sm((t - 47.0) / 1.2)
    p = pocket + V(-0.05 * turn, 0.05 + 0.25 * turn, 0.06 + 0.55 * rise)
    item_at("note", p, (math.radians(-35 + 35 * turn), 0, math.pi + 0.1 * (1 - turn)))
    k = sm(u / T)
    near = sm((t - 47.4) / 1.4)
    cam(lerpv(pocket + V(-0.1, 1.1, 0.9), p + V(0.0, 0.55, 0.02), near), lerpv(pocket + V(0, 0, 0.25), p, near),
        28 + 4 * near)


def s_ben(t, u, T):
    gym_light("dawn")
    box_items(t, pack=True)
    lid(1.9)
    me, ben = W["me"], W["ben"]
    put(me, BOX + V(-0.85, 1.0, 0.1), look_at=BOX + V(0.25, 1.3, 0), head=(0, -0.1), blink=blink(t),
        arms=(0.0, (-1.0, 0, 0)))
    laugh = 50.9 < t < 51.8
    hop = abs(math.sin(t * 14)) * 0.05 if laugh else 0.0
    put(ben, BOX + V(0.25, 1.3, 0.1 + hop), look_at=BOX + V(-0.85, 1.0, 0), head=(0, 0.25 if laugh else 0.05),
        mouth=0.9 if laugh else talk(t, 51.85 < t < 53.3), brows=-0.3 if laugh else 0.0, blink=blink(t, 2),
        arms=((-0.3, 0, 0.2), (-1.6 + 0.4 * math.sin(t * 7), 0, -0.3)) if t > 51.85 else ((-0.2, 0, 0), (-0.2, 0, 0)))
    note_p = local_pt(me, (0.48, -0.45, 0.78))
    item_at("note", note_p, (0, 0, me.root.rotation_euler.z))
    k = sm(u / T)
    bp = ben.root.location
    cam(lerpv(bp + V(-1.6, -2.0, 1.7), bp + V(-1.3, -1.6, 1.65), k), bp + V(0, 0, 1.45), 30)


def s_shoulder(t, u, T):
    gym_light("dawn")
    box_items(t, pack=True)
    lid(1.9)
    me = W["me"]
    gone = t >= 55.24
    my_pack(not gone)
    turn = sm((t - 53.85) / 0.4)
    put(me, BOX + V(-0.85, 1.0, 0.1), look_at=BOX + V(0.25, 1.3, 0), head=(0.9 * turn, -0.15 * turn),
        blink=blink(t), mouth=0.6 if t > 55.4 else 0.0, brows=-0.4 if t > 55.4 else 0.0)
    sh = local_pt(me, (0.0, 0.25, 1.15))
    k = sm(u / T)
    side = local_pt(me, (-1.5, 1.7, 1.55))
    cam(lerpv(side, side + (sh - side) * 0.25, k), sh, 28, shake=0.01 if 55.24 < t < 55.6 else 0.0, t=t)


def s_bus_arrive(t, u, T):
    outdoor("dawn")
    my_pack(False)
    k = sm((t - 56.85) / 1.0)
    bus_at(STOP + V(26 * (1 - k), 0, 0))
    bus_lights(True)
    bus_doors(sm((t - 58.6) / 0.4))
    me, ben = W["me"], W["ben"]
    put(me, V(-2.4, -1.9, 0.12), look_at=STOP + V(-4.6, 0, 1), blink=blink(t))
    put(ben, V(-3.7, -1.6, 0.12), look_at=STOP + V(-4.6, 0, 1), blink=blink(t, 2))
    kk = sm(u / T)
    cam(lerpv(V(1.8, 0.9, 1.9), V(1.4, 0.6, 1.8), kk), V(-3.6, -3.2, 1.5), 24)


def s_driver(t, u, T):
    outdoor("dawn")
    bus_at(STOP)
    bus_lights(True, flick=t > 60.9, t=t)
    bus_doors(1.0)
    b = W["bus"].location
    drv = W["crowd"][2]
    look = sm((t - 60.15) / 0.5)
    sit(drv, b + W["bus_driver_seat"] + V(0.05, 0, 0), -math.pi / 2, head=(-1.1 * look, 0.05), blink=0.0,
        arms=((-1.2, 0, 0.2), (-1.2, 0, -0.2)))
    if t > 61.0:
        drv.mouth.scale = (1.7, 1.3, 1.6)
    kk = sm(u / T)
    eye = b + V(-4.6, 1.9, 2.35)
    head = b + W["bus_driver_seat"] + V(0, 0, 1.0)
    cam(lerpv(eye, eye + (head - eye) * 0.15, kk), head + V(0, 0, -0.1), 26 + 6 * kk)


def s_seat(t, u, T):
    outdoor("dawn")
    bus_at(STOP)
    bus_lights(True, flick=True, t=t)
    bus_doors(1.0)
    b = W["bus"].location
    seat = b + W["bus_driver_seat"]
    W["box"].location = seat + V(0.1, 0, -0.02)
    W["box"].rotation_euler = (0, 0, 0)
    W["box"].scale = (0.62, 0.62, 0.62)
    lid(0.0)
    k = sm(u / T)
    reveal = sm((t - 62.2) / 1.8)
    eye = b + V(-4.4, 1.0, 2.4)
    cam(lerpv(eye, eye + (seat - eye) * 0.45, sm((t - 63.6) / 2.2)),
        lerpv(seat + V(-0.6, 0, 0.9), seat + V(0, 0, 0.25), reveal), 26 + 8 * k)


def s_end(t, u, T):
    outdoor("dawn")
    my_pack(False)
    bus_at(STOP)
    bus_lights(True, flick=True, t=t)
    bus_doors(1.0)
    b = W["bus"].location
    W["box"].location = b + W["bus_driver_seat"] + V(0.1, 0, -0.02)
    W["box"].rotation_euler = (0, 0, 0)
    W["box"].scale = (0.62, 0.62, 0.62)
    me, ben = W["me"], W["ben"]
    step = sm((t - 66.5) / 1.6)
    put(me, V(-3.6, -1.9 - 0.5 * step, 0.12), look_at=b + V(-4.6, 0, 2), blink=blink(t), head=(0, 0.1))
    P(me, phase=step * 3 if 0 < step < 1 else None, blink=blink(t), head=(0, 0.1), mouth=0.12, brows=0.5)
    put(ben, V(-2.3, -1.6, 0.12), look_at=me.root.location, blink=blink(t, 2), brows=-0.4, mouth=0.4)
    k = sm(u / T)
    eye = b + V(-4.6, -0.6, 2.0)
    cam(lerpv(eye, eye + V(0.0, 0.45, -0.1), k), me.root.location + V(0, 0, 1.4), 26 + 6 * k)


SHOTS = [
    (0.00, s_open), (1.40, s_box_reveal), (3.90, s_morning), (6.90, s_nobody), (10.20, s_monday),
    (12.40, s_rain), (14.85, s_bus_mia), (17.45, s_tuesday), (19.60, s_jake), (22.75, s_crack),
    (25.20, s_hide), (31.15, s_wait), (35.45, s_six), (37.50, s_lid), (39.95, s_run), (42.05, s_pack),
    (43.30, s_wearing), (45.40, s_note), (50.55, s_ben), (53.75, s_shoulder), (56.85, s_bus_arrive),
    (59.75, s_driver), (62.15, s_seat), (65.95, s_end),
]


def shot_at(t):
    cur = SHOTS[0]
    for s in SHOTS:
        if t >= s[0]:
            cur = s
    i = SHOTS.index(cur)
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else TOTAL
    return cur, end


def apply(t):
    (t0, fn), end = shot_at(t)
    reset(t)
    W["box"].scale = (1, 1, 1)
    fn(t, t - t0, end - t0)
    return fn.__name__
