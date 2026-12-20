#!/usr/bin/env python3
"""Test 52 (USER 2026-12-14): Sand-Stalkers (orc archers, job 66) - the unit files for assets/orc_archer/units.

The orcs keep their own skeleton (C_ORC.SAF, 31 bones) and body; they get the human Longbowman's bow motions ("Way 1"):
  C_ORC.SAF          the game's file + 15 motions appended (77-91 = C_HUMAN.SAF motions 77-91: bow stand, walk, run,
                     nock / draw / aim / hold / release, the two special swings, the weapon switch). Each orc bone that the
                     human skeleton has takes the human bone's local rotation per frame (both are 3ds Max Bipeds with the
                     same bone names and axes); neck and head move relative to the orc's own stand pose (motion 10) so the
                     stooped orc head is kept; bone lengths are the orc's (rest translation); the root (Bip01) position is
                     the human's x 73.3 / 94.9 (pelvis heights). Bones the human lacks (belt flaps BoxBone02/03/06/07, the
                     top-knot Ponytail2x) hold their pose of orc motion 10. One key per frame. Motions 0-76 and every byte
                     of the original bone records stay as they are, so the other orc troops are untouched (the motion
                     list grows only at the end; the K2A files address motions by index - codex k2a.md 4).
  C_ORC_ARCHER.K2A   the human archer's action file with the motion numbers and bones moved to the orc:
                     - every slot the human archer has; the hit / block / death / taunt / sprint slots (0x0B, 0x0E,
                       0x13 - 0x1E) are the orc infantry's own (orc motions, sounds and bones), the bow slots keep the
                       human timing (arrow attached at 0x24, released at 0x28) with motions 77-91 (same numbers);
                     - bones: human 11 / 15 (L / R hand) -> orc 20 / 24 and every other bone by name, in the events that
                       carry one (0x0A 0x0B 0x14 0x15 0x16 0x19 0x1A 0x1D 0x20);
                     - the arrow launch offsets (0x1D) are moved by the orc's bow-hand position at that frame;
                     - equipment: slot 0 = orc axe (E_DU_OA_R, mesh 13) on the right hand, hidden until a K2A event
                       shows it; slot 1 = Dark Elf bow (E_DU_EB_L, mesh 135) on the left hand, shown at spawn;
                     - sounds: the human archer's wave banks + the orc infantry's.
  K2UnitJob.txt      the game's file with job row 20 (C_ELF_ARCHER_HORSE.K2A, used by no character) -> body type 1
                     (Orc) + C_ORC_ARCHER.K2A. The new soldier character 9 (eq.c) names job 20 as its model.

  orc_archer_gen.py DATA1_DAT UNITS_DIR OUTDIR      (UNITS_DIR = the game's loose Data\\Units with the .K2A files)
"""
import sys, os, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks'))
import pack, saf

HU_MOT = list(range(77, 92))            # human motions moved across; they keep their numbers on the orc (orc has 0-76)
ORC_STAND = 10                          # C_ORC_INFANTRY slot 0 (stand)
HU_STAND = 77                           # C_HUMAN_ARCHER slot 0
DELTA = {'Bip01 Neck', 'Bip01 Head'}
ROOT_SCALE = 73.3 / 94.9
GENERIC = {0x0B, 0x0E, 0x13} | set(range(0x14, 0x1F))   # from C_ORC_INFANTRY.K2A
# human generic motions that the copied human slots still name -> the orc's motion for the same thing (orc infantry K2A)
HU2ORC = {0: 0, 1: 1, 2: 2, 3: 3, 4: 69, 5: 5, 6: 6, 7: 8, 8: 9, 16: 15, 121: 65, 122: 67, 123: 64, 124: 66, 125: 4, 138: 76}
EQ = [(13 << 16) | 24, (135 << 16) | (8 << 12) | 20]   # slot 0 axe R hand (hidden), slot 1 Dark Elf bow L hand (at spawn)

def cstr(b): return b.split(b'\0')[0].decode('latin1')
def saf_raw(d):
    """original bytes of every bone record header and of each of its tracks"""
    ver, na, nb = struct.unpack_from('<III', d, 0x20); assert ver == 12
    p = 0x34 + 4 * na; bones = []
    for _ in range(nb):
        h0 = p; p += 510 + 64 + 64 + 56; hdr = d[h0:p]; tr = []
        for a in range(na):
            t0 = p; npos = struct.unpack_from('<I', d, p + 4)[0]; p += 8 + 16 * npos
            nrot = struct.unpack_from('<I', d, p)[0]; p += 4 + 20 * nrot; tr.append(d[t0:p])
        bones.append((cstr(hdr[:255]), hdr, tr))
    assert p == len(d)
    return na, nb, bones
def qmul(a, b):
    x1, y1, z1, w1 = a; x2, y2, z2, w2 = b
    return np.array([w1*x2+x1*w2+y1*z2-z1*y2, w1*y2-x1*z2+y1*w2+z1*x2, w1*z2+x1*y2-y1*x2+z1*w2, w1*w2-x1*x2-y1*y2-z1*z2])
def qinv(q): return np.array([-q[0], -q[1], -q[2], q[3]])
def local(b, anim, f):
    pos, rot = b['tracks'][anim]
    return saf.sample(pos, f, 'v', b['t']), saf.sample(rot, f, 'q', b['q'])
def track(pos_keys, rot_keys):
    o = struct.pack('<II', 2, len(pos_keys)) + b''.join(struct.pack('<i3f', f, *v) for f, v in pos_keys)
    return o + struct.pack('<I', len(rot_keys)) + b''.join(struct.pack('<i4f', f, *q) for f, q in rot_keys)
# Test 58 (USER 2026-12-17 11:19, Iddy's video 10:18 / 11:00: "They all kind of cock their heads to one side ... They all seem to have
# a neck problem"): the head's delta from the stand was taken in the head bone's own frame, on top of a spine that now follows the
# human archer's (side-on, twisted) - so the human archer's head turn back to the front became a tilt onto the shoulder. The HEAD is
# now solved in model space: its world orientation = the human archer's head world orientation x the fixed difference between the
# orc's and the human's heads in their plain stands (orc infantry motion 10, human infantry motion 12) - he looks where the archer
# looks, the orc's head carriage kept. Every other bone (neck included: the clavicles hang from it, so the arms and the arrow launch
# points stay exactly as before) unchanged. HEAD_FIX = False gives the old file byte for byte.
HEAD_FIX = True
HU_PLAIN = 12                           # C_HUMAN_INFANTRY slot 0 (plain stand, facing front)
def _m2q(M):
    C = M.T; t = np.trace(C)
    if t > 0:
        s_ = np.sqrt(t + 1) * 2; return np.array([(C[2, 1] - C[1, 2]) / s_, (C[0, 2] - C[2, 0]) / s_, (C[1, 0] - C[0, 1]) / s_, s_ / 4])
    i = int(np.argmax([C[0, 0], C[1, 1], C[2, 2]])); j, k = (i + 1) % 3, (i + 2) % 3
    s_ = np.sqrt(1 + C[i, i] - C[j, j] - C[k, k]) * 2; q = np.zeros(4)
    q[i] = s_ / 4; q[j] = (C[j, i] + C[i, j]) / s_; q[k] = (C[k, i] + C[i, k]) / s_; q[3] = (C[k, j] - C[j, k]) / s_
    return q
def head_solve(O, Hn, m, frames, RK, PK):
    H = list(Hn.values()); par = {b['name']: b['parent'] for b in O}; rest = {b['name']: b['t'] for b in O}
    X = saf.pose(O, ORC_STAND, 0)['Bip01 Head'][:3, :3] @ np.linalg.inv(saf.pose(H, HU_PLAIN, 0)['Bip01 Head'][:3, :3])
    for f in range(frames):
        W = {}
        for b in O:
            n = b['name']
            if n == 'Bip01 Head': break                 # parents come first: the head's chain is complete here
            q = RK[n][f] if n in RK else local(b, ORC_STAND, 0)[1]
            L = np.eye(4); L[:3, :3] = saf.qmat(q / np.linalg.norm(q)); L[3, :3] = PK[n][f] if n in PK else rest[n]
            W[n] = L @ W[par[n]] if par[n] in W else L
        T = X @ saf.pose(H, m, f)['Bip01 Head'][:3, :3]
        q = _m2q(T @ np.linalg.inv(W[par['Bip01 Head']][:3, :3])); RK['Bip01 Head'][f] = q / np.linalg.norm(q)
# Test 60 (USER 2026-12-18 08:13: "the orc archers still look off in game and have some clipping issues still"; Iddy's pictures: the
# bow through the orcs' thighs): in the human archer's stand / ready / walk / run (77-80) the bow is held flat across the front -
# fine for the human's small bow, but the Sand-Stalkers carry the Dark Elf longbow (E_DU_EB_L), whose limbs went through the orc's
# legs (and the string through its arm). In those four motions only the bow hand is turned BOW_TWIST degrees about its own long
# axis (the forearm's line), so the bow hangs more upright at the side; crossings with the orc body (C_DU_OL, 6 frames each):
# 77 120 -> 0, 78 636 -> 192, 79 144 -> 72, 80 156 -> 0. The draw / aim / shoot motions (81-91) are unchanged. 0 = the old file.
BOW_TWIST = float(os.environ.get('ORC_BOW_TWIST', '30')); BOW_TWIST_MOTIONS = (77, 78, 79, 80)
def _rx(deg):
    c, s_ = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return np.array([[1, 0, 0], [0, c, -s_], [0, s_, c]]).T          # row-vector rotation about the bone's own x axis
def retarget(O, Hn, m, frames):
    """{orc bone name: track bytes} for human motion m"""
    out = {}; RK = {}; PK = {}
    for b in O:
        n = b['name']
        if n in Hn:
            rk = []
            for f in range(frames):
                q = local(Hn[n], m, f)[1]
                if n in DELTA:
                    q0 = local(Hn[n], HU_STAND, 0)[1]; qo = local(b, ORC_STAND, 0)[1]; q = qmul(qo, qmul(qinv(q0), q))
                rk.append(q / np.linalg.norm(q))
            RK[n] = rk
            if n == 'Bip01': PK[n] = [local(Hn[n], m, f)[0] * ROOT_SCALE for f in range(frames)]
    if HEAD_FIX: head_solve(O, Hn, m, frames, RK, PK)
    if m in BOW_TWIST_MOTIONS and BOW_TWIST:
        Rx = _rx(BOW_TWIST)
        RK['Bip01 L Hand'] = [(lambda q: q / np.linalg.norm(q))(_m2q(Rx @ saf.qmat(q))) for q in RK['Bip01 L Hand']]
    for b in O:
        n = b['name']
        if n in Hn:
            rk = []; prev = None
            for f, q in enumerate(RK[n]):
                if prev is not None and np.dot(prev, q) < 0: q = -q
                rk.append((f, q)); prev = q
            pk = [(f, PK[n][f]) for f in range(frames)] if n == 'Bip01' else []
            out[n] = track(pk, rk)
        else:
            t, q = local(b, ORC_STAND, 0)
            out[n] = track([(0, t)], [(0, q)])
    return out
def build_saf(orc_d, hum_d):
    na, nb, raw = saf_raw(orc_d)
    _, O = saf.read_saf(orc_d); frH, H = saf.read_saf(hum_d); Hn = {b['name']: b for b in H}
    assert na == 77 and [r[0] for r in raw] == [b['name'] for b in O]
    new = [retarget(O, Hn, m, frH[m]) for m in HU_MOT]
    frames = list(struct.unpack_from('<%dI' % na, orc_d, 0x34)) + [frH[m] for m in HU_MOT]
    out = bytearray(orc_d[:0x20]) + struct.pack('<III', 12, na + len(HU_MOT), nb) + orc_d[0x2C:0x34]
    out += struct.pack('<%dI' % len(frames), *frames)
    for name, hdr, tr in raw: out += hdr + b''.join(tr) + b''.join(nm[name] for nm in new)
    return bytes(out), O, H

# ---- K2A ----
def read_k2a(d):
    p = 0; ver, ns = struct.unpack_from('<II', d, p); p += 8; snd = list(struct.unpack_from('<%di' % ns, d, p)); p += 4 * ns
    nm = struct.unpack_from('<I', d, p)[0]; p += 4; mesh = list(struct.unpack_from('<%di' % nm, d, p)); p += 4 * nm
    ne = struct.unpack_from('<I', d, p)[0]; p += 4; eq = list(struct.unpack_from('<%dI' % ne, d, p)); p += 4 * ne
    slots = []
    for s in range(60):
        if p >= len(d): slots.append(None); continue
        nv = struct.unpack_from('<I', d, p)[0]; p += 4; vs = []
        for v in range(nv):
            ln, nev = struct.unpack_from('<II', d, p); p += 8
            vs.append([ln, [bytearray(d[p + 20 * e:p + 20 * e + 20]) for e in range(nev)]]); p += 20 * nev
        slots.append(vs)
    assert p == len(d)
    return dict(ver=ver, snd=snd, mesh=mesh, eq=eq, slots=slots)
def write_k2a(k):
    o = struct.pack('<II', k['ver'], len(k['snd'])) + struct.pack('<%di' % len(k['snd']), *k['snd'])
    o += struct.pack('<I', len(k['mesh'])) + struct.pack('<%di' % len(k['mesh']), *k['mesh'])
    o += struct.pack('<I', len(k['eq'])) + struct.pack('<%dI' % len(k['eq']), *k['eq'])
    for vs in k['slots']:
        vs = vs or []
        o += struct.pack('<I', len(vs))
        for ln, ev in vs: o += struct.pack('<II', ln, len(ev)) + b''.join(bytes(e) for e in ev)
    return o
def build_k2a(hum, orcinf, Hb, Ob, launch):
    hb = {i: b['name'] for i, b in enumerate(Hb)}; ob = {b['name']: i for i, b in enumerate(Ob)}
    bone = lambda i: ob[hb[i]]
    k = dict(ver=hum['ver'], snd=sorted(set(hum['snd']) | set(orcinf['snd'])), mesh=list(hum['mesh']), eq=list(EQ), slots=[])
    for s in range(60):
        hs = hum['slots'][s]
        if not hs: k['slots'].append([]); continue
        if s in GENERIC and orcinf['slots'][s]:
            k['slots'].append([[ln, [bytearray(e) for e in ev]] for ln, ev in orcinf['slots'][s]]); continue
        vs = []
        for vi, (ln, ev) in enumerate(hs):
            ne = []
            for e in ev:
                e = bytearray(e); op = struct.unpack_from('<b', e, 3)[0]; P = list(struct.unpack_from('<4i', e, 4))
                S = list(struct.unpack_from('<8h', e, 4))
                if op == 0x00:
                    P[0] = P[0] if P[0] in HU_MOT else HU2ORC[P[0]]; struct.pack_into('<4i', e, 4, *P)
                elif op in (0x0A, 0x0B, 0x19, 0x1A) and P[1] >= 0:
                    P[1] = bone(P[1]); struct.pack_into('<4i', e, 4, *P)
                elif op in (0x14, 0x15):
                    P[0] = bone(P[0]); struct.pack_into('<4i', e, 4, *P)
                elif op == 0x20:
                    P[0] = bone(P[0]); P[1] = bone(P[1]); struct.pack_into('<4i', e, 4, *P)
                elif op == 0x16 and S[2] > 0:
                    S[3] = bone(S[3]); struct.pack_into('<8h', e, 4, *S)
                elif op == 0x1D:
                    S[3] = bone(S[3]); S[0], S[1], S[2] = launch[(s, vi)](S[0], S[1], S[2]); struct.pack_into('<8h', e, 4, *S)
                ne.append(e)
            vs.append([ln, ne])
        k['slots'].append(vs)
    return k
def motions_of(k):
    out = set()
    for vs in k['slots']:
        for ln, ev in (vs or []):
            for e in ev:
                if struct.unpack_from('<b', e, 3)[0] == 0: out.add(struct.unpack_from('<i', e, 4)[0])
    return out

def main(data1, units, outdir):
    P = pack.Pack(data1)
    orc_d = P.read('C_ORC.SAF'); hum_d = P.read('C_HUMAN.SAF')
    new_saf, O, H = build_saf(orc_d, hum_d)
    _, O2 = saf.read_saf(new_saf); fr2, _ = saf.read_saf(new_saf)
    assert len(fr2) == 92 and new_saf[:0x24] == orc_d[:0x24]
    On = {b['name']: b for b in O2}; Hn = {b['name']: b for b in H}
    # arrow launch offsets: the human offset minus the human bow (left) hand, plus the orc bow hand, at the event's frame
    def hand(bones, m, f):
        W = saf.pose(bones, m, f); return W['Bip01 L Hand'][3, :3]
    hum = read_k2a(open(os.path.join(units, 'C_HUMAN_ARCHER.K2A'), 'rb').read())
    orcinf = read_k2a(open(os.path.join(units, 'C_ORC_INFANTRY.K2A'), 'rb').read())
    launch = {}
    for s, vs in enumerate(hum['slots']):
        for vi, (ln, ev) in enumerate(vs or []):
            mot = None
            for e in ev:
                op = struct.unpack_from('<b', e, 3)[0]
                if op == 0: mot = struct.unpack_from('<i', e, 4)[0]
                if op == 0x1D:
                    fr = struct.unpack_from('<H', e, 0)[0]; hh = hand(H, mot, fr); oh = hand(O2, mot, fr)
                    launch[(s, vi)] = (lambda hh, oh: lambda x, y, z: tuple(int(round(v)) for v in (np.array([x, y, z]) - hh + oh)))(hh, oh)
    k = build_k2a(hum, orcinf, H, O2, launch)
    kb = write_k2a(k)
    assert read_k2a(kb)['eq'] == EQ and max(motions_of(k)) < 92
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, 'C_ORC.SAF'), 'wb').write(new_saf)
    open(os.path.join(outdir, 'C_ORC_ARCHER.K2A'), 'wb').write(kb)
    uj = open(os.path.join(units, 'K2UnitJob.txt'), 'rb').read().decode('latin1')
    lines = uj.split('\n'); hit = [i for i, l in enumerate(lines) if l.split()[:3] == ['20', '5', 'C_ELF_ARCHER_HORSE.K2A']]
    assert len(hit) == 1, 'K2UnitJob row 20 is not the shipped one'
    l = lines[hit[0]]; lines[hit[0]] = l.replace('5', '1', 1).replace('C_ELF_ARCHER_HORSE.K2A', 'C_ORC_ARCHER.K2A')
    open(os.path.join(outdir, 'K2UnitJob.txt'), 'wb').write('\n'.join(lines).encode('latin1'))
    print('C_ORC.SAF %d bytes (game %d), C_ORC_ARCHER.K2A %d bytes, motions %s, launch %s' %
          (len(new_saf), len(orc_d), len(kb), sorted(motions_of(k)), {kk: v(0, 0, 0) for kk, v in launch.items()}))

if __name__ == '__main__':
    main(*sys.argv[1:4])
