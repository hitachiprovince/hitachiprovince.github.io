import sys, os, math
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
src, out = sys.argv[1], sys.argv[2]          # 4x render (zoom 2), output dir
big = Image.open(src).convert('RGBA')
BW, BH = big.size                            # = canvas * 4
TS = 256
count = 0
for z in (2, 1, 0, -1, -2):
    sc = 2 ** (z - 2)
    im = big if z == 2 else big.resize((max(1, round(BW*sc)), max(1, round(BH*sc))), Image.LANCZOS)
    w, h = im.size
    for tx in range(math.ceil(w / TS)):
        for ty in range(math.ceil(h / TS)):
            t = Image.new('RGBA', (TS, TS), (0, 0, 0, 0))
            t.paste(im.crop((tx*TS, ty*TS, min(w, (tx+1)*TS), min(h, (ty+1)*TS))), (0, 0))
            d = f'{out}/{z}/{tx}'; os.makedirs(d, exist_ok=True)
            t.save(f'{d}/{ty}.webp', 'WEBP', quality=82, alpha_quality=90, method=5)
            count += 1
    print('zoom', z, im.size)
print(count, 'tiles')
