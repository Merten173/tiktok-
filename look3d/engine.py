"""Papiertheater-3D: flache 2D-Figuren und Kulissen als Karten in einem echten 3D-Raum.

Alles wird direkt in 1080x1920 gerendert (vormultipliziertes Float-RGBA):
  * Cam: Perspektivkamera (Position, Gier/Neigung/Rollen, Brennweite), Cam.orbit() für Kreisfahrten.
  * plane(): Boden/Wand als echte Ebene per Strahlschnitt (mit Mip-Stufen gegen Flimmern, Tiefenunschärfe).
  * quad3d(): beliebiges Rechteck-Bild auf vier 3D-Ecken (Figuren, Requisiten, Schatten, Lichtkegel).
  * Partikel (Staub, 3D-Konfetti), Farblook (Bloom, Vignette, Korn), Bewegungs- und Zoomunschärfe.
Benötigt numpy + opencv-python-headless.
"""
import math

import cv2
import numpy as np
from PIL import Image

cv2.setNumThreads(1)

W, H = 1080, 1920
_GX, _GY = np.meshgrid(np.arange(W, dtype=np.float32) + 0.5 - W / 2,
                       np.arange(H, dtype=np.float32) + 0.5 - H / 2)


def clamp(v, a, b):
    return a if v < a else b if v > b else v


def lerp(a, b, k):
    return a + (b - a) * k


def seg(t, a, b):
    return clamp((t - a) / (b - a), 0.0, 1.0)


def smooth(k):
    return k * k * (3 - 2 * k)


def ease_out(k, p=3.0):
    return 1 - (1 - k) ** p


def ease_io(k):
    return 0.5 - 0.5 * math.cos(math.pi * k)


class Cam:
    def __init__(self, C, yaw=0.0, pitch=0.0, f=1400.0, roll=0.0):
        self.C = np.asarray(C, np.float64)
        self.yaw, self.pitch, self.f, self.roll = yaw, pitch, f, roll
        cy, sy = math.cos(yaw), math.sin(yaw)
        cp, sp = math.cos(pitch), math.sin(pitch)
        cr, sr = math.cos(roll), math.sin(roll)
        Ry = np.array([[cy, 0, -sy], [0, 1, 0], [sy, 0, cy]])
        Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
        Rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
        self.R = Rz @ Rx @ Ry

    @classmethod
    def orbit(cls, target, dist, yaw, pitch=0.0, f=1400.0, roll=0.0):
        c = cls((0, 0, 0), yaw, pitch, f, roll)
        c.C = np.asarray(target, np.float64) - dist * c.fwd()
        return c

    def fwd(self):
        return self.R.T @ np.array([0.0, 0.0, 1.0])

    def to_cam(self, P):
        return self.R @ (np.asarray(P, np.float64) - self.C)

    def proj(self, P):
        q = self.to_cam(P)
        z = q[2]
        if z <= 1e-6:
            return np.array([np.nan, np.nan]), z
        return np.array([W / 2 + self.f * q[0] / z, H / 2 + self.f * q[1] / z]), z

    def proj_many(self, P):
        q = (np.asarray(P, np.float64) - self.C) @ self.R.T
        z = q[:, 2]
        zs = np.where(z > 1e-6, z, 1e-6)
        return np.stack([W / 2 + self.f * q[:, 0] / zs, H / 2 + self.f * q[:, 1] / zs], 1), z


# ------------------------------------------------------------------ Bilder
def new_buf():
    return np.zeros((H, W, 4), np.float32)


def tex(im):
    """PIL RGBA -> vormultipliziertes float32."""
    a = np.asarray(im.convert("RGBA"), dtype=np.float32) / 255.0
    a[..., :3] *= a[..., 3:4]
    return np.ascontiguousarray(a)


def silhouette(t, col):
    s = np.empty_like(t)
    s[..., 3] = t[..., 3]
    for i in range(3):
        s[..., i] = t[..., 3] * (col[i] / 255.0)
    return s


def over(buf, src, x0=0, y0=0):
    h, w = src.shape[:2]
    reg = buf[y0:y0 + h, x0:x0 + w]
    reg *= (1 - src[..., 3:4])
    reg += src


def warp(buf, t, pts, sigma=0.0, opacity=1.0):
    pts = np.asarray(pts, np.float32)
    if not np.all(np.isfinite(pts)):
        return
    h, w = t.shape[:2]
    sw = max(np.linalg.norm(pts[1] - pts[0]), np.linalg.norm(pts[2] - pts[3]))
    sh = max(np.linalg.norm(pts[3] - pts[0]), np.linalg.norm(pts[2] - pts[1]))
    if sw < 1 or sh < 1:
        return
    ds = min(sw / w, sh / h)
    if ds < 0.6:
        nw, nh = max(2, int(w * ds * 1.4)), max(2, int(h * ds * 1.4))
        t = cv2.resize(t, (nw, nh), interpolation=cv2.INTER_AREA)
        h, w = nh, nw
    pad = int(3 * sigma) + 2
    x0 = max(0, int(math.floor(pts[:, 0].min())) - pad)
    x1 = min(W, int(math.ceil(pts[:, 0].max())) + pad)
    y0 = max(0, int(math.floor(pts[:, 1].min())) - pad)
    y1 = min(H, int(math.ceil(pts[:, 1].max())) + pad)
    if x1 - x0 < 1 or y1 - y0 < 1:
        return
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    M = cv2.getPerspectiveTransform(src, pts - np.float32([x0, y0]))
    p = cv2.warpPerspective(t, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                            borderValue=(0, 0, 0, 0))
    if sigma > 0.4:
        p = cv2.GaussianBlur(p, (0, 0), sigma)
    if opacity < 1:
        p *= opacity
    over(buf, p, x0, y0)


def quad3d(buf, cam, t, corners, sigma=0.0, opacity=1.0, near=20.0):
    P, z = cam.proj_many(corners)
    if np.any(z < near):
        return False
    warp(buf, t, P, sigma, opacity)
    return True


def pyramid(t, n=4):
    out = [t]
    for _ in range(n - 1):
        out.append(cv2.pyrDown(out[-1]))
    return out


def plane(buf, cam, pyr, O, U, V, dof=None, opacity=1.0):
    """Texturierte Ebene: Texel (u, v) liegt bei O + u*U + v*V (Weltkoordinaten)."""
    O, U, V = (np.asarray(x, np.float64) for x in (O, U, V))
    f = cam.f
    Rt = cam.R.T
    a, b = _GX / f, _GY / f
    dx = (Rt[0, 0] * a + Rt[0, 1] * b + Rt[0, 2]).astype(np.float32)
    dy = (Rt[1, 0] * a + Rt[1, 1] * b + Rt[1, 2]).astype(np.float32)
    dz = (Rt[2, 0] * a + Rt[2, 1] * b + Rt[2, 2]).astype(np.float32)
    n = np.cross(U, V)
    nn = np.linalg.norm(n)
    dn = dx * n[0] + dy * n[1] + dz * n[2]
    num = float(np.dot(O - cam.C, n))
    with np.errstate(divide="ignore", invalid="ignore"):
        t = num / dn
    valid = np.isfinite(t) & (t > 5)
    t = np.where(valid, t, 1.0).astype(np.float32)
    rx = cam.C[0] - O[0] + t * dx
    ry = cam.C[1] - O[1] + t * dy
    rz = cam.C[2] - O[2] + t * dz
    uu = np.dot(U, U)
    vv = np.dot(V, V)
    u = (rx * U[0] + ry * U[1] + rz * U[2]) / uu
    v = (rx * V[0] + ry * V[1] + rz * V[2]) / vv
    th, tw = pyr[0].shape[:2]
    inside = valid & (u >= -1) & (v >= -1) & (u <= tw) & (v <= th)
    u = np.where(inside, u, -100).astype(np.float32)
    v = np.where(inside, v, -100).astype(np.float32)
    # Mip-Stufe nach Texel-Fußabdruck
    cosang = np.abs(dn) / (np.sqrt(dx * dx + dy * dy + dz * dz) * nn)
    fp = t / (f * math.sqrt(uu)) / np.maximum(cosang, 0.12)
    L = np.clip(np.log2(np.maximum(fp, 1e-3)), 0, len(pyr) - 1)
    out = np.zeros((H, W, 4), np.float32)
    lo = np.floor(L)
    for k in range(len(pyr)):
        wk = np.clip(1 - np.abs(L - k), 0, 1)
        if k == 0:
            wk = np.where(L <= 0, 1.0, wk)
        if not np.any(wk > 0.001):
            continue
        s = 2.0 ** k
        img = cv2.remap(pyr[k], u / s, v / s, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                        borderValue=(0, 0, 0, 0))
        out += img * wk[..., None]
    del lo
    if dof is not None:
        zf, A, smax = dof
        coc = A * np.abs(t - zf) / t
        bl = cv2.GaussianBlur(out, (0, 0), smax)
        wgt = np.clip(coc / smax, 0, 1)[..., None]
        out = out * (1 - wgt) + bl * wgt
    if opacity < 1:
        out *= opacity
    over(buf, out)
    return np.where(inside, t, np.inf)


# ------------------------------------------------------------------ Szene
class Scene:
    """Sammelt Zeichenaufträge; Ebenen zuerst, dann Bodenschatten, dann alles andere von hinten nach vorn."""

    def __init__(self, cam, dof=None):
        self.cam = cam
        self.dof = dof          # (Fokus-Tiefe, Stärke, max. Sigma)
        self.planes = []
        self.shadows = []
        self.items = []
        self.post = []

    def coc(self, z):
        if not self.dof:
            return 0.0
        zf, A, smax = self.dof
        return min(smax, A * abs(z - zf) / max(z, 1.0))

    def add(self, z, fn):
        self.items.append((z, len(self.items), fn))

    def render(self, buf=None):
        if buf is None:
            buf = new_buf()
        for fn in self.planes:
            fn(buf)
        for fn in self.shadows:
            fn(buf)
        for z, _, fn in sorted(self.items, key=lambda x: (-x[0], x[1])):
            fn(buf)
        for fn in self.post:
            fn(buf)
        return buf


_SHT = None


def shadow_tex():
    global _SHT
    if _SHT is None:
        im = np.zeros((128, 256), np.float32)
        cv2.ellipse(im, (128, 64), (110, 44), 0, 0, 360, 1.0, -1)
        im = cv2.GaussianBlur(im, (0, 0), 14)
        core = np.zeros_like(im)
        cv2.ellipse(core, (128, 64), (80, 22), 0, 0, 360, 1.0, -1)
        core = cv2.GaussianBlur(core, (0, 0), 6)
        a = np.clip(im * 0.6 + core * 0.55, 0, 1)
        t = np.zeros((128, 256, 4), np.float32)
        t[..., 3] = a
        t[..., 0] = a * 0.2
        t[..., 1] = a * 0.1
        t[..., 2] = a * 0.14
        _SHT = t
    return _SHT


def floor_shadow(sc, x0, x1, z, y=0.0, strength=0.5, reach=0.0, depth=None):
    w = x1 - x0
    dz = depth if depth is not None else max(40.0, w * 0.22)
    xa, xb = x0 + min(0, reach), x1 + max(0, reach)
    c = [(xa, y - 0.5, z + dz), (xb, y - 0.5, z + dz), (xb, y - 0.5, z - dz), (xa, y - 0.5, z - dz)]
    sc.shadows.append(lambda buf: quad3d(buf, sc.cam, shadow_tex(), c, sc.coc(z), strength))


def card_corners(foot, r, s_x, s_y, w, h, ax, ay):
    foot = np.asarray(foot, np.float64)
    down = np.array([0.0, 1.0, 0.0])

    def P(px, py):
        return foot + r * (px - ax) * s_x + down * (py - ay) * s_y
    return [P(0, 0), P(w, 0), P(w, h), P(0, h)], P


def card_axes(cam, yaw, follow):
    a = cam.yaw if yaw is None else yaw + follow * (cam.yaw - yaw)
    r = np.array([math.cos(a), 0.0, -math.sin(a)])
    n = np.array([math.sin(a), 0.0, math.cos(a)])
    return a, r, n


# ------------------------------------------------------------------ Partikel
def dots(buf, cam, pts, size, col, alpha, blur=1.2):
    if len(pts) == 0:
        return
    P, z = cam.proj_many(pts)
    lay = np.zeros((H, W, 4), np.float32)
    for (x, y), zz, s, a in zip(P, z, np.broadcast_to(size, len(pts)), np.broadcast_to(alpha, len(pts))):
        if zz < 30 or not (-50 < x < W + 50 and -50 < y < H + 50):
            continue
        r = max(1, int(round(s * cam.f / zz)))
        cv2.circle(lay, (int(x), int(y)), r, (col[0] / 255 * a, col[1] / 255 * a, col[2] / 255 * a, a), -1)
    lay = cv2.GaussianBlur(lay, (0, 0), blur)
    over(buf, lay)


def confetti3d(buf, cam, parts, T):
    """parts: Liste von dicts mit p0, v, t0, col, ax(Spinachse), w(Spinrate), sz."""
    lay = np.zeros((H, W, 4), np.float32)
    items = []
    for p in parts:
        dt = T - p["t0"]
        if dt < 0 or dt > p.get("life", 4.0):
            continue
        drag = (1 - math.exp(-dt * 1.6)) / 1.6
        pos = p["p0"] + p["v"] * drag + np.array([0, 520.0, 0]) * dt * dt * 0.5 * 0.6
        pos = pos + np.array([math.sin(dt * 3 + p["ph"]) * 30, 0, 0])
        ang = p["w"] * dt + p["ph"]
        ax = p["ax"]
        e1 = np.array([1.0, 0, 0])
        e1 = e1 - ax * np.dot(e1, ax)
        e1 /= np.linalg.norm(e1) + 1e-9
        e2 = np.cross(ax, e1)
        c, s = math.cos(ang), math.sin(ang)
        u = e1 * c + e2 * s
        v = np.cross(ax, u)
        sz = p["sz"]
        cs = [pos + u * sz - ax * sz * 0.5, pos + u * sz + ax * sz * 0.5,
              pos - u * sz + ax * sz * 0.5, pos - u * sz - ax * sz * 0.5]
        P, z = cam.proj_many(cs)
        if np.any(z < 30):
            continue
        nrm = np.cross(u, ax)
        view = cam.C - pos
        sh = abs(np.dot(nrm, view)) / (np.linalg.norm(view) + 1e-9)
        b = 0.45 + 0.55 * sh
        fade = clamp((p.get("life", 4.0) - dt) / 0.6, 0, 1)
        items.append((np.mean(z), P, p["col"], b, fade))
        del v
    for _, P, col, b, fade in sorted(items, key=lambda x: -x[0]):
        c = tuple(min(1.0, col[i] / 255 * b) * fade for i in range(3)) + (fade,)
        cv2.fillConvexPoly(lay, np.round(P * 4).astype(np.int32), c, shift=2)
    over(buf, cv2.GaussianBlur(lay, (0, 0), 0.7))


def make_confetti(n, center, spread, speed, t0, seed=1, cols=None):
    r = np.random.default_rng(seed)
    cols = cols or [(255, 210, 40), (255, 80, 80), (80, 200, 255), (120, 230, 120), (255, 255, 255), (250, 140, 220)]
    out = []
    for i in range(n):
        d = r.normal(0, 1, 3)
        d[2] = -abs(d[2]) * 1.6
        d[1] = -abs(d[1]) * 1.2
        d /= np.linalg.norm(d)
        ax = r.normal(0, 1, 3)
        ax /= np.linalg.norm(ax)
        out.append(dict(p0=np.asarray(center, float) + r.normal(0, 1, 3) * spread, v=d * speed * r.uniform(0.5, 1.2),
                        t0=t0 + r.uniform(0, 0.15), col=cols[i % len(cols)], ax=ax, w=r.uniform(4, 12),
                        ph=r.uniform(0, 6.28), sz=r.uniform(10, 16), life=r.uniform(2.5, 4.0)))
    return out


# ------------------------------------------------------------------ Nachbearbeitung
_VIG = None


def finish(buf, seed, warm=(0.03, 0.01, -0.025), cool=(-0.01, 0.0, 0.025), bloom=0.2, thr=0.8, vig=0.4,
           sat=1.0, bg=(0, 0, 0)):
    global _VIG
    a = buf[..., :3] + (1 - buf[..., 3:4]) * (np.array(bg, np.float32) / 255)
    bright = np.clip((a - thr) * 4, 0, 1)
    small = cv2.resize(bright, (W // 6, H // 6), interpolation=cv2.INTER_AREA)
    bl = cv2.resize(cv2.GaussianBlur(small, (0, 0), 6), (W, H), interpolation=cv2.INTER_LINEAR)
    bl2 = cv2.resize(cv2.GaussianBlur(cv2.resize(small, (W // 24, H // 24)), (0, 0), 4), (W, H))
    a = 1 - (1 - a) * (1 - (bl * 0.7 + bl2 * 0.5) * bloom)
    if sat != 1.0:
        g = a.mean(axis=2, keepdims=True)
        a = g + (a - g) * sat
    lum = a.mean(axis=2, keepdims=True)
    a = a + np.array(warm, np.float32) * lum + np.array(cool, np.float32) * (1 - lum)
    a = np.clip(a, 0, 1)
    a = a + 0.14 * (a - 0.5) * (1 - np.abs(a - 0.5) * 2)
    if _VIG is None:
        r = np.sqrt((_GX / (W / 2)) ** 2 + (_GY / (H / 2)) ** 2)
        _VIG = np.clip(r - 0.55, 0, 1) ** 1.5
    a = a * (1 - vig * _VIG[..., None])
    rng = np.random.default_rng(seed)
    a = a + rng.normal(0, 0.007, (H // 2, W // 2, 1)).astype(np.float32).repeat(2, 0).repeat(2, 1)
    return np.clip(a, 0, 1)


def hblur(img, L, vertical=False):
    L = int(L)
    if L < 3:
        return img
    k = np.zeros((L, L), np.float32)
    if vertical:
        k[:, L // 2] = 1.0 / L
    else:
        k[L // 2, :] = 1.0 / L
    return cv2.filter2D(img, -1, k, borderType=cv2.BORDER_REPLICATE)


def zoom_blur(img, k, cx=W / 2, cy=H / 2, n=8):
    if k < 0.005:
        return img
    acc = img.copy()
    for i in range(1, n):
        s = 1 + k * i / n
        M = np.float32([[s, 0, cx - s * cx], [0, s, cy - s * cy]])
        acc += cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return acc / n


def shift(img, dx, dy, rot=0.0, scale=1.0):
    if abs(dx) < 0.3 and abs(dy) < 0.3 and abs(rot) < 0.01 and abs(scale - 1) < 1e-3:
        return img
    M = cv2.getRotationMatrix2D((W / 2, H / 2), rot, scale)
    M[0, 2] += dx
    M[1, 2] += dy
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def to_pil(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")


def glow(buf, x, y, r, col, a):
    """Additives Leuchten; bei großem Radius auf kleiner Auflösung gerechnet."""
    if not (-r < x < W + r and -r < y < H + r):
        return
    q = 8 if r > 60 else 1
    lay = np.zeros((H // q, W // q, 3), np.float32)
    cv2.circle(lay, (int(x / q), int(y / q)), max(1, int(r * 0.35 / q)), (col[0] / 255 * a, col[1] / 255 * a,
                                                                          col[2] / 255 * a), -1)
    lay = cv2.GaussianBlur(lay, (0, 0), max(0.8, r * 0.35 / q))
    if q > 1:
        lay = cv2.resize(lay, (W, H), interpolation=cv2.INTER_LINEAR)
    buf[..., :3] += lay


def shade_sprite(im, ldir, rim_col):
    """Schmales Randlicht innen + Abdunklung nach unten (schnelle cv2-Fassung)."""
    arr = np.asarray(im, np.float32) / 255.0
    a = arr[..., 3]
    dx, dy = ldir[0] * 7, ldir[1] * 7
    inner = cv2.erode(a, np.ones((7, 7), np.uint8))
    M = np.float32([[1, 0, -dx], [0, 1, -dy]])
    sh = cv2.warpAffine(inner, M, (a.shape[1], a.shape[0]))
    rim = np.clip(inner - sh, 0, 1) * inner
    rim = cv2.GaussianBlur(rim, (0, 0), 1.2) * inner * 0.55
    ys = np.where(a.max(axis=1) > 0)[0]
    rgb = arr[..., :3]
    if len(ys):
        y0, y1 = ys[0], ys[-1] + 1
        k = np.clip((np.arange(a.shape[0]) - y0) / max(1, y1 - y0), 0, 1)
        dark = (np.clip(k - 0.45, 0, 1) / 0.55 * 70 / 255)[:, None, None]
        rgb = rgb * (1 - dark) + np.array([40, 24, 40], np.float32) / 255 * dark
    rc = np.array(rim_col, np.float32) / 255
    rgb = rgb * (1 - rim[..., None]) + rc * rim[..., None]
    out = np.dstack([rgb, a])
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def sky(buf, cam, top, horizon, ground=None):
    """Himmel nach Blickrichtung (Höhenwinkel pro Pixel)."""
    Rt = cam.R.T
    a, b = _GX[:, ::8] / cam.f, _GY[:, ::8] / cam.f
    dx = Rt[0, 0] * a + Rt[0, 1] * b + Rt[0, 2]
    dy = Rt[1, 0] * a + Rt[1, 1] * b + Rt[1, 2]
    dz = Rt[2, 0] * a + Rt[2, 1] * b + Rt[2, 2]
    el = -dy / np.sqrt(dx * dx + dy * dy + dz * dz)
    k = np.clip(el / 0.6, 0, 1) ** 0.8
    c = np.array(horizon, np.float32) / 255 * (1 - k[..., None]) + np.array(top, np.float32) / 255 * k[..., None]
    c = cv2.resize(c.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    buf[..., :3] = c
    buf[..., 3] = 1.0
