"""Paints the world-map screen background (day + night) for the Presto.
The card, ocean, continents and snowy ground are painted here; the live bits
(gifts, trail, sleigh, text cards, buttons) are drawn on top by main.py."""
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import numpy as np, random, math

K = 3
N = 480 * K
DAY = True

# Must match main.py: MX=20, MY=68, MW=440, MH=220 (480 px screen)
MX, MY, MW, MH = 20, 68, 440, 220

def proj(lon, lat):
    return (MX + (lon + 180) / 360 * MW, MY + (90 - lat) / 180 * MH)

def S(*v):
    return tuple(int(round(x * K)) for x in v)

def layer():
    return Image.new("RGBA", (N, N), (0, 0, 0, 0))

def lmask():
    return Image.new("L", (N, N), 0)

def blur(im, r):
    return im.filter(ImageFilter.GaussianBlur(r * K))

def smooth(pts, it=3):
    for _ in range(it):
        out = []
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            out.append((0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]))
            out.append((0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]))
        pts = out
    return pts

# palettes: land colours by region
LAND = {
    "na": ((70, 190, 105), (46, 142, 106)),
    "sa": ((255, 168, 64), (214, 128, 74)),
    "eu": ((255, 128, 170), (200, 98, 152)),
    "af": ((255, 210, 74), (210, 170, 64)),
    "ar": ((255, 170, 70), (214, 128, 74)),
    "au": ((160, 110, 230), (128, 88, 204)),
    "gr": ((242, 249, 255), (176, 194, 232)),
    "uk": ((235, 60, 70), (235, 90, 96)),
    "jp": ((255, 210, 74), (210, 170, 64)),
    "nz": ((70, 190, 105), (46, 142, 106)),
}
SHAPES = [
    ("na", [(-168,66),(-140,70),(-95,72),(-80,68),(-62,58),(-55,47),(-70,42),(-76,35),(-81,25),(-90,29),(-97,26),(-97,20),(-88,16),(-83,10),(-78,8),(-86,12),(-95,16),(-105,20),(-110,24),(-115,30),(-118,34),(-124,40),(-125,49),(-135,58),(-150,60),(-165,55)]),
    ("sa", [(-78,8),(-60,10),(-50,0),(-35,-7),(-40,-22),(-58,-38),(-65,-45),(-68,-55),(-75,-48),(-72,-30),(-81,-5)]),
    ("eu", [(-10,36),(-9,43),(-2,48),(5,52),(10,57),(20,60),(30,70),(60,70),(100,77),(140,72),(170,68),(180,65),(160,58),(140,52),(135,43),(122,38),(122,30),(110,20),(105,10),(100,2),(98,15),(92,22),(80,15),(73,20),(68,24),(57,25),(50,30),(35,36),(28,41),(24,38),(18,40),(12,44),(3,43)]),
    ("af", [(-17,21),(-6,36),(10,37),(32,31),(43,12),(51,12),(40,-5),(40,-15),(33,-26),(20,-35),(12,-18),(9,-1),(-8,4),(-17,14)]),
    ("ar", [(35,30),(48,30),(56,25),(59,22),(52,16),(43,13),(35,28)]),
    ("au", [(114,-22),(130,-12),(142,-11),(153,-26),(147,-38),(135,-35),(115,-34)]),
    ("gr", [(-55,60),(-20,70),(-20,82),(-60,82),(-72,78)]),
    ("uk", [(-6,49.5),(2,50.5),(1.5,54),(-1,59),(-7,58),(-5,53)]),
    ("jp", [(130,33),(135,35),(141,40),(142,43),(140,36)]),
    ("nz", [(172,-35),(178,-38),(174,-41),(167,-46),(171,-42)]),
]

def vgrad(stops, y0, y1):
    a = np.zeros((N, N, 3), dtype=np.float32)
    ys = np.linspace(0, 1, N)
    for c in range(3):
        a[:, :, c] = np.interp(ys, [s[0] for s in stops], [s[1][c] for s in stops])[:, None]
    return Image.fromarray(a.astype(np.uint8), "RGB").convert("RGBA")

def sky():
    if DAY:
        return vgrad([(0, (70, 150, 235)), (0.45, (130, 196, 249)), (0.62, (190, 225, 252)), (1, (228, 242, 254))], 0, 1)
    return vgrad([(0, (18, 14, 78)), (0.4, (44, 56, 150)), (0.62, (96, 96, 190)), (1, (176, 150, 214))], 0, 1)

def sky_deco(base):
    random.seed(4)
    if DAY:
        cl = layer(); cd = ImageDraw.Draw(cl)
        for (x, y, w) in [(30, 24, 0.7), (420, 20, 0.8), (400, 306, 0.6), (60, 322, 0.5)]:
            for dx, dy, r in [(-16, 3, 9), (-5, -3, 12), (8, -1, 13), (20, 3, 9), (0, 6, 10)]:
                cd.ellipse([S(x + dx * w - r * w, y + dy * w - r * w * .8)[0], S(x + dx * w - r * w, y + dy * w - r * w * .8)[1],
                            S(x + dx * w + r * w, y + dy * w + r * w * .8)[0], S(x + dx * w + r * w, y + dy * w + r * w * .8)[1]], fill=(255, 255, 255, 230))
        return Image.alpha_composite(base, blur(cl, 1.0))
    lay = layer(); d = ImageDraw.Draw(lay)
    for _ in range(170):
        x, y = random.uniform(0, 480), random.uniform(0, 300)
        r = random.choice([0.5, 0.7, 1.0, 1.3]) * K
        d.ellipse([x * K - r, y * K - r, x * K + r, y * K + r], fill=(255, 255, 240, random.randint(120, 255)))
    return Image.alpha_composite(Image.alpha_composite(base, blur(lay, 1.0)), lay)

def snowy_ground(base):
    random.seed(9)
    # rolling hills behind, brighter drifts in front, pines along the ridge
    def ridge(y0, amp, f, ph, col):
        lay = layer(); d = ImageDraw.Draw(lay)
        pts = [S(x, y0 + amp * math.sin(x / f + ph) + amp * 0.5 * math.sin(x / (f * 0.4) + ph * 1.6)) for x in range(-10, 495, 5)]
        d.polygon(pts + [S(490, 480), S(-10, 480)], fill=col + (255,))
        return lay
    far, near, front = (((176, 204, 240), (210, 228, 248), (247, 251, 255)) if DAY
                        else ((74, 88, 170), (110, 126, 198), (170, 186, 232)))
    base = Image.alpha_composite(base, ridge(306, 9, 60, 0.7, far))
    # pines on the far ridge (drawn before the nearer hill)
    pl = layer(); pd = ImageDraw.Draw(pl)
    pc = (36, 110, 96) if DAY else (20, 66, 90)
    for x in range(4, 480, 13):
        y = 310 + 9 * math.sin(x / 60 + 0.7) + 4.5 * math.sin(x / 24 + 1.1)
        h = random.uniform(16, 26)
        for t in range(3):
            w = h * (0.34 - t * 0.07)
            yb = y - t * h * 0.24
            pd.polygon([S(x - w, yb), S(x + w, yb), S(x, yb - h * 0.42)], fill=pc + (255,))
        pd.polygon([S(x - h * .07, y), S(x + h * .07, y), S(x + h * .07, y + 3), S(x - h * .07, y + 3)], fill=(70, 50, 44, 255))
    base = Image.alpha_composite(base, pl)
    base = Image.alpha_composite(base, ridge(322, 7, 80, 2.0, near))
    base = Image.alpha_composite(base, ridge(344, 6, 90, 4.0, front))
    sp = layer(); sd = ImageDraw.Draw(sp)
    for _ in range(90):
        x, y = random.uniform(0, 480), random.uniform(350, 478)
        r = random.choice([0.6, 0.8, 1.0]) * K
        sd.ellipse([x * K - r, y * K - r, x * K + r, y * K + r], fill=(255, 255, 255, 255) if DAY else (225, 232, 255, 255))
    return Image.alpha_composite(base, blur(sp, 0.6))

def rr(x0, y0, x1, y1, r):
    m = lmask()
    ImageDraw.Draw(m).rounded_rectangle([S(x0, y0)[0], S(x0, y0)[1], S(x1, y1)[0], S(x1, y1)[1]], radius=int(r * K), fill=255)
    return m

def card(base):
    # soft shadow, white frame, then ocean
    sh = lmask()
    ImageDraw.Draw(sh).rounded_rectangle([S(12, 64)[0], S(12, 64)[1], S(468, 300)[0], S(468, 300)[1]], radius=16 * K, fill=120)
    shl = Image.new("RGBA", (N, N), (20, 30, 100, 0)); shl.putalpha(blur(sh, 3))
    base = Image.alpha_composite(base, shl)
    frame = rr(12, 60, 468, 296, 16)
    base = Image.composite(Image.new("RGBA", (N, N), (255, 255, 255, 255)), base, frame)
    ocean_mask = rr(20, 68, 460, 288, 10)
    if DAY:
        oc = vgrad([(0, (64, 170, 246)), (0.5, (74, 184, 250)), (1, (50, 140, 232))], 0, 1)
    else:
        oc = vgrad([(0, (26, 58, 140)), (0.5, (32, 70, 156)), (1, (18, 40, 110))], 0, 1)
    base = Image.composite(oc, base, ocean_mask)
    return base, ocean_mask

def ocean_deco(base, om):
    lay = layer(); d = ImageDraw.Draw(lay)
    gc = (255, 255, 255, 38) if DAY else (140, 170, 255, 36)
    for lon in range(-150, 180, 30):
        x, _ = proj(lon, 0)
        d.line([S(x, MY), S(x, MY + MH)], fill=gc, width=K)
    for lat in range(-60, 90, 30):
        _, y = proj(0, lat)
        d.line([S(MX, y), S(MX + MW, y)], fill=gc, width=K)
    random.seed(21)
    wc = (255, 255, 255, 110) if DAY else (130, 170, 255, 80)
    for _ in range(70):
        x, y = random.uniform(MX + 6, MX + MW - 16), random.uniform(MY + 14, MY + MH - 14)
        w = random.uniform(5, 10)
        d.arc([S(x, y)[0], S(x, y)[1], S(x + w, y + 4)[0], S(x + w, y + 4)[1]], 200, 340, fill=wc, width=K)
    # polar ice
    ice = layer(); idr = ImageDraw.Draw(ice)
    top = [S(x, MY + 6 + 4 * math.sin(x / 14) + 3 * math.sin(x / 5.3)) for x in range(MX - 4, MX + MW + 8, 4)]
    idr.polygon(top + [S(MX + MW + 8, MY - 6), S(MX - 4, MY - 6)], fill=(246, 251, 255, 255) if DAY else (178, 196, 240, 255))
    bot = [S(x, MY + MH - 9 - 3 * math.sin(x / 11 + 1) - 2 * math.sin(x / 4.1)) for x in range(MX - 4, MX + MW + 8, 4)]
    idr.polygon(bot + [S(MX + MW + 8, MY + MH + 6), S(MX - 4, MY + MH + 6)], fill=(246, 251, 255, 255) if DAY else (178, 196, 240, 255))
    lay = Image.alpha_composite(lay, ice)
    a = ImageChops.multiply(lay.getchannel("A"), om)
    lay.putalpha(a)
    return Image.alpha_composite(base, lay)

def land(base, om):
    random.seed(33)
    foam = lmask(); fd = ImageDraw.Draw(foam)
    shadow = lmask(); sd = ImageDraw.Draw(shadow)
    fill = layer(); fl = ImageDraw.Draw(fill)
    masks = []
    for name, shp in SHAPES:
        pts = smooth([proj(lo, la) for lo, la in shp], 3 if name in ('na', 'sa', 'eu', 'af', 'au') else 1)
        sp = [S(*p) for p in pts]
        fd.polygon(sp, fill=255)
        sd.polygon([(x + 2 * K, y + 3 * K) for x, y in sp], fill=255)
        col = LAND[name][0] if DAY else LAND[name][1]
        fl.polygon(sp, fill=col + (255,))
        m = lmask(); ImageDraw.Draw(m).polygon(sp, fill=255); masks.append((name, m, pts))
    foam = foam.filter(ImageFilter.MaxFilter(3 * K * 2 + 1))
    foam = blur(foam, 0.6)
    # drop shadow, coastal foam, land
    shl = Image.new("RGBA", (N, N), (10, 30, 90, 0)); shl.putalpha(blur(shadow, 1.6).point(lambda v: int(v * 0.35)))
    fo = Image.new("RGBA", (N, N), ((235, 248, 255, 0) if DAY else (150, 185, 255, 0)))
    fo.putalpha(foam.point(lambda v: int(v * (0.85 if DAY else 0.45))))
    out = Image.alpha_composite(base, shl)
    out = Image.alpha_composite(out, fo)
    # soft highlight at the top of each land mass for a rounded, cartoon feel
    hi = layer()
    for name, m, pts in masks:
        up = ImageChops.offset(m, 0, 2 * K)
        edge = ImageChops.subtract(m, up)
        edge = blur(edge, 0.8)
        t = Image.new("RGBA", (N, N), (255, 255, 255, 0) if DAY else (200, 215, 255, 0))
        t.putalpha(edge.point(lambda v: int(v * (0.55 if DAY else 0.3))))
        hi = Image.alpha_composite(hi, t)
    out = Image.alpha_composite(out, fill)
    out = Image.alpha_composite(out, hi)
    # little pine trees on the bigger masses
    tl = layer(); td = ImageDraw.Draw(tl)
    tc = (24, 110, 70, 255) if DAY else (16, 56, 60, 255)
    for name, m, pts in masks:
        if name in ("gr", "au", "uk", "jp", "nz", "ar"):
            n = 6 if name == "au" else 0
        elif name == "af" or name == "sa":
            n = 12
        else:
            n = 22
        arr = np.asarray(m)
        tries = 0
        while n > 0 and tries < 1500:
            tries += 1
            x, y = random.uniform(MX, MX + MW), random.uniform(MY + 10, MY + MH - 10)
            if arr[int(y * K), int(x * K)] < 250:
                continue
            if (name == "af" or name == "sa") and random.random() < 0.3:
                continue
            h = random.uniform(5, 7.5)
            for t in range(2):
                w = h * (0.34 - t * 0.08)
                yb = y - t * h * 0.3
                td.polygon([S(x - w, yb), S(x + w, yb), S(x, yb - h * 0.55)], fill=tc)
            n -= 1
    out = Image.alpha_composite(out, tl)
    # clip land/foam to the ocean window
    return Image.composite(out, base, om)

def render(day):
    global DAY
    DAY = day
    im = sky()
    im = sky_deco(im)
    im = snowy_ground(im)
    im, om = card(im)
    im = ocean_deco(im, om)
    im = land(im, om)
    small = im.convert("RGB").resize((480, 480), Image.LANCZOS)
    a = np.asarray(small).astype(np.float32)
    a += np.random.default_rng(2).normal(0, 1.0, a.shape)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

if __name__ == "__main__":
    for day, name in ((True, "map_day"), (False, "map_night")):
        render(day).save("%s.jpg" % name, quality=86, optimize=True)
        print(name, "done")
