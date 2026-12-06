import random, math
from shapely.geometry import box, Point, LineString, MultiLineString, Polygon, MultiPolygon
from shapely.ops import unary_union
from parse import load
import re as _re
WORN=_re.search(r'WORN = """(.*?)"""', open('assets.py').read(), _re.S).group(1)

random.seed(7)
g = load('src/drawing2.svg')
W, H = 1095, 1572
M = 56                      # margin around the map for the frame
CW, CH = W + 2*M, H + 2*M
canvas = box(0, 0, W, H)

def U(key, buf=0):
    u = unary_union([p for _, ps in g[key] for p in ps])
    return u.buffer(buf, join_style=2) if buf else u

def _round(pts, closed, r=2.6, it=3):
    for _ in range(it):
        n = len(pts); out = []
        rng = range(n) if closed else range(n-1)
        if not closed: out.append(pts[0])
        for i in rng:
            (x1, y1), (x2, y2) = pts[i], pts[(i+1) % n]
            L = math.hypot(x2-x1, y2-y1)
            if L == 0: continue
            c = min(.25, r/L)
            out.append((x1+(x2-x1)*c, y1+(y2-y1)*c)); out.append((x2-(x2-x1)*c, y2-(y2-y1)*c))
        if not closed: out.append(pts[-1])
        pts = out
    return pts
def smooth(geom, tol=1.0):
    geom = geom.simplify(tol)
    gs = geom.geoms if hasattr(geom, 'geoms') else [geom]
    res = []
    for p in gs:
        if p.geom_type != 'Polygon' or p.area < 3: continue
        ext = _round(list(p.exterior.coords)[:-1], True)
        holes = [_round(list(r.coords)[:-1], True) for r in p.interiors]
        q = Polygon(ext, holes).buffer(0)
        if not q.is_empty: res.append(q)
    return unary_union(res) if res else Polygon()

sea = smooth(U('#0076C6'), .8)
land = canvas.difference(sea).buffer(0)
lakes = smooth(U('#2AACD4'), .6)
src_key = {'hitachi': '#C4A581', 'shimosa': '#998F83', 'kazusa': '#9E7A50'}
# --- districts that share exact borders: rasterize, fill gaps by nearest district, re-vectorize ---
import numpy as np, cv2
from scipy import ndimage
from PIL import Image as _Im, ImageDraw as _Dr
S = 4
lab = _Im.new('I', (W*S, H*S), 0); dr = _Dr.Draw(lab)
meta = []
def _paint(polys, prov_name):
    for p in polys:
        if p.area < 4: continue
        gs = p.geoms if hasattr(p, 'geoms') else [p]
        meta.append(prov_name)
        for q in gs:
            dr.polygon([(x*S, y*S) for x, y in q.exterior.coords], fill=len(meta))
for k, key in src_key.items():
    for _, polys in g[key]: _paint(polys, k)
for _, polys in g['#A3A3A3']: _paint(polys, 'outer')
L = np.array(lab, dtype=np.int32)
landmask = np.zeros_like(L, dtype=np.uint8)
lm = _Im.new('L', (W*S, H*S), 255); _Dr.Draw(lm).polygon([(x*S, y*S) for x, y in U('#0076C6').exterior.coords], fill=0)
landmask = np.array(lm) > 0
_, (iy, ix) = ndimage.distance_transform_edt(L == 0, return_indices=True)
L = L[iy, ix]; L[~landmask] = 0
districts = []; counters = {}
for idx, k in enumerate(meta, start=1):
    m = (L == idx).astype(np.uint8)
    if m.sum() < 16*S*S: continue
    cs, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    polys = []
    for ci, c in enumerate(cs):
        if hier[0][ci][3] != -1 or len(c) < 3: continue
        holes = [cs[j][:, 0, :] / S for j in range(len(cs)) if hier[0][j][3] == ci and len(cs[j]) >= 3]
        polys.append(Polygon(c[:, 0, :] / S + .125, [h + .125 for h in holes]).buffer(0))
    q = smooth(unary_union(polys), .5).intersection(land).buffer(0)
    if q.is_empty: continue
    counters[k] = counters.get(k, 0) + 1
    districts.append((f'{k}-{counters[k]:02d}', k, q))
prov = {k: unary_union([q for _, kk, q in districts if kk == k]) for k in src_key}
prov_all = unary_union(list(prov.values())).buffer(1.2, join_style=1).buffer(-.6, join_style=1).intersection(land)
outer = land.difference(prov_all).buffer(0)

def fmt(v): return ('%.1f' % v).rstrip('0').rstrip('.')
def ring_d(coords, close=True):
    pts = list(coords)
    s = 'M' + ' '.join('%s %s' % (fmt(x), fmt(y)) for x, y in pts[:1])
    s += 'L' + ' '.join('%s %s' % (fmt(x), fmt(y)) for x, y in pts[1:])
    return s + ('Z' if close else '')
def poly_d(geom):
    if geom.is_empty: return ''
    geoms = geom.geoms if hasattr(geom, 'geoms') else [geom]
    out = []
    for p in geoms:
        if p.geom_type != 'Polygon': continue
        out.append(ring_d(p.exterior.coords))
        for r in p.interiors: out.append(ring_d(r.coords))
    return ''.join(out)
def line_d(geom):
    geoms = geom.geoms if hasattr(geom, 'geoms') else [geom]
    out = []
    for l in geoms:
        if l.geom_type == 'LineString' and len(l.coords) > 1:
            out.append(ring_d(l.coords, close=False))
        elif l.geom_type == 'LinearRing':
            out.append(ring_d(l.coords))
    return ''.join(out)

# coastline = land boundary without the canvas edges
edge = canvas.exterior.buffer(1.5)
coast = land.boundary.difference(edge)
coast_d = line_d(coast)

# province outlines (outer borders, smoothed slightly)
def _fill_holes(gm, a=400):
    gs = gm.geoms if hasattr(gm, 'geoms') else [gm]
    return unary_union([Polygon(p.exterior, [r for r in p.interiors if Polygon(r).area > a]) for p in gs if p.geom_type == 'Polygon'])
prov_union = {k: _fill_holes(v.buffer(1.2, join_style=1).buffer(-1.2, join_style=1)).intersection(land) for k, v in prov.items()}
prov_border_d = {k: line_d(v.boundary.difference(edge)) for k, v in prov_union.items()}

COL = {
    'hitachi': ('#d9ab5c', '#8a5f22', '#b8873a'),   # fill, district line, edge shade
    'shimosa': ('#9eaa72', '#4f5a32', '#7c8a52'),
    'kazusa':  ('#d4866a', '#7a3a24', '#b06246'),
}
# ---------- decorations: trees & mountains ----------
def scatter(region, n, mind, avoid, edge_gap=12):
    region = region.buffer(0)
    pts = []
    minx, miny, maxx, maxy = region.bounds
    tries = 0
    while len(pts) < n and tries < 20000:
        tries += 1
        p = Point(random.uniform(minx, maxx), random.uniform(miny, maxy))
        if not region.contains(p): continue
        if region.boundary.distance(p) < edge_gap: continue
        if any(a.distance(p) < 14 for a in avoid): continue
        if any((p.x-q[0])**2 + (p.y-q[1])**2 < mind**2 for q in pts): continue
        pts.append((p.x, p.y))
    return pts

# areas kept clear for the cartouches
CART = {'hitachi': (738, 285), 'shimosa': (690, 820), 'kazusa': (520, 1215)}
cart_boxes = [box(x-70, y-110, x+120, y+130) for x, y in CART.values()]
avoid = [lakes] + cart_boxes
trees = {}
trees['hitachi'] = scatter(prov_union['hitachi'], 46, 34, avoid)
trees['shimosa'] = scatter(prov_union['shimosa'], 30, 34, avoid)
trees['kazusa'] = scatter(prov_union['kazusa'], 26, 34, avoid)
mount_zone_h = prov_union['hitachi'].intersection(box(0, 0, W, 260)).buffer(0)
mount_zone_k = prov_union['kazusa'].intersection(box(0, 1180, W, H)).buffer(0)
mountains = scatter(mount_zone_h, 9, 40, avoid + [Point(x, y) for x, y in trees['hitachi']], 16) + \
            scatter(mount_zone_k, 6, 40, avoid + [Point(x, y) for x, y in trees['kazusa']], 16)

def tree(x, y, s=1.0):
    s *= random.uniform(0.8, 1.15)
    k = lambda v: fmt(v)
    # small stacked conifer cluster, ink style
    out = []
    for dx, sc in ((0, 1.0), (-7*s, 0.75), (7*s, 0.8)) if random.random() < .6 else ((0, 1.0),):
        h = 16*s*sc; w = 6.5*s*sc
        cx = x + dx; by = y + (2*s if dx else 0)
        out.append(f'<path d="M{k(cx)} {k(by-h)}L{k(cx+w*.55)} {k(by-h*.55)}H{k(cx+w*.25)}L{k(cx+w)} {k(by-h*.12)}H{k(cx-w)}L{k(cx-w*.25)} {k(by-h*.55)}H{k(cx-w*.55)}Z"/>'
                   f'<path class="trunk" d="M{k(cx)} {k(by-h*.12)}V{k(by+2*s)}"/>')
    return ''.join(out)

def mountain(x, y):
    s = random.uniform(0.9, 1.3)
    k = fmt
    w, h = 22*s, 15*s
    d = f'M{k(x-w)} {k(y)}L{k(x-w*.2)} {k(y-h)}L{k(x+w*.15)} {k(y-h*.55)}L{k(x+w*.4)} {k(y-h*.8)}L{k(x+w)} {k(y)}'
    hatch = ''.join(f'M{k(x-w*.2+i*3.2*s)} {k(y-h+i*3*s+2)}l{k(-2.2*s)} {k(4*s)}' for i in range(1, 4))
    return f'<path class="mt-fill" d="{d}Z"/><path class="mt" d="{d}{hatch}"/>'

# ---------- ships & wave crests ----------
def ship(x, y, s=1.0, flip=False):
    tr = f'translate({fmt(x)} {fmt(y)}) scale({-s if flip else s} {s})'
    return (f'<g transform="{tr}" class="ship">'
            '<path class="hull" d="M-30 0Q-26 8-14 9H22Q31 7 34-3L26 0Z"/>'
            '<path d="M-2 0V-46M-20 0V-30"/>'
            '<path class="sail" d="M-1-44H20Q23-26 19-6H0Z"/>'
            '<path class="sail" d="M-19-28H-7Q-5-17-8-4H-19Z"/>'
            '<path d="M1-36H20M1-28H21M1-20H21M1-12H20"/>'
            '<path class="foam" d="M-40 10q6-4 12 0t12 0M24 11q6-4 12 0"/>'
            '</g>')
ships = [ship(985, 540, 1.0), ship(1020, 1350, 1.15, True), ship(150, 1450, 0.9), ship(1035, 860, 0.75)]

def crest(x, y, s=1):
    k = fmt
    return (f'<path class="crest" d="M{k(x-14*s)} {k(y)}q{k(6*s)} {k(-10*s)} {k(14*s)} {k(-10*s)}'
            f'q{k(-4*s)} {k(3*s)} 0 {k(6*s)}q{k(5*s)} {k(-2*s)} {k(8*s)} {k(1*s)}q{k(-4*s)} {k(1*s)} {k(-2*s)} {k(3*s)}"/>')
deep_sea = sea.difference(land.buffer(70)).intersection(box(8, 8, W-8, H-8))
crests = []
for p in scatter(deep_sea, 55, 58, [box(940, 330, 1095, 560), box(930, 1030, 1095, 1170), box(90, 1120, 230, 1290)], 10):
    crests.append(crest(*p, random.uniform(.8, 1.3)))

# ---------- labels ----------
def cartouche(x, y, kanji, roman, sub):
    n = len(kanji)
    bw, step = 58, 54
    bh = n*step + 18
    t = [f'<g transform="translate({x} {y})">',
         f'<rect x="{-bw/2+3}" y="{-bh/2+4}" width="{bw}" height="{bh}" fill="#3b2614" opacity=".35" filter="url(#soft)"/>',
         f'<rect x="{-bw/2}" y="{-bh/2}" width="{bw}" height="{bh}" fill="#f1e4c4" stroke="#6a2f1c" stroke-width="2.4"/>',
         f'<rect x="{-bw/2+5}" y="{-bh/2+5}" width="{bw-10}" height="{bh-10}" fill="none" stroke="#9b4a2e" stroke-width="1"/>']
    for i, ch in enumerate(kanji):
        cy = -bh/2 + 9 + step*i + step/2
        t.append(f'<text class="kj" x="0" y="{cy+15:.1f}">{ch}</text>')
    t.append(f'<text class="pv" x="0" y="{bh/2+30}">{roman}</text>')
    t.append(f'<text class="pvs" x="0" y="{bh/2+46}">{sub}</text>')
    t.append('</g>')
    return ''.join(t)

labels = [
    cartouche(*CART['hitachi'], '常陸国', 'HITACHI PROVINCE', 'Hitachi no Kuni'),
    cartouche(*CART['shimosa'], '下総国', 'SHIMŌSA PROVINCE', 'Shimōsa no Kuni'),
    cartouche(*CART['kazusa'], '上総国', 'KAZUSA PROVINCE', 'Kazusa no Kuni'),
]
def vsea(x, y, chars, en):
    t = ''.join(f'<text class="sk" x="{x}" y="{y + i*34}">{c}</text>' for i, c in enumerate(chars))
    return t + f'<text class="se" x="{x}" y="{y + len(chars)*34 + 4}">{en}</text>'
sea_labels = vsea(1010, 380, '鹿島灘', 'KASHIMA SEA') + vsea(1005, 1060, '東海', 'THE EASTERN SEA') + \
             vsea(160, 1170, '江戸ノ海', 'BAY OF EDO')
lake_lbl = '<text class="lk" x="700" y="628">霞ヶ浦</text>'

# ---------- assemble ----------

o = []
o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{CW}" height="{CH}" viewBox="0 0 {CW} {CH}">')
o.append(f'''<defs>
<style>
.kj{{font-family:"Noto Serif CJK JP","Hiragino Mincho ProN","Yu Mincho","MS Mincho",serif;font-weight:700;font-size:42px;fill:#2a170c;text-anchor:middle}}
.pv{{font-family:"Cormorant SC","Trajan Pro",Georgia,"Times New Roman",serif;font-size:17px;letter-spacing:2.5px;fill:#3a210f;text-anchor:middle;font-weight:700;paint-order:stroke;stroke:#f1e2bd;stroke-width:3px;stroke-opacity:.55}}
.pvs{{font-family:Georgia,"Times New Roman",serif;font-style:italic;font-size:12.5px;fill:#4a2c16;text-anchor:middle;paint-order:stroke;stroke:#f1e2bd;stroke-width:3px;stroke-opacity:.5}}
.sk{{font-family:"Noto Serif CJK JP","Hiragino Mincho ProN","Yu Mincho",serif;font-weight:700;font-size:30px;fill:#2f5566;text-anchor:middle;opacity:.9}}
.se{{font-family:Georgia,"Times New Roman",serif;font-size:10.5px;letter-spacing:2px;fill:#3d6070;text-anchor:middle;opacity:.85}}
.lk{{font-family:"Noto Serif CJK JP","Hiragino Mincho ProN",serif;font-size:13px;fill:#2f5566;text-anchor:middle}}
.trees path{{fill:#5f7148;stroke:#33402a;stroke-width:.7;stroke-linejoin:round}}
.trees path.trunk{{fill:none;stroke:#2b2014;stroke-width:1.2}}
.mt{{fill:none;stroke:#4a3018;stroke-width:.9;stroke-linejoin:round;stroke-linecap:round}}
.mt-fill{{fill:#000;opacity:.07}}
.crest{{fill:none;stroke:#4f7480;stroke-width:1.3;stroke-linecap:round;opacity:.55}}
.ship path{{fill:none;stroke:#2e2418;stroke-width:.95;stroke-linecap:round;stroke-linejoin:round}}
.ship .hull{{fill:#6b5a43}}
.ship .sail{{fill:#e9dcc0;fill-opacity:.85}}
.ship .foam{{stroke:#4f7480;opacity:.7}}
</style>
<linearGradient id="seaGrad" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{W}" y2="{H}">
 <stop offset="0" stop-color="#b6c8bd"/><stop offset="1" stop-color="#9db6ae"/>
</linearGradient>
<pattern id="waves" width="56" height="30" patternUnits="userSpaceOnUse">
 <g fill="none" stroke="#5b808a" stroke-width="1" stroke-linecap="round" opacity=".55">
  <path d="M4 14q7-7 14 0M8 14q3-3 6 0"/>
  <path d="M32 29q7-7 14 0M36 29q3-3 6 0"/>
 </g>
</pattern>
<filter id="grain" x="0" y="0" width="100%" height="100%">
 <feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="3"/>
 <feColorMatrix values="0 0 0 0 .28  0 0 0 0 .19  0 0 0 0 .09  .9 0 0 0 -.36"/>
</filter>
<filter id="stains" x="0" y="0" width="100%" height="100%">
 <feTurbulence type="fractalNoise" baseFrequency=".0032" numOctaves="5" seed="11"/>
 <feColorMatrix values="0 0 0 0 .33  0 0 0 0 .22  0 0 0 0 .1  2.6 0 0 0 -1.15"/>
 <feGaussianBlur stdDeviation="2"/>
</filter>
<filter id="mottle" x="0" y="0" width="100%" height="100%">
 <feTurbulence type="fractalNoise" baseFrequency=".012" numOctaves="4" seed="5"/>
 <feColorMatrix values="0 0 0 0 1  0 0 0 0 .97  0 0 0 0 .88  1.4 0 0 0 -.55"/>
</filter>
{WORN}
<filter id="soft"><feGaussianBlur stdDeviation="3"/></filter>
<filter id="shade" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="glow" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="14"/></filter>
<filter id="torn" x="-3%" y="-3%" width="106%" height="106%">
 <feTurbulence type="fractalNoise" baseFrequency=".09" numOctaves="3" seed="2" result="n"/>
 <feDisplacementMap in="SourceGraphic" in2="n" scale="9" xChannelSelector="R" yChannelSelector="G"/>
</filter>
<radialGradient id="vig" cx=".5" cy=".5" r=".72">
 <stop offset=".55" stop-color="#3b2610" stop-opacity="0"/><stop offset="1" stop-color="#3b2610" stop-opacity=".55"/>
</radialGradient>
<clipPath id="mapClip"><rect x="8" y="8" width="{W-16}" height="{H-16}"/></clipPath>
<clipPath id="seaClip"><path d="{poly_d(sea)}"/></clipPath>
<clipPath id="lakeClip"><path d="{poly_d(lakes)}"/></clipPath>
''')
for k in prov:
    o.append(f'<clipPath id="c-{k}"><path d="{poly_d(prov_union[k])}"/></clipPath>')
o.append('</defs>')

# background + frame
# transparent background (the website shows a wooden table behind it); soft shadow under the paper
o.append(f'<rect x="{M-12}" y="{M-8}" width="{W+30}" height="{H+30}" fill="#000" opacity=".7" filter="url(#glow)"/>')
o.append(f'<g filter="url(#torn)"><rect x="{M-16}" y="{M-16}" width="{W+32}" height="{H+32}" fill="#e9dcbc"/>'
         f'<rect x="{M-16}" y="{M-16}" width="{W+32}" height="{H+32}" fill="#000" filter="url(#grain)" opacity=".8"/></g>')

o.append(f'<g transform="translate({M} {M})"><g clip-path="url(#mapClip)">')
# land underlay (shows through as district lines)
o.append(f'<rect width="{W}" height="{H}" fill="#b89a68"/>')
# outer land = parchment
o.append(f'<path d="{poly_d(outer.buffer(0.01))}" fill="#dcc497"/>')
# provinces
for k in prov:
    fill, line, shadec = COL[k]
    dd = ''.join(poly_d(q) for _, kk, q in districts if kk == k)
    o.append(f'<g><path d="{poly_d(prov_union[k])}" fill="{fill}"/><path d="{dd}" fill="{fill}"/>')
    # soft darker inner edge
    o.append(f'<g clip-path="url(#c-{k})"><path d="{prov_border_d[k]}" fill="none" stroke="{shadec}" stroke-width="16" opacity=".55" filter="url(#shade)"/></g>')
    o.append(f'<path d="{dd}" fill="none" stroke="{line}" stroke-width="1.05" stroke-linejoin="round" opacity=".9"/>')
    o.append('</g>')
# sea
o.append(f'<path d="{poly_d(sea)}" fill="url(#seaGrad)"/>')
o.append(f'<g clip-path="url(#seaClip)">')
o.append(f'<rect width="{W}" height="{H}" fill="url(#waves)"/>')
rings = [(86, '#668a90', .45), (83, 'url(#seaGrad)', 1), (62, '#668a90', .5), (59, 'url(#seaGrad)', 1),
         (42, '#5f858c', .6), (39, 'url(#seaGrad)', 1), (26, '#5a8088', .7), (23, '#c0d0c5', 1),
         (12, '#cddbd0', 1)]
for w, c, op in rings:
    o.append(f'<path d="{coast_d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-opacity="{op}" stroke-linejoin="round" stroke-linecap="round"/>')
o.append(''.join(crests))
o.append('</g>')
# lakes
o.append(f'<path d="{poly_d(lakes)}" fill="#a8c0b6" stroke="#2e2014" stroke-width="1.6"/>')
o.append(f'<g clip-path="url(#lakeClip)"><path d="{line_d(lakes.boundary)}" fill="none" stroke="#5f858c" stroke-width="9" opacity=".55"/>'
         f'<path d="{line_d(lakes.boundary)}" fill="none" stroke="#a8c0b6" stroke-width="6.5"/>'
         f'<path d="{line_d(lakes.boundary)}" fill="none" stroke="#c6d6cc" stroke-width="3"/></g>')
# coastline and province borders
o.append(f'<path d="{coast_d}" fill="none" stroke="#2e2014" stroke-width="2.2" stroke-linejoin="round"/>')
for k in prov:
    o.append(f'<path d="{prov_border_d[k]}" fill="none" stroke="#3a2614" stroke-width="1.6" stroke-linejoin="round" opacity=".85"/>')

# decorations
o.append('<g filter="url(#worn)">' + ''.join(mountain(x, y) for x, y in mountains) + '</g>')
o.append('<g class="trees" filter="url(#worn)">' + ''.join(tree(x, y) for k in trees for x, y in trees[k]) + '</g>')
o.append('<g filter="url(#worn)">' + ''.join(ships) + '</g>')

# paper aging over everything
o.append(f'<rect width="{W}" height="{H}" fill="#000" filter="url(#stains)" opacity=".75"/>')
o.append(f'<rect width="{W}" height="{H}" fill="#000" filter="url(#mottle)" opacity=".25"/>')
o.append(f'<rect width="{W}" height="{H}" fill="#000" filter="url(#grain)" opacity=".55"/>')
# fold creases
for x1, y1, x2, y2 in ((W/2, 0, W/2, H), (0, H/3, W, H/3), (0, 2*H/3, W, 2*H/3)):
    o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#3b2610" stroke-width="1.2" opacity=".12"/>'
             f'<line x1="{x1+1.5}" y1="{y1+1.5 if y1==y2 else y1}" x2="{x2+1.5}" y2="{y2+1.5 if y1==y2 else y2}" stroke="#fff6dc" stroke-width="1.4" opacity=".18"/>')

# labels on top of aging so they stay crisp
LABELS_SVG = sea_labels + lake_lbl + ''.join(labels)
label_idx = len(o)
o.append(LABELS_SVG)
o.append(f'<rect width="{W}" height="{H}" fill="url(#vig)"/>')
o.append('</g>')
o.append(f'<rect x="8.5" y="8.5" width="{W-17}" height="{H-17}" fill="none" stroke="#3a2614" stroke-width="1.5" opacity=".7"/>')
o.append('</g></svg>')

open('edo-provinces-map.svg', 'w').write('\n'.join(o))
print('ok', len(''.join(o))//1024, 'KB')

import json, re
json.dump([{'id': i, 'province': k, 'd': poly_d(q)} for i, k, q in districts], open('districts.json', 'w'))
print('districts', len(districts))

# ---- extra outputs for the website: artwork without printed names + names as a separate layer ----
style = re.search(r'<style>.*?</style>', o[1], re.S).group(0)
nolab = list(o); nolab[label_idx] = ''
open('map-nolabels.svg', 'w').write('\n'.join(nolab))
open('labels.svg', 'w').write(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">'
    f'<defs>{style}<filter id="soft"><feGaussianBlur stdDeviation="3"/></filter></defs>{LABELS_SVG}</svg>')
print('wrote map-nolabels.svg, labels.svg')
