#!/usr/bin/env python3
"""Test 55 (USER 2026-12-15 14:47, Iddy's request): Sergeant Spearmen (job 70, soldier character 72) - shield and short-spear
infantry. Iddy: "Essentially the same as a total war spearman, lower damage than sword, better resistance so last longer in
battle, bonus vs large like scorpions and cavalry in melee. Dont need the formation"; "Or just make a short spear"; "you dont have
much variety with a spear n shield, overhand poke, underhand poke, maybe a slashy type move"; "Can you make bigger shields? ...
Spear n shields could have bigger shields to justify their defence" (his picture: Total War's Sergeant Spearmen, kite shields).

  C_HUMAN.SAF            the Javelineers' (game 0-141 + Maulers 142-155 + javelin 156-160) + 2 motions:
                         161 OVERHAND THRUST: the infantry combat stance (16) blends in 8 frames into the javelin wind-up
                             (159 = infantry chop body, the cut soldier's right arm cocked over the shoulder, spear point forward),
                             holds 4, drives the arm straight out in 5 (the body of the javelin throw at its release, 160 f5;
                             the arm solved so the hand is 92 % of the arm's reach in front of the shoulder, a little down, the
                             hand keeping the wind-up's orientation so the spear stays pointed forward - thrust_arm), holds 5,
                             pulls back in 14 and returns to the stance in 8 - 44 frames, in place, hit at f15;
                         162 UNDERHAND THRUST: the Spearmen's pike thrust (74, the spear low at the hip driven forward);
                         both with the LEFT ARM held in the shield guard of the infantry combat stance (16 f10: shield up in
                         front), as local rotations under the clavicle, so the shield turns with the body.
                         163 SWEEP: the infantry sweep (22) as it is;
                         in all three the right hand is turned about the grip where the spear would pass through a shield
                         (clear_spear: smallest yaw / pitch clearing all eight shields, a 3-unit shaft; USER 15:12 "the spear
                         clips through the shield in the overhand wind up").
                         Every earlier motion and bone record byte-identical.
  C_HUMAN_SERGEANT.K2A   the Infantry's file (C_HUMAN_INFANTRY.K2A: sword-and-shield stance, moves, shield blocks, hits,
                         deaths) with 0x0D = 3 attacks: overhand thrust (161), underhand thrust (162), and the infantry's own
                         sweep (163 = 22 cleared, the "slashy" one); 0x0C (the in-reach attack a soldier asks for) = the underhand thrust.
                         Hits: thrust reach 90 (overhand) / 80 + 140 (underhand, the Spearmen's 80 + 210 for their 4 m pike),
                         damage 3 (the infantry's), push 70 on the underhand thrust; swing sound 14 (the Knight / Infantry bank
                         9). Equipment: slot 0 the short spear (350) on Bip01 R Hand (15), slot 1 the kite shield (354) on
                         Bip01 L Hand (11), shown at spawn; the bought looks replace them (mauler.c eqr_fix character 72).
  E_HU_SSP_R / _SSP2_R   short spears (350 / 351) from the two spear looks (E_HU_SP_R 12, E_HU_SP2_R 169, 401 long): the
                         shaft below y 270 shortened so the spear is SPEAR_L = 235 long (head as is), held SPEAR_GRIP = 1/3 of
                         the way up from the butt.
  E_HU_BBK_L / _BBK2_L   big round shields (352 / 353) = the two round troop shields (E_HU_BK_L 10, E_HU_BK2_L 172) x 1.45;
  E_HU_KITE_L            the kite shield (354) = the heater shield (E_HU_BK3_L 173) x 1.35 wide, x 1.7 tall, x 1.2 deep -
                         about the hand (the grip), so the soldiers hold them as they held the small ones.
  E_HU_SGT_L1-L5         USER 15:12 ("any other shield looks ... scaled to the right size"): the hero shields E_HS_TM2-6_L
                         (130, 247-250) as 355-359: three round x 1.9 (lion, steel, jewelled; ~ the big round ones), two
                         heater x 2.0-2.1 wide / 2.25-2.45 tall (crested, plain; ~ the kite), x 1.3 deep.
  E_HU_SGT_L6-L9         USER 15:47 ("any other shield designs ... from any of the hero characters?"): Walter's paladin shields
                         E_HP_WT_L_0 / 2 / 3 / 4 (287, 297, 299, 301) x 1.1 as 368-371.
  WeaponList.txt         the Javelineers' + 350-359, 368-371.
  K2UnitJob.txt          the Spellswords' + row 71 = Human body 0 + C_HUMAN_SERGEANT.K2A (count 72).

  sergeant_gen.py DATA1_DAT UNITS_DIR JAVELIN_DIR SPELLSWORD_DIR OUTDIR
"""
import sys, os, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); sys.path.insert(0, HERE)
import pack, saf
from orc_archer_gen import saf_raw, track, read_k2a, write_k2a, motions_of, local
from mauler_gen import add_rows
from elf_gen import walk
from javelin_gen import slerp, smooth, ev, play, REL

M0 = 161; OVR, UND, SWP = 161, 162, 163
NEW = [OVR, UND, SWP]                   # + the cleared copies (COPY: source motion -> copy)
LARM = ['Bip01 L Clavicle', 'Bip01 L UpperArm', 'Bip01 L Forearm', 'Bip01 L Hand']
GUARD = (16, 10)                        # infantry combat stance, shield up in front
SPEAR_L, SPEAR_GRIP, SPEAR_HEAD_Y = 235.0, 1.0 / 3.0, 270.0
# WeaponList ids moved +36 (2026-12-16): 314-337 were the game's K2CorpseList mesh slots 314-348
SPEARS = [(12, 350, 'E_HU_SP_R', 'E_HU_SSP_R'), (169, 351, 'E_HU_SP2_R', 'E_HU_SSP2_R')]
SHIELDS = [(10, 352, 'E_HU_BK_L', 'E_HU_BBK_L', (1.45, 1.45, 1.45)), (172, 353, 'E_HU_BK2_L', 'E_HU_BBK2_L', (1.45, 1.45, 1.45)),
           (173, 354, 'E_HU_BK3_L', 'E_HU_KITE_L', (1.35, 1.7, 1.2)),
           # USER 15:12 "are there any other shield looks you can add? Scaled to the right size": the five hero shields E_HS_TM2-6_L
           # (round lion, round steel, jewelled, crested heater, heater; the game's pictures e_hs_tm_l00-04)
           (130, 355, 'E_HS_TM2_L', 'E_HU_SGT_L1', (1.9, 1.9, 1.3)), (247, 356, 'E_HS_TM3_L', 'E_HU_SGT_L2', (1.9, 1.9, 1.3)),
           (248, 357, 'E_HS_TM4_L', 'E_HU_SGT_L3', (1.9, 1.9, 1.3)), (249, 358, 'E_HS_TM5_L', 'E_HU_SGT_L4', (2.0, 2.25, 1.3)),
           (250, 359, 'E_HS_TM6_L', 'E_HU_SGT_L5', (2.1, 2.45, 1.3)),
           # USER 15:47 "any other shield designs ... from any of the hero characters?": Walter's four paladin shields E_HP_WT_L_0 / 2 /
           # 3 / 4 (287, 297, 299, 301; the game's pictures e_hp_wt_l00-03) - already big (62-64 wide, 100-125 tall), x 1.1
           (287, 368, 'E_HP_WT_L_0', 'E_HU_SGT_L6', (1.1, 1.1, 1.1)), (297, 369, 'E_HP_WT_L_2', 'E_HU_SGT_L7', (1.1, 1.1, 1.1)),
           (299, 370, 'E_HP_WT_L_3', 'E_HU_SGT_L8', (1.1, 1.1, 1.1)), (301, 371, 'E_HP_WT_L_4', 'E_HU_SGT_L9', (1.1, 1.1, 1.1))]
EQ = [(350 << 16) | (8 << 12) | 15, (354 << 16) | (8 << 12) | 11]
JOB_ROW = 71
SWING = 14                              # Infantry / Knight bank 9: swing

RARM = ['Bip01 R UpperArm', 'Bip01 R Forearm', 'Bip01 R Hand']
OVR_HIT = 15                            # frame of the overhand thrust's hit (the arm fully out)
THRUST_FWD, THRUST_DOWN = 0.92, 0.18    # arm reach used (fraction of upper arm + forearm), thrust direction: forward, a little down

def world_of(H, P):
    W = {}
    for b in H:
        t, q = P[b['name']]; L = np.eye(4); L[:3, :3] = saf.qmat(q); L[3, :3] = t
        W[b['name']] = L @ W[b['parent']] if b['parent'] in W else L
    return W

def thrust_arm(H, body, Hw):
    """the right arm of pose `body` stretched so the hand is out in front of the shoulder (2-bone, solved numerically), the hand
    keeping the world orientation Hw (the spear's direction of the wind-up: forward, a little down)"""
    from scipy.optimize import minimize
    from scipy.spatial.transform import Rotation as Rot
    P = {n: [np.array(v[0]), np.array(v[1])] for n, v in body.items()}
    W0 = world_of(H, P)
    sh = W0['Bip01 R UpperArm'][3, :3]; el = W0['Bip01 R Forearm'][3, :3]; hd = W0['Bip01 R Hand'][3, :3]
    reach = (np.linalg.norm(el - sh) + np.linalg.norm(hd - el)) * THRUST_FWD
    d = np.array([0.0, -THRUST_DOWN, 1.0]); d /= np.linalg.norm(d)
    target = sh + d * reach
    q0 = {n: saf.qmat(P[n][1]) for n in RARM[:2]}
    def apply(x):
        Q = dict(P)
        for i, n in enumerate(RARM[:2]):
            Lr = Rot.from_rotvec(x[3 * i:3 * i + 3]).as_matrix().T @ q0[n]
            Q[n] = [P[n][0], Rot.from_matrix(Lr.T).as_quat()]
        return Q
    def cost(x):
        W = world_of(H, apply(x)); return float(np.sum((W['Bip01 R Hand'][3, :3] - target) ** 2)) + 1.0 * float(np.sum(x ** 2))
    best = min((minimize(cost, x0, method='Powell', options={'xtol': 1e-5, 'ftol': 1e-7, 'maxiter': 20000}) for x0 in
                (np.zeros(6), np.array([0, 0, 0.5, 0, 0, -0.5]), np.array([0.5, 0, 0, 0, 0, 0.5]))), key=lambda r: r.fun)
    Q = apply(best.x); W = world_of(H, Q)
    Fw = W['Bip01 R Forearm'][:3, :3]; Lh = Hw @ np.linalg.inv(Fw)
    Q['Bip01 R Hand'] = [P['Bip01 R Hand'][0], Rot.from_matrix(Lh.T).as_quat()]
    return Q, target

SWP_N = 0                               # frames of the infantry sweep (22), set in main
SPEAR_R = 3.0                           # spear shaft radius used for the shield clearance (with margin)
CLR_MAX, CLR_STEP = 45.0, 2.5           # search range / step of the hand correction (degrees)
ARM_STEPS = [a for a in range(-70, 71, 5) if a]    # shield-arm swing (degrees) tried with the hand turn
W_PITCH, W_ARM = 3.0, 2.0              # cost of hand pitch / shield-arm swing against hand yaw (turning the spear out past the shield edge)

def rot_y(a): c, s_ = np.cos(a), np.sin(a); return np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]])
def rot_axis(ax, a):
    ax = ax / np.linalg.norm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K

def seg_hits(P0, P1, T):
    """segments P0[i]-P1[i] (n x 3) against triangles T (m x 3 x 3): hits per segment (Moller-Trumbore)"""
    d = (P1 - P0)[:, None, :]; e1 = (T[:, 1] - T[:, 0])[None]; e2 = (T[:, 2] - T[:, 0])[None]
    h = np.cross(d, e2); a = (e1 * h).sum(-1); ok = np.abs(a) > 1e-9; f = np.where(ok, 1 / np.where(ok, a, 1), 0)
    s_ = P0[:, None, :] - T[None, :, 0]; u = f * (s_ * h).sum(-1); q = np.cross(s_, e1); v = f * (q * d).sum(-1); t = f * (e2 * q).sum(-1)
    return (ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= 1)).sum(1)

def clear_spear(H, frames, shield_tris, spear_y, outward=False, strict=True):
    """USER 15:12 ("the spear clips through the shield in the overhand wind up"): for every frame whose spear (a shaft of radius
    SPEAR_R from spear_y[0] to spear_y[1] along the right hand's y axis) passes through any of the shields (shield_tris, in the left
    hand's space), the right hand is turned about the grip - yaw about the vertical and pitch - by the smallest angle that clears
    every shield, preferring the previous frame's correction (no jumps); the shield arm may also be swung aside about the shoulder
    (ARM_STEPS) - the cheapest combination wins: yaw^2 + W_PITCH pitch^2 + W_ARM arm^2 (the spear turned out past the shield's
    edge rather than tipped up over it; in the thrusts (outward) only to the weapon side; the sweep, which cuts across the
    shield, needs the arm). The
    corrections are then smoothed over 5 frames where the smoothed one still clears. Returns the frames and corrections (deg:
    hand yaw, hand pitch, arm yaw)."""
    from scipy.spatial.transform import Rotation as Rot
    g = np.arange(-CLR_MAX, CLR_MAX + 1e-6, CLR_STEP); YA, PA = np.meshgrid(g, g); cand = np.c_[YA.ravel(), PA.ravel()]
    if outward: cand = cand[cand[:, 0] >= 0]            # the thrusts: the spear turned out to the weapon side only
    def setw(P, n, Wn, W):
        par = [b['parent'] for b in H if b['name'] == n][0]
        L = Wn @ np.linalg.inv(W[par][:3, :3]); Q = dict(P); Q[n] = [np.array(P[n][0]), Rot.from_matrix(L.T).as_quat()]; return Q
    def Rc_of(Wh, ya, pa):
        d = Wh[1]; side = np.cross([0, 1, 0], d)
        if np.linalg.norm(side) < 1e-6: side = np.array([1.0, 0, 0])
        return rot_y(np.radians(ya)) @ rot_axis(side, np.radians(pa))
    def apply(P, c):
        Q = P
        if c[2]: W = world_of(H, Q); Q = setw(Q, 'Bip01 L UpperArm', W['Bip01 L UpperArm'][:3, :3] @ rot_y(np.radians(c[2])).T, W)
        if c[0] or c[1]: W = world_of(H, Q); Wh = W['Bip01 R Hand'][:3, :3]; Q = setw(Q, 'Bip01 R Hand', Wh @ Rc_of(Wh, c[0], c[1]).T, W)
        return Q
    def geo(P):
        W = world_of(H, P); Lw = W['Bip01 L Hand']
        return W, (np.c_[shield_tris.reshape(-1, 3), np.ones(len(shield_tris) * 3)] @ Lw)[:, :3].reshape(-1, 3, 3)
    def segs(W, C):
        Wh0 = W['Bip01 R Hand'][:3, :3]; o = W['Bip01 R Hand'][3, :3]; A_, B_ = [], []
        for ya, pa in C:
            Wh = Wh0 @ Rc_of(Wh0, ya, pa).T; d = Wh[1]
            for u in [np.zeros(3)] + [sg * SPEAR_R * Wh[ax] for ax in (0, 2) for sg in (1, -1)]:
                A_.append(o + spear_y[0] * d + u); B_.append(o + spear_y[1] * d + u)
        return np.array(A_), np.array(B_)
    def clear_h(W, T, ya, pa): a, b = segs(W, [(ya, pa)]); return seg_hits(a, b, T).sum() == 0
    def first_clear(W, T, C):
        """index of the first candidate of C (in order) that clears, or -1; checked 64 at a time"""
        lo, hi = W['Bip01 R Hand'][3, :3] - abs(spear_y[0]) - 20, W['Bip01 R Hand'][3, :3] + abs(spear_y[1]) + 20
        T = T[((T.max(1) >= lo) & (T.min(1) <= hi)).all(1)]
        if not len(T): return 0
        for c0 in range(0, len(C), 64):
            a, b = segs(W, C[c0:c0 + 64]); h = seg_hits(a, b, T).reshape(-1, 5).sum(1)
            z = np.nonzero(h == 0)[0]
            if len(z): return c0 + z[0]
        return -1
    def ok(P, c): W, T = geo(apply(P, (0, 0, c[2]))); return clear_h(W, T, c[0], c[1])
    corr = []; prev = np.zeros(3); unsolved = 0
    for P in frames:
        if ok(P, (0, 0, 0)): corr.append(np.zeros(3)); prev = np.zeros(3); continue
        best = None; bc = 1e18
        for aa in sorted([0] + ARM_STEPS, key=abs):
            ca = W_ARM * aa ** 2 + 4 * (aa - prev[2]) ** 2
            if ca >= bc: break
            W, T = geo(apply(P, (0, 0, aa)))
            cost = cand[:, 0] ** 2 + W_PITCH * cand[:, 1] ** 2 + 4 * ((cand - prev[:2]) ** 2).sum(1) + ca
            order = np.argsort(cost); order = order[cost[order] < bc]
            i = first_clear(W, T, cand[order])
            if i >= 0: best = np.array([*cand[order[i]], aa], float); bc = cost[order[i]]
        if best is None:
            assert not strict, 'no clear hand / arm angle at frame %d' % len(corr)
            unsolved += 1; best = prev.copy()
        corr.append(best); prev = best
    corr = np.array(corr); k = np.array([1, 2, 3, 2, 1], float) / 9
    sm = np.array([np.convolve(np.pad(corr[:, j], 2, mode='edge'), k, mode='valid') for j in range(3)]).T
    out = []
    for i, P in enumerate(frames):
        if ok(P, sm[i]): corr[i] = sm[i]
        out.append(apply(P, corr[i]))
    left = sum(not clear_h(*geo(Q), 0, 0) for Q in out)
    assert left == unsolved or not strict, 'clearance lost'
    return out, corr, left

def build_motions(H, shield_tris=None, spear_y=None):
    def mot(m, f): return {b['name']: list(local(b, m, f)) for b in H}
    g = mot(*GUARD)
    def guard(P):
        P = {n: [np.array(v[0]), np.array(v[1])] for n, v in P.items()}
        for n in LARM: P[n][1] = np.array(g[n][1])
        return P
    def blend(A, B, t): return {n: [A[n][0] * (1 - t) + B[n][0] * t, slerp(A[n][1], B[n][1], t)] for n in A}
    out = {OVR: [], UND: []}
    # Test 55g: the javelin's hold / throw (159 / 160) now aim the javelin up along the throw; the overhand thrust keeps the
    # wind-up it was made with (the hold before that change: javelin_gen.Poses wind(6) / wind(6 + REL), spear pointing down)
    from javelin_gen import Poses
    JP = Poses(H)
    st = guard(mot(16, 0)); Wp = guard(JP.inplace(JP.wind(6)))
    Hw = world_of(H, Wp)['Bip01 R Hand'][:3, :3]
    Ep, _ = thrust_arm(H, guard(JP.inplace(JP.wind(6 + REL))), Hw)
    Ep['Bip01'] = [np.array(Wp['Bip01'][0]), Ep['Bip01'][1]]       # in place: the wind-up's root position
    seq = [(st, Wp, 8), (Wp, Wp, 4), (Wp, Ep, 5), (Ep, Ep, 5), (Ep, Wp, 14), (Wp, st, 8)]
    for A, B, nf in seq:
        for f in range(nf): out[OVR].append(blend(A, B, smooth(f / max(1, nf - 1)) if A is not B else 0.0))
    for f in range(35): out[UND].append(guard(mot(74, f)))
    out[SWP] = [mot(22, f) for f in range(SWP_N)]          # the infantry sweep (its own shield arm), cleared below
    if shield_tris is not None:
        for m in (OVR, UND, SWP): out[m], CORR[m], LEFT[m] = clear_spear(H, out[m], shield_tris, spear_y, outward=m != SWP)
        # every other motion the Sergeants play (the Infantry's stance moves, hits, deaths, cheers - made for a sword and a small
        # shield): a cleared copy for each one where the spear passes through a shield (best effort: a frame with no clear
        # angle keeps its neighbour's correction - counted in LEFT)
        for src in USED:
            if src in (OVR, UND, SWP, 22): continue
            fr_, c_, l_ = clear_spear(H, [mot(src, f) for f in range(FR0[src])], shield_tris, spear_y, strict=False)
            if np.abs(c_).sum() == 0: continue
            m = M0 + len(NEW); NEW.append(m); COPY[src] = m; out[m], CORR[m], LEFT[m] = fr_, c_, l_
    return out
CORR, LEFT, COPY, USED, FR0 = {}, {}, {}, [], []

def append_saf(base, motions):
    na, nb, raw = saf_raw(base)
    _, H = saf.read_saf(base); assert na == M0, na
    new = []
    for m in NEW:
        frames = motions[m]; tr = {}
        for b in H:
            n = b['name']; rk = []; prev = None
            for f, P in enumerate(frames):
                q = np.array(P[n][1], float); q = q / np.linalg.norm(q)
                if prev is not None and np.dot(prev, q) < 0: q = -q
                rk.append((f, q)); prev = q
            pk = [(f, np.array(P[n][0], float)) for f, P in enumerate(frames)]
            if n != 'Bip01' and all(np.allclose(t_, b['t'], atol=1e-5) for f, t_ in pk): pk = []   # bones that keep their rest offset
            tr[n] = track(pk, rk)
        new.append(tr)
    fcount = list(struct.unpack_from('<%dI' % na, base, 0x34)) + [len(motions[m]) for m in NEW]
    out = bytearray(base[:0x20]) + struct.pack('<III', 12, na + len(NEW), nb) + base[0x2C:0x34]
    out += struct.pack('<%dI' % len(fcount), *fcount)
    for name, hdr, trs in raw: out += hdr + b''.join(trs) + b''.join(t[name] for t in new)
    return bytes(out)

def hit(f, fwd, rad, dmg=3, push=-1, s7=1): return ev(f, 0x03, shorts=[0, 0, dmg, fwd, 0, rad, push, s7])
def build_k2a(inf):
    k = dict(ver=inf['ver'], snd=list(inf['snd']), mesh=[], eq=list(EQ), slots=[])
    for s in range(60): k['slots'].append([[ln, [bytearray(e) for e in evs]] for ln, evs in (inf['slots'][s] or [])])
    over = [44, [play(OVR), ev(OVR_HIT - 2, 0x01, [SWING]), hit(OVR_HIT, 90, 60, s7=1)]]
    under = [35, [play(UND), ev(10, 0x01, [SWING]), hit(12, 80, 80, push=70, s7=2), hit(12, 140, 70, s7=2)]]
    sweep = [[ln, [bytearray(e) for e in evs]] for ln, evs in inf['slots'][0x0D] if struct.unpack_from('<i', evs[0], 4)[0] == 22]
    assert len(sweep) == 1
    struct.pack_into('<i', sweep[0][1][0], 4, SWP)                 # the sweep plays its cleared copy 163
    k['slots'][0x0D] = [over, under, sweep[0]]
    k['slots'][0x0C] = [[under[0], [bytearray(e) for e in under[1]]]]
    for sl in k['slots']:                                         # the cleared copies
        for ln, evs in sl:
            for e in evs:
                if e[3] == 0 and struct.unpack_from('<i', e, 4)[0] in COPY: struct.pack_into('<i', e, 4, COPY[struct.unpack_from('<i', e, 4)[0]])
    return k

# Test 60 (USER 2026-12-18 08:13: "Spear Sergeants are not quite holding the weapon correctly"): the short spear used to be made by
# squashing / shifting the long spear along y - but that spear is held at a slant in the hand, so the shaft slid sideways out of the
# fist (6.7 units from its centre; the Spearmen's own spear passes 2.0 from it). Now the shortening and the grip shift run ALONG the
# spear's own axis: the point a third of the way up from the butt lands where the long spear's axis passes the fist (FIST_R, the
# infantry's right fist centroid in Bip01 R Hand space), the slant kept. The spear no longer crosses the shields in any of the
# Sergeants' motions (88 -> 0 crossings with the kite shield, measured; the motions are unchanged).
FIST_R = np.array([8.04, 1.89, 1.57])
def _spear_axis(V):
    c = V.mean(0); a = np.linalg.svd(V - c)[2][0]
    for _ in range(6):
        d = V - c; r = np.linalg.norm(d - np.outer(d @ a, a), axis=1); sel = V[r < 5]
        c = sel.mean(0); a = np.linalg.svd(sel - c)[2][0]
    return c, (a if a[1] >= 0 else -a)
def spear(d):
    d = bytearray(d); objs, bbox = walk(d); vbs = []
    for o in objs:
        vb = np.frombuffer(bytes(d[o['vb_off']:o['vb_off'] + o['V'] * o['stride']]), np.float32).reshape(o['V'], o['stride'] // 4).copy(); vbs.append(vb)
    V = np.concatenate([v[:, :3] for v in vbs]).astype(float); c, a = _spear_axis(V)
    H = c + ((FIST_R - c) @ a) * a                                   # where the long spear's axis passes the fist
    th = (SPEAR_HEAD_Y - c[1]) / a[1]                                # the head starts here (along the axis)
    T = [(v[:, :3].astype(float) - c) @ a for v in vbs]; lo = min(t.min() for t in T); hi = max(t.max() for t in T)
    k = (SPEAR_L - (hi - th)) / (th - lo)
    T2 = [np.where(t < th, (t - lo) * k, (th - lo) * k + (t - th)) for t in T]; L = max(t.max() for t in T2)
    allv = []
    for o, vb, t, t2 in zip(objs, vbs, T, T2):
        p = vb[:, :3].astype(float); perp = p - c - np.outer(t, a)
        vb[:, :3] = H + np.outer(t2 - SPEAR_GRIP * L, a) + perp
        allv.append(vb); d[o['vb_off']:o['vb_off'] + o['V'] * o['stride']] = vb.astype(np.float32).tobytes()
    if bbox is not None:
        a_ = np.concatenate([v[:, :3] for v in allv]); d[bbox:bbox + 24] = struct.pack('<6f', *a_.min(0), *a_.max(0))
    return bytes(d)

def spear_y_range(d):
    """the shaft's y extent of the pre-Test 60 short spear (squashed along y) - the motions' shield clearance (clear_spear) was
    computed with it; kept so C_HUMAN.SAF stays byte-identical"""
    objs, bbox = walk(bytearray(d)); vbs = [np.frombuffer(bytes(d[o['vb_off']:o['vb_off'] + o['V'] * o['stride']]), np.float32).reshape(o['V'], o['stride'] // 4) for o in objs]
    lo = min(v[:, 1].min() for v in vbs); hi = max(v[:, 1].max() for v in vbs)
    k = (SPEAR_L - (hi - SPEAR_HEAD_Y)) / (SPEAR_HEAD_Y - lo)
    ys = [np.where(v[:, 1] < SPEAR_HEAD_Y, (v[:, 1] - lo) * k, (SPEAR_HEAD_Y - lo) * k + (v[:, 1] - SPEAR_HEAD_Y)) for v in vbs]
    L = max(y.max() for y in ys); return min(y.min() for y in ys) - SPEAR_GRIP * L, L - SPEAR_GRIP * L

def shield(d, k):
    d = bytearray(d); objs, bbox = walk(d); allv = []; k = np.array(k, float)
    for o in objs:
        vb = np.frombuffer(bytes(d[o['vb_off']:o['vb_off'] + o['V'] * o['stride']]), np.float32).reshape(o['V'], o['stride'] // 4).copy()
        vb[:, 0:3] *= k; n = vb[:, 3:6] / k; nl = np.linalg.norm(n, axis=1, keepdims=True); nl[nl == 0] = 1; vb[:, 3:6] = n / nl
        allv.append(vb[:, 0:3].copy())
        d[o['vb_off']:o['vb_off'] + o['V'] * o['stride']] = vb.astype(np.float32).tobytes()
    if bbox is not None:
        a = np.concatenate(allv); d[bbox:bbox + 24] = struct.pack('<6f', *a.min(0), *a.max(0))
    return bytes(d)

def main(data1, units, javdir, swdir, outdir):
    P = pack.Pack(data1)
    base = open(os.path.join(javdir, 'C_HUMAN.SAF'), 'rb').read()
    fr0, H = saf.read_saf(base)
    global SWP_N; SWP_N = fr0[22]; FR0[:] = fr0
    inf = read_k2a(open(os.path.join(units, 'C_HUMAN_INFANTRY.K2A'), 'rb').read())
    USED[:] = sorted(motions_of(build_k2a(inf)))
    import smf
    spm = {of: spear(P.read(gf + '.SMFX')) for gm, om, gf, of in SPEARS}
    shm = {of: shield(P.read(gf + '.SMFX'), kk) for gm, om, gf, of, kk in SHIELDS}
    tris = np.concatenate([o['verts'][np.array(o['tris'])] for b in shm.values() for o in smf.read_smf(b)])
    yr = [spear_y_range(P.read(gf + '.SMFX')) for gm, om, gf, of in SPEARS]   # Test 60: the old spear's extent (motions unchanged)
    new_saf = append_saf(base, build_motions(H, tris, (min(r[0] for r in yr), max(r[1] for r in yr))))
    fr2, _ = saf.read_saf(new_saf); assert len(fr2) == M0 + len(NEW) and new_saf[:0x20] == base[:0x20]
    src = {v: k_ for k_, v in COPY.items()}
    for m in NEW: print('motion %d%s: corrected %d / %d frames, max hand %.1f deg, max shield arm %.1f deg, %d frames not clear' % (m, ' (= %d)' % src[m] if m in src else '', int((np.abs(CORR[m]).sum(1) > 0).sum()), len(CORR[m]), np.abs(CORR[m][:, :2]).max(), np.abs(CORR[m][:, 2]).max(), LEFT[m]))
    k = build_k2a(inf); kb = write_k2a(k)
    assert read_k2a(kb)['eq'] == EQ and max(motions_of(k)) < len(fr2)
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, 'C_HUMAN.SAF'), 'wb').write(new_saf)
    open(os.path.join(outdir, 'C_HUMAN_SERGEANT.K2A'), 'wb').write(kb)
    for of, b in list(spm.items()) + list(shm.items()): open(os.path.join(outdir, of + '.SMFX'), 'wb').write(b)
    wl = open(os.path.join(javdir, 'WeaponList.txt'), 'rb').read().decode('latin1')
    rows = ['%d\t%s.SMF' % (x[1], x[3]) for x in SPEARS + SHIELDS]
    open(os.path.join(outdir, 'WeaponList.txt'), 'wb').write(add_rows(wl, rows).encode('latin1'))
    uj = open(os.path.join(swdir, 'K2UnitJob.txt'), 'rb').read().decode('latin1')
    open(os.path.join(outdir, 'K2UnitJob.txt'), 'wb').write(add_rows(uj, ['%d\t0\tC_HUMAN_SERGEANT.K2A' % JOB_ROW]).encode('latin1'))
    print('C_HUMAN.SAF %d motions, C_HUMAN_SERGEANT.K2A %d bytes, motions %s' % (len(fr2), len(kb), sorted(motions_of(k))))

if __name__ == '__main__':
    main(*sys.argv[1:6])
