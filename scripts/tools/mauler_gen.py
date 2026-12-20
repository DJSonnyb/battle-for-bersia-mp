#!/usr/bin/env python3
"""Test 53 (USER 2026-12-15): Heavy Maulers (job 67, soldier character 70) - the unit files for assets/mauler/units.

Iddy's idea: knights in the Full Plate look using Rupert's skeleton moves and a hammer. USER: "leave the lunges as is - if you
base the moveset on what Officer Rupert does when controlled by AI ... (he appears as an ally in Ellen 2)"; "the Hammer size
slightly scaled down ... would the hit boxes also shrink?".

  C_HUMAN.SAF        the game's file + 14 of Rupert's motions appended as 142-155 (MOTS below). Rupert (C_RUPERT.SAF, 28
                     bones) is a 3ds Max Biped with every bone of the human one (22 bones, same names and axes), so each human
                     bone takes Rupert's local rotation per frame; bone lengths stay the human's (rest translation); the root
                     (Bip01) position is Rupert's x SC = 94.9 / 110.6 (pelvis heights in the stand pose), INCLUDING the forward
                     travel of his lunges (motion 13: 389 -> 334 units, motion 25: 361 -> 310), which the K2A player turns into
                     movement of the soldier (UnitAnim_Update 0x827F10, root delta every update). One key per frame. Motions
                     0-141 and every byte of the original bone records are unchanged, so all other human troops and heroes are
                     untouched (the motion list grows only at the end; K2As address motions by index).
  C_HUMAN_MAULER.K2A the Knight soldier's action file (C_HUMAN_KNIGHT.K2A) with Rupert's AI moves (C_RUPERT.K2A):
                     - from Rupert: stand / combat stance / walk / run / advance / steps (0x00-0x08), sprint back (0x0B), the
                       attacks 0x0D (motion 13: three-blow combo ending in the heavy smash, 119 frames; motion 25: four quick
                       blows, 31 frames) - also as 0x0C, the in-reach attack a soldier asks for (K2MeleeUnit::vfunction65) -,
                       the special smash 0x10, taunt 0x0E, blocks 0x11-0x13, flinch 0x14 / 0x17, death 0x1A;
                     - kept from the Knight: knock-down / airborne / knocked-flat reactions and the other deaths (0x16, 0x18,
                       0x19, 0x1B-0x1E: they start from poses Rupert has no motion for) and 0x39-0x3B;
                     - Rupert's motions renumbered (MOTS), his bones mapped to the human's by name (fingers -> hand, toes ->
                       foot, BoxBone01/02 -> their parent); every MELEE_HIT reach (s3 forward, s4 side, s5 radius) and EFFECT
                       offset x SC, so the hits shrink with the body and the hammer and still land where the hammer lands;
                     - dropped (hero-only or his voice): UNIT_EVENT (0x09, its meaning depends on the unit class), weapon trails
                       (0x12 0x13 0x20-0x22), RUMBLE, CAMERA_SHAKE, SOUND_2D; his sound cues -> the Knight's (bank 9):
                       swing 55 / 92 -> 14, hurt 53 -> 20, block 57 kept, his voice 226 / 227 dropped;
                     - equipment slot 0 = the hammer (WeaponList 303) on the left hand (bone 11, as Rupert holds it), shown at
                       spawn. eq.c / make_kuf hm_mesh: the troop's weapon ITEM (a two-handed sword, kept for the shop / stats)
                       does not replace the hammer mesh for character 70.
  E_HS_MAULER*.SMFX  Rupert's five hammer looks (item type 54 ITM_H_RUPERT_HAMMER in WeaponMeshList.txt: E_HS_RP_L, _L02, _L04,
                     _L03, _L05 = meshes 42, 198, 199, 211, 212) x HAMMER (about the grip = the mesh origin on the hand bone)
                     as meshes 303-307 (HAMMERS). Test 53 (USER 2026-12-15 "are ruperts hammer looks included in the available
                     choices in the barracks ... avoid having the other knight weapon choices"): the Maulers' weapon item type is
                     Rupert's hammer (jobs_gen eq), so the barracks offers his five hammer looks; in battle mauler.c hm_mesh swaps
                     the chosen look's mesh for its scaled copy here.
  WeaponList.txt     the game's + 303-307 E_HS_MAULER*.SMF (+ Test 55: 311 E_HS_MAULER_AX.SMF, the two-handed axe - AXE below).
  K2UnitJob.txt      the game's + row 69 (free) = Human body type 0 + C_HUMAN_MAULER.K2A (count 69 -> 70). Built on the
                     orc_archer_gen output when given (row 20 = Sand-Stalkers), so one file carries both.

  mauler_gen.py DATA1_DAT UNITS_DIR OUTDIR [K2UNITJOB_IN]
"""
import sys, os, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); sys.path.insert(0, HERE)
import pack, saf
from orc_archer_gen import saf_raw, track, read_k2a, write_k2a, motions_of, local
from elf_gen import walk

SC = 94.9 / 110.6                       # human / Rupert pelvis height in the stand pose
HAMMER = SC                             # USER: "slightly scaled down" - same factor as the body, so it keeps Rupert's proportion
MOTS = [0, 1, 2, 3, 6, 7, 9, 12, 13, 15, 16, 17, 25, 32]   # Rupert motions used by the slots below
HU0 = 142                               # first new human motion
RUP_SLOTS = [0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x0B, 0x0D, 0x0E, 0x10, 0x11, 0x12, 0x13, 0x14, 0x17, 0x1A]
AS_0C = 0x0D                            # slot 0x0C = Rupert's 0x0D
MESH_ID = 303
HAMMERS = [(42, 303, 'E_HS_RP_L', 'E_HS_MAULER'), (198, 304, 'E_HS_RP_L02', 'E_HS_MAULER02'), (199, 305, 'E_HS_RP_L04', 'E_HS_MAULER04'),
           (211, 306, 'E_HS_RP_L03', 'E_HS_MAULER03'), (212, 307, 'E_HS_RP_L05', 'E_HS_MAULER05')]   # (game mesh, ours, game file, our file)
# Test 55 (USER 2026-12-15 14:11, Iddy's suggestion: "add back the two handed axe to the maulers ... only allow two handed axes
# (whatever models exist for two handed axes on the human side) ... like a halberd unit ... increase the size of the model to match
# the hammers size"): the human side's only two-handed axe is look 2 of the Knight's two-handed weapon (item type 2
# ITM_H_TROOP_2H_SWORD: E_HU_2S2_R, mesh 163; the dwarf leaders' axes are one-handed). E_HS_MAULER_AX (mesh 311) = it turned into
# the hammer's grip frame - Rupert holds the hammer in his LEFT hand with the head along -Y, the Knight his axe in the right with
# the blade along +Y: rotated 180 deg about X (y -> -y, z -> -z; positions and normals), so in the Maulers' hammer blows the edge
# leads (the heavy smash and the first blows; the back-swings land with the back spike) - and x AXE_K = 1.2: grip to head 147
# (the scaled hammer's 149), 181 long in all.
AXE = (163, 311, 'E_HU_2S2_R', 'E_HS_MAULER_AX'); AXE_K = 1.2; AXE_R = np.diag([1.0, -1.0, -1.0])
# Test 55 (USER 14:22: "if you can add extra choices and scale the dwarf axe up go for it"): the dwarf leaders' one-handed axes
# (ITM_H_LEADER_DWARF_AXE looks 1 / 2: E_HL_D_R 151 single blade, E_HL_D2_R 171 double blade) made long-handled: the haft between
# the grip (y 0) and the head is stretched so the head starts at DW_H0 = 89.5, the head (from DW_HEAD[mesh] up) is x DW_K = 1.3
# about the haft's centre line (x 12) and ends at 148 like the two-handed axe's, the butt below the grip x 2 (-20 -> -40, room for
# the second hand); then turned like the axe (AXE_R). E_HS_MAULER_DX (312), E_HS_MAULER_DX2 (313).
DWARF = [(151, 312, 'E_HL_D_R', 'E_HS_MAULER_DX', 15.0), (171, 313, 'E_HL_D2_R', 'E_HS_MAULER_DX2', 30.0)]
DW_K = 1.3; DW_H0 = 89.5; DW_XC = 12.0
EQ = [(MESH_ID << 16) | (8 << 12) | 11]  # slot 0: hammer, attach at spawn, Bip01 L Hand (11 in C_HUMAN.SAF)
DROP = {0x09, 0x0C, 0x12, 0x13, 0x1C, 0x1E, 0x20, 0x21, 0x22}
SND = {55: 14, 92: 14, 53: 20, 57: 57, 226: None, 227: None}
JOB_ROW = 69
KEEP_CHAIN = {0x0B, 0x16}   # CHAIN_ACTION targets kept (none of the used Rupert slots chain elsewhere but 0x10 -> 0x24, dropped)

def build_saf(hum_d, rup_d):
    na, nb, raw = saf_raw(hum_d)
    _, H = saf.read_saf(hum_d); frR, R = saf.read_saf(rup_d); Rn = {b['name']: b for b in R}
    assert na == HU0 and [r[0] for r in raw] == [b['name'] for b in H]
    new = []
    for m in MOTS:
        out = {}
        for b in H:
            n = b['name']; rk = []; prev = None
            for f in range(frR[m]):
                q = local(Rn[n], m, f)[1]; q = q / np.linalg.norm(q)
                if prev is not None and np.dot(prev, q) < 0: q = -q
                rk.append((f, q)); prev = q
            pk = [(f, local(Rn[n], m, f)[0] * SC) for f in range(frR[m])] if n == 'Bip01' else []
            out[n] = track(pk, rk)
        new.append(out)
    frames = list(struct.unpack_from('<%dI' % na, hum_d, 0x34)) + [frR[m] for m in MOTS]
    out = bytearray(hum_d[:0x20]) + struct.pack('<III', 12, na + len(MOTS), nb) + hum_d[0x2C:0x34]
    out += struct.pack('<%dI' % len(frames), *frames)
    for name, hdr, tr in raw: out += hdr + b''.join(tr) + b''.join(nm[name] for nm in new)
    return bytes(out), H, R

def bone_map(R, H):
    hn = {b['name']: i for i, b in enumerate(H)}; rb = {b['name']: b for b in R}; m = {}
    for i, b in enumerate(R):
        n = b['name']
        while n not in hn: n = rb[n]['parent']
        m[i] = hn[n]
    return m

def conv_event(e, bone):
    """Rupert event -> Mauler event (bytearray) or None to drop it"""
    e = bytearray(e); op = struct.unpack_from('<b', e, 3)[0]
    P = list(struct.unpack_from('<4i', e, 4)); S = list(struct.unpack_from('<8h', e, 4))
    if op in DROP: return None
    if op == 0x00:
        P[0] = HU0 + MOTS.index(P[0]); struct.pack_into('<4i', e, 4, *P)
    elif op == 0x01:
        if SND.get(P[0], P[0]) is None: return None
        P[0] = SND.get(P[0], P[0]); struct.pack_into('<4i', e, 4, *P)
    elif op == 0x03:
        for i in (3, 4, 5): S[i] = int(round(S[i] * SC))
        struct.pack_into('<8h', e, 4, *S)
    elif op == 0x02:
        for i in (2, 3, 4): S[i] = int(round(S[i] * SC))
        struct.pack_into('<8h', e, 4, *S)
    elif op in (0x0A, 0x0B) and P[1] >= 0:
        P[1] = bone[P[1]]; struct.pack_into('<4i', e, 4, *P)
    elif op in (0x19, 0x1A):
        P[0] = 0 if P[0] == 1 else P[0]; P[1] = bone[P[1]] if P[1] >= 0 else P[1]; struct.pack_into('<4i', e, 4, *P)
    elif op in (0x14, 0x15):
        P[0] = bone[P[0]]; struct.pack_into('<4i', e, 4, *P)
    elif op == 0x16 and S[2] > 0:
        S[3] = bone[S[3]]; struct.pack_into('<8h', e, 4, *S)
    elif op == 0x1D:
        raise ValueError('projectile in a Rupert slot')
    return e

def conv_variant(ln, ev, bone):
    out = []
    for i, e in enumerate(ev):
        op = struct.unpack_from('<b', e, 3)[0]
        # an EFFECT that is the data record of a GROUND / UNIT / ATTACH effect goes with it
        prev = struct.unpack_from('<b', ev[i - 1], 3)[0] if i else None
        if op == 0x02 and prev in (0x14, 0x16, 0x17) and out and struct.unpack_from('<b', out[-1], 3)[0] != prev:
            continue   # its owner was dropped
        if op == 0x08 and struct.unpack_from('<i', e, 4)[0] not in KEEP_CHAIN: continue   # Rupert's 0x10 -> his combo slot 0x24
        c = conv_event(e, bone)
        if c is not None: out.append(c)
    return [ln, out]

def build_k2a(kn, rp, bone):
    k = dict(ver=kn['ver'], snd=list(kn['snd']), mesh=list(kn['mesh']), eq=list(EQ), slots=[])
    for s in range(60):
        src = s
        if s == 0x0C: src = AS_0C
        if src in RUP_SLOTS and rp['slots'][src]:
            k['slots'].append([conv_variant(ln, ev, bone) for ln, ev in rp['slots'][src]])
        else:
            k['slots'].append([[ln, [bytearray(e) for e in ev]] for ln, ev in (kn['slots'][s] or [])])
    return k

def scale_mesh(d, f):
    d = bytearray(d); objs, bbox = walk(d); allv = []
    for o in objs:
        assert not o['flags'], 'weapon mesh is skinned'
        vb = np.frombuffer(bytes(d[o['vb_off']:o['vb_off'] + o['V'] * o['stride']]), np.float32).reshape(o['V'], o['stride'] // 4).copy()
        vb[:, 0:3] *= f; allv.append(vb[:, 0:3].copy())
        d[o['vb_off']:o['vb_off'] + o['V'] * o['stride']] = vb.astype(np.float32).tobytes()
    if bbox is not None:
        a = np.concatenate(allv); d[bbox:bbox + 24] = struct.pack('<6f', *a.min(0), *a.max(0))
    return bytes(d)

def xform_mesh(d, R, k):
    """rotate (positions and normals) and scale a rigid weapon mesh"""
    d = bytearray(d); objs, bbox = walk(d); allv = []
    for o in objs:
        assert not o['flags'], 'weapon mesh is skinned'
        vb = np.frombuffer(bytes(d[o['vb_off']:o['vb_off'] + o['V'] * o['stride']]), np.float32).reshape(o['V'], o['stride'] // 4).copy()
        vb[:, 0:3] = (vb[:, 0:3] @ R.T) * k; vb[:, 3:6] = vb[:, 3:6] @ R.T; allv.append(vb[:, 0:3].copy())
        d[o['vb_off']:o['vb_off'] + o['V'] * o['stride']] = vb.astype(np.float32).tobytes()
    if bbox is not None:
        a = np.concatenate(allv); d[bbox:bbox + 24] = struct.pack('<6f', *a.min(0), *a.max(0))
    return bytes(d)

def long_haft(d, h0):
    """dwarf axe -> long-handled: piecewise along y (see DWARF), positions only stretched / scaled, normals kept"""
    d = bytearray(d); objs, bbox = walk(d); allv = []
    for o in objs:
        assert not o['flags'], 'weapon mesh is skinned'
        vb = np.frombuffer(bytes(d[o['vb_off']:o['vb_off'] + o['V'] * o['stride']]), np.float32).reshape(o['V'], o['stride'] // 4).copy()
        y = vb[:, 1].copy(); head = y >= h0
        vb[:, 1] = np.where(y < 0, y * 2.0, np.where(head, DW_H0 + (y - h0) * DW_K, y * DW_H0 / h0))
        vb[head, 0] = DW_XC + (vb[head, 0] - DW_XC) * DW_K; vb[head, 2] *= DW_K
        allv.append(vb[:, 0:3].copy())
        d[o['vb_off']:o['vb_off'] + o['V'] * o['stride']] = vb.astype(np.float32).tobytes()
    if bbox is not None:
        a = np.concatenate(allv); d[bbox:bbox + 24] = struct.pack('<6f', *a.min(0), *a.max(0))
    return bytes(d)

def add_rows(txt, rows):
    """K2UnitJob / WeaponList style text: count line then rows; append rows, bump the count"""
    lines = txt.replace('\r\n', '\n').split('\n')
    while lines and lines[-1] == '': lines.pop()
    n = int(lines[0]); assert len(lines) - 1 == n, (n, len(lines))
    ids = {l.split()[0] for l in lines[1:]}
    for r in rows: assert r.split()[0] not in ids, r
    return '\r\n'.join([str(n + len(rows))] + lines[1:] + rows) + '\r\n'

def main(data1, units, outdir, uj_in=None):
    P = pack.Pack(data1)
    hum_d = P.read('C_HUMAN.SAF'); rup_d = P.read('C_RUPERT.SAF')
    new_saf, H, R = build_saf(hum_d, rup_d)
    fr2, H2 = saf.read_saf(new_saf); assert len(fr2) == HU0 + len(MOTS) and new_saf[:0x24] == hum_d[:0x24]
    bone = bone_map(R, H)
    kn = read_k2a(open(os.path.join(units, 'C_HUMAN_KNIGHT.K2A'), 'rb').read())
    rp = read_k2a(open(os.path.join(units, 'C_RUPERT.K2A'), 'rb').read())
    k = build_k2a(kn, rp, bone); kb = write_k2a(k)
    assert read_k2a(kb)['eq'] == EQ and max(motions_of(k)) < len(fr2)
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, 'C_HUMAN.SAF'), 'wb').write(new_saf)
    open(os.path.join(outdir, 'C_HUMAN_MAULER.K2A'), 'wb').write(kb)
    for gm, om, gf, of in HAMMERS:
        ham = P.read(gf + '.SMFX'); assert ham, gf
        open(os.path.join(outdir, of + '.SMFX'), 'wb').write(scale_mesh(ham, HAMMER))
    ax = P.read(AXE[2] + '.SMFX') or P.read(AXE[2] + '.SMF'); assert ax, AXE[2]
    open(os.path.join(outdir, AXE[3] + '.SMFX'), 'wb').write(xform_mesh(ax, AXE_R, AXE_K))
    for gm, om, gf, of, h0 in DWARF:
        dw = P.read(gf + '.SMFX') or P.read(gf + '.SMF'); assert dw, gf
        open(os.path.join(outdir, of + '.SMFX'), 'wb').write(xform_mesh(long_haft(dw, h0), AXE_R, 1.0))
    wl = open(os.path.join(units, 'WeaponList.txt'), 'rb').read().decode('latin1')
    open(os.path.join(outdir, 'WeaponList.txt'), 'wb').write(add_rows(wl, ['%d\t%s.SMF' % (om, of) for gm, om, gf, of in HAMMERS + [AXE] + [x[:4] for x in DWARF]]).encode('latin1'))
    uj = open(uj_in or os.path.join(units, 'K2UnitJob.txt'), 'rb').read().decode('latin1')
    open(os.path.join(outdir, 'K2UnitJob.txt'), 'wb').write(add_rows(uj, ['%d\t0\tC_HUMAN_MAULER.K2A' % JOB_ROW]).encode('latin1'))
    print('C_HUMAN.SAF %d bytes (game %d, motions %d), C_HUMAN_MAULER.K2A %d bytes, motions %s' %
          (len(new_saf), len(hum_d), len(fr2), len(kb), sorted(motions_of(k))))

if __name__ == '__main__':
    main(*sys.argv[1:5])
