"""Paints the Nice List certificate (480x480). The child's name is NOT painted:
main.py writes it live on the line at y=270 (its bottom edge sits at y=266)."""
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np, math, random

K = 3
N = 480 * K
CREAM = (252, 242, 214)
GOLD = (214, 160, 40)
GOLD_D = (160, 112, 24)
RED = (200, 36, 52)
GREEN = (30, 120, 70)
NAVY = (38, 44, 120)
INK = (70, 40, 40)

def S(*v):
    return tuple(int(round(x * K)) for x in v)

def font(path, size, var=None):
    f = ImageFont.truetype(path, int(size * K))
    if var:
        try:
            f.set_variation_by_name(var)
        except Exception:
            pass
    return f

SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
ITALIC = "/usr/share/fonts/truetype/google-fonts/Lora-Italic-Variable.ttf"

def ctext(d, y, s, f, fill, spacing=0):
    if spacing:
        w = sum(d.textlength(c, font=f) for c in s) + spacing * K * (len(s) - 1)
        x = (N - w) / 2
        for c in s:
            d.text((x, y * K), c, font=f, fill=fill)
            x += d.textlength(c, font=f) + spacing * K
        return
    w = d.textlength(s, font=f)
    d.text(((N - w) / 2, y * K), s, font=f, fill=fill)

def star(d, cx, cy, r, fill, pts=5, inner=0.45):
    p = []
    for i in range(pts * 2):
        a = -math.pi / 2 + i * math.pi / pts
        rr = r if i % 2 == 0 else r * inner
        p.append((cx * K + math.cos(a) * rr * K, cy * K + math.sin(a) * rr * K))
    d.polygon(p, fill=fill)

def holly(d, cx, cy, ang):
    for da in (-0.9, 0.9):
        a = ang + da
        pts = []
        for t in range(0, 21):
            u = t / 20
            r = math.sin(u * math.pi) * 8
            along = u * 26
            px = cx + math.cos(a) * along - math.sin(a) * r * (1 if t < 11 else -1) * 0
            py = cy + math.sin(a) * along
            pts.append((px, py))
        # leaf as an ellipse polygon
        L = []
        for t in range(0, 24):
            th = t / 24 * 2 * math.pi
            ex, ey = 13 * math.cos(th), 5 * math.sin(th)
            L.append((cx + math.cos(a) * (13 + ex) - math.sin(a) * ey,
                      cy + math.sin(a) * (13 + ex) + math.cos(a) * ey))
        d.polygon([(x * K, y * K) for x, y in L], fill=GREEN, outline=(18, 80, 46))
    for dx, dy in ((0, 0), (5, 3), (-4, 4)):
        d.ellipse([S(cx + dx - 4.5, cy + dy - 4.5)[0], S(cx + dx - 4.5, cy + dy - 4.5)[1],
                   S(cx + dx + 4.5, cy + dy + 4.5)[0], S(cx + dx + 4.5, cy + dy + 4.5)[1]], fill=RED, outline=(140, 20, 34))
        d.ellipse([S(cx + dx - 2.2, cy + dy - 2.8)[0], S(cx + dx - 2.2, cy + dy - 2.8)[1],
                   S(cx + dx - 0.6, cy + dy - 1.4)[0], S(cx + dx - 0.6, cy + dy - 1.4)[1]], fill=(255, 200, 200))

def render():
    random.seed(7)
    # parchment with soft vignette and speckle
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    d2 = ((xx - N / 2) ** 2 + (yy - N / 2) ** 2) / ((N / 2) ** 2 * 2)
    a = np.zeros((N, N, 3), dtype=np.float32)
    for c in range(3):
        a[:, :, c] = CREAM[c] - d2 * (24 if c == 0 else 38 if c == 1 else 62)
    a += np.random.default_rng(3).normal(0, 2.0, a.shape)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(im)

    # snowflake-ish dots
    for _ in range(40):
        x, y = random.uniform(30, 450), random.uniform(30, 450)
        r = random.uniform(0.8, 1.6) * K
        d.ellipse([x * K - r, y * K - r, x * K + r, y * K + r], fill=(235, 224, 190))

    # borders: candy-stripe band, then gold lines
    d.rectangle([S(8, 8)[0], S(8, 8)[1], S(472, 472)[0], S(472, 472)[1]], outline=GOLD_D, width=3 * K)
    band = Image.new("RGB", (N, N), CREAM)
    bd = ImageDraw.Draw(band)
    bd.rectangle([S(14, 14)[0], S(14, 14)[1], S(466, 466)[0], S(466, 466)[1]], fill=(255, 255, 255))
    bd.rectangle([S(26, 26)[0], S(26, 26)[1], S(454, 454)[0], S(454, 454)[1]], fill=0)
    stripes = Image.new("RGB", (N, N), (255, 255, 255))
    sd = ImageDraw.Draw(stripes)
    step = 14
    for i in range(-40, 80):
        x = i * step * K
        sd.polygon([(x, 0), (x + step * K * 0.5, 0), (x + step * K * 0.5 + N, N), (x + N, N)], fill=RED)
    mask = Image.new("L", (N, N), 0)
    md = ImageDraw.Draw(mask)
    md.rectangle([S(14, 14)[0], S(14, 14)[1], S(466, 466)[0], S(466, 466)[1]], fill=255)
    md.rectangle([S(26, 26)[0], S(26, 26)[1], S(454, 454)[0], S(454, 454)[1]], fill=0)
    im.paste(stripes, (0, 0), mask)
    d = ImageDraw.Draw(im)
    d.rectangle([S(14, 14)[0], S(14, 14)[1], S(466, 466)[0], S(466, 466)[1]], outline=GOLD_D, width=2 * K)
    d.rectangle([S(26, 26)[0], S(26, 26)[1], S(454, 454)[0], S(454, 454)[1]], outline=GOLD, width=2 * K)
    d.rectangle([S(32, 32)[0], S(32, 32)[1], S(448, 448)[0], S(448, 448)[1]], outline=GOLD, width=1 * K)

    # holly in the corners
    for (cx, cy, ang) in [(48, 48, math.pi / 4), (432, 48, 3 * math.pi / 4), (48, 432, -math.pi / 4), (432, 432, -3 * math.pi / 4)]:
        holly(d, cx, cy, ang)

    # title
    star(d, 240, 62, 11, GOLD)
    star(d, 205, 70, 6, GOLD)
    star(d, 275, 70, 6, GOLD)
    ctext(d, 76, "NICE LIST", font(SERIF_B, 46), RED)
    ctext(d, 132, "C E R T I F I C A T E", font(SERIF_B, 17), NAVY)
    d.line([S(120, 164), S(360, 164)], fill=GOLD, width=2 * K)
    star(d, 240, 164, 5, GOLD)

    f_it = font(ITALIC, 25, "Italic")
    f_it_s = font(ITALIC, 20, "Italic")
    ctext(d, 176, "This is to certify that", f_it, INK)

    # blank line for the name (drawn live by main.py)
    d.line([S(70, 271), S(410, 271)], fill=GOLD_D, width=2 * K)
    star(d, 62, 271, 3.5, GOLD)
    star(d, 418, 271, 3.5, GOLD)

    ctext(d, 288, "is officially on Santa's Nice List", f_it, INK)
    ctext(d, 320, "this Christmas. Santa is so proud of you!", f_it_s, RED)

    # signature
    ctext_x = 70
    d.text((ctext_x * K, 372 * K), "Santa Claus", font=font(ITALIC, 40, "Italic"), fill=(120, 20, 36))
    d.line([S(66, 420), S(236, 420)], fill=INK, width=K)
    d.text((88 * K, 424 * K), "North Pole  -  Christmas Eve", font=font(ITALIC, 14, "Italic"), fill=INK)

    # wax seal with ribbon
    cx, cy = 360, 392
    for sgn in (-1, 1):
        d.polygon([S(cx + sgn * 6, cy + 10), S(cx + sgn * 24, cy + 46), S(cx + sgn * 14, cy + 42), S(cx + sgn * 6, cy + 50), S(cx, cy + 14)],
                  fill=(160, 24, 40))
    d.ellipse([S(cx - 36, cy - 36)[0], S(cx - 36, cy - 36)[1], S(cx + 36, cy + 36)[0], S(cx + 36, cy + 36)[1]], fill=(160, 24, 40))
    d.ellipse([S(cx - 31, cy - 31)[0], S(cx - 31, cy - 31)[1], S(cx + 31, cy + 31)[0], S(cx + 31, cy + 31)[1]], fill=(204, 40, 58))
    d.ellipse([S(cx - 31, cy - 31)[0], S(cx - 31, cy - 31)[1], S(cx + 31, cy + 31)[0], S(cx + 31, cy + 31)[1]], outline=(236, 120, 130), width=K)
    star(d, cx, cy - 1, 21, (255, 222, 120), inner=0.42)
    star(d, cx, cy - 1, 12, (204, 40, 58), inner=0.42)

    out = im.resize((480, 480), Image.LANCZOS)
    return out

if __name__ == "__main__":
    render().save("certificate.jpg", quality=88, optimize=True)
    print("certificate done")
