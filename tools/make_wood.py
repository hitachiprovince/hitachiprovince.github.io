# Generates a large, non-repeating, worn wooden table texture -> css/wood.jpg
# Uneven planks, irregular grain, scratches, dents, worn patches, cup rings, grime in the seams.
import sys, math
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFilter

rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 31)
W, H = 2560, 1600

def noise(sig, shape=(H, W)):
    n = ndimage.gaussian_filter(rng.standard_normal(shape), sigma=sig)
    return n / (np.abs(n).max() + 1e-9)

y = np.arange(H)[:, None].astype(float)
x = np.arange(W)[None, :].astype(float)
t = np.zeros((H, W))
seam = np.zeros((H, W), bool)
tone_r = np.zeros((H, W)); tone_g = np.zeros((H, W)); tone_b = np.zeros((H, W))

# --- planks of uneven width, each with its own grain, tone and staggered end joints
top = 0
while top < H:
    ph = int(rng.uniform(210, 420))
    bot = min(H, top + ph)
    yl = y[top:bot] - top
    hgt = bot - top
    warp = noise((rng.uniform(20, 40), rng.uniform(80, 200)), (hgt, W)) * rng.uniform(25, 60)
    warp += rng.uniform(-.04, .04) * x                      # grain runs slightly off-axis
    period = rng.uniform(10, 24)
    wob = noise((5, 40), (hgt, W)) * 2.5
    rings = np.sin(2 * np.pi * (yl + warp) / period + wob)
    rings = np.where(rings > 0, np.abs(rings) ** 3, -np.abs(rings) ** .7)
    # occasional knot
    for _ in range(rng.integers(0, 3)):
        kx, ky = rng.uniform(0, W), rng.uniform(.25, .75) * hgt
        r = np.hypot((x - kx) / 1.8, yl - ky)
        rad = rng.uniform(10, 22)
        knot = np.exp(-(r / rad) ** 2)
        rings = rings * (1 - knot) + np.sin(r / 2.2) * knot * .9 - knot * .6
    t[top:bot] = .52 + .10 * rings + rng.uniform(-.15, .13)
    tint = rng.uniform(-.09, .09)
    tone_r[top:bot] = tint; tone_g[top:bot] = tint * .6
    # seam between planks
    # seam between planks: uneven gap width along its length
    gap = 1.5 + 2.5 * np.clip(noise((1, 90), (1, W))[0] + .3, 0, 1)
    for xi in range(0, W):
        g = int(round(gap[xi]))
        seam[max(0, bot - g):bot, xi] = True
    # end joint: not every plank has one
    if rng.random() < .55:
        cx = int(rng.uniform(250, W - 250))
        seam[top:bot, cx:cx + int(rng.integers(2, 4))] = True
    top = bot

# --- fine fibres, pores, broad wear
fibres = ndimage.gaussian_filter(rng.standard_normal((H, W)), sigma=(.7, 45))
fibres /= np.abs(fibres).max()
pores = ndimage.gaussian_filter((rng.random((H, W)) > .985).astype(float), sigma=(.5, 6))
pores /= pores.max()
wear = noise((160, 240))                     # big lighter / darker areas (use, sun)
wear2 = np.clip(noise((60, 140)) - .2, 0, 1)  # rubbed-pale patches
t = t + .25 * fibres - .32 * pores + .22 * wear + .35 * wear2

# --- scratches, dents, rings drawn on a 2x canvas then softened
S = 2
sc = Image.new('L', (W * S, H * S), 128)
d = ImageDraw.Draw(sc)
def scratch(x0, y0, ang, L, light, wdt):
    pts, cx, cy = [], x0, y0
    for i in range(6):
        pts.append((cx, cy)); ang += rng.normal(0, .07)
        cx += math.cos(ang) * L / 5; cy += math.sin(ang) * L / 5
    d.line(pts, fill=int(128 + rng.uniform(25, 75)) if light else int(128 - rng.uniform(25, 65)), width=wdt)
for _ in range(700):                          # loose scratches, mostly along the grain
    scratch(rng.uniform(0, W*S), rng.uniform(0, H*S),
            rng.normal(0, .2) if rng.random() < .7 else rng.uniform(0, math.pi),
            rng.uniform(20, 420) * S, rng.random() < .55, int(rng.choice([1, 1, 1, 2, 3])))
for _ in range(9):                            # clusters of knife / tool marks
    cx, cy = rng.uniform(0, W*S), rng.uniform(0, H*S)
    base = rng.uniform(0, math.pi)
    for _ in range(int(rng.integers(15, 45))):
        scratch(cx + rng.normal(0, 70*S), cy + rng.normal(0, 45*S), base + rng.normal(0, .5),
                rng.uniform(15, 110) * S, rng.random() < .5, int(rng.choice([1, 2, 2, 3])))
for _ in range(70):                           # ragged gouges and dents
    cx, cy = rng.uniform(0, W*S), rng.uniform(0, H*S)
    n = int(rng.integers(5, 9)); rr = rng.uniform(1.5, 7) * S; stretch = rng.uniform(1, 3.5)
    a0 = rng.uniform(0, math.pi)
    poly = []
    for k in range(n):
        a = 2*math.pi*k/n; r = rr * rng.uniform(.5, 1.3)
        px, py = math.cos(a)*r*stretch, math.sin(a)*r
        poly.append((cx + px*math.cos(a0) - py*math.sin(a0), cy + px*math.sin(a0) + py*math.cos(a0)))
    d.polygon(poly, fill=int(128 - rng.uniform(25, 60)))
for _ in range(5):                            # old cup / water rings
    cx, cy = rng.uniform(0, W * S), rng.uniform(0, H * S)
    rr = rng.uniform(55, 95) * S
    for k in range(3):
        rk = rr + rng.uniform(-6, 6) * S
        d.arc([cx - rk, cy - rk, cx + rk, cy + rk], rng.uniform(0, 360), rng.uniform(200, 560),
              fill=int(128 - rng.uniform(12, 30)), width=int(rng.uniform(2, 6) * S))
sc = sc.filter(ImageFilter.GaussianBlur(1.1)).resize((W, H), Image.LANCZOS)
marks = (np.asarray(sc, float) - 128) / 128
t = t + .55 * marks

# grime in seams + worn (lighter) plank edges
seam_soft = ndimage.gaussian_filter(seam.astype(float), 1.2)
t = t - .9 * seam_soft
edge = ndimage.gaussian_filter(np.roll(seam, 3, axis=0).astype(float), 1.5)
t = t + .12 * edge

# dark grime blotches
grime = np.clip(noise((40, 60)) - .3, 0, 1)
stains = np.clip(noise((90, 90)) - .45, 0, 1)
t = t - .55 * grime - .5 * stains

t = np.clip(t, 0, 1)
dark, light = np.array([28, 16, 9], float), np.array([118, 76, 44], float)
img = dark + (light - dark) * t[..., None]
img[..., 0] += tone_r * 60; img[..., 1] += tone_g * 60
img = np.clip(img, 0, 255).astype(np.uint8)
Image.fromarray(img).save(sys.argv[1], quality=84, optimize=True, progressive=True)
print('wrote', sys.argv[1])
