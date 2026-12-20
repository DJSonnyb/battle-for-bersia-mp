#!/usr/bin/env python3
"""Test 55 (USER 2026-12-15): Spellswords (job 69, soldier character 71) - dark elf fighters with Lucretia's AI moveset and her two
swords. USER: "Spellswords ... using Lucretias moveset (if she has an AI based one ...) effectively making a dark elf troop with
their existing looks for the fighters/knights but giving them the dual wield swords Lucretia uses, overall weaker melee damage ...
but vastly increased speed, both movement and attack speed"; "let them have access to all dark elf fighter/knight looks";
"movement speed 160"; reach: "I thought Lucretia was roughly the same size as a d.knight anyway?" (she is: pelvis 103.2 vs 96.9,
head 162.6 vs 153.4 - 6 % taller).

  C_ELF.SAF                the game's file + 19 of Lucretia's motions appended as 96-114 (MOTS). Lucretia (C_LUCRETIA.SAF, 45
                           bones) is a 3ds Max Biped with every Biped bone of the elf one (30 bones, same names and axes), so
                           each elf body bone takes her local rotation per frame; bone lengths stay the elf's; the root (Bip01)
                           position is hers x SC = 96.9 / 103.2 (pelvis heights in the stand pose), and:
                           - LONG DASHES SHORTENED: her AI attacks travel up to 6.8 m (motion 16: 679 units, 20: 601, 12: 282,
                             14: 258) - a hero dashing through a line. A soldier keeps at most CAP = 250 units of forward
                             travel per motion (the Mauler lunges are 310-334): the ground track is scaled about the start;
                           - her leaping slam (motion 26) jumps 5.3 m: the root height ABOVE the stand height is halved (the
                             crouches stay as they are, so the feet stay on the ground);
                           - the elf's hair (Ponytail1, 2, 21, 22) takes her swing as a change from her stand pose applied to
                             the elf's stand pose (her hair chain is longer and set differently); Ponytail23/24 and the
                             loincloth bones BoxBone01-03 (in her skeleton BoxBone01-03 are head bones of the same name) hold
                             the elf's stand pose.
                           Motions 0-95 and every byte of the original bone records are unchanged, so every other elf troop
                           (Dark Elf Archers, Fighters, Knights, Cavalry, the Elf Rangers) is untouched.
  C_ELF_SPELLSWORD.K2A     the Dark Elf Fighter's action file (C_ELF_INFANTRY.K2A) with Lucretia's AI moves (C_LUCRETIA.K2A):
                           - from Lucretia: stand / combat stance / walk / run / steps (0x00-0x08), sprint back (0x0B), the
                             attacks 0x0D (5 combos: 17; 15 -> 20; 12 -> 14 -> 16; 13; 12 -> 14 -> 16 -> 26) - also as 0x0C, the
                             in-reach attack a soldier asks for -, taunt 0x0E (+ the elf's taunt voice), blocks 0x11-0x13,
                             flinch 0x14;
                           - kept from the D.Fighter: burn 0x17, knock-downs / airborne / deaths (0x16, 0x18-0x1E: her death
                             0x1A has no DEATH_DONE - it chains to her hero corpse slot), 0x22 / 0x23;
                           - hits: reach (s3 forward, s4 side, s5 radius) and effect offsets x SC; damage s2 -> 1 (her finishing
                             slam 2) - an ordinary soldier's blow only hurts a human player's hero (combat.md 6.1), and hers
                             are hero blows (2-10, many per combo); her knock-into-the-air slam (type 1) -> type 0 (flinch +
                             her push), so 20 soldiers do not juggle a troop; the troop damage is the troop formula
                             (TroopInfo melee attack) as for every troop;
                           - dropped: UNIT_EVENT (0x09, class-dependent), weapon trails (0x12 0x13 0x20-0x22), RUMBLE,
                             CAMERA_SHAKE; her sound bank (24, her voice) -> the D.Fighter's (4): swings 45-49 -> 0, the second
                             swoosh 41 dropped, hurt 44 -> 5, block 81 -> 2;
                           - equipment: slot 0 her right sword (mesh 96 E_DP_LC_R, R Hand), slot 1 her left sword (95
                             E_DP_LC_L, L Hand), shown at spawn; the bought looks of her two sword items (85 / 86, five each)
                             replace them (item mesh over the K2A word).
  K2UnitJob.txt            the Maulers' (game's + rows 20, 69) + row 70 = Elf body type 2 + C_ELF_SPELLSWORD.K2A (count 71).

  spellsword_gen.py DATA1_DAT UNITS_DIR OUTDIR K2UNITJOB_IN
"""
import sys, os, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); sys.path.insert(0, HERE)
import pack, saf
from orc_archer_gen import saf_raw, track, read_k2a, write_k2a, motions_of, local, qmul, qinv
from mauler_gen import add_rows

SC = 96.9 / 103.2                       # elf / Lucretia pelvis height in the stand pose
CAP = 250.0                             # most forward travel a soldier keeps from one motion (after SC)
MOTS = [0, 1, 2, 3, 4, 5, 9, 12, 13, 14, 15, 16, 17, 18, 20, 22, 24, 26]   # Lucretia motions used by the slots below
EL0 = 96                                # first new elf motion
LUC_SLOTS = [0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x0B, 0x0D, 0x0E, 0x11, 0x12, 0x13, 0x14]
AS_0C = 0x0D
JUMP_HALF = {26}                        # motions whose leap height (above the stand height) is halved
HAIR_DELTA = {'Bip01 Ponytail1', 'Bip01 Ponytail2', 'Bip01 Ponytail21', 'Bip01 Ponytail22'}
EQ = [(96 << 16) | (8 << 12) | 20, (95 << 16) | (8 << 12) | 16]   # R sword on Bip01 R Hand (20), L sword on Bip01 L Hand (16)
DROP = {0x09, 0x0C, 0x12, 0x13, 0x1C, 0x1E, 0x20, 0x21, 0x22}
SND = {45: 0, 46: 0, 47: 0, 48: 0, 49: 0, 41: None, 44: 5, 81: 2, 51: None, 58: None}
TAUNT_VOICE = (17, 101)                 # the D.Fighter's taunt voice (bank 4 cue 101 at frame 17)
JOB_ROW = 70
LUC_STAND, ELF_STAND = 0, 0

def is_body(n): return n.startswith('Bip01') and n not in ('Bip01 Ponytail23', 'Bip01 Ponytail24')

def root_track(Ln, m, fr):
    p = np.array([local(Ln['Bip01'], m, f)[0] for f in range(fr)]) * SC
    d = p[-1, [0, 2]] - p[0, [0, 2]]; dist = float(np.hypot(*d))
    if dist > CAP:
        k = CAP / dist
        p[:, 0] = p[0, 0] + (p[:, 0] - p[0, 0]) * k; p[:, 2] = p[0, 2] + (p[:, 2] - p[0, 2]) * k
    if m in JUMP_HALF:
        base = local(Ln['Bip01'], LUC_STAND, 0)[0][1] * SC
        p[:, 1] = np.where(p[:, 1] > base, base + (p[:, 1] - base) * 0.5, p[:, 1])
    return p

def build_saf(elf_d, luc_d):
    na, nb, raw = saf_raw(elf_d)
    _, E = saf.read_saf(elf_d); frL, L = saf.read_saf(luc_d); Ln = {b['name']: b for b in L}
    assert na == EL0 and [r[0] for r in raw] == [b['name'] for b in E]
    new = []
    for m in MOTS:
        out = {}
        for b in E:
            n = b['name']; rk = []; prev = None
            for f in range(frL[m]):
                if n in HAIR_DELTA:
                    q = qmul(local(b, ELF_STAND, 0)[1], qmul(qinv(local(Ln[n], LUC_STAND, 0)[1]), local(Ln[n], m, f)[1]))
                elif is_body(n):
                    q = local(Ln[n], m, f)[1]
                else:
                    q = local(b, ELF_STAND, 0)[1]
                q = q / np.linalg.norm(q)
                if prev is not None and np.dot(prev, q) < 0: q = -q
                rk.append((f, q)); prev = q
            pk = [(f, v) for f, v in enumerate(root_track(Ln, m, frL[m]))] if n == 'Bip01' else []
            out[n] = track(pk, rk)
        new.append(out)
    frames = list(struct.unpack_from('<%dI' % na, elf_d, 0x34)) + [frL[m] for m in MOTS]
    out = bytearray(elf_d[:0x20]) + struct.pack('<III', 12, na + len(MOTS), nb) + elf_d[0x2C:0x34]
    out += struct.pack('<%dI' % len(frames), *frames)
    for name, hdr, tr in raw: out += hdr + b''.join(tr) + b''.join(nm[name] for nm in new)
    return bytes(out), E, L

def bone_map(L, E):
    """Lucretia bone index -> elf bone index: same Biped name, else the nearest Biped ancestor (her BoxBones are head / skirt
    bones, not the elf's loincloth BoxBones of the same names)"""
    en = {b['name']: i for i, b in enumerate(E)}; lb = {b['name']: b for b in L}; m = {}
    for i, b in enumerate(L):
        n = b['name']
        while not (n in en and n.startswith('Bip01')): n = lb[n]['parent']
        m[i] = en[n]
    return m

def conv_event(e, bone):
    e = bytearray(e); op = struct.unpack_from('<b', e, 3)[0] & 0xFF
    P = list(struct.unpack_from('<4i', e, 4)); S = list(struct.unpack_from('<8h', e, 4))
    if op in DROP: return None
    if op == 0x00:
        P[0] = EL0 + MOTS.index(P[0]); struct.pack_into('<4i', e, 4, *P)
    elif op == 0x01:
        if SND.get(P[0], P[0]) is None: return None
        P[0] = SND[P[0]]; struct.pack_into('<4i', e, 4, *P)
    elif op == 0x03:
        for i in (3, 4, 5): S[i] = int(round(S[i] * SC))
        S[2] = 2 if S[2] >= 10 else 1
        if S[0] == 1: S[0] = 0
        struct.pack_into('<8h', e, 4, *S)
    elif op == 0x02:
        for i in (2, 3, 4): S[i] = int(round(S[i] * SC))
        struct.pack_into('<8h', e, 4, *S)
    elif op in (0x0A, 0x0B) and P[1] >= 0:
        P[1] = bone[P[1]]; struct.pack_into('<4i', e, 4, *P)
    elif op in (0x14, 0x15):
        P[0] = bone[P[0]]; struct.pack_into('<4i', e, 4, *P)
    elif op == 0x16 and S[2] > 0:
        S[3] = bone[S[3]]; struct.pack_into('<8h', e, 4, *S)
    elif op in (0x08, 0x1D, 0x19, 0x1A, 0x0F, 0x10):
        raise ValueError('unexpected opcode %02X in a Lucretia slot' % op)
    return e

def conv_variant(ln, ev, bone):
    out = []
    for i, e in enumerate(ev):
        op = struct.unpack_from('<b', e, 3)[0] & 0xFF
        prev = struct.unpack_from('<b', ev[i - 1], 3)[0] & 0xFF if i else None
        if op == 0x02 and prev in (0x14, 0x16, 0x17) and out and (struct.unpack_from('<b', out[-1], 3)[0] & 0xFF) != prev:
            continue   # its owner was dropped
        c = conv_event(e, bone)
        if c is not None: out.append(c)
    return [ln, out]

def build_k2a(kf, lu, bone):
    k = dict(ver=kf['ver'], snd=list(kf['snd']), mesh=list(kf['mesh']), eq=list(EQ), slots=[])
    for s in range(60):
        src = AS_0C if s == 0x0C else s
        if src in LUC_SLOTS and lu['slots'][src]:
            vs = [conv_variant(ln, ev, bone) for ln, ev in lu['slots'][src]]
            if s == 0x0E:
                for v in vs:
                    e = bytearray(20); struct.pack_into('<H', e, 0, TAUNT_VOICE[0]); e[3] = 0x01
                    struct.pack_into('<4i', e, 4, TAUNT_VOICE[1], -1, -1, -1)
                    v[1] = sorted(v[1] + [e], key=lambda x: struct.unpack_from('<H', x, 0)[0])
            k['slots'].append(vs)
        else:
            k['slots'].append([[ln, [bytearray(e) for e in ev]] for ln, ev in (kf['slots'][s] or [])])
    return k

def main(data1, units, outdir, uj_in):
    P = pack.Pack(data1)
    elf_d = P.read('C_ELF.SAF'); luc_d = P.read('C_LUCRETIA.SAF')
    new_saf, E, L = build_saf(elf_d, luc_d)
    fr2, E2 = saf.read_saf(new_saf); assert len(fr2) == EL0 + len(MOTS) and new_saf[:0x20] == elf_d[:0x20]
    bone = bone_map(L, E)
    kf = read_k2a(open(os.path.join(units, 'C_ELF_INFANTRY.K2A'), 'rb').read())
    lu = read_k2a(open(os.path.join(units, 'C_LUCRETIA.K2A'), 'rb').read())
    k = build_k2a(kf, lu, bone); kb = write_k2a(k)
    assert read_k2a(kb)['eq'] == EQ and max(motions_of(k)) < len(fr2)
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, 'C_ELF.SAF'), 'wb').write(new_saf)
    open(os.path.join(outdir, 'C_ELF_SPELLSWORD.K2A'), 'wb').write(kb)
    uj = open(uj_in, 'rb').read().decode('latin1')
    open(os.path.join(outdir, 'K2UnitJob.txt'), 'wb').write(add_rows(uj, ['%d\t2\tC_ELF_SPELLSWORD.K2A' % JOB_ROW]).encode('latin1'))
    print('C_ELF.SAF %d bytes (game %d, motions %d), C_ELF_SPELLSWORD.K2A %d bytes, motions %s' %
          (len(new_saf), len(elf_d), len(fr2), len(kb), sorted(motions_of(k))))

if __name__ == '__main__':
    main(*sys.argv[1:5])
