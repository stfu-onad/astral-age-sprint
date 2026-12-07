#!/usr/bin/env python3
"""Build 8 procedural 1080x1920 scene stills for ASTRAL AGE (80s New Age space magic).

All original: numpy/PIL gradients, starfields, chrome rings, glowing sigils and
one consistent hooded-traveller silhouette (robe + hood + glowing staff).
No stock, no borrowed art, no real people.
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
OUT = "stills"

def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def vgrad(top, bottom):
    t = np.linspace(0, 1, H)[:, None, None]
    top = np.array(top, dtype=float); bottom = np.array(bottom, dtype=float)
    arr = top[None, None, :] * (1 - t) + bottom[None, None, :] * t
    return np.repeat(np.repeat(arr, W, axis=1), 1, axis=1).astype(np.uint8)

def nebula(base, c1, c2, c3, seed, blobs=7):
    """Soft cloudy nebula: low-res coloured noise, blurred big."""
    rng = random.Random(seed)
    small = np.zeros((120, 68, 3), dtype=float)
    for _ in range(blobs):
        cx, cy = rng.uniform(0, 68), rng.uniform(0, 120)
        r = rng.uniform(12, 42)
        col = rng.choice([c1, c2, c3])
        yy, xx = np.mgrid[0:120, 0:68]
        d2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / (r * r)
        g = np.exp(-d2)[..., None]
        small += g * np.array(col, dtype=float)
    m = small.max()
    if m > 0:
        small *= 200.0 / m
    img = Image.fromarray(np.clip(small, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    img = img.filter(ImageFilter.GaussianBlur(60))
    return Image.blend(base, img, 0.7)

def stars(img, seed, n=420, bright=0.9):
    rng = random.Random(seed)
    d = ImageDraw.Draw(img)
    for _ in range(n):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.uniform(0.6, 2.4)
        b = rng.uniform(0.35, 1.0) * bright
        col = (int(255 * b), int(245 * b), int(255 * b))
        if rng.random() < 0.06:
            col = (int(180 * b), int(220 * b), 255)
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)
        if r > 1.9:
            d.line([x - r * 3, y, x + r * 3, y], fill=col, width=1)
            d.line([x, y - r * 3, x, y + r * 3], fill=col, width=1)
    return img

def glow_layer(draw_fn, blur=18):
    layer = Image.new("RGB", (W, H), (0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    return layer.filter(ImageFilter.GaussianBlur(blur))

def screen(base, layer, alpha=1.0):
    a = np.asarray(base).astype(float)
    b = np.asarray(layer).astype(float)
    out = 255 - (255 - a) * (255 - b) / 255.0
    out = a * (1 - alpha) + out * alpha
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

def chrome_ring(img, cx, cy, rx, ry, tilt_deg=0, width=26, col=(225, 235, 245)):
    """A tilted chrome ring: bright arc top, dim arc bottom."""
    layer = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    for k in range(width):
        t = k / width
        c = tuple(int(col[i] * (0.35 + 0.65 * t)) for i in range(3))
        d.ellipse([cx - rx - k, cy - ry - k, cx + rx + k, cy + ry + k],
                  outline=c, width=2)
    g = layer.filter(ImageFilter.GaussianBlur(6))
    img = screen(img, g, 0.9)
    # bright highlight arc on upper-left
    hl = Image.new("RGB", (W, H), (0, 0, 0))
    dh = ImageDraw.Draw(hl)
    dh.arc([cx - rx, cy - ry, cx + rx, cy + ry], start=150, end=330,
           fill=(255, 255, 255), width=10)
    img = screen(img, hl.filter(ImageFilter.GaussianBlur(4)), 0.95)
    return img

def sigil(img, cx, cy, r, col=(120, 240, 255), spokes=12):
    def draw(d):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=6)
        d.ellipse([cx - r * 0.78, cy - r * 0.78, cx + r * 0.78, cy + r * 0.78],
                  outline=col, width=3)
        for k in range(spokes):
            a = 2 * math.pi * k / spokes
            x1, y1 = cx + r * 0.82 * math.cos(a), cy + r * 0.82 * math.sin(a)
            x2, y2 = cx + r * 0.98 * math.cos(a), cy + r * 0.98 * math.sin(a)
            d.line([x1, y1, x2, y2], fill=col, width=4)
        for k in range(6):
            a = 2 * math.pi * k / 6 + 0.3
            px, py = cx + r * 0.45 * math.cos(a), cy + r * 0.45 * math.sin(a)
            s = r * 0.09
            d.polygon([(px, py - s), (px + s, py + s), (px - s, py + s)], fill=col)
        d.ellipse([cx - r * 0.12, cy - r * 0.12, cx + r * 0.12, cy + r * 0.12],
                  outline=col, width=4)
    g = glow_layer(draw, blur=14)
    img = screen(img, g, 0.85)
    crisp = Image.new("RGB", (W, H), (0, 0, 0))
    draw(ImageDraw.Draw(crisp))
    return screen(img, crisp, 0.95)

def traveller(img, cx, base_y, s=1.0, rim=(140, 220, 255), face_glow=False):
    """Hooded traveller silhouette, back/side view: robe, hood, glowing staff.
    s = height scale (1.0 ~ 620px tall)."""
    hgt = 620 * s
    wdt = 250 * s
    # rim-light halo behind silhouette
    halo = Image.new("RGB", (W, H), (0, 0, 0))
    dh = ImageDraw.Draw(halo)
    dh.polygon([(cx - wdt * 0.55, base_y), (cx - wdt * 0.30, base_y - hgt * 0.82),
                (cx - wdt * 0.16, base_y - hgt), (cx + wdt * 0.16, base_y - hgt),
                (cx + wdt * 0.30, base_y - hgt * 0.82), (cx + wdt * 0.55, base_y)],
               fill=rim)
    img = screen(img, halo.filter(ImageFilter.GaussianBlur(26)), 0.32)
    d = ImageDraw.Draw(img)
    dark = (8, 8, 16)
    # robe
    d.polygon([(cx - wdt * 0.52, base_y), (cx - wdt * 0.28, base_y - hgt * 0.80),
               (cx - wdt * 0.15, base_y - hgt * 0.97), (cx + wdt * 0.15, base_y - hgt * 0.97),
               (cx + wdt * 0.28, base_y - hgt * 0.80), (cx + wdt * 0.52, base_y)],
              fill=dark)
    # hood: rounded point
    hx, hy = cx, base_y - hgt * 0.97
    hr = 62 * s
    d.ellipse([hx - hr, hy - hr * 0.9, hx + hr, hy + hr * 0.9], fill=dark)
    d.polygon([(hx - hr * 0.9, hy - hr * 0.2), (hx, hy - hr * 1.75),
               (hx + hr * 0.9, hy - hr * 0.2)], fill=dark)
    # face shadow
    d.ellipse([hx - hr * 0.55, hy - hr * 0.45, hx + hr * 0.55, hy + hr * 0.55],
              fill=(2, 2, 6))
    if face_glow:
        d.ellipse([hx - hr * 0.28, hy - hr * 0.05, hx - hr * 0.05, hy + hr * 0.12],
                  fill=(190, 240, 255))
        d.ellipse([hx + hr * 0.05, hy - hr * 0.05, hx + hr * 0.28, hy + hr * 0.12],
                  fill=(190, 240, 255))
    # staff: held at right side, glowing orb on top
    sx = cx + wdt * 0.42
    top = base_y - hgt * 1.12
    d.line([sx, base_y - 10, sx, top], fill=(30, 30, 44), width=int(10 * s))
    orb = Image.new("RGB", (W, H), (0, 0, 0))
    do = ImageDraw.Draw(orb)
    do.ellipse([sx - 26 * s, top - 26 * s, sx + 26 * s, top + 26 * s],
               fill=(200, 245, 255))
    img = screen(img, orb.filter(ImageFilter.GaussianBlur(16)), 0.95)
    d = ImageDraw.Draw(img)
    d.ellipse([sx - 13 * s, top - 13 * s, sx + 13 * s, top + 13 * s],
              fill=(255, 255, 255))
    return img

def ground_glow(img, y, col=(90, 60, 160), alpha=0.5):
    ov = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rectangle([0, y, W, H], fill=col)
    ov = ov.filter(ImageFilter.GaussianBlur(80))
    return screen(img, ov, alpha)

def planet(img, cx, cy, r, col1=(200, 120, 220), col2=(80, 40, 140)):
    """Soft gradient orb (planet) with terminator shadow."""
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    mask = np.clip(1 - d / r, 0, 1) ** 0.7
    shade = np.clip(0.35 + 0.65 * ((xx - cx) / r * 0.7 + (yy - cy) / r * 0.3 + 0.5), 0, 1)
    c1 = np.array(col1, float); c2 = np.array(col2, float)
    grad = c2[None, None, :] * (1 - mask[..., None]) + c1[None, None, :] * mask[..., None]
    a = np.asarray(img).astype(float)
    m = (d < r)[..., None].astype(float)
    out = a * (1 - m) + (a * (1 - 0.75 * m) + grad * 0.75 * m)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

def crystals(img, base_y, seed, col=(255, 120, 200)):
    rng = random.Random(seed)
    d = ImageDraw.Draw(img)
    for _ in range(9):
        x = rng.uniform(40, W - 40)
        hgt = rng.uniform(220, 620)
        wd = rng.uniform(50, 130)
        c = tuple(min(255, int(v * rng.uniform(0.7, 1.15))) for v in col)
        d.polygon([(x - wd, base_y), (x - wd * 0.25, base_y - hgt),
                   (x + wd * 0.2, base_y - hgt * 0.92), (x + wd, base_y)], fill=c)
    g = img.filter(ImageFilter.GaussianBlur(2))
    return screen(g, img, 0.0) if False else img

def scene1():
    img = Image.fromarray(vgrad((16, 8, 48), (58, 18, 90)))
    img = nebula(img, (150, 60, 180), (60, 120, 220), (220, 90, 140), 11)
    img = stars(img, 21)
    img = planet(img, 540, 560, 330, (215, 130, 225), (70, 30, 130))
    img = chrome_ring(img, 540, 560, 470, 130)
    img = ground_glow(img, 1500, (40, 20, 90))
    img = traveller(img, 540, 1780, s=1.15)
    return img

def scene2():
    img = Image.fromarray(vgrad((8, 30, 52), (70, 12, 80)))
    img = nebula(img, (40, 200, 190), (200, 60, 160), (90, 80, 220), 22)
    img = stars(img, 32)
    img = sigil(img, 540, 700, 330, (120, 240, 255))
    img = sigil(img, 540, 700, 150, (255, 190, 120))
    img = ground_glow(img, 1560, (10, 60, 80))
    img = traveller(img, 540, 1800, s=0.8)
    return img

def scene3():
    img = Image.fromarray(vgrad((20, 10, 60), (90, 30, 110)))
    img = nebula(img, (160, 70, 200), (60, 140, 230), (230, 120, 90), 33)
    img = stars(img, 43)
    # chrome pyramid
    d = ImageDraw.Draw(img)
    d.polygon([(540, 420), (300, 1150), (780, 1150)], fill=(150, 160, 190))
    d.polygon([(540, 420), (540, 1150), (780, 1150)], fill=(210, 220, 235))
    d.polygon([(540, 420), (300, 1150), (540, 1150)], fill=(90, 95, 130))
    img = chrome_ring(img, 540, 480, 300, 90)
    img = chrome_ring(img, 540, 900, 420, 120)
    img = ground_glow(img, 1150, (60, 40, 120))
    img = traveller(img, 700, 1750, s=0.62)
    return img

def scene4():
    img = Image.fromarray(vgrad((40, 8, 50), (110, 25, 60)))
    img = nebula(img, (230, 80, 150), (120, 60, 200), (255, 150, 80), 44)
    img = stars(img, 54)
    img = crystals(img, 1500, 55, (255, 110, 190))
    img = crystals(img, 1500, 56, (140, 220, 255))
    g = glow_layer(lambda d: d.rectangle([0, 1450, W, H], fill=(200, 90, 160)), 60)
    img = screen(img, g, 0.5)
    img = traveller(img, 420, 1720, s=0.85, rim=(255, 150, 200))
    return img

def scene5():
    img = Image.fromarray(vgrad((10, 8, 44), (50, 14, 90)))
    img = nebula(img, (90, 90, 230), (190, 60, 180), (60, 180, 200), 55)
    img = stars(img, 65)
    # radial burst behind traveller
    burst = Image.new("RGB", (W, H), (0, 0, 0))
    db = ImageDraw.Draw(burst)
    for k in range(24):
        a = 2 * math.pi * k / 24
        x2, y2 = 540 + 900 * math.cos(a), 1050 + 900 * math.sin(a)
        db.line([540, 1050, x2, y2], fill=(150, 200, 255), width=16)
    img = screen(img, burst.filter(ImageFilter.GaussianBlur(10)), 0.7)
    img = sigil(img, 540, 1050, 420, (160, 230, 255))
    img = traveller(img, 540, 1750, s=1.05, rim=(170, 220, 255))
    return img

def scene6():
    img = Image.fromarray(vgrad((30, 20, 10), (70, 30, 80)))
    img = nebula(img, (240, 170, 80), (180, 80, 200), (80, 140, 230), 66)
    img = stars(img, 76)
    # golden portal arch
    arch = Image.new("RGB", (W, H), (0, 0, 0))
    da = ImageDraw.Draw(arch)
    da.ellipse([240, 480, 840, 1500], outline=(255, 210, 130), width=22)
    da.ellipse([300, 560, 780, 1420], outline=(255, 230, 170), width=10)
    img = screen(img, arch.filter(ImageFilter.GaussianBlur(8)), 0.95)
    img = planet(img, 540, 1000, 210, (255, 215, 140), (140, 80, 30))
    img = ground_glow(img, 1500, (90, 60, 20))
    img = traveller(img, 540, 1800, s=0.8, rim=(255, 210, 140))
    return img

def scene7():
    img = Image.fromarray(vgrad((8, 12, 50), (60, 16, 90)))
    img = nebula(img, (70, 110, 220), (180, 70, 190), (60, 200, 180), 77)
    img = stars(img, 87)
    # glowing bridge
    br = Image.new("RGB", (W, H), (0, 0, 0))
    db = ImageDraw.Draw(br)
    db.polygon([(380, 1920), (500, 1150), (580, 1150), (700, 1920)], fill=(140, 220, 255))
    img = screen(img, br.filter(ImageFilter.GaussianBlur(6)), 0.8)
    d = ImageDraw.Draw(img)
    d.polygon([(380, 1920), (500, 1150), (580, 1150), (700, 1920)],
              outline=(220, 245, 255), width=4)
    img = chrome_ring(img, 540, 700, 260, 80)
    img = traveller(img, 540, 1180, s=0.72)
    return img

def scene8():
    img = Image.fromarray(vgrad((16, 8, 48), (58, 18, 90)))
    img = nebula(img, (150, 60, 180), (60, 120, 220), (220, 90, 140), 88)
    img = stars(img, 98)
    img = planet(img, 540, 520, 300, (215, 130, 225), (70, 30, 130))
    img = chrome_ring(img, 540, 520, 430, 120)
    img = sigil(img, 540, 800, 165, (255, 200, 130))
    img = ground_glow(img, 1500, (40, 20, 90))
    img = traveller(img, 540, 1780, s=1.15, face_glow=True)
    return img

SCENES = [scene1, scene2, scene3, scene4, scene5, scene6, scene7, scene8]

if __name__ == "__main__":
    import os
    os.makedirs(OUT, exist_ok=True)
    for i, fn in enumerate(SCENES):
        im = fn()
        im.save(f"{OUT}/scene-{i}.png")
        print(f"scene-{i}.png", im.size)
