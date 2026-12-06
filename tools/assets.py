import os, shutil, zipfile

INK = '#2e2418'; CREAM = '#e4d6b4'; ROOF = '#5e5d58'; ROOF_B = '#6b5a43'; TILE = '#5f6766'
THATCH = '#b39d72'; STONE = '#a69c88'; VERM = '#a65a3e'; PINE = '#5f7148'; PINE_D = '#33402a'
LEAF = '#7d8a5a'; SEA = '#5d7b80'; SNOW = '#ebe3cf'; WOOD = '#bba27a'; EARTH = '#bfa87e'

WORN = """<filter id="worn" x="-15%" y="-15%" width="130%" height="130%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency=".55" numOctaves="2" seed="4" result="jit"/>
<feDisplacementMap in="SourceGraphic" in2="jit" scale=".9" xChannelSelector="R" yChannelSelector="G" result="d"/>
<feColorMatrix in="d" type="saturate" values=".6" result="s"/>
<feColorMatrix in="s" values=".8 0 0 0 .16  0 .8 0 0 .13  0 0 .8 0 .08  0 0 0 1 0" result="t"/>
<feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="3" seed="9" result="g"/>
<feColorMatrix in="g" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.5 0 0 0 .3" result="gm"/>
<feTurbulence type="fractalNoise" baseFrequency=".09" numOctaves="2" seed="21" result="b"/>
<feColorMatrix in="b" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.4 0 0 0 .25" result="bm"/>
<feComposite in="t" in2="gm" operator="in" result="t2"/>
<feComposite in="t2" in2="bm" operator="in"/>
</filter>"""

def f(v): return ('%.2f' % v).rstrip('0').rstrip('.')
def P(d, fill='none', sw=1.2, stroke=INK, extra=''):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{f(sw*.68)}" stroke-linejoin="round" stroke-linecap="round"{extra}/>'
def R(x, y, w, h, fill=CREAM, sw=1.0, stroke=INK):
    return P(f'M{f(x)} {f(y)}h{f(w)}v{f(h)}h{f(-w)}Z', fill, sw, stroke)

# ---------------- building blocks ----------------
def roof(cx, y, w, h, fill=ROOF, lift=2.2):
    l, r = cx - w/2, cx + w/2
    d = (f'M{f(l)} {f(y-lift)}Q{f(l+w*.06)} {f(y)} {f(l+w*.15)} {f(y)}H{f(r-w*.15)}'
         f'Q{f(r-w*.06)} {f(y)} {f(r)} {f(y-lift)}Q{f(cx+w*.36)} {f(y-h*.45)} {f(cx+w*.3)} {f(y-h)}'
         f'H{f(cx-w*.3)}Q{f(cx-w*.36)} {f(y-h*.45)} {f(l)} {f(y-lift)}Z')
    return P(d, fill, 1.2) + P(f'M{f(cx-w*.3)} {f(y-h)}H{f(cx+w*.3)}', 'none', 1.8)

def pine(x, y, s=1.0):
    h, w = 16*s, 6.5*s
    d = (f'M{f(x)} {f(y-h)}L{f(x+w*.55)} {f(y-h*.55)}H{f(x+w*.25)}L{f(x+w)} {f(y-h*.12)}'
         f'H{f(x-w)}L{f(x-w*.25)} {f(y-h*.55)}H{f(x-w*.55)}Z')
    return P(d, PINE, 1, PINE_D) + P(f'M{f(x)} {f(y-h*.12)}V{f(y+2*s)}', 'none', 1.2, '#2b2014')

def mountain(x, y, s=1.0):
    w, h = 22*s, 15*s
    d = f'M{f(x-w)} {f(y)}L{f(x-w*.2)} {f(y-h)}L{f(x+w*.15)} {f(y-h*.55)}L{f(x+w*.4)} {f(y-h*.8)}L{f(x+w)} {f(y)}'
    hatch = ''.join(f'M{f(x-w*.2+i*3.2*s)} {f(y-h+i*3*s+2)}l{f(-2.2*s)} {f(4*s)}' for i in range(1, 4))
    return P(d + 'Z', '#00000012', 0, 'none') + P(d + hatch, 'none', 1.3, '#4a3018')

def house(cx, by, w=12, h=6, rh=5, rc=ROOF_B):
    return (R(cx-w/2, by-h, w, h) +
            P(f'M{f(cx-w/2-1.8)} {f(by-h+.6)}L{f(cx-w/2+2)} {f(by-h-rh)}H{f(cx+w/2-2)}L{f(cx+w/2+1.8)} {f(by-h+.6)}Z', rc, 1.1) +
            P(f'M{f(cx-1.2)} {f(by)}v{f(-h*.6)}h2.4v{f(h*.6)}', '#6a5238', .8))

def minka(cx, by, s=1.0):
    k = lambda v: f(v*s)
    out = R(cx-5*s, by-4*s, 10*s, 4*s, WOOD)
    out += P(f'M{f(cx-7*s)} {f(by-3.5*s)}L{f(cx-2.5*s)} {f(by-13*s)}H{f(cx+2.5*s)}L{f(cx+7*s)} {f(by-3.5*s)}Z', THATCH, 1.1)
    out += P(''.join(f'M{f(cx+i*s)} {f(by-4.5*s)}L{f(cx+i*.55*s)} {f(by-11.5*s)}' for i in (-4, -1.5, 1, 3.5)), 'none', .6, '#7a5f34')
    out += R(cx-3*s, by-14*s, 6*s, 1.6*s, '#5a4428', .8)
    return out

def torii(cx, by, s=1.0):
    def p(x, y): return f'{f(cx+x*s)} {f(by+y*s)}'
    out = P(f'M{p(-8,0)}L{p(-6.8,-16)}L{p(-5.2,-16)}L{p(-6,0)}Z', VERM, 1)
    out += P(f'M{p(8,0)}L{p(6.8,-16)}L{p(5.2,-16)}L{p(6,0)}Z', VERM, 1)
    out += R(cx-9.5*s, by-12.5*s, 19*s, 1.8*s, VERM, 1)
    out += R(cx-10*s, by-17.6*s, 20*s, 1.8*s, VERM, 1)
    out += P(f'M{p(-11.5,-17.3)}Q{p(0,-16)} {p(11.5,-17.3)}L{p(12,-20)}Q{p(0,-18.2)} {p(-12,-20)}Z', '#2e2620', 1)
    return out

def ship(x=0, y=0, s=1.0, flip=False):
    tr = f'translate({f(x)} {f(y)}) scale({f(-s if flip else s)} {f(s)})'
    return (f'<g transform="{tr}">'
            + P('M-30 0Q-26 8-14 9H22Q31 7 34-3L26 0Z', '#5b4630', 1.4)
            + P('M-2 0V-46M-20 0V-30', 'none', 1.4)
            + P('M-1-44H20Q23-26 19-6H0Z', '#e9dcc0', 1.4)
            + P('M-19-28H-7Q-5-17-8-4H-19Z', '#e9dcc0', 1.4)
            + P('M1-36H20M1-28H21M1-20H21M1-12H20', 'none', 1.1)
            + P('M-40 10q6-4 12 0t12 0M24 11q6-4 12 0', 'none', 1.3, SEA)
            + '</g>')

def crest(x=0, y=0, s=1.0):
    return P(f'M{f(x-14*s)} {f(y)}q{f(6*s)} {f(-10*s)} {f(14*s)} {f(-10*s)}q{f(-4*s)} {f(3*s)} 0 {f(6*s)}'
             f'q{f(5*s)} {f(-2*s)} {f(8*s)} {f(1*s)}q{f(-4*s)} {f(1*s)} {f(-2*s)} {f(3*s)}', 'none', 1.4, SEA)

# ---------------- assets: name -> (category, viewBox, content) ----------------
A = {}
def add(cat, name, vb, content): A[name] = (cat, vb, f'<g filter="url(#worn)">{content}</g>')

# NATURE
add('nature', 'pine-tree', (-8, -18, 16, 22), pine(0, 0))
add('nature', 'pine-cluster', (-15, -18, 30, 23), pine(-7, 2, .75) + pine(7, 2, .8) + pine(0, 0))
canopy = [(0, -12, 6), (-5, -9, 4.5), (5, -9, 4.8), (-2.5, -16, 4.2), (3, -15.5, 4)]
add('nature', 'leafy-tree', (-11, -22, 22, 25),
    P('M0 0V-8M0-4l-3-3M0-5l2.5-2.5', 'none', 1.4, '#2b2014') +
    ''.join(f'<circle cx="{a}" cy="{b}" r="{c}" fill="{LEAF}" stroke="{PINE_D}" stroke-width="1.5"/>' for a, b, c in canopy) +
    ''.join(f'<circle cx="{a}" cy="{b}" r="{c}" fill="{LEAF}"/>' for a, b, c in canopy) +
    P('M-3-13q2-2 4 0M2-10q2-2 4 0M-5-8q2-2 3 0', 'none', .7, PINE_D))
bamboo = ''
for x, h in ((-5, 22), (0, 26), (5, 20)):
    bamboo += P(f'M{x} 0Q{x+1} {-h/2} {x+.5} {-h}', 'none', 1.5, '#4f6a33')
    bamboo += ''.join(P(f'M{x-1.2} {-n}h2.6', 'none', .8, PINE_D) for n in range(5, h, 5))
    for dx, dy, a in ((-4, -h+2, -1), (4, -h+4, 1), (-3.5, -h+8, -1), (3.5, -h+11, 1)):
        bamboo += P(f'M{x+.5} {dy}q{dx*.6} -1.5 {dx} {1.5}q{-dx*.5} 0 {-dx} {-1.5}Z', PINE, .7, PINE_D)
add('nature', 'bamboo-grove', (-11, -29, 22, 31), bamboo)
add('nature', 'mountain', (-24, -18, 48, 20), mountain(0, 0))
add('nature', 'mountain-range', (-48, -27, 96, 29), mountain(-22, 0, 1.1) + mountain(22, 0, 1.15) + mountain(0, 0, 1.6))
add('nature', 'sacred-peak', (-32, -31, 64, 34),
    P('M-30 0L-8-26Q-4-28 0-27Q4-28 8-26L30 0Z', '#9a9384', 1.3) +
    P('M-8-26Q-4-28 0-27Q4-28 8-26L12.2-21L8.5-22.5L5.5-19L2-22.5L-2-19L-5.5-22.5L-9-19.5L-13-20Z', SNOW, 1.1) +
    P('M14-16l-3 5M18-11l-3 5M22-6l-3 5M9-12l-2 4M13-6l-2 4', 'none', .9, '#4a3018'))
add('nature', 'hills', (-20, -12, 40, 14),
    P('M-18 0Q-10-10-2 0M-6 0Q4-12 16 0', EARTH + '80', 1.2, '#4a3018') +
    P('M-8-3l-2 3M-5-5l-2 4M6-4l-2 4M10-6l-2 5M13-3l-1.5 3', 'none', .8, '#4a3018'))
paddies = ''
for r in range(2):
    for c in range(3):
        x0 = -18 + c*12 + r*3; y0 = -r*5
        paddies += P(f'M{x0} {y0}h11l3-4.5h-11Z', '#b9c27e', 1)
        paddies += P(f'M{x0+2} {y0-1.5}h9M{x0+3} {y0-3}h8', 'none', .5, '#6d7a3c')
add('nature', 'rice-paddies', (-20, -11, 42, 13), paddies)
marsh = P('M-13 0h7M-3 1h8M7 0h6', 'none', 1, SEA)
for x in (-9, -1, 7):
    marsh += P(f'M{x} 0L{x-2.5} -7M{x} 0L{x} -9M{x} 0L{x+2.5} -6.5', 'none', .9, '#4f6a33')
    marsh += P(f'M{x-.6} -9.5h1.2v-2.5h-1.2Z', '#6a4e2c', .5, '#3a2614')
add('nature', 'marsh-reeds', (-15, -13, 30, 15), marsh)

# WATER
add('water', 'ship-junk', (-42, -48, 80, 61), ship())
add('water', 'fishing-boat', (-18, -20, 36, 25),
    P('M-14 0Q-12 4-6 4.5H8Q14 4 16-1.5L11 0Z', '#5b4630', 1.2) +
    P('M0 0V-17M0-16L-8-3', 'none', 1.1) + P('M.5-15Q8-9 3-2H.5Z', '#e9dcc0', 1) +
    P('M-6-1.5v-4.5', 'none', 1.6) + '<circle cx="-6" cy="-7" r="1.4" fill="#2a2219"/>' +
    P('M-17 6q4-3 8 0M10 6q4-3 8 0', 'none', 1.1, SEA))
add('water', 'wave-crest', (-16, -12, 30, 14), crest())
add('water', 'ripple', (-12, -5, 24, 8), P('M-10 0q5-4 10 0t10 0M-5 2.5q2.5-2 5 0t5 0', 'none', 1, SEA))

# SETTLEMENTS
castle = (P('M-26 0L26 0Q22-6 20-12H-20Q-22-6-26 0Z', STONE, 1.3) +
          P('M-23-4H23M-21.5-8H21.5M-14 0v-4M-4 0v-4M6 0v-4M16 0v-4M-18-4v-4M-9-4v-4M1-4v-4M11-4v-4M-12-8v-4M-2-8v-4M8-8v-4', 'none', .6, '#5e5444') +
          R(-17, -21, 34, 9) + ''.join(R(x, -18.5, 2.6, 3, '#3a3a3a', .5) for x in (-11, -6, 3.4, 8.4)) +
          roof(0, -20, 42, 6) + P('M-6-21L0-27L6-21Z', ROOF, 1) +
          R(-13, -32, 26, 8) + ''.join(R(x, -29.5, 2.6, 3, '#3a3a3a', .5) for x in (-7, -1.3, 4.4)) +
          roof(0, -31, 34, 5.5) +
          R(-9, -43, 18, 7) + R(-1.3, -41, 2.6, 3, '#3a3a3a', .5) +
          roof(0, -42, 26, 7) +
          P('M-7.8-49q-1.5-3 .5-4M7.8-49q1.5-3-.5-4', 'none', 1.3, '#a38734'))
add('settlements', 'castle', (-30, -56, 60, 60), castle)
add('settlements', 'hill-fort', (-26, -34, 52, 37),
    P('M-24 0Q-12-14 0-15Q12-14 24 0Z', EARTH, 1.2) +
    P('M-16-4l-2 3M-10-8l-2 4M10-8l2 4M16-4l2 3', 'none', .7, '#4a3018') +
    P(''.join(f'M{x} {-13.5 + abs(x)*.06}v-5' for x in range(-12, 13, 2)), 'none', 1, '#4a3018') +
    P('M-12-17.5H12', 'none', .9, '#4a3018') +
    R(-5, -26, 10, 8) + R(-1.2, -24, 2.4, 3, '#3a3a3a', .5) + roof(0, -25, 16, 6))
town = (house(-14, -10, 11, 5, 4, ROOF) + house(-2, -11, 12, 6, 5, ROOF) + house(11, -10, 11, 5, 4, ROOF) +
        house(-20, 0, 11, 6, 4.5) + house(-7, 0, 12, 6, 5) + house(6, 0, 12, 6, 5) + house(19, 0, 11, 6, 4.5))
add('settlements', 'town', (-28, -23, 56, 26), town)
add('settlements', 'village', (-22, -22, 44, 26),
    minka(3, -5, .9) + minka(-10, 0) + minka(12, 1, .85) + pine(-20, 2, .7))
add('settlements', 'torii-gate', (-13, -22, 26, 25), torii(0, 0))
shrine = (R(-2, -9, 18, 3, STONE, 1) +
          R(0, -15, 14, 6, WOOD) + R(5.5, -14, 3, 5, '#6a5238', .6) +
          P('M-3-14L1.5-21H12.5L17-14Z', '#5a4428', 1.1) +
          P('M-.5-24L3.5-19M3.5-24L-.5-19M10.5-24L14.5-19M14.5-24L10.5-19', 'none', 1.2) +
          ''.join(R(x, -22.6, 1.6, 1.6, '#c9a64a', .5) for x in (4.2, 6.2, 8.2)) +
          torii(-10, 0, .85) + P('M-20 0H20', 'none', .8, '#4a3018'))
add('settlements', 'shrine', (-21, -26, 42, 29), shrine)
temple = (R(-24, -3, 48, 3, STONE, 1.1) + R(-18, -12, 36, 9) + R(-5, -10.5, 10, 7.5, '#6a5238', .7) +
          P(''.join(f'M{x} -12V-3' for x in (-18, -12, -6, 6, 12, 18)), 'none', 1.1, '#7a3a24') +
          roof(0, -11, 52, 9, TILE, 3) +
          P(''.join(f'M{x} {-12.5}l{x*.04} {-4}' for x in range(-18, 19, 4)), 'none', .5, '#2a3036') +
          P('M-14-19.5L-9-27H9L14-19.5Z', TILE, 1.1) + P('M-6-23.5L0-27L6-23.5Z', '#5f6a75', .9) +
          P('M-10-27H10', 'none', 2) + P('M-10.5-27.5q-1.5-2.5.5-3.5M10.5-27.5q1.5-2.5-.5-3.5', 'none', 1.2))
add('settlements', 'temple', (-28, -32, 56, 35), temple)
pag = R(-9, -2, 18, 2, STONE, 1)
y = -2
for i in range(5):
    ww, rw = 8 - i*.8, 20 - i*2.2
    pag += R(-ww/2, y-3.5, ww, 3.5, VERM, .9)
    pag += roof(0, y-3, rw, 3.2, TILE, 1.4)
    y = y - 3 - 3.2 + .3
pag += P(f'M0 {f(y)}V{f(y-12)}', 'none', 1.3) + P(''.join(f'M-1.6 {f(y-3-k*1.6)}h3.2' for k in range(5)), 'none', 1, '#a38734')
pag += f'<circle cx="0" cy="{f(y-12.8)}" r="1.1" fill="#a38734" stroke="{INK}" stroke-width=".6"/>'
add('settlements', 'pagoda', (-12, -50, 24, 52), pag)
add('settlements', 'harbor', (-26, -20, 56, 26),
    house(-16, 0, 12, 7, 5, ROOF) + P('M-16-4.5h-2', 'none', .8) +
    P('M-8 0H24V3H-8Z', WOOD, 1) + P(''.join(f'M{x} 0v3' for x in range(-4, 24, 4)) + ''.join(f'M{x} 3v3' for x in (0, 10, 20)), 'none', .8) +
    P('M2 -1q2 4 6 4h8q4 0 5-4Z', '#5b4630', 1) + P('M11-1V-12', 'none', 1) +
    P('M-24 6q3-2 6 0M14 7q3-2 6 0M26 5q3-2 6 0', 'none', 1, SEA))
add('settlements', 'checkpoint-gate', (-20, -23, 40, 26),
    P(''.join(f'M{x} 0v-7' for x in (-18, -15, -12, -9, 9, 12, 15, 18)) + 'M-18-5.5H-6M6-5.5H18', 'none', 1, '#4a3018') +
    R(-7, -14, 2, 14, WOOD, .9) + R(5, -14, 2, 14, WOOD, .9) + R(-6.5, -14, 13, 1.8, WOOD, .8) +
    P('M-4.5-12.2V0M4.5-12.2V0', 'none', .8, '#6a5238') + roof(0, -14, 20, 5.5, ROOF_B))
add('settlements', 'arched-bridge', (-23, -17, 46, 21),
    P('M-21 1Q0-16 21 1L21 3.5Q0-12 -21 3.5Z', VERM, 1.1) +
    P('M-19-4Q0-19 19-4', 'none', 1.2) +
    P(''.join(f'M{f(42*t-21)} {f((1-t)**2+2*t*(1-t)*-16+t*t)}L{f(38*t-19)} {f(-4*(1-t)**2+2*t*(1-t)*-19-4*t*t)}' for t in (.12,.3,.5,.7,.88)), 'none', 1) +
    P('M-23 5q4-3 8 0M15 5q4-3 8 0', 'none', 1, SEA))
add('settlements', 'stone-lantern', (-7, -19, 14, 21),
    R(-5, -2, 10, 2, STONE, .9) + R(-1.8, -9, 3.6, 7, STONE, .9) + R(-4, -10.5, 8, 1.5, STONE, .9) +
    R(-3, -14, 6, 3.5, STONE, .9) + R(-1, -13.3, 2, 2, '#e8c26a', .5) +
    P('M-5.5-14L0-17L5.5-14Z', STONE, .9) + '<circle cx="0" cy="-17.6" r="1" fill="#a99d86" stroke="#2a2219" stroke-width=".7"/>')

# MILITARY
add('military', 'battle-site', (-14, -14, 28, 28),
    P('M-11 11Q-2 4 10-10', 'none', 2.2, '#5c5c5c') + P('M-11 11Q-2 4 10-10', 'none', .7, '#e8e4da') +
    P('M11 11Q2 4-10-10', 'none', 2.2, '#5c5c5c') + P('M11 11Q2 4-10-10', 'none', .7, '#e8e4da') +
    P('M-10 9.5l3 3M10 9.5l-3 3', 'none', 2.5, '#2a2219') +
    '<circle cx="-6.6" cy="6.3" r="2" fill="#a38734" stroke="#2a2219" stroke-width=".7"/>' +
    '<circle cx="6.6" cy="6.3" r="2" fill="#a38734" stroke="#2a2219" stroke-width=".7"/>')
camp = P('M-14 0V-9H14V0', '#f1e4c4', 1.1) + P(''.join(f'M{x} -9V0' for x in range(-10, 14, 4)), 'none', .5, '#8a7a5a')
camp += '<circle cx="0" cy="-4.5" r="3" fill="none" stroke="#2a2219" stroke-width="1"/>' + P('M0-7.5V-1.5M-3-4.5H3', 'none', .8)
for x in (-17, 17):
    camp += P(f'M{x} 2V-22', 'none', 1.1) + P(f'M{x} -21.5h{4 if x < 0 else -4}v12h{-4 if x < 0 else 4}', VERM, .9)
add('military', 'war-camp', (-20, -24, 40, 27), camp)

# REBELS
def flame(x, y, s=1.0):
    return (P(f'M{f(x-2.2*s)} {f(y)}Q{f(x-3*s)} {f(y-3*s)} {f(x)} {f(y-6.5*s)}Q{f(x+.5*s)} {f(y-3.5*s)} {f(x+2.4*s)} {f(y-3*s)}Q{f(x+3*s)} {f(y-1*s)} {f(x+2.2*s)} {f(y)}Z', '#c77a3a', .8) +
            P(f'M{f(x-3.5*s)} {f(y+.6*s)}l{f(7*s)} {f(-1.2*s)}M{f(x-3.5*s)} {f(y-.6*s)}l{f(7*s)} {f(1.2*s)}', 'none', 1, '#4a3018'))
def smoke(x, y, h=14, s=1.0):
    return P(f'M{f(x)} {f(y)}q{f(-3*s)} {f(-h*.25)} 0 {f(-h*.5)}t0 {f(-h*.5)}', 'none', 1.1, '#7d766a', ' opacity=".7"')
def rag_flag(x, y, w=10, h=7, fill=VERM):
    return P(f'M{f(x)} {f(y)}H{f(x+w)}L{f(x+w-1.8)} {f(y+h*.35)}L{f(x+w-.3)} {f(y+h*.6)}L{f(x+w-2.6)} {f(y+h)}H{f(x)}Z', fill, .9)

cave = (P('M-26 0L-22-10L-16-16L-8-22L2-24L10-20L18-14L24-6L27 0Z', '#8f8673', 1.2) +
        P('M-20-6l-3 4M-14-12l-3 5M-6-17l-3 5M12-15l3 5M18-9l3 5M4-20l2 4M-18-2l-2 2M20-3l2 3', 'none', .8, '#4a3018') +
        P('M-7 0Q-7.5-11 0-12.5Q7.5-11 7 0Z', '#2b241c', 1) +
        flame(13, 0) + smoke(13, -6, 12) +
        P('M4-22V-38', 'none', 1.1) + rag_flag(4.4, -37.5, 10, 7))
add('rebels', 'rebel-cave-hideout', (-29, -41, 58, 44), cave)

lean = lambda cx, w: (P(f'M{f(cx-w/2)} 0L{f(cx-w*.1)} {f(-w*.8)}L{f(cx+w/2)} 0Z', THATCH, 1.1) +
                      P(''.join(f'M{f(cx-w*.1+i*w*.09)} {f(-w*.8+abs(i)*w*.12+1)}L{f(cx-w*.1+i*w*.22)} -.6' for i in (-2, -1, 0, 1, 2)), 'none', .6, '#7a5f34') +
                      P(f'M{f(cx-w*.1)} {f(-w*.8)}l-1.5-2.5M{f(cx-w*.1)} {f(-w*.8)}l1.5-2.5', 'none', 1))
camp2 = (pine(-18, -2, .95) + pine(0, -7, .85) + pine(18, -1, .9) + pine(-9, -5, .7) +
         lean(-9, 13) + lean(10, 12) + flame(0.5, 1, .8) + smoke(0.5, -4, 12))
add('rebels', 'rebel-forest-camp', (-26, -27, 52, 30), camp2)

tower = (P('M-4.5 0L-2.6-22M4.5 0L2.6-22M-4-3L3.2-19M4-3L-3.2-19M-3.6-10H3.6', 'none', 1.1, '#4a3018') +
         R(-5.5, -24, 11, 2, WOOD, .9) + P('M-7-24L0-30L7-24Z', THATCH, 1) +
         P('M5-28V-38', 'none', 1) + rag_flag(5.3, -37.5, 8, 6, '#3a3026'))
stakes = ''
for x in range(-21, 20, 3):
    hh = 8 + (x*7 % 5) * .6
    stakes += P(f'M{x} 0v{f(-hh)}l1.3-2.6l1.3 2.6v{f(hh)}Z', WOOD, .8)
add('rebels', 'rebel-stockade', (-24, -40, 48, 43),
    P('M-23 1H23', 'none', .8, '#4a3018') + tower + stakes + P('M-21-4H21', 'none', .9, '#4a3018'))

ikki = (P('M-10 2L9-30M-10 2l-.5-1.5M9-30l1.6-3.4-.2 3.8', 'none', 1.2, '#6d7a3c') +
        P('M10 2L-9-30M-9-30l-1.6-3.4.2 3.8', 'none', 1.2, '#6d7a3c') +
        P('M0 2V-35', 'none', 1.6, '#6d7a3c') + P(''.join(f'M-1 {y}h2' for y in (-6, -14, -22, -30)), 'none', .7, PINE_D) +
        P('M0.8-33H13V-15.5L11.5-14L10-15.5L8-13.5L6-15.5L4-14L2.5-15.5H.8Z', '#c4ad7d', 1) +
        P(''.join(f'M{x}-32.5V-15.5' for x in (3.5, 6.5, 9.5)), 'none', .35, '#8a7448') +
        '<text x="6.9" y="-25" font-family="Noto Serif CJK JP,Hiragino Mincho ProN,Yu Mincho,serif" font-weight="700" font-size="7.5" fill="#2e2418" text-anchor="middle">一</text>'
        '<text x="6.9" y="-17.4" font-family="Noto Serif CJK JP,Hiragino Mincho ProN,Yu Mincho,serif" font-weight="700" font-size="7.5" fill="#2e2418" text-anchor="middle">揆</text>')
add('rebels', 'uprising-banner', (-14, -38, 30, 41), ikki)

burn = ('<ellipse cx="0" cy="0" rx="20" ry="2.6" fill="#6b6254" opacity=".55"/>' +
        P('M-15 0V-7M-6 0V-8M-15-7L-10.5-12M-6-8L-9-10.5M-16-5.5H-5', 'none', 1.4, '#3a3026') +
        P('M5 0V-6M14 0V-9M14-9L10-12.5M5-6L8.5-9M4-3.5H15', 'none', 1.4, '#3a3026') +
        P('M-18 0l3-2 2 2M8 0l2.5-1.8 2 1.8', '#3a3026', .8) +
        P('M-10-12Q-14-18-9-23Q-5-28-9-34Q-2-29-5-23Q-8-17-5-12Z', '#8a8378', .7, '#6b6458', ' opacity=".6"') +
        P('M10-13Q7-18 11-22Q14-26 12-30Q17-26 14-21Q12-17 14-13Z', '#8a8378', .7, '#6b6458', ' opacity=".55"') +
        ''.join(f'<circle cx="{a}" cy="{b}" r=".8" fill="#d0803c"/>' for a, b in ((-12, -1), (-3, -.8), (7, -1.2), (16, -.6), (-8, -14), (12, -15))))
add('rebels', 'burned-village', (-22, -36, 44, 39), burn)

# CARTOGRAPHY
cart = ('<rect x="-26" y="-75" width="58" height="180" fill="#3b2614" opacity=".25"/>' +
        R(-29, -78, 58, 180, '#f1e4c4', 2.4, '#6a2f1c') + R(-24, -73, 48, 170, 'none', 1, '#9b4a2e'))
add('cartography', 'cartouche-vertical', (-33, -82, 66, 188), cart)
add('cartography', 'cartouche-horizontal', (-82, -24, 164, 48),
    '<rect x="-75" y="-17" width="156" height="38" fill="#3b2614" opacity=".25"/>' +
    R(-78, -20, 156, 38, '#f1e4c4', 2.4, '#6a2f1c') + R(-73, -15, 146, 28, 'none', 1, '#9b4a2e'))
star = ''
import math
for i in range(8):
    a = math.radians(i*45 - 90); L = 30 if i % 2 == 0 else 18; wv = 4.5 if i % 2 == 0 else 3.5
    tip = (L*math.cos(a), L*math.sin(a))
    l = (wv*math.cos(a-math.pi/2), wv*math.sin(a-math.pi/2)); r = (wv*math.cos(a+math.pi/2), wv*math.sin(a+math.pi/2))
    star += P(f'M0 0L{f(l[0])} {f(l[1])}L{f(tip[0])} {f(tip[1])}Z', CREAM, .9)
    star += P(f'M0 0L{f(r[0])} {f(r[1])}L{f(tip[0])} {f(tip[1])}Z', '#6a2f1c' if i == 0 else INK, .9)
compass = ('<circle r="22" fill="none" stroke="#2a2219" stroke-width="1"/><circle r="24.5" fill="none" stroke="#2a2219" stroke-width=".6"/>'
           + star + '<circle r="2.2" fill="#a38734" stroke="#2a2219" stroke-width=".8"/>')
for ch, (x, y) in zip('北東南西', ((0, -36), (40, 5), (0, 46), (-40, 5))):
    compass += f'<text x="{x}" y="{y}" font-family="Noto Serif CJK JP,Hiragino Mincho ProN,Yu Mincho,serif" font-weight="700" font-size="13" fill="{"#6a2f1c" if ch == "北" else INK}" text-anchor="middle">{ch}</text>'
add('cartography', 'compass-rose', (-50, -52, 100, 104), compass)
scale = ''.join(R(i*16-40, -5, 16, 5, INK if i % 2 == 0 else CREAM, .9) for i in range(5))
scale += ''.join(f'<text x="{i*16-40}" y="8" font-family="Georgia,serif" font-size="7" fill="{INK}" text-anchor="middle">{i}</text>' for i in range(6))
scale += f'<text x="46" y="-0.5" font-family="Noto Serif CJK JP,Hiragino Mincho ProN,serif" font-size="8" fill="{INK}">里</text>'
add('cartography', 'scale-bar', (-44, -9, 100, 20), scale)

# ---------------- write files ----------------
OUT = 'map-assets'
shutil.rmtree(OUT, ignore_errors=True)
for name, (cat, vb, c) in A.items():
    os.makedirs(f'{OUT}/{cat}', exist_ok=True)
    x, y, w, h = vb
    open(f'{OUT}/{cat}/{name}.svg', 'w').write(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}" width="{w*4}" height="{h*4}"><defs>{WORN}</defs>{c}</svg>\n')

# sprite: each asset a <g id> with origin at its anchor (ground point / centre)
sprite = ['<svg xmlns="http://www.w3.org/2000/svg" width="0" height="0" style="position:absolute">', '<defs>', WORN]
sprite += [f'<g id="{n}">{c}</g>' for n, (cat, vb, c) in A.items()]
# wave tile pattern
sprite.append('<pattern id="wave-tile" width="56" height="30" patternUnits="userSpaceOnUse"><g fill="none" stroke="#5b808a" '
              'stroke-width="1" stroke-linecap="round" opacity=".55"><path d="M4 14q7-7 14 0M8 14q3-3 6 0"/><path d="M32 29q7-7 14 0M36 29q3-3 6 0"/></g></pattern>')
sprite += ['</defs>', '</svg>']
open(f'{OUT}/map-assets-sprite.svg', 'w').write('\n'.join(sprite))
os.makedirs(f'{OUT}/water', exist_ok=True)
open(f'{OUT}/water/wave-tile.svg', 'w').write(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 56 30" width="224" height="120"><g fill="none" stroke="#5b808a" stroke-width="1" '
    'stroke-linecap="round" opacity=".55"><path d="M4 14q7-7 14 0M8 14q3-3 6 0"/><path d="M32 29q7-7 14 0M36 29q3-3 6 0"/></g></svg>\n')

# ---------------- preview sheet ----------------
cats = ['nature', 'water', 'settlements', 'military', 'rebels', 'cartography']
titles = {'nature': 'NATURE · 自然', 'water': 'WATER · 水', 'settlements': 'SETTLEMENTS · 集落',
          'military': 'MILITARY · 軍', 'rebels': 'REBELS · 反乱', 'cartography': 'CARTOGRAPHY · 図'}
PW, cell, cols = 1200, 220, 5
rows_html = []; ycur = 150
for cat in cats:
    names = [n for n, v in A.items() if v[0] == cat]
    rows_html.append(f'<text x="70" y="{ycur}" class="h">{titles[cat]}</text><line x1="70" y1="{ycur+12}" x2="{PW-70}" y2="{ycur+12}" stroke="#6a2f1c" stroke-width="1.2" opacity=".6"/>')
    ycur += 30
    for i, n in enumerate(names):
        cx = 70 + (i % cols)*cell + cell/2 - 20; cy = ycur + (i//cols)*200
        x, y, w, h = A[n][1]
        sc = min(150/w, 130/h, 4)
        rows_html.append(f'<g transform="translate({f(cx - (x + w/2)*sc)} {f(cy + 145 - (y + h)*sc)}) scale({f(sc)})"><use href="#{n}"/></g>')
        rows_html.append(f'<text x="{f(cx)}" y="{cy+178}" class="n">{n}</text>')
    ycur += ((len(names)-1)//cols + 1)*200 + 40
PH = ycur + 40
defs = '\n'.join(f'<g id="{n}">{c}</g>' for n, (cat, vb, c) in A.items())
prev = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{PW}" height="{PH}" viewBox="0 0 {PW} {PH}">
<defs>{WORN}{defs}
<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="3"/>
<feColorMatrix values="0 0 0 0 .28  0 0 0 0 .19  0 0 0 0 .09  .9 0 0 0 -.36"/></filter>
<filter id="stains" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".004" numOctaves="5" seed="11"/>
<feColorMatrix values="0 0 0 0 .33  0 0 0 0 .22  0 0 0 0 .1  2.6 0 0 0 -1.25"/></filter>
<style>.h{{font-family:Georgia,serif;font-size:20px;letter-spacing:3px;fill:#3a210f;font-weight:700}}
.n{{font-family:Georgia,serif;font-size:13px;fill:#4a2c16;text-anchor:middle;font-style:italic}}
.t{{font-family:Georgia,serif;font-size:34px;letter-spacing:6px;fill:#2a170c;text-anchor:middle;font-weight:700}}</style></defs>
<rect width="{PW}" height="{PH}" fill="#e3d0a6"/>
<rect width="{PW}" height="{PH}" filter="url(#stains)" opacity=".5"/>
<text x="{PW/2}" y="90" class="t">MAP ASSET PACK</text>
{''.join(rows_html)}
<rect width="{PW}" height="{PH}" filter="url(#grain)" opacity=".5"/>
<rect x="20" y="20" width="{PW-40}" height="{PH-40}" fill="none" stroke="#6a2f1c" stroke-width="2"/>
</svg>'''
open(f'{OUT}/preview-sheet.svg', 'w').write(prev)
print(len(A), 'assets')
