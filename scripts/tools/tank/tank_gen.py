#!/usr/bin/env python3
"""Dwarf Battle Tank (USER 2026-12-18 14:06; concept v3 approved 14:31, "go for it" 14:34), stage 2: the game files.

  tank_gen.py DATA1_DAT TANK_NPZ K2UNITJOB_IN OUTDIR

  TANK_NPZ      tank_bake.py's output (game-space geometry: 'atlas' object + 'team' object, per-vertex catapult bone, the
                baked colour / spec / AO maps).
  C_HU_DT0.SMFX the tank as a new look (variant 1) of the CATAPULT body type (K2UnitType row 8, skeleton C_CATAPULT.SAF).
                Object C_HU_DT0 (texture C_HU_DT0_body / _spec), object C_HU_DT0_team (the Battaloon's team-coloured cloth
                C_HU_W1_Team: the flag with the dwarves' winged emblem and the four hull shields; teamInfo group C_HU_W1_Team).
                Rigid skin: chassis + hull BoxBone05, wheels BoxBone01-04, barrels BoxBone06 (the catapult's arm).
  C_CATAPULT.SAF the game's file + the tank's motions appended as 10.. (the catapult's 0-9 and every bone record unchanged).
                Each motion is made from world-space transforms of the tank parts (wheel spin about their own axles - the
                tank's wheels are not where the catapult's are -, chassis bob / lurch / recoil / collapse) turned into local
                keys of every bone: W = bind x M, L = W x inv(W_parent).
  C_DWARF_TANK.K2A the action file, laid out as the mortar man's (C_HUMAN_MORTAR.K2A: the K2MortarUnit class plays the same
                slots - deploy 0x24, aim 0x25, load 0x26, fire 0x27 with its unit event, pack 0x28) plus melee slots for the
                spikes (0x0C / 0x0D).
  K2UnitJob.txt  the input (assets/highknight/units, 75 rows) + row 75 = body 8 + C_DWARF_TANK.K2A.
"""
import sys, os, struct, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); sys.path.insert(0, os.path.join(HERE, '..'))
import numpy as np
import pack, saf, smfw
from orc_archer_gen import saf_raw, track, read_k2a, write_k2a

NAME = 'C_HU_DT0'
BONES = ['BoxBone05', 'BoxBone01', 'BoxBone02', 'BoxBone03', 'BoxBone04', 'BoxBone06']   # tank_bake bone index order
WHEEL_R = 107.5
WHEELS = {'BoxBone03': (190.0, 108.0), 'BoxBone02': (190.0, 108.0), 'BoxBone01': (-182.0, 108.0), 'BoxBone04': (-182.0, 108.0)}   # z, y
LEFT = ('BoxBone02', 'BoxBone04')            # -x side
MANTLET = np.array([0.0, 205.0, 300.0])      # barrels pivot (death droop)
REAR_AXLE = np.array([0.0, 60.0, -182.0])    # chassis pitch pivot (recoil rock)
FRONT = np.array([0.0, 60.0, 190.0])
M0 = 10                                      # first tank motion in C_CATAPULT.SAF
JOB_ROW = 75

# ---------------------------------------------------------------- mesh
def mesh(pk, D):
    cp = smfw.read(pk.read('C_HU_CP.SMFX')); w1 = smfw.read(pk.read('C_HU_W1.SMFX'))
    mat_body = smfw.mat_set(cp['objs'][0]['mat'], NAME, {0: NAME + '_body.bmp', 1: NAME + '_spec.BMP'})
    mat_team = w1['objs'][1]['mat']                                    # C_HU_W1_Team (team-coloured cloth, diffuse only)
    objs = []
    for nm, vb, tr, bo, mt in ((NAME, D['vbA'], D['trA'], D['boA'], mat_body), (NAME + '_team', D['vbT'], D['trT'], D['boT'], mat_team)):
        used = sorted(set(int(b) for b in bo)); bl = [BONES[b] for b in used]; remap = {b: i for i, b in enumerate(used)}
        w = np.zeros(len(vb), smfw.WD); w['v'] = np.arange(len(vb)); w['b'] = [remap[int(b)] for b in bo]; w['w'] = 1.0
        o = dict(cp['objs'][0]); o.update(flags=1, nuv=1, prim=0, parent='Scene Root', name=nm, _parent=None, _name=None, hm=1, mat=mt,
                                          vb=np.ascontiguousarray(vb, np.float32), idx=np.ascontiguousarray(tr.ravel(), np.uint16),
                                          bones=bl, _bones=None, w=w)
        assert len(vb) < 65536
        objs.append(o)
    allv = np.vstack([o['vb'][:, :3] for o in objs])
    return dict(head=cp['head'], objs=objs, bbox=np.r_[allv.min(0), allv.max(0)].astype(np.float32))

def textures(D, outdir):
    import dwarf_harness_gen as G
    col = D['col'] * (0.42 + 0.58 * D['ao'])                          # AO baked in (the game has no ambient occlusion)
    spec = D['spec'] * (0.35 + 0.65 * D['ao'])
    G.save_dds(col, os.path.join(outdir, NAME + '_body.dds'))
    from PIL import Image
    s = np.asarray(Image.fromarray((np.clip(spec, 0, 1) * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS), np.float32) / 255
    G.save_dds(s, os.path.join(outdir, NAME + '_spec.dds'))

# ---------------------------------------------------------------- skeleton motions
def rx(a):   # rotation about x, row-vector convention (v' = v @ R)
    c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, s], [0, -s, c]])
def rz(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
def ry(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
def about(R, p):
    """4x4 row-vector transform: rotate R about point p"""
    M = np.eye(4); M[:3, :3] = R; M[3, :3] = p - p @ R; return M
def T(v): M = np.eye(4); M[3, :3] = v; return M
def m2q(R):
    """inverse of saf.qmat (rows = the rotated axes); checked against qmat"""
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

def ease(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)

class Motion:
    """per frame: chassis transform C, wheel spin angles {bone: a}, barrel transform B (on top of C), extra per-wheel M"""
    def __init__(self, n): self.n = n; self.C = [np.eye(4)] * n; self.spin = [dict() for _ in range(n)]; self.B = [np.eye(4)] * n; self.WX = [dict() for _ in range(n)]

def world_mats(B, bind, mo, f):
    """desired M (bind-relative) per bone for frame f"""
    C = mo.C[f]; out = {}
    for b in B:
        n = b['name']
        if n in WHEELS:
            z, y = WHEELS[n]; a = mo.spin[f].get(n, 0.0)
            M = about(rx(a), np.array([0.0, y, z]))
            if n in mo.WX[f]: M = M @ mo.WX[f][n]
            out[n] = M
        elif n == 'BoxBone06': out[n] = mo.B[f] @ C
        else: out[n] = C
    return out

def motion_tracks(B, bind, mo):
    Bn = {b['name']: b for b in B}; keys = {b['name']: ([], []) for b in B}; prev = {}
    for f in range(mo.n):
        Md = world_mats(B, bind, mo, f)
        W = {n: bind[n] @ Md[n] for n in Md}
        for b in B:
            n = b['name']; P = b['parent']
            L = W[n] @ np.linalg.inv(W[P]) if P in W else W[n]
            q = m2q(L[:3, :3])
            if n in prev and np.dot(prev[n], q) < 0: q = -q
            prev[n] = q
            keys[n][0].append((f, L[3, :3].copy())); keys[n][1].append((f, q))
    return {n: track(*keys[n]) for n in keys}

def motions():
    out = []
    # 10 stand: engine idle - a small shudder of the chassis
    m = Motion(60)
    for f in range(60): m.C[f] = T([0, 0.7 * math.sin(f / 60 * 2 * math.pi * 6), 0])
    out.append(('stand', m))
    # 11 drive forward: one full wheel turn in 84 frames (troop speed ~8 / update), chassis bob
    m = Motion(84)
    for f in range(84):
        a = 2 * math.pi * f / 84; m.spin[f] = {k: a for k in WHEELS}; m.C[f] = T([0, 1.2 * math.sin(a * 6), 0])
    out.append(('drive', m))
    # 12 reverse
    m = Motion(84)
    for f in range(84):
        a = -2 * math.pi * f / 84; m.spin[f] = {k: a for k in WHEELS}; m.C[f] = T([0, 1.2 * math.sin(a * 6), 0])
    out.append(('reverse', m))
    # 13 / 14 turn on the spot to the left / right: the two sides' wheels turn opposite ways
    for side in (1, -1):
        m = Motion(48)
        for f in range(48):
            a = math.pi * f / 48
            m.spin[f] = {k: (a if (k in LEFT) == (side < 0) else -a) for k in WHEELS}
            m.C[f] = T([0, 0.8 * math.sin(a * 8), 0])
        out.append(('turn%+d' % side, m))
    # 15 fire: barrels recoil 40 back (2 frames) and run out again; the chassis rocks back on the rear wheels
    m = Motion(45)
    for f in range(45):
        r = -40 * (ease(f / 2.0) if f <= 2 else 1 - ease((f - 2) / 24.0))
        rock = (ease(f / 3.0) if f <= 3 else 1 - ease((f - 3) / 18.0)) * math.radians(1.6)
        m.B[f] = T([0, 0, r]); m.C[f] = about(rx(-rock * 0.6), REAR_AXLE)
    out.append(('fire', m))
    # 16 load: idle with a small barrel twitch (the breech being loaded) at 30-40
    m = Motion(75)
    for f in range(75):
        m.C[f] = T([0, 0.7 * math.sin(f / 75 * 2 * math.pi * 7), 0])
        m.B[f] = T([0, 0, -4 * math.sin(math.pi * min(max((f - 30) / 10.0, 0), 1))])
    out.append(('load', m))
    # 17 hit: a jolt
    m = Motion(24)
    for f in range(24):
        k = math.sin(math.pi * f / 24) * math.exp(-f / 10.0)
        m.C[f] = about(rz(math.radians(1.8) * k) @ rx(math.radians(1.2) * k), np.array([0, 60.0, 0]))
    out.append(('hit', m))
    # 18 death (USER 2026-12-19 10:53 "both yes" - more dramatic): the first blast kicks the hull up (f0-8), the front-left wheel
    # (BoxBone02, where the scrap explosion goes off at f9) blows off, tips over and lands flat beside the tank (f9-34), the hull
    # crashes onto its belly listing ~9 deg towards the lost wheel, nose down (f8-30), the barrels droop to ~12 deg with a twist
    m = Motion(100)
    wz, wy = WHEELS['BoxBone02']; wc = np.array([-175.9, wy, wz])
    for f in range(100):
        kick = 18 * math.sin(math.pi * min(f / 9.0, 1.0)) if f < 9 else 0.0
        fall = ease((f - 8) / 14.0); tilt = ease((f - 8) / 22.0)
        m.C[f] = about(rz(math.radians(9) * tilt) @ rx(math.radians(4) * tilt) @ rx(math.radians(-3) * (kick / 18)), FRONT) @ T([0, kick - 34 * fall, 0])
        m.B[f] = about(ry(math.radians(4) * ease((f - 12) / 20.0)) @ rx(math.radians(12) * ease((f - 12) / 20.0)), MANTLET)
        w = ease((f - 9) / 25.0); hop = 60 * math.sin(math.pi * min(max((f - 9) / 25.0, 0), 1))
        # thrown ~150 clear of the hull side (the spiked skirt hid it at 75), lying flat on the ground (centre ~22 up), turned a little
        m.WX[f] = {'BoxBone02': about(ry(math.radians(25) * w) @ rz(math.radians(-90) * w), wc) @ T([-150 * w, -(wy - 22) * w + hop, 45 * w])}
    out.append(('death', m))
    # 19 spikes: lurch forward 24 into the enemy and back
    m = Motion(30)
    for f in range(30):
        d = 24 * (ease(f / 6.0) if f <= 6 else 1 - ease((f - 6) / 18.0)); a = d / WHEEL_R
        m.C[f] = T([0, 0, d]); m.spin[f] = {k: a for k in WHEELS}
    out.append(('spikes', m))
    # 20 deploy / pack: brakes on - a small dip
    m = Motion(12)
    for f in range(12): m.C[f] = T([0, -1.5 * math.sin(math.pi * f / 12), 0])
    out.append(('deploy', m))
    return out
MOT = {nm: M0 + i for i, (nm, _) in enumerate(motions())}

def build_saf(cat_d):
    na, nb, raw = saf_raw(cat_d)
    fr, B = saf.read_saf(cat_d); assert na == M0 and [r[0] for r in raw] == [b['name'] for b in B]
    bind = {n: np.linalg.inv(b['ib']) for n, b in ((b['name'], b) for b in B)}
    new = []; frames = list(fr)
    for nm, mo in motions():
        new.append(motion_tracks(B, bind, mo)); frames.append(mo.n)
    out = bytearray(cat_d[:0x20]) + struct.pack('<III', 12, len(frames), nb) + cat_d[0x2C:0x34]
    out += struct.pack('<%dI' % len(frames), *frames)
    for name, hdr, tr in raw: out += hdr + b''.join(tr) + b''.join(nm[name] for nm in new)
    return bytes(out)

# ---------------------------------------------------------------- K2A
def ev(f, lane, op, *p, shorts=None):
    e = bytearray(20); struct.pack_into('<HBB', e, 0, f, lane, op)
    if shorts is not None: struct.pack_into('<8h', e, 4, *(list(shorts) + [0] * (8 - len(shorts))))
    else: struct.pack_into('<4i', e, 4, *(list(p) + [-1] * (4 - len(p))))
    return e
def play(m, f=0, lane=0): return ev(f, lane, 0x00, m)
def snd(f, lane, cue): return ev(f, lane, 0x01, cue)
def fx(f, lane, pid, scale, x, y, z, yaw=0, pitch=0, roll=0): return ev(f, lane, 0x02, shorts=(pid, scale, x, y, z, yaw, pitch, roll))
def chain(f, act, var=0): return ev(f, 0, 0x08, act, var, 0, 0)
def jump(f, to): return ev(f, 0, 0x05, to, -1, -1, -1)
MUZZLE_Z, MUZZLE_Y, MUZZLE_X = 640, 205, 50

def build_k2a():
    S = [None] * 60
    def slot(s, *variants): S[s] = [[ln, list(evs)] for ln, evs in variants]
    st, dr, rv, tl, tr_, fi, lo, hi, de, sp, dp = (MOT[k] for k in ('stand', 'drive', 'reverse', 'turn+1', 'turn-1', 'fire', 'load', 'hit', 'death', 'spikes', 'deploy'))
    slot(0x00, (60, [play(st)])); slot(0x01, (60, [play(st)]))
    slot(0x02, (84, [play(dr)])); slot(0x03, (84, [play(dr), ev(0, 1, 0x0E, 140)])); slot(0x04, (84, [play(dr)]))
    slot(0x05, (28, [play(dr)])); slot(0x06, (28, [play(rv)])); slot(0x07, (28, [play(dr)])); slot(0x08, (28, [play(dr)]))
    slot(0x09, (48, [play(tl)])); slot(0x0A, (48, [play(tr_)])); slot(0x0B, (84, [play(dr)]))
    # the spikes: the troop's melee formula does the damage (TroopInfo direct attack); the hit here only plays the shove
    # MELEE_HIT: p0 attack type (s0/s1), s2 damage, s3 forward, s4 side, s5 radius, s6 knock-back, s7 flinch variant (as the sword
    # infantry's: soldiers' blows only finish off what the troop melee formula already drained)
    hit = ev(6, 1, 0x03, shorts=(0, 0, 3, 260, 0, 250, -1, 0))
    slot(0x0C, (30, [play(sp), hit])); slot(0x0D, (30, [play(sp), bytearray(hit)]))
    slot(0x0E, (60, [play(st)])); slot(0x0F, (60, [play(st)]))
    slot(0x11, (24, [play(hi)])); slot(0x12, (24, [play(hi)])); slot(0x13, (30, [play(st), jump(28, 0)]))
    slot(0x14, (24, [play(hi)])); slot(0x15, (24, [play(hi)]))
    for s in (0x16, 0x17, 0x18, 0x19): slot(s, (24, [play(hi), chain(22, 0x00)]))
    # death sound: the catapult's break-up hu_cp_die (S_Unit 144, W_Catapult = wave-bank slot 3, opened in advance via the header)
    # (was K2A id 119 = c_cannon_fire W_Misc#35, the mortar's launch sound, copied from the mortar's fire slot); two fires attached to the hull (bone 0 BoxBone05, offsets from
    # its origin 0, 89, 45.7) with no lifetime, as the Battaloon's wreck: KUF2_PTL_FIRE (35) on the engine deck, the smoky
    # KUF2_PTL_REG_FIRE (6) at the torn front-left corner - they burn on with the wreck
    def attach(f, lane, bone, pid, scale, x, y, z):
        return [ev(f, lane, 0x14, shorts=(bone, 0, 0, 0, 0, 0, -1, -1)), ev(f, lane + 1, 0x02, shorts=(pid, scale, x, y, z, 0, 0, 0))]
    death = [play(de), snd(0, 1, 144), fx(0, 2, 19, 160, 0, 220, 0), fx(9, 3, 114, 120, -120, 160, 150), *attach(12, 4, 0, 35, 160, 40, 171, -126),
             fx(18, 6, 36, 150, 60, 300, -100), *attach(24, 2, 0, 6, 120, -120, 61, 114), fx(30, 5, 61, 150, 0, 40, 0), ev(95, 6, 0x0D)]
    for s in (0x1A, 0x1B, 0x1C, 0x1D, 0x1E): slot(s, (100, [bytearray(e) for e in death]))
    slot(0x22, (12, [play(dp)])); slot(0x23, (12, [play(dp)]))
    # Test 64d (ArchNeo's 64c netlog: every reload / fire order refused): K2MortarUnit only takes reload / fire (0x501A20) once
    # planted (+0x138 = 0). The mortar man gets planted by a hide-mesh event in his deploy (K2A op 0x0B -> view message 0x48 ->
    # forwarded to the unit 0x501750: +0x138 = 0, spot = where he stands) and freed by a show-mesh event in his pack (op 0x0A ->
    # 0x47 -> +0x138 = 1). Our view hook (net/mortardiag.c md_vmsg) forwards them straight to the unit - no ground mortar, no mesh.
    slot(0x24, (12, [play(dp), ev(10, 1, 0x0B, -1, -1), chain(11, 0x25)]))
    slot(0x25, (46, [play(st), jump(44, 0)]))
    slot(0x26, (75, [play(lo), chain(73, 0x25)]))
    # USER 2026-12-19 11:18: TWO unit events = two shells, one per barrel (net/tank.c tk_spawn alternates the muzzle, tk_half halves each)
    slot(0x27, (45, [play(fi), snd(2, 1, 119), ev(2, 2, 0x09, -1), ev(2, 6, 0x09, -1), fx(3, 3, 32, 140, MUZZLE_X, MUZZLE_Y, MUZZLE_Z), fx(3, 4, 32, 140, -MUZZLE_X, MUZZLE_Y, MUZZLE_Z),
                     ev(3, 5, 0x1C, shorts=(6, 6, 10, 1, 1)), chain(43, 0x25)]))
    slot(0x28, (12, [play(dp), ev(10, 1, 0x0A, -1, -1)]))   # freed as the pack ends (see 0x24)
    return write_k2a(dict(ver=7, snd=[9, 3], mesh=[], eq=[], slots=S))   # + 3 W_Catapult (the death sound)

def wheel_centres(D):
    vb, bo = D['vbA'], D['boA']
    for k, n in enumerate(BONES):
        if n in WHEELS:
            p = vb[bo == k, :3]; c = (p.min(0) + p.max(0)) / 2; WHEELS[n] = (float(c[2]), float(c[1]))
def main(data1, npz, uj_in, outdir):
    pk = pack.Pack(data1); D = np.load(npz); wheel_centres(D)
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, NAME + '.SMFX'), 'wb').write(smfw.write(mesh(pk, D)))
    textures(D, outdir)
    open(os.path.join(outdir, 'C_CATAPULT.SAF'), 'wb').write(build_saf(pk.read('C_CATAPULT.SAF')))
    open(os.path.join(outdir, 'C_DWARF_TANK.K2A'), 'wb').write(build_k2a())
    lines = open(uj_in, 'rb').read().decode('latin1').replace('\r\n', '\n').rstrip('\n').split('\n')
    assert lines[0].strip() == '75' and lines[-1].split('\t')[0] == '74', (lines[0], lines[-1])
    lines[0] = '76'; lines.append('%d\t8\tC_DWARF_TANK.K2A' % JOB_ROW)
    open(os.path.join(outdir, 'K2UnitJob.txt'), 'wb').write(('\r\n'.join(lines) + '\r\n').encode('latin1'))
    print('tank files written to', outdir, 'motions', MOT)

if __name__ == '__main__':
    main(*sys.argv[1:5])
