"""Rote Skandal-Folien im Stil 'Akte': rot, schwarze Schrift, Ringe, Streifen, Fotos rot eingefärbt."""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
FONT = os.environ.get("SK_FONT", "/tmp/claude-0/s/901690682482/scratchpad/d2/fonts/Anton.ttf")
INK = (22, 0, 0)

_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)


def font(px):
    return ImageFont.truetype(FONT, int(px))


def base(t=0.0, pulse=1.0, stripes="diag", seed=0, dark=False):
    cx, cy = W / 2, H * 0.48
    r = np.hypot(_xx - cx, (_yy - cy) * 0.8) / (H * 0.62)
    glow = np.clip(1.0 - r, 0, 1) ** 1.2 * (0.85 + 0.15 * pulse)
    if dark:
        img = np.zeros((H, W, 3), np.float32)
        img[..., 0] = 10 + 245 * np.clip(1 - r * 2.1 / (0.8 + 0.2 * pulse), 0, 1) ** 0.6
        img[..., 1] = img[..., 0] * 0.03
        img[..., 2] = img[..., 0] * 0.03
    else:
        img = np.zeros((H, W, 3), np.float32)
        img[..., 0] = 95 + 160 * glow
        img[..., 1] = 2 + 18 * glow ** 2
        img[..., 2] = 2 + 14 * glow ** 2
    # Ringe
    rr = np.hypot(_xx - cx, _yy - cy)
    ph = (rr / 150.0 - t * 1.2 * pulse) % 1.0
    ring = np.exp(-((ph - 0.5) ** 2) / 0.0009) * 0.22
    img *= (1 - ring[..., None])
    # Streifen
    if stripes == "diag":
        s = ((_xx + _yy * 0.32 + t * 40) % 64) < 30
        img *= np.where(s, 0.9, 1.0)[..., None]
    elif stripes == "vert":
        s = ((_xx + t * 25) % 46) < 22
        img *= np.where(s, 0.86, 1.0)[..., None]
    elif stripes == "horiz":
        s = ((_yy + t * 30) % 150) < 6
        img *= np.where(s, 0.7, 1.0)[..., None]
    return img


def duotone(path, box, focus=(0.5, 0.4)):
    """Foto -> rot/schwarz, auf box (w,h) zugeschnitten."""
    im = Image.open(path).convert("L")
    bw, bh = box
    sc = max(bw / im.width, bh / im.height)
    im = im.resize((int(im.width * sc + 1), int(im.height * sc + 1)), Image.LANCZOS)
    x0 = int((im.width - bw) * focus[0]); y0 = int((im.height - bh) * focus[1])
    im = im.crop((x0, y0, x0 + bw, y0 + bh))
    a = np.asarray(im, np.float32) / 255.0
    lo, hi = np.percentile(a, 3), np.percentile(a, 97)
    a = np.clip((a - lo) / max(hi - lo, 1e-3), 0, 1) ** 1.15
    out = np.zeros((bh, bw, 3), np.float32)
    out[..., 0] = 18 + 237 * a
    out[..., 1] = 0 + 55 * a ** 2.2
    out[..., 2] = 0 + 45 * a ** 2.2
    return out


def place_photo(img, photo, x, y, fade="right", alpha=1.0):
    ph, pw = photo.shape[:2]
    m = np.ones((ph, pw), np.float32)
    if fade in ("right", "both"):
        k = np.clip((pw - np.arange(pw)) / (pw * 0.35), 0, 1)
        m *= k[None, :] ** 1.3
    if fade in ("left", "both"):
        k = np.clip(np.arange(pw) / (pw * 0.35), 0, 1)
        m *= k[None, :] ** 1.3
    if fade == "bottom":
        kv = np.clip((ph - np.arange(ph)) / (ph * 0.4), 0, 1) ** 1.4 * np.clip(np.arange(ph) / (ph * 0.15), 0, 1)
        kh = np.clip(np.minimum(np.arange(pw), pw - np.arange(pw)) / (pw * 0.08), 0, 1)
        m *= kv[:, None] * kh[None, :]
    else:
        kv = np.clip(np.minimum(np.arange(ph), ph - np.arange(ph)) / (ph * 0.12), 0, 1)
        m *= kv[:, None]
    m *= alpha
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + pw, W), min(y + ph, H)
    sub = photo[y0 - y:y1 - y, x0 - x:x1 - x]; mm = m[y0 - y:y1 - y, x0 - x:x1 - x, None]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - mm) + sub * mm


def text_layer(lines, size, cx, cy, color=INK, sub=None, sub_size=34, italic=False, lead=0.98, ghost=0.0,
               ghost_scale=2.6, jitter=0.0, align="center"):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    f = font(size)
    lh = size * lead
    tot = lh * len(lines)
    y = cy - tot / 2
    if ghost > 0:
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        gf = font(size * ghost_scale)
        txt = lines[0]
        gw = gd.textlength(txt, font=gf)
        gd.text((cx - gw / 2 - W * 0.05, cy - size * ghost_scale * 0.62), txt, font=gf, fill=color + (int(255 * ghost),))
        lay.alpha_composite(g)
    for ln in lines:
        w = d.textlength(ln, font=f)
        x = cx - w / 2 if align == "center" else cx
        d.text((x, y - size * 0.12), ln, font=f, fill=color + (255,))
        y += lh
    if sub:
        sf = font(sub_size)
        words = sub.upper().split(" "); rows = [""]
        for wd in words:
            cand = (rows[-1] + " " + wd).strip()
            if d.textlength(cand, font=sf) > W * 0.84 and rows[-1]:
                rows.append(wd)
            else:
                rows[-1] = cand
        yy = y + sub_size * 0.4
        for r in rows:
            w = d.textlength(r, font=sf)
            x = cx - w / 2 if align == "center" else cx
            d.text((x, yy), r, font=sf, fill=color + (235,))
            yy += sub_size * 1.15
    if italic:
        lay = lay.transform((W, H), Image.AFFINE, (1, 0.18, -0.18 * cy, 0, 1, 0), Image.BICUBIC)
    if jitter:
        a = np.asarray(lay).copy()
        rng = np.random.default_rng(int(jitter * 1000))
        for _ in range(7):
            y0 = rng.integers(int(cy - tot / 2 - 40), int(cy + tot / 2 + 40)); hgt = rng.integers(6, 40)
            a[y0:y0 + hgt] = np.roll(a[y0:y0 + hgt], int(rng.integers(-60, 60) * jitter), axis=1)
        lay = Image.fromarray(a)
    return lay


def finish(img, layers=(), grain=0.06, seed=0, vign=0.55):
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")
    for L in layers:
        out.alpha_composite(L)
    a = np.asarray(out.convert("RGB"), np.float32)
    r = np.hypot((_xx - W / 2) / W, (_yy - H / 2) / H)
    a *= (1 - vign * np.clip(r - 0.25, 0, 1) ** 1.4 * 2.2)[..., None]
    rng = np.random.default_rng(seed)
    a += rng.normal(0, 255 * grain, (H, W, 1)).astype(np.float32)
    # leichte Scanlines
    a *= np.where((_yy % 4) < 1, 0.94, 1.0)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
