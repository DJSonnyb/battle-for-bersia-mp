#!/usr/bin/env python3
"""Scorpion Catapult (USER 2026-12-19 20:52 .. 2026-12-20 08:40, previews approved) + the game's Scorpion re-done (USER 08:08).

  scorpcat_gen.py DATA1_DAT UNITS_DIR UJ_DIR OUTDIR   (UNITS_DIR: the game's Data/Units folder (its K2A files); UJ_DIR: the K2UnitJob.txt to extend)

  C_DU_SC0.SMFX   the Scorpion body type's look 1 (eq.c ea_add / nj_map): objects
                  0 body     the subdivided Scorpion (assets/src/scorpcat/body.npz, its own 2048 black / gold texture + spec)
                  1 wood     the plank platform, the catapult's frame (BoxBone10, the old hut's bone) and arm (SC_ARM), the banner
                             poles, the rope up to the arm (two bones: it stretches between the block and the arm) - C_HU_CP_body
                  2 winch    posts, turning block, rope, drum + cranks (SC_DRUM) - C_DU_SC0_Winch (the catapult wood, lighter)
                  3 team     the banners' cloth and the board shields - the orc infantry's team cloth (teamInfo C_DU_ON_TEAM)
                  4 skulls   the hut's four skulls on the banner poles - C_DU_SC0_Skull (their part of the game's texture)
                  5,6 orc    the orc infantry soldier (C_DU_ON's two objects) on the SC_ copies of the orc's bones
  C_SCORPION.SAF  the game's 60 bones + 9 motions kept; new bones SC_ARM, SC_DRUM, SC_<orc bones> hang from the root BoxBone01
                  (appended: the engine numbers bones in tree order, the game's keep theirs) with per-frame keys in every
                  motion; new motions 9 aim (cocked), 10 fire (throw + the orc winds it back), 11 load, 12 plant.
  C_SCORPION_CATAPULT.K2A  the Scorpion's own slots (moves, claws / sting, Shock Wave stomp, hits, deaths, its sounds) + the
                  mortar man's siege slots 0x24-0x28 (K2MortarUnit) on the new motions.
  C_DU_SP.SMFX + C_DU_SP_Body.dds + C_DU_SP_Spec.dds   the game's Scorpion, subdivided, with its new texture (USER 08:08).
"""
import sys, os, math, struct, io
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); sys.path.insert(0, os.path.join(ROOT, 'scripts', 'tools')); sys.path.insert(0, HERE)
import pack, smfw, saf
import smfx_render as SR
from orc_archer_gen import saf_raw, track, read_k2a, write_k2a
from PIL import Image
import dxt1a

NAME = 'C_DU_SC0'
ARM_K, CUP_H = 0.5, 45.0
CL_AIM, CL_FIRE, CL_LOAD, CL_PLANT, CL_PACK = 9, 10, 11, 12, 13
UP = (5, 50)           # arm at rest after a throw (5 deg forward, on the stop): travelling / fighting - clear of the Scorpion's tail; the set-up starts here
SRC = os.path.join(ROOT, 'assets', 'src', 'scorpcat')

def m2q(R):
    C = R.T; t = np.trace(C)
    if t > 0:
        s = math.sqrt(t + 1) * 2; q = np.array([(C[2, 1] - C[1, 2]) / s, (C[0, 2] - C[2, 0]) / s, (C[1, 0] - C[0, 1]) / s, s / 4])
    elif C[0, 0] > C[1, 1] and C[0, 0] > C[2, 2]:
        s = math.sqrt(1 + C[0, 0] - C[1, 1] - C[2, 2]) * 2; q = np.array([s / 4, (C[0, 1] + C[1, 0]) / s, (C[0, 2] + C[2, 0]) / s, (C[2, 1] - C[1, 2]) / s])
    elif C[1, 1] > C[2, 2]:
        s = math.sqrt(1 + C[1, 1] - C[0, 0] - C[2, 2]) * 2; q = np.array([(C[0, 1] + C[1, 0]) / s, s / 4, (C[1, 2] + C[2, 1]) / s, (C[0, 2] - C[2, 0]) / s])
    else:
        s = math.sqrt(1 + C[2, 2] - C[0, 0] - C[1, 1]) * 2; q = np.array([(C[0, 2] + C[2, 0]) / s, (C[1, 2] + C[2, 1]) / s, s / 4, (C[1, 0] - C[0, 1]) / s])
    q = q / np.linalg.norm(q)
    if np.abs(saf.qmat(q) - R).max() > 1e-4: q = np.array([-q[0], -q[1], -q[2], q[3]])
    assert np.abs(saf.qmat(q) - R).max() < 1e-3, (R, q)
    return q
def T4(v): M = np.eye(4); M[3, :3] = v; return M
def S4(s): M = np.eye(4); M[0, 0] = M[1, 1] = M[2, 2] = s; return M

# ---------------------------------------------------------------- the scene (the approved preview's geometry and poses)
def load_scene():
    os.environ['DRESS'] = '1'; os.environ['SC_DIR'] = HERE
    G = {'__file__': os.path.join(HERE, 'scene.py'), '__name__': 'scene'}
    src = open(os.path.join(HERE, 'scene.py')).read().split('# ---------------- render')[0]
    argv = sys.argv; sys.argv = ['scene', 'none']
    cwd = os.getcwd()
    try: exec(compile(src, 'scene.py', 'exec'), G)
    finally: sys.argv = argv; os.chdir(cwd)
    return G

# ---------------------------------------------------------------- mesh helpers
def normals(P, T):
    N = np.zeros_like(P); fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    for k in range(3): np.add.at(N, T[:, k], fn)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)
def two_sided(P, UV, T, W):
    """generated parts (boxes, prisms, cloth) are drawn from both sides: each triangle twice, the back copy with flipped normals"""
    n = len(P); N = normals(P, T)
    return (np.vstack([P, P]), np.vstack([N, -N]), np.vstack([UV, UV]), np.vstack([T, T[:, ::-1] + n]), W + W)
def make_obj(tpl, name, mat, P, N, UV, T, W, bone_names):
    """W: per vertex [(bone name, weight)]"""
    used = sorted({b for ws in W for b, _ in ws}, key=bone_names.index)
    rid = {b: i for i, b in enumerate(used)}
    rows = [(v, rid[b], w) for v, ws in enumerate(W) for b, w in ws]
    w = np.zeros(len(rows), smfw.WD); w['v'] = [r[0] for r in rows]; w['b'] = [r[1] for r in rows]; w['w'] = [r[2] for r in rows]
    vb = np.hstack([np.asarray(P, np.float32), np.asarray(N, np.float32), np.asarray(UV, np.float32)])
    assert len(vb) < 65536 and len(used) <= 53, (name, len(vb), len(used))
    o = dict(tpl); o.update(flags=1, nuv=1, prim=0, parent='Scene Root', name=name, _parent=None, _name=None, hm=1, mat=mat,
                             vb=np.ascontiguousarray(vb), idx=np.ascontiguousarray(np.asarray(T, np.uint16).ravel()), bones=used, _bones=None, w=w)
    return o
def body_obj(tpl, name, mat, d, tri_sel=None):
    bones = list(d['bones']); T = d['T'] if tri_sel is None else d['T'][tri_sel]
    vs = np.unique(T); remap = np.full(len(d['P']), -1); remap[vs] = np.arange(len(vs))
    W = [[(bones[b], float(w)) for b, w in zip(d['sk_b'][v], d['sk_w'][v]) if b >= 0] for v in vs]
    return make_obj(tpl, name, mat, d['P'][vs], d['N'][vs], d['UV'][vs], remap[T], W, bones)

# ---------------------------------------------------------------- motions of the new bones
class Rig:
    def __init__(self, G, pk):
        self.G = G; self.sc = SR.parse_saf(pk.read('C_SCORPION.SAF')); self.B = self.sc['bones']
        self.inv = {b['name']: b['inv'] for b in self.B}
        d = pk.read('C_SCORPION.SAF'); self.len = list(struct.unpack_from('<9I', d, 0x34))      # the file's frame counts
        self.cs = G['cs']; self.cinv = {b['name']: b['inv'] for b in self.cs['bones']}
        S, Y0, Z0 = G['S'], G['Y0'], G['Z0']; O = np.array([0.0, Y0, Z0])
        self.c2s = T4(-O) @ S4(1 / S); self.s2c = S4(S) @ T4(O)          # row vectors: v_s = v_c S + O
    def body(self, clip, f):
        """world matrices of the Scorpion's bones (engine rules: root x / z held) for clip / frame; new clips run motion 0"""
        if clip >= 9: clip, f = 0, f % self.len[0]
        sk = SR.pose_skin(self.sc, clip, f)
        return {n: np.linalg.inv(self.inv[n]) @ sk[n] for n in sk}
    def arm(self, cclip, cf):
        """the catapult arm's skin in Scorpion space (rigid: the catapult is scaled / moved, the arm turns about its axle)"""
        Mc = SR.pose_skin(self.cs, cclip, cf)['BoxBone06']
        return self.c2s @ Mc @ self.s2c

def timeline(G, rig):
    """per new clip: list of (catapult clip, catapult frame, crank angle) per frame"""
    ANG = lambda c, f: math.degrees(math.atan2(-(np.array([0, 1, 0, 0]) @ SR.pose_skin(rig.cs, c, f)['BoxBone06'])[2],
                                                (np.array([0, 1, 0, 0]) @ SR.pose_skin(rig.cs, c, f)['BoxBone06'])[1]))
    cocked = (3, 0)
    fire = [(5, 18 + k) for k in range(32)] + [(5, 50)] * 8 + [(2, 84.0 * k / 65) for k in range(66)]
    angs = [ANG(c, f) for c, f in fire]
    w0 = 40; a_up = angs[w0]; a_end = angs[-1]; K = 720.0 / (a_end - a_up)
    th = []; m = 0.0
    for i, a in enumerate(angs):
        if i >= w0: m = max(m, K * (a - a_up))
        th.append(min(m, 720.0))
    th[-1] = 720.0
    rel = next(i for i, a in enumerate(angs) if a < 0)
    wind = fire[w0:]; wth = [t for t in th[w0:]]                         # up -> cocked with the crank (the fire motion's second half)
    tl = {CL_AIM: [cocked + (0.0,)] * rig.len[0], CL_FIRE: [c + (t,) for c, t in zip(fire, th)],
          CL_LOAD: [cocked + (0.0,)] * 30,
          CL_PLANT: [c + (t,) for c, t in zip(wind, wth)],                # setting up: the orc winds the arm back (cocked)
          CL_PACK: [c + (t,) for c, t in zip(wind[::-1][::2] + [wind[0]], wth[::-1][::2] + [0.0])]}   # packing: let back up, crank reversed
    return tl, rel, w0

def new_bones(G):
    ob = G['obones']
    names = ['SC_ARM', 'SC_DRUM'] + ['SC_' + b['name'] for b in ob]
    parents = ['BoxBone01', 'BoxBone01'] + [('SC_' + b['parent']) if b['parent'] in G['oidx'] and b['parent'] != b['name'] else 'BoxBone01' for b in ob]
    return names, parents

def build_saf(pk, G, rig):
    d = pk.read('C_SCORPION.SAF'); na, nb, raw = saf_raw(d); assert na == 9 and nb == 60
    tl, rel, w0 = timeline(G, rig)
    names, parents = new_bones(G)
    Mg = G['Mg']; WY, WZ = G['WY'], G['WZ']
    ob = G['obones']; oinv = {b['name']: b['inv'] for b in ob}
    bindW = {'SC_ARM': np.eye(4), 'SC_DRUM': np.eye(4)}
    for b in ob: bindW['SC_' + b['name']] = np.linalg.inv(oinv[b['name']]) @ Mg
    root_bind = np.linalg.inv(rig.inv['BoxBone01'])
    def pw(n): return root_bind if parents[names.index(n)] == 'BoxBone01' else bindW[parents[names.index(n)]]
    hdrs = []
    for n in names:
        loc = bindW[n] @ np.linalg.inv(pw(n)); q = m2q(loc[:3, :3]); t = loc[3, :3]
        h = smfw.field(n) + smfw.field(parents[names.index(n)]) + struct.pack('<16f', *np.linalg.inv(bindW[n]).ravel()) + struct.pack('<16f', *loc.ravel())
        h += struct.pack('<14f', *t, *q, 0, 0, 0, 1, 1, 1, 1)
        hdrs.append(h)
    # orc poses by crank angle (cached)
    oc = {}
    def orc(theta):
        k = round(theta, 2)
        if k not in oc: G['orc_pose'](theta); oc[k] = {('SC_' + n): W for n, W in G['ORC_WD'].items()}
        return oc[k]
    def spin(theta):
        a = math.radians(theta); c, s = math.cos(a), math.sin(a); R = np.array([[1, 0, 0], [0, c, s], [0, -s, c]])   # row form of rotx
        M = np.eye(4); M[:3, :3] = R; p = np.array([0.0, WY, WZ]); M[3, :3] = p - p @ R; return M
    clips = list(range(9)) + [CL_AIM, CL_FIRE, CL_LOAD, CL_PLANT, CL_PACK]
    nframes = [rig.len[c] for c in range(9)] + [len(tl[c]) for c in (CL_AIM, CL_FIRE, CL_LOAD, CL_PLANT, CL_PACK)]
    new_tracks = {n: [] for n in names}; body_new = {b['name']: [] for b in rig.B}
    D10_b = rig.inv['BoxBone10']
    for ci, c in enumerate(clips):
        pk_ = {n: [] for n in names}; rk_ = {n: [] for n in names}; prev = {}
        bp = {b['name']: [] for b in rig.B}; br = {b['name']: [] for b in rig.B}; bprev = {}
        for f in range(nframes[ci]):
            W = rig.body(c, f)
            D = D10_b @ W['BoxBone10']                       # the deck's motion (the hut bone's skin)
            cc, cf, th = tl[c][f] if c >= 9 else UP + (0.0,)
            Wn = {'SC_ARM': rig.arm(cc, cf) @ D, 'SC_DRUM': spin(th) @ D}
            for n, Wo in orc(th).items(): Wn[n] = Wo @ D
            for n in names:
                Wp = W['BoxBone01'] if parents[names.index(n)] == 'BoxBone01' else Wn[parents[names.index(n)]]
                L = Wn[n] @ np.linalg.inv(Wp); q = m2q(L[:3, :3])
                if n in prev and q @ prev[n] < 0: q = -q
                prev[n] = q; pk_[n].append((f, L[3, :3].copy())); rk_[n].append((f, q))
            if c >= 9:                                         # the game's bones in the new motions: motion 0, frame by frame
                for b in rig.B:
                    n = b['name']; P_ = b['parent']
                    L = W[n] @ np.linalg.inv(W[P_]) if P_ in W and P_ != n else W[n]
                    q = m2q(L[:3, :3])
                    if n in bprev and q @ bprev[n] < 0: q = -q
                    bprev[n] = q; bp[n].append((f, L[3, :3].copy())); br[n].append((f, q))
        for n in names: new_tracks[n].append(track(pk_[n], rk_[n]))
        if c >= 9:
            for b in rig.B: body_new[b['name']].append(track(bp[b['name']], br[b['name']]))
    out = bytearray(d[:0x20]) + struct.pack('<III', 12, len(nframes), nb + len(names)) + d[0x2C:0x34]
    out += struct.pack('<%dI' % len(nframes), *nframes)
    for name, hdr, tr in raw: out += hdr + b''.join(tr) + b''.join(body_new[name])
    for n, h in zip(names, hdrs): out += h + b''.join(new_tracks[n])
    return bytes(out), dict(rel=rel, w0=w0, fire_len=len(tl[CL_FIRE]), aim_len=len(tl[CL_AIM]), plant_len=len(tl[CL_PLANT]), pack_len=len(tl[CL_PACK]), load_len=len(tl[CL_LOAD]))

# ---------------------------------------------------------------- the model
def spec_mat(pk, base, name, tex):
    kd = smfw.read(pk.read('C_HP_KD.SMFX'))['objs'][0]['mat']
    m = bytearray(smfw.mat_set(base, name, tex)); m[255:0x150] = kd[255:0x150]; return bytes(m)
def build_mesh(pk, G, outdir):
    sp = smfw.read(pk.read('C_DU_SP.SMFX')); cp = smfw.read(pk.read('C_HU_CP.SMFX')); on = smfw.read(pk.read('C_DU_ON.SMFX'))
    tpl = sp['objs'][0]; spmat = tpl['mat']; cpmat = cp['objs'][0]['mat']
    teammat = [o['mat'] for o in on['objs'] if smfw.mat_tex(o['mat'], 0).lower() == 'c_du_on_team.bmp'][0]
    names, parents = new_bones(G); allb = [b['name'] for b in SR.parse_saf(pk.read('C_SCORPION.SAF'))['bones']] + names
    objs = []
    # 0 body
    body = np.load(os.path.join(SRC, 'body.npz'))
    objs.append(body_obj(tpl, NAME + '_Body', spec_mat(pk, spmat, NAME + '_Body', {0: NAME + '_Body.bmp', 1: NAME + '_Spec.BMP'}), body))
    # 1 wood: deck (+ legs, skids, lashings), catapult frame + arm, banner poles, rope up to the arm
    deck = G['deck']; cat = G['cat']; nmc = G['nm']
    armset = {'BoxBone06'} | {b['name'] for b in G['cs']['bones'] if b['parent'] == 'BoxBone06'}
    Pw, UVw, Tw, Ww = [], [], [], []
    def add(P, UV, T, W):
        T = np.asarray(T) + sum(len(p) for p in Pw); Pw.append(np.asarray(P, float)); UVw.append(np.asarray(UV, float)); Tw.append(T); Ww.extend(W)
    add(deck['P'], deck['uv'], deck['T'], [[('BoxBone10', 1.0)]] * len(deck['P']))
    # the arm's shaft shortened to ARM_K (the cup kept its size, moved down): the Scorpion's stinger strike (its motion 8, also
    # the Shock Wave stomp) sweeps over its back - a full-height arm met the tail at every angle; at 0.6 it clears by ~25
    # (the game's hut by 32)
    cs_b = np.linalg.inv([b for b in G['cs']['bones'] if b['name'] == 'BoxBone06'][0]['inv'])[3, :3]
    piv = cs_b * G['S'] + np.array([0, G['Y0'], G['Z0']])
    isarm = np.array([nmc[v] in armset for v in range(len(cat['P']))])
    ytop = cat['P'][isarm, 1].max(); ycup = ytop - CUP_H
    def shorten(P):
        P = np.array(P, float); y = P[:, 1]
        P[:, 1] = np.where(y >= ycup, y - (1 - ARM_K) * (ycup - piv[1]), piv[1] + (y - piv[1]) * ARM_K); return P
    cv = np.unique(cat['T']); rm = np.full(len(cat['P']), -1); rm[cv] = np.arange(len(cv))
    Pc = cat['P'].copy(); Pc[isarm] = shorten(Pc[isarm])
    add(Pc[cv], cat['uv'][cv], rm[cat['T']], [[('SC_ARM' if isarm[v] else 'BoxBone10', 1.0)] for v in cv])
    P, UV, T = G['dress_wood'](); add(P, UV, T, [[('BoxBone10', 1.0)]] * len(P))
    # the rope from the turning block up to the arm's hook: a straight two-ring prism, the block ring on BoxBone10, the hook ring
    # on SC_ARM (bind = the arm upright: the cocked hook position taken back through the cocked arm) - it stretches as the arm moves
    S_, Y0, Z0 = G['S'], G['Y0'], G['Z0']; O = np.array([0.0, Y0, Z0])
    Mcock = T4(-O) @ S4(1 / S_) @ SR.pose_skin(G['cs'], 3, 0)['BoxBone06'] @ S4(S_) @ T4(O)
    a = np.array([0, G['DECK'] + 14, G['RB']])
    hb = shorten((np.r_[G['cats'][0][4], 1] @ np.linalg.inv(Mcock))[None, :3])[0]   # the hook on the shortened arm
    hook = (np.r_[hb, 1] @ Mcock)[:3]
    P, UV, T = G['rope_up'](hook, True)
    top = np.linalg.norm(P - a, axis=1) > 0.5 * np.linalg.norm(hook - a)
    Pb = (np.c_[P, np.ones(len(P))] @ np.linalg.inv(Mcock))[:, :3]
    add(np.where(top[:, None], Pb, P), UV, T, [[('SC_ARM' if t else 'BoxBone10', 1.0)] for t in top])
    P, UV, T = np.vstack(Pw), np.vstack(UVw), np.vstack(Tw)
    objs.append(make_obj(tpl, NAME + '_Wood', cpmat, *two_sided(P, UV, T, Ww), allb))
    # 2 winch
    WS = G['WSTAT']; DR = G['DRUM']
    P = np.vstack([WS[0], DR[0]]); UV = np.vstack([WS[1], DR[1]]); T = np.vstack([WS[2], DR[2] + len(WS[0])])
    W = [[('BoxBone10', 1.0)]] * len(WS[0]) + [[('SC_DRUM', 1.0)]] * len(DR[0])
    objs.append(make_obj(tpl, NAME + '_Winch', smfw.mat_set(cpmat, NAME + '_Winch', {0: NAME + '_Winch.bmp'}), *two_sided(P, UV, T, W), allb))
    # 3 team: banner cloth + shields
    C = G['dress_cloth'](); Sh = G['dress_shields']()
    P = np.vstack([C[0], Sh[0]]); UV = np.vstack([C[1], Sh[1]]); T = np.vstack([C[2], Sh[2] + len(C[0])])
    objs.append(make_obj(tpl, NAME + '_Team', teammat, *two_sided(P, UV, T, [[('BoxBone10', 1.0)]] * len(P)), allb))
    # 4 skulls: their 256 x 256 texture region (the hut's) cut out to its own small texture
    Sk = G['dress_skulls'](); uv = Sk[1]
    src = Image.open(io.BytesIO(pk.read('C_DU_SP_Body.dds'))).convert('RGBA')
    u0, v0 = np.floor(uv.min(0) * 256).astype(int) - 2; u1, v1 = np.ceil(uv.max(0) * 256).astype(int) + 2
    u0, v0 = max(u0, 0), max(v0, 0); u1, v1 = min(u1, 256), min(v1, 256)
    crop = src.crop((u0, v0, u1, v1)).resize((64, 64), Image.LANCZOS)
    uvn = np.c_[(uv[:, 0] * 256 - u0) / (u1 - u0), (uv[:, 1] * 256 - v0) / (v1 - v0)]
    objs.append(make_obj(tpl, NAME + '_Skull', smfw.mat_set(spmat, NAME + '_Skull', {0: NAME + '_Skull.bmp'}),
                         Sk[0], normals(Sk[0], Sk[2]), uvn, Sk[2], [[('BoxBone10', 1.0)]] * len(Sk[0]), allb))
    dxt1a.save_dxt1a(np.asarray(crop, np.float64) / 255, os.path.join(outdir, NAME + '_Skull.dds'))
    # 5, 6 orc: the soldier's two objects, placed (Mg) and bound to the SC_ copies of his bones
    Mg = G['Mg']
    for o in on['objs']:
        vb = o['vb'].astype(np.float64); P = (np.c_[vb[:, :3], np.ones(len(vb))] @ Mg)[:, :3]; N = vb[:, 3:6] @ Mg[:3, :3]
        W = [[] for _ in range(len(vb))]
        for v, b, w in zip(o['w']['v'], o['w']['b'], o['w']['w']): W[v].append(('SC_' + o['bones'][b], float(w)))
        objs.append(make_obj(tpl, NAME + '_Orc%d' % len(objs), o['mat'], P, N, vb[:, 6:8], smfw.tris(o), W, allb))
    allv = np.vstack([o['vb'][:, :3] for o in objs])
    return dict(head=sp['head'], objs=objs, bbox=np.r_[allv.min(0), allv.max(0)].astype(np.float32))

def build_default(pk):
    """the game's Scorpion, subdivided with its new texture: hut (9 bones) and the rest (51) as two objects (<= 53 bones each)"""
    sp = smfw.read(pk.read('C_DU_SP.SMFX')); tpl = sp['objs'][0]
    d = np.load(os.path.join(SRC, 'body_sp.npz')); bones = list(d['bones'])
    HUT = {'BoxBone10', 'Bone55', 'Bone56', 'Bone58', 'Bone59', 'Bone61', 'Bone62', 'Bone64', 'Bone65'}
    hutv = np.array([any(b >= 0 and bones[b] in HUT for b in d['sk_b'][v]) for v in range(len(d['P']))])
    th = hutv[d['T']].any(1)
    mat = spec_mat(pk, tpl['mat'], None, {0: 'C_DU_SP_Body.bmp', 1: 'C_DU_SP_Spec.BMP'})
    objs = [body_obj(tpl, 'C_DU_SP_Body_A', mat, d, ~th), body_obj(sp['objs'][1], 'C_DU_SP_Body_B', mat, d, th)]
    allv = np.vstack([o['vb'][:, :3] for o in objs])
    return dict(head=sp['head'], objs=objs, bbox=np.r_[allv.min(0), allv.max(0)].astype(np.float32))

# ---------------------------------------------------------------- the action file
def ev(f, lane, op, *p, shorts=None):
    e = bytearray(20); struct.pack_into('<HBB', e, 0, f, lane, op)
    if shorts is not None: struct.pack_into('<8h', e, 4, *(list(shorts) + [0] * (8 - len(shorts))))
    else: struct.pack_into('<4i', e, 4, *(list(p) + [-1] * (4 - len(p))))
    return e
def play(m, f=0, lane=0): return ev(f, lane, 0x00, m)
def snd(f, lane, cue): return ev(f, lane, 0x01, cue)
def chain(f, act, var=0): return ev(f, 0, 0x08, act, var, 0, 0)
def jump(f, to): return ev(f, 0, 0x05, to, -1, -1, -1)
def build_k2a(scorp_k2a, info):
    k = read_k2a(scorp_k2a); S = [None] * 60
    for s, v in enumerate(k['slots']):
        if v and s < 0x24: S[s] = [[ln, [bytearray(e) for e in evs]] for ln, evs in v]
    def slot(s, *variants): S[s] = [[ln, list(evs)] for ln, evs in variants]
    def copy(dst, src): S[dst] = [[ln, [bytearray(e) for e in evs]] for ln, evs in S[src]]
    for s in (0x17, 0x19): copy(s, 0x16)                      # knock-downs: the Scorpion's one
    for s in (0x1B, 0x1C, 0x1D, 0x1E): copy(s, 0x1A)          # deaths: the Scorpion's one
    copy(0x0F, 0x0E)
    for s in (0x11, 0x12, 0x14, 0x15):
        if S[s] is None: copy(s, 0x14 if S[0x14] is not None else 0x13)
    pl, kl = info['plant_len'], info['pack_len']
    # 0x22 / 0x23 = the mortar crew's weapon switch (K2MortarUnit asks character 2 to fight, 12 to throw; net/tank.c tk_sw turns them
    # into 80 = the melee set / 79 = the catapult set). 64i (USER 2026-12-20 12:11: "they do not switch to their melee animations when
    # engaged in close combat"): 0x23 carries APPLY_MODEL_SWITCH (opcode 0x10) as the mortar man's does - without it the request is
    # never applied and the unit stays in catapult mode (no claw / sting attacks)
    slot(0x22, (12, [play(0)])); slot(0x23, (12, [play(0), ev(6, 0, 0x10)]))
    # planting (K2MortarUnit takes reload / fire only planted, +0x138 = 0): hide event -> view message 0x48 -> net/mortardiag.c
    # md_vmsg forwards it to the unit (as for the tank / Cannoneers); the pack's show event frees it. Setting up = the orc winds the
    # arm back; packing = he lets it back up (the arm stays upright while it walks / fights - clear of the Scorpion's tail)
    slot(0x24, (pl, [play(CL_PLANT), snd(4, 3, 34), ev(pl - 2, 1, 0x0B, -1, -1), chain(pl - 1, 0x25)]))
    al = info['aim_len']; slot(0x25, (al, [play(CL_AIM), jump(al - 2, 0)]))
    ll = info['load_len']; slot(0x26, (ll, [play(CL_LOAD), chain(ll - 2, 0x25)]))
    fl = info['fire_len']; r = info['rel']
    slot(0x27, (fl, [play(CL_FIRE), snd(r, 1, 141), ev(r, 2, 0x09, -1), snd(info['w0'] + 4, 3, 34), chain(fl - 2, 0x25)]))
    slot(0x28, (kl, [play(CL_PACK), ev(kl - 2, 1, 0x0A, -1, -1)]))
    return write_k2a(dict(ver=k['ver'], snd=list(k['snd']) + [3], mesh=[], eq=[], slots=S))

# ---------------------------------------------------------------- textures
def textures(outdir):
    cb = np.asarray(Image.open(os.path.join(SRC, 'SC_body_col.png')).convert('RGBA'), np.float64) / 255
    dxt1a.save_dxt1a(cb, os.path.join(outdir, NAME + '_Body.dds'))
    sp = np.asarray(Image.open(os.path.join(SRC, 'SC_body_spec.png')).convert('L').resize((1024, 1024), Image.LANCZOS), np.float64) / 255
    import dwarf_harness_gen as DH
    DH.save_dds(sp, os.path.join(outdir, NAME + '_Spec.dds'))
    db = np.asarray(Image.open(os.path.join(SRC, 'SP_body_col.png')).convert('RGBA'), np.float64) / 255
    dxt1a.save_dxt1a(db, os.path.join(outdir, 'C_DU_SP_Body.dds'))
    ds = np.asarray(Image.open(os.path.join(SRC, 'SP_body_spec.png')).convert('L').resize((1024, 1024), Image.LANCZOS), np.float64) / 255
    DH.save_dds(ds, os.path.join(outdir, 'C_DU_SP_Spec.dds'))

JOB_ROW = 78   # K2UnitJob row: Scorpion body 9 + C_SCORPION_CATAPULT.K2A (after the Cannoneers' 76 / 77)
def main(data1, units, ujdir, outdir):
    os.makedirs(outdir, exist_ok=True)
    pk = pack.Pack(data1); G = load_scene(); rig = Rig(G, pk)
    sd, info = build_saf(pk, G, rig)
    open(os.path.join(outdir, 'C_SCORPION.SAF'), 'wb').write(sd)
    open(os.path.join(outdir, 'C_SCORPION_CATAPULT.K2A'), 'wb').write(build_k2a(open(os.path.join(units, 'C_SCORPION.K2A'), 'rb').read(), info))
    mesh = build_mesh(pk, G, outdir)
    open(os.path.join(outdir, NAME + '.SMFX'), 'wb').write(smfw.write(mesh))
    open(os.path.join(outdir, 'C_DU_SP.SMFX'), 'wb').write(smfw.write(build_default(pk)))
    wt = G['texs']['winch_wood'] if 'winch_wood' in G['texs'] else None
    if wt is None:
        ct = np.asarray(Image.open(io.BytesIO(pk.read('C_HU_CP_body.dds'))).convert('RGBA'), np.float64)
        wt = np.clip(ct * np.array([1.45, 1.35, 1.2, 1]), 0, 255)
    dxt1a.save_dxt1a(np.asarray(wt, np.float64) / 255, os.path.join(outdir, NAME + '_Winch.dds'))
    textures(outdir)
    lines = open(os.path.join(ujdir, 'K2UnitJob.txt'), 'rb').read().decode('latin1').replace('\r\n', '\n').rstrip('\n').split('\n')
    assert lines[0].strip() == '78' and lines[-1].split('\t')[0] == '77', (lines[0], lines[-1])
    lines[0] = '79'; lines.append('%d\t9\tC_SCORPION_CATAPULT.K2A' % JOB_ROW)
    open(os.path.join(outdir, 'K2UnitJob.txt'), 'wb').write(('\r\n'.join(lines) + '\r\n').encode('latin1'))
    print('scorpion catapult files written to', outdir, info, [(o['name'], len(o['vb']), len(o['bones'])) for o in mesh['objs']])

if __name__ == '__main__':
    main(*sys.argv[1:5])
