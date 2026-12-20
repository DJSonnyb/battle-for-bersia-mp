#!/usr/bin/env python3
"""USER 2026-12-16 15:56 / 18:07: the Arein High Knights - "a male elven unit based on the renders (sharing the same armor you're
making now for the female elves) but copying geralds AI moveset (Arein High Knights would be their name)"; elven greatsword +
Gerald's sword as a Barracks choice, elite heavy infantry, an upgrade from the Elf Warrior, 4 x 4, Elemental Boost + Tree of
Healing.

The body: the game's male elf, body type 33 "Dark Elf Male" (C_DARK_ELF_MALE.SAF, 25 bones, 26 motions; its mesh C_DL_ME00 is the
long-haired dark elf leader - arein_gen.py dresses and repaints it as an Arein knight). Gerald (C_GERALD.SAF, 43 bones) is a 3ds Max
Biped with every Biped bone of the male elf (same names and axes), so:

  C_DARK_ELF_MALE.SAF      the game's file + Gerald's motions used below appended as 26.. (MOTS): each male body bone takes
                           Gerald's local rotation per frame, bone lengths stay the elf's; the root (Bip01) = Gerald's root
                           relative to his stand pose x SC (107.4 / 102.7, stand pelvis heights) + the elf's stand root; his
                           long dashes (motion 16: 570 units, 27: 377, 24: 342, 17: 305) are capped at CAP = 250 units of
                           forward travel per motion (ground track scaled about the start, as the Spellswords); the elf's hair
                           (Ponytail1/11/12/2) holds its stand pose. Motions 0-25 and every original bone byte unchanged.
                           Written to OUTDIR/../base: arein_male.py appends the 12 cape bones, simulates them for every
                           motion and writes the installed one to OUTDIR (assets/highknight/units).
  C_ELF_HIGHKNIGHT.K2A     the male elf's action file (C_DARK_ELF_MALE.K2A) with Gerald's AI moves (C_GERALD.K2A): stand /
                           stance / walk / run / steps (0x00-0x08), sprint back 0x0B, the attacks 0x0D (5 combos: 16; 27 -> 21
                           -> 22; 27 -> 24; 16 -> 17; 17) - also as 0x0C (the in-reach attack a soldier asks for) -, taunt 0x0E,
                           blocks 0x11-0x13, flinch 0x14; deaths / knock-downs / burn / getting up the male elf's. Hits: reach
                           x SC, damage s2 -> 1 (2 for his heaviest blows: hero blows 2-10 become soldier blows), knock into the
                           air (type 1) -> 0; unit events / trails / rumble / camera dropped; his sound bank 7 -> the elves'
                           shared cues (swings 21/22/23/27 -> 54/55, hurt 24 -> 51, block 82 -> 57, others dropped). Equipment:
                           slot 0 = the Arein greatsword (mesh HK_SWORD) on Bip01 R Hand (18); the troop's sword item (type 51,
                           Gerald's sword) gives the mesh in battle (mauler.c eqr_fix: his blades -> the hand copies 375-378,
                           highknight_sword.py).
  K2UnitJob.txt            the Dwarves' (installed one: assets/dwarfmauler) + row 74 = body 33 + C_ELF_HIGHKNIGHT.K2A (count 75).

  highknight_gen.py DATA1_DAT UNITS_DIR OUTDIR K2UNITJOB_IN   (OUTDIR: assets/highknight/units)
"""
import sys, os, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); sys.path.insert(0, HERE)
import pack, saf
from orc_archer_gen import saf_raw, track, read_k2a, write_k2a, motions_of, local
from mauler_gen import add_rows

CAP = 250.0
MOTS = [0, 1, 2, 3, 4, 5, 6, 7, 11, 12, 13, 16, 17, 21, 22, 24, 27]   # Gerald motions used by the slots below
ME0 = 26                               # first new male-elf motion
GER_SLOTS = [0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x0B, 0x0D, 0x0E, 0x11, 0x12, 0x13, 0x14]
AS_0C = 0x0D
R_HAND = 18                            # Bip01 R Hand in C_DARK_ELF_MALE.SAF
HK_SWORD = 374                         # WeaponList: the Arein greatsword (highknight_sword.py)
GR_SWORD = 375                         # WeaponList: Gerald's sword re-seated on the hand (his BoxBone20 offset baked in)
EQ = [(HK_SWORD << 16) | (8 << 12) | R_HAND]
DROP = {0x09, 0x0C, 0x12, 0x13, 0x1C, 0x1E, 0x20, 0x21, 0x22}
SND = {21: 54, 22: 55, 23: 54, 27: 55, 24: 51, 82: 57}   # others dropped
JOB_ROW = 74
def stand_root(Bn): return local(Bn['Bip01'], 0, 0)[0]

def build_saf(me_d, ge_d):
    na, nb, raw = saf_raw(me_d)
    _, M = saf.read_saf(me_d); frG, G = saf.read_saf(ge_d); Gn = {b['name']: b for b in G}; Mn = {b['name']: b for b in M}
    assert na == ME0 and [r[0] for r in raw] == [b['name'] for b in M]
    g0 = stand_root(Gn); m0 = stand_root(Mn); sc = m0[1] / g0[1]
    new = []
    for m in MOTS:
        out = {}
        p = np.array([local(Gn['Bip01'], m, f)[0] for f in range(frG[m])])
        p = (p - g0) * sc + m0
        d = p[-1, [0, 2]] - p[0, [0, 2]]; dist = float(np.hypot(*d))
        if dist > CAP:
            k = CAP / dist; p[:, 0] = p[0, 0] + (p[:, 0] - p[0, 0]) * k; p[:, 2] = p[0, 2] + (p[:, 2] - p[0, 2]) * k
        for b in M:
            n = b['name']; rk = []; prev = None
            for f in range(frG[m]):
                q = local(Gn[n], m, f)[1] if (n in Gn and 'Ponytail' not in n) else local(b, 0, 0)[1]
                q = q / np.linalg.norm(q)
                if prev is not None and np.dot(prev, q) < 0: q = -q
                rk.append((f, q)); prev = q
            out[n] = track([(f, v) for f, v in enumerate(p)] if n == 'Bip01' else [], rk)
        new.append(out)
    frames = list(struct.unpack_from('<%dI' % na, me_d, 0x34)) + [frG[m] for m in MOTS]
    out = bytearray(me_d[:0x20]) + struct.pack('<III', 12, na + len(MOTS), nb) + me_d[0x2C:0x34]
    out += struct.pack('<%dI' % len(frames), *frames)
    for name, hdr, tr in raw: out += hdr + b''.join(tr) + b''.join(nm[name] for nm in new)
    return bytes(out), M, G, sc

def bone_map(G, M):
    mn = {b['name']: i for i, b in enumerate(M)}; gb = {b['name']: b for b in G}; m = {}
    for i, b in enumerate(G):
        n = b['name']
        while not (n in mn and n.startswith('Bip01')): n = gb[n]['parent']
        m[i] = mn[n]
    return m

def conv_event(e, bone, sc):
    e = bytearray(e); op = e[3]
    P = list(struct.unpack_from('<4i', e, 4)); S = list(struct.unpack_from('<8h', e, 4))
    if op in DROP: return None
    if op == 0x00:
        P[0] = ME0 + MOTS.index(P[0]); struct.pack_into('<4i', e, 4, *P)
    elif op == 0x01:
        if P[0] not in SND: return None
        P[0] = SND[P[0]]; struct.pack_into('<4i', e, 4, *P)
    elif op == 0x03:
        for i in (3, 4, 5): S[i] = int(round(S[i] * sc))
        S[2] = 2 if S[2] >= 10 else 1
        if S[0] == 1: S[0] = 0
        struct.pack_into('<8h', e, 4, *S)
    elif op == 0x02:
        for i in (2, 3, 4): S[i] = int(round(S[i] * sc))
        struct.pack_into('<8h', e, 4, *S)
    elif op in (0x0A, 0x0B) and P[1] >= 0:
        P[1] = bone[P[1]]; struct.pack_into('<4i', e, 4, *P)
    elif op in (0x14, 0x15):
        P[0] = bone[P[0]]; struct.pack_into('<4i', e, 4, *P)
    elif op == 0x16 and S[2] > 0:
        S[3] = bone[S[3]]; struct.pack_into('<8h', e, 4, *S)
    elif op in (0x08, 0x1D, 0x19, 0x1A, 0x0F, 0x10):
        raise ValueError('unexpected opcode %02X in a Gerald slot' % op)
    return e

def conv_variant(ln, ev, bone, sc):
    out = []
    for i, e in enumerate(ev):
        op = e[3]; prev = ev[i - 1][3] if i else None
        if op == 0x02 and prev in (0x14, 0x16, 0x17) and out and out[-1][3] != prev: continue   # its owner was dropped
        c = conv_event(e, bone, sc)
        if c is not None: out.append(c)
    return [ln, out]

def build_k2a(km, ge, bone, sc):
    k = dict(ver=km['ver'], snd=list(km['snd']), mesh=list(km['mesh']), eq=list(EQ), slots=[])
    for s in range(60):
        src = AS_0C if s == 0x0C else s
        if src in GER_SLOTS and ge['slots'][src]:
            k['slots'].append([conv_variant(ln, ev, bone, sc) for ln, ev in ge['slots'][src]])
        else:
            k['slots'].append([[ln, [bytearray(e) for e in ev]] for ln, ev in (km['slots'][s] or [])])
    return k

def main(data1, units, outdir, uj_in):
    P = pack.Pack(data1)
    me_d = P.read('C_DARK_ELF_MALE.SAF'); ge_d = P.read('C_GERALD.SAF')
    new_saf, M, G, sc = build_saf(me_d, ge_d)
    fr2, M2 = saf.read_saf(new_saf); assert len(fr2) == ME0 + len(MOTS) and new_saf[:0x20] == me_d[:0x20]
    bone = bone_map(G, M)
    km = read_k2a(open(os.path.join(units, 'C_DARK_ELF_MALE.K2A'), 'rb').read())
    ge = read_k2a(open(os.path.join(units, 'C_GERALD.K2A'), 'rb').read())
    k = build_k2a(km, ge, bone, sc); kb = write_k2a(k)
    assert read_k2a(kb)['eq'] == EQ and max(motions_of(k)) < len(fr2)
    os.makedirs(outdir, exist_ok=True)
    os.makedirs(os.path.join(outdir, '..', 'base'), exist_ok=True)   # the base SAF: arein_male.py adds the cape bones -> OUTDIR
    open(os.path.join(outdir, '..', 'base', 'C_DARK_ELF_MALE.SAF'), 'wb').write(new_saf)
    open(os.path.join(outdir, 'C_ELF_HIGHKNIGHT.K2A'), 'wb').write(kb)
    uj = open(uj_in, 'rb').read().decode('latin1')
    open(os.path.join(outdir, 'K2UnitJob.txt'), 'wb').write(add_rows(uj, ['%d\t33\tC_ELF_HIGHKNIGHT.K2A' % JOB_ROW]).encode('latin1'))
    print('C_DARK_ELF_MALE.SAF %d bytes (game %d, motions %d, SC %.3f), C_ELF_HIGHKNIGHT.K2A %d bytes, motions %s' %
          (len(new_saf), len(me_d), len(fr2), sc, len(kb), sorted(motions_of(k))))

if __name__ == '__main__':
    main(*sys.argv[1:5])
