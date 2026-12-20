"""TEST50c: the six inline pictures the PC Font2.dds erased but the game still uses - (Power) (Speed) (Control) (Bar_ON) (Bar_OFF)
(S_S_None), the custom-battle hero stat labels / bars and the "none" choice (codex systems/interface, known bug: drawn blank).
Taken from the packed original Font2 in data4.dat (DXT3) and written as DXT5 blocks (colour half copied as is; the 4-bit
alpha re-encoded) to assets/font2/restore6.json = [[file offset, base64 16 bytes], ...]. The installer's Font2 step writes them
with the purple/brown cells. Only custom-battle screens (menus 90-94) draw these names; every box is empty in Steam's and
Keaton's Font2 and clear of our icon cells.
usage: python3 font2_restore_gen.py <packed Font2.dds from data4.dat (sha256 must match)>"""
import sys, os, json, base64, hashlib, re
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
NAMES = ['(Power)', '(Speed)', '(Control)', '(Bar_ON)', '(Bar_OFF)', '(S_S_None)']
d = open(sys.argv[1], 'rb').read()
assert d[84:88] == b'DXT3' and len(d) == 524416, 'expected the packed 1024x512 DXT3 Font2'
rects = {}
for ln in open(os.path.join(ROOT, 'assets/keaton/interface/K2UVSpecialFontTable.txt'), 'rb').read().decode('latin1').splitlines():
    m = re.match(r'\s*"(\([^"]+\))"\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)', ln.split('//')[0])
    if m and m.group(1) in NAMES: rects[m.group(1)] = tuple(map(int, m.groups()[1:]))
assert sorted(rects) == sorted(NAMES), rects
def levels(a0, a1):
    if a0 > a1: return [a0, a1] + [((7 - i) * a0 + i * a1) // 7 for i in range(1, 7)]
    return [a0, a1] + [((5 - i) * a0 + i * a1) // 5 for i in range(1, 5)] + [0, 255]
def enc_alpha(v):
    cands = [(max(v), min(v))]
    mid = [x for x in v if 0 < x < 255]
    cands.append((min(mid), max(mid)) if mid else (0, 0))
    best = None
    for a0, a1 in cands:
        L = levels(a0, a1); codes = [min(range(8), key=lambda c: abs(L[c] - x)) for x in v]
        err = sum((L[c] - x) ** 2 for c, x in zip(codes, v))
        if best is None or err < best[0]: best = (err, a0, a1, codes)
    err, a0, a1, codes = best
    bits = sum(c << (3 * i) for i, c in enumerate(codes))
    return bytes([a0, a1]) + bits.to_bytes(6, 'little'), max(abs(levels(a0, a1)[c] - x) for c, x in zip(codes, v))
out = []; worst = 0
for nm in NAMES:
    x0, y0, x1, y1 = rects[nm]
    for by in range(y0 // 4, (y1 + 3) // 4):
        for bx in range(x0 // 4, (x1 + 3) // 4):
            o = 128 + (by * 256 + bx) * 16; blk = d[o:o + 16]
            a = [((int.from_bytes(blk[:8], 'little') >> (4 * i)) & 15) * 17 for i in range(16)]
            al, e = enc_alpha(a); worst = max(worst, e)
            out.append([o, base64.b64encode(al + blk[8:]).decode()])
os.makedirs(os.path.join(ROOT, 'assets/font2'), exist_ok=True)
json.dump(dict(source_sha256=hashlib.sha256(d).hexdigest(), rects=rects, blocks=out),
          open(os.path.join(ROOT, 'assets/font2/restore6.json'), 'w'), indent=0)
print('%d blocks, worst alpha error %d of 255' % (len(out), worst))
