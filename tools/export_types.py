# Writes ../assets/asset-types.json (symbol list for the pin picker) from assets.py
import json
src = open('assets.py').read()
ns = {}
exec(src[:src.index('# ---------------- write files')], ns)
out = [{'id': n, 'category': c, 'vb': vb} for n, (c, vb, _) in ns['A'].items() if c != 'cartography']
json.dump(out, open('../assets/asset-types.json', 'w'), indent=1)
print(len(out), 'pin symbols')
