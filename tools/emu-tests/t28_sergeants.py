"""t28 - Test 55 Sergeant Spearmen (job 70, soldier character 72): shield and short-spear infantry (Iddy's request). The built
exe's real code on the game's own files (USER's SOX upload):
  sox_fopen: TroopInfo 70 = Infantry (2) + the agreed changes (melee 8, taken melee 85 / ranged 60 / frontal 40, HP 400 +20, speed
             115, 5 x 5); JobInfo col 0 row 0 of the human tree (free, no link line through it), Melee 8 + Frontal 5, tag,
             picture; AbilityByJob 70 = the Infantry's (none); WorldMap_TroopInfo 70 = spear + shield items, armour 15-17; name;
  eq.c:      character 72 class / pictures (nch_case / nch_src), looks (lk_job_body, eq_tier);
  mauler.c:  eqr_fix character 72 (spear looks -> short spears, shield looks -> big shields), sg_pct_c / sg_bonus (x1.5 against
             cavalry and large troops in the melee exchange, the x0.1 for moving cavalry undone); exe sites;
  files:     assets/sergeant/units (C_HUMAN.SAF = the Javelineers' 0-160 + the attacks 161-163 + the cleared copies,
             C_HUMAN_SERGEANT.K2A, spears, eight shields, WeaponList, K2UnitJob); the spear clears every shield (USER 15:12).
usage: t28_sergeants.py [SOX_DIR]"""
import struct, subprocess, sys, os
from emu import *
from unicorn import *
from unicorn.x86_const import *
HERE = os.path.dirname(os.path.abspath(__file__))
NM = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.run(['llvm-nm', os.path.join(HERE, '../../net/net.elf')],
      capture_output=True, text=True).stdout.splitlines() if len(l.split()) == 3}
SOX = sys.argv[1] if len(sys.argv) > 1 else os.path.join(open('/tmp/ellscripts/soxdir').read().strip(), 'SOX')
B = 0x2E000000; mu.mem_map(B, 0x400000)
HEAP = [B + 0x100000]; STUBS = B + 0x3F0000
n = bad = 0
def check(name, got, want):
    global n, bad
    n += 1
    if got != want: bad += 1; print('FAIL', name, '\n   got ', got, '\n   want', want)
def sp(): return mu.reg_read(UC_X86_REG_ESP)
def arg(i): return r32(sp() + 4 + 4 * i)
def ret(v, pop):
    ra = r32(sp()); mu.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF); mu.reg_write(UC_X86_REG_ESP, sp() + 4 + pop); mu.reg_write(UC_X86_REG_EIP, ra)
def cstr(a, k=300): return bytes(mu.mem_read(a, k)).split(b'\0')[0].decode('latin1')
files = {}; opened = {}; captured = []
GTP, WF = STUBS + 0x100, STUBS + 0x200
def hook(uc, a, size, u):
    if a == 0x920B8E:                                                     # fopen(path, mode)
        pth = cstr(arg(0))
        if pth.startswith('C:\\T\\'): ret(0x7777, 0); return
        if pth not in files: ret(0, 0); return
        h = 0x1000 + len(opened); opened[h] = [files[pth], 0]; ret(h, 0)
    elif a == 0x91E4DB:                                                   # fread(buf, 1, n, f)
        buf, k, f = arg(0), arg(2), arg(3); d, pos = opened[f]; c = d[pos:pos + k]; mu.mem_write(buf, c); opened[f][1] += len(c); ret(len(c), 0)
    elif a == 0x91D8BA: ret(0, 0)                                         # fclose
    elif a == 0x8D5E88: k = (arg(0) + 15) & ~15; p = HEAP[0]; HEAP[0] += k; ret(p, 0)
    elif a == GTP: mu.mem_write(arg(1), b'C:\\T\\\0'); ret(5, 8)           # GetTempPathA
    elif a == WF: captured.append(bytes(mu.mem_read(arg(1), arg(2)))); w32(arg(3), arg(2)); ret(1, 0x14)   # WriteFile
    elif a == STUBS: ret(1, 4)                                            # GetModuleHandleA
    elif a == STUBS + 0x10: ret(GTP if cstr(arg(1)) == 'GetTempPathA' else WF, 8)   # GetProcAddress
    elif a == STUBS + 0x20: ret(0x66, 0x1C)                               # CreateFileA
    elif a == STUBS + 0x30: ret(1, 4)                                     # CloseHandle
for x in (0x920B8E, 0x91E4DB, 0x91D8BA, 0x8D5E88, GTP, WF, STUBS, STUBS + 0x10, STUBS + 0x20, STUBS + 0x30):
    mu.hook_add(UC_HOOK_CODE, hook, begin=x, end=x)
mu.mem_write(STUBS, b'\xc3' * 0x300)
w32(0x988170, STUBS); w32(0x98829C, STUBS + 0x10); w32(0x988134, STUBS + 0x20); w32(0x988144, STUBS + 0x30)
def run(fn, args=()):
    s_ = STK + 0x80000
    for x in reversed(args): s_ -= 4; w32(s_, x & 0xFFFFFFFF)
    s_ -= 4; w32(s_, RET); mu.reg_write(UC_X86_REG_ESP, s_); mu.reg_write(UC_X86_REG_EBP, 0)
    mu.emu_start(fn, RET, count=50000000)
    return mu.reg_read(UC_X86_REG_EAX)
def table(name):
    path = 'Data\\SOX\\' + name; files[path] = open(os.path.join(SOX, *name.split('\\')), 'rb').read()
    s = HEAP[0]; HEAP[0] += 0x200; mu.mem_write(s, path.encode() + b'\0'); m = HEAP[0]; HEAP[0] += 16; mu.mem_write(m, b'rb\0')
    captured.clear(); h = run(NM['sox_fopen'], (s, m))
    check(name + ': the game opens the rewritten table', h, 0x7777)
    return captured[0] if captured else b''

def sstr(d, p): l = struct.unpack_from('<h', d, p)[0]; return d[p + 2:p + 2 + max(l, 0)].decode('latin1'), p + 2 + max(l, 0)

ROOT = os.path.join(HERE, '../..')
# ---- TroopInfo
t = table('TroopInfo.sox'); cnt = struct.unpack_from('<i', t, 4)[0]
rows = [struct.unpack_from('<37i', t, 8 + 148 * i) for i in range(cnt)]
check('TroopInfo rows 56-70', (cnt, [r[0] for r in rows[56:]]), (75, list(range(56, 75))))   # USER 2026-12-20: + Scorpion Catapult 74 (t51)   # Dwarven Cannoneers: + 73 (t49)   # Dwarf Battle Tank: + 72 (t45)   # Arein High Knights: + 71 (t37)
inf, sg = list(rows[2]), list(rows[70])
want = inf[:]; want[0] = 70
for c, v in {2: 115, 10: 8, 14: 85, 15: 60, 16: 40, 25: 400, 29: 20}.items(): want[c] = v
check('TroopInfo 70 = Infantry with the Sergeant Spearmen changes', sg, want)
check('TroopInfo 70: melee class (no Spearmen formation), melee 8 < Infantry 10 < H.Inf 11, tougher (85 / 60 / 40 taken, Infantry 100 / 80 / 100), 25 soldiers, HP 400 +20',
      (sg[1], sg[10], inf[10], rows[4][10], sg[14:17], inf[14:17], sg[27] * sg[28], sg[25], sg[29], rows[3][1]), (0, 8, 10, 11, [85, 60, 40], [100, 80, 100], 25, 400, 20, 2))
j = table('JobInfo.sox'); cnt = struct.unpack_from('<i', j, 4)[0]; p = 8; jr = {}
for i in range(cnt):
    f = struct.unpack_from('<17i', j, p); p += 68; a, p = sstr(j, p); b, p = sstr(j, p); jr[f[0]] = (f, a, b)
f, tag, pic = jr[70]
check('JobInfo 70: col 0 row 0, link SE Spearmen (USER 2026-12-18), Melee 8 + Frontal 5, tag, picture', (f[1], f[2], f[3:11], f[11:17], tag, pic),
      (0, 0, (-1, -1, -1, 3, -1, -1, -1, -1), (0, 8, 2, 5, -1, -1), '@(J_Sergeant)', 'IL_job_J_Sergeant.tga'))
hu = {k: ff for k, (ff, _, _) in jr.items() if (k < 18 and k != 15) or k in (43, 44, 45, 46, 56, 57, 65, 67, 68)}
check('human tree: nothing else on col 0 row 0', [k for k, ff in hu.items() if ff[1:3] == (0, 0)], [])
segs = []
for a, fa in hu.items():
    for b in fa[3:11]:
        if b in hu: segs.append(((fa[1], fa[2]), (hu[b][1], hu[b][2])))
def on(seg, q):
    (x1, y1), (x2, y2) = seg
    return (x2 - x1) * (q[1] - y1) == (y2 - y1) * (q[0] - x1) and min(x1, x2) <= q[0] <= max(x1, x2) and min(y1, y2) <= q[1] <= max(y1, y2) and q not in seg
check('human tree: no link line through col 0 row 0', [sg_ for sg_ in segs if on(sg_, (0, 0))], [])
ab = table('AbilityByJob.sox'); cnt = struct.unpack_from('<i', ab, 4)[0]
arw = {struct.unpack_from('<i', ab, 8 + 24 * i)[0]: struct.unpack_from('<6i', ab, 8 + 24 * i) for i in range(cnt)}
check('AbilityByJob 70 = the Infantry\'s (no ability)', (arw[70][1:], arw[2][1:]), ((-1,) * 5, (-1,) * 5))
w = table('WorldMap_TroopInfo.sox'); cnt = struct.unpack_from('<i', w, 4)[0]
wr = {struct.unpack_from('<i', w, 8 + 28 * i)[0]: struct.unpack_from('<7i', w, 8 + 28 * i) for i in range(cnt)}
check('WorldMap_TroopInfo 70: spear item 5 + shield item 1, armour 15-17 (Infantry 15-16, H.Infantry 17)', (wr[70][1:], wr[2][5:7], wr[4][5:7]), ((5, 1, -1, -1, 15, 17), (15, 16), (17, 17)))
l = table('ENG\\TroopInfo_ENG.sox'); p = 8; names = {}
while p + 6 <= len(l):
    i = struct.unpack_from('<i', l, p)[0]; s_, p2 = sstr(l, p + 4)
    if p2 > len(l): break
    names[i] = s_; p = p2
    if i == 70: break
check('TroopInfo_ENG 70', names.get(70), 'Sergeant Spearmen')
# ---- characters / looks
check('nch_case / nch_src: 72 -> the Infantry (1)', (run(NM['nch_case'], (72,)), run(NM['nch_src'], (72,))), (1, 1))
check('lk_job_body 70 -> human (0); eq_tier 70 = Infantry | H.Infantry tiers', ([(mu.reg_write(UC_X86_REG_ECX, j_), run(NM['lk_job_body']))[1] & 0xFF for j_ in (70, 2)],
      (mu.reg_write(UC_X86_REG_ECX, 70), run(NM['eq_tier']))[1]), ([0, 0], 0x8D8F | 0x135))
SL = B + 0x203000
def eqr(ch, m0, m1):
    w32(SL + 4, m0 & 0xFFFFFFFF); w32(SL + 0x10, m1 & 0xFFFFFFFF); run(NM['eqr_fix'], (ch, SL))
    sg_ = lambda v: v - (1 << 32) if v >= 1 << 31 else v
    return sg_(r32(SL + 4)), sg_(r32(SL + 0x10))
check('eqr_fix 72: spear looks 12 / 169 -> short spears 350 / 351; shield looks 10 / 172 / 173 -> big round 352 / 353, kite 354',
      [eqr(72, 12, 10), eqr(72, 169, 172), eqr(72, 12, 173), eqr(72, 350, 354)], [(350, 352), (351, 353), (350, 354), (350, 354)])
check('eqr_fix 72: anything else (an old sword 9, no item 0) -> -1 = the K2A\'s spear / kite', [eqr(72, 9, 0), eqr(72, 0, -1)], [(-1, -1), (-1, -1)])
check('eqr_fix 72 (USER 15:12): the hero shields 130 / 247-250 -> their big copies 355-359, which pass as they are',
      [eqr(72, 12, b_) for b_ in (130, 247, 248, 249, 250, 355, 356, 357, 358, 359)], [(350, c_) for c_ in (355, 356, 357, 358, 359, 355, 356, 357, 358, 359)])
IT = B + 0x209000
def rename(var):
    mu.mem_write(IT, bytes(0xC0)); mu.mem_write(IT + 0x0C, struct.pack('<h', var)); run(NM['lk_rename_c'], (0, IT, 0))
    return bytes(mu.mem_read(IT + 0x40, 24)).split(b'\0')[0].decode()
check('lk_rename_c: the shield items 0x4E20-0x4E28 are named', [rename(0x4E20 + i) for i in range(9)], ['Lion Shield', 'Steel Round Shield', 'Jewelled Shield', 'Crested Heater Shield', 'Heater Shield', "Walter's Cross Shield", "Walter's Banner Shield", "Walter's Crest Shield", "Walter's Dragon Shield"])
check('sh_mesh (the meshes those items carry)', list(struct.unpack('<9h', bytes(mu.mem_read(NM['sh_mesh'], 18)))), [130, 247, 248, 249, 250, 287, 297, 299, 301])
check('eqr_fix 72 (USER 15:47): Walter\'s shields 287 / 297 / 299 / 301 -> 368-371, which pass as they are',
      [eqr(72, 169, b_) for b_ in (287, 297, 299, 301, 368, 369, 370, 371, 300, 288)], [(351, c_) for c_ in (368, 369, 370, 371, 368, 369, 370, 371, -1, -1)])
check('eqr_fix: Infantry (1) and others untouched', [eqr(1, 9, 10), eqr(3, 12, -1)], [(9, 10), (12, -1)])
# ---- sg_pct_c
TA = B + 0x204000; TD = B + 0x206000; PCT = B + 0x208000; ST = {'s': 0}
hst = mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: ret(ST['s'], 0), begin=0x4260B0, end=0x4260B0)
def pct(ja, td, jd=0, st=0, p0=1.0):
    w32(TA + 0x1890, ja); w32(TD + 0x1894, td); w32(TD + 0x1890, jd); ST['s'] = st
    mu.mem_write(PCT, struct.pack('<f', p0)); run(NM['sg_pct_c'], (TA, TD, PCT))
    return round(struct.unpack('<f', bytes(mu.mem_read(PCT, 4)))[0], 4)
check('sg_pct_c: Sergeants vs standing cavalry / cavalry archers x1.5', (pct(70, 3, 7), pct(70, 10, 19)), (1.5, 1.5))
check('sg_pct_c: Sergeants vs running / charging cavalry - the game\'s x0.1 undone, then x1.5', (pct(70, 3, 7, 3, 0.1), pct(70, 3, 7, 4, 0.12)), (1.5, 1.8))
check('sg_pct_c: Sergeants vs flyers, scorpions, Battaloon, mammoths, Encablossa big / column, elementals, Ogres x1.5',
      [pct(70, t_, j_) for t_, j_ in ((4, 9), (15, 29), (32, 17), (35, 30), (38, 42), (39, 38), (40, 43), (0, 60))], [1.5] * 8)
check('sg_pct_c: Sergeants vs infantry / archers / spearmen / siege / walls unchanged; other attackers unchanged', [pct(70, t_, j_) for t_, j_ in ((0, 2), (1, 0), (2, 3), (5, 16), (8, 35), (6, 26))] + [pct(2, 3, 7), pct(3, 15, 29), pct(67, 3, 7, 4, 0.1)], [1.0] * 6 + [1.0, 1.0, 0.1])
mu.hook_del(hst)
FRB = B + 0x20A000
def bonus(ja, td):
    w32(TA + 0x1890, ja); w32(TD + 0x1894, td); w32(TD + 0x1890, 0); ST['s'] = 0
    w32(FRB + 8, TA); w32(FRB + 0xC, TD); mu.mem_write(FRB - 4, struct.pack('<f', 0.8))
    mu.reg_write(UC_X86_REG_EBP, FRB); mu.reg_write(UC_X86_REG_ESP, STK + 0x80000); mu.reg_write(UC_X86_REG_EBX, 0x1357)
    h1 = mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: ret(0, 0), begin=0x4260B0, end=0x4260B0)
    stp = {}; h2 = mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: (stp.__setitem__('at', a), uc.emu_stop()), begin=0x4A1DF0, end=0x4A1DF0)
    mu.emu_start(NM['sg_bonus'], RET, count=2000); mu.hook_del(h1); mu.hook_del(h2)
    e = mu.reg_read(UC_X86_REG_ESP)
    return stp.get('at'), r32(e), mu.reg_read(UC_X86_REG_ECX) == TA, mu.reg_read(UC_X86_REG_EBX) == 0x1357, e == STK + 0x80000 - 4, round(struct.unpack('<f', bytes(mu.mem_read(FRB - 4, 4)))[0], 3)
check('sg_bonus: calls 0x4A1DF0 with ecx = attacker, returning to 0x4A0F59, registers kept; pct x1.5 for Sergeants vs cavalry only',
      (bonus(70, 3), bonus(70, 0), bonus(2, 3)), ((0x4A1DF0, 0x4A0F59, True, True, True, 1.2), (0x4A1DF0, 0x4A0F59, True, True, True, 0.8), (0x4A1DF0, 0x4A0F59, True, True, True, 0.8)))
import pefile, capstone
pe = pefile.PE(EXE, fast_load=True)
def rd(va, n_): o = pe.get_offset_from_rva(va - 0x400000); return pe.__data__[o:o + n_]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
i0 = next(md.disasm(rd(0x4A0F51, 5), 0x4A0F51))
check('exe: 0x4A0F51 -> sg_bonus + 3 nops; the game\'s 0.1 / 2.0 constants', (i0.mnemonic, int(i0.op_str, 16), rd(0x4A0F56, 3).hex(), rd(0x4A0F59, 3).hex(),
      round(struct.unpack('<f', bytes(mu.mem_read(0x9889A0, 4)))[0], 3), struct.unpack('<f', bytes(mu.mem_read(0x9889B8, 4)))[0]), ('jmp', NM['sg_bonus'], '909090', '0fb6c8', 0.1, 2.0))
# ---- files
sys.path.insert(0, os.path.join(ROOT, 'scripts/tools')); sys.path.insert(0, os.path.join(ROOT, 'tools/looks'))
import sergeant_gen as sgn, orc_archer_gen as og, pack, saf, numpy as np
from elf_gen import walk
A = os.path.join(ROOT, 'assets/sergeant/units'); J = os.path.join(ROOT, 'assets/javelin/units')
SGT = ['E_HU_SGT_L%d.SMFX' % i for i in range(1, 10)]
check('assets/sergeant/units files', sorted(os.listdir(A)), sorted(['C_HUMAN.SAF', 'C_HUMAN_SERGEANT.K2A', 'E_HU_BBK2_L.SMFX', 'E_HU_BBK_L.SMFX', 'E_HU_KITE_L.SMFX', 'E_HU_SSP2_R.SMFX', 'E_HU_SSP_R.SMFX', 'K2UnitJob.txt', 'WeaponList.txt'] + SGT))
jb = open(os.path.join(J, 'C_HUMAN.SAF'), 'rb').read(); nb_ = open(os.path.join(A, 'C_HUMAN.SAF'), 'rb').read()
na0, _, r0 = og.saf_raw(jb); na1, _, r1 = og.saf_raw(nb_)
fr, H = saf.read_saf(nb_); Hn = {b['name']: b for b in H}
kb = og.read_k2a(open(os.path.join(A, 'C_HUMAN_SERGEANT.K2A'), 'rb').read()); ki = og.read_k2a(open('/tmp/uz/Units/C_HUMAN_INFANTRY.K2A', 'rb').read())
# the cleared copies: every play event of the Sergeants' file that differs from the Infantry's only by its motion number
copy = {}
for s_ in range(60):
    if s_ in (0x0C, 0x0D): continue
    for (l1, e1), (l2, e2) in zip(kb['slots'][s_] or [], ki['slots'][s_] or []):
        for x, y in zip(e1, e2):
            if x[3] == 0 and x != y: copy[struct.unpack_from('<i', y, 4)[0]] = struct.unpack_from('<i', x, 4)[0]
check('C_HUMAN.SAF: the Javelineers\' 161 motions byte-identical + 161-163 attacks + %d cleared copies 164-%d, header kept' % (len(copy), 163 + len(copy)),
      (na0, na1, sorted(copy.values()) == list(range(164, 164 + len(copy))), all(a[1] == b[1] and a[2][:161] == b[2][:161] for a, b in zip(r0, r1)), nb_[:0x20] == jb[:0x20]), (161, 164 + len(copy), True, True, True))
check('new motions: overhand thrust 44 frames, underhand thrust 35, sweep 163 = the infantry sweep 22\'s length, each copy its source\'s', (fr[161:164], [fr[c] for c in sorted(copy.values())]), ([44, 35, fr[22]], [fr[k_] for k_ in sorted(copy, key=copy.get)]))
CHG = {'Bip01 R Hand', 'Bip01 L UpperArm'}
def same_but(m, src):
    return all(np.allclose(np.abs(np.dot(og.local(Hn[n], m, f)[1], og.local(Hn[n], src, f)[1])), 1, atol=1e-4) and np.allclose(og.local(Hn[n], m, f)[0], og.local(Hn[n], src, f)[0], atol=1e-3)
               for n in Hn if n not in CHG for f in range(fr[m]))
check('sweep 163 and every copy = its source but the right hand (turned about the grip) and the shield arm\'s upper arm (swung aside)', [same_but(163, 22)] + [same_but(c, k_) for k_, c in sorted(copy.items())], [True] * (1 + len(copy)))
gq = {n: og.local(Hn[n], 16, 10)[1] for n in sgn.LARM}
check('both thrusts: shield clavicle / forearm / hand held in the infantry guard (16 f10) in every frame; the upper arm swung at most 20 deg (Walter\'s shields)',
      (all(np.allclose(np.abs(np.dot(og.local(Hn[n], m, f)[1], gq[n])), 1, atol=1e-4) for m in (161, 162) for f in range(fr[m]) for n in sgn.LARM if n != 'Bip01 L UpperArm'),
       max(np.degrees(2 * np.arccos(min(1, abs(float(np.dot(og.local(Hn['Bip01 L UpperArm'], m, f)[1], gq['Bip01 L UpperArm'])))))) for m in (161, 162) for f in range(fr[m])) <= 20.5), (True, True))
def spear_dir(m, f): W = saf.pose(H, m, f); return W['Bip01 R Hand'][1, :3], W['Bip01 R Hand'][3, :3]
d1, p1 = spear_dir(161, sgn.OVR_HIT); d0, p0 = spear_dir(161, 10); d2, p2 = spear_dir(162, 12)
check('overhand thrust: the spear points forward at the hit (+Z > 0.7), the hand above the shoulder in the wind-up and driven 50+ forward, still above the hip', (bool(d1[2] > 0.7), bool(p0[1] > 140), bool(p1[2] > p0[2] + 50), bool(p1[1] > 115)), (True, True, True, True))
check('underhand thrust: the spear points forward at the hit, the hand low (hip height)', (bool(d2[2] > 0.7), bool(p2[1] < 120)), (True, True))
# shield clearance: the spear shaft (both spears) against all eight shields, every frame of every motion the file plays
import smf
SHT = np.concatenate([o['verts'][np.array(o['tris'])] for x in sgn.SHIELDS for o in smf.read_smf(open(os.path.join(A, x[3] + '.SMFX'), 'rb').read())])
SPV = np.concatenate([o['verts'] for x in sgn.SPEARS for o in smf.read_smf(open(os.path.join(A, x[3] + '.SMFX'), 'rb').read())])
def clips(m, f):
    W = saf.pose(H, m, f); R_ = W['Bip01 R Hand']; Lw = W['Bip01 L Hand']
    T = (np.c_[SHT.reshape(-1, 3), np.ones(len(SHT) * 3)] @ Lw)[:, :3].reshape(-1, 3, 3)
    a = R_[3, :3] + SPV[:, 1].min() * R_[1, :3]; b = R_[3, :3] + SPV[:, 1].max() * R_[1, :3]
    return int(sgn.seg_hits(a[None], b[None], T)[0])
used = sorted(og.motions_of(kb)); clip = {m: [f for f in range(fr[m]) if clips(m, f)] for m in used}; clip = {m: v for m, v in clip.items() if v}
check('shield clearance: no frame of the three attacks, the stances, moves and blocks puts the spear through a shield; at most 7 frames left in all (knock-back / leap tumbles)',
      ([m for m in clip if m in (161, 162, 163) or m < 25 and m not in copy], sum(len(v) for v in clip.values()) <= 7, sorted(clip)), ([], True, sorted(clip)))
print('   still clipping (motion: frames):', clip)
check('K2A: equipment short spear 350 on R Hand (15), kite 354 on L Hand (11), shown; the Infantry\'s sound bank 9', ([(x >> 16, (x >> 12) & 0xF, x & 0xFFF) for x in kb['eq']], kb['snd']), ([(350, 8, 15), (354, 8, 11)], [9]))
ev_ = lambda k, s: [[(struct.unpack_from('<H', e, 0)[0], e[3], struct.unpack_from('<8h', e, 4)) for e in es] for ln, es in k['slots'][s]]
v = ev_(kb, 0x0D)
sw0 = [[ln, [bytearray(e) for e in es]] for ln, es in ki['slots'][0x0D] if struct.unpack_from('<i', es[0], 4)[0] == 22][0]; struct.pack_into('<i', sw0[1][0], 4, 163)
check('K2A 0x0D: overhand (161, hit f15 reach 90), underhand (162, hits f12 reach 80 push 70 / 140), the infantry sweep playing its cleared copy 163',
      ([e for e in v[0] if e[1] in (0, 3)], [e for e in v[1] if e[1] in (0, 3)], kb['slots'][0x0D][2] == sw0),
      ([(0, 0, (161, 0, -1, -1, -1, -1, -1, -1)), (15, 3, (0, 0, 3, 90, 0, 60, -1, 1))], [(0, 0, (162, 0, -1, -1, -1, -1, -1, -1)), (12, 3, (0, 0, 3, 80, 0, 80, 70, 2)), (12, 3, (0, 0, 3, 140, 0, 70, -1, 2))], True))
def unmap(k):
    out = []
    for s_ in range(60):
        sl = []
        for ln, es in k['slots'][s_] or []:
            ee = []
            for e in es:
                e = bytearray(e)
                if e[3] == 0 and struct.unpack_from('<i', e, 4)[0] in copy.values(): struct.pack_into('<i', e, 4, {c: k_ for k_, c in copy.items()}[struct.unpack_from('<i', e, 4)[0]])
                ee.append(bytes(e))
            sl.append((ln, ee))
        out.append(sl)
    return out
uk, ui = unmap(kb), [[(ln, [bytes(e) for e in es]) for ln, es in (sl or [])] for sl in ki['slots']]
check('K2A 0x0C = the underhand thrust; every other slot the Infantry\'s but the motions of the cleared copies', (ev_(kb, 0x0C) == [v[1]], [s_ for s_ in range(60) if s_ not in (0x0C, 0x0D) and uk[s_] != ui[s_]]), (True, []))
check('K2A: every motion it names exists', max(og.motions_of(kb)) < len(fr), True)
PK = pack.Pack('/mnt/user-data/uploads/data1.dat')
def verts(d): o, _ = walk(d); return np.concatenate([np.frombuffer(d[a['vb_off']:a['vb_off'] + a['V'] * a['stride']], np.float32).reshape(a['V'], -1) for a in o])
for gm, om, gf, of in sgn.SPEARS:
    v0 = verts(PK.read(gf + '.SMFX')); v1 = verts(open(os.path.join(A, of + '.SMFX'), 'rb').read())
    L = v1[:, 1].max() - v1[:, 1].min()
    # Test 60: shortened ALONG the spear's own axis (its slant kept), the grip a third up from the butt on the long spear's line
    # through the fist (FIST_R): length 235, the shaft through the fist (~2 units, as the Spearmen's), head shape kept, UVs kept
    c1, a1 = sgn._spear_axis(v1[:, :3].astype(float)); c0, a0 = sgn._spear_axis(v0[:, :3].astype(float)); t1 = (v1[:, :3] - c1) @ a1
    Lx = float(np.ptp(t1)); grip = float(-(t1.min() - ((sgn.FIST_R - c1) @ a1)) / Lx)
    d1 = np.linalg.norm((sgn.FIST_R - c1) - ((sgn.FIST_R - c1) @ a1) * a1)
    hd = v0[:, 1] >= 290
    check('%s (%d) from %s (%d, %d long): 235 long along its axis, held 1/3 up from the butt, shaft %.1f from the fist centre, slant kept, head kept, UVs as the game\'s' % (of, om, gf, gm, round(v0[:, 1].max() - v0[:, 1].min()), d1),
          (round(Lx), round(grip, 2), bool(d1 < 2.5), bool(abs(a1 @ a0) > 0.9999), bool(np.allclose(np.linalg.norm(v1[hd][:, :3] - v1[hd][:, :3].mean(0), axis=1), np.linalg.norm(v0[hd][:, :3] - v0[hd][:, :3].mean(0), axis=1), atol=1e-2)), bool(np.array_equal(v1[:, 6:], v0[:, 6:]))),
          (235, 0.33, True, True, True, True))
for gm, om, gf, of, kk in sgn.SHIELDS:
    v0 = verts(PK.read(gf + '.SMFX')); v1 = verts(open(os.path.join(A, of + '.SMFX'), 'rb').read())
    check('%s (%d) = %s (%d) x %s about the grip, UVs kept' % (of, om, gf, gm, kk), (bool(np.allclose(v1[:, :3], v0[:, :3] * kk, atol=1e-3)), bool(np.array_equal(v1[:, 6:], v0[:, 6:]))), (True, True))
lines = lambda b: b.decode('latin1').replace('\r\n', '\n').strip().split('\n')
jw = lines(open(os.path.join(J, 'WeaponList.txt'), 'rb').read()); nw = lines(open(os.path.join(A, 'WeaponList.txt'), 'rb').read())
check('WeaponList.txt: the Javelineers\' + 350-359 + 368-371 (Walter\'s)', (nw[0], nw[1:-14] == jw[1:], nw[-14:]), (str(int(jw[0]) + 14), True, ['350\tE_HU_SSP_R.SMF', '351\tE_HU_SSP2_R.SMF', '352\tE_HU_BBK_L.SMF', '353\tE_HU_BBK2_L.SMF', '354\tE_HU_KITE_L.SMF'] + ['%d\tE_HU_SGT_L%d.SMF' % (354 + i, i) for i in range(1, 6)] + ['%d\tE_HU_SGT_L%d.SMF' % (362 + i, i) for i in range(6, 10)]))
su = lines(open(os.path.join(ROOT, 'assets/spellsword/units/K2UnitJob.txt'), 'rb').read()); nu = lines(open(os.path.join(A, 'K2UnitJob.txt'), 'rb').read())
check('K2UnitJob.txt: the Spellswords\' + 71 = Human body + C_HUMAN_SERGEANT.K2A, count 72', (nu[0], nu[1:-1] == su[1:], nu[-1]), ('72', True, '71\t0\tC_HUMAN_SERGEANT.K2A'))
print('sergeant spearmen: %d checks, %d problems' % (n, bad))
