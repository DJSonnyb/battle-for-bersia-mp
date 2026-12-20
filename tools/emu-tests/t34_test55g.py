"""t34 - Test 55g (USER 2026-12-16, Iddy's video and campaign report). The built exe's real code and the shipped files:
  mauler.c sk_nm / sk_ic   the Spellswords' requirement -2 named "Any Element" with the Fire icon (calls 0x70219E / 0x7021EF);
                           every other skill id through the game's name / icon getters as before
  mauler.c el_dbg          the game's debug text (0x88EE56, OutputDebugStringA) also into the netlog, then OutputDebugStringA
  mauler.c mk_note/is_fail the progress markers (0x75AD60 / 0x75AD70) kept; the 12 failure exits of InitStage log the step and
                           the last markers and still return 2
  eq.c orc_lead            troops led by the Orc Leader 57, Regnier 34, Urukubarr 26 may learn Ranged (learn_list_c)
  net.c lk_view_c          a new troop's soldier (model 7, 20, 54, 69+) whose look did not load -> look 0
  files                    Elf Ranger voices (W_ELR_Cmd.xwb + S_<R>_ER.xsb), voicetab 65 = "ER", the bank loaded with the dwarves';
                           the javelin aimed along the throw (C_HUMAN.SAF 158-160) while the Sergeants' thrust (161) is unchanged
usage: t34_test55g.py"""
import struct, subprocess, sys, os
from emu import *
from unicorn import *
from unicorn.x86_const import *
import capstone
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../..')
NM = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.run(['llvm-nm', os.path.join(ROOT, 'net/net.elf')],
      capture_output=True, text=True).stdout.splitlines() if len(l.split()) == 3}
B = 0x2E000000; mu.mem_map(B, 0x400000); STUBS = B + 0x3F0000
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
pe = pe_exe
def rd(va, k): o = pe.get_offset_from_rva(va - 0x400000); return pe.__data__[o:o + k]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
def ins(va): return next(md.disasm(rd(va, 16), va))
# log file stubs: CreateFileA -> 0x66, WriteFile -> LOG, GetTickCount -> 0, OutputDebugStringA -> DBG
LOG = []; DBG = []
mu.mem_write(STUBS, b'\xc3' * 0x300)
w32(0x988134, STUBS + 0x20); w32(0x988140, STUBS + 0x50); w32(0x9881A4, STUBS + 0x40); w32(0x988190, STUBS + 0x60); w32(NM['ls_logh'], 0)
mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: ret(0x66, 0x1C), begin=STUBS + 0x20, end=STUBS + 0x20)
mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: ret(0, 0), begin=STUBS + 0x40, end=STUBS + 0x40)
mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: (LOG.append(bytes(mu.mem_read(arg(1), arg(2))).decode('latin1')), ret(1, 0x14)), begin=STUBS + 0x50, end=STUBS + 0x50)
mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: (DBG.append(cstr(arg(0))), ret(1, 4)), begin=STUBS + 0x60, end=STUBS + 0x60)
def logs(): return ''.join(LOG)

# ---- sk_nm / sk_ic
TAB = B + 0x10000; ENT = B + 0x20000; w32(TAB, ENT)
for sid in range(14):
    mu.mem_write(ENT + sid * 0x168 + 4, ('Name%d' % sid).encode() + b'\0'); mu.mem_write(ENT + sid * 0x168 + 0x24, ('@(S_%d)' % sid).encode() + b'\0')
def sk(fn, sid):
    eax, pops, saved = call(NM[fn], [sid], ecx=TAB); return cstr(eax), pops, saved
check('sk_nm / sk_ic: id -2 -> "Any Element" / the Fire icon; ids 0, 8, 13 -> the game\'s getters (0x7072A0 / 0x7073F0); thiscall ret 4, registers kept',
      [sk('sk_nm', -2), sk('sk_ic', -2), sk('sk_nm', 0), sk('sk_nm', 8), sk('sk_ic', 13)],
      [('Any Element', 4, True), ('@(S_S_Fire)', 4, True), ('Name0', 4, True), ('Name8', 4, True), ('@(S_13)', 4, True)])
c1, c2 = ins(0x70219E), ins(0x7021EF)
check('exe: the requirement list calls sk_nm at 0x70219E and sk_ic at 0x7021EF', (c1.mnemonic, int(c1.op_str, 16) == NM['sk_nm'], c2.mnemonic, int(c2.op_str, 16) == NM['sk_ic']), ('call', True, 'call', True))

# ---- el_dbg
S1 = B + 0x30000; mu.mem_write(S1, b'Unable to load K2Afile C_TEST.K2A\r\n\0')
LOG.clear(); DBG.clear(); eax, pops, saved = call(NM['el_dbg'], [S1])
check('el_dbg: the text into the netlog (line breaks flattened), then OutputDebugStringA with the same text; stdcall ret 4',
      ('game: Unable to load K2Afile C_TEST.K2A' in logs(), '\r\n\r\n' in logs(), DBG, pops), (True, False, ['Unable to load K2Afile C_TEST.K2A\r\n'], 4))
S2 = B + 0x30100; mu.mem_write(S2, b'100% %s %d\0'); LOG.clear(); call(NM['el_dbg'], [S2])
check('el_dbg: "%" in the game\'s text cannot reach the log\'s format (each -> a space)', ('game: 100   s  d' in logs()), True)
c = ins(0x88EE56)
check('exe: 0x88EE56 call el_dbg + nop (was call [OutputDebugStringA])', (c.mnemonic, int(c.op_str, 16) == NM['el_dbg'], rd(0x88EE5B, 1)), ('call', True, b'\x90'))

# ---- mk_note + is_fail
for va in (0x75AD60, 0x75AD70):
    j = ins(va); check('exe: 0x%X jmp mk_note' % va, (j.mnemonic, int(j.op_str, 16) == NM['mk_note']), ('jmp', True))
marks = [0x99C9F0, 0x99C9FC]   # "Load World", "New World" (the strings LoadWorldAndStage passes)
check('the marker strings', [cstr(m) for m in marks], ['Load World', 'New World'])
for m in marks: call(0x75AD70, [m])
call(0x75AD60, [B + 0x50])     # not a game string: ignored
SITES = [0x69B439, 0x69B457, 0x69B49D, 0x69B4C6, 0x69B4EF, 0x69B5C3, 0x69B5E7, 0x69B829, 0x69B859, 0x69B889, 0x69B8B9, 0x69B98E]
check('exe: the 12 InitStage failure exits call is_fail, then the game\'s jmp to the exit',
      [(ins(s_).mnemonic, int(ins(s_).op_str, 16) == NM['is_fail'], ins(s_ + 5).mnemonic, ins(s_ + 5).op_str) for s_ in SITES],
      [('call', True, 'jmp', '0x69bc2b')] * 12)
LOG.clear(); mu.reg_write(UC_X86_REG_ESP, STK + 0x80000); mu.reg_write(UC_X86_REG_EBX, 0x5151)
st = {}; h = mu.hook_add(UC_HOOK_CODE, lambda uc, a, s_, u: (st.__setitem__('at', a), uc.emu_stop()), begin=0x69B8BE, end=0x69B8BE)
mu.emu_start(0x69B8B9, 0, count=5000000); mu.hook_del(h)
lg = logs()
check('is_fail (world-and-stage exit): eax 2, back at the jmp, stack and registers kept, the step and the last markers logged',
      (st.get('at'), mu.reg_read(UC_X86_REG_EAX), sp() == STK + 0x80000, mu.reg_read(UC_X86_REG_EBX), 'MISSION LOAD FAILED at: world and stage (troops)' in lg,
       'last steps: Load World' in lg, 'last steps: New World' in lg), (0x69B8BE, 2, True, 0x5151, True, True, True))

# ---- learn list
TR = B + 0x40000; LST = B + 0x41000; ARR = B + 0x41100
for i, v in enumerate((0, 2, 3)): w32(ARR + 4 * i, v)
w32(LST, ARR); w32(LST + 4, ARR + 12)
def learn(c, troop=1):
    w32(TR + 0x28, c); w32(TR + 0x4c, troop); w32(TR + 0x48, 25)
    eax, _, _ = call(NM['learn_list_c'], [TR, LST]); b_, e_ = r32(eax), r32(eax + 4)
    return [r32(b_ + 4 * i) for i in range((e_ - b_) // 4)]
check('learn_list_c: troops led by the Orc Leader 57 / Regnier 34 / Urukubarr 26 + Ranged (1); the Dark Elf Leader 58 + Taming; others as the game',
      [learn(57), learn(34), learn(26), learn(58), learn(25), learn(59)], [[0, 2, 3, 1], [0, 2, 3, 1], [0, 2, 3, 1], [0, 2, 3, 7], [0, 2, 3], [0, 2, 3]])
check('orc_lead (through learn_list_c): exactly the leaders 26, 34, 57 add Ranged (leaders -40..119)', [c for c in range(-40, 120) if learn(c)[-1] == 1], [26, 34, 57])

# ---- lk_view_c fallback (0x82BF10 stubbed: look 0 -> handle 5, other looks -> -1)
w32(NM['ls_on'], 0)
VIEWS = []
def view_stub(uc, a, s_, u): VIEWS.append((arg(0), arg(1))); ret(5 if arg(1) == 0 else 0xFFFFFFFF, 0)
hv = mu.hook_add(UC_HOOK_CODE, view_stub, begin=0x82BF10, end=0x82BF10)
def view(ch, look): VIEWS.clear(); return call(NM['lk_view_c'], [0, ch, look])[0], list(VIEWS)
got = [view(72, 4), view(7, 3), view(20, 2), view(69, 0), view(4, 3), view(9, 3)]
mu.hook_del(hv)
check('lk_view_c: a new troop\'s soldier MODEL (72, 7 Javelineers, 20 Sand-Stalkers) whose look is not loaded -> look 0 (handle 5); look 0 itself and other models (4, 9) as before',
      [(g[0] if g[0] < 0x80000000 else -1, g[1]) for g in got], [(5, [(72, 4), (72, 0)]), (5, [(7, 3), (7, 0)]), (5, [(20, 2), (20, 0)]), (5, [(69, 0)]), (-1, [(4, 3)]), (-1, [(9, 3)])])

# ---- voices
import importlib.util
sys.path.insert(0, os.path.join(ROOT, 'scripts/tools')); import elfranger_voice as EV
E = os.path.join(ROOT, 'assets/elfranger')
x = open(os.path.join(E, 'W_ELR_Cmd.xwb'), 'rb').read()
seg = struct.unpack_from('<10I', x, 12); nw = struct.unpack_from('<I', x, seg[0] + 4)[0]; nm_ = x[seg[0] + 8:seg[0] + 72].split(b'\0')[0]
fm = [struct.unpack_from('<6I', x, seg[2] + 24 * i) for i in range(nw)]
check('W_ELR_Cmd.xwb: bank "W_ELR_Cmd", the Dark Elf Archer\'s 14 lines, PCM 22.05 kHz mono 16-bit, each 0.3-3 s',
      (nm_, nw, all(f[1] & 3 == 0 and (f[1] >> 2) & 7 == 1 and (f[1] >> 5) & 0x3FFFF == 22050 for f in fm), all(0.3 < f[3] / 2 / 22050 < 3 for f in fm)), (b'W_ELR_Cmd', 14, True, True))
src = '/home/claude/work/sysvoice/ENG'
for r in ('HIR', 'ECL', 'HEX', 'VEL'):
    d = open(os.path.join(E, 'S_%s_ER.xsb' % r), 'rb').read(); cw, ow = EV.cue_waves(d)
    banks = [d[ow + 64 * i:ow + 64 * i + 64].split(b'\0')[0] for i in range(2)]
    base = EV.cue_waves(open(os.path.join(src, 'S_%s_%s.xsb' % (r, 'HA' if r in ('HIR', 'ECL') else 'DA')), 'rb').read())[0]
    da = EV.cue_waves(open(os.path.join(src, 'S_HEX_DA.xsb'), 'rb').read())[0]
    ack = {c: [w for _, w, b_ in v if b_ == 0] for c, v in cw.items()}; rep = {c: [w for _, w, b_ in v if b_ == 1] for c, v in cw.items()}
    check('S_%s_ER.xsb: banks W_ELR_Cmd + the reporter\'s, name, CRC; acknowledgements = the Dark Elf Archer\'s, reports = the %s list\'s' % (r, 'Archer' if r in ('HIR', 'ECL') else 'Dark Elf Archer'),
          (banks, d[74:90].split(b'\0')[0], EV.crc_x25(d[18:]) == struct.unpack_from('<H', d, 8)[0], ack, rep),
          ([b'W_ELR_Cmd', ('W_%s_Report' % r).encode()], ('S_%s_ER' % r).encode(), True, {c: [w for _, w, b_ in v if b_ == 0] for c, v in da.items()},
           {c: [w for _, w, b_ in v if b_ == 1] for c, v in base.items()}))
vt = r32(0xA4F790) if False else None
kl = open(os.path.join(ROOT, 'newcode/kuf.lst')).read()
check('kuf.asm: voicetab gives job 65 "ER"; the bank W_ELR_Cmd.xwb is loaded after the dwarves\' (dw_load)',
      ("vt_er: db 'ER',0" in open(os.path.join(ROOT, 'newcode/kuf.asm')).read(), 'W_ELR_Cmd.xwb' in open(os.path.join(ROOT, 'newcode/kuf.asm')).read(),
       open(os.path.join(ROOT, 'newcode/kuf.asm')).read().count('call 0x772A60')), (True, True, 1))   # Test 58: + High Knights, Thane (t42)
img = open(os.path.join(ROOT, 'dist/Heroes_MP_v1.5.1.exe'), 'rb').read()
check('exe: "ER" and the bank path are in the built exe', (b'%ssysvoice\\W_ELR_Cmd.xwb' in img, b'ER\0' in img), (True, True))

# ---- ranged troops: troop type (TroopInfo 1 -> the troop class, switch on troop +0x1C8: 1 K2ArcherTroop, 13 K2ElfArcherTroop)
#      must match the soldiers' unit class (factory by character: 4 K2ArcherUnit, 17 K2ElfArcherUnit); voices = the reporter's list
sys.path.insert(0, os.path.join(ROOT, 'scripts')); import jobs_gen as JGN
jb = {j['id']: j for j in JGN.ELFJOBS + JGN.ORCJOBS + JGN.MAULERJOBS + JGN.JAVJOBS}
def cls(ch): r = call(NM['nch_case'], [ch])[0]; return ch if r == 0xFFFFFFFF else r
vt = {0: 'HA', 1: 'HA', 18: 'DA', 27: 'OF'}
check('ranged troops: Elf Rangers type 13 + character 17 (elf archer class); Sand-Stalkers / Javelineers type 1 + characters 69 / 9 '
      'on the human archer class 4; Sand-Stalker voices = the Orc Heavy\'s "OF" (orc lines), Javelineers the Archer\'s',
      [(j, jb[j]['ti'][1] if 1 in jb[j]['ti'] else 1, cls(jb[j]['ch']), 'ER' if j == 65 else vt[jb[j]['base']]) for j in (65, 66, 68)],
      [(65, 13, 17, 'ER'), (66, 1, 4, 'OF'), (68, 1, 4, 'HA')])
check('soldier counts / spacing (USER 2026-12-16): Elf Rangers 8 x 2 spaced 1000 (the Dark Elf Archer\'s), Heavy Maulers 4 x 4 = 16',
      (jb[65]['ti'][13], jb[67]['ti'][27], jb[67]['ti'][28]), (1000, 4, 4))
for f in ('S_HEX_OF.xsb', 'S_VEL_OF.xsb'):
    check('the orc reporters have the Orc Heavy list ' + f, os.path.exists(os.path.join(src, f)), True)

# ---- javelin aim / Sergeants' thrust
sys.path.insert(0, os.path.join(ROOT, 'tools/looks'))
import numpy as np, saf
from orc_archer_gen import local
import javelin_gen as JG
_, HJ = saf.read_saf(open(os.path.join(ROOT, 'assets/javelin/units/C_HUMAN.SAF'), 'rb').read())
_, HS = saf.read_saf(open(os.path.join(ROOT, 'assets/sergeant/units/C_HUMAN.SAF'), 'rb').read())
_, HM = saf.read_saf(open(os.path.join(ROOT, 'assets/mauler/units/C_HUMAN.SAF'), 'rb').read())
def jdir(H, m, f):
    P = {b['name']: list(local(b, m, f)) for b in H}; W = JG.world_of(H, P); v = np.array([0, 1.0, 0]) @ W[JG.HAND][:3, :3]; return v
el = [float(np.degrees(np.arcsin(jdir(HJ, m, f)[1]))) for m, fs in ((JG.HOLD, range(20)), (JG.THROW, range(JG.REL + 1))) for f in fs]
fw = [float(jdir(HJ, m, f)[2]) for m, fs in ((JG.HOLD, range(20)), (JG.THROW, range(JG.REL + 1))) for f in fs]
check('javelin: from the hold to the release it points forward and %g deg up (was tipped down - "an overhand grip")' % JG.AIM_UP,
      (all(abs(e - JG.AIM_UP) < 0.5 for e in el), all(z > 0.95 for z in fw)), (True, True))
dr = [float(np.degrees(np.arcsin(jdir(HJ, JG.DRAW, f)[1]))) for f in range(12)]
check('javelin: the draw turns it smoothly from the cocked loop (~27 deg up) to the aim', (all(a >= b - 0.01 for a, b in zip(dr, dr[1:])), round(dr[0]), round(dr[-1])), (True, 27, 15))
def same(Ha, Hb, m):
    return all(np.allclose(np.r_[a[0], a[1]], np.r_[b[0], b[1]], atol=1e-5) for f in range(len(Ha[0]['tracks'][m][1])) for a, b in
               zip((local(x, m, f) for x in Ha), (local(x, m, f) for x in Hb)))
check('C_HUMAN.SAF: the Javelineers\' 0-155 = the Maulers\'; the Sergeants\' 0-160 = the Javelineers\' (the installed file)',
      ([m for m in range(156) if not same(HJ, HM, m)], [m for m in range(161) if not same(HS, HJ, m)]), ([], []))
print('test 55g: %d checks, %d problems' % (n, bad))
