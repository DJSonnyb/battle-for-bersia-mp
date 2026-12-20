#!/usr/bin/env python3
"""Arein looks (arein_gen.py): the cape's bones. USER 2026-12-16 15:46 ("if you need a cape reference - Gerald himself has a cape
which changes with team color too"): Gerald's cape hangs on 12 BoxBones his skeleton animates; the elf skeletons have none, and the
engine skins every vertex to ONE bone (GPU skinning: one bone index per vertex), so a long cape on the pelvis / spine would cut
through the legs in every run (the legs swing up to 65 units behind the pelvis).

  12 bones AR_Cape<c><k> (chain c = left / middle / right, k = 0..3 from the shoulders down, 28.5 long, parents Bip01 Spine2 /
  the bone above) are APPENDED to C_HUMAN_ELF_LEADER.SAF and C_ELF.SAF (the existing bone indices - K2A attachments use them -
  stay; 31 + 12 = 43 / 30 + 12 = 42 bones, Gerald's skeleton has 43, Lucretia's 45). Their tracks are simulated for every motion:
  verlet particles at the joints (4 substeps a frame at 30 fps), exact segment lengths, neighbouring chains kept 0.8-1.1 of their
  rest spacing, a bending limit, the body as capsules (PROXY: pelvis / spine / chest, thighs, calves, feet, upper arms, with the
  armour's thickness), inelastic pushes, the ground; air drag 2.6/s and, for the walk / run cycles (in place in the files), a head
  wind at the gait speed (the planted toe sliding back: walk ~5.5, run ~12-14 units a frame) so the cape trails behind. Looping
  motions are run three times and the last cycle kept; the others start from the cape settled in their first pose.

  arein_cape.py SAF_IN SAF_OUT [LEADER|ELF]   (the LEADER bind is the reference: the cape mesh is built in it)
"""
import sys, os, math, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); sys.path.insert(0, HERE)
import saf
# (bone, a, b, radius incl. armour, kind)
PROXY = [
    ('Bip01 Pelvis', (-7, 88, -1), (7, 88, -1), 13.0 + 2.0),
    ('Bip01 Pelvis', (-6, 100, 1.5), (6, 100, 1.5), 11.0 + 2.0),
    ('Bip01 Spine', (-4, 110, 2.5), (4, 110, 2.5), 11.0 + 1.2),
    ('Bip01 Spine1', (-3, 121, 4), (3, 121, 4), 9.5 + 1.2),
    ('Bip01 Spine2', (-3, 131, 3.5), (3, 131, 3.5), 12.0 + 1.2),
    ('Bip01 Spine2', (-7, 140, 1), (7, 140, 1), 9.6 + 1.2),
    ('Bip01 L Thigh', None, None, 8.6 + 2.0), ('Bip01 R Thigh', None, None, 8.6 + 2.0),
    ('Bip01 L Calf', None, None, 7.6 + 1.0), ('Bip01 R Calf', None, None, 7.6 + 1.0),
    ('Bip01 L Foot', None, None, 6.0), ('Bip01 R Foot', None, None, 6.0),
    ('Bip01 L UpperArm', None, None, 5.0 + 2.5), ('Bip01 R UpperArm', None, None, 5.0 + 2.5),
]
CHILD = {'Bip01 L Thigh': 'Bip01 L Calf', 'Bip01 R Thigh': 'Bip01 R Calf', 'Bip01 L Calf': 'Bip01 L Foot', 'Bip01 R Calf': 'Bip01 R Foot',
         'Bip01 L Foot': 'Bip01 L Toe0', 'Bip01 R Foot': 'Bip01 R Toe0', 'Bip01 L UpperArm': 'Bip01 L Forearm', 'Bip01 R UpperArm': 'Bip01 R Forearm'}
CHILD_ELF = dict(CHILD); CHILD_ELF.update({'Bip01 L Foot': None, 'Bip01 R Foot': None})
def local_caps(W0, child=CHILD, scale_from=None):
    """capsules in bone-local coordinates; limb capsules from the joint to the child joint (or 12 along x)"""
    out = []
    for b, a, c, r in PROXY:
        if a is None:
            j = W0[b][3, :3]; ch = child.get(b)
            e = W0[ch][3, :3] if ch in W0 and ch is not None else j + W0[b][0, :3] * 12.0
            ax = e - j; L = np.linalg.norm(ax); ax /= L
            a_, c_ = j + ax * min(r * 0.3, L * 0.2), e - ax * (0.0 if 'Foot' in b else min(r * 0.3, L * 0.2))
        else: a_, c_ = np.array(a, float), np.array(c, float)
        Mi = np.linalg.inv(W0[b])
        out.append((b, (np.r_[a_, 1] @ Mi)[:3], (np.r_[c_, 1] @ Mi)[:3], r))
    return out
def world_caps(lc, W):
    A = np.array([(np.r_[a, 1] @ W[b])[:3] for b, a, c, r in lc]); C = np.array([(np.r_[c, 1] @ W[b])[:3] for b, a, c, r in lc])
    R = np.array([r for b, a, c, r in lc]); return A, C, R
def push_out(P, A, C, R, margin=0.0):
    """P (n,3) -> pushes (n,3) to get every point out of every capsule"""
    ab = C - A; L2 = (ab * ab).sum(1) + 1e-9
    d = P[:, None, :] - A[None]; t = np.clip((d * ab[None]).sum(2) / L2[None], 0, 1)
    q = A[None] + t[..., None] * ab[None]; v = P[:, None, :] - q; dist = np.linalg.norm(v, axis=2) + 1e-9
    pen = (R[None] + margin) - dist
    push = np.zeros_like(P)
    for i in range(P.shape[0]):
        k = np.where(pen[i] > 0)[0]
        if len(k): j = k[np.argmax(pen[i, k])]; push[i] = v[i, j] / dist[i, j] * pen[i, j]
    return push, pen.max(1)
import struct
from orc_archer_gen import saf_raw, track
CH = 3; J = 5; SEG = 28.5
NAMES = [['AR_Cape%d%d' % (c, k) for k in range(J - 1)] for c in range(CH)]
ANCH = np.array([[-9.5, 141.5, -9.5], [0.0, 142.0, -10.5], [9.5, 141.5, -9.5]])   # USER 16:49 (slim): from between the shoulders
FPS = 30.0; SUB = 4; ITER = 6; G = np.array([0, -980.0, 0]); DAMP = 0.035; DRAG = 2.6
def mat2q(M):
    """inverse of saf.qmat (rows convention)"""
    R = M[:3, :3]; t = R[0, 0] + R[1, 1] + R[2, 2]
    # saf.qmat: [[1-2(yy+zz), 2(xy+zw), 2(xz-yw)], [2(xy-zw), 1-2(xx+zz), 2(yz+xw)], [2(xz+yw), 2(yz-xw), 1-2(xx+yy)]]
    if t > 0:
        s = math.sqrt(t + 1.0) * 2; w = 0.25 * s
        x = (R[1, 2] - R[2, 1]) / s; y = (R[2, 0] - R[0, 2]) / s; z = (R[0, 1] - R[1, 0]) / s
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = math.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2; x = 0.25 * s
        w = (R[1, 2] - R[2, 1]) / s; y = (R[0, 1] + R[1, 0]) / s; z = (R[0, 2] + R[2, 0]) / s
    elif R[1, 1] > R[2, 2]:
        s = math.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2; y = 0.25 * s
        w = (R[2, 0] - R[0, 2]) / s; x = (R[0, 1] + R[1, 0]) / s; z = (R[1, 2] + R[2, 1]) / s
    else:
        s = math.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2; z = 0.25 * s
        w = (R[0, 1] - R[1, 0]) / s; x = (R[0, 2] + R[2, 0]) / s; y = (R[1, 2] + R[2, 1]) / s
    q = np.array([x, y, z, w]); return q / np.linalg.norm(q)

def anchors(W, A_loc):
    return (np.c_[A_loc, np.ones(len(A_loc))] @ W['Bip01 Spine2'])[:, :3]

def collision_points(P):
    """joints, segment thirds, and midpoints between neighbouring chains: (points, list of (joint index tuples, weights))"""
    pts = []; wts = []
    for c in range(CH):
        for k in range(1, J):
            pts.append(P[c, k]); wts.append(((c, k, 1.0),))
            for t in (1 / 3, 2 / 3):
                pts.append(P[c, k - 1] * (1 - t) + P[c, k] * t); wts.append(((c, k - 1, 1 - t), (c, k, t)))
    for c in range(CH - 1):
        for k in range(1, J):
            for t in (0.0, 0.5):
                a = P[c, k - 1] * t + P[c, k] * (1 - t); b = P[c + 1, k - 1] * t + P[c + 1, k] * (1 - t)
                pts.append((a + b) / 2); wts.append(((c, k - 1, t / 2), (c, k, (1 - t) / 2), (c + 1, k - 1, t / 2), (c + 1, k, (1 - t) / 2)))
    return np.array(pts), wts

def solve(P, A, caps, rest_h, iters=ITER):
    acc_push = np.zeros_like(P)
    for _ in range(iters):
        P[:, 0] = A
        # chain lengths (exact), root fixed
        for k in range(1, J):
            d = P[:, k] - P[:, k - 1]; l = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
            P[:, k] = P[:, k - 1] + d / l * SEG
        # horizontal neighbours: keep 0.8 .. 1.1 of rest
        for c in range(CH - 1):
            d = P[c + 1, 1:] - P[c, 1:]; l = np.linalg.norm(d, axis=1); r = rest_h[c]
            tgt = np.clip(l, 0.8 * r, 1.1 * r); corr = (d / (l[:, None] + 1e-9)) * ((l - tgt) / 2)[:, None]
            P[c, 1:] += corr; P[c + 1, 1:] -= corr
        # bending: k to k+2 at least 1.7 SEG
        for k in range(J - 2):
            d = P[:, k + 2] - P[:, k]; l = np.linalg.norm(d, axis=1)
            short = l < 1.7 * SEG
            if short.any():
                corr = d[short] / l[short, None] * ((1.7 * SEG - l[short]) / 2)[:, None]
                if k == 0: P[short, k + 2] += 2 * corr
                else: P[short, k] -= corr; P[short, k + 2] += corr
        # collisions (capsules)
        pts, wts = collision_points(P)
        push, _ = push_out(pts, *caps)
        for i in np.where(np.abs(push).sum(1) > 0)[0]:
            ws = wts[i]; s2 = sum(w * w for _, _, w in ws)
            for c, k, w in ws:
                if k > 0: P[c, k] += push[i] * w / s2; acc_push[c, k] += push[i] * w / s2
        g_ = np.minimum(P[:, 1:, 1] - 1.0, 0); P[:, 1:, 1] -= g_; acc_push[:, 1:, 1] -= g_
        P[:, 0] = A
    return P, acc_push

def ground_speed(H, a, nfr):
    """locomotion speed (units / frame): the planted (lowest) toe sliding back; 0 when no gait"""
    if nfr < 8: return 0.0
    names = [b['name'] for b in H]
    toes = [t if t in names else t.replace('Toe0', 'Foot') for t in ('Bip01 L Toe0', 'Bip01 R Toe0')]
    P = np.array([[saf.pose(H, a, f)[t][3, :3] for t in toes] for f in range(nfr)])
    ymin = P[:, :, 1].min(); v = []
    for f in range(nfr - 1):
        s_ = int(np.argmin(P[f, :, 1]))
        if P[f, s_, 1] < ymin + 4 and P[f + 1, s_, 1] < ymin + 4: v.append(P[f + 1, s_, 2] - P[f, s_, 2])
    if len(v) < 3: return 0.0
    sp = -float(np.median(v))
    zr = P[:, :, 2].max() - P[:, :, 2].min()
    return sp if sp > 2.0 and zr > 40 else 0.0

def simulate(H, Hn, child, frames, log=True, W0b=None):
    W0 = saf.pose(H, None, 0)
    lc = local_caps(W0 if W0b is None else W0b, child)
    A_loc = (np.c_[ANCH, np.ones(CH)] @ np.linalg.inv((W0 if W0b is None else W0b)['Bip01 Spine2']))[:, :3]
    rest_h = [np.linalg.norm(ANCH[c + 1] - ANCH[c]) * 1.25 for c in range(CH - 1)]
    def init(W):
        A = anchors(W, A_loc); P = np.zeros((CH, J, 3))
        for c in range(CH):
            for k in range(J): P[c, k] = A[c] + np.array([(c - 1) * 2.5 * k, -SEG * k, -3.0 * k])
        return P
    def run(W_list, P, Pp, wind, record):
        out = []
        dt = 1.0 / FPS / SUB
        prev = None
        for fi, W in enumerate(W_list):
            c1 = world_caps(lc, W); A1 = anchors(W, A_loc)
            if prev is None: prev = (c1, A1)
            c0, A0 = prev
            for s_ in range(SUB):
                t = (s_ + 1) / SUB; caps = tuple(x0 * (1 - t) + x1 * t for x0, x1 in zip(c0, c1)); A = A0 * (1 - t) + A1 * t
                vel = (P - Pp)
                acc = G + DRAG * (wind - vel / dt)
                Pn = P + vel * (1 - DAMP) + acc * dt * dt
                Pp = P; P = Pn
                P, ap = solve(P, A, caps, rest_h)
                Pp = Pp + ap * 0.9                      # inelastic: a push adds no velocity
                v_ = P - Pp; sp_ = np.linalg.norm(v_, axis=2, keepdims=True); Pp = P - v_ * np.minimum(1, 25.0 / (sp_ + 1e-9))
            prev = (c1, A1)
            if record: out.append(P.copy())
        return P, Pp, out
    # bind / rest: settle at the bind pose
    P = init(W0); Pp = P.copy()
    for _ in range(4): P, Pp, _ = run([W0] * 30, P, Pp, np.zeros(3), False)
    bind = P.copy()
    res = []
    for a, nfr in enumerate(frames):
        Ws = [saf.pose(H, a, f) for f in range(nfr)]
        sp = ground_speed(H, a, nfr)
        # wind in the character's frame: the air comes from the front (+z) at the gait speed
        fwd = Ws[0]['Bip01'][2, :3] if False else np.array([0, 0, 1.0])
        wind = -fwd * sp * FPS
        r0 = np.linalg.inv(Ws[0]['Bip01 Pelvis']); r1 = np.linalg.inv(Ws[-1]['Bip01 Pelvis'])
        loop = np.abs(Ws[0]['Bip01 Pelvis'][3, :3] - Ws[-1]['Bip01 Pelvis'][3, :3]).max() < 4 and nfr > 6
        P = init(Ws[0]); Pp = P.copy()
        P, Pp, _ = run([Ws[0]] * 20, P, Pp, wind if loop else np.zeros(3), False)
        if loop:
            for _ in range(2): P, Pp, _ = run(Ws, P, Pp, wind, False)
        P, Pp, out = run(Ws, P, Pp, wind, True)
        res.append(np.array(out))
        if log: print('motion %d: %d frames, gait %.1f/frame, loop %s' % (a, nfr, sp, loop), flush=True)
    return bind, res, A_loc

def frames_of(P):
    """bone world matrices (rows convention) for every chain segment: x = down the chain, y = across (left -> right), z = out"""
    Ws = {}
    for c in range(CH):
        for k in range(J - 1):
            d = P[c, k + 1] - P[c, k]; d /= np.linalg.norm(d)
            a = P[min(c + 1, CH - 1), k] + P[min(c + 1, CH - 1), k + 1] - P[max(c - 1, 0), k] - P[max(c - 1, 0), k + 1]
            s = a - (a @ d) * d; s /= np.linalg.norm(s); n = np.cross(d, s)
            M = np.eye(4); M[0, :3] = d; M[1, :3] = s; M[2, :3] = n; M[3, :3] = P[c, k]; Ws[NAMES[c][k]] = M
    return Ws

def add_bones(saf_d, H, bind, res, A_loc):
    na, nb, raw = saf_raw(saf_d)
    W0 = saf.pose(H, None, 0); Wb = frames_of(bind)
    hdrs = []; tracks = {}
    for c in range(CH):
        for k in range(J - 1):
            nm = NAMES[c][k]; par = 'Bip01 Spine2' if k == 0 else NAMES[c][k - 1]
            Wp = W0[par] if k == 0 else Wb[par]
            loc = Wb[nm] @ np.linalg.inv(Wp); q = mat2q(loc); t = loc[3, :3]
            from elf_gen import field
            h = field(nm) + field(par) + struct.pack('<16f', *np.linalg.inv(Wb[nm]).ravel()) + struct.pack('<16f', *loc.ravel())
            h += struct.pack('<14f', *t, *q, 0, 0, 0, 1, 1, 1, 1)
            hdrs.append((nm, h, t))
    for a, R in enumerate(res):
        Wf = [frames_of(P) for P in R]
        for c in range(CH):
            for k in range(J - 1):
                nm = NAMES[c][k]; rk = []; prev = None
                for f, (Wd, P) in enumerate(zip(Wf, R)):
                    if k == 0:
                        Wp = saf.pose(H, a, f)['Bip01 Spine2']
                    else: Wp = Wd[NAMES[c][k - 1]]
                    loc = Wd[nm] @ np.linalg.inv(Wp); q = mat2q(loc)
                    if prev is not None and q @ prev < 0: q = -q
                    rk.append((f, q)); prev = q
                t = [h for h in hdrs if h[0] == nm][0][2]
                tracks.setdefault(nm, []).append(track([(0, t)], rk))
    out = bytearray(saf_d[:0x20]) + struct.pack('<III', 12, na, nb + len(hdrs)) + saf_d[0x2C:0x34]
    out += saf_d[0x34:0x34 + 4 * na]
    for name, hdr, tr in raw: out += hdr + b''.join(tr)
    for nm, h, t in hdrs: out += h + b''.join(tracks[nm])
    return bytes(out)

# ------------------------------------------------------------------ the cape mesh (bind pose, LEADER)
NCOL = 17; UMAX = 1.5; SUBR = 3
def chain_point(P, c, t):
    k = min(int(math.floor(t)), J - 2); f = t - k
    return P[c, k] * (1 - f) + P[c, k + 1] * f
def row_point(P, t, u):
    a, b, c = chain_point(P, 0, t), chain_point(P, 1, t), chain_point(P, 2, t)
    return a * (u * (u - 1) / 2) + b * (1 - u * u) + c * (u * (u + 1) / 2)
def cape_mesh(bind, t0=0.0, top_bone='Bip01 Spine2', v_out=(0.0, 0.78), v_lin=(0.80, 0.99), top_pts=None):
    """grid rows t (chain parameter, t0 .. 4) x NCOL columns; vertices on the chain bone of their column / segment, the top row
    on top_bone; a lining (inset 0.35, back faces). Returns V, N, UV, bone names, triangles"""
    ts = [t0] + [k + j / SUBR for k in range(J - 1) for j in range(SUBR) if k + j / SUBR > t0 + 0.2] + [J - 1.0]
    us = np.linspace(-UMAX, UMAX, NCOL); R_ = len(ts); C_ = NCOL
    P = np.array([[row_point(bind, t, u) for u in us] for t in ts])
    if top_pts is not None: P[0] = top_pts                       # the top row given (the High Elf's robe: tucked under the cuirass)
    du = np.gradient(P, axis=1); dt = np.gradient(P, axis=0); n = np.cross(du, dt); n /= np.linalg.norm(n, axis=2, keepdims=True)
    if n[R_ // 2, C_ // 2, 2] > 0: n = -n
    def bone(i, j):
        t = ts[i]
        if i == 0: return top_bone
        c = int(np.clip(round(us[j]) + 1, 0, 2)); k = min(int(math.floor(t + 1e-6)), J - 2)
        return NAMES[c][k]
    V = []; N = []; UV = []; BN = []; T = []
    def add(p, nn, uv, b): V.append(p); N.append(nn); UV.append(uv); BN.append(b); return len(V) - 1
    def quad(a, b, c, d, out):
        for tri in ((a, b, c), (a, c, d)):
            cr = np.cross(V[tri[1]] - V[tri[0]], V[tri[2]] - V[tri[0]]); T.append(tri if cr @ out >= 0 else (tri[0], tri[2], tri[1]))
    for side, (va, vb), sgn, inset in (('out', v_out, 1, 0.0), ('lin', v_lin, -1, 0.35)):
        idx = np.zeros((R_, C_), int)
        for i in range(R_):
            for j in range(C_):
                idx[i, j] = add(P[i, j] - n[i, j] * inset, sgn * n[i, j], ((us[j] + UMAX) / (2 * UMAX), va + (vb - va) * (ts[i] - ts[0]) / (ts[-1] - ts[0])), bone(i, j))
        for i in range(R_ - 1):
            for j in range(C_ - 1): quad(idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1], sgn * (n[i, j] + n[i + 1, j + 1]))
    return np.array(V), np.array(N), np.array(UV), BN, np.array(T)

def build_saf(saf_d, which, leader_d=None, log=False):
    """SAF bytes with the 12 cape bones simulated; which = LEADER or ELF (ELF: the proxies / anchors from the LEADER bind)"""
    fr, H = saf.read_saf(saf_d); Hn = {b['name']: b for b in H}
    W0b = None
    if which == 'ELF':
        _, HL = saf.read_saf(leader_d); W0b = saf.pose(HL, None, 0)
    bind, res, A_loc = simulate(H, Hn, CHILD, fr, log=log, W0b=W0b)
    return add_bones(saf_d, H, bind, res, A_loc), bind

if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read(); which = sys.argv[3] if len(sys.argv) > 3 else 'LEADER'
    import pack
    pk = pack.Pack(os.environ.get('DATA1', '/mnt/user-data/uploads/data1.dat'))
    out, bind = build_saf(d, which, pk.read('C_HUMAN_ELF_LEADER.SAF'), log=True)
    open(sys.argv[2], 'wb').write(out)
