"""t41 - Test 58 (USER 2026-12-17 10:17): Thane's name / pictures / skills, Elf Ranger skills and the Holy job-change check.
  - th_hname at 0x6AACE0 (hero name of a unit type): type 74 -> "Thane" (ret 8), any other type -> the game's code (0x6AACE6, prologue
    done, stack as on entry) - the battle HUD said "Infantry", the Barracks list "Text Not Found";
  - bfb_pic: Thane's pictures always look 5 (portrait and body) - the army picker asked for look 0 (the game's hooded dwarf);
  - learn_list_c: an Elf Ranger troop (job 65) loses Holy (11) and Curse (13), gains Fire / Lightning / Ice / Earth; Thane (74) gets
    Rupert's LeaderGeneration list (0x7AA4F0(.., 36)), Holy and Frontal either / or (USER 10:49); another troop unchanged;
  - th_jobpal: Thane's own troop -> Dwarves goes to the requirement loop 0x70480C (type check waived only);
  - er_jchk at 0x70480C (ValidateJobChange's requirement loop): a change to job 65 of a troop knowing Holy -> refused (al 0 at
    0x7049C0, message box 0x1E); without Holy, or to another job -> the loop as before (0x704813, [ebp-0x15C] = 0);
  - jobs.inc: the Elf Ranger formation 8 x 2 (TroopInfo 27 / 28); the Dwarves' ability War Cry (USER 10:52)."""
import struct, subprocess, sys, os
from emu import *
from unicorn import *
from unicorn.x86_const import *
HERE = os.path.dirname(os.path.abspath(__file__))
NM = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.run(['llvm-nm', os.path.join(HERE, '../../net/net.elf')],
      capture_output=True, text=True).stdout.splitlines() if len(l.split()) == 3}
B = 0x2E000000; mu.mem_map(B, 0x100000)
n = bad = 0
def check(name, got, want):
    global n, bad
    n += 1
    if got != want: bad += 1; print('FAIL', name, '\n   got ', got, '\n   want', want)
rd = lambda a, k: bytes(mu.mem_read(a, k))
def jt(va): return va + 5 + struct.unpack('<i', rd(va + 1, 4))[0] if rd(va, 1) == b'\xe9' else None
def cstr(a): return rd(a, 64).split(b'\0')[0].decode('latin1')
sp_ = lambda: mu.reg_read(UC_X86_REG_ESP)
def arg(i): return r32(sp_() + 4 + 4 * i)
def ret(v, pop):
    r = r32(sp_()); mu.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF); mu.reg_write(UC_X86_REG_ESP, sp_() + 4 + pop); mu.reg_write(UC_X86_REG_EIP, r)
# ---- th_hname
check('0x6AACE0 -> th_hname', jt(0x6AACE0), NM['th_hname'])
r, pops, saved = call(0x6AACE0, [74, 0], ecx=0xA75198)
check('type 74 -> "Thane", ret 8', (cstr(r), pops), ('Thane', 8))
S = STK + 0x70000
w32(S, 0x1234); w32(S + 4, 36); w32(S + 8, 0)
mu.reg_write(UC_X86_REG_ESP, S); mu.reg_write(UC_X86_REG_EBP, 0x5555); mu.reg_write(UC_X86_REG_ECX, 0xA75198)
mu.emu_start(NM['th_hname'], 0x6AACE6, count=100)
check('type 36 -> the game\'s code at 0x6AACE6 with its prologue (ebp frame, 0xC locals)',
      (mu.reg_read(UC_X86_REG_EBP), mu.reg_read(UC_X86_REG_ESP), r32(S - 4), mu.reg_read(UC_X86_REG_ECX)), (S - 4, S - 4 - 12, 0x5555, 0xA75198))
# ---- Test 58b: th_htxt / th_htxt2 (the Barracks troop list's hero name text id)
check('58b: 0x706C70 -> th_htxt, 0x6DD970 -> th_htxt2', (jt(0x706C70), jt(0x6DD970)), (NM['th_htxt'], NM['th_htxt2']))
r1, p1, _ = call(0x706C70, [74]); r2, p2, _ = call(0x6DD970, [74], ecx=0xA75198)
r3, p3, _ = call(0x706C70, [36]); r4, p4, _ = call(0x6DD970, [36], ecx=0xA75198); r5, p5, _ = call(0x706C70, [75])
check('58b: Thane (74) -> text 59998 (cdecl / ret 4); Rupert 36 -> 705 both; another type -> -1 (game)', (r1, p1, r2, p2, r3, p3, r4, p4, r5), (59998, 0, 59998, 4, 705, 0, 705, 4, -1 & 0xFFFFFFFF))
# ---- bfb_pic
A = B + 0x100
for kind in (0, 1):
    mu.mem_write(A, struct.pack('<3i', 74, 0, kind)); call(NM['bfb_pic'], [A])
    check('bfb_pic Thane kind %d -> look 5' % kind, struct.unpack('<3i', rd(A, 12)), (74, 5, kind))
# ---- learn_list_c (fake game lists)
LST = B + 0x2000; RLIST = B + 0x2100; RUP = B + 0x2200
def mklist(at, ids):
    mu.mem_write(at + 16, struct.pack('<%di' % len(ids), *ids)); w32(at, at + 16); w32(at + 4, at + 16 + 4 * len(ids)); return at
def readlist(p):
    b, e = r32(p), r32(p + 4); return list(struct.unpack('<%di' % ((e - b) // 4), rd(b, e - b)))
def hook(uc, a, size, u):
    if a == 0x4C7EE0: ret(B + 0x3000, 0)
    elif a == 0x7AA4F0: ret(RUP if arg(0) == 36 else 0, 4)
    elif a == 0x554050: p = B + 0x3100; w32(p, ENT[0]); ret(p, 4)
    elif a == 0x6AFD90: k = arg(0); p = B + 0x3200 + k * 4; mu.mem_write(p, struct.pack('<2h', *SK[k])); ret(p, 4)
    elif a == 0x6E66E0: MSG.append(arg(0)); ret(1, 4)
    elif a == 0x819BA0: ret(0, 4)
for x in (0x4C7EE0, 0x7AA4F0, 0x554050, 0x6AFD90, 0x6E66E0, 0x819BA0): mu.hook_add(UC_HOOK_CODE, hook, begin=x, end=x)
ENT = [0]; SK = [(0, 1)] * 4; MSG = []
mklist(RUP, [0, 1, 2, 6, 8, 9, 10, 11, 12]); mklist(LST, [0, 1, 3, 4, 2, 6, 8, 9, 10, 11, 12])
T = B + 0x4000
def troop(ch, role, job): mu.mem_write(T, bytes(0x100)); w32(T + 0x28, ch); w32(T + 0x4c, role); w32(T + 0x48, job)
troop(56, 1, 65); r = call(NM['learn_list_c'], [T, LST])[0]
check('Elf Ranger troop: no Holy / Curse, the four elements', sorted(readlist(r)), [0, 1, 2, 3, 4, 6, 8, 9, 10, 12])
troop(56, 1, 1); r = call(NM['learn_list_c'], [T, LST])[0]
check('Longbow troop: the game\'s list untouched', r, LST)
ENT[0] = T
SK[:] = [(0, 1), (5, 1), (-1, 0), (-1, 0)]; troop(74, 0, 0); r = call(NM['learn_list_c'], [T, 0])[0]
check('Thane, neither: Rupert\'s list - Frontal and Holy both offered', readlist(r), [0, 1, 2, 6, 8, 9, 10, 11, 12])
# Test 58b (USER 17:34 "Thane was still unable to learn frontal"): both stay listed; the either-or is enforced at learn time
SK[:] = [(0, 1), (11, 1), (-1, 0), (-1, 0)]; r = call(NM['learn_list_c'], [T, 0])[0]
check('58b: Thane knowing Holy: Frontal still listed', readlist(r), [0, 1, 2, 6, 8, 9, 10, 11, 12])
SK[:] = [(0, 1), (2, 1), (-1, 0), (-1, 0)]; r = call(NM['learn_list_c'], [T, 0])[0]
check('58b: Thane knowing Frontal: Holy still listed', readlist(r), [0, 1, 2, 6, 8, 9, 10, 11, 12])
# 58h (USER 22:18: Iddy's Thane - only Melee and Scout learnt - is not offered Frontal): Frontal and Holy are added outright
SK[:] = [(0, 1), (5, 1), (-1, 0), (-1, 0)]
mklist(RUP, [0, 1, 6, 8, 9, 10, 12]); r = call(NM['learn_list_c'], [T, 0])[0]
check('58h: Thane, Rupert\'s row without Frontal / Holy -> both added', readlist(r), [0, 1, 6, 8, 9, 10, 12, 2, 11])
mklist(RUP, [0, 1, 2, 6, 8, 9, 10, 11, 12])
LM = B + 0x7000; w32(LM + 0x4c0, 0x1111); w32(LM + 0x4ec, 0)
# 58i (USER 22:38: "Thane still cannot learn frontal"): the list builder 0x6FEC60 shows a non-magic skill only if 0x7069C0 finds it in the
# troop's current job's 3 skills - th_skok at 0x7069C0's entry says yes for Frontal (2) on Thane's own troop
check('58i: 0x7069C0 -> th_skok (+1 nop)', (jt(0x7069C0), rd(0x7069C5, 1)), (NM['th_skok'], b'\x90'))
ENT[0] = T; troop(74, 0, 0)
r1 = call(NM['th_skok_c'], [LM, 2])[0]; r2 = call(NM['th_skok_c'], [LM, 0])[0]
troop(74, 1, 0); r3 = call(NM['th_skok_c'], [LM, 2])[0]
troop(36, 0, 0); r4 = call(NM['th_skok_c'], [LM, 2])[0]
troop(74, 0, 0)
r5, p5, _ = call(0x7069C0, [2], ecx=LM)
check('58i: through 0x7069C0 itself - Thane\'s own troop, Frontal -> al 1, ret 4', (r5 & 0xFF, p5), (1, 4))
check('58i th_skok_c: Thane\'s own troop + Frontal -> 1; Melee -> 0 (game decides); a troop he leads (role 1) -> 0; Rupert -> 0', (r1, r2, r3, r4), (1, 0, 0, 0))
troop(74, 0, 0)
check('58b: 0x6F7DB0 (learn slot check) -> th_slchk, 0x6FAD3F (its warning) -> th_slmsg (+3 nop)', (jt(0x6F7DB0), jt(0x6FAD3F), rd(0x6FAD44, 3)), (NM['th_slchk'], NM['th_slmsg'], b'\x90' * 3))
res = []
for sk_, want in (((11, 1), 2), ((2, 1), 11), ((11, 1), 11), ((0, 1), 2)):
    SK[:] = [(0, 1), sk_, (-1, 0), (-1, 0)]; troop(74, 0, 0)
    res.append(call(NM['th_cfchk'], [LM, want])[0])
check('58b th_cfchk: Holy known + Frontal asked -> refused, Frontal known + Holy -> refused, Holy known + Holy / nothing + Frontal -> allowed', res, [1, 1, 0, 0])
SK[:] = [(0, 1), (11, 1), (-1, 0), (-1, 0)]; troop(36, 0, 0)
r1 = call(NM['th_cfchk'], [LM, 2])[0]; troop(74, 1, 56); r2 = call(NM['th_cfchk'], [LM, 2])[0]
check('58b th_cfchk: Rupert / a soldier troop led by Thane - never refused', (r1, r2), (0, 0))
SK[:] = [(0, 1), (11, 1), (-1, 0), (-1, 0)]; troop(74, 0, 0)
r, pops, _ = call(0x6F7DB0, [2], ecx=LM)
check('58b 0x6F7DB0 for Thane knowing Holy, Frontal asked: al 0, ret 4', (r & 0xFF, pops), (0, 4))
SK[:] = [(0, 1)] * 4
SK[:] = [(0, 1)] * 4
troop(36, 0, 0); r = call(NM['learn_list_c'], [T, RUP])[0]
check('Rupert himself: his list + Holy as before', sorted(readlist(r)), [0, 1, 2, 6, 8, 9, 10, 11, 12])
# ---- er_jchk
check('0x70480C -> er_jchk (+2 nop)', (jt(0x70480C), rd(0x704811, 2)), (NM['er_jchk'], b'\x90\x90'))
MENU = B + 0x5000; ENT[0] = B + 0x6000
def chk(job, skills):
    SK[:] = skills; MSG.clear()
    EBP = STK + 0x60000; w32(EBP - 0x150, MENU); w32(EBP - 0x158, job); mu.mem_write(EBP - 0x15C, b'\x77')
    mu.reg_write(UC_X86_REG_EBP, EBP); mu.reg_write(UC_X86_REG_ESP, EBP - 0x200)
    for r_, v in ((UC_X86_REG_EBX, 0x111), (UC_X86_REG_ESI, 0x222), (UC_X86_REG_EDI, 0x333)): mu.reg_write(r_, v)
    end = []
    def stop(uc, a, size, u): end.append(a); uc.emu_stop()
    h1 = mu.hook_add(UC_HOOK_CODE, stop, begin=0x7049C0, end=0x7049C0); h2 = mu.hook_add(UC_HOOK_CODE, stop, begin=0x704813, end=0x704813)
    mu.emu_start(NM['er_jchk'], 0, count=200000)
    mu.hook_del(h1); mu.hook_del(h2)
    return (hex(end[0]) if end else None, mu.reg_read(UC_X86_REG_EAX) & 0xFF if end and end[0] == 0x7049C0 else rd(EBP - 0x15C, 1)[0], list(MSG),
            [mu.reg_read(r_) for r_ in (UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI)], mu.reg_read(UC_X86_REG_ESP) == EBP - 0x200)
check('to Elf Ranger knowing Holy -> refused, message 0x1E', chk(65, [(0, 3), (11, 2), (-1, 0), (-1, 0)]), ('0x7049c0', 0, [0x1E], [0x111, 0x222, 0x333], True))
check('to Elf Ranger without Holy -> the requirement loop', chk(65, [(0, 3), (8, 2), (-1, 0), (-1, 0)]), ('0x704813', 0, [], [0x111, 0x222, 0x333], True))
check('to Paladin knowing Holy -> the requirement loop', chk(6, [(0, 3), (11, 2), (-1, 0), (-1, 0)]), ('0x704813', 0, [], [0x111, 0x222, 0x333], True))
# ---- th_jobpal: Thane's troop -> Dwarves = requirement loop (was "allowed" 0x7049BE)
def jp(job, ch):
    menu = B + 0x7000; ENT[0] = B + 0x7400; w32(ENT[0] + 0x4c, 0); w32(ENT[0] + 0x28, ch); w32(menu + 0x4c0, 0); w32(menu + 0x4e0, 0)
    EBP = STK + 0x60000; w32(EBP - 0x158, job); w32(EBP - 0x150, menu); mu.reg_write(UC_X86_REG_EBP, EBP); mu.reg_write(UC_X86_REG_ESP, EBP - 0x200)
    end = []
    def stop(uc, a, size, u): end.append(a); uc.emu_stop()
    hs = [mu.hook_add(UC_HOOK_CODE, stop, begin=x, end=x) for x in (0x7047B2, 0x70480C, 0x7049BE)]
    mu.emu_start(NM['th_jobpal'], 0, count=200000)
    for h in hs: mu.hook_del(h)
    return hex(end[0]) if end else None
check('Thane\'s troop -> Dwarves: requirement loop', jp(56, 74), '0x70480c')
check('Thane\'s troop -> Paladin: requirement loop', jp(6, 74), '0x70480c')
check('Rupert\'s troop -> Dwarves: type check', jp(56, 36), '0x7047b2')
# ---- Elf Ranger formation
inc = open(os.path.join(HERE, '../../net/jobs.inc')).read()
row = [l for l in inc.split('\n') if '{1,13},{13,1000}' in l]
check('Elf Ranger TroopInfo 27 / 28 = 8 x 2', bool(row) and '{27,8},{28,2}' in row[0], True)
abrows = [l for l in inc.split('njob_ab[NJOB][5] = {')[1].split('};')[0].split('\n') if l.strip().startswith('{')]
check('Dwarf (first custom job, 56): AbilityByJob row = War Cry (14) only (USER 10:52)', abrows[0].strip(), '{14,-1,-1,-1,-1},')
mrow = [l.strip() for l in abrows if l.strip().startswith('{14,')]
check('Heavy Maulers keep War Cry too', len(mrow), 2)
import struct as _s
sys.path.insert(0, os.path.join(HERE, '../../scripts/tools'))
from orc_archer_gen import read_k2a
km = read_k2a(open(os.path.join(HERE, '../../assets/dwarfmauler/units/C_DWARF_MAULER.K2A'), 'rb').read())
check('hammer Dwarves (C_DWARF_MAULER.K2A): action 0x0E (Enrage / War Cry, the victory cheer) = the dwarf victory pose, C_DWARF motion 8',
      [_s.unpack_from('<i', e, 4)[0] for ln, es in km['slots'][14] for e in es if e[3] == 0], [8])
# Sand-Stalkers' heads (USER 11:19, Iddy: "they all cock their heads to one side"): bow stand / walk / run / nock - the head's
# world orientation within 25 deg of the orc's own stand (was 28-53 deg: tilted onto the shoulder); arms untouched (only the head
# tracks of motions 77-91 differ from the Test 52 file - checked when generated)
sys.path.insert(0, os.path.join(HERE, '../../tools/looks')); import saf as saf_, numpy as np_
_, OB = saf_.read_saf(open(os.path.join(HERE, '../../assets/orc_archer/units/C_ORC.SAF'), 'rb').read())
h10 = saf_.pose(OB, 10, 0)['Bip01 Head'][:3, :3]
def hang(m): Rm = saf_.pose(OB, m, 0)['Bip01 Head'][:3, :3] @ h10.T; return float(np_.degrees(np_.arccos(np_.clip((np_.trace(Rm) - 1) / 2, -1, 1))))
check('Sand-Stalker head carriage in motions 77-80 within 25 deg of the orc stand', [hang(m) < 25 for m in (77, 78, 79, 80)], [True] * 4)
print('thane / rangers: %d checks, %d problems' % (n, bad))
sys.exit(1 if bad else 0)
