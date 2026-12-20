"""t30 - Test 55b: the troop builder's soldier-look hook at 0x55D354 (make_kuf ogre_var) with Ogre soldiers.
Swipes' crash 2026-12-15 16:06 (Invasion on Nokinsu's map, Test 51-54 exe): EIP in eq.c nj_look reading [3 + 0x1C4] - the Ogre
branch's colour roll divides by ecx = 3, and since Test 51 the hook then passes ecx to nj_look as the STG troop record. Every
troop whose soldiers are Ogres (character 26) crashed the builder. Now the record is kept.
Runs the built exe's real code from 0x55D354 (the patched call) to its return: Ogre and non-Ogre records, soldiers 0-99.
usage: t30_ogrevar.py"""
import struct, os
from emu import *
from unicorn import *
from unicorn.x86_const import *
import capstone
n = bad = 0
def check(name, got, want):
    global n, bad
    n += 1
    if got != want: bad += 1; print('FAIL', name, '\n   got ', got, '\n   want', want)
pe = pe_exe
def rd(va, k): o = pe.get_offset_from_rva(va - 0x400000); return pe.__data__[o:o + k]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
i0 = next(md.disasm(rd(0x55D354, 5), 0x55D354)); OV = int(i0.op_str, 16)
check('0x55D354 calls the hook (+2 nops)', (i0.mnemonic, rd(0x55D359, 2).hex()), ('call', '9090'))
B = 0x2D000000; mu.mem_map(B, 0x100000); REC = B + 0x1000; FR = B + 0x80000
def run(job, ch, look, i, side=0):
    mu.mem_write(REC, bytes(0x230)); mu.mem_write(REC + 0x1c4, struct.pack('<h', job)); mu.mem_write(REC + 0x194, struct.pack('<h', ch))
    mu.mem_write(REC + 0x196, struct.pack('<h', look)); mu.mem_write(REC + 0x52, bytes([side]))
    w32(FR - 0x14, i); mu.reg_write(UC_X86_REG_EBP, FR); sp = STK + 0x80000 - 4; w32(sp, RET); mu.reg_write(UC_X86_REG_ESP, sp)
    mu.reg_write(UC_X86_REG_ECX, REC); mu.reg_write(UC_X86_REG_EBX, 0x1111); mu.reg_write(UC_X86_REG_ESI, 0x2222); mu.reg_write(UC_X86_REG_EDI, 0x3333)
    mu.emu_start(OV, RET, count=5000)
    return mu.reg_read(UC_X86_REG_EDX), mu.reg_read(UC_X86_REG_ECX) == REC, mu.reg_read(UC_X86_REG_ESP) == sp + 4, \
           [mu.reg_read(r) for r in (UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI)] == [0x1111, 0x2222, 0x3333]
og = [run(60, 26, 0, i, s) for s in (0, 1, 3) for i in range(100)]
check('Ogre soldiers (character 26): no crash, colour 1-3, all three used, the record (ecx) and registers kept, returns', 
      (all(1 <= e <= 3 for e, *_ in og), sorted({e for e, *_ in og}), all(a and b and c for _, a, b, c in og)), (True, [1, 2, 3], True))
check('Ogre led by a job-60 troop: the same soldier gets the same colour on every PC (deterministic)', [run(60, 26, 0, 7, 1)[0] for _ in range(3)], [run(60, 26, 0, 7, 1)[0]] * 3)
check('not Ogres: the record\'s look as before (Infantry look 2, Knight look 0), record kept', [run(2, 1, 2, 5)[:2], run(5, 10, 0, 1)[:2]], [(2, True), (5 - 5, True)])
check('Elf Archer (job 65) looks still mapped by nj_look (look 1 -> 9, look 4 -> 8, as eq.c nj_map)', [run(65, 14, 1, 0)[0], run(65, 14, 4, 0)[0]], [9, 8])
print('ogre soldiers: %d checks, %d problems' % (n, bad))
