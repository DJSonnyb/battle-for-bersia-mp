#!/usr/bin/env python3
"""Test 55 (USER 2026-12-15 15:12): "is it possible to add ruperts hammers/mauler axes to the dwarf custom job we have already? So
as an alternative to their current one handed options if you pick those weapons it loads ruperts moveset? The stats can stay as
they are ... adapting Ruperts moveset to work on a smaller model frame and only when those specific weapons are equipped."

Dwarf troops (job 56, soldier character 53 = K2UnitJob 54 C_DWARF.K2A, body 34) whose weapon item is one of the eight below are
built as character 73 "Dwarf" (eq.c nchars; mauler.c dm_fix switches the STG troop record +0x194 53 <-> 73 by the items when the
battle preloads, so preload and troop builder agree) = K2UnitJob 72 = body 34 + C_DWARF_MAULER.K2A:

  C_DWARF.SAF          the game's 17 motions + Rupert's 14 used by the Heavy Maulers (mauler_gen MOTS) as 17-30, retargeted onto
                       the dwarf: every Biped bone the two share (CORE: root, pelvis, spine, neck, head, arms, legs) takes Rupert's
                       local rotation per frame (both are 3ds Max Bipeds - same names and axes, as for the Maulers on the human);
                       the dwarf's own extra bones (ponytails = beard / hair, BoxBone01-05) keep the dwarf's stand pose (motion 7
                       frame 0); root position = Rupert's x SC (dwarf / Rupert pelvis height in their stand poses, ~0.58),
                       including the forward travel of his lunges. Motions 0-16 and every byte of the bone records unchanged.
  C_DWARF_MAULER.K2A   the dwarf's action file (C_DWARF.K2A) with Rupert's AI moves in the Maulers' slots (mauler_gen RUP_SLOTS:
                       stand / combat / walk / run / steps, sprint back, the attacks 0x0D (also 0x0C), special smash 0x10, taunt,
                       blocks, flinches, death 0x1A); the dwarf's own reactions / deaths / abilities kept (0x0E victory cheer = War Cry, 0x0F 0x15 0x18 0x1F
                       0x20 0x24 0x25). Rupert's events converted as for the Maulers (mauler_gen conv_variant: motions
                       renumbered, bones mapped by name, hero-only events dropped), but: Rupert's UNIT_EVENTs are KEPT - the
                       dwarf's unit class K2Dwarf is an officer class like K2Rupert (factory case 53; codex k2a section 5: both
                       handle them in K2OfficerUnit::vfunction82 - 0 next blow of the combo / end it, 3 leap at the target, 4
                       snap), so his combo counting and the special smash's leap work as for him; MELEE_HIT / EFFECT distances x REACH
                       (body and hammer scale averaged), and his sounds -> the dwarf's own cues (swing 55 / 92 -> 55, hurt 53 ->
                       51, block 57 -> 56, his voice dropped; the dwarf file has no sound bank, its cues are the common ones).
                       Equipment: slot 0 = the dwarf war hammer (360) on the LEFT hand (bone 24), as Rupert holds it; the
                       dwarf's second axe dropped.
  E_DW_MAULER*.SMFX    dwarf-sized copies of the Maulers' weapons (assets/mauler/units, already turned into Rupert's grip frame)
                       x DW = 0.70 / mauler_gen.SC - 70 % of Rupert's own size (the Maulers' are 86 %), a dwarf's big weapon:
                       360-364 Rupert's five hammers, 365 the two-handed axe, 366 / 367 the long dwarf axes.
  WeaponList.txt       the Sergeants' + 360-367, Thane 372 / 373.        K2UnitJob.txt   the Sergeants' + row 72 = body 34 + C_DWARF_MAULER.K2A.

  dwarf_mauler_gen.py DATA1_DAT UNITS_DIR MAULER_DIR SERGEANT_DIR OUTDIR
"""
import sys, os, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'looks')); sys.path.insert(0, HERE)
import pack, saf, smfw
from orc_archer_gen import saf_raw, track, read_k2a, write_k2a, motions_of, local
import mauler_gen as mg

DW0 = 17                                  # first new dwarf motion
CORE = {'Bip01', 'Bip01 Pelvis', 'Bip01 Spine', 'Bip01 Spine1', 'Bip01 Spine2', 'Bip01 Neck', 'Bip01 Head',
        'Bip01 L Clavicle', 'Bip01 L UpperArm', 'Bip01 L Forearm', 'Bip01 L Hand', 'Bip01 R Clavicle', 'Bip01 R UpperArm',
        'Bip01 R Forearm', 'Bip01 R Hand', 'Bip01 L Thigh', 'Bip01 L Calf', 'Bip01 L Foot', 'Bip01 R Thigh', 'Bip01 R Calf',
        'Bip01 R Foot'}
DW_STAND = 7                              # C_DWARF.K2A slot 0x00 plays motion 7
RUP_STAND = 0                             # C_RUPERT.K2A slot 0x00 plays motion 0
DW = 0.70 / mg.SC                         # dwarf weapon copies = 70 % of Rupert's size
# WeaponList ids moved +36 (2026-12-16): 314-337 were the game's K2CorpseList mesh slots 314-348
WEAPONS = [(303, 360, 'E_HS_MAULER', 'E_DW_MAULER'), (304, 361, 'E_HS_MAULER02', 'E_DW_MAULER02'),
           (305, 362, 'E_HS_MAULER04', 'E_DW_MAULER04'), (306, 363, 'E_HS_MAULER03', 'E_DW_MAULER03'),
           (307, 364, 'E_HS_MAULER05', 'E_DW_MAULER05'), (311, 365, 'E_HS_MAULER_AX', 'E_DW_MAULER_AX'),
           (312, 366, 'E_HS_MAULER_DX', 'E_DW_MAULER_DX'), (313, 367, 'E_HS_MAULER_DX2', 'E_DW_MAULER_DX2')]
L_HAND = 24                               # Bip01 L Hand in C_DWARF.SAF
EQ = [(360 << 16) | (8 << 12) | L_HAND]
SND = {55: 55, 92: 55, 53: 51, 57: 56, 226: None, 227: None}
DW_SLOTS_KEEP = {0x0E, 0x0F, 0x15, 0x18, 0x1F, 0x20, 0x24, 0x25}   # Test 58: + 0x0E = the dwarf victory cheer (C_DWARF motion 8), the War Cry pose (USER 2026-12-17 10:55)
JOB_ROW = 72

def pelvis(H, m): return saf.pose(H, m, 0)['Bip01 Pelvis'][3, 1]

# Thane (USER 2026-12-16 12:55: "a brand new hero ... using ruperts moveset ... Ruperts full player moveset and overall stats"): every
# other motion C_RUPERT.K2A plays is appended after the Maulers' 14 (31..), so the 17-30 of C_DWARF_MAULER.K2A keep their numbers;
# C_THANE.K2A = ALL of C_RUPERT.K2A's slots converted (THANE_*), K2UnitJob row 73 = body 34 + C_THANE.K2A
RUP_ALL = [0, 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34]
EXTRA = [m for m in RUP_ALL if m not in mg.MOTS]
def dw_motion(m): return DW0 + mg.MOTS.index(m) if m in mg.MOTS else DW0 + len(mg.MOTS) + EXTRA.index(m)
THANE_ROW = 73
THANE_EQ = [0xFFFFFFFF, (372 << 16) | (8 << 12) | L_HAND]   # as Rupert's: slot 1 = the hammer on the left hand - Thane's War Hammer (USER 15:19; thane_hammer_gen.py)
THANE_SND = {226: None, 227: None}                           # his voice cues dropped (USER: "Voice lines would have to use iddys")
# Test 58 (USER 2026-12-17 11:05, Iddy's video: "Thanes hammer is clipping through him"): Rupert's arms carry the hammer across his hips
# a slim human's distance in front of the body; the dwarf's armour (Thane's lamellar skirt, the Battle Harness) is much deeper, so the
# haft went through the skirt / belly in the stand, combat stance and walks. Both upper arms are swung FORWARD by ARM_FWD[0] degrees
# about the chest's left-right axis (the line between the shoulders) and OUT by ARM_FWD[1] (about the chest's forward axis, mirrored),
# every frame of every converted motion: the hands - and the two-handed grip on the haft - move forward together; the forearms and
# hands keep Rupert's local rotations. (0, 0) = the old file byte for byte. Chosen by measurement (/tmp-style harness: Thane in C_HL_DH2
# with E_DW_THANE posed per frame, hammer surface samples inside the body's skinned surface): forward 0..20 x out 0..14 tried; out 10
# alone was best - hammer inside the body over all 34 Thane / hammer-Dwarf motions 8.0 % -> 3.8 % of its surface (stand 9.9 -> 4.1,
# combat stance 8.3 -> 3.5, walk 10.4 -> 5.4; the rest is mostly the grip inside his own fists).
# The OUT swing (0, 10) was REVERTED (USER 2026-12-17 11:28: "thanes hands are no longer gripping the hammer correctly"): each arm
# turned about its own forward axis, so the two hands moved apart and the right hand left the haft. Now (USER 12:11 "Looks so much
# better", after a before / after of both hands on the grip): FORWARD 14 deg only - both upper arms turn about the SAME line, the
# one through both shoulders, so the arms, hands and the haft move as one rigid piece and the grip is exactly Rupert's. Measured by
# real crossings (hammer edges through the body / armour triangles, hands not counted) over 12 Thane motions: 3914 -> 2464 (stand
# 128 -> 20). Do not use the out swing.
ARM_FWD = tuple(float(x) for x in os.environ.get('DM_ARM_FWD', '14,0').split(','))
def _qm(q): return saf.qmat(q)                     # row-vector rotation (v_world = v_local @ M)
def _mq(M):
    C = M.T; t = np.trace(C)                       # standard (column) matrix -> quaternion x, y, z, w
    if t > 0:
        s_ = np.sqrt(t + 1) * 2; return np.array([(C[2, 1] - C[1, 2]) / s_, (C[0, 2] - C[2, 0]) / s_, (C[1, 0] - C[0, 1]) / s_, s_ / 4])
    i = int(np.argmax([C[0, 0], C[1, 1], C[2, 2]])); j, k = (i + 1) % 3, (i + 2) % 3
    s_ = np.sqrt(1 + C[i, i] - C[j, j] - C[k, k]) * 2; q = np.zeros(4)
    q[i] = s_ / 4; q[j] = (C[j, i] + C[i, j]) / s_; q[k] = (C[k, i] + C[i, k]) / s_; q[3] = (C[k, j] - C[j, k]) / s_
    return q
def _rot(a, deg):                                  # row-vector rotation about unit axis a
    a = a / np.linalg.norm(a); c, s_ = np.cos(np.radians(deg)), np.sin(np.radians(deg)); x, y, z = a
    C = np.array([[c + x*x*(1-c), x*y*(1-c) - z*s_, x*z*(1-c) + y*s_], [y*x*(1-c) + z*s_, c + y*y*(1-c), y*z*(1-c) - x*s_],
                  [z*x*(1-c) - y*s_, z*y*(1-c) + x*s_, c + z*z*(1-c)]])
    return C.T
def arms_forward(D, RK, PK, nf):
    par = {b['name']: b['parent'] for b in D}; rest = {b['name']: b['t'] for b in D}
    for fi in range(nf):
        W = {}
        for b in D:                                # world matrices of this frame (parents first)
            n = b['name']; L = np.eye(4); L[:3, :3] = _qm(RK[n][fi][1])
            L[3, :3] = PK[n][fi][1] if PK[n] else rest[n]
            W[n] = L @ W[par[n]] if par[n] in W else L
        pl, pr = W['Bip01 L UpperArm'][3, :3], W['Bip01 R UpperArm'][3, :3]
        lat = pl - pr; lat /= np.linalg.norm(lat)                               # towards his left
        up = W['Bip01 Neck'][3, :3] - W['Bip01 Pelvis'][3, :3]; up -= lat * (lat @ up); up /= np.linalg.norm(up)
        fwd = np.cross(up, lat)                                                 # sign checked below (forward = away from the back)
        for side, sg in (('L', 1), ('R', -1)):
            n = 'Bip01 %s UpperArm' % side; P = W[par[n]][:3, :3]
            Rw = _rot(lat, ARM_FWD[0] * FWD_SIGN) @ _rot(fwd, sg * ARM_FWD[1] * OUT_SIGN)
            Lq = _qm(RK[n][fi][1]) @ P @ Rw @ P.T
            q = _mq(Lq); RK[n][fi][1] = q / np.linalg.norm(q)
FWD_SIGN = float(os.environ.get('DM_FWD_SIGN', '1')); OUT_SIGN = float(os.environ.get('DM_OUT_SIGN', '1'))
# ---- Test 61e (USER 2026-12-19 07:21-07:22, Beedle / Iddy: "Thane gets stunlocked very easily ... the tiniest of changes ... without
# shifting the balance"; "his wind ups could be a bit quicker"; the charged Y slam "would look nicer if he jumped when you let go of Y
# then landed with the smash"). All in C_THANE.K2A's own events (SET_SPEED 0x0E, playback % - the dwarf troops' file and the shared
# motions are untouched) + one new Thane-only motion. THANE_TUNE=0 -> the Test 60 files.
THANE_TUNE = os.environ.get('THANE_TUNE', '1') != '0'   # USER 07:38 "apply all"
TH_STUN = {0x16: 135, 0x0B: 135,      # knocked down: 10 frames, then CHAIN to 0x0B 'stunned' (40 f): 1.67 s -> 1.23 s
           0x18: 135,                  # knocked into the air: 75 frames 2.5 s -> 1.85 s
           0x14: 130, 0x15: 130, 0x17: 130}   # USER 07:38: flinch / stagger / burn (the hit-stun every new hit restarts): 16 frames 0.53 s -> 0.41 s
TH_WIND = 120                          # attacks: start -> first blow 20 % faster, then 100 % (recoveries and combos' timing unchanged)
TH_WIND_SLOTS = (0x24, 0x25, 0x26, 0x27, 0x28, 0x2B, 0x2C, 0x2D, 0x2F)   # his combo blows with no speed change before their first hit
TH_JUMP_FROM = 42                      # the finisher motion 0x27 / 0x31 play (Thane-only); the copy is appended after it
TH_JUMP_F0, TH_JUMP_F1, TH_JUMP_H = 8, 24, float(os.environ.get('THANE_JUMP_H', '150'))   # Y released at 8, lands 24: arc peak H units
def jump_lift(f):
    if f <= TH_JUMP_F0 or f >= TH_JUMP_F1: return 0.0
    t = (f - TH_JUMP_F0) / (TH_JUMP_F1 - TH_JUMP_F0); return TH_JUMP_H * 4 * t * (1 - t)
def _fr(e): return struct.unpack_from('<H', e, 0)[0]
def _lanes(evs):
    lane = {}
    for e in evs:
        f = _fr(e); e[2] = lane.get(f, 0); lane[f] = e[2] + 1
    return evs
def _speed(frame, pct):
    e = bytearray(20); struct.pack_into('<HBB4i', e, 0, frame, 0, 0x0E, pct, -1, -1, -1); return e
def _first(evs, sp, upto):
    """the events before frame `upto`, with the speed event right after the frame-0 PLAY_MOTION (as Rupert's own 0x2A / 0x30)"""
    pre = [e for e in evs if _fr(e) < upto]; i = 1 if pre and pre[0][3] == 0x00 and _fr(pre[0]) == 0 else 0
    return pre[:i] + [sp] + pre[i:]
def thane_tune(kt, jump_motion):
    for s, pct in TH_STUN.items():
        for v in kt['slots'][s]:
            ln, evs = v
            ch = [_fr(e) for e in evs if e[3] == 0x08]; end = min(ch) if ch else ln - 1
            out = _first(evs, _speed(0, pct), end) + [_speed(end, 100)] + [e for e in evs if _fr(e) >= end]
            v[1] = _lanes(out)
    for s in TH_WIND_SLOTS:
        for v in kt['slots'][s]:
            ln, evs = v
            hits = [_fr(e) for e in evs if e[3] == 0x03]
            if not hits or any(e[3] == 0x0E and _fr(e) <= min(hits) for e in evs): continue
            h = min(hits)
            out = _first(evs, _speed(0, TH_WIND), h) + [_speed(h, 100)] + [e for e in evs if _fr(e) >= h]
            v[1] = _lanes(out)
    for v in kt['slots'][TH_Y]:   # the Y slam plays the jump copy
        for e in v[1]:
            if e[3] == 0x00 and struct.unpack_from('<i', e, 4)[0] == TH_JUMP_FROM: struct.pack_into('<i', e, 4, jump_motion)
    return kt

def build_saf(dw_d, rup_d):
    na, nb, raw = saf_raw(dw_d)
    _, D = saf.read_saf(dw_d); frR, R = saf.read_saf(rup_d); Rn = {b['name']: b for b in R}; Dn = {b['name']: b for b in D}
    assert na == DW0 and [r[0] for r in raw] == [b['name'] for b in D]
    sc = pelvis(D, DW_STAND) / pelvis(R, RUP_STAND)
    new = []
    def conv(m, lift=None):
        out = {}; RK = {}; PK = {}
        for b in D:
            n = b['name']; rk = []
            for f in range(frR[m]):
                q = local(Rn[n], m, f)[1] if n in CORE else local(Dn[n], DW_STAND, 0)[1]
                rk.append([f, q / np.linalg.norm(q)])
            RK[n] = rk
            PK[n] = [(f, local(Rn[n], m, f)[0] * sc) for f in range(frR[m])] if n == 'Bip01' else []
        if lift:   # Test 61e: Thane's Y jump - the root raised by lift(f) (SAF y = up; height is look only, the unit moves on x / z)
            PK['Bip01'] = [(f, p + np.array([0.0, lift(f), 0.0])) for f, p in PK['Bip01']]
        if ARM_FWD[0] or ARM_FWD[1]: arms_forward(D, RK, PK, frR[m])
        for b in D:
            n = b['name']; rk = []; prev = None
            for f, q in RK[n]:
                if prev is not None and np.dot(prev, q) < 0: q = -q
                rk.append((f, q)); prev = q
            out[n] = track(PK[n], rk)
        return out
    srcs = mg.MOTS + EXTRA
    for m in srcs: new.append(conv(m))
    ext = []
    if THANE_TUNE:   # Test 61e: + Thane's Y-slam jump, a copy of his finisher (dwarf motion TH_JUMP_FROM) with a real leap
        mr = srcs[TH_JUMP_FROM - DW0]; new.append(conv(mr, jump_lift)); ext.append(frR[mr])
    frames = list(struct.unpack_from('<%dI' % na, dw_d, 0x34)) + [frR[m] for m in srcs] + ext
    out = bytearray(dw_d[:0x20]) + struct.pack('<III', 12, na + len(srcs) + len(ext), nb) + dw_d[0x2C:0x34]
    out += struct.pack('<%dI' % len(frames), *frames)
    for name, hdr, tr in raw: out += hdr + b''.join(tr) + b''.join(nm[name] for nm in new)
    return bytes(out), D, R, sc

def build_k2a(kd, rp, bone, reach):
    """mauler_gen's conversion with the dwarf's numbers (its module constants set for the call, then put back)"""
    keep = (mg.HU0, mg.SC, mg.SND, mg.DROP)
    mg.HU0, mg.SC, mg.SND, mg.DROP = DW0, reach, SND, mg.DROP - {0x09}
    try:
        k = dict(ver=kd['ver'], snd=list(kd['snd']), mesh=list(kd['mesh']), eq=list(EQ), slots=[])
        for s in range(60):
            src = mg.AS_0C if s == 0x0C else s
            if src in mg.RUP_SLOTS and rp['slots'][src] and s not in DW_SLOTS_KEEP:
                k['slots'].append([mg.conv_variant(ln, ev, bone) for ln, ev in rp['slots'][src]])
            else:
                k['slots'].append([[ln, [bytearray(e) for e in ev]] for ln, ev in (kd['slots'][s] or [])])
    finally:
        mg.HU0, mg.SC, mg.SND, mg.DROP = keep
    return k

def thane_event(e, bone, reach):
    """one C_RUPERT.K2A event for C_THANE.K2A: motions to the dwarf SAF, bones by name, hit / effect distances x reach, his voice
    dropped; everything else (his hero events, chains, combos) as it is - Thane IS Rupert's class"""
    e = bytearray(e); op = struct.unpack_from('<b', e, 3)[0]
    P = list(struct.unpack_from('<4i', e, 4)); S = list(struct.unpack_from('<8h', e, 4))
    if op == 0x00: P[0] = dw_motion(P[0]); struct.pack_into('<4i', e, 4, *P)
    elif op == 0x01:
        if THANE_SND.get(P[0], P[0]) is None: return None
    elif op == 0x03:
        for i in (3, 4, 5): S[i] = int(round(S[i] * reach))
        struct.pack_into('<8h', e, 4, *S)
    elif op == 0x02:
        for i in (2, 3, 4): S[i] = int(round(S[i] * reach))
        struct.pack_into('<8h', e, 4, *S)
    elif op in (0x0A, 0x0B) and P[1] >= 0: P[1] = bone[P[1]]; struct.pack_into('<4i', e, 4, *P)
    elif op in (0x19, 0x1A):
        P[1] = bone[P[1]] if P[1] >= 0 else P[1]; struct.pack_into('<4i', e, 4, *P)
    elif op in (0x14, 0x15): P[0] = bone[P[0]]; struct.pack_into('<4i', e, 4, *P)
    elif op == 0x16 and S[2] > 0: S[3] = bone[S[3]]; struct.pack_into('<8h', e, 4, *S)
    return e
def build_thane_k2a(rp, bone, reach):
    k = dict(ver=rp['ver'], snd=list(rp['snd']), mesh=list(rp['mesh']), eq=list(THANE_EQ), slots=[])
    for s in range(60):
        k['slots'].append([[ln, [c for c in (thane_event(e, bone, reach) for e in ev) if c is not None]] for ln, ev in (rp['slots'][s] or [])])
    return k
# ---- Thane's Y (USER 2026-12-16 14:52): a CHARGED jump smash = his combo finisher 0x27 (Rupert motion 24, the leap at frames 9-23,
# landing 24) in action 0x31 (Rupert's Y slot, 50 SP), with a charge loop in the crouch and a splash scaled by the charge
# (net/thane.c th_onmsg / th_uev; event codes 0x40 / 0x41 are Thane's own)
TH_Y, TH_FROM = 0x31, 0x27
TH_GLOW = 102                     # KUF2_PTL_BOOST_HOLY on the hammer hand while charging
def ev(frame, op, ints=None, shorts=None):
    e = bytearray(20); struct.pack_into('<HBB', e, 0, frame, 0, op)
    if shorts is not None: struct.pack_into('<8h', e, 4, *shorts)
    else: struct.pack_into('<4i', e, 4, *((list(ints or []) + [-1] * 4)[:4]))
    return e
def efx(frame, pid, scale, x, y, z): return ev(frame, 0x02, shorts=[pid, scale, x, y, z, 0, 0, 0])
def thane_y(fin):
    """C_THANE.K2A action 0x31 from its converted action 0x27 (`fin`: the one variant's events)"""
    keep = [bytearray(e) for e in fin if e[3] not in (0x03,)]         # every event of the finisher but its blows (copies)
    new = [ev(1, 0x09, [0x40, 0, 0]),                                  # charge reset
           ev(5, 0x0C, [0, 500, 4]),                                   # rumble while charging (each loop)
           ev(5, 0x17, shorts=[0, 0, 0, 0, 0, 0, 0, 0]), efx(5, 1, 70, 0, 0, 25),   # a puff of dust at his feet (each loop)
           ev(5, 0x14, [L_HAND, 0, 0, 0]), efx(5, TH_GLOW, 100, 0, 0, 0),           # glow on the hammer hand (not doubled)
           ev(7, 0x05, [5, 1, 1]),                                     # conditional loop back to 5 (message 0x43: Y held)
           ev(8, 0x15, [L_HAND]),                                      # released: glow off
           ev(9, 0x09, [11, 1, 0]),                                    # untouchable in the leap ...
           ev(8, 0x03, shorts=[3, 0, 1, 30, 0, 35, 50, 0]),            # the take-off shove (Rupert's, at dwarf reach)
           ev(24, 0x03, shorts=[11, 0, 12, 70, 0, 60, 0, 0]),          # landing: centre blow (knocked flat / up)
           ev(24, 0x03, shorts=[1, 0, 10, 40, 0, 110, 0, 0]),          # the splash (type 1 = knocked into the air), radius 110 -> 300
           ev(24, 0x09, [0x41, 0, 0]),                                 # impact effects sized by the charge
           ev(24, 0x1C, [-3276800, 131072, 2, -1]),                    # camera shake (Rupert's Y slam's)
           ev(24, 0x09, [5, 3, 100]),                                  # vibration
           ev(28, 0x09, [11, 0, 0])]                                   # ... until he has landed
    # the ATTACH_EFFECT flags: s4 = 1 (no second glow while one is on), s6 = lifetime 8
    att = [e for e in new if e[3] == 0x14][0]; S = list(struct.unpack_from('<8h', att, 4)); S[4] = 1; S[6] = 8; struct.pack_into('<8h', att, 4, *S)
    # keep each data record (EFFECT) right after its owner: stable sort by frame
    out = []
    for e in sorted(enumerate(keep + new), key=lambda t: (struct.unpack_from('<H', t[1], 0)[0], 0 if t[1][3] == 0x05 else 1, t[0])):
        out.append(e[1])
    lane = {}
    for e in out:
        f = struct.unpack_from('<H', e, 0)[0]; e[2] = lane.get(f, 0); lane[f] = e[2] + 1
    return out
def thane_y_apply(kt):
    fin = kt['slots'][TH_FROM]; assert len(fin) == 1
    ln, evs = fin[0]
    kt['slots'][TH_Y] = [[ln, thane_y(evs)]]
    return kt

# ---- Test 60 (USER 2026-12-18 08:13, Iddy: "a bit high on the head of the weapon"; the Slayers' axe through their wrists): the
# Maulers' weapons are in RUPERT's grip frame, scaled about his hand bone - on the dwarf's bigger fists the haft ran across the top of
# the fists / through the wrists. Each weapon is now moved rigidly (in the left hand's space) so its haft runs through the hole of
# BOTH fists: GRIP_L / GRIP_R = the fist holes (where the dwarf's own axes E_HL_D_L / _R pass, Bip01 L / R Hand space), GRIP_DIR =
# the line from the left hole that passes closest to the right hole over Rupert's converted motions 17-30 (median 2.7 units off);
# the haft's own line is measured from its cylinder's end rings (the head pulled a whole-mesh fit 3-4 deg off: hammers 1, 4, 5 -
# USER 08:42 "the first hammer ... the right hand is not gripping the haft"); GRIP_SLIDE: the hands 8 units further from the head
# (USER 08:42: "B generally looks good"). Body crossings over 64 frames e.g. Battle Harness + hammer 1534 -> 434, Slayer + long axe
# 652 -> 198. Thane's hammer (thane_hammer_gen) is not touched.
GRIP_L = np.array([13.87, -1.14, 0.44]); GRIP_R = np.array([13.59, 1.31, -0.09])
GRIP_DIR = np.array([-0.05284, 0.99849, 0.01527]); GRIP_SLIDE = -8.0
def _line_dist(p, c, a): d = p - c; return np.linalg.norm(d - np.outer(d @ a, a), axis=1)
def haft_rings(V, spread=8.0, minn=4):
    C = []
    for y0 in np.unique(np.round(V[:, 1])):
        m = np.abs(V[:, 1] - y0) < 0.6
        if m.sum() >= minn and np.ptp(V[m][:, 0]) < spread and np.ptp(V[m][:, 2]) < spread: C.append(V[m].mean(0))
    C = np.array(C); best = None
    for i in range(len(C)):
        for j in range(i + 1, len(C)):
            a = C[j] - C[i]; L = np.linalg.norm(a)
            if L < 40: continue
            a = a / L; k = int((_line_dist(C, C[i], a) < 1.5).sum())
            if best is None or k > best[0] or (k == best[0] and L > best[3]): best = (k, C[i], a, L)
    _, c, a, _ = best; inl = C[_line_dist(C, c, a) < 1.5]; c = inl.mean(0); a = np.linalg.svd(inl - c)[2][0]
    return c, (a if a[1] >= 0 else -a)
def _rot_a_b(a, b):
    v = np.cross(a, b); s = np.linalg.norm(v); c = a @ b
    if s < 1e-9: return np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K * ((1 - c) / s ** 2)
def grip_fix(d):
    """the scaled weapon (SMFX bytes) moved so its haft runs through both fist holes"""
    m = smfw.read(d); V = np.concatenate([o['vb'][:, :3] for o in m['objs']])
    c, a = haft_rings(V.astype(float)); h0 = c + ((GRIP_L - c) @ a) * a; Rm = _rot_a_b(a, GRIP_DIR)
    for o in m['objs']:
        vb = o['vb'].astype(float)
        vb[:, :3] = (vb[:, :3] - h0) @ Rm.T + GRIP_L + GRIP_DIR * GRIP_SLIDE
        if vb.shape[1] >= 6: vb[:, 3:6] = vb[:, 3:6] @ Rm.T
        o['vb'] = vb.astype(np.float32)
    P = np.concatenate([o['vb'][:, :3] for o in m['objs']])
    if m.get('bbox') is not None: m['bbox'] = np.r_[P.min(0), P.max(0)].astype(np.float32)
    return smfw.write(m)

def main(data1, units, maudir, sgdir, outdir):
    P = pack.Pack(data1)
    dw_d = P.read('C_DWARF.SAF'); rup_d = P.read('C_RUPERT.SAF')
    new_saf, D, R, sc = build_saf(dw_d, rup_d)
    fr2, _ = saf.read_saf(new_saf); assert len(fr2) == DW0 + len(mg.MOTS) + len(EXTRA) + (1 if THANE_TUNE else 0) and new_saf[:0x20] == dw_d[:0x20]
    reach = (sc + 0.70) / 2
    bone = mg.bone_map(R, D)
    kd = read_k2a(open(os.path.join(units, 'C_DWARF.K2A'), 'rb').read())
    rp = read_k2a(open(os.path.join(units, 'C_RUPERT.K2A'), 'rb').read())
    k = build_k2a(kd, rp, bone, reach); kb = write_k2a(k)
    assert read_k2a(kb)['eq'] == EQ and max(motions_of(k)) < len(fr2)
    kt = thane_y_apply(build_thane_k2a(rp, bone, reach))
    if THANE_TUNE: kt = thane_tune(kt, len(fr2) - 1)
    ktb = write_k2a(kt)
    assert set(motions_of(kt)) - ({len(fr2) - 1} if THANE_TUNE else set()) <= set(dw_motion(m) for m in motions_of(rp)) and max(motions_of(kt)) < len(fr2)   # (0x31 now plays 0x27's motion / its jump copy)
    assert [len(v or []) for v in read_k2a(ktb)['slots']] == [len(v or []) for v in rp['slots']]
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, 'C_DWARF.SAF'), 'wb').write(new_saf)
    open(os.path.join(outdir, 'C_DWARF_MAULER.K2A'), 'wb').write(kb)
    open(os.path.join(outdir, 'C_THANE.K2A'), 'wb').write(ktb)
    for mm, om, mf, of in WEAPONS:
        open(os.path.join(outdir, of + '.SMFX'), 'wb').write(grip_fix(mg.scale_mesh(open(os.path.join(maudir, mf + '.SMFX'), 'rb').read(), DW)))   # Test 60: grip_fix
    wl = open(os.path.join(sgdir, 'WeaponList.txt'), 'rb').read().decode('latin1')
    open(os.path.join(outdir, 'WeaponList.txt'), 'wb').write(mg.add_rows(wl, ['%d\t%s.SMF' % (om, of) for mm, om, mf, of in WEAPONS]
                                                              + ['372\tE_DW_THANE.SMF', '373\tE_DW_THANE_B.SMF']).encode('latin1'))   # Thane's War Hammer (gold / black)
    uj = open(os.path.join(sgdir, 'K2UnitJob.txt'), 'rb').read().decode('latin1')
    open(os.path.join(outdir, 'K2UnitJob.txt'), 'wb').write(mg.add_rows(uj, ['%d\t34\tC_DWARF_MAULER.K2A' % JOB_ROW, '%d\t34\tC_THANE.K2A' % THANE_ROW]).encode('latin1'))
    print('C_DWARF.SAF %d motions (SC %.3f, reach x %.3f), C_DWARF_MAULER.K2A %d bytes, motions %s' % (len(fr2), sc, reach, len(kb), sorted(motions_of(k))))

if __name__ == '__main__':
    main(*sys.argv[1:6])
