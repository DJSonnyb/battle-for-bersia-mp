#!/usr/bin/env python3
"""Kendal's KUF2 look: swinging cloth for the side banners and the helmet streamers.

USER 2026-12-19 16:08 (Iddy's stream): "the side pieces of fabric, they're not animated, so they're just bent in place. And same
goes for the tassels that are on his head ... either remove them or add like the cloth physics that the normal tabard has" ->
18:03 "Add the cloth first then publish". The classic tabard swings on four bones (BoxBone_s01-04) that his motions animate; the
banners and streamers had no bones of their own (they rode the pauldrons / chest and the head / back rigidly).

  Chains appended to C_KENDAL.SAF (35 bones -> 35 + 17; the existing indices stay; only Kendal uses this skeleton):
    KD_BanL0-3 / KD_BanR0-3  the side banners, hanging from the forearms (as KUF2 rigs them), 4 segments
    KD_StrA0-2 / B / C        the three streamers from the helmet crest (Bip01 Head) down his back, 3 segments
  Rest shape = the mesh's own (the chain runs down the middle of each strip as modelled), so the stand pose looks as before.
  Every motion is simulated like the Arein cape (arein_cape.py): verlet points (4 substeps a frame at 30 fps), exact segment
  lengths, a bending limit, the body as capsules from his joints (the armour's bulk), the ground, air drag and, for the walk / run
  cycles (in place in the files), a head wind at the gait speed; looping motions run three times and keep the last cycle. The body
  is posed as the engine draws it (the root's x / z held where the motion starts).

  kendal_cloth.chains(X_by_part, H)  -> chain definitions (rest points in the bind pose)
  kendal_cloth.weights(name, X, chains) -> per-vertex [(bone, w)] for a part (<= 3 bones)
  kendal_cloth.build_saf(saf_d, chains) -> SAF bytes with the 14 bones and their tracks
"""
import sys, os, math, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(TOOLS))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); sys.path.insert(0, TOOLS)
import saf
from orc_archer_gen import saf_raw, track
from arein_cape import mat2q, push_out, ground_speed

FPS = 30.0; SUB = 4; ITER = 5; G = np.array([0, -980.0, 0])
# (chain, part, parent bone, segments, side of the part (x sign; 0 = all), drag, damping)
# The banners hang from the forearms (KUF2's own cloth bones B_D00_* start under the vambrace: the strips' tops sit under the
# forearm in the bind pose); the three streamers (KUF2 chains B_D00 / B_D01 / B_D02 of the tail) from the helmet crest.
# 'side' = the KUF2 chain whose vertices make the strip (None = the whole part)
SPEC = [('KD_BanL', 'l_mantle', 'Bip01 L Forearm', 4, None, 6.0, 0.10),    # heavy cloth: more drag / damping (the arm swings fast)
        ('KD_BanR', 'r_mantle', 'Bip01 R Forearm', 4, None, 6.0, 0.10),
        ('KD_StrA', 'tail', 'Bip01 Head', 3, 'D00', 3.2, 0.03),
        ('KD_StrB', 'tail', 'Bip01 Head', 3, 'D01', 3.2, 0.03),
        ('KD_StrC', 'tail', 'Bip01 Head', 3, 'D02', 3.2, 0.03)]
# collision capsules: (bone, end bone or None = along the bone's x by `len`, radius incl. armour, len)
CAPS = [('Bip01 Pelvis', 'Bip01 Spine1', 25.0, 0), ('Bip01 Spine1', 'Bip01 Neck', 24.0, 0), ('Bip01 Head', None, 15.0, 22),
        ('Bip01 L Thigh', 'Bip01 L Calf', 14.0, 0), ('Bip01 R Thigh', 'Bip01 R Calf', 14.0, 0),
        ('Bip01 L Calf', 'Bip01 L Foot', 11.0, 0), ('Bip01 R Calf', 'Bip01 R Foot', 11.0, 0),
        ('Bip01 L UpperArm', 'Bip01 L Forearm', 11.0, 0), ('Bip01 R UpperArm', 'Bip01 R Forearm', 11.0, 0),
        ('Bip01 L Forearm', 'Bip01 L Hand', 8.0, 0), ('Bip01 R Forearm', 'Bip01 R Hand', 8.0, 0)]

def bind_world(H):
    return {b['name']: np.linalg.inv(b['ib']) for b in H}

def pose(H, a, f):
    """world matrices as the engine draws a motion: the root's x / z held at its first key (smfx_render.pose_skin)"""
    W = {}
    for i, b in enumerate(H):
        pos, rot = b['tracks'][a]; t = np.array(saf.sample(pos, f, 'v', b['t']), float); q = saf.sample(rot, f, 'q', b['q'])
        if i == 0 and len(pos): t[0], t[2] = pos['v'][0][0], pos['v'][0][2]
        L = np.eye(4); L[:3, :3] = saf.qmat(q); L[3, :3] = t
        W[b['name']] = L @ W[b['parent']] if b['parent'] in W else L
    return W

def _resample(pts, n):
    """n + 1 points at equal arc length along the polyline pts"""
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    s = np.linspace(0, d[-1], n + 1)
    return np.array([np.array([np.interp(v, d, pts[:, k]) for k in range(3)]) for v in s]), d[-1] / n

def chains(parts, H, labels=None):
    """parts: {part name: X (bind-pose vertices)}; labels: {part: per-vertex KUF2 chain ('D00' / 'D01' / 'D02' / '')}"""
    Wb = bind_world(H); out = []
    for nm, part, par, n, side, drag, damp in SPEC:
        X = parts[part]; sel = np.ones(len(X), bool)
        if side: sel = np.array([l == side for l in labels[part]])
        Xs = X[sel]
        # the strip's middle line: centroids of 12 bands down its length (top = highest)
        y0, y1 = Xs[:, 1].max(), Xs[:, 1].min(); bands = np.linspace(y0, y1, 13); cen = []
        for a, b in zip(bands[:-1], bands[1:]):
            s_ = Xs[(Xs[:, 1] <= a + 1e-6) & (Xs[:, 1] >= b - 1e-6)]
            if len(s_): cen.append(s_.mean(0))
        cen = np.array(cen); cen[0] = Xs[Xs[:, 1] > y0 - 4].mean(0)    # the hanging point: the top edge
        P, seg = _resample(cen, n)
        d = P[-1] - P[0]; d /= np.linalg.norm(d)
        u, s_, vt = np.linalg.svd(Xs - Xs.mean(0)); w = vt[0] if abs(vt[0] @ d) < 0.7 else vt[1]   # across the strip
        w = w - (w @ d) * d; w /= np.linalg.norm(w)
        if (w[2] if part != 'tail' else w[0]) < 0: w = -w
        out.append(dict(name=nm, part=part, parent=par, n=n, side=side, sel=sel, P=P, seg=seg, drag=drag, damp=damp,
                        bones=['%s%d' % (nm, k) for k in range(n)], A_loc=(np.r_[P[0], 1] @ np.linalg.inv(Wb[par]))[:3],
                        s_loc=w @ np.linalg.inv(Wb[par][:3, :3])))
    return out

def frames(c, P, Wp):
    """world matrices (rows) of the chain's bones for points P, parent world Wp"""
    s0 = c['s_loc'] @ Wp[:3, :3]; out = []
    for k in range(c['n']):
        d = P[k + 1] - P[k]; d /= np.linalg.norm(d)
        s = s0 - (s0 @ d) * d; s /= np.linalg.norm(s); z = np.cross(d, s)
        M = np.eye(4); M[0, :3] = d; M[1, :3] = s; M[2, :3] = z; M[3, :3] = P[k]; out.append(M)
    return out

def caps_world(W):
    A = []; C = []; R = []
    for b, e, r, l in CAPS:
        a = W[b][3, :3]; c = W[e][3, :3] if e else a + W[b][0, :3] * l
        A.append(a); C.append(c); R.append(r)
    return np.array(A), np.array(C), np.array(R)

def solve(P, A, seg, caps, iters=ITER):
    push_acc = np.zeros_like(P); n = len(P) - 1
    for _ in range(iters):
        P[0] = A
        for k in range(1, n + 1):
            d = P[k] - P[k - 1]; P[k] = P[k - 1] + d / (np.linalg.norm(d) + 1e-9) * seg
        for k in range(n - 1):                    # bending: k .. k+2 at least 1.6 segments
            d = P[k + 2] - P[k]; l = np.linalg.norm(d)
            if l < 1.6 * seg:
                corr = d / (l + 1e-9) * (1.6 * seg - l) / 2
                if k == 0: P[k + 2] += 2 * corr
                else: P[k] -= corr; P[k + 2] += corr
        # collisions: joints and segment midpoints
        mids = (P[1:] + P[:-1]) / 2; pts = np.r_[P[1:], mids]
        push, _ = push_out(pts, *caps)
        for i in np.where(np.abs(push).sum(1) > 0)[0]:
            if i < n: P[i + 1] += push[i]; push_acc[i + 1] += push[i]
            else:
                k = i - n; P[k + 1] += push[i] * 0.5; push_acc[k + 1] += push[i] * 0.5
                if k > 0: P[k] += push[i] * 0.5; push_acc[k] += push[i] * 0.5
        g = np.minimum(P[1:, 1] - 1.0, 0); P[1:, 1] -= g; push_acc[1:, 1] -= g
        P[0] = A
    return P, push_acc

def simulate(H, frames_n, cs, log=False):
    """per motion, per chain: (frames, n + 1, 3) points"""
    res = []
    for a, nfr in enumerate(frames_n):
        Ws = [pose(H, a, f) for f in range(nfr)]
        sp = ground_speed(H, a, nfr); wind = np.array([0, 0, -1.0]) * sp * FPS
        loop = nfr > 6 and np.abs(Ws[0]['Bip01 Pelvis'][3, :3] - Ws[-1]['Bip01 Pelvis'][3, :3]).max() < 4
        out_a = []
        for c in cs:
            def anchor(W): return (np.r_[c['A_loc'], 1] @ W[c['parent']])[:3]
            def run(Wl, P, Pp, rec):
                out = []; dt = 1.0 / FPS / SUB; prev = None
                for W in Wl:
                    c1 = caps_world(W); A1 = anchor(W)
                    if prev is None: prev = (c1, A1)
                    c0, A0 = prev
                    for s_ in range(SUB):
                        t = (s_ + 1) / SUB; caps = tuple(x0 * (1 - t) + x1 * t for x0, x1 in zip(c0, c1)); A = A0 * (1 - t) + A1 * t
                        vel = P - Pp; acc = G + c['drag'] * (wind * (0.45 if c['part'] != 'tail' else 1.0) - vel / dt)   # heavy banners: less lift from the run's head wind
                        Pn = P + vel * (1 - c['damp']) + acc * dt * dt; Pp = P; P = Pn
                        P, ap = solve(P, A, c['seg'], caps)
                        Pp = Pp + ap * 0.9
                        v_ = P - Pp; sv = np.linalg.norm(v_, axis=1, keepdims=True); Pp = P - v_ * np.minimum(1, (12.0 if c['part'] != 'tail' else 25.0) / (sv + 1e-9))
                    prev = (c1, A1)
                    if rec: out.append(P.copy())
                return P, Pp, out
            # start: the rest shape carried by the parent from the bind pose, settled in the first pose
            Wb = bind_world(H); R0 = np.linalg.inv(Wb[c['parent']]) @ Ws[0][c['parent']]
            P = (np.c_[c['P'], np.ones(len(c['P']))] @ R0)[:, :3]; Pp = P.copy()
            P, Pp, _ = run([Ws[0]] * 20, P, Pp, False)
            if loop:
                for _ in range(2): P, Pp, _ = run(Ws, P, Pp, False)
            P, Pp, rec = run(Ws, P, Pp, True)
            out_a.append(np.array(rec))
        res.append(out_a)
        if log: print('motion %d: %d frames, gait %.1f, loop %s' % (a, nfr, sp, loop), flush=True)
    return res

ROOT = 'Bip01'
def build_saf(saf_d, cs, log=False):
    from elf_gen import field
    fr, H = saf.read_saf(saf_d); na, nb, raw = saf_raw(saf_d)
    assert not any(b['name'].startswith('KD_') for b in H), 'already has the cloth bones'
    Wb = bind_world(H)
    res = simulate(H, fr, cs, log)
    hdrs = []; tracks = {}
    global ROOT; ROOT = H[0]['name']                       # 'Bip01'
    for ci, c in enumerate(cs):
        B = frames(c, c['P'], Wb[c['parent']])
        for k, nm in enumerate(c['bones']):
            # Test 64h (USER 2026-12-20 08:23 screenshots: ALL of Kendal's weapons float at his head / shoulders): the engine numbers a
            # skeleton's bones in tree order (depth first), and the K2A weapon slots name bones by that number (20 Dummy08_Rhand,
            # 13 Dummy07_Lhand - the game's file is already in tree order). Chains hung from the forearms / head came BEFORE the hand
            # dummies in that walk (13 -> KD_StrB1, 20 -> Bip01 L Forearm). Each chain's first bone now hangs from the ROOT (ROOT
            # below; appended after the root's own child, so it is walked last) and follows its forearm / head through per-frame
            # position + rotation keys - file order = tree order again, every game bone keeps its number.
            par = ROOT if k == 0 else c['bones'][k - 1]; Wp = Wb[par] if k == 0 else B[k - 1]
            loc = B[k] @ np.linalg.inv(Wp); q = mat2q(loc); t = loc[3, :3]
            h = field(nm) + field(par) + struct.pack('<16f', *np.linalg.inv(B[k]).ravel()) + struct.pack('<16f', *loc.ravel())
            h += struct.pack('<14f', *t, *q, 0, 0, 0, 1, 1, 1, 1)
            hdrs.append((nm, h, t))
        for a in range(na):
            Ps = res[a][ci]; rk = [[] for _ in range(c['n'])]; prev = [None] * c['n']; pk0 = []
            for f in range(len(Ps)):
                Wf = pose(H, a, f); Wpar = Wf[c['parent']]; Fs = frames(c, Ps[f], Wpar)
                for k in range(c['n']):
                    Wp = Wf[ROOT] if k == 0 else Fs[k - 1]
                    Lk = Fs[k] @ np.linalg.inv(Wp); q = mat2q(Lk)
                    if k == 0: pk0.append((f, Lk[3, :3]))
                    if prev[k] is not None and q @ prev[k] < 0: q = -q
                    rk[k].append((f, q)); prev[k] = q
            for k, nm in enumerate(c['bones']):
                t = [h for h in hdrs if h[0] == nm][0][2]
                tracks.setdefault(nm, []).append(track(pk0 if k == 0 else [(0, t)], rk[k]))
    out = bytearray(saf_d[:0x20]) + struct.pack('<III', 12, na, nb + len(hdrs)) + saf_d[0x2C:0x34]
    out += saf_d[0x34:0x34 + 4 * na]
    for name, hdr, tr in raw: out += hdr + b''.join(tr)
    for nm, h, t in hdrs: out += h + b''.join(tracks[nm])
    return bytes(out), res

def _smooth(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

def weights(name, X, cs, parent_w=None):
    """skin weights for a cloth part on its chain(s): by the distance down the chain's middle line; the top 3 units on the
    parent (as before: parent_w(i) gives the part's old weights there), blending into the first bone over the next 8; each
    segment blends into the next over 5 units round the joint"""
    mine = [c for c in cs if c['part'] == name]; out = []
    for i, p in enumerate(X):
        own = [c_ for c_ in mine if c_['sel'][i]] if len(mine) > 1 else mine
        c = own[0] if own else min(mine, key=lambda c_: np.min(np.linalg.norm(c_['P'] - p, axis=1)))
        best = None
        for k in range(c['n']):
            a, b = c['P'][k], c['P'][k + 1]; ab = b - a; t = np.clip((p - a) @ ab / (ab @ ab), 0, 1)
            dd = np.linalg.norm(a + t * ab - p)
            if best is None or dd < best[0]: best = (dd, k, t)
        _, k, t = best; s = (k + t) * c['seg']                 # distance from the top
        if s < 3 and parent_w is not None:
            out.append(parent_w(i)); continue
        w = {}
        top = _smooth((s - 3) / 8)
        if k == 0 and top < 1 and parent_w is not None:
            for b_, a_ in parent_w(i): w[b_] = w.get(b_, 0) + a_ * (1 - top)
            w[c['bones'][0]] = w.get(c['bones'][0], 0) + top
        else:
            j = s / c['seg']; kk = min(int(j), c['n'] - 1); f = j - kk
            if f > 1 - 5 / c['seg'] / 2 and kk < c['n'] - 1:
                g = _smooth((f - (1 - 5 / c['seg'] / 2)) / (5 / c['seg']))
                w = {c['bones'][kk]: 1 - g, c['bones'][kk + 1]: g}
            elif f < 5 / c['seg'] / 2 and kk > 0:
                g = _smooth((5 / c['seg'] / 2 - f) / (5 / c['seg']))
                w = {c['bones'][kk]: 1 - g, c['bones'][kk - 1]: g}
            else: w = {c['bones'][kk]: 1.0}
        top3 = sorted(w.items(), key=lambda kv: -kv[1])[:3]; tot = sum(a_ for _, a_ in top3)
        out.append([(b_, a_ / tot) for b_, a_ in top3 if a_ > 1e-4])
    return out
