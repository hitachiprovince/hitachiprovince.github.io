import re
from shapely.geometry import Polygon
from shapely.ops import unary_union
def subpaths(d):
    toks=re.findall(r'[MmLlHhVvZz]|-?\d*\.?\d+',d)
    i=0;cmd=None;x=y=0;cur=[];out=[]
    while i<len(toks):
        t=toks[i]
        if t.isalpha():
            cmd=t;i+=1
            if cmd in 'Zz':
                if len(cur)>2: out.append(cur)
                cur=[];continue
            continue
        if cmd in 'Mm':
            a,b=float(toks[i]),float(toks[i+1]);i+=2
            if cmd=='m': x+=a;y+=b
            else: x,y=a,b
            if len(cur)>2: out.append(cur)
            cur=[(x,y)]; cmd='l' if cmd=='m' else 'L'
        elif cmd in 'Ll':
            a,b=float(toks[i]),float(toks[i+1]);i+=2
            if cmd=='l': x+=a;y+=b
            else: x,y=a,b
            cur.append((x,y))
        elif cmd in 'Hh':
            a=float(toks[i]);i+=1; x = x+a if cmd=='h' else a; cur.append((x,y))
        elif cmd in 'Vv':
            a=float(toks[i]);i+=1; y = y+a if cmd=='v' else a; cur.append((x,y))
    if len(cur)>2: out.append(cur)
    return out
def load(fn):
    s=open(fn).read()
    groups={}
    for m in re.finditer(r'<path( fill="(#[0-9A-Fa-f]+)")? d="([^"]+)"',s):
        fill=m.group(2) or '#000'
        polys=[Polygon(p).buffer(0) for p in subpaths(m.group(3))]
        groups.setdefault(fill.upper(),[]).append((m.group(3),polys))
    return groups
