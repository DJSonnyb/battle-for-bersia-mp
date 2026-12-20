#!/usr/bin/env python3
"""USER 2026-12-19 08:25: a second look for Kendal from the KUF2 Kendal model (Kendal.blend, extracted by kendal_extract.py to an
npz). Converts the KUF2 body + cloth onto Kendal's Heroes skeleton (C_KENDAL.SAF, bind pose = C_HP_KD's):

  axes      KUF2 (z up, face -y, left +x, metres) -> Heroes (y up, face +z, left -x): (x, y, z) -> (-x, z, -y) * S (S = hip height
            ratio 108.1 / KUF2 hip). The mirror flips handedness, so every triangle's winding is reversed.
  re-pose   KUF2 stands in an A-pose (arms ~60 deg down), Heroes' bind pose has them ~27 deg down. Every Heroes bone b gets a
            rigid map v -> R_b (v - Jk_b) + Jh_b (Jk = the KUF2 joint, estimated from the vertices both bones weight; Jh = the
            Heroes joint; R_b turns the KUF2 bone direction onto the Heroes one; bones without their own direction take the
            parent's R). Each vertex is moved by its KUF2 weights (linear blend), so elbows / shoulders bend smoothly.
  weights   141 KUF2 groups -> the Heroes bones: same Biped names kept; fingers -> Hand; face / visor / jaw / eye / lip groups and
            the neck -> Head; the pauldron boxbones B_Boxbone_01 / 02 -> the clavicle of their side; the cloth objects' chain
            bones -> by position (front tabard -> the Heroes tabard chain BoxBone_s01-s04, back panel / side banners / helm
            streamers -> body bones, see cloth_weights). At most 3 bones per vertex (as the game's / our Slayer meshes), renormalised.
"""
import sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks'))
import pack, saf

def conv(P): return np.stack([-P[..., 0], P[..., 2], -P[..., 1]], -1)

def heroes_joints(data1, mats=False):
    Pk = pack.Pack(data1)
    fr, B = saf.read_saf(Pk.read('C_KENDAL.SAF'))
    if mats: return {b['name']: np.linalg.inv(b['ib']) for b in B}
    return {b['name']: np.linalg.inv(b['ib'])[3, :3] for b in B}, {b['name']: b['parent'] for b in B}

def body_weights(D, k):
    P = D[k + '/P']; G = list(D[k + '/groups'])
    W = np.zeros((len(P), len(G))); W[D[k + '/wv'], D[k + '/wb']] = D[k + '/ww']
    return P, G, W

def rot_between(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b)
    v = np.cross(a, b); c = a @ b
    if np.linalg.norm(v) < 1e-9: return np.eye(3)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx * (1 / (1 + c))

def map_group(g):
    if g.startswith('Bip01 L Finger'): return 'Bip01 L Hand'
    if g.startswith('Bip01 R Finger'): return 'Bip01 R Hand'
    if g == 'B_Boxbone_01': return 'Bip01 R Clavicle'      # KUF2 x < 0 = Heroes right (+x)
    if g == 'B_Boxbone_02': return 'Bip01 L Clavicle'
    if g.startswith('B_'): return 'Bip01 Head'
    return g

# Heroes bones the KUF2 groups land on, beyond map_group (decided per vertex below)
PAULDRON = {'B_Boxbone_01': 'BoxBone_L03', 'B_Boxbone_02': 'BoxBone_L01'}   # the Heroes pauldron bones (250 vertices each in C_HP_KD)
HELM_BONE = 'BoxBone_mask'      # C_HP_KD's whole helmet (crest included) rides on it; it tilts 70-83 deg in motions 6 and 33-36
FACE_MATS = (1, 2, 3)           # KUF2 materials FACE / EYE / FUR: the face under the helmet -> Bip01 Head (seen when the helm tilts)
CHAIN = [('Bip01 Pelvis', 'Bip01 Spine'), ('Bip01 Spine', 'Bip01 Spine1'), ('Bip01 Spine1', 'Bip01 Spine2'),
         ('Bip01 Spine2', 'Bip01 Neck'), ('Bip01 Neck', 'Bip01 Head')]

def kuf2_joints(P, G, W, Jh, S):
    """KUF2 joint estimates, already in Heroes axes and units"""
    gi = G.index
    def bnd(c, p, th=0.15):
        m = (W[:, gi(c)] > th) & (W[:, gi(p)] > th)
        return conv(P[m].mean(0)) * S if m.sum() >= 5 else None
    J = {}
    J['Bip01 Spine'] = bnd('Bip01 Spine', 'Bip01 Pelvis'); J['Bip01 Spine1'] = bnd('Bip01 Spine1', 'Bip01 Spine')
    J['Bip01 Spine2'] = bnd('Bip01 Spine2', 'Bip01 Spine1'); J['Bip01 Head'] = bnd('Bip01 Head', 'Bip01 Spine2')
    J['Bip01 Neck'] = J['Bip01 Spine2'] + (J['Bip01 Head'] - J['Bip01 Spine2']) * 0.7
    for s in 'LR':
        J['Bip01 %s Thigh' % s] = bnd('Bip01 %s Thigh' % s, 'Bip01 Pelvis')
        J['Bip01 %s Calf' % s] = bnd('Bip01 %s Calf' % s, 'Bip01 %s Thigh' % s)
        J['Bip01 %s Foot' % s] = bnd('Bip01 %s Foot' % s, 'Bip01 %s Calf' % s)
        J['Bip01 %s Toe0' % s] = bnd('Bip01 %s Toe0' % s, 'Bip01 %s Foot' % s)
        J['Bip01 %s Clavicle' % s] = bnd('Bip01 %s Clavicle' % s, 'Bip01 Spine2')
        J['Bip01 %s Forearm' % s] = bnd('Bip01 %s Forearm' % s, 'Bip01 %s UpperArm' % s)
        J['Bip01 %s Hand' % s] = bnd('Bip01 %s Hand' % s, 'Bip01 %s Forearm' % s)
        # shoulder: the upper arm is nearly as thick as it is long (its cloud axis is useless) -> the vertices the upper arm shares
        # with the clavicle or the chest, any weight (about 20 vertices; the 0.15 boundary has only 1-9)
        m = (W[:, gi('Bip01 %s UpperArm' % s)] > 0.05) & ((W[:, gi('Bip01 %s Clavicle' % s)] > 0.05) | (W[:, gi('Bip01 Spine2')] > 0.05))
        J['Bip01 %s UpperArm' % s] = conv(P[m].mean(0)) * S
        fm = np.zeros(len(P), bool)
        for g in G:
            if g.startswith('Bip01 %s Finger' % s): fm |= W[:, gi(g)] > 0.5
        J['_%s fingers' % s] = conv(P[fm].mean(0)) * S
        J['_%s toetip' % s] = conv(P[W[:, gi('Bip01 %s Toe0' % s)] > 0.5].mean(0)) * S
    mir = np.array([-1, 1, 1])
    for k in list(J):
        if ' L ' in k or k.startswith('_L'):
            r = k.replace(' L ', ' R ') if ' L ' in k else '_R' + k[2:]
            if J.get(k) is not None and J.get(r) is not None:
                a = (J[k] + J[r] * mir) / 2; J[k] = a; J[r] = a * mir   # the KUF2 body is symmetric: one estimate per pair
    J['Bip01 Pelvis'] = (J['Bip01 L Thigh'] + J['Bip01 R Thigh']) / 2
    return J

def bone_maps(Jk, Jh, par):
    """Heroes bone -> (R, Jk, Jh): v -> R (v - Jk) + Jh"""
    dirs = {}
    for s in 'LR':
        for a, b in (('UpperArm', 'Forearm'), ('Forearm', 'Hand'), ('Thigh', 'Calf'), ('Calf', 'Foot'), ('Foot', 'Toe0')):
            dirs['Bip01 %s %s' % (s, a)] = (Jk['Bip01 %s %s' % (s, b)] - Jk['Bip01 %s %s' % (s, a)], Jh['Bip01 %s %s' % (s, b)] - Jh['Bip01 %s %s' % (s, a)])
        dirs['Bip01 %s Hand' % s] = (Jk['_%s fingers' % s] - Jk['Bip01 %s Hand' % s], Jh['Dummy0%s_%shand' % ('7' if s == 'L' else '8', s)] - Jh['Bip01 %s Hand' % s])
    M = {}
    order = list(Jh)   # SAF order: parents first
    for b in order:
        if b in dirs: R = rot_between(*dirs[b])
        elif par.get(b) in M: R = M[par[b]][0]
        else: R = np.eye(3)
        if b in Jk and Jk[b] is not None: M[b] = (R, Jk[b], Jh[b])
        elif par.get(b) in M:   # no KUF2 joint of its own: ride rigidly with the parent
            Rp, jk, jh = M[par[b]]; M[b] = (Rp, jk, jh)
        else: M[b] = (R, Jh[b], Jh[b])
    # the boundary estimates for the ankles (boot cuff) and the neck (gorget) sit too high: feet and head follow their parent's
    # map instead (no rotation; moved by what the parent's map does at the joint) - no stretch at the ankle / collar, soles stay
    # on the ground, the helmet stays on the collar
    def follow(b, p):
        R, jk, jh = M[p]; at = Jk[b]; d = R @ (at - jk) + jh - at
        M[b] = (np.eye(3), at, at + d)
    for s in 'LR':
        follow('Bip01 %s Foot' % s, 'Bip01 %s Calf' % s); M['Bip01 %s Toe0' % s] = M['Bip01 %s Foot' % s]
    follow('Bip01 Neck', 'Bip01 Spine2'); M['Bip01 Head'] = M['Bip01 Neck']
    for b in ('Bip01 Ponytail1', 'BoxBone_mask'): M[b] = M['Bip01 Head']
    return M

def smooth(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

def cloth_weights(name, Q, Jh):
    """per-vertex {heroes bone: weight} for a KUF2 cloth object (Q = its vertices in Heroes space, before the re-pose)"""
    out = []
    s_chain = ['BoxBone_s01', 'BoxBone_s02', 'BoxBone_s03', 'BoxBone_s04']
    sy = [Jh[b][1] for b in s_chain]
    for p in Q:
        y = p[1]
        if name == 'mantle' and p[2] > 5:          # front tabard -> the Heroes tabard chain (segment k = joint k .. joint k+1)
            w = {}
            if y >= sy[0]: w = {'Bip01 Spine': 1.0}
            else:
                for k in range(4):
                    lo = sy[k + 1] if k < 3 else -1e9
                    if y >= lo:
                        w = {s_chain[k]: 1.0}
                        if k < 3:   # blend 6 units round the joint below
                            t = smooth((sy[k + 1] + 6 - y) / 12)
                            if t > 0: w = {s_chain[k]: 1 - t, s_chain[k + 1]: t}
                        break
            out.append(w)
        elif name == 'mantle':                      # back panel: pelvis at the belt, half on each thigh at the hem
            t = smooth((Jh['Bip01 Pelvis'][1] + 5 - y) / 80)
            out.append({'Bip01 Pelvis': 1 - 0.7 * t, 'Bip01 L Thigh': 0.35 * t, 'Bip01 R Thigh': 0.35 * t})
        elif name in ('l_mantle', 'r_mantle'):      # side banners: hang from pauldron + clavicle, the lower part with the chest
            s = 'L' if p[0] < 0 else 'R'; pb = 'BoxBone_L01' if s == 'L' else 'BoxBone_L03'
            t = smooth((138 - y) / 70)               # (rigid on the pauldron they swung out like flags when the arm moved)
            out.append({pb: 0.55 * (1 - t), 'Bip01 %s Clavicle' % s: 0.45 * (1 - t) + 0.3 * t, 'Bip01 Spine1': 0.7 * t})
        else:                                       # helm streamers: head at the crest, the upper back lower down
            t = smooth((205 - y) / 60)
            out.append({'Bip01 Head': 1 - t, 'Bip01 Spine2': t})
    return out

def convert(npz, data1, keep_face=True, curl=1.0, grip_shift=None):
    D = np.load(npz)
    Jh, par = heroes_joints(data1); Jw = heroes_joints(data1, True)
    P, G, W = body_weights(D, 'c_esh_kd000')
    # scale: Heroes hip height / KUF2 hip height
    gi = G.index
    hip = P[(W[:, gi('Bip01 L Thigh')] > 0.15) & (W[:, gi('Bip01 Pelvis')] > 0.15)][:, 2].mean()
    S = Jh['Bip01 L Thigh'][1] / hip
    Jk = kuf2_joints(P, G, W, Jh, S)
    M = bone_maps(Jk, Jh, par)
    for s, d in (grip_shift or {}).items():   # the fist onto the weapon handle (USER 09:1x: "not quite gripping ... off centre")
        R, jk, jh = M['Bip01 %s Hand' % s]; M['Bip01 %s Hand' % s] = (R, jk, jh + np.asarray(d, float))
    parts = []
    # ---- body
    mats = D['c_esh_kd000/mat']; lv = D['c_esh_kd000/lv'].reshape(-1, 3)
    face_v = np.zeros(len(P), bool); face_v[lv[np.isin(mats, FACE_MATS)].ravel()] = True
    Pc, Rc = curl_fingers(P, G, W, curl, True); Q = conv(Pc) * S    # joints / maps above come from the original pose; the fists only move finger vertices
    vw = []
    for i in range(len(P)):
        w = {}
        for g in np.nonzero(W[i] > 1e-4)[0]:
            gn = G[g]; hb = PAULDRON.get(gn) or map_group(gn)
            w[hb] = w.get(hb, 0) + W[i, g]
        vw.append(w)
    parts.append(('body', Q, vw, face_v, Rc))
    for nm in ('mantle', 'l_mantle', 'r_mantle', 'tail'):
        k = 'c_esh_kd000_' + nm
        Qc = conv(D[k + '/P']) * S
        parts.append((nm, Qc, cloth_weights(nm, Qc, Jh), np.zeros(len(Qc), bool), None))
    def xf(b):
        if b in PAULDRON.values() or b == HELM_BONE: return M[par[b]]   # rigid with the clavicle / head
        if b.startswith('BoxBone_s'): return M['Bip01 Spine']            # the tabard chain: with the spine
        return M[b] if b in M else (np.eye(3), Jh[b], Jh[b])
    out = []
    for nm, Q, vw, face_v, Rc in parts:
        X = np.zeros_like(Q); finalw = []
        for i, w in enumerate(vw):
            tot = sum(w.values()); acc = np.zeros(3)
            for b, a in w.items():
                R, jk, jh = xf(b); acc += a / tot * (R @ (Q[i] - jk) + jh)
            X[i] = acc
            # skin weights: the helmet (body material, mostly head) -> the helmet bone; top 3, renormalised
            if nm == 'body' and not face_v[i] and w.get('Bip01 Head', 0) / tot >= 0.5:
                w = {HELM_BONE if b == 'Bip01 Head' else b: a for b, a in w.items()}
            top = sorted(w.items(), key=lambda kv: -kv[1])[:3]
            s = sum(a for _, a in top); finalw.append([(b, a / s) for b, a in top])
        out.append(dict(name=nm, X=X, w=finalw, S=S, w_src=vw, R_of=lambda b: xf(b)[0], Rc=Rc))
    if grip_shift is None and GRIP:   # second pass: move each fist so the weapon handle (Dummy hand bone's y axis) runs through it
        sh = {}
        for s in 'LR':
            dm = 'Dummy07_Lhand' if s == 'L' else 'Dummy08_Rhand'
            o, ax = Jw[dm][3, :3], Jw[dm][1, :3] / np.linalg.norm(Jw[dm][1, :3])
            mid = np.zeros(len(P), bool)
            for f in (1, 2, 3, 4):
                for j in ('1', '2'): mid |= W[:, G.index('Bip01 %s Finger%d%s' % (s, f, j))] > 0.5
            prox = np.zeros(len(P), bool)
            for f in (1, 2, 3, 4): prox |= W[:, G.index('Bip01 %s Finger%d' % (s, f))] > 0.5
            X0 = out[0]['X']
            c = GRIP_MIX * X0[mid].mean(0) + (1 - GRIP_MIX) * X0[prox].mean(0)   # inside the curl: between knuckles and fingertips
            d = c - o; perp = d - (d @ ax) * ax
            sh[s] = -perp + np.asarray(GRIP_NUDGE.get(s, (0, 0, 0)), float)
        return convert(npz, data1, keep_face, curl, sh)
    return out, D, Jh, Jk, M

def rodrigues(axis, ang):
    a = axis / np.linalg.norm(axis); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K

GRIP = True; GRIP_MIX = 0.5; GRIP_NUDGE = {'L': (-3.0, -1.5, 0), 'R': (3.0, -1.5, 0)}   # shaft behind the knuckle plates (side-view check)
CURL = 1.0   # scale on FIST (tuned for the weapon grip)
FIST = {1: (75, 85, 60), 2: (75, 85, 60), 3: (78, 85, 60), 4: (80, 85, 60), 0: (20, 30, 25)}   # degrees per finger segment (0 = thumb)

def curl_fingers(P, G, W, k=1.0, want_rot=False):
    """KUF2's relaxed open gauntlets -> fists (Heroes Kendal holds a weapon in each hand at the Dummy hand bones): each finger
    segment turns about its own base joint (boundary of the segment and its parent), the turns add up along the finger; vertices
    move by their finger weights (linear blend), so the knuckles bend smoothly"""
    gi = G.index; P = P.copy(); RC = np.repeat(np.eye(3)[None], len(P), 0)   # per-vertex rotation (for the normals)
    pel = P[W[:, gi('Bip01 Pelvis')] > 0.5].mean(0)
    for s in 'LR':
        hand = 'Bip01 %s Hand' % s
        hc = P[W[:, gi(hand)] > 0.5].mean(0)
        def seg(f, j): return 'Bip01 %s Finger%d%s' % (s, f, '' if j == 0 else str(j))
        def bjoint(c, p):
            m = (W[:, gi(c)] > 0.1) & (W[:, gi(p)] > 0.1)
            return P[m].mean(0) if m.sum() >= 2 else P[W[:, gi(c)] > 0.5].mean(0)
        tips = np.mean([P[W[:, gi(seg(f, 2))] > 0.5].mean(0) for f in (1, 2, 3, 4)], 0)
        bases = np.mean([bjoint(seg(f, 0), hand) for f in (1, 2, 3, 4)], 0)
        d = tips - bases; d /= np.linalg.norm(d)
        n = pel - hc; n[2] = 0; n -= (n @ d) * d; n /= np.linalg.norm(n)          # palm faces the thigh in the A-pose
        X = np.zeros_like(P); wsum = np.zeros(len(P)); RX = np.zeros((len(P), 3, 3))
        for f in range(5):
            prev = hand; T = (np.eye(3), np.zeros(3))
            if f == 0:
                dt = P[W[:, gi(seg(0, 2))] > 0.5].mean(0) - bjoint(seg(0, 0), hand); dt /= np.linalg.norm(dt)
                axis = np.cross(dt, n)
            else: axis = np.cross(d, n)
            for j in range(3):
                g = seg(f, j); jp = bjoint(g, prev)
                R = rodrigues(axis, np.radians(FIST[f][j] * (k if f else min(1.0, k + 0.3))))
                # compose: x -> R (x - jp') + jp' applied after the earlier segments' turn (jp' = jp moved by them)
                R0, t0 = T; jpm = R0 @ jp + t0
                T = (R @ R0, R @ (t0 - jpm) + jpm)
                axis = R @ axis
                w = W[:, gi(g)]; sel = w > 1e-4
                X[sel] += w[sel, None] * (P[sel] @ T[0].T + T[1]); wsum[sel] += w[sel]; RX[sel] += w[sel, None, None] * T[0]
                prev = g
        sel = wsum > 0
        P[sel] = X[sel] + (1 - wsum[sel])[:, None] * P[sel]
        RC[sel] = RX[sel] + (1 - wsum[sel])[:, None, None] * np.eye(3)
    return (P, RC) if want_rot else P

NAME = 'C_HP_KDX0'
BRIGHT = 1.12   # USER 2026-12-19 (preview): "brighten slightly"
SPEC_GAIN = float(__import__('os').environ.get('KENDAL_SPEC', '2.4'))   # USER 16:08 "no shine" (1.0 = Test 62-64)
CONTRAST = (1.45, 1.25) if __import__('os').environ.get('KENDAL_SPEC', '2.4') != '1.0' else (1.0, 1.0)
PART_KEYS = {'body': 'c_esh_kd000', 'mantle': 'c_esh_kd000_mantle', 'l_mantle': 'c_esh_kd000_l_mantle',
             'r_mantle': 'c_esh_kd000_r_mantle', 'tail': 'c_esh_kd000_tail'}

TEAM_COLS = [(85, 94, 117), (84, 69, 34), (83, 29, 18), (43, 72, 25), (66, 32, 90), (82, 50, 28)]   # C_HU_W1_Team_1..6 (saturated mean)
TEAM_W, TEAM_H = 256, 1024
TEAM_SAT = 2.2   # USER 09:41 (12 team colours): chroma boost so the recoloured 5-11 are not washed out

def is_team_tri(name, X, t):
    """the front tabard (mantle triangles in front of the legs) = Kendal's team-colour piece, as on C_HP_KD"""
    return name == 'mantle' and (X[t, 2] > 5).all()

def team_rect(D, out):
    """UV rectangle (u0, v0, u1, v1; Blender v up) of the front tabard in the body atlas"""
    o = [x for x in out if x['name'] == 'mantle'][0]; k = PART_KEYS['mantle']
    lv = D[k + '/lv'].reshape(-1, 3); luv = D[k + '/luv'].reshape(-1, 3, 2)
    sel = np.array([is_team_tri('mantle', o['X'], t) for t in lv])
    uv = luv[sel].reshape(-1, 2); pad = 2 / 1024
    return (uv[:, 0].min() - pad, uv[:, 1].min() - pad, uv[:, 0].max() + pad, uv[:, 1].max() + pad)

def build_mesh(out, D, Jh, M, par, template, team=True):
    """object 0: the body (KUF2 body + cloth, one atlas); object 1 (team): the front tabard on its own team-colour texture,
    the way C_HP_KD keeps its tabard in object 1 (material C_HP_KD_Team)"""
    import smfw
    rect = team_rect(D, out) if team else None
    objs = {0: dict(VB=[], IDX=[], WV=[], WB=[], WW=[], bones=[], bi={}, key={}), 1: dict(VB=[], IDX=[], WV=[], WB=[], WW=[], bones=[], bi={}, key={})}
    for o in out:
        k = PART_KEYS[o['name']]
        lv = D[k + '/lv']; luv = D[k + '/luv']; lnr = D[k + '/lnr']
        Rv = []
        for i, w in enumerate(o['w_src']):
            R = np.zeros((3, 3)); tot = sum(w.values())
            for b, a in w.items(): R += a / tot * o['R_of'](b)
            Rv.append(R)
        for ti in range(len(lv) // 3):
            tv = lv[ti * 3:ti * 3 + 3]
            oi = 1 if (team and is_team_tri(o['name'], o['X'], tv)) else 0
            ob = objs[oi]; tri = []
            fx = o['X'][tv]; fn = np.cross(fx[2] - fx[0], fx[1] - fx[0])   # face normal (winding as written below)
            fn = fn / (np.linalg.norm(fn) + 1e-12)
            for li in range(ti * 3, ti * 3 + 3):
                v = lv[li]; u, vv = float(luv[li, 0]), float(luv[li, 1])
                if oi == 1: u, vv = (u - rect[0]) / (rect[2] - rect[0]), (vv - rect[1]) / (rect[3] - rect[1])
                uv = (round(u, 5), round(1 - vv, 5))
                ln = lnr[li] if o['Rc'] is None else o['Rc'][v] @ lnr[li]   # + the fists' finger turns
                n = Rv[v] @ conv(ln); nl = np.linalg.norm(n)
                n = n / nl if nl > 1e-6 else (fn if np.linalg.norm(fn) > 0.5 else np.array([0.0, 1.0, 0.0]))   # a few KUF2 loops have no normal (degenerate faces)
                kk = (o['name'], v, uv, tuple(np.round(n, 2)))
                if kk not in ob['key']:
                    ob['key'][kk] = len(ob['VB']); ob['VB'].append(np.r_[o['X'][v], n, uv])
                    for b, a in o['w'][v]:
                        b = str(b)
                        if b not in ob['bi']: ob['bi'][b] = len(ob['bones']); ob['bones'].append(b)
                        ob['WV'].append(ob['key'][kk]); ob['WB'].append(ob['bi'][b]); ob['WW'].append(a)
                tri.append(ob['key'][kk])
            ob['IDX'].append([tri[0], tri[2], tri[1]])   # the mirror reverses the winding
    res = []
    for oi, (nm, mat) in enumerate(((NAME + '_0', smfw.mat_set(template['objs'][0]['mat'], NAME + '_Body', {0: NAME + '_Body.BMP', 1: NAME + '_Spec.BMP'})),
                                    (NAME + '_1', smfw.mat_set(template['objs'][1]['mat'], NAME + '_Team', {0: NAME + '_TEAM.bmp'})))):
        ob = objs[oi]
        if not ob['VB']: continue
        VB = np.array(ob['VB'], np.float32); assert len(VB) < 65536, len(VB)
        w = np.zeros(len(ob['WV']), smfw.WD); w['v'] = ob['WV']; w['b'] = ob['WB']; w['w'] = ob['WW']
        t0 = template['objs'][min(oi, 1)]
        res.append(dict(t0, name=nm, _name=None, mat=mat, prim=0, vb=VB, idx=np.array(ob['IDX'], np.uint16).ravel(), bones=ob['bones'], _bones=None, w=w))
    P = np.concatenate([o['vb'][:, :3] for o in res])
    return dict(head=template['head'], objs=res, bbox=np.r_[P.min(0), P.max(0)].astype(np.float32)), rect

def team_textures(base_rgb, rect):
    """the tabard cut out of the body colour (before the relief shading) at TEAM_W x TEAM_H, then 6 team versions: the pale
    cloth takes a light wash of the team colour, the darker ornament / stains take it strongly (as C_HU_W1_Team's tabard)"""
    from PIL import Image
    H, W = base_rgb.shape[:2]
    x0, x1 = int(rect[0] * W), int(np.ceil(rect[2] * W)); y0, y1 = int((1 - rect[3]) * H), int(np.ceil((1 - rect[1]) * H))
    crop = Image.fromarray((np.clip(base_rgb[y0:y1, x0:x1], 0, 1) * 255).astype(np.uint8)).resize((TEAM_W, TEAM_H), Image.LANCZOS)
    c = np.asarray(crop).astype(np.float32) / 255
    lum = c @ np.array([0.3, 0.59, 0.11]); cloth = np.percentile(lum, 80)
    a = np.clip((cloth - lum) / 0.3 + 0.62, 0.62, 1.0)[..., None]      # (0.22 read too faint for teams 2 / 6 in the preview)
    outs = [c]
    for col in TEAM_COLS:
        t = np.array(col, float); t = t / t.max()
        t = np.clip(t.mean() + (t - t.mean()) * TEAM_SAT, 0, 1.2)   # more colour: the game makes brown and the 6 new colours (7-12)
                                                                     # from _1 by changing its team hue only - a pale _1 gave pale ones
        outs.append(np.clip(lum[..., None] * ((1 - a) + a * t * 1.6), 0, 1))
    return outs   # [neutral (the KUF2 colours), team 1..6]

def uv_mask(D, parts_mats, H, Wd):
    """mask of the atlas covered by the given (object key, material ids or None) triangles"""
    from PIL import Image, ImageDraw
    im = Image.new('L', (Wd, H), 0); d = ImageDraw.Draw(im)
    for k, mats in parts_mats:
        luv = D[k + '/luv'].reshape(-1, 3, 2); m = D[k + '/mat']
        for t, mi in zip(luv, m):
            if mats is not None and mi not in mats: continue
            d.polygon([(u * Wd, (1 - v) * H) for u, v in t], fill=255)
    return np.asarray(im) > 0

def textures(D, texdir, H_OUT=4096):
    from PIL import Image, ImageFilter
    base = Image.open(os.path.join(texdir, 'kendal_body_cloth_base_color.png')).convert('RGBA')
    nrm = Image.open(os.path.join(texdir, 'kendal_body_cloth_normal_gl.png')).convert('RGB')
    Wd, H = base.size
    b = np.asarray(base).astype(np.float32) / 255; n = np.asarray(nrm).astype(np.float32) / 255 * 2 - 1
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-6
    # Heroes has no normal maps: fold the relief into the colour (a soft top-left key, as the game's own painted textures)
    L = np.array([-0.35, 0.55, 0.76]); L /= np.linalg.norm(L)
    rel = (n @ L) / L[2]
    shade = np.clip(0.62 + 0.38 * rel, 0.55, 1.22)
    cav = np.clip(n[..., 2], 0, 1) ** 0.6           # steep normals (grooves, edges) a little darker
    rgb = b[..., :3] * (0.45 * shade + 0.55)[..., None] * (0.86 + 0.14 * cav)[..., None] * BRIGHT   # USER: "brighten slightly"
    lum = rgb @ np.array([0.3, 0.59, 0.11]); sat = rgb.max(2) - rgb.min(2)
    cloth = uv_mask(D, [(PART_KEYS[p], None) for p in ('mantle', 'l_mantle', 'r_mantle', 'tail')], H, Wd)
    face = uv_mask(D, [('c_esh_kd000', FACE_MATS)], H, Wd)
    metal = np.clip(1 - sat * 2.2, 0, 1)
    edge = np.clip(1 - n[..., 2], 0, 1) * 1.6
    # USER 2026-12-19 16:08 (Iddy's stream): "looks a bit washed out compared to Kendal 1 ... the armor doesn't have any shine at all":
    # the plate's spec averaged 0.19 against the classic look's 0.44 (C_HP_KD_Spec) -> x SPEC_GAIN on the metal (cloth / face kept as
    # they were), and the colour a touch more contrast (CONTRAST: darker shadows, brighter highlights; mean about the same)
    spec = np.clip((lum * 1.35 + edge * 0.35) * metal * (0.45 + 0.55 * shade / 1.22) * SPEC_GAIN, 0, 1)
    spec[cloth] *= 0.18 / SPEC_GAIN; spec[face] *= 0.12 / SPEC_GAIN
    rgb = np.clip(rgb, 0, 1) ** CONTRAST[0] * CONTRAST[1]
    alpha = b[..., 3] >= 0.5
    def up(a, mode=Image.LANCZOS):
        if a.ndim == 2: return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((Wd, H_OUT), mode)).astype(np.float32) / 255
        return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((Wd, H_OUT), mode)).astype(np.float32) / 255
    col = up(rgb); sp = up(spec); al = up(alpha.astype(np.float32), Image.NEAREST) > 0.5
    return col, sp, al, b[..., :3] * BRIGHT

def fist_hole(Xh, ax, origin, res=0.25):
    """centre of the fist's opening, looking down the weapon handle (axis ax through origin): the fist's vertices projected on
    the plane across the handle, drawn as dots, the region enclosed by them (not reachable from the picture's border) and the
    point in it farthest from any dot. Returns (centre in 3D on the plane through origin, radius) or None if the fist is open."""
    import cv2
    a = ax / np.linalg.norm(ax); u = np.cross(a, [0, 1, 0] if abs(a[1]) < 0.9 else [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(a, u)
    q = np.c_[(Xh - origin) @ u, (Xh - origin) @ v]
    lo = q.min(0) - 2; n = ((q.max(0) + 2 - lo) / res).astype(int) + 1
    img = np.zeros((n[1], n[0]), np.uint8)
    for x, y in ((q - lo) / res).astype(int): cv2.circle(img, (int(x), int(y)), max(1, int(0.7 / res)), 255, -1)
    ff = img.copy(); mask = np.zeros((n[1] + 2, n[0] + 2), np.uint8); cv2.floodFill(ff, mask, (0, 0), 128)
    hole = (ff == 0).astype(np.uint8)
    if hole.sum() < 4: return None
    dt = cv2.distanceTransform(hole, cv2.DIST_L2, 5); y, x = np.unravel_index(np.argmax(dt), dt.shape)
    c2 = np.array([x, y]) * res + lo
    return origin + c2[0] * u + c2[1] * v, float(dt.max() * res)
