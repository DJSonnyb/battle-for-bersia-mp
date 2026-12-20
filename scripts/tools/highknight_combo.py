#!/usr/bin/env python3
"""Arein High Knights: their own copies of the two officer combo moves whose greatsword went through the knight (USER 2026-12-17 12:46,
after the clipping check: "Prepare the preview").

The knights' unit class is the Dark Elf Male officer (K2DarkElfMale, factory case 49); its officer combo actions 0x24 and 0x26 are the
male elf's OWN moves (C_DARK_ELF_MALE.SAF motions 16 and 18, made for his short sword) - the rest of the knight's set is Gerald's
(highknight_gen.py). With the Arein greatsword, measured as hammer/sword edges crossing the body / armour / cape triangles (hands not
counted): 0x24 (motion 16, 21 frames) 425 crossings - the blade through his helm and neck; 0x26 (motion 18, 76 frames) 434 - across
the chest and cape at frames 28-33. Fix: the SAME moves, appended as new motions with only the sword hand turned (Bip01 R Hand local
rotation x a turn in the hand's own frame; the hand has no child bones, so nothing else moves):
  0x24 -> motion 16 with the hand turned -20 deg about its z axis, every frame (one steady angle: no wrist snap) - 425 -> 0;
  0x26 -> motion 18 with a turn eased in and out over frames 24-35 (y up to 45 deg, then x 30 deg, see M18) - 434 -> 44.
The male elf's own motions 16 / 18 stay as they are (the campaign's Dark Elf officers use them); every other bone of the copies
(cape included: its tracks were simulated from the body, which does not change) is copied byte for byte.
The officer action 0x25 (motion 17, the male elf's ranged special: sword hidden at frame 7, an arrow (mesh 16) in the right hand,
shot at frame 36, looped 73 -> 31) -> Gerald's 96-frame sword combo instead (USER 2026-12-17 13:39 "point it at one of geralds moves
instead and yes the bow move too"): the events of the knight's own 0x0C variant 0 (motion 37 = Gerald's, with its hits / sounds),
plus the original 0x25's officer events (UNIT_EVENT 2 at frame 36, 0x1E 0 at 37) so the special's state code sees what it did before;
no HIDE / SHOW_EQUIPMENT, no arrow attach / detach, no loop. (From the code: the special plays 0x24 / 0x25 / 0x26 for officer type
0 / 1 / 2 (+0x178, K2OfficerUnit vfunction44 id 2, 0x4CA2FA); K2DarkElfMale is built type 0, so the knights normally use only 0x24 -
0x25 / 0x26 are fixed too in case anything switches the type.)

  highknight_combo.py SAF_IN K2A_IN SAF_OUT K2A_OUT      (run after arein_male.py, on assets/highknight/units)"""
import sys, os, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); sys.path.insert(0, HERE)
import saf
from orc_archer_gen import saf_raw, track, read_k2a, write_k2a

def turn(axis, deg):
    """row-vector rotation about the hand's own x / y / z axis (as the measuring harness)"""
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); M = np.eye(3); i, j = [(1, 2), (0, 2), (0, 1)][axis]
    M[i, i] = c; M[j, j] = c; M[i, j] = s; M[j, i] = -s; return M
def m2q(M):
    C = M.T; t = np.trace(C)
    if t > 0:
        s_ = np.sqrt(t + 1) * 2; return np.array([(C[2, 1] - C[1, 2]) / s_, (C[0, 2] - C[2, 0]) / s_, (C[1, 0] - C[0, 1]) / s_, s_ / 4])
    i = int(np.argmax([C[0, 0], C[1, 1], C[2, 2]])); j, k = (i + 1) % 3, (i + 2) % 3
    s_ = np.sqrt(1 + C[i, i] - C[j, j] - C[k, k]) * 2; q = np.zeros(4)
    q[i] = s_ / 4; q[j] = (C[j, i] + C[i, j]) / s_; q[k] = (C[k, i] + C[i, k]) / s_; q[3] = (C[k, j] - C[j, k]) / s_
    return q
M16 = lambda f: (0, 0, -20)
_K18 = {24: (0, 8, 0), 25: (0, 15, 0), 26: (0, 30, 0), 27: (0, 45, 0), 28: (0, 45, 0), 29: (15, 25, 0), 30: (30, 10, 0), 31: (30, 0, 0),
        32: (30, 0, 0), 33: (20, 0, 0), 34: (10, 0, 0), 35: (4, 0, 0)}
M18 = lambda f: _K18.get(f, (0, 0, 0))
FIXES = [(0x24, 16, M16), (0x26, 18, M18)]
HAND = 'Bip01 R Hand'

BOW_KEEP = (0x09, 0x1E)    # the officer special's own events kept from the old 0x25 (unit event 2 = the shot, 0x1E 0)
def bow_swap(k):
    (ln0, ev0), = k['slots'][0x25]
    assert struct.unpack_from('<i', ev0[0], 4)[0] == 17, 'the 0x25 is not the male elf\'s bow move'
    ln, ev = k['slots'][0x0C][0]
    assert struct.unpack_from('<i', ev[0], 4)[0] == 37 and ln == 96
    keep = [bytearray(e) for e in ev0 if e[3] in BOW_KEEP]
    evs = sorted([bytearray(e) for e in ev] + keep, key=lambda e: (struct.unpack_from('<H', e, 0)[0], e[2]))
    return [[ln, evs]]

def build(saf_d, k2a_d):
    na, nb, raw = saf_raw(saf_d); fr, Bn = saf.read_saf(saf_d); by = {b['name']: b for b in Bn}
    newtr = {name: [] for name, _, _ in raw}
    for slot, m, sched in FIXES:
        for name, hdr, tr in raw:
            if name != HAND: newtr[name].append(tr[m]); continue
            b = by[name]; pos, rot = b['tracks'][m]; rk = []; prev = None
            for f in range(fr[m]):
                q = saf.sample(rot, f, 'q', b['q']); q = q / np.linalg.norm(q)
                x, y, z = sched(f)
                L = turn(0, x) @ turn(1, y) @ turn(2, z) @ saf.qmat(q)
                q2 = m2q(L); q2 /= np.linalg.norm(q2)
                if prev is not None and np.dot(prev, q2) < 0: q2 = -q2
                rk.append((f, q2)); prev = q2
            pk = [(int(p['f']), p['v']) for p in pos]
            newtr[name].append(track(pk, rk))
    frames = list(fr) + [fr[m] for _, m, _ in FIXES]
    out = bytearray(saf_d[:0x20]) + struct.pack('<III', 12, na + len(FIXES), nb) + saf_d[0x2C:0x34]
    out += struct.pack('<%dI' % len(frames), *frames)
    for name, hdr, tr in raw: out += hdr + b''.join(tr) + b''.join(newtr[name])
    k = read_k2a(k2a_d)
    for n_, (slot, m, _) in enumerate(FIXES):
        for ln, ev in k['slots'][slot]:
            for e in ev:
                if e[3] == 0 and struct.unpack_from('<i', e, 4)[0] == m: struct.pack_into('<i', e, 4, na + n_)
    k['slots'][0x25] = bow_swap(k)
    return bytes(out), write_k2a(k), na

if __name__ == '__main__':
    s, kb, na = build(open(sys.argv[1], 'rb').read(), open(sys.argv[2], 'rb').read())
    open(sys.argv[3], 'wb').write(s); open(sys.argv[4], 'wb').write(kb)
    print('C_DARK_ELF_MALE.SAF %d motions (+ %s), K2A 0x24 / 0x26 -> %d / %d' % (na + len(FIXES), [m for _, m, _ in FIXES], na, na + 1))
