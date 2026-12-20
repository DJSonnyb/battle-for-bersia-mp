#!/usr/bin/env python3
"""USER 2026-12-16 07:50: a new Dwarf look from the dwarf render (Battle Harness): great helm with a gold T face guard and a red
brow gem, brown braided beard below it, big gold-scrolled pauldrons, a long layered lamellar skirt, dark steel gauntlets and
boots, brown leather harness. Armour item "Battle Harness" (Dwarf body look 3, eq.c).

  C_HL_DH0.SMFX        3 objects, all skinned to C_DWARF.SAF (bind pose = the dwarf's):
                       0 team   = C_HL_D00's team object unchanged (trousers, material C_HL_D00_TEAM -> team colour);
                       1 body   = C_HL_D00's body without the hood / face triangles the helm encloses (Head, Neck, Spine2 and beard
                                  bones, centroid inside the helm), material C_HL_DH0_BODY (texture C_HL_DH0_BODY / _SPEC = the
                                  D00 texture recoloured: mail -> dark blued steel, leather -> brown harness leather, bright metal
                                  -> gold, beard / hair -> dark brown, gloves / boots -> steel);
                       2 armour = new geometry, material C_HL_DH0_ARM (C_HL_DH0_ARM / _ARMSPEC, 512 x 512):
                                  great helm (flat-topped, slightly barrelled, fitted round the hood + 10 %; bottom edge high at
                                  the front so the beard hangs out) on Bip01 Head;
                                  pauldrons (3 overlapping lames on an ellipsoid round each shoulder, open under the arm, fitted
                                  round the shoulder vertices) on Bip01 L/R UpperArm;
                                  lamellar skirt (4 tiers x 22 plates, waist to knee, fitted round the hips / thighs + flare):
                                  tier 0 on Bip01 Pelvis, tiers 1-3 on the thigh of their side (front / back centre plates on the
                                  pelvis), so the plates follow the legs;
                                  every thin part also has back faces (dark lining).
  dwarf_harness_gen.py DATA1_DAT ASSETS/dwarfharness/units   (also writes ASSETS/itemimage/A_HL_DAR19955.dds, the Barracks item picture)
"""
import sys, os, io, math, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks'))
import pack, saf, smfw

NAME = 'C_HL_DH0'
AW = 512                               # armour atlas LAYOUT size (atlas rectangles and UVs are in these units)
AW_OUT = 2048                          # USER 2026-12-16 09:18 ("increase fidelity ... like the 4k texture mod"): painted at 2048 x 2048
HI_SRC = os.path.join(ROOT, 'assets', 'src', 'texpack')   # the texture pack's 1024 x 1024 dwarf textures (Keaton's upscale)
HEAD_LIKE = {'Bip01 Head', 'Bip01 Neck', 'Bip01 Spine2'}
FIT_HELM = {'Bip01 Head', 'Bip01 Neck', 'Bip01 Ponytail1', 'BoxBone01', 'BoxBone04', 'BoxBone05'}   # the back braid (Ponytail2/21) hangs out behind
BEARD = {'BoxBone01', 'BoxBone02', 'BoxBone03', 'BoxBone04', 'BoxBone05', 'Bip01 Ponytail1', 'Bip01 Ponytail2', 'Bip01 Ponytail21'}

# ------------------------------------------------------------------ atlas rectangles (pixels in the 512 armour texture)
R_HELM = (0, 0, 288, 192)        # helm wall: u = front centre .. back centre (mirrored), v = top .. bottom edge
R_CAP = (296, 0, 424, 128)       # helm top
R_LIP = (432, 0, 512, 24)        # inner lip / linings (dark)
R_PAUL = (0, 200, 288, 392)      # pauldron: u = alpha (back .. front), v = beta (neck side .. arm side)
R_PLATE = (296, 136, 360, 232)   # skirt plate
R_PLATE2 = (368, 136, 432, 232)  # last tier plate (gold hem)
R_DARK = (440, 136, 504, 200)    # back faces
R_PLATES = [R_PLATE, (296, 240, 360, 336), (368, 240, 432, 336)]   # three plate variants (wear / tint), picked per plate
R_PLATES2 = [R_PLATE2, (440, 240, 504, 336)]

class Mesh:
    def __init__(s): s.P = []; s.N = []; s.UV = []; s.B = []; s.T = []
    def v(s, p, n, uv, bone):
        s.P.append(np.asarray(p, float)); n = np.asarray(n, float); s.N.append(n / (np.linalg.norm(n) + 1e-12))
        s.UV.append(uv); s.B.append(bone); return len(s.P) - 1
    def tri(s, a, b, c, out):
        """triangle facing direction out (the game's meshes: cross(b - a, c - a) along the outward normal)"""
        P = s.P; cr = np.cross(P[b] - P[a], P[c] - P[a])
        s.T.append((a, b, c) if cr @ out >= 0 else (a, c, b))
    def grid(s, pts, nrm, uvs, bones, back_uv=None, back=False):
        """pts (R, C, 3) surface; nrm (R, C, 3) outward; uvs (R, C, 2) pixel coords; bones (R, C) names"""
        R_, C_ = pts.shape[:2]; idx = np.zeros((R_, C_), int)
        for i in range(R_):
            for j in range(C_): idx[i, j] = s.v(pts[i, j], nrm[i, j], uvs[i, j], bones[i][j])
        for i in range(R_ - 1):
            for j in range(C_ - 1):
                o = nrm[i, j] + nrm[i + 1, j + 1]
                s.tri(idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], o); s.tri(idx[i, j], idx[i + 1, j + 1], idx[i, j + 1], o)
        if back:   # lining: same points, inward normals, the dark rectangle
            bi = np.zeros((R_, C_), int)
            for i in range(R_):
                for j in range(C_):
                    bu = px2uv(back_uv[0] + (back_uv[2] - back_uv[0]) * j / max(C_ - 1, 1), back_uv[1] + (back_uv[3] - back_uv[1]) * i / max(R_ - 1, 1))
                    bi[i, j] = s.v(pts[i, j] - nrm[i, j] * 0.15, -nrm[i, j], bu, bones[i][j])
            for i in range(R_ - 1):
                for j in range(C_ - 1):
                    o = -(nrm[i, j] + nrm[i + 1, j + 1])
                    s.tri(bi[i, j], bi[i + 1, j], bi[i + 1, j + 1], o); s.tri(bi[i, j], bi[i + 1, j + 1], bi[i, j + 1], o)
        return idx

def px2uv(x, y, W=AW): return (x / W, y / W)

# ------------------------------------------------------------------ helm
def helm_bottom(th):
    """bottom edge height round the head; th = 0 front (+z), pi back"""
    c = math.cos(th)
    return 127.0 + 8.0 * max(0.0, c) ** 3 - 1.5 * max(0.0, -c)
HELM_SIZE = (12.0, 13.6, 9.6)   # helm half-width (x), half-depth (z), centre z (USER 13:25: head-sized)
HELM_TOP = 154.5   # USER's render: the helm about as tall as it is wide (the hood peak under it is removed)
CAP_R = 0.93
def fit_helm(v, bn, hcz):
    """ellipse radii (x, z) round the head so every head / hood vertex above the bottom edge is inside (+8 %)"""
    sel = np.array([b in FIT_HELM for b in bn])
    th = np.arctan2(v[:, 0], v[:, 2] - hcz)
    above = sel & (v[:, 1] > np.array([helm_bottom(t) for t in th]) - 0.5) & (v[:, 1] < HELM_TOP)
    pts = v[above]; ax, az = 1.0, 1.25
    r = np.sqrt((pts[:, 0] / ax) ** 2 + ((pts[:, 2] - hcz) / az) ** 2).max() * 1.08
    return r * ax, r * az, above
def helm(m, a, b, cz, bone='Bip01 Head'):
    NT = 48; FS = [0.0, 0.035, 0.16, 0.36, 0.56, 0.78, 1.0]; NY = len(FS)   # USER 10:34 ("folds of paper"): 48 sides (was 32)
    ths = np.linspace(0, 2 * math.pi, NT + 1)
    x0, y0, x1, y1 = R_HELM
    P = np.zeros((NY, NT + 1, 3)); N = np.zeros_like(P); UV = np.zeros((NY, NT + 1, 2))
    for i, f in enumerate(FS):                                # 0 top .. 1 bottom
        bar = 1 + 0.035 * math.sin(math.pi * f) + 0.02 * f   # slight barrel, a little wider at the bottom
        if f == 0: bar = CAP_R                               # rounded top edge
        for j, t in enumerate(ths):
            yb = helm_bottom(t); y = HELM_TOP - f * (HELM_TOP - yb) + (0.9 if f == 0 else 0)
            x = a * bar * math.sin(t); z = cz + b * bar * math.cos(t)
            P[i, j] = (x, y, z); N[i, j] = (math.sin(t) / a, 0.9 / max(a, b) if f == 0 else 0.0, math.cos(t) / b)
            tm = t if t <= math.pi else 2 * math.pi - t       # mirrored: both halves share the chart
            UV[i, j] = px2uv(x0 + (x1 - x0) * tm / math.pi, y0 + (y1 - y0) * f)
    m.grid(P, N, UV, [[bone] * (NT + 1)] * NY)
    # flat top (slight dome) - a fan of rings
    cx0, cy0, cx1, cy1 = R_CAP
    rings = [CAP_R, 0.7, 0.4, 0.0]; Pc = np.zeros((len(rings), NT + 1, 3)); Nc = np.zeros_like(Pc); Uc = np.zeros((len(rings), NT + 1, 2))
    for i, rr in enumerate(rings):
        for j, t in enumerate(ths):
            x = a * rr * math.sin(t); z = cz + b * rr * math.cos(t)
            Pc[i, j] = (x, HELM_TOP + 0.9 + 1.2 * (1 - (rr / CAP_R) ** 2), z); Nc[i, j] = (0.25 * rr * math.sin(t), 1.0, 0.25 * rr * math.cos(t))
            Uc[i, j] = px2uv(cx0 + (cx1 - cx0) * (0.5 + 0.5 * rr * math.sin(t)), cy0 + (cy1 - cy0) * (0.5 - 0.5 * rr * math.cos(t)))
    m.grid(Pc, Nc, Uc, [[bone] * (NT + 1)] * len(rings))
    # inner lip at the bottom edge (thickness seen from below)
    Pl = np.zeros((2, NT + 1, 3)); Nl = np.zeros_like(Pl); Ul = np.zeros((2, NT + 1, 2))
    for i, k in enumerate((1.0, 0.9)):
        for j, t in enumerate(ths):
            yb = helm_bottom(t); bar = 1.02
            Pl[i, j] = (a * bar * k * math.sin(t), yb, cz + b * bar * k * math.cos(t)); Nl[i, j] = (0, -1, 0)
            Ul[i, j] = px2uv(R_LIP[0] + (R_LIP[2] - R_LIP[0]) * j / NT, R_LIP[1] + (R_LIP[3] - R_LIP[1]) * i)
    m.grid(Pl, Nl, Ul, [[bone] * (NT + 1)] * 2)
    # inside wall (dark) so the open bottom never shows the far side's back faces as holes
    Pi = P[:, ::-1] * 1.0; Pi[..., 0] *= 0.97; Pi[..., 2] = cz + (P[:, ::-1, 2] - cz) * 0.97
    Ni = -N[:, ::-1]; Ui = np.zeros_like(UV)
    for i in range(NY):
        for j in range(NT + 1): Ui[i, j] = px2uv(R_DARK[0] + 4 + 56 * j / NT, R_DARK[1] + 4 + 56 * i / (NY - 1))
    m.grid(Pi, Ni, Ui, [[bone] * (NT + 1)] * NY)

# ------------------------------------------------------------------ pauldrons
PA0, PA1 = math.radians(-118), math.radians(118)      # alpha range round the arm axis (0 = top), open under the arm
BANDS = [(-0.95, 0.15), (0.05, 0.55), (0.45, 0.95)]   # beta ranges (radians) of the three lames, overlapping
def arm_frame(W, side):
    j = W['Bip01 %s UpperArm' % side][3, :3]; a = W['Bip01 %s UpperArm' % side][0, :3]; a = a / np.linalg.norm(a)
    f = np.array([0.0, 0.0, 1.0]); u = np.cross(f, a) if side == 'R' else np.cross(a, f)
    u = u / np.linalg.norm(u); f = np.cross(a, u) if side == 'R' else np.cross(u, a)
    if u[1] < 0: u = -u
    if f[2] < 0: f = -f
    return j, a, u, f
def fit_pauldron(v, bn, W, side, base=(10.5, 10.0, 10.5), out=1.5, up=1.5):
    j, a, u, f = arm_frame(W, side); C = j + a * out + u * up
    sx = -1 if side == 'L' else 1
    sel = np.array([b in ('Bip01 %s UpperArm' % side, 'Bip01 %s Clavicle' % side) for b in bn]) & (v[:, 0] * sx > 6) & (np.linalg.norm(v - j, axis=1) < 17)
    d = v[sel] - C; pa, pu, pf = d @ a, d @ u, d @ f
    beta = np.arctan2(pa / base[0], np.hypot(pu / base[1], pf / base[2])); alpha = np.arctan2(pf / base[2], pu / base[1])
    inside = (beta > BANDS[0][0]) & (beta < BANDS[-1][1]) & (alpha > PA0) & (alpha < PA1)
    rn = np.sqrt((pa / base[0]) ** 2 + (pu / base[1]) ** 2 + (pf / base[2]) ** 2)[inside]
    k = min(1.32, max(1.0, rn.max() * 1.04)) if len(rn) else 1.0   # capped: a little of the sleeve may touch the top lame from inside
    print('pauldron', side, 'verts', int(sel.sum()), 'inside patch', int(inside.sum()), 'scale %.2f' % k)
    return C, a, u, f, (base[0] * k, base[1] * k, base[2] * k)
def pauldron(m, W, fit, side):
    C, a, u, f, (ra, ru, rf) = fit
    NA, NB = 24, 7
    x0, y0, x1, y1 = R_PAUL
    for k, (b0, b1) in enumerate(BANDS):
        bone = 'Bip01 %s %s' % (side, 'Clavicle' if k == 0 else 'UpperArm')   # top lame on the collarbone, the lower two slide over it with the arm
        grow = 1 + 0.07 * k
        P = np.zeros((NB, NA + 1, 3)); N = np.zeros_like(P); UV = np.zeros((NB, NA + 1, 2))
        for i in range(NB):
            be = b0 + (b1 - b0) * i / (NB - 1)
            for jj in range(NA + 1):
                al = PA0 + (PA1 - PA0) * jj / NA
                lip = 1 + 0.05 * (i / (NB - 1)) ** 2          # each lame flares a little at its lower edge
                q = a * ra * grow * lip * math.sin(be) + math.cos(be) * (u * ru * grow * lip * math.cos(al) + f * rf * grow * lip * math.sin(al))
                P[i, jj] = C + q
                N[i, jj] = a * math.sin(be) / ra + math.cos(be) * (u * math.cos(al) / ru + f * math.sin(al) / rf)
                vb = (k + i / (NB - 1)) / len(BANDS)
                UV[i, jj] = px2uv(x0 + (x1 - x0) * jj / NA, y0 + (y1 - y0) * vb)
        m.grid(P, N, UV, [[bone] * (NA + 1)] * NB, back_uv=R_DARK, back=True)

# ------------------------------------------------------------------ lamellar skirt
TIERS = [(81.0, 64.0), (70.0, 53.0), (59.0, 42.0), (48.0, 33.0)]   # (top, bottom) of each tier, overlapping
NPL = 22
SKIRT_HANG = 66.0   # plate vertices above this hang from the pelvis (the hip joints are at 65.6)
SKIRT_FIT = None    # optional (v, bn) for the radius fit only (Thane: his slimmer waist)
def body_radius(v, bn, cz, y0, y1, th0, th1):
    ok = np.array([not (b.endswith('Hand') or b.endswith('Forearm') or b.endswith('UpperArm')) for b in bn])
    s = v[ok & (v[:, 1] >= y0) & (v[:, 1] <= y1)]
    th = np.arctan2(s[:, 0], s[:, 2] - cz); d = (th - th0 + math.pi) % (2 * math.pi) - math.pi
    w = (th1 - th0 + 2 * math.pi) % (2 * math.pi)
    k = (d >= -0.12) & (d <= w + 0.12)
    return float(np.hypot(s[k, 0], s[k, 2] - cz).max()) if k.any() else 0.0
SKIRT_BACK_CAP = 26.5   # USER 13:34 ("the back of the skirt is jutting out near the top of their legs ... taper it in"): the body's
                        # radius behind (|angle| > 100 deg) is capped here - the rear belt lappets (pelvis, z -28) pushed the top two
                        # tiers out to ~36 while the tiers below sat at ~22; those lappets go (dropped under the skirt, build)
def skirt_radii(v, bn, cz=3.8):
    step = 2 * math.pi / NPL; R = np.zeros((len(TIERS), NPL))
    for t, (yt, yb) in enumerate(TIERS):
        for p in range(NPL):
            th0 = (p - 0.5) * step - 0.06; th1 = (p + 0.5) * step + 0.06
            rb = body_radius(*(SKIRT_FIT or (v, bn)), cz, yb - 4, yt + 2, th0, th1)
            thc = p * step; back = abs(((thc + math.pi) % (2 * math.pi)) - math.pi) > math.radians(100)
            if back: rb = min(rb, SKIRT_BACK_CAP)
            R[t, p] = max(rb, 18.0) + 1.6 + 1.0 * t
    for t in range(1, len(TIERS)): R[t] = np.maximum(R[t], R[t - 1] - 1.5)   # each tier at most 1.5 inside the one above (a taper)
    return R
def rear_lappets(v, bn, T, cz=3.8):
    """the rear belt lappets (pelvis triangles below the belt, behind, beyond SKIRT_BACK_CAP): under the skirt now, dropped"""
    out = np.zeros(len(T), bool)
    for k, t in enumerate(T):
        if not all(bn[i] in ('Bip01 Pelvis', 'Bip01 Spine', 'Bip01 L Thigh', 'Bip01 R Thigh') for i in t): continue
        if min(v[i][1] for i in t) >= 72.0: continue                              # (the belt stays; a lappet hangs below it)
        for i in t:
            th = math.atan2(v[i][0], v[i][2] - cz)
            if abs(th) > math.radians(95) and math.hypot(v[i][0], v[i][2] - cz) > SKIRT_BACK_CAP - 1.5: out[k] = True; break
    return out
def skirt(m, v, bn, cz=3.8):
    step = 2 * math.pi / NPL; RR = skirt_radii(v, bn, cz)
    for t, (yt, yb) in enumerate(TIERS):
        for p in range(NPL):
            th0 = (p - 0.5) * step - 0.06; th1 = (p + 0.5) * step + 0.06     # overlap the neighbours a little
            r_top = RR[t, p]; r_bot = r_top + 3.2
            if t == 0:   # the top tier starts tight round the belt (no open gap above the skirt now the rear lappets are gone)
                rbelt = body_radius(*(SKIRT_FIT or (v, bn)), cz, 77.0, 84.0, th0, th1)
                if rbelt > 0: r_top = min(r_top, rbelt + 0.3)
                yt = 83.5                                                        # and up behind the belt's lower half
            thc = (th0 + th1) / 2
            # USER 2026-12-16 13:15 ("the clipping of the skirt looks a bit odd ... mainly the in motion parts"): one bone per PLATE made
            # the thigh plates swing whole through the pelvis ones; now per VERTEX - every plate's top hangs from the pelvis, its lower
            # edge follows the thigh on that side (the plates flex like the lamellar does), the middle front / back stay on the pelvis
            def vbone(x, y):
                if y >= SKIRT_HANG or abs(x) < 3.0: return 'Bip01 Pelvis'
                return 'Bip01 L Thigh' if x < 0 else 'Bip01 R Thigh'
            # outward lean: a tier's top tucks under the tier above
            P = np.zeros((2, 3, 3)); N = np.zeros_like(P); UV = np.zeros((2, 3, 2))
            rr = R_PLATES2[(p * 7 + t) % 2] if t == len(TIERS) - 1 else R_PLATES[(p * 5 + t * 3) % 3]
            for i, (y, r) in enumerate(((yt, r_top), (yb, r_bot))):
                for j, th in enumerate((th0, thc, th1)):
                    bulge = 0.6 if j == 1 else 0.0
                    P[i, j] = ((r + bulge) * math.sin(th), y, cz + (r + bulge) * math.cos(th))
                    n = np.array([math.sin(th), (r_bot - r_top) / (yt - yb), math.cos(th)]); N[i, j] = n / np.linalg.norm(n)
                    UV[i, j] = px2uv(rr[0] + (rr[2] - rr[0]) * j / 2, rr[1] + (rr[3] - rr[1]) * i)
            m.grid(P, N, UV, [[vbone(P[i, j, 0], P[i, j, 1]) for j in range(3)] for i in range(2)], back_uv=R_DARK, back=True)

# ------------------------------------------------------------------ build
def build(data1):
    pk = pack.Pack(data1)
    src = smfw.read(pk.read('C_HL_D00.SMFX'))
    _, H = saf.read_saf(pk.read('C_DWARF.SAF'))
    W = {b['name']: np.linalg.inv(b['ib']) for b in H}
    team, body = src['objs']
    assert len(body['w']) == len(body['vb']) and len(team['w']) == len(team['vb'])
    v = body['vb'][:, :3]; vbone = np.zeros(len(v), int); vbone[body['w']['v']] = body['w']['b']
    bn = [body['bones'][i] for i in vbone]
    hcz = float(W['Bip01 Head'][3, 2])
    ha, hb, _ = fit_helm(v, bn, hcz)
    # USER 2026-12-16 13:25 ("putting the two dwarves side by side ... is the battle harness dwarf's head a little too big now?"): the
    # fit above wrapped the whole hood and the sideburn / moustache tops (32 x 40 across - as wide as the shoulders). The helm is now
    # head-sized (Thane's open helm: ~24 x 27) and everything of the head / beard above its lower edge goes (it was hidden anyway);
    # the beard comes out from under the rim as before.
    ha, hb, hcz = HELM_SIZE
    # all vertices (body + team) for the shape fits
    tv = team['vb'][:, :3]; tb = np.zeros(len(tv), int); tb[team['w']['v']] = team['w']['b']
    allv = np.r_[v, tv]; allb = bn + [team['bones'][i] for i in tb]
    # ---- body: drop the triangles the helm encloses
    T = smfw.tris(body)
    def in_helm(p, shrink=0.97):
        th = math.atan2(p[0], p[2] - hcz)
        return p[1] > helm_bottom(th) + 0.3 and p[1] < HELM_TOP and (p[0] / (ha * shrink)) ** 2 + ((p[2] - hcz) / (hb * shrink)) ** 2 < 1
    keep = []
    for t in T:
        hid = all(bn[i] in HEAD_LIKE or bn[i] in BEARD for i in t) and in_helm(v[t].mean(0)) and all(in_helm(v[i], 1.0) for i in t)
        # head / beard (not the collar) wholly above the rim: under the (now smaller) helm
        hid = hid or (all(bn[i] in ('Bip01 Head', 'Bip01 Neck') or bn[i] in BEARD for i in t)
                      and all(v[i][1] > helm_bottom(math.atan2(v[i][0], v[i][2] - hcz)) + 0.3 for i in t))
        # the hood and face (head bone only, above the helm's lower edge) go entirely - the helm top is lower than the hood peak
        hid = hid or (all(bn[i] in ('Bip01 Head', 'Bip01 Neck') for i in t) and all(v[i][1] > helm_bottom(math.atan2(v[i][0], v[i][2] - hcz)) + 0.3 for i in t))
        # USER 2026-12-16 10:56 ("I'd remove the ponytail at the back ... it's just clipping through the back of the helmet"): the back
        # braid (Bip01 Ponytail2 / Ponytail21) goes
        hid = hid or any(bn[i] in ('Bip01 Ponytail2', 'Bip01 Ponytail21') for i in t)
        keep.append(not hid)
    keep = np.array(keep) & ~rear_lappets(v, bn, T); T2 = T[keep]
    used = np.unique(T2); remap = -np.ones(len(v), int); remap[used] = np.arange(len(used))
    nb = dict(body); nb['vb'] = body['vb'][used].copy(); nb['idx'] = remap[T2].astype(np.uint16).ravel(); nb['prim'] = 0
    w = body['w'][np.isin(body['w']['v'], used)].copy(); w['v'] = remap[w['v']]; nb['w'] = w
    nb['mat'] = smfw.mat_set(body['mat'], name=NAME + '_BODY', tex={0: NAME + '_BODY.bmp', 1: NAME + '_SPEC.bmp'})
    nb['name'] = NAME + '_body'
    # ---- armour object
    m = Mesh()
    helm(m, ha, hb, hcz)
    for side in ('L', 'R'): pauldron(m, W, fit_pauldron(allv, allb, W, side), side)
    skirt(m, allv, allb)
    bones = sorted(set(m.B)); bi = {b: i for i, b in enumerate(bones)}
    P = np.array(m.P, np.float32); Nn = np.array(m.N, np.float32); UV = np.array(m.UV, np.float32)
    vb = np.c_[P, Nn, UV].astype(np.float32)
    wa = np.zeros(len(P), smfw.WD); wa['v'] = np.arange(len(P)); wa['b'] = [bi[b] for b in m.B]; wa['w'] = 1.0
    arm = dict(flags=1, nuv=1, prim=0, pad6=b'\0' * 6, parent='Scene Root', name=NAME + '_armour', hm=1,
               mat=smfw.mat_set(body['mat'], name=NAME + '_ARM', tex={0: NAME + '_ARM.bmp', 1: NAME + '_ARMSPEC.bmp'}),
               vb=vb, idx=np.array(m.T, np.uint16).ravel(), bones=bones, w=wa)
    out = dict(head=src['head'], objs=[team, nb, arm], bbox=src['bbox'])
    allp = np.r_[team['vb'][:, :3], nb['vb'][:, :3], P]
    out['bbox'] = np.r_[np.minimum(src['bbox'][:3], allp.min(0)), np.maximum(src['bbox'][3:], allp.max(0))].astype(np.float32)
    info = dict(helm=(ha, hb, hcz), dropped=int((~keep).sum()), arm_v=len(P), arm_t=len(m.T), body_v=len(used), H=H, W=W, pk=pk)
    return out, info


# ================================================================== textures
def lerp(a, b, t): t = np.clip(t, 0, 1)[..., None]; return np.asarray(a) * (1 - t) + np.asarray(b) * t
def steel(L):
    L = np.clip(L, 0, 1); return lerp((0.045, 0.055, 0.075), (0.62, 0.68, 0.77), L ** 1.25)
def leather(L):
    L = np.clip(L, 0, 1); return lerp((0.09, 0.05, 0.03), (0.58, 0.38, 0.22), L ** 0.9)
def gold(L):
    """polished gold: deep bronze shadows, warm mids, pale highlights (USER 10:34: shine, not sand)"""
    L = np.clip(L, 0, 1); a = lerp((0.16, 0.09, 0.02), (0.78, 0.56, 0.18), np.clip(L / 0.65, 0, 1))
    return np.where((L > 0.65)[..., None], lerp((0.78, 0.56, 0.18), (1.0, 0.94, 0.68), (L - 0.65) / 0.35), a)
def chrome(x, c1, w1, c2, w2, a1=0.30, a2=0.24):
    """baked reflection of polished metal (as the game's plate textures): a sharp bright streak at c1 and a dark band at c2"""
    return a1 * np.exp(-((x - c1) / w1) ** 2) - a2 * np.exp(-((x - c2) / w2) ** 2)
def metal(L):
    """USER 10:34 ("dull ... compared to the true metal look ... knight plate armor"): bright, nearly neutral steel as the game's
    knight / heavy infantry plate (texture pack), not the dark blue-grey of the first version"""
    L = np.clip(L, 0, 1); return lerp(METAL_LO, METAL_HI, L)
# USER 2026-12-16 10:47 ("keep the look but apply the sort of grey/purple colour you had before"): the first version's slate tint
# (r 0.81 : g 0.88 : b 1.0, from steel()) on the knight-like brightness; METAL_TINT picks a variant
METAL_TINTS = {'knight': ((0.05, 0.055, 0.055), (0.95, 0.975, 0.92)),
               'slate': ((0.045, 0.05, 0.07), (0.80, 0.86, 0.98)),
               'violet': ((0.05, 0.045, 0.075), (0.86, 0.84, 0.99))}
METAL_LO, METAL_HI = METAL_TINTS[os.environ.get('METAL_TINT', 'violet')]   # USER 10:47: grey / purple
_KD = {}
def knight_detail(h, w, zoom, seed):
    """zero-mean scratch / grime detail from a clean area of the knight's plate (texture pack C_HU_FL_BODY), its baked lighting
    removed (minus a wide blur), mirror-tiled to h x w at zoom x and randomly offset"""
    from scipy import ndimage
    if 'p' not in _KD:
        im = np.asarray(Image.open(os.path.join(HI_SRC, 'C_HU_FL_BODY.dds')).convert('RGB')).astype(float) / 255
        L = (im @ np.array([0.30, 0.55, 0.15]))[650:845, 650:765]                 # clean plate (no background corner)
        _KD['p'] = np.clip(L - ndimage.gaussian_filter(L, 10), -0.15, 0.15)
    p = _KD['p']; t = np.block([[p, p[:, ::-1]], [p[::-1], p[::-1, ::-1]]])      # seamless by mirroring
    t = np.asarray(Image.fromarray(((t + 0.5) * 255).clip(0, 255).astype(np.uint8)).resize((int(t.shape[1] * zoom), int(t.shape[0] * zoom)), Image.BICUBIC)).astype(float) / 255 - 0.5
    r = np.random.RandomState(seed); oy, ox = r.randint(0, t.shape[0]), r.randint(0, t.shape[1])
    ny, nx = -(-(h + oy) // t.shape[0]), -(-(w + ox) // t.shape[1])
    return np.tile(t, (ny, nx))[oy:oy + h, ox:ox + w]
def hair(L):
    L = np.clip(L, 0, 1); return lerp((0.07, 0.045, 0.025), (0.52, 0.36, 0.22), L ** 0.95)
def raster_labels(obj, res, extra=None):
    """per texel: bone index of the triangle covering it (-1 none) and the 3D position (bind pose); triangles in obj order"""
    T = smfw.tris(obj); v = obj['vb'][:, :3]; uv = obj['vb'][:, 6:8] * res
    vb = np.zeros(len(v), int); vb[obj['w']['v']] = obj['w']['b']
    lab = -np.ones((res, res), int); pos = np.zeros((res, res, 3))
    for t in T:
        p = uv[t]; x0, y0 = np.floor(p.min(0)).astype(int); x1, y1 = np.ceil(p.max(0)).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, res - 1), min(y1, res - 1)
        if x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        (ax, ay), (bx, by), (cx, cy) = p
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9: continue
        w0 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den; w1 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den; w2 = 1 - w0 - w1
        m = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
        if not m.any(): continue
        b = np.bincount(vb[t]).argmax()
        ys, xs = np.nonzero(m); lab[ys + y0, xs + x0] = b
        pos[ys + y0, xs + x0] = (w0[m, None] * v[t[0]] + w1[m, None] * v[t[1]] + w2[m, None] * v[t[2]])
    # fill uncovered texels from the nearest covered one (keeps DXT blocks / mip edges clean)
    from scipy import ndimage
    miss = lab < 0
    if miss.any() and (~miss).any():
        _, (iy, ix) = ndimage.distance_transform_edt(miss, return_indices=True)
        lab = lab[iy, ix]; pos = pos[iy, ix]
    return lab, pos
def body_texture(pk, body_src, W):
    """C_HL_D00's body texture recoloured part by part (256 x 256, the original layout)"""
    hp = os.path.join(HI_SRC, 'C_HL_D00_BODY.dds')
    src = open(hp, 'rb').read() if os.path.exists(hp) else pk.read('C_HL_D00_BODY.dds')   # 1024 upscale if present, else the game's 256
    org = np.asarray(Image.open(io.BytesIO(src)).convert('RGB')).astype(float) / 255
    res = org.shape[0]; k = res // 256                                             # pixel sizes below are for 256, times k
    lab, pos = raster_labels(body_src, res)
    names = body_src['bones']; bn = np.array([names[i] for i in lab.ravel()]).reshape(lab.shape)
    L = org @ np.array([0.30, 0.55, 0.15]); L = np.clip((L - 0.05) / 0.75, 0, 1)
    import matplotlib.colors as mc
    hsv = mc.rgb_to_hsv(org); S, Vv = hsv[..., 1], hsv[..., 2]
    hairm = np.isin(bn, list(BEARD)) | (bn == 'Bip01 Head')
    hand = np.char.endswith(bn.astype(str), 'Hand'); foot = np.char.endswith(bn.astype(str), 'Foot') | np.char.endswith(bn.astype(str), 'Calf')
    bright = np.clip((Vv - 0.55) / 0.2, 0, 1) * np.clip((0.42 - S) / 0.15, 0, 1)        # polished studs / plaques
    leath = np.clip((S - 0.42) / 0.12, 0, 1) * (1 - bright)                              # saturated olive = leather
    out = metal(L * 0.95)                                                       # mail: dark gaps, bright links (as the knight's mail)
    out = out * (1 - leath[..., None]) + leather(L * 1.05) * leath[..., None]
    out = out * (1 - bright[..., None]) + gold(L) * bright[..., None]
    # USER 2026-12-16 09:10: "make the chest piece consistent with the rest of the armor like a chest plate in the style and colour
    # of the helmet": the studded vest (front of the torso above the belt) becomes the helm's steel - smooth, a soft highlight, the
    # original plate edges kept faintly - the studs gold rivets, a gold border where the vest meets the mail / belt
    from scipy import ndimage
    torso = np.isin(bn, ['Bip01 Spine', 'Bip01 Spine1', 'Bip01 Spine2'])
    chest = torso & (pos[..., 2] > 3.0) & (pos[..., 1] > 88) & (pos[..., 1] < 133) & ((leath > 0.3) | (bright > 0.3))
    chest = ndimage.binary_fill_holes(ndimage.binary_closing(chest, iterations=3 * k)) & torso & (pos[..., 1] > 88)
    det = L - ndimage.gaussian_filter(L, 2.0 * k)                               # the plates' edges and stud shading
    hl = np.exp(-((pos[..., 0] - 6) / 9.0) ** 2) * np.clip((pos[..., 1] - 95) / 30, 0, 1)
    kd = knight_detail(res, res, k / 2.0, 7)
    Lc = 0.58 + 0.12 * (pos[..., 1] - 110) / 20 + 0.45 * det + 0.22 * hl + 0.10 * np.clip(bright, 0, 1) + 0.85 * kd
    cp = metal(Lc)
    lbl, nl = ndimage.label(chest); sz = ndimage.sum(chest, lbl, range(1, nl + 1))
    big = lbl == 1 + int(np.argmax(sz))                                         # the vest plate itself (the largest piece); the others are
                                                                                # the stud picture every stud shares and small side pieces
    edge = big & ~ndimage.binary_erosion(big, iterations=2 * k)                 # gold on the plate's outer edge only (holes filled)
    bos = chest & ~big; cp[bos] = metal(0.58 + 0.60 * det[bos] + 0.15 * hl[bos])   # studs: plain raised steel bosses (their own shading kept)
    # the helm's gold T on the chest: an upright down the middle and a band across the upper chest
    tee = big & ((np.abs(pos[..., 0]) < 1.5) | ((pos[..., 1] > 119.5) & (pos[..., 1] < 122.5)))
    cp[tee] = gold(0.70 + 0.35 * det[tee] + 0.12 * hl[tee]); cp[edge] = gold(0.62 + 0.4 * det[edge] + 0.1 * hl[edge])
    stud = tee | edge
    out_chest = (chest, cp); chest_gold = stud
    gaunt = hand | foot
    out[gaunt] = metal(0.18 + L[gaunt] * 0.95)
    gb = gaunt & (bright > 0.3); out[gb] = gold(L[gb])
    # gold cuff band on the gauntlets: the hand bone's first 3 units from the wrist
    for side in 'LR':
        hb = (bn == 'Bip01 %s Hand' % side)
        if hb.any():
            j = W['Bip01 %s Hand' % side][3, :3]; ax = W['Bip01 %s Hand' % side][0, :3]
            d = (pos[hb] - j) @ ax
            band = (d > -0.5) & (d < 2.6); idx = np.argwhere(hb)[band]
            out[idx[:, 0], idx[:, 1]] = gold(np.clip(L[idx[:, 0], idx[:, 1]] * 1.2, 0, 1))
    out[hairm] = hair(L[hairm])
    # gold rings on the beard braids (USER's render): two bands along each braid bone, and on the back braid
    for bnm, rings in (('BoxBone02', (2.0, 5.5)), ('BoxBone03', (2.0, 5.5)), ('Bip01 Ponytail21', (3.0, 7.0))):
        bb = (bn == bnm)
        if not bb.any(): continue
        j = W[bnm][3, :3]; ax = W[bnm][0, :3]; d = (pos[bb] - j) @ ax
        for r0 in rings:
            idx = np.argwhere(bb)[(d > r0) & (d < r0 + 1.3)]
            out[idx[:, 0], idx[:, 1]] = gold(np.clip(L[idx[:, 0], idx[:, 1]] * 1.3 + 0.2, 0, 1))
    ch_, cp_ = out_chest; out[ch_] = cp_[ch_]
    skin = hairm & (hsv[..., 0] < 0.09) & (S > 0.45) & (Vv > 0.35)      # what is left of the face below the helm stays skin
    out[skin] = org[skin]
    spec = np.clip(0.55 + 0.45 * L, 0, 1)                                       # metal shines (the knight's spec is near white)
    spec = spec * (1 - leath) + 0.10 * leath; spec = np.maximum(spec, 0.85 * bright); spec[hairm] = 0.08; spec[gaunt] = 0.75
    spec[ch_] = np.clip(0.85 + 2.0 * kd, 0.35, 1)[ch_]; spec[chest_gold] = 0.95
    return out.clip(0, 1), spec.clip(0, 1)
def vnoise(h, w, cell, seed):
    r = np.random.RandomState(seed); g = r.rand(h // cell + 2, w // cell + 2)
    return np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((w + cell * 2, h + cell * 2), Image.BICUBIC)).astype(float)[cell:cell + h, cell:cell + w] / 255
def armour_texture(ha, hb, hcz):
    S2 = AW_OUT // AW; N = AW * S2; cs = S2 / 2.0                               # cs: noise cells scaled as at the old 2x paint
    col = np.zeros((N, N, 3)); spec = np.zeros((N, N))
    yy, xx = np.mgrid[0:N, 0:N] / S2 + 0.5 / S2
    n1 = vnoise(N, N, int(24 * cs), 1); n2 = vnoise(N, N, int(5 * cs), 2)
    def rect(r): x0, y0, x1, y1 = r; return (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    def put(m, c, s):
        col[m] = c[m] if np.ndim(c) == 3 else c; spec[m] = s[m] if np.ndim(s) == 2 else s
    STEEL = lambda L: metal(0.26 + 1.0 * np.clip(L, 0, 1))                   # USER 10:34: the knight plate's range (~0.35-0.75, mean ~0.57)
    # ---- dark linings and lip
    m = rect(R_DARK); put(m, leather(0.10 + 0.1 * n2), 0.04)
    m = rect(R_LIP); put(m, STEEL(0.18 + 0.05 * n2), 0.2)
    # ---- helm wall
    x0, y0, x1, y1 = R_HELM; m = rect(R_HELM)
    th = (xx - x0) / (x1 - x0) * math.pi; f = (yy - y0) / (y1 - y0)
    yb = 127.0 + 8.0 * np.maximum(0, np.cos(th)) ** 3 - 1.5 * np.maximum(0, -np.cos(th))
    y = HELM_TOP - f * (HELM_TOP - yb); r = 17.9; s = th * r   # arc length from the front centre (in the first helm's units: the design keeps its angles on the smaller helm, USER 13:25)
    ch = chrome(s, 18.0, 3.0, 26.0, 4.5, 0.34, 0.26) + chrome(s, 5.0, 4.0, 40.0, 6.0, 0.10, 0.12)   # USER 10:34: polished, not matte
    ch += chrome(y, 152.0, 2.5, 133.0, 4.0, 0.12, 0.10)                       # sky above, darker towards the lower edge
    L = 0.40 + 0.16 * (y - 138) / 20 + 0.05 * n1 + 0.02 * n2 + ch - 0.18 * f ** 3
    hc = STEEL(L); hs = np.full(L.shape, 0.55)
    g = np.zeros(L.shape, bool)
    g |= (y > 143.6) & (y < 147.4)                                           # brow band
    g |= (np.abs(s) < 2.1) & (y < 147.4)                                     # the T's upright
    g |= y < yb + 1.5                                                        # bottom rim
    g |= y > HELM_TOP - 1.3                                                  # top rim
    g |= (np.abs(s - 13.2) < 0.9) & (y < 147.4)                             # face plate frame
    g |= (np.abs(s - 13.2) < 3.0) & (y > 143.6) & (y < 147.4)
    slit = (y > 138.6) & (y < 141.4) & (s > 3.4) & (s < 10.2)
    slit_o = (y > 137.6) & (y < 142.4) & (s > 2.6) & (s < 11.0) & ~slit
    g |= slit_o
    gl = 0.52 + 0.05 * n2 + 0.15 * (1 - f) + 1.3 * ch                           # gold takes the same reflection, stronger
    hc[g] = gold(gl[g]); hs[g] = 0.9
    hc[slit] = (0.02, 0.015, 0.01); hs[slit] = 0.0
    for sx in (4.6, 6.8, 9.0):                                               # breathing holes under the slits
        for sy in (135.9,):
            d = np.hypot(s - sx, y - sy); hole = d < 0.55; hc[hole] = (0.02, 0.02, 0.02); hs[hole] = 0
    for k in range(1, 9):                                                    # rivets on the band
        d = np.hypot(s - (4.0 + 6.5 * k), y - 145.5); rv = d < 0.6; hc[rv] = STEEL(0.75 + 0 * d[rv]); hs[rv] = 0.9
    for k in range(5):                                                       # rivets down the face plate frame and the back seam
        for sx in (15.0, math.pi * r - 1.2):
            d = np.hypot(s - sx, y - (131 + 3.0 * k)); rv = d < 0.55; hc[rv] = gold(0.9 + 0 * d[rv]); hs[rv] = 0.9
    d = np.hypot(s / 1.0, (y - 149.6) / 1.15); gem = d < 1.7; ring = (d >= 1.7) & (d < 2.4)
    hc[ring] = gold(0.85 + 0 * d[ring]); gc = lerp((0.35, 0.0, 0.02), (1.0, 0.25, 0.2), 1 - d / 1.7); hl = np.hypot(s - 0.5, y - 150.3) < 0.45
    hc[gem] = gc[gem]; hc[gem & hl] = (1, 0.8, 0.75); hs[gem] = 1.0
    col[m] = hc[m]; spec[m] = hs[m]
    # ---- helm top
    x0, y0, x1, y1 = R_CAP; m = rect(R_CAP)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; rr = np.hypot(xx - cx, yy - cy) / ((x1 - x0) / 2)
    tc = STEEL(0.50 - 0.15 * rr + 0.06 * n1 + chrome((xx - cx) / ((x1 - x0) / 2) + (yy - cy) / ((y1 - y0) / 2), -0.5, 0.18, 0.25, 0.3)); ts = np.full(rr.shape, 0.6)
    tg = (rr > 0.86) | ((np.abs(xx - cx) < 1.6) & (rr < 0.86)) | ((np.abs(yy - cy) < 1.6) & (rr < 0.86)) | (rr < 0.12)
    tc[tg] = gold(0.7 + 0.2 * n2[tg]); ts[tg] = 0.9
    col[m] = tc[m]; spec[m] = ts[m]
    # ---- pauldrons: 3 lames, each a third of the chart height
    x0, y0, x1, y1 = R_PAUL; m = rect(R_PAUL)
    u = (xx - x0) / (x1 - x0); v = (yy - y0) / (y1 - y0); band = np.minimum((v * 3).astype(int), 2); vb_ = v * 3 - band
    al = math.degrees(PA0) + (math.degrees(PA1) - math.degrees(PA0)) * u
    cha = chrome(al, 25.0, 14.0, 62.0, 18.0) + chrome(vb_, 0.35, 0.12, 0.75, 0.12, 0.10, 0.10)
    L = 0.32 + 0.20 * vb_ + 0.06 * n1 + 0.03 * n2 - 0.14 * (1 - vb_) ** 6 + cha
    pc = STEEL(L); ps = np.full(L.shape, 0.55)
    pg = (vb_ > 0.84) | (u < 0.035) | (u > 0.965)                           # gold lower edge of every lame and the ends
    pc[pg] = gold(0.50 + 0.25 * vb_[pg] + 0.08 * n2[pg] + 1.3 * cha[pg]); ps[pg] = 0.9
    # scroll on the first lame, front (alpha +55) and back (-55): a gold spiral with a red gem in its eye
    for ac in (55.0, -55.0):
        px_ = (al - ac) / 18.0; py_ = (vb_ - 0.5) / 0.42
        on = (band == 0)
        rr_ = np.hypot(px_, py_); ang = np.arctan2(py_, px_)
        spiral = np.abs(((rr_ * 7.0 - ang / (math.pi)) % 2.0) - 1.0) < 0.28
        sp = on & spiral & (rr_ < 0.95) & (rr_ > 0.18)
        pc[sp] = gold(0.85 + 0.1 * n2[sp]); ps[sp] = 0.95
        gem = on & (rr_ < 0.16); pc[gem] = lerp((0.5, 0.02, 0.03), (1.0, 0.3, 0.25), 1 - rr_[gem] / 0.16); ps[gem] = 1
        rim = on & (rr_ >= 0.95) & (rr_ < 1.05); pc[rim] = gold(0.75 + 0 * rr_[rim]); ps[rim] = 0.9
    col[m] = pc[m]; spec[m] = ps[m]
    # ---- skirt plates
    for vi, (rr_, hem) in enumerate([(r_, False) for r_ in R_PLATES] + [(r_, True) for r_ in R_PLATES2]):
        x0, y0, x1, y1 = rr_; m = rect(rr_); u = (xx - x0) / (x1 - x0); v = (yy - y0) / (y1 - y0)
        ridge = np.exp(-((u - 0.5) / 0.16) ** 2); nv = vnoise(N, N, int(9 * cs), 10 + vi)
        chp = chrome(u, 0.40, 0.07, 0.68, 0.10, 0.26, 0.20) + chrome(v, 0.62, 0.10, 0.85, 0.07, 0.08, 0.10)
        L = 0.22 + 0.22 * v + 0.08 * ridge + 0.06 * n1 + 0.08 * (nv - 0.5) + (0.0, 0.05, -0.04, 0.02, -0.02)[vi] - 0.16 * (np.abs(u - 0.5) > 0.44) + chp
        L -= 0.12 * (v < 0.22)                                                 # shadow of the tier above
        L += 0.25 * (v > 0.9) * (v < 0.97)                                    # bevelled lower edge
        qc = STEEL(L); qs = np.full(L.shape, 0.55)
        for rx in (0.3, 0.7):
            d = np.hypot((u - rx) * (x1 - x0), (v - 0.12) * (y1 - y0)); rv = d < 2.6
            qc[rv] = gold(0.8 - 0.25 * d[rv] / 2.6); qs[rv] = 0.95
        if hem:
            hg = (v > 0.84) | (np.abs(u - 0.5) > 0.46); qc[hg] = gold(0.6 + 0.3 * v[hg]); qs[hg] = 0.9
        col[m] = qc[m]; spec[m] = qs[m]
    col, spec = fine_detail(col, spec, N, cs)
    img = Image.fromarray((col.clip(0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))   # painted at full size: a touch of anti-aliasing
    sp = Image.fromarray((spec.clip(0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
    return np.asarray(img).astype(float) / 255, np.asarray(sp).astype(float) / 255
def fine_detail(col, spec, N, cs):
    """the detail the 2048 atlas can carry (USER 09:18 "increase fidelity"): hammered grain on the steel, a fine sheen on the gold,
    the gold bands / rivets / rims embossed (lit from above), and a thin engraved line inside the wider gold bands"""
    from scipy import ndimage
    r, g_, b_ = col[..., 0], col[..., 1], col[..., 2]
    gold_m = (r > b_ + 0.12) & (r > 0.30) & (g_ > b_)                      # gold pixels (steel is neutral, the gem red: g < b)
    mx = col.max(2); mn = col.min(2)
    steel_m = ~gold_m & (mx - mn < 0.08) & (mx > 0.10)                       # neutral grey = metal (linings brown, slits black, gem red)
    kd = knight_detail(N, N, 2.0 * cs / 2.0, 11)
    col[steel_m] += (0.85 * kd[steel_m])[:, None]                            # fine wear ~ the knight's (std ~0.08)
    spec[steel_m] = np.clip(0.88 + 2.2 * kd[steel_m], 0.35, 1.0)
    f1 = vnoise(N, N, max(1, int(1.5 * cs)), 21); f2 = vnoise(N, N, max(2, int(5 * cs)), 22)
    ham = 1 + 0.10 * (f1 - 0.5) + 0.08 * (f2 - 0.5)                      # hammered / brushed
    col[steel_m] *= ham[steel_m, None]
    gs = 1 + 0.06 * (f1 - 0.5); col[gold_m] *= gs[gold_m, None]
    # emboss: height = blurred gold mask; light from above (v decreasing = up the texture for every chart)
    h = ndimage.gaussian_filter(gold_m.astype(float), 1.2 * cs)
    sh = np.zeros_like(h); sh[1:-1] = h[:-2] - h[2:]                      # > 0 on a top edge, < 0 on a bottom edge
    col *= (1 + 1.6 * np.clip(sh, -0.25, 0.25))[..., None]
    # engraved line: inside gold bands at least ~8 px (512 space: ~2 px) thick, a thin dark groove a third of the way in
    d = ndimage.distance_transform_edt(gold_m)
    wide = ndimage.maximum_filter(d, size=int(8 * cs)) > 5.5 * cs
    groove = gold_m & wide & (np.abs(d - 2.2 * cs) < 0.55 * cs)
    col[groove] *= 0.55; spec[groove] *= 0.6
    return col.clip(0, 1), spec
def save_dds(arr, path, kind='dxt1'):
    a = (np.clip(arr, 0, 1) * 255).astype(np.uint8)
    if a.ndim == 2: a = np.repeat(a[..., None], 3, 2)
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as t: Image.fromarray(a).save(t.name)
    # full mip-map chain (as the texture pack's 1024 textures: no shimmer at a distance), cluster fit for cleaner DXT1 blocks
    subprocess.run(['convert', t.name, '-define', 'dds:compression=%s' % kind, '-define', 'dds:cluster-fit=true', path], check=True,
                   env=dict(os.environ, MAGICK_THREAD_LIMIT='1'))   # one thread: the same bytes every run
    os.remove(t.name)
def generate(data1, outdir):
    mesh, info = build(data1)
    pk = info['pk']; src = smfw.read(pk.read('C_HL_D00.SMFX'))
    # USER 2026-12-18 ("tidy up the hands ... so they aren't so blocky/clay looking"; "Worn + Battle Harness"): rounder fists, steel lames
    import dwarf_hands as DHN
    mesh = dict(mesh, objs=[mesh['objs'][0], DHN.subdivide_hands(mesh['objs'][1], smfw), mesh['objs'][2]])
    bt, bs = body_texture(pk, src['objs'][1], info['W'])
    bt, bs = DHN.paint(bt, bs, DHN.uv_mask([(src['objs'][1], smfw)], bt.shape[0]))
    at, as_ = armour_texture(*info['helm'])
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, NAME + '.SMFX'), 'wb').write(smfw.write(mesh))
    save_dds(bt, os.path.join(outdir, NAME + '_BODY.dds')); save_dds(bs, os.path.join(outdir, NAME + '_SPEC.dds'))
    save_dds(at, os.path.join(outdir, NAME + '_ARM.dds')); save_dds(as_, os.path.join(outdir, NAME + '_ARMSPEC.dds'))
    item_picture(mesh, bt, at, pk, os.path.join(outdir, '..', '..', 'itemimage', 'A_HL_DAR%02d.dds' % ITEM_VARIANT))
    # USER 2026-12-16 09:10 ("on the extra dwarf looks yes by all means add them"): the game's looks 1 (horned helm, C_HL_D01) and
    # 2 (winged helm, C_HL_D02) as items too - pictures A_HL_DAR19953 / 19954 from the game's own meshes and textures
    for look in (1, 2):
        item_picture(smfw.read(pk.read('C_HL_D0%d.SMFX' % look)), None, None, pk,
                     os.path.join(outdir, '..', '..', 'itemimage', 'A_HL_DAR%02d.dds' % (ITEM_VARIANT - 3 + look)))
    # USER 2026-12-16 14:52 ("If you can paint one yes"): the Battle Harness portrait - the dwarf's look 3 picture
    # UV_HU_HERO_DWARF_3_Prt (the game's is another dwarf, a horned helm, never seen: look 3 had no mesh) painted as the Slayer's
    # and Thane's (dwarf_slayer_gen.portrait / tools/looks/paint_prt.py)
    import dwarf_slayer_gen as S
    S.portrait(mesh, bt, bs, at, as_, os.path.join(outdir, '..', '..', 'portrait', 'UV_HU_HERO_DWARF_3_Prt.dds'), frame=PRT_FRAME)
    return mesh, info, (bt, bs, at, as_)
PRT_FRAME = (np.array([2.0, 138.0, 8.0]), 28.0)   # portrait focus / half size: the great helm and the beard
ITEM_VARIANT = 0x4C00 + 31 * 16 + 3   # eq.c: LK_MARK + DW_KEY * 16 + look 3 -> ItemImage A_HL_DAR19955.dds (Dwarf armour type 50)
def item_picture(mesh, bt, at, pk, path):
    """Barracks item picture as tools/looks/item_images.py: the look front-on, upper body, black, 128 x 128 DXT1"""
    import render as R
    from PIL import ImageEnhance
    if bt is not None:
        R._tc[(NAME + '_BODY').lower()] = np.dstack([bt, np.ones(bt.shape[:2])]).astype(np.float32)
        R._tc[(NAME + '_ARM').lower()] = np.dstack([at, np.ones(at.shape[:2])]).astype(np.float32)
    objs = [dict(verts=o['vb'][:, :3].astype(float), uvs=o['vb'][:, 6:8], tris=smfw.tris(o), tex=smfw.mat_tex(o['mat'], 0), marker=False)
            for o in mesh['objs']]
    c = np.array([0.0, 128.0, 6.0]) if bt is not None else np.array([0.0, 132.0, 6.0])   # the game's looks: their hood / helm is taller
    im = R.render(pk, objs, 256, 256, 172, pitch=5, focus=(c, 36), bg=(0, 0, 0)).resize((128, 128), Image.LANCZOS)
    im = ImageEnhance.Brightness(im).enhance(1.25)
    os.makedirs(os.path.dirname(path), exist_ok=True); im.save(path, pixel_format='DXT1')

if __name__ == '__main__':
    mesh, info, tex = generate(sys.argv[1], sys.argv[2])
    print({k: v for k, v in info.items() if k not in ('H', 'W', 'pk')})
