"""t29 - Test 55 Dwarves with Rupert's hammers / the Mauler axes (USER 2026-12-15 15:12: "add ruperts hammers/mauler axes to the
dwarf custom job ... if you pick those weapons it loads ruperts moveset ... only when those specific weapons are equipped").
The built exe's real code:
  eq.c:      character 73 class / pictures (nch_case / nch_src = the dwarf 53), the item names (lk_rename_c, DM_MARK variants);
  mauler.c:  dm_fix_c / dm_pre (STG troop record +0x194 53 <-> 73 by the troop items when the battle preloads), dw_ctor (the dwarf
             class keeps character 73), eqr_fix character 73 (hammer / long axe to the left-hand slot); exe sites;
  files:     assets/dwarfmauler/units (C_DWARF.SAF = the game's 17 motions + Rupert's 14 retargeted, C_DWARF_MAULER.K2A, the
             dwarf-sized weapons 324-331, WeaponList, K2UnitJob), the eight Barracks pictures E_HL_DA20016-20023.
usage: t29_dwarfmauler.py"""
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
# Test 55g: dm_fix_c logs the troops the preload sees (ls_log): GetTickCount -> 0, WriteFile -> the lines into LOGW
LOGW = []
def _ret(v, pop):
    sp = mu.reg_read(UC_X86_REG_ESP); ra = r32(sp); mu.reg_write(UC_X86_REG_EAX, v); mu.reg_write(UC_X86_REG_ESP, sp + 4 + pop); mu.reg_write(UC_X86_REG_EIP, ra)
w32(0x9881A4, STUBS + 0x40); w32(0x988140, STUBS + 0x50)
mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: _ret(0, 0), begin=STUBS + 0x40, end=STUBS + 0x40)
mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: (LOGW.append(bytes(mu.mem_read(r32(mu.reg_read(UC_X86_REG_ESP) + 8), r32(mu.reg_read(UC_X86_REG_ESP) + 12)))), _ret(1, 0x14)), begin=STUBS + 0x50, end=STUBS + 0x50)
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
# ---- character
check('nch_case / nch_src: 73 -> the dwarf (53) class and pictures; Thane 74 -> Rupert\'s class (36), the dwarf\'s pictures (53); 81 unknown (77 / 78: the Dwarven Cannoneers, t49; 75: the High Knights, t37; 76: the Dwarf Battle Tank, t45)', (run(NM['nch_case'], (73,)), run(NM['nch_src'], (73,)), run(NM['nch_case'], (74,)), run(NM['nch_src'], (74,)), run(NM['nch_case'], (81,)) & 0xFFFFFFFF), (53, 53, 36, 53, 0xFFFFFFFF))   # 79: the Scorpion Catapult (t51)
# ---- dm_fix_c
REC = B + 0x200000
def rec(job, ch, meshes=(-1, -1, -1), ids=(-1, -1, -1)):
    mu.mem_write(REC, bytes(0x230)); mu.mem_write(REC + 0x1c4, struct.pack('<h', job)); mu.mem_write(REC + 0x194, struct.pack('<h', ch))
    for k, (m, i) in enumerate(zip(meshes, ids)): mu.mem_write(REC + 0x1A0 + 12 * k, struct.pack('<hbbi', i, -1, -1, m) + b'\xff' * 4)
def fix(job, ch, meshes=(-1, -1, -1)):
    rec(job, ch, meshes); run(NM['dm_fix_c'], (REC,)); return struct.unpack('<h', bytes(mu.mem_read(REC + 0x194, 2)))[0]
check('dm_fix_c: a Dwarf troop (job 56, soldiers 53) with any of the eight weapons 360-367 in any item slot -> 73',
      [fix(56, 53, (m, -1, -1)) for m in range(360, 368)] + [fix(56, 53, (-1, 366, -1)), fix(56, 53, (-1, -1, 363))], [73] * 10)
check('dm_fix_c: a Dwarf troop with its own axes (151 / 171), no item or mesh 0 stays 53; 359 / 368 are not ours',
      [fix(56, 53, (151, -1, -1)), fix(56, 53, (171, 45, -1)), fix(56, 53), fix(56, 53, (0, 0, 0)), fix(56, 53, (359, -1, -1)), fix(56, 53, (368, -1, -1))], [53] * 6)
check('dm_fix_c: a record left at 73 goes back to 53 when the weapon is gone, stays 73 with it',
      [fix(56, 73), fix(56, 73, (151, -1, -1)), fix(56, 73, (361, -1, -1))], [53, 53, 73])
check('dm_fix_c: an army saved before the id move (324-331) still gets 73, and its record now carries the new id',
      [fix(56, 53, (325, -1, -1)), fix(56, 53, (-1, -1, 331))], [73, 73])
check('dm_fix_c: other jobs and other soldier characters untouched', [fix(4, 53, (360, -1, -1)), fix(67, 70, (360, -1, -1)), fix(56, 32, (360, -1, -1)), fix(56, 74, (-1, -1, -1))], [53, 70, 32, 74])
rec(56, 53, (360, -1, -1)); before = bytes(mu.mem_read(REC, 0x230)); run(NM['dm_fix_c'], (REC,)); after = bytes(mu.mem_read(REC, 0x230))
check('dm_fix_c: only the soldier character (+0x194) is written', [i for i in range(0x230) if before[i] != after[i]], [0x194])
check('dm_fix_c: no record (0) is ignored', run(NM['dm_fix_c'], (0,)) is not None, True)
LOGW.clear(); rec(56, 53, (-1, 361, -1)); run(NM['dm_fix_c'], (REC,)); lw = b''.join(LOGW).decode('latin1')
check('Test 55g: dm_fix_c logs the troop (job, soldiers, look, item type|mesh) and the Dwarf decision',
      ('preload troop: job 56 soldiers 53' in lw, 'soldier items type|mesh' in lw, '0169' in lw, 'Rupert weapon 1 -> soldiers 73' in lw), (True, True, True, True))
# Test 58c: logged per battle, the player's troops only (slot 0, new jobs 56+, or Barracks items) - an Invasion's enemy waves no longer use it up
def logged(job, slot, meshes=(-1, -1, -1), ids=(-1, -1, -1)):
    rec(job, 13, meshes, ids); mu.mem_write(REC + 0x24, bytes([slot])); LOGW.clear(); run(NM['dm_fix_c'], (REC,))
    return 'preload troop: job %d ' % job in b''.join(LOGW).decode('latin1')
run(NM['dm_newbattle'])
check('Test 58c: enemy troop (slot 2, job 18, no items) not logged; the player\'s (slot 0), a new job (57, slot 3) and a troop with an item are',
      [logged(18, 2), logged(6, 0), logged(57, 3), logged(18, 3, ids=(3, -1, -1))], [False, True, True, True])
for _ in range(45): logged(6, 0)
check('Test 58c: at most 40 a battle, counted again after dm_newbattle (flow state 0x15)', [logged(6, 0), (run(NM['dm_newbattle']), logged(6, 0))[1]], [False, True])
# ---- dm_pre at 0x6B9684
FR = B + 0x210000
def pre(job, ch, meshes):
    rec(job, ch, meshes); w32(FR - 4, REC); mu.reg_write(UC_X86_REG_EBP, FR); mu.reg_write(UC_X86_REG_ESP, STK + 0x80000)
    for r_, v_ in ((UC_X86_REG_EBX, 0x1111), (UC_X86_REG_ESI, 0x2222), (UC_X86_REG_EDI, 0x3333), (UC_X86_REG_EDX, 0x4444)): mu.reg_write(r_, v_)
    st = {}; h = mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: (st.__setitem__('at', a), uc.emu_stop()), begin=0x6B968E, end=0x6B968E)
    mu.emu_start(0x6B9684, 0, count=5000000); mu.hook_del(h)
    return (st.get('at'), mu.reg_read(UC_X86_REG_ECX), mu.reg_read(UC_X86_REG_EAX) == REC, [mu.reg_read(r_) for r_ in (UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EDX)],
            mu.reg_read(UC_X86_REG_ESP) == STK + 0x80000)
check('0x6B9684 (the soldier part of the preload) -> dm_pre: record fixed, then `mov eax,[ebp-4]; movsx ecx,[eax+0x194]` as before, back at 0x6B968E, registers kept',
      [pre(56, 53, (362, -1, -1)), pre(56, 53, (151, -1, -1)), pre(2, 3, (-1, -1, -1))],
      [(0x6B968E, 73, True, [0x1111, 0x2222, 0x3333, 0x4444], True), (0x6B968E, 53, True, [0x1111, 0x2222, 0x3333, 0x4444], True), (0x6B968E, 3, True, [0x1111, 0x2222, 0x3333, 0x4444], True)])
rec(56, -1, (-1, -1, -1)); w32(FR - 4, REC); mu.reg_write(UC_X86_REG_EBP, FR); mu.reg_write(UC_X86_REG_ESP, STK + 0x80000)
h = mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: uc.emu_stop(), begin=0x6B968E, end=0x6B968E); mu.emu_start(0x6B9684, 0, count=5000000); mu.hook_del(h)
check('dm_pre: a troop without soldiers (-1) still reads -1 (sign-extended, the `jle` skips it)', mu.reg_read(UC_X86_REG_ECX), 0xFFFFFFFF)
# ---- dw_ctor at 0x4CDDD7
def ctor(oc, a10=0x5151):
    w32(NM['oa_char'], oc); w32(FR + 0x10, a10); mu.reg_write(UC_X86_REG_EBP, FR); s0 = STK + 0x80000; mu.reg_write(UC_X86_REG_ESP, s0)
    st = {}; h = mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: (st.__setitem__('at', a), uc.emu_stop()), begin=0x4CDDDD, end=0x4CDDDD)
    mu.emu_start(0x4CDDD7, 0, count=200); mu.hook_del(h)
    e = mu.reg_read(UC_X86_REG_ESP)
    return st.get('at'), e == s0 - 8, r32(e), r32(e + 4), r32(NM['oa_char'])
check('dwarf class 0x4CDDD7 -> dw_ctor: pushes [ebp+0x10] then the character - 73 when the factory remembered it (oa_char, then cleared), else 0x35 as shipped',
      [ctor(73), ctor(0)], [(0x4CDDDD, True, 73, 0x5151, 0), (0x4CDDDD, True, 0x35, 0x5151, 0)])
# ---- eqr_fix 73
SL = B + 0x203000
def eqr(ch, m0, m1, m2=-1):
    w32(SL + 4, m0 & 0xFFFFFFFF); w32(SL + 0x10, m1 & 0xFFFFFFFF); w32(SL + 0x1C, m2 & 0xFFFFFFFF); run(NM['eqr_fix'], (ch, SL))
    sg_ = lambda v: v - (1 << 32) if v >= 1 << 31 else v
    return sg_(r32(SL + 4)), sg_(r32(SL + 0x10)), sg_(r32(SL + 0x1C))
check('eqr_fix 73: the hammer / long axe from whichever hand slot to slot 0 (the K2A\'s left hand), the other hand emptied, the back slot kept',
      [eqr(73, 360, -1), eqr(73, -1, 367, 99), eqr(73, 45, 363), eqr(73, 99, 45, 366), eqr(73, 151, 45, 99)], [(360, -1, -1), (367, -1, 99), (363, -1, -1), (366, -1, -1), (-1, -1, 99)])
check('eqr_fix: the plain dwarf (53) untouched', eqr(53, 151, 150, 99), (151, 150, 99))
# ---- names
IT = B + 0x209000
def rename(var):
    mu.mem_write(IT, bytes(0xC0)); mu.mem_write(IT + 0x0C, struct.pack('<h', var)); run(NM['lk_rename_c'], (0, IT, 0))
    return bytes(mu.mem_read(IT + 0x40, 24)).split(b'\0')[0].decode()
check('lk_rename_c: the eight Dwarf weapon items 0x4E30-0x4E37 are named', [rename(0x4E30 + i) for i in range(8)],
      ["Rupert's War Hammer", "Rupert's Golden Maul", "Rupert's Hammer-Axe", "Rupert's Spiked Hammer", "Rupert's Winged Hammer", 'Two-Handed Axe', 'Dwarven Long Axe', 'Dwarven Long Twin Axe'])
check('dm_mesh (the meshes those items carry) = 360-367', list(struct.unpack('<8h', bytes(mu.mem_read(NM['dm_mesh'], 16)))), list(range(360, 368)))
# ---- exe sites
import pefile, capstone
pe = pefile.PE(EXE, fast_load=True)
def rd(va, n_): o = pe.get_offset_from_rva(va - 0x400000); return pe.__data__[o:o + n_]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
i0 = next(md.disasm(rd(0x6B9684, 5), 0x6B9684)); i1 = next(md.disasm(rd(0x4CDDD7, 5), 0x4CDDD7))
check('exe: 0x6B9684 jmp dm_pre + 5 nops (0x6B968E test ecx,ecx kept); 0x4CDDD7 jmp dw_ctor + nop (0x4CDDDD as shipped)',
      (i0.mnemonic, int(i0.op_str, 16) == NM['dm_pre'], rd(0x6B9689, 5).hex(), rd(0x6B968E, 2).hex(), i1.mnemonic, int(i1.op_str, 16) == NM['dw_ctor'], rd(0x4CDDDC, 1).hex(), rd(0x4CDDDD, 3).hex()),
      ('jmp', True, '9090909090', '85c9', 'jmp', True, '90', '8b4d0c'))
# ---- files
sys.path.insert(0, os.path.join(ROOT, 'scripts/tools')); sys.path.insert(0, os.path.join(ROOT, 'tools/looks'))
import dwarf_mauler_gen as dg, mauler_gen as mg, orc_archer_gen as og, pack, saf, numpy as np
from elf_gen import walk
A = os.path.join(ROOT, 'assets/dwarfmauler/units'); S = os.path.join(ROOT, 'assets/sergeant/units'); MU = os.path.join(ROOT, 'assets/mauler/units')
PK = pack.Pack('/mnt/user-data/uploads/data1.dat')
check('assets/dwarfmauler/units files', sorted(os.listdir(A)), sorted(['C_DWARF.SAF', 'C_DWARF_MAULER.K2A', 'C_THANE.K2A', 'K2UnitJob.txt', 'WeaponList.txt'] + [n + x for n in ('E_DW_THANE', 'E_DW_THANE_B') for x in ('.SMFX', '.dds', '_SPEC.dds')] + [w[3] + '.SMFX' for w in dg.WEAPONS]))
gd = PK.read('C_DWARF.SAF'); nd = open(os.path.join(A, 'C_DWARF.SAF'), 'rb').read(); gr = PK.read('C_RUPERT.SAF')
na0, _, r0 = og.saf_raw(gd); na1, _, r1 = og.saf_raw(nd)
check('C_DWARF.SAF: the game\'s 17 motions and bone records byte-identical + 14 (+ 20 for Thane), header kept', (na0, na1, all(a[1] == b[1] and a[2][:17] == b[2][:17] for a, b in zip(r0, r1)), nd[:0x20] == gd[:0x20]), (17, 17 + len(mg.MOTS) + len(dg.EXTRA) + (1 if dg.THANE_TUNE else 0), True, True))   # Test 61e: + Thane's jumping Y slam (copy of 42)
frD, D = saf.read_saf(nd); Dn = {b['name']: b for b in D}; frR, R = saf.read_saf(gr); Rn = {b['name']: b for b in R}
check('new motions 17-30 = Rupert\'s %s, his frame counts; 31+ = Rupert\'s %s (Thane)' % (mg.MOTS, dg.EXTRA), frD[17:], [frR[m] for m in mg.MOTS + dg.EXTRA] + ([frR[dg.EXTRA[dg.TH_JUMP_FROM - 17 - len(mg.MOTS)]]] if dg.THANE_TUNE else []))
sc = saf.pose(D, 7, 0)['Bip01 Pelvis'][3, 1] / saf.pose(R, 0, 0)['Bip01 Pelvis'][3, 1]
ok_core = ok_rest = ok_root = True
for i, m in enumerate(mg.MOTS):
    for f in range(0, frR[m], 3):
        for n_ in Dn:
            q = og.local(Dn[n_], 17 + i, f)[1]
            if 'UpperArm' in n_: continue   # Test 58: swung out (dg.ARM_FWD) - checked below
            if n_ in dg.CORE: ok_core &= bool(np.isclose(abs(float(np.dot(q, og.local(Rn[n_], m, f)[1]))), 1, atol=1e-4))
            else: ok_rest &= bool(np.isclose(abs(float(np.dot(q, og.local(Dn[n_], 7, 0)[1]))), 1, atol=1e-4))
        ok_root &= bool(np.allclose(og.local(Dn['Bip01'], 17 + i, f)[0], og.local(Rn['Bip01'], m, f)[0] * sc, atol=1e-2))
# Test 58 (USER 2026-12-17 11:05: Thane's hammer clipping): both upper arms = Rupert's rotated out by dg.ARM_FWD about the chest's
# forward axis - the arm direction differs from Rupert's by about that angle, the forearms / hands keep his local rotations
import saf as saf_
def armdir(bones, m, f, side):
    W = saf_.pose(bones, m, f); a = W['Bip01 %s Forearm' % side][3, :3] - W['Bip01 %s UpperArm' % side][3, :3]; return a / np.linalg.norm(a)
angs = []
for i, m in enumerate(mg.MOTS[:6]):
    for side in 'LR':
        for f in (0, frR[m] // 2):
            d0 = armdir(R, m, f, side)
            W0 = saf_.pose(D, 17 + i, f); W1 = saf_.pose(R, m, f)
            # compare in the chest frame (Spine2), so the body's own motion cancels
            s0 = W0['Bip01 Spine2'][:3, :3]; s1 = W1['Bip01 Spine2'][:3, :3]
            a = armdir(D, 17 + i, f, side) @ s0.T; b = d0 @ s1.T
            angs.append(np.degrees(np.arccos(np.clip(a @ b, -1, 1))))
check('arms: upper arms swung %s deg (chest frame, first 6 motions)' % (dg.ARM_FWD,), (round(min(angs)) >= max(dg.ARM_FWD) - 4, round(max(angs)) <= max(dg.ARM_FWD) + 4), (True, True))
# USER 12:11: the forward swing is a RIGID turn of both arms about the shoulder line - the two hands keep their distance (the grip):
# the same frame posed with Rupert's own upper-arm rotations (what the file had before) gives the same hand-to-hand distance
def pose_ov(bones, m, f, ov):
    Wd = {}
    for b in bones:
        q = ov(b['name'], f) if ov(b['name'], f) is not None else og.local(b, m, f)[1]
        L = np_.eye(4); L[:3, :3] = saf_.qmat(q / np_.linalg.norm(q)); L[3, :3] = og.local(b, m, f)[0]
        Wd[b['name']] = L @ Wd[b['parent']] if b['parent'] in Wd else L
    return Wd
import numpy as np_
dd = []
for i, m in enumerate(mg.MOTS[:6]):
    for f in (0, frR[m] // 2):
        a = pose_ov(D, 17 + i, f, lambda n, f_: None); b = pose_ov(D, 17 + i, f, lambda n, f_: og.local(Rn[n], m, f_)[1] if 'UpperArm' in n else None)
        hd = lambda W: np_.linalg.norm(W['Bip01 L Hand'][3, :3] - W['Bip01 R Hand'][3, :3])
        dd.append(abs(hd(a) - hd(b)))
check('arms: hand-to-hand distance unchanged by the swing (rigid, grip kept), max diff < 0.3 units', max(dd) < 0.3, True)
check('retarget: the shared Biped bones take Rupert\'s rotations, the beard / hair / box bones the dwarf stand pose, the root Rupert\'s x %.3f (pelvis heights)' % sc, (ok_core, ok_rest, ok_root, round(sc, 2)), (True, True, True, 0.57))
kd = og.read_k2a(open('/tmp/uz/Units/C_DWARF.K2A', 'rb').read()); rp = og.read_k2a(open('/tmp/uz/Units/C_RUPERT.K2A', 'rb').read())
km = og.read_k2a(open(os.path.join(A, 'C_DWARF_MAULER.K2A'), 'rb').read())
check('K2A: the dwarf hammer 360 on the left hand (Bip01 L Hand = 24), shown; the dwarf\'s (empty) sound bank and preload mesh 174',
      ([(x >> 16, (x >> 12) & 0xF, x & 0xFFF) for x in km['eq']], km['snd'], km['mesh'], [b['name'] for b in D].index('Bip01 L Hand')), ([(360, 8, 24)], kd['snd'], [174], 24))
evs = lambda k, s: [[(struct.unpack_from('<H', e, 0)[0], e[3], struct.unpack_from('<4i', e, 4), struct.unpack_from('<8h', e, 4)) for e in es] for ln, es in (k['slots'][s] or [])]
rup = [s for s in range(60) if (mg.AS_0C if s == 0x0C else s) in mg.RUP_SLOTS and rp['slots'][mg.AS_0C if s == 0x0C else s] and s not in dg.DW_SLOTS_KEEP]
check('K2A: Rupert\'s moves in %d slots (0x0C = his 0x0D), every other slot the dwarf\'s own' % len(rup), [s for s in range(60) if s not in rup and evs(km, s) != evs(kd, s)], [])
plays = sorted({e[2][0] for s in rup for v in evs(km, s) for e in v if e[1] == 0})
check('K2A: Rupert\'s slots play only the new motions 17-30', (min(plays) >= 17, max(plays) <= 30), (True, True))
ue = [(hex(s), [(e[0], e[2][:2]) for e in v if e[1] == 9]) for s in (0x0D, 0x10) for v in evs(km, s)]
check('K2A: his UNIT_EVENTs kept for the officer class (0x0D combo blow / end at f30, f53; 0x10 leap 20 frames at f66, snap at f81)', ue,
      [('0xd', [(30, (0, -1)), (53, (0, -1))]), ('0xd', []), ('0x10', [(66, (3, 20)), (81, (4, 0))])])
rh = [e for v in evs(rp, 0x0D) for e in v if e[1] == 3]; mh = [e for v in evs(km, 0x0D) for e in v if e[1] == 3]
check('K2A: every MELEE_HIT of the attacks at Rupert\'s frame, reach / side / radius x %.3f' % ((sc + 0.7) / 2),
      [(a[0], a[3][3], a[3][4], a[3][5]) for a in mh], [(a[0], int(round(a[3][3] * (sc + 0.7) / 2)), int(round(a[3][4] * (sc + 0.7) / 2)), int(round(a[3][5] * (sc + 0.7) / 2))) for a in rh])
snd = sorted({e[2][0] for s in rup for v in evs(km, s) for e in v if e[1] == 1})
check('K2A: his sounds -> the dwarf\'s cues (swing 55, hurt 51, block 56; his voice gone)', set(snd) <= {55, 51, 56, 14}, True)
check('K2A: every motion it names exists', max(og.motions_of(km)) < len(frD), True)
def verts(d): o, _ = walk(d); return np.concatenate([np.frombuffer(d[a['vb_off']:a['vb_off'] + a['V'] * a['stride']], np.float32).reshape(a['V'], -1) for a in o])
for mm, om, mf, of in dg.WEAPONS:
    v0 = verts(open(os.path.join(MU, mf + '.SMFX'), 'rb').read()); v1 = verts(open(os.path.join(A, of + '.SMFX'), 'rb').read())
    # Test 60: x DW, then moved rigidly (grip_fix) so the haft runs through both fist holes - same shape (pairwise distances), UVs kept,
    # the haft's ring line through the left hole and along GRIP_DIR, the hands GRIP_SLIDE further from the head
    s0 = v0[:, :3] * dg.DW; s1 = v1[:, :3].astype(float); ii = np.random.default_rng(1).integers(0, len(s0), (200, 2))
    rigid = bool(np.allclose(np.linalg.norm(s0[ii[:, 0]] - s0[ii[:, 1]], axis=1), np.linalg.norm(s1[ii[:, 0]] - s1[ii[:, 1]], axis=1), atol=2e-3))
    c_, a_ = dg.haft_rings(s1); dl = float(dg._line_dist(dg.GRIP_L[None], c_, a_)[0])
    check('%s (%d) = the Maulers\' %s (%d) x %.3f (70 %% of Rupert\'s size), moved rigidly into the fists (Test 60): UVs kept, haft through the left fist hole (%.2f), along the grip line' % (of, om, mf, mm, dg.DW, dl),
          (rigid, bool(np.array_equal(v1[:, 6:], v0[:, 6:])), dl < 2.0, bool(abs(a_ @ dg.GRIP_DIR) > 0.9995)), (True, True, True, True))
lines = lambda b: b.decode('latin1').replace('\r\n', '\n').strip().split('\n')
sw = lines(open(os.path.join(S, 'WeaponList.txt'), 'rb').read()); nw = lines(open(os.path.join(A, 'WeaponList.txt'), 'rb').read())
check('WeaponList.txt: the Sergeants\' + 360-367 + Thane\'s War Hammer 372 / 373', (nw[0], nw[1:-10] == sw[1:], nw[-10:]), (str(int(sw[0]) + 10), True, ['%d\t%s.SMF' % (om, of) for mm, om, mf, of in dg.WEAPONS] + ['372\tE_DW_THANE.SMF', '373\tE_DW_THANE_B.SMF']))
su = lines(open(os.path.join(S, 'K2UnitJob.txt'), 'rb').read()); nu = lines(open(os.path.join(A, 'K2UnitJob.txt'), 'rb').read())
check('K2UnitJob.txt: the Sergeants\' + 72 = Dwarf body 34 + C_DWARF_MAULER.K2A + 73 = Dwarf body 34 + C_THANE.K2A, count 74', (nu[0], nu[1:-2] == su[1:], nu[-2:]), ('74', True, ['72\t34\tC_DWARF_MAULER.K2A', '73\t34\tC_THANE.K2A']))
P4 = pack.Pack('/mnt/user-data/uploads/734df487-data4.dat'); II = os.path.join(ROOT, 'assets/itemimage')
pic = lambda n_: open(os.path.join(II, n_ + '.dds'), 'rb').read()
check('pictures: E_HL_DA20016-20020 = the game\'s e_hs_rp_r00-04, 20021-20023 = E_HS_RP_R19984-19986',
      [pic('E_HL_DA%d' % (20016 + i)) == P4.read('e_hs_rp_r%02d.dds' % i, 'data\\interface\\itemimage\\') for i in range(5)] + [pic('E_HL_DA%d' % (20021 + i)) == pic('E_HS_RP_R%d' % (19984 + i)) for i in range(3)], [True] * 8)
check('pictures: E_HU_SS20000-20008 (the Sergeants\' hero shields) = the game\'s e_hs_tm_l00-04 and Walter\'s e_hp_wt_l00-03', [pic('E_HU_SS%d' % (20000 + i)) == P4.read('e_hs_tm_l%02d.dds' % i, 'data\\interface\\itemimage\\') for i in range(5)] + [pic('E_HU_SS%d' % (20005 + i)) == P4.read('e_hp_wt_l%02d.dds' % i, 'data\\interface\\itemimage\\') for i in range(4)], [True] * 9)
print('dwarf maulers: %d checks, %d problems' % (n, bad))
