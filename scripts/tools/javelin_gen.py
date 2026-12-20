#!/usr/bin/env python3
"""Test 54 (USER 2026-12-15): the javelin troop restored - Javelineers (job 68, the game's own soldier character 9
C_HU_JAVELINEER) - the unit files for assets/javelin/units.

The game kept a cut javelin unit: character 9 (no model, sword set = job 8 like the archers), K2UnitJob row 7
C_HUMAN_JAVELIN.K2A, and four motions of C_HUMAN.SAF used by nothing else: 98 (raise the javelin over the shoulder), 99
(the overhand ready stance, a loop), 100 (a lunging stab), 101 (lower it again). No throw, no javelin model, no flying javelin.
USER: skirmishers, draw a sword in melee (the game's plan: archer-style switch), 20 soldiers, human tree col 7 row 2.

They are built on the archer class (K2ArcherUnit: 0x24 raise, 0x25 aim loop, 0x26 draw, 0x27 hold, 0x28 release with
LAUNCH_PROJECTILE; melee -> sword set character 2 and back), like the Sand-Stalkers.

  C_HUMAN.SAF          the Maulers' file (assets/mauler/units: game 0-141 + Rupert 142-155) + 5 javelin motions 156-160:
                       156 READY  = 98 with the right hand rolled 0 -> 180 deg about its own X axis (see below)
                       157 COCKED = 99 rolled 180 (the overhand ready loop)
                       158 DRAW   = 157 -> wind-up W in 12 frames (W = the infantry overhead chop, motion 21 frame 6, for the
                                    body, with 99's right forearm / hand: the javelin cocked behind the head)
                       159 HOLD   = W, 20 frames
                       160 THROW  = W -> chop 21 frames 6..16 (the arm whips over, released at frame REL) -> back to 157
                       The game's 98 / 99 turn the hand so that a javelin carried point-forward (stand, walk, run: hand +Y
                       forward) would point BACKWARDS when cocked; rolling the hand 180 deg about its X axis keeps the point
                       forward in every pose with one javelin model. Root kept in place (no lunge). One key per frame.
                       Motions 0-155 byte-identical.
                       Test 55g (USER 2026-12-16, Iddy's video 18:36: "the javelins almost go into an overhand grip before
                       releasing which looks a bit off"): in DRAW / HOLD / THROW the hand kept the cocked forearm's turn while
                       the body did the overhead chop, so from the draw to the release the javelin tipped DOWN (to 17 deg
                       below level, hand above the head) - a dagger grip. Now the hand is turned (aim_hand: the smallest turn)
                       so the javelin points along the throw, AIM_UP deg above level, from the end of the draw through the
                       release; the cocked loop and the recovery after the release are unchanged.
  C_HUMAN_JAVELIN.K2A  the human archer's action file (hits, deaths, scout 0x29 / 0x2A, everything the archer class asks for)
                       with: stance / moves 0x00-0x08 = the cut javelin file's (infantry motions; 0x04 = infantry advance 15
                       instead of the static 99), each showing the javelin (equipment slot 1, idempotent) at frame 0;
                       taunt, blocks, hits and deaths = the cut file's; 0x22 / 0x23 = stand + show / hide the javelin (+ model
                       switch) - the sword set (C_HUMAN_1H_SWORD.K2A) draws and sheathes the sword itself; 0x24 = 156 (+ chain
                       0x25), 0x25 = 157 loop, 0x26 = 158 (+ chain 0x27, 2 variants), 0x27 = 159 loop (2 variants), 0x28 = 160
                       (2 variants): swing sound at REL-2, LAUNCH_PROJECTILE at REL from the hand's position at that frame,
                       javelin hidden at REL, shown again at SHOW (a fresh one from the back); 0x0D = the cut stab 100; 0x10 = the ready
                       stance (the archer's has bow motions); scout 0x29 / 0x2A = the archer's events on the stand motion.
                       Equipment: slot 0 = sword (mesh 9, right hand, hidden - as the archer's), slot 1 = javelin (mesh 308,
                       right hand, shown at spawn). Preload: the flying javelin 310.
  E_HU_JV_R / E_HU_JV2_R.SMFX  the two spear looks (E_HU_SP_R 12, E_HU_SP2_R 169) as javelins: the shaft x 0.413 and the head x 0.75 lengthwise
                       (about 190 long - the soldier is 178 - instead of the spear's 400),
                       moved so the hand holds it 40 % up from the butt: WeaponList 308, 309. The Barracks offers
                       spears (item type 5, 2 looks); eq.c/mauler.c eqr_fix moves a Javelineer's spear look into slot 1 as
                       its javelin (12 -> 308, 169 -> 309) and leaves slot 0 to the K2A sword.
  E_HU_JV_AR.SMFX      the flying javelin (look 1) laid out like the arrow E_HU_AR_R (point at the origin, shaft along -Z):
                       WeaponList 310; mauler.c jv_pool gives a Javelineer troop's arrow pool this mesh instead of the arrow.
  WeaponList.txt       the Maulers' (game + 303-307) + 308-310.

  javelin_gen.py DATA1_DAT UNITS_DIR MAULER_DIR OUTDIR
"""
import sys, os, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); sys.path.insert(0, HERE)
import pack, saf, smf
from orc_archer_gen import saf_raw, track, read_k2a, write_k2a, motions_of, local
from elf_gen import walk
from mauler_gen import add_rows

def world_of(H, P):   # bone world matrices (row-vector, as sergeant_gen.world_of - not imported: sergeant_gen imports this file)
    W = {}
    for b in H:
        t, q = P[b['name']]; L = np.eye(4); L[:3, :3] = saf.qmat(q); L[3, :3] = t
        W[b['name']] = L @ W[b['parent']] if b['parent'] in W else L
    return W

M0 = 156                                   # first javelin motion
READY, COCKED, DRAW, HOLD, THROW = range(M0, M0 + 5)
REL, SHOW = 5, 24                          # THROW: release frame, frame the next javelin shows
JH = [(12, 308, 'E_HU_SP_R', 'E_HU_JV_R'), (169, 309, 'E_HU_SP2_R', 'E_HU_JV2_R')]
JP_ID, JP_FILE = 310, 'E_HU_JV_AR'
HEAD_Y, SHAFT_K, HEAD_K = 270.0, 0.413, 0.75   # spear: shaft below y 270 x 0.413, head above it x 0.75 (lengthwise)
# USER 2026-12-15: "still looks a tad long ... roughly the height of the unit throwing it" -> about 190 long (soldier 178 tall;
# the first version was 236)
GRIP = 0.4                                  # held 40 % of the way up from the butt (a javelin is gripped near its balance point; the
                                            # spear model is held near its butt)
EQ = [(9 << 16) | 15, (308 << 16) | (8 << 12) | 15]   # slot 0 sword (hidden), slot 1 javelin (shown), both right hand
HAND = 'Bip01 R Hand'
AIM_UP = 15.0                               # Test 55g: javelin elevation in the draw / hold / throw (the cocked loop: ~27 deg)

def mat2quat(m):
    """inverse of saf.qmat (a row-vector matrix = the usual rotation matrix transposed)"""
    r = m.T; t = np.trace(r)
    if t > 0:
        s = np.sqrt(t + 1.0) * 2; w = 0.25 * s; x = (r[2, 1] - r[1, 2]) / s; y = (r[0, 2] - r[2, 0]) / s; z = (r[1, 0] - r[0, 1]) / s
    elif r[0, 0] > r[1, 1] and r[0, 0] > r[2, 2]:
        s = np.sqrt(1.0 + r[0, 0] - r[1, 1] - r[2, 2]) * 2; w = (r[2, 1] - r[1, 2]) / s; x = 0.25 * s; y = (r[0, 1] + r[1, 0]) / s; z = (r[0, 2] + r[2, 0]) / s
    elif r[1, 1] > r[2, 2]:
        s = np.sqrt(1.0 + r[1, 1] - r[0, 0] - r[2, 2]) * 2; w = (r[0, 2] - r[2, 0]) / s; x = (r[0, 1] + r[1, 0]) / s; y = 0.25 * s; z = (r[1, 2] + r[2, 1]) / s
    else:
        s = np.sqrt(1.0 + r[2, 2] - r[0, 0] - r[1, 1]) * 2; w = (r[1, 0] - r[0, 1]) / s; x = (r[0, 2] + r[2, 0]) / s; y = (r[1, 2] + r[2, 1]) / s; z = 0.25 * s
    q = np.array([x, y, z, w]); return q / np.linalg.norm(q)
def roll(q, deg):
    """the bone's own frame turned deg about its X axis (row-vector: v @ Rx @ L)"""
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    rx = np.array([[1, 0, 0], [0, c, s], [0, -s, c]])
    return mat2quat(rx @ saf.qmat(q))
def slerp(a, b, t):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b)
    if np.dot(a, b) < 0: b = -b
    return saf.slerp(a, b, t)
def smooth(t): t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)

class Poses:
    def __init__(s, H):
        s.H = H; s.Hn = {b['name']: b for b in H}
    def mot(s, m, f, roll_deg=0.0):
        P = {b['name']: list(local(b, m, f)) for b in s.H}
        if roll_deg: P[HAND][1] = roll(P[HAND][1], roll_deg)
        return P
    def wind(s, f):
        """the infantry chop (21) for the body, the cut 99's right forearm / hand (rolled): javelin cocked"""
        P = s.mot(21, f); c = s.mot(99, 0, 180)
        P['Bip01 R Forearm'] = c['Bip01 R Forearm']; P[HAND] = c[HAND]
        return P
    def blend(s, A, B, t):
        return {n: [A[n][0] * (1 - t) + B[n][0] * t, slerp(A[n][1], B[n][1], t)] for n in A}
    def aim(s, P, up_deg):
        """Test 55g: the right hand turned (smallest turn, world) so the javelin (+Y of the hand) points forward, up_deg above level"""
        P = {n: [np.array(v[0], float), np.array(v[1], float)] for n, v in P.items()}
        W = world_of(s.H, P); Rw = W[HAND][:3, :3]; d = np.array([0.0, 1.0, 0.0]) @ Rw; d /= np.linalg.norm(d)
        a = np.radians(up_deg); t = np.array([0.0, np.sin(a), np.cos(a)])
        ax = np.cross(d, t); sn = np.linalg.norm(ax); cs = float(np.dot(d, t))
        if sn < 1e-9: return P
        ax /= sn; K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        Rc = np.eye(3) + sn * K + (1 - cs) * K @ K                  # column form: Rc @ d = t
        Lh = (Rw @ Rc.T) @ np.linalg.inv(W['Bip01 R Forearm'][:3, :3])
        P[HAND][1] = mat2quat(Lh)
        return P
    def inplace(s, P):
        P['Bip01'][0] = np.array(local(s.Hn['Bip01'], 99, 0)[0]); return P

def build_motions(S):
    n98 = S.H[0]['tracks'][98][1]   # unused - frame counts below
    fr = {}
    out = {READY: [], COCKED: [], DRAW: [], HOLD: [], THROW: []}
    L98 = 48; L99 = 41
    for f in range(L98): out[READY].append(S.mot(98, f, 180.0 * smooth((f - 6) / 34.0)))
    for f in range(L99): out[COCKED].append(S.mot(99, f, 180.0))
    C0 = S.mot(99, 0, 180.0); W = S.aim(S.inplace(S.wind(6)), AIM_UP)   # Test 55g: the javelin aimed along the throw
    for f in range(12): out[DRAW].append(S.inplace(S.blend(C0, W, smooth(f / 11.0))))
    for f in range(20): out[HOLD].append(W)
    for f in range(32):
        if f <= 10: P = S.wind(6 + f)                               # chop frames 6..16: the arm whips over
        else: P = S.blend(S.wind(16), C0, smooth((f - 10) / 16.0))  # back to the ready stance
        if f <= REL: P = S.aim(S.inplace(P), AIM_UP)                # Test 55g: aimed until it leaves the hand
        out[THROW].append(S.inplace(P))
    return out

def append_saf(base, motions):
    na, nb, raw = saf_raw(base)
    _, H = saf.read_saf(base)
    assert na == M0, na
    new = []
    for m in range(M0, M0 + 5):
        frames = motions[m]; tr = {}
        for b in H:
            n = b['name']; rk = []; prev = None
            for f, P in enumerate(frames):
                q = np.array(P[n][1], float); q = q / np.linalg.norm(q)
                if prev is not None and np.dot(prev, q) < 0: q = -q
                rk.append((f, q)); prev = q
            pk = [(f, np.array(P[n][0], float)) for f, P in enumerate(frames)] if n == 'Bip01' else []
            tr[n] = track(pk, rk)
        new.append(tr)
    fcount = list(struct.unpack_from('<%dI' % na, base, 0x34)) + [len(motions[m]) for m in range(M0, M0 + 5)]
    out = bytearray(base[:0x20]) + struct.pack('<III', 12, na + 5, nb) + base[0x2C:0x34]
    out += struct.pack('<%dI' % len(fcount), *fcount)
    for name, hdr, trs in raw: out += hdr + b''.join(trs) + b''.join(t[name] for t in new)
    return bytes(out)

# ---- K2A
def ev(frame, op, ints=None, shorts=None, lane=0):
    e = bytearray(20); struct.pack_into('<HBb', e, 0, frame, lane, op)
    if shorts is not None: struct.pack_into('<8h', e, 4, *(list(shorts) + [-1] * (8 - len(shorts))))
    else: struct.pack_into('<4i', e, 4, *(list(ints or []) + [-1] * (4 - len(ints or []))))
    return e
def play(m): return ev(0, 0x00, [m])
def show(f, slot=1): return ev(f, 0x19, [slot, 0])
def hide(f, slot=1): return ev(f, 0x1A, [slot, 0])
def build_k2a(arch, jav, launch):
    k = dict(ver=arch['ver'], snd=list(arch['snd']), mesh=[JP_ID], eq=list(EQ), slots=[])
    for s in range(60):
        src = jav['slots'][s] if s < len(jav['slots']) and jav['slots'][s] and s not in (0x04, 0x22, 0x23, 0x24) else arch['slots'][s]
        k['slots'].append([[ln, [bytearray(e) for e in evs]] for ln, evs in (src or [])])
    for s in range(0x00, 0x09):                                   # moves: javelin back in hand (idempotent attach)
        if s == 0x04:
            k['slots'][s] = [[22, [play(15)]]]                    # infantry combat advance (the cut file had the static 99)
        for v in k['slots'][s]: v[1].insert(1, show(0))
    k['slots'][0x22] = [[20, [play(12), show(6)]]]
    k['slots'][0x23] = [[20, [play(12), hide(6), ev(18, 0x10)]]]
    k['slots'][0x24] = [[48, [play(READY), show(0), ev(46, 0x08, [0x25, 0, 0, 0])]]]
    k['slots'][0x25] = [[41, [play(COCKED), show(0), ev(39, 0x05, [0, 0, -1, -1])]]]
    k['slots'][0x26] = [[12, [play(DRAW), show(0), ev(10, 0x08, [0x27, v, 0, 0])]] for v in (0, 1)]
    k['slots'][0x27] = [[20, [play(HOLD), ev(18, 0x05, [0, 0, -1, -1])]] for v in (0, 1)]
    x, y, z = launch
    k['slots'][0x28] = [[32, [play(THROW), ev(REL - 2, 0x01, [14]), ev(REL, 0x1D, shorts=[x, y, z, 15, 0, 0]), hide(REL), show(SHOW)]] for v in (0, 1)]
    k['slots'][0x10] = [[31, [play(COCKED), show(0)]] for v in (0, 1)]   # the archer's 0x10 (bow motions 78 / 89, no events)
    for s in (0x29, 0x2A):                                       # scout torch on / off: the archer's events, stand instead of the bow motion
        k['slots'][s] = [[ln, [play(12)] + [e for e in evs if struct.unpack_from('<b', e, 3)[0] != 0]] for ln, evs in k['slots'][s]]
    k['slots'][0x0D] = [[60, [play(100)]], [34, [play(22), ev(10, 0x03, shorts=[0, 0, 5, 80, 0, 50, -1, -1])]]]
    return k

# ---- meshes
def javelin(d):
    d = bytearray(d); objs, bbox = walk(d); allv = []; vbs = []
    for o in objs:
        assert not o['flags']
        vb = np.frombuffer(bytes(d[o['vb_off']:o['vb_off'] + o['V'] * o['stride']]), np.float32).reshape(o['V'], o['stride'] // 4).copy()
        y = vb[:, 1].copy(); vb[:, 1] = np.where(y < HEAD_Y, y * SHAFT_K, HEAD_Y * SHAFT_K + (y - HEAD_Y) * HEAD_K); vbs.append(vb)
    lo = min(v[:, 1].min() for v in vbs); hi = max(v[:, 1].max() for v in vbs); shift = -(lo + GRIP * (hi - lo))
    for o, vb in zip(objs, vbs):
        vb[:, 1] += shift
        d[o['vb_off']:o['vb_off'] + o['V'] * o['stride']] = vb.astype(np.float32).tobytes(); allv.append(vb[:, :3].copy())
    if bbox is not None:
        a = np.concatenate(allv); d[bbox:bbox + 24] = struct.pack('<6f', *a.min(0), *a.max(0))
    return bytes(d)
def flying(d):
    """+Y (point) -> +Z, point at the origin: the arrow's layout (E_HU_AR_R: z -107..0)"""
    d = bytearray(d); objs, bbox = walk(d); allv = []
    top = max(np.frombuffer(bytes(d[o['vb_off']:o['vb_off'] + o['V'] * o['stride']]), np.float32).reshape(o['V'], o['stride'] // 4)[:, 1].max() for o in objs)
    for o in objs:
        vb = np.frombuffer(bytes(d[o['vb_off']:o['vb_off'] + o['V'] * o['stride']]), np.float32).reshape(o['V'], o['stride'] // 4).copy()
        p = vb[:, 0:3].copy(); n = vb[:, 3:6].copy()
        vb[:, 0] = p[:, 0]; vb[:, 1] = -p[:, 2]; vb[:, 2] = p[:, 1] - top
        vb[:, 3] = n[:, 0]; vb[:, 4] = -n[:, 2]; vb[:, 5] = n[:, 1]
        d[o['vb_off']:o['vb_off'] + o['V'] * o['stride']] = vb.astype(np.float32).tobytes(); allv.append(vb[:, :3].copy())
    if bbox is not None:
        a = np.concatenate(allv); d[bbox:bbox + 24] = struct.pack('<6f', *a.min(0), *a.max(0))
    return bytes(d)

def main(data1, units, mauler, outdir):
    P = pack.Pack(data1)
    base = open(os.path.join(mauler, 'C_HUMAN.SAF'), 'rb').read()
    _, H = saf.read_saf(base); S = Poses(H)
    mots = build_motions(S)
    new_saf = append_saf(base, mots)
    fr2, H2 = saf.read_saf(new_saf); assert len(fr2) == M0 + 5
    # launch offset: the archer's offset relative to its drawing hand, moved to our hand at the release frame
    def hand(bones, m, f): return saf.pose(bones, m, f)[HAND][3, :3]
    arch = read_k2a(open(os.path.join(units, 'C_HUMAN_ARCHER.K2A'), 'rb').read())
    jav = read_k2a(open(os.path.join(units, 'C_HUMAN_JAVELIN.K2A'), 'rb').read())
    a_off = np.array([22, 197, 99], float); a_hand = hand(H2, 87, 0)
    W = saf.pose(H2, THROW, REL); tip = W[HAND][3, :3] + W[HAND][1, :3] * 60.0    # ~ halfway from the hand to the point of the javelin
    launch = tuple(int(round(v)) for v in tip)
    k = build_k2a(arch, jav, launch); kb = write_k2a(k)
    assert max(motions_of(k)) < len(fr2)
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, 'C_HUMAN.SAF'), 'wb').write(new_saf)
    open(os.path.join(outdir, 'C_HUMAN_JAVELIN.K2A'), 'wb').write(kb)
    for gm, om, gf, of in JH:
        open(os.path.join(outdir, of + '.SMFX'), 'wb').write(javelin(P.read(gf + '.SMFX')))
    open(os.path.join(outdir, JP_FILE + '.SMFX'), 'wb').write(flying(javelin(P.read(JH[0][2] + '.SMFX'))))
    wl = open(os.path.join(mauler, 'WeaponList.txt'), 'rb').read().decode('latin1')
    rows = ['%d\t%s.SMF' % (om, of) for gm, om, gf, of in JH] + ['%d\t%s.SMF' % (JP_ID, JP_FILE)]
    open(os.path.join(outdir, 'WeaponList.txt'), 'wb').write(add_rows(wl, rows).encode('latin1'))
    print('C_HUMAN.SAF %d motions, C_HUMAN_JAVELIN.K2A %d bytes, launch %s (archer %s, hand %s), motions %s' %
          (len(fr2), len(kb), launch, a_off, a_hand.round(1), sorted(motions_of(k))))

if __name__ == '__main__':
    main(*sys.argv[1:5])
