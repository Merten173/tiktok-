"""Shot-Timeline für „The Billboard“: setzt pro Zeit t (s) Kamera, Figuren, Tafel-Bild.

Zeiten aus words.json (Stimme mit Original-Huss bei 23.45 s und 65.0 s eingesetzt).
"""
import math

from mathutils import Vector

import bb_world as BW

W = BW.W
WD = BW.WD
L = BW.L
BILL = BW.BILL
CAT_Z = BILL.z - BW.BILL_H / 2 - 0.14        # Laufsteg-Oberfläche
ROOF = 13.03
SX = 7.5                                      # x der Außentreppe
M = BW.MAPLE
H1 = (23.57, 23.92, 24.27)
H2 = (65.12, 65.47, 65.82)
TOTAL = 74.9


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


def hide_all():
    for c in [W["ben"], W["me"]] + W["crowd"]:
        WD.place(c, (0, 0, -300))
        P(c)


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


def path_walk(c, pts, u, rate=8.0, amp=0.6, **kw):
    """Gleichmäßig entlang eines Polygonzugs."""
    pts = [Vector(p) for p in pts]
    segs = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
    tot = sum(segs)
    s = clamp(u) * tot
    for i, l in enumerate(segs):
        if s <= l or i == len(segs) - 1:
            k = s / l if l else 0
            p = pts[i].lerp(pts[i + 1], clamp(k))
            d = pts[i + 1] - pts[i]
            WD.place(c, p, math.atan2(d.x, -d.y))
            P(c, phase=clamp(u) * tot * rate, amp=amp, **kw)
            return p
        s -= l


def stair_pt(f, u, side=0.0):
    """Punkt auf Treppenlauf f (0..3) bei Anteil u."""
    ya, yb = (17.8, 26.0) if f % 2 == 0 else (26.0, 17.8)
    return V(SX + side, ya + (yb - ya) * u, f * 3.2 + 3.2 * u + 0.08)


def stair_run(c, s, t, side=0.0, rate=15.0, **kw):
    """s = Fortschritt in Läufen (0..4)."""
    f = int(clamp(s, 0, 3.999))
    u = s - f
    p = stair_pt(f, u, side)
    d = V(0, 1 if f % 2 == 0 else -1, 0)
    WD.place(c, p, math.atan2(d.x, -d.y))
    P(c, phase=t * rate, amp=0.8, lean=0.2, bob=0.06, **kw)
    return p


def crowd_idle(t, n=16, region=None, wall=False):
    """Menschenmenge auf dem Platz, Blick zur Tafel."""
    for i, c in enumerate(W["crowd"][:n]):
        x = -9 + (i % 8) * 2.5 + (0.6 if i // 8 else 0)
        y = 13.2 - (i // 8) * 3.2 - (i % 3) * 0.6
        pos = V(x, y, 0.12)
        WD.face_to(c, pos, V(x * 0.5, 30, 0))
        ph = t * 2 + i
        P(c, head=(0, 0.25), arms=(-0.1 + 0.08 * math.sin(ph), -0.1 - 0.08 * math.sin(ph)), blink=blink(t, i))


def hide_crowd():
    for c in W["crowd"]:
        WD.place(c, (0, 0, -300))


# ------------------------------------------------------------------ Tafel
def bill(key):
    img = W["bill_imgs"].get(key)
    if img is not None and W["bill_tex"].image != img:
        W["bill_tex"].image = img


def bill_state(t):
    if t < 5.35:
        bill("winner_old")
    elif t < 5.7:
        bill(f"glitch{int(t * 20) % 3}")
    elif t < 55.15:
        bill("winner")
    elif t < 57.1:
        k = int(t * 14)
        r = hsh(k)
        bill("winner" if r < 0.35 else ("blank" if r < 0.55 else f"glitch{k % 3}"))
    elif t < 58.5:
        bill("blank")
    else:
        k = min(17, int(t - 58.5))
        bill(f"count{k}_{1 if t >= 62.35 else 0}")
    W["bill_bsdf"].inputs["Emission Strength"].default_value = 0.6 if (57.1 <= t < 58.5) else 2.2


def clock(minute_of_day):
    clk, hh, mh = W["clock"]
    h = (minute_of_day / 60.0) % 12
    m = minute_of_day % 60
    hh.rotation_euler = (0, -math.radians(h * 30), 0)
    mh.rotation_euler = (0, -math.radians(m * 6), 0)


def money(t, t0, center, n=70, spread=3.0):
    for i, b in enumerate(W["bills"]):
        if i >= n or t < t0:
            b.location = (0, 0, -300)
            continue
        r1, r2, r3 = hsh(i), hsh(i + 50), hsh(i + 99)
        age = t - t0 - r3 * 0.6
        if age < 0:
            b.location = (0, 0, -300)
            continue
        z = 7.0 - age * (1.6 + r2) + 0.0
        if z < 0.15:
            z = 0.15 + 0.01 * i % 3
        x = center.x + (r1 - 0.5) * spread * 2 + 0.6 * math.sin(age * 3 + i)
        y = center.y + (r2 - 0.5) * spread + 0.4 * math.cos(age * 2.5 + i)
        b.location = (x, y, z)
        b.rotation_euler = (math.sin(age * 4 + i) * 0.9, math.cos(age * 3 + i) * 0.7, age * 2 + i)


def reset(t):
    hide_all()
    bill_state(t)
    clock(8 * 60)
    money(t, 1e9, V(0, 0, 0))
    for n, d in W["doors"].items():
        d.rotation_euler = (0, 0, 1.75 if n in (14, 16) else 0.0)
    W["water"].rotation_euler = (0, 0, t * 0.5)


# ------------------------------------------------------------------ Shots
def s_aerial(t, u, T):
    crowd_idle(t)
    k = sm(u / T)
    cam(lerpv((-40, -60, 48), (-14, -36, 22), k), lerpv((0, 5, 4), (0, 12, 12), k), 26)


def s_bill_reveal(t, u, T):
    crowd_idle(t)
    k = sm(u / T)
    cam(lerpv((3, -10, 1.6), (2, -4, 2.2), k), (0, 17, 14.5 + 1.0 * k), 18 + 4 * k, roll=0.04)


def s_clock(t, u, T):
    crowd_idle(t)
    mn = 7 * 60 + 59 + (1 if t >= 4.5 else 0)
    clock(mn)
    k = sm(u / T)
    cam(V(4, -12, 13.5) + V(0, 1.2 * k, 0), (4, -24.9, 15.0), 42 + 8 * k)


def s_flip(t, u, T):
    crowd_idle(t)
    k = sm(u / T)
    cam(lerpv((0, -2, 4.2), (0, 1, 5.5), k), (0, 17, 16.6), 30, shake=0.06 if 5.35 < t < 5.8 else 0.0, t=t)


def s_winner(t, u, T):
    crowd_idle(t, 16)
    win = W["crowd"][3]
    p = V(1.5, 4.0, 0.12 + abs(math.sin(t * 7)) * 0.35)
    put(win, p, yaw=math.pi * 0.0, arms=((-2.9, 0, 0.3), (-2.9, 0, -0.3)), mouth=0.9, brows=-0.5, head=(0, 0.25))
    for i, c in enumerate(W["crowd"][4:9]):
        q = V(-2.2 + i * 1.6 + (0.9 if i >= 2 else -0.9), 5.6 + (i % 2) * 0.9, 0.12 + abs(math.sin(t * 6 + i)) * 0.2)
        WD.face_to(c, q, p)
        P(c, arms=((-2.5, 0, 0.2), (-2.5, 0, -0.2)), mouth=0.7, blink=blink(t, i))
    money(t, 6.75, V(1.5, 4.0, 0), 70, 3.0)
    k = sm(u / T)
    cam(lerpv((1.4, -3.0, 1.2), (1.5, -1.8, 1.3), k), (1.5, 5.0, 3.0 + 1.2 * k), 20, dof=-1, fstop=3.5)


def s_nobody(t, u, T):
    crowd_idle(t)
    k = sm(u / T)
    a = -0.6 + 0.8 * k
    cp = V(math.sin(a) * 16, 17 + -math.cos(a) * 16, 21 - 2 * k)
    cam(cp, (0, 18, 17), 28)


def s_cares(t, u, T):
    for i, c in enumerate(W["crowd"]):
        x = -6 + (i % 6) * 2.4
        y = 6 + (i // 6) * 2.6
        pos = V(x, y, 0.12 + abs(math.sin(t * 6 + i)) * 0.25)
        WD.face_to(c, pos, V(0, -10, 0))
        P(c, phase=t * 9 + i, amp=0.5, arms=((-2.6 + 0.4 * math.sin(t * 8 + i), 0, 0.2), (-2.6 + 0.4 * math.cos(t * 8 + i), 0, -0.2)),
          mouth=0.6 if i % 2 else 0.0, head=(0.3 * math.sin(t * 4 + i), 0))
    k = sm(u / T)
    cam(V(-2 + 3 * k, -2, 2.0), (0, 10, 2.4), 24)


def s_tape(t, u, T):
    c = W["crowd"][1]
    pos = V(-1.0, 16.55, 0.12)
    k = clamp(u / 1.8)
    WD.face_to(c, pos, V(-1.0, 20, 0))
    P(c, arms=((-1.9 - 0.9 * sm(k), 0, 0.1), -0.2), head=(0, 0.15))
    c2 = W["crowd"][6]
    WD.face_to(c2, V(1.4, 16.5, 0.12), V(1.4, 20, 0))
    P(c2, arms=(-0.2, (-2.4, 0, -0.1)), head=(0, 0.2))
    for i, c in enumerate(W["crowd"][8:14]):
        q = V(-4 + i * 1.6, 13.5 - (i % 2), 0.12)
        WD.face_to(c, q, V(q.x, 20, 0))
        P(c, head=(0, 0.2), blink=blink(t, i))
    cam(lerpv((-2.6, 13.4, 1.9), (-2.3, 14.0, 1.9), sm(u / T)), (-0.8, 17.3, 2.1), 24, dof=-1, fstop=2.8)


def s_thousands(t, u, T):
    crowd_idle(t)
    k = sm(u / T)
    cam(V(-9 + 15 * k, 13.0, 2.4), V(-7 + 15 * k, 17.4, 2.2), 22, roll=0.03)


def s_intro(t, u, T):
    crowd_idle(t)
    k = u / T
    a, b = V(-1.0, -10, 0.12), V(-1.0, 2.0, 0.12)
    pb = walk(W["ben"], a + V(0.7, 0, 0), b + V(0.7, 0, 0), k, head=(0, 0.25 if t > 18.6 else 0.0),
              mouth=talk(t, 17.5 < t < 18.2))
    pm = walk(W["me"], a - V(0.7, 0, 0), b - V(0.7, 0, 0), k, head=(0, 0.25 if t > 18.6 else 0.0),
              mouth=talk(t, 18.2 < t < 19.8))
    mid = (pb + pm) / 2
    if t < 17.55:
        cam(mid + V(1.5, 5.5, 1.6), mid + V(0, 0, 1.4), 26, dof=-1, fstop=2.8)
    else:
        cam(mid + V(-2.2, 3.4, 1.35), mid + V(0.4, 0, 1.6), 30, dof=-1, fstop=2.0)


def s_climb(t, u, T):
    k = u / T
    pb = stair_run(W["ben"], 0.05 + 0.85 * k, t, 0.15, rate=9)
    stair_run(W["me"], 0.0 + 0.75 * k, t + 0.5, -0.15, rate=9)
    cam(V(SX - 4.5, 16.0, 0.8), pb + V(0, 0, 1.5), 22, roll=-0.06)


def huss_cuts(t, ts, mode="stairs"):
    i = 0 if t < ts[1] else (1 if t < ts[2] else 2)
    if mode == "stairs":
        s = 1.0 + (t - ts[0]) * 1.5
        pb = stair_run(W["ben"], s + 0.12, t, 0.15, mouth=0.5, brows=0.6)
        pm = stair_run(W["me"], s, t + 0.3, -0.15, mouth=0.5, brows=0.6)
        mid = (pb + pm) / 2
        if i == 0:
            cam(mid + V(-3.2, -1.5, 0.6), mid + V(0, 0, 1.2), 20, roll=0.12, shake=0.04, t=t)
        elif i == 1:
            cam(mid + V(-2.6, 2.5, 2.4), pb + V(0, 0, 1.3), 22, roll=-0.1, shake=0.04, t=t)
        else:
            cam(mid + V(-1.5, 0, -1.8), mid + V(0, 0, 2.2), 18, roll=0.2, shake=0.04, t=t)
    else:
        y = 6 + (t - ts[0]) * 7
        pb = walk(W["ben"], V(200.6, -2, 0.1), V(200.6, 50, 0.1), (y + 2) / 52, rate=6, amp=0.9, lean=0.25,
                  bob=0.08, mouth=0.5, brows=0.6)
        pm = walk(W["me"], V(199.2, -3, 0.1), V(199.2, 49, 0.1), (y + 3) / 52, rate=6, amp=0.9, lean=0.25,
                  bob=0.08, mouth=0.5, brows=0.6)
        mid = (pb + pm) / 2
        if i == 0:
            cam(mid + V(1.0, 4.5, 1.0), mid + V(0, 0, 1.2), 20, roll=0.1, shake=0.05, t=t)
        elif i == 1:
            cam(mid + V(-3.5, 1.0, 0.5), mid + V(0, 0, 1.4), 22, roll=-0.12, shake=0.05, t=t)
        else:
            cam(mid + V(0.5, -3.5, 0.3), mid + V(0, 0, 1.6), 18, roll=0.18, shake=0.05, t=t)


def s_huss1(t, u, T):
    huss_cuts(t, H1, "stairs")


def s_top(t, u, T):
    k = u / T
    pts = [stair_pt(3, 0.75), stair_pt(3, 1.0), V(SX, 17.0, ROOF), V(9.6, 18.4, ROOF), V(10.6, 18.9, ROOF)]
    pts2 = [p + V(-0.0, 0.9, 0) for p in pts]
    pb = path_walk(W["ben"], pts, min(1, k * 1.15), rate=8, mouth=0.15)
    pm = path_walk(W["me"], pts2, k * 0.95, rate=8)
    kk = sm(k)
    cam(lerpv((14.5, 15.5, ROOF + 0.9), (15.5, 21.5, ROOF + 2.4), kk), lerpv(pb + V(0, 0, 1.2), (2, 18, 15.5), kk), 20)


def s_behind(t, u, T):
    k = u / T
    pb = walk(W["ben"], V(6.5, 18.7, CAT_Z), V(1.2, 18.7, CAT_Z), k, rate=8, head=(0, 0.2))
    pm = walk(W["me"], V(8.0, 19.1, CAT_Z), V(2.6, 19.1, CAT_Z), k, rate=8, head=(0.2, 0.25))
    cam(V(-4.5, 19.3, CAT_Z + 1.6), (pb + pm) / 2 + V(0, 0, 1.3), 22, dof=-1, fstop=4)


def s_nothing(t, u, T):
    pb = V(1.0, 18.75, CAT_Z)
    pm = V(2.3, 19.15, CAT_Z)
    shrug = 0.5 + 0.5 * math.sin(t * 5)
    put(W["ben"], pb, math.pi * 0.95, head=(0.6 * math.sin(t * 1.4), 0.35), arms=((-0.6, 0, 0.5 * shrug), (-0.6, 0, -0.5 * shrug)),
        mouth=0.0, brows=0.4)
    put(W["me"], pm, math.pi * 1.05, head=(-0.5 * math.sin(t * 1.2), 0.3), brows=0.4)
    k = sm(u / T)
    if t < 30.55:
        cam(lerpv((-3.0, 21.6, CAT_Z + 1.6), (-1.0, 21.8, CAT_Z + 1.8), k * 2),
            lerpv((-5.0, 18.1, CAT_Z + 5.5), (0.0, 18.1, CAT_Z + 3.0), sm(k * 2)), 20)
    else:
        cam(V(4.8, 21.0, CAT_Z + 1.8), (1.6, 18.9, CAT_Z + 1.5), 24, dof=-1, fstop=2.4)


def s_plate(t, u, T):
    k = sm(u / T)
    put(W["ben"], V(0.2, 18.8, CAT_Z), math.pi, head=(0, 0.3), blink=blink(t))
    put(W["me"], V(-1.6, 19.1, CAT_Z), math.pi, head=(0, 0.3), blink=blink(t, 2))
    cam(lerpv((-0.6, 21.8, CAT_Z + 1.4), (-0.9, 21.0, CAT_Z + 1.7), k), (-0.9, 18.2, CAT_Z + 2.2), 22)


def plate_pt(uv):
    pc = W["plate"].matrix_world.translation
    return V(pc.x + 2.0 - 4.0 * uv[0], pc.y + 0.02, pc.z + 1.5 - 3.0 * uv[1])


def s_plate_close(t, u, T):
    k = sm(u / T)
    a = plate_pt((0.12 - 0.0, 0.16))
    b = plate_pt((0.07, 0.15))
    tgt = lerpv(plate_pt((0.45, 0.4)), a, k)
    cam(tgt + V(0, 1.6 - 0.7 * k, 0.15), tgt, 40 + 10 * k)


def s_ben_reads(t, u, T):
    put(W["ben"], V(-1.4, 18.85, CAT_Z), math.pi, head=(0.1, 0.45), arms=(-0.2, (-1.2, 0, 0.0)),
        mouth=talk(t, t < 39.6), lean=0.25)
    put(W["me"], V(0.1, 19.2, CAT_Z), math.pi * 0.95, head=(-0.3, 0.4), blink=blink(t, 3))
    cam(V(-3.4, 20.4, CAT_Z + 1.5), V(-1.1, 18.6, CAT_Z + 1.3), 24, dof=-1, fstop=2.2)


def s_parker(t, u, T):
    k = sm(u / T)
    pt = plate_pt(BW.W["tex"]["parker_uv"]) + V(0.25, 0, 0)
    cam(pt + V(0.15 - 0.3 * k, 1.0 - 0.25 * k, 0.12), pt, 42, dof=-1, fstop=2.0)
    # Bens Finger
    put(W["ben"], pt + V(0.75, 0.95, -0.95), math.pi * 1.1, arms=(-0.2, (-1.35, 0, 0.25)), head=(0, 0.5))


def s_kids_look(t, u, T):
    put(W["ben"], V(-1.0, 18.9, CAT_Z), math.pi * 1.45, head=(0, 0.1), mouth=0.0, brows=0.7, blink=blink(t))
    put(W["me"], V(-0.1, 19.1, CAT_Z), math.pi * 0.55, head=(0, 0.05), brows=0.7, mouth=0.35)
    k = sm(u / T)
    cam(V(-0.55, 23.0 - 0.4 * k, CAT_Z + 1.7), V(-0.55, 19.0, CAT_Z + 1.45), 26, dof=-1, fstop=2.2)


def s_lookdown(t, u, T):
    crowd_idle(t, 8)
    put(W["ben"], V(11.0, 17.8, ROOF), look_at=V(-20, -2, 0), head=(0, -0.4))
    put(W["me"], V(12.3, 17.9, ROOF), look_at=V(-20, -2, 0), head=(0, -0.4))
    k = sm(u / T)
    cam(V(13.6, 20.2, ROOF + 2.2) + V(0, -0.3 * k, 0), V(-14, 2, 0.5), 24)


def s_bakery(t, u, T):
    k = sm(u / T)
    cam(V(12, 17.8, ROOF + 1.6), V(-24.0, -2.0 + 0.3 * k, 1.5), 55 + 25 * k)


def s_lights(t, u, T):
    k = sm(u / T)
    cam(V(-25.5, -2.0 + 0.5 * k, 1.7), V(-30.5, -2.6, 2.9), 26)


def s_empty(t, u, T):
    k = sm(u / T)
    cam(lerpv((-23.0, -1.2, 1.55), (-25.5, -1.6, 1.6), k), V(-30, -2.2, 1.4), 22, roll=0.03 * math.sin(t * 0.8))


def s_next(t, u, T):
    a = plate_pt(BW.W["tex"]["parker_uv"]) + V(0.25, 0, 0)
    b = a + V(0, 0, 0.135)
    k = sm(clamp((u - 0.2) / 0.8))
    tgt = lerpv(a, b, k)
    cam(tgt + V(0.0, 0.85, 0.05), tgt, 42, dof=-1, fstop=2.0)
    put(W["ben"], tgt + V(0.72, 0.95, -0.95), math.pi * 1.1, arms=(-0.2, (-1.35, 0, 0.25)), head=(0, 0.5))


def s_house1(t, u, T):
    k = u / T
    walk(W["ben"], M + V(5.0, -11.6, 0.1), M + V(9.6, -11.6, 0.15), k * 0.9, rate=7, head=(0, 0.1))
    walk(W["me"], M + V(4.4, -10.2, 0.1), M + V(9.0, -10.2, 0.15), k * 0.9, rate=7, head=(0.2, 0.1))
    kk = sm(k)
    cam(M + V(1.5 + 3.5 * kk, -14.5 + 1.0 * kk, 1.9), M + V(12.0, -11.0, 1.7), 20 + 8 * kk)


def s_house2(t, u, T):
    walk(W["ben"], M + V(6.5, 0.5, 0.1), M + V(8.5, 1.4, 0.12), u / T, rate=7)
    walk(W["me"], M + V(6.0, 2.6, 0.1), M + V(8.0, 2.6, 0.12), u / T, rate=7, head=(-0.3, 0))
    k = sm(u / T)
    cam(M + V(3.0 + 1.0 * k, 6.5, 2.1), M + V(12.0, 2.0, 1.7), 26, roll=-0.03)


def s_flicker(t, u, T):
    hide_crowd()
    k = sm(u / T)
    cam(lerpv((-2, -6, 1.4), (-1.5, -3, 1.9), k), (0, 17, 16.2), 24, shake=0.03, t=t)


def s_disappear(t, u, T):
    k = sm(u / T)
    cam(V(0, 4 + 1.5 * k, 5.0), (0, 17, 16.5), 30)


def s_count(t, u, T):
    k = sm(u / T)
    cam(lerpv((0, -4, 6.0), (0, -1, 8.5), k), (0, 17, 16.7), 26 + 4 * k)


def s_address(t, u, T):
    k = sm(u / T)
    cam(lerpv((0, 1, 9.0), (0, 3.5, 10.0), k), (0, 17, 15.6), 25)


def s_run(t, u, T):
    k = u / T
    pb = walk(W["ben"], V(9.0, 18.6, ROOF), V(9.0, 18.6, ROOF), 0)
    # Auf dem Platz Richtung Kamera rennen
    pb = walk(W["ben"], V(0.9, 10, 0.12), V(0.9, 2, 0.12), k, rate=6, amp=0.9, lean=0.25, bob=0.08, mouth=0.5,
              brows=0.6)
    pm = walk(W["me"], V(-0.6, 11, 0.12), V(-0.6, 3, 0.12), k, rate=6, amp=0.9, lean=0.25, bob=0.08, mouth=0.5,
              brows=0.6)
    cam(V(0.2, 0.2, 1.1), (pb + pm) / 2 + V(0, 0, 1.4), 20, shake=0.04, t=t)


def s_huss2(t, u, T):
    huss_cuts(t, H2, "maple")


def s_stop(t, u, T):
    k = clamp(u / 0.8)
    pb = M + V(0.6, 38.0 + 2.5 * sm(k), 0.1)
    WD.place(W["ben"], pb, math.pi * 0.0 if u < 1.0 else math.pi * (0.0 - 0.5 * sm(clamp(u - 1.0))))
    P(W["ben"], phase=k * 9 if k < 1 else None, amp=0.7 * (1 - k), head=(0.0, 0.0), brows=0.8, mouth=0.2)
    km = clamp(u / 1.3)
    pm = M + V(-0.9, 36.5 + 3.5 * sm(km), 0.1)
    WD.place(W["me"], pm, 0.0 if u < 1.4 else -0.5 * math.pi * sm(clamp(u - 1.4)))
    P(W["me"], phase=km * 9 if km < 1 else None, amp=0.7 * (1 - km), brows=0.6)
    kk = sm(u / T)
    cam(M + V(1.5, 48 - 2 * kk, 1.4), M + V(0, 39.5, 1.5), 26, dof=-1, fstop=3.0)


def s_bro(t, u, T):
    pb = M + V(0.6, 40.5, 0.1)
    pm = M + V(-0.9, 40.0, 0.1)
    put(W["ben"], pb, -0.5 * math.pi, arms=(-0.2, (-1.3, 0, 0.6)), head=(0.5, 0.05), mouth=talk(t, t < 70.3, 13),
        brows=0.9, blink=0.0)
    put(W["me"], pm, -0.5 * math.pi, head=(-0.25, 0.0), mouth=0.45, brows=0.8)
    k = sm(u / T)
    cam(M + V(-4.2 + 0.6 * k, 41.8, 1.6), M + V(0, 40.3, 1.55), 30, dof=-1, fstop=2.0)


def door27(t):
    W["doors"][27].rotation_euler = (0, 0, 1.9 * sm(clamp((t - 70.2) / 3.0)))


def s_house27(t, u, T):
    door27(t)
    put(W["ben"], M + V(0.6, 40.5, 0.1), -0.5 * math.pi, arms=(-0.2, (-1.3, 0, 0.6)), mouth=0.3, brows=0.9)
    put(W["me"], M + V(-0.9, 40.0, 0.1), -0.5 * math.pi, mouth=0.45, brows=0.8)
    k = sm(u / T)
    num = M + V(-11.9, 42.5, 2.3)
    door = M + V(-12.0, 41.0, 1.6)
    tgt = lerpv(num, door, k)
    cam(M + V(1.5 - 2 * k, 41.2, 1.9), tgt, 36 + 10 * k, dof=-1, fstop=2.8)


def s_end(t, u, T):
    door27(t)
    put(W["ben"], M + V(0.6, 40.5, 0.1), -0.5 * math.pi, arms=(-0.2, (-1.3, 0, 0.6)), brows=0.9, mouth=0.3)
    put(W["me"], M + V(-0.9, 40.0, 0.1), -0.5 * math.pi, brows=0.8, mouth=0.45)
    k = sm(u / T)
    cam(M + V(6.0 + 2 * k, 48.0 + 2 * k, 2.2 + 5.5 * k), M + V(-6.0, 40.5, 2.0), 22)


SHOTS = [
    (0.00, s_aerial), (1.70, s_bill_reveal), (3.75, s_clock), (5.0, s_flip), (6.8, s_winner),
    (9.35, s_nobody), (11.15, s_cares), (12.25, s_tape), (14.95, s_thousands), (16.35, s_intro),
    (20.15, s_climb), (23.45, s_huss1), (25.0, s_top), (27.35, s_behind), (28.95, s_nothing),
    (32.35, s_plate), (35.65, s_plate_close), (38.45, s_ben_reads), (40.15, s_parker), (42.15, s_kids_look),
    (43.55, s_lookdown), (44.65, s_bakery), (46.05, s_lights), (47.15, s_empty), (48.85, s_next),
    (50.25, s_house1), (53.15, s_house2), (55.05, s_flicker), (57.05, s_disappear), (58.45, s_count),
    (62.25, s_address), (64.25, s_run), (65.0, s_huss2), (66.6, s_stop), (68.75, s_bro), (69.95, s_house27),
    (71.35, s_end),
]


def shot_at(t):
    for i in range(len(SHOTS) - 1, -1, -1):
        if t >= SHOTS[i][0]:
            t1 = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else TOTAL
            return SHOTS[i][1], SHOTS[i][0], t1
    return SHOTS[0][1], 0.0, SHOTS[1][0]


def apply(t):
    reset(t)
    fn, t0, t1 = shot_at(t)
    fn(t, t - t0, t1 - t0)
    return fn.__name__
