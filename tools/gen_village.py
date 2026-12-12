from PIL import Image, ImageDraw, ImageFilter
import numpy as np, random, math

DAY = False
K = 4                    # supersampling factor
N = 480 * K
ROOF_SNOW = (246, 250, 255)

def S(*v):
    return tuple(int(round(x * K)) for x in v)

def layer():
    return Image.new("RGBA", (N, N), (0, 0, 0, 0))

def blur(im, r):
    return im.filter(ImageFilter.GaussianBlur(r * K))

def box(d, a, b_, c, d_, **kw):
    d.ellipse([S(a, b_)[0], S(a, b_)[1], S(c, d_)[0], S(c, d_)[1]], **kw)

def sky():
    a = np.zeros((N, N, 3), dtype=np.float32)
    if DAY:
        stops = [(0, (70, 150, 235)), (0.4, (120, 190, 248)), (0.7, (176, 218, 252)), (1.0, (226, 241, 253))]
    else:
        stops = [(0, (18, 14, 78)), (0.35, (44, 56, 150)), (0.62, (96, 96, 190)), (0.82, (176, 132, 206)), (1.0, (230, 170, 200))]
    ys = np.linspace(0, 1, N)
    for c in range(3):
        a[:, :, c] = np.interp(ys, [s[0] for s in stops], [s[1][c] for s in stops])[:, None]
    return Image.fromarray(a.astype(np.uint8), "RGB").convert("RGBA")

def aurora(base):
    for (y0, amp, ph, col, al) in [(215, 18, 0.0, (70, 255, 175), 120), (245, 22, 1.7, (120, 200, 255), 90), (200, 14, 3.1, (255, 120, 200), 70)]:
        lay = layer()
        d = ImageDraw.Draw(lay)
        top, bot = [], []
        for i in range(0, 481, 6):
            y = y0 + amp * math.sin(i / 60 + ph) + 8 * math.sin(i / 23 + ph * 2)
            top.append(S(i, y))
            bot.append(S(i, y + 46 + 14 * math.sin(i / 40 + ph)))
        d.polygon(top + bot[::-1], fill=col + (al,))
        for i in range(0, 480, 9):
            y = y0 + amp * math.sin(i / 60 + ph)
            d.line([S(i, y), S(i + 2, y + 52)], fill=col + (al // 2,), width=3 * K)
        base = Image.alpha_composite(base, blur(lay, 9))
    return base

def stars(base):
    lay = layer(); d = ImageDraw.Draw(lay)
    random.seed(11)
    for _ in range(260):
        x, y = random.uniform(0, 480), random.uniform(0, 360)
        r = random.choice([0.5, 0.6, 0.8, 1.0, 1.4]) * K
        a = random.randint(120, 255)
        d.ellipse([x * K - r, y * K - r, x * K + r, y * K + r], fill=(255, 255, 240, a))
    base = Image.alpha_composite(base, blur(lay, 1.2))
    base = Image.alpha_composite(base, lay)
    big = layer(); d = ImageDraw.Draw(big)
    for (x, y) in [(40, 210), (96, 330), (210, 205), (330, 222), (440, 205), (270, 300)]:
        for dx, dy in ((1, 0), (0, 1)):
            d.line([S(x - 7 * dx, y - 7 * dy), S(x + 7 * dx, y + 7 * dy)], fill=(255, 255, 235, 200), width=K)
        box(d, x - 2, y - 2, x + 2, y + 2, fill=(255, 255, 255, 255))
    return Image.alpha_composite(base, Image.alpha_composite(blur(big, 2), big))

def moon(base):
    lay = layer(); d = ImageDraw.Draw(lay)
    cx, cy, r = 160, 244, 20
    box(d, cx - r, cy - r, cx + r, cy + r, fill=(255, 250, 225, 255))
    for (dx, dy, rr) in [(-6, -4, 5), (7, 6, 4), (3, -9, 3), (-8, 8, 3)]:
        box(d, cx + dx - rr, cy + dy - rr, cx + dx + rr, cy + dy + rr, fill=(235, 228, 195, 255))
    halo = layer(); hd = ImageDraw.Draw(halo)
    box(hd, cx - 46, cy - 46, cx + 46, cy + 46, fill=(255, 245, 200, 110))
    base = Image.alpha_composite(base, blur(halo, 14))
    return Image.alpha_composite(base, lay)

def sun_and_clouds(base):
    cx, cy = 160, 236
    halo = layer(); hd = ImageDraw.Draw(halo)
    box(hd, cx - 70, cy - 70, cx + 70, cy + 70, fill=(255, 245, 200, 150))
    base = Image.alpha_composite(base, blur(halo, 18))
    lay = layer(); d = ImageDraw.Draw(lay)
    box(d, cx - 21, cy - 21, cx + 21, cy + 21, fill=(255, 244, 190, 255))
    box(d, cx - 16, cy - 16, cx + 16, cy + 16, fill=(255, 252, 225, 255))
    base = Image.alpha_composite(base, lay)
    cl = layer(); cd = ImageDraw.Draw(cl)
    for (x, y, w) in [(60, 225, 1.0), (300, 205, 1.25), (410, 250, 0.8), (230, 278, 0.7)]:
        for dx, dy, r in [(-22, 4, 13), (-8, -5, 17), (10, -2, 19), (28, 5, 13), (0, 8, 15)]:
            box(cd, x + dx * w - r * w, y + dy * w - r * w * .8, x + dx * w + r * w, y + dy * w + r * w * .8, fill=(255, 255, 255, 235))
    return Image.alpha_composite(base, blur(cl, 1.2))

def hills(base):
    def ridge(y0, amp, f, ph, col):
        lay = layer(); d = ImageDraw.Draw(lay)
        pts = [S(x, y0 + amp * math.sin(x / f + ph) + amp * 0.5 * math.sin(x / (f * 0.43) + ph * 1.7)) for x in range(-10, 495, 5)]
        d.polygon(pts + [S(490, 480), S(-10, 480)], fill=col + (255,))
        return Image.alpha_composite(base, lay)
    if DAY:
        base = ridge(345, 14, 70, 0.4, (160, 190, 232))
        return ridge(360, 11, 55, 2.0, (200, 220, 246))
    base = ridge(345, 14, 70, 0.4, (110, 118, 196))
    return ridge(360, 11, 55, 2.0, (150, 162, 224))

def pine(d, cx, b, h, col, snowcol=ROOF_SNOW):
    tiers = 4
    w0 = h * 0.38
    d.rectangle([S(cx - h * 0.04, b - h * 0.1)[0], S(cx - h * 0.04, b - h * 0.1)[1], S(cx + h * 0.04, b)[0], S(cx + h * 0.04, b)[1]], fill=(85, 55, 40, 255))
    for t in range(tiers):
        yb = b - h * 0.08 - t * h * 0.22
        yt = yb - h * 0.36
        w = w0 * (1 - t * 0.2)
        d.polygon([S(cx - w, yb), S(cx + w, yb), S(cx, yt)], fill=col + (255,))
        mid = yb - (yb - yt) * 0.45
        d.polygon([S(cx - w * 0.55, mid), S(cx + w * 0.55, mid), S(cx, yt)], fill=snowcol + (235,))
        for k in range(3):
            x = cx - w * 0.5 + k * w * 0.5
            d.ellipse([S(x - w * 0.28, yb - (yb - yt) * 0.5)[0], S(x, yb - (yb - yt) * 0.55)[1], S(x + w * 0.28, yb - (yb - yt) * 0.3)[0], S(x, yb - (yb - yt) * 0.3)[1]], fill=snowcol + (235,))

def forest(base):
    lay = layer(); d = ImageDraw.Draw(lay)
    random.seed(5)
    c1, c2 = ((40, 110, 112), (30, 128, 92)) if DAY else ((30, 86, 96), (22, 108, 84))
    for x in range(8, 340, 11):
        pine(d, x + random.uniform(-3, 3), 372 + random.uniform(-3, 3), random.uniform(30, 48), c1)
    for x in range(14, 330, 23):
        pine(d, x + random.uniform(-5, 5), 384 + random.uniform(-3, 3), random.uniform(48, 70), c2)
    return Image.alpha_composite(base, lay)

def snowfield(base):
    lay = layer(); d = ImageDraw.Draw(lay)
    pts = [S(x, 388 + 6 * math.sin(x / 38) + 3 * math.sin(x / 13)) for x in range(-5, 490, 4)]
    d.polygon(pts + [S(485, 480), S(-5, 480)], fill=(248, 251, 255, 255) if DAY else (238, 245, 255, 255))
    base = Image.alpha_composite(base, lay)
    sh = layer(); sd = ImageDraw.Draw(sh)
    for i in range(18):
        x = random.uniform(0, 480); y = random.uniform(400, 478)
        w = random.uniform(40, 120); h = random.uniform(6, 14)
        sd.ellipse([S(x - w, y)[0], S(x - w, y)[1], S(x + w, y + h)[0], S(x + w, y + h)[1]],
                   fill=(190, 210, 240, 80) if DAY else (170, 190, 235, 70))
    base = Image.alpha_composite(base, blur(sh, 5))
    sp = layer(); pd = ImageDraw.Draw(sp)
    for _ in range(140):
        x, y = random.uniform(0, 480), random.uniform(396, 478)
        r = random.choice([0.6, 0.8, 1.1]) * K
        pd.ellipse([x * K - r, y * K - r, x * K + r, y * K + r], fill=(255, 255, 255, 255))
    return Image.alpha_composite(Image.alpha_composite(base, blur(sp, 1.0)), sp)

def candy_pole(base):
    lay = layer(); d = ImageDraw.Draw(lay)
    x, top, b = 24, 286, 396
    d.rectangle([S(x - 5, top)[0], S(x - 5, top)[1], S(x + 5, b)[0], S(x + 5, b)[1]], fill=(250, 250, 250, 255))
    for y in range(top, b - 8, 16):
        d.polygon([S(x - 5, y + 6), S(x + 5, y), S(x + 5, y + 8), S(x - 5, y + 14)], fill=(222, 38, 52, 255))
    box(d, x - 8, top - 10, x + 8, top + 6, fill=(222, 38, 52, 255))
    box(d, x - 5, top - 8, x - 1, top - 4, fill=(255, 150, 150, 255))
    for (yy, col, w) in [(top + 14, (120, 70, 38), 38), (top + 28, (150, 90, 48), 32)]:
        d.polygon([S(x + 5, yy), S(x + 5 + w, yy), S(x + 9 + w, yy + 6), S(x + 5 + w, yy + 12), S(x + 5, yy + 12)], fill=col + (255,))
        d.line([S(x + 8, yy + 3), S(x + 4 + w, yy + 3)], fill=(255, 235, 200, 160), width=K)
    return Image.alpha_composite(base, lay)

def workshop(base, lit):
    lay = layer(); d = ImageDraw.Draw(lay)
    x0, x1, top, b = 344, 464, 312, 394
    def R(a, b_, c, d_, **kw):
        d.rectangle([S(a, b_)[0], S(a, b_)[1], S(c, d_)[0], S(c, d_)[1]], **kw)
    def E(a, b_, c, d_, **kw):
        box(d, a, b_, c, d_, **kw)
    R(426, 256, 444, 300, fill=(120, 70, 58, 255))
    for yy in range(262, 296, 8):
        d.line([S(426, yy), S(444, yy)], fill=(90, 50, 44, 255), width=K // 2)
    R(423, 252, 447, 262, fill=(96, 58, 50, 255))
    R(422, 249, 448, 254, fill=ROOF_SNOW + (255,))
    R(x0, top, x1, b, fill=(150, 56, 48, 255))
    for yy in range(top + 6, b, 8):
        d.line([S(x0, yy), S(x1, yy)], fill=(118, 40, 36, 255), width=K // 2)
    R(x0, top, x0 + 5, b, fill=(112, 38, 34, 255)); R(x1 - 5, top, x1, b, fill=(112, 38, 34, 255))
    d.polygon([S(332, top + 4), S(476, top + 4), S(404, 260)], fill=(52, 62, 128, 255))
    for t in range(1, 5):
        yy = 260 + t * 11
        wdt = (yy - 260) / (top + 4 - 260) * 72
        d.line([S(404 - wdt, yy), S(404 + wdt, yy)], fill=(40, 48, 106, 255), width=K // 2)
    d.polygon([S(328, top + 8), S(480, top + 8), S(404, 254)], fill=ROOF_SNOW + (255,))
    d.polygon([S(338, top + 2), S(470, top + 2), S(404, 270)], fill=(52, 62, 128, 255))
    for i in range(0, 15):
        cx = 336 + i * 9.6
        E(cx - 6, top - 4, cx + 6, top + 9, fill=ROOF_SNOW + (255,))
    for i in range(0, 14):
        cx = 342 + i * 9
        hh = 6 + (i * 7) % 7
        d.polygon([S(cx - 2, top + 8), S(cx + 2, top + 8), S(cx, top + 8 + hh)], fill=(225, 240, 255, 255))
    for wx in (356, 390):
        glow = (255, 226, 130, 255) if lit else (38, 48, 96, 255)
        E(wx - 3, 330, wx + 27, 348, fill=(250, 245, 235, 255))
        R(wx - 3, 339, wx + 27, 372, fill=(250, 245, 235, 255))
        E(wx, 333, wx + 24, 349, fill=glow)
        R(wx, 341, wx + 24, 369, fill=glow)
        if lit:
            R(wx + 4, 352, wx + 10, 369, fill=(255, 150, 90, 255)); E(wx + 4, 347, wx + 10, 354, fill=(255, 205, 160, 255))
        d.line([S(wx + 12, 333), S(wx + 12, 369)], fill=(250, 245, 235, 255), width=2 * K)
        d.line([S(wx, 352), S(wx + 24, 352)], fill=(250, 245, 235, 255), width=2 * K)
        R(wx - 5, 369, wx + 29, 374, fill=(240, 244, 255, 255))
    R(426, 340, 454, b, fill=(104, 62, 34, 255)); E(426, 330, 454, 350, fill=(104, 62, 34, 255))
    d.line([S(440, 336), S(440, b)], fill=(80, 46, 26, 255), width=K)
    E(431, 346, 449, 364, fill=(40, 140, 76, 255)); E(435, 350, 445, 360, fill=(104, 62, 34, 255))
    E(437, 360, 443, 366, fill=(230, 40, 50, 255))
    E(449, 372, 452, 375, fill=(255, 220, 90, 255) if lit else (150, 140, 100, 255))
    for (cx, w) in [(350, 22), (385, 18), (420, 16), (462, 20), (344, 10)]:
        E(cx - w, b - 7, cx + w, b + 9, fill=ROOF_SNOW + (255,))
    cols = [(255, 70, 70), (255, 210, 60), (80, 220, 110), (90, 150, 255), (255, 130, 200)]
    bulbs = layer(); bd = ImageDraw.Draw(bulbs)
    for i in range(0, 15):
        cx = 337 + i * 9.5
        cy = top + 11 + 3 * math.sin(i * 1.3)
        c = cols[i % 5] if lit else (120, 110, 120)
        box(bd, cx - 3, cy - 3, cx + 3, cy + 3, fill=c + (255,))
    out = Image.alpha_composite(base, lay)
    if lit:
        gl = layer(); gd = ImageDraw.Draw(gl)
        for wx in (356, 390):
            box(gd, wx - 22, 330, wx + 46, 400, fill=(255, 210, 110, 40 if DAY else 90))
        box(gd, 300, 380, 480, 440, fill=(255, 205, 110, 25 if DAY else 70))
        out = Image.alpha_composite(out, blur(gl, 12))
        out = Image.alpha_composite(out, blur(bulbs, 4))
    return Image.alpha_composite(out, bulbs)

def render(lit):
    random.seed(3)
    im = sky()
    if DAY:
        im = sun_and_clouds(im)
    else:
        im = aurora(im); im = stars(im); im = moon(im)
    im = hills(im)
    im = forest(im); im = snowfield(im)
    lay = layer(); d = ImageDraw.Draw(lay)
    tc1, tc2 = ((36, 134, 98), (38, 126, 96)) if DAY else ((24, 120, 90), (26, 112, 88))
    pine(d, 300, 392, 86, tc1); pine(d, 70, 384, 64, tc2)
    im = Image.alpha_composite(im, lay)
    im = candy_pole(im)
    im = workshop(im, lit)
    ll = layer(); ld = ImageDraw.Draw(ll)
    cols = [(255, 80, 80), (255, 215, 70), (90, 150, 255), (255, 140, 210)]
    for (cx, b, h) in [(300, 392, 86), (70, 384, 64)]:
        for k in range(14):
            t = random.random(); yy = b - h * 0.18 - t * h * 0.7
            ww = (1 - t) * h * 0.30
            xx = cx + random.uniform(-ww, ww)
            c = cols[k % 4] if lit else (110, 120, 120)
            box(ld, xx - 2, yy - 2, xx + 2, yy + 2, fill=c + (255,))
    if lit and not DAY:
        im = Image.alpha_composite(im, blur(ll, 3))
    im = Image.alpha_composite(im, ll)
    small = im.convert("RGB").resize((480, 480), Image.LANCZOS)
    a = np.asarray(small).astype(np.float32)
    a += np.random.default_rng(1).normal(0, 1.1, a.shape)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

if __name__ == "__main__":
    for day in (False, True):
        DAY = day
        for lit, name in ((False, "village_dark"), (True, "village_lit")):
            fn = name.replace("village_", "village_day_") if day else name
            render(lit).save("%s.jpg" % fn, quality=86, optimize=True)
            print(fn, "done")
