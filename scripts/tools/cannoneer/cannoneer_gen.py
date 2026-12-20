#!/usr/bin/env python3
"""Dwarven Cannoneers (USER 2026-12-19 13:57 - 14:31): a dwarf ranged troop built on the Mortar's classes, firing the dwarf
officer's hand cannon (the Dwarven Cannon assist: C_DWARF.SAF motion 14, C_DWARF.K2A action 0x25, E_HL_D3_R.SMFX on Bip01 R Hand).

USER: "rather than copy the mortar yet again" -> the dwarf cannon has no projectile (an instant hit), so the mortar shell, fired
nearly flat (14:23 "the projectile wouldn't have a high arc ... fired straight at the enemy in front"); stats like a Mortar troop
(Melee, Gunpowder - shell damage, Teamwork - reload); weak to melee; in melee the dwarves' 1-handed axes (not the two-handed
weapons); range 3000 (AskUserQuestion); half the Mortar's 16 soldiers, each shot double damage (same troop DPS); name "Dwarven
Cannoneers"; own job like the Dwarf troop; Iddy's dwarf voice lines (14:31). Recoil toned down (14:12 "on the recoil too").

Motions appended to C_DWARF.SAF (after the Maulers' / Thane's, assets/dwarfmauler/units):
  deploy  m14 f0-34   draws the cannon off his right shoulder, settles into the braced hip aim (H = m14 f34)
  aim     40 f loop   H, breathing between m14 f30 and f36
  fire    30 f        the shot: m14 f38-60 blended onto H at RECOIL (0.4 at the shot, back to H by the end) - a short kick back
  load    54 f        reload: the cannon tilted up to his shoulder (m14 f20 pose), three ramming jolts, back down to H
  pack    26 f        the deploy backwards (USER 15:28: the game's f62-80 has empty hands)
  cannoneer_gen.py PREVIEW|BUILD ...
"""
import sys, os, struct, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(TOOLS))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); sys.path.insert(0, TOOLS)
import saf
from orc_archer_gen import saf_raw, track, local

SRC = 14                 # the cannon assist motion
H_F = 34                 # braced hip-aim pose
RECOIL = 0.4             # share of the assist's recoil kept (USER: toned down)
RAISE_F = 20             # cannon tilted up at the shoulder (reload pose)

def norm(q): q = np.asarray(q, float); return q / np.linalg.norm(q)
class Src:
    def __init__(self, d):
        self.fr, self.B = saf.read_saf(d); self.names = [b['name'] for b in self.B]
    def pose(self, m, f):
        return {b['name']: (np.asarray(local(b, m, f)[0], float), norm(local(b, m, f)[1])) for b in self.B}
def blend(a, b, t):
    return {n: (a[n][0] * (1 - t) + b[n][0] * t, norm(saf.slerp(a[n][1], b[n][1], t))) for n in a}
def ease(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)
def axis_rot(q, axis, deg):
    """q then a rotation about the bone's local axis (row-vector convention of saf.qmat: v_world = v_local @ M)"""
    a = np.asarray(axis, float); a /= np.linalg.norm(a); h = math.radians(deg) / 2
    r = np.array([a[0] * math.sin(h), a[1] * math.sin(h), a[2] * math.sin(h), math.cos(h)])
    M = saf.qmat(r) @ saf.qmat(q)
    return mat_q(M)
def mat_q(M):
    m = np.asarray(M).T; t = m.trace()
    if t > 0:
        s = math.sqrt(t + 1) * 2; w = 0.25 * s; x = (m[2, 1] - m[1, 2]) / s; y = (m[0, 2] - m[2, 0]) / s; z = (m[1, 0] - m[0, 1]) / s
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = math.sqrt(1 + m[0, 0] - m[1, 1] - m[2, 2]) * 2; w = (m[2, 1] - m[1, 2]) / s; x = 0.25 * s; y = (m[0, 1] + m[1, 0]) / s; z = (m[0, 2] + m[2, 0]) / s
    elif m[1, 1] > m[2, 2]:
        s = math.sqrt(1 + m[1, 1] - m[0, 0] - m[2, 2]) * 2; w = (m[0, 2] - m[2, 0]) / s; x = (m[0, 1] + m[1, 0]) / s; y = 0.25 * s; z = (m[1, 2] + m[2, 1]) / s
    else:
        s = math.sqrt(1 + m[2, 2] - m[0, 0] - m[1, 1]) * 2; w = (m[1, 0] - m[0, 1]) / s; x = (m[0, 2] + m[2, 0]) / s; y = (m[1, 2] + m[2, 1]) / s; z = 0.25 * s
    return norm([x, y, z, w])

def motions(S):
    P = lambda f: S.pose(SRC, f)
    H = P(H_F); out = {}
    out['deploy'] = [P(f) for f in range(0, H_F + 1)]
    out['aim'] = [blend(P(30), P(36), 0.5 - 0.5 * math.cos(2 * math.pi * k / 40)) for k in range(40)]
    fire = []
    for k in range(30):
        src = min(38 + k, 60); w = RECOIL * (1 - ease((k - 4) / 22.0))
        fire.append(blend(H, P(src), w))
    out['fire'] = fire
    R = P(RAISE_F); load = []
    for k in range(54):
        up = ease(k / 12.0) * (1 - ease((k - 42) / 12.0)); p = blend(H, R, up)
        if 14 <= k < 40:                                  # three ramming jolts of the cannon hand
            j = math.sin(math.pi * ((k - 14) % 9) / 9.0) * 9.0
            p['Bip01 R Hand'] = (p['Bip01 R Hand'][0], axis_rot(p['Bip01 R Hand'][1], (0, 0, 1), j))
            p['Bip01 L Forearm'] = (p['Bip01 L Forearm'][0], axis_rot(p['Bip01 L Forearm'][1], (0, 0, 1), -1.5 * j))
        load.append(p)
    out['load'] = load
    # USER 15:28 "they aren't even holding the cannon to put it back on their backs": the game's m14 f62-80 has empty hands (the
    # officer's cannon just vanishes at f72) -> the pack is the draw played backwards, a little faster (35 -> PACK_N frames)
    pk = []
    for k in range(PACK_N):
        fl = H_F * (1 - k / (PACK_N - 1.0)); a = int(math.floor(fl)); pk.append(blend(P(a), P(min(a + 1, H_F)), fl - a))
    out['pack'] = pk
    # USER 2026-12-19 16:08 (Iddy: they "replay their animations very quickly ... they don't aim, they don't shoot"): the officer's
    # assist steps back 57 units by f34, and the engine adds a motion's root travel to the unit's position when the action chains
    # (CHAIN_ACTION, codex k2a.md). After the deploy each Cannoneer stood 57 from the spot it deployed on - K2MortarUnit only reloads
    # / fires within 25 of that spot (unit +0x139, 0x501430: 625 = 25 squared), so it walked back and the troop kept re-ordering.
    # Every new motion now keeps the root where the deploy starts (x / z; height and turn unchanged): no travel, nothing drawn moves.
    rx, rz = out['deploy'][0]['Bip01'][0][0], out['deploy'][0]['Bip01'][0][2]
    for k in out:
        for p in out[k]:
            t, q = p['Bip01']; t = np.array(t, float).copy(); t[0], t[2] = rx, rz; p['Bip01'] = (t, q)
    return out
ORDER = ['deploy', 'aim', 'fire', 'load', 'pack']

def build_saf(d, mots):
    na, nb, raw = saf_raw(d); fr, B = saf.read_saf(d)
    new = []; frames = list(fr)
    for k in ORDER:
        seq = mots[k]; tr = {}
        for b in B:
            n = b['name']; rk = []; prev = None
            for f, p in enumerate(seq):
                q = p[n][1]
                if prev is not None and np.dot(prev, q) < 0: q = -q
                rk.append((f, q)); prev = q
            pk = [(f, p[n][0]) for f, p in enumerate(seq)] if n == 'Bip01' else []
            tr[n] = track(pk, rk)
        new.append(tr); frames.append(len(seq))
    out = bytearray(d[:0x20]) + struct.pack('<III', 12, len(frames), nb) + d[0x2C:0x34]
    out += struct.pack('<%dI' % len(frames), *frames)
    for name, hdr, trs in raw: out += hdr + b''.join(trs) + b''.join(t[name] for t in new)
    return bytes(out), na

# ---------------------------------------------------------------- the cannon on his back (mesh 381)
BACK_ID = 381            # WeaponList: free (Kendal's 379 / 380 below; corpse meshes 314-348; K2UnitType bodies elsewhere)
HAND_ID = 174            # E_HL_D3_R.SMF, the officer's hand cannon (game WeaponList)
LOOK_IDS = list(range(382, 394))
# USER 15:16 "The cannon is clipping through their backs": the game's draw (m14) swings the cannon up behind the head, where it sits
# inside the troop body's back / hood from about f10 to f15 - the back cannon now stays until f16 (the hands reach for it), the
# hand cannon appears over the shoulder; packing = the draw backwards, the swap at the same pose (STOW_F)
DRAW_F = 16
PACK_N = 26                                         # the pack = the draw backwards (motions)
STOW_F = round((PACK_N - 1) * (1 - DRAW_F / 34.0))  # = 13: the pack frame showing the draw's DRAW_F   # cannon_looks.py: hands 382-387, backs 388-393
R_HAND, L_HAND, SPINE2 = 28, 24, 10
BACK_TILT, BACK_GAP, BACK_DY = 30.0, 3.0, -8.0      # USER-previewed 2026-12-19 (Cannoneer_back_cannon_preview.png)
def back_mesh(gun_d, saf_d, body_d, ref=None):
    """the hand cannon re-based on Bip01 Spine2: diagonally across the back in the stand pose (motion 7 f0), muzzle up behind the
    right shoulder (+x = his right: the right hand's side), BACK_GAP clear of the torso's back (body within 22 of the spine)"""
    sys.path.insert(0, os.path.join(TOOLS, 'kendal')); import kendal_preview as KP, smfw, smfx_render as SR
    sf = SR.parse_saf(saf_d); inv = {b['name']: b['inv'] for b in sf['bones']}
    def Wm(bone, clip, f): return np.linalg.inv(inv[bone]) @ SR.pose_skin(sf, clip, f)[bone]
    rh = Wm('Bip01 R Hand', 7, 0)[3, :3]; lh = Wm('Bip01 L Hand', 7, 0)[3, :3]; sp = Wm('Bip01 Spine2', 7, 0)[3, :3]
    fw = np.array([0, 0, 1.0]); up = np.array([0, 1.0, 0]); side = np.array([np.sign(rh[0] - lh[0]), 0, 0])
    body = np.concatenate([o['P'] for o in KP.posed(body_d, saf_d, 7, 0)])
    band = body[(body[:, 1] > sp[1] - 30) & (body[:, 1] < sp[1] + 10) & (np.abs(body[:, 0] - sp[0]) < 22)]
    backz = ((band - sp) @ (-fw)).max()
    m = smfw.read(gun_d); mr = smfw.read(ref) if ref else m   # ref: a look's original (cannon_looks: the grip stays put, same axis)
    V = np.concatenate([o['vb'][:, :3] for o in mr['objs']]); cc = V.mean(0)
    a2 = -np.linalg.svd(V - cc)[2][0]                    # the muzzle end (checked in the preview: + end = breech)
    d = up * math.cos(math.radians(BACK_TILT)) + side * math.sin(math.radians(BACK_TILT)); d /= np.linalg.norm(d)
    b = -fw - np.dot(-fw, d) * d; b /= np.linalg.norm(b)
    p0 = np.cross(a2, [0, 1.0, 0]); p0 /= np.linalg.norm(p0); q0 = np.cross(a2, p0)
    R = np.stack([a2, p0, q0]).T @ np.stack([d, b, np.cross(d, b)])
    C = sp + (-fw) * (backz + BACK_GAP) + up * BACK_DY
    Sinv = np.linalg.inv(Wm('Bip01 Spine2', 7, 0))
    for o in m['objs']:
        vb = o['vb'].copy(); w = (vb[:, :3] - cc) @ R + C; v = np.c_[w, np.ones(len(w))] @ Sinv
        vb[:, :3] = v[:, :3]; vb[:, 3:6] = (vb[:, 3:6] @ R) @ Sinv[:3, :3]; o['vb'] = vb
    Pm = np.concatenate([o['vb'][:, :3] for o in m['objs']])
    if m['bbox'] is not None: m['bbox'] = np.r_[Pm.min(0), Pm.max(0)].astype(np.float32)
    return smfw.write(m)

# ---------------------------------------------------------------- K2A
def ev(f, lane, op, *p, shorts=None):
    e = bytearray(20); struct.pack_into('<HBB', e, 0, f, lane, op)
    if shorts is not None: struct.pack_into('<8h', e, 4, *(list(shorts) + [0] * (8 - len(shorts))))
    else: struct.pack_into('<4i', e, 4, *(list(p) + [-1] * (4 - len(p))))
    return e
def play(m, f=0, lane=0): return ev(f, lane, 0x00, m)
def chain(f, act, var=0): return ev(f, 0, 0x08, act, var, 0, 0)
def jump(f, to): return ev(f, 0, 0x05, to, -1, -1, -1)
def show(f, lane, mesh, bone): return ev(f, lane, 0x0A, mesh, bone)      # as C_DWARF.K2A 0x25 f14 (174, 28)
def hide(f, lane, mesh, bone): return ev(f, lane, 0x0B, mesh, bone)
def slot_off(f, lane, slot, bone): return ev(f, lane, 0x1A, slot, bone)  # as C_DWARF.K2A 0x25 f14 (1, 24) / (0, 28)
def slot_on(f, lane, slot, bone): return ev(f, lane, 0x19, slot, bone)
CN_SPD_MARK = 7300        # net/cannoneer.c: SET_SPEED p0 7300 = 100 + 2 % per Teamwork level above 1 (max 200 %)
def spd(f, pct): return ev(f, 4, 0x0E, pct)
def eqw(mesh, bone, vis): return (mesh << 16) | (0x8000 if vis else 0) | bone
MUZZLE = (20, 85, 15)    # aim pose (motion 53 / 54): about 85 up, 15 ahead of the unit (the crouch puts the pelvis 55 back)
MOT = {}
def strip_uev(evs): return [bytearray(e) for e in evs if e[3] != 0x09]
def death(m, n, extra=()):
    return (n + 4, [play(m), *extra, ev(n - 6, 7, 0x0D)])
def build_k2a(kd, base):
    """C_DWARF_CANNONEER.K2A - the cannon set (the mortar man's role): the dwarf's moves and reactions (unit events dropped: the mortar
    view turns every unit event into a shot), deaths that end (DEATH_DONE) as the mortar man's, the Mortar's ranged actions 0x24-0x28
    on the new motions, 0x22 / 0x23 the model-switch pair (0x23 hands over to the axe set with event 0x10, as C_HUMAN_MORTAR)"""
    dp, am, fi, lo, pk = (base + i for i in range(5))
    S = [None] * 60
    for s, vs in enumerate(kd['slots']):
        if vs and s not in (0x0C, 0x0D, 0x11, 0x12, 0x24, 0x25): S[s] = [[ln, strip_uev(evs)] for ln, evs in vs]
    S[0x16] = [[51, [play(0), chain(29, 0x0B)]]]
    S[0x19] = [[110, [play(11), play(12, 56), ev(106, 6, 0x18, 20)]]]
    for s in (0x1A, 0x1B, 0x1C, 0x1E): S[s] = [list(death(11, 56))]
    S[0x1D] = [list(death(11, 56, (ev(0, 1, 0x14, shorts=(3, 0, 0, 0, 0, 0, -1, -1)), ev(0, 2, 0x02, shorts=(36, 100, 0, 60, 0, 0, 0, 0)))))]
    S[0x22] = [[12, [play(0)]]]
    S[0x23] = [[16, [play(0), slot_off(1, 1, 0, R_HAND), slot_on(1, 2, 2, SPINE2), ev(15, 3, 0x10)]]]
    S[0x24] = [[35, [play(dp), spd(0, 100), slot_off(DRAW_F, 1, 2, SPINE2), slot_on(DRAW_F, 2, 0, R_HAND), hide(33, 3, -1, -1), chain(34, 0x25)]]]   # f33 planted (Test 64d, see tank_gen 0x24)
    S[0x25] = [[40, [play(am), spd(0, 100), jump(39, 0)]]]
    S[0x26] = [[54, [play(lo), spd(0, CN_SPD_MARK), chain(53, 0x25)]]]   # reload: Teamwork speed (net/cannoneer.c cn_spd)
    S[0x27] = [[30, [play(fi), spd(0, 100), ev(2, 1, 0x01, 119), ev(2, 2, 0x09, -1), ev(2, 3, 0x02, shorts=(32, 90, *MUZZLE, 0, 0, 0)), chain(29, 0x25)]]]
    S[0x28] = [[PACK_N, [play(pk), spd(0, 100), slot_off(STOW_F, 1, 0, R_HAND), slot_on(STOW_F, 2, 2, SPINE2), show(PACK_N - 2, 3, -1, -1)]]]   # freed as the pack ends (Test 64d)
    # cannon looks (cannon_looks.py, USER 15:00 the Dwarven Cannon item): the hand cannon is equipment slot 0 (eqr_fix: the item's look)
    return dict(ver=7, snd=[9], mesh=[HAND_ID, BACK_ID] + LOOK_IDS, eq=[eqw(HAND_ID, R_HAND, 0), eqw(150, L_HAND, 0), eqw(BACK_ID, SPINE2, 1)], slots=S)
def build_axe_k2a(kd):
    """C_DWARF_CANNONEER_AXE.K2A - the axe set (the mortar man's sword set C_HUMAN_1H_SWORD's role): the dwarf's own melee file with
    his two 1-handed axes, unit events dropped, the officer assists 0x24 / 0x25 dropped; 0x22 arrives (axes in hand), 0x23 hands
    back to the cannon set (axes away, event 0x10 - as the sword set's 0x23); the cannon stays on his back"""
    S = [None] * 60
    for s, vs in enumerate(kd['slots']):
        if vs and s not in (0x24, 0x25): S[s] = [[ln, strip_uev(evs)] for ln, evs in vs]
    S[0x16] = [[51, [play(0), chain(29, 0x0B)]]]
    S[0x19] = [[110, [play(11), play(12, 56), ev(106, 6, 0x18, 20)]]]
    for s in (0x1A, 0x1B, 0x1C, 0x1E): S[s] = [list(death(11, 56))]
    S[0x1D] = [list(death(11, 56, (ev(0, 1, 0x14, shorts=(3, 0, 0, 0, 0, 0, -1, -1)), ev(0, 2, 0x02, shorts=(36, 100, 0, 60, 0, 0, 0, 0)))))]
    S[0x22] = [[24, [play(0), slot_on(6, 1, 0, R_HAND), slot_on(6, 2, 1, L_HAND)]]]
    S[0x23] = [[26, [play(0), slot_off(15, 1, 0, R_HAND), slot_off(15, 2, 1, L_HAND), ev(24, 3, 0x10)]]]
    return dict(ver=7, snd=[], mesh=[BACK_ID] + LOOK_IDS[6:], eq=[eqw(151, R_HAND, 1), eqw(150, L_HAND, 1), eqw(BACK_ID, SPINE2, 1)], slots=S)

RANGED_ROW, AXE_ROW, BODY = 76, 77, 34
from mauler_gen import add_rows        # count line + rows; ids must be new

def main(data1, units, dmdir, ujdir, wldir, outdir):
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); import pack
    from orc_archer_gen import read_k2a, write_k2a, motions_of
    P = pack.Pack(data1)
    d = open(os.path.join(dmdir, 'C_DWARF.SAF'), 'rb').read(); S_ = Src(d); m = motions(S_)
    o, base = build_saf(d, m); fr2, _ = saf.read_saf(o); assert len(fr2) == base + len(ORDER) and o[:0x20] == d[:0x20]
    kd = read_k2a(open(os.path.join(units, 'C_DWARF.K2A'), 'rb').read())
    k = build_k2a(kd, base); ka = build_axe_k2a(kd)
    for kk in (k, ka): assert max(motions_of(kk)) < len(fr2)
    kb, kab = write_k2a(k), write_k2a(ka); assert read_k2a(kb)['eq'] == k['eq']
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, 'C_DWARF.SAF'), 'wb').write(o)
    open(os.path.join(outdir, 'C_DWARF_CANNONEER.K2A'), 'wb').write(kb)
    open(os.path.join(outdir, 'C_DWARF_CANNONEER_AXE.K2A'), 'wb').write(kab)
    open(os.path.join(outdir, 'E_HL_D3_B.SMFX'), 'wb').write(back_mesh(P.read('E_HL_D3_R.SMFX'), o, P.read('C_HL_D00.SMFX')))
    uj = open(os.path.join(ujdir, 'K2UnitJob.txt'), 'rb').read().decode('latin1')
    open(os.path.join(outdir, 'K2UnitJob.txt'), 'wb').write(add_rows(uj, ['%d\t%d\tC_DWARF_CANNONEER.K2A' % (RANGED_ROW, BODY), '%d\t%d\tC_DWARF_CANNONEER_AXE.K2A' % (AXE_ROW, BODY)]).encode('latin1'))
    import cannon_looks
    looks = cannon_looks.build(data1, outdir, os.path.join(ROOT, 'assets', 'itemimage'))
    assert [int(r.split('\t')[0]) for r in looks] == LOOK_IDS
    wl = open(os.path.join(wldir, 'WeaponList.txt'), 'rb').read().decode('latin1')
    open(os.path.join(outdir, 'WeaponList.txt'), 'wb').write(add_rows(wl, ['%d\tE_HL_D3_B.SMF' % BACK_ID] + looks).encode('latin1'))
    print('C_DWARF.SAF %d motions (new %d-%d), K2A %d / %d bytes' % (len(fr2), base, base + len(ORDER) - 1, len(kb), len(kab)))

if __name__ == '__main__':
    if sys.argv[1] == 'PREVIEW':
        d = open(sys.argv[2], 'rb').read(); S_ = Src(d); m = motions(S_)
        o, base = build_saf(d, m); open(sys.argv[3], 'wb').write(o)
        print('base motions', base, 'new', {k: base + i for i, k in enumerate(ORDER)}, {k: len(m[k]) for k in ORDER})
    else:
        main(*sys.argv[2:8])
