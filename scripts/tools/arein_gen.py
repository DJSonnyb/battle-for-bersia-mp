#!/usr/bin/env python3
"""USER 2026-12-16 11:09 / 15:46: three new looks for the allied (light) elves from the user's renders - "Arein Soldier Armor"
(steel / blue-grey, a cape), "Arein Captain Armor" (its gold palette swap) and "Arein High Elf Armor" (slim golden lamellar over
black robes, a crested helm) - on the existing female elves (Elf Warrior: Human Elf Leader body, C_HUMAN_ELF_LEADER.SAF; Elf
Archer: Elf body, C_ELF.SAF). "Build them as cleanly as possible - double checking for clipping issues ... if you need a cape
reference - Gerald himself has a cape which changes with team color too ... where possible use high res textures/metal".

  Geometry (built once in the light-elf bind pose, C_HL_E00 / C_HUMAN_ELF_LEADER.SAF; the Archer copies re-bound per bone):
    obj 0 cape   - team material (the first _TEAM material takes <group>_<n>.dds, as Gerald's C_GP_GR_1): a grid hanging from
                   the back of the shoulders, every vertex on one of 12 new cape bones AR_Cape<c><k> (3 chains x 4) that are
                   appended to both elf skeletons and simulated per motion (arein_cape.py: verlet, the body as capsules, air
                   drag at the gait speed, the ground); the top row on Bip01 Spine2; a lining (back faces).
    obj 1 body   - C_HL_E00's body without the arm cloths (BoxBone_L/R), the shoulder cape, the braid, the back tail and the
                   head under the helm; repainted (undersuit, robe panels, face kept).
    obj 2 limbs  - C_HL_E00's gloves / boots, own (non-team) material, repainted leather.
    obj 3 armour - new geometry, one 2048 atlas: cuirass (convex hull of the torso per height + an offset, per-vertex bone of
                   the nearest body vertex), gorget, pauldrons (3 leaf-edged lames), vambraces, hip plates (top on the pelvis,
                   tips on the thigh of their side), helm (open face, crest).
"""
import sys, os, io, math, struct, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); sys.path.insert(0, HERE)
import pack, saf, smfw
from scipy.spatial import ConvexHull, cKDTree

AW = 1024                       # armour atlas layout units (painted at AW_OUT)
AW_OUT = 2048
TEXPACK = os.path.join(ROOT, 'assets', 'src', 'texpack')

def vbones(o):
    b = np.zeros(len(o['vb']), int); b[o['w']['v']] = o['w']['b']; return np.array([o['bones'][i] for i in b])

class Mesh:
    def __init__(s): s.P = []; s.N = []; s.UV = []; s.B = []; s.T = []; s.part = []; s.edge = []; s.outer = []; s.cur = 'x'
    def v(s, p, n, uv, bone):
        s.P.append(np.asarray(p, float)); n = np.asarray(n, float); s.N.append(n / (np.linalg.norm(n) + 1e-12))
        s.UV.append((uv[0] / AW, uv[1] / AW)); s.B.append(bone); s.part.append(s.cur); s.edge.append(False); s.outer.append(True); return len(s.P) - 1
    def tri(s, a, b, c, out):
        P = s.P; cr = np.cross(P[b] - P[a], P[c] - P[a])
        s.T.append((a, b, c) if cr @ out >= 0 else (a, c, b))
    def grid(s, pts, nrm, uvs, bones, back=None, inset=0.18):
        """pts / nrm (R, C, 3), uvs (R, C, 2) in layout pixels, bones [R][C]; back = layout rect for the inner side (thin parts)"""
        R_, C_ = pts.shape[:2]; idx = np.zeros((R_, C_), int)
        for i in range(R_):
            for j in range(C_):
                idx[i, j] = s.v(pts[i, j], nrm[i, j], uvs[i, j], bones[i][j]); s.edge[idx[i, j]] = i in (0, R_ - 1) or j in (0, C_ - 1)
        for i in range(R_ - 1):
            for j in range(C_ - 1):
                o = nrm[i, j] + nrm[i + 1, j + 1] + nrm[i + 1, j] + nrm[i, j + 1]
                s.tri(idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], o); s.tri(idx[i, j], idx[i + 1, j + 1], idx[i, j + 1], o)
        if back is not None:
            x0, y0, x1, y1 = back; bi = np.zeros((R_, C_), int)
            for i in range(R_):
                for j in range(C_):
                    bi[i, j] = s.v(pts[i, j] - nrm[i, j] * inset, -nrm[i, j],
                                   (x0 + (x1 - x0) * j / max(C_ - 1, 1), y0 + (y1 - y0) * i / max(R_ - 1, 1)), bones[i][j])
                    s.outer[bi[i, j]] = False
            for i in range(R_ - 1):
                for j in range(C_ - 1):
                    o = -(nrm[i, j] + nrm[i + 1, j + 1] + nrm[i + 1, j] + nrm[i, j + 1])
                    s.tri(bi[i, j], bi[i + 1, j], bi[i + 1, j + 1], o); s.tri(bi[i, j], bi[i + 1, j + 1], bi[i, j + 1], o)
        return idx
    def arrays(s):
        return np.array(s.P), np.array(s.N), np.array(s.UV), list(s.B), np.array(s.T)

def smooth_normals(P):
    """grid normals from the surface (R, C, 3) - not used for the outward sign"""
    du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0); n = np.cross(du, dv)
    return n / (np.linalg.norm(n, axis=2, keepdims=True) + 1e-12)

# ================================================================== the base body: what goes, what stays
TP_REF = '/home/claude/work/texpack/KuF_Universal_texture_pack_v0.9/Data/Units/'
def texture_e00():
    p = os.path.join(TEXPACK, 'C_HL_E00_body.dds')
    return np.asarray(Image.open(p).convert('RGB')).astype(float) / 255
def tri_class(o, tex):
    """per triangle: green (the dress cloth), gold, skin, dark, hair, other - the texture's median colour over 7 points"""
    import colorsys
    T = smfw.tris(o); uv = o['vb'][:, 6:8]; R = tex.shape[0]; bn = vbones(o); out = []
    ws = [(1 / 3, 1 / 3, 1 / 3), (.6, .2, .2), (.2, .6, .2), (.2, .2, .6), (.45, .45, .1), (.45, .1, .45), (.1, .45, .45)]
    for t in T:
        P = uv[t]; cs = []
        for w in ws:
            p = w[0] * P[0] + w[1] * P[1] + w[2] * P[2]; cs.append(tex[int(np.clip(p[1] * R, 0, R - 1)), int(np.clip(p[0] * R, 0, R - 1))])
        h, s_, v_ = colorsys.rgb_to_hsv(*np.median(np.array(cs), 0)); b = bn[t[0]]
        if 'Ponytail' in b: k = 'hair'
        elif s_ > 0.35 and 0.16 < h < 0.40 and v_ < 0.85: k = 'green'
        elif v_ < 0.18: k = 'dark'
        elif h < 0.11 and s_ > 0.25: k = 'skin'
        elif 0.10 <= h <= 0.17 and s_ > 0.35 and v_ > 0.5: k = 'gold'
        else: k = 'other'
        out.append(k)
    return T, np.array(out)
SHOULDER_CAPE_BONES = ['Bip01 L Clavicle', 'Bip01 R Clavicle', 'Bip01 L UpperArm', 'Bip01 R UpperArm']
def body_parts(o, tex):
    """triangle masks: wings, shoulder cape, braid, back tail, drape (front robe panel), back skirt"""
    T, cls = tri_class(o, tex); bn = vbones(o); v = o['vb'][:, :3]
    b0 = np.array([bn[t[0]] for t in T]); cz = v[T, 2].mean(1); cy = v[T, 1].mean(1)
    cloth = (cls == 'green') | (cls == 'gold')
    parts = dict(
        wing=np.isin(b0, ['BoxBone_L', 'BoxBone_R']),
        shoulder=cloth & (np.isin(b0, SHOULDER_CAPE_BONES) | (np.isin(b0, ['Bip01 Spine2', 'Bip01 Spine1']) & (cz < -3))),
        braid=np.char.startswith(b0.astype(str), 'Bip01 Ponytail'),
        drape=np.isin(b0, ['BoxBone01', 'BoxBone02', 'BoxBone03']),
        tail=(b0 == 'Bip01 Pelvis') & (cz < -4) & (cy < 80),
        head=(b0 == 'Bip01 Head'))
    return T, cls, b0, parts

# ================================================================== cuirass
CUIR_COLS = 72
PAUL_CAP = 1.7                    # largest pauldron column scale (arein_male: 2.4 - the male's broad shoulders)
CUIR_OFF = 0.6                    # USER 16:49 ("too bulky ... elves are meant to be more sleek, slim, slender"): close to the body (was 1.6)
# ---- body profile (USER 2026-12-16 18:07, the Arein High Knights: the same armour on the male elf): every height below is the light
# elf's; Y() maps it to the body being dressed (piecewise linear through the skeleton's joints), XS scales the few fixed widths,
# NECK_Z / HIP_Z are the neck / hip centre depths. The light elf: identity.
YMAP = None; XS = 1.0; NECK_Z = 0.8; HIP_Z = 1.5; ZOFF = 0.0
def Y(y): return float(y) if YMAP is None else float(np.interp(y, YMAP[0], YMAP[1]))
def Yinv(y): return y if YMAP is None else np.interp(y, YMAP[1], YMAP[0])
CUIR_TOP = 142.0                  # the wall's top (the shoulder slope / gorget above)
GORGET = (147.0, 5.9, 150.4)      # gorget ring: height of its foot, radius, top
def cuir_bottom(t):
    """lower edge height round the body: a point at the front (92), 98.5 at the sides, 96 behind"""
    c = math.cos(t)
    return Y(101.0 - 7.5 * max(0.0, c) ** 4 - 2.0 * max(0.0, -c) ** 2)    # USER 16:49: higher at the sides - the slim waist shows
def slice_points(v, T, y):
    pts = []
    p = v[T]
    ya = p[:, :, 1] - y
    for a, b in ((0, 1), (1, 2), (2, 0)):
        m = ya[:, a] * ya[:, b] < 0
        f = (ya[m, a] / (ya[m, a] - ya[m, b]))[:, None]
        pts.append(p[m, a] + (p[m, b] - p[m, a]) * f)
    return np.concatenate(pts) if pts else np.zeros((0, 3))
def polar_hull(pts2, cz, ths, off):
    """radius of the convex hull of pts2 (x, z) round (0, cz) at the angles ths (0 = front +z, +pi/2 = +x), plus off"""
    h = ConvexHull(pts2); poly = pts2[h.vertices]
    c = np.array([0.0, cz]); r = np.zeros(len(ths))
    for i, t in enumerate(ths):
        d = np.array([math.sin(t), math.cos(t)]); best = 0.0
        for k in range(len(poly)):
            a = poly[k] - c; b = poly[(k + 1) % len(poly)] - c; e = b - a
            den = d[0] * (-e[1]) - d[1] * (-e[0])
            if abs(den) < 1e-12: continue
            s_ = (a[0] * (-e[1]) - a[1] * (-e[0])) / den; u = (d[0] * a[1] - d[1] * a[0]) / den
            if s_ > 0 and -1e-9 <= u <= 1 + 1e-9: best = max(best, s_)
        r[i] = best + off
    return r
def torso_field(v, T_core, y0=None, y1=None, step=1.0):
    y0 = Y(89.0) if y0 is None else y0; y1 = Y(CUIR_TOP) if y1 is None else y1
    """hull radius R[y, theta] and centre CZ[y] on a 1-unit height grid"""
    ys = np.arange(y0, y1 + 1e-6, step); ths = np.linspace(-math.pi, math.pi, CUIR_COLS + 1)   # seam at the back
    R = np.zeros((len(ys), len(ths))); CZ = np.zeros(len(ys))
    for i, y in enumerate(ys):
        pts = np.r_[slice_points(v, T_core, y - 0.5), slice_points(v, T_core, y), slice_points(v, T_core, y + 0.5)][:, [0, 2]]
        cz = (pts[:, 1].min() + pts[:, 1].max()) / 2; CZ[i] = cz
        hull = polar_hull(pts, cz, ths, 0.0)
        # USER 16:49 (slim): follow the body itself - the hull only bridges hollows up to 1 unit deep (no bulk at the sides / back)
        ang = np.arctan2(pts[:, 0], pts[:, 1] - cz); rad = np.hypot(pts[:, 0], pts[:, 1] - cz); rb = np.zeros(len(ths))
        for j, t in enumerate(ths):
            d = np.abs(((ang - t + math.pi) % (2 * math.pi)) - math.pi); k = d < math.radians(7)
            rb[j] = rad[k].max() if k.any() else hull[j]
        from scipy.ndimage import maximum_filter1d as _mf
        rb = _mf(rb, 3, mode='wrap')
        R[i] = np.minimum(hull, rb + 1.0) + CUIR_OFF
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    CZ = gaussian_filter1d(CZ, 3.0, mode='nearest')
    Rm = maximum_filter1d(R, 5, axis=0, mode='nearest')
    Rs = gaussian_filter1d(Rm, 2.0, axis=0, mode='nearest'); R = np.maximum(Rs, Rm)
    R[:, -1] = R[:, 0]
    return ys, ths, R, CZ
def cuirass_grid(field, nrows=24, ncap=5):
    """wall rows from the lower edge to CUIR_TOP, then the shoulder slope to the gorget foot; (P (R, C, 3), N, row heights f)"""
    ys, ths, R, CZ = field
    def at(y, j):
        i = np.clip((y - ys[0]) / (ys[1] - ys[0]), 0, len(ys) - 1.001); i0 = int(i); f = i - i0
        r = R[i0, j] * (1 - f) + R[i0 + 1, j] * f; cz = CZ[i0] * (1 - f) + CZ[i0 + 1] * f; return r, cz
    rows = []
    for i in range(nrows):
        f = i / (nrows - 1); row = []
        for j, t in enumerate(ths):
            yb = cuir_bottom(t); ct = Y(CUIR_TOP); y = yb + (ct - yb) * f; r, cz = at(y, j)
            if i == 0: r += 0.25                                          # the lower rim stands out a little
            row.append((r * math.sin(t), y, cz + r * math.cos(t)))
        rows.append(row)
    # shoulder slope: from the wall top to the gorget foot along a quarter ellipse (rounded shoulders)
    gy, gr, _ = gorget(); ct = Y(CUIR_TOP)
    top = np.array(rows[-1]); rt = np.array([at(ct, j)[0] for j in range(len(ths))]); czt = at(ct, 0)[1]
    for k in range(1, ncap + 1):
        a = (math.pi / 2) * k / ncap
        grj = GOR_R if GOR_R is not None else np.full(len(ths), gr)
        rr = grj + (rt - grj) * math.cos(a); yy = ct + (gy - ct) * math.sin(a); cz = czt + (NECK_Z - czt) * math.sin(a)
        rows.append([(rr[j] * math.sin(t), yy, cz + rr[j] * math.cos(t)) for j, t in enumerate(ths)])
    P = np.array(rows)
    N = smooth_normals(P)
    c = np.stack([np.zeros(P.shape[:2]), P[..., 1], np.repeat(np.array([czt] * P.shape[0])[:, None], P.shape[1], 1)], -1)
    if ((P - c) * N).sum(2).mean() < 0: N = -N
    return P, N
def field_at(field, y, th):
    """cuirass radius and centre at height y, angle th (interpolated)"""
    ys, ths, R, CZ = field
    i = np.clip((y - ys[0]) / (ys[1] - ys[0]), 0, len(ys) - 1.001); i0 = int(i); f = i - i0
    j = (((th + math.pi) % (2 * math.pi))) / (2 * math.pi) * (len(ths) - 1); j0 = min(int(j), len(ths) - 2); g = j - j0; j1 = j0 + 1
    r = (R[i0, j0] * (1 - g) + R[i0, j1] * g) * (1 - f) + (R[i0 + 1, j0] * (1 - g) + R[i0 + 1, j1] * g) * f
    return r, CZ[i0] * (1 - f) + CZ[i0 + 1] * f
def gorget(): return (Y(GORGET[0]), GORGET[1] * XS, Y(GORGET[2]))
GOR_R = None    # gorget radius per cuirass column (gorget_fit): the collar of the body under it, + 0.6 (its back is wider than the front)
def gorget_fit(pts, n=CUIR_COLS):
    global GOR_R
    gy, gr, gt = gorget(); ths = np.linspace(-math.pi, math.pi, n + 1)
    q = pts[(pts[:, 1] > gy - 1.5) & (pts[:, 1] < gt + 0.5)]
    ang = np.arctan2(q[:, 0], q[:, 2] - NECK_Z); rad = np.hypot(q[:, 0], q[:, 2] - NECK_Z); R = np.full(len(ths), gr)
    for j, t in enumerate(ths):
        d = np.abs(((ang - t + math.pi) % (2 * math.pi)) - math.pi); k = d < math.radians(12)
        if k.any(): R[j] = max(gr, rad[k].max() + 0.6)
    from scipy.ndimage import maximum_filter1d, gaussian_filter1d
    R = np.maximum(gaussian_filter1d(maximum_filter1d(R, 3, mode='wrap'), 1.5, mode='wrap'), R); R[-1] = R[0]; GOR_R = R
def gorget_grid(n=CUIR_COLS):
    gy, gr, gt = gorget(); ths = np.linspace(-math.pi, math.pi, n + 1); R = GOR_R if GOR_R is not None else np.full(n + 1, gr)
    P = np.array([[((R[j] + dr) * math.sin(t), y, NECK_Z + (R[j] + dr) * math.cos(t)) for j, t in enumerate(ths)] for y, dr in ((gy - 0.6, 0.3), (gy + 1.5, 0.0), (gt, -0.4), (gt + 0.6, -0.9))])
    N = np.array([[(math.sin(t), ny, math.cos(t)) for t in ths] for ny in (-0.3, 0.05, 0.1, 0.8)]); return P, N

# ================================================================== pauldrons
PA0, PA1 = math.radians(-112), math.radians(112)       # round the arm axis (0 = top), open under the arm
LAMES = [(-0.80, 0.20), (0.08, 0.58), (0.46, 0.95)]  # beta ranges of the three lames (overlapping)
def arm_frame(W, side):
    j = W['Bip01 %s UpperArm' % side][3, :3]; a = W['Bip01 %s UpperArm' % side][0, :3]; a = a / np.linalg.norm(a)
    f = np.array([0.0, 0.0, 1.0]); u = np.cross(f, a) if side == 'R' else np.cross(a, f)
    u = u / np.linalg.norm(u); f = np.cross(a, u) if side == 'R' else np.cross(u, a)
    if u[1] < 0: u = -u
    if f[2] < 0: f = -f
    return j, a, u, f
PAUL_NA = 30
def fit_pauldron(pts, W, side, base=(5.2, 3.5, 5.8), out=0.4, up=0.2):   # USER 16:49: slim, close to the shoulder
    """ellipsoid round the shoulder; its scale per column round the arm (alpha) so the points (body + cuirass near the
    shoulder) in that column are inside: the pauldron bulges only where the chest / back needs it"""
    base = tuple(b * XS for b in base); out *= XS; up *= XS                  # (the male elf: his broader shoulders)
    j, a, u, f = arm_frame(W, side); C = j + a * out + u * up
    d = pts - C; pa, pu, pf = d @ a, d @ u, d @ f
    near = np.linalg.norm(d, axis=1) < 13.0
    beta = np.arctan2(pa / base[0], np.hypot(pu / base[1], pf / base[2])); alpha = np.arctan2(pf / base[2], pu / base[1])
    inside = near & (beta > LAMES[0][0] - 0.1) & (beta < LAMES[-1][1])
    rn = np.sqrt((pa / base[0]) ** 2 + (pu / base[1]) ** 2 + (pf / base[2]) ** 2)
    als = PA0 + (PA1 - PA0) * np.arange(PAUL_NA + 1) / PAUL_NA; k = np.ones(len(als))
    for i, al in enumerate(als):
        sel = inside & (np.abs(alpha - al) < math.radians(14))
        if sel.any(): k[i] = max(1.0, rn[sel].max() * 1.06)
    from scipy.ndimage import maximum_filter1d, gaussian_filter1d
    k = gaussian_filter1d(maximum_filter1d(k, 3, mode='nearest'), 1.2, mode='nearest')
    k = np.minimum(k, PAUL_CAP)                # only the columns that need it (the front, over the cuirass's corner)
    print('pauldron', side, 'scale %.2f..%.2f' % (k.min(), k.max()))
    return C, a, u, f, base, k
SINK_RN = 0.9   # arein_male: the cuirass under a pauldron is pulled into 0.9 of its fitted surface
def sink_under(P, N, fits):
    """cuirass grid points under a pauldron (inside its lame range round the arm, out to 1.8 x its fitted surface) pulled towards
    the pauldron's centre to SINK_RN of its surface, feathered at the pauldron's edges and outwards (no step below its rim)"""
    P = P.copy(); flat = P.reshape(-1, 3)
    for C, a, u, f, base, k in fits:
        d = flat - C; pa, pu, pf = d @ a, d @ u, d @ f
        beta = np.arctan2(pa / base[0], np.hypot(pu / base[1], pf / base[2])); alpha = np.arctan2(pf / base[2], pu / base[1])
        als = PA0 + (PA1 - PA0) * np.arange(PAUL_NA + 1) / PAUL_NA; kk = np.interp(alpha, als, k)
        rn = np.sqrt((pa / base[0]) ** 2 + (pu / base[1]) ** 2 + (pf / base[2]) ** 2) / kk
        def ramp(x, e0, e1): return np.clip((x - e0) / (e1 - e0), 0, 1)
        w = ramp(beta, LAMES[0][0] - 0.05, LAMES[0][0] + 0.2) * ramp(-beta, -LAMES[-1][1] - 0.05, -LAMES[-1][1] + 0.3)
        w *= ramp(alpha, PA0, PA0 + 0.35) * ramp(-alpha, -PA1, -PA1 + 0.35) * ramp(-rn, -1.8, -1.4)
        tgt = C + d * np.minimum(1.0, SINK_RN / np.maximum(rn, 1e-6))[:, None]
        flat += (tgt - flat) * w[:, None]
    return P
def leaf_edge(al, n=5, amp=0.16):
    """lower edge of a lame: pointed leaf tips (n across the lame), 0..amp"""
    x = (al - PA0) / (PA1 - PA0) * n
    return amp * (1 - np.abs((x % 1.0) * 2 - 1))
def pauldron(m, fit, side, rect, back):
    C, a, u, f, (ra0, ru0, rf0), ks = fit
    NA, NB = PAUL_NA, 6; x0, y0, x1, y1 = rect
    for k, (b0, b1) in enumerate(LAMES):
        bone = 'Bip01 %s %s' % (side, 'Clavicle' if k == 0 and BASE != 'male' else 'UpperArm')   # male (USER 19:18 clipping): all three
                                                     # lames on the arm - the clavicle's top lame and the arm's crossed in Gerald's swings
        grow = 1 + 0.05 * k
        P = np.zeros((NB, NA + 1, 3)); N = np.zeros_like(P); UV = np.zeros((NB, NA + 1, 2))
        for jj in range(NA + 1):
            al = PA0 + (PA1 - PA0) * jj / NA; tip = leaf_edge(al, 5 + k); ra, ru, rf = ra0 * ks[jj], ru0 * ks[jj], rf0 * ks[jj]
            for i in range(NB):
                fi = i / (NB - 1); be = b0 + (b1 + tip - b0) * fi
                lip = 1 + 0.06 * fi ** 2
                q = a * ra * grow * lip * math.sin(be) + math.cos(be) * (u * ru * grow * lip * math.cos(al) + f * rf * grow * lip * math.sin(al))
                P[i, jj] = C + q
                N[i, jj] = a * math.sin(be) / ra + math.cos(be) * (u * math.cos(al) / ru + f * math.sin(al) / rf)
                UV[i, jj] = (x0 + (x1 - x0) * jj / NA, y0 + (y1 - y0) * (k + fi) / len(LAMES))
        m.grid(P, N, UV, [[bone] * (NA + 1)] * NB, back=back)

# ================================================================== vambraces
def vambrace(m, pts, W, side, rect, back):
    """elliptic tube round the forearm (body + glove points) from below the elbow to the wrist, an elbow flare"""
    j = W['Bip01 %s Forearm' % side][3, :3]; e = W['Bip01 %s Hand' % side][3, :3]
    a, u, w, L = ellipse_frame(j, e)
    d = pts - j; t = d @ a; sel = (t > 2) & (t < L + 1); q = d[sel]; tq = t[sel]
    pu, pw = q @ u, q @ w
    NT, NR = 28, 7; ths = np.linspace(0, 2 * math.pi, NT + 1); x0, y0, x1, y1 = rect
    ts = np.linspace(4.0, L - 0.5, NR)
    P = np.zeros((NR, NT + 1, 3)); N = np.zeros_like(P); UV = np.zeros((NR, NT + 1, 2))
    for i, tt in enumerate(ts):
        near = np.abs(tq - tt) < 3.0
        for jj, th in enumerate(ths):
            dirv = math.cos(th) * u + math.sin(th) * w
            r = max(((q[near] @ dirv) if near.any() else np.array([3.5])).max(), 2.9) + 0.4
            fl = 1.0 + 0.06 * (1 - i / (NR - 1)) ** 2                    # wider at the elbow end
            P[i, jj] = j + a * tt + dirv * r * fl; N[i, jj] = dirv
            UV[i, jj] = (x0 + (x1 - x0) * jj / NT, y0 + (y1 - y0) * i / (NR - 1))
    from scipy.ndimage import uniform_filter1d
    m.grid(P, N, UV, [['Bip01 %s Forearm' % side] * (NT + 1)] * NR, back=back)

# ================================================================== hip plates (tassets)
TASSETS = [(0.42, 0.27, 97.0, 58.0), (-0.42, 0.27, 97.0, 58.0), (1.25, 0.28, 99.5, 66.0), (-1.25, 0.28, 99.5, 66.0),
           (2.25, 0.28, 98.5, 70.0), (-2.25, 0.28, 98.5, 70.0)]   # USER 16:49: slender leaves   # (centre angle, half width, top, tip) - front, side, back
TASSET_HANG = 93.0
TASSET_SIDE = False   # arein_male (USER 19:18 clipping): each plate's hanging rows on ITS side's thigh - per vertex (|x| < 2.5 on the
                      # pelvis) tore the inner columns away in Gerald's wide stances
def hip_radius(v, T, y, th, cz):
    pts = np.r_[slice_points(v, T, y - 1), slice_points(v, T, y), slice_points(v, T, y + 1)][:, [0, 2]]
    if len(pts) < 3: return 10.0
    return float(polar_hull(pts, cz, [th], 0.0)[0])
def tassets(m, v, T_hip, rect, back, which=None, cz=None, off=1.0, field=None):
    cz = HIP_Z if cz is None else cz
    x0, y0, x1, y1 = rect; NC, NR = 9, 9
    for n, (tc, hw, yt, yb) in enumerate(TASSETS):
        yt, yb = Y(yt), Y(yb)
        if which is not None and n not in which: continue
        P = np.zeros((NR, NC, 3)); N = np.zeros_like(P); UV = np.zeros((NR, NC, 2)); B = []
        yt = min(yt, cuir_bottom(tc) + 1.0)                                # only a small overlap under the cuirass rim (the plates swing)
        for i in range(NR):
            f = i / (NR - 1); y = yt + (yb - yt) * f
            width = hw * (1 - 0.85 * max(0, f - 0.55) / 0.45)            # leaf: the lower part narrows to a point
            row = []
            for jj in range(NC):
                g = jj / (NC - 1) * 2 - 1; th = tc + g * width
                r = hip_radius(v, T_hip, y, th, cz) + off + 0.5 * f + 0.35 * (1 - g * g)
                if field is not None and y > cuir_bottom(th) - 1.5:          # under the cuirass's rim: tucked inside it
                    rc, czc = field_at(field, y, th); r = min(r, rc - 1.2 - (czc - cz) * math.cos(th))
                p = np.array([r * math.sin(th), y, cz + r * math.cos(th)])
                P[i, jj] = p; N[i, jj] = (math.sin(th), 0.18, math.cos(th))
                UV[i, jj] = (x0 + (x1 - x0) * jj / (NC - 1), y0 + (y1 - y0) * f)
                if TASSET_SIDE: row.append('Bip01 Pelvis' if y >= Y(TASSET_HANG) else ('Bip01 L Thigh' if tc < 0 else 'Bip01 R Thigh'))
                else: row.append('Bip01 Pelvis' if y >= Y(TASSET_HANG) or abs(p[0]) < 2.5 else ('Bip01 L Thigh' if p[0] < 0 else 'Bip01 R Thigh'))
            B.append(row)
        m.grid(P, N, UV, B, back=back)

# ================================================================== helm
HELM_C = np.array([0.0, 163.0, 2.6]); HELM_R = (9.4, 13.4, 11.3)     # USER 16:49: narrower, taller    # dome centre, radii x / y / z
HB = (0.55, 0.95, 2.5, 3.3, -9.5)   # face opening half-width, cheek-guard edge end (rad), brow / guard top / jaw heights round HELM_C
def helm_bottom(t):
    """lower edge height round the head (t = 0 front): the brow (light elf 165.5) over the face, cheek guards to the jaw (153.5),
    the nape 151.5 - relative to the helm centre (HELM_C, set from the head bone for each body)"""
    hc = HELM_C[1]; d = abs(((t + math.pi) % (2 * math.pi)) - math.pi)              # 0 front .. pi back
    a0, a1, br, gt, jw = HB
    if d < a0: return hc + br + 0.8 * (d / a0) ** 2                     # brow arch
    if d < a1: return hc + gt + (jw - gt) * ((d - a0) / (a1 - a0)) ** 0.6   # down the cheek guard's front edge
    if d < 1.9: return hc + jw
    return hc + jw - 2.0 * min(1.0, (d - 1.9) / 0.5)
# USER 16:58 ("the helmet still looks a bit too bulky ... it should really fit the profile, almost like it's tailor-made"): the helm
# is a shrink-wrap of the head - its radius in every direction from HELM_C is the head's (hair included, the ears left out and
# removed: under the cheek guards) + HELM_OFF, smoothed
HELM_OFF = 0.75
HELM_FIT = {}
EAR = (7.3, -7.5, 3.5, -6.1, 1.9)   # |x| above, y / z bands round HELM_C
def is_ear(p): return abs(p[0]) > EAR[0] and HELM_C[1] + EAR[1] < p[1] < HELM_C[1] + EAR[2] and HELM_C[2] + EAR[3] < p[2] < HELM_C[2] + EAR[4]
def helm_fit(head_pts, NT=64, NP=40):
    from scipy.ndimage import gaussian_filter, maximum_filter
    cx, cy, cz = HELM_C
    ths = np.linspace(0, 2 * math.pi, NT + 1); phs = np.linspace(0, math.radians(150), NP)
    d = head_pts - HELM_C; r = np.linalg.norm(d, axis=1); u = d / r[:, None]
    R = np.zeros((NP, NT + 1))
    for i, ph in enumerate(phs):
        for j, t in enumerate(ths):
            dirv = np.array([math.sin(ph) * math.sin(t), math.cos(ph), math.sin(ph) * math.cos(t)])
            k = u @ dirv > math.cos(math.radians(9))
            R[i, j] = r[k].max() if k.any() else 0.0
    # holes (no head there): the neighbours' radius
    for _ in range(6):
        z = R <= 0
        if not z.any(): break
        R[z] = maximum_filter(R, size=3, mode='wrap')[z]
    Rm = maximum_filter(R, size=(3, 3), mode='wrap')
    Rs = gaussian_filter(Rm, (2.0, 2.0), mode='wrap'); R = np.maximum(Rs, R - 0.35) + HELM_OFF   # smooth: the hair's lumps do not show
    R[:, -1] = R[:, 0]
    HELM_FIT.update(ths=ths, phs=phs, R=R)
def helm_r(t, ph):
    ths, phs, R = HELM_FIT['ths'], HELM_FIT['phs'], HELM_FIT['R']
    j = (t % (2 * math.pi)) / (2 * math.pi) * (len(ths) - 1); j0 = min(int(j), len(ths) - 2); g = j - j0
    i = np.clip(ph / phs[-1] * (len(phs) - 1), 0, len(phs) - 1.001); i0 = int(i); f = i - i0
    return (R[i0, j0] * (1 - g) + R[i0, j0 + 1] * g) * (1 - f) + (R[i0 + 1, j0] * (1 - g) + R[i0 + 1, j0 + 1] * g) * f
def helm_pt(t, ph):
    r = helm_r(t, ph); return HELM_C + r * np.array([math.sin(ph) * math.sin(t), math.cos(ph), math.sin(ph) * math.cos(t)])
def helm_end(t):
    """polar angle where the shrink-wrapped surface reaches the lower edge height"""
    yb = helm_bottom(t); lo, hi = 0.0, HELM_FIT['phs'][-1]
    for _ in range(30):
        mid = (lo + hi) / 2
        if helm_pt(t, mid)[1] > yb: lo = mid
        else: hi = mid
    return (lo + hi) / 2
def helm(m, rect, cap_rect, lining_rect, crest_rect, crest='ridge', bone='Bip01 Head'):
    NT, NY = 64, 14; ths = np.linspace(0, 2 * math.pi, NT + 1); x0, y0, x1, y1 = rect
    cx, cy, cz = HELM_C; PH0 = math.radians(6)
    P = np.zeros((NY, NT + 1, 3)); UV = np.zeros((NY, NT + 1, 2))
    for j, t in enumerate(ths):
        pe = helm_end(t)
        for i in range(NY):
            f = i / (NY - 1); ph = PH0 + (pe - PH0) * f
            P[i, j] = helm_pt(t, ph)
            tm = t if t <= math.pi else 2 * math.pi - t
            UV[i, j] = (x0 + (x1 - x0) * tm / math.pi, y0 + (y1 - y0) * f)
    N = smooth_normals(P)
    if ((P - HELM_C) * N).sum(2).mean() < 0: N = -N
    m.grid(P, N, UV, [[bone] * (NT + 1)] * NY, back=lining_rect, inset=0.35)
    # top cap (a fan over the pole)
    top = P[0]; c0 = helm_pt(0.0, 0.0)
    ci = m.v(c0, (0, 1, 0), ((cap_rect[0] + cap_rect[2]) / 2, (cap_rect[1] + cap_rect[3]) / 2), bone)
    ring = [m.v(top[j], (0, 1, 0), (cap_rect[0] + (cap_rect[2] - cap_rect[0]) * (0.5 + 0.5 * math.sin(ths[j])), cap_rect[1] + (cap_rect[3] - cap_rect[1]) * (0.5 - 0.5 * math.cos(ths[j]))), bone) for j in range(NT + 1)]
    for j in range(NT): m.tri(ci, ring[j], ring[j + 1], np.array([0, 1.0, 0]))
    ax, ay, az = HELM_R
    # crest: a fin along the middle, front to back, standing out of the dome
    xs0, ys0, xs1, ys1 = crest_rect
    if crest:
        prof = []
        pf = helm_end(0.0) * 0.86; pb = helm_end(math.pi) * 0.55
        for k in range(25):
            a_ = -pf + (pf + pb) * k / 24                                # signed polar angle: front (-) over the top to the back (+)
            base = helm_pt(0.0 if a_ < 0 else math.pi, abs(a_))
            nrm = base - HELM_C; nrm[0] = 0; nrm /= np.linalg.norm(nrm)
            if crest == 'ridge': h = 0.6 + 1.6 * math.exp(-((k - 4) / 2.5) ** 2)          # a low ridge, a small spike above the brow
            else: h = 0.8 + 3.6 * math.sin(math.pi * min(1, k / 20)) ** 0.8 * (1 - 0.3 * k / 24)   # swept crest (High Elf)
            prof.append((base - nrm * 0.4, base + nrm * h, nrm))
        for sgn in (1, -1):
            Pc = np.array([[b for b, t_, n in prof], [t_ for b, t_, n in prof]])
            Pc[..., 0] += sgn * 0.45
            Nc = np.zeros_like(Pc); Nc[..., 0] = sgn
            UVc = np.array([[(xs0 + (xs1 - xs0) * k / 24, ys1) for k in range(25)], [(xs0 + (xs1 - xs0) * k / 24, ys0) for k in range(25)]])
            m.grid(Pc.transpose(0, 1, 2), Nc, UVc, [[bone] * 25] * 2)
        # top edge of the fin
        Pt = np.array([[t_ + np.array([0.45, 0, 0]) for b, t_, n in prof], [t_ - np.array([0.45, 0, 0]) for b, t_, n in prof]])
        Nt = np.array([[n for b, t_, n in prof]] * 2)
        UVt = np.array([[(xs0 + (xs1 - xs0) * k / 24, ys0) for k in range(25)]] * 2)
        m.grid(Pt, Nt, UVt, [[bone] * 25] * 2)

# ================================================================== assembly
R_CUIR = (0, 0, 1024, 352); R_GORG = (0, 352, 512, 400); R_PAUL = (0, 400, 512, 656); R_VAMB = (512, 400, 768, 560)
R_TAS = (768, 400, 896, 656); R_TAS2 = (896, 400, 1024, 656); R_HELM = (0, 656, 512, 880); R_HCAP = (512, 656, 640, 784)
R_CREST = (640, 656, 1024, 720); R_LIN = (896, 720, 1024, 848)
ARM_BONES = ['Bip01 L UpperArm', 'Bip01 R UpperArm', 'Bip01 L Forearm', 'Bip01 R Forearm', 'Bip01 L Hand', 'Bip01 R Hand']
TORSO_BONES = ['Bip01 Pelvis', 'Bip01 Spine', 'Bip01 Spine1', 'Bip01 Spine2', 'Bip01 L Clavicle', 'Bip01 R Clavicle', 'Bip01 Neck']
def in_helm(p, shrink=0.97):
    th = math.atan2(p[0] - HELM_C[0], p[2] - HELM_C[2])
    if p[1] < helm_bottom(th) + 0.3: return False
    d = np.asarray(p) - HELM_C; r = np.linalg.norm(d); ph = math.acos(np.clip(d[1] / r, -1, 1))
    return r < helm_r(th, ph) - HELM_OFF * (1 - shrink) * 10 - 0.05
BASE = 'female'     # 'female': the light elf C_HL_E00 (C_HUMAN_ELF_LEADER.SAF); 'male': arein_male.py sets the male elf up
BASE_MESH = {'female': ('C_HL_E00.SMFX', 'C_HUMAN_ELF_LEADER.SAF'), 'male': ('C_DL_ME00.SMFX', 'C_DARK_ELF_MALE.SAF')}
def build_geometry(pk, style='soldier'):
    """the look's objects in the base body's bind pose (no cape - arein_cape.py adds it): body, limbs, armour"""
    mesh_n, saf_n = BASE_MESH[BASE]
    src = smfw.read(pk.read(mesh_n))
    _, H = saf.read_saf(pk.read(saf_n))
    W = {b['name']: np.linalg.inv(b['ib']) for b in H}
    o, lim = src['objs']
    v = o['vb'][:, :3].astype(float)
    if BASE == 'female':
        tex = texture_e00()
        T, cls, b0, parts = body_parts(o, tex)
        keep = ~(parts['wing'] | parts['shoulder'] | parts['braid'])
    else:
        import arein_male
        T, cls, b0, parts, keep = arein_male.body_parts(o)
    cy = v[T, 1].mean(1)
    hv = np.unique(T[parts['head'] & keep].ravel())
    ear = np.array([is_ear(p) for p in v]); hv = hv[~ear[hv]]
    helm_fit(v[hv])
    keep &= ~np.array([parts['head'][i] and ear[t].any() for i, t in enumerate(T)])      # the ears: under the cheek guards
    # the head under the helm: hair / scalp / ears wholly inside the dome go
    hid = parts['head'] & np.array([all(in_helm(v[i], 1.0) for i in t) for t in T])
    keep &= ~hid
    cxa = np.abs(v[T, 0].mean(1))
    core = keep & ~parts['drape'] & ~parts['head'] & ~np.isin(b0, ARM_BONES) & ~((b0 == 'Bip01 Pelvis') & (cy < Y(88))) \
        & ~(np.isin(b0, ['Bip01 L Clavicle', 'Bip01 R Clavicle']) & (cxa > 10.5 * XS))      # the shoulder ball: under the pauldron
    hip = keep & ~parts['drape'] & np.isin(b0, ['Bip01 Pelvis', 'Bip01 L Thigh', 'Bip01 R Thigh', 'Bip01 Spine'])
    m = Mesh()
    # cuirass + gorget
    m.cur = 'cuirass'
    gorget_fit(v[np.unique(T[keep & np.isin(b0, ['Bip01 Neck', 'Bip01 Spine2', 'Bip01 L Clavicle', 'Bip01 R Clavicle'])].ravel())])
    F = torso_field(v, T[core]); P, N = cuirass_grid(F)
    cv = np.unique(T[core].ravel()); tree = cKDTree(v[cv]); bn_all = vbones(o)
    _, nn = tree.query(P.reshape(-1, 3)); Bc = bn_all[cv][nn].reshape(P.shape[:2])
    if BASE == 'male':   # USER 19:18 (clipping): Gerald raises his arms high - a cuirass skinned to the clavicles / neck tore at the
                         # shoulders (one bone per vertex); his cuirass is rigid on the spine (the pauldrons ride the shoulders)
        Bc = np.where(np.isin(Bc, ['Bip01 L Clavicle', 'Bip01 R Clavicle', 'Bip01 Neck']), 'Bip01 Spine2', Bc)
    fits = {}
    if BASE == 'male':   # USER 19:18 (clipping): the pauldrons fitted first (round the cuirass as it is), then the cuirass sunk
                         # under them (sink_under), so its shoulder slope stays inside them when Gerald swings his arms
        sh_pts = np.r_[v[np.isin(bn_all, ['Bip01 L UpperArm', 'Bip01 R UpperArm', 'Bip01 L Clavicle', 'Bip01 R Clavicle']) & np.isin(np.arange(len(v)), np.unique(T[keep].ravel()))], P.reshape(-1, 3)]
        for side in ('L', 'R'):
            sx = -1 if side == 'L' else 1
            pts = sh_pts[(sh_pts[:, 0] * sx > 9 * XS) & (sh_pts[:, 1] > Y(128))]
            pts = pts[pts[:, 1] > W['Bip01 %s UpperArm' % side][3, 1] - 5.0]   # his arms hang higher: not the cuirass at the armpit
            fits[side] = fit_pauldron(pts, W, side)
        P = sink_under(P, N, fits.values())
    x0, y0, x1, y1 = R_CUIR
    UV = np.zeros(P.shape[:2] + (2,))
    for i in range(P.shape[0]):
        for j in range(P.shape[1]): UV[i, j] = (x0 + (x1 - x0) * j / (P.shape[1] - 1), y0 + (y1 - y0) * i / (P.shape[0] - 1))
    m.grid(P, N, UV, Bc.tolist(), back=R_LIN, inset=0.25)
    m.cur = 'gorget'
    G, GN = gorget_grid(); x0, y0, x1, y1 = R_GORG
    UVg = np.array([[(x0 + (x1 - x0) * j / (G.shape[1] - 1), y0 + (y1 - y0) * i / (G.shape[0] - 1)) for j in range(G.shape[1])] for i in range(G.shape[0])])
    m.grid(G, GN, UVg, [['Bip01 Spine2'] * G.shape[1]] * G.shape[0], back=R_LIN, inset=0.25)
    # pauldrons: enclose the shoulder (body) and the cuirass's shoulder slope
    sh_pts = np.r_[v[np.isin(bn_all, ['Bip01 L UpperArm', 'Bip01 R UpperArm', 'Bip01 L Clavicle', 'Bip01 R Clavicle']) & np.isin(np.arange(len(v)), np.unique(T[keep].ravel()))], P.reshape(-1, 3)]
    for side in ('L', 'R'):
        sx = -1 if side == 'L' else 1
        pts = sh_pts[(sh_pts[:, 0] * sx > 9 * XS) & (sh_pts[:, 1] > Y(128))]; m.cur = 'pauldron_' + side
        pauldron(m, fits[side] if side in fits else fit_pauldron(pts, W, side), side, R_PAUL, R_LIN)
    # vambraces (body forearm + glove cuff)
    lb = vbones(lim)
    for side in ('L', 'R'):
        pts = np.r_[v[(bn_all == 'Bip01 %s Forearm' % side)], lim['vb'][lb == 'Bip01 %s Forearm' % side, :3]]
        m.cur = 'vambrace_' + side; vambrace(m, pts, W, side, R_VAMB, R_LIN)
    m.cur = 'tassets'
    tassets(m, v, T[hip], R_TAS, R_LIN, which=(0, 1), field=F)   # no hip-side plates: the hands swing there; the High Elf's back: the robe   # no hip-side plates: the hands swing there
    m.cur = 'helm'
    helm(m, R_HELM, R_HCAP, R_LIN, R_CREST, crest='crescent' if style == 'high' else 'ridge')
    keep_vis = keep.copy()
    if BASE == 'male':   # USER 2026-12-16 19:18 (clipping): the torso under the cuirass is not drawn (only its lining shows through an
                         # armhole) - his body poked through it and through the pauldrons in Gerald's swings. keep (the cape's
                         # capsules, the fits) unchanged
        keep_vis &= ~(core & (cy < gorget()[0] - 0.5) & (cy > Y(98.0)))
    return dict(src=src, H=H, W=W, body=o, limbs=lim, keep=keep, keep_vis=keep_vis, T=T, cls=cls, b0=b0, parts=parts, armour=m, field=F, T_hip=T[hip])

# ================================================================== simple builders
def ellipse_frame(axis_from, axis_to):
    a = axis_to - axis_from; L = np.linalg.norm(a); a /= L
    up = np.array([0, 0, 1.0]) if abs(a[2]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(a, up); u /= np.linalg.norm(u); w = np.cross(u, a)
    return a, u, w, L

# ================================================================== files
STYLES = ['soldier', 'captain', 'high']          # looks k = 0, 1, 2: "Arein Soldier Armor", "Arein Captain Armor", "Arein High Elf Armor"
def obj_from(o, keep_tris, name, mat):
    """an object with only the kept triangles (unused vertices dropped, weights remapped)"""
    T = smfw.tris(o)[keep_tris]; used = np.unique(T); remap = -np.ones(len(o['vb']), int); remap[used] = np.arange(len(used))
    n = dict(o); n['vb'] = o['vb'][used].copy(); n['idx'] = remap[T].astype(np.uint16).ravel(); n['prim'] = 0
    w = o['w'][np.isin(o['w']['v'], used)].copy(); w['v'] = remap[w['v']]
    bones_used = sorted(set(w['b'])); bmap = {b: i for i, b in enumerate(bones_used)}
    n['bones'] = [o['bones'][b] for b in bones_used]; w['b'] = [bmap[b] for b in w['b']]; n['w'] = w
    n['name'] = name; n['mat'] = mat; return n
def new_obj(V, N, UV, B, T, name, mat):
    bones = sorted(set(B)); bi = {b: i for i, b in enumerate(bones)}
    vb = np.c_[np.asarray(V, np.float32), np.asarray(N, np.float32), np.asarray(UV, np.float32)].astype(np.float32)
    wa = np.zeros(len(V), smfw.WD); wa['v'] = np.arange(len(V)); wa['b'] = [bi[b] for b in B]; wa['w'] = 1.0
    return dict(flags=1, nuv=1, prim=0, pad6=b'\0' * 6, parent='Scene Root', name=name, hm=1, mat=mat,
                vb=vb, idx=np.asarray(T, np.uint16).ravel(), bones=bones, w=wa)
ROBE_W = 1.15        # half width of the High Elf's back robe round the hips (radians from the back)
ROBE_HIP = 84.0      # where the robe leaves the body (the seat) and falls straight
def robe_mesh(g, cape_bind, NC=19, NR=22):
    """USER 17:38 ("still looks off ... almost like pin the donkey ... it's not flush"): the High Elf's back robe is a skirt, not a
    panel - from just under the cuirass rim it follows the hips and seat round the back and sides (the hip outline + 0.9), then
    falls straight (a little flare) to the shins. Above the hip joints it is on the pelvis; below, every vertex rides the cape bone
    of the middle chain at its height (the capes' simulated swing, so it clears the legs; one chain: the wrapped sides
    move with the back and never tear), a lining behind."""
    import arein_cape as AC
    v = g['body']['vb'][:, :3].astype(float); T_hip = g['T_hip']; F = g['field']
    yt = cuir_bottom(math.pi) + 1.4; yb = float(cape_bind[1, -1, 1]) + 2.0
    ths = math.pi + np.linspace(-ROBE_W, ROBE_W, NC); cz = HIP_Z
    rh = Y(ROBE_HIP); ys = np.r_[np.linspace(yt, rh, 6), np.linspace(rh, yb, NR - 5)[1:]]
    P = np.zeros((len(ys), NC, 3))
    for j, th in enumerate(ths):
        for i, y in enumerate(ys):
            yy = max(y, rh)
            r = hip_radius(v, T_hip, yy, th, cz) + 0.9
            if y >= cuir_bottom(th) - 1.5:                                  # under the cuirass rim
                rc, czc = field_at(F, y, th); r = min(r, rc - 0.6 - (czc - cz) * math.cos(th))
            r += 0.06 * max(0.0, rh - y)                                # flares a little as it falls
            P[i, j] = (r * math.sin(th), y, cz + r * math.cos(th))
    from scipy.ndimage import gaussian_filter1d
    P[6:] = gaussian_filter1d(P[6:], 1.0, axis=1, mode='nearest')           # the falling part: no ripples from the legs
    N = smooth_normals(P); c = np.array([0.0, 0.0, cz])
    if ((P - c) * N)[..., [0, 2]].sum(2).mean() < 0: N = -N
    # bones: pelvis above the hip joints, else the nearest chain's segment at that height
    joints = cape_bind                                                       # (3 chains, 5 joints, xyz)
    def bone(p):
        if p[1] >= Y(89.0): return 'Bip01 Pelvis'
        best = None
        for c_ in (1,):                    # the middle chain only: the robe moves as one piece (the side chains tore its wrapped sides)
            for k in range(AC.J - 1):
                a, b = joints[c_, k], joints[c_, k + 1]
                if not (min(a[1], b[1]) - 0.01 <= p[1] <= max(a[1], b[1]) + 0.01): continue
                f = (a[1] - p[1]) / (a[1] - b[1]); q = a + (b - a) * f; d = abs(q[0] - p[0])
                if best is None or d < best[0]: best = (d, AC.NAMES[c_][k])
        return best[1] if best else AC.NAMES[1][AC.J - 2]
    V = []; NN = []; UV = []; BN = []; TT = []
    def add(p, n, uv, b): V.append(p); NN.append(n); UV.append(uv); BN.append(b); return len(V) - 1
    R_, C_ = P.shape[:2]
    for sgn, inset, (va, vb) in ((1, 0.0, (0.0, 0.78)), (-1, 0.3, (0.80, 0.99))):
        idx = np.zeros((R_, C_), int)
        for i in range(R_):
            for j in range(C_):
                idx[i, j] = add(P[i, j] - N[i, j] * inset, sgn * N[i, j], (j / (C_ - 1), va + (vb - va) * i / (R_ - 1)), bone(P[i, j]))
        for i in range(R_ - 1):
            for j in range(C_ - 1):
                o = sgn * (N[i, j] + N[i + 1, j + 1])
                for tri in ((idx[i, j], idx[i + 1, j], idx[i + 1, j + 1]), (idx[i, j], idx[i + 1, j + 1], idx[i, j + 1])):
                    cr = np.cross(V[tri[1]] - V[tri[0]], V[tri[2]] - V[tri[0]]); TT.append(tri if cr @ o >= 0 else (tri[0], tri[2], tri[1]))
    return np.array(V), np.array(NN), np.array(UV), BN, np.array(TT)
def build_mesh(pk, k, cape_bind):
    import arein_cape as AC
    style = STYLES[k]; g = build_geometry(pk, style); nm = 'C_HL_AR%d' % k
    src = g['src']; o = g['body']; lim = g['limbs']; bmat = o['mat']
    # cape (team material first): High Elf - the robe's back from the waist (top row on the pelvis)
    if style == 'high': cV, cN, cUV, cB, cT = robe_mesh(g, cape_bind)
    else: cV, cN, cUV, cB, cT = AC.cape_mesh(cape_bind)
    cape = new_obj(cV, cN, cUV, cB, cT, nm + '_cape', smfw.mat_set(bmat, name=nm + '_TEAM', tex={0: nm + '_TEAM_1.bmp', 1: ''}))
    body = obj_from(o, g['keep'], nm + '_body', smfw.mat_set(bmat, name=nm + '_BODY', tex={0: nm + '_BODY.bmp', 1: nm + '_BSPEC.bmp'}))
    limbs = obj_from(lim, np.ones(len(smfw.tris(lim)), bool), nm + '_limbs', smfw.mat_set(bmat, name=nm + '_LIMB', tex={0: nm + '_LIMB.bmp', 1: nm + '_LSPEC.bmp'}))
    P, N, UV, B, T = g['armour'].arrays()
    arm = new_obj(P, N, UV, B, T, nm + '_armour', smfw.mat_set(bmat, name=nm + '_ARM', tex={0: nm + '_ARM.bmp', 1: nm + '_ASPEC.bmp'}))
    objs = [cape, body, limbs, arm]
    allp = np.concatenate([x['vb'][:, :3] for x in objs])
    mesh = dict(head=src['head'], objs=objs, bbox=np.r_[allp.min(0), allp.max(0)].astype(np.float32))
    return mesh, g
def save_dds(arr, path, size=None):
    a = (np.clip(arr, 0, 1) * 255).astype(np.uint8)
    if a.ndim == 2: a = np.repeat(a[..., None], 3, 2)
    im = Image.fromarray(a)
    if size: im = im.resize(size, Image.LANCZOS)
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as t: im.save(t.name)
    subprocess.run(['convert', t.name, '-define', 'dds:compression=dxt1', '-define', 'dds:cluster-fit=true', path], check=True,
                   env=dict(os.environ, MAGICK_THREAD_LIMIT='1'))
    os.remove(t.name)
def generate(data1, outdir, looks=(0, 1, 2), saf_cache=None):
    import arein_cape as AC, arein_tex as AT, elf_gen
    pk = pack.Pack(data1); os.makedirs(outdir, exist_ok=True)
    leader = pk.read('C_HUMAN_ELF_LEADER.SAF'); elf = open(os.path.join(ROOT, 'assets', 'spellsword', 'units', 'C_ELF.SAF'), 'rb').read()
    if saf_cache and os.path.exists(saf_cache + '.L') and os.path.exists(saf_cache + '.E'):
        sL = open(saf_cache + '.L', 'rb').read(); sE = open(saf_cache + '.E', 'rb').read()
    else:
        sL, _ = AC.build_saf(leader, 'LEADER'); sE, _ = AC.build_saf(elf, 'ELF', leader)
        if saf_cache: open(saf_cache + '.L', 'wb').write(sL); open(saf_cache + '.E', 'wb').write(sE)
    open(os.path.join(outdir, 'C_HUMAN_ELF_LEADER.SAF'), 'wb').write(sL); open(os.path.join(outdir, 'C_ELF.SAF'), 'wb').write(sE)
    _, HL = saf.read_saf(sL); _, HE = saf.read_saf(sE)
    WL = saf.pose(HL, None, 0); cape_bind = np.array([[WL[AC.NAMES[c][kk]][3, :3] for kk in range(AC.J - 1)] + [WL[AC.NAMES[c][AC.J - 2]][3, :3] + WL[AC.NAMES[c][AC.J - 2]][0, :3] * AC.SEG] for c in range(AC.CH)])
    out = {}
    for k in looks:
        style = STYLES[k]; nm = 'C_HL_AR%d' % k
        mesh, g = build_mesh(pk, k, cape_bind)
        dW = smfw.write(mesh); open(os.path.join(outdir, 'C_HL_AW%d.SMFX' % k), 'wb').write(dW)
        dA = elf_gen.rebind(dW, HL, HE); open(os.path.join(outdir, 'C_HL_AA%d.SMFX' % k), 'wb').write(dA)
        col, spec = AT.paint_armour(style, g['armour'].arrays(), g['armour'].part)
        save_dds(col, os.path.join(outdir, nm + '_ARM.dds')); save_dds(spec, os.path.join(outdir, nm + '_ASPEC.dds'), (1024, 1024))
        bt, bs = AT.paint_body(style, g['body']); save_dds(bt, os.path.join(outdir, nm + '_BODY.dds')); save_dds(bs, os.path.join(outdir, nm + '_BSPEC.dds'), (512, 512))
        lt, ls = AT.paint_limbs(style, g['limbs']); save_dds(lt, os.path.join(outdir, nm + '_LIMB.dds')); save_dds(ls, os.path.join(outdir, nm + '_LSPEC.dds'), (512, 512))
        for n in range(1, 7): save_dds(AT.paint_cape(style, n), os.path.join(outdir, nm + '_TEAM_%d.dds' % n))
        out[k] = dict(mesh=mesh, g=g, tex=(col, spec, bt, bs, lt, ls))
        item_pictures(mesh, out[k]['tex'], k, os.path.join(outdir, '..', '..', 'itemimage'))
        print('look %d (%s): %d armour verts, %d tris; cape %d verts' % (k, style, len(mesh['objs'][3]['vb']), len(mesh['objs'][3]['idx']) // 3, len(mesh['objs'][0]['vb'])), flush=True)
    return out


# ================================================================== Barracks item pictures
# the troop info menu shows Data\Interface\ItemImage\<armour type model><variant>.dds; a look item's variant = 0x4C00 + body * 16 +
# look (eq.c lk_items): Elf Archer (Elf body 2, the Longbow's armour A_HU_LI) looks 11-13, Elf Warrior (Human Elf Leader 29, the elf
# leader's A_HL_EL) looks 6-8. As tools/looks/item_images.py: front-on upper body on black, 128 x 128 DXT1, no mip-maps.
def item_pictures(mesh, tex, k, itemdir):
    import render_s as RS
    from PIL import ImageEnhance
    col, spec, bt, bs, lt, ls = tex; cape = None
    try:
        import arein_tex as AT; cape = AT.paint_cape(STYLES[k], 1, 128, 256)
    except Exception: pass
    texs = [cape, bt, lt, col]; specs = [None, bs, ls, spec]; ob = []
    for o, t, s_ in zip(mesh['objs'], texs, specs):
        ob.append(dict(verts=o['vb'][:, :3].astype(float), nrm=o['vb'][:, 3:6].astype(float), uvs=o['vb'][:, 6:8], tris=smfw.tris(o),
                       tex=np.dstack([t, np.ones(t.shape[:2])]).astype(np.float32), spec=s_))
    im = RS.render(ob, 256, 256, 172, 5, (np.array([0.0, Y(146.0), HELM_C[2] + 0.4]), 31.0 * (Y(160) - Y(130)) / 30.0), bg=(0, 0, 0)).resize((128, 128), Image.LANCZOS)
    im = ImageEnhance.Brightness(im).enhance(1.2)
    os.makedirs(itemdir, exist_ok=True)
    for base, body, look in (('A_HU_LI', 2, 11 + k), ('A_HL_EL', 29, 6 + k)):
        im.save(os.path.join(itemdir, '%s%02d.dds' % (base, 0x4C00 + body * 16 + look)), pixel_format='DXT1')
    return im

if __name__ == '__main__':
    generate(sys.argv[1], sys.argv[2], saf_cache=os.environ.get('AREIN_SAF_CACHE'))
