"""t33 - Test 55e: Iddy's crash on launch with Test 55d (2026-12-15 16:43, EIP 0x6C01E2 in the string reader called from the
K2CorpseList reader 0x6BF200, writing through "C_DW"). The unit-type manager keeps the K2UnitJob rows in a FIXED array of 72
entries (0x228 bytes at +0x3DE0); row 72 (C_DWARF_MAULER.K2A) was stored past its end, over the corpse lists at +0xD920.
Checks, on the built exe's real code:
 - 0x6C3010 (the only accessor of the rows) still gives rows 0-71 inside the manager, exactly as the Steam exe does;
 - rows 72-75 get entries of their own, outside the manager, made once (operator new 0x8D5E88, entry constructor 0x8697A0)
   and the same entry on every later call;
 - the battle preload's per-character 'loaded' flags (allocation 0x6B8BD8, clear 0x6B93C8) now hold characters 0-126
   (were 69 bytes: characters 69-73 wrote past them);
 - K2UnitJob.txt as installed has no row beyond 75.
usage: t33_jobtable.py"""
import struct, os
from emu import *
from unicorn import *
from unicorn.x86_const import *
import capstone
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../..')
n = bad = 0
def check(name, got, want):
    global n, bad
    n += 1
    if got != want: bad += 1; print('FAIL', name, '\n   got ', got, '\n   want', want)
pe = pe_exe
def rd(va, k): o = pe.get_offset_from_rva(va - 0x400000); return pe.__data__[o:o + k]
MGR = 0x2E000000; mu.mem_map(MGR, 0x20000)
NEWB = 0x2E100000; mu.mem_map(NEWB, 0x10000)
news = []; ctor = []; nxt = [NEWB]
def hook(uc, addr, size, ud):
    sp = uc.reg_read(UC_X86_REG_ESP); ret = r32(sp)
    if addr == 0x8D5E88:            # operator new(size), cdecl
        sz = r32(sp + 4); p = nxt[0]; nxt[0] += (sz + 15) & ~15; news.append(sz)
        uc.mem_write(p, b'\xCC' * sz)   # junk, as fresh heap would be
        uc.reg_write(UC_X86_REG_EAX, p); uc.reg_write(UC_X86_REG_ESP, sp + 4)
    else:                           # 0x82D110: the entry's list member constructor (thiscall, no args)
        ctor.append(uc.reg_read(UC_X86_REG_ECX)); uc.reg_write(UC_X86_REG_EAX, uc.reg_read(UC_X86_REG_ECX)); uc.reg_write(UC_X86_REG_ESP, sp + 4)
    uc.reg_write(UC_X86_REG_EIP, ret)
for a in (0x8D5E88, 0x82D110): mu.hook_add(UC_HOOK_CODE, hook, begin=a, end=a)
def get(i):
    eax, pops, saved = call(0x6C3010, [i], ecx=MGR); return eax, pops == 4 and saved
r = [get(i) for i in range(72)]
check('rows 0-71: manager + 0x3DE0 + id*0x228, as the Steam exe; stack and registers kept',
      ([e for e, _ in r], all(ok for _, ok in r)), ([MGR + 0x3DE0 + i * 0x228 for i in range(72)], True))
check('rows 0-71 make nothing', (news, ctor), ([], []))
x = [get(i) for i in (72, 73, 74, 75, 76, 77, 78)]; p = [e for e, _ in x]   # USER 2026-12-20: + 78 (the Scorpion Catapult)
check('rows 72-78: one block made once (7 entries of 0x228; mauler.c UJ_EXTRA 7 - the Cannoneers\' 76 / 77, the Scorpion Catapult\'s 78), each entry constructed once (list member at +0x28)',
      (news, ctor), ([7 * 0x228], [q + 0x28 for q in p]))
check('rows 72-78: consecutive entries, outside the manager (nothing past its 72-entry array is touched)',
      ([q - p[0] for q in p], all(not (MGR <= q < MGR + 0x20000) for q in p), all(ok for _, ok in x)), ([k * 0x228 for k in range(7)], True, True))
ent = bytes(mu.mem_read(p[0], 0x228))
check('a new entry is zeroed (not heap junk) apart from what its constructor sets', ent.count(0xCC), 0)
again = [get(i)[0] for i in (72, 78, 72)]
check('later calls give the same entries and make nothing more', (again, len(news), len(ctor)), ([p[0], p[6], p[0]], 1, 7))
check('row 71 still the manager\'s last entry; row 79 falls back to the old computation (not used)', [get(71)[0], get(79)[0]],
      [MGR + 0x3DE0 + 71 * 0x228, MGR + 0x3DE0 + 79 * 0x228])
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
a = next(md.disasm(rd(0x6B8BD8, 2), 0x6B8BD8)); m = next(md.disasm(rd(0x6B93C8, 2), 0x6B93C8))
check('preload character flags: allocated and cleared as 127 bytes', [(a.mnemonic, a.op_str), (m.mnemonic, m.op_str)], [('push', '0x7f'), ('push', '0x7f')])
check('... the calls after them unchanged (operator new 0x8D664F, memset 0x8F9260)',
      [next(md.disasm(rd(0x6B8BDA, 5), 0x6B8BDA)).op_str, [i.op_str for i in md.disasm(rd(0x6B93CA, 0x14), 0x6B93CA) if i.mnemonic == 'call'][:1]],
      ['0x8d664f', ['0x8f9260']])
rows = []
for d in ('dwarfmauler', 'sergeant', 'spellsword', 'mauler', 'tank', 'cannoneer', 'scorpcat'):
    f = os.path.join(ROOT, 'assets', d, 'units', 'K2UnitJob.txt')
    if os.path.exists(f): rows.append(max(int(l.split('\t')[0]) for l in open(f).read().split('\n')[1:] if l.strip()))
check('K2UnitJob.txt rows all below 79 (the extra entries 72-78)', all(x < 79 for x in rows), True)
print('job table: %d checks, %d problems' % (n, bad))
