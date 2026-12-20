#!/usr/bin/env python3
"""Thane's War Hammer (USER 2026-12-16 15:17: "a new look for the hammer based on these renders (perhaps colour matched to thanes
armor colors so where it's red, gold? Or a mixture of black and gold)"; 15:19 'Call it "Thane's War Hammer"').

A dwarven double-headed war hammer built from simple solids, in the frame of his current hammer E_DW_MAULER (Rupert's hammer, dwarf
size, as the hand holds it): the shaft on the same line (butt -> head centre), the heads across it along the old head's long axis.

  head      two striking blocks 22 x 22 x 22 with chamfered edges (a framed panel on every face, a small pyramid stud in the
            middle of each), a centre block 16 x 18 x 18 with a pyramid boss on both broad faces and a spike on top, short necks,
            a pointed fin at the top and bottom of each block's outer end
  shaft     octagonal, a pointed collar under the head, a bound grip between two collars, a spiked pommel
  colours   'gold'  : silver frame (his trims), gold panels and fittings, dark steel shaft, black grip bound with gold
            'black' : gold frame, black lacquered panels with a gold line, black iron shaft, the same grip

Writes E_DW_THANE[_B].SMFX + .dds + _SPEC.dds (one object E_DW_THANE plus the two trail points 'booking00/01' of the old hammer,
moved to the new shaft / head), and with --preview a sheet of both colourways.

  thane_hammer_gen.py DATA1 OUTDIR [--preview PNG] [--item DDS]"""
import sys, os, math, argparse, subprocess, tempfile
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks'))
import smfw
import dwarf_harness_gen as G
import thane_gen as T

OLD = os.path.join(ROOT, 'assets', 'dwarfmauler', 'units', 'E_DW_MAULER.SMFX')
NAMES = {'gold': 'E_DW_THANE', 'black': 'E_DW_THANE_B'}
HEAD = 1.2                       # head scale (22-unit blocks -> 26.4)

# ---------------------------------------------------------------- frame of the old hammer
def frame():
    m = smfw.read(open(OLD, 'rb').read()); v = m['objs'][0]['vb'][:, :3].astype(float)
    butt = np.array([4.1, 51.1, 1.1])                                   # the old pommel tip
    ax = np.array([0.116, -0.993, -0.015]); ax /= np.linalg.norm(ax)
    p = v @ ax; h = v[p > p.max() - 45]; hc = h.mean(0)                 # old head centre
    d = hc - butt; L = np.linalg.norm(d); d /= L
    e = np.array([1.0, 0.027, 0.008]); e -= d * (e @ d); e /= np.linalg.norm(e)   # old head long axis
    f = np.cross(e, d)
    return m, butt, d, e, f, L

# ---------------------------------------------------------------- texture atlas (256: 4 x 4 cells of 64)
CELL = {'panel': (0, 0), 'centre': (1, 0), 'frame': (2, 0), 'trim': (3, 0), 'shaft': (0, 1), 'grip': (1, 1), 'dark': (2, 1), 'stud': (3, 1)}
TS = 256; CS = 64
def cell_uv(name, u, v):
    """u, v in 0..1 inside a cell -> atlas uv (1 px margin)"""
    cx, cy = CELL[name]; m = 1.5 / TS
    return (cx * CS / TS + m + u * (CS / TS - 2 * m), cy * CS / TS + m + v * (CS / TS - 2 * m))

def noise(shape, seed, sc=1.0):
    r = np.random.RandomState(seed); a = r.rand(*shape)
    from scipy import ndimage
    return ndimage.gaussian_filter(a, sc)

def paint(scheme):
    col = np.zeros((TS, TS, 3)); spec = np.zeros((TS, TS))
    yy, xx = np.mgrid[0:CS, 0:CS] / (CS - 1.0)
    n1 = noise((CS, CS), 1, 1.2); n1 = (n1 - n1.min()) / (np.ptp(n1) + 1e-9)
    brushed = noise((CS, CS), 2, (6.0, 0.6)); brushed = (brushed - brushed.min()) / (np.ptp(brushed) + 1e-9)
    if scheme == 'gold':
        frame_c = lambda L: T.trim_silver(L); panel_c = lambda L: T.plate_gold(L); trim_c = lambda L: T.plate_gold(L)
        shaft_c = lambda L: G.steel(L * 0.55); fspec, pspec = 0.85, 0.9
    else:
        frame_c = lambda L: T.plate_gold(L); panel_c = lambda L: G.lerp((0.012, 0.012, 0.015), (0.16, 0.16, 0.18), L); trim_c = lambda L: T.plate_gold(L)
        shaft_c = lambda L: G.lerp((0.01, 0.01, 0.012), (0.20, 0.20, 0.22), L); fspec, pspec = 0.9, 0.55
    def put(name, c, s):
        cx, cy = CELL[name]; col[cy * CS:(cy + 1) * CS, cx * CS:(cx + 1) * CS] = np.clip(c, 0, 1); spec[cy * CS:(cy + 1) * CS, cx * CS:(cx + 1) * CS] = np.clip(s, 0, 1)
    # framed panel: frame border 9 px with a bevel (lit top-left), panel with an engraved inner line, a lit / shaded stud-pad
    def framed(inner_fn, diamond=False):
        dx = np.minimum(xx, 1 - xx); dy = np.minimum(yy, 1 - yy); dd = np.minimum(dx, dy)
        fr = dd < 0.15; c = np.zeros((CS, CS, 3)); s = np.zeros((CS, CS))
        lit = np.where(np.minimum(xx, yy) < np.minimum(1 - xx, 1 - yy), 0.82, 0.48)      # top / left bevel faces lit
        c[fr] = frame_c(lit[fr] + 0.08 * (n1[fr] - 0.5)); s[fr] = fspec
        pin = ~fr
        L = 0.66 + 0.18 * (1 - (xx + yy) / 2) + 0.08 * (n1 - 0.5)
        c[pin] = inner_fn(L[pin]); s[pin] = pspec
        line = (np.abs(dd - 0.23) < 0.018) & pin                             # engraved inset line
        c[line] = trim_c(np.full(line.sum(), 0.95)) if scheme == 'black' else panel_c(np.full(line.sum(), 0.25)); s[line] = 0.6
        rim = (dd >= 0.15) & (dd < 0.17); c[rim] *= 0.45                    # the panel's shadowed edge under the frame
        if diamond:
            dm = (np.abs(xx - 0.5) + np.abs(yy - 0.5)) < 0.26; dl = (np.abs(xx - 0.5) + np.abs(yy - 0.5))
            c[dm] = frame_c(0.4 + 0.5 * (1 - dl[dm] / 0.26) * np.where(xx[dm] + yy[dm] < 1, 1.0, 0.6)); s[dm] = fspec
        return c, s
    put('panel', *framed(panel_c))
    put('centre', *framed(panel_c, diamond=True))
    put('frame', frame_c(0.55 + 0.3 * brushed + 0.06 * (n1 - 0.5)), np.full((CS, CS), fspec))
    put('trim', trim_c(0.55 + 0.35 * brushed), np.full((CS, CS), 0.9))
    put('stud', frame_c(0.75 + 0.2 * brushed), np.full((CS, CS), 0.95))
    put('shaft', shaft_c(0.35 + 0.5 * noise((CS, CS), 3, (0.6, 8.0)) * 1.6 + 0.05 * (n1 - 0.5)), np.full((CS, CS), 0.5))
    put('dark', G.steel(0.18 + 0.15 * n1), np.full((CS, CS), 0.35))
    # grip: black leather bound with crossing gold cords (six rows of diamonds round, twelve along)
    gu, gv = xx * 6, yy * 12
    d1 = np.abs(((gu + gv) % 1.0) - 0.5); d2 = np.abs(((gu - gv) % 1.0) - 0.5)
    cord = (d1 > 0.42) | (d2 > 0.42)
    c = G.lerp((0.012, 0.010, 0.010), (0.13, 0.11, 0.10), 0.5 + 0.5 * n1)
    pad = np.minimum(0.5 - d1, 0.5 - d2); c *= (0.6 + 0.8 * np.clip(pad * 3, 0, 1))[..., None]
    c[cord] = T.plate_gold(0.55 + 0.3 * brushed[cord]); s = np.where(cord, 0.85, 0.15)
    put('grip', c, s)
    return weather(col, spec, scheme)

# ---------------------------------------------------------------- Test 58: weathering (USER 2026-12-17 10:17: "Iddy also mentioned that
# thanes hammer looked a little cartoonish - anything you can do to make it look more gritty or more akin to tone to Ruperts
# hammers?"). Rupert's hammers (E_HS_RP_L / L02-L05) are dark, worn, pattern-welded steel with grime in every recess, antique
# brass, little shine. The clean atlas above is kept as the layout; every cell is then: toned (gold -> antique brass, silver ->
# blued, darkened steel), modulated by the GRIME of Rupert's own textures (their luminance detail, patch per cell), darkened in its
# recesses (the cell edges = the chamfers / under the frames) and scratched; specular cut to Rupert's level.
DATA1 = None
RP_PATCH = {'panel': ('e_hs_rp_l05.dds', (0, 0, 64, 64)), 'centre': ('e_hs_rp_l05.dds', (64, 0, 64, 64)),
            'frame': ('e_hs_rp_l03.dds', (0, 0, 64, 96)), 'trim': ('e_hs_rp_l04.dds', (0, 96, 64, 96)),
            'shaft': ('e_hs_rp_l04.dds', (0, 160, 64, 96)), 'grip': ('e_hs_rp_l.dds', (0, 64, 64, 64)),
            'dark': ('e_hs_rp_l.dds', (64, 64, 64, 64)), 'stud': ('e_hs_rp_l05.dds', (64, 64, 64, 64))}
def rp_grime(name):
    import io
    import smfx_render as R
    fn, (x, y, w_, h_) = RP_PATCH[name]
    f, idx = R.pack_index(DATA1); o, sz = idx[fn]; f.seek(o)
    im = Image.open(io.BytesIO(f.read(sz))).convert('L')
    a = np.asarray(im.crop((x, y, min(im.width, x + w_), min(im.height, y + h_))).resize((CS, CS), Image.BICUBIC)).astype(float) / 255.0
    from scipy import ndimage
    d = a - ndimage.gaussian_filter(a, 6.0)                              # detail only (Rupert's shading removed)
    return d / (np.abs(d).mean() * 4 + 1e-6), a
def weather(col, spec, scheme):
    if not DATA1: return col, spec
    rnd = np.random.RandomState(58)
    yy, xx = np.mgrid[0:CS, 0:CS] / (CS - 1.0)
    edge = np.minimum(np.minimum(xx, 1 - xx), np.minimum(yy, 1 - yy))
    for name, (cx, cy) in CELL.items():
        sl = (slice(cy * CS, (cy + 1) * CS), slice(cx * CS, (cx + 1) * CS))
        c = col[sl].copy(); lum = c.mean(-1, keepdims=True)
        sat = c - lum
        warm = c[..., 0:1] > c[..., 2:3] + 0.08                           # gold-ish texels
        c = np.where(warm, lum * np.array([1.0, 0.78, 0.46]) * 0.62 + sat * 0.25, lum * np.array([0.86, 0.90, 0.95]) * 0.62 + sat * 0.3)
        det, base = rp_grime(name)
        c = c * (0.78 + 0.40 * det[..., None]) * (0.70 + 0.45 * base[..., None])   # Rupert's grime and pitting
        cav = np.clip(1 - edge / 0.09, 0, 1) ** 1.5                          # dirt in the recesses at the cell borders
        c = c * (1 - 0.45 * cav[..., None]) + np.array([0.05, 0.04, 0.03]) * 0.45 * cav[..., None]
        for _ in range(int(14 if name in ('panel', 'centre', 'frame', 'stud') else 6)):   # scratches: thin bright / dark lines
            x0, y0 = rnd.rand(2); a_ = rnd.rand() * math.pi; ln = 0.15 + rnd.rand() * 0.35
            t = np.linspace(0, ln, 60); px = ((x0 + np.cos(a_) * t) * (CS - 1)).astype(int); py = ((y0 + np.sin(a_) * t) * (CS - 1)).astype(int)
            ok = (px >= 0) & (px < CS) & (py >= 0) & (py < CS)
            c[py[ok], px[ok]] *= 1.35 if rnd.rand() < 0.5 else 0.6
        col[sl] = np.clip(c, 0, 1)
        spec[sl] = np.clip(spec[sl] * (0.45 + 0.25 * base), 0, 1)
    return col, spec

# ---------------------------------------------------------------- geometry (flat faces, CCW to the normal as the game's)
class Mesh:
    def __init__(s): s.P, s.N, s.UV, s.T = [], [], [], []
    def poly(s, pts, uvs):
        pts = [np.asarray(p, float) for p in pts]; n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        if np.linalg.norm(n) < 1e-9 and len(pts) > 3: n = np.cross(pts[2] - pts[0], pts[3] - pts[0])
        n /= np.linalg.norm(n); i0 = len(s.P)
        for p, uv in zip(pts, uvs): s.P.append(p); s.N.append(n); s.UV.append(uv)
        for k in range(1, len(pts) - 1): s.T.append((i0, i0 + k, i0 + k + 1))
    def quad(s, a, b, c, d, cell, uvr=(0, 0, 1, 1)):
        u0, v0, u1, v1 = uvr
        s.poly([a, b, c, d], [cell_uv(cell, u0, v1), cell_uv(cell, u1, v1), cell_uv(cell, u1, v0), cell_uv(cell, u0, v0)])
    def tri(s, a, b, c, cell):
        s.poly([a, b, c], [cell_uv(cell, 0, 1), cell_uv(cell, 1, 1), cell_uv(cell, 0.5, 0)])

def to_world(B, d, e, f):
    def w(x, y, z): return B + e * x + d * y + f * z            # x along the head, y along the shaft (from the butt), z across
    return w

def outward(m, centre, i0):
    """flip the polygons added since triangle i0 whose normal points into `centre` (solids are convex)"""
    for k in range(i0, len(m.T)):
        a, b, c = m.T[k]; P = np.array([m.P[a], m.P[b], m.P[c]]); n = np.cross(P[1] - P[0], P[2] - P[0])
        if n @ (P.mean(0) - centre) < 0: m.T[k] = (a, c, b); n = -n
        n = n / (np.linalg.norm(n) + 1e-12)
        for j in m.T[k]: m.N[j] = n                             # flat: every vertex of a polygon has its plane's normal

def chamfer_box(m, w, c, h, b, face_cell, edge_cell='frame'):
    """box centred c (x, y, z) half sizes h, chamfer b: 6 faces (face_cell(axis, sign) -> cell), 12 edge strips, 8 corners"""
    i0 = len(m.T); c = np.asarray(c, float); h = np.asarray(h, float)
    def P(sx, sy, sz, ix, iy, iz):   # corner region vertex: on the face of axis k inset by b on the others
        o = []
        for k, (s_, inn) in enumerate(((sx, ix), (sy, iy), (sz, iz))):
            o.append(c[k] + s_ * (h[k] - (b if inn else 0)))
        return w(*o)
    for k in range(3):
        for s_ in (-1, 1):
            a1, a2 = [j for j in range(3) if j != k]
            pts = []
            for t1, t2 in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                sg = [0, 0, 0]; inn = [True, True, True]; sg[k] = s_; inn[k] = False; sg[a1] = t1; sg[a2] = t2
                pts.append(P(*sg, *inn))
            cell = face_cell(k, s_)
            m.poly(pts, [cell_uv(cell, 0, 1), cell_uv(cell, 1, 1), cell_uv(cell, 1, 0), cell_uv(cell, 0, 0)])
    for k in range(3):                                          # edges along axis k
        a1, a2 = [j for j in range(3) if j != k]
        for s1 in (-1, 1):
            for s2 in (-1, 1):
                pts = []
                for t, on in ((-1, a1), (1, a1), (1, a2), (-1, a2)):
                    sg = [0, 0, 0]; inn = [True, True, True]; sg[k] = t; sg[a1] = s1; sg[a2] = s2; inn[on] = False
                    pts.append(P(*sg, *inn))
                m.poly(pts, [cell_uv(edge_cell, 0, 1), cell_uv(edge_cell, 1, 1), cell_uv(edge_cell, 1, 0), cell_uv(edge_cell, 0, 0)])
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                pts = [P(sx, sy, sz, False, True, True), P(sx, sy, sz, True, False, True), P(sx, sy, sz, True, True, False)]
                m.poly(pts, [cell_uv(edge_cell, 0, 1), cell_uv(edge_cell, 1, 1), cell_uv(edge_cell, .5, 0)])
    outward(m, w(*c), i0)

def pyramid(m, w, base_c, axis, sign, half, height, cell, half2=None):
    """square (or rectangular) pyramid on a box face: base centre base_c, pointing along axis (0 x, 1 y, 2 z) by sign"""
    i0 = len(m.T); base_c = np.asarray(base_c, float); a1, a2 = [j for j in range(3) if j != axis]; h2 = half2 if half2 is not None else half
    cs = []
    for t1, t2 in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        q = base_c.copy(); q[a1] += t1 * half; q[a2] += t2 * h2; cs.append(w(*q))
    tip = base_c.copy(); tip[axis] += sign * height; tp = w(*tip)
    for i in range(4): m.tri(cs[i], cs[(i + 1) % 4], tp, cell)
    m.poly(cs[::-1], [cell_uv(cell, 0, 0)] * 4)
    outward(m, (np.mean(cs, 0) + tp) / 2, i0)

def prism(m, w, y0, y1, r0, r1, cell, n=8, u_rep=1.0):
    """octagonal frustum along the shaft (y), radius r0 at y0 -> r1 at y1, sides mapped round the cell; caps if r > 0"""
    i0 = len(m.T)
    ang = [2 * math.pi * (k + 0.5) / n for k in range(n)]
    ring = lambda y, r: [w(r * math.cos(a), y, r * math.sin(a)) for a in ang]
    A, Bv = ring(y0, r0), ring(y1, r1)
    for k in range(n):
        k2 = (k + 1) % n; u0, u1 = k / n * u_rep, (k + 1) / n * u_rep
        if r0 < 1e-6: m.tri(Bv[k2], Bv[k], A[k], cell)
        elif r1 < 1e-6: m.tri(A[k], A[k2], Bv[k], cell)
        else: m.quad(A[k], A[k2], Bv[k2], Bv[k], cell, (u0, 0, u1, 1))
    if r0 > 1e-6: m.poly(A[::-1], [cell_uv(cell, 0.5, 0.5)] * n)
    if r1 > 1e-6: m.poly(Bv, [cell_uv(cell, 0.5, 0.5)] * n)
    outward(m, w(0, (y0 + y1) / 2, 0), i0)

def build(butt, d, e, f, L):
    m = Mesh(); w = to_world(butt, d, e, f); H = L               # head centre at y = L
    # pommel spike, pommel, grip with collars, shaft, head collar
    prism(m, w, 0.0, 6.0, 0.0, 3.0, 'trim')
    prism(m, w, 6.0, 10.0, 4.4, 4.4, 'frame')
    prism(m, w, 10.0, 12.0, 4.4, 3.3, 'trim')
    prism(m, w, 12.0, 58.0, 3.3, 3.3, 'grip')
    prism(m, w, 58.0, 61.0, 3.3, 4.8, 'trim'); prism(m, w, 61.0, 64.0, 4.8, 2.9, 'trim')
    prism(m, w, 64.0, H - 22.0, 2.9, 2.9, 'shaft')
    prism(m, w, H - 22.0, H - 17.0, 2.9, 6.0, 'trim'); prism(m, w, H - 17.0, H - 9.0, 6.0, 4.5, 'trim')
    # head: centre block, necks, two framed striking blocks with studs and fins, top spike, centre bosses - built round the head
    # centre and scaled by HEAD (the reference's heads are big for the haft)
    w0 = w; w = lambda x, y, z: w0(x * HEAD, H + (y - H) * HEAD, z * HEAD)
    chamfer_box(m, w, (0, H, 0), (8, 9, 9), 1.6, lambda k, s: 'centre' if k == 2 else 'frame')
    for sx in (-1, 1):
        chamfer_box(m, w, (sx * 10.0, H, 0), (2.2, 6.5, 6.5), 0.8, lambda k, s: 'dark')
        cx = sx * 23.0
        chamfer_box(m, w, (cx, H, 0), (11, 11, 11), 2.4, lambda k, s: 'panel')
        for k, s_ in ((0, sx), (2, 1), (2, -1), (1, 1), (1, -1)):
            if k == 0: bc = (cx + sx * 11, H, 0)
            elif k == 2: bc = (cx, H, s_ * 11)
            else: bc = (cx, H + s_ * 11, 0)
            pyramid(m, w, bc, k, s_ if k else sx, 2.2, 2.0, 'stud')
        for sy in (-1, 1):                                       # fins at the outer end, top and bottom
            pyramid(m, w, (cx + sx * 7.5, H + sy * 11, 0), 1, sy, 3.2, 7.0, 'frame', half2=1.6)
    pyramid(m, w, (0, H + 9, 0), 1, 1, 4.0, 9.0, 'trim')             # spike on the top of the centre block
    for s_ in (-1, 1): pyramid(m, w, (0, H, s_ * 9), 2, s_, 3.6, 3.0, 'stud')   # the bosses
    P = np.array(m.P, np.float32); N = np.array(m.N, np.float32); UV = np.array(m.UV, np.float32)
    return np.c_[P, N, UV].astype(np.float32), np.array(m.T, np.uint16).reshape(-1)

def save_dds(arr, path):
    G.save_dds(arr, path)

def generate(outdir, scheme):
    tmpl, butt, d, e, f, L = frame()
    vb, idx = build(butt, d, e, f, L)
    name = NAMES[scheme]
    o0 = dict(tmpl['objs'][0]); o0.update(name=name, prim=0, vb=vb, idx=idx,
                                          mat=smfw.mat_set(o0['mat'], name=name, tex={0: name + '.BMP', 1: name + '_SPEC.BMP'}))
    objs = [o0]
    for k, (o, s) in enumerate(zip(tmpl['objs'][1:3], (L - 28.0, L + 17.5))):   # trail points: the shaft under the head, the spike
        o = dict(o); v = o['vb'].copy(); c = v[:, :3].mean(0); v[:, :3] += (butt + d * s) - c; o.update(vb=v, parent=name); objs.append(o)
    m = dict(head=tmpl['head'], objs=objs, bbox=None)
    os.makedirs(outdir, exist_ok=True)
    data = smfw.write(m); assert smfw.write(smfw.read(data)) == data
    open(os.path.join(outdir, name + '.SMFX'), 'wb').write(data)
    col, spec = paint(scheme)
    save_dds(col, os.path.join(outdir, name + '.dds')); save_dds(spec, os.path.join(outdir, name + '_SPEC.dds'))
    return m, col, spec

def objs_for_render(m, col, spec):
    o = m['objs'][0]
    return [dict(verts=o['vb'][:, :3].astype(float), nrm=o['vb'][:, 3:6].astype(float), uvs=o['vb'][:, 6:8], tris=smfw.tris(o),
                 tex=np.dstack([col, np.ones(col.shape[:2])]).astype(np.float32), spec=spec.astype(np.float32))]

def item_picture(m, col, spec, path):
    """Barracks item picture E_HS_RP_R<variant>.dds: the hammer on black, 128 x 128 DXT1 (as the game's e_hs_rp_r00-04)"""
    import render_s as RS
    from PIL import ImageEnhance
    tmpl, butt, d, e, f, L = frame(); a = math.radians(32)       # as the game's pictures: head up, the haft slanting down-left
    Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); R = Rz @ np.array([e, d, f])
    o = objs_for_render(m, col, spec); o[0]['verts'] = (o[0]['verts'] - butt) @ R.T; o[0]['nrm'] = o[0]['nrm'] @ R.T
    v = o[0]['verts']; c = (v.min(0) + v.max(0)) / 2; r = max(np.ptp(v[:, 0]), np.ptp(v[:, 1])) / 2
    im = RS.render(o, 512, 512, 15, 10, (c, r * 0.98), bg=(0, 0, 0), ss=2).resize((128, 128), Image.LANCZOS)
    im = ImageEnhance.Brightness(im).enhance(1.25); os.makedirs(os.path.dirname(path), exist_ok=True); im.save(path, pixel_format='DXT1')

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('outdir'); ap.add_argument('--preview'); ap.add_argument('--item')
    ap.add_argument('--data1', help="the game's data1.dat: Rupert's hammer textures for the weathering (Test 58); without it the clean look")
    a = ap.parse_args(); DATA1 = a.data1
    res = {s: generate(a.outdir, s) for s in ('gold', 'black')}
    if a.item:                                                  # E_HS_RP_R20032 (silver & gold), ..20033 (black & gold)
        item_picture(*res['gold'], a.item)
        item_picture(*res['black'], a.item.replace('20032', '20033'))
    if a.preview:
        import render_s as RS
        tiles = []
        tmpl, butt, d, e, f, L = frame()
        Rm = np.array([e, d, f])                                    # preview only: shaft up the screen, head on top
        for s in ('gold', 'black'):
            o = objs_for_render(*res[s]); o[0]['verts'] = (o[0]['verts'] - butt) @ Rm.T; o[0]['nrm'] = o[0]['nrm'] @ Rm.T
            v = o[0]['verts']; c = (v.min(0) + v.max(0)) / 2; r = np.linalg.norm(v.max(0) - v.min(0)) / 2
            tiles.append(RS.render(o, 420, 560, 20, 10, (c, r * 1.12), ss=2))
            tiles.append(RS.render(o, 420, 560, 70, 25, (np.array([0, L, 0.0]), 30.0), ss=2))
        W = sum(t.size[0] for t in tiles); sh = Image.new('RGB', (W, 560))
        x = 0
        for t in tiles: sh.paste(t, (x, 0)); x += t.size[0]
        sh.save(a.preview)
    print({s: (len(r[0]['objs'][0]['vb']), len(r[0]['objs'][0]['idx']) // 3) for s, r in res.items()})
