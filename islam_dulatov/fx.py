"""Kamera-Effekte für „virale“ Schnitte: Punch-in-Zooms, Wackeln, RGB-Versatz, Zoom- und
Bewegungsunschärfe, Wisch-Übergänge und roter Puls.

Alle Effekte werden als Ereignisse mit Zeitpunkt in eine `Cam` eingetragen und pro Frame mit
`cam.apply(img, T)` auf das fertige Szenenbild angewendet, bevor Kopfzeile und Untertitel
gezeichnet werden. So wackelt das Bild, die Schrift bleibt aber ruhig lesbar.
"""
import math

import numpy as np
from PIL import Image


def _decay(T, t, dur, attack=0.03):
    """0 vor t, schneller Anstieg, dann quadratisches Abklingen über dur."""
    if T < t - attack or T > t + dur:
        return 0.0
    if T < t:
        return (T - (t - attack)) / attack
    q = (T - t) / dur
    return (1 - q) ** 2


class Cam:
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.punches, self.shakes, self.rgbs, self.whips, self.pulses = [], [], [], [], []
        self.zblurs, self.dyn = [], []

    # ---------------------------------------------------------- Ereignisse
    def punch(self, t, amt=0.06, dur=0.25):
        self.punches.append((t, amt, dur))

    def shake(self, t, amp=14, dur=0.35, freq=31):
        self.shakes.append((t, amp, dur, freq))

    def rgb(self, t, px=8, dur=0.25):
        self.rgbs.append((t, px, dur))

    def whip(self, t, px=60, dur=0.16, pre=0.08):
        """Wisch-Übergang an einem Schnitt bei t: Bewegungsunschärfe davor und danach."""
        self.whips.append((t, px, dur, pre))

    def pulse(self, t, col=(255, 0, 0), a=0.35, dur=0.4):
        self.pulses.append((t, col, a, dur))

    def zblur(self, t0, t1, amt=0.12):
        """Zoom-Unschärfe, die von t0 bis t1 ansteigt (Rein-Saugen in die Zelle)."""
        self.zblurs.append((t0, t1, amt))

    def hit(self, t, s=1.0):
        """Standard-Treffer: Punch + Wackeln + RGB-Versatz."""
        self.punch(t, 0.07 * s, 0.25)
        self.shake(t, 16 * s, 0.35)
        self.rgb(t, 9 * s, 0.22)

    # ---------------------------------------------------------- Anwenden
    def apply(self, img, T):
        W, H = self.W, self.H
        z = 1.0 + sum(a * _decay(T, t, d) for t, a, d in self.punches)
        ox = oy = 0.0
        for t, amp, d, f in self.shakes:
            k = _decay(T, t, d, 0.01)
            if k:
                ox += amp * k * math.sin(T * f + t * 7)
                oy += amp * k * math.cos(T * f * 1.3 + t * 3)
        if ox or oy:
            z = max(z, 1 + 2.2 * max(abs(ox) / W, abs(oy) / H) + 0.01)
        if z > 1.0005 or ox or oy:
            s = 1 / z
            x0 = W / 2 - W / 2 * s - ox * s
            y0 = H / 2 - H / 2 * s - oy * s
            img = img.transform((W, H), Image.AFFINE, (s, 0, x0, 0, s, y0), resample=Image.BICUBIC)
        zb = 0.0
        for t0, t1, amt in self.zblurs:
            if t0 <= T < t1:
                zb = max(zb, amt * ((T - t0) / (t1 - t0)) ** 2)
        if zb > 0.004:
            img = zoom_blur(img, zb)
        mb = 0.0
        for t, px, d, pre in self.whips:
            if t - pre <= T < t:
                mb = max(mb, px * (T - (t - pre)) / pre)
            elif t <= T < t + d:
                mb = max(mb, px * (1 - (T - t) / d) ** 2)
        if mb > 2:
            img = motion_blur(img, mb)
        rp = max([px * _decay(T, t, d, 0.01) for t, px, d in self.rgbs] + [0])
        if rp >= 1:
            img = rgb_split(img, int(rp))
        for t, col, a, d in self.pulses:
            k = _decay(T, t, d, 0.02)
            if k:
                img = red_vignette(img, col, a * k)
        for fn in self.dyn:
            img = fn(img, T)
        return img


def motion_blur(img, px, region=None):
    a = np.asarray(img.convert("RGBA")).astype(np.float32)
    y0, y1 = region if region else (0, a.shape[0])
    part = a[y0:y1]
    n = max(4, min(24, int(px / 2.5)))
    acc = np.zeros_like(part)
    for k in range(n):
        acc += np.roll(part, int((k / (n - 1) - 0.5) * px), axis=1)
    a = a.copy()
    a[y0:y1] = acc / n
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def zoom_blur(img, amt, n=6):
    W, H = img.size
    a = np.asarray(img.convert("RGBA")).astype(np.float32)
    acc = a.copy()
    for k in range(1, n):
        z = 1 + amt * k / (n - 1)
        big = img.resize((int(W * z), int(H * z)), Image.BILINEAR)
        x, y = (big.width - W) // 2, (big.height - H) // 2
        acc += np.asarray(big.crop((x, y, x + W, y + H)).convert("RGBA")).astype(np.float32)
    return Image.fromarray((acc / n).astype(np.uint8), "RGBA")


def rgb_split(img, px):
    a = np.asarray(img.convert("RGBA")).copy()
    a[..., 0] = np.roll(a[..., 0], px, axis=1)
    a[..., 2] = np.roll(a[..., 2], -px, axis=1)
    return Image.fromarray(a, "RGBA")


def red_vignette(img, col, a):
    W, H = img.size
    yy, xx = np.mgrid[0:H:4, 0:W:4].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    m = np.clip((r - 0.45) / 0.8, 0, 1) * a
    mask = Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    lay = Image.new("RGBA", (W, H), col + (255,))
    out = img.convert("RGBA")
    out.paste(lay, (0, 0), mask)
    return out
